# Round 3 — Style stage report

**Reviewer:** `egm-style` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 4, lines 1–422
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 2 blockers, 16 notes, 6 unassessed.

## Blockers

### T1. The `apply_reconciliation` capture step cannot write a record under its own rules

- **Step:** line 310 reads `scene_NN.md` before as `pre` and after as `post`, then calls `record_edit`; line 288 skips when `pre_sha256 == post_sha256` and no signal exists, and also says a distinct decision always appends.
- **Failure:** `apply_reconciliation` (`generation.py:223–250`) calls `apply_proposals` (`events.py:85–134`), which only appends event rows, then rewrites state and snapshot; it never changes `scene_NN.md`. The hashes are equal on every apply. For rejected/accepted with no existing signal, the skip clause returns `None` while "a distinct decision always appends" says append; for edited, an earlier save signal with the same post hash is returned instead of a new apply signal. G3's apply capture is not met, and "(not the snapshot)" discards the draft line 26 says must be preserved.
- **Gate:** G3's verification row lists append/idempotency, save capture, and second rating; no listed test requires a signal for an accepted or rejected apply. The "apply with no snapshot still records `edited`" test would fail on unchanged text, but accepted/rejected would pass unnoticed.

### T2. The fixed-set harness defines the control arm two incompatible ways

- **Step:** line 185 sends stored `messages` to both arms; line 294 rebuilds both arms with `include=[]` and `include=["<id>@v<NNNN>"]`; line 183 requires the control block hash to equal `control_block_sha256`.
- **Failure:** step 1 pins before curation, step 2 changes the block, step 4 runs G12. Stored messages give the pre-curation block (not the current active set); a selector rebuild gives a curated block that cannot match the pin, so every pair is invalid. "Pre-selector block" is undefined, so both instructions cannot be followed.
- **Gate:** `--self-check` fails on the rebuild path but passes on the replay path while measuring the wrong baseline; no test compares the control block with the live curated selector block.

## Notes

1. `runs.jsonl` "covers chat_prompt" (line 128) vs "a chat turn writes no record" (line 310); the `chat.py` bullet adds no `record_run`. Remove one.
2. `record_edit` idempotency key differs between the summary (line 177: `(pre, post, decision)`) and detail (line 288: `(scene, decision, post_sha256)`).
3. "promote is the only pointer move" contradicts `rollback` flipping the pointer in the same bullet.
4. `contaminated` blocks "both activation paths" (line 288) vs G6/CUJ3's three paths.
5. G11's "if a lock is required" hedges a lock the rest of the design requires unconditionally.
6. "every prompt is bounded and recorded" overstates: the cap covers the selector block, not scene/chapter text, and chat writes no record. "Smaller than the original loop" is unquantified.
7. "Prompt size cannot fall" is false (`save_skill`/`delete_skill`, step 2 curation); 17.3 KB reads as measured rather than estimated.
8. R1 puts an annual size check in a per-call run record while verification says 30 days.
9. "two-phase" procedure enumerates three steps.
10. The contract's generation clause is wrong: `generation.py:326` is the improve branch (`improve_dir + text[:500]`); `direction + brief + genre` is `web_ui.py:49` and `cli.py:60`; `import_pipeline.py:158` is improve.
11. `curation.json` contents mismatch: storage comment says measured block, cap decision, fixed-set pin; `measure` writes seven other fields; chapter sizes are placed there by line 217; the fixed-set pin lives in `eval/fixed_set.json`.
12. `add_scene`'s run record is only written in the `improve` branch; `add_scene(improve=False)` makes no call.
13. `CHAPTER_MAX_CHARS` is a literal, not an environment read.
14. "If a pair's messages cannot be stored" is an undefined condition.
15. Line 173 says the loader matches "an approval id"; the actual match is `lesson_id`, `version`, `to == "active"`, `action == "promote"`, and the manifest stores no approval id.
16. Header still says revision 3.

## Unassessed

- Whether `goldfish_review_report.md` is the correct artifact for the resolution-gate approval.
- Complete `analyze_novel` inventory (no grep).
- Actual character sizes and largest chapter size.
- The external backup procedure and sibling `pre-refactor/learning` location.
- Runtime behavior of the planned harness and selector.
- Prior reports and fresh measurements were not checked.
