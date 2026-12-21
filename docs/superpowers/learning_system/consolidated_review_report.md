# Consolidated Review Report — Round 2

**Target:** `C:\Users\QQQ\Desktop\novel_master\docs\superpowers\learning_system\design_draft.md` (revision 2, lines 1–262)
**Mode:** Consolidated (Stages 5–8; no Detailed Implementation Plan, so Stage 9 is deferred)
**Date:** 2026-12-13
**Stages:** 5 (`zoom_out_report.md`), 6 (`comprehension_report.md`), 7 (`critic_report.md`), 8 (`intermediate_zoom_out_report.md`)

**Delivery caveats:** Stage 5's `egm-zoom-out` result begins at B3; B1–B2 were not delivered. Stage 8's first attempt ended in a provider error and was re-run in a fresh session. Round 1 findings were resolved into revision 2 and are not repeated here except where revision 2 left them in place.

**Verdict:** 18 blockers, 30 notes. Round 2 is not clean. Revision 2 is not ready for a Technical Plan or a Detailed Implementation Plan until the blockers are resolved; Stage 9 remains unavailable.

A finding is a blocker only when the missing step, the concrete failure path, and the gate behavior are all present. The traceability matrix at the end maps every source finding.

## Blockers

### C1. Gate 3 cannot place `learning.py`; the harness import worsens it

- **Sources:** S5-B3, S5 note 2; S6-1 (partly); S7-B1; S8-B1
- **Affected:** lines 77–81, 168; `REFACTOR_MAP.md`; `gates_phase2.py:62`
- **Missing step:** Assign `learning.py` a layer and state the gate-read table edit, or declare it exempt and drop the coverage claim. Line 78 also puts the harness in `learning.py`, which needs `generation`/`analysis`.
- **Failure path:** Gate 3 rejects any import whose target is not strictly lower. `learning` imports `core` (0), so it must be ≥1; `skills` and `scenes` (1) import it, so it must be ≤0. No integer works. Nested harness imports fail even after renumbering. If the module is omitted from the table, gate 3 skips it (`if t not in layers: continue`).
- **Gate behavior:** Gate 3 fails, or silently skips the subsystem; gates 5/13/16/17 glob top-level `*.py` and do not inspect it.
- **Recommendation:** Split the store from a standalone `refactor_snapshots/learning_eval.py`, or declare the layer and re-baseline gate 3. Make the old selector delegate. State which.

### C2. Gate 17 fails when the lock lives in `core.py`

- **Sources:** S5-B4; S7-B5; S8-B2
- **Affected:** lines 100, 168, 205; `gates_phase2.py:156–163`
- **Missing step:** State the gate 17 update, or use `LEARNING_LOCK = EVENT_LOG_LOCK`.
- **Failure path:** Gate 17 asserts the sorted lock-site names equal `["core.py", "web_ui.py"]`. A second `threading.Lock()` in `core.py` yields `["core.py", "core.py", "web_ui.py"]`. Line 168 now asserts the passing result.
- **Gate behavior:** Gate 17 fails. Adding `learning.py` to `REFACTOR_MAP.md` does not address the lock.
- **Recommendation:** Alias the existing lock or record a gate 17 baseline change.

### C3. The fixed set stores no generation input

- **Sources:** S5-B9; S7-B2; S8-B8
- **Affected:** lines 47, 159–161
- **Missing step:** Store the direction or brief, canon snapshot hashes, model slug, and call per pair, or define an explicit `improve(pre_text)` arm.
- **Failure path:** Pairs hold only pre/post text and hashes. The harness cannot construct either arm's prompt, so 8/10 and G12's kill criterion are not executable and `output_sha256` cannot tie to an input. Building pairs from live scenes needs an unlisted gate 12 re-baseline.
- **Gate behavior:** None; the harness step fails at execution.
- **Recommendation:** Add the input record to the fixed-set schema and build pairs in the sandbox.

### C4. The harness import recipe cannot start

- **Sources:** S7-B6
- **Affected:** lines 49, 159; `core.py:106`; `llm.py:19–25`; `prompt_snapshot.py:47–49`
- **Missing step:** Specify the copied `config.json` and `extensions.json`, the API-key source, and the import order.
- **Failure path:** `core.py` reads `BASE/config.json` at import; `llm.py` loads `.env` and freezes `BASE_URL` at import. Setting `core.BASE` before import raises `FileNotFoundError` unless the fixture has `config.json`, and leaves no key unless one is in the environment. The design lists only `genres.json`.
- **Gate behavior:** The harness errors before the first call.
- **Recommendation:** Import first, then replace `BASE`, as `prompt_snapshot.py` does; list the fixture and key source.

### C5. The sandbox fixture changes the context both arms measure

- **Sources:** S8-B3
- **Affected:** lines 49, 159, 161; `skills.py:12–13`; `scenes.py:77–124`
- **Missing step:** Copy the active project's skills, canon, structure, and history into the fixture, or run against a read-only snapshot.
- **Failure path:** The harness rebinds `core.BASE` to a "minimal fixture project"; the selector and `retrieve_relevant_scenes` read through `project_base`/`kb_path`. The control arm is not the prompt that produced the pinned pre texts, so both arms measure a different context. No gate reads eval fixtures.
- **Gate behavior:** None. The experiment can pass or fail for the wrong reason.
- **Recommendation:** Reproduce the pinned context and require the control arm's hash to equal the pair's pre hash, or use a read-only snapshot.

### C6. The candidate cannot enter the treatment arm

- **Sources:** S8-B4; S5 note 1
- **Affected:** lines 141–145, 178, 237
- **Missing step:** Add an explicit candidate/overlay argument and a per-pair guard.
- **Failure path:** `build_context_block(target, text)` reads only active lessons and has no include argument. G8's "active + candidate" and G12's mounted lesson cannot be produced without mutating the live manifest or reimplementing selection. If injected, the 8,000-character cap can drop it, making treatment equal control while 8/10 still passes.
- **Gate behavior:** None. The promotion decision is not validated.
- **Recommendation:** Add the overlay argument; require `applied` to contain the candidate and the fingerprints to differ for every valid pair.

### C7. `LEARNING_ROOT` conflicts with the sandboxed `core.BASE`

- **Sources:** S5-B11; S7-B3; S8-B10
- **Affected:** lines 49, 88–100, 159
- **Missing step:** Declare `LEARNING_ROOT` and the path rule for each store path.
- **Failure path:** If paths follow `core.BASE`, the harness writes runs into the temp fixture and cannot find `learning/eval/fixed/`. If they use `Path(__file__)`, the map's single-BASE convention is broken and nothing is redirected. Tests that patch `core.BASE` write into the live ledger.
- **Gate behavior:** Gate 12 does not cover `learning/`. Isolation fails silently.
- **Recommendation:** Add the constant and the precedence rule; state what the harness copies.

### C8. The promotion predicate is contradictory and not computable

- **Sources:** S5-B12, S5 note 10; S6-3, S6-11; S7-B4; S8-B11
- **Affected:** lines 45–47, 51, 161, 209, 237
- **Missing step:** One predicate covering eligibility after exclusion, minimum eligible pairs, tie treatment, and what `unverified: true` permits.
- **Failure path:** G8 requires ≥8/10. G6/CUJ 3 allow an unverified promotion. G7 says a contaminated lesson cannot be promoted. Precedence is undefined. With one exclusion the denominator is 9, so 8/10 is unreachable; 7 wins plus 3 ties is neither pass nor fail; a tie's arithmetic effect is unstated.
- **Gate behavior:** None. The human decision is the only control, and the rule cannot be applied.
- **Recommendation:** Define 8 of `n_disjoint` with a declared minimum, otherwise `contaminated`; count ties as non-treatment or state otherwise; reserve `unverified` for a non-active candidate.

### C9. The rating record has no rating fields

- **Sources:** S5-B5; S5 note 18; S6-2; S7-B9 (part); S8-B5
- **Affected:** lines 42, 107, 134, 153; `scenes.py:45–47`
- **Missing step:** Define the rating record: value, feedback text, `post_sha256`, scene, timestamp, join key; make `recent_feedback` read it.
- **Failure path:** `save_feedback` stores `rating` and `feedback`, and `recent_feedback` renders both. The signal schema has neither field, so ratings cannot be reconstructed or joined. `/api/feedback` passes `0` when no rating is supplied, so a missing rating would render `0/10`.
- **Gate behavior:** None. G3 and CUJ 2 are unfulfilled.
- **Recommendation:** One rating line schema and a ledger-reading `recent_feedback`; record "no rating" distinctly from zero.

### C10. A rejection with no text change writes no signal

- **Sources:** S5-B6; S7-B11; S8-B6
- **Affected:** lines 42, 153; `generation.py:223–243`
- **Missing step:** Record the decision before the diff check, or scope the claim to edited outcomes.
- **Failure path:** The hook writes only when the snapshot differs from the new text. `apply_reconciliation` always calls `save_snapshot`; a reject-all with no edit leaves them equal, so nothing is recorded despite "including an empty accepted list." The cleanest negative signal is lost.
- **Gate behavior:** None. Capture coverage is not validated.
- **Recommendation:** Capture the full decision set on every apply call, including reject-all.

### C11. Curation precedes the fixed set it must be measured against

- **Sources:** S5-B7; S6-4; S7 note 12; S8-B7 (part)
- **Affected:** lines 24, 44, 161, 176, 253–255
- **Missing step:** Pin the fixed set before curating, or preserve a pre-curation prompt for the "before" drafts. Name the measurement owner, timing, and artifact.
- **Failure path:** Delivery step 1 curates and re-baselines gate 12; step 2 builds the fixed set from "the current prompt," already curated. R14 and CUJ 6 lose the before arm; the revert criterion cannot be evaluated. "The curation commit" is load-bearing but undefined.
- **Gate behavior:** None. The comparison is not auditable.
- **Recommendation:** Reorder: build and pin the pairs first, then curate; define the measurement and its owner.

### C12. The gate 12 re-baseline sequence cannot pass

- **Sources:** S5-B8; S8-B7 (part)
- **Affected:** line 255; `gates_phase2.py:76–85, 102–103`
- **Missing step:** Compute the new checksum outside the gate, update the literal, commit both, then run the gates on a clean tree.
- **Failure path:** CUJ 6 says copy → run gates → update the literal → commit. Before the commit, gates 9/11 see dirty `skills/*.md` and gate 12 still compares the old hardcoded `(hash, 125)`, so the confirmation run fails. The likely workaround — allowlisting the skill files — weakens the gate.
- **Gate behavior:** Gates 9/11 and 12 fail before the commit; the workaround blinds them.
- **Recommendation:** State the two-phase procedure and keep the allowlist unchanged.

### C13. G9 has no scoring step, provenance, matcher, or deletion rule

- **Sources:** S5-B10, S5 note 11; S6-7, S6-10; S7-B8; S8-B9
- **Affected:** lines 14, 48, 159–161; `analysis.py:358–366`
- **Missing step:** Add the chapter-analysis harness step; define changed-span extraction and quote matching; add a `plan_origin` flag; define multi-passage and full-rewrite handling; enforce the five-weakness cap; decide how patterns and new directions are measured.
- **Failure path:** The harness runs writing arms only. `normalize_analysis` always synthesizes a plan, so a missing model plan passes. "Quote the passage the author changed in 7 of 10" assumes one passage per pair and cannot hold for deletions; a deletion-only pair can never pass. `normalize_analysis` does not cap weaknesses. The Overview promises patterns that no criterion measures.
- **Gate behavior:** None. G9 appears in no Evaluation row, Delivery step, or CUJ.
- **Recommendation:** Name the algorithm, add the origin flag and the analysis step, and give G9 an owner.

### C14. The evidence taxonomy and record schemas are inconsistent

- **Sources:** S6-2, S6-10; S7-B9; S8 notes? (schema gaps)
- **Affected:** lines 46–47, 104–128, 161; manifest sample at 121
- **Missing step:** One name and schema for the fixed set; definitions and assignment rules for `anchor` and `holdout`; a record type for hypotheses.
- **Failure path:** G7 promises sources "by signal id and content hash"; the manifest stores ids only, line 134 says "ids and hashes," and the contamination test needs hashes. The same artifact is called "fixed set," "pinned set," and "holdout." Model findings become "hypotheses with a provenance tag," but no store or field exists. `holdout:["eval-03"]` appears with no assignment rule.
- **Gate behavior:** None. The contamination rule cannot run against the stated schema.
- **Recommendation:** Give each artifact one name, one schema, and one owner; define rating and hypothesis records with join keys.

### C15. G1 and G2 have no owned, gate-backed acceptance; G2's rename is cosmetic

- **Sources:** S5 note 12; S7-B7; S8 note 9 (major)
- **Affected:** lines 40–41, 167, 172, 257–262
- **Missing step:** A long-text fixture and test for G1; the exact route, UI strings, callers, and test for G2, or keep the function name and relabel the UI.
- **Failure path:** Gate 2's analysis fixture is about 120 characters, so its hash is identical with or without `scene_text[:12000]`. A partial G2 rename (function renamed, `/api/analyze_novel` or a label left) passes every gate because gate 2 hashes prompts, not routes or strings. The Technical Plan is not in the document set. The root problem is the slice; the rename does not address it.
- **Gate behavior:** Gate 2 is blind to both changes; gates 9/11/12 see no data change.
- **Recommendation:** Add the long fixture and test; inline the rename list or drop it.

### C16. The 17.3 KB baseline is unmeasured provenance

- **Sources:** S6-4; S7-B10
- **Affected:** lines 24, 44, 176; `skills_curation.md` lines 5, 9, 85
- **Missing step:** Label both figures as estimates with their derivation, or cite the measurement.
- **Failure path:** The draft says the figure "is 17.3 KB" and "the curation commit records the measured value," but `skills_curation.md` calls its classification a judgment and its measurement step is unexecuted. G5's cap and counts rest on a number nobody took; "about 3.4 KB" is presented as an outcome.
- **Gate behavior:** Gate 2 builds prompts with `skills=""`; the block is unobserved.
- **Recommendation:** Mark both figures as estimates and run the pre-curation measurement as delivery step 1.

### C17. The duplicate selector bypasses the cap

- **Sources:** S8-B12
- **Affected:** lines 136–145; `skills.py:55`; `generation.py:326`; `analysis.py:375`; `import_pipeline.py:94, 158`; `web_ui.py:49`
- **Missing step:** Make `skills_prompt_block` delegate to `build_context_block`, or migrate all six call sites.
- **Failure path:** `build_context_block` is added beside the old function, which still serves six call sites. G5's "one selector" and the 8,000-character cap are bypassed on every unmigrated path.
- **Gate behavior:** None. The cap is not enforced.
- **Recommendation:** One implementation; delete or delegate the old function.

### C18. The backup target can break gate 12

- **Sources:** S8-B13
- **Affected:** line 204; `gates_phase2.py:19–21, 100–103`
- **Missing step:** Put the learning backup outside the gate-12 root or extend the gate deliberately.
- **Failure path:** R2 copies `learning/` into the external backup, whose root is the gate-12 `projects` checksum (125 files). If it lands under that root, the backup count and hash change and gate 12 fails.
- **Gate behavior:** Gate 12 fails.
- **Recommendation:** Use a sibling `pre-refactor/learning` target; state the path in R2.

## Notes

Ranked most to least plausible.

1. **The gate numbering is undefined in the document (Major; S6-1, S7-N1).** Gates 2, 3, 5, 9, 11, 12, 13, 16, 17, and 26 carry the safety argument; `AGENTS.md` lists commands, not per-gate checks. Add a gate table with the check and the file each gate reads.
2. **Selector inputs and manifest fields are undefined (Major; S6-5; S5-N6, N7; S8-M4, M5).** `target` is either `write`/`analyze`/`both` or `scene`/`analysis`/`chat`; skill `scope`/`priority` have no home; the fingerprint's hash inputs are unstated. Name the enum and the manifest.
3. **The analysis cache location is undefined (Major; S6-6, S7-N8).** `load_analysis` "marks a mismatch `stale`; no write to `projects/`," but the cache's location is never stated. `analyze_scene` returns cached data when `not skills_block`, even if the lesson set changed (S5-N16). Define the store and lazy invalidation.
4. **The capture routing is inferred (Major; S6-8, S7-N23).** The problem names `apply_reconciliation`; the fix names `scenes.save_snapshot`. State that both `apply_reconciliation` and `/api/save_scene` pass through the hook, and include `/api/save_scene` with `audit`.
5. **Activation has no load-time enforcement (Major; S5-N14; S8-M11).** "Requires an approval" is a file convention; a hand edit activates a lesson. Reject active lessons without an approval id.
6. **The prompt-freeze closure is self-approved (Major; S6-9; S7-N18).** "The reading is approved at this gate" has no antecedent. Say "requires approval at this gate" and name the gate and approver.
7. **`prompt_snapshot`'s lesson fixture has no stable root (Major; S5-N3; S8-M1).** A lesson in git-ignored `learning/` is absent on a clean checkout; the temp lesson is not created. Embed the fixture or write it into the temp root.
8. **The run-to-capture join is undefined (Major; S5-N4; S8-M2).** `output_sha256 == pre_sha256` cannot hold because `split_scene_and_choices` strips markers. Hash the saved scene text.
9. **The run record is narrower than the claim (Major; S5-N5, N15; S7-N11; S8-M3).** It lacks `temperature`, `arm`, and `unverified`; records are written only at the three selector call sites, not the auditor or reconciler. Name the covered calls and add the fields.
10. **`save_snapshot` cannot receive the capture metadata (Major; S5-N8, N9; S8-M6).** Its signature has no metadata parameters, and the `(pre,post)` dedupe drops a second save with a different decision. Use an explicit `record_edit` at the accept seams and key on decision/run.
11. **The fixed-set exclusion rule is duplicated (Major; S6-3; S7-N12).** Lines 46 and 161 repeat it near-verbatim. Keep one normative copy.
12. **The "one record per model call" and "one selector" claims are not met (Major; S5-N5; S7-N11; S8-B12).** Covered by C17 for the selector; the record claim needs the call-site list.
13. **The G5 measurement has no owner or artifact (Major; S6-4; S7-N13).** Name the output and the person who accepts it, or fold into delivery step 1.
14. **"Run" names two artifacts (Major; S7-N2).** `runs.jsonl` has a schema; `eval/runs/<run_id>.json` exists only in prose. R11 and CUJ 3 cannot tell which they read.
15. **R13 and R15 contradict each other (Major; S7-N3).** "Re-run G12 twice" vs "G12 runs once." Reconcile the verification and the budget.
16. **Gates 9/11 coverage is overstated (Major; S7-N4).** `state.json`, `scene_28_meta.json`, and `usage_log.jsonl` are allowlisted; only gate 12 catches writes to them. Say so.
17. **"The author's paired preference is the only accepted signal" contradicts G6/G7 (Major; S7-N5).** Calibrate to "the only promotion evidence."
18. **The 100,000-character guard is presented as covering real chapters (Major; S7-N6).** No observed chapter length is cited. Label it an assumption or cite the largest observed chapter.
19. **Superlatives stand in for mechanism (Major; S7-N7).** Replace "the best learning signal" and "the clearest evidence of taste" with the overwrite at `generation.py:243`.
20. **A 20-call session has no failure handling (Major; S7-N9).** `llm_call` stops after three attempts across keys. Define resumability and the minimum completed pairs.
21. **The concept anchor's blind set is deliberately violated without a record (Major; S5-N13, N19; S7-N17; S8-M10).** G8 is visible. Record the deviation, or hide arm labels until the preference is recorded.
22. **Goals and CUJs carry no cross-ids (Nit; S7-N14).** G9 escaped this way. Add ids or a matrix.
23. **The Verification column carries residuals (Nit; S7-N15).** "Residual:" has no column or owner. Split it.
24. **G11 has no verification row (Nit; S7-N16).** State that gates 9/11 block `requirements.txt`.
25. **The loader path is correct; the reviewer's nit is not carried (CONTEST; S7-N19).** `kb_path("skills")` falls back to `projects/default/skills`, where the 30 files live; no `kb/styles` exists. Line 24 is accurate. State the fallback.
26. **The two-attempt loop is described imprecisely (Nit; S7-N20).** `llm.py:49–53` allows two attempts per key and three total.
27. **Line 69 restates G1–G12 (Nit; S7-N21).** Drop it or link the goals.
28. **"The protocol is tiered" is undefined (Nit; S7-N22).** R15 cites N11, which adds nothing. Define the tiers.
29. **`## The Problem` deviates from the standard (Nit; S7-N24).** Rename to "Problem Statement."
30. **Line 100 gives a redundant reason (Nit; S7-N25).** `learning/` is git-ignored, so its paths never reach `git status`. Drop it.

## Unassessed

- Stage 5 B1–B2 were not delivered.
- Live provider context limits and cost for a 100,000-character chapter.
- Frontend labels and callers beyond `web_ui.py`.
- All 30 skill frontmatters.
- The actual external backup contents and gate-12 count.
- Whether gate renumbering is intended (C1's remedy).
- Whether a Technical Plan exists outside the supplied scope.
- Content correctness of line numbers in modules the reviewers sampled.

## Traceability Matrix

| Consolidated | Stage 5 | Stage 6 | Stage 7 | Stage 8 |
|---|---|---|---|---|
| C1 | B3, note 2 | 1 (part) | B1 | B1 |
| C2 | B4 | — | B5 | B2 |
| C3 | B9 | — | B2 | B8 |
| C4 | — | — | B6 | — |
| C5 | — | — | — | B3 |
| C6 | note 1 | — | — | B4 |
| C7 | B11 | — | B3 | B10 |
| C8 | B12, note 10 | 3, 11 | B4 | B11 |
| C9 | B5, note 18 | 2 | B9 (part) | B5 |
| C10 | B6 | — | B11 | B6 |
| C11 | B7 | 4 | note 12 | B7 (part) |
| C12 | B8 | — | — | B7 (part) |
| C13 | B10, note 11 | 7, 10 | B8 | B9 |
| C14 | — | 2, 10 | B9 (part) | — |
| C15 | note 12 | — | B7 | note 9 |
| C16 | — | 4 | B10 | — |
| C17 | — | — | — | B12 |
| C18 | — | — | — | B13 |
| N1 | — | 1 | N1 | — |
| N2 | notes 6, 7 | 5 | — | M4, M5 |
| N3 | note 16 | 6 | N8 | — |
| N4 | — | 8 | N23 | — |
| N5 | note 14 | 9 | N18 | M11 (part) |
| N6 | — | 12 | — | — |
| N7 | — | — | N2 | — |
| N8 | — | — | N3 | — |
| N9 | — | — | N4 | — |
| N10 | — | — | N5 | — |
| N11 | — | — | N6 | — |
| N12 | — | — | N7 | — |
| N13 | — | — | N9 | — |
| N14 | — | — | N10 | — |
| N15 | notes 5, 15 | — | N11 | M3 |
| N16 | — | 3 | N12 | — |
| N17 | — | — | N14 | — |
| N18 | — | — | N15 | — |
| N19 | — | — | N16 | — |
| N20 | notes 13, 19 | — | N17 | M10 |
| N21 | — | — | N19 | — |
| N22 | — | — | N20 | — |
| N23 | — | — | N21 | — |
| N24 | — | — | N22 | — |
| N25 | — | — | N24 | — |
| N26 | — | — | N25 | — |
| N27 | note 3 | — | — | M1 |
| N28 | note 4 | — | — | M2 |
| N29 | notes 8, 9 | — | — | M6 |
| N30 | note 11 | — | — | M8 |

## Round-2 Verdict

The review does not converge. Revision 2 added the architecture, alternatives, risks, and schemas that round 1 asked for, but it did not resolve the gate-layer contradiction, the lock, the missing generation inputs, the sandbox root, the rating record, reject-all capture, the curation order, the gate 12 sequence, the promotion predicate, or G9. Stage 8 adds four new blockers: the fixture context, the candidate arm, the duplicate selector, and the backup root. Stage 8 also confirms that the G2 rename is cosmetic relative to the 12,000-character slice.

Resolution must address C1–C18 before a Technical Plan is drafted. Round 3 is required after resolution; two clean rounds have not been achieved.
