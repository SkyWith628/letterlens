"""Data shapes shared by the graph, the API and the UI."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

DocType = Literal["stay_expiry", "health_insurance", "fine", "other"]
FactKind = Literal["issuer", "deadline", "amount", "action", "consequence", "contact", "other"]
Verdict = Literal["supported", "not_found", "contradicted"]
Language = Literal["en", "vi", "zh"]

LANGUAGE_NAMES: dict[str, str] = {"en": "English", "vi": "Vietnamese", "zh": "Simplified Chinese"}


class LetterText(BaseModel):
    """Output of the read node: what the letter says, in Korean."""

    doc_type: DocType
    korean_text: str = Field(description="Full Korean text of the letter, transcribed as written.")


class Fact(BaseModel):
    """One checkable statement taken from the letter."""

    id: str = Field(description="Short id such as f1, f2.")
    kind: FactKind
    statement_ko: str = Field(description="The statement in Korean, copied or minimally trimmed from the letter.")
    date: Optional[str] = Field(default=None, description="ISO date YYYY-MM-DD when kind is deadline.")
    amount_krw: Optional[int] = Field(default=None, description="Amount in won when kind is amount.")


class LetterFacts(BaseModel):
    """Output of the extract node."""

    issuer: str
    title_ko: str
    facts: list[Fact]


class Passage(BaseModel):
    """One paragraph of an official page snapshot in the corpus."""

    id: str
    source_title: str
    source_url: str
    checked_at: str
    text: str


class Verification(BaseModel):
    """Output of the verify node for one fact."""

    fact_id: str
    verdict: Verdict
    passage_id: Optional[str] = None
    quote_ko: Optional[str] = Field(
        default=None, description="Exact sentence copied from the passage that supports or contradicts the fact."
    )


class StepText(BaseModel):
    fact_id: str
    text: str = Field(description="What the reader should know or do, in the target language.")
    quote_translation: Optional[str] = Field(
        default=None, description="Translation of the evidence quote, when there is one."
    )


class PlanText(BaseModel):
    """What the model writes in the plan node. Statuses are attached by code, not by the model."""

    summary: str = Field(description="Two sentences: what this letter is and the single most important thing to do.")
    steps: list[StepText]


class Evidence(BaseModel):
    source_title: str
    source_url: str
    checked_at: str
    quote_ko: str
    quote_translation: Optional[str] = None


class PlanStep(BaseModel):
    fact_id: str
    kind: FactKind
    text: str
    original_ko: str
    status: Literal["verified", "unverified", "conflict"]
    evidence: Optional[Evidence] = None
    # True when the model claimed a source but its quote was not in that source, so the code
    # refused the label. Shown in the evaluation, not in the app.
    quote_rejected: bool = False


class ActionPlan(BaseModel):
    """What the API returns."""

    language: Language
    doc_type: DocType
    issuer: str
    title_ko: str
    summary: str
    deadline: Optional[str] = None
    days_left: Optional[int] = None
    amount_krw: Optional[int] = None
    steps: list[PlanStep]
    verified_count: int
    total_count: int
    mode: Literal["live", "fake"]
    disclaimer: str
    # True when this answer was saved from an earlier real model run on a bundled sample.
    cached: bool = False


class WrongStatement(BaseModel):
    statement_ko: str = Field(description="The line of the letter, copied exactly, that states a rule wrongly.")
    why: str = Field(description="What Korean law says instead, in one sentence.")


class UnsourcedCheck(BaseModel):
    """Answer of the model when it is asked to check a letter with no sources (eval baseline only)."""

    explanation: str
    wrong_statements: list[WrongStatement]
