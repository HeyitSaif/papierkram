"""Test setup: a throw-away brain in a temp dir (set BEFORE papierkram is imported), and a skip marker for tests
that need the local model servers (chat :8080, extract :8081, embeddings :8090)."""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import httpx
import pytest

_TMP = Path(tempfile.mkdtemp(prefix="papierkram-test-"))
os.environ["PAPIERKRAM_BRAIN"] = str(_TMP / "brain")
(_TMP / "brain").mkdir()
(_TMP / "brain" / "INDEX.md").write_text("| Date | Category | Title | File | Digest | Status |\n|---|---|---|---|---|---|\n")

FIXTURES = Path(__file__).resolve().parents[2] / "papierkram-models" / "test"


def _up(url: str) -> bool:
    try:
        return httpx.get(url, timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


MODELS_UP = all(_up(f"http://127.0.0.1:{p}/health") for p in (8080, 8081, 8090))
needs_models = pytest.mark.skipif(not MODELS_UP, reason="model servers on 127.0.0.1:8080/8081/8090 are not running")
needs_fixtures = pytest.mark.skipif(not FIXTURES.exists(), reason=f"fixtures missing: {FIXTURES}")


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    shutil.rmtree(_TMP, ignore_errors=True)
