"""Edge cases for analysis.py: checks, prompts, metrics, normalization, IO."""
import json

import pytest

import analysis
import canon
import core
import skills


# ---------- voice_check ----------

def test_voice_check_ignores_unquoted_mentions():
    chars = [{"name": "Ada", "voice_contract": {"forbidden_words": ["never"]}}]
    assert analysis.voice_check("Ada walked in.", chars) == []


def test_voice_check_unclosed_quote_reads_to_end():
    chars = [{"name": "Ada", "voice_contract": {"forbidden_words": ["never"]}}]
    issues = analysis.voice_check('Ada said "never again', chars)
    assert issues == [{"character": "Ada",
                       "issue": "forbidden word 'never' in dialogue",
                       "severity": "warn"}]


def test_voice_check_empty_dialogue_skipped():
    chars = [{"name": "Ada", "voice_contract": {"forbidden_words": ["never"]}}]
    assert analysis.voice_check('Ada said "" never', chars) == []


def test_voice_check_sentence_length_contracts():
    chars = [
        {"name": "Ada", "voice_contract": {"sentence_length": "short"}},
        {"name": "Bob", "voice_contract": {"sentence_length": "long"}},
    ]
    long_speech = '"' + " ".join(["word"] * 30) + '"'
    short_speech = '"hi"'
    issues = analysis.voice_check("Ada said " + long_speech, chars)
    assert any("sentence too long" in i["issue"] for i in issues)
    issues = analysis.voice_check("Bob said " + short_speech, chars)
    assert any("sentence too short" in i["issue"] for i in issues)


def test_voice_check_deduplicates():
    chars = [{"name": "Ada", "voice_contract": {"forbidden_words": ["never"]}}]
    scene = 'Ada said "never"\nAda said "never"'
    assert len(analysis.voice_check(scene, chars)) == 1


# ---------- npc_check ----------

def test_npc_check_ignores_absent_npcs():
    assert analysis.npc_check("Nobody here.", {"Bob": {"voice_tags": ["formal"]}}) == []


def test_npc_check_formal_tag_flags_informal_word():
    issues = analysis.npc_check("Bob said yeah to the plan.",
                                {"Bob": {"voice_tags": ["formal"]}})
    assert [i["issue"] for i in issues] == ["informal word 'yeah' used by formal NPC"]


def test_npc_check_formal_word_outside_window_is_ignored():
    scene = "yeah " + ("x " * 200) + "Bob is far away."
    assert analysis.npc_check(scene, {"Bob": {"voice_tags": ["formal"]}}) == []


def test_npc_check_rough_tag_flags_formal_word():
    issues = analysis.npc_check("Therefore Bob left.",
                                {"Bob": {"voice_tags": ["street"]}})
    assert [i["issue"] for i in issues] == ["formal word 'therefore' used by rough NPC"]


def test_npc_check_unknown_tag_and_empty_registry():
    assert analysis.npc_check("Bob left.", {"Bob": {"voice_tags": ["quiet"]}}) == []
    assert analysis.npc_check("Bob left.", {}) == []
    assert analysis.npc_check("Bob left.", None) == []


def test_npc_check_faction_opposing_words():
    issues = analysis.npc_check("The rebel Bob spoke.",
                                {"Bob": {"faction": "Merchant Council"}})
    assert issues == [{"character": "Bob",
                       "issue": "NPC of faction 'Merchant Council' references opposing "
                                "concept 'rebel'",
                       "severity": "info"}]
    assert analysis.npc_check("Bob is loyal.", {"Bob": {"faction": "Merchant Council"}}) == []
    assert analysis.npc_check("The warden Bob spoke.",
                              {"Bob": {"faction": "Unmarked"}})
    assert analysis.npc_check("Bob spoke.", {"Bob": {"faction": "Unknown"}}) == []


def test_npc_check_deduplicates():
    registry = {"Bob": {"voice_tags": ["formal"]}}
    assert len(analysis.npc_check("yeah Bob. yeah Bob.", registry)) == 1


# ---------- deterministic_scene_checks ----------

def test_deterministic_scene_checks_empty_scene():
    checks = analysis.deterministic_scene_checks("", [])
    assert "short scene (under 100 words)" in checks
    assert "no dialogue detected" in checks


def test_deterministic_scene_checks_long_sentence():
    text = " ".join(["word"] * 46) + ". rest"
    assert "very long sentence (over 45 words)" in analysis.deterministic_scene_checks(text, [])


def test_deterministic_scene_checks_repeated_words():
    text = " ".join(["word"] * 100) + ' "dialogue" no no no no'
    assert "repeated consecutive words" in analysis.deterministic_scene_checks(text, [])


def test_deterministic_scene_checks_clean_scene():
    text = "The cat sat. " * 35 + '"Hello there."'
    assert analysis.deterministic_scene_checks(text, []) == []


# ---------- analysis_prompt ----------

def test_analysis_prompt_includes_canon_and_strips_secrets():
    msgs = analysis.analysis_prompt(
        "scene", [{"name": "Ada", "secrets": ["hidden"], "role": "lead"}],
        lore="lore text", state={"ada": {"hp": 1}}, events=[{"scene": 1}],
        metrics={"word_count": 1})
    system, user = msgs[0]["content"], msgs[1]["content"]
    assert "LORE: lore text" in user
    assert '"name": "Ada"' in user and "hidden" not in user
    assert "STATE:" in user and "EVENTS:" in user
    assert "METRICS (computed):" in user
    assert "Ground in provided lore" in system
    assert "Egyptian Arabic" not in system


def test_analysis_prompt_without_canon_and_arabic():
    msgs = analysis.analysis_prompt("scene", [], level="unknown", language="ar-eg")
    system, user = msgs[0]["content"], msgs[1]["content"]
    assert "No external canon is supplied" in system
    assert "Egyptian Arabic dialect" in system
    assert "LORE:" not in user and "STATE:" not in user and "EVENTS:" not in user
    assert "Focus on all aspects." in system


@pytest.mark.parametrize("level,expected", [
    ("developmental", "structure, pacing"),
    ("line", "prose quality"),
    ("copyedit", "grammar"),
    ("proofread", "typos"),
])
def test_analysis_prompt_level_focus(level, expected):
    assert expected in analysis.analysis_prompt("s", [], level=level)[0]["content"]


def test_analysis_prompt_keeps_full_text_over_12000_chars():
    long_text = "A " * 6500 + "FINAL MARKER"
    assert len(long_text) > 12000
    msgs = analysis.analysis_prompt(long_text, [], "developmental")
    assert long_text in msgs[1]["content"]


# ---------- deterministic_analysis_metrics ----------

def test_metrics_empty_text():
    metrics = analysis.deterministic_analysis_metrics("", [])
    assert metrics["word_count"] == 0
    assert metrics["sentence_count"] == 0
    assert metrics["avg_sentence_length"] == 0
    assert metrics["dialogue_ratio"] == 0
    assert metrics["top_words"] == []
    assert metrics["character_mentions"] == {}


def test_metrics_dialogue_and_character_mentions():
    text = 'Ada said "hello there" and left. Ada returned.'
    metrics = analysis.deterministic_analysis_metrics(
        text, [{"name": "Ada"}, {"name": ""}, {}])
    assert metrics["dialogue_ratio"] > 0
    assert metrics["character_mentions"] == {"Ada": 2}
    assert metrics["sentence_count"] == 2


def test_metrics_top_words_excludes_stopwords_and_short_words():
    metrics = analysis.deterministic_analysis_metrics(
        "the dragon dragon dragon a an is to dragon", [])
    assert metrics["top_words"][0] == "dragon"


# ---------- normalize_analysis ----------

def test_normalize_flat_dimensions():
    data = analysis.normalize_analysis({"pacing": 9}, {})
    assert data["dimensions"] == {"pacing": 9}
    assert data["overall_rating"] == 9


@pytest.mark.parametrize("value", ["bad", None, [], {"x": 1}])
def test_normalize_bad_dimension_values_become_five(value):
    data = analysis.normalize_analysis({"dimensions": {"pacing": value}}, {})
    assert data["dimensions"]["pacing"] == 5


def test_normalize_clamps_dimensions_and_mean():
    data = analysis.normalize_analysis({"dimensions": {"a": 0, "b": 99, "c": 5.9}}, {})
    assert data["dimensions"] == {"a": 1, "b": 10, "c": 5}
    assert data["overall_rating"] == 5


def test_normalize_no_dimensions_sets_error():
    data = analysis.normalize_analysis({}, {})
    assert data["overall_rating"] is None
    assert data["llm_error"] == "Model returned no dimension ratings"
    assert data["improvement_plan"].startswith("1. Review and refine prose quality.")


def test_normalize_keeps_existing_error_when_no_dimensions():
    data = analysis.normalize_analysis({"llm_error": "earlier"}, {})
    assert data["llm_error"] == "earlier"


def test_normalize_invalid_overall_rating_becomes_none():
    data = analysis.normalize_analysis({"overall_rating": "bad"}, {})
    assert data["overall_rating"] is None


def test_normalize_clamps_overall_rating():
    assert analysis.normalize_analysis({"overall_rating": 99}, {})["overall_rating"] == 10
    assert analysis.normalize_analysis({"overall_rating": 0}, {})["overall_rating"] == 1


def test_normalize_filters_placeholder_strengths_and_weaknesses():
    data = analysis.normalize_analysis({
        "dimensions": {"pacing": 5},
        "strengths": ["specific strength citing exact text", "real strength", 3],
        "weaknesses": [
            {"issue": "specific issue citing exact text", "severity": "major"},
            "junk",
            {"issue": "real issue", "severity": "major or minor"},
            {"issue": "another", "severity": None},
        ],
    }, {})
    assert data["strengths"] == ["real strength"]
    assert [(w["issue"], w["severity"]) for w in data["weaknesses"]] == [
        ("real issue", "minor"), ("another", "minor")]


def test_normalize_placeholder_plan_rebuilt_from_weaknesses():
    data = analysis.normalize_analysis({
        "dimensions": {"pacing": 5},
        "weaknesses": [{"issue": "first", "severity": "minor"},
                       {"issue": "second", "severity": "major"}],
        "improvement_plan": "<numbered list of concrete changes>",
    }, {})
    assert data["improvement_plan"] == "1. Address: first\n2. Address: second"


def test_normalize_top_level_issue_becomes_weakness():
    data = analysis.normalize_analysis(
        {"dimensions": {"pacing": 5}, "issue": "real issue", "severity": "major"}, {})
    assert data["weaknesses"] == [{"issue": "real issue", "severity": "major"}]


def test_normalize_top_level_placeholder_issue_ignored():
    data = analysis.normalize_analysis({
        "dimensions": {"pacing": 5}, "issue": "specific issue citing exact text"}, {})
    assert data["weaknesses"] == []


def test_normalize_top_level_issue_placeholder_severity():
    data = analysis.normalize_analysis(
        {"dimensions": {"pacing": 5}, "issue": "real", "severity": "major|minor"}, {})
    assert data["weaknesses"] == [{"issue": "real", "severity": "minor"}]


def test_normalize_non_list_strengths_and_weaknesses():
    data = analysis.normalize_analysis(
        {"dimensions": {"pacing": 5}, "strengths": "x", "weaknesses": "y"}, {})
    assert data["strengths"] == []
    assert data["weaknesses"] == []


def test_is_analysis_placeholder():
    assert analysis._is_analysis_placeholder(None) is True
    assert analysis._is_analysis_placeholder("  ") is True
    assert analysis._is_analysis_placeholder("<anything>") is True
    assert analysis._is_analysis_placeholder("real text") is False


# ---------- analyze_scene ----------

def _patch_canon(monkeypatch):
    monkeypatch.setattr(canon, "canon_context",
                        lambda: ("lore", [], {}, []))


def test_analyze_scene_missing_file(project):
    assert analysis.analyze_scene(1) is None


def test_analyze_scene_success_writes_meta(project, monkeypatch):
    scene = project / "scenes" / "scene_01.md"
    scene.write_text("Some prose.", encoding="utf-8")
    _patch_canon(monkeypatch)
    monkeypatch.setattr(analysis.llm, "llm_call",
                        lambda *a, **k: json.dumps({"dimensions": {"pacing": 8}}))
    data = analysis.analyze_scene(1)
    assert data["overall_rating"] == 8
    assert data["scene"] == 1
    assert data["analysis_run"] == 1
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["chat_run_counter"] == 1
    assert meta["analysis"]["overall_rating"] == 8


def test_analyze_scene_returns_cache_when_meta_signature_matches(project, monkeypatch):
    scene = project / "scenes" / "scene_01.md"
    scene.write_text("prose", encoding="utf-8")
    cached = {"overall_rating": 9, "dimensions": {"pacing": 9},
              "scene_hash": core.sha256_file(scene)}
    (project / "scenes" / "scene_01_meta.json").write_text(
        json.dumps({"analysis": cached, "analysis_signature": core.analysis_signature()}),
        encoding="utf-8")
    _patch_canon(monkeypatch)
    monkeypatch.setattr(analysis.llm, "llm_call",
                        lambda *a, **k: json.dumps({"dimensions": {"pacing": 1}}))
    assert analysis.analyze_scene(1)["overall_rating"] == 9


def test_analyze_scene_injects_skills_into_prompt(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("A fight breaks out.", encoding="utf-8")
    _patch_canon(monkeypatch)
    skills.save_skill("fight.md", "Fight rules", "fight", True, "Keep spatial clarity.")
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured["messages"] = messages
        return json.dumps({"dimensions": {"pacing": 7}})

    monkeypatch.setattr(analysis.llm, "llm_call", fake_llm)
    analysis.analyze_scene(1)
    assert "Keep spatial clarity." in captured["messages"][0]["content"]


def test_analyze_scene_reruns_when_skills_change(project, monkeypatch):
    monkeypatch.setattr(core, "DIMENSION_ORDER", core.base_dimension_order())
    monkeypatch.setattr(core, "EXTENSIONS", {"analysis_dimensions": [],
                                             "improve_options": []}, raising=False)
    (project / "scenes" / "scene_01.md").write_text("prose", encoding="utf-8")
    _patch_canon(monkeypatch)
    skills.save_skill("style.md", "Style", "always", True, "First body")
    calls = []

    def fake_llm(model, messages, *a, **k):
        calls.append(messages)
        return json.dumps({"dimensions": {"pacing": 7}})

    monkeypatch.setattr(analysis.llm, "llm_call", fake_llm)
    analysis.analyze_scene(1)
    analysis.analyze_scene(1)
    assert len(calls) == 1
    skills.save_skill("style.md", "Style", "always", True, "Second body")
    analysis.analyze_scene(1)
    assert len(calls) == 2
    assert "Second body" in calls[1][0]["content"]


def test_analyze_scene_retries_after_empty_payload(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("prose", encoding="utf-8")
    _patch_canon(monkeypatch)
    responses = iter([json.dumps({}), json.dumps({"dimensions": {"pacing": 7}})])
    monkeypatch.setattr(analysis.llm, "llm_call", lambda *a, **k: next(responses))
    assert analysis.analyze_scene(1)["overall_rating"] == 7


def test_analyze_scene_llm_exception_returns_error(project, monkeypatch):
    (project / "scenes" / "scene_02.md").write_text("prose", encoding="utf-8")
    _patch_canon(monkeypatch)

    def boom(*a, **k):
        raise RuntimeError("offline")

    monkeypatch.setattr(analysis.llm, "llm_call", boom)
    assert analysis.analyze_scene(2) == {"error": "offline", "scene": 2}


def test_analyze_scene_no_data_returns_default_error(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("prose", encoding="utf-8")
    _patch_canon(monkeypatch)
    monkeypatch.setattr(analysis.llm, "llm_call", lambda *a, **k: "not json at all")
    result = analysis.analyze_scene(1)
    assert result["scene"] == 1
    assert result["error"]


def test_analyze_scene_rejects_scene_over_limit(project, monkeypatch):
    scene = project / "scenes" / "scene_01.md"
    _patch_canon(monkeypatch)
    calls = []

    def fake_llm(*a, **k):
        calls.append(a)
        return json.dumps({"dimensions": {"pacing": 8}})

    monkeypatch.setattr(analysis.llm, "llm_call", fake_llm)
    scene.write_text("x" * core.CHAPTER_MAX_CHARS, encoding="utf-8")
    result = analysis.analyze_scene(1)
    assert result.get("error") != "scene_too_long"
    assert len(calls) == 1

    scene.write_text("x" * (core.CHAPTER_MAX_CHARS + 1), encoding="utf-8")
    result = analysis.analyze_scene(1)
    assert result == {
        "error": "scene_too_long",
        "limit": core.CHAPTER_MAX_CHARS,
        "input_chars": core.CHAPTER_MAX_CHARS + 1,
        "scene": 1,
    }
    assert len(calls) == 1


def test_analyze_scene_bad_meta_json_propagates(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("prose", encoding="utf-8")
    (project / "scenes" / "scene_01_meta.json").write_text("{bad", encoding="utf-8")
    _patch_canon(monkeypatch)
    with pytest.raises(json.JSONDecodeError):
        analysis.analyze_scene(1)


# ---------- save_analysis_plan ----------

def test_save_analysis_plan_missing_meta(project):
    assert analysis.save_analysis_plan(1, "plan") is False


def test_save_analysis_plan_invalid_json(project):
    (project / "scenes" / "scene_01_meta.json").write_text("{bad", encoding="utf-8")
    assert analysis.save_analysis_plan(1, "plan") is False


def test_save_analysis_plan_creates_analysis_block(project):
    (project / "scenes" / "scene_01_meta.json").write_text("{}", encoding="utf-8")
    assert analysis.save_analysis_plan(1, "plan") is True
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["analysis"]["improvement_plan"] == "plan"
    assert meta["analysis"]["plan_edited"] is True


# ---------- load_analysis ----------

def test_load_analysis_missing_and_invalid(project):
    assert analysis.load_analysis(1) is None
    (project / "scenes" / "scene_01_meta.json").write_text("{bad", encoding="utf-8")
    assert analysis.load_analysis(1) is None


def test_load_analysis_non_dict_returns_value(project):
    (project / "scenes" / "scene_01_meta.json").write_text(
        json.dumps({"analysis": "text"}), encoding="utf-8")
    assert analysis.load_analysis(1) == "text"
    (project / "scenes" / "scene_01_meta.json").write_text(
        json.dumps({"analysis": None}), encoding="utf-8")
    assert analysis.load_analysis(1) is None


def test_load_analysis_stale_signature_adds_missing_dimensions(project):
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps({
        "analysis": {"dimensions": {"pacing": 8}},
        "analysis_signature": "old",
    }), encoding="utf-8")
    data = analysis.load_analysis(1)
    assert data["stale"] is True
    assert data["rated_total"] == 1
    assert data["rated_denominator"] == len(core.DIMENSION_ORDER)
    assert "pacing" not in data["missing_dimensions"]


def test_load_analysis_current_signature_returns_as_is(project):
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps({
        "analysis": {"dimensions": {"pacing": 8}},
        "analysis_signature": core.analysis_signature(),
    }), encoding="utf-8")
    assert analysis.load_analysis(1) == {"dimensions": {"pacing": 8}}
