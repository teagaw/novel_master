# Novel Studio Modularization Plan v4 — EGM Review Report

**Iron-hand blocker rule applied:** a finding is a blocker only if this report can state a concrete scenario — which step, what goes wrong, and how it shows up (or fails to show up) in the gates — in which following the plan as written leaves the project broken. Everything else is a Note, one line each, ranked by plausibility. Notes are optional for the author.

**Inputs.** Structural and risk reviewers completed against the source. The test-validity and clarity reviewers hit the free-tier limit; the lead reviewer completed those two dimensions by direct source, test, and gate verification. All line references were re-checked against the working tree. The tree currently has uncommitted edits in `studio.py` and `import_pipeline.py`; that state is itself a Note (N3).

## Executive Summary

V4 resolves **all 10 V3 blockers**. The L0–L2 layering is verified against the code: `core` can be stdlib-only, `llm` is coherent at L1, `recent_feedback` is file-IO only, `delete_scene` genuinely breaks the scenes/structure edge, and `main` is 135 lines so `cli.py` is justified.

V4 is **not execution-ready**. Seven blockers remain, all of them gate/phase contradictions or one documented behavior regression — not architectural mistakes. The most immediate is that the gate suite is not phase-scoped: gates 2, 3, 4, 10, 14, 15, and 17 cannot pass on unmodified Phase 0 code, so the plan fails at its first numbered step. The most dangerous is the Phase 2 transition: the re-point instruction conflicts with Rule B and with code that has not moved yet, so a literal execution either breaks three tests or reaches the real API.

**Overall rating: 6/10.** Direction and safety architecture are sound; the mechanics need the seven fixes below before the first commit.

## V3 Blocker Resolution

| # | V3 blocker | V4 status | Evidence |
|---|---|---|---|
| 1 | `parse_json_robust → DIMENSION_KEYS` upward dependency | **Resolved** | V4 §3.2 (p. 89, 317) moves both to `core`; code confirms reference at `studio.py:865`, definition at `:1923` |
| 2 | `llm.BASE_URL` cached copy of `core.CONFIG` | **Resolved** | V4 p. 91/316 keeps frozen-at-import behavior and classifies `BASE_URL`/`API_KEY` as guarded |
| 3 | `log_usage` placement unspecified | **Resolved** | `llm_call` calls it at `studio.py:431`; `log_usage` (`:450–465`) uses only `CONFIG` + `kb_path`; `llm.py` is correct |
| 4 | Rule A misses consumers keeping `studio.<guarded>` | **Intent resolved, gate defect remains** | Rule A clause 2 (p. 135) is right; gate 13 over-scopes it to all moved names — Blocker B1 |
| 5 | "About 50 lines" qualifier | **Resolved** | p. 99 now says "50 lines or fewer" |
| 6 | Gate 3 dual source of truth | **Resolved** | p. 60/255: one fenced JSON block in `REFACTOR_MAP.md` |
| 7 | File locations unspecified | **Resolved** | p. 120: both files in `products/novel_master/` |
| 8 | `aggregated_feedback_constraints` / `recent_feedback` ordering | **Resolved** | `recent_feedback` is file-IO only (`studio.py:509–517`); `scenes.py` L1 is correct |
| 9 | `cli.py` absent from layer table | **Resolved** | p. 78 (L6), p. 255–256 (gates 3/4); `main` is 135 lines (`:1046–1180`) |
| 10 | Phase 0.1 threshold too coarse | **Resolved** | p. 179 makes claims 5 and 6 individually load-bearing |

## Blockers

### B1. Gate 13 forbids unguarded names that §4 requires to stay on the shim

- **Step:** Phase 2, first commit that moves `kb_path`, `project_base`, and `parse_json_robust` to `core`.
- **What goes wrong:** §4 (p. 141) explicitly says `web_ui.py`, `import_pipeline.py`, `backfill_events.py`, and tests stay on the shim for everything except guarded names until Phase 5. Gate 13 (p. 265) forbids `studio.<name>` for **any name that has moved**, without limiting itself to guarded names. `web_ui.py` keeps `studio.kb_path` at lines 32, 34, 39–41, 76, 122, 125, 146, 152, 200, 205, 264, 270, 634; `import_pipeline.py` keeps `studio.kb_path`/`studio.project_base` at lines 47, 49, 60, 63, 109, 115, 118, 120, 122, 124, 143.
- **Gate visibility:** Gate 13 goes red on a correct Phase 2 tree. Rule 8 then forces a revert, and the only way to make it green is to rewrite every unguarded consumer — which §4 forbids until Phase 5.
- **Fix:** Scope gate 13 to the guarded-name list generated from Phase 0.6 + Phase 1.5 (matching Rule A clause 2). Add a separate Phase 5 gate for "no `studio.<any moved name>` remains," and name the machine-readable list file.

### B2. The shim has no legal position in gate 3

- **Step:** Phase 2, when `studio.py` becomes a partial shim importing `core` and `llm`.
- **What goes wrong:** Gate 3 (p. 255) fails on any upward or sideways import "between project modules," and the layer table (p. 62–79) has no row for `studio.py`. The shim imports L0–L4 and is imported by `import_pipeline.py` (L5, line 4), `web_ui.py` (L6, line 15), and `backfill_events.py` (line 14). If the shim is given L6, `web_ui` L6 → shim L6 is sideways. If L5, `import_pipeline` L5 → shim L5 is sideways. If L4, the shim's own import of `projects` L4 is sideways. No single layer works.
- **Gate visibility:** Gate 3 either errors on an unlisted module or flags a legal import, on every step from Phase 2 onward. If the script silently skips unlisted modules, the shim's imports go unchecked and gate 3 no longer proves import direction.
- **Fix:** Declare `studio.py` an explicit compatibility facade exempt from gate 3 (it may import any project module; gate 3 scans only non-shim modules in the JSON). Add `backfill_events.py` to the table as an exempt script or L6.

### B3. Phase 2.4's patch re-pointing breaks tests whose consumers have not moved, and omits `import_pipeline.py`

- **Step:** Phase 2.4.
- **What goes wrong:**
  1. V4 p. 227 says to re-point `studio.llm_call` and `studio.BASE` in tests in the same commit as the Phase 2 extraction. But `reconcile_scene` stays in `studio.py` until Phase 4 and calls bare `llm_call` (`studio.py:1326–1327`). `test_studio.py:345`, `:415`, and `:509` patch `studio.llm_call` and call `studio.reconcile_scene`. Re-pointing those patches to `llm.llm_call` bypasses the fake: the still-unmoved function reads `studio.llm_call`, so the test makes a real API call (or raises "No API keys").
  2. `import_pipeline.analyze_novel` calls `studio.llm_call` and `studio.CONFIG` at lines 83–84, 150, and 157. Phase 2.4 lists tests, `web_ui.py`, the snapshot script, and the 0.5 test — it does **not** list `import_pipeline.py`. If Rule A is applied to `import_pipeline` but `test_analysis_context.py:48` is not re-pointed (the 2.4 list omits that file), the pipeline calls `llm.llm_call` while the test patches `studio.llm_call`; the fake is bypassed and the test hits the network.
  3. `genre_style_rules` stays in `studio.py` until its later phase and reads bare `BASE` at line 181. `test_fail_safes.py:18–21` patches `studio.BASE`, writes a malformed `genres.json` into `tmp_path`, and asserts `""`. Re-pointing the patch to `core.BASE` leaves `genre_style_rules` reading the real `genres.json`, which is valid, so the assertion fails.
- **Gate visibility:** Gate 1 (suite) goes red at Phase 2; the failures may first appear as real network calls. A test that happens to pass hides the bypass.
- **Fix:** Apply Rule B per consumer, not per moved module. Keep `studio.llm_call`/`studio.BASE` for functions still in `studio.py`; switch `web_ui.py` and `import_pipeline.py` (non-shim modules) and re-point their tests in the same commit. Move `genre_style_rules` to `core` in Phase 2 (it is pure file IO) or record a named exemption keeping its test on `studio.BASE`. Add a test → consumer → patch-target transition table to `REFACTOR_MAP.md`.

### B4. Phase 4.x adds architecture tests that gate 1 forbids

- **Step:** Phase 4.x ("Add the architecture tests ... in `test_architecture.py`").
- **What goes wrong:** Gate 1 (p. 253) requires per-file counts equal to the Phase 0.9 baseline. §10 (p. 302) says "the only intended additions relative to the original suite are the renamed test (0.3) and the fast streaming test (0.5)." A new `test_architecture.py` with at least the import-direction and core-stdlib tests is a third addition in a new file. Nothing in 4.x updates the baseline or §10.
- **Gate visibility:** Gate 1 goes red immediately after 4.x; rule 8 reverts; the architecture tests can never land as specified.
- **Fix:** Make 4.x update the Phase 0.9 baseline table and amend §10 in the same commit, or explicitly exempt `test_architecture.py` from the per-file equality check.

### B5. The shim definition silently removes the documented `python studio.py` entry point

- **Step:** Phase 4, moving `main` to `cli.py`.
- **What goes wrong:** §3.5 (p. 124) and gate 15 (p. 267) allow the shim to contain only explicit named re-exports, `__all__`, and `main` "only if Phase 1 keeps it there." `main` is 135 lines, so §3.2 (p. 99) sends it to `cli.py`. The `if __name__ == "__main__": main()` block at `studio.py:2450–2455` is then not allowed by the shim definition and must be removed. `cli.py` has no specified `__main__` guard. `README.md:20` documents `python studio.py` as the terminal entry point. Both `python studio.py` and `python cli.py` become no-ops.
- **Gate visibility:** None. Gate 4 imports succeed, and gate 15 passes *because* the guard was removed. The regression is invisible until a user runs the documented command.
- **Fix:** Add a `__main__` guard to `cli.py`; if `python studio.py` must keep working, allow a two-line guard in the shim and amend gate 15; add a CLI smoke command to the Phase 4 gate and update `README.md`.

### B6. Gate 5 conflicts with the shim's required named re-exports

- **Step:** Phase 2.3, writing the shim.
- **What goes wrong:** §3.5 requires "explicit named re-exports of every name in the shim surface." The standard idiom is `from core import BASE`, but gate 5 (p. 257) forbids any project module from-importing a guarded name from its defining module, with no shim exemption. The alternative that satisfies gate 5 is assignment (`import core; BASE = core.BASE`), which the plan never states and gate 15's "explicit named re-exports" does not clearly authorize. If the agent chooses from-import, gate 5 is red. If it chooses assignment and also re-exports `EVENT_LOG_LOCK`, gate 10 (p. 262) finds a second `EVENT_LOG_LOCK = ` line and goes red.
- **Gate visibility:** Gate 5 (or 10/15) red on a structurally correct shim; the agent must guess a form the plan does not define.
- **Fix:** Pin the shim form. Recommended: `import core` / `import llm` followed by assignment-style re-exports, no lock re-export unless a consumer needs it; exempt the shim from gate 5; add a gate that the shim contains no `from <module> import <guarded>`.

### B7. The gate suite is not phase-scoped and fails on unmodified Phase 0 code

- **Step:** Phase 0.1, the first numbered step.
- **What goes wrong:** §7 says the gates run "after every numbered step." On the unmodified tree:
  - Gate 15 expects `studio.py` to be a shim; it is the 2,455-line god module, so gate 15 is red.
  - Gate 10 expects the single `EVENT_LOG_LOCK = ` line in `core.py`; it is in `studio.py:346`, so gate 10 is red.
  - Gate 17 expects `threading.Lock()` only in `core.py` and `web_ui.py`'s `GEN_LOCK`; at Phase 0 the lock is in `studio.py`, so gate 17 is red.
  - Gate 4 imports `cli`, which does not exist until Phase 4, so it fails with `ModuleNotFoundError`.
  - Gate 2 needs the snapshot script created in 0.7; gate 3 needs `REFACTOR_MAP.md` from Phase 1. Neither exists at 0.1.
- **Gate visibility:** Multiple red gates on correct, unchanged code at step 0.1. Rule 8 says revert; there is nothing to revert; execution cannot start.
- **Fix:** Add an explicit phase-aware gate matrix: gates 1/9/11 from Phase 0; gate 2 from 0.7; gates 3/8/18 from Phase 1; gate 4 without `cli` until Phase 4; gates 5/6/7/10/13/14/15/16/17 from Phase 2 (or when their artifacts exist). State that a gate whose artifact does not yet exist is skipped, not failed.

## Notes

Ranked by plausibility of a failure; each is optional for the author.

1. **Project-config readers are unassigned.** `project_config`, `project_language`, `project_genre`, and `project_subgenre` (`studio.py:157–177`) are absent from §3.2 and from the Phase 1.1 unassigned list; if Phase 1 puts them in `projects.py` L4, `analysis` L3 (`analyze_scene`, `:1993`), `generation` L3 (`add_scene`, `:2204–2206`), and `chat` L4 (`:2350`) import upward or sideways. Put them in `core` or a new L1 `project_meta.py`.
2. **`genre_style_rules` is unassigned.** `studio.py:180–195` is read by `showrunner_prompt` (`:753`); if Phase 1 puts it in `projects.py` L4, generation L3 goes upward. Assign it to `core`/L1.
3. **The working tree is dirty and `projects/` is tracked.** `projects/` has 125 tracked files, several currently modified (`projects/default/kb/characters/state.json`, `scene_28_meta.json`, `usage_log.jsonl`), alongside unrelated dirty files. Phase 0.2's clean-tree check stops execution until the user commits the analysis fixes and decides the project-data state; the clean check should be scoped to `products/novel_master/`.
4. **Phase 4.y's doc grep rewrites history.** "Any `.md` file that mentions `studio.py`" matches 17 files, including the V1–V3 plans/reviews and `task-*_report.md`; scope the rule to living docs (`README.md`, `novel_studio_master_plan.md`, `ARCHITECTURE.md`) and exclude `docs/superpowers/reviews/` and `*report*.md`.
5. **The 0.5 fake tests the auditor-failure path, not the happy path.** A single fake returning scene text makes `parse_json_robust` raise on the auditor call (`web_ui.py:66–73`), so `audit=None` and state/event paths are skipped; branch the fake on the model argument to return valid audit JSON for call 2.
6. **Gate 2's snapshot baseline can compare against itself.** §0.7 saves hashes in `refactor_snapshots/` but never says they are committed or that the script must not overwrite them; commit the baseline hashes (or record them in `REFACTOR_NOTES.md`) and have gate 2 diff against the immutable copy.
7. **The running web server can flip gate 12.** The server on port 8765 writes tracked `usage_log.jsonl`/state; stop it before Phase 0 and keep it stopped until the refactor is done.
8. **`load_dotenv` has two calls, not one.** `studio.py:342–343` loads both `BASE/.env` and the repo-root `.env`; §3.3 names one. Preserve both and add an `api_keys()` before/after check to Phase 2.
9. **Gate 4's working directory is unspecified.** `import_pipeline.py` has no `sys.path` insert (unlike `web_ui.py`/`backfill_events.py`), so `python -c "import import_pipeline"` from the repo root fails on the baseline; specify `cd products/novel_master` or `PYTHONPATH`.
10. **The `EVENT_LOG_LOCK` consumer list is factually wrong.** `rebuild_state_from_events` (`studio.py:1007–1043`) does not take the lock; only `next_event_id` (`:980`), `append_event` (`:997`), and `append_chat` (`:2251`) do. Correct §2/3.2, and record the unlocked readers (`find_fact_support`, `_nullified_ids`) in `REFACTOR_NOTES.md`.
11. **`generate_one_stream` is left in `web_ui.py`.** It is 116 lines of orchestration (`web_ui.py:23–138`) duplicating `main`; move it to `generation.py` (or a new L3 `pipeline.py`) in Phase 4, or the "no god module" goal is only half met.
12. **Branches do not belong in `generation.py`.** `list_branches`/`current_branch`/`create_branch`/`switch_branch` (`studio.py:1420–1494`) are git/subprocess operations with no generation edge; put them in `projects.py` or a small `vcs.py`.
13. **`canon.py` and `events.py` both parse the event log.** `canon_context` (`studio.py:1888–1902`) duplicates the parser that `events.py` owns; same-layer imports are forbidden, so either add `read_events()` to `core`/L1 or document the duplication as debt.
14. **Gate 17 checks lock presence, not identity.** Add an assertion that every consumer references `core.EVENT_LOG_LOCK`, so a split lock cannot produce duplicate `event_id`s.
15. **The 100-line shim cap is tight against an ~85-name surface.** Specify grouped re-exports and a compact `__all__`, or raise the cap to 120; otherwise gate 15 may be unsatisfiable for a legitimate shim.
16. **`test_architecture.py`'s import-direction test depends on `REFACTOR_MAP.md`.** State that the map is a permanent artifact, or embed the layer table in the test; otherwise deleting the map breaks the suite later.
17. **Reported sizes are stale.** Actual: `web_ui.py` 866 (plan 840), `import_pipeline.py` 171 (plan 158), `index.html` 2357 (plan 2304); `studio.py` 2455 and `main` 135 are correct. Re-measure in 0.1 or soften §2.
18. **The §11 open questions are answerable now.** `projects/` is tracked, `requirements.txt` exists, `backfill_events.py` has no callers (one-time script); only the Phase 5 decision is genuinely human. Resolve the first three in the plan.
19. **The "distinct layer position or removes a cycle" test is unfalsifiable.** Define it as "has a consumer/dependency that forces it above layer N"; as written, `hints`, `projects`, and `chat` can be numbered arbitrarily without meeting it.
20. **`apply_audit_extras` makes `events.py` a grab-bag.** It mutates plot threads, timeline, knowledge, and the NPC registry, none of which is the event log; rename the module to `audit.py` or split the function at the same layer.

## Rejected Findings

These were raised during review and do not survive verification; they are recorded so they are not re-raised.

- **"`BASE = Path(__file__).parent` relocates one directory deeper in `core`."** Invalid: §3.4 requires all modules to live in `products/novel_master/`, so `BASE` is unchanged. The concern only applies if modules move into subdirectories, which the plan forbids.
- **"`backfill_events.py` reads/writes real project data at import."** Invalid: line 16 only constructs a `Path`; no file I/O occurs at import.
- **"`main` never meets the 50-line threshold."** Invalid: p. 99 is a conditional for keeping `main` in the shim, not a target it must meet; at 135 lines it correctly moves to `cli.py`.
- **"Rollback leaves untracked files."** Already handled by §9 (p. 296): restore modified files by path and delete the files the step created, by name.
- **"`requirements.txt` contains pytest, so gate 14 fails."** Invalid: gate 14 checks `core.py`'s imports, not the requirements file.

## Ratings

| Dimension | Rating | Basis |
|---|---|---|
| Structural | 7/10 | All 10 V3 blockers resolved; lower-layer architecture verified; gates 3/5/13 are structurally inconsistent; four upper-layer helpers unassigned |
| Test validity | 6/10 | Rules A/B and the 18 gates are the right design; Phase 2.4 breaks tests on a literal read; 0.5 tests the failure branch; gate 1 conflicts with 4.x |
| Risk | 6/10 | Phase 0 safety net is strong; entry-point regression, tracked project data, and gate 12/server interaction are unaddressed |
| Clarity / executability | 6/10 | Phase 1 checkpoint is clear; gate suite is not phase-scoped; "explicit named re-exports" and the doc-update scope are undefined |
| **Overall** | **6/10** | Fix B1–B7, then re-review the delta |

## Verdict

**Fix the seven blockers before execution.** All are localized: scope two gates (B1, B2), rewrite Phase 2.4 as a per-consumer transition (B3), update the Phase 4 baseline and §10 (B4), preserve the documented entry point (B5), pin the shim form and exempt it from gate 5 (B6), and phase-scope the gate matrix (B7).

After those fixes, the plan's architecture — core/LLM split, Rules A/B, the Phase 1 map checkpoint, and the hard stop after Phase 4 — is sound and worth executing. The defects found here are in gate wording, phase scoping, and transition mechanics, not in the layering itself.
