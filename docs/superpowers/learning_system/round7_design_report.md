# Round 7 — Design stage report

**Reviewer:** `egm-design` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 9, lines 1–459
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 7 blockers, 7 notes, 5 unassessed.

## Blockers

### D1. `record_edit` idempotency contradicts G3 and loses distinct proposal sets

- **Step:** G3 (line 42) requires one append-only record for every explicit apply, including reject-all; lines 182 and 297 return an existing signal for any matching `(project, scene, decision, pre_sha256, post_sha256)` without comparing `proposals` or `run_id`.
- **Failure:** a second explicit reject-all on unchanged text, or another explicit apply yielding the same result, appends nothing; a different set of rejected proposals is silently replaced by the earlier signal. No implementation can satisfy both G3 and the stated idempotency key.
- **Gate:** line 308 tests one accept, one reject-all, and only a retry after `save_snapshot`; it does not test two explicit calls with unchanged text and different proposals.

### D2. Run records have no specified source for `lesson_id` or `unverified`

- **Step:** G6 (line 45) requires `unverified` in the run record, and the schema (line 127) includes `lesson_id` and `unverified`. The selector return contracts (lines 169, 406) expose only `block`, `applied`, `excluded`, `fingerprint`, `overage`; no call-site section (lines 334–344) says how to populate either field. The schema permits only one `lesson_id`, while multiple lessons can be active.
- **Failure:** callers hardcode `lesson_id: null, unverified: false` or pick one arbitrary active lesson; an unverified activation then appears verified or unattributed.
- **Gate:** verification G5 (line 435) checks selector fields and run-record presence, not these values; R6 (line 238) is a manual inspection after “a promotion”, not an automated assertion after an unverified override or rollback.

### D3. Rollback leaves the manifest’s `unverified` flag stale

- **Step:** `rollback` (line 302) only appends an approval and flips the pointer; its approval omits `unverified`, and it neither updates the manifest’s single `unverified` field (line 135) nor specifies deriving it from the restored version’s promotion approval.
- **Failure:** promote v1 with `unverified: true`, promote v2 verified, roll back to v1: pointer is v1 while the manifest still says `unverified: false` (and the reverse sequence reports a verified version as unverified).
- **Gate:** the rollback test (line 308) never checks `unverified`; R6 only inspects a run after promotion.

### D4. `base_messages_sha256` is stored but never checked

- **Step:** lines 190 and 313 compute and store `base_messages_sha256`, but the invalidity rule (line 190) checks only missing/malformed `messages`, a missing sidecar, and `base_block_sha256`. The run path (line 314) validates the base block but not the messages digest.
- **Failure:** replacing `messages` with another syntactically valid message list changes both arms while the pinned pre/post hashes and base-block hash still pass; the evaluation is accepted although it did not use the pinned messages.
- **Gate:** self-check and verification (lines 316, 438) cover the sidecar round trip and base-block hash only; no test mutates messages and expects refusal.

### D5. `record_run` has no failure-isolation or ordering contract

- **Step:** line 294 only says it appends `runs.jsonl` under `LEARNING_LOCK`. Unlike `record_edit` (lines 334, 344), no try/except, ordering relative to scene/meta/output writes, or caller behavior on failure is specified.
- **Failure:** after a successful paid model call, a full disk, permission error, or append failure raises from `record_run`; depending on unspecified order, the generated scene, analysis cache, or chat reply is lost, or the route reports failure and invites a second paid call.
- **Gate:** all tests use writable temporary roots; the test list (line 308) injects failure only into `record_edit`; no gate exercises a `record_run` I/O error.

### D6. The G9 quote-matching rule is not implementable as written

- **Step:** line 48 says “a quote matches when its normalized text overlaps a changed span”, but defines neither normalization nor how normalized quote text maps back to offsets in the pre-edit text. `difflib.SequenceMatcher` non-equal blocks are index ranges in the original pre-edit text.
- **Failure:** whitespace collapsing changes offsets; case or punctuation normalization has no inverse mapping; a repeated phrase may occur inside and outside a changed block; different implementations produce different G9 pass/fail totals from the same fixture.
- **Gate:** verification G9 (line 439) checks that the harness writes quote matches and that `analysis.py` caps weaknesses and preserves `patterns`; no repeated-text, whitespace-normalized, deletion-only, or overlapping-span fixture.

### D7. Non-selected prompt baselines cannot be reproduced or checked by the planned gate path

- **Step:** line 352 requires recomputing hashes for all three baseline entries using each entry’s `extension_keys`, but the `prompt_snapshot.py` change (line 350) adds no way to render with non-selected extension keys; `selected_entry()` (`prompt_snapshot.py:86–93`) validates only the entry matching the shipped `extensions.json`.
- **Failure:** a stale or mistyped hash in `default` or `point_of_view` is committed while gate 2 passes against the selected `clarify_pov` entry; the next extension selection fails against a baseline that was never verified.
- **Gate:** nothing in the verification table iterates all entries.

## Notes

1. **Live analysis findings may never become hypotheses.** `analysis.py`’s detailed step (line 336) and the verification table omit `record_hypothesis`, and no mapping is given from `weaknesses`/`patterns` to `finding`/`quotes`. Not a blocker only because line 295 says analysis call sites use `record_hypothesis`; risk is an unimplemented sentence with no test.
2. **Stored analysis `run_id` may not reach applied signals.** `analyze_scene` stores the returned `run_id` (line 336), and line 182 says callers pass `run_id` when known, but the `/api/apply_proposals` description (line 344) never says to read it from meta and pass it through `apply_reconciliation`.
3. **Evidence disjointness is unchecked.** `save_version` validates that teaching and anchor signals exist but does not reject the same signal or hash in both; eligibility unions them, so no false exclusion, but `evidence_count` can inflate.
4. **`excluded` identifier formats are inconsistent.** The run example uses `"pressure"` (line 127) while applied ids use `"skill:<filename>"` and `"<lesson_id>@v<NNNN>"` (line 411); the contract for excluded ids is unstated.
5. **Fresh learning-root creation is implicit.** Tests point `LEARNING_ROOT` at a nonexistent `tmp_path / "learning"`; append-mode JSONL writers need explicit directory creation, though the autouse fixture should catch it immediately.
6. **Legacy `skills_sig` acceptance is intentional.** Prefixless or absent signatures remain valid by line 336, and the planned test pins that behavior; the production rationale holds.
7. **Malformed live `patterns` are not validated.** `normalize_analysis` preserves `patterns` but does not state rejecting non-list values or entries lacking string `name`/`quote`.

## Unassessed

- Whether the 5 core / 18 triggered / 7 merged classification and the 8,000-character cap produce a valid or better prompt cannot be verified until `learning/curation.json` is measured.
- Whether G9 reaches 7/10 matches or G8 reaches 8 eligible treatment wins depends on fixtures and model outputs that do not exist yet.
- The external backup/restore procedure and gate 12 checksum transition are manual operational steps and were not exercised.
- The exact provider token limit for 100,000 characters is unknown; the plan correctly labels the guard as a character guard.
- No implementation or prototype exists to test route behavior, prompt capture, or concurrency failure modes.
