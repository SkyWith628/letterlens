"""Save real model answers for the sample letters shown in the app, in every language.

    python -m eval.build_cache

Needs ANTHROPIC_API_KEY. Makes about 7 model calls per sample and language (3 samples x 3
languages by default). The saved files in cache/ let the public demo show real, translated
answers for the samples without calling the model again.
"""
from __future__ import annotations

import json

from app.graph import CORPUS_DIR, analyze
from app.llm import SAMPLES_DIR, get_llm
from app.main import CACHE_DIR
from app.retrieval import Retriever
from app.schemas import LANGUAGE_NAMES


def main() -> None:
    llm = get_llm()
    if llm.mode != "live":
        raise SystemExit("No API key in the environment. The cache must come from a real model run.")
    retriever = Retriever.from_dir(CORPUS_DIR)
    CACHE_DIR.mkdir(exist_ok=True)
    samples = json.loads((SAMPLES_DIR / "index.json").read_text(encoding="utf-8"))
    for sample in samples:
        image = (SAMPLES_DIR / f"{sample['id']}.png").read_bytes()
        for language in LANGUAGE_NAMES:
            plan = analyze(llm, retriever, language=language, image=image, media_type="image/png")
            path = CACHE_DIR / f"{sample['id']}.{language}.json"
            path.write_text(plan.model_dump_json(indent=2) + "\n", encoding="utf-8")
            print(f"{path.name}: {plan.verified_count}/{plan.total_count} verified")
    usage, cost = llm.usage, llm.usage.cost_usd(llm.model)
    print(
        f"model={llm.model} calls={usage.calls} input_tokens={usage.input_tokens} "
        f"output_tokens={usage.output_tokens} "
        + (f"estimated_cost_usd={cost:.4f}" if cost is not None else "estimated_cost_usd=unknown model")
    )


if __name__ == "__main__":
    main()
