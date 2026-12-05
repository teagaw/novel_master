"""Step 6.0.7 characterization tests for current cache and option behavior.

These tests pin behavior that exists today; they are not TDD red tests for new code.
"""
import json

import pytest

import core
import generation
import import_pipeline
import llm
import studio
import analysis
import web_ui


def test_old_cache_returned_as_is(tmp_path, monkeypatch):
    # Conditioned at 6.1.4: this characterization stays base-only after a real
    # dimension is shipped in 6.1.6.
    monkeypatch.setattr(core, "DIMENSION_ORDER", BASE_ORDER)
    monkeypatch.setattr(core, "EXTENSIONS",
                        {"analysis_dimensions": [], "improve_options": []},
                        raising=False)
    monkeypatch.setattr(core, "BASE", tmp_path)
    scenes = tmp_path / "scenes"
    scenes.mkdir()
    scene = scenes / "scene_01.md"
    scene.write_text("Old scene text", encoding="utf-8")
    cached = {
        "overall_rating": 7,
        "dimensions": {"prose_quality": 7},
        "scene_hash": core.sha256_file(scene),
        "analysis_run": 1,
        "scene": 1,
        "level": "developmental",
    }
    (scenes / "scene_01_meta.json").write_text(json.dumps({"analysis": cached}), encoding="utf-8")

    assert analysis.load_analysis(1) == cached

    def no_model(*args, **kwargs):
        raise AssertionError("model called on a cache hit")

    monkeypatch.setattr(llm, "llm_call", no_model)
    assert analysis.analyze_scene(1) == cached


def test_unknown_improve_key_silently_dropped(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    scenes = tmp_path / "scenes"
    scenes.mkdir()
    (scenes / "scene_01.md").write_text("Scene text", encoding="utf-8")

    captured = {}

    def fake_showrunner(*args, **kwargs):
        captured["improve_dir"] = args[4]
        return ["fake", "messages"]

    def fake_llm(model, msgs, *args, **kwargs):
        if kwargs.get("json_mode"):
            return json.dumps({"overall_rating": 6, "dimensions": {"prose_quality": 6}})
        return "SCENE:\nImproved text.\n\nCHOICES:\n1. Go\n"

    monkeypatch.setattr(studio, "showrunner_prompt", fake_showrunner)
    monkeypatch.setattr(llm, "llm_call", fake_llm)

    import_pipeline.improve_scene(1, ["not_a_real_option", "add_details"])
    improve_dir = captured["improve_dir"]
    assert "not_a_real_option" not in improve_dir
    assert core.IMPROVE_OPTIONS["add_details"] in improve_dir

    # add_scene has the identical reader; patch its own helpers and capture its prompt.
    captured.clear()
    monkeypatch.setattr(generation, "project_base", lambda: tmp_path)
    monkeypatch.setattr(generation, "next_scene_number", lambda: 2)
    monkeypatch.setattr(generation, "kb_path",
                        lambda key: scenes if key == "scenes" else tmp_path / f"{key}.json")
    monkeypatch.setattr(generation, "load_state", lambda: {})
    monkeypatch.setattr(generation, "retrieve_relevant_scenes", lambda *a, **k: [])
    monkeypatch.setattr(generation, "recent_feedback", lambda *a, **k: [])
    monkeypatch.setattr(generation, "showrunner_prompt", fake_showrunner)
    monkeypatch.setattr(generation, "atomic_write", lambda *a, **k: None)
    monkeypatch.setattr(generation, "save_snapshot", lambda *a, **k: None)
    monkeypatch.setattr(generation, "sha256_file", lambda *a, **k: "hash")
    monkeypatch.setattr(generation, "project_language", lambda: "en")
    monkeypatch.setattr(generation, "project_genre", lambda: "Adventure")
    monkeypatch.setattr(generation, "project_subgenre", lambda: "")

    generation.add_scene("Draft text", improve=True,
                         options=["not_a_real_option", "add_details"])
    improve_dir = captured["improve_dir"]
    assert "not_a_real_option" not in improve_dir
    assert core.IMPROVE_OPTIONS["add_details"] in improve_dir


BASE_ORDER = ("prose_quality", "dialogue", "pacing", "character_voice",
              "continuity", "immersion", "motivation", "power_balance")


def test_load_default_bytes_and_base_values(tmp_path):
    path = tmp_path / "extensions.json"
    path.write_bytes(b'{"version": 1}\n')
    data = core.load_extensions(path)
    assert data["analysis_dimensions"] == []
    assert data["improve_options"] == []
    assert core.build_dimension_order(data) == BASE_ORDER
    assert {k for d in data["analysis_dimensions"] for k in (d["key"],)} == set()


def test_missing_file_means_no_extensions(tmp_path):
    data = core.load_extensions(tmp_path / "absent.json")
    assert data["analysis_dimensions"] == []
    assert data["improve_options"] == []


def test_validation_names_the_bad_entry(tmp_path):
    bad = {"version": 1, "analysis_dimensions": [
        {"key": "point_of_view", "label": "Point of View",
         "prompt_hint": "1-10", "surprise": "x"}]}
    path = tmp_path / "extensions.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(core.ExtensionsError) as exc:
        core.load_extensions(path)
    assert "analysis_dimensions" in str(exc.value)
    assert "point_of_view" in str(exc.value)
    assert "surprise" in str(exc.value)


def test_extension_dimension_appends_in_file_order():
    data = {"version": 1, "analysis_dimensions": [
        {"key": "point_of_view", "label": "Point of View", "prompt_hint": "1-10"}]}
    assert core.build_dimension_order(data) == BASE_ORDER + ("point_of_view",)


def test_collision_and_oversize_are_rejected(tmp_path):
    collision = {"version": 1, "analysis_dimensions": [
        {"key": "dialogue", "label": "Dialogue", "prompt_hint": "1-10"}]}
    with pytest.raises(core.ExtensionsError):
        core.validate_extensions(collision)
    valid = {"version": 1, "analysis_dimensions": []}
    path = tmp_path / "big.json"
    path.write_text(json.dumps(valid) + " " * 1100000, encoding="utf-8")
    with pytest.raises(core.ExtensionsError):
        core.validate_extensions(valid, path=path)


def test_schema_includes_extension_dimension_text(monkeypatch):
    monkeypatch.setattr(core, "DIMENSION_ORDER", BASE_ORDER + ("point_of_view",))
    monkeypatch.setattr(core, "EXTENSIONS", {"analysis_dimensions": [
        {"key": "point_of_view", "label": "Point of View",
         "prompt_hint": "1-10"}]}, raising=False)
    prompt = analysis.analysis_prompt("A scene.", [], "developmental")
    text = json.dumps(prompt, ensure_ascii=False)
    assert "point_of_view" in text
    assert "Point of View" in text
    assert "1-10" in text


def test_signature_functions(monkeypatch):
    monkeypatch.setattr(core, "DIMENSION_ORDER", BASE_ORDER)
    assert core.base_signature() == core.analysis_signature()
    monkeypatch.setattr(core, "DIMENSION_ORDER", BASE_ORDER + ("point_of_view",))
    assert core.analysis_signature() != core.base_signature()


def _scene_with_meta(tmp_path, analysis_data, signature=None):
    scenes = tmp_path / "scenes"
    scenes.mkdir()
    scene = scenes / "scene_01.md"
    scene.write_text("Scene text", encoding="utf-8")
    analysis_data = dict(analysis_data)
    analysis_data["scene_hash"] = core.sha256_file(scene)
    memo = {"analysis": analysis_data}
    if signature is not None:
        memo["analysis_signature"] = signature
    (scenes / "scene_01_meta.json").write_text(json.dumps(memo), encoding="utf-8")
    return analysis_data


def test_stale_fields_are_json_safe(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    monkeypatch.setattr(core, "DIMENSION_ORDER", BASE_ORDER + ("point_of_view",))
    _scene_with_meta(tmp_path, {
        "overall_rating": 7, "dimensions": {"prose_quality": 7}, "scene": 1,
        "level": "developmental", "analysis_run": 1,
    }, signature=core.base_signature())
    result = analysis.load_analysis(1)
    assert result["stale"] is True
    assert "point_of_view" in result["missing_dimensions"]
    assert isinstance(result["missing_dimensions"], list)
    assert result["rated_total"] == 1 and result["rated_denominator"] == 9
    json.dumps(result)
    meta = json.loads((tmp_path / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["analysis_signature"] == core.base_signature()
    assert "stale" not in meta["analysis"]


def test_signature_mismatch_forces_fresh_analysis(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    monkeypatch.setattr(core, "DIMENSION_ORDER", BASE_ORDER + ("point_of_view",))
    _scene_with_meta(tmp_path, {
        "overall_rating": 7, "dimensions": {"prose_quality": 7}, "scene": 1,
        "level": "developmental", "analysis_run": 1,
    }, signature=core.base_signature())
    calls = []

    def fake_llm(model, msgs, *args, **kwargs):
        calls.append(msgs)
        if kwargs.get("json_mode"):
            return json.dumps({"overall_rating": 8,
                               "dimensions": {"prose_quality": 8, "point_of_view": 8}})
        return "SCENE:\nFresh text.\n\nCHOICES:\n1. Go\n"

    monkeypatch.setattr(llm, "llm_call", fake_llm)
    result = analysis.analyze_scene(1)
    assert calls
    assert result["dimensions"].get("point_of_view") == 8
    meta = json.loads((tmp_path / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["analysis_signature"] == core.analysis_signature()


def test_save_plan_preserves_signature(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    _scene_with_meta(tmp_path, {
        "overall_rating": 7, "dimensions": {"prose_quality": 7}, "scene": 1,
        "level": "developmental", "analysis_run": 1,
    }, signature=core.base_signature())
    assert analysis.save_analysis_plan(1, "A better plan")
    meta = json.loads((tmp_path / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["analysis_signature"] == core.base_signature()
    assert meta["analysis"]["improvement_plan"] == "A better plan"


def test_default_derived_values_equal_today(tmp_path):
    path = tmp_path / "extensions.json"
    path.write_bytes(b'{"version": 1}\n')
    data = core.load_extensions(path)
    assert core.build_dimension_order(data) == BASE_ORDER
    assert set(core.build_dimension_order(data)) == set(BASE_ORDER)
    assert set(core.build_improve_options(data)) == {
        "add_details", "add_characters", "fix_continuity", "expand",
        "rewrite_dialogue", "change_tone", "tighten_pacing",
    }


def test_normalization_accepts_extension_dimension(monkeypatch):
    monkeypatch.setattr(core, "DIMENSION_KEYS", set(BASE_ORDER) | {"point_of_view"})
    data = analysis.normalize_analysis(
        {"dimensions": {"prose_quality": 8, "point_of_view": 6}}, {})
    assert data["dimensions"]["point_of_view"] == 6
    assert data["overall_rating"] == 7


def test_minimum_issues_instruction_is_in_prompt():
    prompt = analysis.analysis_prompt("A scene.", [], "developmental")
    assert "3-5 issues" in json.dumps(prompt, ensure_ascii=False)


def test_plan_edit_keeps_cache_stale_and_forces_rerun(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    monkeypatch.setattr(core, "DIMENSION_ORDER", BASE_ORDER + ("point_of_view",))
    _scene_with_meta(tmp_path, {
        "overall_rating": 7, "dimensions": {"prose_quality": 7}, "scene": 1,
        "level": "developmental", "analysis_run": 1,
    }, signature=core.base_signature())
    assert analysis.save_analysis_plan(1, "A better plan")
    assert analysis.load_analysis(1)["stale"] is True
    calls = []

    def fake_llm(model, msgs, *args, **kwargs):
        calls.append(msgs)
        if kwargs.get("json_mode"):
            return json.dumps({"overall_rating": 8,
                               "dimensions": {"prose_quality": 8, "point_of_view": 8}})
        return "SCENE:\nFresh text.\n\nCHOICES:\n1. Go\n"

    monkeypatch.setattr(llm, "llm_call", fake_llm)
    assert analysis.analyze_scene(1)["dimensions"].get("point_of_view") == 8
    assert calls


def test_signature_stable_across_two_processes():
    import subprocess
    import sys
    code = "import core; print(core.analysis_signature())"
    outs = [subprocess.check_output([sys.executable, "-c", code], cwd=core.BASE,
                                    text=True).strip() for _ in range(2)]
    assert outs[0] == outs[1]


def test_improve_options_derived_from_data():
    options = core.build_improve_options({"version": 1, "improve_options": [
        {"key": "clarify_pov", "label": "Clarify point of view",
         "instruction": "Make the viewpoint explicit."}]})
    assert "add_details" in options
    assert options["clarify_pov"] == "Make the viewpoint explicit."


def test_base_improve_labels_are_pinned():
    labels = core.improve_option_labels()
    assert set(labels) == set(core.base_improve_options())
    assert labels["add_characters"] == "Add characters"


def test_extension_option_used_by_both_readers(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    monkeypatch.setattr(core, "IMPROVE_OPTIONS", core.build_improve_options({
        "improve_options": [{"key": "clarify_pov", "label": "Clarify point of view",
                             "instruction": "Make the viewpoint explicit."}]}))
    scenes = tmp_path / "scenes"
    scenes.mkdir()
    (scenes / "scene_01.md").write_text("Scene text", encoding="utf-8")
    captured = {}

    def fake_showrunner(*args, **kwargs):
        captured["dir"] = args[4]
        return ["fake", "messages"]

    def fake_llm(model, msgs, *args, **kwargs):
        if kwargs.get("json_mode"):
            return json.dumps({"overall_rating": 6, "dimensions": {"prose_quality": 6}})
        return "SCENE:\nImproved text.\n\nCHOICES:\n1. Go\n"

    monkeypatch.setattr(studio, "showrunner_prompt", fake_showrunner)
    monkeypatch.setattr(llm, "llm_call", fake_llm)
    import_pipeline.improve_scene(1, ["clarify_pov"])
    assert "Make the viewpoint explicit." in captured["dir"]

    captured.clear()
    monkeypatch.setattr(generation, "project_base", lambda: tmp_path)
    monkeypatch.setattr(generation, "next_scene_number", lambda: 2)
    monkeypatch.setattr(generation, "kb_path",
                        lambda key: scenes if key == "scenes" else tmp_path / f"{key}.json")
    monkeypatch.setattr(generation, "load_state", lambda: {})
    monkeypatch.setattr(generation, "retrieve_relevant_scenes", lambda *a, **k: [])
    monkeypatch.setattr(generation, "recent_feedback", lambda *a, **k: [])
    monkeypatch.setattr(generation, "showrunner_prompt", fake_showrunner)
    monkeypatch.setattr(generation, "atomic_write", lambda *a, **k: None)
    monkeypatch.setattr(generation, "save_snapshot", lambda *a, **k: None)
    monkeypatch.setattr(generation, "sha256_file", lambda *a, **k: "hash")
    monkeypatch.setattr(generation, "project_language", lambda: "en")
    monkeypatch.setattr(generation, "project_genre", lambda: "Adventure")
    monkeypatch.setattr(generation, "project_subgenre", lambda: "")
    generation.add_scene("Draft text", improve=True, options=["clarify_pov"])
    assert "Make the viewpoint explicit." in captured["dir"]


def test_default_improve_options_equal_today(tmp_path):
    path = tmp_path / "extensions.json"
    path.write_bytes(b'{"version": 1}\n')
    options = core.build_improve_options(core.load_extensions(path))
    assert options == core.base_improve_options()


def test_extension_options_payload_covers_base_and_extension():
    payload = web_ui.extension_options_payload()
    keys = {o["key"] for o in payload["improve_options"]}
    assert set(core.base_improve_options()) <= keys
    assert "clarify_pov" in keys
    assert all(o["label"] for o in payload["improve_options"])
    dimensions = {d["key"] for d in payload["dimensions"]}
    assert "point_of_view" in dimensions
    assert payload["error"] is None


def test_template_renders_options_badge_and_error():
    html = (core.BASE / "index.html").read_text(encoding="utf-8")
    assert "/api/extension_options" in html
    assert "o.key" in html
    assert "d.stale" in html
    assert "extensionOptionsError" in html


def test_extension_options_payload_reports_invalid_file(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    (tmp_path / "extensions.json").write_text(json.dumps({
        "version": 1,
        "analysis_dimensions": [
            {"key": "Bad", "label": "Bad", "prompt_hint": "1-10"}],
    }), encoding="utf-8")
    payload = web_ui.extension_options_payload()
    assert payload["error"] and "extensions.json" in payload["error"]


def test_extension_options_route(monkeypatch):
    import io
    handler = object.__new__(web_ui.Handler)
    handler.path = "/api/extension_options"
    handler.wfile = io.BytesIO()
    monkeypatch.setattr(handler, "send_response", lambda code: None)
    monkeypatch.setattr(handler, "send_header", lambda *args: None)
    monkeypatch.setattr(handler, "end_headers", lambda: None)
    handler.do_GET()
    assert b"clarify_pov" in handler.wfile.getvalue()
    assert b"point_of_view" in handler.wfile.getvalue()


def test_schema_has_one_key_per_extension_dimension():
    prompt = json.dumps(analysis.analysis_prompt("A scene.", [], "developmental"),
                        ensure_ascii=False)
    assert prompt.count('\\"point_of_view\\":') == 1


def test_invalid_utf8_file_raises_extensions_error(tmp_path):
    (tmp_path / "extensions.json").write_bytes(b'{"version": 1}\xff')
    with pytest.raises(core.ExtensionsError):
        core.load_extensions(tmp_path / "extensions.json")


def test_boolean_version_is_rejected():
    with pytest.raises(core.ExtensionsError):
        core.validate_extensions({"version": True})


def test_route_uses_extension_dimension_label():
    payload = web_ui.extension_options_payload()
    labels = {d["key"]: d["label"] for d in payload["dimensions"]}
    assert labels["point_of_view"] == "Point of View"


def test_route_has_no_duplicate_options():
    payload = web_ui.extension_options_payload()
    keys = [o["key"] for o in payload["improve_options"]]
    assert len(keys) == len(set(keys))


def test_missing_file_route_has_no_error(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "BASE", tmp_path)
    assert web_ui.extension_options_payload()["error"] is None


def test_analysis_route_serializes_stale_payload(tmp_path, monkeypatch):
    import io
    monkeypatch.setattr(core, "BASE", tmp_path)
    scenes = tmp_path / "scenes"
    scenes.mkdir()
    (scenes / "scene_01.md").write_text("A scene", encoding="utf-8")
    meta = {"analysis": {"overall_rating": 7, "dimensions": {"prose_quality": 7},
                         "scene": 1, "level": "developmental", "analysis_run": 1},
            "analysis_signature": core.base_signature()}
    (scenes / "scene_01_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    handler = object.__new__(web_ui.Handler)
    handler.path = "/api/analysis/1"
    handler.wfile = io.BytesIO()
    monkeypatch.setattr(handler, "send_response", lambda code: None)
    monkeypatch.setattr(handler, "send_header", lambda *args: None)
    monkeypatch.setattr(handler, "end_headers", lambda: None)
    handler.do_GET()
    body = handler.wfile.getvalue()
    assert b'"stale": true' in body
    assert b"missing_dimensions" in body
