# REFACTOR_NOTES

Novel Studio modularization, plan v5. Started 2026-11-28.

- Git root: `C:/Users/QQQ/Desktop/JUST MONEY`
- Branch: `refactor/modularize`
- Tag: `pre-refactor` -> `205eee9` (same as HEAD at start)
- Baseline commit: `205eee9` "Preserve analysis robustness fixes before refactor"

## Phase 0.1 — claims

| # | Claim | Command | Result | Pass/fail |
| --- | --- | --- | --- | --- |
| 1 | `studio.py` is about 2455 lines | Python line count | 2455 | pass |
| 2 | `pytest.ini` contains `addopts = -m "not slow"` | Read `pytest.ini` | `addopts = -m "not slow"` | pass |
| 3 | `test_clear_chat_removes_file` is defined twice in `test_chat.py` | Regex count of `^def test_clear_chat_removes_file\(` | 2 | pass |
| 4 | `grep -rn "__all__"` finds nothing in `products/novel_master/` | Scan of `.py`, `.json`, `.md`, `.txt`, `.ini` | 0 hits | pass |
| 5 | `llm_call` uses `httpx`; `load_dotenv` runs at import | Source scan | `httpx` present; `load_dotenv(` at lines 342 and 343 | pass |
| 6 | `delete_scene` calls `_structure_path` and `_save_structure` | AST/regex body of `delete_scene` (line 2160) | Both calls present | pass |

Stop conditions: none triggered (claim 5 and claim 6 pass; 6 of 6 pass).

Note on claim 4: it was checked before this file existed. The literal string `__all__` appears in the table above, so re-running that grep now matches this file only.

### Discovery (not claims)

- Every importer of `studio` in the repository (9, all in `products/novel_master/`): `web_ui.py:15`, `import_pipeline.py:4`, `backfill_events.py:14`, `test_studio.py:10`, `test_chat.py:7`, `test_analysis_context.py:6`, `test_adversarial.py:19`, `test_adversarial_novels.py:15`, `test_fail_safes.py:7`. No importer outside this directory.
- `requirements.txt`: exists at `products/novel_master/requirements.txt`.
- `backfill_events.py` callers: none in the repository (references exist only in `docs/`).

## Phase 0.2 — git, server, data safety

- Web server on port 8765: stopped. `Get-NetTCPConnection -LocalPort 8765 -State Listen` returned 0 listeners. It stays stopped until the refactor ends.
- Human prerequisite: satisfied by commit `205eee9`, which committed the pre-existing edits in `studio.py` and `import_pipeline.py` only (63 insertions, 29 deletions). No other files were included.
- Code-scoped clean-tree check: `git status --porcelain -- products/novel_master ':!products/novel_master/projects'` printed nothing (clean).
- `projects/` is tracked: 125 files (`git ls-files products/novel_master/projects`).
- Tracked files under `projects/` are dirty. `git status -- projects/` verbatim:

```text
 M products/novel_master/projects/default/kb/characters/state.json
 M products/novel_master/projects/default/scenes/scene_28_meta.json
 M products/novel_master/projects/default/usage_log.jsonl
```

These files are frozen from here on (gates 9 and 12). They are not committed or reverted.

### Backup

- Path (outside the repository): `C:\Users\QQQ\Desktop\JUST MONEY-backups\pre-refactor\projects`
- File count: 125
- Source and backup checksums match: yes

**Checksum formula (gate 12 must reuse this exactly):** for every regular file under `projects/`, compute SHA-256 of the file bytes and form one line `<posix-relative-path-from-projects>\t<hex-digest>`. Sort the lines by the path field in ordinal order. Join with `\n` and append a trailing `\n`. Compute SHA-256 of the resulting UTF-8 text.

- Recorded checksum: `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f`

## Phase 0.3 — shadowed test

- Verified by reading both bodies: the first definition exercises scene 2 (`append_chat(2, ...)`), the second exercises scene 3 (`append_chat(3, ...)`).
- Renamed to `test_clear_chat_removes_file_scene_2` and `test_clear_chat_removes_file_scene_3`.
- Both pass. The previously hidden test passes, so no production finding and no stop.
- Suite after the rename: 69 passed, 1 deselected (previously 68 passed; the extra test is the one that was shadowed).

## Phase 0.4 — interim collection counts

`python -m pytest --collect-only -q -p no:cov`:

| File | Tests |
| --- | --- |
| `test_studio.py` | 36 |
| `test_chat.py` | 16 |
| `test_adversarial_novels.py` | 6 |
| `test_adversarial.py` | 5 |
| `test_analysis_context.py` | 4 |
| `test_fail_safes.py` | 2 |
| **Total** | **69** |

One test is deselected by `pytest.ini` (`test_generate_one_stream`, slow). It is the only test that needs an API key and network; every collected test is fast and mocked. Gate 1 compares against 0.9, not this table.

## Phase 0.5 — characterization tests

Added `test_characterization.py` with 5 tests. All are fast, mocked, and write only under `tmp_path`:

- `test_generate_one_stream_fast`: fake `llm_call` branches on `json_mode`; asserts call targets/order, terminal `done`, non-empty audit events, a state write under `tmp_path`, and that the real `projects/` tree is byte-for-byte untouched.
- `test_main_entry_point`: scripted `input()` sequence (direction, blank brief, `q`); one scene, two LLM calls, writes under `tmp_path`.
- `test_add_scene_entry_point`: `improve=True` path calls the fake once and writes under `tmp_path`.
- `test_improve_scene_entry_point`: showrunner + auditor calls, snapshot write under `tmp_path`.
- `test_analyze_novel_flat_keys`: fake returns flat keys including `prose_quality`; asserts `llm_error == "Model returned no dimension ratings"`, `llm_enhanced is True`, and the degraded `improvement_plan` recorded as current behavior.

Result: 5 passed. Full suite after 0.5: 74 passed, 1 deselected.

## Phase 0.6 — patch inventory

`python refactor_snapshots/build_patch_inventory.py` parses every `test_*.py` with AST and writes `refactor_snapshots/patch_inventory.json`.

| Target | Count | Pre-0.5 | Delta |
| --- | --- | --- | --- |
| `studio.BASE` | 44 | 43 | +1 |
| `studio.llm_call` | 11 | 6 | +5 |
| `studio.CONFIG` | 1 | - | new (characterization pin) |
| `studio.canon_context` | 1 | - | - |
| `builtins.input` | 1 | - | new (main smoke) |
| **Total** | **58** | | |

Per file: `test_studio.py` 26, `test_characterization.py` 8, `test_chat.py` 8, `test_adversarial_novels.py` 7, `test_adversarial.py` 6, `test_analysis_context.py` 2, `test_fail_safes.py` 1.

The delta is exactly the patches added by 0.5: one `studio.BASE` in the shared pin helper and five `studio.llm_call` patches, one per test. This post-0.5 inventory is the baseline; Phase 1.8 maps each target to its future module.

## Phase 0.7 — prompt snapshot

`python refactor_snapshots/prompt_snapshot.py` pins `studio.BASE` to a temp directory holding a copy of `genres.json`, passes the real genre `Adventure` to `showrunner_prompt`, builds `chat_prompt` with `scene_hash=None`, and covers all five builders.

- Run 1 wrote `refactor_snapshots/prompt_baseline.json`; run 2 matched.
- The script also builds twice in-process and refuses to write on any difference.
- It never overwrites an existing baseline; a mismatch exits 1. Gate 2 diffs against this file.

| Builder | SHA-256 |
| --- | --- |
| `showrunner_prompt` | `debb4cd8308e9a0b6d08db28338c26f22f4e27afc60e3dc9de2009d7df01940b` |
| `auditor_prompt` | `cebee993f2ca5c3f2bfe06b22188bf503daa2f642c9c293a4750c565d9a0ca60` |
| `analysis_prompt` | `5750eb9797bdbbf94306b5bd2d0dc1c92e40c889dd4fb5364fe0c817bff9be5d` |
| `reconciler_prompt` | `4bce732b4c93603a0f876868e6a5b9a079c4deab136aa0cfb42db8541ebf72f2` |
| `chat_prompt` | `7ac64b6d4ae32728a40575b7b80576e902c443bccfb51e534ef26fee1c569e0c` |

## Phase 0.8 — entry points

- Documented entry points: `python studio.py` (`README.md` line 20) and `python web_ui.py` (line 12).
- Safe smoke harness: `python refactor_snapshots/entry_point_smoke.py` writes `refactor_snapshots/entry_points.json`.
  - `import studio`: exit 0, no output.
  - Guard path (`runpy.run_path("studio.py", run_name="__main__")` with `input()` raising `KeyboardInterrupt`): exit 0; stdout ends with `Interrupted. State saved up to last accepted scene.`
- Real console Ctrl+C is unavailable in this non-interactive shell: `CTRL_C_EVENT` delivery timed out, so the guard was exercised through the identical `try/except KeyboardInterrupt` path. The limitation is recorded in `entry_points.json`.
- Gate 20 replays these at 4.w and again at Phase 5.2.

## Phase 0.9 — final baseline (gate 1)

`python -m pytest -q -p no:cov`: **110 passed, 1 deselected** (baseline updated at 4.x for `test_architecture.py`'s 2 tests, at 6.0.7–final-review for 32 extension tests, and at relocation for 2 gate-config tests; was 74 passed at Phase 0.9).

| File | Tests |
| --- | --- |
| `test_studio.py` | 36 |
| `test_chat.py` | 16 |
| `test_adversarial_novels.py` | 6 |
| `test_characterization.py` | 5 |
| `test_adversarial.py` | 5 |
| `test_analysis_context.py` | 4 |
| `test_fail_safes.py` | 2 |
| `test_architecture.py` | 2 |
| `test_extensibility.py` | 32 |
| `test_relocation.py` | 2 |
| **Total** | **110** |

Deselected: `test_generate_one_stream` (slow, network). Every later gate compares against this table.

Gate 12 verification after Phase 0: live `projects/` and the external backup both hash to `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files, matching the 0.2 record. No listener on 8765. The code-scoped tree is clean.

## Phase 0 exit gate

| Item | State |
| --- | --- |
| Six claims checked and thresholds passed | pass (0.1) |
| Server stopped | pass (0 listeners on 8765) |
| Human prerequisite done | pass (`205eee9`) |
| Clean code tree | pass |
| Backup with checksum formula | pass (0.2) |
| Renamed test and new characterization tests passing | pass (0.3, 0.5) |
| Patch inventory written | pass (0.6) |
| Prompt snapshot stable twice with immutable baseline | pass (0.7) |
| Entry points recorded | pass (0.8) |
| Final baseline table written | pass (0.9) |

Phase 0 complete. Phase 1 is read-only and ends the agent's run; Phase 2 starts only on the human's explicit instruction.

## Phase 1 — dependency map (read-only)

Created: `REFACTOR_MAP.md`; `refactor_snapshots/build_refactor_map.py`, `build_refactor_map_md.py`, `gate18_map_completeness.py`; `refactor_snapshots/refactor_map_data.json`, `guarded_names.json`, `shim_surface.json`, `transition_table.json`, `module_all.json`. Modified: this notes file. No runtime file changed.

- 115 definitions (105 functions, 10 globals), each with exactly one destination: core 18, llm 5, scenes 12, skills 6, state 3, canon 2, structure 16, events 5, analysis 12, generation 7, hints 6, chat 10, projects 12, cli 1.
- Derived graph: 125 cross-module call edges, 14 global-read edges, **0** upward/sideways edges. `REFACTOR_MAP.md` §1.4 records the nine candidate placements that would have created one and the placement that breaks it.
- Decisions: `apply_audit_extras` → canon (canon-state writes, not event log); `git_commit_scene` → scenes (`add_scene` L3 calls it, so projects L4 would be upward); branch helpers → projects (git ops, only web_ui calls them); `_SCENE_FILE_RE` → projects (only reader `project_summaries`); `main` → cli (135 lines, exceeds the ≤50-line shim rule).
- Debt recorded, not fixed: the event-log JSONL parse is duplicated in `canon_context`, `rebuild_state_from_events`, and `find_fact_support`/`_nullified_ids`. No shared `read_events()` was introduced (move-only rule).
- Guarded set: 12 names (10 globals plus `llm_call` and `canon_context`) plus external `builtins.input`. Shim surface: 82 unguarded names. Transition table: 58 patch sites with one guard exemption.
- `__all__` listed for 15 destination modules plus the facade; `studio.__all__` equals the 82-name surface.

Gates: 18 = 115/115 names, 0 missing, 0 duplicates; 1 = 74 passed, 1 deselected; 2 = prompt baseline matches; 4 = studio/web_ui/import_pipeline/backfill_events import cleanly; 12 = live and backup `projects/` both hash to `30a1c68d…409f` over 125 files. Gates 9/11 are in scope: the only `projects/` and dependency-file paths in `git diff 58880d5` were already dirty before this step and are unchanged (checksum proves it). Code-scoped status contains only the Phase 1 artifacts.

Phase 1 exit gate: all items pass. Phase 2 starts only on the human's explicit instruction.

## Blocked

Step: Phase 2 onward (new requirement, 2026-11-30).

Request: make it easy to add features without rewriting the whole project.

What goes wrong: plan v5 rule 3 is "move, don't rewrite"; §11 decides frozen prompts and no new abstractions. Extension points (registries for analysis dimensions, LLM providers, chat actions, improve options, and web routes) are new code and a behavior change. Executing Phase 2 as written cannot deliver that request, and adding them inside a move commit would break gate 6 (move purity) and the prompt baseline in gate 2.

Expected versus found: expected = pure extraction into `core`, `llm`, and the derived modules behind a facade; found = a requirement for a pluggable feature surface. No runtime code changed for this request; no plan amendment applied.

Decision (2026-11-30): design first and approve before code. `EXTENSIBILITY_DESIGN.md` written. No runtime code and no plan amendment applied. Phase 6 (extension points) starts only after Phase 4 is green and the design is approved.

## Phase 2.1 — extract `core.py`

Created: `core.py` (210 lines, 18 names, explicit `__all__`); `refactor_snapshots/extract_core.py`, `rewrite_studio_core.py`, `rewrite_readers_core.py`, `break_the_mock.py`, `gates_phase2.py`. Modified: `studio.py`, `import_pipeline.py`, `web_ui.py`, `backfill_events.py`, seven `test_*.py`, `refactor_snapshots/prompt_snapshot.py`, `REFACTOR_MAP.md` (break-the-mock exemptions), this notes file. No config, data, or dependency file changed.

- 18 core names moved verbatim: `BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS` plus 13 unguarded helpers. `studio.py` imports `core`, re-exports only the 13 unguarded names, and declares `__all__` = the 82-name 1.7 surface. 26 guarded reads qualified to `core.<name>`; zero bare guarded loads remain.
- Rules A/B applied in this commit: all 44 `BASE` patches and 1 `CONFIG` patch now target `core`; `import_pipeline.py` uses `core.CONFIG` / `core.DIMENSION_KEYS` / `core.IMPROVE_OPTIONS`; `web_ui.py` uses `core.CONFIG`; `prompt_snapshot.py` pins `core.BASE`. `llm_call` stays on `studio` until 2.2.
- `backfill_events.py` local `BASE` renamed to `SCRIPT_DIR` (one line) to clear gate 13b's ownership check; no behavior change.
- Gates: 1 = 74 passed, 1 deselected; 2 = baseline hashes unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Gate 18 is inactive from Phase 2 and was not used. Gate 4 imports: `core`, `studio`, `web_ui`, `import_pipeline`, `backfill_events` all exit 0.
- Gate 6 (`git diff -M --stat`): 333 insertions / 237 deletions across 14 paths, including three pre-existing frozen `projects/` files. The code-scope additions are the mandated 82-line `__all__` plus 13 grouped re-exports; excluding those, net additions are a handful of import/qualifier lines, well under the 15% threshold.
- Gate 7 break-the-mock: `core.BASE = None` → 43 failed, 31 passed; five BASE-patched tests pass because they only call pure `voice_check`/`npc_check`/`knowledge_check` and never read BASE. They are named exemptions in `REFACTOR_MAP.md` §1.8 with the invalid value used. `core.CONFIG = {}` → 5 failed, no exemptions.
- Extra checks: `core.BASE` resolves to `C:\Users\QQQ\Desktop\JUST MONEY\products\novel_master`, the same absolute path as the old `studio.BASE`. `EVENT_LOG_LOCK` has exactly one definition (`core.py:94`). `studio.BASE_URL = https://openrouter.ai/api/v1`, `studio.API_KEY` set, `api_keys()` returns 1 key — these values were not moved in 2.1 and are unchanged (they move in 2.2).

## Process decision (2026-11-30)

Phase 6 does not start directly from `EXTENSIBILITY_DESIGN.md`. First finish Phases 2.2, 3, and 4, then stop at the Phase 4 hard decision point and run the review-and-plan loop again for Phase 6, because it is one of the most important parts of the work. The approved design is an input to that new loop, not an approved build spec. No Phase 6 code until that new plan is reviewed and approved.

## Phase 2.2 — extract `llm.py`

Created: `llm.py` (113 lines, 5 names, explicit `__all__`); `refactor_snapshots/extract_llm.py`, `rewrite_studio_llm.py`, `rewrite_readers_llm.py`, `break_the_mock_llm.py`. Modified: `studio.py`, `import_pipeline.py`, `web_ui.py`, seven `test_*.py`, `REFACTOR_MAP.md` (new exemption), this notes file. No config, data, or dependency file changed.

- Five llm names moved verbatim: `API_KEY`, `BASE_URL`, `api_keys`, `llm_call`, `log_usage`. Both `load_dotenv` calls preserved in order at the top of `llm.py`, before `API_KEY`; `BASE_URL` reads `core.CONFIG` through the module. No second `config.json` load.
- `studio.py` dropped the llm definitions and the two `load_dotenv` calls, added `import llm`, and qualified six remaining reads (`main`'s `API_KEY` plus five `llm_call` calls) to `llm.<name>`. No bare llm guarded load remains. `studio.__all__` stays the 82-name surface; none of the five names are re-exported.
- Rules A/B applied in this commit: all 11 `llm_call` patches now target `llm.llm_call`; `web_ui.py` and `import_pipeline.py` call `llm.llm_call`.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Gate 4 fresh-interpreter imports: `core`, `llm`, `studio`, `web_ui`, `import_pipeline`, `backfill_events` all exit 0.
- Gate 7 break-the-mock: `llm.llm_call` fake raising → 10 failed; one passing patched test (`test_analyze_novel_ignores_active_project_canon`) is a named exemption in `REFACTOR_MAP.md` §1.8 because `analyze_novel` degrades on LLM errors and the test only checks canon leakage.
- Extra checks: `llm.BASE_URL = https://openrouter.ai/api/v1`, `llm.API_KEY` set, `llm.api_keys()` returns 1 key — identical to the pre-extraction recorded values. Import order held: `core` first, then `llm`.

## Phase 3.1 — extract `scenes.py`

Created: `scenes.py` (180 lines, 12 names, explicit `__all__`); `refactor_snapshots/extract_scenes.py`, `rewrite_studio_scenes.py`, `check_move_scenes.py`. Modified: `studio.py`, this notes file. No config, data, or dependency file changed.

- 12 scenes names moved verbatim: `next_scene_number`, `snapshot_path`, `save_snapshot`, `git_commit_scene`, `feedback_path`, `save_feedback`, `recent_feedback`, `detect_edit`, `retrieve_relevant_scenes`, `flag_downstream`, `scan_for_edits`, `aggregated_feedback_constraints`. `scenes.py` imports only core (stdlib plus `from core import ...`); no guarded name is owned here.
- `studio.py` added a grouped unguarded re-export of the 12 names and kept `__all__` = the 82-name surface. No patch target moved, so Rules A/B required no test or consumer edits and gate 7 break-the-mock was not applicable for this step.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Gate 4 fresh-interpreter imports: `core`, `llm`, `scenes`, `studio`, `web_ui`, `import_pipeline`, `backfill_events` all exit 0.
- Gate 6: `studio.py` shows 16 insertions / 140 deletions; the new file holds the moved bodies. `check_move_scenes.py` compared all 12 function bodies against `HEAD` studio.py byte-for-byte: 12/12 identical, MOVE PURITY PASS.

## Phase 3.2 — extract `skills.py`

Created: `skills.py` (85 lines, 6 names, explicit `__all__`); `refactor_snapshots/extract_skills.py`, `rewrite_studio_module.py`, `check_move.py`. Modified: `studio.py`, this notes file. No config, data, or dependency file changed.

- 6 skills names moved verbatim: `skills_dir`, `list_skills`, `load_active_skills`, `skills_prompt_block`, `save_skill`, `delete_skill`. `skills.py` imports only core (`atomic_write`, `kb_path`) plus `pathlib`; no guarded names owned here.
- `studio.py` added a grouped unguarded re-export and kept `__all__` = the 82-name surface. No patch target moved, so Rules A/B edits and gate 7 break-the-mock were not applicable.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Gate 4: eight modules import cleanly in fresh interpreters, including `skills`.
- Move purity: `check_move.py skills` compared all 6 function bodies against `HEAD` studio.py — 6/6 byte-identical.

## Phase 3.3 — extract `state.py`

Created: `state.py` (82 lines, 3 names, explicit `__all__`); `refactor_snapshots/extract_state.py`. Modified: `studio.py`, this notes file. No config, data, or dependency file changed.

- 3 state names moved verbatim: `load_state`, `apply_state_updates`, `rebuild_state_from_events`. `state.py` imports `json` and `from core import kb_path`; no guarded names owned here.
- `studio.py` added a grouped unguarded re-export and kept `__all__` = the 82-name surface. No patch target moved; Rules A/B edits and gate 7 break-the-mock were not applicable.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Gate 4: nine modules import cleanly, including `state`.
- Move purity: `check_move.py state` — 3/3 function bodies byte-identical to `HEAD`.

## Phase 3.4 — extract `canon.py`

Created: `canon.py` (88 lines, 2 names, explicit `__all__`); `refactor_snapshots/extract_canon.py`, `rewrite_studio_canon.py`, `check_guard_canon.py`. Modified: `studio.py`, `test_analysis_context.py`, `REFACTOR_MAP.md`, this notes file. No config, data, or dependency file changed.

- 2 canon names moved verbatim: `apply_audit_extras`, `canon_context`. `canon.py` imports `json`, core (`atomic_write`, `kb_path`), and `state.load_state`; L2 over state L1 and core L0.
- `canon_context` is guarded: `analyze_scene`'s call in `studio.py` became `canon.canon_context`, the test patch became `monkeypatch.setattr(canon, "canon_context", ...)`, and the facade does not re-export it. Only `apply_audit_extras` is re-exported; `studio.__all__` stays the 82-name surface.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Gate 4: ten modules import cleanly, including `canon`.
- Gate 7 guard exemption verified: making `fake_canon` raise leaves `test_analyze_novel_ignores_active_project_canon` green, proving the guard is not called. The patch target is `canon.canon_context`, so it would fire if `analyze_novel` ever called it.
- Move purity: `check_move.py canon` — 2/2 function bodies byte-identical to `HEAD`.

## Phase 3.5 — extract `structure.py`

Created: `structure.py` (16 names, explicit `__all__`); `refactor_snapshots/migrate_module.py`. Modified: `studio.py`, this notes file. No config, data, or dependency file changed.

- 16 structure names moved verbatim; imports only core (stdlib plus `from core import ...`). `delete_scene` lives here because it needs `_structure_path`/`_save_structure`, breaking the scenes↔structure cycle recorded in `REFACTOR_MAP.md` §1.4.
- `studio.py` added a grouped unguarded re-export; `__all__` stays the 82-name surface. No guarded names owned here, so no Rules A/B edits or break-the-mock.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. `check_move.py structure` — 16/16 byte-identical.

## Phase 3.6 — extract `events.py`

Created: `events.py` (5 names, explicit `__all__`). Modified: `studio.py`, `refactor_snapshots/migrate_module.py` (events header), this notes file. No config, data, or dependency file changed.

- 5 event-log names moved verbatim: `next_event_id`, `append_event`, `apply_proposals`, `find_fact_support`, `_nullified_ids`. `EVENT_LOG_LOCK` stays in core; the moved bodies already read `core.EVENT_LOG_LOCK` from Phase 2.1.
- Gate 1 first failed with `NameError` for `os` and `datetime` because the generated header omitted imports that existed in `studio.py`. Restored `import os` and `from datetime import datetime, timezone` in `events.py` and in the generator header. Bodies remained byte-identical (5/5); no behavior changed.
- `studio.py` re-exports the 5 unguarded names; `__all__` stays the 82-name surface. No guarded names moved, so Rules A/B edits and break-the-mock were not applicable.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Twelve modules import cleanly.

## Phase 4.1 — extract `analysis.py`

Created: `analysis.py` (12 names including guarded `ANALYSIS_PLACEHOLDERS`, explicit `__all__`). Modified: `studio.py`, `refactor_snapshots/migrate_module.py` (handles module-level assignments), this notes file. No config, data, or dependency file changed.

- 12 analysis names moved verbatim; imports canon/llm/state/core (downward). `ANALYSIS_PLACEHOLDERS` is guarded and not re-exported; the other 11 names are re-exported. `__all__` stays the 82-name surface.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Move purity: 11/11 function bodies byte-identical.

## Phase 4.2 — extract `generation.py`

Created: `generation.py` (7 names, explicit `__all__`). Modified: `studio.py`, `refactor_snapshots/migrate_module.py`, this notes file. No config, data, or dependency file changed.

- 7 generation names moved verbatim; imports events/scenes/state/llm/core (downward), no same-layer imports. Re-exported unguarded; `__all__` stays the 82-name surface.
- Gate 1 caught two header mistakes: `split_scene_and_choices` belongs to generation (not scenes), and `showrunner_prompt` needs `genre_style_rules` from core. Both were corrected in the header; moved bodies remained byte-identical (7/7), no behavior change.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass.

## Phase 4.3 — extract `hints.py`

Created: `hints.py` (6 names, explicit `__all__`). Modified: `studio.py`, this notes file. No config, data, or dependency file changed.

- 6 hint names moved verbatim; imports core and scenes (`next_scene_number`) — downward only. Re-exported unguarded; `__all__` stays the 82-name surface.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Move purity: 6/6 byte-identical.

## Phase 4.4 — extract `chat.py`

Created: `chat.py` (10 names including guarded `CHAT_ACTIONS`, explicit `__all__`). Modified: `studio.py`, `refactor_snapshots/migrate_module.py`, this notes file. No config, data, or dependency file changed.

- 10 chat names moved verbatim; imports core/skills/state (downward). `CHAT_ACTIONS` is guarded and not re-exported; the other 9 names are re-exported. `__all__` stays the 82-name surface.
- Gate 1 caught missing `Path` and `os` in the generated header; both restored. Moved bodies remained byte-identical (9/9); no behavior change.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass.

## Phase 4.5 — extract `projects.py`

Created: `projects.py` (12 names including guarded `_SCENE_FILE_RE`, explicit `__all__`). Modified: `studio.py`, `refactor_snapshots/migrate_module.py`, this notes file. No config, data, or dependency file changed.

- 12 project names moved verbatim; imports core/skills (downward). `_SCENE_FILE_RE` is guarded and not re-exported; the other 11 names are re-exported. `__all__` stays the 82-name surface.
- Gate 1 caught a missing `from core import _projects_dir, _active_project_file` in the generated header; restored. Bodies remained byte-identical (11/11); no behavior change.
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass.

## Phase 4.6 — extract `cli.py`

Created: `cli.py` (`main` plus its own `__main__` guard, explicit `__all__`). Modified: `studio.py`, `refactor_snapshots/migrate_module.py`, this notes file. No config, data, or dependency file changed.

- `main` (135 lines) moved verbatim to `cli.py`, which imports project modules and never the facade. `studio.py` re-exports `main` from `cli`; `__all__` stays the 82-name surface, so the existing entry-point guard still calls the same name.
- Gate 1 caught three missing imports (`datetime/timezone`, `apply_audit_extras`, plus the earlier fixes); all restored in the header. The moved body remained byte-identical (1/1).
- Gates: 1 = 74 passed, 1 deselected; 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass. Eighteen modules import cleanly in fresh interpreters.

## Phase 4.w — entry-point replay (gate 20)

Created: `refactor_snapshots/replay_entry_points.py`. No runtime file or data file changed.

- Replayed both 0.8 invocations: `import studio` exits 0 with no output; the `runpy` guard with `input()` raising `KeyboardInterrupt` exits 0 and prints `Interrupted. State saved up to last accepted scene.`
- `records identical: True` against the Phase 0.8 baseline in `refactor_snapshots/entry_points.json`. The baseline file was restored after the replay. GATE 20 PASS.

## Phase 4.x — architecture tests and baseline update

Created: `layers.json` (16 modules + 2 exempt, extracted once from the single JSON block in `REFACTOR_MAP.md`), `test_architecture.py` (2 tests: import direction and core stdlib-only), `refactor_snapshots/extract_layers.py`. Modified: `REFACTOR_NOTES.md` (Phase 0.9 table now 76 tests). No runtime code changed by this step.

- `test_architecture.py` is now the permanent authority for gate 3 (import direction) and gate 14 (core stdlib-only), reading `layers.json` instead of the historical map block.
- Plan §10 already contained the success criterion for these tests, so no plan edit was needed.
- Gates: 1 = **76 passed, 1 deselected** (updated baseline); 2 = prompt baseline unchanged; 3, 5, 9/11, 10, 12, 13a, 13b, 14, 16, 17 = pass.

## Phase 4.z — facade verification (gate 15)

Created: `refactor_snapshots/clean_facade.py`, `refactor_snapshots/check_facade.py`. Modified: `studio.py` (compacted to 103 lines), this notes file. No runtime behavior changed.

- `studio.py` regenerated with only grouped named imports, `__all__`, and the verbatim entry-point guard. No definitions remain; `main` is imported from `cli`.
- Gate 15 checks: ≤150 lines (103), no other definitions, `__all__` equals the 82-name surface, no `import *`, no guarded re-export, guard calls `main`, `main` from `cli`, all 82 surface names present on `studio`. All PASS.
- Gates: 1 = 76 passed, 1 deselected; 20 = entry-point records identical to baseline; 2 = prompt baseline unchanged.

## Phase 4.y — architecture documentation

Created: `ARCHITECTURE.md`; `refactor_snapshots/update_living_docs.py`. Modified: `README.md`, `novel_studio_master_plan.md`, `failsafe_plan.md`, this notes file. No runtime code or data changed.

- `ARCHITECTURE.md` records the layer diagram, the `import module` convention for guarded names, the frozen-at-import behavior of `llm.API_KEY`/`llm.BASE_URL`, where shared state lives, the facade definition, and the two recorded debts.
- Living docs updated: README points to `ARCHITECTURE.md` and calls `studio.py` a facade; the master plan describes the layered modules and the 76-test baseline; the failsafe plan uses `llm.llm_call` / `generation.auditor_prompt`. Report files, review docs, and earlier plan versions were excluded.
- Grep check: no old structure descriptions remain in those three living docs.
- Gates: 1 = 76 passed, 1 deselected; 2 = prompt baseline unchanged.

## Phase 4 completion gate

All Phase 4 steps landed, one commit each: 4.1 analysis, 4.2 generation, 4.3 hints, 4.4 chat, 4.5 projects, 4.6 cli, 4.w replay, 4.x architecture tests, 4.y docs, 4.z facade verification.

Final verification: gate 1 = 76 passed, 1 deselected; gate 2 prompt hashes unchanged; gate 3/5/9/10/11/12/13a/13b/14/16/17 = pass; gate 8 = all 82 surface names present; gate 15a/15b = pass (facade 103 lines, no guarded re-exports, correct `__all__` and guard); gate 20 = entry-point records identical to the Phase 0.8 baseline. Code-scoped tree clean; `projects/` checksum unchanged.

Result: `studio.py` is a 103-line facade; 14 implementation modules exist at layers L0–L6; `EVENT_LOG_LOCK` has one definition in `core`; `ARCHITECTURE.md` and permanent architecture tests are in place. Phase 6 extension points are **not** implemented. Per the recorded process decision, the next step is a fresh review-and-plan loop for Phase 6, not a direct build from `EXTENSIBILITY_DESIGN.md`.

## Informational baseline (before Phase 0.3)

- `python -m pytest --collect-only -q -p no:cov`: 68 tests collected, 1 deselected (`test_generate_one_stream`, slow).
- `python -m pytest -q -p no:cov`: 68 passed, 1 deselected in 6.61s.
- This is informational. Phase 0.9 records the final baseline that gates compare against.

## Phase 6.0.1 — baseline

Branch `phase6/extensibility` created from tag `refactor-phase4-done` (`7b570ea`) in an isolated worktree. The three frozen `projects/` files were restored into the worktree as unstaged data so gate 12 could match the backup; no other file differs from the tag.

Gates run from `products/novel_master`:

- Gate 1: `python -m pytest -q -p no:cov` → **76 passed, 1 deselected**.
- Gate 2: `python refactor_snapshots/prompt_snapshot.py` → baseline matches (five prompt hashes unchanged). Gate 2 uses the legacy hardcoded baseline until step 6.0.5 rewires it.
- Gates 3/5/9/10/11/12/13a/13b/14/16/17: `python refactor_snapshots/gates_phase2.py` → all PASS, including gate 12 checksum `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files, matching the external backup.
- Gate 4: fresh-interpreter `import` of all 18 implementation modules → all exit 0.
- Gates 8 and 15a/15b: `python refactor_snapshots/check_facade.py` → all PASS (103-line facade, 82-name surface, no guarded re-export).
- Gate 20: `python refactor_snapshots/replay_entry_points.py` → records identical, rc 0, baseline restored.
- Gate 6 is not applicable; gate 18 is historical and not run; gate 7 is recorded from earlier phases. Gates 21/23/24/25/26 do not exist until their named steps.

Server on port 8765: not listening. Code-scoped tree clean except the three frozen files. No runtime code or prompt string changed.

## Phase 6.0.5 — prompt baseline index

Created: `refactor_snapshots/prompt_baselines.json` with one seed entry (`name` `default`, `extensions_sha256` `absent-or-default`, `extension_keys` empty, inline prompt hashes, approval `seed`).
Modified: `refactor_snapshots/prompt_snapshot.py` — gate 2 now selects the entry matching the shipped `extensions.json` hash; a missing file or the exact default bytes select the seed. This notes file records the proofs.
Deleted: none.

`prompt_baseline.json` SHA-256 before and after: `e215cd6072efc4a7d8b8fc8978acb3fbb4dfc34f07952cd3243ac879881e2c5f` (byte-unchanged).

Scratch proofs (all passed on copies, no shipped prompt changed): unmodified tree green with the seed entry; a one-character prompt change turns gate 2 red with MISMATCH; an extra approved entry with inline hashes is selected only when its file is shipped; the immutable `prompt_baseline.json` is unchanged. Gate 23(c)'s file-list rule is exempt at this seed-creation commit because it also rewires the selector; from 6.0.6 onward the rule applies without exemption.

## Phase 6.0.6 — header checker (gate 26)

Created: `refactor_snapshots/check_headers.py` and `refactor_snapshots/header_allowlist.json`.
Modified: this notes file. Deleted: none. No runtime module changed.

Binding categories are recorded in `PHASE6_MAP.md`. Command `python refactor_snapshots/check_headers.py <18 module files>` → PASS: every module imports in a fresh interpreter and no unbound name was found outside the allowlist. Scratch proof: a copy of `analysis.py` with `import canon` removed produced a FAIL finding; an unmodified tree stayed green.

The allowlist holds five pre-existing findings with reasons: `llm.py:111 json`, `structure.py:18 re`, and `structure.py:40/61/98 uuid`. Those are true missing imports in untouched functions that are only reached at call time; fixing them would change runtime code in a no-behavior-change step, so they are recorded as debt. Gate 26 still fails on any new unbound name.

## Phase 6.0.7 — characterization tests

Created: `test_extensibility.py` with two tests.
Modified: this notes file (Phase 0.9 baseline table now 78 passed, 1 deselected).
Deleted: none. No runtime code changed.

Test 1 pins that an old-format cache (no signature) is returned as-is by `load_analysis` and by a cache hit in `analyze_scene`, with `llm.llm_call` patched to fail if called. Test 2 pins that an unknown improve-option key is silently dropped by both `import_pipeline.improve_scene` and `generation.add_scene`, while a known key's instruction still reaches the prompt. Both passed on their first run by design: these characterize current behavior rather than drive a change.

## Phase 6.1.1 — loader and fallback

Created: `products/novel_master/extensions.json` (default bytes `{"version": 1}` + LF) and `refactor_snapshots/extensions_default.sha256` (`cedb60dfefb0ead1fa5a3ccb3c68e0ceaf4bb3415df80c79863092f362bd5ab9`).
Modified: `core.py` (pure `load_extensions`, `validate_extensions`, `base_dimension_order`, `build_dimension_order`, `ExtensionsError`, `EXTENSIONS`, `EXTENSION_LIMITS`, `DIMENSION_ORDER`, derived `DIMENSION_KEYS`; import-time fallback logs through `core.log_failure`); `refactor_snapshots/guarded_names.json`, `refactor_snapshots/transition_table.json`, `ARCHITECTURE.md` (three new guarded values); `test_extensibility.py` (5 new loader tests); this notes file (baseline 83).
Deleted: none.

Data field names follow `PHASE6_RECONCILIATION.md`: section `analysis_dimensions`, entry fields `key`/`label`/`prompt_hint`; `default_weight` is rejected. `validate_extensions` takes an optional `path` for the byte cap. The five new tests were RED for missing functions, then GREEN after implementation: default bytes, missing file, named bad entry, append order, collision and oversize.

## Phase 6.1.2 — data-driven schema

Modified: `analysis.py` (new pure `dimension_schema()`; `analysis_prompt` now builds the `dimensions` fragment from `core.DIMENSION_ORDER` plus each extension entry's `label` and `prompt_hint`), `test_extensibility.py` (1 new test), this notes file (baseline 84). Created/deleted: none.

The new test was RED because the schema was hardcoded, then GREEN after the change. Gate 2 still matches the immutable baseline: with default bytes the generated fragment is byte-identical to the old string.

## Phase 6.1.3 — signature, stale marking and retention

Modified: `core.py` (pure `analysis_signature()` and `base_signature()` reading `DIMENSION_ORDER` at call time); `analysis.py` (cache hit requires a matching stored signature, fresh writes store `meta["analysis_signature"]`, `load_analysis` adds JSON-safe stale fields on mismatch, `save_analysis_plan` leaves the stored signature alone); `test_extensibility.py` (4 tests); this notes file (baseline 88). Created/deleted: none.

Three tests were RED for missing signature functions and behavior, then GREEN: signature functions, stale fields serialized with a list of missing dimensions, and a signature mismatch forcing a fresh model call. A fourth test guards that editing an improvement plan preserves the stored signature; it passed on first run because `save_analysis_plan` never wrote a signature.

## Phase 6.1.4 — extension tests

Modified: `test_extensibility.py` (5 new tests plus conditioning of the 6.0.7 characterization), this notes file (baseline 93). Created/deleted: none.

The 6.0.7 cache test now pins `core.DIMENSION_ORDER` to the eight base keys and `core.EXTENSIONS` to empty before building its fixture, so it stays a base-only characterization after 6.1.6 ships a real dimension. New tests cover default derived values, normalization accepting an extension dimension, the minimum-issues prompt instruction, a plan edit leaving a cache stale and still forcing a fresh analysis, and signature stability across two processes. Five guard/pinning tests passed on first run: RED was not applicable because they record current behavior rather than drive new code.

Break-the-mock (gate 7, manual): patching `core.DIMENSION_ORDER = None` and `core.DIMENSION_KEYS = None` makes `analysis.dimension_schema()` raise `TypeError: 'NoneType' object is not iterable`, so the dimension tests fail. Recorded manually because the gate 7 script only accepts `BASE` and `CONFIG`.

## Phase 6.1.5 approval

Human approval line: **approve 6.1.5 point_of_view baseline**. The entry in `refactor_snapshots/prompt_baselines.json` uses that exact string as its `approval` reference. Computed from a scratch copy; the shipped `extensions.json` is still the default bytes and gate 2 still selects the seed entry. The dimension file shipped at 6.1.6.

## Phase 6.2.1 — derived improve options

Modified: `core.py` (base improve options in a pure function, `build_improve_options`, `improve_option_labels`, derived `IMPROVE_OPTIONS`; collision checks use the pure base-options function), `test_extensibility.py` (2 tests), this notes file (baseline 95). Created/deleted: none.

The two tests were RED for missing functions, then GREEN. An import-time `NameError` surfaced because `validate_extensions` referenced the not-yet-derived `IMPROVE_OPTIONS`; the root fix was to compare against `base_improve_options()` instead. Seven base labels are pinned from `PHASE6_MAP.md`, including `Add characters` for the key absent from `index.html`.

## Phase 6.2.2 — E2 tests

Modified: `test_extensibility.py` (2 tests), this notes file (baseline 97). Created/deleted: none.

The tests exercise an extension option through both real readers: `import_pipeline.improve_scene` and `generation.add_scene` each put `clarify_pov`'s instruction into the showrunner prompt; default bytes derive exactly the base options. They passed on first run because the derivation was already implemented at 6.2.1 — they pin behavior rather than drive new code.

Break-the-mock (gate 7, manual): patching `core.IMPROVE_OPTIONS = None` makes the reader expression raise `TypeError: argument of type 'NoneType' is not iterable`, so the option tests fail. Recorded manually because the gate 7 script only accepts `BASE` and `CONFIG`.

## Phase 6.2.3 approval

Human approval line: **approve 6.2.3 clarify_pov baseline**. The entry in `refactor_snapshots/prompt_baselines.json` uses that exact string as its `approval` reference. Computed from the shipped `point_of_view` file plus the `clarify_pov` option; its SHA-256 is `1f2a440218394b7f44d6a5eeb4f0787140cce4de150261a960a467c151afde7e`. Prompt hashes are unchanged from 6.1.5. Shipped `extensions.json` was still the 6.1.6 file and gate 2 selected the 6.1.5 entry.

## Phase 6.2.2a — pre-ship E2 test fix

Modified: `test_extensibility.py` (default-values assertion now uses the derivation from temporary default bytes, not the module-level `IMPROVE_OPTIONS`), this notes file. Created/deleted: none. `extensions.json` was restored by rule 8 to the 6.1.6 bytes (SHA `12f1668d...`), not to the original default.

The first 6.2.4 ship turned gate 21 red because `test_default_derived_values_equal_today` assumed the module-level option map still held only base options. The fix belongs in a test step, not in the feature commit; no runtime code changed.

## Phase 6.2.5 — UI options, stale badge and error display

Modified: `web_ui.py` (pure `extension_options_payload()` and a new read-only `/api/extension_options` route), `index.html` (option checkboxes rendered from that response with `key` as the posted value, stale-analysis badge, extension error text), `test_extensibility.py` (4 tests), this notes file (baseline 101). Created/deleted: none. No existing route or payload shape changed.

The tests were RED for the missing helper and template hooks, then GREEN. Two root-cause fixes were found by tests: the helper first validated normalized sections instead of the raw file (no `version`), then reported an invalid file without its name; it now validates raw JSON and prefixes `extensions.json:` to the error. A stubbed `Handler.do_GET()` proves the new route serves both shipped keys.

## Final review fixes (human directed 2026-12-05)

Human approval line: **fix 2 duplicate schema key (human directed 2026-12-05)**. Both shipped baseline entries use that string as their `approval` reference; their inline `analysis_prompt` hash is now `8d52b1b9fd55eed682a67f2969720cf2edc177adcf1a8d39096f5d627af12322`. No shipped file changed, so no new feature commit was needed. The `clarify_pov` entry's `extension_keys` is now ordered `["point_of_view", "clarify_pov"]`.

Applied: `analysis.py` builds the plain schema from `core.base_dimension_order()` and appends each extension dimension once, removing the duplicate key; `core.py` wraps `UnicodeDecodeError` and `OSError` as `ExtensionsError` so an unreadable runtime file falls back instead of crashing import, and rejects a boolean `version`; `web_ui.py` uses extension dimension labels and treats a missing file as the valid no-extensions state. Seven regression tests were added (duplicate key, invalid UTF-8, boolean version, dimension label, no duplicate options, missing-file error, stale analysis GET serialization). The user deferred reviewer issue 1 (the `prompt_hint` wording) to a separate later change.

Ruling: the code fix and the baseline hash correction are coupled in one commit because gate 2 cannot be green with the old hashes after the schema change; gate 23(c)'s baseline-only rule cannot be satisfied atomically. Cost: this corrective commit touches `analysis.py`, `core.py`, `web_ui.py`, the tests, the index and this notes file together; the human-directed approval line is the safeguard.

## Phase 6.1.4a — pre-ship test fix

Modified: `test_extensibility.py` (two assertions are now independent of the shipped file), this notes file. Created/deleted: none. `extensions.json` was restored to the default bytes by rule 8 after the first 6.1.6 attempt turned gates 21/1 red.

The two failing tests were `test_signature_functions`, which assumed the current dimension order equalled the base order, and `test_default_derived_values_equal_today`, which asserted the module-level `core.DIMENSION_ORDER` rather than the order derived from the default bytes. Both now pin the base order explicitly or derive it from the temporary default file. No runtime code changed; the feature commit will still touch only `extensions.json`.
