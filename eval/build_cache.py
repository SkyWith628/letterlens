"""Save real model answers for the sample letters shown in the app, in every language.

    python -m eval.build_cache

    python -m eval.build_cache fine-notice     # only the named samples

Needs ANTHROPIC_API_KEY. Each sample is read, extracted and verified once, and only the plan is
written again per language, so the Verified labels are the same in every language (about 6 model
calls per sample plus one per language). The saved files in cache/ let the public demo show
real, translated answers for the samples without calling the model again.
"""
from __future__ import annotations

import json
import sys

from app.graph import CORPUS_DIR, analyze
from app.llm import SAMPLES_DIR, get_llm
from app.main import CACHE_DIR
from app.retrieval import Retriever
from app.schemas import LANGUAGE_NAMES


class OncePerLetter:
    """Passes calls to the model, but reads, extracts and verifies a letter only once."""

    def __init__(self, llm) -> None:
        self._llm, self._memo = llm, {}
        self.mode, self.model, self.usage = llm.mode, llm.model, llm.usage

    def _once(self, key, call):
        if key not in self._memo:
            self._memo[key] = call()
        return self._memo[key].model_copy(deep=True)

    def read_letter(self, image, media_type):
        return self._once("read", lambda: self._llm.read_letter(image, media_type))

    def extract(self, letter):
        return self._once("extract", lambda: self._llm.extract(letter))

    def verify(self, fact, passages, letter_title=""):
        return self._once(("verify", fact.id), lambda: self._llm.verify(fact, passages, letter_title))

    def write_plan(self, facts, verifications, language):
        return self._llm.write_plan(facts, verifications, language)


def main() -> None:
    llm = get_llm()
    if llm.mode != "live":
        raise SystemExit("No API key in the environment. The cache must come from a real model run.")
    retriever = Retriever.from_dir(CORPUS_DIR)
    CACHE_DIR.mkdir(exist_ok=True)
    samples = json.loads((SAMPLES_DIR / "index.json").read_text(encoding="utf-8"))
    wanted = set(sys.argv[1:])
    for sample in samples:
        if wanted and sample["id"] not in wanted:
            continue
        image = (SAMPLES_DIR / f"{sample['id']}.png").read_bytes()
        once = OncePerLetter(llm)
        for language in LANGUAGE_NAMES:
            plan = analyze(once, retriever, language=language, image=image, media_type="image/png")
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
