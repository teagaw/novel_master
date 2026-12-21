# Goldfish Annotated Review Report

**Target:** `docs/superpowers/learning_system/design_draft.md` (Detailed Implementation Plan, lines 283–414; one finding also touches line 178)
**Source:** `implementation_readiness_report.md` (Stage 9, reclassified through the AGENTS.md three-element blocker test)
**Status:** resolved — 39 fixes applied (23 blockers, 16 notes), 0 contested, 0 escalated, 0 declined.

**Resolution:** every blocker passes all three elements (a specific step or a missing one, a concrete failure path, the gate that catches it or why it misses). The 16 notes are the findings that failed or could not complete that test; their edits are optional and marked as such. No contest: the reviewers' line anchors and gate readings match the code I re-checked (`skills.py:42–53`, `chat.py:155/177`, `prompt_snapshot.py:46–76`, `core.py:288–315`, `conftest.py:12–16`, `test_edge_scenes.py:101–103`, `test_edge_web.py:791–793`, `analysis.py:375–383`, `skills_curation.md:56/72–81`, `REFACTOR_MAP.md:1125/1157`).

**Applied:** revision 4 of `design_draft.md` carries all 39 edits. Four cross-reference edits were needed beyond the listed locations to keep the document self-consistent: the storage tree and the `learning/skills.json` sentence at line 170 now name the tracked root `skills_manifest.json`; `control_fingerprint` in the Evaluation section became `control_block_sha256` to match B3; and the route list in the `web_ui.py` bullet gained `/api/lesson/reject` to match B4. One coherence correction followed: B2 defines scene analysis on `level + " " + scene_text` and chapter analysis on the full chapter text, so the `analysis.py` and `import_pipeline.py:94` calls are stated to match; the contract's improve and cli literals were aligned to the existing `text[:500]` and generation text; and the run-record example now uses `target="write"`, `arm="live"`, and `skill:<filename>` applied ids.

## Prioritized Findings & AI Suggestions

### B1. The run and hypothesis logs have no writer

- **Severity:** Blocker
- **Affected scope:** `learning.py` (line 289), `learning_eval.py` (line 293), G1 proof (line 394)
- **Finding:** `record_run` and `record_hypothesis` are defined but no changed file calls them; `runs.jsonl` and `hypotheses.jsonl` stay empty.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning.py` bullet, first sentence.
  - Change: "steps 2 and 5" becomes "steps 2, 3, and 5"; add "`record_run` and `record_hypothesis` are step 3 because the analysis and harness call sites land there."
  - Location: `analysis.py` bullet, after the sentence storing `skills_sig`.
  - Change: add "After the model call, `analyze_scene` calls `learning.record_run({"target": "analyze", "scene": n, "input_chars": len(scene_text), "input_sha256": sha256(scene_text), "output_sha256": sha256(raw), "model": core.CONFIG["auditor_model"], "selector": {"applied": ctx["applied"], "excluded": ctx["excluded"], "fingerprint": ctx["fingerprint"]}, "arm": "live"})` and keeps the returned `run_id` in the analysis meta."
  - Location: `import_pipeline.py` bullet.
  - Change: add "After the chapter model call, `analyze_chapter` writes the same run record with `target="analyze"` and the chapter text metrics."
  - Location: `generation.py` bullet.
  - Change: add "`add_scene` (line 333) writes the run record with `target="write"`, the showrunner model slug, and the selector fields; a chat turn is not a G1 run and writes no record."
  - Location: `learning_eval.py` bullet.
  - Change: add "`analyze` calls `learning.record_hypothesis` for each finding and stores the returned id in the G9 result."

### B2. The selector input contract is missing

- **Severity:** Blocker
- **Affected scope:** `skills.py` (lines 303, 371–375), the six call sites
- **Finding:** trigger matching, the text argument, target-to-scope mapping, lesson target filtering, `include` syntax, and the overage flag are all undefined.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `skills.py` bullet and §Selector interface.
  - Change: add this contract verbatim:
    "**Selector contract.** `text` is matched, never inserted. A skill's `trigger` is split on commas, stripped, lowercased, and matched as a substring of `text.lower()`; `always` means core. The text per call site is: scene analysis `level + " " + scene_text` (full scene); chapter analysis the full chapter text; generation `direction + " " + brief + " " + genre`; improve `improve_dir + " " + text[:2000]`; chat `"chat " + scene_text[:200]`; cli `""` (core only). Target maps to scope: `write`→`{write, both}`, `analyze`→`{analyze, both}`, `chat`→`{analyze, both}`. A lesson's `target` is `write`, `analyze`, or `both`, and it is included only when that scope covers the call target. `include` entries are `"<lesson_id>@v<NNNN>"`; an unknown entry is excluded and recorded. `applied` entries are `"<lesson_id>@v<NNNN>"` or `"skill:<filename>"`. The return adds `overage: int` (0 when none). Core is never cut; if core alone exceeds 8,000, it is included and `overage` is its excess. Triggered items are whole and selection stops at the first item that would exceed the cap. `load_active_skills` is updated to the same split/substring rule and stays in `__all__`; it does not apply scope or priority."
  - Location: manifest example (line 134, out of the audited range).
  - Change: `target: "scene"` becomes `target: "write"`.

### B3. The harness cannot produce a valid fixed set or a valid A/B arm

- **Severity:** Blocker
- **Affected scope:** `learning_eval.py` (line 293), G8/G12 proof
- **Finding:** `pin` records post hashes before the author edits; the control fingerprint is impossible at step 1; the treatment arm and run schema are undefined.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning_eval.py` bullet.
  - Change: replace the subcommand sentence with: "`pin` generates `learning/eval/fixed/<id>.pre.md` and stops. `finalize` runs only when all ten `<id>.post.md` files exist and differ from their `pre.md`, then records `pre_sha256`, `post_sha256`, `base_messages_sha256`, and `control_block_sha256 = "sha256:" + sha256(rendered_block)` in `fixed_set.json`; `control_block_sha256` hashes the rendered pre-selector block only, not the selector fingerprint. `run --lesson <id> [--resume]` rebuilds both arms from stored prompt inputs with `include=[]` and `include=["<id>@v<NNNN>"]`, writes `learning/eval/runs/<run_id>.json` with `lesson_id`, `decision`, `eligible_count`, `pairs`, both fingerprints, and the candidate's presence in the treatment `applied`. `--self-check` runs one pair with a stub `llm_call` and asserts the control hash match and the candidate presence."
  - Location: G8 proof row.
  - Change: "one harness run writes a run record with both arms and the decision" becomes "`learning_eval.py --self-check` asserts the control hash and candidate presence; one recorded run writes `learning/eval/runs/`."

### B4. The lesson lifecycle is underspecified and `promote` does not enforce G8

- **Severity:** Blocker
- **Affected scope:** `learning.py` (line 289), routes (lines 383–385), `/api/lesson/save`
- **Finding:** promote checks only contamination; eligibility has no caller or shape; the approval key, rollback validation, new-lesson identity, and the active-edit unverified flag are undefined.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning.py` bullet, `promote`/`eligibility` clause.
  - Change: "`promote(lesson_id, version, run_id=None, unverified=False)` loads `fixed_set.json` and calls `eligibility`; it refuses when `count < 8`, when `run_id` is given and the run's `decision != "promote"`, and when `run_id` is absent and `unverified` is not true. It appends `{"lesson_id", "version", "to": "active", "action": "promote", "run_id", "unverified"}` and moves the pointer. The loader accepts a version only when an approval matches `lesson_id`, `version`, `to == "active"`, and `action == "promote"`. `eligibility(lesson_id, fixed_set) -> {"eligible": [ids], "excluded": [{"id", "reason"}], "count": n}`. `rollback` requires the target version file and a matching promotion approval, appends `{"action": "rollback", "version", "restores": <approval_id>}`, and flips the pointer. `save_version(lesson_id=None, ...)` generates a lowercase hyphen slug, adds a `-2`, `-3` suffix on collision, starts at `v0001`, creates the manifest entry as `candidate`, and updates `target`/`priority` on an existing lesson without moving the pointer."
  - Location: `/api/lesson/save` row and `web_ui.py` bullet.
  - Change: "an active, non-contaminated lesson is activated with `promote`" becomes "an active, non-contaminated lesson is activated with `promote(..., unverified=True)` because the author edited it; the response adds `activated` and `unverified`."
  - Location: new route row after `/api/lesson/promote`.
  - Change: add `| /api/lesson/reject | POST | {id, version, run_id?} | {ok, approval_id}; records action "reject" and leaves the pointer unchanged |`.

### B5. `learning/skills.json` has no producer and the curation commit omits frontmatter edits

- **Severity:** Blocker
- **Affected scope:** lines 295, 303, 327
- **Finding:** nothing writes `skills.json`, and `learning/` is git-ignored; "body edits only" omits the 7 `active: false` and 18 trigger edits.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: Created files, new bullet after `learning.py`.
  - Change: add "**`skills_manifest.json`** — step 2. Tracked root manifest keyed by filename with `scope` and `priority` for the curated corpus; defaults are `both` and `1`. It is written in the curation commit and read by `skills.py`; it is outside `projects/` and not git-ignored. The 30-file names are the ones in `skills_curation.md`."
  - Location: `learning/` bullet.
  - Change: remove `skills.json` from the runtime list and the fallback sentence; end with "If `skills_manifest.json` is missing, the selector falls back to `trigger` frontmatter and name order with `scope: both` and `priority: 1`."
  - Location: `projects/default/skills/*.md` bullet.
  - Change: the bullet becomes "**`projects/default/skills/`** — step 2. The 30 tracked files, modified in place: the 5 core skills keep `trigger: always`; the 18 triggered files replace `trigger: always` with the comma lists in `skills_curation.md` §Triggered; the 7 merged files get `active: false`. No file is deleted, so the count stays 125. This is the human-approved curation commit: gate 9/11 is red while the edits are uncommitted and green after; gate 12's `recorded` hash and the external backup are refreshed in the same commit."

### B6. `load_analysis` would mark every analysis stale and break existing tests

- **Severity:** Blocker
- **Affected scope:** `analysis.py` bullet (line 309), `test_edge_analysis.py`, `test_extensibility.py`
- **Finding:** full-text fingerprinting, missing-scene staleness, the empty-block bypass, and legacy `skills_sig` handling are unspecified.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `analysis.py` bullet, `load_analysis` sentence.
  - Change: "`load_analysis` calls the selector with target `analyze` and the same `scene_text[:500]` window. If the scene file is missing, it skips the fingerprint check and keeps the existing signature result. A stored `skills_sig` without the `"sha256:"` prefix is legacy and does not make the cache stale. The empty-block bypass at line 383 is retained."
  - Location: Tests, `test_edge_analysis.py` and `test_edge_web.py`.
  - Change: add "`test_extensibility.py` legacy cache test updated" to the test list; add "a missing scene file returns the cached dict" to `test_edge_analysis.py`.

### B7. `apply_reconciliation`'s `capture` has two owners and breaks the existing route test

- **Severity:** Blocker
- **Affected scope:** `generation.py` (line 307), `web_ui.py` (line 317)
- **Finding:** generation and web_ui both compute `capture`; the existing route test lambda does not accept it.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `generation.py` bullet.
  - Change: "`apply_reconciliation` gains no new parameter." Remove "`capture: dict | None = None`". It reads `meta["analysis"]`, computes `decision`/`plan_origin`, and calls `record_edit` itself.
  - Location: `web_ui.py` bullet, `/api/apply_proposals` sentence.
  - Change: "takes `plan_edited` from the loaded meta, computes `decision`/`plan_origin`, and passes `capture`" becomes "loads the meta, passes nothing new to `apply_reconciliation`; the route test monkeypatch is unchanged."

### B8. `plan_origin: "fallback"` is erased

- **Severity:** Blocker
- **Affected scope:** `generation.py` (line 307), `analysis.py` (line 309)
- **Finding:** apply_reconciliation records `model` for an unedited fallback plan.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `generation.py` bullet, `plan_origin` sentence.
  - Change: "`plan_origin` is `author` when edited; otherwise the stored `meta["analysis"]["plan_origin"]` (`model` or `fallback`); otherwise `model`."
  - Location: `analysis.py` bullet.
  - Change: define `fallback` as "the plan text was synthesized because the model's plan was missing or blank."

### B9. `record_edit` idempotency is defeated by the snapshot refresh

- **Severity:** Blocker
- **Affected scope:** `learning.py` (line 289), `generation.py` (line 307)
- **Finding:** a retry after the snapshot refresh has `pre == post` and appends a new signal.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning.py` bullet, idempotency clause.
  - Change: "It returns the existing signal when a signal with the same `scene`, `decision`, and `post_sha256` exists; a call with `pre_sha256 == post_sha256` and no such signal is skipped and returns `None`."
  - Location: `test_learning.py` bullet.
  - Change: add "a retry after `save_snapshot` appends nothing."

### B10. Capture is skipped when the snapshot is missing, and `/api/save_scene` has no ledger-error policy

- **Severity:** Blocker
- **Affected scope:** `generation.py` (line 307), `web_ui.py` (line 317)
- **Finding:** a missing snapshot silently skips the signal; the web route 500s after the prose write on a ledger error.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `generation.py` bullet.
  - Change: "reads the scene file before the apply as `pre` (not the snapshot) and the file after as `post`"; keep the own try/except before `save_snapshot`.
  - Location: `web_ui.py` bullet, `/api/save_scene` sentence.
  - Change: `pre` is the text read before the write; `record_edit` is wrapped in its own try/except that writes the error to stderr and continues, so the snapshot refresh cannot be skipped. Unknown scene numbers on `/api/apply_proposals` return 404.
  - Location: `test_edge_web.py` bullet.
  - Change: add "a save with no snapshot still records `edited`; a ledger failure still returns ok and refreshes the snapshot."

### B11. `record_rating` raises on a missing scene and breaks an existing test

- **Severity:** Blocker
- **Affected scope:** `learning.py` (line 289), `scenes.py` (line 305)
- **Finding:** `core.sha256_file` raises for `save_feedback(1, 5, "fine")` under a fixture without `scene_01.md`.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning.py` bullet, `record_rating` clause.
  - Change: "`record_rating` records `post_sha256: null` and `missing_scene: true` when the scene file is absent."
  - Location: `test_edge_scenes.py` bullet.
  - Change: add "a rating with no scene file records a null hash and returns 200."

### B12. The lock does not cover the read-modify-write paths

- **Severity:** Blocker
- **Affected scope:** `learning.py` (line 289), R3
- **Finding:** only appends take the lock; scan-then-append and manifest flips are unlocked.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning.py` bullet, lock sentence.
  - Change: "`LEARNING_LOCK` is held across each scan-and-append and each manifest read-modify-write (`save_version`, `promote`, `rollback`)."
  - Location: `test_learning.py` bullet.
  - Change: add "a two-thread manifest flip loses no pointer or approval."

### B13. The lesson panel and list route have no backend data path

- **Severity:** Blocker
- **Affected scope:** `web_ui.py` (line 317), `index.html` (line 319), route table (lines 381–386)
- **Finding:** no lister, no evidence data, no reject route, no `lesson_id` in the run record.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning.py` bullet, read side.
  - Change: add "`list_lessons() -> list[dict]` returns every status with `id`, `name`, `status`, `active`, `unverified`, `target`, `priority`, `versions`, `evidence_count`, `contaminated`, and `eligible_count`."
  - Location: `/api/lessons` row.
  - Change: add `contaminated` and `eligible_count`.
  - Location: `/api/lesson` row.
  - Change: add `evidence: [{signal_id, sha256, scene, source}]` resolved from the ledger.
  - Location: route table.
  - Change: add the reject row (see B4).
  - Location: run record schema (lines 107–153; cite in the plan).
  - Change: the run record includes `lesson_id`.

### B14. The `prompt_snapshot` fixture format and paths are undefined

- **Severity:** Blocker
- **Affected scope:** `prompt_snapshot.py` (line 323)
- **Finding:** skills and lesson versions are Markdown, not JSON; `kb_path("skills")` resolves to `tmp/kb/styles`.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `prompt_snapshot.py` bullet.
  - Change: "set `core.LEARNING_ROOT = tmp / "learning"`; write the fixture skill as Markdown with frontmatter at `tmp/kb/styles/fixture_skill.md` (the path `kb_path("skills")` resolves to with `core.BASE = tmp`), the lesson version at `tmp/learning/lessons/fixture/v0001.md`, the manifest at `tmp/learning/manifest.json`, and the approval at `tmp/learning/approvals.jsonl`, each in the format the loader reads; assert the selector returns the fixture before hashing."

### B15. `chat_prompt` truncates the selector block to 2,000 characters

- **Severity:** Blocker
- **Affected scope:** `chat.py` (line 313; code at 177)
- **Finding:** chat cuts core mid-body and drops triggered skills.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `chat.py` bullet.
  - Change: "Pass `target="chat"` and raise the `ctx["skills"]` slice at line 177 to 8,000 characters, matching the selector cap, so no item is cut."
  - Location: `test_edge_web.py` bullet.
  - Change: add "a chat prompt carries the whole block at the cap."

### B16. The file boundary uses a glob for 30 tracked files

- **Severity:** Blocker
- **Affected scope:** §Changed files (line 327)
- **Finding:** the standard requires exact paths; the glob cannot enforce a write allowlist.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `projects/default/skills/*.md` bullet.
  - Change: list the 30 names inline: `story_contract.md`, `scene_craft.md`, `voice_consistency.md`, `character_management.md`, `world_consistency.md`, `beats.md`, `book_bible.md`, `continuity_check.md`, `dev_edit.md`, `feedback_triage.md`, `gaps.md`, `hint_ledger.md`, `line_editing.md`, `plausibility.md`, `plot_structure.md`, `pressure.md`, `provenance.md`, `reader_panel.md`, `relationships.md`, `research.md`, `story_analysis.md`, `theme_craft.md`, `worldbuilding.md`, `arc_mapping.md`, `character_arc.md`, `conflict_check.md`, `editorial_review.md`, `manuscript_organize.md`, `revision_continuity.md`, `scene_diagnosis.md`. State "all modified in place" after the list.

### B17. The step map contradicts the selector edits

- **Severity:** Blocker
- **Affected scope:** line 285 (step header), `web_ui.py` bullet (line 317), `import_pipeline.py` bullet (line 321)
- **Finding:** the header says "G1 and G2 … may ship before step 1"; the labels say `web_ui.py` is steps 1, 3, 5, 6 and `import_pipeline.py` is steps 1, 3, 5, but their `target=` kwargs belong to step 2, where `build_context_block` and the new `skills_prompt_block` signature land.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: line 285.
  - Change: "G1 and G2 are a separate commit ahead of the learning loop."
  - Location: `web_ui.py` bullet.
  - Change: steps become "2, 3, 5, and 6".
  - Location: `import_pipeline.py` bullet.
  - Change: steps become "1, 2, 3, and 5".

### B18. `record_edit` has two signatures

- **Severity:** Blocker
- **Affected scope:** line 178 and line 289
- **Finding:** the architecture sketch says `record_edit(scene, metadata, pre_text, post_text)`; the plan says `record_edit(scene, source, decision, pre_text, post_text, plan_origin="model", proposals=None, run_id=None)`. An implementer following the sketch either raises `TypeError` at every plan call site or silently drops the provenance fields.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: line 178.
  - Change: becomes "`learning.record_edit(scene, source, decision, pre_text, post_text, plan_origin="model", proposals=None, run_id=None)` (summary; the Detailed Implementation Plan is authoritative)."

### B19. The `test_architecture` assertion guards the wrong artifact

- **Severity:** Blocker
- **Affected scope:** `test_architecture.py` bullet (line 353), `REFACTOR_MAP.md` bullet (line 329)
- **Finding:** the assertion is against `layers.json`, but gate 3 reads the `REFACTOR_MAP.md` JSON block; a missing `learning` entry in the map skips gate 3 while the test passes.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `test_architecture.py` bullet.
  - Change: "assert `learning` is present in the `REFACTOR_MAP.md` JSON block and in `layers.json`, so gate 3 cannot skip it."

### B20. The plan wires `promote` into the harness run

- **Severity:** Blocker
- **Affected scope:** `learning.py` bullet (line 289)
- **Finding:** "the G8 run, the unverified override, and the active-lesson save all call `promote`" can be read as the harness run calling `promote`; an implementer who does that activates a lesson without the human action G6 requires.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning.py` bullet.
  - Change: becomes "the G8 promotion path, the unverified override, and the active-lesson save call `promote`; `learning_eval.py run` writes only its record."

### B21. The 100,000-character guard measures an undefined length

- **Severity:** Blocker
- **Affected scope:** `import_pipeline.py` bullet (line 321)
- **Finding:** `{"input_chars": n}` leaves `n` undefined; `len(text.strip())` lets a 100,001-character chapter with trailing whitespace pass the cap.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `import_pipeline.py` bullet.
  - Change: "`input_chars` is `len(text)` before any strip."
  - Location: tests.
  - Change: add the 100,000/100,001 boundary pair, including trailing whitespace.

### B22. The feedback order and rendering are undefined

- **Severity:** Blocker
- **Affected scope:** `scenes.py` bullet (line 305)
- **Finding:** "last five" conflicts with `recent_feedback(n=5)`; a legacy record without `ts` can sort as newest; a null rating can render as `None` instead of the required `no rating`.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `scenes.py` bullet.
  - Change: "`recent_feedback(n=5)` returns the last `n` records; `no rating` is the literal rendering; a missing `ts` sorts oldest, and equal `ts` values keep file order."

### B23. `curation.json` has no field contract

- **Severity:** Blocker
- **Affected scope:** `learning_eval.py` bullet (line 293), G5 proof
- **Finding:** G5's proof is "curation.json measured value", but the fields are undefined; a file of any shape passes and a missing `chars` is undetectable.
- **AI Suggestion:** PROPOSE FIX
- **Proposed edit:**
  - Location: `learning_eval.py` bullet.
  - Change: "`curation.json` holds `measured_at`, `context`, `chars`, `approx_tokens`, `block_sha256`, `applied`, and `excluded`."
  - Location: G5 proof row.
  - Change: assert `chars` and `block_sha256` from the file.

## Notes

These 16 findings failed or could not complete the three-element test. The scenario and the reason it is not a blocker are stated; the edit is optional. Ranked most to least plausible.

### N5. `ARCHITECTURE.md` is absent from the inventory

- **Severity:** Note
- **Scenario considered:** a reader trusts the layer diagram after `core` moves to -1 and `learning` is added. Why not a blocker: the build and every gate read `layers.json` and the `REFACTOR_MAP.md` block; no runtime path reads the doc; the cost is reader drift.
- **Optional edit:** add "**`ARCHITECTURE.md`** — step 2. Update the layer diagram (`core` L-1, `learning` L0) and the shared-state table."

### N10. The line 1125 instruction names no content

- **Severity:** Note
- **Scenario considered:** an implementer edits line 1125 and leaves the counts at `REFACTOR_MAP.md:1157`. Why not a blocker: line 1125 states no layer value, the checker regenerates the counts, and no gate reads the prose.
- **Optional edit:** replace "Update the sentence at line 1125" with "Regenerate the edge counts with the checker and update the sentence at line 1157."

### N13. The G2 rename range includes line 815

- **Severity:** Note
- **Scenario considered:** an implementer edits line 815 from the range `813–817`. Why not a blocker: line 815 is an `assert` with no `analyze_novel`; the exact list omits it, so no wrong edit is forced.
- **Optional edit:** both lists become `813, 814, 816, 817`.

### N17. The "one implementation" test is unnamed

- **Severity:** Note
- **Scenario considered:** the implementer writes a weak test. Why not a blocker: the bullet already requires the assertion; the missing name costs traceability, not the test's existence.
- **Optional edit:** name `test_edge_skills.py::test_build_context_block_is_the_only_selector`.

### N18. "One updated hash set" does not name the entries

- **Severity:** Note
- **Scenario considered:** the implementer updates the wrong baseline entries. Why not a blocker: the snapshot prints the changed hashes, copying them is mechanical, and a mismatch fails the test.
- **Optional edit:** "the `showrunner_prompt` and `analysis_prompt` entries change; the other three are unchanged."

### N26. `guarded_names.json` omits the new core names

- **Severity:** Note
- **Scenario considered:** a later refactor misses them. Why not a blocker: no gate checks completeness today, the plan reads through `core` at call time, and the drift needs a future move outside this plan.
- **Optional edit:** add `guarded_names.json` to §Changed files with `LEARNING_ROOT`, `LEARNING_LOCK`, and `CHAPTER_MAX_CHARS` entries (`guarded_because: ["module_level_non_callable"]`, owner `core`, `patch_sites: 0`, `moves_at: "step 1"`).

### N21. `core.py`'s docstring and path rule

- **Severity:** Note
- **Scenario considered:** a symlinked checkout. Why not a blocker: `LEARNING_ROOT` is deliberately independent of `BASE` and the env var overrides it; only the docstring is false, and the test fixture pins the root.
- **Optional edit:** "`LEARNING_ROOT` uses `Path(__file__).resolve().parent` deliberately, independent of `BASE`; update the module docstring to allow the `LEARNING_ROOT`/`CHAPTER_MAX_CHARS` environment read."

### N12. The harness temp config files are inert

- **Severity:** Note
- **Scenario considered:** the harness relies on the temp config. Why not a blocker: the temp tree only supplies path-derived reads; the models and keys are intentionally real, and the usage log is redirected through the temp `kb_path`.
- **Optional edit:** "the temp tree supplies only path-derived reads; `core.CONFIG` and `core.EXTENSIONS` are loaded at import and are not replaced."

### N23. `test_edge_skills` pins the old header and body format

- **Severity:** Note
- **Scenario considered:** the implementer changes the format. Why not a blocker: the existing test pins it, so pytest catches the change.
- **Optional edit:** "the existing `--- Skill: <name> ---` header and body format is preserved."

### N14. The G2 list duplicates the per-file bullets

- **Severity:** Note
- **Scenario considered:** the copies drift. Why not a blocker: they name the same lines today and the acceptance grep catches a missed occurrence; the cost is maintenance.
- **Optional edit:** "the acceptance grep covers runtime and tests"; in the four per-file test bullets, write "rename per §G2 rename list" instead of repeating line numbers.

### N15. The activation/contamination rule is stated four times

- **Severity:** Note
- **Scenario considered:** the copies drift. Why not a blocker: all four state the same rule today; the cost is maintenance, not a current failure.
- **Optional edit:** keep the G6 statement and the `/api/lesson/save` row; in the other two, write "see G6".

### N9. `.gitignore` is filed under Created files

- **Severity:** Note
- **Scenario considered:** the section implies a new file. Why not a blocker: the Delivery order already puts it at step 1 and the repo has the file; only the heading is wrong.
- **Optional edit:** move the bullet to §Changed files unchanged.

### N8. "Contains no implementation code" is contradicted by the required literals

- **Severity:** Note
- **Scenario considered:** an implementer treats the literals as forbidden. Why not a blocker: the constants are explicit and no gate or runtime path changes.
- **Optional edit:** "It uses signatures, schemas, pseudocode, and the required literals for constants; it contains no other implementation code."

### N11. The `check_guard_canon` failure mode is misstated

- **Severity:** Note
- **Scenario considered:** an implementer expects a "false exemption" message. Why not a blocker: the rename is still required and the run fails either way; only the error text is wrong.
- **Optional edit:** "otherwise the script reports `UNEXPECTED: guard was called` (rc=4)."

### N20. `(N21)` is a dangling ID

- **Severity:** Note
- **Scenario considered:** a reader looks for N21. Why not a blocker: the line cites `skills_curation.md` item 4, which is the source; no behavior depends on the ID.
- **Optional edit:** replace "(N21)" with "(see `skills_curation.md` §Loader changes item 4)."

### N25. The G2 test list calls line 207 a call

- **Severity:** Note
- **Scenario considered:** an implementer edits line 207. Why not a blocker: line 207 is a `def`; the rename set is right and the grep catches a missed occurrence.
- **Optional edit:** "the section comment at 170 and the `def` at 207".
