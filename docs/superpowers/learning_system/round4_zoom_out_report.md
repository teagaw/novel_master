# Round 4 — Zoom-out stage report

**Reviewer:** `egm-zoom-out` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 5, lines 1–435
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 3 blockers, 6 notes, 4 unassessed.

## Blockers

### Z1. Fixed-set control hash is invalidated by the first promoted lesson

- **Step / absent step:** `finalize` pins `control_block_sha256` from `build_context_block(..., include=[])` while no lessons are active, but the selector includes active lessons in that same block (line 169). Promotion moves an active pointer (line 290); no step recomputes or separates the pinned hash from active lesson content.
- **Failure:** After the G12 lesson wins and is promoted, the next candidate evaluation renders the control arm with the G12 lesson included. Its rendered block no longer equals the pinned hash, so every pair fails the control-hash check (line 187) and becomes invalid. Fewer than eight pairs remain, blocking every future G8 comparison.
- **Gate:** Tests and `--self-check` only exercise a fresh/no-active-lesson state; G8 verification (line 414) relies on the self-check and the G12 run before promotion. No test promotes a lesson and then runs the harness. Fix by pinning only the non-lesson base or recording the current control block per run.

### Z2. Prompt-baseline ordering cannot satisfy the single baseline commit and gate 2

- **Step / absent step:** `prompt_baselines.json` is updated in step 2 and line 330 says the analysis hash moves for both the G1 slice removal and the G9 `patterns` schema addition, but `analysis.py` labels the G9 addition as step 3, G1/G2 are "commit 0", and line 328 correctly says the short fixture means slice removal alone does not move the hash. The plan never fixes a point where both template changes exist before the single baseline update.
- **Failure:** Following the step labels, the baseline is updated in step 2 without the G9 schema line; adding `patterns` in step 3 changes the analysis prompt and stalls gate 2. Alternatively, moving `patterns` into step 2 contradicts the step-3 label and G1's commit-0 placement.
- **Gate:** `python refactor_snapshots/prompt_snapshot.py` exits 1 on mismatch, but that catches the incomplete ordering only after implementation and forces a second baseline change outside the declared one human-approved commit.

### Z3. `recent_feedback` leaks ratings across projects

- **Step / absent step:** `save_feedback` appends project-tagged rating records to one global ledger, and `recent_feedback(n=5)` is specified to merge all ledger records with legacy files without filtering by `project == core.project_base().name`. Legacy files were implicitly scoped by the active project's `scenes/` directory.
- **Failure:** Rate a scene in project A, switch to project B, and generate or improve a scene: A's ratings enter B's `feedback_constraints` prompt and feedback display, cross-contaminating projects.
- **Gate:** Planned tests use a single project/flat fixture; no cross-project test is listed, and gates do not inspect rating filtering.

## Notes

1. **`/api/apply_proposals` 404/meta load vs. existing route test.** Scenario: a route that loads meta or checks scene existence before calling the monkeypatched `apply_reconciliation` returns 404 in `test_apply_proposals_route` because the `project` fixture creates no scene 1 file or meta. Does not hold: the plan freezes only the monkeypatch, not test setup; adding scene setup to the test or placing the existence check inside real `apply_reconciliation` resolves it, but the plan should state which.
2. **`apply_reconciliation` meta without `"analysis"`.** Scenario: generated/imported scenes have meta lacking `"analysis"`, so literal `meta["analysis"]["plan_edited"]` would raise `KeyError` after state writes and escape the outer except, skipping snapshot refresh. Does not hold: the "otherwise `model`" wording implies safe `.get` access, and planned missing-snapshot/apply tests should exercise meta without analysis.
3. **Prompt fixture skill missing from root `skills_manifest.json`.** Scenario: the manifest is resolved from the repo root during `prompt_snapshot.build`, so `fixture_skill.md` is unlisted. Does not hold: curation's documented default for unlisted files is `scope: both`, `priority: 1`, and the explicit selector assertion catches failure at gate 2.
4. **Selector `overage` and chat slice.** Scenario: `build_context_block` can return more than 8,000 characters when core alone overflows, while `chat_prompt` still slices at 8,000. Does not hold: current curated core is about 3.4 KB and no test is listed for a core-overage case; adding an overage test closes the gap.
5. **`learning_eval.py` bypasses static gates.** Scenario: placing it under `refactor_snapshots/` deliberately excludes it from gate 3 and gate 26 checks. Does not hold: acceptable while it stays a standalone script that imports only downward and hashes real `projects/`; if it later imports `web_ui` or writes real project paths, no static gate catches that.
6. **Duplicated contracts / altitude.** Scenario: selector and capture contracts are restated across the selector section, Detailed Implementation Plan, and selector interface (and capture across lines 179, 312, 322), with frozen line numbers. Does not hold as a blocker: the detail is actionable, but one authoritative contract would reduce drift; the duplication already produced the line 328/330 contradiction.

## Unassessed

- **G7 eligibility hash identity:** could not determine which hash is stored in evidence `{signal_id, sha256}` or which of the fixed-set entry's `pre_sha256`/`post_sha256` is compared; a test can pass under either convention. The author should pin both and test exclusion of a lesson derived from a fixed-set pair.
- **G9 quote matching:** "Normalized text overlaps a changed span" has no normalization or offset-mapping definition, nor a precise deletion-only detector; could not verify deterministic scoring from the plan alone.
- **R2 external backup:** no repository script or document change implements copying `learning/` to sibling `pre-refactor/learning`; the restore drill is external, so the procedure and backup destination could not be verified.
- **Real provider limit:** the 100,000-character guard remains a character count, not a token bound; did not verify the configured model accepts worst-case chapters.
