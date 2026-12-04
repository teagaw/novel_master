"""Tests for the repository relocation gate configuration."""
from pathlib import Path

import pytest

from refactor_snapshots import gates_phase2


def test_backup_root_uses_env(monkeypatch, tmp_path):
    monkeypatch.setenv("NOVEL_MASTER_BACKUP", str(tmp_path))
    assert gates_phase2.backup_root() == tmp_path


def test_backup_root_falls_back_to_machine_path(monkeypatch):
    monkeypatch.delenv("NOVEL_MASTER_BACKUP", raising=False)
    path = gates_phase2.backup_root()
    assert isinstance(path, Path) and path.name == "projects"


def test_status_root_is_repository_root(monkeypatch, tmp_path):
    monkeypatch.setattr(gates_phase2, "ROOT", tmp_path)
    assert gates_phase2.status_root() == tmp_path


def test_readme_uses_new_repository_path():
    text = open("README.md", encoding="utf-8").read().lower()
    assert "just money" not in text
    assert "novel_master" in text
