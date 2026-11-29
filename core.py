"""Core state and stdlib-only helpers.

Extracted verbatim from studio.py in Phase 2.1. Owns BASE, CONFIG,
EVENT_LOG_LOCK, DIMENSION_KEYS, IMPROVE_OPTIONS, and the path helpers.
No project imports; no environment reads. Guarded names are read as
core.<name> by every consumer.
"""
import hashlib
import json
import os
import re
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path


BASE = Path(__file__).parent

IMPROVE_OPTIONS = {
    "add_details": "Add more sensory details, description, and atmosphere. Expand thin passages.",
    "add_characters": "Introduce or develop minor characters. Add NPC interactions.",
    "fix_continuity": "Fix any continuity errors, contradictions, or timeline issues.",
    "expand": "Expand the scene. Add more content, dialogue, and action. Target 800-1000 words.",
    "rewrite_dialogue": "Rewrite all dialogue to be sharper, more natural, and more distinct per character voice.",
    "change_tone": "Adjust the tone to be more dramatic and intense.",
    "tighten_pacing": "Tighten the pacing. Cut filler, make every sentence earn its place. Target 400-600 words.",
}

def _projects_dir() -> Path:
    return BASE / "projects"

def _active_project_file() -> Path:
    return BASE / "active_project.txt"

def project_base() -> Path:
    """Return the directory of the currently active novel project."""
    apf = _active_project_file()
    pd = _projects_dir()
    if apf.exists():
        name = apf.read_text(encoding="utf-8").strip()
        if name:
            p = pd / name
            if p.exists():
                return p
    # backward compat: if no projects dir, use BASE (single-novel mode)
    if not pd.exists():
        return BASE
    default = pd / "default"
    if default.exists():
        return default
    # fall back to first project
    projects = sorted(p for p in pd.iterdir() if p.is_dir())
    if projects:
        return projects[0]
    return BASE

def project_config() -> dict:
    path = project_base() / "project_config.json"
    if not path.exists():
        return {}
    try:
        cfg = json.loads(path.read_text(encoding="utf-8"))
        return cfg if isinstance(cfg, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}

def project_language() -> str:
    return project_config().get("language", "en")

def project_genre() -> str:
    return project_config().get("genre", "")

def project_subgenre() -> str:
    return project_config().get("subgenre", "")

def genre_style_rules(genre: str, subgenre: str = "") -> str:
    genres_path = BASE / "genres.json"
    if not genres_path.exists():
        return ""
    try:
        genres = json.loads(genres_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        log_failure("genre_style_rules reading genres.json", exc)
        return ""
    g = genres.get(genre)
    if not g:
        return ""
    rules = g.get("style_rules", "")
    if subgenre:
        rules = rules + " (Subgenre: " + subgenre + ")"
    return rules

EVENT_LOG_LOCK = threading.Lock()

CONFIG = json.loads((BASE / "config.json").read_text(encoding="utf-8"))

def log_failure(context: str, error: Exception):
    print(f"ERROR [{datetime.now(timezone.utc).isoformat()}] {context}: {error}", flush=True)

def atomic_write(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except (OSError, ValueError):
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise

def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def parse_json_robust(text: str) -> dict:
    text = text.strip()
    # strip markdown fences
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # brace-balancing search for the first valid JSON object containing expected keys
    best = None
    best_score = 0
    for start in (i for i, ch in enumerate(text) if ch == "{"):
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start:i + 1]
                    try:
                        obj = json.loads(candidate)
                        if isinstance(obj, dict):
                            # prefer objects with more known keys; schema keys weighted higher
                            schema_keys = ("proposals", "events", "scene", "error", "overall_rating",
                                           "dimensions", "improvement_plan", "weaknesses", "strengths")
                            score = sum(10 for k in schema_keys if k in obj)
                            score += sum(1 for k in DIMENSION_KEYS if k in obj)
                            if best is None or score > best_score:
                                best = obj
                                best_score = score
                    except json.JSONDecodeError:
                        pass
    if best is not None:
        return best
    raise json.JSONDecodeError("No valid JSON object found", text, 0)

DIMENSION_KEYS = {"prose_quality", "dialogue", "pacing", "character_voice",
                  "continuity", "immersion", "motivation", "power_balance"}

def kb_path(key: str) -> "Path":
    base = project_base()
    kb = base / "kb"
    mapping = {
        "lore": ("world/lore.md", "world_lore.md"),
        "characters": ("characters/profiles.json", "characters.json"),
        "state": ("characters/state.json", "character_state.json"),
        "npc_registry": ("characters/npc_registry.json", "npc_registry.json"),
        "plot_threads": ("world/plot_threads.json", "plot_threads.json"),
        "timeline": ("timeline/chronology.json", "timeline.json"),
        "skills": ("styles", "skills"),
        "events": ("events", "events"),
        "scenes": ("scenes", "scenes"),
        "usage_log": ("usage_log.jsonl", "usage_log.jsonl"),
        "character_knowledge": ("characters/knowledge.json", "character_knowledge.json"),
        "last_choice": (".last_choice.txt", ".last_choice.txt"),
        "hints": ("hints.json", "hints.json"),
    }
    if key in mapping:
        new_rel, old_rel = mapping[key]
        new_p = kb / new_rel
        old_p = base / old_rel
        if new_p.exists():
            return new_p
        if old_p.exists():
            return old_p
        return new_p
    return base / key


__all__ = [
    "BASE",
    "CONFIG",
    "DIMENSION_KEYS",
    "EVENT_LOG_LOCK",
    "IMPROVE_OPTIONS",
    "_active_project_file",
    "_projects_dir",
    "atomic_write",
    "genre_style_rules",
    "kb_path",
    "log_failure",
    "parse_json_robust",
    "project_base",
    "project_config",
    "project_genre",
    "project_language",
    "project_subgenre",
    "sha256_file",
]
