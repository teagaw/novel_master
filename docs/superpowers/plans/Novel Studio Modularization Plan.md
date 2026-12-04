# Novel Studio Modularization Plan

Target: `products/novel_master/` (Novel Studio) Status: Draft v1, for review by the EGM skill set

## 0. How to read this plan

This plan was written from a **file inventory and your descriptions only**. The source code has not been seen. Every function name below comes from that inventory (`kb_path()`, `llm_call()`, `canon_context()`, and so on). Anything marked **\[VERIFY\]** is an assumption the agent must check against the real code before acting on it. If reality contradicts this plan, reality wins and the plan gets revised.

## 1. Goals and non-goals

### Goals

1. Break `studio.py` (2171 lines) into cohesive modules, one per feature area, on top of a small dependency-free core.
2. Split `web_ui.py` (840 lines) routes by feature so each feature owns its logic and its endpoints.
3. Split `index.html` (2304 lines) into per-panel CSS and JS files, with no build step.
4. Keep behavior identical. This is a pure refactor.
5. Make every step reversible and verifiable.

### Non-goals

- No new features.
- No plugin or registry system. Plain modules with explicit imports.
- No framework migration (no Flask, FastAPI, React, or bundler).
- No changes to data formats, project folder layout, skill files, or `kb/` contents.
- No prompt rewrites. Analysis and chat prompts must stay byte-identical unless a step explicitly says otherwise.

## 2. Current state (from the inventory)

| File | Lines | Role |
| --- | --- | --- |
| `studio.py` | 2171 | Config, `kb_path()`, `llm_call()`, `canon_context()`, deterministic analysis metrics, analysis prompt + normalize, chat functions (load/append/clear/context/prompt/split), skills loading, hint ledger, parts/chapters/scenes structure index, more |
| `web_ui.py` | 840 | stdlib `ThreadingHTTPServer` on port 8765; all API endpoints; reads `index.html` from disk on every request |
| `index.html` | 2304 | Whole frontend: Home view and Studio view, all CSS and JS inline |
| `import_pipeline.py` | 158 | `import_novel()`, `analyze_novel()`, `improve_scene()` |
| Tests | \~1060 | `test_studio.py` (47 tests), `test_chat.py` (15), `test_analysis_context.py` (4), `test_fail_safes.py` (2), plus `test_adversarial.py` and `test_adversarial_novels.py` |

Reported baseline: `python -m pytest -q -p no:cov` gives 68 passed, 1 deselected.

**Known discrepancy \[VERIFY\]:** 47 + 15 + 4 + 2 = 68, which leaves out the two adversarial files (about 390 lines). Phase 0 must find out why. They may be the deselected test, may need a flag or API key, or may be counted inside another file.

Stated architecture: `studio.py` is the dependency root and imports no feature modules. `web_ui.py` is the composition root. The backend is pure Python stdlib. Only free-tier models are used, with a single model per role and no fallback list.

## 3. Target architecture

### 3.1 Layering rules

Imports may only point **downward**.

```
Layer 4  web_ui.py (server entry) + routes_*.py (per-feature endpoints)
Layer 3  import_pipeline.py (orchestration across features)
Layer 2  analysis.py  chat.py  skills.py  hints.py  structure.py
Layer 1  canon.py
Layer 0  core.py   (config, paths, llm_call, shared helpers)
```

- Layer 0 imports only the standard library.
- A module may import from lower layers freely.
- **Same-layer imports are forbidden by default.** If two Layer-2 modules need to share something, move it down a layer. Do not import sideways.
- Nothing imports upward, ever.

### 3.2 Proposed module map **\[VERIFY against real code\]**

| New module | Takes from `studio.py` | Layer |
| --- | --- | --- |
| `core.py` | `kb_path()`, config loading, `llm_call()`, tiny shared helpers (JSON read/write, atomic write if present) | 0 |
| `canon.py` | `canon_context()` and its direct helpers | 1 |
| `analysis.py` | deterministic metrics, analysis prompt, normalize | 2 |
| `chat.py` | load/append/clear/context/prompt/split | 2 |
| `skills.py` | skills loading | 2 |
| `hints.py` | hint ledger | 2 |
| `structure.py` | parts/chapters/scenes index | 2 |

Unknowns that will change this map:

- The inventory says "and more." Phase 1 must list **everything** in `studio.py`, because unlisted functions need a home too.
- Some functions may be shared across features (for example scene loading is likely used by chat, analysis, and hints). Those belong in `core.py` or a new `scenes_io.py` at Layer 0 or 1, not in a feature module.
- If a "feature" ends up under about 60 lines, merge it into its nearest neighbor. Fragmentation for symmetry is a failure mode.

### 3.3 Backward-compat shim

`studio.py` stays during the migration as a re-export shim:

```python
# studio.py (temporary)
from core import *
from canon import *
# ...one line per extracted module
```

**\[VERIFY\]** whether `import *` respects the real public surface. If modules have no `__all__`, underscore-prefixed names will not re-export, and tests or `web_ui.py` that use them will break. In that case, use explicit named re-exports instead of `import *`.

The shim lets the existing tests and `web_ui.py` keep working unchanged while code moves. It is removed in Phase 6.

## 4. Rules for the executing agent

These go at the top of the agent's task prompt.

1. **One step at a time.** Complete a step, run the gate, commit, then stop and report. Never batch phases.
2. **No behavior changes.** Move code, fix imports, nothing else. No renames, no cleanups, no "while I'm here" edits. If a bug is spotted, write it in `REFACTOR_NOTES.md` and leave it alone.
3. **Move, don't rewrite.** Moved function bodies must be identical. Verify with a diff.
4. **No sideways imports** between same-layer modules. Ask first.
5. **No new dependencies.** Standard library only.
6. **Prompts are frozen.** Prompt strings must stay byte-identical. Verify with a snapshot (see Phase 0).
7. **No touching data.** Do not modify anything under `projects/`, skills markdown, `config.json`, `genres.json`, or `characters.json`.
8. **If a gate fails, revert the step.** Do not fix forward through a red test suite.
9. **If reality disagrees with this plan, stop and report.** Do not improvise.
10. **Commit after every green step**, using the message format in section 8.

## 5. Phases

Each phase has: purpose, steps, and an exit gate. A phase is not done until its gate passes.

### Phase 0: Safety net and baseline

**Purpose:** Know exactly what "working" means before touching anything.

**Steps** 0.1 Confirm the project is in git. If not, run `git init` and commit the current state as the baseline. Create branch `refactor/modularize`. **\[VERIFY\]** whether a repo exists. The inventory does not say. 0.2 Run the full suite and record the result: `python -m pytest -q -p no:cov`. Record pass, fail, and deselected counts. 0.3 Explain the "1 deselected" test. Find the reason (marker, config, or a `-k` filter) and record it. 0.4 Run the two adversarial files explicitly. Record whether they pass, need an API key, hit the network, or are already part of the 68. Update the baseline number accordingly. 0.5 Check whether any test calls a live LLM. Since the project uses free-tier models, tests that need a key or network are a flakiness risk. List them and mark which are safe as gates. 0.6 **Prompt snapshot.** Write a small script that imports the analysis prompt builder, chat prompt builder, and any other prompt-producing function, runs each with fixed fake inputs, and saves the output strings to `refactor_snapshots/prompts_before.json`. After each phase, regenerate and diff. This catches silent prompt drift, which unit tests often miss. **\[VERIFY\]** function names; the inventory only says "analysis prompt" and "chat prompt" exist. 0.7 **API snapshot.** Start the server on a temp copy of `projects/default/`. Record the response of every GET endpoint (status code and body) to `refactor_snapshots/api_before.json`. For POST endpoints, record at least status codes for a known-good and a known-bad input, using mocked or disabled LLM calls. Never hit a real LLM for snapshots. 0.8 **Route inventory.** List every route in `web_ui.py` with method and path. This becomes the checklist for Phase 5.

**Exit gate:** baseline numbers written to `REFACTOR_NOTES.md`; snapshots committed; the deselected test and adversarial tests are explained.

### Phase 1: Inventory and dependency map (read-only)

**Purpose:** Replace guesses with facts. No code changes.

**Steps** 1.1 List every top-level function, class, constant, and global in `studio.py` with line ranges. 1.2 Build a call graph: for each function, which other `studio.py` functions and globals it uses. 1.3 Mark each item with its proposed destination module from section 3.2. 1.4 **Find cross-feature calls.** These are the circular-import risks. For example: does chat call analysis? Does hints call structure? Does analysis call chat? Each one must be resolved by moving the shared piece down a layer. 1.5 Find module-level mutable state (caches, locks, globals). With `ThreadingHTTPServer`, shared state matters. State that moves between modules must keep a single instance. **\[VERIFY\]** whether any exists. 1.6 Find every place that reads `kb_path()` or relies on the working directory or `__file__` for path resolution. Moving code between files can change relative paths. 1.7 Check what `test_*.py` and `web_ui.py` import from `studio`. Output the exact list of names. This is the shim's required surface. 1.8 Check whether tests use `monkeypatch` or `unittest.mock.patch` on `studio.something`. **Patching is the classic refactor trap:** if a function moves to `chat.py` but a test patches `studio.llm_call`, the patch no longer affects the code that now lives in `chat.py`, and the test may pass or fail for the wrong reason. List every patch target.

**Output:** `REFACTOR_MAP.md` with the call graph, the final module map, the cross-feature call list, and the patch-target list. **The user and the EGM skill set review this map before Phase 2 starts.**

**Exit gate:** every function in `studio.py` has exactly one assigned destination; zero unresolved cross-feature calls.

### Phase 2: Extract `core.py`

**Steps** 2.1 Create `core.py` with `kb_path()`, config loading, `llm_call()`, and the shared helpers from the map. 2.2 In `studio.py`, delete the moved definitions and add the re-export. 2.3 Fix any patch targets so tests that patch `studio.llm_call` now patch where the name is looked up (**\[VERIFY\]**; see the patching note in 1.8). 2.4 Run the gate.

**Exit gate:** full suite matches baseline; prompt snapshot diff empty; API snapshot diff empty; `core.py` imports only the standard library (check with a one-line AST or grep test).

### Phase 3: Extract the canon layer

**Steps** 3.1 Move `canon_context()` and its helpers to `canon.py`. 3.2 Re-export from the shim. 3.3 Gate.

**Exit gate:** same as Phase 2, plus `canon.py` imports only `core`.

### Phase 4: Extract features, one per sub-step

Recommended order, from least to most entangled **\[VERIFY with the call graph\]**:

| Step | Module | Why this position |
| --- | --- | --- |
| 4.1 | `skills.py` | Likely self-contained file loading |
| 4.2 | `hints.py` | Ledger logic, probably light dependencies |
| 4.3 | `structure.py` | Index over parts, chapters, scenes; others may depend on it |
| 4.4 | `analysis.py` | Metrics, prompt, normalize; depends on core and canon |
| 4.5 | `chat.py` | Likely the most entangled, so last |

For each sub-step:

1. Move the code. Bodies stay identical.
2. Add the re-export to the shim.
3. Update `import_pipeline.py` or other direct importers only if the call graph shows they need it; otherwise the shim covers them.
4. Run the full gate.
5. Commit.

**Exit gate (per sub-step):** suite matches baseline, both snapshot diffs empty, and the import-direction check passes (see section 6).

### Phase 5: Split `web_ui.py`

**Purpose:** Each feature owns its endpoints.

**Design constraint:** The server is a stdlib `http.server` handler, so there is no router decorator system. Do not invent a framework. A simple pattern is a route table: each `routes_<feature>.py` exposes a list or dict of `(method, path_pattern) -> handler`, and `web_ui.py` merges those tables and dispatches. **\[VERIFY\]** how routing works today; if it is an `if/elif` chain on `self.path`, the migration is mechanical but order-sensitive (first match wins), so route precedence must be preserved exactly.

**Steps** 5.1 Extract shared HTTP helpers (JSON response, error response, body parsing) to `http_utils.py`. 5.2 Extract routes feature by feature in the same order as Phase 4. After each one, run the API snapshot diff. 5.3 Leave `web_ui.py` with: server setup, port 8765, the route table merge, the `index.html` serving, and the entry point. 5.4 Check threading: handlers run under `ThreadingHTTPServer`, so any shared state touched by moved handlers must keep the same locking behavior.

**Exit gate:** every route from the 0.8 inventory still responds identically; the API snapshot diff is empty; the server starts and the UI loads manually.

### Phase 6: Remove the shim

**Steps** 6.1 Change `web_ui.py`, `import_pipeline.py`, and the tests to import from the new modules directly. 6.2 Re-point any patch targets to the new locations. 6.3 Delete `studio.py`, or reduce it to a documented compatibility stub if anything outside the repo imports it. **\[VERIFY\]** by searching the whole `products/` tree. 6.4 Gate.

**Exit gate:** nothing imports `studio`; suite matches baseline; both snapshot diffs empty.

### Phase 7: Frontend split (separate from the backend work)

**Why this is separate and later:** there are no frontend tests. Everything in this phase is verified manually, so it carries more risk per step and should not share a pass with the backend.

**Steps** 7.1 **Add a static file route** to the server, serving a `static/` directory. It must block path traversal (resolve the path and confirm it stays inside `static/`) and set correct content types for `.js` and `.css`. Add tests for traversal attempts, including `..`, encoded `..`, and absolute paths. This is new code, so it is the only place in the plan where new tests are written. 7.2 Before moving any code, write the **manual UI checklist** (section 7) and run it against the current single file to confirm the baseline works. 7.3 Extract CSS first, as one `studio.css`. Verify the visuals. 7.4 Extract JS panel by panel. Candidate files **\[VERIFY against the real JS\]**: `app.js` (bootstrap, view switching), `api.js` (fetch helpers), `editor.js`, `analysis_panel.js`, `chat_panel.js`, `structure_tree.js`, `hints_panel.js`, `skills_panel.js`, `home.js`. 7.5 **Scripts share global scope** if loaded with plain `<script>` tags, so load order matters and name collisions are silent. Alternative: ES modules (`<script type="module">`) with explicit imports, which are safer but make inline `onclick="..."` handlers stop working because module scope is not global. **\[VERIFY\]** how the current HTML wires events. Pick one approach and apply it consistently. Do not mix. 7.6 After each extraction: reload with the browser dev console open, run the checklist for that panel, and confirm zero console errors. 7.7 Keep "read from disk per request, no cache" behavior for development, and confirm static files are not cached stale during development.

**Exit gate:** full manual checklist passes; the console is clean; the static traversal tests pass.

### Phase 8: Tests and documentation

8.1 Optionally split `test_studio.py` (507 lines) to mirror the modules (`test_core.py`, `test_skills.py`, and so on). This is optional and low priority; do not do it if it adds risk. 8.2 Update `novel_studio_master_plan.md` and the other docs so the architecture sections match reality. Docs are described as context for Claude AI, so stale docs will mislead future agent sessions. Add a short `ARCHITECTURE.md` with the layer diagram and import rules. 8.3 Add the import-direction check (section 6) as a permanent test, so the layering cannot rot.

## 6. Automated gates

Run after every step:

1. `python -m pytest -q -p no:cov` equals the Phase 0 baseline (same counts).
2. Prompt snapshot diff is empty.
3. API snapshot diff is empty (from Phase 5 on; earlier phases also run it if the server is unaffected, since it is cheap).
4. **Import-direction check:** a small script that parses every module with `ast`, collects its imports of project modules, and fails if any import points upward or sideways within a layer. The layer table is the single source of truth.
5. **Import smoke test:** `python -c "import core, canon, analysis, chat, skills, hints, structure, import_pipeline, web_ui"` in a fresh interpreter. This catches circular imports that only appear on certain import orders. Also run each module as the first import individually, since circular failures often depend on which module loads first.
6. `git diff --stat` sanity check: a pure move should show roughly equal deletions and additions. A big imbalance means something was rewritten.

## 7. Manual UI checklist (Phase 7 gate)

Run with the server on port 8765 and dev tools open. Items are drawn from the inventory's description of the UI; **\[VERIFY\]** each against the real interface.

- Home view loads; Continue, Start New, and Improve are all visible and work.
- Start New creates a project with genres from `genres.json`.
- Open a project; the Studio view loads without console errors.
- Structure tree renders parts, chapters, and scenes; selecting a scene loads it in the editor.
- Editing and saving a scene persists after a reload.
- Analysis panel: run analysis on a scene (with a mocked or free-tier LLM) and confirm the panel renders results.
- Chat sidebar: load existing history, send a message, clear history.
- Hints: list renders; any action on a hint works.
- Skills: list renders from `projects/default/skills/`.
- Import flow: import a small text, confirm scenes appear.
- Improve flow: standalone analysis plus apply-plan.
- Delete flow works and asks for confirmation if it did before.
- Reload mid-session; state restores as before.

## 8. Git and rollback

- One branch: `refactor/modularize`. Never work on the main branch.
- Commit message format: `refactor(phaseN.step): <what moved> [gate: pass]`.
- Tag the baseline `pre-refactor` and tag each completed phase `refactor-phaseN-done`.
- Rollback is `git reset --hard <last green tag>`. If a step fails its gate and a quick look does not reveal an obvious import slip, revert rather than debug in place.
- Backup `projects/` before starting. The refactor must not touch it, but one copy costs nothing.

## 9. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Circular imports from cross-feature calls | High | Medium | Phase 1 call graph; layering rules; import smoke test |
| Mock/patch targets silently stop working | High | High (false greens) | Phase 1.8 patch inventory; re-point patches per step |
| Prompt text drifts during moves | Medium | High (quality regression invisible to tests) | Prompt snapshot diff |
| Path resolution changes after moving files | Medium | High | Phase 1.6; test `kb_path()` from different working directories |
| Shared mutable state duplicated across modules | Low-Medium | High | Phase 1.5 inventory |
| Route precedence changes in `web_ui.py` | Medium | Medium | Route inventory; API snapshot diff |
| Frontend breaks with no automated detection | High | Medium | Phase 7 separated; manual checklist; console check |
| Global-scope collisions across split JS files | Medium | Medium | Pick one loading model; consistent naming |
| Adversarial tests not in the baseline | Unknown | Medium | Phase 0.4 |
| Agent "improves" code while moving it | High | High | Rules 2 and 3; `git diff --stat` check |
| Scope creep into features | Medium | Medium | Non-goals list |
| Static route introduces a path traversal hole | Low | High | Traversal tests in 7.1 |

## 10. Success criteria

- No file over about 600 lines, as a soft target and not a hard rule. A cohesive 700-line module beats a forced split.
- Test suite equals or exceeds baseline, with no weakened assertions.
- All snapshots identical before and after.
- The import-direction check exists as a permanent test and passes.
- Manual UI checklist passes in full.
- A new feature can be added by creating one module plus one routes file, without editing a god file.

## 11. Open questions for the user

1. Is the project under git today?
2. Do the adversarial tests run in the normal suite? Do any need an API key or network access?
3. Do tests mock `llm_call`, or do any hit a real free-tier model?
4. How does `web_ui.py` route requests (an `if/elif` chain, a dict, or something else)?
5. Does the frontend use inline `onclick` attributes, or `addEventListener`? This decides plain scripts versus ES modules.
6. Is anything outside `products/novel_master/` importing `studio`?

## 12. Review prompts for the EGM skill set

Suggested focus areas for the reviewing sub-agents:

- **Dependency review:** are the layers right, and are there cross-feature calls this plan missed?
- **Test-validity review:** will the gates catch real regressions, or can they pass falsely (especially around patching and prompts)?
- **Risk review:** which phase is most likely to fail, and is its rollback adequate?
- **Agent-instruction review:** are the rules in section 4 unambiguous enough for an agent to follow without drifting?
- **Scope review:** is anything here unnecessary for the stated goal?

## 13. Suggested phase order and rough effort

Effort is a rough guess, not a measurement; the real numbers depend on how entangled the code is.

| Phase | Relative effort | Risk |
| --- | --- | --- |
| 0 Baseline | Small | Low |
| 1 Inventory | Small-Medium | Low (read-only) |
| 2 Core | Small | Low |
| 3 Canon | Small | Low |
| 4 Features | Large | Medium-High |
| 5 Web routes | Medium | Medium |
| 6 Remove shim | Small | Medium |
| 7 Frontend | Large | High (no tests) |
| 8 Docs/tests | Small | Low |

**Recommended stopping points:** after Phase 4 you have most of the benefit, and Phases 5 to 7 can each be deferred independently. The refactor does not have to be all-or-nothing.
