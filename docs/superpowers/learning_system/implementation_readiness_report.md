# Goldfish Review Report — Stage 9 (Implementation Readiness)

**Target:** `C:\Users\QQQ\Desktop\novel_master\docs\superpowers\learning_system\design_draft.md` (lines 283–414)
**Mode:** REVIEW
**Date:** 2026-12-15
**Reviewers:** `egm-implementation-readiness` (completed), `egm-codebase-details` (completed), `egm-style` (completed)
**Standard:** `implementation-readiness-standard.md` (readiness and codebase-details; style ran with no standard)

**Delivery note:** the first dispatch of all three reviewers ended with a provider usage error and produced no review. Each was dispatched again once in a fresh session and completed. No reviewer is recorded as not run.

**Verdict:** not clean. The plan names the file set and most line anchors correctly, but it cannot be executed on the first attempt without design decisions, several paths write no data or break existing tests, and the selector and harness contracts are incomplete. There are 23 blockers, 16 notes, and 5 unassessed. The reviewers' Major/Nit labels are raw input; every finding below is reclassified through the AGENTS.md three-element test: a specific step (or a missing step), a concrete failure path, and the gate that catches it or the reason it does not.

## Blockers

### B1. The run and hypothesis logs have no writer

- **Step:** `learning.py` (step 5) defines `record_run` and `record_hypothesis`; no changed-file bullet calls either. The harness `run` (step 3) writes only `learning/eval/runs/<run_id>.json`.
- **Failure path:** `runs.jsonl` and `hypotheses.jsonl` stay empty. G1's "run record records input chars and hash" never exists, `record_edit`'s `run_id` joins have no run row, and G9's hypotheses have no store. The run record's `arm` value for a live (non-A/B) call is undefined.
- **Gate:** `test_learning.py` can unit-test both functions directly and pass with no caller; the G1 proof row names only the long-fixture prompt test and the import guard test; no listed test reads either log.
- **Fix:** name the call sites (`analyze_scene`, `analyze_chapter`, the showrunner paths, `chat`), the fields each supplies (`target`, `input_chars`, `input_sha256`, `output_sha256`, `arm="live"`, selector `applied`/`excluded`/`fingerprint`), and the hypothesis writer (move it to step 3 and call it from harness `analyze`, or drop it). Add one test per log.
- **Sources:** readiness 1; codebase 2.

### B2. The selector's input contract is missing

- **Step:** `skills.py:303` and the interface at lines 371–375; call sites `analysis.py:375`, `import_pipeline.py:94/158`, `generation.py:326`, `chat.py:155`, `cli.py:60`.
- **Failure path:** the current loader matches the whole `trigger` string (`skills.py:48–52`); curated triggers are comma-separated lists (`skills_curation.md:31`), so all 18 triggered skills stay inert unless the loader splits them. The plan keeps the `[:500]` text slices, so level-based and full-chapter cues never fire. `target="chat"` has no mapping to the only scope values (`write|analyze|both`; curation maps chat to `analyze`). The lesson `target` field (`"scene"` in the manifest) is never mapped to a selector target or filtered. `include` has no entry syntax. Core overage is said to be "flagged", but the return dict has no field for it. An implementer invents every rule and the tests encode the guesses.
- **Gate:** existing trigger tests use short fixtures and pin the old substring behavior; no "trigger fires" test is listed; `prompt_snapshot` uses one static skill.
- **Fix:** state the split/case-insensitive match rule, the exact text argument for each of the six call sites, the target-to-scope matrix, the lesson-target domain and filter, the `include` format (`id@vNNNN`), and the overage field. Add the one-fires/one-does-not test from `skills_curation.md` §Rollout.
- **Sources:** readiness 2; codebase 3, 4, 5; style 2.

### B3. The harness cannot produce a valid fixed set or a valid A/B arm

- **Step:** `refactor_snapshots/learning_eval.py:293`; G8 and G12 proof rows.
- **Failure path:** `pin` generates the ten drafts, writes `pre.md`, and records hashes in one pass — before the author edits `post.md`, so `post_sha256` is wrong or missing. `control_fingerprint` is pinned at step 1, before `build_context_block` exists; `skills_prompt_block` returns only a string, so the applied-id list is invented, and a bare block hash never matches the selector's `"sha256:..."` value, invalidating every pair after the author has edited ten of them. The treatment arm's insertion point is undefined, so it either omits the candidate or changes more than the candidate. The run record has no `lesson_id`, so `/api/lesson/eval` cannot filter.
- **Gate:** the harness has no test; gate 3 does not scan `refactor_snapshots/`; G8's proof only requires a record to exist, which a run where both arms use the same block satisfies.
- **Fix:** split `pin` into generate and finalize (record only when all post files exist and `pre != post`); define the step-1 fingerprint computation; define arm construction (store the rendered block or the prompt inputs, not only messages); publish the run and curation schemas including `lesson_id`, `decision`, `eligible_count`, and `pairs`; add a mocked-`llm_call` harness test that asserts the fingerprint match and candidate presence.
- **Sources:** readiness 3; codebase 10; style 8.

### B4. The lesson lifecycle is underspecified and `promote` does not enforce G8

- **Step:** `learning.py:289` (`promote`, `eligibility`), routes 383–385, `/api/lesson/save`.
- **Failure path:** `promote` refuses only contamination. It does not check `run_id`, the run's decision, or the 8-of-10 threshold, so a losing run or no run can activate a lesson. `eligibility` has no caller and no return shape. The loader's "matching approval id" has no match key, so an unapproved version can activate. `rollback` flips to any version with no existence or approval check; the loader then refuses it and the lesson disappears. `/api/lesson/save` auto-promotes an active lesson with no `run_id` or `unverified`, bypassing the override rule. A new-lesson save (`lesson_id=None`) has no id, collision, or starting-version rule.
- **Gate:** no threshold-refusal test is listed; the approval test encodes whichever key the implementer picks; the rollback test only flips a known approved version.
- **Fix:** make `promote` the single enforcement point: with a `run_id`, load the run and require decision `promote` and at least 8 eligible pairs unless `unverified=True`; with no `run_id`, require `unverified=True` and record it. Define `eligibility` as `{eligible, excluded, count}` and have `promote` load `fixed_set.json` and call it. State the approval key (`lesson_id`, `to == active`, `action == promote`). Validate `rollback`. Define the new-lesson id, version format, and target/priority update rules. Add a refusal test for each path.
- **Sources:** readiness 4, 7, 8; codebase 6; style 1.

### B5. `learning/skills.json` has no producer and the curation commit omits the frontmatter edits

- **Step:** `design_draft.md:295`, `303`, `327`; the step 2 curation commit.
- **Failure path:** the plan says `skills.json` "is written by step 2", but nothing writes it: `learning.py`'s step-2 side only reads, `skills.py` only reads, `prompt_snapshot.py` writes its own fixture, and `learning/` is git-ignored. Without it the fallback supplies trigger and name order but no scope or priority, so target filtering and priority never apply. Separately, the plan says "body edits and merges only", but `skills_curation.md:56` requires `active: false` on 7 merged files and line 72 requires comma triggers on 18. Without those frontmatter edits all 30 files stay `trigger: always` and the 7 retired skills stay active.
- **Gate:** gate 12 refreshes the checksum regardless of content; gate 9/11 go green after the commit; `prompt_snapshot` uses a static skill; `test_edge_skills` uses fixtures.
- **Fix:** name the writer and the tracked source for `skills.json` (hand-authored in the curation commit or produced by `measure`), adopt the curation defaults (`scope: both`, `priority: 1`), and change the edit description to "frontmatter and body edits, no deletions".
- **Sources:** codebase 1, 4; style 3, 4.

### B6. `load_analysis` would mark every analysis stale and break existing tests

- **Step:** `analysis.py:309` (step 3).
- **Failure path:** `analyze_scene` fingerprints `scene_text[:500]` and stores it in `skills_sig` (`analysis.py:375–376`). The plan says `load_analysis` uses "the current scene text" and marks a missing scene file `stale`. Full text never matches the cached fingerprint, so every analysis is stale. The missing-file rule contradicts `test_load_analysis_current_signature_returns_as_is` (no scene file, exact dict expected) and changes the stale-signature test. Old cache records without `skills_sig` pass only through the empty-block bypass at `analysis.py:383`, which the plan does not state.
- **Gate:** pytest catches the break, but the plan does not list these tests, so the implementer hits failures it did not cause knowingly.
- **Fix:** state `scene_text[:500]`, `target="analyze"`, the `"sha256:"` prefix rule for legacy `skills_sig`, the retained empty-block bypass, and the missing-scene-file behavior that keeps the current tests green. Add the test updates to the inventory.
- **Sources:** codebase 3; readiness 8, 9.

### B7. `apply_reconciliation`'s `capture` has two owners and breaks the existing route test

- **Step:** `generation.py:307` versus `web_ui.py:317`.
- **Failure path:** generation says it computes `decision` and `plan_origin` from the loaded meta; web_ui says it computes both and passes `capture`. No schema, owner, or field list exists. The existing route test monkeypatches `studio.apply_reconciliation` with `lambda proposals, scene=None, downstream_entities=None` (`test_edge_web.py:791–793`), so passing `capture` raises `TypeError`.
- **Gate:** pytest catches the lambda, but the ownership ambiguity is not caught; two implementations diverge and the plan's new capture test encodes one of them.
- **Fix:** define `capture` as a typed dict, state which layer computes each field, and list the existing route-test update in the file inventory.
- **Sources:** codebase 5.

### B8. `plan_origin: "fallback"` is erased

- **Step:** `analysis.py:309` (`normalize_analysis`), `generation.py:307`.
- **Failure path:** `normalize_analysis` records `model` or `fallback`; `apply_reconciliation` sets `author` when edited, otherwise `model`. A fallback plan is therefore recorded as `model`, so G9's explicit exclusion of `plan_origin: "fallback"` cannot work and the signal's provenance is wrong.
- **Gate:** no fallback test; the G9 analyze pass counts a fallback plan it should exclude.
- **Fix:** read the stored `plan_origin` and preserve `fallback` when the author did not edit; define `fallback` as "the plan text was synthesized because the model's plan was missing or blank"; add a test.
- **Sources:** codebase 6; readiness 25.

### B9. `record_edit` idempotency is defeated by the snapshot refresh

- **Step:** `learning.py:289` (key `(pre_sha256, post_sha256, decision)`), `generation.py:307` and `save_snapshot:243`.
- **Failure path:** `save_snapshot` overwrites the pre-image with the post text. A retry after a successful apply has `pre == post`, so the key differs from the first record and a new no-op signal is appended (or, if the key ignores the refresh, a duplicate survives). The ledger inflates and G3's exact-once claim fails.
- **Gate:** the idempotency test calls `record_edit` twice with the same inputs and no snapshot refresh; it passes.
- **Fix:** state the `pre_sha256 == post_sha256` rule (skip, or record with a flag) and add a retry-after-save test.
- **Sources:** readiness 5.

### B10. Capture is skipped when the snapshot is missing, and `/api/save_scene` has no ledger-error policy

- **Step:** `generation.py:307`; `web_ui.py:317`.
- **Failure path:** `apply_reconciliation` reads the snapshot inside an existence check, so a missing snapshot silently skips the signal, violating G3's "every explicit apply". `/api/save_scene` reads the snapshot before the write but states no rule for a missing one, and it has no try/except around `record_edit`; a ledger error returns 500 after the prose is written and skips the snapshot/meta update. The existing save_scene tests create no snapshot.
- **Gate:** no missing-snapshot test; the new capture test uses a snapshot; the existing tests pass only if the implementer invents a skip.
- **Fix:** state the pre-image fallback (empty text with a `missing_pre: true` flag, or a 400/404), reject unknown scenes on `/api/apply_proposals`, and give the web route the same try/except the generation path has. Add both tests.
- **Sources:** readiness 6, 10; codebase 7.

### B11. `record_rating` raises on a missing scene and breaks an existing test

- **Step:** `learning.py:289` (`record_rating`); `scenes.py:305`; `/api/feedback`.
- **Failure path:** `record_rating` reads the scene file for `post_sha256`; `core.sha256_file` raises when the file is absent. `test_aggregated_feedback_constraints` calls `save_feedback(1, 5, "fine")` under the `project` fixture, which creates no `scene_01.md`. The route never checks the scene exists. The test and the route both fail at 500.
- **Gate:** pytest fails; the plan does not list this test update.
- **Fix:** record a null `post_sha256` with a flag, or return 400 from the route; add the test.
- **Sources:** readiness 7.

### B12. The lock does not cover the read-modify-write paths

- **Step:** `learning.py:289`; R3.
- **Failure path:** `LEARNING_LOCK` is stated for JSONL appends only. The idempotency scan-then-append and the manifest/pointer read-modify-write (`save_version`, `promote`, `rollback`) are not under one lock. Two identical concurrent saves both scan and append; two concurrent promotes lose an approval or a pointer. `atomic_write` prevents a torn file, not a lost update.
- **Gate:** the two-thread test covers append only; there is no manifest-flip test, which R3's own verification lists.
- **Fix:** hold `LEARNING_LOCK` across each scan-and-append and each manifest read-modify-write; add a two-thread manifest-flip test.
- **Sources:** readiness 11.

### B13. The lesson panel and list route have no backend data path

- **Step:** `web_ui.py:317`, `index.html:319`, route table 381–386.
- **Failure path:** `/api/lessons` must list all statuses, but only `read_lessons(target)` and `lesson_state(id)` are specified. The panel needs contamination and eligible counts and evidence links, but no route returns evidence and no response field carries the counts. The "reject" control has no route. `/api/lesson/eval` must filter runs by lesson, but the run record has no `lesson_id`.
- **Gate:** no route test for reject or evidence; the implementer invents both and the UI contract drifts.
- **Fix:** name the lister, add `contaminated`/`eligible_count` to the list response, add an evidence field (or drop the links), define reject as a recorded approval or remove the control, and add `lesson_id` to the run record.
- **Sources:** readiness 12; codebase 8.

### B14. The `prompt_snapshot` fixture format and paths are undefined

- **Step:** `refactor_snapshots/prompt_snapshot.py:323`.
- **Failure path:** the plan says to write "one static skill, one static lesson version, its manifest entry, and the matching approval directly as JSON". Skill and lesson bodies are Markdown with frontmatter, not JSON, and no paths are given. With no `projects/` tree, `kb_path("skills")` falls back to `tmp/kb/styles`, so a fixture written to `tmp/skills` is invisible; the selector sees no skill and the pinned hash does not cover the block.
- **Gate:** the snapshot still writes a hash; no assertion checks that the fixture loaded.
- **Fix:** give the exact paths and formats (Markdown with frontmatter for the skill and version, JSON for the manifest and approval), and assert the fixture is visible to the selector before hashing.
- **Sources:** codebase 9.

### B15. `chat_prompt` truncates the selector block to 2,000 characters

- **Step:** `chat.py:155` (selector) and `chat.py:177` (slice).
- **Failure path:** the selector cap is 8,000 and items are whole; `chat_prompt` cuts `ctx["skills"]` at 2,000, so chat always cuts core mid-body and drops triggered skills. The plan adds `target="chat"` without changing the slice.
- **Gate:** `prompt_snapshot` builds `chat_prompt` with an empty block, so no pinned hash sees it; no chat test.
- **Fix:** raise the slice to the selector cap or drop it; add a chat prompt test.
- **Sources:** codebase 12.

### B16. The file boundary uses a glob for 30 tracked files

- **Step:** `design_draft.md:327`, §Changed files.
- **Failure path:** the 30 tracked skill files are listed as `projects/default/skills/*.md`. The standard allows a glob only for generated output whose names cannot be known; the user's requirement is every file with a reason. A write allowlist cannot be built, and an implementer can edit any skill file.
- **Gate:** gate 12 sees only the final hash; gate 9/11 show uncommitted changes but do not scope paths.
- **Fix:** list the 30 paths or reference the exact list in `skills_curation.md`; add per-path Create/Modify/Delete marking.
- **Sources:** codebase 11.

### B17. The step map contradicts the selector edits

- **Step:** line 285 ("G1 and G2 … may ship before step 1") and the labels at `web_ui.py` ("steps 1, 3, 5, and 6") and `import_pipeline.py` ("steps 1, 3, and 5"). The `target` keyword arguments at `web_ui.py:49` and `import_pipeline.py:94/158` belong to step 2, where the new signature lands.
- **Failure path:** an implementer follows the header or the labels and applies the `target` keyword at step 1 or 3, before `build_context_block` exists and before `skills_prompt_block` accepts `target`; the call raises `TypeError` and the phase cannot ship as sequenced.
- **Gate:** pytest fails at that step; the plan's own step map is the cause.
- **Fix:** "G1 and G2 are a separate commit ahead of the learning loop"; `web_ui.py` steps 2, 3, 5, 6; `import_pipeline.py` steps 1, 2, 3, 5.
- **Sources:** readiness major 1; codebase nit 6; style 12.

### B18. `record_edit` has two signatures

- **Step:** line 178 (`record_edit(scene, metadata, pre_text, post_text)`) versus line 289 (`record_edit(scene, source, decision, pre_text, post_text, plan_origin="model", proposals=None, run_id=None)`).
- **Failure path:** an implementer follows the architecture sketch and writes `metadata`; every call site in the plan passes `source` and `decision`, so the calls raise `TypeError` or silently drop the provenance fields.
- **Gate:** no test compares the two signatures; the contradiction is prose.
- **Fix:** mark line 178 as a summary and make the plan's signature authoritative.
- **Sources:** readiness nit 7; style 9.

### B19. The `test_architecture` assertion guards the wrong artifact

- **Step:** `test_architecture.py` bullet and the `REFACTOR_MAP.md` bullet at line 329.
- **Failure path:** the new assertion checks `layers.json`, but gate 3 reads the `REFACTOR_MAP.md` block; a missing `learning` entry in the map still skips gate 3 while the test passes.
- **Gate:** the assertion misses the artifact the gate reads.
- **Fix:** assert `learning` in the `REFACTOR_MAP.md` JSON block and in `layers.json`.
- **Sources:** style 5.

### B20. The plan wires `promote` into the harness run

- **Step:** `learning.py` bullet at line 289: "the G8 run, the unverified override, and the active-lesson save all call `promote`."
- **Failure path:** an implementer wires `promote` into `learning_eval.py run`; a harness execution then activates a lesson without the human promotion action, bypassing the approval gate G6 requires.
- **Gate:** no test asserts that `run` writes only a record; the route and harness tests do not cover an automated promotion.
- **Fix:** attribute the call to the G8 promotion path, not the harness run; the harness writes the record and the human calls `/api/lesson/promote`.
- **Sources:** style 19.

### B21. The 100,000-character guard measures an undefined length

- **Step:** `import_pipeline.py` bullet: `{"input_chars": n}` with `n` undefined.
- **Failure path:** if the implementer uses `len(text.strip())`, a 100,001-character chapter with trailing whitespace passes the guard and reaches the model, violating the 100,000 cap.
- **Gate:** the guard test uses one fixture; there is no whitespace boundary case.
- **Fix:** `input_chars = len(text)` before any strip; add the boundary test.
- **Sources:** readiness nit 1; codebase nit 3.

### B22. The feedback order and rendering are undefined

- **Step:** `scenes.py` bullet: "last five", "no rating", missing `ts` oldest; `recent_feedback(n=5)` takes `n`.
- **Failure path:** a legacy record without `ts` sorts as newest (or ties break by directory order), so `recent_feedback(3)` returns the wrong three; a null rating renders as `None` instead of `no rating`.
- **Gate:** the existing test compares two functions over the same data, so order and rendering are not asserted; no new test.
- **Fix:** state the `n`, the literal, the missing-`ts` oldest rule, and the tie-break; add the test.
- **Sources:** codebase nit 4.

### B23. `curation.json` has no field contract

- **Step:** `learning_eval.py` bullet: `measure` writes `curation.json`; the fields are undefined.
- **Failure path:** G5's proof "curation.json measured value" cannot assert a specific field; the file can contain any shape and a missing `chars` still passes.
- **Gate:** no test reads the fields.
- **Fix:** define `measured_at`, `context`, `chars`, `approx_tokens`, `block_sha256`, `applied`, and `excluded`; assert them.
- **Sources:** codebase nit 7.

## Notes

Items N1, N2, N4, N6, N7, N16, N19, N22, and N24 are blockers above (N2 and N7 merged as B17; N4 is B18, N6 is B19, N16 is B20, N19 is B21, N22 is B22, N24 is B23). N1 and N3 are pointers to the blockers that carry their fixes. The notes below state the scenario considered and why it is not a blocker; the fix is optional. Ranked most to least plausible.

1. **N5 — `ARCHITECTURE.md` drifts.** Scenario: a reader trusts the layer diagram after `core` moves to -1. Why not a blocker: the build and every gate read `layers.json` and the `REFACTOR_MAP.md` block; no runtime path reads the doc. Cost: reader drift. (style 7)
2. **N10 — The line 1125 instruction is a no-op.** Scenario: an implementer edits line 1125 and leaves the counts at 1157. Why not a blocker: line 1125 states no layer value, the checker regenerates the counts, and no gate reads the prose. (readiness nit 4; style 15)
3. **N13 — The G2 range 813–817 includes line 815.** Scenario: an implementer edits line 815 from the range. Why not a blocker: line 815 is an `assert` with no `analyze_novel`; the exact list omits it, so no wrong edit is forced. (style 16)
4. **N17 — The "one implementation" test is unnamed.** Scenario: the implementer writes a weak test. Why not a blocker: the bullet already requires the assertion; the missing name costs traceability, not the test's existence. (style 20)
5. **N18 — "One updated hash set" does not name the entries.** Scenario: the implementer updates the wrong baseline entries. Why not a blocker: the snapshot prints the changed hashes, copying them is mechanical, and a mismatch fails the test. (style 21)
6. **N26 — `guarded_names.json` omits the new core names.** Scenario: a later refactor misses them. Why not a blocker: no gate checks completeness today and the plan reads through `core` at call time; the drift needs a future move outside this plan. (codebase nit 2)
7. **N21 — `core.py`'s docstring and path rule.** Scenario: a symlinked checkout. Why not a blocker: `LEARNING_ROOT` is deliberately independent of `BASE` and the env var overrides it; only the docstring is false, and the test fixture pins the root. (readiness nit 3)
8. **N12 — The harness temp config files are inert.** Scenario: the harness relies on the temp config. Why not a blocker: the temp tree only supplies path-derived reads; the models and keys are intentionally real and the usage log is redirected through the temp `kb_path`. (readiness nit 6)
9. **N23 — `test_edge_skills` pins the old header and body format.** Scenario: the implementer changes the format. Why not a blocker: the existing test pins it, so pytest catches the change. (codebase nit 5)
10. **N14 — The G2 list duplicates the per-file bullets.** Scenario: the copies drift. Why not a blocker: they name the same lines today and the acceptance grep catches a missed occurrence; the cost is maintenance. (style 17)
11. **N15 — The activation rule is stated four times.** Scenario: the copies drift. Why not a blocker: all four state the same rule today; the cost is maintenance, not a current failure. (style 18)
12. **N9 — `.gitignore` is filed under Created files.** Scenario: the section implies a new file. Why not a blocker: the Delivery order already puts it at step 1 and the repo has the file; only the heading is wrong. (style 14)
13. **N8 — "Contains no implementation code" is contradicted by the required literals.** Scenario: an implementer treats the literals as forbidden. Why not a blocker: the constants are explicit and no gate or runtime path changes. (style 13)
14. **N11 — The `check_guard_canon` failure mode is misstated.** Scenario: an implementer expects a "false exemption" message. Why not a blocker: the rename is still required and the run fails either way; only the error text is wrong. (readiness nit 5)
15. **N20 — `(N21)` is a dangling ID.** Scenario: a reader looks for N21. Why not a blocker: the line cites `skills_curation.md` item 4, which is the source; no behavior depends on the ID. (readiness nit 2; style 11)
16. **N25 — The G2 test list calls line 207 a call.** Scenario: an implementer edits line 207. Why not a blocker: line 207 is a `def`; the rename set is right and the grep catches a missed occurrence. (codebase nit 1)

## Unassessed

1. No gate command, pytest run, or acceptance grep was executed during Stage 9; line citations were checked by reading.
2. The 5/18/7 split feasibility and the gate 2 hash shift remain unexecuted from earlier rounds.
3. `prompt_baselines.json`'s layout beyond the selector key, and the contents of `guarded_names.json` and `shim_surface.json`, were not verified.
4. A hidden `analyze_novel` occurrence in a file that imports neither `import_pipeline` nor `web_ui` was not ruled out.
5. Line 168 says analyses live in `scene_NN_analysis.json`, while the code stores them in `scene_NN_meta.json`; confirm the intended path before implementing `load_analysis`.
