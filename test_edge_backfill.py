"""Edge cases for backfill_events.py: idempotent event-id migration."""
import json

import backfill_events
import core


def _run(project, monkeypatch, content=None, next_id=1):
    path = core.kb_path("events") / "event_log.jsonl"
    if content is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(backfill_events, "LOG", path)
    monkeypatch.setattr(backfill_events.studio, "next_event_id", lambda: next_id)
    backfill_events.main()
    return path


def test_backfill_missing_log(project, monkeypatch, capsys):
    _run(project, monkeypatch)
    assert "No event log found." in capsys.readouterr().out


def test_backfill_assigns_ids_and_defaults(project, monkeypatch, capsys):
    path = _run(project, monkeypatch, content=(
        '\n{"summary": "one"}\nnot json\n{"event_id": 3, "summary": "two"}\n'),
        next_id=1)
    records = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]
    assert [r["event_id"] for r in records] == [4, 3]
    assert all(r["nullifies_event_id"] is None for r in records)
    assert all(r["state_updates"] == {} for r in records)
    out = capsys.readouterr().out
    assert "Skipping malformed line" in out
    assert "Backfilled 1 record(s). Total records: 2." in out


def test_backfill_preserves_state_updates_and_is_idempotent(project, monkeypatch):
    path = _run(project, monkeypatch, content=json.dumps(
        {"event_id": 1, "state_updates": {"c1": {"location": "x"}}}) + "\n")
    before = path.read_text(encoding="utf-8")
    _run(project, monkeypatch, next_id=99)
    assert path.read_text(encoding="utf-8") == before


def test_backfill_empty_log_writes_empty_file(project, monkeypatch):
    path = _run(project, monkeypatch, content="\n\n")
    assert path.read_text(encoding="utf-8") == ""
