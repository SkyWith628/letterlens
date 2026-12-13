import os
from pathlib import Path

import pytest

os.environ["LETTERLENS_FAKE"] = "1"

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_CORPUS = Path(__file__).parent / "fixtures" / "corpus"


@pytest.fixture
def retriever():
    from app.retrieval import Retriever

    return Retriever.from_dir(FIXTURE_CORPUS)


@pytest.fixture
def sample_text():
    return lambda name: (ROOT / "samples" / f"{name}.txt").read_text(encoding="utf-8")
