# Phase 6 Extensibility Plan v4 — EGM Review

Target: `docs/superpowers/plans/Phase 6 Extensibility Plan v4.md` (412 lines at review time; section 18 was added afterwards, bringing the file to 532 lines. Sections 1–17 and every line number cited in this report are unchanged.)
Mode: consolidated full review, Stages 5–9, no per-stage pausing. All findings for this plan version are in this one file.
Semantic split: FeatureRange lines 1–219 (boundary `## 7. Phases` at line 220), DetailedRange lines 220–412.

## Prior review disposition (kept for traceability)

A Stage 9 re-audit of an earlier revision of v4 found two blockers: the inherited v3 false improve-option characterization (B1) and `analyze_scene` returning a stale cached payload so a shipped dimension was never rated (B2). Both were fixed in place by source inspection; the `egm-style` re-audit then completed on a fresh retry with zero blockers. This is a fresh full review of the resulting file, not a continuation of that re-audit. No code was written.

## Stage 5 — Initial Zoom Out

Reviewers: `egm-zoom-out` and `egm-inventive-catalyst`, full file (1–412), zoom-out-standard.md. Context sufficiency, root-problem focus, and reuse check pass: `core` offers only `parse_json_robust` (an LLM-output parser) and `sha256_file`, and the skills/`genres.json` data-only patterns are correctly rejected for rated and structured entries in §3.1 Option B.

### Blockers

None from either reviewer. No finding satisfies all three iron-hand elements. The v3 code-verified blocker is closed: §2 line 93, 6.0.7 line 230, 6.2.2 line 246, §11 line 326 and §17.1 all state silent filtering. The catalyst independently confirmed `import_pipeline.py:132` and that `index.html:1167-1181` already shows progress/ETA for the Analyze action, so signature-mismatch re-analysis adds no unhandled long-running action.

### Notes

1. Major (both reviewers) — YAGNI front-loading. The shipped file is `{"version": 1}\n` (zero extensions), yet a loader, five-limit validation, three guarded values, a cache signature, four stale fields, a two-commit baseline protocol, seven rules, six new gates, seven prerequisite steps, three documents and five scripts precede any feature. §3.1 Option E and §15 Q6 let the human stop, and gates exercise the machinery, so no gate goes red and no broken-project path exists. Fix: size to the named feature or land only the minimal data path first (loader + derived values + byte-identical schema), deferring signature/baseline to the first real dimension.
2. Major (both) — fail-loud import is a whole-backend single point of failure. One typo in a runtime-edited `extensions.json` takes down all 18 modules; gate 4 checks at commit, not later edits. Disclosed human decision (Q4) with a named guarded fallback. Fix: commit-time pre-flight validator plus a guarded runtime fallback through `core.log_failure`, with the invalid entry named.
3. Major (both) — stale caches persist with "not rated" and a denominator until a manual Analyze; `index.html` rendering is out of scope and `chat_context` reads the raw cached dict. Disclosed in §4.6 and Q1. Fix: non-long-running stale badge plus user-initiated re-analysis if the human chooses it.
4. Major (zoom-out) / Nit (catalyst) — altitude drops: exact regex, 65536/50/60/400/2000 limits, literal bytes and the SHA-256 construction sit in contract sections. No gate outcome changes; 6.0.4 restates them in `PHASE6_MAP.md`. Fix: keep rules in §4 and move constants to the map.
5. Major (zoom-out) — gate 23(c) checks that an approval reference exists, not who wrote it; authenticity rests on human review of the baseline commit. Fix: a commit signature or separate approval gate if authenticity matters.
6. Nit (both) — E2 is API-only (`index.html:652-657` hardcodes six options, `cli.py` has no improve path); honestly disclosed and behind a separate approval.
7. Nit — Goal's "one data entry in one file" still reads as unqualified for a *shipped* E1 dimension, which needs a baseline commit and approval line; §14 already qualifies it. Fix: qualify the Goal sentence too.
8. Nit — Q7 asks where `PHASE6_HANDOFF.md` lives while §0 already names `docs/superpowers/PHASE6_HANDOFF.md`. Fix: close Q7.

### Unassessed

1. Runtime accuracy of `[VERIFY]` citations in §2 — E1 end-to-end reach (`analysisHtml`), the six hardcoded options, and `cli.py` are provisional until 6.0.4; the catalyst confirmed `analysis.py:184` and `index.html:1196-1207` but not the option list or `cli.py`.
2. Whether `core` can stay stdlib-only while adding loader, validation and byte-identical schema generation (gates 14 and 6.1.2).
3. Whether the two-commit baseline protocol works end to end for a real shipped dimension, including gate 23(a) selection by shipped-file SHA-256.
4. Whether gate 26's heuristic AST checker false-positives on real modules (allowlist untested).
5. Whether the four stale fields break consumers beyond `load_analysis`; §4.6 says `chat_context` keeps reading the raw cached dict, but no test covers it.
6. Whether §4.2's "design's names win for data field names only" and 6.0.3 acceptance of `prompt_hint`/`default_weight` reconcile with §4.1 rule 2 (unknown fields are errors) without a behavior-change step.

Skipped by reviewers: no gates, scripts or scratch proofs executed. Risk: the zero-blocker verdict rests on the 6.0 human checkpoint and stop-and-report, not on a green gate.

## Stage 6 — Comprehension Test

Reviewer: `egm-comprehension`, FeatureRange 1–219 and DetailedRange 220–412, read the document alone, no standard.

**What this proposes**

Version 4 of the plan extends the Novel Studio backend (`products/novel_master/`) so that adding a rated analysis dimension (E1) or an improve option (E2) becomes a single data entry in a new `extensions.json`, with no code edit and no prompt, API, or data change in the default configuration. A `core` loader validates the file and derives an ordered dimension tuple, a dimension-key set, and an improve-option map at import; the analysis prompt schema and cache signature read that derived order, stale caches are marked (never rewritten) on read, and a signature mismatch makes `analyze_scene` re-analyze. Real entries ship through a two-commit protocol: a human-approved baseline commit that stores prompt hashes keyed by the file's SHA-256, then a feature commit that swaps in the file. The plan first runs prerequisite steps (6.0) that reconcile the design, map/confirm reported code citations, and build the gate infrastructure, then stops at a human checkpoint; E3/E4/E5 are explicitly deferred.

**How the existing system works, per this document**

The backend is a layered package (L0–L6 plus a `studio.py` facade), with `core.py` holding shared constants and importing only the standard library; guarded names must always be read as `module.name` so tests can patch them. The analysis prompt schema hardcodes eight dimension keys in a fixed order, while `DIMENSION_KEYS` is a set used only order-independently; improve options are read through `IMPROVE_OPTIONS.get(o, o)`, but an `if o in IMPROVE_OPTIONS` filter silently drops unknown keys. `analyze_scene` and `load_analysis` read/write per-scene `meta["analysis"]` caches, and the UI renders dimensions generically but hardcodes six improve options, so a new option is API-reachable only. A frozen-prompt gate (gate 2) compares prompt hashes against a baseline, and a numbered gate suite (1–26) with break-the-mock checks guards each step; gate 22 (API snapshot) is expressly excluded from this plan.

### Blockers

None. Each major section can be paraphrased from the document alone. Every concrete failure path constructible from a comprehension gap is either caught by a listed gate and reverted under rule 6.8, or is an intended, human-approved behavior change rather than an unnoticed break.

### Notes

1. Major — `label` has no defined consumer and the derived `IMPROVE_OPTIONS` value is ambiguous (§4.1 line 131, validation line 139, 6.2.1 line 245, 6.2.2 line 246). Both `label` and `instruction` are listed as consumed by E2, but only "uses its instruction text" is described; a fresh reader cannot tell whether `label` is dead data. Gates catch a wrong mapping (6.2.2 under gate 1).
2. Major — "No API payload shape change" (§1 line 50) is not explicitly reconciled with the four stale fields added to `load_analysis`'s returned dict (§4.6). The only implied resolution is that the default config never yields a stale cache. Disclosed and occurs only after an approved feature commit.
3. Nit/Major — `absent-or-default` selection is shown by a scratch proof, not explained: gate 23(a) selects by matching `extensions_sha256`, but the seed value is a literal sentinel rather than a hash, so a fresh reader cannot tell how a sentinel matches a present default-bytes file. Gate 2/23 turn red if wrong.
4. Nit — Rule E's pure-function unit tests have no implementing step or gate; 6.1.4/6.2.2 add integration-style tests instead.
5. Nit — the three pre-existing dirty files under `projects/` are never named (§2, §6 rule 6, gate 9, §13); the agent must infer them. Gate 12 would fail on an unintended change.
6. Nit — §0 refers to items marked `[VERIFY]`, but no such marker appears in v4; the reference may be stale.
7. Nit — `core.log_failure` is offered as a fallback in Q4 but is neither defined nor shown to exist.

### Unassessed

1. The meaning of "the point total" and how `prompt_hint`/`default_weight` would feed it without changing default output (§4.2); deferred to 6.0.3/6.0.4.
2. Whether the four stale fields actually reach external API callers; only the textual tension was confirmed.
3. Whether `EXTENSIBILITY_DESIGN.md`'s real field names map cleanly to the working names; explicitly discovered at 6.0.3.

## Stage 7 — Critic Review

Reviewers: `egm-design` (feature-spec-standard), `egm-structural` (feature-spec-standard), `egm-style` (no standard). FeatureRange 1–219, with 220–412 read for gate visibility and cross-reference validity. The design reviewer reported that `agents/design.md` was not present in the bundle and used the canonical `agents/design_critic.md` persona (`egm-design`), which is the registered persona name.

### Blockers

Two design reviewer sessions were dispatched (the first returned late; the retry returned earlier with no blockers). The late result found one blocker, recorded here; the retry did not rule it out, so it stands.

#### B1 — A second feature commit can silently delete a previously approved E1 dimension

- **Step:** Rule C (line 195) with §1 line 74, §16 step 3, and 6.2.3/6.2.4 (lines 247–248).
- **What goes wrong:** Rule C makes a feature commit replace `extensions.json` wholesale, and 6.2.3 describes a proposed file with "improve options only" whose hashes equal the current baseline's. §16 explicitly runs 6.1 then 6.2. If a real E1 dimension shipped at 6.1.6 and the E2 file at 6.2.3 is built from the section-4.1 default bytes plus an option, the dimension is dropped and the "hashes equal the current baseline's" claim is false. No stop-and-report covers that contradiction.
- **Gate visibility:** gate 24 accepts any shipped hash listed in `prompt_baselines.json` and never compares the new file to the previously shipped one; gate 23(a) selects the entry computed from the same new file, so gate 2 matches; gates 1/21 use temporary files. Every gate passes while an approved user-visible feature is gone.
- **Fix:** require each proposed feature file to be the currently shipped file plus its new entries; make 6.2.3's unchanged-hashes claim conditional on no shipped dimension; add a gate-24 check that the new extension-key set is a strict superset of the previous one.

v3's code-verified blocker remains closed: §2, 6.0.7, 6.2.2, §11 and §17.1 all state silent filtering, with a stop-and-report safeguard. The retry found no false-green path among steps 6.0.1–6.2.4 and gates 1–26 other than the blocker above.

### Notes

1. Major (design) — gate 23(c) rejects the 6.0.5 commit that creates `prompt_baselines.json`: the same commit rewires `prompt_snapshot.py`, which §9 classifies as "Modified," not a baseline artifact. A literal gate implementation fails the 6.0 exit gate and rule 8 reverts. Not a blocker (false red, safe halt). Fix: exempt the seed-creation commit, declare `prompt_snapshot.py` a baseline artifact, or split the rewire into its own step.
2. Major (design, recurring from Stage 5) — fail-loud import is a whole-backend single point of failure for a non-programmer author's runtime edit; gates test the committed valid file only. Q4 is open. Fix: make Q4 a blocking approval before 6.1.1, or add a commit-time pre-flight validator and the `core.log_failure` fallback.
3. Major (design, recurring) — E2 ships API-only while `index.html` hardcodes six options and `cli.py` has no improve path; every gate stays green. Disclosed at Q3. Fix: qualify the Goal and confirm Q3 before treating E2 as delivered.
4. Major (design, recurring from Stage 6) — stale fields change `load_analysis`'s returned dict shape; define their lifetime and map consumers in 6.0.4.
5. Major (design, recurring) — "one data entry in one file" understates a shipped E1 dimension, which needs an approved baseline commit and feature commit. Fix: "one data file plus an approved baseline entry for E1."
6. Major (structural) — Risks & Mitigations sits in §12 (DetailedRange), not the audited spec half; content exists and cross-references resolve. Fix: add a pointer in §1/§3 or record §12 as the authoritative location.
7. Minor (design) — design field names (`analysis_dimensions`, `prompt_hint`, `default_weight`) vs §4.1 rule 2 (unknown fields are errors) can halt at 6.0.3. Fix: pin authoritative names at 6.0.3 before 6.1.1 is written.
8. Minor (design) — "dozens of entries" is unmeasured; 50 × 2000-char instructions ≈ 100 KB exceeds the 65536-byte cap, so the byte cap is the binding limit. Fix: drop the claim or name the real ceiling.
9. Major (style) — "cheap to add" in §1 Problem is subjective and unmeasurable; the Goal already gives the measurable form. Fix: restate using "one data entry in one file" or drop "cheap".
10. Nit (structural/style, recurring) — two H3 naming conventions; §5 skips Rule G with no record; §2 uses bold lead-ins instead of H3s; "Reach, stated honestly" self-certifies; "several reviewers"/"reviewers with code access" obscure attribution; "simply" is filler; "Lowest parsing risk" is a superlative against the document's own "nothing here is measured" disclaimer.
11. Nit (design, recurring) — Q7 asks where `PHASE6_HANDOFF.md` lives although §0 already names the path.

### Unassessed

1. Whether 6.0.4 finds a writer of `meta["analysis"]` in a frozen module (`web_ui.py`/`chat.py`): 6.1.3 requires every writer to add `meta["analysis_signature"]`, but §9 forbids editing those files. This potential file-boundary conflict could not be ruled out without source outside the audited material.
2. Whether gate 26's heuristic false-positives on real modules; the allowlist path is named but its contents are untested.
3. Whether gate 23(c)'s "baseline artifacts" wording is implemented literally at 6.0.5.
4. Whether the two-commit baseline protocol works end to end; feature steps need human approval and scratch proofs.
5. Runtime accuracy of `[VERIFY]` citations; a rejection changes §1 reach and §4.6 design.
6. Whether `load_analysis` is always called fresh as §4.6 assumes, and whether the extra fields break any consumer.
7. Whether E1 end-to-end reach holds (generic UI rendering confirmed only at 6.0.4).
8. Whether "cheap"/"dozens" can be measured; the plan defines no metric.

Skipped by reviewers: no runtime code, gate scripts, or tests executed. Risk: the zero-blocker verdict rests on the 6.0 checkpoint and stop-and-report.

## Stage 8 — Intermediate Zoom Out

Reviewer: `egm-zoom-out`, full file, zoom-out-standard.md, with the consolidated Stages 5–7 report and the v3 review supplied. Focus: additions and mitigations from Comprehension and Critic stages.

### Blockers

None. No finding satisfies all three iron-hand elements with a broken-project path. **No prior blocker carries forward:** the v3 improve-option blocker and the v4 re-audit's stale-cache blocker are both closed in text (§2/6.0.7/6.2.2/§11/§17.1 for the former; §4.6/6.1.3/6.1.4 for the latter). Every remaining failure turns a gate red (safe halt/revert), is held at the 6.0 checkpoint or a human approval step, or is a simplicity/documentation tradeoff.

### Notes

1. Highest friction (Critic, unmitigated) — gate 23(c) conflicts with the 6.0.5 seed commit: creating `prompt_baselines.json` and rewiring `prompt_snapshot.py` in one commit violates "baseline artifacts and `REFACTOR_NOTES.md` only," because §9 classifies that script as Modified. A literal gate goes red at the 6.0 exit gate; proposed fixes (exempt the seed commit, reclassify the script, or split the step) are not adopted.
2. Recurring — YAGNI front-loading: zero shipped extensions, yet seven prerequisite steps, three documents, five scripts, seven rules and six new gates precede any feature; Option E and Q6 permit stopping, and gates exercise the machinery.
3. Recurring — fail-loud import is a whole-backend single point of failure on a runtime edit; gate 4 checks the committed valid file only; accepted at Q4 with a named fallback.
4. Comprehension/Critic, partially mitigated — stale fields change `load_analysis`'s returned shape; 6.0.4 maps `meta["analysis"]` readers/writers but not `load_analysis` consumers, and no test covers a stale payload reaching an external caller.
5. Recurring — E2 is API-only (`index.html:652-657` hardcodes six options, `cli.py` has no improve path); disclosed at Q3.
6. Comprehension, partially mitigated — `absent-or-default` is proven by scratch test, not explained mechanically; gate 2/23 go red if wrong.
7. Comprehension, unmitigated — Rule E requires pure-function unit tests with explicit inputs, but no numbered step creates them; 6.1.4/6.2.2 add integration-style tests instead.
8. Recurring — altitude drops: exact constants in contract sections, restated in `PHASE6_MAP.md` at 6.0.4; no gate outcome changes.
9. Critic, mitigated by disclosure — design field names vs §4.1 rule 2 can halt at 6.0.3; §4.2 pre-authorizes the mapping and rejects extra fields unless they feed schema/points without changing default output.
10. Recurring — Goal's "one data entry in one file" still reads unqualified for a shipped E1 dimension, which needs the two commits; §14 qualifies it, §1 only partly.
11. Critic, unmitigated — "dozens of entries" is unmeasured while 50 × 2000-char instructions ≈ 100 KB exceeds the 65536-byte cap; the byte cap is the binding limit.
12. Nits — stale `[VERIFY]` reference in §0; Q7 already answered by §0; "cheap to add" subjective; Risks in §12 rather than the spec half; two H3 conventions and bold lead-ins in §2.
13. Reuse check ruled out — `core` offers `parse_json_robust`, `sha256_file`, `atomic_write`, `log_failure`; the loader/validator and signature helper are new but justified, skills/`genres.json` are rejected for rated/structured entries, and `prompt_snapshot.py` is rewired rather than rebuilt. No reinvention gap.

### Unassessed

1. Whether 6.0.4 finds a `meta["analysis"]` writer in a frozen module that 6.1.3 requires to sign but §9 forbids editing — the one plan-internal boundary conflict that could leave a real cache path unsigned with no gate.
2. Runtime accuracy of §2 citations (generic `analysisHtml` rendering, hardcoded option list, `cli.py`) until 6.0.4.
3. Whether `core` stays stdlib-only while adding loader, validation and byte-identical schema (gates 14, 6.1.2).
4. Whether the two-commit protocol works end to end, including gate 23(a) selection and the `absent-or-default` sentinel.
5. Whether gate 26's heuristic false-positives on real modules.
6. Whether stale fields reach external callers beyond `load_analysis` and break shape-sensitive consumers.
7. Whether "design names win for data field names only" reconciles with §4.1 rule 2 without a behavior-change step.
8. Whether "cheap"/"dozens" can be measured — no metric is defined.

Skipped by reviewer: no gates, scripts, scratch proofs or runtime code executed. Risk: the zero-blocker verdict rests on the 6.0 checkpoint and stop-and-report, not on a green gate.

Correction after dispatch: the original Stage 7 design reviewer returned late with a blocker (E2 feature commit can drop a previously shipped E1 dimension). Stage 8's "no prior blocker carries forward" refers to blockers inherited from earlier plan versions; it does not cover that new Stage 7 finding, which is recorded above and carried into the consolidated review.

## Stage 9 — Implementation Readiness Test

Reviewers: `egm-implementation-readiness` and `egm-codebase-details` (implementation-readiness-standard), `egm-style` (no standard). DetailedRange 220–412, full file read for cross-reference. Codebase-details re-read the relevant source and found all code citations in the audited range accurate, including both improve-option readers and the cache paths.

### Blockers

#### 9-B1 — Gate 23(c) forbids the single-commit structure mandated for 6.0.5
- **Source:** `egm-codebase-details` B1, `egm-implementation-readiness` B2; echoed by design and Stage 8.
- **Step:** 6.0.5 (line 228), §6 rule 2 (one numbered step per commit), gate 23(c) (line 284), matrix row `23 | 6.0.5 | 6.0.5` (line 296), 6.0 exit gate (line 232).
- **What goes wrong:** 6.0.5 must create `prompt_baselines.json` and rewire `prompt_snapshot.py` in one commit. Gate 23(c) allows an index change only in a commit touching "baseline artifacts and `REFACTOR_NOTES.md`," while the plan lists that script under "Modified" code. The plan's own example of a baseline commit (6.1.5) excludes the rewire.
- **Gate visibility:** gate 23(c) is active from 6.0.5 and turns red on the step that creates it; rule 8 reverts, and every retry repeats. The 6.0 exit gate is unreachable.
- **Fix:** exempt the seed-creation commit from gate 23(c), split 6.0.5 into a baseline-only commit plus a rewire commit (updating the matrix and activation step), or declare `prompt_snapshot.py` a baseline artifact.

#### 9-B2 — `save_analysis_plan` stamps the current signature on a stale cache, cancelling re-analysis
- **Source:** `egm-codebase-details` B2, `egm-implementation-readiness` B1 (both code-verified).
- **Step:** 6.1.3 (line 238), §4.6 (lines 178–180), §14 criterion 4 (line 352); code at `analysis.py:404-417` and `/api/save_plan` (`web_ui.py:456-469`).
- **What goes wrong:** §4.6/6.1.3 require every writer of `meta["analysis"]` to write `meta["analysis_signature"]`, and the only signature function named returns the *current* signature. `save_analysis_plan` is such a writer but does not re-rate dimensions. After a dimension ships, editing the improvement plan on an old cache stamps it with the current signature; `load_analysis` then adds no stale fields and `analyze_scene` returns the cached dict without a model call. The re-analysis fix is defeated on the most likely user path.
- **Gate visibility:** 6.1.4 tests loading an old cache and calling `analyze_scene` directly; neither goes through `save_analysis_plan`. Gates 1/21/23/24 stay green.
- **Fix:** require non-rating writers to preserve `meta.get("analysis_signature", base_signature)` rather than write the current signature; add a 6.1.4 case that edits a plan on a stale cache and asserts it stays stale and still triggers a fresh `analyze_scene` call.

#### 9-B3 — A later feature commit can drop an approved dimension from an earlier one
- **Source:** late Stage 7 design B1; readiness Note 1 and codebase Note 1 corroborate.
- **Step:** Rule C (line 195), §1 line 74, §16 step 3, 6.2.3/6.2.4 (lines 247–248).
- **What goes wrong and gate visibility:** as recorded under Stage 7 B1 — an improve-options-only file built from default bytes removes an E1 dimension shipped at 6.1.6, while gate 24 selects the new entry's hashes, gate 2 matches, and gates 1/21 use temporary files. All gates green, approved feature gone.
- **Fix:** require the proposed file to be the currently shipped file plus new entries; make unchanged-hashes conditional on no shipped dimension; add a gate-24 extension-key superset check.

### Notes (deduplicated, most to least plausible)

1. Major (all stages) — fail-loud `ExtensionsError` is a whole-backend single point of failure on a runtime edit; gate 4 checks only the committed file; Q4 open. Fix: blocking approval before 6.1.1, or commit-time pre-flight validator plus `core.log_failure` fallback.
2. Major (all stages) — stale caches show "not rated" with a denominator until a manual Analyze; no badge or lifetime; Q1 open.
3. Major (Stage 5/7/8/9) — YAGNI front-loading: zero shipped extensions, seven prerequisite steps, three documents, four/five scripts, six gates before feature code; Option E and Q6 permit stopping.
4. Major (design, Stage 8, gate 23) — approval authenticity: gate 23(c) checks a reference exists, not who wrote it; human review is the only safeguard.
5. Major (Stage 6/7/9 style) — E2 reach is API-only (`index.html` hardcodes six options, `cli.py` has no improve path), yet the Goal headline still reads as user-facing reach; Q3 open.
6. Major (Stage 6/7/9 style) — §17's "Resolved in" column labels deferrals and disclosures as resolutions; six rows point to open questions. Fix: rename to "Disposition" and mark deferred/disclosed/accepted.
7. Major (Stage 7/9 style, design) — 6.1.3 cites a *requirement* (§1 progress/ETA) as verified existing UI behavior; earlier reviews recorded a synchronous `/api/analyze_scene`. Fix: verify at 6.0.4 or drop the justification.
8. Major (codebase) — gate 25 requires new guarded names in `transition_table.json` "using existing schemas," but that table records patch sites and these names have none at creation.
9. Minor (design, Stage 6) — design field names (`analysis_dimensions`, `prompt_hint`, `default_weight`) vs §4.1 rule 2 (unknown fields are errors) can halt at 6.0.3; pin the names in §4.1.
10. Minor (Stage 7/8) — "dozens of entries" is unmeasured; 50 × 2000-char instructions ≈ 100 KB exceeds the 65536-byte cap, so the byte cap binds.
11. Minor (readiness) — 6.0.6 leaves the AST predicate "loaded bare names that are never bound" undefined; false positives go to an untested allowlist.
12. Nit (all stages) — exact constants in contract sections; Rule E pure-function unit tests have no implementing step; 6.2.2 omits the baseline-table clause; stale `[VERIFY]` reference in §0; Q7 self-answering; Risks in §12 rather than the spec half; two H3 conventions; Rule G gap; "cheap to add"; "Reach, stated honestly"; bold lead-ins in §2; "absent-or-default" proven by example not explained.

### Unassessed

1. Runtime accuracy of `[VERIFY]` citations not re-read (`index.html` lines, `web_ui.py`, `cli.py`); confirmed at 6.0.4, a rejection changes §1 reach.
2. Whether `core` stays stdlib-only while adding loader, validation and byte-identical schema (gates 14, 6.1.2).
3. Whether the two-commit baseline protocol works end to end, including gate 23(a) selection and the sentinel case.
4. Whether gate 26's heuristic false-positives on real modules; allowlist untested.
5. Whether the four stale fields reach consumers beyond `load_analysis` and break shape-sensitive callers.
6. Whether 6.0.4 finds every writer of `meta["analysis"]` — a missed writer produces signature-less caches falsely marked stale.
7. Whether the existing Analyze action actually shows progress/ETA; this decides whether Note 7 is a wording flaw or an omitted step.
8. Whether plan v5 §7.1 has the gate-matrix structure assumed by the 6.0.2 amendment; v5 was not read.
9. Whether "cheap"/"dozens" can be measured — no metric is defined.

Skipped by reviewers: no gates, tests, scratch proofs or runtime UI execution. Risk: the verdicts rest on source reads and the 6.0 checkpoint, not on green gates.

---

## Consolidated Review

Mode: consolidated all five EGM rubrics (Stages 5–9) on the current 412-line v4. All findings for this version are in this one file. Ten reviewer sessions were dispatched; design and style each needed one fresh retry after a usage-limit stop.

Status: **three blockers. The plan is not approvable as written.** No Phase 6 code was written.

### 🔴 Blockers (deduplicated)

| ID | Step and failure path | Gate visibility | Smallest fix |
| --- | --- | --- | --- |
| B1 | 6.0.5 must create `prompt_baselines.json` and rewire `prompt_snapshot.py` in one commit; gate 23(c) permits only baseline artifacts and `REFACTOR_NOTES.md` in such a commit | Gate 23(c) red at the step that creates it; rule 8 reverts forever; 6.0 exit gate unreachable | Exempt the seed commit, split the step, or classify the script as a baseline artifact |
| B2 | 6.1.3 tells every `meta["analysis"]` writer to write a signature; `save_analysis_plan` stamps the current signature on a stale cache after a plan edit, so the dimension is never rated | 6.1.4 tests bypass `save_analysis_plan`; gates 1/21/23/24 green — silent | Preserve the cached signature in non-rating writers; add the plan-edit → re-analyze test |
| B3 | Rule C replaces `extensions.json` wholesale; an improve-options-only file at 6.2.4 drops an E1 dimension shipped at 6.1.6 | Gate 24 accepts the new entry's own hashes; gate 2 matches; gates 1/21 use temp files — all green | Require the proposed file to be shipped-file-plus-new-entries; add a superset check to gate 24 |

### 🟡 Major findings (not blockers under the iron-hand rule)

1. Fail-loud import is a whole-backend single point of failure; Q4 unresolved.
2. Stale caches degrade display indefinitely; Q1 unresolved.
3. YAGNI front-loading of machinery before any extension; Q6 decides scope.
4. Gate 23 cannot verify approval authenticity; human review only.
5. E2 reach is API-only but the Goal headline overstates it; Q3 decides UI.
6. §17 "Resolved in" labels deferrals as resolutions.
7. 6.1.3 treats a progress/ETA requirement as verified behavior.
8. Gate 25's schema fit for patch-site-less guarded names is undefined.
9. Design field names vs unknown-field validation can halt at 6.0.3.
10. "Dozens of entries" is unmeasured; byte cap binds.
11. Gate 26's AST predicate is undefined and its allowlist untested.

### Traceability matrix

| Raw finding | Consolidated item |
| --- | --- |
| Stage 7 design B1; Stage 9 readiness N1; Stage 9 codebase N1 | B3 |
| Stage 7 design N1; Stage 8 N1; Stage 9 codebase B1; Stage 9 readiness B2 | B1 |
| Stage 9 codebase B2; Stage 9 readiness B1 | B2 |
| Stage 5 N2/N3; Stage 7 design N1/N4; Stage 8 N2/N3; Stage 9 N1/N2 | Major 1–3 |
| Stage 5 N5; Stage 7 design N6; Stage 9 N4 | Major 4 |
| Stage 5 N6; Stage 7 design N3; Stage 8 N5; Stage 9 N5 | Major 5 |
| Stage 9 style N1 | Major 6 |
| Stage 7 design N3; Stage 9 style N2 | Major 7 |
| Stage 9 codebase N8 | Major 8 |
| Stage 6 U3; Stage 7 design N8; Stage 8 N9 | Major 9 |
| Stage 7 design N7; Stage 8 N11 | Major 10 |
| Stage 9 readiness N5; Stage 8 U5 | Major 11 |

### Disposition

Three blockers, two of them code- or gate-verified by source reads. Each has a small, named fix, but none was applied during this review: you asked for a review, not a revision. The plan cannot pass its own 6.0 exit gate as written (B1), and even with that fixed, a plan edit can defeat the re-analysis fix (B2) and a second feature commit can delete an approved feature (B3). The eleven major notes are disclosures or open human decisions, not blockers. Next step is your call: have me apply the three fixes and re-review the delta, or keep v4 as a review record and scope a different plan. No Phase 6 code is permitted until a plan is approved.
