# Goldfish Annotated Review Report — Round 3

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 4, lines 1–435
**Source:** `round3_consolidated_review_report.md` (design, structural, style, zoom-out)
**Status:** resolved — 11 blockers and 21 notes applied under `auto accept` (D1-A, D2-A); 1 contested with no edit.

**Resolution:** every blocker passes the three-element test. The 11 are deduped from 14 reviewer instances; one reviewer blocker is contested. D1-A and D2-A were approved, so the fixed set is pinned after curation and the analysis schema gains `patterns`. All mechanical edits are applied. Deviations from the proposed text are recorded below.

**Applied:** D1-A (fixed set built and finalized in step 3 from the curated prompt; R14 and CUJ6 changed to a before/after block measurement with author review; `finalize` stores `messages` with a `{{skills}}` slot and the control block hash is checked before spending). D2-A (`patterns: [{"name","quote"}]` added to the G9 schema and `normalize_analysis`; N5 amended; the analysis baseline hash moves). B1 (snapshot as `pre`, scene file as `post`, `missing_snapshot` support, idempotency key includes project and both hashes). B3 (run records at web UI, chat route, cli, improve, `analyze_scene`, `analyze_chapter`, and the `add_scene` improve branch; direct `build_context_block` imports because the `studio` facade stays unchanged). B4 (one approval record shape for promote/reject/rollback; `reject` writer added). B5 (`save_version` and `/api/lesson/save` accept optional evidence). B6 (`run --preferences` and the decision rule). B7 (idempotency key). B8 (UI reject-all posts an empty accepted list). B9 (patterns). B10 (G12 candidate files written directly in step 4). B11 (`skills_manifest.json` resolves from the `skills.py` directory). All 21 notes applied, including the storage path, header, proposal example, `scene` field, manual-save comparison, chat coverage, chapter run record, `add_scene` branch, contract call sites, `curation.json` fields, approval wording, all three contamination paths, G11 lock, bounded-block wording, 17.3 KB estimate, R1 cadence, three-step procedure, `CHAPTER_MAX_CHARS` literal, invalid-pair condition, three baseline entries, and commit 0. Contested D3 (`prompt_snapshot` fixture root) got no edit: the plan already sets `core.LEARNING_ROOT = tmp / "learning"` and asserts the fixture, and the selector reads it at call time.

## Decisions

### D1. Fixed-set pin timing (R3-B2)

- **Option A (recommended):** pin and finalize the ten pairs **after curation**, in step 3, from the curated prompt. The control block then equals the live curated block and G12 measures the product it ships. R14 changes from "fixed-set comparison before and after curation" to "measure the block; the author reviews the curated prompts; revert the commit if worse." One pin, one control hash, no new subcommand.
- **Option B:** keep the step 1 pin for the curation comparison, then `repin` the same pairs after curation to the curated block for G12. `finalize` stores `control_block_sha256_pre` and `messages`; `repin` updates `control_block_sha256`. R14 compares the stored pre-curation `pre.md` with the G12 control output. One extra subcommand and one extra field; the 8/10 rule stays G12-only.
- **Why it is a blocker:** as written, either all ten pairs fail the hash after step 2, or G12 measures the pre-curation block.

### D2. Analysis pattern field (R3-B9)

- **Option A (recommended):** add `patterns: [{"name": "...", "quote": "..."}]` to the analysis schema, preserve it in `normalize_analysis`, and have G9 require at least one pattern whose quote overlaps a changed span. This amends N5 to allow one schema addition; the prompt baseline is re-pinned in the same commit.
- **Option B:** define a pattern using the existing fields: a weakness whose quote overlaps a changed span, with the craft name carried in the `improvement_plan` text. No template change, but the harness can only check the quote, not a named pattern, and the requirement "names patterns" is weakly met.
- **Why it is a blocker:** G9's pass/fail is undefined today; the schema has no pattern field.

## Blockers

### R3-B1. Apply capture reads identical text and then skips itself

- **Proposed edit:**
  - `generation.py` bullet (line 310): "reads the snapshot as `pre` (the model draft) and the scene file as `post` (the kept text), then calls `record_edit` immediately before `save_snapshot`; if the snapshot is missing, `pre_sha256: null`, `pre_text: ""`, `missing_snapshot: true`."
  - `learning.py` (line 288): "returns the existing signal when `(project, scene, decision, pre_sha256, post_sha256)` matches; if `pre_sha256 == post_sha256`, returns an existing signal matching `(project, scene, decision, post_sha256)` (the retry after `save_snapshot`), otherwise appends. A distinct decision always appends."
  - Signal schema: allow `pre_sha256: null` and `missing_snapshot: true`.
  - Tests: an accepted apply and a reject-all apply each append one signal; a retry after `save_snapshot` appends nothing; a missing snapshot records a null pre hash.

### R3-B2. Fixed-set pin timing and control-arm definition

- **Proposed edit:** per D1. Also state in `learning_eval.py`: `finalize` stores `messages`; `run` builds both arms from those messages; the control hash is checked before spending; `--self-check` asserts it.

### R3-B3. Run records at every prompt call

- **Proposed edit:**
  - Add `record_run` at `web_ui.generate_one_stream` (line 49), `import_pipeline.improve_scene` (line 158), `cli.main` (line 60), `chat.chat_context` (line 155), and the improve branch of `generation.add_scene` (line 326).
  - `analyze_chapter` and the improve sites call `build_context_block` directly for `applied`/`excluded`/`fingerprint`; `skills_prompt_block` stays string-only.
  - `add_scene(improve=False)` writes no record; chat writes one with `target="chat"`.
  - Reconcile line 128 and line 310; G5's "every call" now has a writer per call site.
  - Tests: one run record for chat and improve; none for `add_scene(improve=False)`.

### R3-B4. Approval schema and loader

- **Proposed edit:** unify the record as `{approval_id, ts, lesson_id, version, action: "promote"|"reject"|"rollback", run_id, unverified}`. `promote` appends `action="promote"`, `version`; `reject` appends `action="reject"`, `version`; `rollback` appends `action="rollback"`, `version` (the target), `restores`. The loader accepts the active version when a `promote` approval for that `lesson_id`+`version` exists. Update the Records example and the three route rows. Test the three record shapes.

### R3-B5. Evidence write path

- **Proposed edit:** `save_version(..., evidence: dict | None = None)` writes `teaching`, `anchor`, and `holdout` into the manifest entry; an existing lesson keeps its evidence unless `evidence` is given; `/api/lesson/save` accepts optional `evidence`; step 7 distillation supplies it. Test that a version with evidence populates the manifest and that a fixed-set entry in `teaching` is excluded by `eligibility`.

### R3-B6. Preference and decision capture

- **Proposed edit:** `run --lesson <id> [--resume] [--preferences <file>]` prints both arms and the active set, then reads `control|treatment|tie` per pair from stdin, or from the JSON file; `--resume` reuses stored preferences. `decision` is `promote` when treatment reaches 8 of the eligible pairs, `reject` otherwise, `incomplete` under 8. `promote` accepts the run only when `decision == "promote"`. `--self-check` covers a stubbed preference and the decision math.

### R3-B7. Idempotency key

- **Proposed edit:** per R3-B1's `learning.py` rule; update the line 177 summary to the same key.

### R3-B8. UI reject-all

- **Proposed edit:** `index.html` `applyProposals()` removes the early return and posts even when `proposals` is empty; `discardRecon()` posts an empty accepted list (or is replaced by a "Reject all" control). The route's `decision="rejected"` branch becomes reachable. Add a route test for the empty list; note the UI change is manual.

### R3-B9. G9 pattern

- **Proposed edit:** per D2.

### R3-B10. G12 candidate at step 4

- **Proposed edit:** delivery step 4 says the author writes `learning/lessons/g12/v0001.md` and its `manifest.json` entry directly, in the format `read_lessons` reads; `include` loads a candidate without an approval. The step 5 helpers are not required for G12.

### R3-B11. `skills_manifest.json` resolution

- **Proposed edit:** `skills.py` resolves the manifest from `Path(__file__).resolve().parent / "skills_manifest.json"`, independent of `core.BASE`, so the harness temp root uses the same corpus. Add a test that the harness block equals the live block for the same inputs.

## Notes

1. Analysis storage: line 167 becomes `scene_NN_meta.json` under `meta["analysis"]`.
2. Header: revision 4, date 2026-12-16.
3. Signal example: use `proposal_id`, `description`, `op` values from the reconciler.
4. Run schema: add `"scene": 7`; align the idempotency summary.
5. Manual save: line 177 says the audit branch passes through `save_snapshot`; the manual branch compares the saved text with the pre-write text.
6. Chat: line 128 and line 310 agree after R3-B3.
7. Chapter record: use the builder for selector fields.
8. `add_scene`: record only in the improve branch.
9. Contract: "web UI and cli `direction + brief + genre`; generation improve and import-pipeline improve `improve_dir + text[:500]`."
10. `curation.json`: define the fields; move the fixed-set pin to `eval/fixed_set.json`; add `cap`, `core_chars`, `largest_chapter_chars`.
11. Approval wording: "matching approval record".
12. `contaminated`: "all three activation paths".
13. G11: "A single `LEARNING_LOCK = EVENT_LOG_LOCK` in `core.py`."
14. "Each skill/lesson block is capped at 8,000 characters and recorded"; drop "every prompt is bounded".
15. "No cap, eviction, or per-call record exists under current rules"; 17.3 KB is approximate.
16. R1: one 30-day check; remove the annual run-record check.
17. "Three-step" procedure.
18. `CHAPTER_MAX_CHARS` is a literal; only `LEARNING_ROOT` reads the environment.
19. Define when a pair's messages cannot be stored (provider rejection of the stored list).
20. `prompt_baselines.json`: the showrunner and analysis hashes change in every entry's `prompt_hashes`.
21. G1/G2: name the separate commit "commit 0"; `check_guard_canon.py:17` is step 1 and part of the G2 rename list.

## Contested

- **R3-C1 (`prompt_snapshot` fixture root):** the plan already sets `core.LEARNING_ROOT = tmp / "learning"` and asserts the selector returns the fixture (line 326). The reviewer described the current `build()`. No edit; the import-order question stays unassessed.

## Unassessed

The five open items from `round3_consolidated_review_report.md` remain: `core` import order in `prompt_snapshot`; gate 13b/guarded-name completeness; gate 2 baseline format; full `analyze_novel`/`skills_prompt_block` inventories; gate 8/facade and unread tests; `llm.log_usage` under the temp `core.BASE`; harness temp-copy completeness; `project` field derivation.
