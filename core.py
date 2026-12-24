"""Core state and stdlib-only helpers.

Extracted verbatim from studio.py in Phase 2.1. Owns BASE, CONFIG,
EVENT_LOG_LOCK, DIMENSION_KEYS, IMPROVE_OPTIONS, and the path helpers.
No project imports; reads only the NOVEL_MASTER_LEARNING_ROOT environment
override for LEARNING_ROOT. Guarded names are read as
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
LEARNING_ROOT = Path(os.getenv("NOVEL_MASTER_LEARNING_ROOT") or (Path(__file__).resolve().parent / "learning"))
CHAPTER_MAX_CHARS = 100_000

def base_improve_options():
    return {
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

def project_writing_directives() -> str:
    cfg = project_config()
    lines = []
    for key, label in (("pov", "POV"), ("tense", "Tense"), ("tone", "Tone")):
        value = cfg.get(key)
        if value:
            lines.append(label + ": " + str(value))
    return "\n".join(lines)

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
LEARNING_LOCK = EVENT_LOG_LOCK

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

class ExtensionsError(ValueError):
    pass


EXTENSION_LIMITS = {
    "max_bytes": 1048576,
    "max_entries": 200,
    "label_max": 60,
    "hint_max": 400,
    "instruction_max": 2000,
}


def base_dimension_order():
    return ("prose_quality", "dialogue", "pacing", "character_voice",
            "continuity", "immersion", "motivation", "power_balance")


def build_dimension_order(extensions):
    return base_dimension_order() + tuple(
        entry["key"] for entry in extensions.get("analysis_dimensions", []))


def validate_extensions(data, *, path=None):
    if not isinstance(data, dict):
        raise ExtensionsError("file: root must be an object")
    version = data.get("version")
    if type(version) is not int or version != 1:
        raise ExtensionsError("file: version must be 1")
    sections = {"analysis_dimensions", "improve_options"}
    for name in sorted(set(data) - {"version"} - sections):
        raise ExtensionsError(f"file: unknown section {name}")
    rules = {
        "analysis_dimensions": {"key", "label", "prompt_hint"},
        "improve_options": {"key", "label", "instruction"},
    }
    for section, allowed in rules.items():
        entries = data.get(section, [])
        if not isinstance(entries, list):
            raise ExtensionsError(f"{section}: must be a list")
        if len(entries) > EXTENSION_LIMITS["max_entries"]:
            raise ExtensionsError(f"{section}: too many entries")
        seen = set()
        for entry in entries:
            if not isinstance(entry, dict):
                raise ExtensionsError(f"{section}: entry must be an object")
            for field in sorted(set(entry) - allowed):
                raise ExtensionsError(f"{section} entry {entry.get('key', '?')}: unknown field {field}")
            key = entry.get("key")
            if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{1,31}", key):
                raise ExtensionsError(f"{section} entry {key!r}: invalid key")
            if key in seen:
                raise ExtensionsError(f"{section} entry {key}: duplicate key")
            seen.add(key)
            if key in base_dimension_order() or key in base_improve_options():
                raise ExtensionsError(f"{section} entry {key}: collides with a base key")
            label = entry.get("label")
            if not isinstance(label, str) or not 1 <= len(label) <= EXTENSION_LIMITS["label_max"]:
                raise ExtensionsError(f"{section} entry {key}: invalid label")
            field, cap = (("prompt_hint", "hint_max") if section == "analysis_dimensions"
                          else ("instruction", "instruction_max"))
            value = entry.get(field)
            if not isinstance(value, str) or not 1 <= len(value) <= EXTENSION_LIMITS[cap]:
                raise ExtensionsError(f"{section} entry {key}: invalid {field}")
    if path is not None and Path(path).exists() and Path(path).stat().st_size > EXTENSION_LIMITS["max_bytes"]:
        raise ExtensionsError("file: exceeds byte limit")


def load_extensions(path):
    path = Path(path)
    if not path.exists():
        return {"analysis_dimensions": [], "improve_options": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        validate_extensions(data, path=path)
    except (json.JSONDecodeError, ExtensionsError, UnicodeDecodeError, OSError) as exc:
        raise ExtensionsError(f"{path.name}: {exc}") from exc
    return {"analysis_dimensions": data.get("analysis_dimensions", []),
            "improve_options": data.get("improve_options", [])}


try:
    EXTENSIONS = load_extensions(BASE / "extensions.json")
except ExtensionsError as exc:
    log_failure("extensions load", exc)
    EXTENSIONS = {"analysis_dimensions": [], "improve_options": []}

DIMENSION_ORDER = build_dimension_order(EXTENSIONS)
DIMENSION_KEYS = set(DIMENSION_ORDER)


def build_improve_options(extensions):
    options = base_improve_options()
    for entry in extensions.get("improve_options", []):
        options[entry["key"]] = entry["instruction"]
    return options


def improve_option_labels():
    return {
        "add_details": "Add details & description",
        "rewrite_dialogue": "Rewrite dialogue",
        "fix_continuity": "Fix continuity",
        "expand": "Expand scenes",
        "tighten_pacing": "Tighten pacing",
        "change_tone": "Change tone",
        "add_characters": "Add characters",
    }


IMPROVE_OPTIONS = build_improve_options(EXTENSIONS)


def analysis_signature():
    return hashlib.sha256("\n".join(DIMENSION_ORDER).encode("utf-8")).hexdigest()


def base_signature():
    return hashlib.sha256("\n".join(base_dimension_order()).encode("utf-8")).hexdigest()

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
    "CHAPTER_MAX_CHARS",
    "CONFIG",
    "DIMENSION_KEYS",
    "EVENT_LOG_LOCK",
    "DIMENSION_ORDER",
    "EXTENSIONS",
    "EXTENSION_LIMITS",
    "IMPROVE_OPTIONS",
    "LEARNING_LOCK",
    "LEARNING_ROOT",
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
    "project_writing_directives",
    "sha256_file",
]
