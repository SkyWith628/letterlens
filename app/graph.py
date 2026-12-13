"""The pipeline: read -> extract -> retrieve -> verify -> plan.

The model writes text. Code decides what counts as verified: a step is marked verified only
when the quoted evidence is found word for word in a passage from the corpus.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

from .llm import LLM, _doc_type
from .retrieval import Retriever
from .schemas import (
    ActionPlan,
    Evidence,
    LetterFacts,
    LetterText,
    Passage,
    PlanStep,
    PlanText,
    Verification,
)

CORPUS_DIR = Path(__file__).resolve().parent.parent / "corpus"
SEOUL = ZoneInfo("Asia/Seoul")

# Who sent the letter and how to reach them are read off the letter itself.
# There is no rule behind them to look up, so they are shown without a verified/unverified label.
NOT_CHECKED = {"issuer", "contact"}

DISCLAIMER = (
    "LetterLens explains letters. It is not legal advice and it can be wrong. "
    "Steps marked 'Not verified' were not found in the official pages we checked: confirm them with the "
    "office that sent the letter, or call the Immigration Contact Center at 1345 (multilingual)."
)


class State(TypedDict, total=False):
    image: Optional[bytes]
    media_type: Optional[str]
    text_input: Optional[str]
    language: str
    today: date
    letter: LetterText
    facts: LetterFacts
    passages: dict[str, list[Passage]]
    verifications: dict[str, Verification]
    rejected: list[str]
    plan: ActionPlan


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


def quote_is_verbatim(quote: str, passage: Passage) -> bool:
    """True when the quote appears in the passage, ignoring whitespace differences only.

    A quote may join parts that are not next to each other (a sentence and one item of its
    list) with an ellipsis. Then every part must appear in the passage, in order.
    """
    parts = [_squash(part) for part in re.split(r"…|\.{3}|\(중략\)", quote)]
    parts = [part for part in parts if part]
    if sum(len(part) for part in parts) < 8:
        return False
    source, position = _squash(passage.text), 0
    for part in parts:
        if len(part) < 4:
            return False
        found = source.find(part, position)
        if found < 0:
            return False
        position = found + len(part)
    return True


def build_graph(llm: LLM, retriever: Retriever):
    def read(state: State) -> State:
        if state.get("text_input"):
            text = state["text_input"]
            return {"letter": LetterText(doc_type=_doc_type(text), korean_text=text)}
        return {"letter": llm.read_letter(state["image"], state["media_type"])}

    def extract(state: State) -> State:
        return {"facts": llm.extract(state["letter"])}

    def retrieve(state: State) -> State:
        return {
            "passages": {
                fact.id: retriever.search(fact.statement_ko, k=5)
                for fact in state["facts"].facts
                if fact.kind not in NOT_CHECKED
            }
        }

    def verify(state: State) -> State:
        results: dict[str, Verification] = {}
        rejected: list[str] = []
        for fact in state["facts"].facts:
            candidates = state["passages"].get(fact.id, [])
            if not candidates:
                results[fact.id] = Verification(fact_id=fact.id, verdict="not_found")
                continue
            verdict = llm.verify(fact, candidates, state["facts"].title_ko)
            verdict.fact_id = fact.id
            passage = next((p for p in candidates if p.id == verdict.passage_id), None)
            # The guard: no passage, or a quote that is not in it, means not verified.
            if verdict.verdict != "not_found" and (
                passage is None or not verdict.quote_ko or not quote_is_verbatim(verdict.quote_ko, passage)
            ):
                verdict = Verification(fact_id=fact.id, verdict="not_found")
                rejected.append(fact.id)
            results[fact.id] = verdict
        return {"verifications": results, "rejected": rejected}

    def plan(state: State) -> State:
        facts, verifications = state["facts"], state["verifications"]
        written: PlanText = llm.write_plan(facts, verifications, state["language"])
        by_id = {step.fact_id: step for step in written.steps}
        steps: list[PlanStep] = []
        for fact in facts.facts:
            v = verifications[fact.id]
            text = by_id[fact.id].text if fact.id in by_id else fact.statement_ko
            evidence = None
            if v.verdict != "not_found":
                passage = retriever.get(v.passage_id)
                evidence = Evidence(
                    source_title=passage.source_title,
                    source_url=passage.source_url,
                    checked_at=passage.checked_at,
                    quote_ko=v.quote_ko,
                    quote_translation=by_id[fact.id].quote_translation if fact.id in by_id else None,
                )
            status = {"supported": "verified", "contradicted": "conflict", "not_found": "unverified"}[v.verdict]
            steps.append(
                PlanStep(
                    fact_id=fact.id,
                    kind=fact.kind,
                    text=text,
                    original_ko=fact.statement_ko,
                    status=status,
                    quote_rejected=fact.id in state.get("rejected", []),
                    evidence=evidence,
                )
            )

        today = state.get("today") or datetime.now(SEOUL).date()
        deadlines = sorted(f.date for f in facts.facts if f.kind == "deadline" and f.date)
        deadline = deadlines[0] if deadlines else None
        days_left = (date.fromisoformat(deadline) - today).days if deadline else None
        amounts = [f.amount_krw for f in facts.facts if f.kind == "amount" and f.amount_krw]
        checkable = [s for s in steps if s.kind not in NOT_CHECKED]
        return {
            "plan": ActionPlan(
                language=state["language"],
                doc_type=state["letter"].doc_type,
                issuer=facts.issuer,
                title_ko=facts.title_ko,
                summary=written.summary,
                deadline=deadline,
                days_left=days_left,
                amount_krw=max(amounts) if amounts else None,
                steps=steps,
                verified_count=sum(s.status == "verified" for s in checkable),
                total_count=len(checkable),
                mode=llm.mode,
                disclaimer=DISCLAIMER,
            )
        }

    return (
        StateGraph(State)
        .add_node("read", read)
        .add_node("extract", extract)
        .add_node("retrieve", retrieve)
        .add_node("verify", verify)
        .add_node("plan", plan)
        .add_edge(START, "read")
        .add_edge("read", "extract")
        .add_edge("extract", "retrieve")
        .add_edge("retrieve", "verify")
        .add_edge("verify", "plan")
        .add_edge("plan", END)
        .compile()
    )


def analyze(
    llm: LLM,
    retriever: Retriever,
    *,
    language: str = "en",
    image: bytes | None = None,
    media_type: str | None = None,
    text: str | None = None,
    today: date | None = None,
) -> ActionPlan:
    state: State = {"language": language, "image": image, "media_type": media_type, "text_input": text}
    if today:
        state["today"] = today
    return build_graph(llm, retriever).invoke(state)["plan"]
