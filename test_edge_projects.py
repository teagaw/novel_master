"""Edge cases for projects.py: discovery, summaries, CRUD, branches, styles."""
import json
import subprocess
from pathlib import Path

import pytest

import core
import projects


def _mk(project, name, config=None, scenes=None):
    root = project / "projects" / name
    root.mkdir(parents=True)
    if config is not None:
        (root / "project_config.json").write_text(
            config if isinstance(config, str) else json.dumps(config), encoding="utf-8")
    if scenes:
        (root / "scenes").mkdir(exist_ok=True)
        for filename, text in scenes.items():
            (root / "scenes" / filename).write_text(text, encoding="utf-8")
    return root


# ---------- list_projects ----------

def test_list_projects_without_directory(project):
    assert projects.list_projects() == []


def test_list_projects_filters_files_and_sorts(project):
    _mk(project, "zeta")
    _mk(project, "alpha")
    (project / "projects" / "note.txt").write_text("x", encoding="utf-8")
    assert projects.list_projects() == ["alpha", "zeta"]


# ---------- project_summaries ----------

def test_project_summaries_without_directory(project):
    assert projects.project_summaries() == []


def test_project_summaries_defaults_and_skips_files(project):
    (project / "projects").mkdir()
    _mk(project, "empty")
    (project / "projects" / "loose.txt").write_text("x", encoding="utf-8")
    summary = projects.project_summaries()
    assert len(summary) == 1
    assert summary[0]["name"] == "empty"
    assert summary[0]["genre"] == ""
    assert summary[0]["subgenre"] == ""
    assert summary[0]["language"] == "en"
    assert summary[0]["scene_count"] == 0
    assert summary[0]["last_scene_preview"] == ""
    assert summary[0]["last_modified"].endswith("+00:00")


def test_project_summaries_reads_config(project):
    _mk(project, "cfg", config={"genre": "sci-fi", "subgenre": "space",
                                "language": "ar-eg"})
    out = projects.project_summaries()[0]
    assert (out["genre"], out["subgenre"], out["language"]) == ("sci-fi", "space", "ar-eg")


@pytest.mark.parametrize("config,expected", [
    ({"genre": 5, "subgenre": None, "language": 3}, ("5", "", "en")),
    ({"genre": None, "subgenre": 4.2, "language": ""}, ("", "4.2", "en")),
    ("{bad json", ("", "", "en")),
    ("[]", ("", "", "en")),
])
def test_project_summaries_coerces_config_values(project, config, expected):
    _mk(project, "cfg", config=config)
    out = projects.project_summaries()[0]
    assert (out["genre"], out["subgenre"], out["language"]) == expected


def test_project_summaries_oserror_reading_config_is_ignored(project, monkeypatch):
    _mk(project, "cfg", config={"genre": "g"})
    real_read = Path.read_text

    def failing(self, *a, **k):
        if self.name == "project_config.json":
            raise OSError("locked")
        return real_read(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", failing)
    assert projects.project_summaries()[0]["genre"] == ""


def test_project_summaries_uses_highest_scene_for_preview(project):
    _mk(project, "sc", scenes={
        "scene_01.md": "first", "scene_02.md": "second preview", "notes.md": "x"})
    out = projects.project_summaries()[0]
    assert out["scene_count"] == 2
    assert out["last_scene_preview"] == "second preview"


def test_project_summaries_coerces_non_string_lore(project):
    assert projects.create_project("loreco", lore=5) is True
    assert "5" in (project / "projects" / "loreco" / "world_lore.md").read_text(
        encoding="utf-8")


def test_project_summaries_unreadable_scene_preview_falls_back(project, monkeypatch):
    _mk(project, "sc", scenes={"scene_01.md": "text"})
    real_read = Path.read_text

    def failing(self, *a, **k):
        if self.name.startswith("scene_"):
            raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad")
        return real_read(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", failing)
    assert projects.project_summaries()[0]["last_scene_preview"] == ""


@pytest.mark.parametrize("attribute", ["stat"])
def test_project_summaries_scene_stat_oserror(project, monkeypatch, attribute):
    _mk(project, "sc", scenes={"scene_01.md": "text"})
    real_stat = Path.stat

    def failing(self, *a, **k):
        if self.name.startswith("scene_"):
            raise OSError("gone")
        return real_stat(self, *a, **k)

    monkeypatch.setattr(Path, "is_file", lambda self: True)
    monkeypatch.setattr(Path, "stat", failing)
    out = projects.project_summaries()[0]
    assert out["scene_count"] == 1
    assert out["last_modified"].endswith("+00:00")


def test_project_summaries_sorts_by_modified_then_name(project, monkeypatch):
    _mk(project, "a")
    _mk(project, "b")
    real_read = Path.read_text

    class FakeDatetime:
        @staticmethod
        def fromtimestamp(value, tz=None):
            class D:
                def isoformat(self):
                    return "2020-01-01T00:00:00+00:00"
            return D()

        @staticmethod
        def now(tz=None):
            class D:
                def isoformat(self):
                    return "2020-01-01T00:00:00+00:00"
            return D()

    monkeypatch.setattr(projects, "datetime", FakeDatetime)
    monkeypatch.setattr(Path, "read_text", real_read)
    assert [s["name"] for s in projects.project_summaries()] == ["a", "b"]


class _BrokenDatetime:
    @staticmethod
    def fromtimestamp(value, tz=None):
        raise OSError("bad timestamp")

    @staticmethod
    def now(tz=None):
        class D:
            def isoformat(self):
                return "fallback"
        return D()


def test_project_summaries_bad_scene_mtime_falls_back_to_now(project, monkeypatch):
    _mk(project, "sc", scenes={"scene_01.md": "text"})
    monkeypatch.setattr(projects, "datetime", _BrokenDatetime)
    assert projects.project_summaries()[0]["last_modified"] == "fallback"


def test_project_summaries_bad_project_mtime_falls_back_to_now(project, monkeypatch):
    _mk(project, "empty")
    monkeypatch.setattr(projects, "datetime", _BrokenDatetime)
    assert projects.project_summaries()[0]["last_modified"] == "fallback"


# ---------- active_project_name / switch_project ----------

def test_active_project_name_default(project):
    assert projects.active_project_name() == "default"


def test_active_project_name_reads_valid_file(project):
    _mk(project, "one")
    _mk(project, "two")
    (project / "active_project.txt").write_text("two\n", encoding="utf-8")
    assert projects.active_project_name() == "two"


@pytest.mark.parametrize("content", ["", "  \n", "missing"])
def test_active_project_name_bad_file_falls_back_to_first(project, content):
    _mk(project, "one")
    (project / "active_project.txt").write_text(content, encoding="utf-8")
    assert projects.active_project_name() == "one"


def test_switch_project_missing_and_success(project):
    assert projects.switch_project("nope") is False
    _mk(project, "one")
    assert projects.switch_project("one") is True
    assert (project / "active_project.txt").read_text(encoding="utf-8") == "one"


# ---------- create_project ----------

@pytest.mark.parametrize("name", ["", "   ", None, 3, "a/b", "a\\b", "a..b"])
def test_create_project_rejects_invalid_names(project, name):
    assert projects.create_project(name) is False


def test_create_project_rejects_duplicate(project):
    assert projects.create_project("dup") is True
    assert projects.create_project("dup") is False


def test_create_project_writes_defaults(project):
    assert projects.create_project("novel") is True
    root = project / "projects" / "novel"
    assert (root / "scenes").is_dir()
    assert (root / "events").is_dir()
    for sub in ("styles", "characters", "world", "timeline"):
        assert (root / "kb" / sub).is_dir()
    structure = json.loads((root / "structure.json").read_text(encoding="utf-8"))
    assert structure["active_chapter"] == "c1"
    assert structure["parts"][0]["name"] == "Part I"
    assert (root / "world_lore.md").read_text(encoding="utf-8") == (
        "# World Lore\n\n(describe your world here)\n")
    assert json.loads((root / "characters.json").read_text(encoding="utf-8")) == []
    assert json.loads((root / "character_state.json").read_text(encoding="utf-8")) == {}
    assert json.loads((root / "npc_registry.json").read_text(encoding="utf-8")) == {}
    assert json.loads((root / "plot_threads.json").read_text(encoding="utf-8")) == []
    assert json.loads((root / "timeline.json").read_text(encoding="utf-8")) == []
    cfg = json.loads((root / "project_config.json").read_text(encoding="utf-8"))
    assert cfg == {"language": "en", "genre": "", "subgenre": "", "premise": "",
                   "pov": "", "tense": "", "tone": ""}
    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert agents == "# novel\n\nLanguage: en\n"


def test_create_project_premise_lore_and_agents_metadata(project):
    assert projects.create_project(
        "meta", language="ar-eg", genre="fantasy", subgenre="epic",
        premise="A premise.", lore="Lore text.", pov="first", tense="past",
        tone="dark") is True
    root = project / "projects" / "meta"
    lore = (root / "world_lore.md").read_text(encoding="utf-8")
    assert lore == "# World Lore\n\nA premise.\n\nLore text.\n"
    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "Language: ar-eg" in agents
    assert "Genre: fantasy / epic" in agents
    assert "POV: first" in agents
    assert "Tense: past" in agents
    assert "Tone: dark" in agents
    assert "Premise: A premise." in agents


def test_create_project_coerces_non_string_premise_lore(project):
    assert projects.create_project("coerce", premise=5, lore=None) is True
    root = project / "projects" / "coerce"
    assert "5" in (root / "world_lore.md").read_text(encoding="utf-8")
    cfg = json.loads((root / "project_config.json").read_text(encoding="utf-8"))
    assert cfg["premise"] == "5"


def test_create_project_builds_characters(project):
    chars = [
        {"name": "A", "role": 5, "secrets": "not-a-list", "voice_contract": {"x": 1}},
        {"name": "B", "role": None, "goals": ["g"], "speech_quirks": ["q"]},
        "junk",
        None,
    ]
    assert projects.create_project("chars", characters=chars) is True
    built = json.loads((project / "projects" / "chars" / "characters.json").read_text(encoding="utf-8"))
    assert [c["id"] for c in built] == ["c1", "c2", "c3", "c4"]
    assert built[0]["role"] == "5"
    assert built[0]["secrets"] == []
    assert built[0]["voice_contract"] == {"x": 1}
    assert built[1]["role"] == ""
    assert built[1]["goals"] == ["g"]
    assert built[2]["name"] == ""
    assert built[3]["name"] == ""


def test_create_project_rejects_duplicate_character_names(project):
    assert projects.create_project("dupes", characters=[
        {"name": "A"}, {"name": "A"}]) is False
    assert not (project / "projects" / "dupes").exists()


def test_create_project_duplicate_check_ignores_empty_names(project):
    assert projects.create_project("blanks", characters=[
        {"name": ""}, {"name": ""}, {"name": None}]) is True


def test_create_project_non_list_characters_becomes_empty(project):
    assert projects.create_project("nochars", characters="A,B") is True
    assert json.loads((project / "projects" / "nochars" / "characters.json")
                      .read_text(encoding="utf-8")) == []


def test_create_project_samples_creates_style_skill(project):
    assert projects.create_project("styled", samples="He said, \"hi.\" Go.") is True
    skill = core.kb_path("skills") / "styled_voice.md"
    assert skill.exists()
    assert "Dialogue:" in skill.read_text(encoding="utf-8")


# ---------- delete_project ----------

@pytest.mark.parametrize("name", ["", "  ", None, "a/b", "a\\b", "..", "."])
def test_delete_project_rejects_invalid_names(project, name):
    assert projects.delete_project(name) is False


def test_delete_project_missing_or_file(project):
    assert projects.delete_project("missing") is False
    (project / "projects").mkdir()
    (project / "projects" / "file.txt").write_text("x", encoding="utf-8")
    assert projects.delete_project("file.txt") is False


def test_delete_project_refuses_last_project(project):
    _mk(project, "only")
    assert projects.delete_project("only") is False
    assert (project / "projects" / "only").exists()


def test_delete_project_success(project):
    _mk(project, "one")
    _mk(project, "two")
    assert projects.delete_project("one") is True
    assert not (project / "projects" / "one").exists()


def test_delete_active_project_switches_to_remaining(project, monkeypatch):
    _mk(project, "one")
    _mk(project, "two")
    (project / "active_project.txt").write_text("two", encoding="utf-8")
    seen = []
    monkeypatch.setattr(projects, "active_project_name", lambda: "two")
    monkeypatch.setattr(projects, "switch_project", lambda name: seen.append(name) or True)
    assert projects.delete_project("two") is True
    assert seen == ["one"]


# ---------- branches ----------

def test_list_branches_without_git(project):
    assert projects.list_branches() == ["main"]


def test_list_branches_reads_git_output(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 0, stdout="main\nfeature/x\n\n", stderr=""))
    assert projects.list_branches() == ["main", "feature/x"]


def test_list_branches_empty_output_falls_back(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 0, stdout="", stderr=""))
    assert projects.list_branches() == ["main"]


def test_list_branches_failure_logs_and_falls_back(project, monkeypatch):
    (project / ".git").mkdir()
    logged = []
    monkeypatch.setattr(core, "log_failure", lambda op, exc: logged.append(op))
    monkeypatch.setattr(projects, "log_failure", lambda op, exc: logged.append(op))

    def boom(*a, **k):
        raise OSError("git missing")

    monkeypatch.setattr(subprocess, "run", boom)
    assert projects.list_branches() == ["main"]
    assert logged == ["list_branches"]


def test_current_branch_without_git(project):
    assert projects.current_branch() == "main"


def test_current_branch_reads_output(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 0, stdout="feature\n", stderr=""))
    assert projects.current_branch() == "feature"


def test_current_branch_blank_output_falls_back(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 0, stdout="  \n", stderr=""))
    assert projects.current_branch() == "main"


def test_current_branch_failure_logs(project, monkeypatch):
    (project / ".git").mkdir()
    logged = []
    monkeypatch.setattr(projects, "log_failure", lambda op, exc: logged.append(op))

    def boom(*a, **k):
        raise subprocess.SubprocessError("bad")

    monkeypatch.setattr(subprocess, "run", boom)
    assert projects.current_branch() == "main"
    assert logged == ["current_branch"]


def test_create_branch_without_git(project):
    assert projects.create_branch("feature") is False


@pytest.mark.parametrize("name", ["", "  ", "a/b", "a\\b", "a..b", "has space", None])
def test_create_branch_rejects_invalid_names(project, name):
    (project / ".git").mkdir()
    assert projects.create_branch(name) is False


def test_create_branch_rejects_existing(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(projects, "list_branches", lambda: ["main", "feature"])
    assert projects.create_branch("feature") is False


def test_create_branch_checkout_failure(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(projects, "list_branches", lambda: ["main"])
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 1, stdout="", stderr="exists"))
    assert projects.create_branch("feature") is False


def test_create_branch_success_writes_meta(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(projects, "list_branches", lambda: ["main"])
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert projects.create_branch("feature", from_scene=3) is True
    assert calls[0][:4] == ["git", "-C", str(project), "checkout"]
    meta = json.loads((project / "branch_meta.json").read_text(encoding="utf-8"))
    assert meta["name"] == "feature"
    assert meta["parent"] is None
    assert meta["divergence_scene"] == 3
    assert meta["created"].endswith("+00:00")


def test_create_branch_exception_logs(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(projects, "list_branches", lambda: ["main"])
    logged = []
    monkeypatch.setattr(projects, "log_failure", lambda op, exc: logged.append(op))

    def boom(*a, **k):
        raise OSError("no git")

    monkeypatch.setattr(subprocess, "run", boom)
    assert projects.create_branch("feature") is False
    assert logged == ["create_branch"]


def test_switch_branch_without_git(project):
    assert projects.switch_branch("feature") is False


def test_switch_branch_unknown(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(projects, "list_branches", lambda: ["main"])
    assert projects.switch_branch("feature") is False


def test_switch_branch_success_and_failure(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(projects, "list_branches", lambda: ["main", "feature"])
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 0, stdout="", stderr=""))
    assert projects.switch_branch("feature") is True
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 1, stdout="", stderr="dirty"))
    assert projects.switch_branch("feature") is False


def test_switch_branch_exception_logs(project, monkeypatch):
    (project / ".git").mkdir()
    monkeypatch.setattr(projects, "list_branches", lambda: ["main", "feature"])
    logged = []
    monkeypatch.setattr(projects, "log_failure", lambda op, exc: logged.append(op))

    def boom(*a, **k):
        raise OSError("no git")

    monkeypatch.setattr(subprocess, "run", boom)
    assert projects.switch_branch("feature") is False
    assert logged == ["switch_branch"]


# ---------- create_style_from_samples ----------

def test_create_style_empty_text(project):
    body = projects.create_style_from_samples("empty", [])
    assert "average 0 words" in body
    assert "about 0% of lines" in body


def test_create_style_measures_text_and_sanitizes_filename(project):
    body = projects.create_style_from_samples(
        "My Voice!", ['He said. She ran! "Hi?"', "Plain line"])
    assert "average 1.8 words" in body
    assert "about 50.0% of lines" in body
    path = core.kb_path("skills") / "My_Voice.md"
    assert path.exists()
    assert body in path.read_text(encoding="utf-8")
