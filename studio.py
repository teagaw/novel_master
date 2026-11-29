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

# projects helpers (unguarded; facade re-export).
from projects import (
    active_project_name,
    create_branch,
    create_project,
    create_style_from_samples,
    current_branch,
    delete_project,
    list_branches,
    list_projects,
    project_summaries,
    switch_branch,
    switch_project,
)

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


























# ── Hint ledger ───────────────────────────────────────────────────────────────












# ── Parts / chapters index (rebuildable from scene files) ─────────────────────






























# ── Feedback-driven generation constraints ───────────────────────────────────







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
