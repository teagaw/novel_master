# ARCHITECTURE.md — Novel Studio backend

The backend is a set of layered modules. `studio.py` is only a compatibility
facade: it re-exports unguarded names and keeps the terminal entry point.
See `layers.json` for the authoritative layer table and `REFACTOR_MAP.md` for
the derivation.

## Layer diagram

```
L6  web_ui.py          HTTP server (GEN_LOCK lives here)
    cli.py             terminal main (own __main__ guard)
L5  import_pipeline.py import/analysis pipeline
L4  chat.py            chat history, prompts, actions
    projects.py        project discovery/create/delete, git branches
L3  analysis.py        prompts, metrics, normalization, checks
    generation.py      scene generation, reconciliation, add_scene
    hints.py           hint ledger
L2  canon.py           canon context and audit-extra writes
    structure.py       parts/chapters/scenes index
    events.py          append-only event log
L1  llm.py             transport, keys, usage log
    scenes.py          scene/feedback file IO, snapshots
    skills.py          skill file loading
    state.py           state IO and rebuild
L0  core.py            BASE, CONFIG, EVENT_LOG_LOCK, paths, pure helpers
```

Imports point downward only. Same-layer imports are forbidden. `studio.py`
and `backfill_events.py` are exempt from this rule.

## Guarded names: `import module`, never `from module import name`

A guarded name is either a test patch target or any module-level non-callable
value. The authoritative list is `refactor_snapshots/guarded_names.json`.
Readers must use module-attribute access so a patched attribute on the owning
module is seen by every consumer:

```python
import core
import llm

base = core.BASE          # not: from core import BASE
result = llm.llm_call(...)  # not: from llm import llm_call
```

`from M import <guarded name>` is forbidden. Unguarded plain functions may be
imported directly, and most importers still reach them through the facade.
When a guarded name moves, every reader and every test patch moves in the same
commit.

Phase 6 guarded values (added at 6.1.1):

- `core.EXTENSIONS` — owner `core`; readers `build_dimension_order`, `load_extensions`; no patch sites; phase 6.1.1.
- `core.EXTENSION_LIMITS` — owner `core`; reader `validate_extensions`; no patch sites; phase 6.1.1.
- `core.DIMENSION_ORDER` — owner `core`; readers `analysis.py`, `test_extensibility.py`; no patch sites; phase 6.1.1.

## Frozen-at-import values

`llm.API_KEY` and `llm.BASE_URL` are evaluated once when `llm.py` is imported,
after both `load_dotenv` calls. They do not track later environment or config
changes. Tests patch `llm.llm_call`, not these values. Do not move the config
read into call time.

## Shared state

| State | Owner | Notes |
| --- | --- | --- |
| `BASE` | `core.BASE` | Root path; `project_base()` returns the active project dir when `BASE/projects` exists. |
| `CONFIG` | `core.CONFIG` | Loaded once from `config.json`; `llm.py` reads `core.CONFIG`, never loads it again. |
| `EVENT_LOG_LOCK` | `core.EVENT_LOG_LOCK` | Single lock for the append-only event log; consumers in `events` and `chat`. |
| `GEN_LOCK` | `web_ui.GEN_LOCK` | Server-only generation lock; never moved. |
| Skill files | active project's `skills/` | `skills.skills_dir()`; adding a markdown file registers a skill. |

## Facade definition

`studio.py` contains only grouped re-exports of the 82-name post-transition
surface, an `__all__` equal to that surface, and the verbatim entry-point guard
that calls `main` from `cli`. It re-exports no guarded name and has no other
definitions. `python studio.py` remains the documented entry point.

## Known debt

The event-log JSONL parse is duplicated in `canon.canon_context`,
`state.rebuild_state_from_events`, and `events.find_fact_support`.
`web_ui.generate_one_stream` remains in `web_ui.py`. Both are deliberate
non-changes under the move-only rule and are candidates for the separate
Phase 6 review loop.
