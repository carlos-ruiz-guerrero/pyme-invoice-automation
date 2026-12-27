import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from invoice_automation import storage  # noqa: E402
from invoice_automation.config import Settings  # noqa: E402

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "sample" / "invoices"


@pytest.fixture
def settings(tmp_path):
    return Settings(data_dir=tmp_path, llm_provider="none")


@pytest.fixture
def conn():
    c = storage.connect(":memory:")
    yield c
    c.close()
