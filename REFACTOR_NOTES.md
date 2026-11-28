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

## Informational baseline (before Phase 0.3)

- `python -m pytest --collect-only -q -p no:cov`: 68 tests collected, 1 deselected (`test_generate_one_stream`, slow).
- `python -m pytest -q -p no:cov`: 68 passed, 1 deselected in 6.61s.
- This is informational. Phase 0.9 records the final baseline that gates compare against.
