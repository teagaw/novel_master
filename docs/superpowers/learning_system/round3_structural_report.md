# Round 3 — Structural stage report

**Reviewer:** `egm-structural` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 4, lines 1–422
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 6 blockers, 12 notes, 5 unassessed.

## Blockers

### S1. Apply capture writes nothing

- **Step:** `generation.py` bullet (line 310) reads the scene file as `pre` and `post`; `learning.py` (line 288) skips when the hashes are equal.
- **Failure:** `events.apply_proposals` (`events.py:85–134`) appends only event-log rows and `generation.apply_reconciliation` (`generation.py:230–243`) writes state, meta, and snapshot; neither edits `scene_NN.md`. `pre_text == post_text`, `record_edit` skips, and `/api/apply_proposals` including reject-all writes no signal. The true pre-edit text is the snapshot that line 243 overwrites, which line 310 excludes.
- **Gate:** gates 2, 9, 11, and 12 do not read `learning/`; no planned test asserts an accepted or rejected apply emits a signal, and line 347's "apply with no snapshot still records `edited`" contradicts the skip rule.
- **Parent verification:** confirmed (`generation.py:179–180`, `229–243`).

### S2. Run-record hooks are incomplete and contradictory

- **Step:** `record_run` is specified only for `analyze_scene` (line 312), `analyze_chapter` (line 314), and `add_scene` (line 310). No hook exists for `web_ui.generate_one_stream` (`web_ui.py:49/63`), `import_pipeline.improve_scene` (`import_pipeline.py:158/165`), or `cli.main` (`cli.py:60/71`). Line 310 says chat writes no record; line 128 says `runs.jsonl` covers `chat_prompt`; line 81's importer list excludes `chat.py`.
- **Failure:** after a promotion, live prompts changed through `/api/generate`, improve, CLI, or chat are not recorded; G5's per-call applied/excluded/fingerprint record and R6's "inspect a run record after a promotion" fail. `add_scene` with `improve=False` has no call at all, and the `skills_prompt_block` wrapper returns no selector fields.
- **Gate:** gates 2, 9, 11, and 12 do not read `runs.jsonl`; planned tests cover only the chat cap and one stub self-check pair.

### S3. Approval schema and API contradict each other

- **Step:** Records (line 141) defines `{approval_id, ts, lesson_id, action, from, to, run_id, unverified}` with `from`/`to` as version ids. Line 288 has `promote` append `{lesson_id, version, to: "active", action: "promote", ...}` and the loader match `version` and `to == "active"`. `rollback` appends `{action: "rollback", version, restores: <approval_id>}`. `/api/lesson/reject` returns an `approval_id` but no rejection writer is listed.
- **Failure:** implementing the Records shape breaks the loader and rollback; implementing line 288 breaks the Records schema, the `approval_id` returns, and `restores`; reject has no backing function or record shape. The gate-2 fixture writes an approval "in the format the loader reads", so it passes either way.
- **Gate:** no gate reads `approvals.jsonl`; `test_learning.py`'s approval test does not pin the record schema.

### S4. Fixed-set pinning conflicts with curation order and the harness contract

- **Step:** step 1 pins the ten pairs and `control_block_sha256`/`messages` before curation; step 2 modifies all 30 skills and the selector, changing the block; line 183 rejects a pair unless the control hash matches the pin.
- **Failure:** rebuilding the control block from curated skills makes every pair invalid and blocks G12; replaying stored `messages` measures the pre-curation block, not G8's current active set. `finalize`'s field list (line 294) omits `messages`, so no step populates the stored list. R14/CUJ6's before/after curation comparison has no harness subcommand.
- **Gate:** gate 2 pins its own fixture; gate 12 checks projects only; no gate or listed test runs the harness after curation.

### S5. No write path for lesson evidence

- **Step:** G7 and the manifest require `teaching`/`anchor` lists and `holdout`; `eligibility`, `list_lessons`, and `/api/lesson` read them. `save_version(lesson_id, name, body, target, priority)` and `/api/lesson/save` take no evidence, and no evidence-writing function is listed.
- **Failure:** every lesson has empty evidence; fixed-set exclusions, `contaminated`, G7 independence, and the UI evidence links cannot work.
- **Gate:** no gate inspects the manifest; `test_learning.py` can seed a manifest directly and never exercises a production evidence write.

### S6. No mechanism captures the author's preferences or promotion decision

- **Step:** `run` records `preferences` and `decision` (lines 183, 294); `promote` refuses a `run_id` whose run `decision != "promote"` (line 288). The only eval route is GET `/api/lesson/eval`, the UI only reads the latest run, and `run` has no specified preference-entry step, flag, or route.
- **Failure:** no run can reach `decision: "promote"`, so the G8/G12 promotion path always refuses and only the `unverified` override can activate a lesson, bypassing G8.
- **Gate:** no gate runs the harness; `--self-check` and the route tests do not cover decision input.

## Notes

1. Analyses live in `scene_NN_meta.json` under `meta["analysis"]`, not `scene_NN_analysis.json` (line 167); literal implementation would write under `projects/` and fail gates 9/11/12.
2. Header says revision 3 and 2026-12-13; the document is 431 lines while the stated scope is 1–422.
3. Signal schema example uses `label`/`text`/`op: "revise"`, while actual proposals use `proposal_id`/`description`/`op` in `nullify|modify|remove|add`; "stored verbatim" means the example fields never appear.
4. `analyze_scene` passes "the scene number" but the Run schema has no `scene` field; idempotency keys differ between lines 177 and 288.
5. `index.html` `applyProposals()` returns before fetch when no proposal is accepted, and `discardRecon()` only hides the panel; the planned UI changes do not make reject-all reach `/api/apply_proposals`.
6. The manual `/api/save_scene` branch never calls `save_snapshot`; only the audit branch does. The manual branch's "differs from the file" must use the pre-write text because line 744 has already overwritten the file.
7. G1/G2 are "a separate commit" but Delivery order has no such step; `check_guard_canon.py:17` appears under step 1 and the G2 rename list.
8. `skills_curation.md` item 5 says improve context is `improve_dir + " " + text` (or first 2,000 chars); line 383 keeps `[:500]`.
9. "Both activation paths" (line 288) vs G6/CUJ3's three paths.
10. Minor anchors: "empty-block bypass at line 383" is in `analyze_scene`, not `load_analysis`; `add_scene` line 333 is the `llm_call`; `CHAPTER_MAX_CHARS` is a literal, not an environment read.
11. The chat 8,000 slice still cuts core in the overage case.
12. `prompt_baselines.json` has three entries (`default`, `point_of_view`, `clarify_pov`); changing `showrunner_prompt` and `analysis_prompt` hashes applies to matching fields in all three, not only `default`.

## Unassessed

- Whether `analyze_novel` or `skills_prompt_block` appears in files not read; the G2 list and six-call-site count could be incomplete.
- Gate 8/facade behavior beyond the part of `check_facade.py` read, and other tooling for the new guarded names.
- Whether existing tests not fully read conflict with the changed `skills_sig`, `load_analysis`, `save_feedback`, or `recent_feedback`.
- Whether `llm.log_usage` resolves `kb_path("usage_log")` dynamically under the harness's temporary `core.BASE`, and whether the backup handles the sibling `pre-refactor/learning` path.
- Whether the harness temp copy includes every path the pipeline reads and whether import-time caching breaks G10.
