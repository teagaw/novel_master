# EGM Review - Phase 6 Extensibility Plan v2

Review mode: Consolidated all rubrics (Stages 5-9, uninterrupted).
Target: docs/superpowers/plans/Phase 6 Extensibility Plan v2.md.

This is the single report file. It contains all five stage reports followed by the deduplicated synthesis.

## Stage 5 - Initial Zoom Out

Target: `Phase 6 Extensibility Plan v2.md` (full file, lines 1–374).
FeatureRange 1–211, DetailedRange 212–374.
Reviewers: `egm-zoom-out`, `egm-inventive-catalyst`, Mode: REVIEW, fresh sessions, with the v1 consolidated review in context.

## Blockers

### B1 — v1 blocker B1 is not actually resolved: E3 Option 1 still cannot dispatch a new chat action through the real confirmation path
- **Step:** 6.3.3 ("Wire the real confirmation path to `chat.HANDLERS[type].apply`"), 6.3.4 HTTP test, 6.0.4, §9, non-goal line 45 (no frontend rewrite).
- **What goes wrong:** The real client confirm flow is `index.html:1962-1994`: `sendChat()` renders a confirm button only when `a.type === 'rewrite_plan'`; the button opens `showPlanPreview()`, and "Accept" fills the `analysisPlan` textarea. The only backend confirm POST is `/api/save_plan` (`web_ui.py:456-469`) with `{scene, plan}` — no `type`, no `args` — hardwired to `analysis.save_analysis_plan`. Adding a new action to `extensions.json` + `chat.HANDLERS` means the model may propose it, but no UI button appears and no user confirmation calls `HANDLERS['summarize'].apply`. The registry is inert for the exact feature it exists to enable, so v1 B1's failure path survives the rewrite. §17's disposition claim ("B1 resolved by 6.0.4/6.3.1/6.3.3/6.3.4") is incorrect.
- **Gate visibility:** 6.3.4's ephemeral-port HTTP test posts directly to the new endpoint and never exercises `index.html`; Rule G updates gate 22's approved baseline for that endpoint, so gate 22 goes green; gate 1 uses direct API calls and gate 2 covers prompts only. Every gate can be green while the user-facing action never dispatches.
- **Fix:** Either make 6.3.1 select Option 2 as the only honest in-scope outcome and strike the Option 1 dispatch promise from 6.3.3, 6.3.4 and success criterion #3; or, if Option 1 is kept, add one explicitly human-approved step rendering a generic confirm for every action type in `index.html` and sending `{type, args}`, and make the 6.3.4 test assert that client request shape instead of a direct API call.

## Notes

1. The other eight v1 blockers are resolved on paper: B2→6.0.8+matrix; B3→6.0.6+Rules C/H+gate 23; B4→6.1.1+`extensions_default.sha256`+gate 24; B5→§3; B6→6.3.2/6.4.2+matrix note; B7→6.0.7; B8→§4.1 rule 5 integers; B9→§8 gate 9 reconciliation.
2. Improve options are hardcoded in `index.html:652-657` (six keys; base `add_characters` already absent), so E2 additions work in API/CLI but never appear in the UI. Disclosed in Q3, but the risk table wrongly claims dimensions are hardcoded — `analysisHtml` renders them generically (`index.html:1196-1207`). Action types are hardcoded (1963) — see B1.
3. E2 test premise is wrong: `import_pipeline.improve_scene:132` uses `core.IMPROVE_OPTIONS.get(o, o)`, so unknown keys pass through as literal instructions rather than being rejected. 6.2.2's "unknown keys are rejected as before" will fail on first run; gate 1 catches it, so self-correcting but wasteful.
4. YAGNI: shipped file is `{"version": 1}` — zero real extensions; E1's real dimension optional, E5 excluded; eight prerequisite commits, three documents, five scripts, five gates before feature code. Section 3 option E (E1 only) is the lower-complexity path.
5. Altitude drops: §4.1 fixes regexes/exact integers/byte-level content; §6.0.7 enumerates AST binding categories — implementer detail in a high-level plan.
6. E4's marginal value: converting the if-chain to `ROUTES` still needs a handler plus a test per route; gain is one tuple, cost is a snapshot gate and an expressibility audit whose predicate signature omits the query string `/api/chat` actually needs (`web_ui.py:227-228`).
7. Option 2 is an acknowledged architectural dead end — registry inert by design; acceptable only with explicit human selection at 6.3.1; success criterion #3 should stop calling an action "one entry + one handler".
8. Many `[VERIFY]` facts deferred to 6.0.4; plan is not fully specified at approval; the real specification gate is the human checkpoint after 6.0.
9. No missed reuse opportunity: `core.py` has no validator/registry utility; skills/genres are the only data-only patterns.

## Unassessed

1. Whether 6.0.5's API snapshot can capture every route on a minimal temp fixture (`/api/new_project` uses git, `/api/generate` streams SSE).
2. Whether `check_headers.py`'s heuristic AST scoping produces false positives on real modules.
3. Whether Option 1 could recover `type`/`args` from stored chat actions (`web_ui.py:437-443`) — unspecified, and the only way Option 1 works without a frontend change.
4. Whether the four provisional stale-cache fields violate the "same output format" requirement (Q1).
5. Whether `web_ui.ROUTES` predicates can receive raw `self.path` with query string as §6.4.1 assumes.

Skipped by reviewers: no gate/test execution. Risk: the `[VERIFY]` items remain runtime facts the executing agent must establish at 6.0.

## Stage 6 - Comprehension Test

Target: `Phase 6 Extensibility Plan v2.md`, FeatureRange lines 1–211, DetailedRange lines 212–374.
Reviewer: `egm-comprehension`, Mode: REVIEW, fresh session, with the v1 consolidated review in context.

## What this proposes

This v2 plan is an execution blueprint for Phase 6 of the Novel Studio backend: add five extension points — E1 analysis dimensions, E2 improve options, E3 chat actions, E4 web routes, and E5 LLM providers — so a new feature costs one data entry or registration plus a test, while default behavior, prompts, and the API stay byte-identical. It centers on a new validated `extensions.json` loaded by `core`, derives guarded values once at import, and adds gates 21–26 with prompt/API baseline protocols to stop the existing gates from being edited into false greens. Work is split into one-commit numbered steps: 6.0 prerequisites (snapshots, maps, reconciliation, baseline index, header checker, a first extensibility test), then 6.1–6.4 for E1–E4, with E5 (6.5) explicitly excluded from this approval and requiring a fresh review. Human approval gates the whole plan and several checkpoints, including a stop at 6.3.1 to choose between confirm-dispatch and proposals-only for chat actions. The document also amends the Modularization Plan v5 and re-lists how each v1 blocker was resolved.

## How the existing system works, per this document

The backend is a set of downward-importing layered modules (L0 `core` through L6 `web_ui`/`cli`, 16 modules plus 2 exempt) behind a 103-line `studio.py` facade, the result of a completed five-phase modularization of a 2,455-line god module. Guarded names — test patch targets and module-level non-callables — must always be read as `module.name` so patching the owning module reaches every consumer, and prompts are pinned by gate 2 against an immutable `prompt_baseline.json`. Tests are pinned to a per-file baseline table in `REFACTOR_NOTES.md` §0.9 (76 passed, 1 deselected), the `projects/` tree is frozen and checksum-verified, and two extension axes already work by data alone (skills markdown and `genres.json`). Chat is proposal-only, with an application path that v1 reviewers reported as hardwired to `rewrite_plan`; analysis caches hold dimension ratings keyed by `DIMENSION_KEYS`, whose current type the plan treats as unverified and whose order it proposes to make explicit.

Both ranges were fully paraphrasable. No finding meets all three iron-hand blocker elements.

## Findings

1. **Severity:** Major
   **Affected Scope:** §0 Terms lines 15–27, "Source of facts" line 13; §8 line 259; phase matrix lines 276–283; "run the full gate set" at 6.0.1 line 216 and §16 line 358.
   **Discrepancy Description & Rationale:** The Terms table defines only Gate 14, Gate 20, and `GEN_LOCK`; gates 21–26 are defined in §8, but gates 1–13 and 15–17 are never defined or linked. §8 says they "stay active exactly as in the handoff table," while `PHASE6_HANDOFF.md` is named at line 13 without a path and is absent from the authoritative-documents list at line 31. A fresh reader holding only this plan cannot say what gate 9 or gate 12 checks, so "run the full gate set" is not executable from the document alone. Rule H means a careful agent stops rather than silently passing, so under the iron-hand rule this is not a Blocker. Fix: reproduce the handoff gate table or link it with a concrete path in Terms or authoritative documents.

2. **Severity:** Nit
   **Affected Scope:** §4.3 line 145; 6.0.4 line 219; 6.3.2 line 243.
   **Discrepancy Description & Rationale:** Two chat-action registries are named: existing guarded `CHAT_ACTIONS` (6.0.4 maps it) and new `chat.HANDLERS` (6.3.2 builds it as `{validate, apply}` records). The plan never states whether the former is retired, derived from the latter, or kept alongside it; 6.3.2 says the chat prompt's action list comes from "the registry". Not a Blocker because 6.0.4 resolves real shapes before 6.3.2 runs. Fix: one sentence stating `chat.HANDLERS` replaces or derives `CHAT_ACTIONS`.

3. **Severity:** Nit
   **Affected Scope:** §0 Terms line 19; status line 5; §0 line 13.
   **Discrepancy Description & Rationale:** "EGM review" gets a functional definition but the acronym is never expanded, although the v1 consolidated review listed this as Major 14. Not a Blocker. Fix: one-line parenthetical expansion.

4. **Severity:** Nit
   **Affected Scope:** §8 line 259; §5 Rule B line 182.
   **Discrepancy Description & Rationale:** The active-gate list "gates 1 to 5, 7 to 17, and 20" skips gate 6 without explanation; earlier material describes gate 6 as move-purity. Not a Blocker because Phase 6 is not move-only. Fix: one clause stating why gate 6 is out of scope.

Skipped: no runtime code or gate scripts read; `[VERIFY]` items and all route/chat-confirm/cache runtime claims remain unverified.

## Stage 7 - Critic Review

Target: `Phase 6 Extensibility Plan v2.md`, FeatureRange lines 1–211.
Reviewers: `egm-design` (feature-spec-standard), `egm-structural` (feature-spec-standard), `egm-style` (no standard). Mode: REVIEW, fresh sessions, with v1 consolidated review and v2 Stage 5 report in context.

## egm-design — Blockers

### B1 — E3 Option 1 dispatch is architecturally impossible under the plan's own non-goal (no frontend rewrite)
- **Scope:** goal line 37, non-goal line 45, user requirement line 54, E3 contract line 112 / extension point line 145; steps 6.3.1/6.3.3/6.3.4 lines 242–245; §17 line 366.
- **Failure path:** The real client confirm flow lives in `index.html`, which renders a confirm button only for `a.type === 'rewrite_plan'` and posts `/api/save_plan` with `{scene, plan}` — no `type`, no `args`. Adding an action to `extensions.json` + `chat.HANDLERS` lets the model propose it, but no UI affordance appears and no confirmation calls `HANDLERS['new_action'].apply`. The registry is inert for the feature it exists to enable; §17's "B1 resolved" claim is false.
- **Gate visibility:** 6.3.4's HTTP test posts directly to the new endpoint and never exercises `index.html`; Rule G updates gate 22's approved baseline, so gate 22 goes green; gate 1 uses direct API calls, gate 2 covers prompts. Every gate stays green while the user-facing action never dispatches.
- **Fix:** Make 6.3.1 select Option 2 as the only honest in-scope outcome and strike the dispatch promise from 6.3.3/6.3.4 and success criterion #3; or, if Option 1 is kept, add a human-approved step rendering a generic confirm in `index.html` sending `{type, args}`, and make 6.3.4 assert that client request shape. Correct the §17 disposition row.

**egm-design Notes:** unlisted reconciliation divergence (base-in-code vs derive-from-file) will halt 6.0.3; data contract not fixed at approval; stale-cache fields contradict "same output format"; route predicate input ambiguous; fail-loud import is a single point of failure; goal overpromises E3; no Problem Statement per standard; E2 test premise likely wrong.

## egm-design — Unassessed

Stale-cache consumers; API snapshot feasibility; nested JSON recursion; apply-argument validation under Option 1; `check_headers.py` false positives.

## egm-structural — Blockers

None. Every structural observation fails at least one iron-hand element.

**Notes:** [Major] Risks & Mitigations is in DetailedRange (§12), outside the audited spec half; [Nit] no explicit Problem Statement; [Nit] two H3 naming conventions. **Unassessed:** whether `[VERIFY]` placeholders resolve into complete statements at 6.0; strictness of the standard's "if applicable" qualifiers.

## egm-style — Blockers

None.

**Notes:** [Major] line 5 "resolves the nine blockers and fifteen majors" outruns evidence — v2 zoom-out finds B1 unresolved; [Major] line 37 "change in one place" overstates E3/E4 cost; [Minor] line 7 "export again from the link" names no source; [Nit] subjective "leaves most friction"/"each independently valuable"; [Nit] "not by intuition" filler; [Nit] "provisional" cache fields have no defined lifetime; [Nit] "some reviewers read code" meta-claim; [Nit] rule 5 key-length inconsistency.

**Unassessed:** §17 disposition of the other eight blockers; whether `chat_prompt` enumerates actions; whether §15 contains referenced decisions.

## Stage 8 - Intermediate Zoom Out

Target: `Phase 6 Extensibility Plan v2.md` (full file). Standard: zoom-out-standard.md.
Reviewer: `egm-zoom-out`, Mode: REVIEW, with required Stage 5/6/7 reports and the v1 consolidated review supplied.

## Blockers

### B1 — E3 Option 1 confirm dispatch is architecturally impossible under the "never touch `index.html`" rule; v1 blocker B1 is not resolved
- **Scope:** 6.3.3, 6.3.4, 6.0.4, §9 line 292, non-goal line 45, status line 5, §17 line 366.
- **Code-verified failure path:** `index.html:1962-1969` renders a confirm button only when `a.type === 'rewrite_plan'`; `acceptPlanPreview()` (1990-1994) only fills the textarea and never POSTs `{type, args}`. The only application POST is `/api/save_plan` (`web_ui.py:456-469`) with `{scene, plan}` hardwired to `save_analysis_plan`. `chat.py:188` enumerates actions in the prompt, so a new action can be proposed, but no UI affordance appears and no confirmation calls `HANDLERS[type].apply`. The registry is inert for the feature it exists to enable; line 5 and §17's "B1 resolved" are false.
- **Gate visibility:** 6.3.4 posts directly to the new endpoint and never exercises `index.html`; Rule G updates gate 22's baseline so it goes green; gate 1 uses direct API calls; gate 2 covers prompts only. All gates green while the user-facing action never dispatches.
- **Fix:** Either make 6.3.1 select Option 2 as the only honest in-scope outcome and strike Option 1 promises from 6.3.3/6.3.4/success criterion #3 (and correct line 5/§17); or, if Option 1 is kept, add a human-approved step rendering a generic confirm in `index.html` sending `{type, args}`, and make 6.3.4 assert that client request shape.

## Notes

1. YAGNI: shipped file is `{"version": 1}` — zero real extensions — but eight prerequisite steps, three documents, five scripts and five gates precede feature code; §3 Option E is lower complexity.
2. Altitude drops: exact regexes/integers in §4.1, AST binding categories in §6.0.7, volatile fields in §6.0.5 — implementer detail for `PHASE6_MAP.md`.
3. E2 test premise wrong (code-verified): `import_pipeline.py:132` filters unknown keys silently, not "rejected as before"; gate 1 self-corrects.
4. UI hardcoding real (code-verified): `index.html:652-657` hardcodes six options; `add_characters` already missing; E2 works in API/CLI only. Risk table wrongly says dimensions are hardcoded — `analysisHtml` renders them generically.
5. Two chat registries unreconciled: `CHAT_ACTIONS` (set, `chat.py:20`) vs `chat.HANDLERS`; 6.0.4 resolves shapes before 6.3.2, so not a blocker.
6. E4 marginal value: one tuple gained, snapshot gate plus expressibility audit cost; `/api/chat` query parsing happens inside the handler, so a stripped-path matcher suffices, but the predicate input contract is unspecified.
7. Missing gate definitions / unlinked handoff: gates 1–13 and 15–17 never defined or linked; Rule H makes a careful agent stop, so not a blocker.
8. Stale-cache fields change payload shape, sit uneasily with "same output format"; default gates stay green; Q1 open.
9. Fail-loud is a single point of failure; mitigated by better error message and import smoke check; Q5 open.
10. No reuse gap: `core.py` has no validator/registry utility; skills and genres are the only data-only patterns.

## Unassessed

1. Whether Option 1 could recover `type`/`args` from stored chat actions (`web_ui.py:437-443`) — unspecified, the only no-frontend path.
2. Whether 6.0.5's snapshot can capture every route on a temp fixture; `web_ui.py` defines its own `BASE` at line 13, so pinning `core.BASE` does not isolate `/api/genres`.
3. Whether `check_headers.py` produces false positives on real modules.
4. Whether route predicates receive raw `self.path` with query string.
5. Whether stale-cache fields violate the output-format requirement; apply-argument validation under Option 1.
6. E5 feasibility and §17 disposition of the other eight v1 blockers.

Skipped: no gates or tests executed. Risk: the `[VERIFY]` facts and Option 1 dispatch question must be resolved before implementation.

## Stage 9 - Implementation Readiness Test

Target: `Phase 6 Extensibility Plan v2.md`, DetailedRange lines 212–374.
Reviewers: `egm-implementation-readiness`, `egm-codebase-details` (implementation-readiness-standard), `egm-style` (no standard). Mode: REVIEW, fresh sessions, with prior-stage reports and v1 consolidated review in context.

## egm-implementation-readiness — Blockers

### B1 — E3 Option 1 dispatch is not implementable within the declared file boundary; v1 B1 survives
- **Scope:** 6.3.1/6.3.3/6.3.4 (lines 242–245), §9 line 292, success criterion line 338, §17 line 366.
- **Failure path:** No step carries an action's `type`/`args` from real user confirmation to `HANDLERS[type].apply`, and §9 forbids editing `index.html`. Code-verified: `index.html:1962-1969` renders a confirm button only for `rewrite_plan`; `acceptPlanPreview()` (1990–1994) fills the textarea only; `/api/save_plan` (`web_ui.py:456-469`) posts `{scene, plan}` hardwired to `save_analysis_plan`. Stored chat actions carry `actions` (`web_ui.py:437-443`) but no specified step reads them to dispatch.
- **Gate visibility:** 6.3.4 posts directly to the new endpoint, never `index.html`; Rule G updates gate 22's baseline so it goes green; gate 1 direct API calls; gate 2 prompts only. All gates green while the action never dispatches.
- **Fix:** Make 6.3.1 select Option 2 only and strike Option 1 promises from 6.3.3/6.3.4/success criterion #3 and line 5/§17; or add a human-approved step rendering a generic confirm in `index.html` sending `{type, args}`, remove `index.html` from §9's "Never touched", and make 6.3.4 assert that request shape.

**Notes (Major):** E2 test premise wrong; success criterion/§9 overstate user-visible reach; 6.0.5 `[VERIFY]` placeholders leave design choices; gate 23 cannot verify human approval; stale-cache fields vs same-output-format. **Nit:** HANDLERS value shape unrecorded; rollback refers to distant checksum.

## egm-codebase-details — Blockers

### B1 — E3 Option 1 confirm dispatch inert (same failure as above, code-verified)
### B2 — Step 6.0.3 mandates stop on divergences §4.2 does not record
- **Scope:** 6.0.3 line 218, rule 4 line 200, §4.2 lines 129–137 vs design §5.1–5.3.
- **Failure path:** Design derives values from `core.EXTENSIONS[...]` and dispatches `split_chat_reply` through `HANDLERS`; plan derives from `core.DIMENSION_ORDER`, generates schema from it, and Option 2 keeps `split_chat_reply` non-dispatching. §4.2 records only five lower-level differences, so a pedantic implementer halts at the first substantive step.
- **Gate visibility:** No code gate turns red because no code is reached; stop-and-report and the 6.0 checkpoint surface `## Blocked` — a hard halt, not a false green.
- **Fix:** Add §4.2 rows for schema/derived-value source and `split_chat_reply` dispatch; state "design's names win" applies to data field names only.

### B3 — Step 6.1.5 bundles a feature change into a Rule C baseline commit
- **Scope:** 6.1.5 line 233 vs Rule C line 186, §4.2 line 134, gate 23(c) line 269.
- **Failure path:** Rule C says a baseline commit changes nothing else; 6.1.5 adds a real dimension and updates the hash in that commit. A typo in the dimension entry becomes indistinguishable from an approved prompt change; the implementer must guess which instruction wins.
- **Gate visibility:** gates 23(c), 24 and 2 are all satisfied by the bundle; no gate checks the baseline commit's file list.
- **Fix:** Split into (a) approved baseline commit with only baseline artifacts and approval record; (b) feature commit with the `extensions.json` entry and hash update. Or amend Rule C and add a file-list gate.

**Notes:** [VERIFY] items resolvable now (handler `Handler`, `chat.py:188`, `DIMENSION_KEYS` set, chat baseline 16, `web_ui.BASE`); E2 filtering; UI hardcoding uneven; web_ui.BASE isolation; stale-cache fields; base order unspecified.

## egm-style — Blockers

B1 — §17 asserts v1 B1 resolved while the code-verified dispatch step is absent and no gate catches the inert registry. Same failure and fix as above; style action CALIBRATE the disposition claim.

**Notes (Major):** E2 "rejected as before" false; risk table overbroad about hardcoded dimensions. **Nits:** gate list "exactly" inaccurate; E5 "constraints already hold" mislabels future requirements; effort risk off-scale; 6.0.4 run-on; risk likelihood parenthetical.

## Consolidated Review

Review mode: Consolidated all rubrics (EGM Stages 5–9, uninterrupted).
Target: `docs/superpowers/plans/Phase 6 Extensibility Plan v2.md`.
Artifact directory: `docs/superpowers/reviews/phase6_plan_v2_egm/`.
Source reports: `zoom_out_report.md`, `comprehension_report.md`, `critic_report.md`, `intermediate_zoom_out_report.md`, `implementation_readiness_report.md`.
Comparison baseline: v1 consolidated review at `docs/superpowers/reviews/phase6_plan_v1_egm/consolidated_review_report.md`.

Status: **v2 resolves eight of the nine v1 blockers. v1 B1 survives unchanged.** No implementation code was changed. The plan is not approved as written.

## 🔴 Blockers (deduplicated)

### B1 — E3 Option 1 confirm dispatch is inert; v1 blocker B1 survives
- Sources: Stage 5 zoom-out B1, Stage 7 design B1, Stage 8 B1, Stage 9 readiness B1, Stage 9 codebase B1, Stage 9 style B1. Code-verified by multiple reviewers.
- **Step:** 6.3.1/6.3.3/6.3.4 (lines 242–245), §9 line 292, non-goal line 45, success criterion line 338, status line 5, §17 line 366.
- **Failure path:** `index.html:1962-1994` renders a confirm button only for `rewrite_plan` and "Accept" only fills the textarea; `/api/save_plan` (`web_ui.py:456-469`) posts `{scene, plan}` hardwired to `analysis.save_analysis_plan`. A new action can be proposed (`chat.py:188` enumerates actions) but no UI affordance appears and no confirmation calls `HANDLERS[type].apply`. The registry is inert for the feature it exists to enable. The plan's "never touch `index.html`" boundary makes the dispatch step impossible. Line 5 and §17's "B1 resolved" claims are false.
- **Gate visibility:** 6.3.4 posts directly to the new endpoint, never through `index.html`; Rule G updates gate 22's approved baseline so it goes green; gate 1 uses direct API calls; gate 2 covers prompts only. Every gate green while the user-facing action never dispatches.
- **Fix:** Either make 6.3.1 select Option 2 as the only in-scope outcome and strike Option 1 promises from 6.3.3, 6.3.4, success criterion #3, line 5 and §17; or, if Option 1 is kept, add one explicitly human-approved step rendering a generic confirm for every action type in `index.html` sending `{type, args}`, remove `index.html` from §9's "Never touched", and make 6.3.4 assert that client request shape. The alternative of recovering `type`/`args` from stored chat actions (`web_ui.py:437-443`) is unspecified and was flagged Unassessed by several reviewers.

### B2 — Step 6.0.3 mandates a stop on divergences §4.2 does not record
- Sources: Stage 7 design Note 1, Stage 9 codebase B2.
- **Failure path:** Design derives values from `core.EXTENSIONS[...]`, generates the schema from it, and dispatches `split_chat_reply` through `HANDLERS`. Plan derives from `core.DIMENSION_ORDER`, generates the schema from it, and Option 2 keeps `split_chat_reply` non-dispatching. §4.2 records only five lower-level differences, so a pedantic implementer halts at the first substantive step with a `## Blocked` entry.
- **Gate visibility:** No code gate turns red because no code is reached; the plan's own stop-and-report and end-of-6.0 checkpoint surface the halt — a hard stop, not a false green.
- **Fix:** Add §4.2 rows for (a) schema/derived-value source object and (b) `split_chat_reply` dispatch; state that "the design's names win" applies to data field names only.

### B3 — Step 6.1.5 bundles a feature change into a Rule C baseline commit
- Source: Stage 9 codebase B3.
- **Failure path:** Rule C says a baseline commit adds a baseline file and index entry "and changes nothing else"; 6.1.5 adds a real dimension and updates the hash in that same commit. A typo in the dimension entry becomes indistinguishable from an approved prompt change; the implementer must guess which instruction wins.
- **Gate visibility:** Gates 23(c), 24 and 2 are all satisfied by the bundle; no gate checks that a baseline commit contains only baseline artifacts.
- **Fix:** Split into (a) an approved baseline commit changing only baseline artifacts and the approval record; (b) a feature commit adding the `extensions.json` entry and hash update. Or explicitly amend Rule C and add a gate verifying the baseline commit's file list.

## 🟡 Major findings (not blockers under the iron-hand rule)

1. E2 test premise wrong — `import_pipeline.py:132` filters unknown keys silently; "rejected as before" is false (Stage 5 notes, Stage 7 design, Stage 8, Stage 9 all stages). Gate 1 self-corrects.
2. Success criterion #3 / §9 overstate reach — improve options are hardcoded in `index.html:652-657` and action types at 1963; dimensions render generically. Additions are API/CLI-only; the risk table wrongly names dimensions (Stage 5, Stage 8, Stage 9).
3. `[VERIFY]` placeholders in 6.0.4/6.0.5 leave design choices to the implementer; several are resolvable now (`Handler` class, `chat.py:188`, `DIMENSION_KEYS` a set, chat baseline 16, `web_ui.BASE` at line 13) (Stage 8, Stage 9).
4. Gate 23 cannot verify human approval — it checks byte-unchanged originals and index placement, not the `REFACTOR_NOTES.md` approval record (Stage 9 readiness).
5. Stale-cache payload fields (`stale`, `missing_dimensions`, `rated_total`, `rated_denominator`) conflict with the "same output format" requirement; Q1 defers to human and default gates stay green (Stage 7 design, Stage 8, Stage 9).
6. `CHAT_ACTIONS` vs `chat.HANDLERS` relationship unspecified; `HANDLERS` value shape differs from design §5.3 and is not in §4.2 (Stage 6, Stage 8, Stage 9).
7. Fail-loud `extensions.json` is a single point of failure for the whole backend; mitigation only a better message and an import smoke check; Q5 open (Stage 5, Stage 7, Stage 8).
8. Gates 1–13 and 15–17 are never defined or linked in the plan; `PHASE6_HANDOFF.md` named without a path and absent from authoritative docs (Stage 6, Stage 8).
9. Plan goals overpromise "one place" for E3/E4 which need a handler and test (Stage 7, Stage 8).
10. No Problem Statement per feature-spec standard (Stage 7 design, structural).
11. E4's route predicate input contract (raw `self.path` vs stripped path) is unspecified (Stage 7 design, Stage 8, Stage 9).
12. Risk/scope section sits in DetailedRange, outside the spec half (Stage 7 structural).
13. Line 5 "resolves nine blockers and fifteen majors" outruns evidence (Stage 7 style, Stage 9 style).
14. E5 is deliberately step-less — acceptable only if approval explicitly excludes it (Stage 9 codebase).

## 🟢 Nits

Subjective wording ("leaves most friction", "not by intuition"); "EGM" unexpanded; "export again from the link" names no source; two H3 conventions; "provisional" fields with no lifetime; "Certain until measured" off-scale; base dimension order unspecified; §13 refers to a distant checksum; gate 6 omission unexplained.

## Traceability matrix

| Raw finding | Consolidated item |
| --- | --- |
| Stage 5 B1; Stage 7 design B1; Stage 8 B1; Stage 9 readiness B1; Stage 9 codebase B1; Stage 9 style B1 | B1 |
| Stage 7 design Note 1; Stage 9 codebase B2 | B2 |
| Stage 9 codebase B3 | B3 |
| Stage 5 Notes 2/3; Stage 7 design Note 8; Stage 8 Notes 3/4; Stage 9 all E2 notes | Major 1 |
| Stage 5 Note 2; Stage 8 Note 4; Stage 9 readiness Note 2; Stage 9 style Note 2 | Major 2 |
| Stage 8 Notes 1/2/8; Stage 6 Finding 1; Stage 9 codebase Note 1 | Major 3 |
| Stage 9 readiness Note 4 | Major 4 |
| Stage 7 design Note 3; Stage 8 Note 8; Stage 9 readiness Note 5; Stage 9 codebase Note 5 | Major 5 |
| Stage 6 Finding 2; Stage 8 Note 5; Stage 9 readiness Note 6 | Major 6 |
| Stage 5 Note 2; Stage 7 design Note 5; Stage 8 Note 9 | Major 7 |
| Stage 6 Finding 1; Stage 8 Note 7 | Major 8 |
| Stage 7 design Note 6; Stage 8 Note 4; Stage 7 style Note 2 | Major 9 |
| Stage 7 design Note 7; Stage 7 structural Note 2 | Major 10 |
| Stage 7 design Note 4; Stage 8 Note 9; Stage 9 readiness Note 4 | Major 11 |
| Stage 7 structural Note 1 | Major 12 |
| Stage 7 style Note 1; Stage 9 style Note 1 | Major 13 |
| Stage 9 codebase Note 4 | Major 14 |

## Unassessed

Whether Option 1 could dispatch via stored chat actions without a frontend change; API snapshot feasibility for SSE/git routes; `check_headers.py` false positives; `web_ui.ROUTES` predicate expressibility; stale-cache fields vs output format; E5 feasibility; gate 3/`layers.json` impact from new guarded names. Eight of nine v1 blockers are resolved on paper (B2–B9); only B1 survives, and it survives in every stage report.

## Disposition

Three blockers. v2 is substantially stronger than v1, but the E3 confirm-dispatch path must be decided by the human (Option 1 with a frontend step, or Option 2 with the promise removed) before this plan can be approved. No Phase 6 code may be written until then.
