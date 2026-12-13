"""Score the pipeline on the bundled sample letters.

    python -m eval.run_eval            # uses the backend chosen by the environment

Reports, per letter and overall:
- extraction: doc type, earliest deadline and amount against samples/<id>.expected.json
- grounding: share of checkable points marked verified, and whether every verified quote
  really is in the cited corpus passage (this must always be 100%)
- conflicts (live backend only): letters that state a rule the official text contradicts
- model calls, tokens and estimated cost (live backend only)

Every run also writes eval/results/<backend>.json with each point, its kind, its status and
the quote it was matched to, so a low number can be read without running again. Samples are
fictional, so the file holds no personal data.

"Rule statements" are the points of kind action, consequence or other. Deadlines and amounts
are mostly the reader's own date and sum, which no official page can confirm.

The fake backend matches on shared characters, so its "verified" share says nothing about
quality. Only the live numbers are reported.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from app.graph import CORPUS_DIR, analyze, quote_is_verbatim
from app.llm import SAMPLES_DIR, get_llm
from app.retrieval import Retriever

RESULTS_DIR = Path(__file__).resolve().parent / "results"
RULE_KINDS = {"action", "consequence", "other"}
NOT_CHECKED = {"issuer", "contact"}


def main() -> None:
    llm, retriever = get_llm(), Retriever.from_dir(CORPUS_DIR)
    print(f"backend={llm.mode} passages={len(retriever.passages)}")
    fields_ok = fields = verified = checkable = quotes_ok = quotes = conflicts_ok = conflict_letters = 0
    by_kind: dict[str, list[int]] = {}
    report: list[dict] = []
    for expected_path in sorted(SAMPLES_DIR.glob("*.expected.json")):
        name = expected_path.name.removesuffix(".expected.json")
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        plan = analyze(
            llm, retriever, image=(SAMPLES_DIR / f"{name}.png").read_bytes(), media_type="image/png",
            today=date(2026, 12, 13),
        )
        got = {"doc_type": plan.doc_type, "deadline": plan.deadline, "amount_krw": plan.amount_krw}
        wanted_conflicts = expected.pop("conflicts", 0)
        found_conflicts = sum(step.status == "conflict" for step in plan.steps)
        if llm.mode == "live":
            conflict_letters += 1
            conflicts_ok += (found_conflicts > 0) == (wanted_conflicts > 0)
        hits = sum(got[key] == expected[key] for key in expected)
        for step in plan.steps:
            if step.kind in NOT_CHECKED:
                continue
            tally = by_kind.setdefault(step.kind, [0, 0])
            tally[0] += step.status == "verified"
            tally[1] += 1
        report.append(
            {
                "letter": name,
                "expected": expected,
                "got": got,
                "steps": [
                    {
                        "kind": s.kind,
                        "status": s.status,
                        "quote_rejected": s.quote_rejected,
                        "statement_ko": s.original_ko,
                        "source": s.evidence.source_title if s.evidence else None,
                        "quote_ko": s.evidence.quote_ko if s.evidence else None,
                    }
                    for s in plan.steps
                ],
            }
        )
        fields_ok, fields = fields_ok + hits, fields + len(expected)
        verified, checkable = verified + plan.verified_count, checkable + plan.total_count
        for step in plan.steps:
            if step.evidence:
                quotes += 1
                quotes_ok += any(quote_is_verbatim(step.evidence.quote_ko, p) for p in retriever.passages)
        print(
            f"{name}: extraction {hits}/{len(expected)}, verified {plan.verified_count}/{plan.total_count}, "
            f"conflicts {found_conflicts}"
        )
    print(f"extraction accuracy: {fields_ok}/{fields}")
    print(f"points verified: {verified}/{checkable}")
    print(f"quotes found verbatim in source: {quotes_ok}/{quotes}")
    print("verified by kind: " + ", ".join(f"{k} {v[0]}/{v[1]}" for k, v in sorted(by_kind.items())))
    rule = [sum(v[i] for k, v in by_kind.items() if k in RULE_KINDS) for i in (0, 1)]
    print(f"rule statements verified: {rule[0]}/{rule[1]}")
    refused = sum(s["quote_rejected"] for letter in report for s in letter["steps"])
    print(f"model quotes refused by the code check: {refused}")
    RESULTS_DIR.mkdir(exist_ok=True)
    out = RESULTS_DIR / f"{llm.mode}.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"details written to {out.relative_to(Path.cwd()) if out.is_relative_to(Path.cwd()) else out}")
    if llm.mode != "live":
        print("note: fake backend. The verified share is not a quality number; run with a key for that.")
    usage = getattr(llm, "usage", None)
    if usage is not None:
        print(f"letters with the expected conflict result: {conflicts_ok}/{conflict_letters}")
        cost = usage.cost_usd(llm.model)
        print(
            f"model={llm.model} calls={usage.calls} input_tokens={usage.input_tokens} "
            f"output_tokens={usage.output_tokens} "
            + (f"estimated_cost_usd={cost:.4f}" if cost is not None else "estimated_cost_usd=unknown model")
        )


if __name__ == "__main__":
    main()
