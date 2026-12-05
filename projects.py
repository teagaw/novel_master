"""Project discovery, creation, deletion, and git branch helpers.

Extracted verbatim from studio.py. Reads skills/core (downward).
_SCENE_FILE_RE is guarded and is not re-exported by the facade.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import core
from core import _active_project_file, _projects_dir, atomic_write, kb_path, log_failure, project_base
from skills import save_skill


def list_projects() -> list[str]:
    pd = _projects_dir()
    if not pd.exists():
        return []
    return sorted(p.name for p in pd.iterdir() if p.is_dir())

_SCENE_FILE_RE = re.compile(r"^scene_(\d+)\.md$")

def project_summaries() -> list[dict]:
    """Return per-project summary dicts for the home page launcher."""
    pd = _projects_dir()
    if not pd.exists():
        return []
    out = []
    for p in pd.iterdir():
        if not p.is_dir():
            continue
        # read project config (graceful defaults)
        genre = ""
        subgenre = ""
        language = "en"
        cfg_path = p / "project_config.json"
        if cfg_path.exists():
            try:
                cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
                if isinstance(cfg, dict):
                    g = cfg.get("genre", "")
                    genre = g if isinstance(g, str) else ("" if g is None else str(g))
                    sg = cfg.get("subgenre", "")
                    subgenre = sg if isinstance(sg, str) else ("" if sg is None else str(sg))
                    lang = cfg.get("language", "en")
                    language = lang if isinstance(lang, str) and lang else "en"
            except (json.JSONDecodeError, OSError, ValueError):
                pass
        # collect scene files matching ^scene_<n>.md$
        scene_entries = []
        scenes_dir = p / "scenes"
        if scenes_dir.exists() and scenes_dir.is_dir():
            for f in scenes_dir.iterdir():
                m = _SCENE_FILE_RE.match(f.name)
                if m and f.is_file():
                    try:
                        mt = f.stat().st_mtime
                    except OSError:
                        mt = 0.0
                    scene_entries.append((int(m.group(1)), f, mt))
        scene_count = len(scene_entries)
        if scene_entries:
            newest = max(scene_entries, key=lambda e: e[2])
            try:
                last_modified = datetime.fromtimestamp(
                    newest[2], tz=timezone.utc).isoformat()
            except (OSError, ValueError, OverflowError):
                last_modified = datetime.now(timezone.utc).isoformat()
            highest = max(scene_entries, key=lambda e: e[0])
            try:
                text = highest[1].read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                text = ""
            last_scene_preview = text[:80]
        else:
            try:
                last_modified = datetime.fromtimestamp(p.stat().st_mtime, tz=timezone.utc).isoformat()
            except (OSError, ValueError, OverflowError):
                last_modified = datetime.now(timezone.utc).isoformat()
            last_scene_preview = ""
        out.append({
            "name": p.name,
            "genre": genre,
            "subgenre": subgenre,
            "language": language,
            "scene_count": scene_count,
            "last_modified": last_modified,
            "last_scene_preview": last_scene_preview,
        })
    # sort by last_modified desc, then name asc for deterministic ties
    out.sort(key=lambda d: d["name"])
    out.sort(key=lambda d: d["last_modified"], reverse=True)
    return out

def active_project_name() -> str:
    apf = _active_project_file()
    pd = _projects_dir()
    if apf.exists():
        name = apf.read_text(encoding="utf-8").strip()
        if name and (pd / name).exists():
            return name
    projects = list_projects()
    return projects[0] if projects else "default"

def switch_project(name: str) -> bool:
    pd = _projects_dir()
    apf = _active_project_file()
    if not (pd / name).exists():
        return False
    apf.write_text(name, encoding="utf-8")
    return True

def create_project(name: str, language: str = "en", genre: str = "", subgenre: str = "",
                   premise: str = "", characters=None, lore: str = "",
                   pov: str = "", tense: str = "", tone: str = "", samples: str = "") -> bool:
    name = name.strip() if isinstance(name, str) else ""
    if not name or "/" in name or "\\" in name or ".." in name:
        return False
    # normalize optional inputs
    if premise is None:
        premise = ""
    elif not isinstance(premise, str):
        premise = str(premise)
    if lore is None:
        lore = ""
    elif not isinstance(lore, str):
        lore = str(lore)
    if characters is None:
        characters = []
    if not isinstance(characters, list):
        characters = []
    # reject duplicate (non-empty) character names
    seen_names = set()
    for c in characters:
        cname = c.get("name") if isinstance(c, dict) else ""
        if not isinstance(cname, str):
            cname = "" if cname is None else str(cname)
        if cname and cname in seen_names:
            return False
        if cname:
            seen_names.add(cname)
    pd = _projects_dir()
    p = pd / name
    if p.exists():
        return False
    p.mkdir(parents=True)
    (p / "scenes").mkdir()
    (p / "events").mkdir()
    (p / "kb" / "styles").mkdir(parents=True, exist_ok=True)
    (p / "kb" / "characters").mkdir(parents=True, exist_ok=True)
    (p / "kb" / "world").mkdir(parents=True, exist_ok=True)
    (p / "kb" / "timeline").mkdir(parents=True, exist_ok=True)
    default_struct = {"parts": [{"id": "p1", "name": "Part I", "chapters": [
        {"id": "c1", "name": "Chapter 1", "scenes": []}]}], "active_chapter": "c1"}
    (p / "structure.json").write_text(json.dumps(default_struct, indent=2), encoding="utf-8")
    # world_lore.md: premise (if any) + lore (if any); else template
    body_parts = []
    if premise.strip():
        body_parts.append(premise.strip())
    if lore.strip():
        body_parts.append(lore.strip())
    if body_parts:
        lore_text = "# World Lore\n\n" + "\n\n".join(body_parts) + "\n"
    else:
        lore_text = "# World Lore\n\n(describe your world here)\n"
    (p / "world_lore.md").write_text(lore_text, encoding="utf-8")
    # characters.json with generated ids (c1, c2, ...)
    built_chars = []
    for i, c in enumerate(characters, start=1):
        src = c if isinstance(c, dict) else {}
        def _s(key):
            v = src.get(key, "")
            if v is None:
                return ""
            return v if isinstance(v, str) else str(v)
        def _l(key):
            v = src.get(key, [])
            return v if isinstance(v, list) else []
        def _d(key):
            v = src.get(key, {})
            return v if isinstance(v, dict) else {}
        built_chars.append({
            "id": "c%d" % i,
            "name": _s("name"),
            "role": _s("role"),
            "voice": _s("voice"),
            "voice_contract": _d("voice_contract"),
            "secrets": _l("secrets"),
            "goals": _l("goals"),
            "speech_quirks": _l("speech_quirks"),
        })
    (p / "characters.json").write_text(json.dumps(built_chars, indent=2), encoding="utf-8")
    (p / "character_state.json").write_text("{}", encoding="utf-8")
    (p / "npc_registry.json").write_text("{}", encoding="utf-8")
    (p / "plot_threads.json").write_text("[]", encoding="utf-8")
    (p / "timeline.json").write_text("[]", encoding="utf-8")
    (p / "project_config.json").write_text(json.dumps({"language": language, "genre": genre, "subgenre": subgenre, "premise": premise, "pov": pov, "tense": tense, "tone": tone}, indent=2), encoding="utf-8")
    # generate AGENTS.md
    agents_md = f"# {name}\n\nLanguage: {language}\n"
    if genre:
        agents_md += f"Genre: {genre}" + (f" / {subgenre}" if subgenre else "") + "\n"
    if pov: agents_md += f"POV: {pov}\n"
    if tense: agents_md += f"Tense: {tense}\n"
    if tone: agents_md += f"Tone: {tone}\n"
    if premise: agents_md += f"\nPremise: {premise}\n"
    (p / "AGENTS.md").write_text(agents_md, encoding="utf-8")
    if samples and samples.strip():
        create_style_from_samples(f"{name} voice", [samples])
    return True

def delete_project(name: str) -> bool:
    """Delete a novel project (cannot delete the last/active one without switching first)."""
    name = name.strip() if isinstance(name, str) else ""
    if not name or "/" in name or "\\" in name or ".." in name:
        return False
    pd = _projects_dir()
    p = pd / name
    if not p.exists() or not p.is_dir():
        return False
    # don't delete if it's the only project
    projects = [d for d in pd.iterdir() if d.is_dir()]
    if len(projects) <= 1:
        return False
    import shutil
    shutil.rmtree(p)
    # if deleted the active project, switch to first remaining
    if active_project_name() == name:
        remaining = sorted(d.name for d in pd.iterdir() if d.is_dir())
        if remaining:
            switch_project(remaining[0])
    return True

def list_branches() -> list[str]:
    """List git branches in the current project."""
    import subprocess
    base = project_base()
    if not (base / ".git").exists():
        return ["main"]
    try:
        r = subprocess.run(["git", "-C", str(base), "branch", "--format=%(refname:short)"],
                           capture_output=True, text=True, timeout=10)
        branches = [b.strip() for b in r.stdout.splitlines() if b.strip()]
        return branches if branches else ["main"]
    except (subprocess.SubprocessError, OSError) as exc:
        log_failure("list_branches", exc)
        return ["main"]

def current_branch() -> str:
    import subprocess
    base = project_base()
    if not (base / ".git").exists():
        return "main"
    try:
        r = subprocess.run(["git", "-C", str(base), "branch", "--show-current"],
                           capture_output=True, text=True, timeout=10)
        return r.stdout.strip() or "main"
    except (subprocess.SubprocessError, OSError) as exc:
        log_failure("current_branch", exc)
        return "main"

def create_branch(name: str, from_scene: int = None) -> bool:
    """Create a new branch from the current state (or a specific scene)."""
    import subprocess
    base = project_base()
    if not (base / ".git").exists():
        return False
    name = name.strip() if isinstance(name, str) else ""
    if not name or "/" in name or "\\" in name or ".." in name or " " in name:
        return False
    # check if branch already exists
    if name in list_branches():
        return False
    try:
        # create branch from current HEAD
        r = subprocess.run(["git", "-C", str(base), "checkout", "-b", name],
                           capture_output=True, text=True, timeout=10)
        if r.returncode != 0:
            return False
        # write branch metadata
        meta = {"name": name, "parent": None, "divergence_scene": from_scene,
                "created": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()}
        # try to get parent branch
        # (we just created from current, so parent is previous branch)
        atomic_write(base / "branch_meta.json", json.dumps(meta, indent=2))
        return True
    except (subprocess.SubprocessError, OSError) as exc:
        log_failure("create_branch", exc)
        return False

def switch_branch(name: str) -> bool:
    """Switch to an existing branch. Reloads project state from disk."""
    import subprocess
    base = project_base()
    if not (base / ".git").exists():
        return False
    if name not in list_branches():
        return False
    try:
        r = subprocess.run(["git", "-C", str(base), "checkout", name],
                           capture_output=True, text=True, timeout=10)
        return r.returncode == 0
    except (subprocess.SubprocessError, OSError) as exc:
        log_failure("switch_branch", exc)
        return False

def create_style_from_samples(name: str, samples: list) -> str:
    text = "\n\n".join(samples)
    words = text.split()
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    avg = round(len(words) / len(sentences), 1) if sentences else 0
    lines = [line for line in text.splitlines() if line.strip()]
    dialogue_lines = sum(1 for line in lines
                         if any(m in line for m in ('"', "\u201c", "\u00ab")))
    ratio = round(dialogue_lines / len(lines) * 100, 1) if lines else 0
    body = "\n".join([
        "Write in the author's own style, derived from the supplied samples.",
        "Sentence length: average " + str(avg) + " words; vary rhythm deliberately.",
        "Dialogue: about " + str(ratio) + "% of lines carry dialogue; keep it natural.",
        "Match the samples' tone, imagery density, and point of view.",
        "Do not imitate named authors; preserve only these measurable habits.",
    ])
    filename = re.sub(r"[^\w\-]", "_", name).strip("_") + ".md"
    save_skill(filename, name, "always", True, body)
    return body

__all__ = [
    "_SCENE_FILE_RE",
    "active_project_name",
    "create_branch",
    "create_project",
    "create_style_from_samples",
    "current_branch",
    "delete_project",
    "list_branches",
    "list_projects",
    "project_summaries",
    "switch_branch",
    "switch_project",
]
