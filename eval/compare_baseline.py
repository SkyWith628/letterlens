"""Does checking against the law catch more wrong letters than asking the model alone?

    python -m eval.compare_baseline

Twelve fictional letters as text: six state one rule wrongly (eval/error_set/manifest.json says
which line and which article it breaks) and six are correct. Each letter goes through

- LetterLens: the full pipeline. A catch is a step marked "conflict" whose letter line is the wrong one.
- the same model with no sources: one call that explains the letter and is asked to list any
  statement that gets Korean law wrong. A catch is the wrong line appearing in that list.

A false alarm is any flag on a correct letter. Needs ANTHROPIC_API_KEY; about 85 model calls.
Results go to eval/results/baseline.json so every flag can be read afterwards.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from app.graph import CORPUS_DIR, analyze
from app.llm import get_llm
from app.retrieval import Retriever

HERE = Path(__file__).resolve().parent
ERROR_SET = HERE / "error_set"


def main() -> None:
    llm = get_llm()
    if llm.mode != "live":
        raise SystemExit("No API key in the environment. This comparison needs a real model.")
    retriever = Retriever.from_dir(CORPUS_DIR)
    letters = json.loads((ERROR_SET / "manifest.json").read_text(encoding="utf-8"))
    caught = {"letterlens": 0, "model_alone": 0}
    alarms = {"letterlens": 0, "model_alone": 0}
    report = []
    for letter in letters:
        text = (ERROR_SET / letter["file"]).read_text(encoding="utf-8")
        wrong = letter["wrong"]
        plan = analyze(llm, retriever, text=text, today=date(2026, 12, 13))
        ours = [
            {"statement_ko": s.original_ko, "quote_ko": s.evidence.quote_ko if s.evidence else None}
            for s in plan.steps
            if s.status == "conflict"
        ]
        alone = [w.model_dump() for w in llm.check_without_sources(text).wrong_statements]
        row = {"letter": Path(letter["file"]).name, "wrong": wrong, "letterlens": ours, "model_alone": alone}
        for name, flags in (("letterlens", ours), ("model_alone", alone)):
            if wrong:
                hit = any(wrong in f["statement_ko"] for f in flags)
                caught[name] += hit
                row[f"{name}_caught"] = hit
            else:
                alarms[name] += bool(flags)
                row[f"{name}_false_alarm"] = bool(flags)
        report.append(row)
        print(json.dumps({k: v for k, v in row.items() if k.endswith(("caught", "alarm", "letter"))}, ensure_ascii=False))
    wrong_total = sum(1 for l in letters if l["wrong"])
    right_total = len(letters) - wrong_total
    for name in caught:
        print(f"{name}: wrong letters caught {caught[name]}/{wrong_total}, false alarms {alarms[name]}/{right_total}")
    out = HERE / "results" / "baseline.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    usage, cost = llm.usage, llm.usage.cost_usd(llm.model)
    print(
        f"model={llm.model} calls={usage.calls} input_tokens={usage.input_tokens} "
        f"output_tokens={usage.output_tokens} "
        + (f"estimated_cost_usd={cost:.4f}" if cost is not None else "estimated_cost_usd=unknown model")
    )


if __name__ == "__main__":
    main()
