"""Edge cases for chat.py: history IO, action validation, reply parsing, prompts."""
import json

import chat
import core
import events
import pytest


def _ctx(**overrides):
    ctx = {"scene": 1, "scene_text": "", "lore": "", "chars": [], "state": None,
           "analysis": None, "plan": "", "skills": "", "language": "en",
           "scene_hash": None, "analysis_run": 0}
    ctx.update(overrides)
    return ctx


# ---------- history IO ----------

def test_load_chat_skips_blank_and_invalid_lines(project):
    path = chat.chat_path(1)
    path.write_text('\n{"role": "user"}\nnot json\n{"role": "assistant"}\n', encoding="utf-8")
    assert chat.load_chat(1) == [{"role": "user"}, {"role": "assistant"}]


def test_load_chat_missing_file(project):
    assert chat.load_chat(9) == []


def test_append_chat_creates_dirs_and_keeps_unicode(project):
    chat.append_chat(2, [{"role": "user", "content": "مرحبا"}])
    assert chat.load_chat(2)[0]["content"] == "مرحبا"


def test_append_chat_appends_to_existing(project):
    chat.append_chat(3, [{"role": "user", "content": "one"}])
    chat.append_chat(3, [{"role": "assistant", "content": "two"}])
    assert [m["content"] for m in chat.load_chat(3)] == ["one", "two"]


def test_clear_chat_missing_and_present(project):
    assert chat.clear_chat(4) is False
    chat.append_chat(4, [{"role": "user"}])
    assert chat.clear_chat(4) is True
    assert chat.clear_chat(4) is False


# ---------- recent_chat_notes ----------

def test_recent_chat_notes_formats_and_limits(project):
    chat.append_chat(1, [{"role": "user", "content": "Keep it tense"},
                         {"role": "assistant", "content": "Agreed"}])
    notes = chat.recent_chat_notes(1)
    assert "Author: Keep it tense" in notes and "Assistant: Agreed" in notes


def test_recent_chat_notes_empty(project):
    assert chat.recent_chat_notes(1) == ""


def test_recent_chat_notes_skips_bad_entries_and_caps(project):
    chat.append_chat(1, [{"role": "user", "content": "one"},
                         {"role": "system", "content": "nope"},
                         {"role": "assistant", "content": 3},
                         {"role": "assistant", "content": "two"}])
    assert chat.recent_chat_notes(1) == "Author: one\nAssistant: two"
    assert chat.recent_chat_notes(1, max_chars=5) == "Autho"


# ---------- action validation ----------

@pytest.mark.parametrize("action", [None, "x", [], {"type": "other"}, {}])
def test_validate_action_rejects_non_actions(action):
    assert chat._validate_action(action) is None


def test_validate_action_accepts_minimal_payload():
    assert chat._validate_action({"type": "rewrite_plan", "args": {"text": "Plan"}}) == {
        "type": "rewrite_plan", "args": {"text": "Plan"}}


def test_validate_action_missing_args_is_rejected():
    assert chat._validate_action({"type": "rewrite_plan"}) is None


def test_validate_action_non_dict_args_is_rejected():
    assert chat._validate_action({"type": "rewrite_plan", "args": "text"}) is None


@pytest.mark.parametrize("text", ["", "   ", 3, None])
def test_validate_action_rejects_bad_text(text):
    assert chat._validate_action({"type": "rewrite_plan", "args": {"text": text}}) is None


def test_validate_action_boundary_lengths():
    assert chat._validate_action({"type": "rewrite_plan", "args": {"text": "x" * 4000}})
    assert chat._validate_action({"type": "rewrite_plan", "args": {"text": "x" * 4001}}) is None


# ---------- reply parsing ----------

def test_split_chat_reply_empty():
    assert chat.split_chat_reply("") == ("", [])


def test_split_chat_reply_whitespace_kept_verbatim():
    assert chat.split_chat_reply("   ") == ("   ", [])


@pytest.mark.parametrize("first", ["Here's a thinking process:", "thinking process:",
                                   "Analyze user input", "Let's outline", "Step 1:",
                                   "The user is asking"])
def test_split_chat_reply_rejects_reasoning(first):
    text, actions = chat.split_chat_reply(first + "\nbody")
    assert "reasoning instead of a reply" in text
    assert actions == []


def test_split_chat_reply_fenced_action_and_text():
    raw = 'Reply text.\n```json\n{"actions": [{"type": "rewrite_plan", "args": {"text": "New"}}]}\n```'
    text, actions = chat.split_chat_reply(raw)
    assert text == "Reply text."
    assert actions == [{"type": "rewrite_plan", "args": {"text": "New"}}]


def test_split_chat_reply_filters_invalid_actions():
    raw = '```json\n{"actions": [{"type": "nope"}, {"type": "rewrite_plan", "args": {"text": "ok"}}]}\n```'
    assert chat.split_chat_reply(raw)[1] == [{"type": "rewrite_plan", "args": {"text": "ok"}}]


def test_split_chat_reply_uses_last_fence():
    raw = ('first ```json\n{"actions": []}\n``` middle '
           '```json\n{"actions": [{"type": "rewrite_plan", "args": {"text": "last"}}]}\n```')
    text, actions = chat.split_chat_reply(raw)
    assert actions[0]["args"]["text"] == "last"
    assert text.endswith("middle")


@pytest.mark.parametrize("fence", [
    "```json\nnot json\n```",
    "```json\n[]\n```",
    "```json\n{\"actions\": \"x\"}\n```",
])
def test_split_chat_reply_malformed_fence_keeps_text(fence):
    text, actions = chat.split_chat_reply("before\n" + fence)
    assert actions == []
    assert text == "before\n" + fence


def test_split_chat_reply_bare_trailing_action_block():
    raw = 'Before.\n{"actions": [{"type": "rewrite_plan", "args": {"text": "P"}}]}'
    text, actions = chat.split_chat_reply(raw)
    assert text == "Before."
    assert actions[0]["args"]["text"] == "P"


def test_split_chat_reply_invalid_bare_json_kept():
    raw = 'Before.\n{"actions": [}'
    assert chat.split_chat_reply(raw) == (raw, [])


def test_split_chat_reply_bare_block_with_invalid_json_is_kept():
    raw = 'Before.\n{"actions": [bad]}'
    assert chat.split_chat_reply(raw) == (raw, [])


def test_detect_language_arabic_and_english():
    assert chat._detect_language("hello") == "en"
    assert chat._detect_language("مرحبا") == "ar-eg"


# ---------- chat_context ----------

def test_chat_context_minimal(project):
    ctx = chat.chat_context(1)
    assert ctx["scene"] == 1
    assert ctx["scene_text"] == ""
    assert ctx["chars"] == []
    assert ctx["state"] is None
    assert ctx["analysis"] is None
    assert ctx["plan"] == ""
    assert ctx["language"] == "en"
    assert "markers" not in ctx
    assert ctx["analysis_run"] == 0


def test_chat_context_truncates_scene_and_reads_lore(project):
    (project / "scenes" / "scene_01.md").write_text("x" * 5000, encoding="utf-8")
    (project / "world_lore.md").write_text("lore", encoding="utf-8")
    ctx = chat.chat_context(1)
    assert len(ctx["scene_text"]) == 4000
    assert ctx["lore"] == "lore"


def test_chat_context_filters_invalid_characters_and_secrets(project):
    (project / "characters.json").write_text(json.dumps([
        {"id": "c1", "name": "A", "secrets": ["s"]}, "junk", 3]), encoding="utf-8")
    assert chat.chat_context(1)["chars"] == [{"id": "c1", "name": "A"}]


def test_chat_context_invalid_characters_json_yields_empty(project):
    (project / "characters.json").write_text("{bad", encoding="utf-8")
    assert chat.chat_context(1)["chars"] == []


def test_chat_context_loads_state_only_when_file_exists(project):
    assert chat.chat_context(1)["state"] is None
    (project / "character_state.json").write_text('{"c1": {}}', encoding="utf-8")
    assert chat.chat_context(1)["state"] == {"c1": {}}


def test_chat_context_meta_analysis_and_plan_fallback(project):
    meta = {"analysis": {"improvement_plan": "Plan from analysis", "analysis_run": 5,
                          "scene_hash": "abc"}}
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    ctx = chat.chat_context(1)
    assert ctx["analysis"]["analysis_run"] == 5
    assert ctx["plan"] == "Plan from analysis"
    assert ctx["analysis_run"] == 5
    assert "markers" not in ctx
    assert ctx["scene_hash"] == "abc"


def test_chat_context_explicit_plan_wins(project):
    meta = {"analysis": {"improvement_plan": "from analysis"}}
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    assert chat.chat_context(1, plan="mine")["plan"] == "mine"


def test_chat_context_blank_plan_falls_back(project):
    meta = {"analysis": {"improvement_plan": "from analysis"}}
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    assert chat.chat_context(1, plan="   ")["plan"] == "from analysis"


def test_chat_context_non_dict_analysis_is_none(project):
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps({"analysis": []}), encoding="utf-8")
    assert chat.chat_context(1)["analysis"] is None


def test_chat_context_analysis_excluded_toggle(project):
    meta = {"analysis": {"overall_rating": 7}}
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    assert chat.chat_context(1, include_analysis=False)["analysis"] is None


def test_chat_context_chat_run_counter_wins_and_bad_type_ignored(project):
    meta = {"analysis": {"analysis_run": 3}, "chat_run_counter": 9}
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    assert chat.chat_context(1)["analysis_run"] == 9
    meta["chat_run_counter"] = "bad"
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    assert chat.chat_context(1)["analysis_run"] == 3


def test_chat_context_language_from_config_and_arabic_scene(project):
    (project / "project_config.json").write_text('{"language": "ar-eg"}', encoding="utf-8")
    assert chat.chat_context(1)["language"] == "ar-eg"
    (project / "project_config.json").write_text('{"language": "en"}', encoding="utf-8")
    (project / "scenes" / "scene_01.md").write_text("مرحبا", encoding="utf-8")
    assert chat.chat_context(1)["language"] == "ar-eg"


def test_chat_context_includes_skills_block(project):
    skills_dir = core.kb_path("skills")
    skills_dir.mkdir(parents=True)
    (skills_dir / "s.md").write_text("---\nname: S\ntrigger: always\n---\nBody", encoding="utf-8")
    assert "--- Skill: S ---" in chat.chat_context(1)["skills"]


def test_chat_context_collects_fact_support(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    events.append_event({"event_id": 1, "scene": 1, "type": "action", "summary": "Ada finds the key"})
    ctx = chat.chat_context(1)
    assert ctx["fact_support"][0]["summary"] == "Ada finds the key"


# ---------- chat_prompt ----------

def test_chat_prompt_english_system_and_scene_slice():
    msgs = chat.chat_prompt(_ctx(scene_text="abcd"), [], "hi")
    system = msgs[0]["content"]
    assert system.startswith("You are a candid co-writer")
    assert "Discuss in English." in system
    assert "Actions available: rewrite_plan" in system
    assert "SCENE (first 4 of 4 chars):\nabcd" in msgs[-1]["content"]
    assert msgs[-1]["content"].endswith("AUTHOR MESSAGE:\nhi")


def test_chat_prompt_arabic_directive():
    msgs = chat.chat_prompt(_ctx(language="ar-eg"), [], "hi")
    assert "Egyptian Arabic dialect" in msgs[0]["content"]


def test_chat_prompt_optional_sections_omitted():
    content = chat.chat_prompt(_ctx(), [], "hi")[-1]["content"]
    for section in ("ANALYSIS:", "IMPROVEMENT PLAN:", "LORE:", "CHARACTERS:"):
        assert section not in content


def test_chat_prompt_includes_all_sections():
    content = chat.chat_prompt(_ctx(
        scene_text="scene", analysis={"overall_rating": 7}, plan="plan", lore="lore",
        chars=[{"name": "A"}], skills="SKILL BLOCK"), [], "hi")[-1]["content"]
    for piece in ("ANALYSIS:", "IMPROVEMENT PLAN:", "LORE:", "CHARACTERS:", "SKILL BLOCK"):
        assert piece in content


def test_chat_prompt_includes_fact_support():
    ctx = {"scene_text": "", "lore": "", "chars": [], "skills": "", "analysis": None,
           "plan": "", "language": "en", "fact_support": [{"summary": "Ada finds the key"}]}
    msgs = chat.chat_prompt(ctx, [], "why?")
    assert "FACT SUPPORT" in msgs[0]["content"]


def test_chat_prompt_stale_warning(project):
    (project / "scenes" / "scene_01.md").write_text("new text", encoding="utf-8")
    content = chat.chat_prompt(_ctx(analysis={"overall_rating": 7}, scene_hash="old"), [], "hi")[-1]["content"]
    assert "WARNING: the scene text changed after this analysis" in content


def test_chat_prompt_no_stale_warning_when_hash_matches(project):
    path = project / "scenes" / "scene_01.md"
    path.write_text("new text", encoding="utf-8")
    import hashlib
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    content = chat.chat_prompt(_ctx(analysis={"overall_rating": 7}, scene_hash=digest), [], "hi")[-1]["content"]
    assert "WARNING" not in content


def test_chat_prompt_no_stale_warning_without_scene_file(project):
    content = chat.chat_prompt(_ctx(analysis={"overall_rating": 7}, scene_hash="old"), [], "hi")[-1]["content"]
    assert "WARNING" not in content


def test_chat_prompt_history_sanitization():
    history = [
        {"role": "system", "content": "not a role"},
        "junk",
        {"role": "assistant", "content": "a" * 600, "actions": [{"type": "rewrite_plan"}]},
        {"role": "user", "content": "u" * 1600},
        {"role": "assistant", "content": "latest", "actions": [{"type": "rewrite_plan"}]},
    ]
    msgs = chat.chat_prompt(_ctx(), history, "hi")
    roles = [m["role"] for m in msgs]
    assert roles == ["system", "user", "assistant", "user", "assistant", "user"]
    assert msgs[2]["content"] == "[proposed a plan rewrite]"
    assert len(msgs[3]["content"]) == 1500
    assert msgs[4]["content"] == "latest"


def test_chat_prompt_empty_history():
    assert len(chat.chat_prompt(_ctx(), [], "hi")) == 2


# ---------- draft_chat_prompt ----------

def test_draft_chat_prompt_includes_draft_and_analysis():
    msgs = chat.draft_chat_prompt(
        "Mira hides the writ.", {"overall_rating": 5, "improvement_plan": "Tighten act two."},
        [], "Why is pacing low?")
    system, last = msgs[0]["content"], msgs[-1]["content"]
    assert "Mira hides the writ." in system
    assert "Tighten act two." in system
    assert last == "Why is pacing low?"


def test_draft_chat_prompt_arabic_message_directive():
    msgs = chat.draft_chat_prompt("نص", {}, [], "لماذا التقييم منخفض؟")
    assert "Egyptian Arabic" in msgs[0]["content"]


def test_draft_chat_prompt_filters_history_and_omits_empty_analysis():
    msgs = chat.draft_chat_prompt(
        "Draft", {}, [{"role": "system", "content": "no"},
                      {"role": "user", "content": "hi"},
                      {"role": "assistant", "content": 3},
                      "bad"], "more")
    assert [m["role"] for m in msgs] == ["system", "user", "user"]
    assert "ANALYSIS" not in msgs[0]["content"]


def test_draft_chat_prompt_caps_draft_and_history():
    msgs = chat.draft_chat_prompt("D" * 13000, {}, [{"role": "user", "content": "u" * 5000}], "hi")
    assert "D" * 12000 in msgs[0]["content"]
    assert "D" * 12001 not in msgs[0]["content"]
    assert len(msgs[1]["content"]) == 4000


def test_draft_chat_prompt_keeps_last_ten_history_turns():
    history = [{"role": "user", "content": str(i)} for i in range(12)]
    msgs = chat.draft_chat_prompt("d", {}, history, "m")
    assert [m["content"] for m in msgs[1:-1]] == [str(i) for i in range(2, 12)]
