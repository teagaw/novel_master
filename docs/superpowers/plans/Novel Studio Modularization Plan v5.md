# Novel Studio Modularization Plan v5

Target: `products/novel_master/` Status: v5, consolidated. v4 with the v4 EGM review's decisions merged into the text. There is no errata section and nothing in this document overrides anything else. It supersedes v1 to v4. Scope: backend only, Phases 0 to 4, with an optional Phase 5. **This is the last document revision before execution; the next review target is `REFACTOR_MAP.md`, not this plan.**

## 0. How to read this plan

Function names, line numbers, and sizes were reported by EGM reviewers who read the code. **I have not read the code.** One earlier reviewer claim (about `EVENT_LOG_LOCK` consumers) turned out to be wrong, so treat every reported specific as unverified until the agent confirms it. Items marked **\[VERIFY\]** must be confirmed, and Phase 1 produces the authoritative map. Where the code disagrees with this plan, the agent stops and reports (rule 4 in section 5).

## 1. Goals, non-goals, scope

### Goals

1. Replace the god module `studio.py` with cohesive modules on a layered dependency structure.
2. Keep behavior identical, including documented entry points. This is a pure refactor.
3. Make every step verifiable and reversible without risking project data.

### Non-goals

- No new features. No renames or cleanups of production code. Test-side changes explicitly allowed: the rename in 0.3, the new characterization tests in 0.5, and the architecture tests in 4.x.
- No behavior changes of any kind. If a fix looks necessary, it goes in `REFACTOR_NOTES.md`.
- No plugin or registry system, no new third-party dependencies, no prompt text changes.
- No changes to `projects/`, skill markdown, `config.json`, `genres.json`, or `characters.json`.

### Scope decisions

| Item | Decision |
| --- | --- |
| Phases 0 to 4 (backend extraction) | In scope |
| Phase 5 (remove shim, split `web_ui.py` routes) | Optional, only after Phase 4 has been stable in daily use |
| Frontend (`index.html`) split | Out of scope. No frontend tests exist |
| Splitting test files | Out of scope |
| `generate_one_stream` (about 116 lines in `web_ui.py`) | Left in place; recorded as debt. It may move to `generation.py` after Phase 4 |
| Line-count targets | None. Success is "studio.py is no longer a god module; generate\_one\_stream is the recorded exception" |

## 2. Current state

Reported sizes (Phase 0 re-measures all of them): `studio.py` 2455 lines, `web_ui.py` about 866, `import_pipeline.py` about 171, `index.html` about 2357. `main` is 135 lines.

Reported by the reviewers:

- No `__all__` anywhere in `products/novel_master/`.
- Tests patch `studio.BASE`, `studio.llm_call`, and `studio.canon_context` with `monkeypatch.setattr`. `test_fail_safes.py` patches `studio.BASE` and exercises `genre_style_rules`.
- `pytest.ini` has `addopts = -m "not slow"`. The one deselected test is `test_generate_one_stream`, which needs an API key and network and writes into `projects/default/scenes/`.
- `test_clear_chat_removes_file` is defined twice in `test_chat.py`; only the second runs.
- The per-file counts in the original inventory do not add up to what pytest collects. Record real counts with `pytest --collect-only`; do not reconcile.
- Module-level state: `BASE = Path(__file__).parent`, `CONFIG`, `API_KEY`, `BASE_URL`, `EVENT_LOG_LOCK`; `web_ui.py` has its own `GEN_LOCK`.
- `EVENT_LOG_LOCK` is taken by `next_event_id`, `append_event`, and `append_chat`. `rebuild_state_from_events` does **not** take it, and neither do the readers `find_fact_support` and `_nullified_ids`. Record the unlocked readers in `REFACTOR_NOTES.md`; do not change them.
- `llm_call()` uses `httpx` and calls `log_usage`; `load_dotenv` is called **twice** (`BASE/.env` and the repo-root `.env`); `api_keys()` and `log_usage()` read `CONFIG`; `BASE_URL` and `API_KEY` are evaluated once at import.
- `parse_json_robust` references `DIMENSION_KEYS`, defined in the analysis section.
- `web_ui.py` routes with a first-match-wins `if-then-return` chain.
- `studio.py` ends with an `if __name__ == "__main__": main()` block, and `README.md` documents `python studio.py` as the terminal entry point.
- Importers of `studio`: `web_ui.py`, `import_pipeline.py`, `backfill_events.py` (reportedly a one-time script with no callers; it builds a `Path` from `studio.kb_path` at import and only does read-only lookups at import (kb\_path stats projects/ and reads the active-project file)).
- `projects/` is reportedly **tracked in git** (about 125 files), the working tree reportedly has uncommitted edits in `studio.py` and `import_pipeline.py`, and a running server on port 8765 can write to tracked project files.

Also reported: 43 patches of `studio.BASE` and 6 of `studio.llm_call` across the test files; the entry-point block at the end of `studio.py` is a `try/except KeyboardInterrupt` that prints "Interrupted. State saved up to last accepted scene." and exits 0; `import_pipeline.py` reads `studio.DIMENSION_KEYS` and `studio.IMPROVE_OPTIONS`, and a broad `except` there turns an `AttributeError` into the degraded result "Deep analysis unavailable"; `main`, `add_scene`, `import_pipeline.improve_scene`, and `generate_one_stream` have no fast test that executes them; `README.md` documents `python studio.py`.

## 3. Target architecture

### 3.1 Layering rules

Imports point **downward only**. Same-layer imports are forbidden. If two modules at one layer need to share something, move it down. If that is impossible, **stop and report**.

The table is a **starting hypothesis built from reported edges**. Phase 1 replaces it with a table derived from the real call graph, stored as one fenced JSON block inside `REFACTOR_MAP.md`.

```
L0  core.py        BASE, CONFIG, EVENT_LOG_LOCK, DIMENSION_KEYS, path helpers, log_failure,
                   project_config / project_language / project_genre / project_subgenre,
                   genre_style_rules, parse_json_robust (stdlib only)
L1  llm.py         llm_call(), API_KEY, BASE_URL, log_usage, api_keys, httpx, load_dotenv (imports core)
L1  scenes.py      scene file IO only; recent_feedback
L1  skills.py      skills loading, save_skill
L1  state.py       load_state, apply_state_updates
L2  canon.py       canon_context() and helpers (uses state)
L2  structure.py   parts/chapters/scenes index; delete_scene, delete_part, delete_chapter
L2  events.py      event-log functions only (placement of apply_audit_extras: Phase 1)
L3  analysis.py    metrics, analysis prompt, normalize, checks
L3  generation.py  showrunner/auditor/reconciler prompts, add_scene, reconciliation
L3  hints.py       hint ledger
L4  chat.py        chat functions (uses skills for chat_context)
L4  projects.py    create_project, create_style_from_samples (uses skills)
L5  import_pipeline.py
L6  web_ui.py      HTTP server
L6  cli.py         main, with its own __main__ guard (peer of web_ui; neither imports the other)  [VERIFY]
exempt  studio.py          compatibility facade (see 3.5); may import any project module
exempt  backfill_events.py script that imports the facade; not scanned by gate 3
```

A module exists only if it has a dependency that forces it above some layer, or a consumer that forces it below one, and `REFACTOR_MAP.md` states which for each. Measurable test: moving the module one layer down, or merging it into a neighbor at its layer, must create an upward import or a cycle, and the map records that specific import or cycle. There is no minimum line count. Phase 1 also decides, from the call graph and not from this table: where `apply_audit_extras` lives (it mutates plot threads, timeline, knowledge, and the NPC registry, none of which is the event log, so `events.py` must stay event-log-only), where branch helpers (`list_branches`, `current_branch`, `create_branch`, `switch_branch`) live (they are git operations; `projects.py` or a small `vcs.py`, not `generation.py` unless a generation edge exists), and what to do about the event-log parser duplicated between `canon_context` and `events.py` (a shared `read_events()` at a lower layer, or recorded debt).

### 3.2 Placement decisions (verify that the functions exist and behave as described)

| Item | Home | Reason |
| --- | --- | --- |
| `BASE`, `CONFIG`, `EVENT_LOG_LOCK` | `core.py` | Shared state; tests patch `BASE`; the lock stays a single object |
| `kb_path()`, `project_base()`, `_projects_dir()`, `_active_project_file()` | `core.py` | Rooted in `BASE` |
| `project_config`, `project_language`, `project_genre`, `project_subgenre`, `genre_style_rules` | `core.py` **\[VERIFY they depend only on `BASE`, `kb_path`, and project files\]** | Read by analysis, generation, and chat; placing them higher would force upward imports. If they import anything above core, Phase 1 places them at the lowest layer that works |
| `parse_json_robust`, `DIMENSION_KEYS` | `core.py` | The constant is pure. Dropping the scoring bonus is **rejected** (behavior change) |
| `API_KEY`, `BASE_URL`, `llm_call()`, `api_keys()`, `log_usage`, `httpx`, both `load_dotenv` calls | `llm.py` | Keeps `core.py` stdlib-only. `llm.py` reads `core.CONFIG` through the module and never loads `config.json` itself. **Both** `load_dotenv` calls are preserved in order |
| `BASE_URL`, `API_KEY` behavior | unchanged | Evaluated once at import, as today. Guarded names accessed as `llm.BASE_URL` and `llm.API_KEY`. Do **not** change `llm_call` to read config at call time. Document the frozen-at-import behavior in `ARCHITECTURE.md` |
| `load_state`, `apply_state_updates` | `state.py` | Used by canon, events, analysis, chat |
| `delete_scene` | `structure.py` | It mutates the structure index, which removes the scenes/structure cycle |
| `add_scene` | `generation.py` | It calls the showrunner prompt, `llm_call`, and `retrieve_relevant_scenes` |
| `recent_feedback` | `scenes.py` (reported as file-IO only **\[VERIFY\]**) | Below `aggregated_feedback_constraints` |
| `aggregated_feedback_constraints` | At or above `scenes.py`, below every importer; Phase 1 chooses scenes.py itself (its only reported caller is web\_ui.py), or `generation.py` or `analysis.py` |  |
| `main` | `cli.py` (135 lines). If Phase 1 finds 50 lines or fewer, it may stay in the shim | `cli.py` is in the import-direction gate and smoke test |
| `GEN_LOCK` | stays in `web_ui.py` | Only the server uses it |
| `EVENT_LOG_LOCK` consumers | `core.EVENT_LOG_LOCK` everywhere | Phase 1.2 lists every consumer by AST |

Also in `core.py`: `log_failure` (called by `genre_style_rules` and `llm_call`; reported as stdlib-only **\[VERIFY\]**), and the pure helpers `atomic_write` and `sha256_file` if Phase 1 confirms they depend on nothing above core. Every other definition not named in this table is assigned by Phase 1, and gate 18 proves that none is left out.

Edges the reviewers reported that shape the table:

- `chat_context()` calls `skills_prompt_block()`, so skills is below chat.
- `create_project()` calls `create_style_from_samples()`, which calls `save_skill()`, so skills is below projects.
- `delete_part()` and `delete_chapter()` call `delete_scene()`, which touches structure helpers; hence `delete_scene` lives in `structure.py`.

### 3.3 Import-time behavior and import order

`load_dotenv` (two calls) mutates `os.environ`, `CONFIG` reads `BASE/config.json`, and `API_KEY` reads the environment. Moving these changes when they run.

- The expected import order is **`core` first, then `llm`**. `llm.py` imports `core` itself, so any order must work.
- `core.py` must not read environment variables that `load_dotenv` sets **\[VERIFY\]**. If it does, report it.
- Each module must be importable first in a fresh interpreter (gate 4).
- Phase 2 records `api_keys()` output and the resolved `API_KEY` / `BASE_URL` before and after the move; they must be identical.

### 3.4 Path rule

All new modules live in the same directory as `studio.py`. No subdirectories for modules, because `BASE = Path(__file__).parent`. `REFACTOR_NOTES.md`, `REFACTOR_MAP.md`, and (from 4.x) `layers.json` also live at `products/novel_master/`.

### 3.5 The shim (compatibility facade)

`studio.py` becomes a facade. **Definition (measurable):** it contains only (a) explicit named re-exports, in grouped form (`from core import (a, b, c)`), of the **post-transition shim surface**: the unguarded names that `web_ui.py`, `import_pipeline.py`, `backfill_events.py`, and the tests still import from `studio` after Rule A has re-pointed every guarded name (Phase 1.7 lists it; the pre-refactor list of imported names is recorded for comparison only); (b) an explicit `__all__` equal to that surface; (c) an entry-point guard that reproduces the existing `if __name__ == "__main__":` block verbatim, including its `try/except KeyboardInterrupt` handler that prints the "Interrupted. State saved up to last accepted scene." message and exits 0, calling `main` imported from `cli` (at most 8 lines); and (d) `main` itself only if Phase 1 keeps it there. No other definitions. At most **150 lines**. **No `import *`.**

**The shim never re-exports guarded names** (section 4). After Rule A is applied, no consumer reads a guarded name through `studio`, so there is nothing to re-export, and a stale copy would be a trap. Unguarded names may be re-exported with plain `from X import name`.

The facade is exempt from the import-direction gate (it may import any project module), and `backfill_events.py` is an exempt script. cli.py and every other non-facade module import the real project modules, never the facade (otherwise python studio.py would load studio.py twice).

## 4. The rules that prevent false greens

The most dangerous failure here is tests passing while the code is broken.

### Rule A: module-attribute access for guarded names, everywhere

A name is **guarded** if it is (1) a target in the Phase 0.6 patch inventory, or (2) any module-level non-callable value (constants, sets, dicts, locks, config, and other import-time values; for example DIMENSION\_KEYS, IMPROVE\_OPTIONS, CHAT\_ACTIONS, ANALYSIS\_PLACEHOLDERS) (`BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `API_KEY`, `BASE_URL`, and anything Phase 1.5 lists). For a guarded name defined in module `M`:

1. **Every reader** references it as `import M` then `M.name`; `from M import name` is forbidden. "Every reader" includes `web_ui.py`, `import_pipeline.py`, tests, scripts, **and code that has not yet moved out of `studio.py`**. The unmoved function bodies are edited to use `llm.llm_call(...)`, `core.BASE`, `core.CONFIG` and so on (Rule 3 allows this edit). There are no transitional exceptions.
2. **No module, test, or script may reference a moved guarded name as `studio.<name>`.** After a guarded name moves, every consumer switches in the **same commit**, including `web_ui.py`, `import_pipeline.py`, tests, the Phase 0.7 snapshot script, and the Phase 0.5 test.

Why: `from M import name` and `studio.name` are copies bound at import. A later `monkeypatch.setattr(M, "name", fake)` replaces the attribute on `M` but not the copy a consumer holds, so the consumer runs the real function, other gates stay green, and the test misleads you.

Unguarded plain functions may use `from M import f`. `kb_path` and `project_base` are unguarded because they read `core.BASE` inside `core` at call time. **All other importers stay on the facade until Phase 5**; guarded names are the only exception.

### Rule B: patch targets move with their readers

When a guarded name moves, every test patch for it moves to the module its readers now access (for example `core.BASE`, `llm.llm_call`) **in the same commit as the readers**. Because Rule A also rewrites unmoved code inside `studio.py`, a test that calls an unmoved function patches the same module that function now reads.

`REFACTOR_MAP.md` must contain a **transition table generated by AST in Phase 0.6**, never hand-listed: for every `monkeypatch.setattr` or `mock.patch` target in every test file, the consumer under test, its current patch target, and its patch target after each extraction. Reported counts to check against: 43 patches of `BASE` (across `test_chat`, `test_studio`, `test_fail_safes`, `test_adversarial`, `test_adversarial_novels`) and 6 patches of `llm_call` (across `test_analysis_context`, `test_studio`, `test_adversarial`, `test_adversarial_novels`) **\[VERIFY\]**. A gate fails when an extracted target still appears as `studio.<name>` anywhere in the tests. A transitional `studio.BASE` or `studio.llm_call` alias is **forbidden**: it is the stale copy Rule A exists to prevent.

**Break-the-mock verification.** For each moved patch target, break the mock and confirm the dependent test **errors or fails**. For a callable, make the fake raise. For a data value, point it at an invalid value (for `BASE`, a nonexistent path; a `FileNotFoundError` counts). A test that still passes with a broken mock is not exercising the mock, unless it only asserts a zero or empty result that a bad value also produces (for example project\_summaries with zero projects). Record such a test as a named exemption in REFACTOR\_MAP.md, with the per-test invalid value you used instead.

**Guard-style exemption.** `test_analysis_context.py` patches `canon_context` as a guard (`analyze_novel` is supposed never to call it). For that one patch, breaking the mock will not fail the test; instead confirm the guard points at `canon.canon_context`, so it would still fire if `analyze_novel` ever called it. Any other exemption must be listed in `REFACTOR_MAP.md` with a reason.

## 5. Rules for the executing agent

Put these at the top of the task prompt.

1. **Follow Rules A and B.**
2. **One numbered step per commit.** After each step: run the active gates (section 7 matrix), commit if green, list the **files created and modified** in the commit message, then end the turn. Do not start the next step.
3. **Move, don't rewrite.** Moved bodies must be unchanged. Allowed edits inside moved or unmoved code: import lines and `module.` qualifiers required by Rule A. Verify with `git diff -M --stat` and by reading the diff to confirm each moved function is a pure move.
4. **Stop and report.** If a step needs a sideways or upward import, a new dependency, a change to a prompt, a behavior change to satisfy a rule, or if the code disagrees with this plan: append a note to `REFACTOR_NOTES.md` under a `## Blocked` heading (step number, function names, call chain, expected versus found), make no further changes, and **end your turn**. Do not continue and do not improvise a workaround.
5. **Prompts are frozen.** Prompt strings stay byte-identical (prompt snapshot).
6. **Never touch data or config:** `projects/`, skill markdown, `config.json`, `genres.json`, `characters.json`.
7. **No new dependencies.**
8. **If a gate fails, revert the step** using section 9. Do not fix forward through a red suite. A gate that is not yet active in the current phase is not run (section 7).
9. **Bugs found while moving code go in `REFACTOR_NOTES.md`.** Do not fix them.
10. **The slow test is never run against real project data and never used as a gate** (Phase 0.2). **The web server on port 8765 must be stopped** before Phase 0 and stay stopped until the refactor is finished.

## 6. Phases

### Phase 0: Verify, protect, baseline

**0.1 Setup and verification.** Create `REFACTOR_NOTES.md` at `products/novel_master/`. Verify six claims and record them in a table with columns: claim, command, result, pass/fail.

1. `wc -l studio.py` is about 2455.
2. `pytest.ini` contains `addopts = -m "not slow"`.
3. `test_clear_chat_removes_file` is defined twice in `test_chat.py`.
4. `grep -rn "__all__"` finds nothing in `products/novel_master/`.
5. `llm_call` uses `httpx`, and `load_dotenv` runs at import.
6. `delete_scene` calls `_structure_path` and `_save_structure`.

**Stop and report** if claim 5 or claim 6 fails, or if any 2 of the 6 fail. Also record, as discovery rather than claims: every importer of `studio` across the **whole repository**, whether `requirements.txt` exists, and whether `backfill_events.py` has any callers.

**0.2 Git, server, and data safety.**

- Stop the web server on port 8765 and confirm nothing is listening on it. It stays stopped until the refactor ends (rule 10).
- **Human prerequisite:** the pre-existing uncommitted edits in `studio.py` and `import_pipeline.py` are committed, or deliberately discarded, by the human in a separate commit **before the agent starts**, so the baseline is a committed state. The agent never absorbs them into a refactor commit.
- Code-scoped clean-tree check: `git status --porcelain -- products/novel_master ':!products/novel_master/projects'` must print nothing. If tracked files under `projects/` show as modified, record `git status -- projects/` verbatim in the notes; those files are frozen from here on (gates 9 and 12).
- Confirm the git root and whether `projects/` is tracked.
- Copy `projects/` to a backup **outside the repository**. Record a checksum with a fixed formula (a hash over the sorted file list and file contents) and write the formula into the notes, because gate 12 reuses it exactly.
- Create branch `refactor/modularize`; tag the starting commit `pre-refactor`.
- **Slow test rule:** `test_generate_one_stream` writes into `projects/default/scenes/` and needs an API key and network. It never runs against the real `projects/`. If it is run at all, run it against a temp copy, and only at the end of a phase.

**0.3 Fix the shadowed test.** Rename the two functions to `test_clear_chat_removes_file_scene_2` and `test_clear_chat_removes_file_scene_3`, after verifying which scene each exercises **\[VERIFY\]**. Both must pass. If the previously hidden test fails, record it as a real finding, do not fix production code, and stop and report.

**0.4 Interim discovery.** Run `python -m pytest --collect-only -q -p no:cov` and record per-file test counts. Do not reconcile against any precomputed sum. Note which tests need a key or network. Gate 1 compares against 0.9, not this.

**0.5 Characterization tests.** All fast, mocked, no network, writing only under `tmp_path`, written against `studio.*` (Rules A and B re-point them later). They record current behavior even if it looks odd.

- **a. `test_generate_one_stream_fast`.** The fake `llm_call` **branches on `json_mode`** (the auditor call passes `json_mode=True`; `config.json:3–4` gives both calls the same model string, so branching on the model argument cannot distinguish them): the showrunner call returns a long scene containing a `CHOICES:` block, and the auditor call returns **valid audit JSON containing at least one event with non-empty `state_updates`**, so the audit-success path (state and event updates) executes instead of the parse-failure branch. Pin `CONFIG` and `BASE` to `tmp_path`. Assert the number and order of calls to the fake, the chunks yielded, a terminal `("done", ...)` event, a non-empty `events` list in that payload, a state write under `tmp_path`, and that nothing under the real `projects/` is touched. `git_commit_scene` reportedly does nothing without a `.git` directory **\[VERIFY\]**.
- **b. Entry-point smoke tests:** one each for `main` (with a scripted `input()` sequence: direction, brief, `q`), `add_scene`, and `import_pipeline.improve_scene`. Each runs once end to end with a mocked `llm_call`, calls the fake, raises nothing, and writes only under `tmp_path` **\[VERIFY signatures\]**. They exist because a missed `module.` qualifier in these paths compiles, imports, and passes the rest of the suite.
- **c. `test_analyze_novel_flat_keys`.** The fake returns model output with flat keys (including at least one `DIMENSION_KEYS` member) and no `dimensions` key, so the branch at `import_pipeline.py:86` that reads `DIMENSION_KEYS` actually runs. Record the degraded `improvement_plan` as current behavior. Assert `result["llm_error"] == "Model returned no dimension ratings"` and `result.get("llm_enhanced") is True`: today the flat-key parse is accepted at `import_pipeline.py:86` and sets `data`; if `DIMENSION_KEYS` is missing after the move, the exception leaves `data` empty and breaks both assertions.

**0.6 Patch inventory (AST-generated).** Parse every test file and list every `monkeypatch.setattr` and `mock.patch` target (file, line, target) into `refactor_snapshots/patch_inventory.json`. Compare the counts with the reported 43 `BASE` and 6 `llm_call` patches, which predate the 0.5 tests; the post-0.5 totals are the new baseline and the expected delta is the patches added by 0.5. This is the source of the transition table and of the guarded-name list.

**0.7 Deterministic prompt snapshot.**

- Cover all five builders: `showrunner_prompt`, `auditor_prompt`, `analysis_prompt`, `reconciler_prompt`, `chat_prompt` **\[VERIFY names\]**.
- Pin `BASE` to a temp directory holding a copy of the real `genres.json`, and pass a real genre to `showrunner_prompt`. Build the `chat_prompt` context with `scene_hash=None`, or mock `sha256_file`.
- Run twice. **If the runs differ, stop and report.**
- Commit the baseline hashes (or record them in the notes) as an **immutable copy**. The script must never overwrite them, and gate 2 diffs against that copy. The script is updated in the same commit as each extraction and must pass gate 13.

**0.8 Entry points.** Record every documented entry point (reportedly `python studio.py`, per `README.md`) with a safe, repeatable smoke invocation and its stdout and exit code. Include Ctrl+C behavior (a subprocess interrupted with SIGINT should print the "Interrupted" message and exit 0). The Phase 4 gate replays these.

**0.9 Final baseline.** After 0.3 and 0.5, run the default suite and record a final per-file count table. **Every later gate compares against this.**

**Exit gate:** six claims checked and thresholds passed; server stopped; human prerequisite done; clean code tree; backup with checksum formula; renamed test and new characterization tests passing; patch inventory written; prompt snapshot stable across two runs with immutable baseline; entry points recorded; final baseline table written.

### Phase 1: Dependency map (read-only)

No code changes. Produce `REFACTOR_MAP.md` (at `products/novel_master/`) with:

1.1 Every top-level function, class, constant, and global in `studio.py` with line range and **exactly one** destination module, including the helpers reviewers found unassigned: `add_scene`, `parse_json_robust`, `DIMENSION_KEYS`, `load_state`, `apply_state_updates`, `apply_audit_extras`, `project_base`, `log_usage`, `log_failure`, `atomic_write`, `sha256_file`, `next_scene_number`, `save_snapshot`, `split_scene_and_choices`, `IMPROVE_OPTIONS`, `CHAT_ACTIONS`, `ANALYSIS_PLACEHOLDERS`, `retrieve_relevant_scenes`, `reconcile_scene`, `apply_proposals`, `apply_reconciliation`, `aggregated_feedback_constraints`, `recent_feedback`, `voice_check`, `npc_check`, `knowledge_check`, `deterministic_scene_checks`, `find_fact_support`, `_nullified_ids`, `flag_downstream`, `scan_for_edits`, the branch helpers, and `main`. Record destinations in a machine-readable list as well as prose so gate 18 can match each AST name to a destination; gate 18 verifies completeness for everything, listed or not. 1.2 A call graph, with every cross-boundary edge marked, including every `EVENT_LOG_LOCK` consumer. 1.3 The **layer table derived from the real edges**, as **one fenced JSON block** that gate 3 reads, including `cli.py` and the two exempt entries. 1.4 Every cycle found and how it is broken (move the shared piece down; never sideways; no callbacks unless a move is impossible, with the reason). 1.5 The **guarded set**, written to `guarded_names.json`: every patch-inventory target plus **every module-level non-callable name in `studio.py`** by AST, naming at minimum `BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `API_KEY`, `BASE_URL`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, `CHAT_ACTIONS`, and `ANALYSIS_PLACEHOLDERS`, with the functions that read each. 1.6 Everything that depends on `__file__`, the working directory, or `BASE`. 1.7 The **post-transition shim surface**: the unguarded names that importers still need from `studio` after Rule A has re-pointed every guarded name. Write this surface to a machine-readable file that gates 8, 15b, and 16 read; record the pre-refactor imported-name list beside it for comparison. Include underscore-prefixed names such as `_structure_path`, `_save_structure`, `_nullified_ids` where they are unguarded and imported. 1.8 The **transition table** from 0.6 (test, consumer under test, patch target now and after each extraction), with any exemptions and reasons. 1.9 Each module's `__all__`, derived from the map; `studio.py`'s list equals the item 1.7 surface used by step 2.3. 1.10 For each module, one line giving the measurable reason it exists (section 3.1).

**Phase 1 ends the agent's run.** The map goes to the EGM review set and to the human, and Phase 2 starts only on the human's explicit instruction. The agent may not skip this checkpoint.

**Exit gate:** every definition has exactly one destination; gate 18 passes; zero unresolved cycles; the guarded set, shim surface, transition table, and every `__all__` are listed.

### Phase 2: Extract `core.py` and `llm.py`

2.1 Create `core.py` per section 3.2, with an explicit `__all__`. 2.2 Create `llm.py`, importing `core` and reading `core.CONFIG` through the module (no second load of `config.json`), preserving **both** `load_dotenv` calls in order, with an explicit `__all__`. 2.3 In `studio.py`, remove the moved code, add grouped, explicit re-exports of **unguarded** names only, and set `__all__` to the Phase 1.7 surface. Every later extraction updates `studio.__all__` in the same commit. 2.4 Apply Rules A and B **to every reader in the same commit**, driven by the transition table: unmoved code still in `studio.py` (for example `reconcile_scene`, `add_scene`, `main`, `genre_style_rules` if not moved), `import_pipeline.py` (including its `studio.CONFIG`, `studio.llm_call`, `studio.DIMENSION_KEYS`, and `studio.IMPROVE_OPTIONS` reads), `web_ui.py`, every test file in the inventory (not only `test_studio.py`; the adversarial files and `test_fail_safes.py` too), the snapshot script, and the 0.5 tests. 2.5 Run the active gates, including break-the-mock for each moved patch target.

Extra checks: `BASE` resolves to the same absolute path as before; `EVENT_LOG_LOCK` has exactly one definition; `api_keys()` output and the resolved `API_KEY` and `BASE_URL` are identical before and after (record both); each of `core`, `llm`, `studio`, and `backfill_events` imports first in a fresh interpreter (run from `products/novel_master`) with the same configuration values.

### Phase 3: Extract the lower layers

For each module in the derived L1 and L2 set (likely `scenes.py`, `skills.py`, `state.py`, then `canon.py`, `structure.py`, `events.py`; order per the real map): one numbered step per module (3.1, 3.2, …), one commit per step, with `__all__`, explicit re-exports of unguarded names, Rules A and B applied to all readers, the snapshot script updated, and the active gates.

### Phase 4: Extract the upper layers, then document

For the remaining modules (likely `analysis.py`, `generation.py`, `hints.py`, `chat.py`, `projects.py`, `cli.py`; chat last if it is the most entangled): same procedure, numbered 4.1, 4.2, … with one step per commit. `cli.py` gets its own `__main__` guard, and `cli.py` imports project modules, never the facade.

Then, as the final numbered steps:

- **4.w Replay the 0.8 entry points** against the refactored tree and compare stdout, exit codes, and Ctrl+C behavior.
- **4.x Architecture tests.** Extract the layer table from the `REFACTOR_MAP.md` JSON block **once** into `layers.json` at `products/novel_master/`. From then on `layers.json` is the single authority (the block in the map is historical). Add `test_architecture.py` containing the import-direction check (gate 3) and the core stdlib-only check (gate 14), both reading `layers.json`. **In the same commit, update the Phase 0.9 baseline table and section 10** to add this file's tests; gate 1 then compares against the updated baseline.
- **4.y Create `ARCHITECTURE.md`:** the layer diagram, the `import module` convention for guarded names, the frozen-at-import behavior of `BASE_URL` and `API_KEY`, where shared state lives, and the facade definition. Update the **living** documents only: `README.md`, `novel_studio_master_plan.md`, and any other current doc found by grepping for `studio.py` or a moved function name, **excluding** `docs/superpowers/reviews/`, earlier plan versions, and `*report*.md`. Check: a grep for old structure descriptions in living docs returns nothing outside an explicit changelog section. **Completion gate for Phase 4.**
- **4.z Verify the facade** with gate 15 in full.

**Hard decision point after Phase 4:** stop. Use the codebase for a while. Phase 5 is a separate decision.

### Phase 5 (optional): Remove the shim and split `web_ui.py`

5.1 **Build the API snapshot first, with the route inventory.** List every route in `web_ui.py` (method, path, order). Start the server against a temp copy of fixture data, mock `llm_call` globally, record full status codes and bodies for every GET and, for each POST, a valid and an invalid input. Run twice and confirm determinism. 5.2 Rewrite the remaining importers (`web_ui.py`, `import_pipeline.py`, `backfill_events.py`, tests) to import the new modules directly. Gate 19 (no `studio.<any moved name>` anywhere) becomes active. Confirm nothing outside the repo imports `studio`. Delete the facade, or keep only the entry-point guard if `python studio.py` must keep working. 5.3 Optionally split routes per feature using a plain list of `(method, path, handler)` tuples, preserving the existing first-match-wins order exactly. `GEN_LOCK` stays in `web_ui.py`. 5.4 Gate: API snapshot diff empty.

## 7. Gates

### 7.1 Phase matrix

An **inactive** gate is not run. An **active** gate that cannot run is a **failure**, never a skip.

| Gates | Active from |
| --- | --- |
| 9 (data/config exclusion), 11 (dependencies) | Phase 0 |
| 12 (backup integrity) | 0.2, after any step that executes the test suite |
| 4 (import smoke), existing modules only (`studio`, `web_ui`, `import_pipeline`, `backfill_events`; a facade deleted at 5.2 drops out of the list), run from `products/novel_master` | Phase 0; each new module joins when created; `cli` joins when it is extracted |
| 2 (prompt snapshot) | 0.7 |
| 1 (tests) | 0.9 (earlier runs are informational) |
| 18 (map completeness) | Phase 1 only |
| 3, 5, 6, 7, 10, 13, 14, 16, 17 | Phase 2 onward |
| 8, 15a (no `import *` only) | Phase 2 through Phase 4; deactivated at Phase 5.2 |
| 15b (full facade definition) | 4.z through Phase 4; deactivated at Phase 5.2 |
| 19 (no `studio.<any moved name>`) | Phase 5.2 |
| 20 (entry-point replay) | 4.w and Phase 5.2 |

At Phase 5.2, gates 8 and 15 are replaced by gate 19 and gate 20.

### 7.2 Gate definitions

1. **Tests:** `python -m pytest -q -p no:cov` equals the Phase 0.9 baseline in per-file counts (updated only by 4.x), with no failures. The slow test is excluded.
2. **Prompt snapshot** diff against the immutable baseline is empty, and the script passes gate 13.
3. **Import direction (AST):** read the layer table from the single JSON block in `REFACTOR_MAP.md` (from 4.x, `layers.json`) and fail on any upward or sideways import between listed project modules. The facade and `backfill_events.py` are exempt entries; `state.py` and `cli.py` must be listed.
4. **Import smoke:** each listed module imported first in a fresh interpreter (`cd products/novel_master && python -c "import X"`).
5. **Rule A import check (AST):** for each guarded name defined in module `M` (from `guarded_names.json`), no project module imports it with `from M import ...`, including aliases and parenthesized imports.
6. **Move purity:** `git diff -M --stat` for the step. As a working threshold (my own guess, not measured), net added lines in project `.py` files should not exceed about 15% of the lines moved; a larger delta needs an explanation in the commit message.
7. **Break-the-mock** (Rule B) for every patch target moved in this step, with the named guard exemption and any named per-test exemptions from `REFACTOR_MAP.md`. Record results in the commit message.
8. **Shim surface:** `hasattr(studio, name)` for every name in the Phase 1.7 post-transition surface.
9. **Data and config exclusion:** `git diff --name-only <step-start>` contains nothing under `projects/`, nor `config.json`, `genres.json`, `characters.json`, or skill markdown files.
10. **Lock singleton:** `grep -rn "EVENT_LOG_LOCK = "` returns exactly one line, in `core.py`.
11. **Dependencies:** no change to any dependency or requirements file.
12. **Backup integrity:** recompute the Phase 0.2 checksum on `projects/` with the exact same formula and compare it with the recorded value and the external backup.
13. **Consumer bypass (AST), two parts.** (a) No module, test, or script contains attribute access `studio.<name>` where `<name>` is in `guarded_names.json` and has moved. (b) **No bare `Name` load** in `studio.py` or `cli.py` (or any other module that lacks the import) of a guarded name that is now defined in `core` or `llm`; ownership is resolved from `guarded_names.json`, not from the importing module. Part (b) catches the missed qualifier in unexercised code.
14. **Core stdlib-only (AST):** `core.py` imports only the standard library and no project module.
15. **Facade content.** 15a (Phase 2 through Phase 4): no `import *`. 15b (4.z through Phase 4): the full facade definition — no definitions other than the allowed entry-point guard and re-exports, at most 150 lines, an `__all__` equal to the Phase 1.7 surface, and no re-export of any guarded name. If Phase 1 keeps `main` in the shim under the ≤50-line rule, add it to the allowed definitions. Both gates are deactivated at Phase 5.2.
16. **`__all__` completeness (AST):** each module that declares an `__all__` includes every name another project module imports from it, underscore-prefixed names included; from Phase 2, `studio.py` must declare one. Importers that never declare one do not fail this gate.
17. **Locks:** `grep -rn "threading.Lock()"` shows only `core.py` and the known `GEN_LOCK` in `web_ui.py`, and an AST check confirms every consumer references `core.EVENT_LOG_LOCK`.
18. **Map completeness (Phase 1 only):** parse every top-level definition and assignment in `studio.py` with `ast` and fail if any name is missing from `REFACTOR_MAP.md`.
19. **No `studio.<moved name>` anywhere** (Phase 5.2 onward).
20. **Entry-point replay:** replay the 0.8 invocations against the current tree and compare stdout, exit codes, and Ctrl+C behavior with the recorded baseline. Active at 4.w and again at Phase 5.2.

## 8. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Mocks silently stop applying (false green) | High | Rules A and B; gates 5, 7, 13 |
| A missed `module.` qualifier in an unexercised path | High | Gate 13b; entry-point smoke tests (0.5b) |
| Moved constants read through `studio` raise a swallowed `AttributeError` | Medium | All non-callable values guarded; test 0.5c; gates 13 and 16 |
| Patch inventory incomplete (43 and 6 sites) | High | AST-generated inventory; transition table; no hand lists |
| `python studio.py` entry point or Ctrl+C behavior lost | Medium | Facade guard definition; 0.8 and 4.w; replay again at Phase 5.2 (gate 20) |
| Circular imports from cross-feature calls | High | Real call graph; Phase 1 checkpoint; gates 3 and 4 |
| Upward dependency hidden in a "pure helper" | Medium | Core placements; gates 3 and 14 |
| Two `CONFIG` objects, or a changed `load_dotenv` order | Medium | `llm.py` uses `core.CONFIG`; Phase 2 before/after checks |
| Prompt text drifts | Medium | Deterministic snapshot with immutable baseline |
| Duplicated shared state (locks, `BASE`, `CONFIG`) | Medium | Section 3.2; gates 10 and 17 |
| Gates fail on unmodified code | Known | Phase matrix (7.1) |
| Agent "improves" code while moving it | High | Rules 3 and 9; gate 6 |
| Rollback damages project data or pre-existing edits | Medium | Section 9; human prerequisite; gates 9 and 12 |
| Server or slow test mutates real project data | Medium | Rule 10; Phase 0.2 |
| Reviewer-reported facts partly wrong | Low-Medium | Phase 0.1 thresholds; Phase 1 map |

## 9. Rollback

- Work only on `refactor/modularize`. Tag `pre-refactor` at the start and `refactor-phaseN-done` after each phase.
- Every commit message lists the **files created and modified** in that step.
- To undo a failed step: restore modified files with `git checkout <last-green-commit> -- <files>` and **delete the files the step created, by name**, using that list; if a step deletes a file (for example the facade at 5.2), record it in the same list and restore it with `git checkout <last-green-commit> -- <path>`. Do **not** use `git reset --hard` or `git clean -fdx`, and never touch the human's separate pre-refactor commit.
- After any revert, confirm the code tree is clean and rerun the baseline to confirm it matches Phase 0.9.
- The external `projects/` backup, with its recorded checksum, is the last resort.

## 10. Success criteria

- The suite matches the Phase 0.9 baseline (as updated by 4.x) in per-file counts, with no assertion weakened. Intended additions relative to the original suite: the renamed test (0.3), the characterization tests (0.5), and `test_architecture.py` (4.x).
- The prompt snapshot is identical before and after.
- The import-direction and core stdlib-only checks exist as permanent passing tests reading `layers.json`.
- `studio.py` is a facade by the section 3.5 definition (gate 15b); `generate_one_stream` remains in `web_ui.py` as recorded debt.
- Every moved patch target passed break-the-mock, with only the named exemptions.
- The 0.8 entry points behave identically after Phase 4, including Ctrl+C.
- `EVENT_LOG_LOCK` has exactly one definition; gate 17 passes.
- `ARCHITECTURE.md` exists and the 4.y grep check passes.
- Nothing under `projects/` or any config file changed.

## 11. Decisions and open questions

### Decided in v5

- `main` moves to `cli.py` (135 lines); the facade keeps the existing entry-point block, including the Ctrl+C handler.
- `BASE_URL` and `API_KEY` stay frozen at import. `DIMENSION_KEYS` and `log_failure` live in `core`.
- Every module-level non-callable value is guarded; there is no transitional alias for any moved name.
- The facade never re-exports guarded names; its surface is the post-transition unguarded list.
- The slow test is never a gate and never touches real project data. The server stays stopped.
- Snapshot scripts are throwaway; `layers.json` and `test_architecture.py` are permanent.
- Only guarded-name readers are rewritten before Phase 5; every other importer stays on the facade.
- The Phase 1 checkpoint is mandatory and ends the agent's run.

### Still open

1. Reported but unconfirmed until Phase 0.1: `projects/` is tracked, `requirements.txt` exists, `backfill_events.py` has no callers.
2. Human prerequisite: commit or discard the pre-existing edits in `studio.py` and `import_pipeline.py` before Phase 0.
3. After Phase 4, do you want Phase 5, or is the facade acceptable long-term?

## 12. Execution order for your agent

1. Phase 0 (all steps). Stop and report the final baseline table.
2. Phase 1. Stop and send `REFACTOR_MAP.md` for review. Do not start Phase 2.
3. After explicit approval: Phase 2, then Phase 3, then Phase 4, one numbered step per turn, each ending with the gate results and the file list.
4. After Phase 4: stop. Decide on Phase 5 separately.
