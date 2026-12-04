# Phase 6 Extensibility Plan v3

Target: `products/novel_master/` (Novel Studio backend after Phases 0 to 4)

Status: v3, for EGM review. **Scope is reduced to E1 (analysis dimensions) and E2 (improve options).** E3 (chat actions), E4 (web routes), and E5 (LLM providers) are deferred; section 3.2 records what each would need. **No Phase 6 code is written until this plan is reviewed and approved by the human.** The disposition of every v2 review finding is in section 17.

**Revision check:** the title and this status line must both say v3. If either says v1 or v2, you have a stale copy; re-open the document in the Claude app and export it again.

## 0. How to read this plan

### Source of facts

Facts about the repository come from the Phase 6 handoff brief and the EGM review reports of v1 and v2. Several v2 reviewers cite file and line numbers from code they read (`index.html`, `web_ui.py`, `chat.py`, `import_pipeline.py`). Those citations are **reported, not confirmed by the author of this plan**; step 6.0.4 confirms or rejects each. Items marked **\[VERIFY\]** are resolved in Phase 6.0. If the code or `EXTENSIBILITY_DESIGN.md` differs from this plan in a way section 4.2 does not record, the executing agent stops and reports (rule 4).

### Terms

| Term | Meaning |
| --- | --- |
| EGM review | The project's multi-reviewer review process (the reviewers are called EGM reviewers). Findings are graded with the iron-hand rule: a blocker needs the step, the concrete failure path, and the gate visibility |
| Executing agent | The AI coding agent that runs this plan |
| Human | The project owner, who approves plans, baselines, and open decisions |
| Guarded name | A name that is either a test patch target (`monkeypatch.setattr` or `mock.patch`) or any module-level non-callable value. Listed in `refactor_snapshots/guarded_names.json`. Always accessed as `module.name` (Rule A) |
| Frozen at import | Evaluated once at import and never moved to call time (`llm.API_KEY` and `llm.BASE_URL`, after both `load_dotenv` calls) |
| Baseline table | Per-file test counts in `REFACTOR_NOTES.md` section 0.9, as updated at 4.x; gate 1 compares against it |

### Authoritative documents

Under `products/novel_master/`: `EXTENSIBILITY_DESIGN.md`, `REFACTOR_MAP.md`, `REFACTOR_NOTES.md`, `ARCHITECTURE.md`, `layers.json`, and the scripts and snapshots in `refactor_snapshots/`. Also `docs/superpowers/plans/Novel Studio Modularization Plan v5.md`, the review reports under `docs/superpowers/reviews/`, and the handoff brief `PHASE6_HANDOFF.md` (the human supplies its location).

## 1. Problem, goal, non-goals, scope

### Problem

Adding a rated analysis dimension or an improve option currently means editing constants in `core.py` and the code and tests that read them, and any prompt change must pass the frozen-prompt gate. The author wants new features to be cheap to add without putting the frozen prompts, the API, or the data at risk.

### Goal

Make adding an analysis dimension (E1) or an improve option (E2) a data entry in one file, with default behavior and prompts unchanged.

### Reach, stated honestly

Reviewers with code access report that the analysis panel renders dimensions generically (`analysisHtml`, `index.html:1196-1207`), so E1 should work end to end. They also report that the six improve options are hardcoded in `index.html:652-657` (`add_characters` is already missing from that list), so an E2 addition works through the API and CLI path only until a separate, human-approved UI step exists. Phase 6.0.4 confirms both.

### Non-goals

- No arbitrary plugins, package system, dynamic imports, or configuration that executes code.
- No data migrations. Stale caches are marked, not rewritten (section 4.6).
- No free changes to prompt text. Prompts are byte-identical in the default configuration.
- No paid services, no new dependencies, free-tier models only.
- No change to any route, API payload shape for existing callers, or `index.html`.
- No Phase 5 work (facade removal, `web_ui.py` split).
- No automatic long-running behavior (section 4.6).
- No changes to `projects/`, `config.json`, `genres.json`, `characters.json`, or skill markdown.

### User requirements to preserve

- Analysis stays critical: 3 to 5 issues minimum, ratings, point breakdown, editable improvement plan.
- `analyze_novel` and `analyze_scene` keep the same output format.
- Skills stay always loaded and used.
- Chat stays proposal-only, with persistent per-scene history.
- Long-running actions show progress and an ETA.
- The user's prose is canon.
- Deletion uses simple confirmation; the app opens in Chrome; the home page keeps Continue, Start New, and Improve.

### Scope

| Step group | Content | Approval |
| --- | --- | --- |
| 6.0 | Prerequisites: reconciliation, mapping, gate infrastructure | Human checkpoint after 6.0 |
| 6.1 | E1 analysis dimensions | One numbered step per commit; 6.1.5 and 6.1.6 need human approval |
| 6.2 | E2 improve options | One numbered step per commit |
| Deferred | E3, E4, E5 | Each needs its own plan and review (section 3.2) |

The human may stop after 6.1 or after 6.2.

## 2. Current state

**Reported by the handoff:**

- Branch `refactor/modularize`, HEAD `7b570ea`; tags `pre-refactor` (`205eee9`) and `refactor-phase4-done` (HEAD).
- Layers (`layers.json`, 16 modules plus 2 exempt): L0 `core`; L1 `llm`, `scenes`, `skills`, `state`; L2 `canon`, `structure`, `events`; L3 `analysis`, `generation`, `hints`; L4 `chat`, `projects`; L5 `import_pipeline`; L6 `web_ui`, `cli`; exempt `studio.py` (facade, 103 lines, 82-name surface) and `backfill_events.py`.
- `core.py` holds `BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, paths, and pure helpers.
- Baseline: from `products/novel_master`, `python -m pytest -q -p no:cov` gives **76 passed, 1 deselected**; the chat test file counts 16 of those.
- 12 guarded names plus external `builtins.input`; 58 patch sites in `transition_table.json`.
- `projects/` checksum `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files. Three pre-existing dirty files under `projects/` are frozen and never staged.
- The server stays stopped on port 8765. The slow test `test_generate_one_stream` stays deselected and never runs against real data. `generate_one_stream` stays in `web_ui.py` as recorded debt.
- Pitfalls already met: generated module headers omitted imports; a function's home is decided by `REFACTOR_MAP.md`; the facade needed an explicit compaction step; guarded-named locals must not be reintroduced in scripts; gate 18 is historical and is not run.

**Reported by the v1 and v2 reviewers (code citations, to be confirmed in 6.0.4):**

- `refactor_snapshots/prompt_snapshot.py` line 16 hardcodes `prompt_baseline.json`; no `prompt_baselines.json` and no `test_extensibility.py` exist.
- `DIMENSION_KEYS` is a set; `CHAT_ACTIONS` is a set at `chat.py:20`.
- `import_pipeline.improve_scene` (line 132) uses `core.IMPROVE_OPTIONS.get(o, o)`, so an unknown option key passes through as a literal instruction and is not rejected.
- `index.html:652-657` hardcodes six improve options; `index.html:1196-1207` renders dimensions generically.
- `web_ui.py` defines its own `BASE` at line 13 (relevant only to deferred E4).

## 3. Scope decision

### 3.1 Alternatives considered

Costs are qualitative; nothing here is measured.

| Option | Cost per new feature | Risk | Scalability | Decision |
| --- | --- | --- | --- | --- |
| A. Code-only registries (no data file) | Edit code and tests for every addition | Lowest parsing risk; every addition needs a code change and review | Fine for few additions | Kept for anything that must be code |
| B. Extend the existing data-only patterns (skills markdown, `genres.json`) | One file edit | Skills inject prose into prompts; they cannot add a rated dimension to the normalized output or a structured option | Good for prose guidance only | Kept as is; rejected for E1 and E2 |
| C. Data file plus derived values (this plan, E1 and E2) | One data entry | Adds a loader, validation, and a cache signature; typos fail loudly at import | Works for dozens of entries | **Chosen** |
| D. Executable configuration or plugin modules | Lowest for authors | Runs arbitrary code; weakens stdlib-only `core`, testability, and the frozen-prompt guarantee | High, but unsafe | Rejected (non-goal) |
| E. E1 only | One mechanism | E2 options still need code edits | Leaves option friction | Allowed as a stopping point after 6.1 |

### 3.2 Deferred extension points

| Point | Why deferred | What a future plan would need |
| --- | --- | --- |
| E3 chat actions | Reviewers with code access report that the client renders a confirm button only for `rewrite_plan` (`index.html:1962-1969`), that "Accept" only fills a textarea, and that the only confirm POST is `/api/save_plan` with `{scene, plan}` (`web_ui.py:456-469`). A registry would be inert without a frontend change, and this plan does not edit `index.html`. A proposals-only registry would also be inert by design | A human-approved frontend step rendering a generic confirm and sending `{type, args}`; an API baseline protocol and snapshot; a test that asserts the client request shape, not only a direct API call; a decision whether stored chat actions (`web_ui.py:437-443`) can carry `type` and `args` |
| E4 web routes | One tuple saved per route against the cost of an API snapshot gate and a condition audit; the `/api/chat` query handling and the separate `web_ui.BASE` complicate a clean matcher | An API snapshot, run on an ephemeral port with its own fixture isolation; an expressibility audit of the `do_GET` and `do_POST` chain |
| E5 LLM providers | Touches the call path and the frozen-at-import values | Its own plan and review; free-tier adapters only; `llm.API_KEY` and `llm.BASE_URL` stay frozen with byte-identical default values |

None of these is cancelled; each simply has no value until a feature needs it.

## 4. Target design

### 4.1 Data contract: `extensions.json` (v1)

Lives at `products/novel_master/extensions.json`. The shipped file is exactly the bytes `{"version": 1}` followed by one LF, UTF-8, so default behavior equals today's. The field names are **working names**; section 4.2 explains the mapping to the design's names.

| Section | Entry fields | Consumed by |
| --- | --- | --- |
| `dimensions` | `key`, `label`, `description` | E1: schema in `analysis_prompt`, `normalize_analysis`, cache signature |
| `improve_options` | `key`, `label`, `instruction` | E2: `improve_scene` |

**Validation rules** (standard library only, in `core`):

1. JSON only; no dynamic imports; no code execution.
2. `version` must be `1`. Unknown top-level keys and unknown entry fields are errors.
3. Keys match `^[a-z][a-z0-9_]{1,31}$` and are unique within a section.
4. An extension key may not equal a base key. Extensions add; they never override.
5. **Limits**, stored in the guarded value `core.EXTENSION_LIMITS`: file size at most 65536 bytes; at most 50 entries per section; `label` 1 to 60 characters; `description` 1 to 400; `instruction` 1 to 2000. These integers are decisions for the human to confirm (section 15).
6. A missing file means no extensions. A present but invalid file raises `ExtensionsError` at import, naming the file, the section, and the entry.

Base dimensions and options stay defined in code; extension entries are appended in file order.

### 4.2 Deliberate differences from `EXTENSIBILITY_DESIGN.md`

Decided here. Step 6.0.3 stops only on differences not listed below.

| Topic | Design (as reported) | This plan | Reason |
| --- | --- | --- | --- |
| Malformed file | Falls back to empty lists | `ExtensionsError` at import | A typo must not silently disable an extension |
| Unknown fields | Dropped | Error | Typos must be visible |
| Shipped file | Generated from the base constants | `{"version": 1}` plus LF | Default equals today by construction |
| Prompt baseline | Edited in the feature commit | Separate human-approved baseline commit (Rule C) | Gate 2 would otherwise be red or edited |
| Source object | Values derived from `core.EXTENSIONS[...]` | Derived into `core.DIMENSION_ORDER` and `core.IMPROVE_OPTIONS` at import; schema and signature read `DIMENSION_ORDER` | Stable order; Rule E |
| Chat-action dispatch | `split_chat_reply` dispatches through `HANDLERS` | Out of scope (E3 deferred) | Section 3.2 |
| Field names | `analysis_dimensions`, `prompt_hint`, `default_weight` | Working names in 4.1; **the design's names win, for data field names only** | 6.0.3 records the mapping |

Extra design fields (`prompt_hint`, `default_weight`) are accepted only if 6.0.3 shows how they feed the schema and the point total **without changing default output**; otherwise they are rejected as unknown fields.

### 4.3 Extension points

| Point | Home | New guarded names | Default preserved by |
| --- | --- | --- | --- |
| E1 dimensions | `core` loader; `analysis` schema and cache | `core.EXTENSIONS`, `core.EXTENSION_LIMITS`, `core.DIMENSION_ORDER` | Empty shipped file; byte-identical prompt (gate 2) |
| E2 improve options | `core.IMPROVE_OPTIONS`, derived | none beyond E1's | Empty shipped file |

### 4.4 Layer impact

No new modules. `core` reads the JSON with the standard library, so gate 14 stays valid. `analysis` and `import_pipeline` read `core.EXTENSIONS`-derived values through the module. If any step needs a new module or an upward or sideways import, stop and report; `layers.json` and `test_architecture.py` change only with explicit human approval.

### 4.5 Prompt policy

Prompts are byte-identical in the default configuration. A prompt hash changes only in a **baseline commit** (Rule C).

### 4.6 Dimension order, cache signature, stale caches

- **Order.** `core.DIMENSION_ORDER` is an ordered tuple: the base dimensions in an explicit order written in code (6.0.4 records today's order so it is preserved exactly), then extension dimensions in file order. `DIMENSION_KEYS` is derived from it. The prompt schema and the signature read `DIMENSION_ORDER`, never set iteration.
- **Signature.** The SHA-256 of the dimension keys joined with LF, UTF-8, in order. Every new analysis cache write stores it. A cache without a signature is treated as written under the base dimensions.
- **Stale cache.** On read, a cache whose signature differs from the current one is marked stale. **Only a stale payload gains extra fields** (provisional names `stale`, `missing_dimensions`, `rated_total`, `rated_denominator`, to be fixed in 6.1.3 and then kept); a base-only cache returns exactly today's payload, so the "same output format" requirement holds by default. Missing dimensions are "not rated". No file is rewritten.
- **No new long-running action.** Stale caches are not re-analyzed automatically; re-analysis stays user-initiated through the existing action. Showing stale status in `index.html` is out of scope; it appears in API payloads and CLI text.
- The runtime cache write is app behavior. Rule 6 forbids the **executing agent** from editing files under `projects/`, and all tests write only under `tmp_path`.

### 4.7 Facade

No new re-exports of guarded names. The facade stays at 150 lines or fewer (currently 103), with `__all__` equal to its surface.

## 5. Rules that prevent false greens

Carried forward unchanged:

- **Rule A.** Every reader of a guarded name accesses it as `module.name`; never `from M import <guarded>`, never `studio.<moved guarded>`. Includes tests and scripts.
- **Rule B.** Patch targets move with their readers in the same commit. **Break-the-mock** (gate 7) for each patch target: a callable fake that raises, or an invalid value for data. A test that still passes with a broken mock is not exercising it. Named exemptions record the per-test invalid value used instead.

New in Phase 6:

- **Rule C (prompt baseline protocol).** Prompt hashes change only in a **baseline commit**: a separate, human-approved commit that adds a new baseline file, adds an entry to `prompt_baselines.json` that references the human's approval, and **changes nothing else**. A real dimension is then added in a **separate feature commit** that updates only `extensions.json` and its recorded hash. The original `prompt_baseline.json` is never edited.
- **Rule D (default equals today).** With the shipped `extensions.json`, every derived value (`DIMENSION_ORDER`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`) equals its pre-Phase-6 value. A test asserts this.
- **Rule E (derived values).** Derived values are computed once at import. A test that patches only `core.EXTENSIONS` changes nothing. Tests patch the derived guarded names together, and the derivations live in pure functions (for example `core.build_dimension_order(extensions)`) that are unit-tested with explicit inputs.
- **Rule F (import-complete headers).** Before any function body changes, the module header is checked with the gate 26 checker.
- **Rule H (gate activation).** A gate is active only from the numbered step that creates every artifact it needs, and the gate matrix names that step. A gate that cannot run is a failure, never a skip.

## 6. Rules for the executing agent

Put these at the top of the task prompt.

1. Follow Rules A to F and H.
2. **One numbered step per commit.** After each step: run the active gates, commit if green, list files **created, modified, and deleted** in the commit message, then end the turn.
3. **Move, don't rewrite**, except where a step explicitly changes behavior. Allowed edits in untouched code: import lines and `module.` qualifiers required by Rule A.
4. **Stop and report** (append to `REFACTOR_NOTES.md` under `## Blocked`, make no further changes, end the turn) if a step needs a new module, an upward or sideways import, a new dependency, a route or API change, a prompt change outside a baseline commit, an edit to `index.html`, or if the code or `EXTENSIBILITY_DESIGN.md` differs from this plan in a way section 4.2 does not record.
5. **Prompts are frozen** outside baseline commits (Rule C).
6. **Never edit** `projects/`, `config.json`, `genres.json`, `characters.json`, skill markdown, or `index.html`. The three pre-existing dirty files under `projects/` are never staged.
7. **No new dependencies; no paid services.**
8. **If a gate fails, revert the step** (section 13).
9. **Bugs found on the way go in `REFACTOR_NOTES.md`.** Do not fix them.
10. **Never start the web server on port 8765.**
11. **Never run the slow test against real data.**
12. **Phase 5 and the deferred extension points are not part of this plan.**
13. **Work on a new branch `phase6/extensibility`** created from the tag `refactor-phase4-done`; tag `phase6-step-N` after each green step.
14. **Do not implement Phase 6 until the human approves this plan.**

## 7. Phases

### Phase 6.0: Prerequisites (no behavior change)

- **6.0.1 Baseline.** Create the branch from `refactor-phase4-done`. Run the full gate set and record: 76 passed / 1 deselected, prompt snapshot match, checksum, entry-point replay. Confirm the code tree is clean (the three frozen `projects/` files excepted) and the server is stopped.
- **6.0.2 Apply the section 10 amendment** to `docs/superpowers/plans/Novel Studio Modularization Plan v5.md`. Documentation only.
- **6.0.3 Reconcile the design.** Read `EXTENSIBILITY_DESIGN.md` and compare it with sections 4.1 to 4.7. Write `PHASE6_RECONCILIATION.md` with the design's real field names and the mapping from this plan's working names. The differences in section 4.2 are already decided; **any other difference is a stop-and-report.**
- **6.0.4 Map and confirm** into `PHASE6_MAP.md`: confirm or reject each reported code citation in section 2; the exact type and **today's order** of `DIMENSION_KEYS`; the shape and every reader of `IMPROVE_OPTIONS`, including the `.get(o, o)` call in `improve_scene`; every reader and writer of the analysis cache and what happens when a dimension is missing (raise or zero); whether the analysis panel renders dimensions generically; and which UI lists are hardcoded. Record frontend and E3/E4 findings as notes only; edit nothing.
- **6.0.5 Prompt baseline index (gate 23).** Create `refactor_snapshots/prompt_baselines.json`. Each entry has a name, an `extensions_sha256`, the prompt hashes, and an approval reference. Seed one entry for the current baseline, with the special key value `absent-or-default` that covers a missing `extensions.json` and the exact default bytes of section 4.1. Rewire `prompt_snapshot.py` (reported to hardcode the baseline path at line 16) so gate 2 selects the entry whose `extensions_sha256` matches the shipped file. Prove it with a scratch copy: an unmodified tree is green; a one-character prompt change turns it red; a new baseline file plus an approved entry for a different extensions hash is selected only when that file is shipped; and `prompt_baseline.json` is byte-unchanged (record its SHA-256). No prompt string changes in the repository.
- **6.0.6 Header checker (gate 26).** Create `refactor_snapshots/check_headers.py`. For each module file given it (1) imports the module in a fresh interpreter from `products/novel_master` and (2) runs an AST check for loaded bare names that are never bound. Command: `python refactor_snapshots/check_headers.py <module files>`; a nonzero exit means a finding. Run it on all current modules and record the result; document any false positive in an allowlist with a reason. The scoping is heuristic, and the script's header says so. **Prove the gate can fail** with a scratch module that omits an import.
- **6.0.7 `test_extensibility.py` (gate 21).** Create the file with two characterization tests under `tmp_path`: (1) an old-format analysis cache (no signature) is loaded and normalized, recording current behavior including any degraded path; (2) an unknown improve-option key passes through `improve_scene` as a literal instruction (the reported current behavior). Update the baseline table in the same commit by the number of tests added.

**Exit gate:** all gates green; `PHASE6_RECONCILIATION.md`, `PHASE6_MAP.md`, the baseline index, the header checker, and `test_extensibility.py` committed. **Human checkpoint: stop and send `PHASE6_RECONCILIATION.md`, `PHASE6_MAP.md`, and the proofs from 6.0.5 and 6.0.6.**

### Phase 6.1: E1 analysis dimensions

- **6.1.1 Loader.** In `core.py`: add `EXTENSIONS`, `EXTENSION_LIMITS` (the integers of section 4.1), `ExtensionsError`, the validation rules, the pure `build_dimension_order`, and `DIMENSION_ORDER`, and derive `DIMENSION_KEYS` from it. Create `extensions.json` with the exact bytes of section 4.1 and record their SHA-256 as one hex line in `refactor_snapshots/extensions_default.sha256`. Add rows for `core.EXTENSIONS`, `core.EXTENSION_LIMITS`, and `core.DIMENSION_ORDER` (owner, readers, patch sites, phase) to `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md` in this commit. With the default bytes every derived value equals today's (Rule D).
- **6.1.2 Data-driven schema.** Generate the dimension schema section of `analysis_prompt` from `core.DIMENSION_ORDER` with **byte-identical output** in the default configuration. Gate 2 stays green with no baseline change.
- **6.1.3 Signature and stale marking.** Implement section 4.6 in the cache read and write paths found in 6.0.4, and fix the stale-payload field names. The 6.0.7 cache test passes unchanged for base-only caches.
- **6.1.4 Extension tests** in `test_extensibility.py` (baseline table updated in the same commit): a temporary extension adds a dimension; the prompt contains it; normalization accepts it; `analyze_novel` and `analyze_scene` return the same format; the minimum-issues rule still holds; an old cache is marked stale with the right missing dimensions and denominator, while a base-only cache's payload is unchanged; the signature is stable across two interpreter runs; the default bytes loaded from a temporary file give exactly today's derived values (Rule D); and missing, invalid, colliding-key, unknown-field, and oversize files behave as in section 4.1 with an error naming file, section, and entry.
- **6.1.5 Baseline commit (optional; human approval required).** Compute, in a scratch run, the prompt hashes for the proposed `extensions.json` (one real dimension). Commit **only**: the new baseline file, a `prompt_baselines.json` entry keyed by the proposed file's SHA-256 with its approval reference, and the approval line in `REFACTOR_NOTES.md`. The shipped file is unchanged, so gate 2 still selects the default entry and stays green.
- **6.1.6 Feature commit (optional; follows 6.1.5).** Replace the shipped `extensions.json` with the proposed file (byte-identical to the one the baseline was computed from) and change nothing else. Gate 2 now selects the new entry and must match. Without approval, E1 ends at 6.1.4.

### Phase 6.2: E2 improve options

- **6.2.1** Derive `core.IMPROVE_OPTIONS` from the base options plus `improve_options` through a pure function; with the default bytes it equals today's; every reader uses `core.IMPROVE_OPTIONS` (Rule A).
- **6.2.2** Tests: a temporary extension adds an option; `improve_scene` uses its instruction text; an unknown key still passes through as a literal instruction (as characterized in 6.0.7); default equality (Rule D); break-the-mock.
- **Note:** the UI lists the six hardcoded options, so an added option is reachable through the API and CLI path only. A UI step needs its own human approval (section 15, question 3).

## 8. Gates

### 8.1 Gates carried from the modularization plan

All run from `products/novel_master`. A gate that cannot run is a failure (Rule H).

| Gate | Check |
| --- | --- |
| 1 | `python -m pytest -q -p no:cov` equals the baseline table with no failures; the slow test is excluded |
| 2 | Prompt snapshot equals the baseline selected by gate 23(a) |
| 3 | Import direction against `layers.json` (AST) |
| 4 | Every module imports first in a fresh interpreter |
| 5 | No `from M import <guarded name>` (AST) |
| 6 | Move purity. **Not applicable to Phase 6**, which changes behavior in named steps |
| 7 | Break-the-mock (`refactor_snapshots/break_the_mock.py`) for each moved or new patch target |
| 8 | `hasattr(studio, name)` for every name in the facade surface |
| 9 | Data and config exclusion (below) |
| 10 | `EVENT_LOG_LOCK` is defined exactly once, in `core.py` |
| 11 | No dependency or requirements file changed |
| 12 | The `projects/` checksum matches the recorded value and the external backup |
| 13a / 13b | No `studio.<moved guarded name>` attribute access; no bare load of a moved guarded name (AST) |
| 14 | `core.py` imports only the standard library and no project module |
| 15a / 15b | Facade content: no `import *`; and the full definition (150 lines or fewer, `__all__` equals the surface, no guarded re-export) |
| 16 | `__all__` completeness (AST) |
| 17 | `threading.Lock()` appears only in `core.py` and the known `GEN_LOCK` in `web_ui.py` |
| 18 | Historical (map completeness); not run |
| 20 | Entry-point replay: `refactor_snapshots/replay_entry_points.py` against `entry_points.json` |

**Gate 9 in Phase 6.** Forbidden changes: `projects/` (the three frozen files are never staged), `config.json`, `genres.json`, `characters.json`, skill markdown, and `index.html`. Allowed: code, tests, documents, `refactor_snapshots/`, and `extensions.json` (created at 6.1.1; changed later only in the approved feature commit 6.1.6).

### 8.2 New gates

- **21.** `test_extensibility.py` passes.
- **23.** Baseline protocol. (a) Gate 2 compares against the `prompt_baselines.json` entry whose `extensions_sha256` matches the shipped file (a missing file or the default bytes select `absent-or-default`). (b) `prompt_baseline.json` is byte-unchanged. (c) A change to `prompt_baselines.json` appears only in a commit that touches nothing but baseline artifacts and `REFACTOR_NOTES.md`, and the new entry references an approval line in `REFACTOR_NOTES.md`. **Limit:** the gate checks that an approval reference exists, not who wrote it; authenticity is the human's review of the baseline commit.
- **24.** The shipped `extensions.json` is either the default bytes (SHA-256 equals `refactor_snapshots/extensions_default.sha256`) or a file whose SHA-256 is listed in `prompt_baselines.json` as an approved entry; loading it yields exactly the base entries plus its own.
- **25.** Every new guarded name appears in `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md` in the commit that creates it.
- **26.** `check_headers.py` passes for every new or modified module.

Gate 22 (API snapshot) is not part of this plan; it returns only if E3 or E4 is planned.

### 8.3 Phase matrix

| Gates | Active from | Created by |
| --- | --- | --- |
| 1 to 5, 7 to 17, 20 | 6.0.1 | Existing |
| 23 | 6.0.5 | 6.0.5 |
| 26 | 6.0.6 | 6.0.6 |
| 21 | 6.0.7 | 6.0.7 |
| 24, 25 | 6.1.1 | 6.1.1 |

## 9. Target scope and file boundaries

| Category | Files |
| --- | --- |
| Created | `extensions.json`; `refactor_snapshots/prompt_baselines.json`, `check_headers.py`, `extensions_default.sha256`; `test_extensibility.py`; `PHASE6_RECONCILIATION.md`, `PHASE6_MAP.md`; new baseline files (approved baseline commits only) |
| Modified | `core.py`, `analysis.py`, `import_pipeline.py`, `refactor_snapshots/prompt_snapshot.py` (6.0.5), `guarded_names.json`, `transition_table.json`, `ARCHITECTURE.md`, `REFACTOR_NOTES.md`, the baseline table, the v5 plan document (6.0.2), and test files for patch-target moves |
| Needs separate human approval | Any new module, `layers.json`, `test_architecture.py`, the prompt baselines, any UI change |
| Never touched | `projects/`, `config.json`, `genres.json`, `characters.json`, skill markdown, `index.html`, `web_ui.py`, `chat.py`, `llm.py`; the facade beyond its 150-line limit and the no-guarded-re-export rule |

## 10. Amendment to the Modularization Plan v5

Apply at step 6.0.2:

- **Gate matrix (section 7.1):** append the rows "23 | 6.0.5", "26 | 6.0.6", "21 | 6.0.7", and "24, 25 | 6.1.1", and a note that Phase 6 runs on branch `phase6/extensibility`.
- **Decisions (section 11):** add: "Guarded values added in Phase 6: `core.EXTENSIONS`, `core.EXTENSION_LIMITS`, and `core.DIMENSION_ORDER`. None is re-exported by the facade. Prompt baselines change only in separate, human-approved baseline commits, selected by the SHA-256 of the shipped `extensions.json`. A missing `extensions.json` means no extensions; an invalid one fails loudly at import."
- **Success criteria (section 10):** add the criteria of section 14 below.
- **Baseline table (Phase 0.9):** update it in the same commit that adds each new test, starting at 6.0.7.

## 11. Tests and break-the-mock per extension point

| Point | Tests | Break-the-mock |
| --- | --- | --- |
| E1 | Default equality from the default bytes; temporary dimension in prompt and normalization; same format for `analyze_novel` and `analyze_scene`; stale cache with correct denominator; base-only payload unchanged; stable signature across runs; file validation errors name file, section, entry | Patch `core.DIMENSION_ORDER` and `core.DIMENSION_KEYS` to invalid values; the dimension tests must error |
| E2 | Default equality; temporary option used by `improve_scene`; unknown key passes through as characterized | Patch `core.IMPROVE_OPTIONS` to an invalid value |

## 12. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| A gate is active before its artifact exists | High (found in v1) | Rule H; "Created by" column |
| Prompt change cannot land, or a baseline gets edited | High | Rule C; baseline entries keyed by extensions hash; 6.0.5; gate 23 |
| Old caches display wrong totals | High | Section 4.6; 6.0.7; 6.1.4 |
| Cache signature unstable across processes | Medium | Ordered `DIMENSION_ORDER`, never set iteration; test across runs |
| One typo in `extensions.json` stops the whole app at import | Medium | The error names file, section, and entry; the command `python -c "import core"` from `products/novel_master` reports it without starting the app; open question 4 |
| Added improve option is invisible in the UI | High | Section 1 reach; open question 3 |
| Module headers miss imports | Medium | Rule F; gate 26 |
| Guarded-name records go stale | Medium | Gate 25 |
| Approval reference in a baseline commit is forged | Low | Gate 23's stated limit; the human reviews every baseline commit |
| Effort estimates are wrong | Certain until measured | Record actual times for E1 and E2 |

## 13. Rollback

Work only on `phase6/extensibility`. To undo a failed step: `git checkout <last-green-commit> -- <files>` for modified and deleted files, and delete created files by name, using the commit message list. **Never** `git reset --hard` or `git clean -fdx`, and never touch the three frozen `projects/` files. After any revert, rerun the baseline and confirm the `projects/` checksum still matches the external backup.

## 14. Success criteria

- The gate set is green at every step; the test baseline is 76 plus only the documented additions.
- With the shipped `extensions.json`, behavior and every prompt hash equal the pre-Phase-6 state, until a human-approved feature commit (6.1.6) replaces the file.
- Adding one entry to `extensions.json` adds a dimension (E1) or an improve option (E2) with no code edit, demonstrated by tests that use temporary extension files. A new dimension is reachable end to end; a new improve option is reachable through the API and CLI path, and in the UI only after a separately approved UI step.
- Old analysis caches are handled without migration (section 4.6).
- No new modules, no route or API change, no `index.html` change; `layers.json` unchanged; facade 150 lines or fewer with no guarded re-export.
- `ARCHITECTURE.md` documents the extension points and the new guarded names.
- Actual effort for E1 and E2 is recorded.

## 15. Open questions for the human

1. **Stale caches:** is "not rated" with a denominator the behavior you want, or should a stale cache force re-analysis (which would add a long-running action and a progress requirement)?
2. **E1 end point:** stop at 6.1.4 (mechanism proven by tests), or add a real dimension through 6.1.5 and 6.1.6? If so, which dimension?
3. **UI for E2:** do you want a separate step that renders improve options from data, or API and CLI only for now?
4. **Fail-loud:** confirm that an invalid `extensions.json` stops the app at import.
5. **Limits:** confirm the integers in section 4.1 (file 65536 bytes; 50 entries; label 60; description 400; instruction 2000).
6. **Scope:** confirm that E3, E4, and E5 are deferred, and name the next feature you actually want to add, so the plan can be sized to it.
7. **Handoff brief:** where should `PHASE6_HANDOFF.md` live so the plan can name its path?

## 16. Execution order

1. The human reviews and approves this plan. **Stop until then.**
2. Phase 6.0, all steps; stop at the human checkpoint.
3. 6.1, then 6.2, one numbered step per turn; 6.1.5 and 6.1.6 only with approval.
4. Deferred points need their own plan and review. Phase 5 stays a separate decision.

## 17. Disposition of the v2 review findings

| v2 finding | Resolved in |
| --- | --- |
| B1 E3 Option 1 inert; v2's "B1 resolved" claim false | Scope reduced; E3 deferred with exact requirements (3.2); the false claim removed |
| B2 6.0.3 stops on unrecorded differences | Section 4.2 rows for source object and chat dispatch; design names win for data field names only |
| B3 6.1.5 bundles a feature into a baseline commit | Rule C; 6.1.5 and 6.1.6 split; baseline entries keyed by extensions hash (6.0.5, gate 23) |
| E2 "rejected as before" is false | 6.0.7 characterization; 6.2.2 |
| Success criterion and risk table overstate reach | Section 1 reach; section 14 |
| `[VERIFY]` items resolvable now | Section 2 reported citations; 6.0.4 confirms |
| Gate 23 cannot verify approval | Stated limit in gate 23 and the risk table |
| Stale-cache fields vs same output format | Section 4.6: only stale payloads gain fields |
| `CHAT_ACTIONS` vs `chat.HANDLERS`; route predicate input | Deferred with E3 and E4 |
| Fail-loud single point of failure | Risk table; open question 4 |
| Gates 1 to 13 and 15 to 17 undefined; handoff unlinked | Section 8.1 table; section 0 |
| No problem statement; goals overpromise | Section 1 |
| Line 5 claim outruns evidence | Status line rewritten |
| Nits: EGM unexpanded, source of "export again", gate 6 | Section 0 terms; revision check; gate 6 row |
