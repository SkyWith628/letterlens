"""Score the pipeline on the bundled sample letters.

    python -m eval.run_eval            # uses the backend chosen by the environment

Reports, per letter and overall:
- extraction: doc type, earliest deadline and amount against samples/<id>.expected.json
- grounding: share of checkable points marked verified, and whether every verified quote
  really is in the cited corpus passage (this must always be 100%)
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from app.graph import CORPUS_DIR, analyze, quote_is_verbatim
from app.llm import SAMPLES_DIR, get_llm
from app.retrieval import Retriever


def main() -> None:
    llm, retriever = get_llm(), Retriever.from_dir(CORPUS_DIR)
    print(f"backend={llm.mode} passages={len(retriever.passages)}")
    fields_ok = fields = verified = checkable = quotes_ok = quotes = 0
    for expected_path in sorted(SAMPLES_DIR.glob("*.expected.json")):
        name = expected_path.name.removesuffix(".expected.json")
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        plan = analyze(
            llm, retriever, image=(SAMPLES_DIR / f"{name}.png").read_bytes(), media_type="image/png",
            today=date(2026, 12, 13),
        )
        got = {"doc_type": plan.doc_type, "deadline": plan.deadline, "amount_krw": plan.amount_krw}
        hits = sum(got[key] == expected[key] for key in expected)
        fields_ok, fields = fields_ok + hits, fields + len(expected)
        verified, checkable = verified + plan.verified_count, checkable + plan.total_count
        for step in plan.steps:
            if step.evidence:
                quotes += 1
                quotes_ok += any(quote_is_verbatim(step.evidence.quote_ko, p) for p in retriever.passages)
        print(f"{name}: extraction {hits}/{len(expected)}, verified {plan.verified_count}/{plan.total_count}")
    print(f"extraction accuracy: {fields_ok}/{fields}")
    print(f"points verified: {verified}/{checkable}")
    print(f"quotes found verbatim in source: {quotes_ok}/{quotes}")


if __name__ == "__main__":
    main()
