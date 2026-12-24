"""Phase 0.5 characterization tests.

These record current behavior, not desired behavior. They are fast, mocked, and
write only under tmp_path. Rules A and B re-point them after the extraction.
"""
import builtins
import json
from pathlib import Path

import studio
import llm
import core
import import_pipeline
import web_ui


SCENE = (
    "SCENE:\n"
    'Mira stepped into the glass market. "You are late," said Orin.\n\n'
    "CHOICES:\n"
    "1. Follow Orin.\n"
    "2. Leave the market.\n"
    "3. Ask about the package.\n"
)

AUDIT = {
    "events": [
        {
            "type": "action",
            "actor": "c1",
            "summary": "Mira entered the glass market",
            "target": None,
            "uncertain": False,
            "state_updates": {
                "c1": {"location": "glass market", "inventory_add": ["token"]}
            },
        }
    ],
    "characters_present": ["c1"],
    "location": "glass market",
    "state_updates": {"c1": {"location": "glass market"}},
    "plot_threads": [],
    "timeline_entry": {
        "scene": 1,
        "date": "day 1",
        "duration": "1 hour",
        "location": "glass market",
        "characters_present": ["c1"],
    },
    "npc_updates": [],
    "knowledge_updates": {},
}


def _make_novel(tmp_path):
    (tmp_path / "world_lore.md").write_text("# World Lore\n\nA city of glass.\n", encoding="utf-8")
    chars = [{
        "id": "c1",
        "name": "Mira",
        "role": "protagonist",
        "voice": "clipped",
        "voice_contract": {},
        "secrets": [],
        "goals": [],
        "speech_quirks": [],
    }]
    (tmp_path / "characters.json").write_text(json.dumps(chars), encoding="utf-8")
    (tmp_path / "project_config.json").write_text(
        json.dumps({"language": "en", "genre": "", "subgenre": ""}), encoding="utf-8")
    return chars


def _pin(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "BASE", tmp_path)
    monkeypatch.setattr(core, "CONFIG", {
        "showrunner_model": "test-showrunner",
        "auditor_model": "test-auditor",
        "max_tokens_showrunner": 200,
        "max_tokens_auditor": 200,
        "temperature": 0.7,
    })


def _fake(calls, scene=SCENE, audit=AUDIT):
    def fake(model, messages, max_tokens, temperature, scene_ref=None, json_mode=False):
        calls.append({"model": model, "json_mode": json_mode, "scene_ref": scene_ref})
        return json.dumps(audit) if json_mode else scene
    return fake


def _tree(root):
    if not root.exists():
        return {}
    return {
        p.relative_to(root).as_posix(): (p.stat().st_mtime_ns, p.stat().st_size)
        for p in root.rglob("*") if p.is_file()
    }


def test_generate_one_stream_fast(tmp_path, monkeypatch):
    real_projects = Path(studio.__file__).parent / "projects"
    before = _tree(real_projects)
    _make_novel(tmp_path)
    _pin(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(llm, "llm_call", _fake(calls))

    events = list(web_ui.generate_one_stream("Mira enters the market", "keep it tense"))

    assert calls == [
        {"model": "test-showrunner", "json_mode": False, "scene_ref": 1},
        {"model": "test-auditor", "json_mode": True, "scene_ref": 1},
    ]
    kinds = [kind for kind, _ in events]
    assert kinds[0] == "stage"
    assert kinds[-1] == "done"
    done = events[-1][1]
    assert done["scene_number"] == 1
    assert done["events"], "audit-success path must produce events"
    assert done["state"]["c1"]["location"] == "glass market"
    state_file = tmp_path / "kb" / "characters" / "state.json"
    assert state_file.exists(), "state write must land under tmp_path"
    assert (tmp_path / "kb" / "scenes" / "scene_01.md").exists()
    assert _tree(real_projects) == before, "real projects/ must not be touched"


def test_main_entry_point(tmp_path, monkeypatch):
    _make_novel(tmp_path)
    _pin(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(llm, "llm_call", _fake(calls))
    answers = iter(["A chase through the glass market.", "", "q"])
    monkeypatch.setattr(builtins, "input", lambda *a, **k: next(answers))

    studio.main()

    assert len(calls) == 2
    assert [c["json_mode"] for c in calls] == [False, True]
    assert (tmp_path / "kb" / "scenes" / "scene_01.md").exists()


def test_add_scene_entry_point(tmp_path, monkeypatch):
    _make_novel(tmp_path)
    _pin(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(llm, "llm_call", _fake(calls))

    result = studio.add_scene("Draft text.", improve=True)

    assert result["ok"] is True
    assert result["scene"] == 1
    assert result["choices"]
    assert len(calls) == 2
    assert [c["json_mode"] for c in calls] == [False, True]
    assert (tmp_path / "kb" / "scenes" / "scene_01.md").exists()


def test_improve_scene_entry_point(tmp_path, monkeypatch):
    _make_novel(tmp_path)
    _pin(monkeypatch, tmp_path)
    scenes = tmp_path / "kb" / "scenes"
    scenes.mkdir(parents=True)
    (scenes / "scene_01.md").write_text("Mira waited.", encoding="utf-8")
    (scenes / "scene_01_meta.json").write_text(json.dumps({"scene": 1}), encoding="utf-8")
    calls = []
    monkeypatch.setattr(llm, "llm_call", _fake(calls))

    result = import_pipeline.improve_scene(1, ["expand"], "more tension")

    assert result["ok"] is True
    assert result["improved"]
    assert [c["json_mode"] for c in calls] == [False, True]
    assert (scenes / "scene_01_snapshot.md").exists()


def test_analyze_chapter_flat_keys(tmp_path, monkeypatch):
    _pin(monkeypatch, tmp_path)
    flat = {"overall_rating": 7, "prose_quality": 8, "improvement_plan": "Fix pacing."}
    monkeypatch.setattr(llm, "llm_call", lambda *a, **k: json.dumps(flat))

    result = import_pipeline.analyze_chapter("Mira walked into the market and waited.")

    assert result["llm_error"] == "Model returned no dimension ratings"
    assert result.get("llm_enhanced") is True
    assert result["improvement_plan"] == (
        "Deep analysis unavailable. Re-run analysis when the model is reachable.")
