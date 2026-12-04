# Novel Studio Modularization Plan v2

Target: `products/novel_master/` Status: Draft v2, incorporating the EGM review of v1. Scope: backend only (Phases 0 to 4, optional Phase 5).

## 0. How to read this plan

v1 was written from a file inventory. The EGM review then read the real code and reported many specifics (function names, line numbers, test details). **Those reported specifics have not been independently checked by me.** Phase 0 therefore begins by verifying the review's key claims, and every item marked **\[VERIFY\]** must be confirmed against the code before it is acted on. If the code disagrees with this plan, stop and report; the code wins.

## 1. Goals, non-goals, scope

### Goals

1. Replace the god module `studio.py` with cohesive modules on a layered dependency structure.
2. Keep behavior identical. This is a pure refactor.
3. Make every step verifiable and reversible without risking project data.

### Non-goals

- No new features, no renames, no cleanups while moving code.
- No plugin or registry system.
- No new third-party dependencies.
- No prompt text changes.
- No changes to `projects/`, skill markdown, `config.json`, `genres.json`, `characters.json`.

### Scope decisions from the review

| Item | Decision |
| --- | --- |
| Phases 0 to 4 (backend extraction) | In scope |
| Phase 5 (split `web_ui.py` routes) | Optional, only after Phase 4 is stable; needs its own API snapshot first |
| Frontend split (`index.html`) | **Out of scope.** No frontend tests exist. Revisit separately; a CSS-only extraction is the safest first step if ever done |
| Splitting test files | Out of scope |
| "No file over N lines" target | Dropped. Replaced by "no god module remains" |

## 2. Current state

From your agent's inventory: `studio.py` 2171 lines, `web_ui.py` 840, `index.html` 2304, `import_pipeline.py` 158. The review reports `studio.py` as about 2400 lines. **\[VERIFY\]** with `wc -l`; use the real number.

Reported by the review, to be verified in Phase 0:

- No `__all__` anywhere in `products/novel_master/`.
- Tests use `monkeypatch.setattr(studio, ...)` on `BASE`, `llm_call`, and `canon_context`.
- `llm_call()` uses `httpx`; `load_dotenv` runs at import time.
- Module-level state: `BASE = Path(__file__).parent`, `CONFIG`, `API_KEY`, `BASE_URL`, `EVENT_LOG_LOCK`.
- `web_ui.py` routes with an `if/elif` chain, first match wins, and holds its own `GEN_LOCK`.
- `pytest.ini` has `addopts = -m "not slow"`, which would explain the 1 deselected test (`test_generate_one_stream`, which would hit a real LLM).
- `test_clear_chat_removes_file` is defined twice in `test_chat.py`, so Python keeps only the second.
- No Python import of `studio` from outside `products/novel_master/`; internal importers are `web_ui.py`, `import_pipeline.py`, `backfill_events.py`.

Still unexplained: 47 + 15 + 4 + 2 already equals 68, which leaves nothing for the two adversarial files. Phase 0 must resolve this.

## 3. Target architecture

### 3.1 Layering rules

Imports point **downward only**. Same-layer imports are forbidden. If two modules at the same layer need to share something, move it down a layer. If that is not possible, **stop and report**.

The layer assignments below are a **starting hypothesis**. The review found real edges that change the shape, and Phase 1 will replace this table with one derived from the actual call graph.

```
L0  core.py      paths, BASE, CONFIG, locks, plain helpers (stdlib only)
L0  llm.py       llm_call(), API_KEY, BASE_URL, httpx, load_dotenv (third-party allowed here only)
L1  scenes.py    scene file IO: add/delete/load scenes   [VERIFY]
L1  canon.py     canon_context() and helpers
L1  skills.py    skills loading, save_skill
L2  structure.py parts/chapters/scenes index (needs scenes.py for delete_scene)
L2  events.py    event log, state rebuild (uses EVENT_LOG_LOCK from core)
L3  analysis.py  metrics, analysis prompt, normalize, checks
L3  generation.py showrunner/auditor/reconciler prompts, reconciliation, branches [VERIFY]
L3  hints.py     hint ledger
L4  chat.py      chat functions (needs skills for chat_context)
L4  projects.py  create_project, create_style_from_samples (needs skills)
L5  import_pipeline.py
L6  web_ui.py
```

Edges the review reported, which force this shape **\[VERIFY each\]**:

- `chat_context()` calls `skills_prompt_block()`, so skills sits below chat.
- `create_project()` calls `create_style_from_samples()`, which calls `save_skill()`, so skills sits below projects.
- `delete_part()` and `delete_chapter()` call `delete_scene()`, so scene IO sits below structure.

### 3.2 Module-level state placement (reported unplaced in v1)

| State | Home | Reason |
| --- | --- | --- |
| `BASE`, `kb_path()`, `project_base()`, `_projects_dir()`, `_active_project_file()` | `core.py` | Everything path-related roots in `BASE`; tests patch it |
| `CONFIG` | `core.py` | Import-time load |
| `EVENT_LOG_LOCK` | `core.py` | Used by several features; must remain **one object** |
| `API_KEY`, `BASE_URL`, `llm_call()`, `httpx`, `load_dotenv` | `llm.py` | Keeps `core.py` stdlib-only |
| `GEN_LOCK` | stays in `web_ui.py` | Only the server uses it |

**Import-time side effects:** `load_dotenv` and `CONFIG` load run when the module is first imported. Moving them changes when and from where they run. Test: import each module first in a fresh interpreter and confirm the same configuration values.

**Path rule:** all new modules stay in the same directory as `studio.py`. No subdirectories during this refactor, because `BASE = Path(__file__).parent` would resolve differently.

### 3.3 Unassigned functions (reported by the review)

The following had no home in v1 and must be assigned during Phase 1 **\[VERIFY names and line numbers\]**:

- Prompts and checks: `showrunner_prompt`, `auditor_prompt`, `reconciler_prompt`, `voice_check`, `npc_check`, `knowledge_check`, `deterministic_scene_checks`
- State and events: `apply_audit_extras`, the event-log functions (`next_event_id`, `append_event`, `rebuild_state_from_events`), reconciliation functions, branch helpers
- Projects: `create_project`, `project_base`, `create_style_from_samples`, `aggregated_feedback_constraints`
- Scene IO: `add_scene`, `reconcile_scene`, `apply_proposals`, `apply_reconciliation`, `retrieve_relevant_scenes`
- Entry point: `main`

Anything still unassigned at the end of Phase 1 blocks Phase 2.

## 4. The two mechanical rules that prevent false greens

These come first because the most dangerous failure mode in this refactor is **tests passing while the code is broken**.

### Rule A: use `import core`, never `from core import X`

For any name that tests patch or that is module-level mutable state (`BASE`, `CONFIG`, `llm_call`, `canon_context`, locks), consuming modules must reference it through the module:

```python
import core, llm
...
llm.llm_call(...)
core.BASE
```

`from llm import llm_call` copies a reference at import time. A later `monkeypatch.setattr(llm, "llm_call", fake)` then replaces the attribute on the `llm` module but not the copy held by the consumer, so the test runs the real function (or the mock never takes effect) while still appearing to pass or fail for the wrong reason. Plain functions that no test patches and no code mutates may use `from x import y`, but the safe default is `import x`.

### Rule B: patch targets move in the same step as the code

When a patched name moves, update every `monkeypatch.setattr(studio, "name", ...)` for that name **in the same commit**, pointing to the module that now defines it and is looked up at call time. Do not leave this for a later phase. The shim keeps old imports working but does **not** keep patches working.

Verification for each moved patched name: temporarily break the mock (make it raise) and confirm the relevant test fails. A test that still passes with a broken mock is not testing the mock.

## 5. Rules for the executing agent

Place these at the top of the task prompt.

1. **Follow Rules A and B in section 4.**
2. **One numbered step per commit.** After each step: run the gate, commit if green, then stop and report. Do not start the next step in the same turn unless told to.
3. **Move, don't rewrite.** Function bodies must be unchanged. Verify with: `git diff -M --stat` and a review of the diff that shows each moved function as a pure move. Changes allowed in moved code: import lines and `module.` qualifiers for Rule A. Nothing else.
4. **No sideways or upward imports.** If a step seems to need one, **stop and report** with the function names and the call chain. Do not improvise a workaround and do not wait for an answer in the middle of a step; the report is the stopping point.
5. **Prompts are frozen.** Prompt strings must remain byte-identical (checked by the prompt snapshot).
6. **No touching data or config files.** Never modify `projects/`, `skills/` markdown, `config.json`, `genres.json`, or `characters.json`.
7. **No new dependencies.**
8. **If a gate fails, revert the step.** Revert only the files touched by that step (see section 9). Do not fix forward through a red suite.
9. **If the code disagrees with this plan, stop and report.**
10. **Bugs found while moving code go in `REFACTOR_NOTES.md`.** Do not fix them.

## 6. Phases

### Phase 0: Verify, protect, baseline

**0.1 Verify the review.** Spot-check these claims and record yes/no with evidence in `REFACTOR_NOTES.md`:

- `wc -l studio.py` (real line count)
- `pytest.ini` contains `addopts = -m "not slow"`
- `test_clear_chat_removes_file` is defined twice in `test_chat.py`
- `grep -rn "__all__" .` returns nothing
- `llm_call` uses `httpx`; `load_dotenv` is called at import
- `grep -rn "import studio\|from studio" ..` across the whole repo (not only this directory)

If several of these fail, the review is unreliable. Stop and revisit before continuing.

**0.2 Git and data safety.**

- Confirm where the git root is (the review says the repo root is above `products/novel_master/`) and whether `projects/` is tracked.
- Copy `projects/` to a backup **outside the repository**.
- Create branch `refactor/modularize`. Tag the starting commit `pre-refactor`.

**0.3 Fix the shadowed test.** Rename one of the two `test_clear_chat_removes_file` functions so both run. Confirm both pass. If the second one fails, that is a real finding: record it, do not fix the code, and decide with me before proceeding.

**0.4 Record the baseline.** Run and record counts for:

- `python -m pytest -q -p no:cov` (default run)
- `python -m pytest -q -p no:cov -m slow` (slow tests; expect the real-LLM test; note whether it needs a key or network and whether it is safe to run)
- Each adversarial file run explicitly

Explain the 47 + 15 + 4 + 2 = 68 discrepancy. The final baseline is a single table of file, count, pass/fail.

**0.5 Add a fast test for `generate_one_stream`.** Mock `llm_call` and assert the stream behaves as before. It exists to cover the one path currently excluded from the gate. Treat this as a characterization test: it records current behavior, even if that behavior looks odd.

**0.6 Patch inventory.** List every `monkeypatch.setattr` and `unittest.mock.patch` target in all test files, with file and line. This is the Rule B worklist.

**0.7 Deterministic prompt snapshot.**

- Cover all five builders: `showrunner_prompt`, `auditor_prompt`, `analysis_prompt`, `reconciler_prompt`, `chat_prompt` **\[VERIFY names\]**.
- The builders are not pure: the review reports `showrunner_prompt` reads `genres.json` and `chat_prompt` reads disk for a stale-check hash. The snapshot script must pin `BASE` to a temp copy of fixture data and mock `kb_path` and `sha256_file` so the output is stable.
- Save hashes of the outputs (plus the full strings in a separate file for diffing) to `refactor_snapshots/`. Run twice and confirm identical output before relying on it.

**0.8 Route inventory only.** List every route in `web_ui.py` (method, path, order). No API snapshot yet; that moves to Phase 5.

**Exit gate:** review claims verified; backup made; baseline table written; duplicate test fixed; the slow test and adversarial files explained; prompt snapshot stable across two runs.

### Phase 1: Dependency map (read-only)

No code changes. Produce `REFACTOR_MAP.md` containing:

1.1 Every top-level function, class, constant, and global in `studio.py` with line range and **one** destination module. 1.2 A call graph. Mark every edge that crosses a proposed module boundary. 1.3 The **layer table derived from the real edges**, replacing section 3.1's hypothesis. 1.4 A list of every cross-boundary cycle and how it is broken (move the shared piece down, never sideways). 1.5 All module-level mutable state and which functions touch it. 1.6 Everything that depends on `__file__`, the working directory, or `BASE`. 1.7 The exact names that `web_ui.py`, `import_pipeline.py`, `backfill_events.py`, and the tests import from `studio` (this is the shim surface). 1.8 The completed Rule B worklist from 0.6, with each patch target mapped to its future module.

**Review checkpoint:** the map goes through the EGM review set and me before Phase 2 starts.

**Exit gate:** every definition has exactly one destination; zero unresolved cycles; no module has fewer than about 60 lines unless it is a deliberate leaf (merge tiny modules into neighbors).

### Phase 2: Extract `core.py` and `llm.py`

2.1 Create `core.py` per section 3.2 with an explicit `__all__`. 2.2 Create `llm.py` per section 3.2 with an explicit `__all__`. 2.3 In `studio.py`, remove the moved code and add **explicit named re-exports** (not `import *`) for each moved name. 2.4 Apply Rules A and B: update `monkeypatch.setattr(studio, "BASE" ...)` and `studio.llm_call` targets to the new modules in this commit. 2.5 Run the gate, including the break-the-mock check for each moved patch target.

**Extra checks for this phase**

- `core.py` imports only the standard library (AST check).
- `BASE` resolves to the same absolute path as before.
- `EVENT_LOG_LOCK` exists exactly once (`grep` for its definition).
- Import `core`, `llm`, and `studio` each first in a fresh interpreter; configuration values match.

### Phase 3: Extract low-layer features

For each module in the derived L1 and L2 set (likely `scenes.py`, `canon.py`, `skills.py`, then `structure.py`, `events.py`; order per the real call graph):

- Move code, add `__all__`, add explicit re-exports in the shim, apply Rules A and B, run the full gate, commit.
- One module per commit.

### Phase 4: Extract high-layer features

For the remaining modules (likely `analysis.py`, `generation.py`, `hints.py`, `chat.py`, `projects.py`; order per the real call graph, chat last if it is the most entangled):

- Same procedure as Phase 3.
- After the last extraction, `studio.py` should contain only the shim (re-exports) and possibly `main`.

**Decision point after Phase 4:** stop here and use the codebase for a while. Phases 5 and onward are optional.

### Phase 5 (optional): Remove the shim and split `web_ui.py`

Only start after Phase 4 has been stable in daily use.

5.1 **Build the API snapshot first.** Start the server against a temp copy of fixture data. Mock `llm_call` globally. Record full status codes and bodies for every GET, and for each POST both a valid input and one invalid input. Run twice and confirm determinism. 5.2 Update importers (`web_ui.py`, `import_pipeline.py`, `backfill_events.py`, tests) to import from the new modules directly. Confirm nothing outside the repo imports `studio` (per 0.1). Delete the shim. 5.3 Optionally split routes into per-feature files, using **a plain list of `(method, path, handler)` tuples** and **preserving the existing first-match-wins order exactly**. Extract shared HTTP helpers. `GEN_LOCK` stays in `web_ui.py`. 5.4 Gate: API snapshot diff empty.

## 7. Automated gates (run after every numbered step)

1. `python -m pytest -q -p no:cov` equals the Phase 0 baseline, same counts. The slow-marked test is run explicitly at the end of each phase if safe.
2. Prompt snapshot diff is empty.
3. **Import-direction check:** an `ast`-based script that reads the layer table from `REFACTOR_MAP.md` (or a small JSON copy of it) and fails on any upward or sideways import between project modules.
4. **Import smoke test:** import every module individually as the first import in a fresh interpreter (`python -c "import X"` for each). This catches order-dependent circular imports.
5. **Rule A check:** `grep` for `from core import` and `from llm import` for any patched or mutable name; the result must be empty.
6. **Move-purity check:** `git diff -M --stat` shows roughly equal additions and deletions. Large imbalance means rewriting happened; investigate before continuing.
7. **Break-the-mock check** for any patch target moved in this step (section 4, Rule B).

## 8. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Mocks silently stop applying (false green) | High | Rules A and B; break-the-mock check |
| Circular imports from cross-feature calls | High | Real call graph; layer table; smoke test; stop-and-report |
| Prompt text drifts | Medium | Deterministic prompt snapshot |
| Duplicated or relocated shared state (locks, BASE, CONFIG) | Medium | Section 3.2 placement; single-definition grep; fresh-interpreter import tests |
| Import-time side effects run in a different order | Medium | Fresh-interpreter import tests per module |
| Path resolution changes after moving files | Medium | All modules stay in the same directory; `BASE` test |
| Review claims partly hallucinated | Unknown | Phase 0.1 verification |
| Agent "improves" code while moving it | High | Rules 3 and 10; move-purity check |
| `git` rollback damages project data | Medium | Backup outside repo; file-scoped revert (section 9) |
| Streaming generation path ungated | Known | Fast mocked test added in 0.5 |

## 9. Rollback

- Work only on `refactor/modularize`. Tag `pre-refactor` at the start and `refactor-phaseN-done` after each phase.
- To undo a failed step, **revert only the files that step touched**: `git checkout <last-green-commit> -- <those files>`, and delete newly created module files by name. Do **not** use `git reset --hard` or `git clean -fdx` at the repo root, because that can discard untracked work, snapshots, or tracked project data.
- If `projects/` is tracked, confirm in 0.2 that no refactor command can reach it. The external backup is the last resort.
- After any revert, rerun the baseline to confirm the tree matches it.

## 10. Success criteria

- Test suite equals the Phase 0 baseline in count and results, with no weakened assertions (the renamed duplicate and the new mocked streaming test are the only intended additions).
- Prompt snapshot identical before and after.
- Import-direction check exists as a permanent test and passes.
- No god module remains: `studio.py` is either gone or a thin documented shim.
- Mocked tests demonstrably still exercise the code they mock (break-the-mock check).
- `ARCHITECTURE.md` describes the final layers, the `import core` convention, and where shared state lives. Update the other docs that describe the old structure.

## 11. Open questions for the user

1. Is `projects/` tracked in git, and where is the repo root? (Phase 0.2 answers this.)
2. Does the slow-marked test need an API key or network, and is it safe to run?
3. Are any of the reviewer-reported facts wrong? (Phase 0.1 answers this.)
4. Is `backfill_events.py` still used, or can it be left untouched beyond its imports?
5. After Phase 4, do you want Phase 5, or is a thin `studio.py` shim acceptable long-term?

## 12. Suggested review prompts for the EGM skill set

- **Verification review:** did Phase 0.1 cover the claims the plan depends on most?
- **Layer review:** once `REFACTOR_MAP.md` exists, are there remaining sideways edges or modules that are too small or too large?
- **Test-validity review:** can any gate pass while code is broken? Pay special attention to Rule A and the break-the-mock check.
- **Instruction review:** can a coding agent follow section 5 literally, without having to ask a question mid-step?
- **Scope review:** is anything still here that Phases 0 to 4 do not need?
