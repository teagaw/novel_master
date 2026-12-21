# Goldfish Annotated Review Report — Round 5

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 6, lines 1–455
**Source:** `round5_consolidated_review_report.md` (design, structural, style, zoom-out)
**Status:** resolved — 12 blockers and 20 notes applied under `auto accept` (D1-A through D12-A; 16 notes edited, 4 considered with no change); 0 contested.

**Resolution:** all 12 unique blockers pass the three-element test (17 reviewer instances; 5 merged). Six are design gaps with a scope choice: the base-block render (B6), apply capture placement (B2), manual-save pre text (B5), active-lesson metadata (B9), holdout validation (B10), and the unbounded scene path (B11). Three are contract gaps with a direct shape: `draft_chat_prompt` (B1), `chat_context` keys (B3), and partial-reject payloads (B8). Three are sequencing or scheduling errors: `record_run` in step 3 (B7), the G9 weakness-cap test (B4), and the CUJ6 revert procedure (B12). The 20 notes are mechanical except notes 16–20, which state why the scenario does not hold.

## Decisions

### D1. `draft_chat_prompt` block parameter (R5-B1)

- **Option A (recommended):** change the signature to `draft_chat_prompt(draft, analysis, history, message, skills_block="")`; append `"\n\nSKILLS:\n" + skills_block` to the system message when non-empty, after the analysis section and before `DRAFT`. `web_ui.py:467` passes `ctx["block"]`. Add a `test_edge_chat.py` test that the block appears and that the four-argument call is unchanged; update the `test_edge_web.py:893` four-parameter fake to accept the fifth argument. Add `chat.py` to the changed-file plan for `draft_chat_prompt`, not only `chat_context` and the slice removal.
- **Option B:** pass the block through the existing `analysis` dict. Rejected: it conflates analysis with skills and changes the stored analysis shape.
- **Why it is a blocker:** the planned five-argument call raises `TypeError` in every `/api/chat_draft` request; keeping the four-argument call silently omits the block while the run record still claims the selector fields.

### D2. Apply capture placement (R5-B2)

- **Option A (recommended):** in `apply_reconciliation`, after the state write and before the meta/snapshot block, capture whenever `scene is not None` and the scene file exists: read `post` from the scene file and `pre` from the snapshot when it exists, otherwise `None`; read `plan_edited`/`plan_origin` from the meta in its own `try` and default to `model`; wrap only `learning.record_edit` in its own `try/except` that writes to stderr. The existing broad `try` continues to cover only the meta and snapshot writes. Add a bad-meta apply test that asserts one signal with `plan_origin: model`, and a missing-snapshot apply test that asserts `missing_snapshot: true`.
- **Option B:** keep the call inside the existing `try` and pre-read the meta before it. Rejected: a malformed meta still skips the capture, and the guard duplicates the meta read.
- **Why it is a blocker:** a corrupt meta is swallowed at `generation.py:244` after state and proposals are written, so the apply succeeds with no signal; the existing `test_apply_reconciliation_bad_meta_is_swallowed` proves the path.

### D3. `chat_context` selector keys (R5-B3)

- **Option A (recommended):** pin four top-level keys: `skills` (the block), `applied`, `excluded`, and `fingerprint`. `/api/chat` reads them with `.get("applied", [])`, `.get("excluded", [])`, and `.get("fingerprint", "")`; update the four partial `studio.chat_context` stubs in `test_edge_web.py` and assert the key shape in `test_edge_chat.py`. The route test covers a context with the fields and a context without them.
- **Option B:** nest the selector fields under `ctx["selector"]`. Rejected: more churn in the route and tests for no benefit.
- **Why it is a blocker:** the plan does not pin the shape, and subscripting the keys would 500 every existing `/api/chat` test that uses a partial stub.

### D4. G9 weakness-cap test (R5-B4)

- **Direct fix:** add to `test_edge_analysis.py` a `normalize_analysis` test with seven weaknesses that asserts exactly five survive and `patterns` is preserved; cite it in the G9 verification row and the `test_edge_analysis.py` bullet. No scope choice.
- **Why it is a blocker:** G9 claims the cap is verified, but no scheduled test exercises it; a regression in the truncation passes every listed test.

### D5. Manual-save pre text (R5-B5)

- **Option A (recommended):** `record_edit(..., pre_text: str | None)`. `None` means no pre-edit text is known and records `pre_sha256: null`, `pre_text: ""`, `missing_snapshot: true`; any supplied string, including `""`, is hashed and stored. `/api/save_scene` always passes the pre-write text it read; `apply_reconciliation` passes the snapshot text or `None` when the snapshot is absent. Tests cover a manual save on a scene with no snapshot and an apply with no snapshot.
- **Option B:** add a `missing_snapshot: bool` parameter and let callers decide. Rejected: two sources of truth for the same fact.
- **Why it is a blocker:** the current wording makes `record_edit` infer a missing snapshot from the path for every caller, discarding the pre text the manual save already knows.

### D6. Skills-only base block (R5-B6)

- **Option A (recommended):** add `active_lessons: bool = True` to `build_context_block`. `finalize` computes each pair's `base_block_sha256` with `active_lessons=False` and that pair's pre text; `run` recomputes the same block per pair and asserts it before spending. The two arms keep `active_lessons=True`: control `include=[]`, treatment `include=["<id>@v<NNNN>"]`. An `include` entry for a lesson that is active replaces that lesson's active version in the render, so the arms never contain two versions of one lesson. Update the selector contract and add a `test_edge_skills.py` test for the base render and the replacement rule.
- **Option B:** a separate `build_base_block(target, text)` helper. Equivalent, but a second public entry point for one flag.
- **Why it is a blocker:** `include=[]` still renders active lessons, so after the first promotion the control block can never equal the pinned skills-only hash; the planned post-promotion rerun test fails by construction.

### D7. `record_run` delivery step (R5-B7)

- **Direct fix:** move `record_run` from the step-3 bullet to the step-2 bullet in `learning.py`; `record_hypothesis` stays in step 3. Step 2 call sites (`cli.py`, `web_ui.py`, `/api/chat`) then have their function at the step-2 commit. No scope choice.
- **Why it is a blocker:** step 2 runs before step 3, so the step-2 CLI call reaches a missing function and raises `AttributeError`.

### D8. Partial-reject payload (R5-B8)

- **Option A (recommended):** `applyProposals()` removes `.filter(p=>p.accepted)` and the early return, and posts every proposal with its `accepted` flag. `apply_reconciliation` already filters accepted proposals at `generation.py:229`, so application is unchanged while the signal stores the full set verbatim. Add a test that posts three proposals with one rejected, asserts `applied == 2`, and asserts the signal's `proposals` has three entries with one `accepted: false`.
- **Option B:** post the accepted list plus a separate `all_proposals` field. Rejected: a second payload path for one record.
- **Why it is a blocker:** with the filter in place, a partial rejection loses the rejected proposal before the server can store it, and the `"accepted": false` schema case never occurs.

### D9. Active-lesson metadata (R5-B9)

- **Option A (recommended):** `save_version` on an active lesson accepts only the live `target` and `priority` and leaves `evidence` unchanged; a differing value is refused with `active_lesson_metadata_locked` (400 at `/api/lesson/save`). The version body is still written; a non-contaminated save then calls `promote`, and a contaminated save writes the version with the pointer and metadata unchanged. An inactive lesson keeps the current update behavior. Add tests for the refusal, for a contaminated save that leaves the manifest entry byte-identical, and for an inactive metadata edit.
- **Option B:** stage the new metadata in the version and apply it on promotion. More schema and a second metadata owner.
- **Why it is a blocker:** saving a contaminated active lesson changes the manifest fields the selector reads and the evidence that drives contamination, changing the live prompt set with no approval or pointer move.

### D10. `holdout` validation (R5-B10)

- **Option A (recommended):** validate `teaching` and `anchor` entries against author signals as today; validate each `holdout` entry as an id present in `fixed_set.json`. An unknown signal id, hypothesis id, or holdout id is refused. `eligibility` continues to read only `teaching` and `anchor`; holdout ids are never evidence. Add a save test for an unknown holdout id and a G7 verification line.
- **Option B:** remove `holdout` from the v1 schema. Loses the explicit disjoint-test list; the fixed set already serves the same role.
- **Why it is a blocker:** the literal “each evidence entry” rule refuses every valid holdout list, or leaves holdout ids unvalidated and unused.

### D11. Scene analysis bound (R5-B11)

- **Option A (recommended):** after reading the scene in `analyze_scene`, return `{"error": "scene_too_long", "limit": core.CHAPTER_MAX_CHARS, "input_chars": len(scene_text), "scene": n}` before the selector or model call when the text exceeds the guard. The route already surfaces an error dict. Add a boundary test at 100,000 and 100,001 characters in `test_edge_analysis.py` and cite it in G1.
- **Option B:** reuse `chapter_too_long`. Rejected: the caller cannot tell a scene from a chapter.
- **Why it is a blocker:** removing `[:12000]` leaves `/api/analyze_scene` unbounded up to the 2 MB body cap, reversing the truncation protection while only the chapter path gets a guard.

### D12. CUJ6 backup and revert (R5-B12)

- **Option A (recommended):** rewrite the procedure as: (1) after the skill edits, compute the new `(sha256, count)` and update the literal; (2) copy the curated `projects/` to the external backup; (3) run the gates on the clean tree; (4) commit the skills and the literal. If the curated set is worse, revert the commit (git restores the skills and the literal) and re-copy the reverted `projects/` to the external backup, because the backup is outside version control. The backup is never copied before the skill edits.
- **Option B:** keep the copy first and add a post-revert refresh. The first copy is then dead work and the gate-12 failure window stays.
- **Why it is a blocker:** the current step 1 copies pre-curation projects, so gate 12 cannot pass after the curation commit, and a revert leaves the curated backup in place.

## Blockers (applied edits)

- **R5-B1:** per D1. `chat.py` signature, insertion point, call site, and tests; `web_ui.py:467`; `test_edge_web.py:893` fake; N5 wording.
- **R5-B2:** per D2. `generation.py` capture placement, bad-meta and missing-snapshot tests.
- **R5-B3:** per D3. `chat.py` keys, `/api/chat` defaults, stubs, tests.
- **R5-B4:** per D4. `test_edge_analysis.py` weakness-cap test and G9 row.
- **R5-B5:** per D5. `record_edit` pre semantics, manual-save and apply tests.
- **R5-B6:** per D6. Selector signature, `finalize`/`run` base render, include replacement, tests.
- **R5-B7:** per D7. `record_run` moved to step 2.
- **R5-B8:** per D8. `index.html` filter and early return, partial-reject test.
- **R5-B9:** per D9. `save_version` active metadata lock, route 400, tests.
- **R5-B10:** per D10. Holdout validation, unknown-id test, G7 row.
- **R5-B11:** per D11. `analyze_scene` guard, boundary test, G1 row.
- **R5-B12:** per D12. CUJ6 procedure and revert.

## Notes

1. **Stale module prose (applied):** `skills.py:3` docstring and the `REFACTOR_MAP.md` §1.6 `__file__`/`BASE` prose now name `learning` and `LEARNING_ROOT`.
2. **`REFACTOR_MAP.md` line 355 wording (applied):** “`learning` is added at `0`; `core` stays at `-1`; every other existing module keeps its number.”
3. **`prompt_baselines.json` field count (applied):** two hashes change, so the other **three** fields are unchanged; all three entries get an explicit render procedure using their `extension_keys`.
4. **`guarded_names.json` `patch_sites` (applied):** `LEARNING_ROOT` is `2` (`conftest.py` autouse fixture and `prompt_snapshot.build`); the other two stay `0`.
5. **Lesson render format (applied):** lessons render as `"\n--- Lesson: " + name + " (" + version + ") ---\n" + body`, joined like skills; the step-2 fixture pins it.
6. **Manual-branch `plan_origin` (applied):** `author` when the loaded meta has `plan_edited: true`, otherwise `model`.
7. **`prompt_snapshot.build` double run (applied):** fixture writes use `atomic_write`; the double build remains the determinism check.
8. **Empty-block asymmetry (applied):** the bypass remains for the empty-corpus test; with the curated core the block is never empty in production.
9. **Pre-curation measurement (applied):** step 1 `measure` uses the existing `skills_prompt_block` and fills `chars`, `approx_tokens`, `block_sha256`, `context`, and `largest_chapter_chars`; the selector fields are filled by the step-2 re-run.
10. **Fallback wording (applied):** “missing manifest or unlisted skill” in both places.
11. **Absent `skills_sig` (applied):** an absent key is legacy alongside a prefixless value.
12. **Vacuous legacy test (applied):** the legacy cache test writes a skill file so the fingerprint comparison runs.
13. **One-skill corpus pin (applied):** the snapshot pins the render format; multi-skill order, priority, and triggers stay covered by `test_edge_skills.py`.
14. **`recent_feedback` wording (applied):** “renders the last `n` records.”
15. **`/api/feedback` null rating (applied):** the test assertion changes from `rating == 0` to `rating is None`.
16. **`promote` trusts the recorded decision (considered, no change):** `learning/` is author-owned local state, eligibility is recomputed, and `unverified` is explicit.
17. **Legacy `skills_sig` never stale (considered, no change):** deliberate compatibility for pre-upgrade caches.
18. **Reject-all rewrites the allowlisted `state.json` (considered, no change):** the rebuild is deterministic from the unchanged event log, and apply writes are authoring covered by the re-baseline procedure; the new partial-reject test asserts the signal content.
19. **`reconcile_scene` no-change snapshot refresh (considered, no change):** proposal generation, not an explicit apply or manual save, so G3 does not cover it.
20. **`/api/save_scene` writes before the audit (considered, no change):** pre-existing route failure behavior outside the successful paths this design changes.

## Application notes

- `base_context` is stored per fixed-set entry so the base block and both arm slots are rendered from the selector text that produced the draft, not from the draft text (lines 188, 311–312).
- `read_lessons` gains `active_lessons` so the selector omits active lessons without a second reader (line 292).
- Call-site imports (`generation.py`, `analysis.py`, `import_pipeline.py`, `scenes.py`, `cli.py`) and the fixture lesson's `target: both` are stated.
- `skills_curation.md` items 3–5 are reconciled to `build_context_block`, draft chat, and the post-revert backup copy.

## Contested

None.

## Unassessed

Open items carried from `round5_consolidated_review_report.md`: runtime correctness of the not-yet-written `learning.py` and `learning_eval.py`; whether the 30-file classification and triggers match `projects/default/skills/`; gate 12's refreshed checksum and the external backup state; the `index.html` lesson panel; G9 normalization/overlap scoring; multi-project lesson scope; `unverified` approval semantics; the harness temp-tree layout; whether 100,000 characters fits the configured model context; provider behavior on an oversized prompt; other shipped meta files without `skills_sig`; legacy `scene_NN_feedback.json` readers; and whether the harness temp root copies the active project's `kb/styles`.
