"""Edge cases for canon.py: audit-extra merging and canon context assembly."""
import json

import canon
import core


def _write(base, relative, data):
    path = base / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _read(base, relative):
    return json.loads((base / relative).read_text(encoding="utf-8"))


def test_apply_audit_extras_empty_is_noop(project):
    canon.apply_audit_extras({})
    canon.apply_audit_extras(None)
    assert not (project / "plot_threads.json").exists()
    assert not (project / "timeline.json").exists()
    assert not (project / "character_knowledge.json").exists()
    assert not (project / "npc_registry.json").exists()


def test_apply_audit_extras_merges_plot_threads_by_id(project):
    _write(project, "plot_threads.json", [
        {"id": "t1", "name": "old"}, {"id": "t2", "name": "keep"}])
    canon.apply_audit_extras({"plot_threads": [
        {"id": "t1", "name": "new"}, {"name": "no id"}]})
    assert _read(project, "plot_threads.json") == [
        {"id": "t1", "name": "new"}, {"id": "t2", "name": "keep"}, {"name": "no id"}]


def test_apply_audit_extras_plot_threads_without_existing_file(project):
    canon.apply_audit_extras({"plot_threads": [{"id": "t1", "name": "new"}]})
    assert json.loads(core.kb_path("plot_threads").read_text(encoding="utf-8")) == [
        {"id": "t1", "name": "new"}]


def test_apply_audit_extras_timeline_replaces_same_scene(project):
    _write(project, "timeline.json", [{"scene": 1, "summary": "one"},
                                     {"scene": 2, "summary": "old"}])
    canon.apply_audit_extras({"timeline_entry": {"scene": 2, "summary": "new"}})
    assert _read(project, "timeline.json") == [{"scene": 1, "summary": "one"},
                                              {"scene": 2, "summary": "new"}]


def test_apply_audit_extras_timeline_appends(project):
    canon.apply_audit_extras({"timeline_entry": {"scene": 3, "summary": "three"}})
    assert json.loads(core.kb_path("timeline").read_text(encoding="utf-8")) == [
        {"scene": 3, "summary": "three"}]


def test_apply_audit_extras_knowledge_creates_and_dedupes(project):
    _write(project, "character_knowledge.json",
           {"c1": {"known": ["a"], "suspected": [], "misconceptions": []}})
    canon.apply_audit_extras({"knowledge_updates": {
        "c1": {"learned": ["a", "b"], "suspected": ["s"]},
        "c2": {"learned": ["x"]}}})
    data = _read(project, "character_knowledge.json")
    assert data["c1"]["known"] == ["a", "b"]
    assert data["c1"]["suspected"] == ["s"]
    assert data["c2"] == {"known": ["x"], "suspected": [], "misconceptions": []}


def test_apply_audit_extras_npc_updates_by_name(project):
    _write(project, "npc_registry.json", {"Bob": {"name": "Bob", "role": "old"}})
    canon.apply_audit_extras({"npc_updates": [
        {"name": "Bob", "role": "new"}, {"role": "nameless"}]})
    assert _read(project, "npc_registry.json") == {"Bob": {"name": "Bob", "role": "new"}}


def test_apply_audit_extras_npc_updates_without_file_name_key(project):
    canon.apply_audit_extras({"npc_updates": [{"name": "Ada", "role": "pilot"}]})
    assert json.loads(core.kb_path("npc_registry").read_text(encoding="utf-8")) == {
        "Ada": {"name": "Ada", "role": "pilot"}}


def test_canon_context_empty_project(project):
    assert canon.canon_context() == ("", [], None, [])


def test_canon_context_reads_lore(project):
    (project / "world_lore.md").write_text("Lore text", encoding="utf-8")
    assert canon.canon_context()[0] == "Lore text"


def test_canon_context_strips_character_secrets(project):
    _write(project, "characters.json", [
        {"id": "c1", "name": "A", "secrets": ["hidden"]},
        {"id": "c2", "name": "B"}])
    assert canon.canon_context()[1] == [{"id": "c1", "name": "A"}, {"id": "c2", "name": "B"}]


def test_canon_context_invalid_characters_json_yields_empty_list(project):
    (project / "characters.json").write_text("{not json", encoding="utf-8")
    assert canon.canon_context()[1] == []


def test_canon_context_reads_state_when_present(project):
    _write(project, "character_state.json", {"c1": {"location": "ship"}})
    assert canon.canon_context()[2] == {"c1": {"location": "ship"}}


def test_canon_context_skips_blank_and_invalid_event_lines(project):
    events = project / "events"
    events.mkdir()
    (events / "event_log.jsonl").write_text(
        '{"event_id": 1}\n\nnot json\n{"event_id": 2}\n', encoding="utf-8")
    assert canon.canon_context()[3] == [{"event_id": 1}, {"event_id": 2}]


def test_canon_context_missing_event_log(project):
    assert canon.canon_context()[3] == []
