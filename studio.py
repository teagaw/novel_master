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

# cli helpers (unguarded; facade re-export).
from cli import (
    main,
)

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
