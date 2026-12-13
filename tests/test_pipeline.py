import json
from datetime import date
from pathlib import Path

import pytest

from app.graph import analyze, quote_is_verbatim
from app.llm import FakeLLM, UnsupportedInFakeMode
from app.retrieval import Retriever, load_corpus
from app.schemas import Fact, Passage, Verification

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 13)


SAMPLE_NAMES = sorted(
    path.name.removesuffix(".expected.json") for path in (ROOT / "samples").glob("*.expected.json")
)


def test_there_are_fifteen_sample_letters_five_per_type():
    types = [
        json.loads((ROOT / "samples" / f"{name}.expected.json").read_text(encoding="utf-8"))["doc_type"]
        for name in SAMPLE_NAMES
    ]
    assert {t: types.count(t) for t in set(types)} == {"stay_expiry": 5, "health_insurance": 5, "fine": 5}


@pytest.mark.parametrize("name", SAMPLE_NAMES)
def test_sample_letters_give_expected_deadline_and_amount(name, retriever, sample_text):
    expected = json.loads((ROOT / "samples" / f"{name}.expected.json").read_text(encoding="utf-8"))
    plan = analyze(FakeLLM(), retriever, text=sample_text(name), today=TODAY)
    assert plan.doc_type == expected["doc_type"]
    assert plan.deadline == expected["deadline"]
    assert plan.amount_krw == expected["amount_krw"]
    assert plan.days_left == (date.fromisoformat(expected["deadline"]) - TODAY).days


def test_supported_step_carries_a_quote_that_exists_in_the_source(retriever, sample_text):
    plan = analyze(FakeLLM(), retriever, text=sample_text("health-insurance"), today=TODAY)
    verified = [s for s in plan.steps if s.status == "verified"]
    assert verified, "the late-fee sentence is in the fixture corpus and should verify"
    for step in verified:
        assert step.evidence.source_url.startswith("https://")
        assert any(quote_is_verbatim(step.evidence.quote_ko, p) for p in retriever.passages)


def test_empty_corpus_marks_everything_unverified(sample_text, tmp_path):
    plan = analyze(FakeLLM(), Retriever.from_dir(tmp_path), text=sample_text("fine-notice"), today=TODAY)
    assert plan.steps and all(s.status == "unverified" and s.evidence is None for s in plan.steps)
    assert plan.verified_count == 0


class InventingLLM(FakeLLM):
    """A model that claims support with a quote that is not in the passage."""

    def verify(self, fact: Fact, passages: list[Passage], letter_title: str = "") -> Verification:
        return Verification(
            fact_id=fact.id, verdict="supported", passage_id=passages[0].id,
            quote_ko="법에 따라 반드시 그렇게 하여야 한다고 명시되어 있습니다.",
        )


def test_invented_quote_is_downgraded_to_unverified(retriever, sample_text):
    plan = analyze(InventingLLM(), retriever, text=sample_text("health-insurance"), today=TODAY)
    assert all(s.status == "unverified" for s in plan.steps)
    assert any(s.quote_rejected for s in plan.steps)


def test_quote_match_ignores_whitespace_only():
    passage = Passage(id="p#0", source_title="t", source_url="https://example.com", checked_at="2026-12-13",
                      text="납부기한까지 납부하지 않으면\n연체금이 가산됩니다.")
    assert quote_is_verbatim("납부하지 않으면 연체금이 가산됩니다.", passage)
    assert not quote_is_verbatim("납부하지 않으면 과태료가 부과됩니다.", passage)
    assert not quote_is_verbatim("연체금", passage)  # too short to count as evidence


def test_quote_may_join_separate_parts_only_if_each_part_is_in_the_source_in_order():
    passage = Passage(
        id="x#0", source_title="t", source_url="https://www.law.go.kr/x", checked_at="2026-12-13",
        text="다음 각 호의 어느 하나에 해당하는 사람은 100만원 이하의 벌금에 처한다.\n1. 여권 휴대 의무를 위반한 사람\n2. 체류지 변경신고 의무를 위반한 사람",
    )
    assert quote_is_verbatim("100만원 이하의 벌금에 처한다. … 2. 체류지 변경신고 의무를 위반한 사람", passage)
    assert not quote_is_verbatim("100만원 이하의 벌금에 처한다. … 3. 지어낸 항목을 위반한 사람", passage)
    assert not quote_is_verbatim("2. 체류지 변경신고 의무를 위반한 사람 … 100만원 이하의 벌금에 처한다.", passage)


def test_corpus_loader_skips_files_without_source_header():
    assert load_corpus(ROOT / "corpus") == [] or all(p.source_url.startswith("https://") for p in load_corpus(ROOT / "corpus"))
    assert not any("README" in p.id for p in load_corpus(ROOT / "corpus"))


def test_fake_mode_reads_bundled_sample_image_but_not_unknown_images():
    llm = FakeLLM()
    letter = llm.read_letter((ROOT / "samples" / "stay-expiry.png").read_bytes(), "image/png")
    assert letter.doc_type == "stay_expiry" and "체류기간" in letter.korean_text
    with pytest.raises(UnsupportedInFakeMode):
        llm.read_letter(b"not a sample", "image/png")


class IssuerLLM(FakeLLM):
    """Adds a sender fact, the way the live model does."""

    def extract(self, letter):
        facts = super().extract(letter)
        facts.facts.insert(0, Fact(id="f0", kind="issuer", statement_ko="국민건강보험공단"))
        return facts


def test_sender_and_contact_lines_are_not_counted_as_checkable(retriever, sample_text):
    plan = analyze(IssuerLLM(), retriever, text=sample_text("health-insurance"), today=TODAY)
    plain = [s for s in plan.steps if s.kind in {"issuer", "contact"}]
    assert {s.kind for s in plain} == {"issuer", "contact"}
    assert all(s.evidence is None for s in plain)
    assert plan.total_count == len(plan.steps) - len(plain)


def test_real_corpus_files_all_carry_a_source_and_load():
    passages = load_corpus(ROOT / "corpus")
    files = [p for p in (ROOT / "corpus").glob("*.md") if p.name != "README.md"]
    assert len(files) >= 19
    assert {p.id.split("#")[0] for p in passages} == {f.stem for f in files}
    assert all(p.source_url.startswith("https://www.law.go.kr/") and p.checked_at for p in passages)


def test_usage_totals_and_cost_estimate():
    from app.llm import Usage

    usage = Usage()
    usage.add(1_000_000, 100_000)
    usage.add(0, 0)
    assert (usage.calls, usage.input_tokens, usage.output_tokens) == (2, 1_000_000, 100_000)
    assert usage.cost_usd("claude-sonnet-5-5") == pytest.approx(3.0)
    assert usage.cost_usd("some-unknown-model") is None
