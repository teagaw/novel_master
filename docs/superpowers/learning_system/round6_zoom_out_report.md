# Round 6 — Zoom-out stage report

**Reviewer:** `egm-zoom-out` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 7, lines 1–457
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 2 blockers, 6 notes, 5 unassessed.

## Blockers

### Z1. `pin` → `finalize` has no data source for the required fixed-set `messages` and `base_context`

- **Step:** lines 188, 310–311, storage layout 88–99, run schema 122–128, `record_run` 292.
- **Failure:** `pin` only "generates `learning/eval/fixed/<id>.pre.md` and stops" (line 310). No file, sidecar, or field captures the prompt `messages` (with the `{{skills}}` slot), `base_context`, or the `id`→scene/context mapping at pin time. The storage layout lists only `pre.md`, `post.md`, and `fixed_set.json`; the run record has no `messages`/`base_context` field. `finalize` (line 311) is required to record `base_context`, `base_messages_sha256`, and `messages`, but the author edits `pre.md` into `post.md` between pin and finalize, and live project state (canon, state, history) can change or is not encoded in `pre.md`. `finalize` therefore either cannot write those fields or reconstructs messages from changed state, which are not "the exact message list that produced the draft" (line 188). The harness then rejects pairs whose stored `messages` are absent/malformed (line 188), so no valid pair exists, `learning_eval.py run` cannot produce the one recorded run, and G12 (verification line 440) stops at step 3/4.
- **Gate:** Gate 2 only fingerprints templates; gates 3/12/26 do not execute the harness; `--self-check` (line 314) runs a synthetic single pair with a stub `llm_call` and never exercises `pin` → author edit → `finalize`. The earliest catch is step 4, after harness/fixed-set work.

### Z2. `promote` trusts a stored run `decision` computed on an older eligible set

- **Step:** lines 297–298, 312, G8 line 47.
- **Failure:** `promote` reloads `fixed_set.json` and calls `eligibility`, but only refuses when the *current* eligible count is `< 8` and the stored run has `decision == "promote"` (line 298). It never recomputes the preference count over the current eligible pairs or requires the run's eligible set to match current eligibility. `save_version` allows an inactive candidate's `evidence` to be replaced after a run (line 297). Example: a run records 10 eligible pairs and treatment wins 8, including pair X; an evidence update excludes pair X; 9 eligible pairs remain (`count >= 8`), the run's stored `decision` is still `"promote"`, and `promote` activates the version even though treatment now wins only 7 of the 9 eligible pairs — violating G8's "at least 8 of the eligible pairs".
- **Gate:** `test_learning.py` covers contamination (`count < 8`) and wrong lesson/version `run_id`s, but not post-run evidence change; no gate recomputes the stored run against current eligibility.

## Notes

1. **No-op audited `/api/save_scene` records `decision="edited"`** (line 342 always calls `record_edit` in the audit branch; G3 line 42 only requires a manual-save record when text differs). Considered that an unchanged audited save seeds an author signal with equal pre/post hashes that could later be cited as evidence; unlikely to change promotion unless the author explicitly cites it, and G3's "every explicit apply call" arguably covers audited saves. Tighten the wording or add a `text != pre` guard if no-op saves should not count.
2. **R11's same-model-slug rule is not enforced by `promote`** (lines 241, 298): a model switch between run and promotion leaves an old-slug run acceptable. R11 phrases the slug check as a manual comparison ("Compare slugs in two run records"), so this reads as process rather than a code invariant; decide whether `promote` should compare the stored run slug to the current model.
3. **The run↔capture join in "Identity and joins" (line 158) has no stored join key:** the run schema (line 125) carries `input_sha256`/`output_sha256`, while `output_sha256` is the raw model response hash (line 158); no field stores the hash of the saved scene text. Not a v1 blocker because G7 uses signal hashes and G8/promotion uses eval run JSON; add the saved-scene hash or persist `run_id` in scene meta before distillation relies on this join.
4. **Fixture lesson wording conflict (lines 154 vs 348):** line 348 says write the lesson version "with `target: both` and `priority: 1`", while line 154 says lesson files carry only `name` and target/priority live in the manifest. Probably shorthand for the manifest entry; if implemented literally, the fixture lesson gets default ordering and could move gate-2 hashes.
5. **`scene_too_long` vs `chapter_too_long` naming (line 334 vs G1 line 40):** G1 names `chapter_too_long`; the scene path returns `scene_too_long`. Probably intentional for the scene vs chapter route, but confirm the G1 acceptance test expects the former only on `/api/analyze_chapter`.
6. **Extra ledger/call-site surface:** `runs.jsonl` duplicates fields already in `usage_log.jsonl` and `record_run` plumbing covers eight sites. Justified because `usage_log.jsonl` is gate-12 frozen and the selector fields are new; no change requested.

## Unassessed

- Reference table `run` requires a `project` field (line 125), and `record_run`/run-record writes cover project identity per line 291; explicit test assertion that `learning_eval.py` run records carry temp vs live project name not traced.
- Whether historical baseline hashes for `point_of_view`/`clarify_pov` entries (line 350) can be reproduced from `extension_keys` alone: `prompt_baselines.json` stores no historical extension payloads, so recomputation assumes current label/hint fields match those entries.
- Provider acceptance and output quality at the 100,000-character guard, and whether the author's measured `largest_chapter_chars` supports that guard.
- Did not re-open every unlisted module (`canon.py`, `events.py`, `state.py`) to confirm no additional `llm_call` call sites beyond the eight the plan covers.
- Operational restore drill for the git-ignored `learning/` directory (R2) and live UI behavior of the lesson panel/reject-all flow were not executable in this static review.
