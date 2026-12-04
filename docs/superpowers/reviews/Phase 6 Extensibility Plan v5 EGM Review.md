# Phase 6 Extensibility Plan v5 — EGM Review

Target: `docs/superpowers/plans/Phase 6 Extensibility Plan v5.md` (525 lines)
Mode: consolidated full review, Stages 5–9, no per-stage pausing. All findings for this version are in this one file.
Semantic split: FeatureRange lines 1–235 (boundary `## 7. Phases` at line 236), DetailedRange lines 236–525.

## Stage 5 — Initial Zoom Out

Reviewers: `egm-zoom-out` and `egm-inventive-catalyst`, full file, zoom-out-standard.md, with the v4 review and plan supplied. Both verified the three v4 blocker fixes.

### Blockers

#### B1 — `missing_dimensions` specified as a set cannot be serialized by the existing analysis route

- **Source:** `egm-inventive-catalyst` (source-verified); zoom-out found no blockers.
- **Step:** §4.6 line 181, Q1, 6.2.5; code at `web_ui.py:241-247` and `index.html:1152-1157`.
- **What goes wrong:** §4.6 defines `missing_dimensions` as "the set of current keys absent from the cached `dimensions` dict." A literal implementation computes a Python `set`. The existing GET route passes `load_analysis`'s dict straight to `json.dumps`, which raises `TypeError`; the UI fetch is swallowed by an empty `catch(e){}`, so the stale badge Q1 promises never renders.
- **Gate visibility:** 6.1.4 checks the field at the `load_analysis` level without serialization; gate 24 checks hashes and key sets; 6.2.5's "stale badge rendering" test is unnamed and need not exercise HTTP. Gates 1/21 stay green, and the break appears only on a real stale-cache request.
- **Fix:** state in §4.6 that `missing_dimensions` is a JSON-safe value (for example a sorted list), and add a 6.2.5 test that GETs `/api/analysis/<n>` with a stale cache and asserts the serialized `stale` and `missing_dimensions` fields.

**The three v4 blockers are closed** in both §17.1 and the numbered steps:

- v4 B1 (gate 23(c) vs 6.0.5): §8.2 exempts the seed commit; §8.3, §12 and §17.1 agree; `prompt_snapshot.py`'s Modified classification no longer conflicts.
- v4 B2 (`save_analysis_plan` stamping a signature): §4.6 and 6.1.3 require non-rating writers to preserve the stored signature; 6.1.4 adds the plan-edit → re-analysis case. Source confirms the existing writer does not touch signatures and `/api/analysis/<n>` returns `load_analysis`'s dict directly.
- v4 B3 (later commit dropping an earlier dimension): Rule C requires shipped-file-plus-new-entries, gate 24(e) enforces a strict `extension_keys` superset, and 6.2.3/6.2.4 build on the 6.1.6 file.

### Notes

1. Major (zoom-out) — gate 24(e) has no operands until the first feature commit; the only earlier entry is the sentinel. Rule H makes an unrunnable gate a failure, so a literal implementation could false-red at 6.1.1. Fix: state that 24(e) applies only from 6.1.6 and is vacuous while the shipped file is default bytes.
2. Major (zoom-out) — UI wiring: existing checkboxes carry option keys; if the new route returns labels and the client posts a label, the author-verified `if o in core.IMPROVE_OPTIONS` filter drops `clarify_pov`. Fix: return each option's `key` and add a test asserting the client request shape.
3. Major (catalyst) — strict superset forbids intentional retirement of an entry forever. Fix: split retained from active keys, with a human-approved `retired_keys` list excluded from the superset check.
4. Major (catalyst) — "no change to existing payload shape" is absolute while Q1 adds four fields to the analysis payload; a literal agent may stop and report. Fix: qualify the non-goal with the Q1 exception.
5. Major (catalyst) — gate 24(e) compares recorded `extension_keys`, which no gate checks against the shipped file; a mis-recorded entry passes. Fix: derive the key set from `core.load_extensions(shipped_file)` and compare it to both the entry and the previous set.
6. Major (catalyst) — gate 25 still requires rows in `transition_table.json` for guarded names with no patch sites; this v4 finding is not disposed in §17.1. Fix: make `guarded_names.json` authoritative and require transition rows only where patch sites exist.
7. Major (catalyst) — `base_signature` in the preservation expression looks like a module-level guarded name but is not registered. Fix: compute it inline through `core.analysis_signature()` over the base tuple, or register it.
8. Major (zoom-out/catalyst) — progress/ETA is hedged on 6.0.4 confirmation; the existing action shows a loading message but the route is synchronous. Stop-and-report covers rejection; fix by stating the loading message satisfies the requirement or naming a progress step.
9. Major (catalyst) — signature preservation is a convention enforced by one test, not a structural invariant; a future writer can stamp a wrong signature. Fix: route all `meta["analysis"]` writes through one helper that preserves the stored signature unless re-rating.
10. Nit — YAGNI front-loading remains; altitude drops (exact constants in contract sections); reuse check found no gap (`core` offers only `log_failure`, `atomic_write`, `sha256_file`, `parse_json_robust`; skills/`genres.json` correctly rejected).
11. Nit — the Goal's "one data entry in one file" still reads unqualified for a shipped dimension; gate 26's binding categories and allowlist remain untested.

### Unassessed

1. Whether 6.0.4 finds every writer of `meta["analysis"]`, including any in a frozen file that 6.1.3 would need to edit.
2. Whether gate 26's AST predicate false-positives on real modules; allowlist contents untested.
3. Whether the two-commit protocol works end to end, including gate 23(a) selection and gate 24(e) superset at both feature commits.
4. Whether "design names win for data field names only" plus acceptance of `prompt_hint`/`default_weight` reconciles with §4.1 rule 2.
5. Whether stale fields break consumers of `load_analysis` beyond `/api/analysis/<n>` and `chat_context`.
6. Runtime accuracy of §2 citations not re-read (`chat.py:20`, `index.html:1962-1969`); the reviewer did confirm `analysis.py:184/360/404-417/419-427`, `index.html:652-657/1167-1207`, `web_ui.py:241-247/456-469`, `prompt_snapshot.py:16`.
7. Whether the two proposed entries' hashes and file size fit the 1 MB/200-entry contract (no scratch run).

Skipped by reviewers: no gates, scratch proofs, tests or live HTTP requests were run. Risk: the verdict rests on source reads and the plan's own protections; Notes 1 and 2 are where a literal-but-different implementation could defeat them unnoticed.

## Stage 6 — Comprehension Test

Reviewer: `egm-comprehension`, FeatureRange 1–235 and DetailedRange 236–525, document alone, no standard.

**What this proposes**

Phase 6 v5 is a plan to make adding an analysis dimension (E1) or an improve option (E2) a single data entry in `extensions.json` instead of a code edit, while keeping prompts, API payloads, and data unchanged by default. It ships two real entries — the `point_of_view` dimension and the `clarify_pov` option — through human-approved baseline commits, plus one approved UI step (6.2.5) that renders the option list and a stale-cache badge. Work is ordered as prerequisites (6.0), E1 (6.1), E2 (6.2), with E3/E4/E5 explicitly deferred, and every step is governed by tests, prompt-hash baselines, and approval checkpoints. The document is itself a revision of v4 after a prior full review, which it disposes of in section 17.

**How the existing system works, per this document**

The backend keeps base dimensions and improve options as constants in `core.py` (`DIMENSION_KEYS` is a set; `IMPROVE_OPTIONS` a mapping), so adding either today means editing those constants plus the code and tests that read them. Prompts are frozen and checked by a prompt-snapshot hash gate (gate 2) against an immutable `prompt_baseline.json`. Analysis results are cached in `meta["analysis"]` keyed by scene hash; `analyze_scene` returns the cached payload on a hash match, `save_analysis_plan` is a second writer, and `load_analysis` returns the cached dict. Guarded names must be read as `module.name`, modules are layered L0–L6 with no upward/sideways imports, and `index.html` hardcodes six improve options while rendering dimensions generically.

### Blockers

None. Every section in the 1–525 range could be paraphrased, and the document supplies its own glossary, decision log, gate matrix and deferred-confirmation steps so its parts connect. No required step is absent with a concrete failure path the gates would miss.

### Notes

1. §4.6 line 181 and 6.2.5 line 265 — the stale fields live only on `load_analysis`'s returned dict, and 6.2.5 renders "the stale badge from `load_analysis`," but no step names the route that carries the field into the UI payload. A fresh reader cannot connect marker to badge without assuming the analysis API is built from `load_analysis`; 6.0.4 maps `meta["analysis"]` readers, not this payload path. Low risk: 6.2.5 includes rendering tests.
2. §4.1 lines 129–132, §4.2/§10 lines 157–160/333 — entries carry only `key`, `label`, `description`, yet "point breakdown" is a stated requirement and the design's `default_weight` is only conditionally accepted. The plan never explains how a shipped dimension participates in scoring versus merely adding a schema label. Deferred to 6.0.3 and covered by normalization tests.
3. §6.0.5 line 244 and glossary line 455 — "special key value `absent-or-default`" is ambiguous about whether that is the entry's `name`, its `extensions_sha256`, or a sentinel; gate 23(a) describes it as the selected entry. The scratch proof would expose a wrong implementation.
4. §4.2 chat-action row line 156, §3.2 line 118, 6.1.4 line 255 — identifiers `split_chat_reply`, `HANDLERS`, `do_GET`/`do_POST`, `llm.llm_call` are not defined inline; they occur only in deferred or test contexts.
5. Terms table line 23 — "frozen at import" assumes the reader knows about two `load_dotenv` calls and their location.

### Unassessed

1. Whether the analysis API payload is produced from `load_analysis`, which the stale badge's success criterion depends on; 6.0.4 does not explicitly cover this path.
2. Accuracy of §2 code citations; 6.0.4 confirms or rejects them.
3. Whether `EXTENSIBILITY_DESIGN.md` really has the field names and differences described as "as reported".
4. Whether a schema generated from `DIMENSION_ORDER` at 6.1.2 is byte-identical, and whether the existing Analyze action shows progress/ETA — both settled by gate 2 and 6.0.4.

## Stage 7 — Critic Review

Reviewers: `egm-design` (feature-spec-standard), `egm-structural` (feature-spec-standard), `egm-style` (no standard). FeatureRange 1–235; 236–525 read for gate visibility and cross-reference validity. All three verified the three v4 blocker fixes in text.

### Blockers

None from any reviewer. No finding in the audited range satisfies all three iron-hand elements. The v4 blockers are closed: gate 23(c) exempts 6.0.5 only (§8.2, §8.3); non-rating writers preserve the stored signature (§4.6, 6.1.3, 6.1.4, with `save_analysis_plan` in editable `analysis.py`); and Rule C plus gate 24(e) require shipped-file-plus-new-entries with a strict `extension_keys` superset. The four human decisions (two real entries, UI step, hybrid validation, 200/1 MB limits) are coherently reflected. Every remaining failure turns a gate red, is held at 6.0.4/stop-and-report, or is a disclosure.

### Notes

1. Major (design) — 6.2.5's "stale badge rendering" and "error rendering" tests cannot exercise `index.html` JavaScript: the server is forbidden and there is no JS runtime. Likely tests only assert payload fields. Fix: call them payload-contract tests and add a static assertion on the template's rendering hook, or drop "rendering".
2. Major (design) — the data-driven option list needs labels for the seven base options; extension entries have `label` but `core.IMPROVE_OPTIONS` is key→instruction with no label, so `/api/extension_options` would render blanks. Fix: name the base-label source at 6.0.4 and add a default-bytes assertion.
3. Major (catalyst, Stage 5) — strict superset forbids intentional retirement forever; fix with a human-approved `retired_keys` list excluded from the superset check.
4. Major (catalyst, Stage 5) — gate 24(e) trusts recorded `extension_keys` with no check against the shipped file; fix by deriving the set through `core.load_extensions(shipped_file)`.
5. Major (catalyst, Stage 5) — `base_signature` in the preservation expression looks like an unregistered module-level guarded name; fix by computing it inline through `core.analysis_signature()` over the base tuple or registering it.
6. Major (style/catalyst, recurring) — "no change to the shape of any existing payload" remains absolute while Q1 adds four fields; fix by qualifying to the default configuration with the Q1 exception.
7. Major (style) — §4.3's "Empty shipped file until 6.2.4" is false from 6.1.6 onward; fix to "No improve-option entries until 6.2.4".
8. Major (style) — Rule C's "changes only `extensions.json` and its recorded hash" does not name `prompt_baselines.json`; fix by naming it.
9. Minor (design/catalyst, recurring) — gate 25 requires `transition_table.json` rows for guarded names with no patch sites; state the row shape or make `guarded_names.json` authoritative.
10. Minor (design) — `core.log_failure` is assumed to exist with a usable signature but is not in 6.0.4's confirmation list; add it.
11. Minor (design) — "Neither needs a code edit at ship time" conflicts with the 6.2.5 UI edit; qualify as no code edit to the data path.
12. Major (structural, recurring) — Risks & Mitigations sits in §12 outside the audited spec half with no pointer; Rule G's retirement is recorded only in §18.1; two H3 conventions; bold lead-ins in §2; the two terms tables in §0 and §18.1 have drifted wording.
13. Nit — altitude drops (exact constants in contract sections); design field names vs §4.1 rule 2; "Lowest parsing risk" superlative after an unmeasured disclaimer; "the point total" undefined; scalability of 200 long descriptions unmeasured.

### Unassessed

1. Whether the analysis payload actually flows through `load_analysis` so `stale` reaches `index.html`; 6.0.4 maps `meta["analysis"]` readers but not the endpoint link.
2. Whether `/api/extension_options` is reachable through `web_ui.do_GET` routing, or only tested by direct handler calls (gate 22 excluded).
3. Runtime accuracy of §2 citations (`analysisHtml`, hardcoded options, progress/ETA); a rejection changes §1 reach.
4. Whether `core.log_failure` exists with a usable signature.
5. Whether the two-commit protocol works end to end for both real entries, including sentinel selection and scratch proofs.
6. Whether gate 26's heuristic false-positives on real modules; allowlist untested.
7. Whether `point_of_view` actually yields a model rating; only temporary-file tests are planned.
8. Whether v5's §6.0.2 amendment targets exist in Modularization Plan v5.md as named; that file was not supplied.

Skipped by reviewers: no gates, scratch proofs, runtime code or UI execution. Risk: the zero-blocker verdict rests on textual fixes and the 6.0 checkpoint, not on a green gate.

## Stage 8 — Intermediate Zoom Out

Reviewer: `egm-zoom-out` (fresh retry after a usage-limit stop), full file, zoom-out-standard.md, with the Stages 5–7 report and the v4 review supplied.

### Blockers

No new blocker. **Carry-forward:** v4's three blockers do not carry forward — gate 23(c) exempts 6.0.5 only (§8.2, §8.3, §17.1); non-rating writers preserve the stored signature with a plan-edit → re-analysis test (§4.6, 6.1.3/6.1.4, §17.1); and Rule C plus gate 24(e) require shipped-file-plus-new-entries with a strict `extension_keys` superset (§5, §8.2, 6.2.3/6.2.4, §17.1).

**v5 Stage 5's blocker does carry forward**, source-verified again: `missing_dimensions` defined as a Python set raises `TypeError` in `web_ui.py:244-246`'s `json.dumps`; `index.html:1151-1157` swallows the fetch error in an empty `catch(e){}`, so the Q1 badge never renders. 6.1.4 checks the field without serialization, 6.2.5's rendering test cannot run JS, and no gate issues a real stale-cache GET. Fix remains: make the value JSON-safe (for example `sorted(...)` → list) in §4.6 and add one HTTP-level assertion in 6.2.5.

### Notes

1. Highest remaining friction — no step names the route carrying `load_analysis`'s stale fields into the UI payload, and 6.2.5's rendering tests cannot exercise JavaScript. Rename them payload-contract tests and add the HTTP assertion from the blocker fix.
2. Stage 7 — no label source for the seven base options (`core.IMPROVE_OPTIONS` is key→instruction; only extensions carry `label`); `/api/extension_options` would render blanks. Name the base-label source at 6.0.4 and assert non-empty labels under default bytes.
3. Comprehension/Stage 7 — "point breakdown" is a requirement, but no step explains how a shipped dimension participates in scoring rather than only adding a schema label; deferred to 6.0.3.
4. Recurring — YAGNI front-loading is now a human-approved scope decision (Q2/Q6), and gates exercise the machinery; no broken path.
5. Recurring — altitude drops: exact constants and helper names sit in contract sections; 6.0.4 restates them in `PHASE6_MAP.md`.
6. Stage 5/7 — strict superset forbids intentional retirement forever; no `retired_keys` escape. Retirement is not a current requirement.
7. Stage 5/7 — gate 24(e) compares recorded keys without checking the shipped file; human approval is the only guard.
8. Stage 5 — `base_signature` looks like an unregistered guarded name; gate 25 would turn red, a safe halt.
9. Stage 5 — gate 24(e) activates at 6.1.1 before any feature entry exists; Rule H could false-red; safe halt, not silent.
10. Stage 7 — the absolute payload-shape non-goal plus rule 4 conflict with Q1's four fields; safe halt.
11. Stage 7 — §4.3 "Empty shipped file until 6.2.4" is false from 6.1.6; Rule C omits `prompt_baselines.json`; §17.1's "Resolved in" column labels disclosures as resolutions.
12. Reuse check — `core.py` offers only `sha256_file`, `atomic_write`, `log_failure`, `parse_json_robust` and path/config helpers; no loader, validator, registry or signature helper to reuse. `core.log_failure` does exist at `core.py:98`, resolving Stage 7's concern. `prompt_snapshot.py` is rewired, not rebuilt. Skills/`genres.json` are correctly rejected. Context sufficiency, root-problem focus and no-premature-optimization pass; E3/E4/E5 are deferred with explicit requirements.

### Unassessed

1. Whether the analysis payload flows from `load_analysis` to `index.html`; highest-impact unknown for the carried-forward blocker's blast radius.
2. Whether `/api/extension_options` is reachable through `web_ui.do_GET` routing or only tested by direct calls.
3. Whether `core` stays stdlib-only with the new loader, validator and byte-identical schema.
4. Whether the two-commit protocol works end to end, including sentinel selection and superset at both feature commits.
5. Whether gate 26's AST predicate false-positives on real modules; allowlist untested.
6. Whether 6.0.4 finds a `meta["analysis"]` writer in a frozen file that 6.1.3 must sign but §9 forbids editing.
7. Whether `point_of_view` yields a model rating beyond schema presence.
8. Whether design fields reconcile with §4.1 rule 2 at 6.0.3.
9. Whether both entries' hashes and file size fit the 200-entry/1 MB contract — no scratch run.

Skipped by reviewer: no gates, scratch proofs, tests or live HTTP runs. Risk: if 6.2.5's tests only assert `load_analysis` fields, the real route's serialization failure stays invisible to every gate.

## Stage 9 — Implementation Readiness Test

Reviewers: `egm-implementation-readiness` and `egm-codebase-details` (implementation-readiness-standard), `egm-style` (no standard). DetailedRange 236–525, full file read for cross-reference. Codebase-details re-read the relevant source and found all code citations in the audited range accurate.

### Blockers

#### 9-B1 — The 6.0.7 cache characterization becomes false at 6.1.6 and Rule C forbids fixing it there

- **Source:** `egm-codebase-details` B1 and `egm-implementation-readiness` B1 (both code-verified).
- **Step:** 6.0.7 line 246, 6.1.3 line 254, 6.1.6 line 257, Rule C line 211, rule 8 line 228, gates 21/1.
- **What goes wrong:** 6.0.7 asserts that an old-format cache (no signature) is returned as-is by `load_analysis` and by a cache hit in `analyze_scene`. After 6.1.6 ships `point_of_view`, the current signature differs from `base_signature`; an unsigned cache is treated as base-written, so `load_analysis` adds the four stale fields and `analyze_scene` falls through to a fresh model call. Both assertions fail. 6.1.3's claim that "the 6.0.7 test passes unchanged for base-only caches" is incompatible with §4.6's unsigned-cache rule once the current signature changes, and Rule C limits the feature commit to `extensions.json`.
- **Gate visibility:** gates 21 and 1 go red at 6.1.6 and again at 6.2.4; rule 8 reverts; every retry repeats. No gate distinguishes a stale characterization test from a broken ship.
- **Fix:** in 6.1.4, before any ship, condition or retire the 6.0.7 assertions (patch the derived order/keys to base-only, or change the assertions to the stale/re-analysis result); delete the "passes unchanged" claim in 6.1.3. Do not edit the test in 6.1.6/6.2.4.

#### 9-B2 — 6.2.5 defines neither the response fields nor a label source, so the approved UI step can delete the existing Improve options

- **Source:** `egm-implementation-readiness` B2; corroborated by design Stage 7 Note 2 and codebase Note 1.
- **Step:** 6.2.5 line 265, §4.1 lines 129–132, §4.8 lines 194–198, gate 22 exclusion line 305.
- **What goes wrong:** the route returns "improve_options and dimensions labels," but `core.IMPROVE_OPTIONS` maps keys to instruction text with no label; only extension entries have `label`. At 6.2.5 the shipped file has one option, `clarify_pov`. An implementer who renders the list "from that response" and removes the hardcoded inputs at `index.html:652-657` leaves the user with only the new option; the existing options disappear.
- **Gate visibility:** gate 21's tests are written against whatever shape the implementer chose and pass; gate 1 counts tests; gate 9 permits the UI edit; gate 22 is excluded. No gate compares the rendered set with the pre-6.2.5 set.
- **Fix:** state in 6.2.5 that the response contains the full effective list — every existing key with its current human label plus extension entries with their `label` — and add a test that the default response still contains the existing options (for example `add_details`, `fix_continuity`).

#### 9-B3 — `missing_dimensions` as a set breaks the analysis route (carried from Stage 5)

- **Source:** `egm-inventive-catalyst` Stage 5 B1; confirmed carried forward by Stage 8.
- Confirmed again: §4.6 line 181, `web_ui.py:244-246`, `index.html:1151-1157`. No revision happened between Stage 5 and Stage 9. Fix remains a JSON-safe value plus an HTTP-level assertion in 6.2.5.

### Notes (deduplicated, most to least plausible)

1. Major — gate 24(e) activates at 6.1.1 with no feature entry to compare; Rule H could false-red. Fix: state it applies from 6.1.6 and is vacuous while the shipped file is default.
2. Major — gate 25 requires `transition_table.json` rows for new guarded names that have no patch sites; §6.1.1 defers to "6.1.1 of v4," which is not in the authoritative document list, and names an `ARCHITECTURE.md` heading that does not exist verbatim. Fix: restate row shape and exact heading inline.
3. Major — `base_signature` in §4.6 looks like an unregistered module-level guarded name; gate 25 would turn red. Fix: compute it inline through `core.analysis_signature()` or register it.
4. Major — the absolute "no payload shape change" non-goal and rule 4 conflict with Q1's four stale fields; fix by qualifying to the default configuration.
5. Major — `description` is listed as consumed by the schema, but 6.1.2 generates the schema from keys only, so `point_of_view`'s guidance text never reaches the model. Fix: include it in the schema with a re-baseline, or drop `description` from the contract.
6. Major — progress/ETA remains hedged: `/api/analyze_scene` is synchronous and the UI shows only a generic overlay; 6.0.4 records frontend findings "as notes only" while §17.1 says stop-and-report. Fix: make the stop-and-report condition explicit in 6.0.4.
7. Major — 6.2.5's "stale badge rendering" and "error rendering" tests cannot exercise JavaScript with the server forbidden and no new dependencies; rename them payload-contract tests, add the HTTP assertion from 9-B3, and name the temp-file injection mechanism.
8. Major — strict superset forbids intentional retirement forever; a `retired_keys` list would be a human-approved escape (not a current requirement).
9. Major — gate 24(e) trusts recorded `extension_keys` with no check that they match the shipped file; derive them through `core.load_extensions(shipped_file)`.
10. Major — §9 Created lists `extensions.json` entries at 6.1.5/6.2.3, which explicitly leave the file unchanged; fix to "created at 6.1.1; entries ship at 6.1.6/6.2.4".
11. Major — the field-name mapping is unresolved: the design gives improve options only `key`/`instruction` with no `label`, while §4.2 says design names win for field names; keep `label` and pin the mapping at 6.0.3.
12. Major — 6.0.6 requires binding categories in `PHASE6_MAP.md` but 6.0.4's deliverables omit them; add them.
13. Nit — base-options holder unnamed; §10 calls the Modularization Plan's "Phase matrix" a gate matrix; `core.log_failure` log not directly tested; §17.1's "Resolved in" column labels disclosures as resolutions; YAML-style risk likelihoods uncalibrated; recurring YAGNI, altitude drops, H3 conventions and duplicated glossary.

### Unassessed

1. Whether `/api/analysis/<n>` really returns `load_analysis`'s dict and whether the analysis payload flows to `index.html`; decides the blast radius of 9-B3.
2. Whether `/api/extension_options` is reachable through `web_ui.do_GET` routing or only tested by direct calls.
3. Whether `core` stays stdlib-only while adding loader, validator and byte-identical schema.
4. Whether the two-commit protocol works end to end, including sentinel selection and `extension_keys` superset at both commits.
5. Whether gate 26's AST predicate false-positives on real modules; allowlist untested.
6. Whether 6.0.4 finds a `meta["analysis"]` writer in a frozen file that 6.1.3 must sign but §9 forbids editing.
7. Whether `point_of_view` yields a model rating and whether `description` reaches the prompt.
8. Whether `validate_extensions(data)` can enforce file-size limits without a path argument, and how the route obtains an `error` string from a fresh validation.
9. Whether scratch hashes for both shipped entries match the real post-ship prompt hashes.

Skipped by reviewers: no gates, tests, scratch proofs or runtime UI execution. Risk: 9-B1 and 9-B2 surface only when gates 21/1 run at 6.1.6/6.2.5, and 9-B3 only on a real stale-cache HTTP request.

---

## Consolidated Review

Mode: consolidated all five EGM rubrics (Stages 5–9) on the current 525-line v5. All findings for this version are in this one file. Ten reviewer sessions were dispatched; Stage 8 needed one fresh retry after a usage-limit stop.

Status: **three blockers. v5 is not approvable as written.** No Phase 6 code was written and no review findings were applied to the plan.

### 🔴 Blockers (deduplicated)

| ID | Step and failure path | Gate visibility | Smallest fix |
| --- | --- | --- | --- |
| B1 | §4.6 defines `missing_dimensions` as a Python set; the existing analysis route cannot `json.dumps` it, the UI empty-catch hides the error, so the Q1 stale badge never renders | 6.1.4 tests the function, not serialization; 6.2.5's rendering test cannot run JS; gates green | Make the value JSON-safe (`sorted(...)` → list) and add one HTTP-level assertion in 6.2.5 |
| B2 | 6.0.7 asserts an unsigned cache is returned as-is; after 6.1.6 it is stale, so the test fails, and Rule C forbids editing it in the feature commit | Gates 21/1 red at 6.1.6 forever; rule 8 reverts | Condition or retire the test in 6.1.4; delete "passes unchanged" in 6.1.3 |
| B3 | 6.2.5 does not define response fields or a label source for base options; the UI can render only `clarify_pov`, deleting the existing Improve options | Tests are written to the implementer's chosen shape; gate 22 excluded; no set comparison | Return the full effective option list with existing labels and assert `add_details`/`fix_continuity` survive under default bytes |

**The three v4 blockers are closed** in text and numbered steps; Stage 8 re-read each location and confirmed.

### 🟡 Major findings (not blockers under the iron-hand rule)

1. Gate 24(e) has no operands until the first feature commit; Rule H could false-red.
2. Gate 25 / §6.1.1 guarded-name rows have no defined schema for zero-patch-site names and point at a superseded document.
3. `base_signature` is an unregistered guarded name.
4. The absolute payload-shape non-goal conflicts with Q1's four fields.
5. `description` never reaches the model in the generated schema.
6. Progress/ETA is hedged against a synchronous route with no explicit stop-and-report in 6.0.4.
7. 6.2.5's rendering tests cannot exercise JavaScript; temp-file injection unspecified.
8. Strict superset forbids intentional retirement; gate 24(e) trusts recorded keys without checking the file.
9. §9 mislabels when `extensions.json` entries are created; field-name mapping for `label` is unresolved; binding categories omitted from 6.0.4.

### Traceability matrix

| Raw finding | Consolidated item |
| --- | --- |
| Stage 5 catalyst B1; Stage 8 carry-forward; codebase Stage 9 cites the same source | B1 |
| Stage 9 codebase B1; Stage 9 readiness B1 | B2 |
| Stage 9 readiness B2; Stage 7 design N2; Stage 9 codebase N1 | B3 |
| Stage 5 N1; Stage 8 N9; Stage 9 N1 | Major 1 |
| Stage 5 N5; Stage 7 N3; Stage 9 style N4; Stage 9 codebase N7 | Major 2 |
| Stage 5 N7; Stage 8 N8 | Major 3 |
| Stage 5 N4; Stage 7 style N1; Stage 9 style N1 | Major 4 |
| Stage 9 readiness N1; Stage 6 N2 | Major 5 |
| Stage 5 N4; Stage 7 N4; Stage 9 codebase N3; Stage 9 readiness N4 | Major 6 |
| Stage 7 design N1; Stage 8 N1; Stage 9 N7 | Major 7 |
| Stage 5 N3; Stage 8 N6; Stage 9 N8 | Major 8 |
| Stage 5 N5; Stage 7 N4; Stage 9 codebase N4; Stage 9 readiness N2/N6; Stage 9 style N2 | Major 9 |

### Disposition

Three blockers, two of them verified against source. Each has a small named fix, but none was applied: you asked for a review. B2 would stop the approved E1 ship at gate 21, B3 can silently remove the existing Improve options, and B1 hides the stale badge you chose in Q1. The nine majors are safe halts or disclosures. Next step is your call: apply the three fixes to v5 and re-review the delta, or keep v5 as a review record. No Phase 6 code is permitted until a plan is approved.
