"""Edge cases for structure.py: structure index and part/chapter/scene CRUD."""
import json

import structure


def _save(base, data):
    (base / "structure.json").write_text(json.dumps(data), encoding="utf-8")


def _structure(parts=None, active="c1"):
    return {"parts": parts if parts is not None else [
        {"id": "p1", "name": "Part I", "chapters": [
            {"id": "c1", "name": "Chapter 1", "scenes": []}]}],
        "active_chapter": active}


def test_structure_path_is_project_root(project):
    assert structure._structure_path() == project / "structure.json"


def test_scene_numbers_sorted_and_filtered(project):
    for name in ("scene_03.md", "scene_01.md", "scene_10.md",
                 "scene_02_snapshot.md", "scene_x.md", "scene_01_meta.json"):
        (project / "scenes" / name).write_text("x", encoding="utf-8")
    assert structure._scene_numbers() == [1, 3, 10]


def test_scene_numbers_empty(project):
    assert structure._scene_numbers() == []


def test_default_structure_includes_scenes(project):
    (project / "scenes" / "scene_02.md").write_text("x", encoding="utf-8")
    s = structure._default_structure()
    assert s["active_chapter"] == "c1"
    assert s["parts"][0]["chapters"][0]["scenes"] == [2]


def test_default_structure_without_scenes(project):
    s = structure._default_structure()
    assert s["parts"][0]["chapters"][0]["scenes"] == []


def test_get_structure_missing_file_returns_default(project):
    assert structure.get_structure() == structure._default_structure()


def test_get_structure_adds_missing_scenes_to_active_chapter(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C1", "scenes": []},
            {"id": "c2", "name": "C2", "scenes": []}]}], active="c2"))
    (project / "scenes" / "scene_05.md").write_text("x", encoding="utf-8")
    s = structure.get_structure()
    assert s["parts"][0]["chapters"][1]["scenes"] == [5]
    assert json.loads((project / "structure.json").read_text(encoding="utf-8")) == s


def test_get_structure_unknown_active_falls_back_to_first_chapter(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C1", "scenes": []},
            {"id": "c2", "name": "C2", "scenes": []}]}], active="nope"))
    (project / "scenes" / "scene_02.md").write_text("x", encoding="utf-8")
    s = structure.get_structure()
    assert s["parts"][0]["chapters"][0]["scenes"] == [2]


def test_get_structure_creates_chapter_when_none_exist(project):
    _save(project, _structure([{"id": "p1", "name": "P", "chapters": []}], active=None))
    (project / "scenes" / "scene_06.md").write_text("x", encoding="utf-8")
    s = structure.get_structure()
    chapter = s["parts"][0]["chapters"][0]
    assert chapter["name"] == "Chapter 1"
    assert chapter["scenes"] == [6]
    assert chapter["id"].startswith("c_") and len(chapter["id"]) == 10


def test_get_structure_does_not_duplicate_listed_scenes(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C1", "scenes": [1]}]}]))
    (project / "scenes" / "scene_01.md").write_text("x", encoding="utf-8")
    assert structure.get_structure()["parts"][0]["chapters"][0]["scenes"] == [1]


def test_create_part_persists_and_returns_id(project):
    part_id = structure.create_part("Act II")
    assert part_id.startswith("p_") and len(part_id) == 10
    s = json.loads((project / "structure.json").read_text(encoding="utf-8"))
    assert [p["name"] for p in s["parts"]] == ["Part I", "Act II"]
    assert s["parts"][1]["chapters"] == []


def test_rename_part_existing_and_missing(project):
    _save(project, _structure())
    assert structure.rename_part("p1", "New") is True
    assert structure.get_structure()["parts"][0]["name"] == "New"
    assert structure.rename_part("missing", "X") is False


def test_delete_part_missing_returns_false(project):
    _save(project, _structure())
    assert structure.delete_part("missing") is False


def test_delete_part_refuses_last_part(project):
    _save(project, _structure())
    assert structure.delete_part("p1") is False


def test_delete_part_refuses_when_chapter_has_scenes(project):
    _save(project, _structure([
        {"id": "p1", "name": "P1", "chapters": []},
        {"id": "p2", "name": "P2", "chapters": [
            {"id": "c9", "name": "C9", "scenes": [3]}]}], active="c9"))
    assert structure.delete_part("p2") is False


def test_delete_part_with_scenes_removes_files_and_clears_active(project):
    _save(project, _structure([
        {"id": "p1", "name": "P1", "chapters": []},
        {"id": "p2", "name": "P2", "chapters": [
            {"id": "c9", "name": "C9", "scenes": [7]}]}], active="c9"))
    for suffix in (".md", "_meta.json", "_snapshot.md"):
        (project / "scenes" / f"scene_07{suffix}").write_text("x", encoding="utf-8")
    assert structure.delete_part("p2", delete_scenes=True) is True
    s = structure.get_structure()
    assert [p["id"] for p in s["parts"]] == ["p1"]
    assert s["active_chapter"] is None
    assert not any(p.name.startswith("scene_07") for p in (project / "scenes").iterdir())


def test_delete_empty_part_succeeds_without_flag(project):
    _save(project, _structure([
        {"id": "p1", "name": "P1", "chapters": []},
        {"id": "p2", "name": "P2", "chapters": []}]))
    assert structure.delete_part("p2") is True
    assert [p["id"] for p in structure.get_structure()["parts"]] == ["p1"]


def test_create_chapter_missing_part_returns_none(project):
    _save(project, _structure())
    assert structure.create_chapter("missing", "C") is None


def test_create_chapter_appends(project):
    _save(project, _structure())
    chapter_id = structure.create_chapter("p1", "Chapter 2")
    assert chapter_id.startswith("c_") and len(chapter_id) == 10
    chapters = structure.get_structure()["parts"][0]["chapters"]
    assert chapters[-1] == {"id": chapter_id, "name": "Chapter 2", "scenes": []}


def test_rename_chapter_existing_and_missing(project):
    _save(project, _structure())
    assert structure.rename_chapter("c1", "Renamed") is True
    assert structure.get_structure()["parts"][0]["chapters"][0]["name"] == "Renamed"
    assert structure.rename_chapter("missing", "X") is False


def test_delete_chapter_missing_returns_false(project):
    _save(project, _structure())
    assert structure.delete_chapter("missing") is False


def test_delete_chapter_refuses_when_populated(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C1", "scenes": [2]}]}]))
    assert structure.delete_chapter("c1") is False
    assert structure.get_structure()["parts"][0]["chapters"][0]["scenes"] == [2]


def test_delete_chapter_with_scenes_removes_files_and_clears_active(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C1", "scenes": [4]}]}], active="c1"))
    (project / "scenes" / "scene_04.md").write_text("x", encoding="utf-8")
    assert structure.delete_chapter("c1", delete_scenes=True) is True
    s = structure.get_structure()
    assert s["parts"][0]["chapters"] == []
    assert s["active_chapter"] is None
    assert not (project / "scenes" / "scene_04.md").exists()


def test_delete_empty_chapter_succeeds(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C1", "scenes": []},
            {"id": "c2", "name": "C2", "scenes": []}]}]))
    assert structure.delete_chapter("c2") is True
    assert [c["id"] for c in structure.get_structure()["parts"][0]["chapters"]] == ["c1"]


def test_set_active_chapter_valid_and_invalid(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C1", "scenes": []},
            {"id": "c2", "name": "C2", "scenes": []}]}], active="c1"))
    assert structure.set_active_chapter("c2") is True
    assert structure.get_structure()["active_chapter"] == "c2"
    assert structure.set_active_chapter("missing") is False


def test_generate_chapter_summary_missing_chapter(project):
    _save(project, _structure())
    assert structure.generate_chapter_summary("missing") == ""


def test_generate_chapter_summary_empty_chapter(project):
    _save(project, _structure())
    assert structure.generate_chapter_summary("c1") == "Chapter 1: scenes none"


def test_generate_chapter_summary_reads_first_nonempty_line_and_skips_missing(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "Opening", "scenes": [1, 2]}]}]))
    (project / "scenes" / "scene_01.md").write_text("\n\n  First line  \nsecond\n", encoding="utf-8")
    summary = structure.generate_chapter_summary("c1")
    assert summary == "Opening: scenes 1, 2\nScene 1: First line"


def test_generate_chapter_summary_truncates_to_120_chars(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C", "scenes": [1]}]}]))
    (project / "scenes" / "scene_01.md").write_text("x" * 200, encoding="utf-8")
    line = structure.generate_chapter_summary("c1").splitlines()[1]
    assert line == "Scene 1: " + "x" * 120


def test_delete_scene_nothing_to_remove(project):
    assert structure.delete_scene(99) is False


def test_delete_scene_removes_three_files_and_updates_structure(project):
    _save(project, _structure([
        {"id": "p1", "name": "P", "chapters": [
            {"id": "c1", "name": "C", "scenes": [7, 8]}]}]))
    for suffix in (".md", "_meta.json", "_snapshot.md"):
        (project / "scenes" / f"scene_07{suffix}").write_text("x", encoding="utf-8")
    assert structure.delete_scene(7) is True
    assert not any(p.name.startswith("scene_07") for p in (project / "scenes").iterdir())
    assert structure.get_structure()["parts"][0]["chapters"][0]["scenes"] == [8]


def test_delete_scene_without_structure_file(project):
    (project / "scenes" / "scene_08.md").write_text("x", encoding="utf-8")
    assert structure.delete_scene(8) is True
