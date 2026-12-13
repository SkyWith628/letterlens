"""BM25 search over snapshots of official pages.

Each file in corpus/ is markdown with a small header:

    ---
    title: 체류기간 연장허가
    source_url: https://www.hikorea.go.kr/...
    checked_at: 2026-12-14
    ---
    paragraph one

    paragraph two

Paragraphs are the retrieval unit, so a quote can be traced to one place.
"""
from __future__ import annotations

import re
from pathlib import Path

from rank_bm25 import BM25Okapi

from .schemas import Passage

_HEADER = re.compile(r"\A---\n(.*?)\n---\n", re.S)
_WORD = re.compile(r"[0-9A-Za-z가-힣]+")


def tokenize(text: str) -> list[str]:
    """Words plus Korean character bigrams.

    Korean attaches particles to nouns ("납부기한까지"), so whole-word matching misses
    most hits. Bigrams catch the shared stem without a morphological analyser.
    """
    tokens: list[str] = []
    for word in _WORD.findall(text.lower()):
        tokens.append(word)
        if re.search(r"[가-힣]", word) and len(word) > 2:
            tokens.extend(word[i : i + 2] for i in range(len(word) - 1))
    return tokens


def load_corpus(corpus_dir: Path) -> list[Passage]:
    passages: list[Passage] = []
    for path in sorted(corpus_dir.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        match = _HEADER.match(raw)
        if not match:
            continue  # README and notes have no header and are not evidence
        meta = dict(
            (key.strip(), value.strip())
            for key, _, value in (line.partition(":") for line in match.group(1).splitlines())
            if value
        )
        if not {"title", "source_url", "checked_at"} <= meta.keys():
            continue
        body = raw[match.end() :]
        for index, paragraph in enumerate(p.strip() for p in re.split(r"\n\s*\n", body)):
            if len(paragraph) < 15:
                continue
            passages.append(
                Passage(
                    id=f"{path.stem}#{index}",
                    source_title=meta["title"],
                    source_url=meta["source_url"],
                    checked_at=meta["checked_at"],
                    text=paragraph,
                )
            )
    return passages


class Retriever:
    def __init__(self, passages: list[Passage]) -> None:
        self.passages = passages
        self._by_id = {p.id: p for p in passages}
        self._bm25 = BM25Okapi([tokenize(p.text) for p in passages]) if passages else None

    @classmethod
    def from_dir(cls, corpus_dir: Path) -> "Retriever":
        return cls(load_corpus(corpus_dir))

    def get(self, passage_id: str) -> Passage | None:
        return self._by_id.get(passage_id)

    def search(self, query: str, k: int = 3) -> list[Passage]:
        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [self.passages[i] for i in ranked if scores[i] > 0]
