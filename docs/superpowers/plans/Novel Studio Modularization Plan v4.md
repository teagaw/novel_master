# Novel Studio Modularization Plan v4

Target: `products/novel_master/` Status: v4, consolidated. This is v3 with the v3 EGM review's decisions merged into the text. There is no errata section and nothing in this document overrides anything else. It supersedes v1, v2, and v3. Scope: backend only, Phases 0 to 4, with an optional Phase 5.

## 0. How to read this plan

Function names, line numbers, and sizes in this plan were reported by EGM reviewers who read the code. **I have not read the code.** Every item marked **\[VERIFY\]** must be confirmed by the agent, and Phase 1 produces the authoritative map. Where the code disagrees with this plan, the agent stops and reports (rule 4 in section 5).

## 1. Goals, non-goals, scope

### Goals

1. Replace the god module `studio.py` with cohesive modules on a layered dependency structure.
2. Keep behavior identical. This is a pure refactor.
3. Make every step verifiable and reversible without risking project data.

### Non-goals

- No new features. No renames or cleanups of production code. Two test-side changes are explicitly allowed: the test rename in 0.3 and the new test in 0.5.
- No behavior changes of any kind. If a fix looks necessary, it goes in `REFACTOR_NOTES.md`.
- No plugin or registry system.
- No new third-party dependencies.
- No prompt text changes.
- No changes to `projects/`, skill markdown, `config.json`, `genres.json`, or `characters.json`.

### Scope decisions

| Item | Decision |
| --- | --- |
| Phases 0 to 4 (backend extraction) | In scope |
| Phase 5 (remove shim, split `web_ui.py` routes) | Optional, only after Phase 4 has been stable in daily use |
| Frontend (`index.html`) split | Out of scope. No frontend tests exist |
| Splitting test files | Out of scope |
| Line-count targets | None. Success is "no god module remains" |

## 2. Current state

Reported sizes: `studio.py` about 2455 lines (your agent's earlier inventory said 2171), `web_ui.py` 840, `index.html` 2304, `import_pipeline.py` 158. Phase 0 re-measures all of them.

Reported by the reviewers:

- No `__all__` anywhere in `products/novel_master/`.
- Tests patch `studio.BASE`, `studio.llm_call`, and `studio.canon_context` with `monkeypatch.setattr`.
- `pytest.ini` has `addopts = -m "not slow"`. The one deselected test is `test_generate_one_stream`, which needs an API key and network and writes into `projects/default/scenes/`.
- `test_clear_chat_removes_file` is defined twice in `test_chat.py`; only the second runs.
- The per-file counts in your agent's inventory do not add up to what pytest collects. Record real counts with `pytest --collect-only`; do not reconcile.
- Module-level state: `BASE = Path(__file__).parent`, `CONFIG`, `API_KEY`, `BASE_URL`, `EVENT_LOG_LOCK`; `web_ui.py` has its own `GEN_LOCK`.
- `llm_call()` uses `httpx`; `load_dotenv` runs at import; `api_keys()` and `log_usage()` read `CONFIG`; `BASE_URL` and `API_KEY` are evaluated once at import.
- `parse_json_robust` references the constant `DIMENSION_KEYS`, which is defined in the analysis section.
- `web_ui.py` routes with a first-match-wins `if/elif` chain.
- Internal importers of `studio`: `web_ui.py`, `import_pipeline.py`, `backfill_events.py`. `backfill_events.py` calls `studio.kb_path(...)` at module load (about line 16).
- `main` is reported at about 136 lines.

## 3. Target architecture

### 3.1 Layering rules

Imports point **downward only**. Same-layer imports are forbidden. If two modules at one layer need to share something, move it down. If that is impossible, **stop and report**.

The table below is a **starting hypothesis built from reported edges**. Phase 1 replaces it with a table derived from the real call graph, stored as one fenced JSON block inside `REFACTOR_MAP.md`.

```
L0  core.py        BASE, CONFIG, EVENT_LOG_LOCK, DIMENSION_KEYS, path helpers, pure helpers (stdlib only)
L1  llm.py         llm_call(), API_KEY, BASE_URL, log_usage, httpx, load_dotenv  (imports core)
L1  scenes.py      scene file IO only; recent_feedback
L1  skills.py      skills loading, save_skill
L1  state.py       load_state, apply_state_updates
L2  canon.py       canon_context() and helpers (uses state)
L2  structure.py   parts/chapters/scenes index; delete_scene, delete_part, delete_chapter
L2  events.py      event log, state rebuild, apply_audit_extras
L3  analysis.py    metrics, analysis prompt, normalize, checks
L3  generation.py  showrunner/auditor/reconciler prompts, add_scene, reconciliation, branches
L3  hints.py       hint ledger
L4  chat.py        chat functions (uses skills for chat_context)
L4  projects.py    create_project, create_style_from_samples (uses skills)
L5  import_pipeline.py
L6  web_ui.py      HTTP server
L6  cli.py         main (peer of web_ui; neither imports the other)  [VERIFY]
```

A module exists only if it occupies a distinct layer position or removes a cycle, and `REFACTOR_MAP.md` says which for each one. There is no minimum line count.

### 3.2 Placement decisions (verify that the functions exist and behave as described)

| Item | Home | Reason |
| --- | --- | --- |
| `BASE`, `CONFIG`, `EVENT_LOG_LOCK` | `core.py` | Shared state; tests patch `BASE`; the lock must stay a single object |
| `kb_path()`, `project_base()`, `_projects_dir()`, `_active_project_file()` | `core.py` | All rooted in `BASE` |
| `parse_json_robust`, `DIMENSION_KEYS` | `core.py` | The constant is pure; `parse_json_robust` references it. Dropping its scoring bonus to avoid the dependency is **rejected** because that changes behavior |
| `API_KEY`, `BASE_URL`, `llm_call()`, `api_keys()`, `httpx`, `load_dotenv` | `llm.py` | Keeps `core.py` stdlib-only. `llm.py` reads `core.CONFIG` through the module and never loads `config.json` itself |
| `BASE_URL`, `API_KEY` behavior | unchanged | They remain evaluated once at import, as in `studio.py` today. They are guarded names accessed as `llm.BASE_URL` and `llm.API_KEY`. Do **not** change `llm_call` to read config at call time (a behavior change). Document the frozen-at-import behavior in `ARCHITECTURE.md` |
| `log_usage` | `llm.py` if `llm_call` calls it **\[VERIFY\]**; otherwise Phase 1 assigns it at Layer 1 or above | It must read `core.CONFIG` through the module |
| `load_state`, `apply_state_updates` | `state.py` | Used by canon, events, analysis, chat; sits below all of them without bloating core |
| `apply_audit_extras` | `events.py` | Mutates plot threads, timeline, knowledge, NPC registry |
| `delete_scene` | `structure.py` | It mutates the structure index, which removes the scenes/structure cycle |
| `add_scene` | `generation.py` | It calls the showrunner prompt, `llm_call`, and `retrieve_relevant_scenes` |
| `recent_feedback` | `scenes.py` if it only does file IO **\[VERIFY\]** | Must sit below `aggregated_feedback_constraints` |
| `aggregated_feedback_constraints` | A module above `scenes.py` and below every module that imports it; Phase 1 chooses `generation.py` or `analysis.py` and records why |  |
| `main` | `cli.py` (reported at about 136 lines). If Phase 1 finds it at 50 lines or fewer, it may stay in the shim | `cli.py` is added to the import-direction gate and smoke test |
| `GEN_LOCK` | stays in `web_ui.py` | Only the server uses it |
| `EVENT_LOG_LOCK` consumers | `core.EVENT_LOG_LOCK` everywhere | Phase 1.2 lists every consumer (reported: `next_event_id`, `append_event`, `append_chat`, `rebuild_state_from_events`) |

Edges the reviewers reported that shape the table:

- `chat_context()` calls `skills_prompt_block()`, so skills is below chat.
- `create_project()` calls `create_style_from_samples()`, which calls `save_skill()`, so skills is below projects.
- `delete_part()` and `delete_chapter()` call `delete_scene()`, which touches structure helpers. Hence `delete_scene` lives in `structure.py`.

### 3.3 Import-time behavior and import order

`load_dotenv` mutates `os.environ`, `CONFIG` reads `BASE/config.json`, and `API_KEY` reads the environment. Moving these changes when they run.

- The expected import order is **`core` first, then `llm`**. `llm.py` imports `core` itself, so any order must work; tests confirm that.
- `core.py` must not read environment variables that `load_dotenv` sets **\[VERIFY\]**. If it does, report it.
- Each module must be importable first in a fresh interpreter (gate 4).
- `backfill_events.py` evaluates `studio.kb_path(...)` at module load. It is in the smoke-test list and must still import cleanly through the shim.

### 3.4 Path rule

All new modules live in the same directory as `studio.py`. No subdirectories for modules during this refactor, because `BASE = Path(__file__).parent`. `REFACTOR_NOTES.md` and `REFACTOR_MAP.md` also live there, at `products/novel_master/`.

### 3.5 The shim

`studio.py` becomes a shim. **Definition (measurable):** it contains only (a) explicit named re-exports of every name in the Phase 1.7 shim surface, including underscore-prefixed names used across modules, (b) an explicit `__all__` equal to that surface list, and (c) `main` only if Phase 1 keeps it there. No other definitions. At most 100 lines. **No `import *`.**

## 4. The rules that prevent false greens

The most dangerous failure here is tests passing while the code is broken.

### Rule A: module-attribute access for guarded names

A name is **guarded** if it is (1) a target in the Phase 0.6 patch inventory, or (2) module-level mutable state or an import-time value (`BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `API_KEY`, `BASE_URL`, and anything else Phase 1.5 lists). For a guarded name defined in module `M`:

1. Every consumer references it as `import M` then `M.name`. `from M import name` is forbidden. This applies to **every** module that defines a guarded name, including `canon` (for `canon_context`), not only `core` and `llm`.
2. **No module other than the shim, and no test or script, may reference a moved guarded name as `studio.<name>`.** After a guarded name moves, every consumer switches to the new module **in the same commit**, including `web_ui.py` (for example `studio.llm_call` becomes `llm.llm_call`), the Phase 0.7 snapshot script, and the Phase 0.5 fast test.

Why: `from M import name` and `studio.name` are copies bound at import. A later `monkeypatch.setattr(M, "name", fake)` replaces the attribute on `M` but not the copy held by the consumer, so the consumer still runs the real function, every other gate stays green, and the test misleads you.

Unguarded plain functions may use `from M import f`. The safe default is still `import M`. `kb_path` and `project_base` are not patched themselves but read `BASE`; they may be imported directly because they look `BASE` up inside `core` at call time.

**All other importers (`web_ui.py`, `import_pipeline.py`, `backfill_events.py`, tests) stay on the shim until Phase 5.** The only exception is guarded names, per clause 2.

### Rule B: patch targets move with the code

When a guarded name moves, update every test `monkeypatch.setattr(studio, "name", ...)` for it **in the same commit**, pointing at the module the consuming code actually reads at call time (for example `core.BASE`, never a stale `studio.BASE`). The shim keeps old imports alive but does not keep patches alive.

**Break-the-mock verification.** For each moved patch target, break the mock and confirm the dependent test **errors or fails**. For a callable, make the fake raise. For a data value, point it at an invalid value (for `BASE`, a nonexistent path; a `FileNotFoundError` counts). A test that still passes with a broken mock is not exercising the mock.

**Guard-style exemption.** `test_analysis_context.py` patches `canon_context` as a guard (`analyze_novel` is supposed never to call it). For that one patch, breaking the mock will not fail the test; instead confirm the guard now points at `canon.canon_context`, so it would still fire if `analyze_novel` ever called it. Any other exemption must be listed in `REFACTOR_MAP.md` with a reason.

## 5. Rules for the executing agent

Put these at the top of the task prompt.

1. **Follow Rules A and B.**
2. **One numbered step per commit.** After each step: run the gate, commit if green, list the **files created and modified** in the commit message, then end the turn. Do not start the next step.
3. **Move, don't rewrite.** Moved bodies must be unchanged. Allowed edits inside moved code: import lines and `module.` qualifiers required by Rule A. Verify with `git diff -M --stat` and by reading the diff to confirm each moved function is a pure move.
4. **Stop and report.** If a step needs a sideways or upward import, a new dependency, a change to a prompt, a behavior change to satisfy Rule A, or if the code disagrees with this plan: append a note to `REFACTOR_NOTES.md` under a `## Blocked` heading (step number, function names, call chain, expected versus found), make no further changes, and **end your turn**. Do not continue to the next step and do not improvise a workaround.
5. **Prompts are frozen.** Prompt strings stay byte-identical (prompt snapshot).
6. **Never touch data or config:** `projects/`, skill markdown, `config.json`, `genres.json`, `characters.json`.
7. **No new dependencies.**
8. **If a gate fails, revert the step** using section 9. Do not fix forward through a red suite.
9. **Bugs found while moving code go in `REFACTOR_NOTES.md`.** Do not fix them.
10. **The slow test is never run against real project data and never used as a gate** (Phase 0.2).

## 6. Phases

### Phase 0: Verify, protect, baseline

**0.1 Verify six claims.** Record them in a table in `REFACTOR_NOTES.md` with columns: claim, command, result, pass/fail.

1. `wc -l studio.py` is about 2455.
2. `pytest.ini` contains `addopts = -m "not slow"`.
3. `test_clear_chat_removes_file` is defined twice in `test_chat.py`.
4. `grep -rn "__all__"` finds nothing in `products/novel_master/`.
5. `llm_call` uses `httpx` and `load_dotenv` runs at import.
6. `delete_scene` calls `_structure_path` and `_save_structure`.

**Stop and report** if claim 5 or claim 6 fails (they are load-bearing for the layer table), or if any 2 of the 6 fail. Also run, as discovery rather than a claim: `grep -rn "import studio\|from studio"` across the **whole repository**, and record every importer.

**0.2 Git and data safety.**

- Confirm the git root (reportedly above `products/novel_master/`) and whether `projects/` is tracked.
- Confirm a **clean working tree**. If it is not clean, stop and report.
- Copy `projects/` to a backup **outside the repository**. Record a checksum with a fixed formula (a hash over the sorted file list and file contents) and write the formula into `REFACTOR_NOTES.md`, because gate 12 reuses it exactly.
- Create branch `refactor/modularize`. Tag the starting commit `pre-refactor`.
- **Slow test rule:** `test_generate_one_stream` writes into `projects/default/scenes/` and needs an API key and network. It must never run against the real `projects/`. If it is ever run, run it against a temp copy only, and only at the end of a phase.

**0.3 Fix the shadowed test.** Rename the two functions to `test_clear_chat_removes_file_scene_2` and `test_clear_chat_removes_file_scene_3`, after verifying which scene each one actually exercises **\[VERIFY\]**. Both must pass. This adds one test to the count, so the final baseline is recorded after it (0.9). If the previously hidden test fails, record it as a real finding in `REFACTOR_NOTES.md`, do not fix production code, and stop and report.

**0.4 Interim discovery: collect real counts.** Run `python -m pytest --collect-only -q -p no:cov` and record **per-file test counts**. Record actual numbers; do not reconcile against any precomputed sum. Record which tests need a key or network. This is discovery only; gate 1 compares against 0.9, not this.

**0.5 Add a fast `generate_one_stream` test.** Name: `test_generate_one_stream_fast`.

- `generate_one_stream` reportedly calls `llm_call` twice (showrunner near `web_ui.py:55`, auditor near `:66`) **\[VERIFY\]**.
- Fixture: `monkeypatch.setattr(studio, "BASE", tmp_path)`, a pinned `CONFIG`, and a single fake `llm_call` returning a long scene string containing a `CHOICES:` block, enough to satisfy both calls. `git_commit_scene` reportedly does nothing without a `.git` directory, so `tmp_path` is safe **\[VERIFY\]**.
- Assert (characterization of current behavior): the count and order of calls made to the fake; the chunks the generator yields; that the generator's terminal event is `("done", ...)`; and that no path under the real `projects/` is touched.
- Happy path only. It is written against `studio.*` now; Rule A clause 2 and Rule B move it to `llm.llm_call` in the same commit as the Phase 2 extraction, together with `web_ui.generate_one_stream`.

**0.6 Patch inventory.** List every `monkeypatch.setattr` and `unittest.mock.patch` target across all test files (file, line, target name). This is the Rule A and Rule B worklist and the source of the guarded-name list.

**0.7 Deterministic prompt snapshot.**

- Cover all five builders: `showrunner_prompt`, `auditor_prompt`, `analysis_prompt`, `reconciler_prompt`, `chat_prompt` **\[VERIFY names\]**.
- Pin `BASE` to a temp directory holding a copy of the real `genres.json`, and pass a real genre (not an empty one) to `showrunner_prompt`, which reads `genres.json` via `genre_style_rules`.
- For `chat_prompt`, build the context with `scene_hash=None` so no stale-check note appears; if that is impossible, mock `sha256_file` to match.
- Run the snapshot twice. **If the runs differ, stop and report.**
- The script must not reference `studio.<moved name>` (gate 13 scans it), and is updated in the same commit as each extraction.
- Save output hashes plus the full strings (for diffing) in `refactor_snapshots/`. These are throwaway tools.

**0.9 Final baseline.** After 0.3 and 0.5, run the default suite and record a final per-file count table. **This is the number every later gate compares against.**

**Exit gate:** six claims checked and thresholds passed; clean tree; backup with checksum formula; renamed test passing; fast stream test passing; patch inventory written; prompt snapshot stable across two runs; final baseline table written.

### Phase 1: Dependency map (read-only)

No code changes. Produce `REFACTOR_MAP.md` (at `products/novel_master/`) with:

1.1 Every top-level function, class, constant, and global in `studio.py` with line range and **exactly one** destination module. This must include the helpers the reviewers found unassigned: `add_scene`, `parse_json_robust`, `DIMENSION_KEYS`, `load_state`, `apply_state_updates`, `apply_audit_extras`, `project_base`, `log_usage`, `atomic_write`, `sha256_file`, `log_failure`, `next_scene_number`, `IMPROVE_OPTIONS`, `retrieve_relevant_scenes`, `reconcile_scene`, `apply_proposals`, `apply_reconciliation`, `aggregated_feedback_constraints`, `recent_feedback`, `voice_check`, `npc_check`, `knowledge_check`, `deterministic_scene_checks`, `find_fact_support`, `_nullified_ids`, `flag_downstream`, `scan_for_edits`, and `main`. Gate 18 verifies completeness automatically for everything, listed or not. 1.2 A call graph, with every edge that crosses a proposed module boundary marked, including every `EVENT_LOG_LOCK` consumer. 1.3 The **layer table derived from the real edges**, as **one fenced JSON block** that gate 3 reads. It must include `state.py` and `cli.py`. 1.4 Every cycle found and how it is broken (move the shared piece down; never sideways; no callbacks unless a move is impossible, and then explain why). 1.5 All module-level mutable state and import-time values, and the functions that touch them. This feeds the guarded-name list. 1.6 Everything that depends on `__file__`, the working directory, or `BASE`. 1.7 The **shim surface**: the exact names that `web_ui.py`, `import_pipeline.py`, `backfill_events.py`, and the tests import from `studio`, including underscore-prefixed names such as `_structure_path`, `_save_structure`, `_nullified_ids`. 1.8 The patch inventory (from 0.6) mapped to each target's future module, with any exemptions and reasons. 1.9 Each module's `__all__`, derived from the map. Underscore-prefixed names used across modules must be included. 1.10 For each module, one line stating the distinct layer position or the cycle it removes.

**Phase 1 ends the agent's run.** The map goes through the EGM review set and to the human, and Phase 2 starts only on the human's explicit instruction. The agent may not skip this checkpoint. This is where the layering is actually decided.

**Exit gate:** every definition has exactly one destination; gate 18 passes; zero unresolved cycles; the shim surface and every `__all__` are listed.

### Phase 2: Extract `core.py` and `llm.py`

2.1 Create `core.py` per section 3.2, with an explicit `__all__`. 2.2 Create `llm.py`, importing `core` and reading `core.CONFIG` through the module (no second load of `config.json`), with an explicit `__all__`. 2.3 In `studio.py`, remove the moved code and add explicit named re-exports. 2.4 Apply Rules A and B in the same commit: re-point `studio.BASE`, `studio.llm_call`, and every other guarded name that moved in tests, in `web_ui.py`, in the prompt snapshot script, and in the Phase 0.5 test. 2.5 Run the full gate, including break-the-mock for each moved patch target.

Extra checks: `BASE` resolves to the same absolute path as before; `EVENT_LOG_LOCK` has exactly one definition; importing `core`, `llm`, `studio`, `cli`, and `backfill_events` each first in a fresh interpreter yields the same configuration values.

### Phase 3: Extract the lower layers

For each module in the derived L1 and L2 set (likely `scenes.py`, `skills.py`, `state.py`, then `canon.py`, `structure.py`, `events.py`; order per the real map): one module per commit, with `__all__`, explicit shim re-exports, Rules A and B applied, the snapshot script updated, and the full gate.

### Phase 4: Extract the upper layers, then document

For the remaining modules (likely `analysis.py`, `generation.py`, `hints.py`, `chat.py`, `projects.py`, `cli.py`; chat last if it is the most entangled): same procedure.

Then, as the final numbered steps:

- **4.x Add the architecture tests.** Promote the import-direction check (gate 3) and the core stdlib-only check (gate 14) to permanent tests, in `test_architecture.py`.
- **4.y Write `ARCHITECTURE.md`:** the layer diagram, the `import module` convention for guarded names, the frozen-at-import behavior of `BASE_URL` and `API_KEY`, where shared state lives, and the shim definition. Discover other documents to update with this rule: any `.md` file that mentions `studio.py` or the name of a moved function. Update each. **This is a completion gate for Phase 4.** Objective check: a grep for old structure descriptions (`studio.py` described as holding features, or the old function-to-file claims) returns nothing outside an explicit changelog section.
- **4.z Verify the shim** with gate 15.

**Hard decision point after Phase 4:** stop. Use the codebase for a while. Phase 5 is a separate decision.

### Phase 5 (optional): Remove the shim and split `web_ui.py`

5.1 **Build the API snapshot first, and the route inventory with it.** List every route in `web_ui.py` (method, path, order). Start the server against a temp copy of fixture data, mock `llm_call` globally, and record full status codes and bodies for every GET, and for each POST both a valid input and one invalid input. Run twice and confirm determinism. 5.2 Rewrite the remaining importers (`web_ui.py`, `import_pipeline.py`, `backfill_events.py`, tests) to use the new modules directly. Confirm nothing outside the repo imports `studio` (per 0.1). Delete the shim. 5.3 Optionally split routes per feature using a plain list of `(method, path, handler)` tuples, preserving the existing first-match-wins order exactly. `GEN_LOCK` stays in `web_ui.py`. 5.4 Gate: API snapshot diff empty.

## 7. Automated gates (after every numbered step)

1. **Tests:** `python -m pytest -q -p no:cov` equals the Phase 0.9 final baseline in per-file counts, with no failures. The slow test is excluded.
2. **Prompt snapshot** diff is empty, and the script itself passes gate 13.
3. **Import direction:** an `ast` script reads the layer table from the **single fenced JSON block in `REFACTOR_MAP.md`** and fails on any upward or sideways import between project modules. `state.py` and `cli.py` must appear in it.
4. **Import smoke:** each project module, plus `web_ui`, `import_pipeline`, `cli`, and `backfill_events`, imported first in a fresh interpreter (`python -c "import X"`).
5. **Rule A import check (AST):** for each guarded name defined in module `M` (generated from the patch inventory and Phase 1.5), no project module imports it with `from M import ...`, including aliases and parenthesized imports.
6. **Move purity:** `git diff -M --stat` for the step. As a working threshold, net added lines in project `.py` files should not exceed about 15% of the lines moved (imports, `__all__`, and shim re-exports account for the difference); a larger delta must be explained in the commit message.
7. **Break-the-mock** (Rule B) for every patch target moved in this step, with the single named guard exemption. Record the result in the commit message.
8. **Shim surface:** a script asserts `hasattr(studio, name)` for every name in the Phase 1.7 list.
9. **Data and config exclusion:** `git diff --name-only <step-start>` contains nothing under `projects/`, nor `config.json`, `genres.json`, `characters.json`, or skill markdown files.
10. **Lock singleton:** `grep -rn "EVENT_LOG_LOCK = "` returns exactly one line, in `core.py`.
11. **Dependencies:** `git diff` shows no change to any dependency or requirements file **\[VERIFY whether one exists\]**.
12. **Backup integrity:** after every step that executes the test suite, recompute the Phase 0.2 checksum on `projects/` with the exact same formula and compare it with the recorded value and the external backup.
13. **Consumer bypass (AST):** an AST scan over all non-shim project modules, tests, and scripts. Attribute access `studio.<name>`, where `<name>` has moved to another module, must return **zero** hits.
14. **Core stdlib-only (AST):** `core.py` imports only the standard library and no project module.
15. **Shim content:** a script verifying `studio.py` has only explicit named re-exports, its `__all__`, and (if applicable) `main`; at most 100 lines; no `import *`.
16. **`__all__` completeness (AST):** for every module, `__all__` includes every name that another project module imports from it, underscore-prefixed names included.
17. **Locks:** `grep -rn "threading.Lock()"` shows only `core.py` and the known `GEN_LOCK` in `web_ui.py`.
18. **Map completeness (Phase 1 only):** a script parses every top-level definition and assignment in `studio.py` with `ast` and fails if any name is missing from `REFACTOR_MAP.md`.

## 8. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Mocks silently stop applying (false green) | High | Rules A and B; gates 5, 7, and 13 |
| Consumers keep calling the shim's copy of a moved name | High | Rule A clause 2; gate 13 |
| Circular imports from cross-feature calls | High | Real call graph; mandatory Phase 1 checkpoint; gates 3 and 4 |
| Upward dependency hidden inside a "pure helper" | Medium | `DIMENSION_KEYS` placement; gates 3 and 14 |
| Two `CONFIG` objects (llm re-reading config) | Medium | `llm.py` uses `core.CONFIG`; Phase 2 checks |
| Prompt text drifts | Medium | Deterministic snapshot, updated per extraction |
| Duplicated shared state (locks, `BASE`, `CONFIG`) | Medium | Section 3.2 placement; gates 10 and 17 |
| Import-time side effects change order | Medium | Section 3.3; gate 4 |
| `__all__` omits an underscore name used across modules | Medium | Phase 1.7 and 1.9; gates 8 and 16 |
| Agent "improves" code while moving it | High | Rules 3 and 9; gate 6 |
| Agent makes a behavior change to satisfy a rule | Medium | Rule 4 (stop and report) |
| Rollback damages project data or leaves stray files | Medium | Section 9; gates 9 and 12 |
| Slow test mutates real project data | Medium | Rule 10; Phase 0.2 |
| More modules mean more failure points | Medium | One module per commit; hard stop after Phase 4 |
| Reviewer-reported facts partly wrong | Low-Medium | Phase 0.1 thresholds; Phase 1 map |

## 9. Rollback

- Work only on `refactor/modularize`. Tag `pre-refactor` at the start and `refactor-phaseN-done` after each phase.
- Every commit message lists the **files created and modified** in that step.
- To undo a failed step: restore modified files with `git checkout <last-green-commit> -- <files>` and **delete the files the step created, by name**, using that list. Do **not** use `git reset --hard` or `git clean -fdx` at the repo root, which can discard untracked work, snapshots, or tracked project data.
- After any revert, confirm the working tree is clean and rerun the baseline to confirm it matches Phase 0.9.
- The external `projects/` backup, with its recorded checksum, is the last resort.

## 10. Success criteria

- The suite matches the Phase 0.9 baseline in per-file counts, and no assertion was weakened. The only intended additions relative to the original suite are the renamed test (0.3) and the fast streaming test (0.5).
- The prompt snapshot is identical before and after.
- The import-direction check and the core stdlib-only check exist as permanent passing tests.
- `studio.py` is a shim by the section 3.5 definition (verified by gate 15).
- Every moved patch target passed break-the-mock, with the single named guard exemption.
- `EVENT_LOG_LOCK` has exactly one definition; gate 17 passes.
- `ARCHITECTURE.md` exists, and the Phase 4.y grep check passes.
- Nothing under `projects/` or any config file changed.

## 11. Decisions and open questions

### Decided in v4

- `main` moves to `cli.py` (reported at about 136 lines), classified at the top layer next to `web_ui.py`.
- `BASE_URL` and `API_KEY` stay frozen at import, exactly as today.
- `DIMENSION_KEYS` moves to `core.py`; no scoring-bonus change.
- The slow test is never a gate and never touches real project data.
- Snapshot scripts are throwaway; the import-direction and core stdlib-only checks become permanent tests.
- Only guarded-name consumers are rewritten before Phase 5; every other importer stays on the shim.
- Documentation updates are a completion gate for Phase 4.
- The Phase 1 checkpoint is mandatory and ends the agent's run.

### Still open (answered by Phase 0 or by you)

1. Is `projects/` tracked in git, and where is the repo root? (Phase 0.2)
2. Is `backfill_events.py` still used, or only kept working through the shim?
3. Does any dependency or requirements file exist for gate 11?
4. After Phase 4, do you want Phase 5, or is the shim acceptable long-term?

## 12. Execution order for your agent

1. Phase 0 (all steps). Stop and report the final baseline table.
2. Phase 1. Stop and send `REFACTOR_MAP.md` for review. Do not start Phase 2.
3. After explicit approval: Phase 2, then Phase 3, then Phase 4, one numbered step per turn, each ending with the gate result and the file list.
4. After Phase 4: stop. Decide on Phase 5 separately.
