"""Render REFACTOR_MAP.md from the AST-derived Phase 1 data."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "refactor_snapshots"
DATA = json.loads((OUT / "refactor_map_data.json").read_text(encoding="utf-8"))

assert DATA["violations"] == [], DATA["violations"]


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |",
             "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        cells = []
        for c in row:
            c = "" if c is None else str(c)
            cells.append(c.replace("|", "\\|").replace("\n", " "))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def block(obj, indent=1):
    return "```json\n" + json.dumps(obj, indent=indent, sort_keys=False) + "\n```"


def join(xs):
    return ", ".join(xs) if xs else "—"


NOTES = {
    "main": "135 lines; cannot stay in the ≤50-line shim, so it moves to cli.py.",
    "_detect_language": "No callers in the repo; moved unchanged (rule 3).",
    "git_commit_scene": "Must stay below generation: add_scene calls it. Moved to scenes, not projects.",
    "delete_scene": "Must be in structure: it needs _structure_path/_save_structure; scenes (L1) would import upward.",
    "apply_audit_extras": "Writes plot_threads/timeline/character_knowledge/npc_registry, not the event log.",
    "parse_json_robust": "Reads DIMENSION_KEYS; both must be in core or core would import upward.",
    "canon_context": "Patch target (guard in test_analysis_context).",
    "llm_call": "Patch target; 11 sites across the suite.",
    "_SCENE_FILE_RE": "Only reader: project_summaries.",
    "CHAT_ACTIONS": "Only reader: _validate_action.",
    "ANALYSIS_PLACEHOLDERS": "Only reader: _is_analysis_placeholder.",
    "DIMENSION_KEYS": "Read by parse_json_robust, normalize_analysis, analyze_scene, import_pipeline.",
    "IMPROVE_OPTIONS": "Read by add_scene and import_pipeline.",
    "EVENT_LOG_LOCK": "Consumers: next_event_id, append_event, append_chat.",
    "API_KEY": "Frozen at import; read by api_keys and main.",
    "BASE_URL": "Frozen at import; read by llm_call.",
    "BASE": "Patch target (44 sites); read by the path helpers and the module-level CONFIG.",
    "CONFIG": "Patch target; read by llm, generation, analysis, cli, and import_pipeline.",
    "project_summaries": "Reads each project's config and scene files directly; uses _SCENE_FILE_RE.",
    "retrieve_relevant_scenes": "Scene-file retrieval only; depends on kb_path, not generation.",
    "flag_downstream": "Scans scene files and meta for entities; no event-log write.",
    "rebuild_state_from_events": "Calls apply_state_updates; read by generation's apply_reconciliation.",
    "split_scene_and_choices": "Pure parser of model output.",
    "showrunner_prompt": "Reads CONFIG; calls genre_style_rules.",
    "reconcile_scene": "Reads CONFIG; calls flag_downstream and save_snapshot.",
    "add_scene": "Reads CONFIG and IMPROVE_OPTIONS; calls scenes, state, and llm.",
    "create_style_from_samples": "Calls save_skill; projects is above skills.",
    "generate_chapter_summary": "Calls _find_chapter and get_structure.",
    "chat_context": "Calls load_state and skills_prompt_block.",
    "apply_proposals": "Writes the event log via append_event.",
    "find_fact_support": "Reads the event log.",
    "_nullified_ids": "Reads the event log.",
    "hint_audit": "Calls next_scene_number.",
    "analyze_scene": "Calls canon_context and llm_call.",
    "_structure_path": "Calls project_base.",
    "delete_part": "Calls delete_scene.",
    "delete_chapter": "Calls delete_scene.",
    "active_project_name": "Calls list_projects.",
    "create_project": "Calls create_style_from_samples.",
    "switch_project": "Writes the active-project file.",
    "list_branches": "Git operation; reads project_base.",
    "current_branch": "Git operation; reads project_base.",
    "create_branch": "Git operation; calls list_branches.",
    "switch_branch": "Git operation; calls list_branches.",
    "split_chat_reply": "Uses _validate_action.",
    "_validate_action": "Reads CHAT_ACTIONS.",
    "save_hint": "Calls _write_hints.",
    "delete_hint": "Calls _write_hints.",
    "resolve_hint": "Calls _write_hints.",
    "_write_hints": "Calls atomic_write and kb_path.",
    "get_structure": "Calls _default_structure, _find_chapter, _save_structure, _scene_numbers.",
    "_default_structure": "Calls _scene_numbers.",
    "_scene_numbers": "Calls kb_path.",
    "_save_structure": "Calls _structure_path and atomic_write.",
    "voice_check": "Deterministic check; pure.",
    "npc_check": "Deterministic check; pure.",
    "knowledge_check": "Deterministic check; pure.",
    "deterministic_scene_checks": "Deterministic check; pure.",
    "normalize_analysis": "Reads DIMENSION_KEYS.",
    "analyze_scene": "Calls canon_context, llm_call, and normalize_analysis.",
    "project_config": "Core: calls project_base.",
    "project_language": "Core: calls project_config.",
    "project_genre": "Core: calls project_config.",
    "project_subgenre": "Core: calls project_config.",
    "genre_style_rules": "Core: reads BASE; calls log_failure.",
    "kb_path": "Core: calls project_base.",
    "project_base": "Core: reads BASE and the active-project file.",
    "_projects_dir": "Core: reads BASE.",
    "_active_project_file": "Core: reads BASE.",
    "log_failure": "Core: called by genre_style_rules, llm_call, and the branch helpers.",
    "atomic_write": "Core: pure file write; used by both L1 modules (skills and scenes).",
    "sha256_file": "Core: pure hash helper.",
    "next_scene_number": "Scene-file IO; calls kb_path.",
    "snapshot_path": "Scene-file IO; calls kb_path.",
    "save_snapshot": "Calls atomic_write and snapshot_path.",
    "feedback_path": "Scene feedback IO; calls kb_path.",
    "save_feedback": "Calls atomic_write and feedback_path.",
    "recent_feedback": "Scene feedback IO; calls kb_path.",
    "detect_edit": "Scene file hashing; calls atomic_write, kb_path, sha256_file.",
    "scan_for_edits": "Calls detect_edit and kb_path.",
    "aggregated_feedback_constraints": "Calls recent_feedback; only web_ui calls it.",
    "load_state": "State IO; calls kb_path.",
    "apply_state_updates": "Pure state update.",
    "api_keys": "Reads API_KEY and CONFIG.",
    "log_usage": "Reads CONFIG; calls kb_path.",
    "skills_dir": "Calls kb_path.",
    "list_skills": "Calls skills_dir.",
    "load_active_skills": "Calls list_skills.",
    "skills_prompt_block": "Calls load_active_skills.",
    "save_skill": "Calls atomic_write and skills_dir.",
    "delete_skill": "Calls skills_dir.",
    "chat_path": "Calls kb_path.",
    "load_chat": "Calls chat_path.",
    "append_chat": "Calls chat_path; reads EVENT_LOG_LOCK.",
    "clear_chat": "Calls chat_path.",
    "chat_prompt": "Calls kb_path and sha256_file.",
    "list_hints": "Calls kb_path.",
}

L = DATA["layers"]

def lines_of(d):
    return f"{d['start']}–{d['end']}"

def def_rows():
    rows = []
    for d in DATA["definitions"]:
        note = NOTES.get(d["name"], "")
        if d["kind"] == "global" and not note:
            g = next(g for g in DATA["definitions"] if g["name"] == d["name"])
            note = "module-level value"
        rows.append([f"`{d['name']}`", d["kind"], lines_of(d), f"`{d['destination']}`", note])
    return rows

def call_rows():
    rows = []
    for e in sorted(DATA["cross_edges"],
                    key=lambda x: (x["caller_layer"], x["caller_module"], x["caller"], x["callee"])):
        direction = "down" if e["caller_layer"] > e["callee_layer"] else ("side" if e["caller_layer"] == e["callee_layer"] else "up")
        rows.append([f"`{e['caller']}`", f"{e['caller_module']} (L{e['caller_layer']})",
                     f"`{e['callee']}`", f"{e['callee_module']} (L{e['callee_layer']})", direction])
    return rows

def global_rows():
    rows = []
    for e in sorted(DATA["global_edges"],
                    key=lambda x: (x["reader_layer"], x["reader_module"], x["reader"], x["global"])):
        direction = "down" if e["reader_layer"] > e["global_layer"] else ("side" if e["reader_layer"] == e["global_layer"] else "up")
        rows.append([f"`{e['reader']}`", f"{e['reader_module']} (L{e['reader_layer']})",
                     f"`{e['global']}`", f"{e['global_module']} (L{e['global_layer']})", direction])
    return rows

def guarded_rows():
    rows = []
    for g in DATA["guarded"]:
        rows.append([f"`{g['name']}`", g["kind"], f"`{g['owner']}`",
                     ", ".join(g["guarded_because"]),
                     join([f"`{x}`" for x in g["internal_readers"]]),
                     join([f"`{x}`" for x in g["external_readers"]]),
                     str(g["patch_sites"]) if g["patch_sites"] else "—",
                     g["moves_at"]])
    return rows

def transition_sections():
    out = []
    files = sorted({t["file"] for t in DATA["transition"]})
    for f in files:
        rows = []
        for t in sorted([x for x in DATA["transition"] if x["file"] == f], key=lambda x: x["line"]):
            rows.append([t["line"], f"`{t['test']}`", f"`{t['target_now']}`",
                         f"`{t['after_phase2']}`", f"`{t['after_phase3']}`", f"`{t['after_phase4']}`",
                         join([f"`{c}`" for c in t["consumers"]]),
                         "guard" if t["exemption"] else "—"])
        out.append(f"### {f}\n\n" + table(
            ["Line", "Test / helper", "Target now", "After 2", "After 3", "After 4", "Consumers", "Exemption"], rows))
    return "\n\n".join(out)

def module_all_rows():
    rows = []
    for m, names in DATA["module_all"].items():
        layer = "exempt" if m in DATA["exempt"] else f"L{L[m]}"
        rows.append([f"`{m}`", layer, str(len(names))])
    return rows

MODULE_REASONS = [
    ["`core`", "L0", "None (lowest layer).",
     "llm (`CONFIG`, `log_failure`); scenes/state/skills (`kb_path`, `atomic_write`); analysis/generation (`project_*`); chat (`project_language`); cli (`CONFIG`, `BASE`).",
     "`log_failure` is called by `genre_style_rules` (core) and `parse_json_robust` reads `DIMENSION_KEYS`; placing either in llm/analysis would make core import upward. `atomic_write` is used by skills and scenes (both L1), so any L1 home creates a sideways edge. `kb_path`/`project_base` are used by every layer."],
    ["`llm`", "L1", "core (`CONFIG`, `log_failure`, `kb_path` via `log_usage`).",
     "analysis/generation (`llm_call`); cli (`main`→`llm_call`); import_pipeline (`llm_call`); web_ui (`llm_call`).",
     "Merging into core would make core import `httpx` and `load_dotenv`, failing gate 14."],
    ["`scenes`", "L1", "core (`kb_path`, `atomic_write`, `sha256_file`, `project_base`).",
     "generation (`add_scene`: `retrieve_relevant_scenes`, `save_snapshot`, `git_commit_scene`, `next_scene_number`; `reconcile_scene`: `save_snapshot`, `snapshot_path`, `flag_downstream`); hints (`next_scene_number`); import_pipeline (`recent_feedback`, `save_snapshot`); cli (`next_scene_number`, `save_snapshot`, `recent_feedback`, `retrieve_relevant_scenes`).",
     "`git_commit_scene` cannot move to projects (L4) because `add_scene` (L3) calls it. `delete_scene` is in structure because it needs `_structure_path`/`_save_structure`; keeping it in scenes (L1) would import structure (L2) upward."],
    ["`skills`", "L1", "core (`kb_path`, `atomic_write`).",
     "chat (`chat_context`→`skills_prompt_block`); projects (`create_style_from_samples`→`save_skill`); web_ui (`list_skills`, `save_skill`, `delete_skill`).",
     "Merging into scenes would make chat and projects import scene IO for skill files; merging into state would put skill files in the state module. The forcing edges are chat→skills and projects→skills."],
    ["`state`", "L1", "core (`kb_path`).",
     "canon (`canon_context`→`load_state`); chat (`chat_context`→`load_state`); generation (`add_scene`→`load_state`; `apply_reconciliation`→`rebuild_state_from_events`); cli (`load_state`, `apply_state_updates`); web_ui (`load_state`, `apply_state_updates`, `rebuild_state_from_events`).",
     "`rebuild_state_from_events` is here because it calls `apply_state_updates` and is called by generation (L3). Merging into scenes would put state IO in the scene module; scenes never reads state."],
    ["`canon`", "L2", "state (`canon_context`→`load_state`); core (`kb_path`, `atomic_write`).",
     "analysis (`analyze_scene`→`canon_context`); cli (`main`→`apply_audit_extras`); web_ui (`apply_audit_extras`); tests (`apply_audit_extras`).",
     "`apply_audit_extras` writes plot_threads, timeline, character_knowledge, and npc_registry. It cannot live in events (event-log-only) and merging into structure would give structure two unrelated state stores. `canon_context` cannot move down to L1 because it calls `load_state` (L1) sideways."],
    ["`structure`", "L2", "core (`project_base`, `kb_path`, `atomic_write`).",
     "web_ui (structure CRUD); `delete_part`/`delete_chapter` (same module) call `delete_scene`.",
     "`delete_scene` is here because it needs `_structure_path`/`_save_structure`; in scenes (L1) it would import structure (L2) upward. `generate_chapter_summary` is here because it calls `_find_chapter`/`get_structure`."],
    ["`events`", "L2", "core (`EVENT_LOG_LOCK`, `kb_path`).",
     "generation (`apply_reconciliation`→`apply_proposals`); cli (`main`→`append_event`, `next_event_id`); web_ui (`append_event`, `next_event_id`, `apply_proposals`); backfill_events (`next_event_id`); tests (`apply_proposals`, `find_fact_support`).",
     "`apply_proposals` is here because it calls `append_event`/`next_event_id`. `apply_audit_extras` is excluded because it writes canon files, not the event log. Merging into state would put event-log writes in state; merging into canon would make canon own the log."],
    ["`analysis`", "L3", "canon (`canon_context`); llm (`llm_call`); core (`project_language`, `DIMENSION_KEYS`, `CONFIG`).",
     "web_ui (`analyze_scene`, checks, `load_analysis`, `save_analysis_plan`); cli (`voice_check`, `npc_check`, `knowledge_check`); import_pipeline (`analysis_prompt`, `deterministic_analysis_metrics`, `normalize_analysis`).",
     "The forcing dependency is canon (L2), so analysis must be above L2. The forcing consumer is web_ui/cli (L6). Merging into generation (L3) would put the analysis prompt, metrics, and normalization in the generation module."],
    ["`generation`", "L3", "scenes (L1); state (L1); events (L2); llm (L1); core.",
     "web_ui (`add_scene`, `reconcile_scene`, `apply_reconciliation`, prompt builders, `split_scene_and_choices`); cli (`showrunner_prompt`, `auditor_prompt`, `split_scene_and_choices`); import_pipeline (prompt builders); tests.",
     "`apply_reconciliation` calls `apply_proposals` (events L2); if generation were L2, that edge would be sideways. So generation must be above events L2. `add_scene` calls scenes L1 and state L1; those are down."],
    ["`hints`", "L3", "scenes (`hint_audit`→`next_scene_number`); core (`kb_path`, `atomic_write`).",
     "web_ui (all hint routes).",
     "Merging into scenes would put the hint ledger in the scene module; merging into generation would mix hints with prose generation. The forcing dependency is scenes L1."],
    ["`chat`", "L4", "skills (`chat_context`→`skills_prompt_block`); state (`chat_context`→`load_state`); core (`project_language`, `kb_path`, `sha256_file`, `EVENT_LOG_LOCK`).",
     "web_ui (chat routes); tests (chat functions).",
     "If chat moved down to L1 it would sit beside state (L1) and import it sideways. Merging into projects (L4) would mix chat with project lifecycle."],
    ["`projects`", "L4", "skills (`create_style_from_samples`→`save_skill`); core (`project_base`, `kb_path`, `atomic_write`, `log_failure`).",
     "web_ui (project and branch routes); import_pipeline (`create_project`, `switch_project`); tests (`create_project`, `project_summaries`).",
     "`git_commit_scene` is not here because `add_scene` (L3) calls it; it lives in scenes L1. Branch helpers are here because only web_ui calls them and they depend on core. Merging into chat (L4) would mix project lifecycle with chat."],
    ["`import_pipeline`", "L5", "analysis (L3); generation (L3); scenes (L1); state (L1); llm (L1); core.",
     "web_ui (L6) imports it.",
     "Existing pipeline module; merging into web_ui would put HTTP routes and pipeline logic together. It sits above generation/analysis because it calls them."],
    ["`web_ui`", "L6", "import_pipeline (L5); projects (L4); generation (L3); analysis (L3); chat (L4); hints (L3); structure (L2); scenes (L1); state (L1); llm (L1); core.",
     "None (top).",
     "Peer of cli; neither imports the other. `GEN_LOCK` stays here."],
    ["`cli`", "L6", "generation (L3); analysis (L3); events (L2); canon (L2); state (L1); scenes (L1); llm (L1); core.",
     "None (top).",
     "`main` is 135 lines, so it cannot stay in the ≤50-line facade. Peer of web_ui. Merging into the facade would make the facade a definition site and exceed gate 15b."],
    ["`studio`", "exempt", "May import any project module.",
     "backfill_events and the entry point import it.",
     "Facade: re-exports the 1.7 surface, `__all__`, and the verbatim guard. No guarded names."],
    ["`backfill_events`", "exempt", "Imports the facade.",
     "None.",
     "Script; not scanned by gate 3."],
]

parts = []
parts.append(f"""# REFACTOR_MAP.md — Novel Studio dependency map

Phase 1 of `docs/superpowers/plans/Novel Studio Modularization Plan v5.md`.
Read-only: no runtime code changed in this phase.

- Source: `products/novel_master/studio.py` at `58880d5` (Phase 0.9).
- Generated by: `refactor_snapshots/build_refactor_map.py` (AST; no hand lists).
- Machine-readable companions: `refactor_snapshots/guarded_names.json`, `shim_surface.json`, `transition_table.json`, `module_all.json`.
- Counts: **115** top-level definitions (**105** functions, **10** globals), **125** cross-module call edges, **14** global-read edges.
- Verification: **0** upward or sideways edges in the derived graph.
- Gate 18: `python refactor_snapshots/gate18_map_completeness.py` → 115/115 names, 0 missing.

Every name has exactly one destination. `studio.py` is the exempt facade; `backfill_events.py` is the exempt script. The layer table in 1.3 is the one gate 3 reads.

## 1.1 Definitions and destinations

Every top-level function and assignment in `studio.py`, with its line range and exactly one destination. `Note` records the placement decision or the forcing edge; blank means the destination is the obvious module. The JSON block below is the machine-readable list gate 18 matches against the AST.

""")
parts.append(table(["Name", "Kind", "Lines", "Destination", "Note"], def_rows()))
parts.append("\n\nMachine-readable definitions:\n\n")
parts.append(block({"definitions": DATA["definitions"]}))

parts.append(f"""

## 1.2 Call graph

Only edges that cross a module boundary are listed. Same-module edges are omitted because they cannot violate the layer rule. `Edge` is `down` when the callee is at a lower layer; this table contains no `up` or `side` rows. The full edge set is in `refactor_snapshots/refactor_map_data.json`.

### 1.2.1 Call edges ({len(DATA['cross_edges'])})

""")
parts.append(table(["Caller", "From", "Callee", "To", "Edge"], call_rows()))
parts.append(f"""

### 1.2.2 Global reads ({len(DATA['global_edges'])})

""")
parts.append(table(["Reader", "From", "Global", "To", "Edge"], global_rows()))
parts.append("""

### 1.2.3 Module-level reads

| Reader | From | Value | To |
| --- | --- | --- | --- |
| `core.CONFIG` | core | `BASE` | core (same module) |
| `llm.BASE_URL` | llm | `CONFIG` | core |
| `llm.API_KEY` | llm | `os.environ` | stdlib (outside the table) |

### 1.2.4 `EVENT_LOG_LOCK` consumers

| Function | Module | Reads |
| --- | --- | --- |
| `next_event_id` | events | `core.EVENT_LOG_LOCK` |
| `append_event` | events | `core.EVENT_LOG_LOCK` |
| `append_chat` | chat | `core.EVENT_LOG_LOCK` |

Exactly three consumers. `core.EVENT_LOG_LOCK` will have one definition (gate 10); gate 17 confirms every consumer references `core.EVENT_LOG_LOCK`.
""")

parts.append(f"""

## 1.3 Layer table (derived from the real edges)

This is the single fenced JSON block gate 3 reads. `layers` maps every non-exempt project module to its layer; `exempt` lists the two entries the gate skips. `cli` and `state` are listed. Same-layer imports are forbidden, so no two modules at one layer have an edge between them.

{block({'layers': DATA['layers'], 'exempt': DATA['exempt']})}
""")

parts.append("""

## 1.4 Cycles and the placements that break them

The derived graph has **zero cycles**: the checker reports 0 upward or sideways edges over 125 call edges and 14 global-read edges. The table lists every candidate placement that would have created a cycle or an upward edge, and the placement that removes it.

| # | Candidate placement | Edge that would break | Resolution |
| --- | --- | --- | --- |
| 1 | `delete_scene` in `scenes.py` (L1) | `delete_scene` → `_structure_path`/`_save_structure` (structure L2) = up | Move `delete_scene` to `structure.py` (L2); `delete_part`/`delete_chapter` call it same-module. |
| 2 | `git_commit_scene` in `projects.py` (L4) | `add_scene` (generation L3) → `git_commit_scene` = up | Move to `scenes.py` (L1); `add_scene` and `import_pipeline` call down. |
| 3 | `log_failure` in `llm.py` (L1) | `genre_style_rules` (core L0) → `log_failure` = up | Keep in `core.py`. |
| 4 | `DIMENSION_KEYS` in `analysis.py` (L3) | `parse_json_robust` (core L0) reads `DIMENSION_KEYS` = up | Keep both in `core.py`. |
| 5 | `project_config`/`project_language`/`project_genre`/`project_subgenre`/`genre_style_rules` in `projects.py` (L4) | `analyze_scene` (analysis L3) and `showrunner_prompt` (generation L3) read/call them = up | Keep in `core.py`. |
| 6 | `kb_path`/`project_base` in `projects.py` (L4) | `project_config`/`genre_style_rules` (core L0) and every lower layer call them = up | Keep in `core.py`. |
| 7 | `apply_audit_extras` in `events.py` (L2) | No current call, but events would own canon state; `canon_context` (canon L2) reads the same files, so a future call would be a side edge | Keep in `canon.py`; `events.py` stays event-log-only. |
| 8 | `retrieve_relevant_scenes` in `generation.py` (L3) | No cycle; `import_pipeline` (L5) and `main` (L6) call it, but it depends only on `kb_path` | Put in `scenes.py` (L1) with the other scene-file reads; generation calls down. |
| 9 | `aggregated_feedback_constraints` in `generation.py` (L3) | No cycle; only `web_ui` calls it and it calls `recent_feedback` (scenes L1) | Put in `scenes.py` next to `recent_feedback`; no upper module is needed for one caller. |
""")

parts.append(f"""

## 1.5 Guarded set

A name is guarded if it is a Phase 0.6 patch target or any module-level non-callable value. The machine-readable copy is `refactor_snapshots/guarded_names.json`; it also lists `builtins.input` as an external patch target that never moves. `llm_call` and `canon_context` are callable but guarded because tests patch them.

""")
parts.append(table(["Name", "Kind", "Owner", "Guarded because", "Internal readers", "External readers", "Patch sites", "Moves at"], guarded_rows()))
parts.append("""

`builtins.input` is not defined in a project module; it stays patched on `builtins` in every phase and is therefore in `external_patch_targets`, not in `guarded`.

## 1.6 `__file__`, working directory, and `BASE`

- `BASE` is the only `__file__` use: `studio.py:26`, `BASE = Path(__file__).parent`. It resolves to `products/novel_master` and moves to `core.BASE`; no other module computes a path from `__file__`.
- No `os.getcwd`, `Path.cwd`, or `os.chdir` exists in `studio.py`.
- The four `open()` sites are absolute or `BASE`-rooted: `atomic_write` writes a `mkstemp` file in the target's parent; `log_usage` opens `kb_path("usage_log")`; `append_event` opens a `kb_path` path; `append_chat` opens `chat_path()` (which calls `kb_path`). None depends on the process working directory.
- `BASE` readers: `_projects_dir`, `_active_project_file`, `project_base`, `genre_style_rules`, and the module-level `CONFIG` assignment. All move to `core.py`.
- `project_base()` is the only branch on `BASE/projects`: it returns the active project directory when `BASE/projects` exists, otherwise `BASE`. Tests patch `core.BASE` after Phase 2.
- `kb_path()` calls `project_base()`; every data path is rooted there. `_SCENE_FILE_RE` is a regex, not a path.
- `project_summaries()` uses `datetime`/`timezone` and iterates `_projects_dir()`; it does not read the cwd.

## 1.7 Post-transition shim surface

Definition: the unguarded names that `web_ui.py`, `import_pipeline.py`, `backfill_events.py`, and the test files still access as `studio.<name>` after Rule A has re-pointed every guarded name. No importer uses `from studio import ...`; every importer uses `import studio` plus attribute access, so the pre-refactor "imported-name list" is the attribute-access set.

- Pre-refactor accessed names: **86** (plus `__file__`, recorded separately).
- Post-transition surface: **82** names.
- Removed by Rule A because they are accessed today: `CONFIG`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, `llm_call`.
- `BASE` and `canon_context` are guarded but appear only as patch string targets, not as `studio.<attr>` reads.
- `__file__` is a module attribute, not a re-export; it stays available on the facade.
- `main` and `add_scene` are in the surface because the Phase 0.5 tests call them; the facade re-exports them from `cli` and `generation`.

The machine-readable copy is `refactor_snapshots/shim_surface.json`. `studio.__all__` equals this list (1.9).

""")
parts.append(block({"post_transition_surface": DATA["shim_surface"]}))
parts.append("""

### Pre-refactor importers

| Module | `from studio import` names | `studio.<attr>` count |
| --- | --- | --- |
""")
for mod, v in DATA["external"].items():
    parts.append(f"| `{mod}` | {'—' if not v['imported'] else ', '.join(f'`{k}`' for k in v['imported'])} | {len(v['attrs'])} |\n")

parts.append(f"""

## 1.8 Transition table

Generated from `patch_inventory.json` and the test AST. Every `monkeypatch.setattr`/`mock.patch` target in every test file, with the test or helper that owns it, the consumers under test, and the target after each phase. `builtins.input` is external and never moves. The machine-readable copy is `refactor_snapshots/transition_table.json`.

{transition_sections()}

### Exemptions

| Test | Target | Reason |
| --- | --- | --- |
| `test_analysis_context.py:47` | `studio.canon_context` → `canon.canon_context` | Guard-style: the test asserts `analyze_novel` never calls `canon_context`; break-the-mock is a no-op by design. The patch must point at `canon.canon_context` so it still fires if the guard is ever crossed. |

No other exemptions are claimed at Phase 1. Break-the-mock runs in Phases 2–4; any test that still passes with a broken mock is added here before that step's commit, with the invalid value used.

## 1.9 `__all__` by module

Derived from the destination map. Each list includes every name defined in the module, underscore-prefixed included, so gate 16 cannot fail on an imported underscore name. `studio.__all__` is exactly the 1.7 surface. `import_pipeline`, `web_ui`, and `backfill_events` do not declare `__all__` and are not listed; gate 16 does not fail importers without one.

""")
parts.append(table(["Module", "Layer", "Names"], module_all_rows()))
parts.append("\n\nMachine-readable `__all__` lists:\n\n")
parts.append(block({"module_all": DATA["module_all"]}))

parts.append(f"""

## 1.10 Why each module exists

The test from section 3.1: a module must have a dependency that forces it above some layer or a consumer that forces it below one; moving it down one layer or merging it into a neighbor must create an upward import or a cycle. The table gives the forcing edges for each module and the merge decision.

""")
parts.append(table(["Module", "Layer", "Must be above", "Must be below", "Merge decision"], MODULE_REASONS))

parts.append("""

## Phase 1 exit gate

| Item | State |
| --- | --- |
| Every definition has exactly one destination | pass (115/115; gate 18) |
| Gate 18 passes | pass |
| Zero unresolved cycles | pass (0 upward/sideways edges) |
| Guarded set written | pass (12 names + `builtins.input`) |
| Shim surface written | pass (82 names) |
| Transition table written | pass (58 entries) |
| Every `__all__` listed | pass (16 modules) |

Phase 1 ends the agent's run. Phase 2 starts only on the human's explicit instruction.
""")

(ROOT / "REFACTOR_MAP.md").write_text("".join(parts), encoding="utf-8")
print("wrote REFACTOR_MAP.md", (ROOT / "REFACTOR_MAP.md").stat().st_size, "bytes")
