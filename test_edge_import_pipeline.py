"""Edge cases for import_pipeline.py: scene splitting, import, analyze, improve."""
import json

import pytest

import chat
import core
import import_pipeline
import skills
import studio


def _words(n):
    return " ".join(["word"] * n)


# ---------- split_into_scenes ----------

def test_split_empty_text():
    assert import_pipeline.split_into_scenes("") == []
    assert import_pipeline.split_into_scenes("   \n\n  ") == []


def test_split_normalizes_crlf():
    assert import_pipeline.split_into_scenes("a\r\n\r\nb") == ["a\n\nb"]


@pytest.mark.parametrize("separator", ["---", "***", "* * *"])
def test_split_honors_scene_separators(separator):
    text = "one\n" + separator + "\ntwo"
    assert import_pipeline.split_into_scenes(text) == ["one", "two"]


def test_split_target_words_creates_multiple_scenes():
    text = _words(10) + "\n\n" + _words(10) + "\n\n" + _words(10)
    scenes = import_pipeline.split_into_scenes(text, target_words=10)
    assert len(scenes) == 3


def test_split_small_paragraphs_stay_together():
    text = "short one\n\nshort two\n\nshort three"
    assert import_pipeline.split_into_scenes(text, target_words=100) == [text]


def test_split_never_flushes_below_half_target():
    # 2-word paragraphs with target 10: current_wc < 5, so no flush occurs.
    text = _words(2) + "\n\n" + _words(2)
    assert len(import_pipeline.split_into_scenes(text, target_words=10)) == 1


# ---------- import_novel ----------

def _patch_import(monkeypatch, project, existing=None, always_fail=False):
    existing = set(existing or [])
    created = []
    switched = []
    commits = []

    def fake_create(name, language="en", genre="", subgenre=""):
        created.append((name, language, genre, subgenre))
        if always_fail:
            return False
        return name not in existing

    def fake_kb(key):
        if key == "scenes":
            return project / "scenes"
        if key == "lore":
            return project / "lore.md"
        return project / key

    monkeypatch.setattr(studio, "create_project", fake_create)
    monkeypatch.setattr(studio, "switch_project", lambda name: switched.append(name) or True)
    monkeypatch.setattr(studio, "kb_path", fake_kb)
    monkeypatch.setattr(studio, "git_commit_scene", lambda n, message=None: commits.append((n, message)))
    monkeypatch.setattr(import_pipeline.llm, "llm_call",
                        lambda *a, **k: json.dumps({"events": []}))
    return created, switched, commits


def test_import_empty_text_returns_error(project, monkeypatch):
    created, _, _ = _patch_import(monkeypatch, project)
    assert import_pipeline.import_novel("  ") == {"ok": False, "error": "Empty text"}
    assert created == []


def test_import_happy_path_writes_scenes_meta_snapshots_and_lore(project, monkeypatch):
    created, switched, commits = _patch_import(monkeypatch, project)
    result = import_pipeline.import_novel("First scene.\n\n---\n\nSecond scene.", name="my_novel")
    assert result == {"ok": True, "name": "my_novel", "scene_count": 2}
    assert created[0][0] == "my_novel"
    assert switched == ["my_novel"]
    for n in (1, 2):
        assert (project / "scenes" / f"scene_{n:02d}.md").exists()
        meta = json.loads((project / "scenes" / f"scene_{n:02d}_meta.json").read_text(encoding="utf-8"))
        assert meta["scene"] == n and meta["status"] == "accepted"
        assert len(meta["hash"]) == 64
        assert (project / "scenes" / f"scene_{n:02d}_snapshot.md").exists()
    lore = (project / "lore.md").read_text(encoding="utf-8")
    assert "First scene." in lore
    assert commits == [(2, "imported novel: 2 scenes")]


def test_import_sanitizes_name(project, monkeypatch):
    created, _, _ = _patch_import(monkeypatch, project)
    result = import_pipeline.import_novel("Text.", name="My Novel!")
    assert result["name"] == "My_Novel_"
    assert created[0][0] == "My_Novel_"


def test_import_blank_name_defaults(project, monkeypatch):
    created, _, _ = _patch_import(monkeypatch, project)
    result = import_pipeline.import_novel("Text.", name="   ")
    assert result["name"] == "imported_novel"
    assert created[0][0] == "imported_novel"


def test_import_duplicate_name_suffixes(project, monkeypatch):
    created, _, _ = _patch_import(monkeypatch, project, existing={"dup"})
    result = import_pipeline.import_novel("Text.", name="dup")
    assert result["name"] == "dup_2"
    assert [c[0] for c in created] == ["dup", "dup_2"]


def test_import_gives_up_after_100_collisions(project, monkeypatch):
    created, _, _ = _patch_import(monkeypatch, project, always_fail=True)
    result = import_pipeline.import_novel("Text.", name="x")
    assert result == {"ok": False, "error": "Too many projects with similar name"}
    assert len(created) == 100


def test_import_preserves_custom_lore(project, monkeypatch):
    _patch_import(monkeypatch, project)
    (project / "lore.md").write_text("Custom lore", encoding="utf-8")
    import_pipeline.import_novel("Text.")
    assert (project / "lore.md").read_text(encoding="utf-8") == "Custom lore"


def test_import_replaces_template_lore(project, monkeypatch):
    _patch_import(monkeypatch, project)
    (project / "lore.md").write_text("# World Lore\n\n(describe your world here)", encoding="utf-8")
    import_pipeline.import_novel("Premise text.")
    lore = (project / "lore.md").read_text(encoding="utf-8")
    assert "Imported novel. Premise:\nPremise text." in lore


def test_import_audits_each_scene(project, monkeypatch):
    _patch_import(monkeypatch, project)
    monkeypatch.setattr(import_pipeline.llm, "llm_call",
                        lambda *a, **k: json.dumps({"events": [{"type": "action", "summary": "S"}]}))
    import_pipeline.import_novel("First.\n\n---\n\nSecond.")
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [e["scene"] for e in log] == [1, 2]
    for n in (1, 2):
        meta = json.loads((project / "scenes" / f"scene_{n:02d}_meta.json").read_text(encoding="utf-8"))
        assert meta["events"][0]["summary"] == "S"


def test_import_auditor_failure_is_non_fatal(project, monkeypatch):
    _patch_import(monkeypatch, project)
    monkeypatch.setattr(import_pipeline.llm, "llm_call",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    result = import_pipeline.import_novel("First.\n\n---\n\nSecond.")
    assert result["ok"] is True and result["scene_count"] == 2
    for n in (1, 2):
        meta = json.loads((project / "scenes" / f"scene_{n:02d}_meta.json").read_text(encoding="utf-8"))
        assert meta["events"] == []


# ---------- analyze_chapter ----------

def _patch_analysis(monkeypatch):
    calls = []

    def fake_llm(model, messages, max_tokens, temperature, **kwargs):
        calls.append({"model": model, "messages": messages, "json_mode": kwargs.get("json_mode")})
        response = fake_llm.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    fake_llm.responses = []
    monkeypatch.setattr(import_pipeline.llm, "llm_call", fake_llm)
    monkeypatch.setattr(studio, "deterministic_analysis_metrics", lambda text, chars: {"words": len(text.split())})
    monkeypatch.setattr(studio, "analysis_prompt", lambda text, chars, level, language, lore, state, events, metrics, skills_block="": [{"role": "user", "content": text + skills_block}])
    monkeypatch.setattr(studio, "normalize_analysis", lambda data, metrics: dict(data))
    return fake_llm, calls


def test_analyze_empty_text(project, monkeypatch):
    _, calls = _patch_analysis(monkeypatch)
    assert import_pipeline.analyze_chapter("   ") == {"error": "Empty text"}
    assert calls == []


def test_analyze_success_sets_level_and_estimate(project, monkeypatch):
    fake, calls = _patch_analysis(monkeypatch)
    fake.responses = [json.dumps({"dimensions": {"prose_quality": 7}, "overall_rating": 7})]
    result = import_pipeline.analyze_chapter(_words(1400))
    assert result["level"] == "developmental"
    assert result["estimated_scenes"] == 3
    assert result["llm_enhanced"] is True
    assert "llm_error" not in result
    assert calls[0]["json_mode"] is True


def test_analyze_chapter_injects_skills(project, monkeypatch):
    skills.save_skill("fight.md", "Fight rules", "fight", True, "Keep spatial clarity.")
    fake, calls = _patch_analysis(monkeypatch)
    fake.responses = [json.dumps({"dimensions": {"prose_quality": 7}, "overall_rating": 7})]
    import_pipeline.analyze_chapter("A fight breaks out.")
    assert "Keep spatial clarity." in calls[0]["messages"][0]["content"]


def test_analyze_retries_after_error_payload(project, monkeypatch):
    fake, calls = _patch_analysis(monkeypatch)
    fake.responses = [json.dumps({"error": "bad"}), json.dumps({"dimensions": {"pacing": 5}})]
    result = import_pipeline.analyze_chapter("Text.")
    assert result["dimensions"] == {"pacing": 5}
    assert len(calls) == 2


def test_analyze_no_dimensions_sets_error(project, monkeypatch):
    fake, calls = _patch_analysis(monkeypatch)
    fake.responses = [json.dumps({}), json.dumps({})]
    result = import_pipeline.analyze_chapter("Text.")
    assert result["llm_error"] == "Model returned no dimension ratings"
    assert result["improvement_plan"].startswith("Deep analysis unavailable")
    assert len(calls) == 2


def test_analyze_llm_exception_sets_error_and_stops(project, monkeypatch):
    fake, calls = _patch_analysis(monkeypatch)
    fake.responses = [RuntimeError("offline")]
    result = import_pipeline.analyze_chapter("Text.")
    assert result["llm_error"] == "offline"
    assert len(calls) == 1


def test_analyze_language_detection(project, monkeypatch):
    fake, calls = _patch_analysis(monkeypatch)
    captured = {}
    monkeypatch.setattr(studio, "analysis_prompt",
                        lambda text, chars, level, language, *a: captured.update(language=language) or [])
    fake.responses = [json.dumps({"dimensions": {"pacing": 5}})]
    import_pipeline.analyze_chapter("مرحبا بالعالم")
    assert captured["language"] == "ar-eg"


def test_analyze_chapter_rejects_over_limit_before_model(project, monkeypatch):
    _, calls = _patch_analysis(monkeypatch)
    text = "x" * (core.CHAPTER_MAX_CHARS + 1)
    assert import_pipeline.analyze_chapter(text) == {
        "error": "chapter_too_long",
        "limit": core.CHAPTER_MAX_CHARS,
        "input_chars": core.CHAPTER_MAX_CHARS + 1,
    }
    assert calls == []


def test_analyze_chapter_length_boundary_including_trailing_whitespace(project, monkeypatch):
    fake, calls = _patch_analysis(monkeypatch)
    fake.responses = [json.dumps({"dimensions": {"prose_quality": 7}, "overall_rating": 7})]
    at_limit = "x" * core.CHAPTER_MAX_CHARS
    result = import_pipeline.analyze_chapter(at_limit)
    assert result.get("error") != "chapter_too_long"
    assert len(calls) == 1

    result = import_pipeline.analyze_chapter(at_limit + " ")
    assert result == {
        "error": "chapter_too_long",
        "limit": core.CHAPTER_MAX_CHARS,
        "input_chars": core.CHAPTER_MAX_CHARS + 1,
    }
    assert len(calls) == 1


# ---------- improve_scene ----------

def _patch_improve(monkeypatch, showrunner="Improved prose.", audit='{"events": []}'):
    calls = []
    captured = {}

    def fake_llm(model, messages, max_tokens, temperature, **kwargs):
        calls.append({"model": model, "json_mode": kwargs.get("json_mode")})
        if len(calls) == 1:
            return showrunner
        if isinstance(audit, Exception):
            raise audit
        return audit

    def fake_showrunner(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return []

    monkeypatch.setattr(import_pipeline.llm, "llm_call", fake_llm)
    monkeypatch.setattr(studio, "showrunner_prompt", fake_showrunner)
    monkeypatch.setattr(studio, "retrieve_relevant_scenes", lambda *a: "HISTORY")
    monkeypatch.setattr(studio, "recent_feedback", lambda n=5: "FEEDBACK")
    monkeypatch.setattr(studio, "auditor_prompt", lambda *a: [])
    return calls, captured


def _scene(project, text="Original prose.", meta=True):
    (project / "scenes" / "scene_01.md").write_text(text, encoding="utf-8")
    if meta:
        (project / "scenes" / "scene_01_meta.json").write_text('{"status": "accepted"}', encoding="utf-8")


def test_improve_missing_scene(project, monkeypatch):
    calls, _ = _patch_improve(monkeypatch)
    assert import_pipeline.improve_scene(1, ["expand"]) == {"ok": False, "error": "Scene not found"}
    assert calls == []


def test_improve_happy_path(project, monkeypatch):
    _scene(project)
    calls, captured = _patch_improve(
        monkeypatch, showrunner="SCENE:\nNew prose.\n\nCHOICES:\n1. Go\n2. Stay")
    result = import_pipeline.improve_scene(1, ["expand"], direction="Add rain", level="line")
    assert result["ok"] is True
    assert result["scene"] == 1
    assert result["original"] == "Original prose."
    assert result["improved"] == "New prose."
    assert result["choices"] == ["Go", "Stay"]
    assert result["audit"] == {"events": []}
    assert len(calls) == 2 and calls[1]["json_mode"] is True
    improve_dir = captured["args"][4]
    assert core.IMPROVE_OPTIONS["expand"] in improve_dir
    assert "Add rain" in improve_dir
    assert "Focus on prose quality" in improve_dir


def test_improve_passes_chat_notes(project, monkeypatch):
    _scene(project)
    calls, captured = _patch_improve(
        monkeypatch, showrunner="SCENE:\nNew prose.\n\nCHOICES:\n1. Go")
    monkeypatch.setattr(import_pipeline.chat, "recent_chat_notes", lambda n: "NOTE")
    import_pipeline.improve_scene(1, [])
    assert captured["kwargs"]["chat_notes"] == "NOTE"


def test_improve_injects_skills_into_prompt(project, monkeypatch):
    _scene(project, text="A fight breaks out.")
    skills.save_skill("style.md", "Style", "always", True, "Keep spatial clarity.")
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured.setdefault("messages", messages)
        return "SCENE:\nImproved.\n\nCHOICES:\n1. Go"

    monkeypatch.setattr(import_pipeline.llm, "llm_call", fake_llm)
    monkeypatch.setattr(studio, "retrieve_relevant_scenes", lambda *a: "HISTORY")
    monkeypatch.setattr(studio, "recent_feedback", lambda n=5: "FEEDBACK")
    monkeypatch.setattr(studio, "auditor_prompt", lambda *a: [])
    import_pipeline.improve_scene(1, [])
    assert "Keep spatial clarity." in captured["messages"][0]["content"]


def test_improve_passes_feedback_as_constraints(project, monkeypatch):
    _scene(project)
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured.setdefault("messages", messages)
        return "SCENE:\nImproved.\n\nCHOICES:\n1. Go"

    monkeypatch.setattr(import_pipeline.llm, "llm_call", fake_llm)
    monkeypatch.setattr(studio, "retrieve_relevant_scenes", lambda *a: "HISTORY")
    monkeypatch.setattr(studio, "recent_feedback", lambda n=5: "FEEDBACK_MARKER")
    monkeypatch.setattr(studio, "auditor_prompt", lambda *a: [])
    import_pipeline.improve_scene(1, [])
    assert "FEEDBACK CONSTRAINTS" in captured["messages"][0]["content"]


def test_improve_passes_writing_directives(project, monkeypatch):
    _scene(project)
    (project / "project_config.json").write_text(
        json.dumps({"pov": "first person"}), encoding="utf-8")
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured.setdefault("messages", messages)
        return "SCENE:\nImproved.\n\nCHOICES:\n1. Go"

    monkeypatch.setattr(import_pipeline.llm, "llm_call", fake_llm)
    monkeypatch.setattr(studio, "retrieve_relevant_scenes", lambda *a: "HISTORY")
    monkeypatch.setattr(studio, "recent_feedback", lambda n=5: "FEEDBACK")
    monkeypatch.setattr(studio, "auditor_prompt", lambda *a: [])
    import_pipeline.improve_scene(1, [])
    assert "POV: first person" in captured["messages"][0]["content"]


def test_improve_unknown_option_dropped(project, monkeypatch):
    _scene(project)
    _, captured = _patch_improve(monkeypatch)
    import_pipeline.improve_scene(1, ["not_a_real_option"], level="unknown")
    assert captured["args"][4] == "Improve this scene's prose quality."


@pytest.mark.parametrize("level,focus", [
    ("developmental", "Focus on structure"),
    ("line", "Focus on prose quality"),
    ("copyedit", "Fix grammar"),
    ("proofread", "Fix typos"),
    ("unknown", None),
])
def test_improve_level_focus(project, monkeypatch, level, focus):
    _scene(project)
    _, captured = _patch_improve(monkeypatch)
    import_pipeline.improve_scene(1, [], level=level)
    improve_dir = captured["args"][4]
    if focus is None:
        assert "Focus on" not in improve_dir
    else:
        assert focus in improve_dir


def test_improve_creates_snapshot_when_missing(project, monkeypatch):
    _scene(project)
    _patch_improve(monkeypatch)
    import_pipeline.improve_scene(1, [])
    assert (project / "scenes" / "scene_01_snapshot.md").read_text(encoding="utf-8") == "Original prose."


def test_improve_preserves_existing_snapshot(project, monkeypatch):
    _scene(project)
    (project / "scenes" / "scene_01_snapshot.md").write_text("old snapshot", encoding="utf-8")
    _patch_improve(monkeypatch)
    import_pipeline.improve_scene(1, [])
    assert (project / "scenes" / "scene_01_snapshot.md").read_text(encoding="utf-8") == "old snapshot"


def test_improve_empty_model_output(project, monkeypatch):
    _scene(project)
    calls, _ = _patch_improve(monkeypatch, showrunner="Here's a thinking process:\nno prose")
    result = import_pipeline.improve_scene(1, [])
    assert result == {"ok": False, "error": "The model returned reasoning instead of prose. Try again."}
    assert len(calls) == 1


def test_improve_auditor_failure_is_non_fatal(project, monkeypatch):
    _scene(project)
    _patch_improve(monkeypatch, audit=RuntimeError("auditor down"))
    result = import_pipeline.improve_scene(1, [])
    assert result["ok"] is True
    assert result["audit"] is None


def test_improve_auditor_garbage_is_non_fatal(project, monkeypatch):
    _scene(project)
    _patch_improve(monkeypatch, audit="not json")
    assert import_pipeline.improve_scene(1, [])["audit"] is None


def test_improve_without_meta_or_canon_files(project, monkeypatch):
    _scene(project, meta=False)
    _patch_improve(monkeypatch)
    assert import_pipeline.improve_scene(1, [])["ok"] is True
