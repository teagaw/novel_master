"""Edge cases for generation.py: prompts, reconcile, apply, add_scene."""
import json

import pytest

import core
import events
import generation
import skills


def _scene(project, n=1, text="Edited prose.", snapshot="Original prose.", meta=None):
    d = core.kb_path("scenes")
    d.mkdir(parents=True, exist_ok=True)
    (d / f"scene_{n:02d}.md").write_text(text, encoding="utf-8")
    if snapshot is not None:
        (d / f"scene_{n:02d}_snapshot.md").write_text(snapshot, encoding="utf-8")
    if meta is not None:
        (d / f"scene_{n:02d}_meta.json").write_text(
            meta if isinstance(meta, str) else json.dumps(meta), encoding="utf-8")
    return d


# ---------- prompts ----------

def test_showrunner_prompt_arabic_and_optional_blocks():
    msgs = generation.showrunner_prompt(
        "lore", [{"name": "Ada", "secrets": ["hidden"]}], {"c1": {}}, "history",
        "go", brief="b", feedback="f", npc_registry={"n": {}}, plot_threads=[{"t": 1}],
        timeline=[{"s": 1}], language="ar-eg", genre="fantasy", subgenre="epic",
        skills_block="SKILLS", feedback_constraints="FEEDBACK")
    system, user = msgs[0]["content"], msgs[1]["content"]
    assert "Egyptian Arabic" in system
    assert "hidden" not in system
    assert "GENRE STYLE RULES (fantasy / epic)" not in system  # no genres.json in tmp
    assert "SKILLS" in system and "FEEDBACK" in system
    assert "SCENE BRIEF" in user and "AUTHOR FEEDBACK" in user


def test_showrunner_prompt_includes_writing_directives():
    msgs = generation.showrunner_prompt("", [], {}, "", "go",
                                        writing_directives="POV: first person")
    assert "POV: first person" in msgs[0]["content"]


def test_showrunner_prompt_includes_chat_notes():
    msgs = generation.showrunner_prompt("", [], {}, "", "go", chat_notes="Keep it tense")
    assert "AUTHOR CHAT NOTES" in msgs[0]["content"] and "Keep it tense" in msgs[0]["content"]


def test_showrunner_prompt_omits_empty_chat_notes():
    msgs = generation.showrunner_prompt("", [], {}, "", "go")
    assert "AUTHOR CHAT NOTES" not in msgs[0]["content"]


def test_showrunner_prompt_empty_optional_blocks():
    msgs = generation.showrunner_prompt("", [], {}, "", "go")
    system, user = msgs[0]["content"], msgs[1]["content"]
    assert "LANGUAGE: Write in English." in system
    assert "(none)" in system
    assert "SCENE BRIEF" not in user
    assert "AUTHOR FEEDBACK ON RECENT SCENES" not in user


def test_auditor_prompt_language_notes():
    ar = generation.auditor_prompt("scene", [{"id": "c1", "secrets": ["s"]}], "ar-eg")
    assert "Egyptian Arabic" in ar[0]["content"]
    assert "secrets" not in ar[0]["content"]
    assert "Egyptian Arabic" not in generation.auditor_prompt("s", [])[0]["content"]


def test_reconciler_prompt_truncates():
    msgs = generation.reconciler_prompt("x" * 2000, "y" * 2000,
                                        [{"secrets": ["s"]}], [{"e": 1}] * 20)
    user = msgs[1]["content"]
    assert "x" * 1200 in user and "x" * 1201 not in user
    assert "y" * 1200 in user


# ---------- reconcile_scene ----------

def test_reconcile_missing_files(project):
    assert generation.reconcile_scene(1) is None


def test_reconcile_identical_text_resets_meta(project):
    d = _scene(project, text="Same.", snapshot="Same.", meta={})
    assert generation.reconcile_scene(1) is None
    meta = json.loads((d / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "accepted"
    assert len(meta["hash"]) == 64
    assert (d / "scene_01_snapshot.md").read_text(encoding="utf-8") == "Same."


def test_reconcile_identical_text_bad_meta_is_swallowed(project):
    _scene(project, text="Same.", snapshot="Same.", meta="{bad")
    assert generation.reconcile_scene(1) is None


def test_reconcile_uses_event_log_and_flags_downstream(project):
    d = _scene(project, meta={})
    (d / "scene_02.md").write_text("the storm hits", encoding="utf-8")
    log = core.kb_path("events") / "event_log.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("\nnot json\n" + json.dumps(
        {"event_id": 1, "scene": 1, "summary": "kept"}) + "\n"
        + json.dumps({"event_id": 2, "scene": 9, "summary": "other"}) + "\n",
        encoding="utf-8")
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured["messages"] = messages
        return json.dumps({"summary": "diff", "downstream_entities": ["storm"]})

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(generation.llm, "llm_call", fake_llm)
    try:
        data = generation.reconcile_scene(1)
    finally:
        monkeypatch.undo()
    assert data["summary"] == "diff"
    assert data["scene"] == 1
    assert data["downstream_scenes"] == ["scene_02.md"]
    assert '"kept"' in captured["messages"][1]["content"]


def test_reconcile_falls_back_to_meta_events(project):
    _scene(project, meta={"events": [{"event_id": 5, "scene": 1}]})

    def fake_llm(model, messages, *a, **k):
        assert '"event_id": 5' in messages[1]["content"]
        return json.dumps({"summary": "x"})

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(generation.llm, "llm_call", fake_llm)
    try:
        assert generation.reconcile_scene(1)["summary"] == "x"
    finally:
        monkeypatch.undo()


def test_reconcile_llm_error_returns_error(project):
    _scene(project, meta={})

    def boom(*a, **k):
        raise RuntimeError("offline")

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(generation.llm, "llm_call", boom)
    try:
        assert generation.reconcile_scene(1) == {"error": "offline"}
    finally:
        monkeypatch.undo()


# ---------- apply_reconciliation ----------

def test_apply_reconciliation_updates_scene_and_meta(project):
    d = _scene(project, text="new text", meta={"status": "dirty"})
    result = generation.apply_reconciliation([], scene=1)
    assert result["rebuilt"] is True
    assert result["applied"] == 0
    assert result["flagged_scenes"] == []
    meta = json.loads((d / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "reconciled"
    assert (d / "scene_01_snapshot.md").read_text(encoding="utf-8") == "new text"


def test_apply_reconciliation_bad_meta_is_swallowed(project):
    _scene(project, meta="{bad")
    assert generation.apply_reconciliation([], scene=1)["rebuilt"] is True


def test_apply_reconciliation_flags_entities(project):
    d = _scene(project, meta={})
    (d / "scene_02.md").write_text("stormy weather", encoding="utf-8")
    result = generation.apply_reconciliation(
        [{"accepted": True, "op": "add", "description": "x",
          "downstream_entities": ["storm"]}], scene=1)
    assert result["applied"] == 1
    assert result["flagged_scenes"] == ["scene_02.md"]


# ---------- apply_scene_audit ----------

def test_apply_scene_audit_appends_events_and_rebuilds_state(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    audit = {"events": [{"type": "action", "summary": "Ada finds a key",
                         "state_updates": {"c1": {"inventory_add": ["key"]}}}]}
    state = generation.apply_scene_audit(1, audit)
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert log[0]["scene"] == 1
    assert log[0]["state_updates"]["c1"]["inventory_add"] == ["key"]
    assert state["c1"]["inventory"] == ["key"]
    persisted = json.loads(core.kb_path("state").read_text(encoding="utf-8"))
    assert persisted["c1"]["inventory"] == ["key"]


def test_apply_scene_audit_replace_nullifies_old_events(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    events.append_event({"event_id": 1, "scene": 1, "type": "action", "summary": "old",
                         "state_updates": {"c1": {"inventory_add": ["old"]}}})
    events.append_event({"event_id": 2, "scene": 2, "type": "action", "summary": "other",
                         "state_updates": {"c1": {"inventory_add": ["other"]}}})
    state = generation.apply_scene_audit(
        1, {"events": [{"type": "action", "summary": "new",
                        "state_updates": {"c1": {"inventory_add": ["new"]}}}]}, replace=True)
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(e["type"] == "retcon" and e["nullifies_event_id"] == 1 for e in log)
    assert not any(e["type"] == "retcon" and e["nullifies_event_id"] == 2 for e in log)
    assert "old" not in state["c1"]["inventory"]
    assert "new" in state["c1"]["inventory"]
    assert "other" in state["c1"]["inventory"]
    persisted = json.loads(core.kb_path("state").read_text(encoding="utf-8"))
    assert persisted["c1"]["inventory"] == state["c1"]["inventory"]


def test_apply_scene_audit_scene_level_updates_survive_rebuild(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    state = generation.apply_scene_audit(1, {"state_updates": {"c1": {"location": "tower"}}})
    assert state["c1"]["location"] == "tower"
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    synthetic = [e for e in log if e["type"] == "state"]
    assert len(synthetic) == 1
    assert synthetic[0]["summary"] == "state updates"
    assert generation.rebuild_state_from_events()["c1"]["location"] == "tower"
    assert json.loads(core.kb_path("state").read_text(encoding="utf-8"))["c1"]["location"] == "tower"


def test_apply_scene_audit_event_none_state_updates_uses_scene_level(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    audit = {"events": [{"type": "action", "summary": "moves", "state_updates": None}],
             "state_updates": {"c1": {"location": "tower"}}}
    generation.apply_scene_audit(1, audit)
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(log) == 1
    assert log[0]["state_updates"]["c1"]["location"] == "tower"
    assert generation.rebuild_state_from_events()["c1"]["location"] == "tower"


def test_apply_scene_audit_state_survives_extras_failure(project, monkeypatch):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")

    def boom(audit):
        raise RuntimeError("extras failed")

    monkeypatch.setattr(generation, "apply_audit_extras", boom)
    audit = {"events": [{"type": "action", "summary": "Ada finds a key",
                         "state_updates": {"c1": {"inventory_add": ["key"]}}}]}
    with pytest.raises(RuntimeError, match="extras failed"):
        generation.apply_scene_audit(1, audit)
    persisted = json.loads(core.kb_path("state").read_text(encoding="utf-8"))
    assert persisted["c1"]["inventory"] == ["key"]


# ---------- add_scene ----------

def test_add_scene_empty_text(project):
    assert generation.add_scene("   ") == {"ok": False, "error": "Empty text"}


def test_add_scene_plain(project, monkeypatch):
    monkeypatch.setattr(generation.llm, "llm_call", lambda *a, **k: json.dumps({"events": []}))
    result = generation.add_scene("Prose.")
    assert result == {"ok": True, "scene": 1, "text": "Prose.", "choices": [], "audit": None}
    assert (core.kb_path("scenes") / "scene_01.md").read_text(encoding="utf-8") == "Prose."


def test_add_scene_audits_final_text(project, monkeypatch):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    monkeypatch.setattr(generation.llm, "llm_call",
                        lambda *a, **k: json.dumps({"events": [{"type": "action", "summary": "Ada arrives",
                                                                 "state_updates": {"c1": {"location": "gate"}}}]}))
    result = generation.add_scene("Prose.")
    assert result["audit"]["events"][0]["summary"] == "Ada arrives"
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["events"][0]["summary"] == "Ada arrives"


def test_add_scene_auditor_failure_is_non_fatal(project, monkeypatch):
    monkeypatch.setattr(generation.llm, "llm_call", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    result = generation.add_scene("Prose.")
    assert result["ok"] is True and result["audit"] is None


def _prose_or_audit(model, messages, *a, **k):
    if k.get("json_mode"):
        return json.dumps({"events": []})
    return "SCENE:\nImproved.\n\nCHOICES:\n1. Go"


def test_add_scene_improve_injects_skills(project, monkeypatch):
    skills.save_skill("style.md", "Style", "always", True, "Keep spatial clarity.")
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured.setdefault("messages", messages)
        return _prose_or_audit(model, messages, *a, **k)

    monkeypatch.setattr(generation.llm, "llm_call", fake_llm)
    generation.add_scene("draft", improve=True)
    assert "Keep spatial clarity." in captured["messages"][0]["content"]


def test_add_scene_improve_passes_feedback_as_constraints(project, monkeypatch):
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured.setdefault("messages", messages)
        return _prose_or_audit(model, messages, *a, **k)

    monkeypatch.setattr(generation.llm, "llm_call", fake_llm)
    monkeypatch.setattr(generation, "recent_feedback", lambda n=5: "FEEDBACK_MARKER")
    generation.add_scene("draft", improve=True)
    assert "FEEDBACK CONSTRAINTS" in captured["messages"][0]["content"]


def test_add_scene_improve_passes_writing_directives(project, monkeypatch):
    (project / "project_config.json").write_text(
        json.dumps({"pov": "first person"}), encoding="utf-8")
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured.setdefault("messages", messages)
        return _prose_or_audit(model, messages, *a, **k)

    monkeypatch.setattr(generation.llm, "llm_call", fake_llm)
    generation.add_scene("draft", improve=True)
    assert "POV: first person" in captured["messages"][0]["content"]


def test_add_scene_improve_with_direction(project):
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured.setdefault("messages", messages)
        return _prose_or_audit(model, messages, *a, **k)

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(generation.llm, "llm_call", fake_llm)
    try:
        result = generation.add_scene("draft", improve=True, direction="Add rain")
    finally:
        monkeypatch.undo()
    assert result["text"] == "Improved."
    assert result["choices"] == ["Go"]
    assert "Add rain" in captured["messages"][1]["content"]
