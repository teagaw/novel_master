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




def chat_path(scene: int) -> Path:
    return kb_path("scenes") / f"scene_{scene:02d}_chat.jsonl"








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












































def showrunner_prompt(lore: str, chars: list, state: dict, history: str, direction: str, brief: str = "",
                      feedback: str = "", npc_registry: dict = None, plot_threads: list = None,
                      timeline: list = None, language: str = "en", genre: str = "",
                      subgenre: str = "", skills_block: str = "", feedback_constraints: str = "") -> list:
    # Strip private fields (secrets) so character knowledge stays isolated (§7.1/§10).
    safe_chars = [{k: v for k, v in c.items() if k not in ("secrets",)} for c in chars]
    char_block = json.dumps(safe_chars, indent=2)
    state_block = json.dumps(state, indent=2)
    npc_block = json.dumps(npc_registry or {}, indent=2) if npc_registry else "(none)"
    threads_block = json.dumps(plot_threads or [], indent=2) if plot_threads else "(none)"
    timeline_block = json.dumps((timeline or [])[-5:], indent=2) if timeline else "(none)"
    if language == "ar-eg":
        lang_directive = ("LANGUAGE: Write ALL prose, dialogue, choices, and summaries in Egyptian Arabic (عامية مصرية). "
                          "Use colloquial Egyptian dialect, NOT formal Arabic (فصحى). "
                          "Characters speak naturally in Egyptian vernacular. "
                          "Narration can be slightly more formal but still accessible. "
                          "Do NOT use Gulf, Levantine, or Maghrebi dialect. Egyptian only.")
    else:
        lang_directive = "LANGUAGE: Write in English."
    style_rules = genre_style_rules(genre, subgenre)
    style_block = f"GENRE STYLE RULES ({genre}" + (f" / {subgenre}" if subgenre else "") + "):\n" + style_rules if style_rules else ""
    skills_block_full = skills_block if skills_block else ""
    feedback_block = f"FEEDBACK CONSTRAINTS (from reader ratings — address these):\n{feedback_constraints}" if feedback_constraints else ""
    system = f"""You are the Showrunner of a novel. You write ONE scene at a time.

{lang_directive}

{style_block}

{skills_block_full}

{feedback_block}

WORLD LORE:
{lore}

CHARACTERS (voice contracts - obey them strictly):
{char_block}

CURRENT CHARACTER STATE:
{state_block}

NPC REGISTRY (minor characters, factions, grudges):
{npc_block}

ACTIVE PLOT THREADS (mysteries, promises, foreshadowing, conflicts):
{threads_block}

RECENT TIMELINE (last 5 entries):
{timeline_block}

RULES:
- Write {core.CONFIG.get("scene_word_target", "600-800 words (soft target; dramatic purpose decides)")}.
- Obey world lore and character voices. No purple prose. Short sentences.
- Characters know ONLY what their knowledge ledger says they know. Do not leak secrets.
- Violence has consequences. Magic drains stamina.
- End the scene at a decision point.
- Output format (strict):
  SCENE:
  <prose>

  CHOICES:
  1. <choice>
  2. <choice>
  3. <choice>
  (generate 3 to 5 choices that arise naturally from the scene's tension; always allow custom input)
"""
    brief_block = f"\nSCENE BRIEF (author constraints - obey strictly):\n{brief}\n" if brief.strip() else ""
    feedback_block = f"\nAUTHOR FEEDBACK ON RECENT SCENES (apply these lessons):\n{feedback}\n" if feedback.strip() else ""
    user = f"""RECENT STORY SO FAR (last scenes):
{history if history else "(none yet - this is scene 1)"}

DIRECTOR DIRECTION FOR THIS SCENE:
{direction}
{brief_block}
{feedback_block}
Write the scene now."""
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def auditor_prompt(scene_text: str, chars: list, language: str = "en") -> list:
    safe_chars = [{k: v for k, v in c.items() if k not in ("secrets",)} for c in chars]
    if language == "ar-eg":
        lang_note = "The scene is in Egyptian Arabic. Extract facts in Egyptian Arabic where applicable."
    else:
        lang_note = "The scene is in English."
    system = ("You are a data extraction engine. " + lang_note + " Read the scene. Extract ONLY hard factual state changes.\n" +
              'If a change is ambiguous, flag it as UNCERTAIN. Do not infer. Do not interpret metaphor.\n' +
              'Output strict JSON only, no markdown fences, matching this schema:\n' +
              '{\n' +
              '  "events": [{"type": "action|dialogue|discovery|injury|item_gain|item_loss|relationship_change|location_change", "actor": "char_id or null", "summary": "short factual", "target": "char_id or null", "uncertain": false, "state_updates": {"char_id": {"location": "str or null", "inventory_add": [], "inventory_remove": [], "status": "str or null", "relationships": {"other_char_id": "str"}}}}],\n' +
              '  "characters_present": ["char_id"],\n' +
              '  "location": "str",\n' +
              '  "plot_threads": [{"id": "thread_id", "type": "mystery|promise|foreshadowing|conflict|object", "description": "short", "status": "open|resolved", "characters": ["char_id"], "introduced_scene": 1}],\n' +
              '  "timeline_entry": {"scene": 1, "date": "day 3", "duration": "1 hour", "location": "Salt Market", "characters_present": ["c1"]},\n' +
              '  "npc_updates": [{"name": "NPC Name", "voice_tags": ["gruff", "merchant"], "faction": "Merchant Council", "grudge": "none", "last_interaction_scene": 1}],\n' +
              '  "knowledge_updates": {"char_id": {"learned": ["fact the character now knows"], "suspected": ["fact they now suspect"]}}\n' +
              '}\n\n' +
              'Put state_updates INSIDE each event (per-event deltas). If an event has no state change, set "state_updates": {}. Do NOT use a top-level state_updates field.')
    user = f"CHARACTERS: {json.dumps(safe_chars)}\n\nSCENE:\n{scene_text}\n\nExtract now."
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]




def split_scene_and_choices(raw: str):
    # Split on CHOICES: marker
    m = re.search(r"SCENE:\s*(.*?)\n\s*CHOICES:\s*(.*)", raw, re.DOTALL | re.IGNORECASE)
    if m:
        scene = m.group(1).strip()
        choices_raw = m.group(2).strip()
    else:
        lines = raw.splitlines()
        cut = len(lines)
        for i in range(len(lines) - 1, -1, -1):
            if re.match(r"\s*\d+\.\s", lines[i]):
                cut = i
            else:
                if cut != len(lines):
                    break
        scene = "\n".join(lines[:cut]).strip()
        choices_raw = "\n".join(lines[cut:]).strip()
    choices = []
    for line in choices_raw.splitlines():
        line = line.strip()
        mm = re.match(r"(\d+)\.\s*(.+)", line)
        if mm:
            choices.append(mm.group(2).strip())
    scene = re.sub(r"^SCENE:\s*", "", scene, flags=re.IGNORECASE).strip()
    lowered = scene.lower()
    if (re.match(r"^(here'?s\s+(a\s+)?thinking process|thinking process:)", scene, re.IGNORECASE)
            or "<prose>" in lowered or "<choice>" in lowered
            or scene.lstrip().startswith("`")):
        return "", choices
    return scene, choices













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


def reconciler_prompt(original: str, edited: str, chars: list, events: list) -> list:
    safe_chars = [{k: v for k, v in c.items() if k not in ("secrets",)} for c in chars]
    orig_short = original[:1200]
    edited_short = edited[:1200]
    events_short = json.dumps(events[:10])[:800]
    system = "You are a JSON-only API. Compare two versions of a scene. Output ONLY a valid JSON object. No analysis, no explanation, no markdown. Just JSON."
    system += "\nSchema: {\"summary\":\"...\",\"passages_changed\":[\"...\"],\"affected_events\":[104],\"proposals\":[{\"proposal_id\":\"p1\",\"op\":\"nullify\",\"target_event_id\":104,\"description\":\"...\",\"confidence\":0.9,\"auto_safe\":false,\"downstream_entities\":[\"key\"]}],\"downstream_entities\":[\"key\"]}"
    system += "\nops: add|modify|remove|nullify. auto_safe=true only for spelling/grammar rewording. Be conservative."
    user = "CHARACTERS: " + json.dumps(safe_chars) + "\n\nORIGINAL:\n" + orig_short + "\n\nEDITED:\n" + edited_short + "\n\nEVENTS: " + events_short + "\n\nOutput JSON now."
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]










def reconcile_scene(n: int) -> dict | None:
    """Generate reconciliation proposals for an edited (dirty) scene.

    Returns a dict with summary, passages_changed, affected_events, proposals,
    downstream_entities, downstream_scenes. Returns None if no snapshot/original.
    """
    scene_path = kb_path("scenes") / f"scene_{n:02d}.md"
    snap = snapshot_path(n)
    meta_path = kb_path("scenes") / f"scene_{n:02d}_meta.json"
    if not scene_path.exists() or not snap.exists() or not meta_path.exists():
        return None
    original = snap.read_text(encoding="utf-8")
    edited = scene_path.read_text(encoding="utf-8")
    if original.strip() == edited.strip():
        # no actual change; clear dirty
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["status"] = "accepted"
            meta["hash"] = sha256_file(scene_path)
            atomic_write(meta_path, json.dumps(meta, indent=2))
            save_snapshot(n, edited)
        except (json.JSONDecodeError, OSError):
            pass
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    _cp = kb_path("characters")
    chars = json.loads(_cp.read_text(encoding="utf-8")) if _cp.exists() else []
    # Prefer events from the event log (which have event_ids) over meta.events (legacy)
    events = []
    log_path = kb_path("events") / "event_log.jsonl"
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
                if ev.get("scene") == n:
                    events.append(ev)
            except json.JSONDecodeError:
                continue
    if not events:
        events = meta.get("events", []) or []
    try:
        raw = llm.llm_call(core.CONFIG["auditor_model"], reconciler_prompt(original, edited, chars, events),
                       core.CONFIG["max_tokens_auditor"], 0.2, json_mode=True)
        data = parse_json_robust(raw)
    except Exception as e:  # broad: reconciler/auditor failure -> report, don't crash
        return {"error": str(e)}
    entities = data.get("downstream_entities", []) or []
    downstream = flag_downstream(entities, after_scene=n)
    data["downstream_scenes"] = downstream
    data["scene"] = n
    return data




def apply_reconciliation(proposals: list[dict], scene: int | None = None,
                        downstream_entities: list[str] | None = None) -> dict:
    """Apply accepted proposals: append retcons, rebuild state, refresh snapshot/hash.

    Returns {applied, rebuilt, flagged_scenes}.
    """
    accepted = [p for p in proposals if p.get("accepted", True)]
    applied = apply_proposals([{**p, "scene": scene} for p in accepted])
    new_state = rebuild_state_from_events()
    atomic_write(kb_path("state"), json.dumps(new_state, indent=2))
    # clear dirty + update hash/snapshot for the reconciled scene
    if scene is not None:
        sp = kb_path("scenes") / ("scene_%02d.md" % scene)
        mp = kb_path("scenes") / ("scene_%02d_meta.json" % scene)
        if sp.exists() and mp.exists():
            try:
                meta = json.loads(mp.read_text(encoding="utf-8"))
                meta["status"] = "reconciled"
                meta["hash"] = sha256_file(sp)
                atomic_write(mp, json.dumps(meta, indent=2))
                save_snapshot(scene, sp.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError, ValueError):
                pass
    entities = downstream_entities or []
    for p in accepted:
        entities = entities + (p.get("downstream_entities") or [])
    flagged = flag_downstream(entities, after_scene=scene) if entities else []
    return {"applied": applied, "rebuilt": True, "flagged_scenes": flagged}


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
def list_hints() -> list:
    p = kb_path("hints")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def _write_hints(hints: list):
    atomic_write(kb_path("hints"), json.dumps(hints, indent=2))


def save_hint(hint_id: str, surface: str, truth: str, planted_in: int = 0) -> dict:
    hints = list_hints()
    entry = next((h for h in hints if h.get("id") == hint_id), None)
    if entry is None:
        entry = {"id": hint_id, "status": "open", "resolved_in": None}
        hints.append(entry)
    entry.update(surface=surface, truth=truth, planted_in=planted_in)
    _write_hints(hints)
    return entry


def delete_hint(hint_id: str) -> bool:
    hints = list_hints()
    kept = [h for h in hints if h.get("id") != hint_id]
    if len(kept) == len(hints):
        return False
    _write_hints(kept)
    return True


def resolve_hint(hint_id: str, resolved_in: int) -> bool:
    hints = list_hints()
    entry = next((h for h in hints if h.get("id") == hint_id), None)
    if entry is None:
        return False
    entry["status"] = "resolved"
    entry["resolved_in"] = resolved_in
    _write_hints(hints)
    return True


def hint_audit() -> list:
    latest = next_scene_number() - 1
    return [{"id": h.get("id", ""),
             "issue": "unresolved since scene " + str(h.get("planted_in", 0))}
            for h in list_hints()
            if h.get("status") != "resolved" and latest - h.get("planted_in", 0) >= 5]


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
def add_scene(text: str, improve: bool = False, options: list = None, direction: str = "") -> dict:
    """Add a new scene to the current project from draft text. Optionally improve it."""
    if options is None:
        options = []
    text = text.strip()
    if not text:
        return {"ok": False, "error": "Empty text"}
    n = next_scene_number()
    base = project_base()
    # If improve, run through showrunner
    if improve:
        chars_path = kb_path("characters")
        chars = json.loads(chars_path.read_text(encoding="utf-8")) if chars_path.exists() else []
        chars = [{k: v for k, v in c.items() if k != "secrets"} for c in chars]
        state = load_state()
        lore_path = kb_path("lore")
        lore = lore_path.read_text(encoding="utf-8") if lore_path.exists() else ""
        npc_path = kb_path("npc_registry")
        npc_registry = json.loads(npc_path.read_text(encoding="utf-8")) if npc_path.exists() else {}
        threads_path = kb_path("plot_threads")
        plot_threads = json.loads(threads_path.read_text(encoding="utf-8")) if threads_path.exists() else []
        timeline_path = kb_path("timeline")
        timeline = json.loads(timeline_path.read_text(encoding="utf-8")) if timeline_path.exists() else []
        language = project_language()
        genre = project_genre()
        subgenre = project_subgenre()
        instructions = [core.IMPROVE_OPTIONS.get(o, o) for o in options if o in core.IMPROVE_OPTIONS]
        if direction:
            instructions.append(direction)
        improve_dir = "Improve this scene. " + " ".join(instructions) if instructions else "Improve this scene's prose quality."
        history = retrieve_relevant_scenes(improve_dir, chars, 3)
        msgs = showrunner_prompt(lore, chars, state, history, improve_dir, "", recent_feedback(3),
                                 npc_registry, plot_threads, timeline, language, genre, subgenre)
        raw = llm.llm_call(core.CONFIG["showrunner_model"], msgs, core.CONFIG["max_tokens_showrunner"], core.CONFIG["temperature"])
        text, choices = split_scene_and_choices(raw)
    else:
        choices = []
    sp = kb_path("scenes") / ("scene_%02d.md" % n)
    atomic_write(sp, text)
    save_snapshot(n, text)
    meta = {"scene": n, "hash": sha256_file(sp), "status": "accepted",
            "characters_present": [], "location": None, "events": [], "choices": choices}
    atomic_write(kb_path("scenes") / ("scene_%02d_meta.json" % n), json.dumps(meta, indent=2))
    git_commit_scene(n, "added scene %d" % n)
    return {"ok": True, "scene": n, "text": text, "choices": choices}


# ── Chat with the AI ───────────────────────────────────────────────────────────
CHAT_ACTIONS = {"rewrite_plan"}


def load_chat(scene: int) -> list:
    p = chat_path(scene)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def append_chat(scene: int, messages: list):
    p = chat_path(scene)
    p.parent.mkdir(parents=True, exist_ok=True)
    with core.EVENT_LOG_LOCK:
        with p.open("a", encoding="utf-8") as f:
            for m in messages:
                f.write(json.dumps(m, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())


def clear_chat(scene: int) -> bool:
    p = chat_path(scene)
    if p.exists():
        p.unlink()
        return True
    return False


def _validate_action(action: dict) -> dict | None:
    if not isinstance(action, dict):
        return None
    kind = action.get("type")
    if kind not in CHAT_ACTIONS:
        return None
    args = action.get("args")
    if not isinstance(args, dict):
        args = {}
    if kind == "rewrite_plan":
        text = args.get("text")
        if not isinstance(text, str) or not text.strip():
            return None
        if len(text) > 4000:
            return None
        return {"type": "rewrite_plan", "args": {"text": text}}
    return None


def split_chat_reply(raw: str) -> tuple:
    if not raw:
        return "", []
    first_line = raw.strip().splitlines()[0].lower() if raw.strip() else ""
    reasoning_markers = ("here's a thinking process", "thinking process:", "analyze user input",
                         "analyze the request", "let's outline", "let's write", "i need to",
                         "the user is asking", "step 1:", "1. **")
    if any(first_line.startswith(m) for m in reasoning_markers):
        return "The model returned reasoning instead of a reply. Try again.", []
    actions = []
    text = raw
    matches = list(re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL | re.IGNORECASE))
    if matches:
        last = matches[-1]
        try:
            obj = json.loads(last.group(1))
            if isinstance(obj, dict) and isinstance(obj.get("actions"), list):
                actions = [a for a in (_validate_action(x) for x in obj["actions"]) if a]
                text = raw[:last.start()].strip()
        except (json.JSONDecodeError, ValueError):
            pass
    else:
        m = re.search(r"\{[^{}]*\"actions\"\s*:\s*\[.*\]\s*\}\s*$", raw, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(0))
                if isinstance(obj, dict) and isinstance(obj.get("actions"), list):
                    actions = [a for a in (_validate_action(x) for x in obj["actions"]) if a]
                    text = raw[:m.start()].strip()
            except (json.JSONDecodeError, ValueError):
                pass
    return text, actions


def _detect_language(text: str) -> str:
    if any("\u0600" <= c <= "\u06ff" for c in text):
        return "ar-eg"
    return "en"


def chat_context(scene: int, include_analysis: bool = True, plan: str = "") -> dict:
    scene_path = kb_path("scenes") / f"scene_{scene:02d}.md"
    scene_text = (scene_path.read_text(encoding="utf-8") if scene_path.exists() else "")[:4000]
    lore_path = kb_path("lore")
    lore = lore_path.read_text(encoding="utf-8") if lore_path.exists() else ""
    chars_path = kb_path("characters")
    try:
        chars = json.loads(chars_path.read_text(encoding="utf-8")) if chars_path.exists() else []
    except (json.JSONDecodeError, OSError):
        chars = []
    chars = [{k: v for k, v in c.items() if k != "secrets"} for c in chars if isinstance(c, dict)]
    state = load_state() if kb_path("state").exists() else None
    meta_path = kb_path("scenes") / f"scene_{scene:02d}_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    analysis = meta.get("analysis") if include_analysis else None
    if not isinstance(analysis, dict):
        analysis = None
    if not plan.strip():
        plan = (analysis or {}).get("improvement_plan", "") if isinstance(analysis, dict) else ""
    markers = meta.get("chat_markers") if isinstance(meta.get("chat_markers"), list) else []
    scene_hash = meta.get("analysis", {}).get("scene_hash") if isinstance(meta.get("analysis"), dict) else None
    analysis_run = meta.get("chat_run_counter", 0) if isinstance(meta.get("chat_run_counter"), int) else 0
    if not analysis_run and isinstance(analysis, dict):
        analysis_run = analysis.get("analysis_run", 0)
    language = project_language()
    if any("\u0600" <= c <= "\u06ff" for c in scene_text):
        language = "ar-eg"
    skills = skills_prompt_block("chat " + scene_text[:200])
    return {
        "scene": scene,
        "scene_text": scene_text,
        "lore": lore,
        "chars": chars,
        "state": state,
        "analysis": analysis,
        "plan": plan,
        "skills": skills,
        "language": language,
        "scene_hash": scene_hash,
        "analysis_run": analysis_run,
        "markers": markers,
    }


def chat_prompt(ctx: dict, history: list, message: str) -> list:
    scene_text = ctx["scene_text"]
    total = len(scene_text)
    scene_slice = scene_text[:4000]
    lore_slice = (ctx["lore"] or "")[:1500]
    chars_slice = json.dumps(ctx["chars"] or [])[:2000]
    skills_slice = (ctx["skills"] or "")[:2000]
    analysis_slice = json.dumps(ctx["analysis"], ensure_ascii=False)[:2000] if ctx["analysis"] else ""
    plan_slice = (ctx["plan"] or "")[:1500]
    lang = ctx["language"]
    lang_directive = ("Egyptian Arabic dialect" if lang == "ar-eg" else "English")
    markers_note = ""
    if ctx.get("markers"):
        markers_note = "Recent analysis context:\n" + "\n".join(
            f"- run {m.get('run')}: rating {m.get('rating')}, hash {m.get('hash')}" for m in ctx["markers"]
        ) + "\n\n"
    stale_note = ""
    if ctx.get("analysis") and ctx.get("scene_hash"):
        current_hash = sha256_file(kb_path("scenes") / f"scene_{ctx['scene']:02d}.md") if (kb_path("scenes") / f"scene_{ctx['scene']:02d}.md").exists() else None
        if current_hash and current_hash != ctx["scene_hash"]:
            stale_note = "WARNING: the scene text changed after this analysis; scores may refer to prose that no longer exists.\n\n"
    system = (
        "You are a candid co-writer discussing a scene with its author. "
        "Explain scores, defend them when asked, and revise the improvement plan when the author "
        "gives context. Hold your assessment unless the author gives new information about the text; "
        "say plainly when you are conceding. Chat never alters stored scores — only the improvement "
        "plan. If you mention score changes, it is just text; the stored rating is never modified. "
        "Discuss in " + lang_directive + ". Do not mix languages except direct quotations from the "
        "source text. The scene text provided is the first " + str(len(scene_slice)) + " of " + str(total) +
        " characters; say so when the relevant passage is beyond what is visible. "
        "Do not output a thinking process, plan, or reasoning transcript. "
        "If you want to propose an app action, append a single trailing fenced ```json block of the "
        "form {\"actions\":[{\"type\":\"...\",\"args\":{...}}]}. Never claim an action was executed; "
        "always propose. "
        "Never modify prose, lore, or state. "
        "Actions available: rewrite_plan {text: non-empty string, max 4000 chars}."
    )
    parts = []
    if markers_note:
        parts.append(markers_note)
    if stale_note:
        parts.append(stale_note)
    if scene_slice:
        parts.append("SCENE (first " + str(len(scene_slice)) + " of " + str(total) + " chars):\n" + scene_slice)
    if analysis_slice:
        parts.append("ANALYSIS:\n" + analysis_slice)
    if plan_slice:
        parts.append("IMPROVEMENT PLAN:\n" + plan_slice)
    if lore_slice:
        parts.append("LORE:\n" + lore_slice)
    if chars_slice and chars_slice != "[]":
        parts.append("CHARACTERS:\n" + chars_slice)
    if skills_slice:
        parts.append(skills_slice)
    context = "\n\n".join(parts)
    messages = [{"role": "system", "content": system}]
    # Keep the latest action-bearing message whole; reduce older ones to a note.
    latest_action_idx = -1
    for i in range(len(history) - 1, -1, -1):
        if isinstance(history[i], dict) and history[i].get("actions"):
            latest_action_idx = i
            break
    for i, m in enumerate(history):
        if not isinstance(m, dict):
            continue
        role = m.get("role", "user")
        if role not in ("user", "assistant"):
            role = "user"
        content = m.get("content", "")
        if i != latest_action_idx and m.get("actions"):
            content = "[proposed a plan rewrite]"
        if role == "user":
            content = content[:1500]
        else:
            content = content[:500]
        messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": context + "\n\nAUTHOR MESSAGE:\n" + message})
    return messages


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
