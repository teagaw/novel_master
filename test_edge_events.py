"""Edge cases for events.py: event ids, append, fact support, proposals."""
import json

import core
import events


def _log(project):
    path = core.kb_path("events") / "event_log.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


# ---------- next_event_id ----------

def test_next_event_id_missing_log(project):
    assert events.next_event_id() == 1


def test_next_event_id_skips_blank_and_invalid_lines(project):
    path = _log(project)
    path.write_text('\n{"event_id": 4}\nnot json\n{"event_id": "bad"}\n\n',
                    encoding="utf-8")
    assert events.next_event_id() == 5


# ---------- append_event ----------

def test_append_event_creates_log_and_appends(project):
    events.append_event({"event_id": 1, "summary": "one"})
    events.append_event({"event_id": 2, "summary": "two"})
    lines = _log(project).read_text(encoding="utf-8").splitlines()
    assert [json.loads(l)["summary"] for l in lines] == ["one", "two"]


# ---------- find_fact_support ----------

def test_find_fact_support_missing_log(project):
    assert events.find_fact_support("dragon") == []


def test_find_fact_support_filters_and_marks(project):
    path = _log(project)
    path.write_text("\n".join([
        "",
        "not json",
        json.dumps({"event_id": 1, "scene": 2, "type": "action",
                    "summary": "The Dragon arrives"}),
        json.dumps({"event_id": 2, "scene": 0, "type": "action",
                    "summary": "dragon lore"}),
        json.dumps({"event_id": 3, "scene": 3, "type": "retcon",
                    "summary": "dragon undone", "nullifies_event_id": 2}),
        json.dumps({"event_id": 4, "scene": None, "type": "action",
                    "summary": "nothing"}),
    ]) + "\n", encoding="utf-8")
    results = events.find_fact_support("dragon")
    assert [r["event_id"] for r in results] == [1, 2]
    assert results[0]["source_scene_file"] == "scene_02.md"
    assert results[0]["nullified"] is False
    assert results[1]["source_scene_file"] is None
    assert results[1]["nullified"] is True


# ---------- _nullified_ids ----------

def test_nullified_ids_missing_log(project):
    assert events._nullified_ids() == set()


def test_nullified_ids_skips_bad_lines(project):
    path = _log(project)
    path.write_text('\nnot json\n{"type": "retcon"}\n'
                    '{"type": "retcon", "nullifies_event_id": 7}\n',
                    encoding="utf-8")
    assert events._nullified_ids() == {7}


# ---------- apply_proposals ----------

def test_apply_proposals_skips_bad_existing_lines(project):
    path = _log(project)
    path.write_text('\n{"event_id": 1}\nbad\n{"event_id": "x"}\n', encoding="utf-8")
    assert events.apply_proposals([]) == 0


def test_apply_proposals_nullify_add_and_rejects(project):
    path = _log(project)
    path.write_text('{"event_id": 1}\n', encoding="utf-8")
    applied = events.apply_proposals([
        {"op": "nullify", "target_event_id": 1, "scene": 2, "description": "undo"},
        {"op": "modify", "target_event_id": 99, "scene": 2},
        {"op": "remove"},
        {"op": "add", "scene": 3, "description": "new fact"},
        {"op": "unknown", "target_event_id": 1},
    ])
    assert applied == 2
    records = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]
    assert len(records) == 3
    retcon, added = records[1], records[2]
    assert retcon["type"] == "retcon"
    assert retcon["nullifies_event_id"] == 1
    assert retcon["summary"] == "undo"
    assert retcon["reason"] == "author_edit"
    assert added["type"] == "action"
    assert added["summary"] == "new fact"
    assert added["event_id"] == 3
