# Phase 6 Extensibility Plan v6

Target: `products/novel_master/` (Novel Studio backend after Phases 0 to 4)

Status: v6, revision of v5 after its full EGM review. **Scope is E1 and E2, and both ship a real entry:** the analysis dimension `point_of_view` and the improve option `clarify_pov`, plus an approved UI step. E3 (chat actions), E4 (web routes), and E5 (LLM providers) stay deferred; section 3.2 records what each needs. **No Phase 6 code is written until the human approves this plan.** Section 17 disposes of the v5 review findings (three blockers) and keeps the earlier dispositions; section 18 records the decisions and the vocabulary.

**Revision check:** the title and this status line must both say v6. If either says v5 or earlier, you have a stale copy; use the copy in `docs/superpowers/plans/`, not an export.

## 0. How to read this plan

### Source of facts

Facts about the repository come from the Phase 6 handoff brief and the EGM review reports of v1 to v5, listed with their paths in section 18.3. Several reviewers cite file and line numbers from code they read (`index.html`, `web_ui.py`, `chat.py`, `import_pipeline.py`, `generation.py`, `analysis.py`). Those citations are **reported, not confirmed by the author of this plan**, except those marked author-verified in section 2; step 6.0.4 confirms or rejects each. No `[VERIFY]` markers remain in v5: every reported citation is listed in section 2. If the code or `EXTENSIBILITY_DESIGN.md` differs from this plan in a way section 4.2 does not record, the executing agent stops and reports (rule 4). A reader without project history should read the glossary and decision log in section 18 first.

### Terms

| Term | Meaning |
| --- | --- |
| EGM review | Elephant Goldfish Model review: the project's multi-reviewer review process. Findings are graded with the iron-hand rule: a blocker needs the step, the concrete failure path, and the gate visibility |
| Executing agent | The AI coding agent that runs this plan |
| Human | The project owner, who approves plans, baselines, and open decisions |
| Guarded name | A name that is either a test patch target (`monkeypatch.setattr` or `mock.patch`) or any module-level non-callable value. Listed in `refactor_snapshots/guarded_names.json`. Always accessed as `module.name` (Rule A) |
| Frozen at import | Evaluated once at import and never moved to call time (`llm.API_KEY` and `llm.BASE_URL`, after both `load_dotenv` calls) |
| Baseline table | Per-file test counts in `REFACTOR_NOTES.md` section 0.9, as updated at 4.x; gate 1 compares against it |

### Authoritative documents

Under `products/novel_master/`: `EXTENSIBILITY_DESIGN.md`, `REFACTOR_MAP.md`, `REFACTOR_NOTES.md`, `ARCHITECTURE.md`, `layers.json`, and the scripts and snapshots in `refactor_snapshots/`. Also `docs/superpowers/plans/Novel Studio Modularization Plan v5.md`, the review reports under `docs/superpowers/reviews/`, and the handoff brief at `docs/superpowers/PHASE6_HANDOFF.md`.

## 1. Problem, goal, non-goals, scope

### Problem

Adding a rated analysis dimension or an improve option currently means editing constants in `core.py` and the code and tests that read them, and any prompt change must pass the frozen-prompt gate. The author wants new features to be a data entry in one file without putting the frozen prompts, the API, or the data at risk.

### Goal

Make adding an analysis dimension (E1) or an improve option (E2) a data entry in one file, with default behavior and prompts unchanged in the default configuration. v5 ships two real entries through human-approved commits: the dimension `point_of_view` and the option `clarify_pov` (section 4.8). Neither needs a code edit at ship time.

### Reach

Reviewers with code access report that the analysis panel renders dimensions generically (`analysisHtml`, `index.html:1196-1207`), so the shipped dimension should work end to end; step 6.0.4 confirms this. The improve option reaches the API and, after the approved step 6.2.5, the UI. `cli.py` has no improve path and is out of scope. Stale caches show a stale badge in the API payload, which 6.2.5 renders in the UI. All of these claims are confirmed or rejected at 6.0.4.

### Non-goals

- No arbitrary plugins, package system, dynamic imports, or configuration that executes code.
- No data migrations. Stale caches are marked, not rewritten (section 4.6).
- No free changes to prompt text. Prompts are byte-identical in the default configuration; the two shipped entries change hashes only in approved baseline commits.
- No paid services, no new dependencies, free-tier models only.
- No change to any existing route. Payload shapes stay unchanged in the default configuration; the approved feature commits add the read-only stale fields of §4.6 to the analysis payload. One new read-only route (`/api/extension_options`) and the `index.html`/`web_ui.py` edits at 6.2.5 are approved in this plan.
- No Phase 5 work (facade removal, `web_ui.py` split beyond 6.2.5).
- No automatic long-running behavior (section 4.6).
- No changes to `projects/`, `config.json`, `genres.json`, `characters.json`, or skill markdown.

### User requirements to preserve

- Analysis stays critical: 3 to 5 issues minimum, ratings, point breakdown, editable improvement plan.
- `analyze_novel` and `analyze_scene` keep the same output format in the default configuration.
- Skills stay always loaded and used.
- Chat stays proposal-only, with persistent per-scene history.
- Long-running actions show progress and an ETA.
- The user's prose is canon.
- Deletion uses simple confirmation; the app opens in Chrome; the home page keeps Continue, Start New, and Improve.

### Scope

| Step group | Content | Approval |
| --- | --- | --- |
| 6.0 | Prerequisites: reconciliation, mapping, gate infrastructure | Human checkpoint after 6.0 |
| 6.1 | E1: loader plus the shipped `point_of_view` dimension | 6.1.5 and 6.1.6 need human approval |
| 6.2 | E2: the `clarify_pov` option, UI and stale badge | 6.2.3 and 6.2.4 need human approval; 6.2.5 is approved here |
| Deferred | E3, E4, E5 | Each needs its own plan and review (section 3.2) |

The human may stop after 6.1; 6.2 is included in v5 by decision Q6.

## 2. Current state

**Reported by the handoff:**

- Branch `refactor/modularize`; tag `pre-refactor` (`205eee9`); tag `refactor-phase4-done` marks the Phase 4 end (handoff HEAD `7b570ea`; the review commits follow it).
- Layers (`layers.json`, 16 modules plus 2 exempt): L0 `core`; L1 `llm`, `scenes`, `skills`, `state`; L2 `canon`, `structure`, `events`; L3 `analysis`, `generation`, `hints`; L4 `chat`, `projects`; L5 `import_pipeline`; L6 `web_ui`, `cli`; exempt `studio.py` (facade, 103 lines, 82-name surface) and `backfill_events.py`.
- `core.py` holds `BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, paths, and pure helpers.
- Baseline: from `products/novel_master`, `python -m pytest -q -p no:cov` gives **76 passed, 1 deselected**; the chat test file counts 16 of those.
- 12 guarded names plus external `builtins.input`; 58 patch sites in `transition_table.json`.
- `projects/` checksum `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files. The three frozen dirty files are named in section 18.4.
- The server stays stopped on port 8765. The slow test `test_generate_one_stream` stays deselected and never runs against real data. `generate_one_stream` stays in `web_ui.py` as recorded debt.
- Pitfalls already met: generated module headers omitted imports; a function's home is decided by `REFACTOR_MAP.md`; the facade needed an explicit compaction step; guarded-named locals must not be reintroduced in scripts; gate 18 is historical and is not run.

**Reported by the v1 to v4 reviewers (code citations; author-verified ones were read directly, the rest are confirmed in 6.0.4):**

- `refactor_snapshots/prompt_snapshot.py` line 16 hardcodes `prompt_baseline.json`; no `prompt_baselines.json` and no `test_extensibility.py` exist.
- `DIMENSION_KEYS` is a set; `CHAT_ACTIONS` is a set at `chat.py:20`.
- `import_pipeline.improve_scene` (line 132) and `generation.add_scene` (line 270) both compute `[core.IMPROVE_OPTIONS.get(o, o) for o in options if o in core.IMPROVE_OPTIONS]`. The `if o in core.IMPROVE_OPTIONS` filter makes the `.get(o, o)` fallback unreachable: an unknown option key is **silently dropped**, not passed through. **Author-verified.**
- The prompt schema at `analysis.py:184` hardcodes the dimension order `prose_quality, dialogue, pacing, character_voice, continuity, immersion, motivation, power_balance`. `DIMENSION_KEYS` is used in order-independent ways, never iterated into a prompt or a signature. **Author-verified.**
- `analysis.analyze_scene` (line 360) returns a cached payload on a scene-hash match before any model call; `analysis.save_analysis_plan` (lines 404–417) is a second writer of `meta["analysis"]`; `analysis.load_analysis` (line 419) returns the cached dict. **Author-verified.**
- `index.html:652-657` hardcodes six improve options; `index.html:1196-1207` renders dimensions generically.
- `web_ui.py` defines its own `BASE` at line 13 (relevant only to deferred E4).

## 3. Scope decision

### 3.1 Alternatives considered

Costs are qualitative; nothing here is measured.

| Option | Cost per new feature | Risk | Scalability | Decision |
| --- | --- | --- | --- | --- |
| A. Code-only registries (no data file) | Edit code and tests for every addition | Lowest parsing risk; every addition needs a code change and review | Fine for few additions | Kept for anything that must be code |
| B. Extend the existing data-only patterns (skills markdown, `genres.json`) | One file edit | Skills inject prose into prompts; they cannot add a rated dimension to the normalized output or a structured option | Good for prose guidance only | Kept as is; rejected for E1 and E2 |
| C. Data file plus derived values (this plan) | One data entry | Adds a loader, validation, and a cache signature | 200 entries, 1 MB file cap (human-confirmed in Q5) | **Chosen** |
| D. Executable configuration or plugin modules | Lowest for authors | Runs arbitrary code; weakens stdlib-only `core`, testability, and the frozen-prompt guarantee | High, but unsafe | Rejected (non-goal) |
| E. E1 only | One mechanism | E2 options still need code edits | Leaves option friction | Allowed as a stopping point after 6.1 |

### 3.2 Deferred extension points

| Point | Why deferred | What a future plan would need |
| --- | --- | --- |
| E3 chat actions | Reviewers report that the client renders a confirm button only for `rewrite_plan` (`index.html:1962-1969`), that "Accept" only fills a textarea, and that the only confirm POST is `/api/save_plan` with `{scene, plan}` (`web_ui.py:456-469`). A registry would be inert without a frontend change | A human-approved frontend step rendering a generic confirm and sending `{type, args}`; an API baseline protocol and snapshot; a test asserting the client request shape; a decision whether stored chat actions can carry `type` and `args` |
| E4 web routes | One tuple saved per route against an API snapshot gate and a condition audit; `/api/chat` query handling and `web_ui.BASE` complicate a clean matcher | An API snapshot on an ephemeral port; an expressibility audit of `do_GET` and `do_POST` |
| E5 LLM providers | Touches the call path and the frozen-at-import values | Its own plan and review; free-tier adapters only; `llm.API_KEY` and `llm.BASE_URL` stay frozen with byte-identical default values |

None is cancelled; each has no value until a feature needs it.

## 4. Target design

### 4.1 Data contract: `extensions.json` (v1)

Lives at `products/novel_master/extensions.json`. The default bytes are exactly `{"version": 1}` followed by one LF, UTF-8. The field names are **working names**; section 4.2 explains the mapping to the design's names.

| Section | Entry fields | Consumed by |
| --- | --- | --- |
| `dimensions` | `key`, `label`, `description` | E1: schema in `analysis_prompt`, `normalize_analysis`, cache signature |
| `improve_options` | `key`, `label`, `instruction` | E2: `improve_scene`, `add_scene`, and the 6.2.5 UI |

**Validation rules** (standard library only, in `core`):

1. JSON only; no dynamic imports; no code execution.
2. `version` must be `1`. Unknown top-level keys and unknown entry fields are errors.
3. Keys match `^[a-z][a-z0-9_]{1,31}$` and are unique within a section.
4. An extension key may not equal a base key. Extensions add; they never override.
5. **Limits**, stored in the guarded value `core.EXTENSION_LIMITS`: file size at most 1048576 bytes; at most 200 entries per section; `label` 1 to 60 characters; `description` 1 to 400; `instruction` 1 to 2000. These integers were confirmed by the human in Q5. `validate_extensions(data, *, path=None)` accepts the optional path so the byte-size limit can be enforced from the file; the commit-time pre-flight check and the route pass the shipped path.
6. A missing file means no extensions. A present but invalid file is logged at import through `core.log_failure`, naming the file, section, and entry, and the derived values fall back to the base ones so the app still starts. A commit-time pre-flight check (gate 24(d)) rejects an invalid shipped file before it can be committed.

Base dimensions and options stay defined in code; extension entries are appended in file order.

### 4.2 Deliberate differences from `EXTENSIBILITY_DESIGN.md`

Decided here. Step 6.0.3 stops only on differences not listed below.

| Topic | Design (as reported) | This plan | Reason |
| --- | --- | --- | --- |
| Malformed file | Falls back to empty lists | Pre-flight rejection at commit; runtime fallback with a named log through `core.log_failure` (Q4) | A typo must not enter a commit, but a runtime edit must not break the app |
| Unknown fields | Dropped | Error | Typos must be visible |
| Shipped file | Generated from the base constants | `{"version": 1}` plus LF until 6.1.6, then the approved file | Default equals today by construction |
| Prompt baseline | Edited in the feature commit | Separate human-approved baseline commit (Rule C) | Gate 2 would otherwise be red or edited |
| Source object | Values derived from `core.EXTENSIONS[...]` | Derived into `core.DIMENSION_ORDER` and `core.IMPROVE_OPTIONS` at import; schema and signature read `DIMENSION_ORDER` | Stable order; Rule E |
| Chat-action dispatch | `split_chat_reply` dispatches through `HANDLERS` | Out of scope (E3 deferred) | Section 3.2 |
| Field names | `analysis_dimensions`, `prompt_hint`, `default_weight` | Working names in 4.1; **the design's names win, for data field names only**; `label` is retained for improve-option entries because 6.2.5 renders it | 6.0.3 records the mapping and pins `label` as a working field |
| UI option list | Hardcoded in `index.html` | Data-driven at 6.2.5 | Human decision Q3; the UI step is approved in v5 |

Extra design fields (`prompt_hint`, `default_weight`) are accepted only if 6.0.3 shows how they feed the schema and the point total **without changing default output**; otherwise they are rejected as unknown fields.

### 4.3 Extension points

| Point | Home | New guarded names | Default preserved by |
| --- | --- | --- | --- |
| E1 dimensions | `core` loader; `analysis` schema and cache | `core.EXTENSIONS`, `core.EXTENSION_LIMITS`, `core.DIMENSION_ORDER` | Empty shipped file; byte-identical prompt (gate 2) |
| E2 improve options | `core.IMPROVE_OPTIONS`, derived | none beyond E1's | Empty shipped file until 6.2.4 |

### 4.4 Layer impact

No new runtime modules. `core` reads the JSON with the standard library, so gate 14 stays valid. `analysis` and `import_pipeline` read derived values through the module. 6.2.5 edits `web_ui.py` for one read-only route and `index.html` for rendering; no new module, dependency, or import edge is added. If any step needs a new module or an upward or sideways import, stop and report; `layers.json` and `test_architecture.py` change only with explicit human approval.

### 4.5 Prompt policy

Prompts are byte-identical in the default configuration. A prompt hash changes only in a **baseline commit** (Rule C). The two shipped entries change hashes at 6.1.5 and recompute them at 6.2.3.

### 4.6 Dimension order, cache signature, stale caches, load errors

- **Order.** `core.DIMENSION_ORDER` is an ordered tuple: the eight base dimensions in the order hardcoded at `analysis.py:184` (`prose_quality`, `dialogue`, `pacing`, `character_voice`, `continuity`, `immersion`, `motivation`, `power_balance`; 6.0.4 confirms it), then extension dimensions in file order. `DIMENSION_KEYS` stays a set derived from the tuple: every current reader's result is order-independent. The schema and signature read `DIMENSION_ORDER`, never set iteration.
- **Signature.** `core.analysis_signature()` is a pure function that reads `core.DIMENSION_ORDER` at call time and returns the SHA-256 of its keys joined with LF, UTF-8, in order, so patching `DIMENSION_ORDER` to base-only restores the base hash. `core.base_signature()` is a pure function returning the fixed hash over the eight base keys; it is a function, not a guarded value, so gate 25 does not apply. Writers that re-rate dimensions write `meta["analysis_signature"]` beside `meta["analysis"]`; the signature is not added to the returned analysis dict. **A writer that does not re-rate (for example `save_analysis_plan`) must preserve the stored signature, using `core.base_signature()` only when none is stored, and must never write the current signature.** A cache without a stored signature is treated as written under the base dimensions.
- **Stale cache and badge.** `load_analysis` is the only path that marks stale: a cache whose signature differs from `core.analysis_signature()` gains these fields in the dict it returns — `stale`, `missing_dimensions`, `rated_total`, `rated_denominator`. `missing_dimensions` is a JSON-safe sorted list of the current keys absent from the cached `dimensions` dict (never a Python `set`, because `/api/analysis/<n>` serializes this dict), `rated_total` the count of rated dimensions, `rated_denominator` the count of current dimensions. A base-only cache returns exactly today's dict. The fields exist only on the returned dict; no file is rewritten and `chat_context` keeps reading the raw cached dict. 6.2.5 renders the `stale` field as a badge in the UI (Q1).
- **Re-analysis.** `analyze_scene` treats a cache hit as valid only when the scene hash matches **and** `meta.get("analysis_signature", core.base_signature())` equals the current signature. On a mismatch it falls through to a fresh analysis and writes the new signature, so clicking Analyze re-rates an existing scene. No automatic long-running action is added. 6.0.4 must confirm the existing Analyze action's progress and ETA; if they are absent, stop and report under rule 4 rather than assuming coverage.
- **Load errors.** When the shipped file is invalid at runtime, `core.log_failure` names the file, section and entry, no extensions are loaded, and `/api/extension_options` returns an `error` string from a fresh validation. 6.2.5 renders that error so the user knows the file was ignored (Q4).
- The runtime cache write is app behavior. Rule 6 forbids the **executing agent** from editing files under `projects/`, and all tests write only under `tmp_path`.

### 4.7 Facade

No new re-exports of guarded names. The facade stays at 150 lines or fewer (currently 103), with `__all__` equal to its surface.

### 4.8 Shipped entries

At 6.1.5/6.1.6 the proposed `extensions.json` contains this dimension entry:

- `dimensions`: `key` `point_of_view`, `label` `Point of View`, `description` "Is the narrative viewpoint consistent and controlled? Flag head-hopping, unclear narrator, or unintended shifts in distance or knowledge."

At 6.2.3/6.2.4 the proposed file is **the 6.1.6 shipped file plus** this option entry:

- `improve_options`: `key` `clarify_pov`, `label` "Clarify point of view", `instruction` "Make the narrative viewpoint explicit and consistent. Remove head-hopping and any shift in what the narrator knows or perceives."

Both files stay inside the limits of section 4.1. If 6.0.3 changes the field names to the design's, only the field names change; the keys and text above do not.

## 5. Rules that prevent false greens

Carried forward unchanged:

- **Rule A.** Every reader of a guarded name accesses it as `module.name`; never `from M import <guarded>`, never `studio.<moved guarded>`. Includes tests and scripts.
- **Rule B.** Patch targets move with their readers in the same commit. **Break-the-mock** (gate 7) for each patch target: a callable fake that raises, or an invalid value for data. A test that still passes with a broken mock is not exercising it. Named exemptions record the per-test invalid value used instead.

New in Phase 6:

- **Rule C (prompt baseline protocol).** A shipped extension file gets a **baseline commit** first: a separate, human-approved commit that adds one entry to `prompt_baselines.json` — keyed by the file's SHA-256, with its prompt hashes and `extension_keys` stored inline and an approval reference — and **changes nothing else**. The file itself ships in a **separate feature commit** that changes only `extensions.json` and its recorded hash. **Each proposed file is the currently shipped file plus its new entries**, never a fresh file built from default bytes; the unchanged-hashes statement applies only when no dimension has shipped. The original `prompt_baseline.json` is never edited.
- **Rule D (default equals today).** With the default bytes — a missing file or the exact bytes of section 4.1 — every derived value equals its pre-Phase-6 value. A test asserts this from a temporary file; the rule is not claimed after a human-approved feature commit.
- **Rule E (derived values).** Derived values are computed once at import. A test that patches only `core.EXTENSIONS` changes nothing. Tests patch the derived guarded names together, and the derivations live in pure functions (for example `core.build_dimension_order(extensions)`) that are unit-tested with explicit inputs in 6.1.4 and 6.2.2.
- **Rule F (import-complete headers).** Before any function body changes, the module header is checked with the gate 26 checker.
- **Rule H (gate activation).** A gate is active only from the numbered step that creates every artifact it needs, and the gate matrix names that step. A gate that cannot run is a failure, never a skip.

## 6. Rules for the executing agent

Put these at the top of the task prompt.

1. Follow every rule in section 5.
2. **One numbered step per commit.** After each step: run the active gates, commit if green, list files **created, modified, and deleted** in the commit message, then end the turn.
3. **Move, don't rewrite**, except where a step explicitly changes behavior. Allowed edits in untouched code: import lines and `module.` qualifiers required by Rule A.
4. **Stop and report** (append to `REFACTOR_NOTES.md` under `## Blocked`, make no further changes, end the turn) if a step needs a new module, an upward or sideways import, a new dependency, a change to an existing route or to a payload shape outside the stale fields of §4.6, a prompt change outside a baseline commit, an edit to a frozen file outside 6.2.5, or if the code or `EXTENSIBILITY_DESIGN.md` differs from this plan in a way section 4.2 does not record.
5. **Prompts are frozen** outside baseline commits (Rule C).
6. **Never edit** `projects/`, `config.json`, `genres.json`, `characters.json`, skill markdown, or the three frozen files named in 18.4. `index.html` and `web_ui.py` may be edited only at 6.2.5.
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

- **6.0.1 Baseline.** Create the branch from `refactor-phase4-done`. Run the full gate set and record: 76 passed / 1 deselected, prompt snapshot match, checksum, entry-point replay. **Until 6.0.5, gate 2 runs against the existing hardcoded `prompt_baseline.json`; from 6.0.5 it uses gate 23(a).** Confirm the code tree is clean (the three frozen `projects/` files excepted) and the server is stopped.
- **6.0.2 Apply the section 10 amendment** to `docs/superpowers/plans/Novel Studio Modularization Plan v5.md`. Documentation only.
- **6.0.3 Reconcile the design.** Read `EXTENSIBILITY_DESIGN.md` and compare it with sections 4.1 to 4.8. Write `products/novel_master/PHASE6_RECONCILIATION.md` with the design's real field names and the mapping from this plan's working names. The differences in section 4.2 are already decided; **any other difference is a stop-and-report.**
- **6.0.4 Map and confirm** into `products/novel_master/PHASE6_MAP.md`: confirm or reject each reported code citation in section 2; restate the exact constants of section 4.1; the exact schema order at `analysis.py:184`; every reader and writer of `IMPROVE_OPTIONS` (both `import_pipeline.improve_scene` and `generation.add_scene`) and of `meta["analysis"]`, including `save_analysis_plan`; the six visible base-option labels from `index.html:652-657` plus the human label chosen for the seventh base key `add_characters`; the binding categories for `check_headers.py`; whether the existing Analyze action shows progress and ETA; whether the analysis panel renders dimensions generically; and which UI lists are hardcoded. Record frontend and E3/E4 findings as notes only; edit nothing. **Exception:** if the existing Analyze action lacks progress and ETA, stop and report under rule 4 instead of recording it as a note.
- **6.0.5 Prompt baseline index (gate 23).** Create `refactor_snapshots/prompt_baselines.json`. Each entry has a name, an `extensions_sha256`, an `extension_keys` list (empty for the seed), prompt hashes stored inline as the name-to-hash dict used by `prompt_baseline.json`, and an approval reference. Seed one entry for the current baseline with the special key value `absent-or-default`, covering a missing `extensions.json` and the exact default bytes; compare the literal bytes `{"version": 1}` plus LF (`extensions_default.sha256` is created later at 6.1.1). The seed entry's approval reference is the literal string `seed`. Rewire `prompt_snapshot.py` so gate 2 selects the entry whose `extensions_sha256` matches the shipped file. Prove it with a scratch copy: `absent-or-default` is selected for the literal default bytes before `extensions_default.sha256` exists; an unmodified tree is green; a one-character prompt change turns it red; a new approved entry with inline hashes is selected only when that file is shipped; and `prompt_baseline.json` is byte-unchanged (record its SHA-256). No prompt string changes in the repository.
- **6.0.6 Header checker (gate 26).** Create `refactor_snapshots/check_headers.py`. For each module file given it (1) imports the module in a fresh interpreter from `products/novel_master` and (2) runs an AST check for loaded bare names that are never bound. Define the binding categories in `products/novel_master/PHASE6_MAP.md` at 6.0.4. Command: `python refactor_snapshots/check_headers.py <module files>`; a nonzero exit means a finding. Run it on all current modules and record any false positive in `refactor_snapshots/header_allowlist.json` with a reason. **Prove the gate can fail** with a scratch module that omits an import.
- **6.0.7 `test_extensibility.py` (gate 21).** Create the file with two characterization tests under `tmp_path`: (1) an old-format cache (no signature) is returned as-is by `load_analysis` and by a cache hit in `analyze_scene`; (2) an unknown improve-option key is silently dropped by both `improve_scene` and `add_scene`. Do not assert pass-through; if the code differs, stop and report (rule 4). Update the baseline table in the same commit by the number of tests added.

**Exit gate:** all gates green; `PHASE6_RECONCILIATION.md`, `PHASE6_MAP.md`, the baseline index, the header checker, and `test_extensibility.py` committed. **Human checkpoint: stop and send those documents and the proofs from 6.0.5 and 6.0.6.**

### Phase 6.1: E1 analysis dimensions

- **6.1.1 Loader and fallback.** In `core.py`: add `EXTENSIONS`, `EXTENSION_LIMITS` (the Q5 integers), `ExtensionsError`, the pure `load_extensions(path)` and `validate_extensions(data)` shared by import and the pre-flight check, the pure `build_dimension_order` (base order as in 4.6), and `DIMENSION_ORDER`, deriving `DIMENSION_KEYS` (still a set) from it. On an invalid or oversize file, `load_extensions` raises; the import path catches it, calls `core.log_failure` with file/section/entry, and leaves the derived values base-only. Create `extensions.json` with the exact default bytes and record their SHA-256 in `refactor_snapshots/extensions_default.sha256`. Add rows for the new guarded names to `guarded_names.json` and `transition_table.json` using their existing schemas; a name with no patch sites gets a row recording owner, readers and phase with an empty patch-site list. Append a named list to the existing `## Guarded names` section of `ARCHITECTURE.md` (do not create a new heading), giving owner, readers, patch sites and phase for each. With default bytes every derived value equals today's (Rule D).
- **6.1.2 Data-driven schema.** Replace the hardcoded schema string at `analysis.py:184` with one generated from `core.DIMENSION_ORDER`, byte-identical in the default configuration: base dimensions keep their current hardcoded text, while each extension dimension contributes its `label` and `description` from `extensions.json` in `DIMENSION_ORDER` order. The 6.1.5 scratch hashes therefore include the `point_of_view` description. Gate 2 stays green with no baseline change.
- **6.1.3 Signature, stale marking and retention.** Add the pure `core.analysis_signature()` and `core.base_signature()` functions. In `analyze_scene`, require a cache hit to match both scene hash and `meta.get("analysis_signature", core.base_signature())`; on a mismatch fall through to a fresh analysis and write the new signature. In `load_analysis`, add the four stale fields to the returned dict on a mismatch; never rewrite the file. **Every writer of `meta["analysis"]` that does not re-rate dimensions must preserve the stored signature; only re-rating writes may call `core.analysis_signature()`.** No new long-running action is added; 6.0.4 must confirm that the existing Analyze action carries progress and ETA and must stop and report under rule 4 if it does not (§4.6). **The 6.0.7 cache characterization is conditioned in 6.1.4, before any feature commit: patch the derived `core.DIMENSION_ORDER`/`core.DIMENSION_KEYS` to base-only so the characterization stays true, or change its assertions to the post-ship stale/re-analysis result, and update the baseline table in that commit. No feature commit edits tests.**
- **6.1.4 Extension tests** (baseline table updated in the same commit): **first condition the 6.0.7 cache characterization on the base dimension set as described in 6.1.3;** default equality from temporary bytes; temporary dimension in prompt and normalization; same top-level and `dimensions` keys for `analyze_novel`/`analyze_scene`; the minimum-issues instruction remains in the prompt text; `load_analysis` marks an old cache stale with missing dimensions and denominator; a signature mismatch makes `analyze_scene` call `llm.llm_call` again; **editing the improvement plan on a stale cache leaves it stale and still triggers a fresh call**; signature stable across two processes; missing file means no extensions; invalid, colliding, unknown-field and oversize files raise; a fresh-interpreter import with an invalid shipped file logs the named file/section/entry through `core.log_failure`; pure-function unit tests for `build_dimension_order`, `validate_extensions`, `analysis_signature` and `base_signature` with explicit inputs; break-the-mock for `core.DIMENSION_ORDER` and `core.DIMENSION_KEYS` (recorded in the commit message).
- **6.1.5 Baseline commit (human approval required).** Compute scratch prompt hashes for the 4.8 dimension file. Commit **only** its `prompt_baselines.json` entry (hash, `extension_keys` `["point_of_view"]`, inline hashes, approval reference) and the approval line in `REFACTOR_NOTES.md`. The shipped file is unchanged, so gate 2 stays on the default entry.
- **6.1.6 Feature commit (follows 6.1.5).** Ship the byte-identical 4.8 dimension file and change nothing else. Gate 2 selects the new entry and must match.

### Phase 6.2: E2 improve options and UI

- **6.2.1** Derive `core.IMPROVE_OPTIONS` from base options plus `improve_options` through a pure function; default bytes equal today's; every reader uses `core.IMPROVE_OPTIONS` (Rule A). Add a pure `core.improve_option_labels()` returning the existing human labels for the seven base keys, recorded from `index.html:652-657` at 6.0.4 (`add_characters` is absent from that list and gets the human label "Add characters"); the seven exact strings are pinned at 6.0.4 and asserted there; it is a function, not a new guarded value.
- **6.2.2** Tests (baseline table updated in the same commit): a temporary option is used by `improve_scene` and `add_scene`; unknown keys are silently dropped; default equality from temporary bytes; pure-function unit tests with explicit inputs; break-the-mock for `core.IMPROVE_OPTIONS` recorded in the commit message.
- **6.2.3 Baseline commit (human approval required).** The proposed file is **the 6.1.6 shipped file plus the 4.8 `clarify_pov` entry**. Compute scratch prompt hashes from that whole file (they differ from the seed because `point_of_view` changed the schema). Commit **only** its baseline entry (`extension_keys` `["point_of_view", "clarify_pov"]`, inline hashes, approval reference) and the approval line in `REFACTOR_NOTES.md`.
- **6.2.4 Feature commit (follows 6.2.3).** Ship the byte-identical proposed file and change nothing else. Gate 24(e) confirms its extension-key set is a strict superset of the previously shipped set, so `point_of_view` survives.
- **6.2.5 UI and stale badge (approved here; one commit).** Add one read-only route `GET /api/extension_options` in `web_ui.py`, returning `{"improve_options": [{"key", "label"}...], "dimensions": [{"key", "label"}...], "error": null or string}`. `improve_options` is the **full effective list**, built in two separate groups so no entry is duplicated: every key from `core.improve_option_labels()` (6.2.1) with its pinned label, then every extension entry from `extensions.json` with its `label` field. Do not iterate the derived `core.IMPROVE_OPTIONS`, which also contains extension keys after 6.2.4. `dimensions` is the base plus extension dimensions in `DIMENSION_ORDER`: base keys use the current UI derivation (underscores replaced by spaces), extension keys use their `label` field. `error` is the named validation failure when a fresh validation of the shipped file fails, otherwise null; the route calls `validate_extensions(data, path=shipped_path)` on each request to obtain it. Edit `index.html` to render this list and post the option **key**, never the label, to `/api/improve_scene` and `/api/add_scene`; Option keys that are not in the effective list are silently dropped by the author-verified filter, so the UI must never send a label. Show the `stale` badge from `load_analysis` and the `error` text. **Payload-contract tests** (no browser runtime and no server on 8765): the default response contains all seven base keys with non-empty labels; a temporary extension adds its option; the default response never loses an existing option and contains no duplicate; a static assertion on the `index.html` template that the posted value is read from the option's `key`, not its `label`; `GET /api/analysis/<n>` is driven by calling `web_ui.Handler.do_GET()` with a stubbed request and wfile after redirecting `core.BASE` to `tmp_path`, so `load_analysis` reads the injected `meta` file (no server on 8765), and serializes through `json.dumps` carrying `stale` and a JSON-safe `missing_dimensions`; the error field appears for an invalid file. Update the baseline table in the same commit. No existing route or payload shape changes outside the §4.6 stale fields.

## 8. Gates

### 8.1 Gates carried from the modularization plan

All run from `products/novel_master`. A gate that cannot run is a failure (Rule H).

| Gate | Check |
| --- | --- |
| 1 | `python -m pytest -q -p no:cov` equals the baseline table with no failures; the slow test is excluded |
| 2 | Prompt snapshot equals the baseline selected by gate 23(a); until 6.0.5, the existing hardcoded `prompt_baseline.json` (6.0.1) |
| 3 | Import direction against `layers.json` (AST) |
| 4 | Every module imports first in a fresh interpreter |
| 5 | No `from M import <guarded name>` (AST) |
| 6 | Move purity. **Not applicable to Phase 6**, which changes behavior in named steps |
| 7 | Break-the-mock for each moved or new patch target; for data values the recorded manual run is the evidence, since the script accepts only `BASE` and `CONFIG` |
| 8 | `hasattr(studio, name)` for every name in the facade surface |
| 9 | Data and config exclusion (below) |
| 10 | `EVENT_LOG_LOCK` is defined exactly once, in `core.py` |
| 11 | No dependency or requirements file changed |
| 12 | The `projects/` checksum matches the recorded value and the external backup |
| 13a / 13b | No `studio.<moved guarded name>` access; no bare load of a moved guarded name (AST) |
| 14 | `core.py` imports only the standard library and no project module |
| 15a / 15b | Facade content: no `import *`; 150 lines or fewer; `__all__` equals surface; no guarded re-export |
| 16 | `__all__` completeness (AST) |
| 17 | `threading.Lock()` only in `core.py` plus the known `GEN_LOCK` in `web_ui.py` |
| 18 | Historical; not run |
| 20 | Entry-point replay |

**Gate 9 in Phase 6.** Forbidden changes: `projects/`, `config.json`, `genres.json`, `characters.json`, skill markdown, and the three files named in 18.4. Allowed: code, tests, documents, `refactor_snapshots/`, `extensions.json`, and at 6.2.5 only `index.html` and `web_ui.py` for the approved route and rendering.

### 8.2 New gates

- **21.** `test_extensibility.py` passes.
- **23.** Baseline protocol. (a) Gate 2 compares against the entry whose `extensions_sha256` matches the shipped file (missing file or default bytes select `absent-or-default`). (b) `prompt_baseline.json` is byte-unchanged. (c) A change to `prompt_baselines.json` appears only in a commit touching baseline artifacts and `REFACTOR_NOTES.md`, and references an approval line; **the seed-creation commit 6.0.5 is exempt because it also rewires `prompt_snapshot.py`; from 6.0.6 the rule applies without exemption**. (d) The new entry records `extension_keys`; the approval reference is checked for existence, not authorship — authenticity is the human's review.
- **24.** (a) The shipped `extensions.json` is the default bytes (SHA equals `extensions_default.sha256`) or a file whose SHA is listed in `prompt_baselines.json` as approved; (b) loading it yields the base entries plus its own; (c) an entry whose prompt hashes equal the current baseline's is valid; (d) **pre-flight: `validate_extensions` on the shipped file passes**; (e) **retention: from 6.1.6 onward, the new entry's `extension_keys` is a strict superset of the previously shipped entry's `extension_keys`; while the shipped file is default bytes the check is vacuous and gate 24(e) does not apply.** The previously shipped entry is the one whose SHA-256 equals the shipped file's SHA-256; the seed covers the default bytes.
- **25.** Every new guarded name appears in `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md` in the commit that creates it.
- **26.** `check_headers.py` passes for every new or modified module.

Gate 22 (API snapshot) is not part of this plan; 6.2.5 uses the tests in `test_extensibility.py` instead.

### 8.3 Phase matrix

| Gates | Active from | Created by |
| --- | --- | --- |
| 1 to 5, 7 to 17, 20 | 6.0.1 | Existing |
| 23 | 6.0.5 | 6.0.5 |
| 26 | 6.0.6 | 6.0.6 |
| 21 | 6.0.7 | 6.0.7 |
| 24, 25 | 6.1.1 | 6.1.1 |

Gate 2 uses the legacy hardcoded baseline from 6.0.1 until 6.0.5, then gate 23(a). Gate 23(c) is exempt at 6.0.5 only. Gate 24 is active from 6.1.1, but check 24(e) applies only from 6.1.6 (section 8.2).

## 9. Target scope and file boundaries

| Category | Files |
| --- | --- |
| Created | `extensions.json` created at 6.1.1; its entries ship at 6.1.6/6.2.4; `refactor_snapshots/prompt_baselines.json`, `check_headers.py`, `header_allowlist.json`, `extensions_default.sha256`; `test_extensibility.py`; `PHASE6_RECONCILIATION.md`, `PHASE6_MAP.md` under `products/novel_master/` |
| Modified | `core.py`, `analysis.py`, `refactor_snapshots/prompt_snapshot.py` (6.0.5), `guarded_names.json`, `transition_table.json`, `ARCHITECTURE.md`, `REFACTOR_NOTES.md`, the baseline table, and Novel Studio Modularization Plan v5.md (6.0.2). `import_pipeline.py` and `generation.py` are read-only unless 6.0.4 finds an unqualified read. `web_ui.py` and `index.html` at 6.2.5 only |
| Needs separate human approval | New baseline commits (6.1.5, 6.2.3) and their entries; any new runtime module; `layers.json`; `test_architecture.py` |
| Never touched | `projects/` and its three frozen files, `config.json`, `genres.json`, `characters.json`, skill markdown; all other edits to `web_ui.py`/`index.html` outside 6.2.5; the facade beyond its 150-line limit and no-guarded-re-export rule |

## 10. Amendment to the Modularization Plan v5

Apply at step 6.0.2:

- **Phase matrix (section 7.1):** append the rows "23 | 6.0.5", "26 | 6.0.6", "21 | 6.0.7", "24, 25 | 6.1.1", and a note that Phase 6 runs on branch `phase6/extensibility`.
- **Decisions (section 11):** add: "Guarded values added in Phase 6: `core.EXTENSIONS`, `core.EXTENSION_LIMITS`, `core.DIMENSION_ORDER`. None is re-exported by the facade. Prompt baselines change only in separate, human-approved commits selected by the SHA-256 of the shipped `extensions.json`. A missing file means no extensions; an invalid shipped file is rejected at commit, and an invalid runtime file is logged and ignored."
- **Success criteria (section 10):** add the criteria of section 14 below.
- **Baseline table (Phase 0.9):** update it in the same commit that adds each new test, starting at 6.0.7.

## 11. Tests and break-the-mock per extension point

| Point | Tests | Break-the-mock |
| --- | --- | --- |
| E1 | Default equality from temporary bytes; `point_of_view` in prompt and normalization; same keys for both analyzers; stale badge fields; plan edit on a stale cache; signature mismatch re-runs `analyze_scene`; base-only payload unchanged; stable signature across runs; validation errors | Patch `core.DIMENSION_ORDER` and `core.DIMENSION_KEYS` to invalid values; the dimension tests must error (manual record) |
| E2 | Default equality; `clarify_pov` used by both readers; unknown keys silently dropped; all seven base options with labels survive under default bytes; client sends keys; serialized stale payload from a real GET | Patch `core.IMPROVE_OPTIONS` to an invalid value; the option tests must error (manual record) |

## 12. Risks

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| A gate is active before its artifact exists | Medium | Rule H; "Created by" column; gate 2 legacy until 6.0.5 |
| Prompt change cannot land, or a baseline gets edited | High | Rule C; baseline entries keyed by extensions hash; 6.0.5; gate 23(c) exempt at the seed commit only |
| Old caches display wrong totals | High | 4.6; 6.0.7; 6.1.3/6.1.4; `analyze_scene` re-runs on a signature mismatch, and non-rating writers preserve the signature |
| Cache signature unstable across processes | Medium | Ordered `DIMENSION_ORDER`, never set iteration; test across runs |
| Invalid runtime file breaks the app | Low (Q4 hybrid) | Commit-time pre-flight in gate 24(d); runtime fallback via `core.log_failure`; error rendered at 6.2.5 |
| Added option is invisible | Low (Q3 UI approved) | 6.2.5 renders options, badge and error |
| Module headers miss imports | Medium | Rule F; gate 26 |
| Guarded-name records go stale | Medium | Gate 25 |
| Approval reference is forged | Low | Gate 23's stated limit; human review of every baseline commit |
| A later commit drops an earlier entry | Medium | Rule C "shipped file plus new entries"; gate 24(e) strict superset |
| Effort estimates are wrong | Unknown until measured | Record actual times for E1 and E2 |

## 13. Rollback

Work only on `phase6/extensibility`. To undo a failed step: `git checkout <last-green-commit> -- <files>` for modified and deleted files, and delete created files by name, using `git show --name-status <last-green-commit>`. **Never** `git reset --hard` or `git clean -fdx`, and never touch the three files in 18.4. After any revert, rerun the baseline and confirm the `projects/` checksum still matches the external backup.

## 14. Success criteria

- The gate set is green at every step; the test baseline is 76 plus only the documented additions.
- Default behavior and every prompt hash equal the pre-Phase-6 state until the approved feature commits 6.1.6 and 6.2.4.
- `point_of_view` and `clarify_pov` ship through their baseline and feature commits; no code edit is needed at ship time; gate 24(e) proves the second file retained the first entry.
- An existing scene is re-rated when the user runs Analyze after the dimension ships, including after a plan edit on a stale cache.
- Stale caches show a badge in the API payload and in the UI, with `missing_dimensions` JSON-safe through the real analysis route; invalid runtime files are logged and shown; the full effective Improve option list, including all seven base options, survives the UI step; no existing route changed and no payload shape changed outside the §4.6 stale fields.
- 200 entries per section and a 1 MB file cap are enforced and tested.
- Old analysis caches need no migration; no new runtime modules, no new dependencies, free-tier models only.
- `layers.json` unchanged; facade 150 lines or fewer with no guarded re-export; `ARCHITECTURE.md` documents the extension points and new guarded names.
- Actual effort for E1 and E2 is recorded.

## 15. Decisions (formerly open questions)

All seven questions were answered by the human for v5:

1. **Stale caches:** show a stale badge in the API payload, rendered in the UI at 6.2.5; the user clicks Analyze to re-rate.
2. **E1 end point:** ship `point_of_view` through 6.1.5 and 6.1.6.
3. **UI for E2:** include the approved UI step 6.2.5.
4. **Fail-loud:** hybrid — pre-flight rejection at commit, runtime fallback through `core.log_failure` with a rendered error.
5. **Limits:** 200 entries per section, 1 MB file cap, label 60, description 400, instruction 2000 characters.
6. **Scope:** E1 and E2 ship; E3, E4 and E5 stay deferred.
7. **Handoff brief:** `docs/superpowers/PHASE6_HANDOFF.md` (no longer open).

## 16. Execution order

1. The human reviews and approves this plan. **Stop until then.**
2. Phase 6.0, all steps; stop at the human checkpoint.
3. 6.1.1–6.1.4, then 6.1.5 and 6.1.6 with approval; 6.2.1–6.2.2, then 6.2.3 and 6.2.4 with approval; 6.2.5 as approved here.
4. Deferred points need their own plan and review. Phase 5 stays a separate decision.

## 17. Disposition of review findings

### 17.1 v5 review findings

| v5 finding | Disposition |
| --- | --- |
| B1 `missing_dimensions` as a set breaks JSON serialization of the analysis payload and hides the Q1 badge | §4.6 defines a JSON-safe sorted list; 6.2.5 adds a real `GET /api/analysis/<n>` assertion |
| B2 the 6.0.7 cache characterization becomes false at 6.1.6 while Rule C forbids editing it | 6.1.3/6.1.4 condition or retire the assertions before any ship; feature commits never edit tests |
| B3 6.2.5 could silently delete the existing Improve options | 6.2.5 returns the full effective list with base labels; the client posts keys; a default-response test asserts the existing options survive |
| No label source for base options and field-name ambiguity | 6.2.1 adds pure `core.improve_option_labels()`; §4.2 pins `label` as a working field |
| Absolute payload-shape non-goal conflicts with Q1's stale fields | §1 non-goal and §6 rule 4 are qualified to the default configuration |
| UI "rendering" tests cannot run JavaScript | Renamed payload-contract tests with the HTTP-level assertion from B1 |

### 17.2 v4 review findings

| v4 finding | Disposition |
| --- | --- |
| B1 gate 23(c) conflicts with the 6.0.5 seed commit | Gate 23(c) exempts 6.0.5; from 6.0.6 the rule applies (section 8.2) |
| B2 `save_analysis_plan` stamps the current signature on a stale cache | 4.6 and 6.1.3 require non-rating writers to preserve the stored signature; 6.1.4 tests plan edit → re-analysis |
| B3 a second feature commit can drop an approved dimension | Rule C requires shipped-file-plus-new-entries; gate 24(e) enforces a strict `extension_keys` superset; 6.2.3/6.2.4 use the 6.1.6 file |
| Fail-loud import is a whole-backend single point of failure | Q4 hybrid: pre-flight gate 24(d) plus runtime fallback and rendered error |
| Stale caches degrade display indefinitely | Q1 stale badge in payload and UI; Analyze re-rates |
| YAGNI front-loading | Q2/Q6 chose two real shipped entries; the machinery is now used |
| Gate 23 cannot verify approval authenticity | Stated limit in gate 23 and the risk table; human review of baseline commits |
| E2 reach overstated as CLI | Q3 UI step 6.2.5; `cli.py` explicitly out of scope |
| §17 column labelled deferrals as closures | Section 15 records decisions; the disposition columns are now named "Disposition" |
| Progress/ETA claim outran evidence | 6.0.4 must confirm the existing Analyze action's progress/ETA; if absent, stop and report |
| Documentation nits (H3 conventions, Rule G, altitude, unmeasured claims) | Exact constants stay as the contract and are restated in `PHASE6_MAP.md`; Rule G retirement recorded in 18.1; "dozens" replaced with confirmed limits |

### 17.3 v3 review findings

| v3 finding | Disposition |
| --- | --- |
| B1 false improve-option characterization | Section 2 and 6.0.7 state the author-verified silent filtering |
| Goal and E2 registration gap | 6.2.3/6.2.4 with gate 24(c) |
| Gate 2 ordering | 6.0.1 states the legacy baseline until 6.0.5 |
| Break-the-mock had no implementing step | Named in 6.1.4/6.2.2; gate 7 records manual evidence for data values |
| Documentation nits | Terms, handoff path, rule 1 and section 18 |

### 17.4 v2 review findings

| v2 finding | Disposition |
| --- | --- |
| B1 E3 Option 1 inert | E3 deferred with exact requirements (3.2) |
| B2 6.0.3 stops on unrecorded differences | Section 4.2 rows; design names win for data field names only |
| B3 6.1.5 bundles a feature into a baseline commit | Rule C and split commits |
| E2 "rejected as before" is false | 6.0.7 silent-filtering characterization |
| Remaining v2 findings | Section 1 reach, section 14 criteria, gate 23 limit, risk table and section 4.6 as carried forward from v4 |

## 18. Glossary and decision log

This section explains the shorthand and records what was decided. It adds no requirement: sections 1–17 govern execution.

### 18.1 Terms and conventions

| Term | Meaning |
| --- | --- |
| EGM review | Elephant Goldfish Model review: independent reviewers apply the iron-hand rule — a blocker needs a named or missing step, a concrete failure path, and gate visibility |
| Executing agent | The AI that runs the numbered steps, one commit per step |
| Human checkpoint | A stop where the agent ends its turn and waits for the project owner: after 6.0, and before any feature commit |
| Stop and report | Rule 4: append to `REFACTOR_NOTES.md` under `## Blocked`, change nothing else, end the turn |
| Rule 8 | If a gate fails, revert the step (section 13) |
| Guarded name | A test patch target or a module-level non-callable value, always read as `module.name`; recorded in `refactor_snapshots/guarded_names.json` |
| Patch target / break-the-mock | A value tests replace with a broken one to prove the test exercises it; gate 7's script handles only `BASE` and `CONFIG`, data values use the recorded manual run |
| Frozen at import | Evaluated once when the module loads, never moved to call time |
| Facade | `studio.py`, re-exporting the public surface without guarded names: 103 lines, 82 names, limited to 150 |
| Layers | `layers.json` defines L0 `core` through L6 `web_ui`/`cli`; imports may not go upward or sideways |
| Baseline table | Per-file expected test counts in `REFACTOR_NOTES.md` section 0.9; currently 76 passed, 1 deselected |
| Prompt snapshot | `refactor_snapshots/prompt_snapshot.py` computes five prompt hashes; the original `prompt_baseline.json` is immutable |
| Baseline entry | One record in `prompt_baselines.json`: file SHA-256, `extension_keys`, inline prompt hashes, approval reference |
| Baseline commit | A human-approved commit that adds one baseline entry and an approval line and changes nothing else (Rule C) |
| `absent-or-default` | Seed sentinel covering a missing file and the exact default bytes; approval reference `seed` |
| Derived values | `DIMENSION_ORDER`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, computed once at import |
| Cache signature | SHA-256 over ordered dimension keys, stored in `meta["analysis_signature"]`; `core.base_signature()` returns the hash over the eight base keys |
| Stale badge | The `stale` field on `load_analysis`'s returned dict, rendered in the UI at 6.2.5 |
| Pre-flight validator | `core.validate_extensions` run on the shipped file at commit time by gate 24(d) |
| `/api/extension_options` | The one new read-only route added at 6.2.5, returning labels and an error string |
| `core.log_failure` | Existing failure logger in `core.py`, used by the runtime fallback in Q4 |
| Freeze set | `projects/`, `config.json`, `genres.json`, `characters.json`, skill markdown; `index.html`/`web_ui.py` only at 6.2.5 |
| Phase branch | `phase6/extensibility` from tag `refactor-phase4-done`; tag `phase6-step-N` after each green commit |
| Rules | Rules A–F and H. Rule G was retired when E3/E4 were deferred |

### 18.2 Gate inventory

| Gate | Check |
| --- | --- |
| 1 | pytest equals the baseline table; slow test excluded |
| 2 | Prompt snapshot equals the selected baseline; legacy `prompt_baseline.json` until 6.0.5 |
| 3 | Import direction against `layers.json` (AST) |
| 4 | Every module imports in a fresh interpreter |
| 5 | No `from M import <guarded name>` |
| 6 | Move purity — not applicable to Phase 6 |
| 7 | Break-the-mock; manual record for data values |
| 8 | All 82 facade names present |
| 9 | Data and config exclusion; approved UI files only at 6.2.5 |
| 10 | `EVENT_LOG_LOCK` defined once in `core.py` |
| 11 | No dependency file changed |
| 12 | `projects/` checksum matches |
| 13a / 13b | No `studio.<moved guarded name>` access; no bare load |
| 14 | `core.py` stdlib-only |
| 15a / 15b | Facade: no `import *`, 150 lines or fewer, `__all__` matches surface |
| 16 | `__all__` completeness |
| 17 | `threading.Lock()` only in `core.py` plus `GEN_LOCK` |
| 18 | Historical; not run |
| 20 | Entry-point replay |
| 21 | `test_extensibility.py` passes |
| 22 | API snapshot — not in this plan |
| 23 | Baseline protocol; 6.0.5 seed commit exempt from (c) |
| 24 | Approved hash, pre-flight validation, strict key superset |
| 25 | New guarded names recorded in three artifacts |
| 26 | `check_headers.py` passes |

### 18.3 Where facts live

| Document | What it supplies |
| --- | --- |
| `docs/superpowers/PHASE6_HANDOFF.md` | Repository state, gate inventory, v1 findings |
| `products/novel_master/REFACTOR_NOTES.md` | Baseline table (0.9), step records, approval lines |
| `products/novel_master/ARCHITECTURE.md` | Guarded-name rules, frozen-at-import values |
| `products/novel_master/REFACTOR_MAP.md` | Function-to-module destinations |
| `products/novel_master/layers.json` | Modules and allowed import edges |
| `products/novel_master/EXTENSIBILITY_DESIGN.md` | Original design; divergences in section 4.2 |
| `docs/superpowers/plans/Novel Studio Modularization Plan v5.md` | Phase matrix (7.1), criteria (10), decisions (11) |
| `products/novel_master/refactor_snapshots/` | Snapshots, guarded names, transition table, gate scripts |
| Runtime source | `core.py`, `analysis.py`, `import_pipeline.py`, `generation.py`, `prompt_snapshot.py` changed; `index.html`, `web_ui.py` changed at 6.2.5 only |
| `docs/superpowers/reviews/` | v1–v4 review reports; v4 holds the three blockers fixed here |

### 18.4 Frozen files

- `products/novel_master/projects/default/kb/characters/state.json`
- `products/novel_master/projects/default/scenes/scene_28_meta.json`
- `products/novel_master/projects/default/usage_log.jsonl`

Never staged. Gate 12 checks the whole `projects/` tree against checksum `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files.

### 18.5 Decisions made for v5 and carried into v6

All Q1–Q7 were answered by the human; see section 15. Scope: two shipped entries, an approved UI step, hybrid validation, 200 entries and 1 MB. E3/E4/E5 deferred.

### 18.6 Review status

`docs/superpowers/reviews/Phase 6 Extensibility Plan v5 EGM Review.md` found three blockers; v6 addresses each in section 17.1. v4's three blockers were closed in v5 (section 17.2). v6 has not yet been reviewed. It is not approved, and no Phase 6 code has been written.
