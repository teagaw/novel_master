# Goldfish Review Report — Stage 5 (Initial Zoom Out), Round 2

**Target:** `C:\Users\QQQ\Desktop\novel_master\docs\superpowers\learning_system\design_draft.md` (lines 1–262)
**Mode:** REVIEW
**Date:** 2026-12-11
**Reviewers:** `egm-zoom-out`, `egm-inventive-catalyst`

**Delivery note:** the `egm-zoom-out` result begins at finding B3. Findings B1–B2 were not delivered with the returned message. The stage is recorded as completed with a partial delivery, not as a stage with two fewer findings. The notes and unassessed section from that reviewer arrived intact.

## Blockers

### B3. Gate 3 cannot accept the stated module graph

**Scope:** lines 77–81; `REFACTOR_MAP.md` 1129–1146; `gates_phase2.py` 51, 60, 62.
**Missing step:** renumber the layer table (for example `core: -1`, `learning: 0`) or merge the learning store into `core`. The current table is `core: 0`, `skills: 1`, `scenes: 1`; gate 3 requires a strictly greater importer layer, so `learning.py` must be above 0 to import `core` and below 1 to be imported by `skills.py` and `scenes.py`. No integer works. Adding `learning.py` alone, as line 81 says, fails gate 3. Omitting it makes gate 3 skip the module and every edge to it, so the claimed inspection is false.
**Failure/gate:** gate 3 is red, or silently blind to the new subsystem. Gate 3 catches the listed case and misses the unlisted one.

### B4. `LEARNING_LOCK` in `core.py` breaks gate 17

**Scope:** lines 50, 100, 168; `gates_phase2.py` 156–163; `core.py` 104; `web_ui.py` 24.
**Missing step:** declare `LEARNING_LOCK = EVENT_LOG_LOCK` (an alias, not a second lock) or extend gate 17.
**Failure/gate:** gate 17 compares the sorted file names to exactly `["core.py", "web_ui.py"]`. A second `threading.Lock()` in `core.py` produces `["core.py", "core.py", "web_ui.py"]` and fails. Gate 17 catches it.

### B5. The rating record schema has no rating fields

**Scope:** lines 42, 107, 134, 153; `scenes.py` 45–47, 56.
**Missing step:** define the rating record: rating value, feedback text, `post_sha256`, scene, timestamp. Make `recent_feedback` read it.
**Failure/gate:** `save_feedback` stores `rating` and `feedback`, and `recent_feedback` renders both. The signal schema has neither field, so ratings cannot be reconstructed and `recent_feedback` cannot produce “rating X/10 – text.” G3 and CUJ 2 are unfulfilled. Gates do not inspect the record.

### B6. A rejection with no text change writes no signal

**Scope:** lines 42, 153; `generation.py` 223–245.
**Missing step:** record the decision before the diff check, or define rejection as a diff-bearing save. The design says the record covers rejected outcomes and that `/api/apply_proposals` is covered “including an empty accepted list.”
**Failure/gate:** `apply_reconciliation` always calls `save_snapshot`, but the proposed hook records only when the existing snapshot differs from the new text. A reject-all with no edit leaves snapshot == scene text, so no record is written. The cleanest negative signal is lost. Gates miss.

### B7. The corpus comparison cannot have a “before” arm

**Scope:** lines 161, 176, 253–255; `skills_curation.md` rollout steps 3–5.
**Missing step:** build and pin the fixed set before curating, or preserve a pre-curation prompt for the “before” drafts. Step 1 curates and re-baselines gate 12; step 2 builds the fixed set, which is generated from “the current prompt” — now the curated prompt. R14 and CUJ 6 require a before/after comparison, and the revert criterion depends on it.
**Failure/gate:** curation is committed before its quality can be measured, so R14 and CUJ 6 cannot be executed as written. Gates miss.

### B8. The gate 12 re-baseline sequence cannot pass

**Scope:** line 255; `gates_phase2.py` 76–85, 102–103.
**Missing step:** compute the new checksum outside the gate, update the hash, commit both, then run the gates on the clean tree. CUJ 6 says to copy, run the gates, update the literal, then commit.
**Failure/gate:** before the commit, gates 9/11 see the dirty `projects/default/skills/*.md` files and gate 12 still compares against the old hardcoded hash, so the confirmation run fails. The likely workaround — allowlisting `*/skills/*.md` — weakens the gate. Gate 12 catches the mismatch but not the workaround.

### B9. The A/B writing harness has no per-pair input

**Scope:** lines 47, 159, 161; `learning/eval/fixed/<id>.pre.md` and `.post.md`.
**Missing step:** store the generation input per pair (direction or brief, canon snapshot hashes, messages hash, model slug) and define the exact harness call. The fixed set stores only the pre/post texts and hashes; `build_context_block(target, text)` has no defined generation input.
**Failure/gate:** the ten-pair, two-arm generation is not reproducible; `output_sha256` cannot tie to an input; G8 and G12 cannot be re-run or audited. Gates miss.

### B10. G9 has no harness step and no fallback provenance

**Scope:** lines 48, 159; `analysis.py` 361–366.
**Missing step:** add an analysis-scoring harness step on the ten pre-edit texts with the quote-overlap and weakness-count checks, add a chapter fixture for the chapter clause, and add a provenance flag for a synthesized plan.
**Failure/gate:** the harness paragraph runs only the writing arms. `normalize_analysis` always synthesizes a non-empty `improvement_plan`, so a missing model plan becomes a pass and nothing marks it synthesized. G9 is unmeasured or falsely passes. Gates miss.

### B11. The learning root conflicts with the sandboxed `core.BASE`

**Scope:** lines 49, 88, 159; `REFACTOR_MAP.md` 1195.
**Missing step:** add a separate `LEARNING_ROOT` constant and an explicit rule for which paths follow `core.BASE`.
**Failure/gate:** G10 sets `core.BASE` to a temporary fixture before importing the pipeline, but learning state and eval results live at the repository root. If `learning.py` resolves through `core.BASE`, the harness cannot find `learning/eval/fixed/` and writes `eval/runs` into the temp directory; if it uses `Path(__file__)`, it violates the map's single-`__file__` convention and is not redirected. Run records vanish or live state is used. Gates miss.

### B12. G8 and G6 disagree on promotion

**Scope:** lines 45, 47, 237.
**Missing step:** state which rule wins and how the UI and approval path enforce it.
**Failure/gate:** G8 says promotion requires at least 8 of 10 treatment preferences. G6 and CUJ 3 say a promotion without an A/B is allowed with `unverified: true`. The approval logic either blocks a legal G6 promotion or permits a G8-illegal one. The 8/10 rule is not a gate.

## Notes

1. **Major — the candidate can be excluded by the cap under test** (G5, G8; `skills.py` 55–62). Selection is a priority-ordered whole-item prefix. If the candidate lands after the cap, the treatment arm equals the control, yet an 8/10 result can still promote it. Require the candidate in `applied` and a differing fingerprint for every pair; an excluded pair is invalid.
2. **Major — the gate coverage claim is overstated** (line 81). Gates 5, 13, 16, and 17 already glob every top-level `*.py`; only gate 3 reads the layer table. Adding `learning.py` to `REFACTOR_MAP.md` does not make those gates inspect it, and for gate 3 it is what breaks it. Tests under `tests/` are never scanned.
3. **Major — the gate 2 static lesson fixture has no stable root** (line 167; `prompt_snapshot.py` 46–49, 60, 97–100). A lesson in git-ignored `learning/` is absent on a clean checkout. Embed the fixture in the script or copy it from a tracked file.
4. **Major — the run-to-capture join is undefined** (line 134; `generation.py` 126–155). `split_scene_and_choices` strips `SCENE:` and `CHOICES:`; if the run hashes the raw response, it never equals the saved snapshot hash. Define which text is hashed.
5. **Major — “one run record per model call” is not met** (lines 90, 115, 145). The schema has no temperature, `unverified`, or arm field, and run records are appended only for showrunner, analysis, and chat, not the auditor or reconciler calls (`generation.py` 212, 342). G6 and G8 cannot be proven from the record.
6. **Major — the skill scope/priority manifest is missing from the storage layout** (lines 44, 77, 88–98; `skills_curation.md` 75). The selector needs `scope` and `priority`; the layout has only the lesson manifest. Adding fields to frontmatter is dropped by `save_skill` (`skills.py` 68).
7. **Major — the selector target vocabulary is undefined** (line 141). `build_context_block(target, text)` does not say whether `target` is `scene`/`analysis`/`chat` or the curation's `write`/`analyze`/`both`. Scope filtering can exclude every triggered skill or include the wrong ones.
8. **Major — `save_snapshot` has no metadata parameters** (line 153; `scenes.py` 26–27; `generation.py` 243). The design says callers pass `scene`, `source`, `decision`, `plan_origin`, `proposals`, and `run_id`; the signature and call-site changes are not listed.
9. **Major — the dedupe key drops repeated decisions** (line 153). Deduping by `(pre_sha256, post_sha256)` discards a second explicit save of the same text with a different decision, contradicting “every explicit save.”
10. **Major — the contamination exclusion leaves the 8/10 denominator undefined** (lines 46–47, 161). With one exclusion the denominator is nine; with three, 8 of 10 is impossible. Require 8 of `n_disjoint` only when `n_disjoint` meets a pre-declared minimum, otherwise mark the lesson contaminated.
11. **Major — the analysis “patterns” outcome is not in the prompt or G9** (lines 14, 48; `analysis.py` 194–201). The prompt asks for ratings, dimensions, strengths, weaknesses, and a plan; G9 measures quotes, weakness count, and plan presence. No criterion covers patterns or new directions.
12. **Major — the G2 rename list is delegated to an absent Technical Plan** (lines 41, 172). Module, route, UI, caller, and test renames are not listed. `replay_entry_points.py` may catch import breakage but not labels.
13. **Major — G8 is not blind, while the anchor requires a blind test set** (line 47; `concept_anchor.md` 10). The author sees both outputs and the active set; the design rejects blind A/B at line 191 but still calls the preference the measured proxy. Knowing the arm biases the judgment the 8/10 rule depends on.
14. **Major — approval records are not enforced at load time** (line 149). Activation is said to require an approval, but `manifest.json` is a plain git-ignored file and no load-time check is specified. A hand edit activates a lesson; the run fingerprint records it but does not block it.
15. **Minor — `unverified` is not in the run record** (line 45 vs line 115).
16. **Minor — the empty-block cache path bypasses the R12 fix** (line 145; `analysis.py` 383). `analyze_scene` returns cached data when `not skills_block`, even if the lesson set changed.
17. **Minor — the core-overage flag has no field** (lines 142, 145). The return dict has `block`, `applied`, `excluded`, and `fingerprint`; there is no `overage`.
18. **Minor — a missing rating is recorded as zero** (line 153; `web_ui.py` 693). `/api/feedback` passes `0` when no rating is supplied, so the ledger would render `0/10` rather than “no rating.”
19. **Major — visible evaluation is a false auditability/blindness trade-off** (G8; Alternatives “Blind A/B”). Auditability lives in the run record, not in what the author sees while judging. Randomize left/right, hide arm labels until the preference is recorded, then reveal the lesson set. This conflicts with the user's recorded decision that the A/B is visible; record it as an open design tension rather than a silent change.

## Unassessed

- Whether `concepts_brief.md` and `consolidated_review_report.md` resolve the staging, blindness, or contradiction points; they were prior reports and not supplied as targets.
- Whether the frontend HTML/JS contains additional `analyze_novel` labels or callers; only `web_ui.py` routes were read.
- Whether all 30 skill files declare `trigger: always`; sampled files and `skills_curation.md` assert it, but not all frontmatters were read.
- Whether the external backup path and gate 12's recorded `(hash, 125)` match the actual backup; the backup was not exercised.
- Whether `learning/` is already git-ignored and backed up; the directory does not yet exist.
- Findings B1–B2 from `egm-zoom-out` were not delivered.
