# Goldfish Annotated Review Report — Round 4

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 5, lines 1–435
**Source:** `round4_consolidated_review_report.md` (design, structural, style, zoom-out)
**Status:** resolved — 7 blockers and 25 notes applied under `auto accept` (D1-A through D5-A, D6 direct fix); 0 contested.

**Resolution:** all 7 unique blockers pass the three-element test (10 reviewer instances, 3 merged). Four are design gaps with a scope choice: the fixed-set control pin after promotion (B2), promotion binding to lesson+version (B1), evidence hash semantics (B3), and `/api/chat_draft` (B4). Two are sequencing errors (B6 commit 0, B7 baseline ordering). One is a direct fix (B5 `recent_feedback` project filter). The 25 notes are mechanical.

**Applied (revision 6):** D1-A (`base_block_sha256` over the curated skills-only block; `run` asserts it and records the live `control_block_sha256`; post-promotion rerun test). D2-A (`run --version`; run result stores `lesson_id`, `version`, `candidate_sha256`; `promote` loads the run and requires lesson/version/hash match and an existing version file; mismatch tests). D3-A (evidence `sha256` matches a signal's `pre_sha256` or `post_sha256`; `save_version` validates; `eligibility` excludes on either hash; tests). D4-A (`/api/chat_draft` through `build_context_block("chat", ...)`, `ctx["block"]` into `draft_chat_prompt`, run record with `target="chat"`, `log=False` unchanged; route test and selector contract updated). D5-A ("commit 0" removed: G1/G2 land in step 1 with the tests, fixture, `check_guard_canon.py`, and test renames; G9 `patterns` schema edit moved to step 2 before the single `prompt_baselines.json` pin; line 330 and N5 corrected). D6 (`recent_feedback` filtered to the active project, with a two-project test). Notes 1–25 applied: `add_scene` wording, `prompt_baselines` field count, `record_hypothesis` step 3, apply-proposals test setup, missing-snapshot path detection, evidence validation, safe meta access + `test_edge_generation.py`, fixture-skill fallback note, `overage` in the comment and core-overage test, `chat.py` slice removed, `learning_eval.py` gate/ROOT notes, contract normative cross-reference and split sub-bullets, gate 26 row, rating `missing_scene`, manual-save wording, bootstrap citation, `REFACTOR_MAP.md` prose, `skills_curation.md` reconciliation, exact section headings, G2 rename summary/grep, "on every selector call", `Analyze Chapter`, "under 12,000", estimate qualifiers, snapshot-loss wording, line anchors. `skills_curation.md` items 2 and 5 reconciled. Revision bumped to 6 (date 2026-12-18); 455 lines.

## Decisions

### D1. Fixed-set control pin under promotion (R4-B2)

- **Option A (recommended):** `finalize` pins only the curated **base** block hash (`include=[]` with active lessons treated as absent, i.e. skills only), not the full control block. Each `run` renders the control block as today (`include=[]` with the active lessons), verifies the base block against the pin, and records the live `control_block_sha256` in the run result. A post-promotion rerun test asserts a second evaluation is valid. The freezes drift in curated skills; active lessons vary legitimately.
- **Option B:** re-pin/rebuild the fixed set after every promotion (new subcommand or repeat `finalize` with the new active set). Correct but every promotion changes the ten pairs and their stored `messages`.
- **Option C:** freeze the control arm to curated-only (exclude all active lessons in `include=[]` renders). Simple, but after the first promotion G8 compares the candidate against zero active lessons, ignoring the live set.
- **Why it is a blocker:** after the first promotion, all ten pairs fail the control hash and G8 is permanently blocked.

### D2. Promotion binding to lesson and version (R4-B1)

- **Option A (recommended):** `learning_eval.py run --lesson <id> [--version vNNNN]`; version defaults to the lesson's latest candidate version. The run result records `lesson_id`, `version`, and `candidate_sha256`. `promote` loads the run result by `run_id` and requires matching `lesson_id`, matching `version`, an existing version file, and `decision == "promote"`; `unverified` still bypasses only the run requirement. Tests cover a cross-lesson `run_id`, a cross-version `run_id`, and a missing version file.
- **Option B:** bind only by candidate content hash (`candidate_sha256`), leaving version implicit. Fewer fields, but a re-saved identical body under a new version would pass.
- **Why it is a blocker:** any promoted lesson can be activated with another lesson's passing run, and a nonexistent version can be activated.

### D3. Evidence hash semantics (R4-B3)

- **Option A (recommended):** an evidence `sha256` is any recorded author-edit hash for that signal; `save_version` validates each `{signal_id, sha256}` against an existing author signal's `pre_sha256` or `post_sha256` (a hypothesis id is rejected). `eligibility` excludes a fixed entry when any evidence hash equals either the entry's `pre_sha256` or its `post_sha256`. Tests cover exclusion by pre and by post and validation rejection.
- **Option B:** canonicalize evidence to `post_sha256` only (add `hash_field` for the missing-snapshot case) and compare only `post_sha256`. Simpler match, but an author edit whose kept text differs only in truncation or order could miss.
- **Why it is a blocker:** today `sha256` is unspecified, so the taught pair can stay eligible and count toward the 8-pair promotion score.

### D4. `/api/chat_draft` (R4-B4)

- **Option A (recommended):** route `/api/chat_draft` (`web_ui.py:441`) through `build_context_block("chat", "chat " + message + " " + draft[:500])`, pass `ctx["block"]` into `draft_chat_prompt`, and write a `record_run` with `target="chat"`, `scene=null`, and the selector fields. Keep `llm_call(..., log=False)` unchanged. Add a route test for the run record and add the route to the `web_ui.py` change list and G5.
- **Option B:** explicitly exempt draft chat in G5 and `runs.jsonl`, stating why (a paste-in draft is not manuscript text; no active chat lesson applies). No code change; add a test asserting no record and document the exemption in G5's row and the `web_ui.py` bullet.
- **Why it is a blocker:** G5 says every call records selector fields; draft chat today silently bypasses the cap, active chat lessons, and every log.

### D5. Commit-0 conflict and baseline ordering (R4-B6, R4-B7)

- **Option A (recommended):** drop the "commit 0" label. State that G1/G2 land in Delivery order **step 1** ahead of the learning loop; move the G1/G2 acceptance tests and the long-chapter fixture from step 3 to step 1; label `check_guard_canon.py` and the test renames step 1; `CHAPTER_MAX_CHARS`, the slice removal, the rename, and the guard are then all in step 1 (`core.py`, `analysis.py`, `import_pipeline.py`, `web_ui.py` G2 route, `index.html` G2 label). Move the G9 `analysis_prompt` `patterns` schema line to step 2 (`analysis.py` steps 1 and 2; harness/G9 pass stays step 3) so the single step-2 `prompt_baselines.json` commit covers both template changes; correct line 330 (only the G9 addition moves the analysis hash; the G1 slice removal does not) and N5 (single baseline commit lands after the G9 schema addition, not "both changes").
- **Option B:** keep a true "commit 0" (a G1/G2 commit before step 1). Then move `CHAPTER_MAX_CHARS` into commit 0, keep the baseline pin in step 2 (now after no unapplied template change if `patterns` also moves to step 2), and renumber every per-file label that names G1/G2 work.
- **Why it is a blocker:** commit 0 as written raises `AttributeError` before `CHAPTER_MAX_CHARS` exists, or breaks `check_guard_canon.py`; the step-2 baseline pin is invalidated by the step-3 template edit, forcing a second baseline approval.

### D6. `recent_feedback` project filter (R4-B5)

- **Direct fix:** `recent_feedback` filters rating records to `core.project_base().name` before merging legacy files by `ts`; add a two-project test. No scope choice.

## Blockers (proposed edits)

- **R4-B1:** per D2. Add `--version` to the `run` signature; add `version` and `candidate_sha256` to the run result; change `promote` to load the run result and check lesson/version/file; add mismatch tests to `test_learning.py`.
- **R4-B2:** per D1. `finalize` records `base_block_sha256` (skills only); `run` verifies it and records the live `control_block_sha256`; add a post-promotion rerun test to `test_learning.py` or `learning_eval.py --self-check`.
- **R4-B3:** per D3. Update identity (line 155), `save_version`, `eligibility`, and tests.
- **R4-B4:** per D4.
- **R4-B5:** per D6.
- **R4-B6:** per D5. Fix line 286, Delivery order steps 1/3 (lines 202, 204), `core.py` (306), `check_guard_canon.py` (340), test renames (346–349), `web_ui.py` (322), `index.html` (324), and the G1/G2 test list.
- **R4-B7:** per D5. Fix line 330, N5 (line 59), `analysis.py` (line 314), `prompt_baselines.json` (line 330), and gate 2 row (line 193) if needed.

## Notes

1. `add_scene(improve=False)`: change "makes no model call" to "makes no showrunner call and writes no record" (line 312).
2. `prompt_baselines.json` (line 330): "the other four fields" not three.
3. `record_hypothesis`: list it under the step-3 harness side only (line 290).
4. `/api/apply_proposals` 404: state that the route check is inside `apply_reconciliation` or that the route test adds scene/meta setup (line 322, `test_edge_web.py`).
5. `record_edit` missing snapshot: note that an explicit flag distinguishes a missing snapshot from an empty file.
6. Evidence validation: covered by D3; state rejection of unknown signal ids and hypothesis ids.
7. `apply_reconciliation`: use `.get` for `meta["analysis"]["plan_edited"]`; test meta without `"analysis"`.
8. Fixture skill: state that `fixture_skill.md` is unlisted and defaults to `scope: both, priority: 1`.
9. Selector: add `overage` to the line 166 return comment; add a core-overage test; align `chat_prompt`'s 8,000 slice with the selector cap.
10. `learning_eval.py`: note that gates 3 and 26 do not scan `refactor_snapshots/` and the script must keep downward imports.
11. Contracts: make the Detailed Implementation Plan authoritative; replace duplicate selector/capture restatements with cross-references; split dense `learning.py`/`learning_eval.py` paragraphs into sub-bullets.
12. Gate 26 row (line 196): name `check_headers.py`; remove the GitNexus sentence.
13. Rating schema (line 117, 120): add `"missing_scene": false`.
14. Manual save (line 179): remove "before `save_snapshot`" from the manual branch; it compares with pre-write `pre`.
15. `learning_eval.py` bootstrap: cite `prompt_snapshot.py:14–15` ROOT insert.
16. Edge counts: name no tool; note that `REFACTOR_MAP.md` §1.5 and `ARCHITECTURE.md` are prose and not gated.
17. `skills_curation.md` drift: reconcile with the plan's `"chat"` target and `[:500]` slice.
18. Section references: use the exact headings and names from `skills_curation.md`.
19. G2 rename summary/grep: include `index.html` and `check_guard_canon.py`, and include `refactor_snapshots` in the grep.
20. G5 "on every call" → "on every selector call" (line 44).
21. G2 label: `Analyze Chapter` (line 41).
22. Fixture length: say "under 12,000 characters" (line 36).
23. Drop "approximate" and "about" (lines 24, 282).
24. Replace "and it is gone at the moment it becomes useful" with the concrete loss (line 26).
25. Line anchors: say "add `import skills` at module top; replace the call at line 326"; cite `add_scene` definition at line 295 separately.

## Contested

None.

## Unassessed

Open items from `round4_consolidated_review_report.md`: G9 counted-pair floor; 100k guard vs real token budget; curated block size/cap/gate-12 count and all-30 `trigger: always`; block-size measurements; fixture/G12 file loadability; gate 12 backup and restore drill; G9 normalization/offset mapping; prior reports unread; related docs and external anchors partially unverified; gate suite not run.
