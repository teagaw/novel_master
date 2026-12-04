# Phase 6 Extensibility Plan v1

Target: `products/novel_master/` (Novel Studio backend after Phases 0 to 4) Status: v1, for EGM review. **No Phase 6 code is written until this plan is reviewed and approved by the human.** This plan resolves blockers B1 to B4 of the Phase 6 Extensibility Design Review.

## 0. How to read this plan

Every fact about the repository comes from the Phase 6 handoff brief (written by your agent). I have **not** seen `EXTENSIBILITY_DESIGN.md`, the code, or `REFACTOR_NOTES.md`; I know the design only through the five-row summary in the brief. Items marked **\[VERIFY\]** must be confirmed by the agent. Step 6.0.2 reconciles this plan with the real design file. Where they or the code disagree, the agent stops and reports (rule 4); the code wins.

## 1. Goal, non-goals, scope

### Goal

Make new features cheap to add through explicit extension points, without changing default behavior: analysis dimensions (E1), improve options (E2), chat actions (E3), web routes (E4), and LLM providers (E5).

### Non-goals

- No arbitrary plugins, package system, dynamic imports, or configuration that executes code.
- No data migrations (stale caches are handled by marking, section 3.5).
- No free changes to prompt text. Prompts are byte-identical in the default configuration.
- No paid services, no new dependencies, free-tier models only.
- No Phase 5 work (facade removal, `web_ui.py` split) and no frontend rewrite.
- No changes to `projects/`, `config.json`, `genres.json`, `characters.json`, or skill markdown.

### User requirements to preserve

Analysis stays critical (3 to 5 issues minimum, ratings, point breakdown, editable improvement plan); `analyze_novel` and `analyze_scene` keep the same output format; skills stay always loaded; chat stays proposal-only with per-scene persistent history; long-running actions show progress and an ETA; the user's prose is canon; deletion uses simple confirmation; the app opens in Chrome with the Continue / Start New / Improve home page.

### Scope

| Step group | Content | Approval |
| --- | --- | --- |
| 6.0 | Prerequisites: reconcile, map, API snapshot, cache characterization | Human checkpoint after 6.0 |
| 6.1 to 6.4 | E1 to E4 | One numbered step per commit |
| 6.5 | E5 providers | **Separate human approval and a fresh review** before any step list is written |
| Phase 5 | Facade removal, `web_ui` split | Separate decision, not part of Phase 6 |

## 2. Current state (reported by the handoff)

- Branch `refactor/modularize`, HEAD `7b570ea`; tags `pre-refactor` (`205eee9`) and `refactor-phase4-done` (HEAD).
- Layers (`layers.json`, 16 modules plus 2 exempt): L0 `core`; L1 `llm`, `scenes`, `skills`, `state`; L2 `canon`, `structure`, `events`; L3 `analysis`, `generation`, `hints`; L4 `chat`, `projects`; L5 `import_pipeline`; L6 `web_ui`, `cli`; exempt `studio.py` (facade, 103 lines, 82-name surface) and `backfill_events.py`.
- `core.py` holds `BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, paths, and pure helpers. `llm.API_KEY` and `llm.BASE_URL` are frozen at import after both `load_dotenv` calls.
- Baseline: from `products/novel_master`, `python -m pytest -q -p no:cov` gives **76 passed, 1 deselected**.
- Guarded names: 12, plus external `builtins.input` (`refactor_snapshots/guarded_names.json`); 58 patch sites in `transition_table.json`.
- `projects/` checksum `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files; three pre-existing dirty files under `projects/` are frozen and must not be committed or modified.
- Server stays stopped on port 8765. The slow test `test_generate_one_stream` stays deselected and never runs against real data.
- `generate_one_stream` remains in `web_ui.py` as recorded debt.
- Pitfalls already met: generated module headers omitted imports (gate 1 caught each); trust `REFACTOR_MAP.md` over intuition on where a function belongs; the facade needed an explicit compaction step; avoid guarded-named locals in scripts; gate 18 is historical.

## 3. Target design

### 3.1 Data contract: `extensions.json` (v1)

Lives at `products/novel_master/extensions.json`. **The shipped file contains only `{"version": 1}`**, so default behavior equals today's. Shape (**\[VERIFY against `EXTENSIBILITY_DESIGN.md`; the design wins on shape, this plan wins on the rules below**):

| Section | Entry fields | Consumed by |
| --- | --- | --- |
| `dimensions` | `key`, `label`, `description` | E1: schema in `analysis_prompt`, `normalize_analysis`, cache signature |
| `improve_options` | `key`, `label`, `instruction` | E2: `improve_scene` and any option list |
| `chat_actions` | `key`, `label`, `description`, `handler` (a name in `chat.HANDLERS`) | E3 |

Validation rules, enforced in `core` with the standard library only:

1. JSON only; no dynamic imports; no code execution.
2. `version` must be `1`; unknown top-level keys are an error.
3. Keys match `^[a-z][a-z0-9_]{1,31}$` and are unique within a section.
4. **An extension key may not equal a base key.** Extensions add; they never override.
5. String fields have a maximum length (set in 6.1.1) and must be non-empty.
6. **A missing file means no extensions. A present but invalid file raises `ExtensionsError` at import, naming the file and the entry.** Nothing is silently dropped.

Base dimensions, options, and actions remain defined in code; the loader appends extension entries after them in file order.

### 3.2 Extension points

| Point | Home | New guarded names | Default preserved by |
| --- | --- | --- | --- |
| E1 dimensions | `core` loader; `analysis` schema and cache | `core.EXTENSIONS` (and derived `core.DIMENSION_KEYS`) | Empty shipped file; byte-identical prompt (gate 2) |
| E2 improve options | `core.IMPROVE_OPTIONS` derived from base plus extensions | same `core.EXTENSIONS` | Empty shipped file |
| E3 chat actions | `chat.HANDLERS` plus `extensions.json` | `chat.HANDLERS` | Existing handlers moved into the registry unchanged; byte-identical chat prompt |
| E4 web routes | `ROUTES` list in `web_ui.py` | `web_ui.ROUTES` | API snapshot diff empty |
| E5 providers | `PROVIDERS` in `llm.py` | `llm.PROVIDERS` | Default provider values byte-identical; separate approval |

### 3.3 Layer impact

No new modules are planned. `core` reads the JSON (stdlib `json` only, so the core stdlib-only gate stays valid); `analysis`, `chat`, and `import_pipeline` read `core.EXTENSIONS`; `chat` validates handler names itself because `core` cannot import `chat`. **If any step needs a new module or an upward import, stop and report**; `layers.json` and `test_architecture.py` change only with explicit human approval.

### 3.4 Prompt policy (resolves B1)

Prompts are byte-identical in the default configuration. A prompt hash may change only in a **baseline commit**: a separate, human-approved commit that adds a new baseline file, records the approval in `REFACTOR_NOTES.md`, and updates `prompt_baselines.json`. The immutable `prompt_baseline.json` is never edited. Tests that exercise a new dimension or action use a temporary extension and never the shipped file.

### 3.5 Cache signature (resolves B2)

Every new analysis cache write stores a **dimension signature**: a hash of the ordered dimension keys. A cache without a signature is treated as written under the base dimensions. On read, a cache whose signature differs from the current one is marked stale: dimensions missing from the cache are listed as "not rated", and the total is shown over rated dimensions with its denominator. No migration rewrites any file. Re-running analysis for a stale scene is a long-running action and must show progress and an ETA. Behavior for a base-only cache is unchanged.

### 3.6 Facade

No new re-exports of guarded names. The facade stays at 150 lines or fewer (currently 103) with `__all__` equal to its surface.

## 4. Rules that prevent false greens

Carried forward from the modularization plan, unchanged:

- **Rule A.** Every reader of a guarded name accesses it as `module.name`; never `from M import <guarded>` and never `studio.<moved guarded>`. Includes tests and scripts.
- **Rule B.** Patch targets move with their readers in the same commit. **Break-the-mock** for each patch target: a callable fake that raises, or an invalid value for data (for example a nonexistent path). A test that still passes with a broken mock is not exercising it. Named exemptions record the per-test invalid value used instead.

New in Phase 6:

- **Rule C (baseline protocol).** Prompt hashes change only in a baseline commit (section 3.4).
- **Rule D (default equals today).** With the shipped `extensions.json`, every derived value (`DIMENSION_KEYS`, `IMPROVE_OPTIONS`, the chat action list, the route table) equals what it was before Phase 6. A test asserts this.
- **Rule E (derived values).** `DIMENSION_KEYS` and `IMPROVE_OPTIONS` are computed once at import from `core.EXTENSIONS`, so a test that patches only `EXTENSIONS` changes nothing. Tests patch the derived names directly, and the derivation lives in pure functions (for example `core.build_dimension_keys(extensions)`) that are unit-tested with explicit inputs.
- **Rule F (import-complete headers).** Before any function body is changed or moved, the module header is checked: fresh-interpreter import succeeds and an AST check finds no bare name without an import or definition (gate 26).

## 5. Rules for the executing agent

Put these at the top of the task prompt.

1. Follow Rules A to F.
2. **One numbered step per commit.** After each step: run the active gates, commit if green, list files **created, modified, and deleted** in the commit message, then end the turn.
3. **Move, don't rewrite**, except where a step explicitly changes behavior. Allowed edits in untouched code: import lines and `module.` qualifiers required by Rule A.
4. **Stop and report** (append to `REFACTOR_NOTES.md` under `## Blocked`, make no further changes, end the turn) if a step needs a new module, an upward or sideways import, a new dependency, a prompt change outside a baseline commit, or if the code or `EXTENSIBILITY_DESIGN.md` disagrees with this plan.
5. **Prompts are frozen** (Rule C).
6. **Never touch** `projects/`, `config.json`, `genres.json`, `characters.json`, or skill markdown. The three pre-existing dirty files under `projects/` are never staged.
7. **No new dependencies; no paid services.**
8. **If a gate fails, revert the step** (section 11). A gate that cannot run is a failure, never a skip.
9. **Bugs found on the way go in `REFACTOR_NOTES.md`.** Do not fix them.
10. **Never start the web server on port 8765.** Anything that needs a server uses an ephemeral port (port 0).
11. **Never run the slow test against real data.**
12. **Phase 5 is not part of this plan.**
13. **Work on a new branch `phase6/extensibility`** created from the tag `refactor-phase4-done`; tag `phase6-step-N` after each green step.
14. **Do not implement Phase 6 until the human approves this plan.**

## 6. Phases

### Phase 6.0: Prerequisites (no behavior change)

- **6.0.1 Baseline.** Create the branch. Run the full gate set and record: 76 passed / 1 deselected, prompt snapshot match, checksum, entry-point replay. Confirm the code tree is clean (the three frozen `projects/` files excepted) and the server is stopped.
- **6.0.2 Reconcile the design.** Read `EXTENSIBILITY_DESIGN.md` and compare it with sections 3.1 to 3.6. Write the differences to `PHASE6_RECONCILIATION.md`. Any difference in data shape is resolved in favor of the design; any difference in the rules is a stop-and-report.
- **6.0.3 Map shapes and readers** into `PHASE6_MAP.md`: the exact current shapes of `core.DIMENSION_KEYS`, `core.IMPROVE_OPTIONS`, and `CHAT_ACTIONS` (and `_validate_action`); every reader of each; every reader and writer of the analysis cache; every place `index.html` hardcodes dimension names, improve options, or action types; whether `chat_prompt` enumerates actions; whether any existing test exercises HTTP routes. The frontend findings decide whether new entries appear in the UI; if they do not, record it as debt and ask the human (this plan does not edit `index.html`).
- **6.0.4 API snapshot (resolves B3).** Using the Phase 5.1 spec: list every route in `web_ui.py` (method, path, order); start the handler on an **ephemeral port** in a test thread with `core.BASE` pinned to a temp copy of fixture data **before** the server starts and `llm_call` mocked globally; record full status codes and bodies for every GET and, for each POST, one valid and one invalid input. The inventory must be non-empty and match the route count. Run twice and require identical output. Commit `refactor_snapshots/api_snapshot.py` and an immutable `api_baseline.json`. If the handler cannot run without editing `web_ui.py`, stop and report.
- **6.0.5 Cache characterization (resolves B2).** Add a fast test with an old-format analysis cache fixture (no signature) that loads and normalizes it, recording current behavior including any degraded paths. Update the Phase 0.9 baseline table in the same commit.

**Exit gate:** all gates green; map, reconciliation, snapshot, and characterization test committed. **Human checkpoint: stop and send `PHASE6_RECONCILIATION.md` and `PHASE6_MAP.md`.**

### Phase 6.1: E1 analysis dimensions

- **6.1.1 Loader.** Add `core.EXTENSIONS`, `ExtensionsError`, the validation rules of section 3.1, and the ship-empty `extensions.json`. Derive `DIMENSION_KEYS` via a pure function; with the shipped file it equals today's value. Add `core.EXTENSIONS` to `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md`. Set the string-length limits.
- **6.1.2 Data-driven schema.** Generate the dimension schema section of `analysis_prompt` from the dimension structure with **byte-identical output** in the default configuration. Gate 2 must stay green with no baseline change.
- **6.1.3 Signature and stale marking.** Implement section 3.5 in the cache read and write paths found in 6.0.3. The 6.0.5 test must still pass unchanged.
- **6.1.4 Extension tests** in `test_extensibility.py` (updating the baseline table in the same commit): a temporary extension adds a dimension; the prompt contains it; normalization accepts it; `analyze_novel` and `analyze_scene` return the same format; the minimum-issues rule still holds; an old cache is marked stale with the right denominator; invalid and missing files behave as in section 3.1.
- **6.1.5 Optional baseline commit (human approval required).** Add one real dimension to the shipped file and a new prompt baseline per Rule C. Without approval, E1 is complete at 6.1.4.

### Phase 6.2: E2 improve options

- **6.2.1** Derive `core.IMPROVE_OPTIONS` from base plus `improve_options` through a pure function; with the shipped file the value is unchanged; update every reader to `core.IMPROVE_OPTIONS` (Rule A).
- **6.2.2** Tests: a temporary extension adds an option; `improve_scene` uses its instruction text; unknown keys are rejected as before; default equality (Rule D); break-the-mock.

### Phase 6.3: E3 chat actions

- **6.3.1 Registry.** Move the existing per-action application code into `chat.HANDLERS` (key to callable), behavior unchanged: the existing 15 chat tests pass without edits other than patch targets; the chat prompt's action list is generated from the registry in the same order and is byte-identical.
- **6.3.2 Extension actions.** `chat.py` validates at import that every `chat_actions` handler name exists in `chat.HANDLERS` and raises with the entry named otherwise.
- **6.3.3 Invariant tests (resolves B4):** every extension key has a handler; every extension handler is listed; **proposing an action never calls any handler** (recording mock); confirming calls exactly one; an unknown action type is rejected by `_validate_action`.

### Phase 6.4: E4 web routes

- **6.4.1 Route table.** Convert the `if`-chain in `web_ui.py` to a `ROUTES` list of `(method, matcher, handler)` preserving the existing order and matching semantics (query strings, trailing slashes, prefixes). If the chain uses conditions the matcher cannot express, stop and report. `GEN_LOCK` stays in `web_ui.py`. **Gate 22 (API snapshot diff) must be empty.**
- **6.4.2 Tests:** adding a route by patching `web_ui.ROUTES` serves it on an ephemeral-port server; a shadowed route resolves to the first match; an unmatched path behaves as before; break-the-mock.

### Phase 6.5: E5 providers (separate approval)

Not specified step by step in v1. Before it is written: the human approves it; the plan is re-reviewed with attention to the call path and the frozen-at-import values; and the scope is limited to **free-tier** adapters. Constraints that already hold: `llm.API_KEY` and `llm.BASE_URL` stay evaluated at import with the default provider's values byte-identical; selecting a provider never moves config reads to call time; `llm.PROVIDERS` is a guarded name.

## 7. Gates

All modularization gates stay active exactly as in the handoff table (gates 1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 13a, 13b, 14, 15a, 15b, 16, 17, 20; gate 18 is historical and not run). Gate 1 compares against the baseline table as updated by the commits that add tests. A gate that cannot run is a failure.

New gates:

- **21. Extensibility invariants:** `test_extensibility.py` passes (default equality, validation, the E3 invariants, E1 cache behavior).
- **22. API snapshot diff** against `api_baseline.json` is empty.
- **23. Baseline protocol:** gate 2 compares against the latest baseline listed in `prompt_baselines.json`; only a baseline commit with a recorded human approval may change that file; `prompt_baseline.json` is byte-unchanged.
- **24. Default equals today:** loading the shipped `extensions.json` yields exactly the base dimensions, options, and actions, and the file's hash matches the recorded empty default.
- **25. Guarded-name records:** every new guarded name appears in `guarded_names.json`, `transition_table.json` (with its patch sites), and `ARCHITECTURE.md` in the commit that creates it.
- **26. Import-complete headers:** for every new or modified module, a fresh-interpreter import succeeds and an AST check finds no undefined bare name.

### Phase matrix

| Gates | Active from |
| --- | --- |
| 1 to 5, 8 to 17, 20 | All of Phase 6 (6.0.1 onward) |
| 22 | 6.0.4 |
| 21, 23, 24, 25, 26 | 6.1.1 |

## 8. Amendment to the Modularization Plan v5

Apply these to `docs/superpowers/plans/Novel Studio Modularization Plan v5.md` when this plan is approved:

- **Gate matrix (section 7.1):** append the rows "22 | 6.0.4" and "21, 23, 24, 25, 26 | 6.1.1", and a note that Phase 6 runs on branch `phase6/extensibility`.
- **Decisions (section 11):** add: "Guarded values added in Phase 6: `core.EXTENSIONS`, `chat.HANDLERS`, `web_ui.ROUTES`, and (if approved) `llm.PROVIDERS`; none is re-exported by the facade; prompt hashes change only in an explicit, human-approved baseline commit; a missing `extensions.json` means no extensions, an invalid one fails loudly."
- **Success criteria (section 10):** add the criteria in section 12 below.
- **Baseline table (Phase 0.9):** update it in the same commit that adds each new test file, starting from 76 passed.

## 9. Tests and break-the-mock per extension point

| Point | Tests | Break-the-mock |
| --- | --- | --- |
| E1 | Default equality; temporary dimension appears in prompt and normalization; same format for `analyze_novel` and `analyze_scene`; old cache marked stale with correct denominator; missing and invalid file | Patch `core.DIMENSION_KEYS` to an invalid value; the dimension tests must error. Pure-function unit tests need no mock |
| E2 | Default equality; temporary option used by `improve_scene`; unknown key rejected | Patch `core.IMPROVE_OPTIONS` to an invalid value |
| E3 | The four invariants of 6.3.3; default prompt byte-identical | Make a handler raise; the confirm test must fail; patch `chat.HANDLERS` to an invalid value |
| E4 | Added route served; shadowed route resolves first; unmatched path unchanged; API snapshot diff empty | Patch `web_ui.ROUTES` to an invalid value; the route tests must error |
| E5 | Specified after approval | Specified after approval |

## 10. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Prompt change cannot land, or baseline gets edited | High | Rule C; gate 23; 6.1.2 byte-identical step |
| Old caches display wrong totals | High | Section 3.5; 6.0.5; test in 6.1.4 |
| Routing change silently reorders handlers | Medium | 6.0.4 snapshot; gate 22 |
| Extension entry and handler drift | Medium | 6.3.3 invariants; import-time validation |
| Derived values go stale under test patching | Medium | Rule E |
| UI hardcodes the lists, so additions are invisible | Medium | 6.0.3 audit; human decision |
| Typo in `extensions.json` silently disables a feature | Medium | Fail-loud rule 6 |
| Provider adapter breaks free-tier or frozen-at-import values | Medium | 6.5 separate approval |
| Module headers miss imports | Medium | Rule F; gate 26 |
| Guarded-name records go stale | Medium | Gate 25 |
| Effort estimates are wrong | Known | Record actual times for E1 to E3 |

## 11. Rollback

- Work only on `phase6/extensibility`. To undo a failed step: `git checkout <last-green-commit> -- <files>` for modified and deleted files, and delete created files by name, using the commit message list. **Never** `git reset --hard` or `git clean -fdx`, and never touch the three frozen `projects/` files.
- After any revert, rerun the baseline and confirm the checksum above still matches the external backup.

## 12. Success criteria

- Gate set green at every step; 76-test baseline plus only the documented additions.
- With the shipped `extensions.json`, behavior and every prompt hash equal the pre-Phase-6 state.
- Adding a dimension, an improve option, a chat action, or a route needs **no edits outside** `extensions.json` (and one handler for a chat action; one tuple for a route), demonstrated by tests using temporary extensions.
- Old analysis caches are handled without migration (section 3.5).
- No new modules; `layers.json` unchanged; facade 150 lines or fewer.
- `ARCHITECTURE.md` documents the extension points and the new guarded names.
- Actual effort for E1 to E3 recorded next to the design's estimates.

## 13. Open questions for the human

1. Stale-cache display: is "not rated" with a denominator the behavior you want, or should stale caches force re-analysis?
2. Should E1 end at 6.1.4 (mechanism proven by tests), or include a real new dimension in a baseline commit?
3. If `index.html` hardcodes the lists (6.0.3), do you want a separate UI step, or API and CLI only for now?
4. Do you approve E5 for planning after E1 to E4?
5. Confirm that an invalid `extensions.json` should stop the app at import.

## 14. Execution order

1. Human reviews and approves this plan. **Stop here until then.**
2. 6.0 (all steps), then stop at the human checkpoint.
3. 6.1, 6.2, 6.3, 6.4, one numbered step per turn.
4. E5 only after separate approval. Phase 5 stays a separate decision.
