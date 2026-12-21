# Round 5 — Structural stage report

**Reviewer:** `egm-structural` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 6, lines 1–455
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 3 blockers, 3 notes, 2 unassessed.

## Blockers

### S1. Manual saves with no snapshot file lose their known pre-edit text

- **Step:** `/api/save_scene` passes the pre-write scene text as `pre` (lines 179, 341), while `record_edit` unconditionally treats an absent `scene_NN_snapshot.md` as a missing snapshot and records `pre_sha256: null`, `pre_text: ""`, and `missing_snapshot: true` (line 294). No source condition is specified.
- **Failure:** On a scene without a snapshot file, a manual save that changes the file calls `record_edit`, which discards the supplied `pre` text and hash. The ledger misses the actual pre-edit text/hash required by G3/CUJ 2 and cannot join earlier runs; applying the generic rule instead of trusting `pre` is also required for the missing-snapshot apply case. The rule must be scoped to reconciliation or given an explicit flag.
- **Gate:** The `test_edge_web.py` save-capture additions specify only decision and `plan_origin` (line 368), while `test_learning.py` separately locks the missing-snapshot null branch (line 305). Pytest can therefore pass while manual saves silently record null pre data.

### S2. The harness cannot render the skills-only base block once any lesson is active

- **Step:** The selector contract exposes only `target`, `text`, and `include`, and explicitly says `include=[]` still renders active lessons (lines 169, 405, 407). Yet `finalize` and `run` require a skills-only block with active lessons treated as absent to compare against `base_block_sha256` (lines 185–187, 310–311). No parameter or temporary-root procedure is specified for that rendering.
- **Failure:** After the first lesson is promoted, a later G8 run evaluates `include=[]` (which includes the active lesson); the computed block no longer equals the pinned skills-only hash. The harness either marks the fixed set invalid/refuses to spend, or silently omits the base-hash assertion.
- **Gate:** Gate 2 does not execute the harness, and `--self-check` can pass before any lesson is active. The planned post-promotion rerun test (lines 305, 434) would catch it only if implemented with an active lesson.

### S3. Delivery step 2 depends on `record_run`, which is scheduled for step 3

- **Step:** `learning.py` adds `record_run` in step 3 (line 292), while `cli.py` is changed in step 2 to write a run record after the model call (line 339), and `test_edge_cli.py` covers that behavior in step 2 (line 374). The delivery order places step 2 before step 3 (lines 202–204).
- **Failure:** At the step-2 commit, a successful CLI model call reaches `learning.record_run`, which does not yet exist, raising `AttributeError` and preventing the step from being green.
- **Gate:** The pytest gate catches this immediately when `test_edge_cli.py` runs; either the run-record logging and test must move to step 3, or `record_run` must land in step 2.

## Notes

1. **`prompt_baselines.json` field count (line 349).** Each `prompt_hashes` object has five fields, and two (`showrunner_prompt`, `analysis_prompt`) are changing, so three fields remain unchanged, not four. Separately, `prompt_snapshot.py` computes and checks only the entry selected by the current `extensions.json` hash; the plan's requirement to update all three entries needs an explicit computation procedure (or a fixture script), because gate 2 will not detect stale hashes in the dormant `point_of_view`/`clarify_pov` entries while the current extension hash selects `default`.
2. **Pre-curation measurement schema (line 308 vs. lines 202, 327).** Step 1 records `learning/curation.json`, but `measure` lists selector-only fields (`applied`, `excluded`, `cap`, `core_chars`) while `build_context_block` is not added until step 2. Measuring the existing uncapped `skills_prompt_block` first may be sufficient, but the plan should specify that step-1 behavior; no gate verifies the recorded values are genuinely pre-curation.
3. **Unlisted fixture skill fallback (lines 327, 347).** Line 327 states fallback defaults only when `skills_manifest.json` itself is absent, whereas line 347 relies on a per-file default for `fixture_skill.md` being unlisted in an existing repository manifest. The intended behavior is stated at line 347 and prompt-snapshot would fail if it were not implemented, so not a blocker, but the loader wording should say "missing manifest or unlisted skill."

## Unassessed

- Did not execute the gates or implement/prototype the proposed harness, so runtime ordering and fixture interactions beyond the static issues above remain unverified.
- Did not validate the trigger tables or classifications in `skills_curation.md`; checked how the design plan relies on them, not that document's contents.
