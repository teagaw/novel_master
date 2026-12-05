"""Edge cases for state.py: rebuild skips bad lines and retcons."""
import json

import core
import state


def _log(project, content):
    path = core.kb_path("events") / "event_log.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def test_rebuild_without_log(project):
    assert state.rebuild_state_from_events() == {}


def test_rebuild_seeds_from_characters(project):
    (project / "characters.json").write_text(
        json.dumps([{"id": "c1"}]), encoding="utf-8")
    result = state.rebuild_state_from_events()
    assert result["c1"]["status"] == "alive"


def test_rebuild_skips_blank_and_invalid_lines(project):
    _log(project, '\nnot json\n{"event_id": 1, "state_updates": '
                  '{"c1": {"location": "deck"}}}\n')
    assert state.rebuild_state_from_events()["c1"]["location"] == "deck"


def test_rebuild_skips_nullified_and_retcon_events(project):
    _log(project, "\n".join([
        json.dumps({"event_id": 1, "state_updates": {"c1": {"location": "a"}}}),
        json.dumps({"event_id": 2, "state_updates": {"c1": {"location": "b"}}}),
        json.dumps({"event_id": 3, "type": "retcon", "nullifies_event_id": 2}),
        json.dumps({"event_id": 4, "state_updates": {"c1": {"status": "hurt"}}}),
    ]) + "\n")
    result = state.rebuild_state_from_events()
    assert result["c1"]["location"] == "a"
    assert result["c1"]["status"] == "hurt"
