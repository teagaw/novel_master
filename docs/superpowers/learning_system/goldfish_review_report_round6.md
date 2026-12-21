# Goldfish review report — round 6

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 7 (457 lines)
**Source:** `round6_consolidated_review_report.md` — 5 blockers, 21 notes, 16 unassessed.
**Resolution mode:** `auto accept` (standing instruction, as in rounds 3–5). Each decision names the option taken; notes that require no change say why.

**Status: resolved. 5 blocker decisions (D1–D5), 21 note resolutions, 0 deferred. Revision 8 applies all of them.**

## Blocker decisions

### D1 — `core` layer value in `REFACTOR_MAP.md` (B1)

**Taken: fix the wording to match the required end state.**

Line 356 becomes: “`learning` is added at `0`; `core` moves from `0` to `-1`; every other existing module keeps its number.” Line 81 becomes “`core` moves to `-1`, `learning` is `0`”. The target values were already correct at lines 195/358; only the “stays at” verb was wrong, and it would have produced a gate-3 failure on the first build.

### D2 — `index.html` step tag (B2)

**Taken: tag “steps 1, 5, and 6” and name the capture work in Delivery order step 5.**

Line 344’s tag becomes “steps 1, 5, and 6”. Delivery order step 5 gains “the `index.html` apply-all/reject-all posting”. The lesson-panel work stays step 6. Without this, the JS capture path would land a step after the ledger it feeds, and no gate loads `index.html`, so the gap would pass green.

### D3 — lesson store / approvals step split (B3)

**Taken: move the lesson store and approvals into step 5 in Delivery order; step 6 becomes the lifecycle UI.**

- Step 5: “If it wins: ledger, capture hooks, ratings, lesson store, approvals.”
- Step 6: “Lifecycle UI: lesson panel, A/B view, promote/reject/rollback controls.”

The detailed plan (line 294) and `test_learning.py` (line 306) already put the store and approvals at step 5, so Delivery order is the section that moves. `web_ui.py` keeps its “steps 1, 2, 3, 5, and 6” tag because the routes split across both.

### D4 — `pin` has no data source for `messages`/`base_context` (B4)

**Taken: `pin` writes a per-pair sidecar; `finalize` consumes it.**

- Storage layout gains `eval/fixed/<id>.json` (sidecar with `base_context` and `messages`, selector block replaced by `{{skills}}`).
- `pin` generates `<id>.pre.md` and writes `<id>.json` at generation time, then stops.
- `finalize` requires the sidecar, copies `base_context`/`messages` from it, and records `base_messages_sha256` as the hash of the pinned `messages`; a missing sidecar makes the pair invalid.
- `--self-check` gains a `pin`→edit→`finalize` round trip so the seam is exercised before step 4.

This is the only place the exact message list can be captured: after `finalize`, live state may have changed and the author has edited `pre.md` into `post.md`.

### D5 — `promote` trusts a stale run decision (B5)

**Taken: recompute treatment wins over the current eligible set.**

`promote` now requires the run’s stored per-pair preferences (each pair records `id` and `preference`), recomputes the eligible set from the current `fixed_set.json`, and refuses unless treatment wins at least 8 of the currently eligible pairs. The stored `decision == "promote"` is still required. A post-run evidence change that removes a winning pair and leaves fewer than 8 wins is refused; `test_learning.py` gains that case. This closes the path where `count >= 8` but the stored decision was computed on a different set.

## Note resolutions

| # | Note | Resolution |
|---|---|---|
| 1 | CUJ 6 “gates on the clean tree, then commit” | Reordered: commit the skills, literal, and backup record together, then run the gates on the committed tree. |
| 2 | Fixture metadata placement | Line 348 now says the manifest entry carries `target: both` and `priority: 1`; the version file carries only `name`. |
| 3 | Fixture skill trigger | Line 348 specifies `trigger: always` in the fixture skill’s frontmatter. |
| 4 | Dormant baseline entries | No change; line 350 already gives the per-entry render procedure, and the live entry is gated. |
| 5 | “Updated once” vs all three entries | Line 194 now says “entries”; line 350 says “the other three prompt hashes are unchanged”. |
| 6 | Route meta parse before apply | No change; the bad-meta apply test covers it and `apply_reconciliation` owns parsing. |
| 7 | Legacy `skills_sig` | No change; deliberate compatibility behavior with a test update. |
| 8 | `import_pipeline.py:94` anchor | Changed to “lines 93–94”. |
| 9 | `/api/lessons` omits `name` | `name` added to the response field list. |
| 10 | `/api/chat` anchor | Changed to “route at line 475; run record after the call at 507”. |
| 11 | Step 1 does not name `learning_eval.py` | Step 1 now names `refactor_snapshots/learning_eval.py measure`. |
| 12 | “Other three fields” | Merged into note 5. |
| 13 | G5 measurement wording | Changed to “the measurements recorded in `learning/curation.json`”. |
| 14 | CUJ 6 “3.4 KB” | Figure dropped; the block is measured after curation and recorded. |
| 15 | G6 `retired` | Dropped from the status enumeration; `reject` leaves `candidate`. |
| 16 | Selector rules stated three times | Line 328 now points to §Selector interface for order/cap/overage; the distinct fingerprint and include rules stay. `LEARNING_ROOT` restatements kept where each carries a distinct fact (env override, harness, guard table). |
| 17 | Problem Statement duplication | “No per-call record exists under current rules” — cap/eviction removed from the second sentence. |
| 18 | Register “stay quiet” | Replaced with “pass unchanged”. |
| 19 | No-op audited save | Kept as one `edited` signal with equal hashes; line 342 states it is not evidence unless cited. |
| 20 | R11 slug not enforced | No code change; R11 now says `promote` does not re-check the slug. |
| 21 | Run↔capture join | Line 158 now says the join is by `run_id` on the signal; v1 does not store the saved-scene hash in the run record. |
| 22 | `scene_too_long` vs `chapter_too_long` | Line 334 notes the scene route returns `scene_too_long` and the chapter route returns `chapter_too_long`. |
| 23 | `runs.jsonl` duplication | No change; justified by the frozen usage log and the new selector fields. |

## Application notes

- Revision 8 applies D1–D5 and notes 1–3, 5, 8–11, 13–18, 21–22; notes 19 and 20 add one clarifying sentence each with no code invariant. Notes 4, 6, 7, 23 are documented as considered no-change.
- No source code, tests, or sibling documents change in this pass; the draft is the only edited file.
- The unassessed items carry forward to round 7; none became a blocker.
- Round 6 was not clean (5 blockers), so the clean-round count stays at zero. Round 7 reviews revision 8 and must be clean; round 8 must repeat that for the two-consecutive-clean-round requirement.
