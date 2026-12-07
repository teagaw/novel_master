"""Edge cases for cli.py: the terminal loop with mocked input and llm."""
import builtins
import json

import chat
import cli
import core
import skills


def _patch(monkeypatch, inputs, llm_calls, audit=None):
    answers = iter(inputs)
    monkeypatch.setattr(builtins, "input", lambda prompt="": next(answers))
    calls = iter(llm_calls)

    def fake_llm(*a, **k):
        item = next(calls)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(cli.llm, "llm_call", fake_llm)
    if audit is not None:
        monkeypatch.setattr(cli, "apply_audit_extras", lambda data: None)


def _scene_raw(text="Prose.", choices=("A", "B")):
    body = "SCENE:\n" + text + "\n\nCHOICES:\n"
    body += "\n".join(f"{i}. {c}" for i, c in enumerate(choices, 1))
    return body


def test_main_generates_scene_and_quits(project, monkeypatch, capsys):
    _patch(monkeypatch, ["", "", "q"], [_scene_raw(), {}])
    cli.main()
    assert (project / "scenes" / "scene_01.md").read_text(encoding="utf-8") == "Prose."
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["choices"] == ["A", "B"]
    assert "NOVEL STUDIO" in capsys.readouterr().out


def test_main_uses_suggested_and_stores_choice(project, monkeypatch):
    (project / "kb").mkdir()
    (project / "kb" / ".last_choice.txt").write_text("Old choice", encoding="utf-8")
    _patch(monkeypatch, ["", "", "2", "go on", "", "q"],
           [_scene_raw("First."), {}, _scene_raw("Second."), {}])
    cli.main()
    assert (core.kb_path("last_choice")).read_text(encoding="utf-8") == "B"


def test_main_text_choice_stored(project, monkeypatch):
    (project / "kb").mkdir()
    _patch(monkeypatch, ["", "", "custom direction", "", "", "q"],
           [_scene_raw(), {}, _scene_raw("Two."), {}])
    cli.main()
    assert (core.kb_path("last_choice")).read_text(encoding="utf-8") == "custom direction"


def test_main_llm_failure_continues(project, monkeypatch):
    _patch(monkeypatch, ["", "", "", "", "q"], [RuntimeError("offline"), _scene_raw(), {}])
    cli.main()
    assert (project / "scenes" / "scene_01.md").exists()


def test_main_auditor_failure_still_saves(project, monkeypatch, capsys):
    _patch(monkeypatch, ["", "", "q"], [_scene_raw(), RuntimeError("audit down")])
    cli.main()
    assert (project / "scenes" / "scene_01.md").exists()
    assert "Auditor failed" in capsys.readouterr().out


def test_main_state_updates_event_and_scene_level(project, monkeypatch):
    _patch(monkeypatch, ["", "", "1", "", "", "q"],
           [_scene_raw(), json.dumps({"state_updates": {"c1": {"location": "x"}},
                                      "events": [{"summary": "e"}]}),
            _scene_raw("Two."), json.dumps({"state_updates": {"c1": {"status": "hurt"}},
                                            "events": []})])
    cli.main()
    log = (core.kb_path("events") / "event_log.jsonl").read_text(
        encoding="utf-8").splitlines()
    record = json.loads(log[0])
    assert record["state_updates"] == {"c1": {"location": "x"}}
    state = json.loads(core.kb_path("state").read_text(encoding="utf-8"))
    assert state["c1"]["status"] == "hurt"


def _capture_prompt(monkeypatch, inputs, replies):
    answers = iter(inputs)
    monkeypatch.setattr(builtins, "input", lambda prompt="": next(answers))
    calls = iter(replies)
    captured = {}

    def fake_llm(model, messages, *a, **k):
        captured.setdefault("messages", messages)
        return next(calls)

    monkeypatch.setattr(cli.llm, "llm_call", fake_llm)
    return captured


def test_main_injects_skills_into_prompt(project, monkeypatch):
    skills.save_skill("style.md", "Style", "always", True, "Keep spatial clarity.")
    captured = _capture_prompt(monkeypatch, ["", "", "q"], [_scene_raw(), "{}"])
    cli.main()
    assert "Keep spatial clarity." in captured["messages"][0]["content"]


def test_main_passes_feedback_as_constraints(project, monkeypatch):
    monkeypatch.setattr(cli, "recent_feedback", lambda n=5: "FEEDBACK_MARKER")
    captured = _capture_prompt(monkeypatch, ["", "", "q"], [_scene_raw(), "{}"])
    cli.main()
    assert "FEEDBACK CONSTRAINTS" in captured["messages"][0]["content"]


def test_main_passes_writing_directives(project, monkeypatch):
    (project / "project_config.json").write_text(
        json.dumps({"pov": "first person"}), encoding="utf-8")
    captured = _capture_prompt(monkeypatch, ["", "", "q"], [_scene_raw(), "{}"])
    cli.main()
    assert "POV: first person" in captured["messages"][0]["content"]


def test_main_passes_previous_chat_notes(project, monkeypatch):
    answers = iter(["", "", "q"])
    monkeypatch.setattr(builtins, "input", lambda prompt="": next(answers))
    replies = iter([_scene_raw("One."), "{}"])
    monkeypatch.setattr(cli.llm, "llm_call", lambda *a, **k: next(replies))
    monkeypatch.setattr(cli, "next_scene_number", lambda: 2)
    seen = {}
    monkeypatch.setattr(cli.chat, "recent_chat_notes",
                        lambda n: seen.update(scene=n) or "NOTE")
    prompts = []
    monkeypatch.setattr(cli, "showrunner_prompt", lambda *a, **k: prompts.append(k) or [])
    cli.main()
    assert seen["scene"] == 1
    assert prompts[0]["chat_notes"] == "NOTE"


def test_main_prints_deterministic_scene_checks(project, monkeypatch, capsys):
    _patch(monkeypatch, ["", "", "q"], [_scene_raw("Prose."), "{}"])
    cli.main()
    out = capsys.readouterr().out
    assert "Scene checks:" in out and "no dialogue detected" in out


def test_main_prints_rule_based_issues(project, monkeypatch, capsys):
    monkeypatch.setattr(cli, "voice_check",
                        lambda scene, chars: [{"severity": "warn",
                                               "character": "Ada",
                                               "issue": "forbidden word"}])
    _patch(monkeypatch, ["", "", "q"], [_scene_raw(), {}])
    cli.main()
    out = capsys.readouterr().out
    assert "Checks:" in out
    assert "[warn] Ada: forbidden word" in out
