"""Structure index and chapter/part/scene CRUD.

Extracted verbatim from studio.py. Imports only core (downward).
delete_scene lives here because it needs _structure_path/_save_structure.
"""
import json
import re
import uuid
from pathlib import Path

from core import atomic_write, kb_path, project_base


def _structure_path() -> Path:
    return project_base() / "structure.json"

def _scene_numbers() -> list:
    nums = []
    for p in kb_path("scenes").glob("scene_*.md"):
        match = re.match(r"scene_(\d+)\.md", p.name)
        if match:
            nums.append(int(match.group(1)))
    return sorted(nums)

def _default_structure() -> dict:
    return {"parts": [{"id": "p1", "name": "Part I", "chapters": [
        {"id": "c1", "name": "Chapter 1", "scenes": _scene_numbers()}]}],
        "active_chapter": "c1"}

def get_structure() -> dict:
    p = _structure_path()
    structure = json.loads(p.read_text(encoding="utf-8")) if p.exists() else _default_structure()
    listed = {n for part in structure["parts"] for chapter in part.get("chapters", [])
              for n in chapter.get("scenes", [])}
    missing = [n for n in _scene_numbers() if n not in listed]
    if missing:
        target = _find_chapter(structure, structure.get("active_chapter"))
        if target is None:
            target = next((c for part in structure["parts"]
                           for c in part.get("chapters", [])), None)
        if target is None:
            target = {"id": "c_" + uuid.uuid4().hex[:8], "name": "Chapter 1", "scenes": []}
            structure["parts"][0].setdefault("chapters", []).append(target)
        target.setdefault("scenes", []).extend(missing)
        _save_structure(structure)
    return structure

def _save_structure(structure: dict):
    atomic_write(_structure_path(), json.dumps(structure, indent=2))

def _find_part(structure: dict, part_id: str) -> dict | None:
    return next((p for p in structure["parts"] if p.get("id") == part_id), None)

def _find_chapter(structure: dict, chapter_id: str) -> dict | None:
    for part in structure["parts"]:
        for chapter in part.get("chapters", []):
            if chapter.get("id") == chapter_id:
                return chapter
    return None

def create_part(name: str) -> str:
    structure = get_structure()
    part_id = "p_" + uuid.uuid4().hex[:8]
    structure["parts"].append({"id": part_id, "name": name, "chapters": []})
    _save_structure(structure)
    return part_id

def rename_part(part_id: str, name: str) -> bool:
    structure = get_structure()
    part = _find_part(structure, part_id)
    if part is None:
        return False
    part["name"] = name
    _save_structure(structure)
    return True

def delete_part(part_id: str, delete_scenes: bool = False) -> bool:
    structure = get_structure()
    part = _find_part(structure, part_id)
    if part is None or len(structure["parts"]) < 2:
        return False
    chapters = part.get("chapters", [])
    if chapters and not delete_scenes:
        return False
    if delete_scenes:
        for chapter in chapters:
            for n in chapter.get("scenes", []):
                delete_scene(n)
    structure["parts"].remove(part)
    if structure.get("active_chapter") in {c.get("id") for c in chapters}:
        structure["active_chapter"] = None
    _save_structure(structure)
    return True

def create_chapter(part_id: str, name: str) -> str | None:
    structure = get_structure()
    part = _find_part(structure, part_id)
    if part is None:
        return None
    chapter_id = "c_" + uuid.uuid4().hex[:8]
    part.setdefault("chapters", []).append({"id": chapter_id, "name": name, "scenes": []})
    _save_structure(structure)
    return chapter_id

def rename_chapter(chapter_id: str, name: str) -> bool:
    structure = get_structure()
    chapter = _find_chapter(structure, chapter_id)
    if chapter is None:
        return False
    chapter["name"] = name
    _save_structure(structure)
    return True

def delete_chapter(chapter_id: str, delete_scenes: bool = False) -> bool:
    structure = get_structure()
    chapter = _find_chapter(structure, chapter_id)
    if chapter is None:
        return False
    owner = next(p for p in structure["parts"] if chapter in p.get("chapters", []))
    if chapter.get("scenes") and not delete_scenes:
        return False
    if delete_scenes:
        for n in chapter.get("scenes", []):
            delete_scene(n)
    owner["chapters"].remove(chapter)
    if structure.get("active_chapter") == chapter_id:
        structure["active_chapter"] = None
    _save_structure(structure)
    return True

def set_active_chapter(chapter_id: str) -> bool:
    structure = get_structure()
    if _find_chapter(structure, chapter_id) is None:
        return False
    structure["active_chapter"] = chapter_id
    _save_structure(structure)
    return True

def generate_chapter_summary(chapter_id: str) -> str:
    chapter = _find_chapter(get_structure(), chapter_id)
    if chapter is None:
        return ""
    scene_numbers = chapter.get("scenes", [])
    lines = [chapter.get("name", "Chapter") + ": scenes " +
             (", ".join(str(n) for n in scene_numbers) or "none")]
    for n in scene_numbers:
        p = kb_path("scenes") / ("scene_%02d.md" % n)
        if p.exists():
            first = next((line.strip() for line in p.read_text(encoding="utf-8").splitlines()
                          if line.strip()), "")
            lines.append("Scene " + str(n) + ": " + first[:120])
    return "\n".join(lines)

def delete_scene(n: int) -> bool:
    base = kb_path("scenes")
    removed = False
    for fn in ("scene_%02d.md" % n, "scene_%02d_meta.json" % n, "scene_%02d_snapshot.md" % n):
        p = base / fn
        if p.exists():
            p.unlink()
            removed = True
    if removed:
        path = _structure_path()
        if path.exists():
            structure = json.loads(path.read_text(encoding="utf-8"))
            for part in structure["parts"]:
                for chapter in part.get("chapters", []):
                    if n in chapter.get("scenes", []):
                        chapter["scenes"].remove(n)
            _save_structure(structure)
    return removed

__all__ = [
    "_default_structure",
    "_find_chapter",
    "_find_part",
    "_save_structure",
    "_scene_numbers",
    "_structure_path",
    "create_chapter",
    "create_part",
    "delete_chapter",
    "delete_part",
    "delete_scene",
    "generate_chapter_summary",
    "get_structure",
    "rename_chapter",
    "rename_part",
    "set_active_chapter",
]
