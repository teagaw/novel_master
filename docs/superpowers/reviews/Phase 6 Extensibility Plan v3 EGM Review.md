# EGM Review — Phase 6 Extensibility Plan v3 (completed export)

Review mode: Consolidated all rubrics (Stages 5–9, uninterrupted).
Target: `docs/superpowers/plans/Phase 6 Extensibility Plan v3.md` (387 lines, §§0–17).
This replaces the earlier review of the truncated 218-line export. All stages are written to this single file.

## Stage 5 — Initial Zoom Out

Reviewers: `egm-zoom-out`, `egm-inventive-catalyst`, Mode: REVIEW, fresh sessions, with the prior truncated-plan review, the v2 review, the v1 consolidated review, the design review, the handoff, and authoritative project docs in context.

### Blockers

None. Both reviewers independently verified that the three prior blockers are resolved:
- **Prior B1 (missing execution half) — RESOLVED.** §7 contains numbered steps 6.0.1–6.0.7, 6.1.1–6.1.6, 6.2.1–6.2.2; §8 has carried-gate definitions, new gates 21/23/24/25/26, and a "Created by" phase matrix; §9 file boundaries, §11 tests/break-the-mock, §13 rollback, §14 success criteria, §15 decisions, §16 execution order all exist. The "one step per commit / run active gates / revert per §13" rules now have real referents.
- **Prior B2 (false §17 disposition claim) — RESOLVED.** §17 (lines 370–387) has one row per v2 finding, each tied to an implementing section or step: E3 scope removal (§3.2), §4.2 source-object/chat-dispatch/field-name rows (v2 B2), Rule C + 6.1.5/6.1.6 split + gate 23(c) file-list check (v2 B3).
- **Prior B3 (nonexistent gate-26 checker) — RESOLVED.** Step 6.0.6 creates `refactor_snapshots/check_headers.py`, names the exact command, requires a scratch-module fail-proof, and is matrix-bound "26 | 6.0.6 | 6.0.6" before the first body change (6.1.1).

### Notes

1. YAGNI / simplicity (highest remaining risk): shipped `extensions.json` is exactly `{"version": 1}` — zero extensions — yet the plan front-loads a loader, validation, three guarded values, a cache signature, a two-commit baseline protocol, eight rules, six new gates, seven prerequisite steps and several scripts before any feature. Mitigations (E3/E4/E5 deferred, stop-after-6.1 Option E, optional 6.1.5/6.1.6) keep it a simplicity risk, not a broken-project path; gates 21/23/24/26 and 6.1.4 synthetic tests exercise the machinery.
2. Altitude drops: §4.1 pins the exact regex `^[a-z][a-z0-9_]{1,31}$`, 65536-byte cap and 50/60/400/2000 limits; §4.6 pins SHA-256-of-keys-joined-with-LF. Implementer detail for `PHASE6_MAP.md`, not the contract section.
3. E2 reach partial but honestly disclosed: `index.html:652-657` hardcodes six options (`add_characters` absent), so additions are API/CLI-only until a separately approved UI step (§1 line 42, §14 criterion 3).
4. Fail-loud deviation: `ExtensionsError` at import makes one typo an import-time outage of all 18 modules; rationale recorded, gate 4 catches at commit, human acceptance pending in §15 Q4. Inventive-catalyst recommends a commit-time pre-flight validator plus guarded fallback via `core.log_failure`; secondary liabilities: silent-degradation path and two validation sites.
5. Stale caches marked, never re-analyzed: degraded "not rated" display persists until manual re-run; surfaced in §15 Q1; inventive-catalyst suggests a non-long-running stale badge plus one-click re-analysis; secondary liabilities: extra state, alert fatigue.
6. "No code edit, one data entry" is conditional for a real E1 dimension: shipped dimension needs the 6.1.5 baseline commit before 6.1.6; §14 is honest, §1 line 38 is absolute.
7. Design extra fields deferred to 6.0.3 while validation rejects unknown fields: a design-conformant file can halt at 6.0.3 — visible via stop-and-report.
8. Gate-definition ordering ambiguity: gate 2 is defined against gate 23(a)'s index but 6.0.1 "runs the full gate set" before gate 23 exists at 6.0.5; intent (old hardcoded baseline until rewiring) inferable but not stated.
9. Rule G vanished silently (v2 had it); irrelevant while E3/gate 22 deferred but unrecorded.
10. Handoff brief still has no path in the plan (§15 Q7); actual path is `docs/superpowers/PHASE6_HANDOFF.md`.

### Unassessed

Accuracy of `[VERIFY]` citations beyond `prompt_snapshot.py:16`; whether `core` can stay stdlib-only while validating and generating a byte-identical schema (gates 14 and 6.1.2); whether gate 26's heuristic AST checker produces false positives (6.0.6 allowlist untested); whether the two-commit baseline protocol works end to end for a real dimension (6.1.5/6.1.6 need human approval); whether stale-payload fields break downstream consumers; whether gate 23 can verify approval authenticity (checks that a reference exists, not who wrote it).

Risk: the three prior blockers are closed on paper, but correctness still rests on `[VERIFY]` facts and scratch proofs established at the 6.0 human checkpoint — stop-and-report is the intended guard, not a red gate.

## Stage 6 — Comprehension Test

Reviewer: `egm-comprehension`, Mode: REVIEW, with the prior reviews and authoritative docs in context. No document standard applied.

### What this proposes

This v3 plan is a reduced-scope execution blueprint for Phase 6 of the Novel Studio backend: it adds only two extension points — E1 analysis dimensions and E2 improve options — through a validated `extensions.json` loaded by `core`, with E3/E4/E5 deferred to future plans. It front-loads a Phase 6.0 prerequisite stage that builds maps, reconciles differences against `EXTENSIBILITY_DESIGN.md`, seeds a prompt-baseline index, writes a header checker, and adds characterization tests, then lands E1 (6.1.1–6.1.6) and E2 (6.2.1–6.2.2) as one numbered step per commit. Derived guarded values (`DIMENSION_ORDER`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS`) are computed once at import, and a two-commit baseline protocol plus new gates 21/23/24/25/26 stop prompt hashes and guarded-name records from being edited into false greens. Default behavior, prompts, and the shipped file (`{"version": 1}`) stay byte-identical until a human approves a real feature commit. The plan also amends Modularization Plan v5, sets human checkpoints (notably after 6.0 and for baselines/UI), and logs how each v2 review finding was handled.

### How the existing system works, per this document

The backend is 16 downward-importing layered modules (L0 `core` through L6 `web_ui`/`cli`) plus two exempt files, sitting behind a 103-line `studio.py` compatibility facade that re-exports an 82-name surface. Guarded names — test patch targets and module-level non-callables — must always be read as `module.name` so patching the owner reaches every consumer, and `core` stays standard-library-only. Prompts are pinned by gate 2 against an immutable baseline, tests by a per-file table in `REFACTOR_NOTES.md` §0.9 (76 passed, 1 deselected); `projects/` is frozen and checksum-verified. Two extension axes already work by data alone (skills markdown and `genres.json`), while analysis dimensions live in `core.DIMENSION_KEYS` and improve options in `core.IMPROVE_OPTIONS`, with cached analyses holding dimension ratings. The client renders the analysis panel generically but hardcodes six improve options in `index.html`, which is frozen — so E1 can work end to end, but E2 additions are API/CLI-only until a separately approved UI step.

Both ranges were fully paraphrasable. No finding meets all three iron-hand blocker elements.

### Findings

1. **Major** — §1 Goal line 38, §4.5 line 172, Rule C line 195, steps 6.1.5–6.1.6 lines 240–241, §14 criterion 2 line 346. The Goal states E1/E2 is "a data entry in one file, with default behavior and prompts unchanged" as an absolute. A real dimension deliberately changes `analysis_prompt` hashes via an approved baseline commit plus a feature commit, contradicting the unqualified headline. §1 Reach and §14 are honest. Not a Blocker: gates 2/23/24 prevent hidden changes and stop-and-report covers unapproved ones. Fix: qualify the Goal ("...in the default configuration; a real dimension adds a deliberately approved prompt-baseline commit").
2. **Nit** — §0 lines 13/28, §15 Q7 line 361. `PHASE6_HANDOFF.md` named without a path; actual path is `docs/superpowers/PHASE6_HANDOFF.md`. Not a Blocker: 6.0.4 confirms citations and the human checkpoint surfaces unresolved references.
3. **Nit** — §8.1 gate 17 line 273, §1 line 42, §2 lines 92–95, §3.2 line 115. `GEN_LOCK`, `analysisHtml`, `add_characters`, `rewrite_plan`, `CHAT_ACTIONS` unglossed. Not a Blocker: outside changed scope and no gate outcome depends on them.
4. **Nit** — §6 rule 1 line 205 "Rules A to F and H" skips G without explanation. No Rule G exists in v3, so no execution impact.
5. **Nit** — §0 Terms line 19, §17 line 387. "EGM review" functionally defined but acronym unexpanded; §17 claims that nit resolved by the Terms definition. Fix: expand once in Terms or soften the §17 claim.

Skipped: no runtime code or gate scripts executed; all `[VERIFY]` citations remain unverified (deferred to 6.0.4 and the post-6.0 checkpoint). Risk: any rejected citation changes the §1 reach statement — the intended stop-and-report guard.

## Stage 7 — Critic Review

Reviewers: `egm-design` (feature-spec-standard), `egm-structural` (feature-spec-standard), `egm-style` (no standard). Mode: REVIEW, FeatureRange lines 1–219, with lines 220–387 read for gate visibility and cross-reference validity.

### Blockers

None from any reviewer. No finding in the audited range satisfies all three iron-hand elements. The prior v2 blockers are closed on paper (E3 dispatch removed via §3.2 deferral; §4.2 records design divergences; Rule C + 6.1.5/6.1.6 split baseline and feature commits), and no false-green execution path was found among steps 6.0.1–6.2.2 and gates 1–26. Every concrete failure either turns a gate red (safe halt/revert under rule 8) or is explicitly gated behind the 6.0 human checkpoint and stop-and-report.

### Notes

1. Major (design + comprehension + style) — "one data entry in one file" overpromises. A real E1 dimension needs the two-commit baseline protocol (6.1.5/6.1.6), and a real E2 option changes no prompt so no baseline entry is created and no step ships a real E2 entry at all (gate 24 requires the shipped hash to be default or listed in `prompt_baselines.json`). Gates catch it (red, not silent). Fix: qualify the Goal, disclose the E2 gate-24 constraint, and specify a registration step or E2-only exemption in gate 24.
2. Major (design + zoom-out) — fail-loud `ExtensionsError` is a whole-backend single point of failure; one typo in the user-edited file takes down all 18 modules; mitigation is a better message and an import smoke check. Human decision Q4 pending; gate 4 catches at commit. Fix: commit-time pre-flight validator or guarded fallback via `core.log_failure`.
3. Major (design + zoom-out) — stale caches degrade UX indefinitely; "not rated" with a denominator persists until manual re-run; no lightweight badge step; Q1 open.
4. Major (design + zoom-out) — gate 2 is defined against `prompt_baselines.json` created by gate 23 at 6.0.5, but gate 2 activates at 6.0.1; Rule H would hard-stop a literal agent. Intent (legacy baseline until rewiring) inferable but unstated. Fix: state the legacy-handoff rule or activate the new definition from 6.0.5.
5. Major (structural) — Risks & Mitigations sits in §12 (DetailedRange), not in the audited spec half; content exists and cross-references resolve, so a placement note only.
6. Nit — E1 end-to-end reach rests on unverified `[VERIFY]` citations; mark provisional until 6.0.4.
7. Nit — scalability/cost claims ("works for dozens of entries", 50-entry cap) unmeasured; add a max-size characterization test or drop the claim.
8. Nit — two H3 naming conventions; §2 bold lead-ins instead of H3s; Rules A–F and H skip G without record.
9. Nit — "EGM" functionally defined but unexpanded, and §17 overstates that nit as resolved; "export again from the Claude app" names no source, yet §17 claims resolution; handoff path still open in Q7 though known; "Reach, stated honestly" self-attesting; "cheap to add" unmeasurable; "simply" filler.

### Unassessed

Accuracy of `[VERIFY]` code citations; near-max file prompt size and model output quality; gate 26 heuristic false positives on real modules; whether the two-commit baseline protocol works end to end for a real dimension; whether stale-payload fields break downstream consumers; whether E2-only shipped files are meant to be registered in `prompt_baselines.json` or exempted from gate 24. Zero-blocker verdict is conditional on the 6.0 checkpoint.

## Stage 8 — Intermediate Zoom Out

Reviewer: `egm-zoom-out`, Mode: REVIEW, with the single-file Stages 5–7 report and the v2 review supplied. Standard: zoom-out-standard.md. Full file (1–387) re-audited against every mitigation added in Comprehension and Critic stages.

### Blockers

None. No finding satisfies all three iron-hand elements. Each concrete failure either turns a gate red (safe halt/revert under rule 8), is gated behind the 6.0 human checkpoint and stop-and-report, or is a simplicity/documentation tradeoff with no broken-project path. The three v2 blockers remain closed on paper: E3/E4/E5 deferred in §3.2; §4.2 design divergences recorded; 6.1.5/6.1.6 split with gate 23(c) file-list check.

### Notes

1. **Goal/E2 registration gap (most plausible friction).** A human ships a real E2 option as §1 line 38/§14 criterion 3 promise; gate 24 rejects the shipped hash unless default or listed in `prompt_baselines.json`, but E2 changes no prompt hash, so no entry exists and §6.2 has no registration step. The agent reverts under rule 8, or a workaround trips gate 23(c). Not a blocker: gates go red (safe halt), §6.2 ships no real entry, §15 Q6 asks the human to name the next feature. Fix: specify an E2-only registration path or gate-24 exemption and qualify the Goal.
2. **YAGNI front-loading.** Zero extensions shipped yet loader, validation, three guarded values, cache signature, two-commit baseline protocol, eight rules, six gates, seven steps and scripts precede any feature. Gates exercise the machinery; §3.1 Option E / §15 Q6 let the human stop. Fix: build E1 alone first or defer baseline/cache infrastructure.
3. **Fail-loud import single point of failure.** A runtime data edit with one typo takes down all 18 modules; gate 4 catches only at commit. Human accepts in §15 Q4; error names file/section/entry; import smoke documented. Fix: commit-time pre-flight validator plus guarded fallback via `core.log_failure`.
4. **Gate 2 / Rule H ordering at 6.0.1.** Gate 2 defined against `prompt_baselines.json` created by gate 23 at 6.0.5, but active from 6.0.1; Rule H would stop a literal agent. Natural reading (legacy baseline until 6.0.5) inferable via §8.1 title and "Existing" matrix mark. Fix: state the legacy-handoff rule or split the gate-2 matrix rows.
5. **Stale caches degrade UX indefinitely.** After a real dimension ships, pre-existing caches show "not rated" with a denominator until manual re-run; no badge or one-click step. §15 Q1 puts the choice to the human. Fix: non-long-running stale badge plus user-initiated re-analysis with progress/ETA if chosen.
6. **Altitude drops.** Exact regex, 65536/50/60/400/2000 limits and SHA-256 construction in contract sections; move to `PHASE6_MAP.md`.
7. **E1 reach rests on unconfirmed `[VERIFY]` citations.** Mark provisional until 6.0.4.
8. **Disclosure nits.** Handoff path unnamed; EGM unexpanded; Rules A–F/H skip G; §17 claims several nits resolved that are only functionally defined.

Reuse check: `REFACTOR_MAP.md` confirms no existing validator/registry/config-loader utility in `core` beyond `parse_json_robust` (LLM-output parser) and `sha256_file` (file hashing); skills and genres were considered and rejected in §3.1 Option B. No reinvention gap.

### Unassessed

Runtime accuracy of `[VERIFY]` citations; whether `core` can add loader/validation/byte-identical schema while stdlib-only and passing gates 14/6.1.2; gate 26 heuristic false positives; two-commit baseline protocol end to end; stale-payload fields breaking consumers; gate 23 approval authenticity; whether E2 scope is a shipped feature or tested-only mechanism. The zero-blocker verdict rests on the 6.0 checkpoint and stop-and-report.

## Stage 9 — Implementation Readiness Test

Reviewers: `egm-implementation-readiness` and `egm-codebase-details` (implementation-readiness-standard), `egm-style` (no standard). Mode: REVIEW, DetailedRange lines 220–387.

### Blockers

#### B1 — The plan mandates a characterization test for behavior the code does not have
- **Source:** `egm-codebase-details` B1 (code-verified); readiness and style found no blockers.
- **Step:** 6.0.7 line 230, 6.2.2 line 246, §11 E2 row line 322, §17 disposition row line 377. 6.0.7 requires a characterization test stating "an unknown improve-option key passes through `improve_scene` as a literal instruction"; 6.2.2 repeats it; §17 claims the prior "rejected as before" error was resolved by that characterization.
- **Verified code:** `import_pipeline.py:132` (`improve_scene`) and `generation.py:270` (`add_scene`) both compute `[core.IMPROVE_OPTIONS.get(o, o) for o in options if o in core.IMPROVE_OPTIONS]`. The `if o in ...` filter drops unknown keys entirely, so `.get(o, o)` is unreachable and the literal key never reaches the prompt.
- **Failure path:** A test written to the plan's specification fails on first run. Phase 6.0 is "no behavior change," so no step authorizes fixing the code. The only green path is asserting the opposite of the plan, which the zero-decision rule forbids. 6.0.4 first maps both readers (including the filter) into `PHASE6_MAP.md`, then 6.0.7 orders a test contradicting that map. The plan cannot pass its 6.0 exit gate.
- **Gate visibility:** Gate 21 (`test_extensibility.py` passes) and gate 1 turn red; rule 8 reverts. No gate distinguishes "wrong premise in the plan" from "bad test," so every retry repeats the failure.
- **Fix:** Correct the characterization in 6.0.7/6.2.2/§11/§17 to the verified behavior (unknown keys are silently filtered in both `add_scene` and `improve_scene`), or add an explicit behavior-change step removing the filter in both readers and update gate 9's Modified list to include `generation.py`.

### Notes

1. Major (all three reviewers) — E2 registration gap: §14 criterion 3 promises one data entry, but §6.2 uses only temporary files and gate 24 rejects a shipped E2-only hash (no baseline entry, since E2 changes no prompt). Gates go red (safe halt). Fix: E2 registration path or gate-24 exemption; qualify the Goal.
2. Major (all three) — gate 2 defined against `prompt_baselines.json` (created 6.0.5) but active from 6.0.1; Rule H would hard-stop a literal agent. Legacy-baseline intent inferable but unstated. Fix: state the legacy-handoff rule or split the matrix row.
3. Major — YAGNI front-loading: zero extensions shipped yet seven prerequisite steps, three documents, three scripts and four gates precede any feature; mitigated by stop-after-6.1 and §15 Q6.
4. Major — fail-loud import is a whole-backend single point of failure; gate 4 catches at commit, not runtime edits; §15 Q4 open.
5. Major — stale caches degrade UX indefinitely; "not rated" with denominator persists until manual re-run; §15 Q1 open.
6. Major (style/codebase) — §11 break-the-mock mandate has no implementing step naming the new cases; gate 7 active but no named script/target; §14 drops the criterion. Fix: name cases in 6.1.4/6.2.2 and add the success criterion.
7. Major (codebase) — §9 Modified list omits `generation.py`, one of the two `IMPROVE_OPTIONS` readers; material only if B1's behavior-change fix is taken.
8. Nit — 6.2.2 omits the "baseline table updated in the same commit" clause present in 6.0.7/6.1.4; §9 "test files for patch-target moves" is vestigial; "Certain until measured" off-scale; "the commit message list" names no artifact; handoff path unnamed; EGM unexpanded; Rules A–F/H skip G; §17 overstates resolved nits.

### Unassessed

Accuracy of `[VERIFY]` citations beyond those read; gate 26 heuristic false positives; two-commit baseline protocol end to end; stale-payload fields breaking downstream consumers (codebase reviewer notes `load_analysis` at `analysis.py:419-427` has no stale check); gate 23 approval authenticity; whether E2-only files should be registered or exempted; whether field names resolve to the design's via 6.0.3.

---

## Consolidated Review

Review mode: Consolidated all rubrics (Stages 5–9), re-review of the completed 387-line v3 export. All stage reports are in this single file.

Status: **one code-verified blocker.** The three blockers on the truncated export are resolved. No Phase 6 code was changed.

### 🔴 Blockers (deduplicated)

#### B1 — False improve-option characterization blocks the 6.0 exit gate
- Sources: Stage 9 codebase B1 (code-verified); inherited unchallenged by Stages 5–8.
- 6.0.7/6.2.2/§11/§17 assert that an unknown improve-option key passes through as a literal instruction. Both readers actually filter unknown keys via `if o in core.IMPROVE_OPTIONS` (`import_pipeline.py:132`, `generation.py:270`). The mandated characterization test fails on first run; 6.0 is a no-behavior-change stage, so no step can fix the code; asserting the opposite violates the zero-decision rule. Gates 21 and 1 go red and rule 8 reverts forever.
- **Fix:** correct the characterization to silent filtering in both readers, or add an explicit behavior-change step removing the filter and update gate 9's Modified list with `generation.py`.

### 🟡 Major findings (not blockers under the iron-hand rule)

1. Goal/"one data entry" overpromises: real E1 needs the two-commit baseline commit; E2 has no shipped-entry step and gate 24 would reject one.
2. Gate 2 ordering vs gate 23 creation at 6.0.5; legacy-handoff rule unstated.
3. Fail-loud import is a whole-backend single point of failure; Q4 open.
4. Stale caches degrade display indefinitely; Q1 open.
5. §11 break-the-mock cases have no implementing step; §14 drops the criterion.
6. YAGNI front-loading of machinery before any real extension.
7. Exact regex/limits/SHA-256 construction sit in contract sections rather than `PHASE6_MAP.md`.
8. §9 Modified list omits `generation.py`.
9. Documentation nits: handoff path, EGM acronym, Rule G gap, self-attesting "stated honestly", §17 overstated resolutions.

### Traceability matrix

| Raw finding | Consolidated item |
| --- | --- |
| Stage 9 codebase B1 | B1 |
| Stage 5 N1; Stage 6 F1; Stage 7 design/style N1; Stage 8 N1; Stage 9 N1 | Major 1 |
| Stage 5 N8; Stage 7 design N4; Stage 8 N4; Stage 9 N2 | Major 2 |
| Stage 5 N4; Stage 7 design N2; Stage 8 N3; Stage 9 N4 | Major 3 |
| Stage 5 N5; Stage 7 design N3; Stage 8 N5; Stage 9 N5 | Major 4 |
| Stage 9 style N3; Stage 9 N6 | Major 5 |
| Stage 5 N1; Stage 8 N2; Stage 9 N3 | Major 6 |
| Stage 5 N2; Stage 8 N6; Stage 9 N8 | Major 7 |
| Stage 9 codebase N4 | Major 8 |
| Stage 6 F2–F5; Stage 7 N8–N9; Stage 8 N8; Stage 9 N8 | Major 9 |

### Disposition

One blocker, code-verified by direct source reads. The plan cannot pass its own 6.0 exit gate until the improve-option characterization is corrected in 6.0.7, 6.2.2, §11 and §17 (or a deliberate behavior-change step is added). The three blockers from the truncated export are closed: execution spine restored, §17 disposition rows present, gate-26 checker creation step named. No Phase 6 code may be written until this blocker is resolved and re-reviewed.
