# Novel Studio Modularization Plan v3

Target: `products/novel_master/` Status: v3, a full replacement for v2. It folds in the v2 EGM review and is intended to be the last document revision before execution. Scope: backend only, Phases 0 to 4, with an optional Phase 5.

## 0. How to read this plan

Function names and line numbers below come from the EGM reviewers, who reported checking them against the code. The real code still wins: every item marked **\[VERIFY\]** must be confirmed by the agent, and Phase 1 produces the authoritative map. Where the plan and the code disagree, the agent stops and reports (rule 4 in section 5).

### Changes from v2

- `llm.py` is now Layer 1 and imports `core`; it reads `core.CONFIG` at call time. No same-layer exception.
- New `state.py` (Layer 1) for `load_state` and `apply_state_updates`, so `core.py` does not become a dumping ground.
- `delete_scene` moves into `structure.py` (it mutates the structure index), which removes the scenes/structure cycle. `scenes.py` is pure file IO.
- `add_scene` goes to `generation.py` (it is orchestration: prompt, LLM call, retrieval).
- Rule A is generalized and its check is generated from the patch inventory instead of a hand-written list.
- Added gates: shim surface, data/config exclusion, `EVENT_LOG_LOCK` singleton, new dependencies.
- The slow test is never a gate and never runs against real project data.
- Phase 0 now ends with one final baseline recorded after all Phase 0 changes.
- `ARCHITECTURE.md` now has an owner (Phase 4). "Thin shim" now has a measurable definition.
- Phase 1 review checkpoint stays mandatory.

## 1. Goals, non-goals, scope

### Goals

1. Replace the god module `studio.py` with cohesive modules on a layered dependency structure.
2. Keep behavior identical. This is a pure refactor.
3. Make every step verifiable and reversible without risking project data.

### Non-goals

- No new features. No renames or cleanups of production code. (Two test-side changes are required and explicitly allowed: the test rename in 0.3 and the new test in 0.5.)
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

From the inventory, corrected by review: `studio.py` is reported at **2455 lines** (your agent's earlier inventory said 2171), `web_ui.py` 840, `index.html` 2304, `import_pipeline.py` 158. Phase 0 re-measures all of these.

Reported by the reviewers:

- No `__all__` anywhere in `products/novel_master/`.
- Tests patch `studio.BASE`, `studio.llm_call`, and `studio.canon_context` with `monkeypatch.setattr`.
- `pytest.ini` has `addopts = -m "not slow"`. The one deselected test is `test_generate_one_stream`, which needs an API key and network and writes into `projects/default/scenes/`.
- `test_clear_chat_removes_file` is defined twice in `test_chat.py`; only the second runs.
- The per-file counts in your agent's inventory do not add up to what pytest collects. Do not try to reconcile them; record real counts with `pytest --collect-only`.
- Module-level state: `BASE = Path(__file__).parent`, `CONFIG`, `API_KEY`, `BASE_URL`, `EVENT_LOG_LOCK`; `web_ui.py` has its own `GEN_LOCK`.
- `llm_call()` uses `httpx`; `load_dotenv` runs at import; `api_keys()` reads `CONFIG`.
- `web_ui.py` routes with a first-match-wins `if/elif` chain.
- Internal importers of `studio`: `web_ui.py`, `import_pipeline.py`, `backfill_events.py`. `backfill_events.py` calls `studio.kb_path(...)` at module load (about line 16).

## 3. Target architecture

### 3.1 Layering rules

Imports point **downward only**. Same-layer imports are forbidden. If two modules at one layer need to share something, move it down. If that is impossible, **stop and report**.

The table below is a **starting hypothesis built from reported edges**. Phase 1 replaces it with a table derived from the real call graph.

```
L0  core.py        BASE, CONFIG, EVENT_LOG_LOCK, path helpers, pure helpers (stdlib only)
L1  llm.py         llm_call(), API_KEY, BASE_URL, httpx, load_dotenv  (imports core)
L1  scenes.py      scene file IO only (load/save/list)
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
L6  web_ui.py
```

Placement decisions made now (verify the functions exist and behave as described):

| Item | Home | Reason |
| --- | --- | --- |
| `BASE`, `CONFIG`, `EVENT_LOG_LOCK` | `core.py` | Shared state; tests patch `BASE`; lock must be a single object |
| `kb_path()`, `project_base()`, `_projects_dir()`, `_active_project_file()` | `core.py` | All rooted in `BASE`. `project_base` lives here, not in projects |
| `parse_json_robust` | `core.py` | Pure stdlib helper used by analysis and generation |
| `API_KEY`, `BASE_URL`, `llm_call()`, `api_keys()`, `httpx`, `load_dotenv` | `llm.py` | Keeps `core.py` stdlib-only. `llm.py` reads `core.CONFIG` through the module, never a copy or a second load of `config.json` |
| `load_state`, `apply_state_updates` | `state.py` | Used by canon, events, analysis; sits below all three without bloating core |
| `apply_audit_extras` | `events.py` | Mutates plot threads, timeline, knowledge, NPC registry |
| `delete_scene` | `structure.py` | It mutates the structure index (`_structure_path`, `_save_structure`); this removes the scenes/structure cycle |
| `add_scene` | `generation.py` | Calls the showrunner prompt, `llm_call`, and `retrieve_relevant_scenes` |
| `aggregated_feedback_constraints` and `recent_feedback` | Phase 1 assigns; `recent_feedback` must sit below whichever module holds `aggregated_feedback_constraints` |  |
| `main` | stays in `studio.py` if short (about 50 lines or fewer), otherwise `cli.py` re-exported from `studio.py` | Decided now so the shim definition is stable |
| `GEN_LOCK` | stays in `web_ui.py` | Only the server uses it |

Edges the reviewers reported that shape the table:

- `chat_context()` calls `skills_prompt_block()`, so skills is below chat.
- `create_project()` calls `create_style_from_samples()`, which calls `save_skill()`, so skills is below projects.
- `delete_part()` and `delete_chapter()` call `delete_scene()`; `delete_scene()` calls structure helpers. Hence `delete_scene` lives in `structure.py`.

### 3.2 Import-time behavior and import order

`load_dotenv` mutates `os.environ`, `CONFIG` reads `BASE/config.json`, and `API_KEY` reads the environment. Moving these changes when they run. Rules:

- The required import order is **`core` first, then `llm`**. `llm.py` imports `core` itself, so any order works, but tests must confirm that.
- `core.py` must not read environment variables that `load_dotenv` sets **\[VERIFY\]**; if it does, report it.
- Each module must be importable first in a fresh interpreter (gate 4).
- `backfill_events.py` evaluates `studio.kb_path(...)` at module load. It is in the smoke-test list and must still import cleanly through the shim.

### 3.3 Path rule

All new modules live in the same directory as `studio.py`. No subdirectories for modules during this refactor, because `BASE = Path(__file__).parent`.

### 3.4 The shim

`studio.py` becomes a shim. **Definition (measurable):** it contains only (a) explicit named re-exports of every name in the Phase 1.7 shim surface, including underscore-prefixed names used across modules, and (b) `main` if it stays. No other definitions. At most 100 lines. **No `import *`.**

## 4. The rules that prevent false greens

The most dangerous failure here is tests passing while the code is broken.

### Rule A: module-attribute access for patched and mutable names

A name is **guarded** if it is (1) a target in the Phase 0.6 patch inventory, or (2) module-level mutable state (`BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `API_KEY`, `BASE_URL`, and anything else Phase 1.5 lists). For a guarded name defined in module `M`, every consumer must reference it as `import M` then `M.name`. `from M import name` is forbidden for guarded names. This applies to **every** module that defines a guarded name, including `canon` (for `canon_context`), not only `core` and `llm`.

Why: `from M import name` copies the reference at import time. A later `monkeypatch.setattr(M, "name", fake)` replaces the attribute on `M` but not the copy held by the consumer, so the consumer still runs the real function and the test misleads you.

Unguarded plain functions may use `from M import f`. The safe default is still `import M`. `kb_path` and `project_base` are not patched themselves but read `BASE`; they may be imported directly because they look `BASE` up inside `core` at call time.

### Rule B: patch targets move with the code

When a guarded name moves, update every test `monkeypatch.setattr(studio, "name", ...)` for it **in the same commit**, pointing at the module the consuming code actually reads at call time (for example `core.BASE`, never a stale `studio.BASE`). The shim keeps old imports alive but does not keep patches alive.

Verification (break-the-mock): for each moved patch target, temporarily make the mock raise, and confirm the dependent test **errors or fails** (a `BASE` patch will usually show up as `FileNotFoundError`, which counts). A test that still passes with a broken mock is not exercising the mock. **Guard-style exemption:** `test_analysis_context.py` patches `canon_context` as a guard (`analyze_novel` is supposed never to call it). For that one patch, the check does not apply; instead confirm the guard still points at the module where `canon_context` now lives, so it would still fire if `analyze_novel` ever called it. Any other exemption must be listed in `REFACTOR_MAP.md` with a reason.

## 5. Rules for the executing agent

Put these at the top of the task prompt.

1. **Follow Rules A and B.**
2. **One numbered step per commit.** After each step: run the gate, commit if green, write the commit message with the **list of files created and modified**, then end the turn. Do not start the next step.
3. **Move, don't rewrite.** Moved bodies must be unchanged. Allowed edits inside moved code: import lines and `module.` qualifiers required by Rule A. Verify with `git diff -M --stat` and by reading the diff to confirm each moved function is a pure move.
4. **Stop and report.** If a step needs a sideways or upward import, a new dependency, a change to a prompt, or if the code disagrees with this plan: append a note to `REFACTOR_NOTES.md` under a `## Blocked` heading (step number, the function names, the call chain, what you expected versus what you found), make no further changes, and **end your turn**. Do not continue to the next step, and do not improvise a workaround.
5. **Prompts are frozen.** Prompt strings stay byte-identical (prompt snapshot).
6. **Never touch data or config:** `projects/`, skill markdown, `config.json`, `genres.json`, `characters.json`.
7. **No new dependencies.**
8. **If a gate fails, revert the step** using section 9. Do not fix forward through a red suite.
9. **Bugs found while moving code go in `REFACTOR_NOTES.md`.** Do not fix them.
10. **The slow test is never run against real project data and never used as a gate** (section 6, Phase 0.2).

## 6. Phases

### Phase 0: Verify, protect, baseline

**0.1 Verify six claims.** Record yes/no with evidence in `REFACTOR_NOTES.md`:

1. `wc -l studio.py` is about 2455.
2. `pytest.ini` contains `addopts = -m "not slow"`.
3. `test_clear_chat_removes_file` is defined twice in `test_chat.py`.
4. `grep -rn "__all__"` finds nothing in `products/novel_master/`.
5. `llm_call` uses `httpx` and `load_dotenv` runs at import.
6. `delete_scene` calls `_structure_path` and `_save_structure`.

**If any 2 of the 6 fail, stop and report** (rule 4). Also run, as discovery rather than a claim: `grep -rn "import studio\|from studio"` across the **whole repository** and record every importer.

**0.2 Git and data safety.**

- Confirm the git root (reportedly above `products/novel_master/`) and whether `projects/` is tracked.
- Confirm a **clean working tree** before starting; if it is not clean, stop and report.
- Copy `projects/` to a backup **outside the repository** and record a checksum (for example, a hash over the sorted file list and contents). Re-verify the checksum at the end of every phase.
- Create branch `refactor/modularize`; tag the starting commit `pre-refactor`.
- **Slow test rule:** `test_generate_one_stream` writes into `projects/default/scenes/` and needs an API key and network. It must never run against the real `projects/`. If it is ever run, run it against a temp copy only, and only at the end of a phase.

**0.3 Fix the shadowed test.** Rename the two `test_clear_chat_removes_file` functions to distinct names (suggested: suffix by the scene each one tests, such as `_scene_2` and `_scene_3`; **\[VERIFY\]** which scenes). Both must pass. This adds one test to the count, so the baseline is recorded after it (0.9). If the previously hidden test fails, record it as a real finding in `REFACTOR_NOTES.md`, do not fix production code, and stop and report.

**0.4 Collect real counts.** Run `python -m pytest --collect-only -q -p no:cov` and record **per-file test counts**. Record actual numbers; do not try to reconcile any precomputed sum. Also record which tests need a key or network.

**0.5 Add a fast `generate_one_stream` test.** Name: `test_generate_one_stream_fast`.

- `generate_one_stream` reportedly calls `llm_call` twice (showrunner around `web_ui.py:55`, auditor around `:66`) **\[VERIFY\]**.
- Fixture: `monkeypatch.setattr(studio, "BASE", tmp_path)` and a single fake `llm_call` that returns a long scene string containing a `CHOICES:` block, enough to satisfy both calls.
- Expected behavior to assert (characterization): the sequence of calls made to the fake (count and order) and the chunks the generator yields, captured from the current behavior. It covers the happy path only and records current behavior even if it looks odd.
- Written against `studio.*` now; Rule B re-points it at extraction time.

**0.6 Patch inventory.** List every `monkeypatch.setattr` and `unittest.mock.patch` target across all test files (file, line, target name). This is the Rule A and Rule B worklist.

**0.7 Deterministic prompt snapshot.**

- Cover all five builders: `showrunner_prompt`, `auditor_prompt`, `analysis_prompt`, `reconciler_prompt`, `chat_prompt` **\[VERIFY names\]**.
- Pin `BASE` to a temp directory containing a copy of the real `genres.json` and pass a real genre (not an empty one) to `showrunner_prompt`, which reads `genres.json` via `genre_style_rules`.
- For `chat_prompt`, build the context with `scene_hash=None` so no stale-check note appears; if that is not possible, mock `sha256_file` to match.
- Run the snapshot twice. **If the two runs differ, stop and report** (rule 4).
- The snapshot script patches names in specific modules. **Update the script in the same commit as each extraction** (the Rule B analog), otherwise it silently stops pinning anything.
- Save the output hashes plus the full strings (for diffing) in `refactor_snapshots/`. These are throwaway tools, not permanent.

**0.8 Route inventory.** List every route in `web_ui.py` with method, path, and order. No API snapshot yet; that is Phase 5.

**0.9 Final baseline.** After 0.3 and 0.5 are done, run the default suite and record a final per-file count table. **This is the number every later gate compares against**, not any earlier figure.

**Exit gate:** six claims checked and threshold passed; clean tree; backup with checksum; renamed test passing; patch inventory written; prompt snapshot stable across two runs; final baseline table written.

### Phase 1: Dependency map (read-only)

No code changes. Produce `REFACTOR_MAP.md` with:

1.1 Every top-level function, class, constant, and global in `studio.py` with line range and **exactly one** destination module. All the functions listed as unassigned in the reviews must be assigned, including `add_scene`, `parse_json_robust`, `load_state`, `apply_state_updates`, `apply_audit_extras`, `project_base`, `retrieve_relevant_scenes`, `reconcile_scene`, `apply_proposals`, `apply_reconciliation`, `aggregated_feedback_constraints`, `recent_feedback`, `voice_check`, `npc_check`, `knowledge_check`, `deterministic_scene_checks`, and `main`. 1.2 A call graph, with every edge that crosses a proposed module boundary marked. 1.3 The **layer table derived from the real edges**, replacing section 3.1's hypothesis. 1.4 Every cycle found and how it is broken (move the shared piece down; never sideways; no callbacks unless a move is impossible, and then explain why). 1.5 All module-level mutable state and the functions that touch it (this feeds Rule A's guarded-name list). 1.6 Everything that depends on `__file__`, the working directory, or `BASE`. 1.7 The **shim surface**: the exact names that `web_ui.py`, `import_pipeline.py`, `backfill_events.py`, and the tests import from `studio`, including underscore-prefixed names such as `_structure_path`, `_save_structure`, `_nullified_ids`. 1.8 The patch inventory (from 0.6) mapped to each target's future module, with any exemptions and reasons. 1.9 Each module's `__all__`, derived from the map. Underscore-prefixed names used across modules must be included.

**Review checkpoint (mandatory):** the map goes through the EGM review set and to me before Phase 2 starts. This is where the layering is actually decided.

**Exit gate:** every definition has exactly one destination; zero unresolved cycles; any module under 40 lines is merged into a neighbor unless the map justifies it; the shim surface and every `__all__` are listed.

### Phase 2: Extract `core.py` and `llm.py`

2.1 Create `core.py` per section 3.1, with an explicit `__all__`. 2.2 Create `llm.py`, importing `core` and reading `core.CONFIG` through the module (no second load of `config.json`), with an explicit `__all__`. 2.3 In `studio.py`, remove moved code and add explicit named re-exports. 2.4 Apply Rules A and B in the same commit: re-point `studio.BASE`, `studio.llm_call` (and any other guarded names that moved) in tests, in the prompt snapshot script, and in the Phase 0.5 test. 2.5 Run the full gate, including break-the-mock for each moved patch target.

Extra checks: `core.py` imports only the standard library (AST check); `BASE` resolves to the same absolute path as before; `EVENT_LOG_LOCK` has exactly one definition; importing `core`, `llm`, `studio`, and `backfill_events` each first in a fresh interpreter produces the same configuration values.

### Phase 3: Extract the lower layers

For each module in the derived L1 and L2 set (likely `scenes.py`, `skills.py`, `state.py`, then `canon.py`, `structure.py`, `events.py`; order per the real map): one module per commit, with `__all__`, explicit shim re-exports, Rules A and B applied, snapshot script updated, full gate.

### Phase 4: Extract the upper layers, then document

For the remaining modules (likely `analysis.py`, `generation.py`, `hints.py`, `chat.py`, `projects.py`; chat last if it is the most entangled): same procedure.

Then, as the final numbered steps:

- **4.x Add the architecture test.** Promote the import-direction check to a permanent test (`test_architecture.py`).
- **4.y Write `ARCHITECTURE.md`:** the layer diagram, the `import module` convention for guarded names, where shared state lives, and the shim definition. Update the other docs that describe the old structure (`novel_studio_master_plan.md` and similar). **This is a completion gate for Phase 4.**
- **4.z Verify the shim** meets the section 3.4 definition (only re-exports plus `main`, 100 lines or fewer).

**Hard decision point after Phase 4:** stop here. Use the codebase for a while. Phase 5 is optional and treated as a separate decision.

### Phase 5 (optional): Remove the shim and split `web_ui.py`

Importer rewrites (`web_ui.py`, `import_pipeline.py`, `backfill_events.py`, tests) do **not** happen before this phase; they stay on the shim until then.

5.1 **Build the API snapshot first.** Start the server against a temp copy of fixture data, mock `llm_call` globally, and record full status codes and bodies for every GET, and for each POST both a valid input and one invalid input. Run twice and confirm determinism. 5.2 Rewrite importers to use the new modules directly. Confirm nothing outside the repo imports `studio` (per 0.1). Delete the shim. 5.3 Optionally split routes per feature using a plain list of `(method, path, handler)` tuples, preserving the existing first-match-wins order exactly. `GEN_LOCK` stays in `web_ui.py`. 5.4 Gate: API snapshot diff empty.

## 7. Automated gates (after every numbered step)

1. **Tests:** `python -m pytest -q -p no:cov` equals the Phase 0.9 final baseline in per-file counts, with no failures. The slow test is excluded.
2. **Prompt snapshot** diff is empty.
3. **Import direction:** an `ast` script reads the layer table from `REFACTOR_MAP.md` (or a JSON copy) and fails on any upward or sideways import between project modules.
4. **Import smoke:** each project module, plus `web_ui`, `import_pipeline`, and `backfill_events`, imported first in a fresh interpreter (`python -c "import X"`).
5. **Rule A check (generated):** for each guarded name defined in module `M` (from the patch inventory and Phase 1.5), grep the project for `from M import ... name`; every result must be empty. The guarded-name list is generated from the inventory and never hand-edited.
6. **Move purity:** `git diff -M --stat` shows roughly equal additions and deletions for the step; a large imbalance means something was rewritten.
7. **Break-the-mock:** for every patch target moved in this step, run the check from Rule B (with the single named guard exemption). Record the result in the commit message.
8. **Shim surface:** a script asserts `hasattr(studio, name)` for every name in the Phase 1.7 list.
9. **Data and config exclusion:** `git diff --name-only <step-start>` contains nothing under `projects/`, nor `config.json`, `genres.json`, `characters.json`, or skill markdown files.
10. **Lock singleton:** `grep -rn "EVENT_LOG_LOCK = "` returns exactly one line, in `core.py`.
11. **Dependencies:** `git diff` shows no changes to any dependency or requirements file **\[VERIFY whether one exists\]**.
12. **Backup integrity** (end of each phase): the checksum of the external `projects/` backup still matches, and `projects/` itself is unchanged from the start.

## 8. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Mocks silently stop applying (false green) | High | Rules A and B; generated gate 5; break-the-mock |
| Circular imports from cross-feature calls | High | Real call graph; mandatory Phase 1 checkpoint; gates 3 and 4 |
| Two `CONFIG` objects (llm re-reading config) | Medium | `llm.py` uses `core.CONFIG`; Phase 2 checks |
| Prompt text drifts | Medium | Deterministic snapshot, updated per extraction |
| Duplicated shared state (locks, BASE, CONFIG) | Medium | Section 3.1 placement; gate 10; fresh-interpreter imports |
| Import-time side effects change order | Medium | Section 3.2; gate 4 |
| `__all__` omits an underscore name used across modules | Medium | Phase 1.7 and 1.9; gate 8 |
| Agent "improves" code while moving it | High | Rules 3 and 9; gate 6 |
| Rollback damages project data or leaves stray files | Medium | Section 9; gates 9 and 12 |
| Slow test mutates real project data | Medium | Rule 10; Phase 0.2 |
| More modules mean more failure points | Medium | One module per commit; hard stop after Phase 4 |
| Reviewer-reported facts partly wrong | Low-Medium | Phase 0.1 threshold; Phase 1 map |

## 9. Rollback

- Work only on `refactor/modularize`. Tag `pre-refactor` at the start and `refactor-phaseN-done` after each phase.
- Every commit message lists the **files created and modified** in that step.
- To undo a failed step: restore the modified files with `git checkout <last-green-commit> -- <files>` and **delete the files the step created by name**, using that list. Do **not** use `git reset --hard` or `git clean -fdx` at the repo root, which can discard untracked work, snapshots, or tracked project data.
- After any revert, confirm the working tree is clean and rerun the baseline to confirm it matches Phase 0.9.
- The external `projects/` backup, with its recorded checksum, is the last resort.

## 10. Success criteria

- The suite matches the Phase 0.9 baseline in per-file counts with no weakened assertions. The only intended additions relative to the original are the renamed test (0.3) and the fast streaming test (0.5).
- The prompt snapshot is identical before and after.
- The import-direction check is a permanent passing test.
- `studio.py` is a shim by the section 3.4 definition: re-exports plus `main` only, no other definitions, 100 lines or fewer.
- Every moved patch target passed break-the-mock (with the single named guard exemption).
- `EVENT_LOG_LOCK` has exactly one definition.
- `ARCHITECTURE.md` exists and matches the final structure; the old docs no longer describe the old layout.
- Nothing under `projects/` or any config file changed.

## 11. Decisions made and remaining questions

### Already decided in v3

- `main` stays in `studio.py` if about 50 lines or fewer, else moves to `cli.py`.
- The slow test is never a gate; it never touches real project data.
- The prompt and API snapshot scripts are throwaway; the import-direction check becomes permanent (`test_architecture.py`).
- Importer rewrites wait for Phase 5.
- Documentation updates are a completion gate for Phase 4.

### Still open (answered by Phase 0 or by you)

1. Is `projects/` tracked in git, and where is the repo root? (Phase 0.2)
2. Is `backfill_events.py` still used, or only kept working through the shim?
3. Does any dependency or requirements file exist for gate 11?
4. After Phase 4, do you want Phase 5, or is the shim acceptable long-term?

## 12. Execution order for your agent

1. Phase 0 (all steps), stop and report the final baseline table.
2. Phase 1, stop and send `REFACTOR_MAP.md` for review.
3. After approval: Phase 2, then Phase 3, then Phase 4, one numbered step per turn, each ending with the gate result and the file list.
4. After Phase 4: stop. Decide on Phase 5 separately.

## 13. Suggested review prompts (only if you want one more pass)

The most valuable review now is of `REFACTOR_MAP.md`, not this document. If you review v3 itself, limit it to:

- Can any gate pass while the code is broken?
- Can the agent follow section 5 literally, without having to ask a question mid-step?
- Does anything in Phases 0 to 4 contradict itself?
