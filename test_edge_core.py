"""Edge cases for core.py: paths, config, extensions validation, JSON parsing."""
import importlib
import json

import pytest

import core


# ---------- project_base ----------

def test_project_base_without_projects_dir(project):
    assert core.project_base() == project


def test_project_base_uses_active_project(project):
    (project / "projects" / "one").mkdir(parents=True)
    (project / "active_project.txt").write_text("one", encoding="utf-8")
    assert core.project_base() == project / "projects" / "one"


def test_project_base_prefers_default(project):
    (project / "projects" / "default").mkdir(parents=True)
    (project / "projects" / "aaa").mkdir()
    (project / "active_project.txt").write_text("missing", encoding="utf-8")
    assert core.project_base() == project / "projects" / "default"


def test_project_base_falls_back_to_base_when_no_projects(project):
    (project / "projects").mkdir()
    (project / "projects" / "stray.txt").write_text("x", encoding="utf-8")
    assert core.project_base() == project


def test_project_base_falls_back_to_first_project(project):
    (project / "projects" / "zzz").mkdir(parents=True)
    (project / "projects" / "aaa").mkdir()
    assert core.project_base() == project / "projects" / "aaa"


# ---------- project_config ----------

def test_project_config_missing(project):
    assert core.project_config() == {}


@pytest.mark.parametrize("content", ['{bad', "[]", '"text"'])
def test_project_config_invalid_or_non_dict(project, content):
    (project / "project_config.json").write_text(content, encoding="utf-8")
    assert core.project_config() == {}


def test_project_config_valid(project):
    (project / "project_config.json").write_text(
        json.dumps({"language": "ar-eg", "genre": "g"}), encoding="utf-8")
    assert core.project_config() == {"language": "ar-eg", "genre": "g"}


def test_project_writing_directives_formats_present_fields(project):
    (project / "project_config.json").write_text(
        json.dumps({"pov": "first person", "tense": "past", "tone": ""}),
        encoding="utf-8")
    assert core.project_writing_directives() == "POV: first person\nTense: past"


def test_project_writing_directives_empty(project):
    assert core.project_writing_directives() == ""


# ---------- genre_style_rules ----------

def test_genre_style_rules_without_file(project):
    assert core.genre_style_rules("fantasy") == ""


def test_genre_style_rules_unknown_genre(project):
    (project / "genres.json").write_text(json.dumps({"fantasy": {"style_rules": "R"}}),
                                         encoding="utf-8")
    assert core.genre_style_rules("horror") == ""


def test_genre_style_rules_with_subgenre(project):
    (project / "genres.json").write_text(
        json.dumps({"fantasy": {"style_rules": "R"}}), encoding="utf-8")
    assert core.genre_style_rules("fantasy") == "R"
    assert core.genre_style_rules("fantasy", "epic") == "R (Subgenre: epic)"


def test_genre_style_rules_invalid_json_logs(project, monkeypatch):
    (project / "genres.json").write_text("{bad", encoding="utf-8")
    logged = []
    monkeypatch.setattr(core, "log_failure", lambda ctx, exc: logged.append(ctx))
    assert core.genre_style_rules("fantasy") == ""
    assert logged == ["genre_style_rules reading genres.json"]


# ---------- atomic_write ----------

def test_atomic_write_creates_parents(tmp_path):
    target = tmp_path / "a" / "b" / "file.txt"
    core.atomic_write(target, "content")
    assert target.read_text(encoding="utf-8") == "content"


@pytest.mark.parametrize("error", [OSError("disk full"), ValueError("bad")])
def test_atomic_write_failure_removes_temp_and_raises(tmp_path, monkeypatch, error):
    target = tmp_path / "file.txt"

    def boom(*a, **k):
        raise error

    monkeypatch.setattr(core.os, "replace", boom)
    with pytest.raises(type(error)):
        core.atomic_write(target, "content")
    assert list(tmp_path.glob("*.tmp")) == []


def test_atomic_write_failure_swallows_temp_cleanup_error(tmp_path, monkeypatch):
    target = tmp_path / "file.txt"

    def fail(*a, **k):
        raise OSError("locked")

    monkeypatch.setattr(core.os, "replace", fail)
    monkeypatch.setattr(core.os, "remove", fail)
    with pytest.raises(OSError, match="locked"):
        core.atomic_write(target, "content")


# ---------- parse_json_robust ----------

def test_parse_json_plain_and_fenced():
    assert core.parse_json_robust('{"a": 1}') == {"a": 1}
    assert core.parse_json_robust('```json\n{"a": 1}\n```') == {"a": 1}


def test_parse_json_skips_invalid_braces():
    text = 'noise {bad} then {"pacing": 7}'
    assert core.parse_json_robust(text) == {"pacing": 7}


def test_parse_json_raises_when_nothing_valid():
    with pytest.raises(json.JSONDecodeError):
        core.parse_json_robust("no json here")


# ---------- validate_extensions ----------

@pytest.mark.parametrize("data,message", [
    ([], "root must be an object"),
    ({"version": 1, "extra": []}, "unknown section extra"),
    ({"version": 1, "analysis_dimensions": "x"}, "must be a list"),
    ({"version": 1, "analysis_dimensions": [{}] * 201}, "too many entries"),
    ({"version": 1, "analysis_dimensions": ["x"]}, "entry must be an object"),
    ({"version": 1, "analysis_dimensions": [
        {"key": "aa", "label": "A", "prompt_hint": "h"},
        {"key": "aa", "label": "B", "prompt_hint": "h"}]}, "duplicate key"),
    ({"version": 1, "analysis_dimensions": [
        {"key": "aa", "label": "", "prompt_hint": "h"}]}, "invalid label"),
    ({"version": 1, "analysis_dimensions": [
        {"key": "aa", "label": "A", "prompt_hint": ""}]}, "invalid prompt_hint"),
    ({"version": 1, "improve_options": [
        {"key": "aa", "label": "A", "instruction": 3}]}, "invalid instruction"),
])
def test_validate_extensions_rejects(data, message):
    with pytest.raises(core.ExtensionsError, match=message):
        core.validate_extensions(data)


def test_validate_extensions_accepts_minimal():
    core.validate_extensions({"version": 1})


# ---------- load_extensions ----------

def test_load_extensions_missing_file(tmp_path):
    assert core.load_extensions(tmp_path / "none.json") == {
        "analysis_dimensions": [], "improve_options": []}


def test_load_extensions_wraps_errors(tmp_path):
    path = tmp_path / "extensions.json"
    path.write_text("{bad", encoding="utf-8")
    with pytest.raises(core.ExtensionsError, match="extensions.json"):
        core.load_extensions(path)


# ---------- kb_path ----------

def test_kb_path_unknown_key_falls_back(project):
    assert core.kb_path("custom") == project / "custom"


def test_kb_path_prefers_new_then_legacy(project):
    assert core.kb_path("lore") == project / "kb" / "world" / "lore.md"
    legacy = project / "world_lore.md"
    legacy.write_text("old", encoding="utf-8")
    assert core.kb_path("lore") == legacy
    new = project / "kb" / "world" / "lore.md"
    new.parent.mkdir(parents=True)
    new.write_text("new", encoding="utf-8")
    assert core.kb_path("lore") == new


# ---------- import-time extension failure ----------

def test_core_import_with_invalid_extensions(monkeypatch, capsys):
    from pathlib import Path

    real_read = Path.read_text

    def failing(self, *a, **k):
        if self.name == "extensions.json":
            raise OSError("locked")
        return real_read(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", failing)
    try:
        importlib.reload(core)
        assert core.EXTENSIONS == {"analysis_dimensions": [], "improve_options": []}
        assert "extensions load" in capsys.readouterr().out
    finally:
        monkeypatch.undo()
        importlib.reload(core)
    assert core.EXTENSIONS == core.load_extensions(core.BASE / "extensions.json")
