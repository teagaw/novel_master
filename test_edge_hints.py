"""Edge cases for hints.py: hint ledger CRUD and stale-hint audit."""
import json

import hints


def _write(base, data):
    (base / "hints.json").write_text(json.dumps(data), encoding="utf-8")


def _scenes(base, count):
    for n in range(1, count + 1):
        (base / "scenes" / f"scene_{n:02d}.md").write_text("x", encoding="utf-8")


def test_list_hints_missing_file(project):
    assert hints.list_hints() == []


def test_list_hints_reads_file(project):
    _write(project, [{"id": "h1", "status": "open"}])
    assert hints.list_hints() == [{"id": "h1", "status": "open"}]


def test_save_hint_creates_entry_with_defaults(project):
    entry = hints.save_hint("h1", "surface", "truth")
    assert entry == {"id": "h1", "status": "open", "resolved_in": None,
                     "surface": "surface", "truth": "truth", "planted_in": 0}
    assert hints.list_hints() == [entry]


def test_save_hint_updates_existing_without_resetting_status(project):
    _write(project, [{"id": "h1", "status": "resolved", "resolved_in": 4,
                      "surface": "old", "truth": "old", "planted_in": 1}])
    entry = hints.save_hint("h1", "new surface", "new truth", planted_in=3)
    assert entry["status"] == "resolved"
    assert entry["resolved_in"] == 4
    assert entry["surface"] == "new surface"
    assert entry["truth"] == "new truth"
    assert entry["planted_in"] == 3


def test_delete_hint_missing_returns_false(project):
    _write(project, [{"id": "h1"}])
    assert hints.delete_hint("missing") is False
    assert hints.list_hints() == [{"id": "h1"}]


def test_delete_hint_removes_only_target(project):
    _write(project, [{"id": "h1"}, {"id": "h2"}])
    assert hints.delete_hint("h1") is True
    assert hints.list_hints() == [{"id": "h2"}]


def test_resolve_hint_missing_returns_false(project):
    assert hints.resolve_hint("missing", 3) is False


def test_resolve_hint_sets_status_and_scene(project):
    _write(project, [{"id": "h1", "status": "open", "resolved_in": None}])
    assert hints.resolve_hint("h1", 9) is True
    assert hints.list_hints()[0] == {"id": "h1", "status": "resolved", "resolved_in": 9}


def test_hint_audit_empty(project):
    assert hints.hint_audit() == []


def test_hint_audit_flags_stale_open_hint(project):
    _scenes(project, 6)
    _write(project, [{"id": "h1", "status": "open", "planted_in": 0}])
    assert hints.hint_audit() == [{"id": "h1", "issue": "unresolved since scene 0"}]


def test_hint_audit_ignores_recent_open_hint(project):
    _scenes(project, 6)
    _write(project, [{"id": "h1", "status": "open", "planted_in": 2}])
    assert hints.hint_audit() == []


def test_hint_audit_ignores_resolved_hint(project):
    _scenes(project, 6)
    _write(project, [{"id": "h1", "status": "resolved", "planted_in": 0}])
    assert hints.hint_audit() == []


def test_hint_audit_defaults_missing_planted_in_to_zero(project):
    _scenes(project, 6)
    _write(project, [{"id": "h1", "status": "open"}])
    assert hints.hint_audit() == [{"id": "h1", "issue": "unresolved since scene 0"}]


def test_hint_audit_missing_id_falls_back_to_empty_string(project):
    _scenes(project, 6)
    _write(project, [{"status": "open", "planted_in": 0}])
    assert hints.hint_audit() == [{"id": "", "issue": "unresolved since scene 0"}]
