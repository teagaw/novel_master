# Round 3 — Zoom Out stage report

**Reviewer:** `egm-zoom-out` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 4, lines 1–422
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 3 blockers, 4 notes, 5 unassessed.

## Blockers

### Z1. Apply capture contradicts G3

- **Step:** line 310 reads the scene file as `pre` "(not the snapshot)" and `post`, then calls `record_edit`; line 288 skips when `pre_sha256 == post_sha256` and no signal exists.
- **Failure:** `apply_reconciliation` (`generation.py:229–243`) never edits scene text; `events.apply_proposals` writes event records and `rebuild_state_from_events` writes state. `post` equals `pre`, so a fresh `/api/apply_proposals` (including reject-all) writes no record, and the snapshot at line 243 still overwrites the model draft.
- **Gate:** the G3 row lists only append/idempotency, save-capture, and second-rating; the apply test would catch it only if written to assert a record, and reject-all is untested.

### Z2. Run records are not placed at every prompt call

- **Step:** `record_run` is added only for `add_scene`, `analyze_scene`, and `analyze_chapter`; `import_pipeline.improve_scene` renders the selector at `import_pipeline.py:158` and calls the model at 165–170 with no record; chat adds none, and line 310 says chat writes no record; `add_scene` is described as always writing a record although it only renders a prompt when `improve=True`.
- **Failure:** an `/api/improve_scene` or chat call runs with a selector block but leaves no fingerprint/applied/excluded record, breaking G5 and R6 attribution.
- **Gate:** the G5 row names only skills tests and curation checks; no planned test asserts a run record for improve or chat.

### Z3. `record_edit` idempotency drops project and `pre_sha256`

- **Step:** line 288 keys on `(scene, decision, post_sha256)`; line 177 defines idempotency as `(pre, post, decision)`; line 156 defines scene identity as `(project, scene number, pre_sha256, post_sha256)`.
- **Failure:** two projects, or two edits with different `pre` and the same final text and decision, return the first `signal_id` and append nothing, losing the second project, `pre_text`, `plan_origin`, and `run_id`.
- **Gate:** the planned tests cover one project and repeated identical input, not a distinct `pre`/project with the same `post_sha256`.

## Notes

1. The manual `/api/save_scene` branch writes no `save_snapshot`; the "differs from the file" comparison must use the pre-write text because `web_ui.py:744` has already overwritten the file.
2. Chat's 8,000 slice can cut a core-overage block; unlikely with the ~3.4 KB curated core.
3. The approval Records shape (`from`/`to` version strings, no `version`) is rejected by the loader's `version`/`to == "active"` match; unify the shape.
4. `load_analysis`'s fingerprint check with the retained empty-block bypass is low risk; the bypass belongs to `analyze_scene`.

## Unassessed

- Where `skills_manifest.json` is resolved from (`core.BASE` vs the module directory). If `core.BASE`-relative, the G10 temp root omits it and the selector falls back, so evaluated prompts differ from live.
- Whether `analyze_chapter` obtains `applied`/`excluded`/`fingerprint`; line 314 says to pass `target="analyze"` but `skills_prompt_block` returns only a string.
- How the record's `project` field is derived when `learning.py` imports only `core`.
- How G9 determines that analysis "names at least one pattern with a quote"; the analysis schema has no pattern field.
- What creates the hand-written G12 candidate lesson and manifest entry at step 4, before `save_version` (step 5) and the lesson store (step 6).
