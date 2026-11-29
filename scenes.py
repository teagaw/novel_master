"""Scene file IO and retrieval helpers.

Extracted verbatim from studio.py in Phase 3.1. Owns scene/feedback files,
edit detection, retrieval, snapshots, and git commit of accepted scenes.
Imports only core (downward); no guarded names are owned here.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from core import atomic_write, kb_path, project_base, sha256_file


def next_scene_number() -> int:
    nums = []
    for p in (kb_path("scenes")).glob("scene_*.md"):
        m = re.match(r"scene_(\d+)\.md", p.name)
        if m and not p.name.endswith("_meta.json"):
            nums.append(int(m.group(1)))
    return (max(nums) + 1) if nums else 1

def snapshot_path(n: int) -> Path:
    return kb_path("scenes") / f"scene_{n:02d}_snapshot.md"

def save_snapshot(n: int, scene_text: str):
    atomic_write(snapshot_path(n), scene_text)

def git_commit_scene(n: int, message: str = None):
    import subprocess
    base = project_base()
    if not (base / ".git").exists():
        return
    if message is None:
        message = "scene %02d: accepted" % n
    try:
        subprocess.run(["git", "-C", str(base), "add", "-A"], capture_output=True, timeout=30)
        subprocess.run(["git", "-C", str(base), "commit", "-m", message], capture_output=True, timeout=30)
    except (subprocess.SubprocessError, OSError):
        return

def feedback_path(n: int) -> Path:
    return kb_path("scenes") / f"scene_{n:02d}_feedback.json"

def save_feedback(n: int, rating: int, text: str):
    atomic_write(feedback_path(n), json.dumps({"scene": n, "rating": rating, "feedback": text,
                                             "ts": datetime.now(timezone.utc).isoformat()}, indent=2))

def recent_feedback(n: int = 5) -> str:
    out = []
    for p in sorted((kb_path("scenes")).glob("scene_*_feedback.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        out.append(f"Scene {d.get('scene')}: rating {d.get('rating')}/10 - {d.get('feedback','')}")
    return "\n".join(out[-n:])

def detect_edit(n: int) -> bool:
    """Compare current scene file hash to stored hash. Returns True if edited (dirty)."""
    scene_path = kb_path("scenes") / f"scene_{n:02d}.md"
    meta_path = kb_path("scenes") / f"scene_{n:02d}_meta.json"
    if not scene_path.exists() or not meta_path.exists():
        return False
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False
    current_hash = sha256_file(scene_path)
    if meta.get("hash") == current_hash:
        return False
    # mark dirty
    meta["status"] = "dirty"
    atomic_write(meta_path, json.dumps(meta, indent=2))
    return True

def retrieve_relevant_scenes(direction: str, chars: list, n: int = 5) -> str:
    # Retrieve relevant past scenes: always include last 2 (recency) + top entity-matched older scenes.
    scenes = sorted(p for p in (kb_path("scenes")).glob("scene_*.md")
                    if re.match(r"scene_\d+\.md", p.name))
    if not scenes:
        return ""

    # extract keywords from direction + character names
    keywords = set()
    for word in re.findall(r"[a-zA-Z]{4,}", direction.lower()):
        keywords.add(word)
    for c in chars:
        keywords.add(c["name"].lower())
        for part in c["name"].split():
            if len(part) > 3:
                keywords.add(part.lower())

    # score each scene
    scored = []
    for p in scenes:
        text = p.read_text(encoding="utf-8").lower()
        score = sum(1 for kw in keywords if kw in text)
        num = int(re.match(r"scene_(\d+)\.md", p.name).group(1))
        score += num * 0.1  # small recency bias
        scored.append((score, num, p))

    # always include last 2 scenes (recency)
    recent = scenes[-2:] if len(scenes) >= 2 else list(scenes)
    selected = list(recent)
    selected_paths = {p.name for p in selected}

    # pick top entity-matched older scenes up to n total
    scored.sort(key=lambda x: -x[0])
    for score, num, p in scored:
        if len(selected) >= n:
            break
        if p.name not in selected_paths:
            selected.append(p)
            selected_paths.add(p.name)

    # sort by scene number for chronological order
    selected.sort(key=lambda p: int(re.match(r"scene_(\d+)\.md", p.name).group(1)))

    parts = []
    for p in selected:
        num = int(re.match(r"scene_(\d+)\.md", p.name).group(1))
        parts.append(f"--- Scene {num:02d} ---\n{p.read_text(encoding='utf-8')[:1200]}")
    return "\n\n".join(parts)

def flag_downstream(entities: list[str], after_scene: int | None = None) -> list[str]:
    result = []
    scenes = sorted(p for p in (kb_path("scenes")).glob("scene_*.md")
                    if re.match(r"scene_\d+\.md", p.name))
    for p in scenes:
        m = re.match(r"scene_(\d+)\.md", p.name)
        if not m:
            continue
        num = int(m.group(1))
        if after_scene is not None and num <= after_scene:
            continue
        text = p.read_text(encoding="utf-8").lower()
        # also check event summaries for that scene
        meta_path = kb_path("scenes") / f"scene_{num:02d}_meta.json"
        extra = ""
        if meta_path.exists():
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                for ev in (meta.get("events") or []):
                    extra += " " + (ev.get("summary") or "")
            except (json.JSONDecodeError, OSError):
                pass
        haystack = (text + " " + extra).lower()
        if any(e.lower() in haystack for e in entities if e):
            result.append(p.name)
    return result

def scan_for_edits() -> list[int]:
    dirty = []
    for p in sorted((kb_path("scenes")).glob("scene_*_meta.json")):
        m = re.match(r"scene_(\d+)_meta\.json", p.name)
        if not m:
            continue
        n = int(m.group(1))
        if detect_edit(n):
            dirty.append(n)
    return dirty

def aggregated_feedback_constraints() -> str:
    return recent_feedback(5)

__all__ = [
    "aggregated_feedback_constraints",
    "detect_edit",
    "feedback_path",
    "flag_downstream",
    "git_commit_scene",
    "next_scene_number",
    "recent_feedback",
    "retrieve_relevant_scenes",
    "save_feedback",
    "save_snapshot",
    "scan_for_edits",
    "snapshot_path",
]
