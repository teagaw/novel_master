# Phase 6 Extensibility Plan v2

Target: `products/novel_master/` (Novel Studio backend after Phases 0 to 4)

Status: v2, for EGM review. It resolves the nine blockers and fifteen majors of the consolidated review of v1. **No Phase 6 code is written until this plan is reviewed and approved by the human.** Approval of this plan **excludes E5** (section 7, Phase 6.5).

**Revision check:** the title and this status line must both say v2. If either says v1, you have a stale copy; export again from the link.

## 0. How to read this plan

### Source of facts

Facts about the repository come from the Phase 6 handoff brief (`PHASE6_HANDOFF.md`) and from the EGM review reports of v1. Some reviewers read code; others did not. Where reports disagree, this plan treats the fact as unconfirmed. Items marked **\[VERIFY\]** are confirmed or rejected in Phase 6.0. If the code or `EXTENSIBILITY_DESIGN.md` disagrees with this plan in a way section 4.2 does not already record, the executing agent stops and reports (rule 4).

### Terms

| Term | Meaning |
| --- | --- |
| EGM review | The project's multi-reviewer review process. Findings are graded with the iron-hand rule: a blocker needs the step, the concrete failure path, and the gate visibility |
| Executing agent | The AI coding agent that runs this plan |
| Human | The project owner, who approves plans, baselines, and open decisions |
| Guarded name | A name that is either a test patch target (`monkeypatch.setattr` or `mock.patch`) or any module-level non-callable value. Listed in `refactor_snapshots/guarded_names.json`. Always accessed as `module.name` (Rule A) |
| Frozen at import | Evaluated once at import and never moved to call time (`llm.API_KEY` and `llm.BASE_URL`, after both `load_dotenv` calls) |
| Baseline table | Per-file test counts in `REFACTOR_NOTES.md` section 0.9, as updated at 4.x; gate 1 compares against it |
| Gate 14 | `core.py` imports only the standard library and no project module (AST check) |
| Gate 20 | Entry-point replay: `refactor_snapshots/replay_entry_points.py` replays the recorded terminal entry points and compares with `entry_points.json` |
| `GEN_LOCK` | The generation lock in `web_ui.py`; it stays there |

### Authoritative documents (paths relative to the repository root unless noted)

`products/novel_master/EXTENSIBILITY_DESIGN.md`, `REFACTOR_MAP.md`, `REFACTOR_NOTES.md`, `ARCHITECTURE.md`, `layers.json` (all under `products/novel_master/`); `docs/superpowers/plans/Novel Studio Modularization Plan v5.md`; `docs/superpowers/reviews/` for review reports; snapshot and gate scripts under `products/novel_master/refactor_snapshots/`.

## 1. Goal, non-goals, scope

### Goal

Make adding an analysis dimension, improve option, chat action, web route, or LLM provider a change in one place, with default behavior and default prompts unchanged.

### Non-goals

- No arbitrary plugins, package system, dynamic imports, or configuration that executes code.
- No data migrations. Stale caches are marked, not rewritten (section 4.7).
- No free changes to prompt text. Prompts are byte-identical in the default configuration.
- No paid services, no new dependencies, free-tier models only.
- No Phase 5 work (facade removal, `web_ui.py` split) and no frontend rewrite.
- No automatic long-running behavior is added in Phase 6 (see section 4.7).
- No changes to `projects/`, `config.json`, `genres.json`, `characters.json`, or skill markdown.

### User requirements to preserve

- Analysis stays critical: 3 to 5 issues minimum, ratings, point breakdown, editable improvement plan.
- `analyze_novel` and `analyze_scene` keep the same output format.
- Skills stay always loaded and used.
- Chat stays proposal-only: the user confirms every action; history is per scene and persistent.
- Long-running actions show progress and an ETA.
- The user's prose is canon.
- Deletion uses simple confirmation; the app opens in Chrome; the home page keeps Continue, Start New, and Improve.

### Scope

| Step group | Content | Approval |
| --- | --- | --- |
| 6.0 | Prerequisites: gate infrastructure, snapshots, mapping, reconciliation | Human checkpoint after 6.0 |
| 6.1 to 6.4 | E1 to E4 | One numbered step per commit; human decision at 6.3.1 |
| 6.5 | E5 providers | **Separate human approval and a fresh review**; excluded from approval of this plan |
| Phase 5 | Facade removal, `web_ui` split | Separate decision, not part of Phase 6 |

The human may stop after any of 6.1, 6.2, 6.3, or 6.4; each is independently valuable.

## 2. Current state

**Reported by the handoff:**

- Branch `refactor/modularize`, HEAD `7b570ea`; tags `pre-refactor` (`205eee9`) and `refactor-phase4-done` (HEAD).
- Layers (`layers.json`, 16 modules plus 2 exempt): L0 `core`; L1 `llm`, `scenes`, `skills`, `state`; L2 `canon`, `structure`, `events`; L3 `analysis`, `generation`, `hints`; L4 `chat`, `projects`; L5 `import_pipeline`; L6 `web_ui`, `cli`; exempt `studio.py` (facade, 103 lines, 82-name surface) and `backfill_events.py`.
- `core.py` holds `BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, paths, and pure helpers.
- Baseline: from `products/novel_master`, `python -m pytest -q -p no:cov` gives **76 passed, 1 deselected**; the chat test file counts 16 of those.
- 12 guarded names plus external `builtins.input`; 58 patch sites in `transition_table.json`.
- `projects/` checksum `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files. Three pre-existing dirty files under `projects/` are frozen and never staged.
- The server stays stopped on port 8765. The slow test `test_generate_one_stream` stays deselected and never runs against real data. `generate_one_stream` stays in `web_ui.py` as recorded debt.
- Pitfalls already met: generated module headers omitted imports; a function's home is decided by `REFACTOR_MAP.md`, not by intuition; the facade needed an explicit compaction step; guarded-named locals must not be reintroduced in scripts; gate 18 is historical and is not run.

**Reported by the v1 reviewers (verified by at least one reviewer unless noted):**

- `refactor_snapshots/prompt_snapshot.py` line 16 hardcodes `prompt_baseline.json`. No `prompt_baselines.json` and no `test_extensibility.py` exist.
- The chat confirm path: `/api/chat` calls `split_chat_reply` at proposal time and returns actions to the frontend; the only application path reported is `/api/save_plan` → `analysis.save_analysis_plan`, hardwired to `rewrite_plan` with only `scene` and `plan`. **One reviewer states this as fact; another did not open the code. \[VERIFY in 6.0.4.\]**
- `_validate_action` contains `rewrite_plan`-specific argument validation **\[VERIFY\]**.
- `DIMENSION_KEYS` is reportedly a set **\[VERIFY\]**; hash randomization makes set iteration order unstable across processes.

## 3. Alternatives considered

Costs are qualitative; nothing here is measured.

| Option | Cost per new feature | Risk | Scalability | Decision |
| --- | --- | --- | --- | --- |
| A. Code-only registries (no data file) | Edit code and tests for every addition | Lowest parsing risk; every addition needs a code change and review | Fine for few additions, poor for many | Kept for handlers and routes, which must be code |
| B. Extend the existing data-only patterns (skills markdown, `genres.json`) | One file edit | Skills inject prose into prompts; they cannot add a rated dimension to the normalized output, a structured action, or a route | Good for prose guidance only | Kept as is for prose; rejected for E1 to E4 |
| C. Data file plus code registries (this plan) | One data entry for E1 to E3 (plus one handler for E3); one tuple for E4 | Adds a loader, validation, and a cache signature; typos fail loudly at import | Works for dozens of entries per section | **Chosen** |
| D. Executable configuration or plugin modules | Lowest for authors | Runs arbitrary code; weakens stdlib-only `core`, testability, and the frozen-prompt guarantee; needs sandboxing | High, but unsafe | Rejected (non-goal) |
| E. E1 only, defer the rest | One mechanism, smallest change | Routes, actions, and options still need code edits | Leaves most friction | Allowed as a stopping point after 6.1 |

## 4. Target design

### 4.1 Data contract: `extensions.json` (v1)

Lives at `products/novel_master/extensions.json`. The shipped file is exactly the bytes `{"version": 1}` followed by one LF, UTF-8, so default behavior equals today's. The field names below are **working names**; section 4.2 explains how they map to the design's names.

| Section | Entry fields | Consumed by |
| --- | --- | --- |
| `dimensions` | `key`, `label`, `description` | E1: schema in `analysis_prompt`, `normalize_analysis`, cache signature |
| `improve_options` | `key`, `label`, `instruction` | E2 |
| `chat_actions` | `key`, `label`, `description`, `handler` (a key in `chat.HANDLERS`) | E3 |

**Validation rules** (standard library only, in `core`):

1. JSON only; no dynamic imports; no code execution.
2. `version` must be `1`. Unknown top-level keys and unknown entry fields are errors.
3. Keys match `^[a-z][a-z0-9_]{1,31}$` and are unique within a section.
4. An extension key may not equal a base key. Extensions add; they never override.
5. **Limits**, stored in the guarded value `core.EXTENSION_LIMITS`: file size at most 65536 bytes; at most 50 entries per section; `label` 1 to 60 characters; `description` 1 to 400; `instruction` 1 to 2000; `handler` matches `^[a-z][a-z0-9_]{1,63}$`. These integers are decisions for the human to confirm (section 15).
6. A missing file means no extensions. A present but invalid file raises `ExtensionsError` at import, with a message naming the file, the section, and the entry.

Base dimensions, options, and actions stay defined in code; extension entries are appended in file order.

### 4.2 Deliberate differences from `EXTENSIBILITY_DESIGN.md`

These are decided here. Step 6.0.3 stops only on differences not listed below.

| Topic | Design (as reported) | This plan | Reason |
| --- | --- | --- | --- |
| Malformed file | Falls back to empty lists | `ExtensionsError` at import | A typo must not silently disable an extension |
| Unknown fields | Dropped | Error | Typos must be visible |
| Shipped file | Generated from the base constants | `{"version": 1}` plus LF | Default equals today by construction |
| Prompt baseline | Edited in the feature commit | Separate human-approved baseline commit (Rule C) | Gate 2 would otherwise be red or edited |
| Field names | `analysis_dimensions`, `prompt_hint`, `default_weight`, chat `name` | Working names in 4.1 | Step 6.0.3 maps them; **the design's names win** |

Extra design fields (`prompt_hint`, `default_weight`) are accepted only if 6.0.3 shows how they feed the schema and the point total **without changing default output**; otherwise they are rejected as unknown fields.

### 4.3 Extension points

| Point | Home | New guarded names | Default preserved by |
| --- | --- | --- | --- |
| E1 dimensions | `core` loader; `analysis` schema and cache | `core.EXTENSIONS`, `core.EXTENSION_LIMITS`, `core.DIMENSION_ORDER` | Empty shipped file; byte-identical prompt (gate 2) |
| E2 improve options | `core.IMPROVE_OPTIONS`, derived | none beyond E1's | Empty shipped file |
| E3 chat actions | `chat.HANDLERS` plus data | `chat.HANDLERS` | Existing behavior moved into the registry unchanged; byte-identical chat prompt |
| E4 web routes | `ROUTES` in `web_ui.py` | `web_ui.ROUTES` | API snapshot diff empty (gate 22) |
| E5 providers | `PROVIDERS` in `llm.py` | `llm.PROVIDERS` | Separate approval |

### 4.4 Layer impact

No new modules. `core` reads the JSON with the standard library, so gate 14 stays valid. `analysis`, `chat`, and `import_pipeline` read `core.EXTENSIONS` through the module. `chat` validates handler names itself because `core` cannot import `chat`. If any step needs a new module or an upward or sideways import, stop and report; `layers.json` and `test_architecture.py` change only with explicit human approval.

### 4.5 Prompt policy

Prompts are byte-identical in the default configuration. A prompt hash changes only in a **baseline commit** (Rule C).

### 4.6 API baseline policy

Gate 22 compares against the latest approved API baseline listed in `refactor_snapshots/api_baselines.json`. A deliberate change to the API (for example a confirm endpoint in 6.3.3) is made only in an **API baseline commit** (Rule G).

### 4.7 Dimension order, cache signature, stale caches

- **Order.** `core.DIMENSION_ORDER` is an ordered tuple: the base dimensions in an explicit order written in code, then extension dimensions in file order. `DIMENSION_KEYS` is derived from it (its current type is **\[VERIFY\]**). The prompt schema and the signature read `DIMENSION_ORDER`, never set iteration.
- **Signature.** The signature is the SHA-256 of the dimension keys joined with LF, UTF-8, in order. Every new analysis cache write stores it. A cache without a signature is treated as written under the base dimensions.
- **Stale cache.** On read, a cache whose signature differs from the current one is marked stale. The payload gains provisional fields `stale`, `missing_dimensions`, `rated_total`, and `rated_denominator`; missing dimensions are "not rated". No file is rewritten.
- **No new long-running action.** Stale caches are **not** re-analyzed automatically. Re-analysis stays user-initiated through the existing action, so Phase 6 adds no progress or ETA requirement. Showing stale status in `index.html` is out of scope; it appears in API payloads and CLI text, and a UI step needs a separate human decision (section 15).
- The runtime cache write into a scene's meta JSON is app behavior; rule 6 forbids the **executing agent** from editing files under `projects/`, and all tests write only under `tmp_path`.

### 4.8 Route entry

A `ROUTES` entry is `(method, path_or_predicate, handler)`. A string `path` matches exactly after the query string is stripped (the design's `(method, path, handler)` is this case); a predicate is a callable taking the path and returning a boolean, used for prefix or other conditions the existing chain has. Step 6.4.1 lists every condition in the chain and stops if one is not expressible.

### 4.9 Facade

No new re-exports of guarded names. The facade stays at 150 lines or fewer (currently 103), with `__all__` equal to its surface.

## 5. Rules that prevent false greens

Carried forward unchanged:

- **Rule A.** Every reader of a guarded name accesses it as `module.name`; never `from M import <guarded>`, never `studio.<moved guarded>`. Includes tests and scripts.
- **Rule B.** Patch targets move with their readers in the same commit. **Break-the-mock** for each patch target (gate 7): a callable fake that raises, or an invalid value for data (for example a nonexistent path). A test that still passes with a broken mock is not exercising it. Named exemptions record the per-test invalid value used instead.

New or amended in Phase 6:

- **Rule C (prompt baseline protocol).** Prompt hashes change only in a baseline commit: a separate, human-approved commit that adds a new baseline file, adds an approved entry to `prompt_baselines.json` recording the approval, and changes nothing else. The original `prompt_baseline.json` is never edited.
- **Rule D (default equals today).** With the shipped `extensions.json`, every derived value (`DIMENSION_ORDER`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, the chat action list, the route table) equals its pre-Phase-6 value. A test asserts this.
- **Rule E (derived values).** Derived values are computed once at import. A test that patches only `core.EXTENSIONS` changes nothing. Tests patch the derived guarded names (`core.DIMENSION_ORDER`, `core.DIMENSION_KEYS`, `core.IMPROVE_OPTIONS`) together, and the derivations live in pure functions (for example `core.build_dimension_order(extensions)`) that are unit-tested with explicit inputs.
- **Rule F (import-complete headers).** Before any function body changes or moves, the module header is checked with the gate 26 checker (fresh-interpreter import plus an AST check for undefined bare names).
- **Rule G (API baseline protocol).** The API baseline changes only in an API baseline commit: separate, human-approved, adds a new baseline file and an approved entry to `api_baselines.json`. The original `api_baseline.json` is never edited.
- **Rule H (gate activation).** A gate is active only from the numbered step that creates every artifact it needs, and the gate matrix names that step. A gate that cannot run is a failure, never a skip.

## 6. Rules for the executing agent

Put these at the top of the task prompt.

1. Follow Rules A to H.
2. **One numbered step per commit.** After each step: run the active gates, commit if green, list files **created, modified, and deleted** in the commit message, then end the turn.
3. **Move, don't rewrite**, except where a step explicitly changes behavior. Allowed edits in untouched code: import lines and `module.` qualifiers required by Rule A.
4. **Stop and report** (append to `REFACTOR_NOTES.md` under `## Blocked`, make no further changes, end the turn) if a step needs a new module, an upward or sideways import, a new dependency, a prompt or API change outside a baseline commit, or if the code or `EXTENSIBILITY_DESIGN.md` differs from this plan in a way section 4.2 does not record.
5. **Prompts and the API are frozen** outside baseline commits (Rules C and G).
6. **Never edit** `projects/`, `config.json`, `genres.json`, `characters.json`, or skill markdown. The three pre-existing dirty files under `projects/` are never staged.
7. **No new dependencies; no paid services.**
8. **If a gate fails, revert the step** (section 13).
9. **Bugs found on the way go in `REFACTOR_NOTES.md`.** Do not fix them.
10. **Never start the web server on port 8765.** Anything that needs a server uses an ephemeral port (port 0).
11. **Never run the slow test against real data.**
12. **Phase 5 is not part of this plan.**
13. **Work on a new branch `phase6/extensibility`** created from the tag `refactor-phase4-done`; tag `phase6-step-N` after each green step.
14. **Do not implement Phase 6 until the human approves this plan.**

## 7. Phases

### Phase 6.0: Prerequisites (no behavior change)

- **6.0.1 Baseline.** Create the branch from `refactor-phase4-done`. Run the full gate set and record: 76 passed / 1 deselected, prompt snapshot match, checksum, entry-point replay. Confirm the code tree is clean (the three frozen `projects/` files excepted) and the server is stopped.
- **6.0.2 Apply the section 10 amendment** to `docs/superpowers/plans/Novel Studio Modularization Plan v5.md`. Documentation only; no code or gate change.
- **6.0.3 Reconcile the design.** Read `EXTENSIBILITY_DESIGN.md` and compare it with sections 4.1 to 4.9. Write `PHASE6_RECONCILIATION.md` with the design's real field names and the mapping from this plan's working names (the design's names win). The differences listed in section 4.2 are already decided; **any other difference is a stop-and-report.**
- **6.0.4 Map** into `PHASE6_MAP.md`: the exact shape and type of `core.DIMENSION_KEYS` (set or ordered), `core.IMPROVE_OPTIONS`, and `CHAT_ACTIONS`, and every reader of each; `_validate_action` and its `rewrite_plan`-specific validation; the **real chat confirm path end to end** (`/api/chat`, `split_chat_reply`, what the frontend sends, `/api/save_plan`, `analysis.save_analysis_plan`, `rewrite_plan`); every reader and writer of the analysis cache and what happens when a dimension is missing (raise or zero); every place `index.html` hardcodes dimension names, improve options, or action types; whether `chat_prompt` enumerates actions; whether any existing test exercises HTTP routes; every condition in the `do_GET` and `do_POST` chain; and whether the handler class can run on an ephemeral port without editing `web_ui.py`. Record frontend findings; do not edit `index.html`.
- **6.0.5 API snapshot (gate 22).** Specification: serve the `web_ui.py` handler class (**\[VERIFY name\]**) in a thread on `127.0.0.1` port 0, never 8765. Pin `core.BASE` to a temp copy of a minimal fixture project (never the real `projects/`) **before** the server starts, and mock `llm.llm_call` globally. Record, in a JSON file sorted by method and path, the status and full body for every GET route and, for every POST route, one valid and one invalid input; normalize volatile fields (timestamps, ids) and list the normalization **\[VERIFY which fields\]**. The inventory must be non-empty and match the route count from 6.0.4. Run twice and require identical output. Commit `refactor_snapshots/api_snapshot.py`, the immutable `api_baseline.json`, and `api_baselines.json` seeded with that baseline. If the handler cannot run without editing `web_ui.py`, stop and report.
- **6.0.6 Prompt baseline index (gate 23).** Create `refactor_snapshots/prompt_baselines.json` seeded with the current `prompt_baseline.json` entry and a record naming it the Phase 4 baseline. Rewire `prompt_snapshot.py` (reported to hardcode the baseline path at line 16) to read the index and compare against the latest approved entry. Prove it works with a scratch copy: an unmodified tree is green; a one-character prompt change turns it red; a new baseline file plus an approved entry turns it green; and `prompt_baseline.json` is byte-unchanged throughout (record its SHA-256). No prompt string changes in the repository.
- **6.0.7 Header checker (gate 26).** Create `refactor_snapshots/check_headers.py`. For each module path given, it (1) imports the module in a fresh interpreter from `products/novel_master`, and (2) runs an AST check that reports any loaded bare name not bound by an assignment, import, definition, argument, loop or `with` or `except` target, comprehension target, `global`/`nonlocal`, or builtin. Command: `python refactor_snapshots/check_headers.py <module files>`; exit status is nonzero on any finding. Run it against all current modules and record the result; document any false positive in an allowlist with a reason (the scoping is heuristic, and this limit is recorded in the script's header). **Prove the gate can fail** with a scratch module that omits an import.
- **6.0.8 `test_extensibility.py` (gate 21).** Create the file with the cache characterization test: an old-format cache fixture (no signature) is loaded and normalized, recording current behavior including any degraded path; all writes under `tmp_path`. Update the baseline table in the same commit (76 to 77).

**Exit gate:** all gates green; `PHASE6_RECONCILIATION.md`, `PHASE6_MAP.md`, the API snapshot, the baseline index, the header checker, and `test_extensibility.py` committed. **Human checkpoint: stop and send `PHASE6_RECONCILIATION.md`, `PHASE6_MAP.md`, and the proofs from 6.0.5 to 6.0.7.**

### Phase 6.1: E1 analysis dimensions

- **6.1.1 Loader.** In `core.py`: add `EXTENSIONS`, `EXTENSION_LIMITS` (the integers of section 4.1), `ExtensionsError`, the validation rules, the pure `build_dimension_order`, and `DIMENSION_ORDER`; derive `DIMENSION_KEYS` from it. Create `extensions.json` with the exact bytes of section 4.1 and record its SHA-256 as a single hex line in `refactor_snapshots/extensions_default.sha256`. Add rows for `core.EXTENSIONS`, `core.EXTENSION_LIMITS`, and `core.DIMENSION_ORDER` (owner, readers, patch sites, phase) to `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md` in this commit. With the shipped file, every derived value equals today's (Rule D).
- **6.1.2 Data-driven schema.** Generate the dimension schema section of `analysis_prompt` from `core.DIMENSION_ORDER` with **byte-identical output** in the default configuration. Gate 2 stays green with no baseline change.
- **6.1.3 Signature and stale marking.** Implement section 4.7 in the cache read and write paths found in 6.0.4. The 6.0.8 test must pass unchanged for base-only caches.
- **6.1.4 Extension tests** in `test_extensibility.py` (baseline table updated in the same commit): a temporary extension adds a dimension; the prompt contains it; normalization accepts it; `analyze_novel` and `analyze_scene` return the same format; the minimum-issues rule still holds; an old cache is marked stale with the right missing dimensions and denominator; the signature is stable across two interpreter runs; missing, invalid, colliding-key, unknown-field, and oversize files behave as in section 4.1, and the error message names file, section, and entry.
- **6.1.5 Optional baseline commit (human approval required).** Add one real dimension to the shipped file and a new prompt baseline per Rule C, updating the recorded SHA-256 in the same commit. Without approval, E1 ends at 6.1.4.

### Phase 6.2: E2 improve options

- **6.2.1** Derive `core.IMPROVE_OPTIONS` from the base options plus `improve_options` through a pure function; with the shipped file it equals today's; every reader uses `core.IMPROVE_OPTIONS` (Rule A).
- **6.2.2** Tests: a temporary extension adds an option; `improve_scene` uses its instruction; unknown keys are rejected as before; default equality (Rule D); break-the-mock.

### Phase 6.3: E3 chat actions

- **6.3.1 Decision step (no code).** From the 6.0.4 map, write `PHASE6_E3_DECISION.md` stating the real confirm path and offering two options. **Option 1, confirm dispatch:** the real confirmation path calls `chat.HANDLERS[type]` with the action's type and arguments; this needs an API baseline commit and human approval. **Option 2, proposals only:** actions are data-validated, offered, and recorded, while application stays hardwired to `rewrite_plan`; the success criterion for E3 narrows accordingly. Stop for the human's choice.
- **6.3.2 Registry.** `chat.HANDLERS` maps each key to a record with a `validate` and an `apply` callable. Move the `rewrite_plan`-specific validation out of `_validate_action` into its record; generic validation stays. The existing chat tests (16 in the baseline) pass with only patch-target edits, and the chat prompt's action list is generated from the registry in the same order and is byte-identical (gate 2). Record `chat.HANDLERS` in the three guarded records in this commit (gate 25).
- **6.3.3 Confirm dispatch (Option 1 only).** Wire the real confirmation path to `chat.HANDLERS[type].apply`, keeping `/api/save_plan` behavior for `rewrite_plan` identical. Gate 22 changes only through an **API baseline commit** (Rule G) with recorded human approval.
- **6.3.4 Invariant tests.** Every extension action has a handler; `chat.py` raises at import, naming the entry, if one is missing; **proposing an action never calls any `apply`** (recording mock); unknown action types are rejected; and under Option 1, confirming calls exactly one `apply` **through the real confirmation path** (an HTTP test on an ephemeral port, not a direct call into `chat.HANDLERS`).

### Phase 6.4: E4 web routes

- **6.4.1 Expressibility audit (no code).** List every condition in the `do_GET` and `do_POST` chain and map each to a string path or a predicate (section 4.8). If any is not expressible, stop and report.
- **6.4.2 Route table.** Convert the chain to a `ROUTES` list preserving the existing order and matching semantics. `GEN_LOCK` stays in `web_ui.py`. Record `web_ui.ROUTES` in the three guarded records in this commit (gate 25). **Gate 22 must show an empty diff.**
- **6.4.3 Tests.** A route added by patching `web_ui.ROUTES` is served on an ephemeral-port server; a shadowed route resolves to the first match; an unmatched path behaves as before; break-the-mock.

### Phase 6.5: E5 providers (separate approval)

Not specified step by step. Before it is written the human approves it, the plan is re-reviewed with attention to the call path and the frozen-at-import values, and the scope is limited to **free-tier** adapters. Constraints that already hold: `llm.API_KEY` and `llm.BASE_URL` stay evaluated at import with the default provider's values byte-identical; selecting a provider never moves config reads to call time; `llm.PROVIDERS` is a guarded name.

## 8. Gates

All modularization gates stay active exactly as in the handoff table (gates 1 to 5, 7 to 17, and 20); gate 18 is historical and is not run. Gate 1 compares against the baseline table as updated by the commits that add tests. A gate that cannot run is a failure (Rule H).

**Gate 7 (break-the-mock)** runs `refactor_snapshots/break_the_mock.py` for every moved or new patch target, with named exemptions recorded.

**Gate 9 in Phase 6.** Forbidden changes: `projects/` (the three frozen files are never staged), `config.json`, `genres.json`, `characters.json`, and skill markdown. Allowed: code, tests, documents, `refactor_snapshots/`, and `extensions.json` (created at 6.1.1; later changed only in an approved baseline commit).

**New gates**

- **21.** `test_extensibility.py` passes.
- **22.** The API snapshot diff against the latest approved entry of `api_baselines.json` is empty.
- **23.** Baseline protocol. (a) Gate 2 compares against the latest approved entry of `prompt_baselines.json`, and `prompt_baseline.json` is byte-unchanged. (b) `api_baseline.json` is byte-unchanged. (c) A change to either index appears only in a baseline commit that also records the human's approval in `REFACTOR_NOTES.md`.
- **24.** Default equals today: the shipped `extensions.json` bytes equal the recorded bytes, their SHA-256 equals `refactor_snapshots/extensions_default.sha256`, and loading yields exactly the base dimensions, options, and actions.
- **25.** Guarded records: every new guarded name appears in `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md` in the commit that creates it.
- **26.** `check_headers.py` passes for every new or modified module.

**Phase matrix**

| Gates | Active from | Created by |
| --- | --- | --- |
| 1 to 5, 7 to 17, 20 | 6.0.1 | Existing |
| 22 | 6.0.5 | 6.0.5 |
| 23 | 6.0.6 | 6.0.6 |
| 26 | 6.0.7 | 6.0.7 |
| 21 | 6.0.8 | 6.0.8 |
| 24, 25 | 6.1.1 | 6.1.1 (gate 25 also checks 6.3.2 and 6.4.2) |

## 9. Target scope and file boundaries

| Category | Files |
| --- | --- |
| Created | `extensions.json`; `refactor_snapshots/` items `api_snapshot.py`, `api_baseline.json`, `api_baselines.json`, `prompt_baselines.json`, `check_headers.py`, `extensions_default.sha256`; `test_extensibility.py`; `PHASE6_RECONCILIATION.md`, `PHASE6_MAP.md`, `PHASE6_E3_DECISION.md`; new baseline files (approved baseline commits only) |
| Modified | `core.py`, `analysis.py`, `import_pipeline.py`, `chat.py`, `web_ui.py`, `refactor_snapshots/prompt_snapshot.py` (6.0.6), `guarded_names.json`, `transition_table.json`, `ARCHITECTURE.md`, `REFACTOR_NOTES.md`, the baseline table, the v5 plan document (6.0.2), and test files for patch-target moves |
| Needs separate human approval | `llm.py` (E5 only), `layers.json` and `test_architecture.py` (only if a new module is ever proposed), the API and prompt baselines |
| Never touched | `projects/`, `config.json`, `genres.json`, `characters.json`, skill markdown, `index.html`; the facade beyond its 150-line limit and the no-guarded-re-export rule |

## 10. Amendment to the Modularization Plan v5

Apply at step 6.0.2:

- **Gate matrix (section 7.1):** append the rows "22 | 6.0.5", "23 | 6.0.6", "26 | 6.0.7", "21 | 6.0.8", and "24, 25 | 6.1.1", and a note that Phase 6 runs on branch `phase6/extensibility`.
- **Decisions (section 11):** add: "Guarded values added in Phase 6: `core.EXTENSIONS`, `core.EXTENSION_LIMITS`, `core.DIMENSION_ORDER`, `chat.HANDLERS`, `web_ui.ROUTES`, and, if approved, `llm.PROVIDERS`. None is re-exported by the facade. Prompt and API baselines change only in separate, human-approved baseline commits. A missing `extensions.json` means no extensions; an invalid one fails loudly at import."
- **Success criteria (section 10):** add the criteria of section 14 below.
- **Baseline table (Phase 0.9):** update it in the same commit that adds each new test file, starting at 6.0.8 (76 to 77).

## 11. Tests and break-the-mock per extension point

| Point | Tests | Break-the-mock |
| --- | --- | --- |
| E1 | Default equality; temporary dimension in prompt and normalization; same format for `analyze_novel` and `analyze_scene`; stale cache with correct denominator; stable signature across runs; file validation errors name file, section, entry | Patch `core.DIMENSION_ORDER` and `core.DIMENSION_KEYS` to invalid values; the dimension tests must error |
| E2 | Default equality; temporary option used by `improve_scene`; unknown key rejected | Patch `core.IMPROVE_OPTIONS` to an invalid value |
| E3 | The invariants of 6.3.4; default chat prompt byte-identical | Make an `apply` raise; the confirm test must fail; patch `chat.HANDLERS` to an invalid value |
| E4 | Added route served; shadowed route first-match; unmatched path unchanged; API snapshot diff empty | Patch `web_ui.ROUTES` to an invalid value; the route tests must error |
| E5 | Specified after approval | Specified after approval |

## 12. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| A gate is active before its artifact exists | High (found in v1) | Rule H; "Created by" column |
| Prompt change cannot land, or a baseline gets edited | High | Rule C; 6.0.6; gate 23 |
| E3 registry is inert because confirmation is hardwired | Medium (disputed between reviewers) | 6.0.4 mapping; 6.3.1 human decision |
| Old caches display wrong totals | High | Section 4.7; 6.0.8; 6.1.4 |
| Cache signature unstable across processes | Medium | Ordered `DIMENSION_ORDER`, never set iteration; test across runs |
| Routing change silently reorders handlers | Medium | 6.0.5 snapshot; gate 22; 6.4.1 audit |
| Extension entry and handler drift | Medium | 6.3.4 invariants; import-time validation |
| One typo in `extensions.json` stops the app | Medium | Message names file, section, and entry; the check `python -c "import core"` run from `products/novel_master` reports it without starting the app; open question 5 |
| UI hardcodes the lists, so additions are invisible there | Medium | 6.0.4 audit; open question 3 |
| Module headers miss imports | Medium | Rule F; gate 26 |
| Guarded-name records go stale | Medium | Gate 25 |
| Effort estimates are wrong | Certain until measured | Record actual times for E1 to E3 |

## 13. Rollback

Work only on `phase6/extensibility`. To undo a failed step: `git checkout <last-green-commit> -- <files>` for modified and deleted files, and delete created files by name, using the commit message list. **Never** `git reset --hard` or `git clean -fdx`, and never touch the three frozen `projects/` files. After any revert, rerun the baseline and confirm the checksum above still matches the external backup.

## 14. Success criteria

- The gate set is green at every step; the test baseline is 76 plus only the documented additions.
- With the shipped `extensions.json`, behavior, every prompt hash, and the API snapshot equal the pre-Phase-6 state.
- Adding one entry to `extensions.json` adds a dimension (E1) or an improve option (E2), with no code edit. An E3 action needs one data entry and one registered handler under Option 1; under Option 2 it needs one data entry and is validated and offered only. An E4 route needs one `ROUTES` tuple. E5 needs one adapter and one `PROVIDERS` entry. Each is demonstrated by tests using temporary extensions.
- Old analysis caches are handled without migration (section 4.7).
- No new modules; `layers.json` unchanged; facade 150 lines or fewer with no guarded re-export.
- `ARCHITECTURE.md` documents the extension points and the new guarded names.
- Actual effort for E1 to E3 is recorded beside the design's estimates.

## 15. Open questions for the human

1. **Stale caches:** is "not rated" with a denominator the behavior you want, or should a stale cache force re-analysis (which would add a long-running action and a progress requirement)?
2. **E1 end point:** stop at 6.1.4 (mechanism proven by tests), or add a real dimension in a baseline commit (6.1.5)?
3. **UI:** if `index.html` hardcodes the lists, do you want a separate UI step, or API and CLI only for now?
4. **E5:** do you approve it for planning after E1 to E4?
5. **Fail-loud:** confirm that an invalid `extensions.json` stops the app at import.
6. **E3:** Option 1 or Option 2 (decided at 6.3.1 from the real confirm path).
7. **Limits:** confirm the integers in section 4.1 (file 65536 bytes; 50 entries; label 60; description 400; instruction 2000).
8. **Stopping points:** the plan allows stopping after any of 6.1 to 6.4; say if you want a fixed order.

## 16. Execution order

1. The human reviews and approves this plan. **Stop until then.**
2. Phase 6.0, all steps; stop at the human checkpoint.
3. 6.1, then 6.2, then 6.3 (stopping at 6.3.1 for the decision), then 6.4, one numbered step per turn.
4. E5 only after separate approval. Phase 5 stays a separate decision.

## 17. Disposition of the v1 review blockers

| v1 blocker | Resolved in |
| --- | --- |
| B1 E3 has no confirm-dispatch step | 6.0.4 mapping; 6.3.1 decision; 6.3.3; 6.3.4 |
| B2 Gate 21 before its test file | 6.0.8; matrix |
| B3 Baseline protocol has no creating step | 6.0.6; Rules C and H |
| B4 Gate 24 hash never recorded | 6.1.1; `extensions_default.sha256`; gate 24 |
| B5 No alternatives section | Section 3 |
| B6 Gate 25 fails at E3 and E4 | 6.3.2; 6.4.2 |
| B7 Gate 26 has no checker | 6.0.7 |
| B8 No string-length limits | Section 4.1, rule 5 |
| B9 Gate 9 not reconciled with `extensions.json` | Section 8, gate 9 in Phase 6 |
