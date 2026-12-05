"""Edge cases for scenes.py: scene IO, feedback, retrieval, dirty detection."""
import json
import subprocess
from datetime import datetime, timezone

import pytest

import core
import scenes


def _scenes_dir(project):
    path = core.kb_path("scenes")
    path.mkdir(parents=True, exist_ok=True)
    return path


# ---------- numbering / paths / snapshots ----------

def test_next_scene_number_empty(project):
    assert scenes.next_scene_number() == 1


def test_next_scene_number_ignores_non_matching(project):
    d = _scenes_dir(project)
    (d / "scene_02.md").write_text("x", encoding="utf-8")
    (d / "scene_10.md").write_text("x", encoding="utf-8")
    (d / "scene_x.md").write_text("x", encoding="utf-8")
    (d / "notes.md").write_text("x", encoding="utf-8")
    assert scenes.next_scene_number() == 11


def test_snapshot_path_and_save(project):
    assert scenes.snapshot_path(3).name == "scene_03_snapshot.md"
    scenes.save_snapshot(3, "snapshot")
    assert scenes.snapshot_path(3).read_text(encoding="utf-8") == "snapshot"


# ---------- git_commit_scene ----------

def test_git_commit_without_git(project, monkeypatch):
    calls = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: calls.append(a))
    scenes.git_commit_scene(1)
    assert calls == []


def test_git_commit_default_and_custom_message(project, monkeypatch):
    (project / ".git").mkdir()
    calls = []
    monkeypatch.setattr(subprocess, "run",
                        lambda cmd, **k: calls.append(cmd) or subprocess.CompletedProcess(cmd, 0))
    scenes.git_commit_scene(2)
    assert calls[0][-1] == "-A"
    assert calls[1][-1] == "scene 02: accepted"
    scenes.git_commit_scene(2, "custom")
    assert calls[3][-1] == "custom"


def test_git_commit_swallows_subprocess_errors(project, monkeypatch):
    (project / ".git").mkdir()

    def boom(*a, **k):
        raise subprocess.SubprocessError("git broke")

    monkeypatch.setattr(subprocess, "run", boom)
    assert scenes.git_commit_scene(1) is None


# ---------- feedback ----------

def test_feedback_path(project):
    assert scenes.feedback_path(4).name == "scene_04_feedback.json"


def test_save_feedback_writes_record(project):
    scenes.save_feedback(4, 7, "good")
    data = json.loads(scenes.feedback_path(4).read_text(encoding="utf-8"))
    assert data["scene"] == 4
    assert data["rating"] == 7
    assert data["feedback"] == "good"
    assert data["ts"].endswith("+00:00")


def test_recent_feedback_skips_bad_files_and_limits(project):
    d = _scenes_dir(project)
    for n in range(1, 8):
        (d / f"scene_{n:02d}_feedback.json").write_text(json.dumps(
            {"scene": n, "rating": n, "feedback": f"f{n}"}), encoding="utf-8")
    (d / "scene_99_feedback.json").write_text("{bad", encoding="utf-8")
    text = scenes.recent_feedback(2)
    assert text.splitlines() == ["Scene 6: rating 6/10 - f6",
                                 "Scene 7: rating 7/10 - f7"]
    assert "Scene 99" not in text


def test_recent_feedback_empty(project):
    assert scenes.recent_feedback() == ""


def test_aggregated_feedback_constraints(project):
    scenes.save_feedback(1, 5, "fine")
    assert scenes.aggregated_feedback_constraints() == scenes.recent_feedback(5)


# ---------- detect_edit / scan_for_edits ----------

def test_detect_edit_missing_files(project):
    assert scenes.detect_edit(1) is False


def test_detect_edit_invalid_meta(project):
    d = _scenes_dir(project)
    (d / "scene_01.md").write_text("text", encoding="utf-8")
    (d / "scene_01_meta.json").write_text("{bad", encoding="utf-8")
    assert scenes.detect_edit(1) is False


def test_detect_edit_unchanged_and_dirty(project):
    d = _scenes_dir(project)
    path = d / "scene_01.md"
    path.write_text("text", encoding="utf-8")
    (d / "scene_01_meta.json").write_text(json.dumps(
        {"hash": core.sha256_file(path)}), encoding="utf-8")
    assert scenes.detect_edit(1) is False
    path.write_text("changed", encoding="utf-8")
    assert scenes.detect_edit(1) is True
    meta = json.loads((d / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "dirty"


def test_scan_for_edits_ignores_mismatched_names(project):
    d = _scenes_dir(project)
    (d / "scene_x_meta.json").write_text("{}", encoding="utf-8")
    assert scenes.scan_for_edits() == []
    (d / "scene_01.md").write_text("text", encoding="utf-8")
    (d / "scene_01_meta.json").write_text(json.dumps({"hash": "old"}), encoding="utf-8")
    assert scenes.scan_for_edits() == [1]


# ---------- retrieve_relevant_scenes ----------

def test_retrieve_without_scenes(project):
    assert scenes.retrieve_relevant_scenes("go", []) == ""


def test_retrieve_includes_recent_and_entity_matches(project):
    d = _scenes_dir(project)
    for n in range(1, 7):
        (d / f"scene_{n:02d}.md").write_text(
            f"scene {n} " + ("dragon " if n == 1 else ""), encoding="utf-8")
    text = scenes.retrieve_relevant_scenes("dragon", [{"name": "Ada"}], n=3)
    assert "--- Scene 01 ---" in text
    assert "--- Scene 05 ---" in text
    assert "--- Scene 06 ---" in text
    assert text.index("Scene 01") < text.index("Scene 05")
    assert "--- Scene 02 ---" not in text


def test_retrieve_truncates_scene_text(project):
    d = _scenes_dir(project)
    (d / "scene_01.md").write_text("x" * 2000, encoding="utf-8")
    text = scenes.retrieve_relevant_scenes("", [])
    assert len(text) == len("--- Scene 01 ---\n") + 1200


# ---------- flag_downstream ----------

def test_flag_downstream_matches_text_and_events(project):
    d = _scenes_dir(project)
    (d / "scene_01.md").write_text("the dragon wakes", encoding="utf-8")
    (d / "scene_02.md").write_text("nothing here", encoding="utf-8")
    (d / "scene_02_meta.json").write_text(json.dumps(
        {"events": [{"summary": "a dragon appears"}]}), encoding="utf-8")
    (d / "scene_x.md").write_text("dragon", encoding="utf-8")
    assert scenes.flag_downstream(["dragon"]) == ["scene_01.md", "scene_02.md"]
    assert scenes.flag_downstream(["dragon"], after_scene=1) == ["scene_02.md"]


def test_flag_downstream_invalid_meta_and_unmatched(project):
    d = _scenes_dir(project)
    (d / "scene_01.md").write_text("calm", encoding="utf-8")
    (d / "scene_01_meta.json").write_text("{bad", encoding="utf-8")
    assert scenes.flag_downstream(["dragon"]) == []
    assert scenes.flag_downstream([]) == []


def test_flag_downstream_scene_in_meta_only(project):
    d = _scenes_dir(project)
    (d / "scene_01.md").write_text("calm", encoding="utf-8")
    (d / "scene_01_meta.json").write_text(json.dumps(
        {"events": [{"summary": "a storm"}]}), encoding="utf-8")
    assert scenes.flag_downstream(["storm"]) == ["scene_01.md"]
