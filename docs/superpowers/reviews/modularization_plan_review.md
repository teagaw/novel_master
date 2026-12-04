# Novel Studio Modularization Plan — EGM Review Report

Reviewed by 4 EGM sub-agents (structural, test-validity, risk, scope/instruction-clarity) against the actual source code.

## Executive Summary

The plan's **direction is correct** (layered extraction, shim for backward compat, mechanical moves). But it has **critical gaps** that would cause silent failures if executed as written:

1. **`import *` shim will not work** — no `__all__` exists anywhere; underscore-prefixed names vanish.
2. **Monkeypatch re-pointing is deferred to Phase 6 but must happen at extraction time** — tests patch `studio.BASE`, `studio.llm_call`, `studio.canon_context`; moved code won't see the patches.
3. **`core.py` cannot be stdlib-only** if it owns `llm_call` (uses `httpx`, `load_dotenv`).
4. **Cross-feature calls exist** that the plan didn't account for (`chat_context → skills_prompt_block`, `create_project → create_style_from_samples → save_skill`).
5. **Many functions have no assigned home** (generation, reconciliation, project management, state, events).
6. **Shared mutable state** (`EVENT_LOG_LOCK`, `BASE`, `CONFIG`, `API_KEY`, `BASE_URL`) has no placement decision.
7. **A shadowed duplicate test** (`test_clear_chat_removes_file` appears twice) masks coverage.

---

## Findings by Reviewer

### 1. Structural Review (egm-structural)

**Line counts wrong:** `studio.py` is ~2400 lines, not 2171. Many functions unlisted in the plan.

**No `__all__` anywhere** in `products/novel_master/`. The shim's `from core import *` will skip every underscore-prefixed name (`_structure_path`, `_save_structure`, `_find_part`, `_find_chapter`, `_default_structure`, `_nullified_ids`, `_validate_action`, `_detect_language`, `_projects_dir`, `_active_project_file`). Some are used cross-module. Fix: explicit named re-exports or define `__all__` per module.

**core.py stdlib contradiction:** `llm_call()` (line 394) uses `httpx`; `load_dotenv` at 342-343. Plan §3.1 says "Layer 0 imports only the standard library" but §3.2 puts `llm_call` in core. Either relax the gate or split `llm.py`.

**Cross-feature edges the plan missed:**
- `chat_context()` (2326) calls `skills_prompt_block()` (2353) → chat (L2) → skills (L2). Sideways import forbidden.
- `create_project()` (218) calls `create_style_from_samples()` (313) → calls `save_skill()` (1739) → project creation depends on skills.
- `delete_part()` (1619) / `delete_chapter()` (1659) call `delete_scene()` (2160) → structure depends on scene IO.

**Unassigned functions** needing a home:
- Generation/prompts: `showrunner_prompt` (734), `auditor_prompt` (814), `reconciler_prompt` (1183)
- Checks: `voice_check` (551), `npc_check` (601), `knowledge_check` (654)
- State/events: `apply_audit_extras` (685), event-log functions (979-1043), reconciliation (1282-1417), branch helpers (1420-1495)
- Project management: `create_project`, `project_base`, `create_style_from_samples`, `aggregated_feedback_constraints` (1703), `deterministic_scene_checks` (1707)
- Scene IO: `add_scene` (2181), `reconcile_scene`, `apply_proposals`, `apply_reconciliation`, `retrieve_relevant_scenes` (909)
- Entry: `main` (1046)

**Shared state with no placement:**
- `EVENT_LOG_LOCK` (346) — used by `next_event_id`, `append_event`, `append_chat`, `rebuild_state_from_events`. Must stay one instance.
- `BASE` (26), `CONFIG` (348), `API_KEY` (349), `BASE_URL` (350) — module globals, tests patch `studio.BASE`.

**Late definition:** `kb_path()` at 2130, referenced widely. `chat_path()` at 39 calls `kb_path()` at call time (fine). Keep in core.

**Patch trap:** Tests patch `studio.llm_call` (test_studio.py:345, 415, 509) and `studio.canon_context` (test_analysis_context.py:47). If moved code does `from core import llm_call`, patching `studio.llm_call` no longer affects it. Must re-point during extraction, not Phase 6.

### 2. Test Validity Review (egm-implementation-readiness)

**"1 deselected" explained:** `pytest.ini:2` sets `addopts = -m "not slow"`. `test_studio.py:115-116` (`@pytest.mark.slow` + `test_generate_one_stream`) hits real LLM via `web_ui.generate_one_stream`. That's the deselected test.

**Shadowed duplicate test:** `test_clear_chat_removes_file` appears at `test_chat.py:32` and `test_chat.py:136`. Python keeps only the last. Scene 2 path is never tested. A regression in `clear_chat` for scene 2 would pass silently. Rename before refactor.

**Real LLM usage:** Only `test_generate_one_stream` (slow-marked, excluded by default). All other tests mock `studio.llm_call`. Streaming generation is effectively un-gated.

**Patch targets:** All `monkeypatch.setattr(studio, ...)` — `BASE`, `llm_call`, `canon_context`. After split, `studio.BASE = tmp_path` won't affect `core.BASE`. Phase 2.3 must re-point to `core.*`.

**Prompt snapshot risks:** Prompt builders are not pure — `showrunner_prompt` reads `genres.json` via `genre_style_rules()`; `chat_prompt` reads disk for stale-check hash. Snapshot must pin `BASE` and mock `kb_path`/`sha256_file`. Must cover all 5 builders: `showrunner_prompt`, `auditor_prompt`, `analysis_prompt`, `reconciler_prompt`, `chat_prompt`.

**API snapshot risks:** Sequential if/elif chain on exact path, first-match-wins. Snapshot only records GET bodies + POST status codes. Won't catch error-message changes, validation boundary changes, or LLM-backed POST regressions. Plan's "mocked LLM calls" not currently supported — snapshot script must inject mocks.

**Recommendations:**
1. Rename duplicate test before Phase 2.
2. Add fast (non-slow) test for `generate_one_stream` with mocked `llm_call`.
3. Record every patch target in Phase 1.8; re-point per extraction.
4. Make prompt snapshot deterministic (pin BASE, mock kb_path/sha256_file).
5. API snapshot: mock `studio.llm_call` globally during POST capture; assert full bodies for representative sample + one invalid input per endpoint.
6. Run suite both with and without `-m slow` for baseline.

### 3. Risk Review (egm-codebase-details)

**Highest-risk phase:** Phase 4 (feature extraction), with Phase 2 as trigger.

**Shared state:**
- `EVENT_LOG_LOCK` (346) used by `append_event`, `next_event_id`, `append_chat`, `rebuild_state_from_events`. Must stay one object in core.
- `CONFIG`, `API_KEY`, `BASE_URL` (348-350) import-time globals; patching `BASE` later won't reload them.

**Path resolution:** `BASE = Path(__file__).parent` (26). `kb_path()` (2130) depends on `project_base()`/`_projects_dir()`/`_active_project_file()`, all rooted in `BASE`. New modules in same dir are fine; subdirectories (`routes/`, `static/`) would break `__file__`-relative paths.

**Frontend (Phase 7):** `index.html` uses inline `onclick` handlers in generated markup (`onclick="acceptImproved(...)"` ~2106, `div.onclick = ()=> editHint(h)` ~2192). ES modules would break these. Plain `<script>` tags preserve behavior but need strict load order. No frontend tests = manual-only verification.

**External imports:** None outside `products/novel_master/` (Python). Internal callers: `web_ui.py`, `import_pipeline.py`, `backfill_events.py`.

**Rollback inadequate:** `git reset --hard` leaves untracked files (partial modules, `__pycache__`, snapshots). Repo root is the git repo, not `products/novel_master/`. If `projects/` is tracked, reset can revert data. Recommend file-scoped removal, not `git clean -fdx`.

### 4. Scope + Instruction Clarity (egm-comprehension)

**Over-engineered for solo dev:**
- Phase 0.7 API snapshot before Phase 5 — defer to Phase 5 or reduce to status codes.
- Phase 0.6 prompt snapshot — keep but simplify to hashed strings.
- Phase 8.1 test split — skip unless needed.
- "No file over 600 lines" — vague, contradicts "cohesive 700-line module beats forced split."
- Route table — use plain list of tuples, not dict.

**Phase 7 frontend split:** Defer or CSS-only first. Most benefit lands after Phase 4.

**Rules need rewording:**
- Rule 3 "Verify with a diff" → specify command and what "identical" means.
- Rule 4 "Ask first" → agent can't ask; redefine as "stop and report."
- Rule 1 "One step at a time" → clarify commit granularity (one commit per numbered step).

**Ambiguities/gaps:**
1. **Shim vs monkeypatch** — biggest false-green trap. Patch targets must migrate at extraction time, not Phase 6.
2. **`BASE` location** — `kb_path`, `project_base`, `_projects_dir`, `_active_project_file` must all live in `core.py`. `load_dotenv` and `CONFIG` import-time side effects must be noted.
3. **Shared locks** — `EVENT_LOG_LOCK` in core, `GEN_LOCK` stays in web_ui.
4. **`import *` / `__all__`** — decide upfront: define `__all__` per module, explicit re-exports in shim.
5. **Baseline discrepancy** — explained by pytest.ini. Phase 0 should just run and record.
6. **Phase 7.5 loading model** — resolve before Phase 7 starts.
7. **Phase 4 order** — allow reordering if call graph says so.

**Success criteria:** Measurable ones are good. "600 lines," "manual checklist passes," "new feature in one module" are soft/aspirational.

**Bottom line:** Worth doing Phases 0-4. Defer/simplify Phase 5 API snapshot, Phase 7 (or CSS-only), Phase 8.1, 600-line cap. Must fix monkeypatch/shim, BASE placement, lock placement, rule wording before execution.

---

## Consolidated Recommendations (Priority Order)

### Must Fix Before Execution (Blockers)

| # | Issue | Source | Action |
|---|-------|--------|--------|
| 1 | `import *` shim won't work without `__all__` | Structural | Define `__all__` in every new module; use explicit re-exports in shim |
| 2 | Monkeypatch re-pointing deferred to Phase 6 | Structural, Test, Scope | Move patch re-pointing into each extraction step (Phase 2-4) |
| 3 | `core.py` can't be stdlib-only with `llm_call` | Structural | Relax gate or split `llm.py` |
| 4 | Shared state (`EVENT_LOG_LOCK`, `BASE`, `CONFIG`) has no placement | Structural, Scope | `EVENT_LOG_LOCK` → core; `BASE`/`CONFIG`/`API_KEY`/`BASE_URL` → core; `GEN_LOCK` stays in web_ui |
| 5 | `BASE`/`kb_path`/`project_base` placement unspecified | Scope | All in core.py |
| 6 | Shadowed duplicate test (`test_clear_chat_removes_file`) | Test | Rename before Phase 2 |
| 7 | Cross-feature calls (`chat→skills`, `create_project→skills`) | Structural | Resolve by moving shared capability down a layer |
| 8 | Many unassigned functions (generation, reconciliation, project mgmt) | Structural | Add modules or assign to existing ones in Phase 1 |
| 9 | Rules 3/4/1 not agent-executable | Scope | Reword with specific commands and stop-and-report semantics |

### Should Fix (High Value)

| # | Issue | Action |
|---|-------|--------|
| 10 | Prompt snapshot must pin BASE + mock kb_path/sha256_file; cover all 5 builders | Update Phase 0.6 |
| 11 | API snapshot should mock llm_call; assert full bodies for representative sample | Update Phase 0.7 / Phase 5 |
| 12 | Add fast test for `generate_one_stream` with mocked llm_call | Phase 0 |
| 13 | Rollback must be file-scoped, not `git reset --hard` | Update Phase 8 |
| 14 | Phase 4 order should allow reordering per call graph | Update Phase 4 |
| 15 | Phase 7.5 loading model decision must be made before Phase 7 | Resolve open question 5 |

### Should Defer or Simplify

| # | Item | Recommendation |
|---|------|----------------|
| 16 | Phase 0.7 full API snapshot | Defer to Phase 5; keep route inventory (0.8) now |
| 17 | Phase 7 frontend split | Defer entirely or CSS-only first; plain scripts (not ES modules) |
| 18 | Phase 8.1 test file split | Skip unless needed |
| 19 | "No file over 600 lines" success criterion | Reword as "no god file remains" |
| 20 | Route table as dict | Use plain list of tuples |

### Not Checked (Gaps in Review)

- Exact inline `onclick` count in index.html (grep not available during review)
- Whether `projects/` is git-tracked or untracked
- Full test-file patch inventory (partial coverage across 4 files)
- Whether any non-Python file outside `products/novel_master/` imports `studio`

---

## Verdict

**The plan is sound in principle but not executable as written.** The 9 blockers must be resolved in the plan document before any agent attempts execution. The most dangerous failure mode is the monkeypatch/shim contradiction: tests would pass while code is broken, giving false confidence across all phases.

**Recommended scope:** Phases 0-4 deliver ~90% of the benefit. Phases 5-8 can be deferred independently. Do not attempt Phase 7 (frontend split) without frontend tests.
