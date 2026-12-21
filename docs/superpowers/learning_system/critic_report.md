# Goldfish Review Report — Stage 7 (Critic Review), Round 2

**Target:** `C:\Users\QQQ\Desktop\novel_master\docs\superpowers\learning_system\design_draft.md`
**Scope:** lines 1–262 (feature specification; no Detailed Implementation Plan exists)
**Mode:** REVIEW
**Date:** 2026-12-12

Round 1 findings were resolved into revision 2. This report covers revision 2 only.

## Reviewer Status

| Reviewer | Status |
|---|---|
| `egm-design` | completed |
| `egm-structural` | completed |
| `egm-style` | completed |

## Blockers

A finding is a blocker only when the missing step, the concrete failure path, and the gate behavior are all present.

### B1. Gate 3 has no valid layer for `learning.py`

- **Lens:** `egm-design`, `egm-structural`, `egm-style`
- **Affected scope:** lines 81, 168; `REFACTOR_MAP.md`; `gates_phase2.py:62`
- **Missing step:** Assign `learning.py` a layer and state the edit to the gate-read `layers` table, or declare it exempt and drop the claim that gates 3/5/13/16/17 inspect it.
- **Failure path:** Gate 3 rejects any import whose target is not at a strictly lower layer. `learning` imports `core` (layer 0), so it must be ≥1; `skills.py` and `scenes.py` (both layer 1) import `learning`, so it must be ≤0. No integer exists. If no entry is added, gate 3 silently skips every import of `learning` (`if t not in layers: continue`), so "every edge stays downward" is false and the module is unpoliced.
- **Gate behavior:** Gate 3 fails on one branch and silently skips on the other. Renumbering layer 1 is a gate-baseline change that no section records.
- **Recommendation:** Declare the layer and re-layer the dependent chain with an approved gate-3 baseline change, or state that `learning` is exempt and remove the false coverage claim.

### B2. The fixed set defines no input for either arm

- **Lens:** `egm-design`
- **Affected scope:** lines 47, 159–161, 237
- **Missing step:** A per-entry input record — direction, brief, history, genre, and canon that produced the draft — or an explicit `improve(pre_text)` path shared by both arms.
- **Failure path:** Pairs are stored as (model draft, author-kept text) plus hashes. Generating an arm requires the inputs that produced the draft; they are not in the record. The harness cannot construct a prompt, so G8's 8/10 and G12's kill criterion cannot run.
- **Gate behavior:** No gate covers the harness. The delivery step fails at execution, not at review.
- **Recommendation:** Add the input record and the arm definition to the fixed-set schema. Use the same record for both arms.

### B3. `LEARNING_ROOT` conflicts with the sandboxed `core.BASE`

- **Lens:** `egm-design`; corroborated by Stage 5
- **Affected scope:** lines 83–100, 159
- **Missing step:** Define how `learning.py` resolves its root and state what the harness copies into the sandbox.
- **Failure path:** Every path helper roots at `core.BASE`; the harness sets `core.BASE` to a temp fixture. If the store follows `core.BASE`, the harness reads an empty manifest and fixed set (only `genres.json` and a fixture project are copied). If it is hardcoded to the live root, tests that patch `core.BASE` write into the real ledger.
- **Gate behavior:** Gate 12 does not cover `learning/`. Test isolation fails silently; the live ledger is polluted.
- **Recommendation:** Define `LEARNING_ROOT` explicitly, state its precedence against `core.BASE`, and list the fixture files the harness copies.

### B4. The promotion predicate is contradictory and not computable

- **Lens:** `egm-design`, `egm-style`; corroborated by Stage 6
- **Affected scope:** lines 45–47, 51, 209, 237
- **Missing step:** One predicate covering eligibility after exclusions, minimum eligible pairs, tie treatment, and what `unverified: true` bypasses.
- **Failure path:** G8 requires ≥8/10 treatment preference. G6/CUJ 3 allow promotion without an A/B with `unverified: true`. G7 says a contaminated lesson "cannot be promoted." A lesson can therefore be promoted untested or contaminated, and precedence is undefined. With 9 eligible pairs the 8/10 threshold is unreachable; 7 wins plus 3 ties is neither pass nor fail.
- **Gate behavior:** No gate. A human decision is the only control, and the rule is unexecutable at the decision point.
- **Recommendation:** Define the denominator over eligible pairs, count ties as non-treatment or state otherwise, and say exactly what an unverified promotion permits. Make G7's exclusion normative in one place.

### B5. Gate 17 fails when `LEARNING_LOCK` is declared in `core.py`

- **Lens:** `egm-design`; corroborated by Stage 5
- **Affected scope:** lines 100, 168; `gates_phase2.py:162`
- **Missing step:** State the gate 17 update, or put the lock where gate 17 permits it.
- **Failure path:** Gate 17 asserts the lock-site module list equals `["core.py", "web_ui.py"]`. A second `threading.Lock()` in `core.py` yields three entries and fails the gate. The table claims gate 17 is satisfied by adding `learning.py` to `REFACTOR_MAP.md`, which does not address the lock.
- **Gate behavior:** Gate 17 fails.
- **Recommendation:** Put the lock in one of the two permitted modules without a second lock, or record a gate 17 baseline change as part of the plan.

### B6. The harness import recipe cannot start

- **Lens:** `egm-design`
- **Affected scope:** lines 49, 159; `core.py:106`; `llm.py:19–25`; `prompt_snapshot.py:47–49`
- **Missing step:** Specify the copied `config.json` and `extensions.json`, the API-key source, and the import order.
- **Failure path:** `core.py` reads `BASE/config.json` at import and `llm.py` loads `.env` and freezes `BASE_URL` at import. Setting `core.BASE` before importing raises `FileNotFoundError` unless the fixture contains `config.json`, and leaves no key unless one is in the process environment. The design lists only `genres.json`. The one working precedent imports first, then replaces `BASE`.
- **Gate behavior:** The harness errors before the first model call.
- **Recommendation:** Follow `prompt_snapshot.py`'s order and list the fixture contents and key source.

### B7. G1 and G2 have no owned, gate-backed acceptance

- **Lens:** `egm-structural`, `egm-style`; `egm-design` (folded nit)
- **Affected scope:** lines 40–41, 167, 172, 257–262
- **Missing step:** For G1, a long-text fixture and a test that proves the 12,000-character slice is gone. For G2, the exact route, UI strings, callers, and test, instead of a second deferral to an absent Technical Plan.
- **Failure path:** Gate 2's analysis fixture is about 120 characters, so its pinned hash is identical with or without `scene_text[:12000]`; gate 2 cannot detect the slice either way. A partial G2 rename (function renamed, `/api/analyze_novel` route or label left) passes every gate because gate 2 hashes prompts, not routes or strings. The Technical Plan is not in the document set.
- **Gate behavior:** Gate 2 is blind to both changes by construction; gates 9/11/12 see no data change.
- **Recommendation:** Add the long fixture and its test, and put G2's rename list in this document or add the Technical Plan path.

### B8. G9 has no matcher, owner, or harness step

- **Lens:** `egm-structural`, `egm-design`; `egm-style` (folded)
- **Affected scope:** lines 48, 161; `analysis.py:358–366`
- **Missing step:** Define changed-span extraction (diff granularity, whitespace/case normalization), the quote-matching rule, the multi-passage and full-rewrite cases, the fallback-plan provenance flag, the enforcement point for "at most five weaknesses," and the harness step that runs it.
- **Failure path:** "Must quote the passage the author changed in 7 of 10" assumes one passage per pair; a scene edit is usually several. Without a matcher, pass/fail is subjective and not repeatable. Synthesized fallback plans are excluded, but `analysis.py` fabricates a plan when the model's is empty and stores no flag, so the exclusion cannot be applied. `normalize_analysis` does not cap weaknesses; the prompt only says 3–5.
- **Gate behavior:** None. G9 appears in no Evaluation row, Delivery step, or CUJ; the harness ships as an A/B generator only.
- **Recommendation:** Name the algorithm, add the origin flag at generation time, enforce the cap in code, and give G9 an owner and a harness step.

### B9. The evidence taxonomy and record schemas are internally inconsistent

- **Lens:** `egm-style`, `egm-structural`; corroborated by Stage 6
- **Affected scope:** lines 46–47, 104–128, 161, 196; `manifest` sample at 121
- **Missing step:** One name and schema for the fixed set; definitions and assignment rules for `anchor` and `holdout`; a rating record shape and its join key; a record type for hypotheses.
- **Failure path:** G7 promises sources "by signal id and content hash"; the manifest stores ids only, and line 134 says "ids and hashes," while the contamination test at line 161 needs hashes. The same artifact is called "fixed set," "pinned set," and "holdout." G3 requires a record "for every rating," but only the reconcile-shaped Signal schema is shown; a rating has no `post_sha256` and no defined join key. Model findings become "hypotheses with a provenance tag," but no store or field for hypotheses exists. `holdout:["eval-03"]` appears in the sample with no rule that assigns it.
- **Gate behavior:** None. The contamination rule cannot be executed against the stated schema.
- **Recommendation:** Give each artifact one name, one schema, and one owner. Define rating and hypothesis records with join keys before the harness is built.

### B10. The 17.3 KB baseline is unmeasured provenance

- **Lens:** `egm-style`
- **Affected scope:** lines 24, 44, 176; `skills_curation.md` lines 5, 9, 85; `prompt_snapshot.py`
- **Missing step:** Label both figures as estimates with their derivation, or cite the file and line where the measurement was taken.
- **Failure path:** The draft says the figure "is 17.3 KB" and "the curation commit records the measured value," but `skills_curation.md` calls its classification a judgment, not a measurement, and its measurement step is an unexecuted rollout task. G5's 8,000-character cap and counts are then justified by a number nobody took, and "about 3.4 KB" is presented as an outcome.
- **Gate behavior:** Gate 2 builds prompts with `skills=""`, so the block is unobserved. No gate catches the missing measurement.
- **Recommendation:** Mark the figures as estimates and derive them, or run the pre-curation measurement as delivery step 1 and record it.

### B11. G3's reject-all path writes no signal

- **Lens:** `egm-style`
- **Affected scope:** G3 line 42; lines 153, 196
- **Missing step:** Widen the capture trigger to decision-only saves, or scope the claim to edited outcomes.
- **Failure path:** G3 writes a record only "where the pre-edit snapshot differs from the new text." `/api/apply_proposals` covers "including an empty accepted list," but a rejection with no text change writes nothing, so "The record covers accepted, rejected, and edited outcomes" is unsupported. The most common negative signal — rejecting every proposal — is lost.
- **Gate behavior:** None. No gate validates capture coverage.
- **Recommendation:** Capture the decision set on every apply call, including reject-all, or state that rejected-only sessions are not recorded.

## Notes

Ranked most to least plausible. Each is a real issue that does not meet all three blocker elements, or is better resolved in the Technical Plan.

1. **The gate numbering is used but never defined (Major, `egm-comprehension`).** Gates 2, 3, 5, 9, 11, 12, 13, 16, 17, and 26 carry the safety argument; `AGENTS.md` lists commands, not per-gate checks. A fresh reader cannot judge "unchanged." Add a gate table with the check and the file each gate reads.
2. **"Run" names two artifacts (Major, `egm-structural`).** `runs.jsonl` has a schema; `eval/runs/<run_id>.json` exists only in prose. R11 and CUJ 3 cannot identify which store they read. Give the eval run one store and one writer.
3. **R13 and R15 contradict each other (Major, `egm-structural`).** R13 verifies by "re-run G12 twice"; R15 budgets "G12 runs once." Reconcile the verification and the cost budget.
4. **Gates 9/11 coverage is overstated (Major, `egm-style`).** The allowlist at `gates_phase2.py:40–42/80` exempts `state.json`, `scene_28_meta.json`, and `usage_log.jsonl`; a write to any of those passes 9/11 and is caught only by gate 12. Say so.
5. **"The author's paired preference is the only accepted signal" contradicts G6/G7 (Major, `egm-style`).** G6 allows unverified promotion and G7 lets author edits and ratings confirm lessons. Calibrate to "the only promotion evidence."
6. **The 100,000-character guard is presented as covering real chapters (Major, `egm-style`).** No observed chapter length is cited. Label it an assumption or cite the largest observed chapter.
7. **Superlatives stand in for mechanism (Major, `egm-style`).** "The best learning signal is destroyed" and "the clearest evidence of the author's taste" are unmeasured. Replace with the mechanism: the only copy of the pre-edit text is overwritten at `generation.py:243`.
8. **The analysis cache location is undefined (Major, `egm-comprehension`).** `load_analysis` "marks a mismatch `stale`; no write to `projects/`," but where cached analyses live is never stated, so the no-write claim cannot be checked.
9. **A 20-call session has no failure handling (Major, `egm-design`).** Ten pairs × two arms is at least 20 calls. `llm_call` stops after three attempts across keys, so a mid-run 429 aborts the session. Define resumability and the minimum completed pairs for a valid decision.
10. **`atomic_write` does not guard JSONL appends (Nit, `egm-design`).** It replaces whole files; appends need the lock plus append mode. Line 100 claims it guards appends.
11. **"One record per model call" is narrower than the selector (Nit, `egm-design`).** Run records are written only at the three selector call sites; auditor and reconciler calls are excluded. Name the covered calls.
12. **The fixed-set exclusion rule is stated twice, and "the curation commit" is undefined (Major, `egm-comprehension`; Nit, `egm-structural`).** Lines 46 and 161 repeat the rule near-verbatim; G5's counts and cap are "confirmed or revised" by a measurement whose owner, timing, and artifact are never stated. Keep one normative copy and assign the measurement.
13. **G5's measurement has no owner or artifact (Major, `egm-comprehension`).** Folded with note 12; if the measurement is delivery step 1, name its output and the person who accepts it.
14. **Goals and CUJs carry no cross-ids (Nit, `egm-structural`).** A goal cannot be traced to a CUJ or gate; G9 escaped this way. Add ids or a matrix.
15. **The Verification column carries residuals (Nit, `egm-structural`).** "Residual:" text has no column or owner. Split it or drop it.
16. **G11 has no verification row (Nit, `egm-structural`).** It relies implicitly on gates 9/11 blocking `requirements.txt`. State that.
17. **The concept anchor's "blind" set is deliberately violated without a record (Nit, `egm-structural`).** G8 and line 191 make the A/B visible. Record the deviation against `concept_anchor.md`.
18. **Line 149 cannot approve itself (Nit, `egm-style`, `egm-comprehension`).** "The reading is approved at this gate" has no antecedent and is the sole basis for narrowing prompt freeze. Say "requires approval at this gate" and name the gate.
19. **The loader path is correct; the reviewer's nit is not carried (CONTEST, `egm-design`).** `core.kb_path("skills")` tries `projects/default/kb/styles`, then falls back to `projects/default/skills`, where the 30 files live; no `kb/styles` exists. Line 24 is accurate. The draft should state the fallback so a reader does not repeat the mistake.
20. **The two-attempt loop is described imprecisely (Nit, `egm-style`).** `llm.py:49–53` allows two attempts per key and three total. Line 207 says "two-attempt loop."
21. **Line 69 restates G1–G12 in one sentence (Nit, `egm-style`).** It adds the unmeasured "smaller than the original loop." Drop it or link the goals.
22. **"The protocol is tiered" is never defined (Nit, `egm-style`).** R15's mitigation cites N11, which adds nothing. Define the tiers or remove the claim.
23. **The problem section names `apply_reconciliation`; the fix names `save_snapshot` (Major, `egm-comprehension`).** The reader must infer the routing on which the only capture hook depends. State that `apply_reconciliation` and `/api/save_scene` both pass through `save_snapshot`.
24. **`## The Problem` deviates from the standard's heading (Nit, `egm-structural`).** Content is present; rename to "Problem Statement."
25. **Line 100 gives a redundant reason (Nit, `egm-style`).** `learning/` is git-ignored, so its paths never reach `git status`; "no `skills/` segment" is unnecessary. Drop the reason.

## Unassessed

- Live provider context limits and cost for a 100,000-character chapter. The guard may be irrelevant if the provider rejects first.
- The route and label surface of the G2 rename. `structure.py`, `structure.json`, and `extensions.json` were not audited in depth.
- Whether gate renumbering is intended for `learning.py`. B1's remedy depends on it.
- Whether `learning/` is backed up in practice. R2 describes a manual copy with no test.
- Whether the draft's gate descriptions match a definition outside the supplied scope. If one exists, note 1 shrinks.
- Content correctness of line numbers in modules the reviewers sampled rather than read.
