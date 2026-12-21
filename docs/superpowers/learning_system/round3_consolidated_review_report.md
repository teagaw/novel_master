# Round 3 — Consolidated review report

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 4, lines 1–422
**Stages:** design (`round3_design_report.md`), structural (`round3_structural_report.md`), style (`round3_style_report.md`), zoom-out (`round3_zoom_out_report.md`)
**Standard:** `AGENTS.md` three-element blocker test
**Verdict:** not clean. 11 unique blockers, 21 notes, 5 open unassessed items. The four reviewers produced 14 blocker instances; the duplicates are merged below. One reviewer blocker is contested.

## Blockers

### R3-B1. Apply capture reads identical text and then skips itself [`D1`, `S1`, `T1`, `Z1`]

- **Step:** `generation.py` bullet (line 310) reads the scene file before the apply as `pre` "(not the snapshot)" and after as `post`; `learning.py` (line 288) skips when `pre_sha256 == post_sha256` and no signal exists.
- **Failure:** `apply_reconciliation` (`generation.py:229–243`) never edits scene text; `events.apply_proposals` appends event rows and `rebuild_state_from_events` writes state. `pre` and `post` are identical on every apply, so `record_edit` returns `None` and G3's record for accepted and rejected applies is never written. The true pre-edit draft is the snapshot that line 243 overwrites; line 310 excludes it.
- **Gate:** no gate reads `learning/`; the planned tests call `record_edit` directly, and the "apply with no snapshot records `edited`" test contradicts the skip rule.
- **Verified:** `generation.py:179–180` (original = snapshot, edited = scene file), `229–243`.

### R3-B2. The fixed set is pinned before curation, and the control arm has two incompatible definitions [`D2`, `S4`, `T2`]

- **Step:** delivery step 1 pins the ten pairs and `control_block_sha256` before step 2 changes all 30 skills and the selector; line 183 rejects a pair unless the control hash matches; line 294 rebuilds both arms with `include=[]`, while line 185 replays stored `messages`.
- **Failure:** a rebuild from the curated corpus cannot match the pre-curation pin, so all ten pairs are invalid and G12 is `incomplete`; a replay measures the pre-curation block, not G8's current active set, so a promotion can invert once live. `finalize` omits `messages`, so no step populates the stored list. R14's before/after curation comparison has no harness subcommand.
- **Gate:** `--self-check` catches the rebuild branch but passes the replay branch; no test compares the eval block with the live curated block.
- **Decision needed:** re-pin after curation (drop the pre-curation fixed-set comparison) or keep two pins (curation comparison plus a G12 re-pin).

### R3-B3. Run records are not written at every prompt call [`S2`, `Z2`]

- **Step:** `record_run` is added only for `add_scene` (line 310), `analyze_scene` (line 312), and `analyze_chapter` (line 314). No hook exists for `web_ui.generate_one_stream` (`web_ui.py:49/63`), `import_pipeline.improve_scene` (`import_pipeline.py:158/165`), `cli.main` (`cli.py:60/71`), or chat. Line 310 says chat writes no record; line 128 says `runs.jsonl` covers `chat_prompt`.
- **Failure:** improve, CLI, and chat calls render a selector block but leave no `applied`/`excluded`/`fingerprint`, breaking G5 and R6. `add_scene(improve=False)` makes no model call, and the `skills_prompt_block` wrapper returns no selector fields for the chapter record.
- **Gate:** the G5 row names only skills tests and curation checks; no planned test asserts a run record for improve or chat.

### R3-B4. The approval schema and the loader/API contradict each other [`S3`]

- **Step:** Records (line 141) defines `{approval_id, ts, lesson_id, action, from, to, run_id, unverified}` with `from`/`to` as version ids. Line 288 has `promote` append `{lesson_id, version, to: "active", action: "promote", ...}` and the loader match `version` and `to == "active"`. `rollback` appends `{action: "rollback", version, restores: <approval_id>}`; `/api/lesson/reject` returns an `approval_id` with no writer.
- **Failure:** the Records shape breaks the loader and rollback; the line 288 shape breaks the Records schema, the `approval_id` returns, and `restores`; reject has no function or record shape. The gate-2 fixture writes an approval "in the format the loader reads", so it passes either way.
- **Gate:** no gate reads `approvals.jsonl`; the approval test does not pin the record schema.

### R3-B5. No write path for lesson evidence [`S5`]

- **Step:** G7 and the manifest require `teaching`/`anchor` lists and `holdout`; `eligibility`, `list_lessons`, and `/api/lesson` read them. `save_version(lesson_id, name, body, target, priority)` and `/api/lesson/save` take no evidence, and no evidence writer is listed.
- **Failure:** every lesson has empty evidence; fixed-set exclusions, `contaminated`, G7 independence, and the UI evidence links cannot work.
- **Gate:** no gate inspects the manifest; tests can seed a manifest directly and never exercise a production evidence write.

### R3-B6. No mechanism captures the author's preferences or promotion decision [`S6`]

- **Step:** `run` records `preferences` and `decision` (lines 183, 294); `promote` refuses a `run_id` whose run `decision != "promote"` (line 288). The only eval route is GET `/api/lesson/eval`; the UI only reads the latest run; `run` has no preference-entry step, flag, or route.
- **Failure:** no run can reach `decision: "promote"`, so the G8/G12 path always refuses and only the `unverified` override can activate a lesson, bypassing G8.
- **Gate:** no gate runs the harness; `--self-check` and the route tests do not cover decision input.

### R3-B7. `record_edit` idempotency drops project and `pre_sha256` [`Z3`]

- **Step:** line 288 keys on `(scene, decision, post_sha256)`; line 177 defines idempotency as `(pre, post, decision)`; line 156 defines scene identity as `(project, scene number, pre_sha256, post_sha256)`.
- **Failure:** two projects, or two edits with different `pre` and the same final text and decision, return the first `signal_id` and append nothing, losing the second project, `pre_text`, `plan_origin`, and `run_id`.
- **Gate:** tests cover one project and repeated identical input, not a distinct `pre`/project with the same `post_sha256`.

### R3-B8. The UI's reject-all never reaches `/api/apply_proposals` [`S5` note, promoted]

- **Step:** G3 requires a record for every explicit apply call, including reject-all. `index.html` `applyProposals()` filters accepted proposals and returns before fetch when the list is empty (`index.html:1404–1408`); `discardRecon()` only hides the panel (`1420–1423`). The plan's `index.html` bullet does not change either.
- **Failure:** reject-all and discard write no signal, so the rejected outcome G3 promises is never captured. The route's empty-accepted-list branch is unreachable from the UI.
- **Gate:** the route test covers an empty list, but no test or plan change wires the UI to call it; the UI behavior is outside pytest.

### R3-B9. G9's "pattern with a quote" has no field or rule [`Z` unassessed, promoted]

- **Step:** G9 (line 48) requires the analysis to "name at least one pattern with a quote from the chapter". The analysis schema (`analysis.py:194–198`) has `strengths`, `weaknesses`, and `improvement_plan`; `normalize_analysis` has no pattern field, and no rule defines what counts as a pattern.
- **Failure:** the harness cannot compute the G9 pass/fail for the pattern condition, so the analysis goal's ground truth is undefined and a run can pass with no named pattern.
- **Gate:** the G9 proof checks quote matches, weakness counts, plan origin, and pass/fail, but no pattern check; no test asserts it.

### R3-B10. The G12 candidate lesson cannot exist at delivery step 4 [`Z` unassessed, promoted]

- **Step:** delivery step 4 runs G12 "with one hand-written lesson mounted as a candidate"; `save_version` and the lesson store are step 5, and `read_lessons` (step 2) reads `learning/lessons/<id>/vNNNN.md` plus a manifest entry. No step creates those files at step 4.
- **Failure:** G12 cannot start as sequenced; the harness has no candidate to mount, so the kill criterion is never tested.
- **Gate:** no gate or test covers step 4; `--self-check` uses a stub, not the hand-written lesson.

### R3-B11. `skills_manifest.json` has no resolution rule, so the harness can silently use a different corpus [`Z` unassessed, promoted]

- **Step:** the manifest is a tracked root file read by `skills.py` (line 290); the harness sets `core.BASE` to a temp root (line 294) that does not include it. The plan does not say whether the manifest resolves from `core.BASE` or the module directory.
- **Failure:** a `core.BASE`-relative resolution misses the temp copy, falls back to `trigger` frontmatter and name order, and the evaluated prompts differ from the live curated selector; G8/G12 then measure a different block.
- **Gate:** no test compares the harness block with the live block for the same inputs.

## Contested

### R3-C1. `prompt_snapshot` writes the lesson fixture to an unread root [`D3`]

- **Reviewer claim:** `build()` only sets `core.BASE = tmp`; the lesson fixture under `tmp` is never read, so gate 2 pins a block with no lesson.
- **Contest:** the plan's `prompt_snapshot.py` bullet (line 326) already says "set `core.LEARNING_ROOT = tmp / "learning"`" and "assert the selector returns the fixture". The reviewer described the current `build()`, not the planned edit. The remaining import-order question is unassessed, and setting `core.LEARNING_ROOT` after import still works because the selector reads it at call time.

## Notes

1. **Analysis storage path** (line 167): analyses live in `scene_NN_meta.json` under `meta["analysis"]`, not `scene_NN_analysis.json`. A literal new file under `projects/` would fail gate 12.
2. **Header metadata** (line 4): still "revision 3" / 2026-12-13; the document is 431 lines while the scope says 1–422.
3. **Signal schema example** (line 109): shows `label`/`text`/`op: "revise"`; the reconciler uses `proposal_id`/`description`/`op` in `nullify|modify|remove|add` (`generation.py:163`).
4. **Run schema lacks `scene`** while `analyze_scene` passes it; the idempotency summary (line 177) differs from the detail (line 288).
5. **Manual `/api/save_scene`** never calls `save_snapshot`; line 177's "both pass through" is false. The comparison must use the pre-write text because `web_ui.py:744` has overwritten the file.
6. **`runs.jsonl` chat coverage**: line 128 says chat is covered; line 310 says it is not.
7. **Chapter run record** uses the string wrapper at line 94, so it has no selector fields.
8. **`add_scene`** writes a run record only in the `improve` branch.
9. **Contract generation clause** (line 383): `generation.py:326` is the improve branch; `direction + brief + genre` is `web_ui.py:49` and `cli.py:60`.
10. **`curation.json` fields**: storage comment says measured block, cap decision, fixed-set pin; `measure` writes seven other fields; chapter sizes are placed there by line 217; the pin lives in `eval/fixed_set.json`.
11. **Approval wording** (line 173): "matching approval id" vs the loader's `lesson_id`/`version`/`to`/`action` match.
12. **`contaminated` "both"** (line 288) vs G6/CUJ3's three activation paths.
13. **G11 conditional lock**: "if a lock is required" hedges a lock the rest of the design requires.
14. **"Every prompt is bounded and recorded"** overstates: the cap covers the selector block, not scene/chapter text, and chat writes no record.
15. **"Prompt size cannot fall"** is false (`save_skill`/`delete_skill`, step 2 curation); 17.3 KB reads as measured.
16. **R1 cadence**: annual size check in a per-call run record vs a 30-day comparison.
17. **"two-phase" procedure** enumerates three steps.
18. **`CHAPTER_MAX_CHARS`** is a literal, not an environment read.
19. **"If a pair's messages cannot be stored"** is undefined.
20. **`prompt_baselines.json`** has three entries; the showrunner/analysis hashes change in every entry's `prompt_hashes`, not only `default`.
21. **G1/G2 "separate commit"** has no delivery step; `check_guard_canon.py:17` is under step 1 and the G2 rename list.

## Unassessed

- Whether `prompt_snapshot.py` can set `core.LEARNING_ROOT` before `core` is imported; the gate runner may already have imported it.
- Whether gate 13b / `guarded_names.json` requires the three new `core` globals.
- Gate 2's pinned baseline entry format and update procedure; `skills_curation.md`'s classification and size estimates.
- Complete `analyze_novel` and `skills_prompt_block` inventories (no grep for reviewers); the G2 list and six-call-site count could be incomplete.
- Gate 8/facade behavior beyond the part of `check_facade.py` read; existing tests not fully read.
- Whether `llm.log_usage` resolves `kb_path("usage_log")` dynamically under the harness's temp `core.BASE`; whether the backup handles the sibling `pre-refactor/learning` path.
- Whether the harness temp copy includes every path the pipeline reads and whether import-time caching breaks G10.
- How the record's `project` field is derived (`core.project_base().name` is available, but the fallback under `_pin` may differ from `"default"`).
