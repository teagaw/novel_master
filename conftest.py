"""Shared fixture: pin core.BASE to a tmp project so no test touches real data."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import core


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    (tmp_path / "scenes").mkdir()
    (tmp_path / "usage_log.jsonl").touch()
    return tmp_path
