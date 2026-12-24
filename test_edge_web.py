"""Edge cases for web_ui.py: every GET/POST route and the SSE generator.

The handler is instantiated without a socket, so no server or port is used.
"""
import io
import json

import pytest

import chat
import core
import events
import studio
import web_ui


def _handler(monkeypatch, path, body=None, raw=None, length=None):
    h = object.__new__(web_ui.Handler)
    h.path = path
    payload = raw if raw is not None else (json.dumps(body).encode("utf-8") if body is not None else b"")
    h.headers = {"Content-Length": str(len(payload) if length is None else length)}
    h.rfile = io.BytesIO(payload)
    h.wfile = io.BytesIO()
    h.status = None
    h.sent = []
    monkeypatch.setattr(h, "send_response", lambda code: setattr(h, "status", code))
    monkeypatch.setattr(h, "send_header", lambda k, v: h.sent.append((k, v)))
    monkeypatch.setattr(h, "end_headers", lambda: None)
    return h


def _get(monkeypatch, path):
    h = _handler(monkeypatch, path)
    h.do_GET()
    return h, _decode(h)


def _post(monkeypatch, path, body=None, raw=None, length=None):
    h = _handler(monkeypatch, path, body=body, raw=raw, length=length)
    h.do_POST()
    return h, _decode(h)


def _decode(h):
    ctype = dict(h.sent).get("Content-Type", "")
    data = h.wfile.getvalue()
    if "application/json" in ctype:
        return json.loads(data)
    return data


# ---------- GET routes ----------

def test_get_root_and_index_serve_html(monkeypatch):
    for path in ("/", "/index.html"):
        h, body = _get(monkeypatch, path)
        assert h.status == 200
        assert b"<" in body and len(body) > 100


def test_get_unknown_path(monkeypatch):
    h, body = _get(monkeypatch, "/nope")
    assert h.status == 404
    assert body == b"not found"


def test_get_status_empty_project(project, monkeypatch):
    h, data = _get(monkeypatch, "/api/status")
    assert h.status == 200
    assert data["scene_count"] == 0
    assert data["current_scene"] == 0
    assert data["last_status"] == "accepted"
    assert data["scenes"] == []
    assert data["project"] == "default"


def test_get_status_with_scene_and_meta(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("one", encoding="utf-8")
    (project / "scenes" / "scene_02.md").write_text("two", encoding="utf-8")
    (project / "scenes" / "scene_02_meta.json").write_text('{"status": "dirty"}', encoding="utf-8")
    _, data = _get(monkeypatch, "/api/status")
    assert data["scene_count"] == 2
    assert data["current_scene"] == 2
    assert data["last_status"] == "dirty"


def test_get_status_invalid_last_meta_keeps_default(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("one", encoding="utf-8")
    (project / "scenes" / "scene_01_meta.json").write_text("{bad", encoding="utf-8")
    _, data = _get(monkeypatch, "/api/status")
    assert data["last_status"] == "accepted"


def test_get_status_strips_character_secrets(project, monkeypatch):
    (project / "characters.json").write_text(
        json.dumps([{"id": "c1", "secrets": ["x"]}]), encoding="utf-8")
    _, data = _get(monkeypatch, "/api/status")
    assert data["characters"] == [{"id": "c1"}]


def test_get_usage_route(monkeypatch):
    monkeypatch.setattr(web_ui.llm, "usage_summary", lambda: {"calls": 1})
    h, data = _get(monkeypatch, "/api/usage")
    assert h.status == 200 and data == {"calls": 1}


def test_get_lore_missing_and_present(project, monkeypatch):
    _, data = _get(monkeypatch, "/api/lore")
    assert data == {"content": ""}
    (project / "world_lore.md").write_text("lore", encoding="utf-8")
    _, data = _get(monkeypatch, "/api/lore")
    assert data == {"content": "lore"}


def test_get_characters_missing_and_present(project, monkeypatch):
    _, data = _get(monkeypatch, "/api/characters")
    assert data == {"content": "[]"}
    (project / "characters.json").write_text("[]", encoding="utf-8")
    _, data = _get(monkeypatch, "/api/characters")
    assert data == {"content": "[]"}


def test_get_projects(project, monkeypatch):
    _, data = _get(monkeypatch, "/api/projects")
    assert data == {"projects": [], "active": "default"}


def test_get_skills_and_hints(project, monkeypatch):
    _, data = _get(monkeypatch, "/api/skills")
    assert data == {"skills": []}
    _, data = _get(monkeypatch, "/api/hints")
    assert data == {"hints": []}
    _, data = _get(monkeypatch, "/api/hint_audit")
    assert data == {"issues": []}


def test_get_extension_options(project, monkeypatch):
    _, data = _get(monkeypatch, "/api/extension_options")
    assert {"improve_options", "dimensions", "error"} == set(data)


def test_get_structure(project, monkeypatch):
    _, data = _get(monkeypatch, "/api/structure")
    assert data["structure"]["active_chapter"] == "c1"


def test_get_chat_requires_positive_scene(monkeypatch):
    for path in ("/api/chat", "/api/chat?scene=0", "/api/chat?scene=-1", "/api/chat?scene=x"):
        h, data = _get(monkeypatch, path)
        assert h.status == 400
        assert data == {"error": "invalid scene number"}


def test_get_chat_returns_messages(project, monkeypatch):
    (project / "scenes" / "scene_02_chat.jsonl").write_text(
        '{"role": "user"}\n', encoding="utf-8")
    h, data = _get(monkeypatch, "/api/chat?scene=2")
    assert h.status == 200
    assert data == {"messages": [{"role": "user"}]}


def test_get_analysis_missing_and_present(project, monkeypatch):
    h, data = _get(monkeypatch, "/api/analysis/1")
    assert h.status == 200 and data == {"ok": False}
    (project / "scenes" / "scene_01.md").write_text("x", encoding="utf-8")
    (project / "scenes" / "scene_01_meta.json").write_text(
        json.dumps({"analysis": {"overall_rating": 8, "dimensions": {"pacing": 8},
                                  "scene": 1, "level": "developmental"}}), encoding="utf-8")
    h, data = _get(monkeypatch, "/api/analysis/1")
    assert h.status == 200 and data["overall_rating"] == 8


def test_get_genres(monkeypatch):
    h, data = _get(monkeypatch, "/api/genres")
    assert h.status == 200 and isinstance(data, dict)


def test_get_branches(project, monkeypatch):
    h, data = _get(monkeypatch, "/api/branches")
    assert h.status == 200
    assert data == {"branches": ["main"], "current": "main"}


def test_get_detect_edits(project, monkeypatch):
    h, data = _get(monkeypatch, "/api/detect_edits")
    assert data == {"dirty": []}


def test_get_scene_missing_and_present(project, monkeypatch):
    h, data = _get(monkeypatch, "/api/scene/1")
    assert h.status == 404 and data == {"error": "not found"}
    (project / "scenes" / "scene_01.md").write_text("prose", encoding="utf-8")
    (project / "scenes" / "scene_01_meta.json").write_text('{"choices": ["A"]}', encoding="utf-8")
    h, data = _get(monkeypatch, "/api/scene/1")
    assert h.status == 200
    assert data == {"number": 1, "scene": "prose", "choices": ["A"]}


def test_get_scene_invalid_meta_yields_no_choices(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("prose", encoding="utf-8")
    (project / "scenes" / "scene_01_meta.json").write_text("{bad", encoding="utf-8")
    _, data = _get(monkeypatch, "/api/scene/1")
    assert data["choices"] == []


# ---------- POST envelope ----------

def test_post_rejects_oversized_body(monkeypatch):
    h, data = _post(monkeypatch, "/api/save_skill", body={}, length=2_000_001)
    assert h.status == 413
    assert data == {"error": "request body too large"}


def test_post_rejects_negative_length(monkeypatch):
    h, data = _post(monkeypatch, "/api/save_skill", body={}, length=-1)
    assert h.status == 413


@pytest.mark.parametrize("raw", [b"not json", b"[]", b"123"])
def test_post_invalid_or_non_dict_body_becomes_empty(monkeypatch, raw):
    h, data = _post(monkeypatch, "/api/save_skill", raw=raw)
    assert h.status == 400
    assert data == {"error": "filename required"}


def test_post_empty_body(monkeypatch):
    h, data = _post(monkeypatch, "/api/save_skill", length=0)
    assert h.status == 400


def test_post_unknown_path(monkeypatch):
    h, body = _post(monkeypatch, "/api/nope", body={})
    assert h.status == 404 and body == b"not found"


# ---------- skills ----------

def test_save_skill_requires_filename(monkeypatch):
    for filename in ("", "   ", 3, None):
        h, data = _post(monkeypatch, "/api/save_skill", body={"filename": filename})
        assert h.status == 400 and data == {"error": "filename required"}


def test_save_skill_adds_extension_and_defaults_name(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/save_skill", body={"filename": "voice"})
    assert h.status == 200 and data == {"ok": True}
    path = core.kb_path("skills") / "voice.md"
    text = path.read_text(encoding="utf-8")
    assert "name: voice" in text
    assert "active: true" in text


def test_save_skill_coerces_fields(project, monkeypatch):
    h, _ = _post(monkeypatch, "/api/save_skill",
                 body={"filename": "s.md", "name": "S", "trigger": "t",
                       "active": 0, "body": 7})
    assert h.status == 200
    text = (core.kb_path("skills") / "s.md").read_text(encoding="utf-8")
    assert "active: false" in text
    assert "name: S" in text


def test_delete_skill_missing_and_success(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/delete_skill", body={"filename": "no.md"})
    assert h.status == 400 and data == {"error": "skill not found"}
    core.kb_path("skills").mkdir(parents=True)
    (core.kb_path("skills") / "s.md").write_text("x", encoding="utf-8")
    h, data = _post(monkeypatch, "/api/delete_skill", body={"filename": "s.md"})
    assert h.status == 200 and data == {"ok": True}


def test_delete_skill_exception_is_500(project, monkeypatch):
    monkeypatch.setattr(studio, "delete_skill", lambda name: (_ for _ in ()).throw(RuntimeError("boom")))
    h, data = _post(monkeypatch, "/api/delete_skill", body={"filename": "s.md"})
    assert h.status == 500 and data == {"error": "boom"}


def test_create_style_validation(monkeypatch):
    for body in ({}, {"name": "  "}, {"name": 3}):
        h, data = _post(monkeypatch, "/api/create_style", body=body)
        assert h.status == 400 and data == {"error": "name required"}
    h, data = _post(monkeypatch, "/api/create_style", body={"name": "n", "samples": "x"})
    assert h.status == 400 and data == {"error": "at least one sample required"}
    h, data = _post(monkeypatch, "/api/create_style",
                    body={"name": "n", "samples": ["", 3, "  "]})
    assert h.status == 400 and data == {"error": "at least one sample required"}


def test_create_style_empty_result_is_500(project, monkeypatch):
    monkeypatch.setattr(studio, "create_style_from_samples", lambda name, samples: "")
    h, data = _post(monkeypatch, "/api/create_style", body={"name": "n", "samples": ["a"]})
    assert h.status == 500 and data == {"error": "style generation failed"}


def test_create_style_exception_is_500(project, monkeypatch):
    monkeypatch.setattr(studio, "create_style_from_samples",
                        lambda name, samples: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/create_style", body={"name": "n", "samples": ["a"]})
    assert h.status == 500 and data == {"error": "bad"}


def test_create_style_success(project, monkeypatch):
    monkeypatch.setattr(studio, "create_style_from_samples", lambda name, samples: "body")
    h, data = _post(monkeypatch, "/api/create_style", body={"name": "n", "samples": ["a"]})
    assert h.status == 200 and data == {"ok": True, "body": "body"}


# ---------- hints ----------

def test_save_hint_requires_id(monkeypatch):
    for hint_id in ("", "  ", 3):
        h, data = _post(monkeypatch, "/api/save_hint", body={"id": hint_id})
        assert h.status == 400 and data == {"error": "id required"}


def test_save_hint_coerces_planted_in_and_strings(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/save_hint",
                    body={"id": "h1", "surface": 3, "truth": None, "planted_in": "4"})
    assert h.status == 200
    assert data["hint"]["planted_in"] == 4
    h, data = _post(monkeypatch, "/api/save_hint",
                    body={"id": "h2", "planted_in": "bad"})
    assert data["hint"]["planted_in"] == 0


def test_save_hint_exception_is_500(project, monkeypatch):
    monkeypatch.setattr(studio, "save_hint", lambda *a: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/save_hint", body={"id": "h"})
    assert h.status == 500 and data == {"error": "bad"}


def test_delete_hint_missing_and_success(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/delete_hint", body={"id": "missing"})
    assert h.status == 400 and data == {"error": "hint not found"}
    _post(monkeypatch, "/api/save_hint", body={"id": "h1"})
    h, data = _post(monkeypatch, "/api/delete_hint", body={"id": "h1"})
    assert h.status == 200 and data == {"ok": True}


def test_resolve_hint_validation(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/resolve_hint", body={"id": 3, "resolved_in": 1})
    assert h.status == 400 and data == {"error": "invalid params"}
    h, data = _post(monkeypatch, "/api/resolve_hint", body={"id": "h", "resolved_in": "1"})
    assert h.status == 400
    h, data = _post(monkeypatch, "/api/resolve_hint", body={"id": "missing", "resolved_in": 1})
    assert h.status == 404 and data == {"error": "hint not found"}
    _post(monkeypatch, "/api/save_hint", body={"id": "h1"})
    h, data = _post(monkeypatch, "/api/resolve_hint", body={"id": "h1", "resolved_in": 2})
    assert h.status == 200 and data == {"ok": True}


# ---------- scenes / analysis / chat ----------

def test_delete_scene_validation_and_outcomes(project, monkeypatch):
    for scene in (0, -1, "1", None):
        h, data = _post(monkeypatch, "/api/delete_scene", body={"scene": scene})
        assert h.status == 400 and data == {"error": "invalid scene number"}
    h, data = _post(monkeypatch, "/api/delete_scene", body={"scene": 9})
    assert h.status == 404 and data == {"error": "scene not found"}
    (project / "scenes" / "scene_01.md").write_text("x", encoding="utf-8")
    h, data = _post(monkeypatch, "/api/delete_scene", body={"scene": 1})
    assert h.status == 200 and data == {"ok": True}


def test_delete_scene_exception_is_500(project, monkeypatch):
    monkeypatch.setattr(studio, "delete_scene", lambda n: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/delete_scene", body={"scene": 1})
    assert h.status == 500 and data == {"error": "bad"}


def test_analyze_scene_validation_and_outcomes(project, monkeypatch):
    for scene in (0, "1", None):
        h, data = _post(monkeypatch, "/api/analyze_scene", body={"scene": scene})
        assert h.status == 400 and data == {"error": "invalid scene number"}
    monkeypatch.setattr(studio, "analyze_scene", lambda n, level="developmental": None)
    h, data = _post(monkeypatch, "/api/analyze_scene", body={"scene": 1})
    assert h.status == 404 and data == {"error": "scene not found"}
    monkeypatch.setattr(studio, "analyze_scene", lambda n, level="developmental": (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/analyze_scene", body={"scene": 1})
    assert h.status == 500 and data == {"error": "bad"}


def test_analyze_scene_passes_level_and_returns_result(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(studio, "analyze_scene", lambda n, level="developmental": seen.update(n=n, level=level) or {"ok": True})
    h, data = _post(monkeypatch, "/api/analyze_scene", body={"scene": 2, "level": "line"})
    assert h.status == 200 and data == {"ok": True}
    assert seen == {"n": 2, "level": "line"}
    _post(monkeypatch, "/api/analyze_scene", body={"scene": 2, "level": 5})
    assert seen["level"] == "developmental"


def test_chat_post_validation(project, monkeypatch):
    for body in ({"scene": 0, "message": "x"}, {"scene": "1", "message": "x"}):
        h, data = _post(monkeypatch, "/api/chat", body=body)
        assert h.status == 400 and data == {"error": "invalid scene number"}
    for message in ("", "   ", 3):
        h, data = _post(monkeypatch, "/api/chat", body={"scene": 1, "message": message})
        assert h.status == 400 and data == {"error": "message is required"}
    h, data = _post(monkeypatch, "/api/chat", body={"scene": 1, "message": "x" * 4001})
    assert h.status == 400 and data == {"error": "message too long"}


def test_chat_post_success_appends_messages(project, monkeypatch):
    appended = []
    captured = {}
    monkeypatch.setattr(studio, "chat_context",
                        lambda scene, include, plan: captured.update(scene=scene, include=include, plan=plan) or {"analysis_run": 3})
    monkeypatch.setattr(studio, "load_chat", lambda scene: [])
    monkeypatch.setattr(studio, "chat_prompt", lambda ctx, history, message: [])
    monkeypatch.setattr(studio, "split_chat_reply", lambda raw: ("reply", [{"type": "rewrite_plan"}]))
    monkeypatch.setattr(studio, "append_chat", lambda scene, msgs: appended.append((scene, msgs)))
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: "raw")
    h, data = _post(monkeypatch, "/api/chat",
                    body={"scene": 2, "message": "hi", "plan": "p" * 5000,
                          "include_analysis": "yes"})
    assert h.status == 200
    assert data == {"reply": "reply", "actions": [{"type": "rewrite_plan"}], "scene": 2}
    assert captured == {"scene": 2, "include": True, "plan": "p" * 4000}
    scene, msgs = appended[0]
    assert scene == 2
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[0]["analysis_run"] == 3
    assert msgs[1]["actions"] == [{"type": "rewrite_plan"}]


def test_chat_post_llm_failure_is_500(project, monkeypatch):
    monkeypatch.setattr(studio, "chat_context", lambda *a: {})
    monkeypatch.setattr(studio, "load_chat", lambda n: [])
    monkeypatch.setattr(studio, "chat_prompt", lambda *a: [])
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/chat", body={"scene": 1, "message": "hi"})
    assert h.status == 500 and data == {"error": "bad"}


def test_chat_clear_validation_and_success(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/chat/clear", body={"scene": 0})
    assert h.status == 400
    (project / "scenes" / "scene_01_chat.jsonl").write_text("x", encoding="utf-8")
    h, data = _post(monkeypatch, "/api/chat/clear", body={"scene": 1})
    assert h.status == 200 and data == {"ok": True}
    assert not (project / "scenes" / "scene_01_chat.jsonl").exists()


def test_save_plan_validation_and_outcomes(project, monkeypatch):
    for scene in (0, "1", None):
        h, data = _post(monkeypatch, "/api/save_plan", body={"scene": scene, "plan": "p"})
        assert h.status == 400 and data == {"error": "invalid scene number"}
    h, data = _post(monkeypatch, "/api/save_plan", body={"scene": 1, "plan": 3})
    assert h.status == 400 and data == {"error": "plan must be a string"}
    monkeypatch.setattr(studio, "save_analysis_plan", lambda n, plan: False)
    h, data = _post(monkeypatch, "/api/save_plan", body={"scene": 1, "plan": "p"})
    assert h.status == 404 and data == {"error": "scene not found"}
    monkeypatch.setattr(studio, "save_analysis_plan", lambda n, plan: True)
    h, data = _post(monkeypatch, "/api/save_plan", body={"scene": 1, "plan": "p"})
    assert h.status == 200 and data == {"ok": True}


def test_apply_plan_validation_and_outcomes(project, monkeypatch):
    for scene in (0, "1", None):
        h, _ = _post(monkeypatch, "/api/apply_plan", body={"scene": scene, "plan": "p"})
        assert h.status == 400
    for plan in ("", "   ", 3, None):
        h, data = _post(monkeypatch, "/api/apply_plan", body={"scene": 1, "plan": plan})
        assert h.status == 400 and data == {"error": "plan required"}
    seen = {}
    monkeypatch.setattr(web_ui.import_pipeline, "improve_scene",
                        lambda n, opts, direction, level="developmental": seen.update(level=level) or {"ok": True})
    h, data = _post(monkeypatch, "/api/apply_plan", body={"scene": 1, "plan": "p", "level": 5})
    assert h.status == 200 and data == {"ok": True}
    assert seen["level"] == "developmental"
    monkeypatch.setattr(web_ui.import_pipeline, "improve_scene",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/apply_plan", body={"scene": 1, "plan": "p"})
    assert h.status == 500 and data == {"error": "bad"}


# ---------- structure routes ----------

def test_create_part_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/create_part", body={"name": 5})
    assert h.status == 200 and data["ok"] is True and data["id"].startswith("p_")
    monkeypatch.setattr(studio, "create_part", lambda name: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/create_part", body={})
    assert h.status == 500 and data == {"error": "bad"}


def test_rename_part_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/rename_part", body={"id": 1, "name": "x"})
    assert h.status == 400 and data == {"error": "invalid params"}
    h, data = _post(monkeypatch, "/api/rename_part", body={"id": "missing", "name": "x"})
    assert h.status == 404 and data == {"error": "part not found"}
    h, data = _post(monkeypatch, "/api/rename_part", body={"id": "p1", "name": "x"})
    assert h.status == 200 and data == {"ok": True}


def test_delete_part_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/delete_part", body={"id": 1})
    assert h.status == 400 and data == {"error": "invalid id"}
    h, data = _post(monkeypatch, "/api/delete_part", body={"id": "p1"})
    assert h.status == 400 and "cannot delete" in data["error"]
    monkeypatch.setattr(studio, "delete_part", lambda pid, ds=False: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/delete_part", body={"id": "p1"})
    assert h.status == 500 and data == {"error": "bad"}


def test_delete_part_success(project, monkeypatch):
    _post(monkeypatch, "/api/create_part", body={"name": "P2"})
    pid = studio.get_structure()["parts"][1]["id"]
    h, data = _post(monkeypatch, "/api/delete_part", body={"id": pid})
    assert h.status == 200 and data == {"ok": True}


def test_create_chapter_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/create_chapter", body={"part_id": 1, "name": "x"})
    assert h.status == 400 and data == {"error": "invalid params"}
    h, data = _post(monkeypatch, "/api/create_chapter", body={"part_id": "missing", "name": "x"})
    assert h.status == 404 and data == {"error": "part not found"}
    h, data = _post(monkeypatch, "/api/create_chapter", body={"part_id": "p1", "name": "x"})
    assert h.status == 200 and data["id"].startswith("c_")


def test_rename_chapter_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/rename_chapter", body={"id": 1, "name": "x"})
    assert h.status == 400 and data == {"error": "invalid params"}
    h, data = _post(monkeypatch, "/api/rename_chapter", body={"id": "missing", "name": "x"})
    assert h.status == 404 and data == {"error": "chapter not found"}
    h, data = _post(monkeypatch, "/api/rename_chapter", body={"id": "c1", "name": "x"})
    assert h.status == 200 and data == {"ok": True}


def test_delete_chapter_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/delete_chapter", body={"id": 1})
    assert h.status == 400 and data == {"error": "invalid id"}
    h, data = _post(monkeypatch, "/api/delete_chapter", body={"id": "missing"})
    assert h.status == 400 and "cannot delete" in data["error"]
    monkeypatch.setattr(studio, "delete_chapter", lambda cid, ds=False: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/delete_chapter", body={"id": "c1"})
    assert h.status == 500 and data == {"error": "bad"}


def test_delete_chapter_success(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/delete_chapter", body={"id": "c1"})
    assert h.status == 200 and data == {"ok": True}


def test_set_active_chapter_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/set_active_chapter", body={"id": 1})
    assert h.status == 400 and data == {"error": "invalid id"}
    h, data = _post(monkeypatch, "/api/set_active_chapter", body={"id": "c1"})
    assert h.status == 200 and data == {"ok": True}


def test_generate_chapter_summary_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/generate_chapter_summary", body={"id": 1})
    assert h.status == 400 and data == {"error": "invalid id"}
    h, data = _post(monkeypatch, "/api/generate_chapter_summary", body={"id": "c1"})
    assert h.status == 200 and data["summary"].startswith("Chapter 1")
    monkeypatch.setattr(studio, "generate_chapter_summary", lambda cid: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/generate_chapter_summary", body={"id": "c1"})
    assert h.status == 500 and data == {"error": "bad"}


# ---------- feedback / lore / characters / state / scene save ----------

def test_feedback_validation(project, monkeypatch):
    for scene in (None, "x"):
        h, data = _post(monkeypatch, "/api/feedback", body={"scene": scene})
        assert h.status == 400 and data == {"error": "scene must be an integer"}
    for rating in (0, 11, -1):
        h, data = _post(monkeypatch, "/api/feedback", body={"scene": 1, "rating": rating})
        assert h.status == 400 and data == {"error": "rating must be 1-10"}


def test_feedback_defaults_and_truncation(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(studio, "save_feedback", lambda scene, rating, text: seen.update(
        scene=scene, rating=rating, text=text))
    h, data = _post(monkeypatch, "/api/feedback",
                    body={"scene": "1", "rating": "bad", "text": 5})
    assert h.status == 200 and data == {"ok": True}
    assert seen == {"scene": 1, "rating": 0, "text": ""}
    _post(monkeypatch, "/api/feedback", body={"scene": 1, "text": "x" * 5000})
    assert len(seen["text"]) == 4000


def test_save_lore_validation_and_success(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/save_lore", body={"text": 5})
    assert h.status == 400 and data == {"error": "text must be a string"}
    h, data = _post(monkeypatch, "/api/save_lore", body={"text": "lore"})
    assert h.status == 200 and data == {"ok": True}
    assert core.kb_path("lore").read_text(encoding="utf-8") == "lore"


def test_save_characters_validation_and_success(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/save_characters", body={"text": 5})
    assert h.status == 400 and data == {"error": "text must be a string"}
    h, data = _post(monkeypatch, "/api/save_characters", body={"text": "{bad"})
    assert h.status == 400 and data["error"].startswith("Invalid JSON:")
    h, data = _post(monkeypatch, "/api/save_characters", body={"text": "[]"})
    assert h.status == 200 and data == {"ok": True}


def test_rebuild_state_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/rebuild_state", body={})
    assert h.status == 200 and data == {"ok": True, "state": {}}
    assert json.loads(core.kb_path("state").read_text(encoding="utf-8")) == {}


def test_save_scene_validation_and_outcomes(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/save_scene", body={"scene": "x", "text": "t"})
    assert h.status == 400 and data == {"error": "scene must be an integer"}
    h, data = _post(monkeypatch, "/api/save_scene", body={"scene": 1, "text": 5})
    assert h.status == 400 and data == {"error": "text must be a string"}
    h, data = _post(monkeypatch, "/api/save_scene", body={"scene": 1, "text": "t"})
    assert h.status == 404 and data == {"error": "scene not found"}
    (project / "scenes" / "scene_01.md").write_text("old", encoding="utf-8")
    h, data = _post(monkeypatch, "/api/save_scene", body={"scene": 1, "text": "new"})
    assert h.status == 200
    assert (project / "scenes" / "scene_01.md").read_text(encoding="utf-8") == "new"


def test_save_scene_with_audit_replaces_events_and_meta(project, monkeypatch):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    scene_path = project / "scenes" / "scene_01.md"
    scene_path.write_text("old", encoding="utf-8")
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(
        {"scene": 1, "hash": "old", "status": "dirty", "events": [],
         "analysis": {"overall_rating": 5}, "analysis_signature": "sig"}),
        encoding="utf-8")
    events.append_event({"event_id": 1, "scene": 1, "type": "action", "summary": "old",
                         "state_updates": {"c1": {"inventory_add": ["old"]}}})
    h, data = _post(monkeypatch, "/api/save_scene", body={
        "scene": 1, "text": "new",
        "audit": {"events": [{"type": "action", "summary": "new",
                              "state_updates": {"c1": {"inventory_add": ["new"]}}}]}})
    assert h.status == 200 and data == {"ok": True, "dirty": False}
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "accepted" and "analysis" not in meta
    assert "analysis_signature" not in meta
    assert meta["hash"] == core.sha256_file(scene_path)
    assert scene_path.read_text(encoding="utf-8") == "new"
    assert (project / "scenes" / "scene_01_snapshot.md").read_text(encoding="utf-8") == "new"
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(e["type"] == "retcon" and e["nullifies_event_id"] == 1 for e in log)
    assert any(e["summary"] == "new" for e in log if e["type"] != "retcon")


def test_save_scene_empty_audit_keeps_canon(project, monkeypatch):
    scene_path = project / "scenes" / "scene_01.md"
    scene_path.write_text("old", encoding="utf-8")
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(
        {"scene": 1, "hash": "old", "status": "accepted", "events": []}), encoding="utf-8")
    events.append_event({"event_id": 1, "scene": 1, "type": "action", "summary": "old"})
    h, data = _post(monkeypatch, "/api/save_scene", body={"scene": 1, "text": "new", "audit": {}})
    assert h.status == 200 and data == {"ok": True, "dirty": True}
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert not any(e["type"] == "retcon" for e in log)
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["hash"] == "old"


def test_save_scene_rejects_non_dict_audit(project, monkeypatch):
    scene_path = project / "scenes" / "scene_01.md"
    scene_path.write_text("old", encoding="utf-8")
    h, data = _post(monkeypatch, "/api/save_scene", body={"scene": 1, "text": "new", "audit": "x"})
    assert h.status == 400
    assert scene_path.read_text(encoding="utf-8") == "old"


def test_save_scene_rejects_malformed_audit(project, monkeypatch):
    scene_path = project / "scenes" / "scene_01.md"
    scene_path.write_text("old", encoding="utf-8")
    h, data = _post(monkeypatch, "/api/save_scene",
                    body={"scene": 1, "text": "new", "audit": {"events": ["x"]}})
    assert h.status == 400 and data == {"error": "invalid audit"}
    assert scene_path.read_text(encoding="utf-8") == "old"
    assert not (core.kb_path("events") / "event_log.jsonl").exists()


def test_save_scene_audit_failure_returns_500(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("old", encoding="utf-8")
    monkeypatch.setattr(web_ui, "apply_scene_audit",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    h, data = _post(monkeypatch, "/api/save_scene",
                    body={"scene": 1, "text": "new", "audit": {"events": []}})
    assert h.status == 500 and data == {"error": "boom"}


# ---------- projects / branches ----------

def test_switch_project_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/switch_project", body={"name": 5})
    assert h.status == 400 and data == {"error": "unknown project"}
    h, data = _post(monkeypatch, "/api/switch_project", body={"name": "missing"})
    assert h.status == 400
    (project / "projects" / "demo").mkdir(parents=True)
    h, data = _post(monkeypatch, "/api/switch_project", body={"name": "demo"})
    assert h.status == 200 and data == {"ok": True, "active": "demo"}


def test_create_branch_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/create_branch", body={"name": 5})
    assert h.status == 400 and data == {"error": "name must be a string"}
    monkeypatch.setattr(studio, "create_branch", lambda name, from_scene=None: False)
    h, data = _post(monkeypatch, "/api/create_branch", body={"name": "b"})
    assert h.status == 400 and "branch creation failed" in data["error"]
    monkeypatch.setattr(studio, "create_branch", lambda name, from_scene=None: True)
    h, data = _post(monkeypatch, "/api/create_branch", body={"name": "b", "from_scene": 2})
    assert h.status == 200 and data == {"ok": True, "branch": "b"}


def test_switch_branch_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/switch_branch", body={"name": 5})
    assert h.status == 400 and data == {"error": "unknown branch"}
    monkeypatch.setattr(studio, "switch_branch", lambda name: False)
    h, data = _post(monkeypatch, "/api/switch_branch", body={"name": "b"})
    assert h.status == 400
    monkeypatch.setattr(studio, "switch_branch", lambda name: True)
    h, data = _post(monkeypatch, "/api/switch_branch", body={"name": "b"})
    assert h.status == 200 and data == {"ok": True, "branch": "b"}


def test_new_project_route_coerces_inputs(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(studio, "create_project", lambda name, *a, **k: seen.update(
        name=name, args=a, kwargs=k) or True)
    monkeypatch.setattr(studio, "switch_project", lambda name: True)
    h, data = _post(monkeypatch, "/api/new_project", body={
        "name": "n", "premise": None, "lore": 7, "characters": "x",
        "pov": 1, "tense": None, "tone": [], "samples": 3})
    assert h.status == 200 and data == {"ok": True, "active": "n"}
    assert seen["kwargs"]["premise"] == ""
    assert seen["kwargs"]["lore"] == "7"
    assert seen["kwargs"]["characters"] is None
    assert seen["kwargs"]["pov"] == ""
    assert seen["kwargs"]["tense"] == ""
    assert seen["kwargs"]["tone"] == ""
    assert seen["kwargs"]["samples"] == ""


def test_new_project_route_rejects_non_string_name(project, monkeypatch):
    monkeypatch.setattr(studio, "create_project", lambda *a, **k: True)
    h, data = _post(monkeypatch, "/api/new_project", body={"name": 5})
    assert h.status == 400 and data == {"error": "invalid or duplicate project name"}


def test_new_project_route_duplicate(project, monkeypatch):
    monkeypatch.setattr(studio, "create_project", lambda *a, **k: False)
    h, data = _post(monkeypatch, "/api/new_project", body={"name": "n"})
    assert h.status == 400


def test_delete_project_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/delete_project", body={"name": 5})
    assert h.status == 400 and data == {"error": "name must be a string"}
    monkeypatch.setattr(studio, "delete_project", lambda name: False)
    h, data = _post(monkeypatch, "/api/delete_project", body={"name": "n"})
    assert h.status == 400 and "cannot delete" in data["error"]
    monkeypatch.setattr(studio, "delete_project", lambda name: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/delete_project", body={"name": "n"})
    assert h.status == 500 and data == {"error": "bad"}


def test_delete_project_success_returns_active(project, monkeypatch):
    monkeypatch.setattr(studio, "delete_project", lambda name: True)
    monkeypatch.setattr(studio, "active_project_name", lambda: "default")
    h, data = _post(monkeypatch, "/api/delete_project", body={"name": "n"})
    assert h.status == 200 and data == {"ok": True, "active": "default"}


# ---------- reconciliation / import / improve / add ----------

def test_reconcile_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/reconcile", body={"scene": "x"})
    assert h.status == 400 and data == {"error": "scene must be an integer"}
    monkeypatch.setattr(studio, "reconcile_scene", lambda n: None)
    h, data = _post(monkeypatch, "/api/reconcile", body={"scene": 1})
    assert h.status == 200 and data == {"none": True}
    monkeypatch.setattr(studio, "reconcile_scene", lambda n: {"proposals": []})
    h, data = _post(monkeypatch, "/api/reconcile", body={"scene": 1})
    assert data == {"proposals": []}


def test_apply_proposals_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/apply_proposals", body={"scene": "x"})
    assert h.status == 400 and data == {"error": "scene must be an integer"}
    h, data = _post(monkeypatch, "/api/apply_proposals", body={"scene": 1, "proposals": "x"})
    assert h.status == 400 and data == {"error": "proposals must be a list"}
    seen = {}
    monkeypatch.setattr(studio, "apply_reconciliation",
                        lambda proposals, scene=None, downstream_entities=None: seen.update(
                            proposals=proposals, scene=scene, entities=downstream_entities) or {"ok": True})
    h, data = _post(monkeypatch, "/api/apply_proposals",
                    body={"scene": 1, "proposals": [], "downstream_entities": "x"})
    assert h.status == 200 and data == {"ok": True}
    assert seen == {"proposals": [], "scene": 1, "entities": []}


def test_import_novel_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/import_novel", body={"text": "  "})
    assert h.status == 400 and data == {"error": "text is required"}
    seen = {}
    monkeypatch.setattr(web_ui.import_pipeline, "import_novel",
                        lambda text, name, language, genre, subgenre: seen.update(
                            name=name, language=language, genre=genre, subgenre=subgenre) or {"ok": True})
    h, data = _post(monkeypatch, "/api/import_novel",
                    body={"text": "t", "name": 5, "language": "ar", "genre": "g", "subgenre": "s"})
    assert h.status == 200 and data == {"ok": True}
    assert seen == {"name": "imported_novel", "language": "ar", "genre": "g", "subgenre": "s"}


def test_analyze_chapter_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/analyze_chapter", body={"text": 5})
    assert h.status == 400 and data == {"error": "text is required"}
    monkeypatch.setattr(web_ui.import_pipeline, "analyze_chapter", lambda text: {"ok": True})
    h, data = _post(monkeypatch, "/api/analyze_chapter", body={"text": "t"})
    assert h.status == 200 and data == {"ok": True}


def test_improve_scene_route_coerces_inputs(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/improve_scene", body={"scene": "x"})
    assert h.status == 400 and data == {"error": "scene must be an integer"}
    seen = {}
    monkeypatch.setattr(web_ui.import_pipeline, "improve_scene",
                        lambda n, options, direction, level="developmental": seen.update(
                            options=options, direction=direction, level=level) or {"ok": True})
    h, data = _post(monkeypatch, "/api/improve_scene",
                    body={"scene": 1, "options": "x", "direction": 3, "level": 5})
    assert h.status == 200 and data == {"ok": True}
    assert seen == {"options": [], "direction": "", "level": "developmental"}


def test_add_scene_route(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/add_scene", body={"text": "  "})
    assert h.status == 400 and data == {"error": "text required"}
    seen = {}
    monkeypatch.setattr(studio, "add_scene",
                        lambda text, improve=False, options=None, direction="", chat_notes="": seen.update(
                            improve=improve, options=options, direction=direction) or {"ok": True})
    h, data = _post(monkeypatch, "/api/add_scene",
                    body={"text": "t", "improve": 1, "options": "x", "direction": 3})
    assert h.status == 200 and data == {"ok": True}
    assert seen == {"improve": True, "options": [], "direction": ""}
    monkeypatch.setattr(studio, "add_scene", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("bad")))
    h, data = _post(monkeypatch, "/api/add_scene", body={"text": "t"})
    assert h.status == 500 and data == {"error": "bad"}


def test_chat_post_non_string_plan_becomes_empty(project, monkeypatch):
    captured = {}
    monkeypatch.setattr(studio, "chat_context",
                        lambda scene, include, plan: captured.update(plan=plan) or {})
    monkeypatch.setattr(studio, "load_chat", lambda scene: [])
    monkeypatch.setattr(studio, "chat_prompt", lambda *a: [])
    monkeypatch.setattr(studio, "split_chat_reply", lambda raw: ("reply", []))
    monkeypatch.setattr(studio, "append_chat", lambda *a: None)
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: "raw")
    h, _ = _post(monkeypatch, "/api/chat", body={"scene": 1, "message": "hi", "plan": 3})
    assert h.status == 200
    assert captured["plan"] == ""


def test_chat_post_arabic_message_overrides_language(project, monkeypatch):
    seen = {}

    def fake_prompt(ctx, history, message):
        seen["language"] = ctx["language"]
        return []

    monkeypatch.setattr(studio, "chat_context", lambda *a: {"language": "en", "analysis_run": 0})
    monkeypatch.setattr(studio, "load_chat", lambda scene: [])
    monkeypatch.setattr(studio, "chat_prompt", fake_prompt)
    monkeypatch.setattr(studio, "split_chat_reply", lambda raw: ("reply", []))
    monkeypatch.setattr(studio, "append_chat", lambda *a: None)
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: "raw")
    h, _ = _post(monkeypatch, "/api/chat", body={"scene": 1, "message": "مرحبا"})
    assert h.status == 200 and seen["language"] == "ar-eg"


def test_chat_draft_requires_text_and_message(project, monkeypatch):
    h, _ = _post(monkeypatch, "/api/chat_draft", body={"text": "", "message": "hi"})
    assert h.status == 400
    h, _ = _post(monkeypatch, "/api/chat_draft", body={"text": "t", "message": "  "})
    assert h.status == 400
    h, _ = _post(monkeypatch, "/api/chat_draft", body={"text": "t", "message": "x" * 4001})
    assert h.status == 400


def test_chat_draft_sanitizes_history_and_returns_reply(project, monkeypatch):
    seen = {}

    def fake_prompt(draft, analysis, history, message):
        seen.update(draft=draft, analysis=analysis, history=history, message=message)
        return []

    monkeypatch.setattr(chat, "draft_chat_prompt", fake_prompt)
    calls = {}

    def fake_llm(*a, **k):
        calls.update(k)
        return "Reply"

    monkeypatch.setattr(web_ui.llm, "llm_call", fake_llm)
    h, data = _post(monkeypatch, "/api/chat_draft", body={
        "text": "D" * 30000, "analysis": {"overall_rating": 5}, "message": "why?",
        "history": [{"role": "user", "content": "hi"},
                    {"role": "system", "content": "no"},
                    {"role": "assistant", "content": 3}, "bad"]})
    assert h.status == 200 and data == {"reply": "Reply"}
    assert calls.get("log") is False
    assert len(seen["draft"]) == 20000
    assert seen["history"] == [{"role": "user", "content": "hi"}]
    assert seen["analysis"] == {"overall_rating": 5}
    _post(monkeypatch, "/api/chat_draft",
          body={"text": "t", "analysis": "nope", "message": "why?"})
    assert seen["analysis"] == {}


def test_chat_draft_llm_error_returns_500(project, monkeypatch):
    monkeypatch.setattr(chat, "draft_chat_prompt", lambda *a: [])
    monkeypatch.setattr(web_ui.llm, "llm_call",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no keys")))
    h, data = _post(monkeypatch, "/api/chat_draft", body={"text": "t", "message": "hi"})
    assert h.status == 500 and data == {"error": "no keys"}


def test_seed_chat_rejects_bad_input(project, monkeypatch):
    h, _ = _post(monkeypatch, "/api/seed_chat",
                 body={"scene": 0, "messages": [{"role": "user", "content": "x"}]})
    assert h.status == 400
    h, _ = _post(monkeypatch, "/api/seed_chat",
                 body={"scene": 1, "messages": [{"role": "system", "content": "x"}]})
    assert h.status == 400


def test_seed_chat_appends_sanitized_messages(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/seed_chat", body={
        "scene": 1, "messages": [
            {"role": "user", "content": "hi", "ts": "x", "actions": [{"bad": 1}]},
            {"role": "system", "content": "no"},
            {"role": "assistant", "content": 3},
            {"role": "assistant", "content": "hello"}]})
    assert h.status == 200 and data == {"ok": True, "count": 2}
    log = chat.load_chat(1)
    assert [m["role"] for m in log] == ["user", "assistant"]
    assert log[0]["content"] == "hi" and log[0]["actions"] == []
    assert log[0]["ts"]


def test_seed_chat_caps_at_twenty_and_truncates(project, monkeypatch):
    messages = [{"role": "user", "content": str(i)} for i in range(21)]
    messages.append({"role": "user", "content": "c" * 5000})
    h, data = _post(monkeypatch, "/api/seed_chat",
                    body={"scene": 1, "messages": messages})
    assert h.status == 200 and data == {"ok": True, "count": 20}
    log = chat.load_chat(1)
    assert len(log) == 20
    assert log[0]["content"] == "2"
    assert len(log[-1]["content"]) == 4000


def test_chat_uses_draft_analysis_when_scene_has_none(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(studio, "chat_context",
                        lambda *a: {"language": "en", "analysis": None,
                                    "analysis_run": 0, "plan": ""})
    monkeypatch.setattr(studio, "load_chat", lambda s: [])
    monkeypatch.setattr(studio, "chat_prompt",
                        lambda ctx, h, m: seen.update(analysis=ctx["analysis"], plan=ctx["plan"]) or [])
    monkeypatch.setattr(studio, "split_chat_reply", lambda raw: ("reply", []))
    monkeypatch.setattr(studio, "append_chat", lambda *a: None)
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: "raw")
    h, _ = _post(monkeypatch, "/api/chat", body={
        "scene": 1, "message": "hi",
        "analysis": {"overall_rating": 5, "improvement_plan": "Tighten"}})
    assert h.status == 200
    assert seen["analysis"]["overall_rating"] == 5
    assert seen["plan"] == "Tighten"


def test_chat_scene_analysis_wins_over_draft_analysis(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(studio, "chat_context",
                        lambda *a: {"language": "en", "analysis": {"overall_rating": 9},
                                    "analysis_run": 0, "plan": "Scene plan"})
    monkeypatch.setattr(studio, "load_chat", lambda s: [])
    monkeypatch.setattr(studio, "chat_prompt",
                        lambda ctx, h, m: seen.update(analysis=ctx["analysis"]) or [])
    monkeypatch.setattr(studio, "split_chat_reply", lambda raw: ("reply", []))
    monkeypatch.setattr(studio, "append_chat", lambda *a: None)
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: "raw")
    _post(monkeypatch, "/api/chat", body={
        "scene": 1, "message": "hi", "analysis": {"overall_rating": 5}})
    assert seen["analysis"]["overall_rating"] == 9


def test_add_scene_route_forwards_previous_chat_notes(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(studio, "next_scene_number", lambda: 2)
    monkeypatch.setattr(chat, "recent_chat_notes", lambda n: "NOTE")
    monkeypatch.setattr(studio, "add_scene",
                        lambda *a, **k: seen.update(k) or {"ok": True})
    h, _ = _post(monkeypatch, "/api/add_scene", body={"text": "t"})
    assert h.status == 200 and seen["chat_notes"] == "NOTE"


def test_log_message_is_silent(monkeypatch):
    h = object.__new__(web_ui.Handler)
    assert h.log_message("ignored") is None


# ---------- SSE generate ----------

def test_generate_streams_events_and_end(project, monkeypatch):
    seen = {}

    def fake_stream(direction, brief, feedback):
        seen.update(direction=direction, brief=brief, feedback=feedback)
        yield ("stage", {"message": "working", "progress": 5})
        yield ("done", {"scene_number": 1})

    monkeypatch.setattr(web_ui, "generate_one_stream", fake_stream)
    h, body = _post(monkeypatch, "/api/generate",
                    body={"direction": "x" * 5000, "brief": "b" * 3000, "feedback": "f" * 3000})
    assert h.status == 200
    assert dict(h.sent)["Content-Type"] == "text/event-stream"
    assert len(seen["direction"]) == 4000
    assert len(seen["brief"]) == 2000
    assert len(seen["feedback"]) == 2000
    text = body.decode("utf-8")
    assert '"type": "stage"' in text
    assert '"type": "done"' in text
    assert text.endswith('data: {"type": "end"}\n\n')


def test_generate_defaults_invalid_fields(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(web_ui, "generate_one_stream",
                        lambda direction, brief, feedback: seen.update(
                            direction=direction, brief=brief, feedback=feedback) or iter(()))
    _post(monkeypatch, "/api/generate", body={"direction": 5, "brief": 5, "feedback": 5})
    assert seen == {"direction": "Continue the story naturally.", "brief": "", "feedback": ""}


def test_generate_reports_stream_exception(project, monkeypatch):
    def boom(direction, brief, feedback):
        yield ("stage", {"message": "working"})
        raise RuntimeError("exploded")

    monkeypatch.setattr(web_ui, "generate_one_stream", boom)
    h, body = _post(monkeypatch, "/api/generate", body={"direction": "x"})
    assert h.status == 200
    text = body.decode("utf-8")
    assert '"type": "error"' in text
    assert "exploded" in text
    assert text.endswith('data: {"type": "end"}\n\n')


# ---------- generate_one_stream ----------

def _patch_stream(monkeypatch, scene="SCENE:\nProse.\n\nCHOICES:\n1. Go", audit=None,
                  audit_error=None):
    calls = []

    def fake_llm(model, messages, max_tokens, temperature, scene_ref=None, json_mode=False):
        calls.append({"model": model, "json_mode": json_mode})
        if len(calls) == 1:
            return scene
        if audit_error:
            raise audit_error
        return json.dumps(audit if audit is not None else {})

    monkeypatch.setattr(web_ui.llm, "llm_call", fake_llm)
    monkeypatch.setattr(studio, "showrunner_prompt", lambda *a, **k: [])
    monkeypatch.setattr(studio, "auditor_prompt", lambda *a: [])
    return calls


def _files(project):
    (project / "world_lore.md").write_text("lore", encoding="utf-8")
    (project / "characters.json").write_text(
        json.dumps([{"id": "c1", "name": "Ada", "secrets": ["s"]}]), encoding="utf-8")


def test_generate_one_stream_happy_path(project, monkeypatch):
    _files(project)
    calls = _patch_stream(monkeypatch, audit={
        "characters_present": ["Ada"], "location": "ship",
        "events": [{"summary": "an event", "state_updates": {"c1": {"location": "deck"}}}],
        "plot_threads": [{"id": "t1", "name": "thread"}],
    })
    events = list(web_ui.generate_one_stream("go", "brief", "fb"))
    types = [t for t, _ in events]
    assert types[0] == "stage" and types[-1] == "done"
    done = events[-1][1]
    assert done["scene_number"] == 1
    assert done["scene"] == "Prose."
    assert done["choices"] == ["Go"]
    assert done["events"] == [{"summary": "an event", "state_updates": {"c1": {"location": "deck"}}}]
    assert done["characters"] == [{"id": "c1", "name": "Ada"}]
    assert isinstance(done["checks"], list)
    assert len(calls) == 2 and calls[1]["json_mode"] is True
    assert (project / "scenes" / "scene_01.md").read_text(encoding="utf-8") == "Prose."
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["location"] == "ship"
    assert meta["choices"] == ["Go"]
    log = (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(log) == 1
    record = json.loads(log[0])
    assert record["event_id"] == 1
    assert record["state_updates"] == {"c1": {"location": "deck"}}
    assert json.loads(core.kb_path("state").read_text(encoding="utf-8")) == {
        "c1": {"location": "deck", "inventory": [], "relationships": {}, "status": "alive"}}


def test_generate_one_stream_passes_writing_directives(project, monkeypatch):
    _files(project)
    (project / "project_config.json").write_text(
        json.dumps({"tense": "past"}), encoding="utf-8")
    _patch_stream(monkeypatch)
    captured = {}

    def fake_prompt(*a, **k):
        captured.update(k)
        return []

    monkeypatch.setattr(studio, "showrunner_prompt", fake_prompt)
    list(web_ui.generate_one_stream("go"))
    assert captured["writing_directives"] == "Tense: past"


def test_generate_one_stream_passes_previous_chat_notes(project, monkeypatch):
    _files(project)
    _patch_stream(monkeypatch)
    monkeypatch.setattr(studio, "next_scene_number", lambda: 2)
    seen = {}
    monkeypatch.setattr(chat, "recent_chat_notes", lambda n: seen.update(scene=n) or "NOTE")

    def fake_prompt(*a, **k):
        seen.update(k)
        return []

    monkeypatch.setattr(studio, "showrunner_prompt", fake_prompt)
    list(web_ui.generate_one_stream("go"))
    assert seen["scene"] == 1
    assert seen["chat_notes"] == "NOTE"


def test_generate_one_stream_first_scene_has_no_chat_notes(project, monkeypatch):
    _files(project)
    _patch_stream(monkeypatch)
    seen = {}
    monkeypatch.setattr(chat, "recent_chat_notes",
                        lambda n: (_ for _ in ()).throw(AssertionError("must not read notes")))

    def fake_prompt(*a, **k):
        seen.update(k)
        return []

    monkeypatch.setattr(studio, "showrunner_prompt", fake_prompt)
    list(web_ui.generate_one_stream("go"))
    assert seen["chat_notes"] == ""


def test_generate_one_stream_rejects_reasoning_output(project, monkeypatch):
    _files(project)
    _patch_stream(monkeypatch, scene="Here's a thinking process:\nno prose")
    events = list(web_ui.generate_one_stream("go"))
    assert events[-1][0] == "error"
    assert "reasoning instead of prose" in events[-1][1]["error"]
    assert not (project / "scenes" / "scene_01.md").exists()


def test_generate_one_stream_auditor_failure_is_non_fatal(project, monkeypatch):
    _files(project)
    calls = _patch_stream(monkeypatch, audit_error=RuntimeError("auditor down"))
    events = list(web_ui.generate_one_stream("go"))
    assert any(t == "stage" and "Auditor unavailable" in p["message"] for t, p in events)
    done = events[-1][1]
    assert done["events"] == []
    assert done["checks"] is not None
    assert len(calls) == 2


def test_generate_one_stream_scene_level_updates_fallback(project, monkeypatch):
    _files(project)
    _patch_stream(monkeypatch, audit={"state_updates": {"c1": {"status": "hurt"}}})
    list(web_ui.generate_one_stream("go"))
    state = json.loads(core.kb_path("state").read_text(encoding="utf-8"))
    assert state["c1"]["status"] == "hurt"


def test_generate_one_stream_event_level_updates_applied(project, monkeypatch):
    _files(project)
    _patch_stream(monkeypatch, audit={"events": [
        {"summary": "a", "state_updates": {"c1": {"location": "a"}}},
        {"summary": "b", "state_updates": {"c1": {"location": "b"}}},
    ]})
    list(web_ui.generate_one_stream("go"))
    state = json.loads(core.kb_path("state").read_text(encoding="utf-8"))
    assert state["c1"]["location"] == "b"


def test_generate_one_stream_event_without_updates_inherits_scene_updates(project, monkeypatch):
    _files(project)
    _patch_stream(monkeypatch, audit={
        "state_updates": {"c1": {"status": "hurt"}},
        "events": [{"summary": "no updates"}],
    })
    list(web_ui.generate_one_stream("go"))
    record = json.loads((core.kb_path("events") / "event_log.jsonl").read_text(
        encoding="utf-8").splitlines()[0])
    assert record["state_updates"] == {"c1": {"status": "hurt"}}
    state = json.loads(core.kb_path("state").read_text(encoding="utf-8"))
    assert state["c1"]["status"] == "hurt"


def test_generate_one_stream_no_audit_writes_no_state(project, monkeypatch):
    _files(project)
    _patch_stream(monkeypatch, audit_error=RuntimeError("down"))
    list(web_ui.generate_one_stream("go"))
    assert not (project / "character_state.json").exists()
    assert not (core.kb_path("events") / "event_log.jsonl").exists()


def test_generate_one_stream_timeout(project, monkeypatch):
    import time
    ticks = iter([0.0, 400.0])
    monkeypatch.setattr(time, "time", lambda: next(ticks))
    with pytest.raises(TimeoutError, match="Generation timed out"):
        list(web_ui.generate_one_stream("go"))


# ---------- main / __main__ ----------

def test_main_refuses_when_port_in_use(project, monkeypatch, capsys):
    class S:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def settimeout(self, t): pass
        def connect_ex(self, addr): return 0
    monkeypatch.setattr(web_ui.socket, "socket", lambda: S())
    web_ui.main()
    assert "already running" in capsys.readouterr().out


def test_main_rebuilds_and_serves(project, monkeypatch, capsys):
    class S:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def settimeout(self, t): pass
        def connect_ex(self, addr): return 1

    class Srv:
        def __init__(self, addr, handler): self.addr = addr
        def serve_forever(self): raise KeyboardInterrupt

    monkeypatch.setattr(web_ui.socket, "socket", lambda: S())
    monkeypatch.setattr(web_ui, "ThreadingHTTPServer", Srv)
    monkeypatch.setattr(web_ui.studio, "rebuild_state_from_events", lambda: {})
    monkeypatch.setattr(web_ui.studio, "atomic_write", lambda *a, **k: None)
    web_ui.main()
    out = capsys.readouterr().out
    assert "State rebuilt" in out and "Stopped." in out


def test_web_ui_main_guard(project, monkeypatch, capsys):
    import http.server
    import runpy

    class S:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def settimeout(self, t): pass
        def connect_ex(self, addr): return 1

    class Srv:
        def __init__(self, addr, handler): pass
        def serve_forever(self): raise KeyboardInterrupt

    monkeypatch.setattr(web_ui.socket, "socket", lambda: S())
    monkeypatch.setattr(http.server, "ThreadingHTTPServer", Srv)
    monkeypatch.setattr(web_ui.studio, "rebuild_state_from_events", lambda: {})
    monkeypatch.setattr(web_ui.studio, "atomic_write", lambda *a, **k: None)
    runpy.run_module("web_ui", run_name="__main__")
    assert "Stopped." in capsys.readouterr().out
