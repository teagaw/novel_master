#!/usr/bin/env python3
"""Phase 0 walking skeleton: AI novel co-writing studio (terminal only).

Loop: read lore + chars -> Showrunner generates scene -> State Auditor extracts
events -> update state -> print choices -> wait for input -> repeat.

Author authority: your edits to scene files win. (Reconciliation is Phase 1.)
"""
import hashlib
import json
import os
import shutil
import stat
import re
import threading
import sys
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv


import core
import llm

# chat helpers (unguarded; facade re-export).
from chat import (
    _detect_language,
    _validate_action,
    append_chat,
    chat_context,
    chat_path,
    chat_prompt,
    clear_chat,
    load_chat,
    split_chat_reply,
)

# hints helpers (unguarded; facade re-export).
from hints import (
    _write_hints,
    delete_hint,
    hint_audit,
    list_hints,
    resolve_hint,
    save_hint,
)

# generation helpers (unguarded; facade re-export).
from generation import (
    add_scene,
    apply_reconciliation,
    auditor_prompt,
    reconcile_scene,
    reconciler_prompt,
    showrunner_prompt,
    split_scene_and_choices,
)

# analysis helpers (unguarded; facade re-export).
from analysis import (
    _is_analysis_placeholder,
    analysis_prompt,
    analyze_scene,
    deterministic_analysis_metrics,
    deterministic_scene_checks,
    knowledge_check,
    load_analysis,
    normalize_analysis,
    npc_check,
    save_analysis_plan,
    voice_check,
)

# events helpers (unguarded; facade re-export).
from events import (
    _nullified_ids,
    append_event,
    apply_proposals,
    find_fact_support,
    next_event_id,
)

# structure helpers (unguarded; facade re-export).
from structure import (
    _default_structure,
    _find_chapter,
    _find_part,
    _save_structure,
    _scene_numbers,
    _structure_path,
    create_chapter,
    create_part,
    delete_chapter,
    delete_part,
    delete_scene,
    generate_chapter_summary,
    get_structure,
    rename_chapter,
    rename_part,
    set_active_chapter,
)

import canon
# canon_context is guarded; readers use canon.canon_context.
from canon import apply_audit_extras

# state helpers (unguarded; facade re-export).
from state import (
    apply_state_updates,
    load_state,
    rebuild_state_from_events,
)

# skills helpers (unguarded; facade re-export).
from skills import (
    delete_skill,
    list_skills,
    load_active_skills,
    save_skill,
    skills_dir,
    skills_prompt_block,
)

# Scenes helpers (unguarded; facade re-export).
from scenes import (
    aggregated_feedback_constraints,
    detect_edit,
    feedback_path,
    flag_downstream,
    git_commit_scene,
    next_scene_number,
    recent_feedback,
    retrieve_relevant_scenes,
    save_feedback,
    save_snapshot,
    scan_for_edits,
    snapshot_path,
)

# Unguarded core helpers. Guarded names are read as core.<name>.
from core import (
    _active_project_file,
    _projects_dir,
    atomic_write,
    genre_style_rules,
    kb_path,
    log_failure,
    parse_json_robust,
    project_base,
    project_config,
    project_genre,
    project_language,
    project_subgenre,
    sha256_file,
)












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
    name = name.strip()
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





# Concurrency guard for the append-only event log (Phase 1).































































def main():
    _lp = kb_path("lore")
    lore = _lp.read_text(encoding="utf-8") if _lp.exists() else ""
    _cp = kb_path("characters")
    chars = json.loads(_cp.read_text(encoding="utf-8")) if _cp.exists() else []
    state = load_state()

    print("=" * 60)
    print("NOVEL STUDIO - Phase 0 (terminal)")
    print("=" * 60)
    print(f"Model: {core.CONFIG['showrunner_model']}")
    print(f"API key: {'set' if llm.API_KEY else 'MISSING - set OPENROUTER_API_KEY'}")
    print()

    while True:
        n = next_scene_number()
        print(f"\n--- Generating Scene {n:02d} ---")
        suggested = ""
        lc = kb_path("last_choice")
        if lc.exists():
            suggested = lc.read_text(encoding="utf-8").strip()
        prompt = "Director direction"
        if suggested:
            prompt += f" [Enter = '{suggested[:60]}']"
        prompt += ": "
        direction = input(prompt).strip()
        if not direction:
            direction = suggested if suggested else "Continue the story naturally from where it left off."
        brief = input("Scene brief (optional constraints, or Enter to skip): ").strip()

        npc_registry = json.loads((kb_path("npc_registry")).read_text(encoding="utf-8")) if (kb_path("npc_registry")).exists() else {}
        plot_threads = json.loads((kb_path("plot_threads")).read_text(encoding="utf-8")) if (kb_path("plot_threads")).exists() else []
        timeline = json.loads((kb_path("timeline")).read_text(encoding="utf-8")) if (kb_path("timeline")).exists() else []
        language = project_language()
        genre = project_genre()
        subgenre = project_subgenre()

        history = retrieve_relevant_scenes(direction, chars, 5)
        msgs = showrunner_prompt(lore, chars, state, history, direction, brief, recent_feedback(5),
                                 npc_registry, plot_threads, timeline, language, genre, subgenre)
        print("Calling Showrunner...")
        try:
            raw = llm.llm_call(core.CONFIG["showrunner_model"], msgs, core.CONFIG["max_tokens_showrunner"], core.CONFIG["temperature"], scene_ref=n)
        except Exception as e:  # broad: provider/parse failure -> log and skip scene
            print(f"ERROR: {e}")
            continue

        scene, choices = split_scene_and_choices(raw)
        print("\n" + "=" * 60)
        print(scene)
        print("=" * 60)

        # State Auditor
        print("\nRunning State Auditor...")
        audit = None
        try:
            a_raw = llm.llm_call(core.CONFIG["auditor_model"], auditor_prompt(scene, chars, language), core.CONFIG["max_tokens_auditor"], 0.2, scene_ref=n, json_mode=True)
            audit = parse_json_robust(a_raw)
        except Exception as e:  # broad: auditor/parse failure -> skip state update
            print(f"Auditor failed: {e}. State not updated this scene.")

        # Save scene
        scene_path = kb_path("scenes") / f"scene_{n:02d}.md"
        atomic_write(scene_path, scene)
        save_snapshot(n, scene)
        meta = {
            "scene": n,
            "hash": sha256_file(scene_path),
            "status": "accepted",
            "characters_present": (audit or {}).get("characters_present", []),
            "location": (audit or {}).get("location"),
            "events": (audit or {}).get("events", []),
            "choices": choices,
        }
        atomic_write(kb_path("scenes") / f"scene_{n:02d}_meta.json", json.dumps(meta, indent=2))

        # Append events (with monotonic event_id; store per-event state_updates for rebuildability)
        scene_level_updates = (audit or {}).get("state_updates", {}) or {}
        for ev in (audit or {}).get("events", []):
            ev_su = ev.get("state_updates")
            if ev_su is None:
                ev_su = scene_level_updates
            ev_record = {"event_id": next_event_id(), "scene": n, "ts": datetime.now(timezone.utc).isoformat(), **ev}
            ev_record["state_updates"] = ev_su if isinstance(ev_su, dict) else {}
            append_event(ev_record)

        # Apply state updates (per-event, with scene-level fallback for old auditor output)
        if audit:
            applied_any = False
            for ev in (audit or {}).get("events", []):
                su = ev.get("state_updates")
                if su is None:
                    su = (audit or {}).get("state_updates", {}) or {}
                if isinstance(su, dict) and su:
                    apply_state_updates(state, su)
                    applied_any = True
            if not applied_any and (audit or {}).get("state_updates"):
                apply_state_updates(state, audit["state_updates"])
                applied_any = True
            if applied_any:
                atomic_write(kb_path("state"), json.dumps(state, indent=2))
            apply_audit_extras(audit)
        # Phase 3: voice + knowledge + NPC checks (rule-based, no LLM)
        v_issues = voice_check(scene, chars)
        k_path = kb_path("character_knowledge")
        knowledge = json.loads(k_path.read_text(encoding="utf-8")) if k_path.exists() else {}
        k_issues = knowledge_check(scene, chars, knowledge)
        npc_path = kb_path("npc_registry")
        npc_reg = json.loads(npc_path.read_text(encoding="utf-8")) if npc_path.exists() else {}
        n_issues = npc_check(scene, npc_reg)
        all_issues = v_issues + k_issues + n_issues
        if all_issues:
            print("  Checks:")
            for iss in all_issues:
                print(f"    [{iss['severity']}] {iss['character']}: {iss['issue']}")

        # Print choices
        print("\nCHOICES:")
        for i, c in enumerate(choices, 1):
            print(f"  {i}. {c}")
        print("  (or type your own direction)")

        # Wait for input for NEXT scene
        ans = input("\nYour choice for next scene (number or text, 'q' to quit): ").strip()
        if ans.lower() in ("q", "quit", "exit"):
            print("Saved. Goodbye.")
            break
        # store chosen direction by writing a tiny pending file? Just keep in loop variable via re-prompt next iteration.
        # We'll pass direction via env-ish: write to a pending file.
        if ans.isdigit() and 1 <= int(ans) <= len(choices):
            chosen = choices[int(ans) - 1]
        else:
            chosen = ans if ans else "Continue the story naturally."
        # Save chosen direction as next default by appending to a scratch file (optional)
        (kb_path("last_choice")).write_text(chosen, encoding="utf-8")


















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
    name = name.strip()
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


# ── Hint ledger ───────────────────────────────────────────────────────────────












# ── Parts / chapters index (rebuildable from scene files) ─────────────────────






























# ── Feedback-driven generation constraints ───────────────────────────────────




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



# Analysis / Critique system





















# Skills system

















# kb_path function




# Add add_scene function to studio.py


# ── Chat with the AI ───────────────────────────────────────────────────────────


















if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nInterrupted. State saved up to last accepted scene.")
        sys.exit(0)


__all__ = [
    "active_project_name",
    "add_scene",
    "aggregated_feedback_constraints",
    "analysis_prompt",
    "analyze_scene",
    "append_chat",
    "append_event",
    "apply_audit_extras",
    "apply_proposals",
    "apply_reconciliation",
    "apply_state_updates",
    "atomic_write",
    "auditor_prompt",
    "chat_context",
    "chat_path",
    "chat_prompt",
    "clear_chat",
    "create_branch",
    "create_chapter",
    "create_part",
    "create_project",
    "create_style_from_samples",
    "current_branch",
    "delete_chapter",
    "delete_hint",
    "delete_part",
    "delete_project",
    "delete_scene",
    "delete_skill",
    "detect_edit",
    "deterministic_analysis_metrics",
    "deterministic_scene_checks",
    "find_fact_support",
    "flag_downstream",
    "generate_chapter_summary",
    "genre_style_rules",
    "get_structure",
    "git_commit_scene",
    "hint_audit",
    "kb_path",
    "knowledge_check",
    "list_branches",
    "list_hints",
    "list_skills",
    "load_analysis",
    "load_chat",
    "load_state",
    "log_failure",
    "main",
    "next_event_id",
    "next_scene_number",
    "normalize_analysis",
    "npc_check",
    "parse_json_robust",
    "project_base",
    "project_genre",
    "project_language",
    "project_subgenre",
    "project_summaries",
    "rebuild_state_from_events",
    "recent_feedback",
    "reconcile_scene",
    "reconciler_prompt",
    "rename_chapter",
    "rename_part",
    "resolve_hint",
    "retrieve_relevant_scenes",
    "save_analysis_plan",
    "save_feedback",
    "save_hint",
    "save_skill",
    "save_snapshot",
    "scan_for_edits",
    "set_active_chapter",
    "sha256_file",
    "showrunner_prompt",
    "skills_prompt_block",
    "split_chat_reply",
    "split_scene_and_choices",
    "switch_branch",
    "switch_project",
    "voice_check",
]
