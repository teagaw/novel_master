"""Step 6.0.7 characterization tests for current cache and option behavior.

These tests pin behavior that exists today; they are not TDD red tests for new code.
"""
import json

import core
import generation
import import_pipeline
import llm
import studio
import analysis


def test_old_cache_returned_as_is(tmp_path, monkeypatch):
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

    def fake_showrunner(*args):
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
