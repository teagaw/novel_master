# Novel Studio Modularization Plan v2 — EGM Review Report

Reviewed by 4 EGM sub-agents (structural, test-validity, risk, scope/instruction-clarity) against the actual source code and the V1 review.

## Executive Summary

V2 is a **substantial improvement** over V1. It correctly addresses all 9 V1 blockers: `import *` replaced with explicit re-exports, `llm.py` split to keep `core.py` stdlib-only, shared state placement specified, patch targets moved to extraction time, Rules A/B formalized, and scope trimmed. The layering is sound and the "stop after Phase 4" decision point is the plan's strongest risk control.

However, **10 new issues** were found that must be resolved before execution. The most dangerous is the **undeclared `llm.py → core.CONFIG` dependency** (risk of two CONFIG objects → silent false greens) and the **scenes/structure cycle** that V2's layer table implies is one-directional but is actually bidirectional.

---

## Findings by Reviewer

### 1. Structural Review (egm-structural)

**Verified:** `studio.py` is 2455 lines (V2 assumed 2171). All function names/line numbers from the review match the code. Cross-feature edges verified.

**V2 layering (§3.1) — missed edges:**

1. **`delete_scene` ↔ `structure` cycle.** `delete_scene` (2160) calls `_structure_path()` (2169) and `_save_structure()` (2176); `delete_part` (1619) and `delete_chapter` (1659) call `delete_scene` (1630, 1669). V2 only records structure→scenes. This is a cross-layer cycle. Must be resolved in Phase 1 (move structure-mutation into `structure.py`, or pass callback).
2. **`add_scene` is orchestration, not scene IO.** Calls `showrunner_prompt` (2212), `llm_call` (2214), `retrieve_relevant_scenes` (2211). Assigning to L1 `scenes.py` creates upward dependency to L3. Belongs in `generation.py` or `import_pipeline`.
3. **`llm.py` (L0) depends on `core` (L0).** `api_keys()` (356-370) reads `CONFIG` (366). Two L0 modules with dependency violates "same-layer imports forbidden." Either make `llm` L1, or grant `core` foundation status and update AST check.
4. **`parse_json_robust` (837) unassigned.** Pure stdlib helper used by both `analysis` (L3) and `generation` (L3). Sideways import if placed in either. Put in `core`.
5. **`load_state` (540) and `apply_state_updates` (959) unassigned.** Used by `canon` (L1), `events` (L2), `analysis` (L3). Must live in `core` to avoid upward deps.
6. **`project_base` (51) placement conflict.** §3.2 table says core, §3.3 lists under Projects. Resolve to `core`.
7. **`aggregated_feedback_constraints` (1703) → `recent_feedback` unassigned.** If `projects` is L4, `recent_feedback` must sit below it.
8. **`apply_audit_extras` (685) unassigned.** Mutates plot_threads/timeline/knowledge/npc_registry. Assign to `events.py` (L2).
9. **`main` (1046) unassigned.** V2 says `studio.py` "may retain shim and possibly main." Decide now or `studio.py` isn't a thin shim.

**Rule A too narrow:** Only bans `from core import` and `from llm import` for patched/mutable names. But `canon_context` (patched in `test_analysis_context.py:47`) moves to `canon.py`. Consumers must use `import canon; canon.canon_context()`. Generalize Rule A to **every** module defining a patched or mutable name.

**`__all__` requirement adequate** if Phase 1 inventory drives both `__all__` and shim's explicit re-exports. Must include underscore-prefixed names used cross-module (`_structure_path`, `_save_structure`, `_nullified_ids`, etc.).

**New issues V2 introduced:** L0 exception, scenes/structure cycle, misassigned functions.

### 2. Test Validity Review (egm-implementation-readiness)

**Phase 0.3 (rename shadowed test):** Adequate, but needs name convention (`test_clear_chat_removes_file_scene_2` / `_scene_3`) and explicit note that this is a count change (+1 test) with baseline re-recorded after.

**Phase 0.5 (fast test for `generate_one_stream`):** Feasible but underspecified. `generate_one_stream` calls `studio.llm_call` twice (showrunner at web_ui.py:55, auditor at :66). A single mock returning a long scene string with `CHOICES:` block suffices. V2 must state this explicitly. Minimal fixture: only `monkeypatch.setattr(studio, "BASE", tmp_path)` needed (project_base backward-compat branch). Test must be written against `studio.llm_call` in Phase 0.5 then re-pointed in extraction (Rule B). Coverage is happy-path only; name it `test_generate_one_stream_fast`.

**Rule A gate 5 too narrow and ambiguously worded:** Reads as blanket grep that would flag safe imports like `from core import kb_path`. Should target only patched/mutable names (`BASE`, `CONFIG`, `llm_call`, `canon_context`, `EVENT_LOG_LOCK`) and include `canon` module. Also clarify: `kb_path`/`project_base` are not themselves patched but rooted in `BASE` — Rule A only requires module-attribute access for patched names; functions can be imported directly.

**Guard test exemption needed:** `test_analysis_context.py` patches `studio.canon_context` as a guard — `analyze_novel` never calls it. Break-the-mock check assumes mock is on execution path; for this guard, breaking the mock won't make the test fail. V2 must exempt guard-style patches or specify alternate verification.

**Break-the-mock check:** Manual, not automated. Add checklist line per commit. BASE patches "break" into errors (`FileNotFoundError`), not assertion failures — V2 should say "error or failure." Break must target the module the code reads at call time (`core.BASE`), not `studio.BASE`.

**Gate gaps (not caught by current 7 gates):**
1. **Shim-surface completeness:** No gate checks `hasattr(studio, name)` for Phase 1.7's import list. Add gate 8.
2. **Data/config file exclusion:** No gate asserts `git diff --name-only` excludes `projects/`, `config.json`, etc. Add gate 9.
3. **New-dependency check:** Minor; add `git diff` check on dependency files.
4. **`EVENT_LOG_LOCK` singleton:** Not in automated gates. Add permanent grep: `grep -rn "EVENT_LOG_LOCK = "` must return exactly one line in `core.py`.
5. **Adversarial files baseline:** V2's math (47+15+4+2=68) is wrong; default collection includes adversarial files. Phase 0.4 should run `pytest --collect-only` and record per-file counts.

**Prompt snapshot gaps (§0.7):**
- `showrunner_prompt` reads `genres.json` via `genre_style_rules` (studio.py:180-195) using `BASE` directly. V2 must copy `genres.json` into temp BASE or pass `genre=""` to skip. Recommend passing a real genre for fidelity.
- `chat_prompt` stale-check (studio.py:2386-2390): construct ctx with `scene_hash=None` so no stale note appears, or mock `sha256_file` to match. V2 must specify.
- Module-location drift: snapshot script patches `studio.*` during Phases 0-4; after extraction, must patch `core.*`/`chat.*` etc. V2 should state snapshot script is updated per extraction (Rule B analog).

**Baseline timing:** Phase 0.4 recorded before 0.3 (rename) and 0.5 (new test). Gate compares against pre-0.3 count. V2 should state final baseline recorded after all of Phase 0. Slow test safety: already confirmed (needs API key + network); V2 should just record this, not leave as open question.

### 3. Risk Review (egm-codebase-details)

**Most likely failing phase:** Phase 2 (trigger), Phase 4 (cascade). Same as V1.

**Undeclared `llm.py → core.CONFIG` dependency:** `api_keys()` (356-370) reads `CONFIG` (366). If an agent re-loads config.json inside llm.py to "stay independent," two CONFIG objects exist and `monkeypatch.setattr(core, "CONFIG", …)` won't reach llm — silent false green. Blocker-level clarification needed.

**Rollback gaps:**
1. Untracked new files survive file-scoped revert — add per-step "files created" list to commit/checklist.
2. No clean-working-tree precondition — add "confirm clean tree" to 0.2.
3. No backup integrity check — add hash/verify; also confirm whether `projects/` is tracked (slow test mutates `projects/default/scenes/`).

**Import-time side effects insufficiently specified:** `load_dotenv` (342-343) mutates `os.environ`; `CONFIG` (348) reads `BASE/config.json`; `API_KEY` (349) reads `os.getenv`. V2 must specify import order: `import core` first, then `import llm`. `backfill_events.py:16` evaluates `studio.kb_path(...)` at module load — must be in smoke test list explicitly.

**Phase 0.1/0.2:** Stop threshold "if several fail" is vague — recommend "any 2 of the 6 listed core claims." Phase 0.2 adequate if 3 gaps fixed.

**New risks V2 introduced:**
1. More modules = more move steps = more failure points.
2. `__all__` introduction — if an agent omits an underscore name, shim breaks at import.
3. `EVENT_LOG_LOCK` identity — must be in Rule A grep list (currently only core/llm patched names listed).
4. Prompt snapshot determinism — if any other builder has hidden disk read, snapshot drifts. Running twice catches it.

**"Stop after Phase 4" is good mitigation** — strongest risk control. Recommend keeping as hard gate.

### 4. Scope/Instruction Clarity (egm-comprehension)

**Rules mostly fixed, two residual gaps:**
1. Rule A check incomplete — doesn't cover `canon` module (same as structural finding).
2. "No renames" non-goal contradicts Phase 0.3 test rename step. Reword: "No renames of production code; the one test-function rename in 0.3 is required."
3. Rule 4 "do not wait for an answer" easy to misread as "keep going." Clarify: agent ends its turn after emitting report.

**Scope decisions justified, one unassigned deliverable:** `ARCHITECTURE.md` is a success criterion (§10) but no phase owns it. Add step in Phase 4 or 5.2.

**"Stop and report" needs destination:** No specified report location. Recommend: append to `REFACTOR_NOTES.md` under `## Blocked` heading and end turn.

**Phase ambiguities:**
1. Phase 0.4 baseline discrepancy undefined — name files, instruct agent to record actual counts not reconcile precomputed sum.
2. Phase 0.1 stop threshold vague — "any 2 of 6."
3. Phase 0.5 characterization test has no expected behavior — specify capturing mocked llm_call call sequence and yielded chunks.
4. Phase 0.7 "run twice" has no failure action — "if outputs differ, stop and report."
5. Phase 1 "about 60 lines" keeps vague qualifier — define floor or drop "about."

**Phase 1 review checkpoint** should be marked optional/skippable for solo dev.

**Open questions incomplete:** Missing: whether doc updates are completion gate, whether slow test runs every phase or only at phase ends, whether `main` stays in studio.py, whether helper scripts are permanent or throwaway, whether importer rewrites can start before Phase 5.

**Success criteria:** "Thin shim" not measurable — define content (only explicit re-exports plus `main`; no other definitions; ≤100 lines). Other criteria are measurable. "One module + one routes file" aspiration correctly removed from §10.

---

## Consolidated Recommendations (Priority Order)

### Blockers (must fix before execution)

| # | Issue | Source | Action |
|---|-------|--------|--------|
| 1 | `llm.py → core.CONFIG` undeclared dependency | Structural, Risk | Explicitly state `llm.py` imports `core` and uses `core.CONFIG`; specify import order |
| 2 | Scenes/structure cycle (delete_scene ↔ delete_part) | Structural | Resolve in Phase 1: move structure-mutation into `structure.py` or use callback |
| 3 | Rule A doesn't cover `canon.py` (canon_context patched) | Structural, Scope | Generalize Rule A to all modules with patched/mutable names |
| 4 | `EVENT_LOG_LOCK` not in Rule A grep list | Risk | Add to gate 5's target list |
| 5 | "No renames" non-goal contradicts 0.3 test rename | Scope | Reword non-goal |
| 6 | `ARCHITECTURE.md` has no owner phase | Scope | Add step in Phase 4 or 5.2 |
| 7 | "Thin shim" criterion unmeasurable | Scope | Define content (re-exports + main only, ≤100 lines) |
| 8 | Baseline recording timing (pre-0.3 vs post-0.5) | Test | State final baseline recorded after all of Phase 0 |
| 9 | Unassigned functions (add_scene, parse_json_robust, load_state, apply_state_updates, apply_audit_extras, project_base, main, aggregated_feedback_constraints→recent_feedback) | Structural | Assign in Phase 1 |
| 10 | `llm.py` L0→L0 dependency | Structural | Make llm L1, or grant core foundation status |

### High Value (should fix)

| # | Issue | Action |
|---|-------|--------|
| 11 | Gate 5 wording: target patched names only, include canon | Rewrite §7.5 |
| 12 | Guard test break-the-mock exemption | Add to Rule B |
| 13 | Add shim-surface hasattr gate | New gate 8 |
| 14 | Add data/config file exclusion gate | New gate 9 |
| 15 | Add EVENT_LOG_LOCK singleton permanent gate | New gate |
| 16 | Spec generate_one_stream fast test mock (two calls, single fake) | Update §0.5 |
| 17 | Spec prompt snapshot mocks (genre choice, scene_hash=None) | Update §0.7 |
| 18 | Update snapshot script per extraction (Rule B analog) | Add to §0.7 |
| 19 | "Stop and report" needs destination (REFACTOR_NOTES.md, ## Blocked) | Update §5 rule 4 |
| 20 | Phase 0.1 stop threshold: "any 2 of 6" | Update §0.1 |
| 21 | Phase 0.5 characterization test needs expected behavior | Update §0.5 |
| 22 | Phase 0.7 "run twice" needs failure action | Update §0.7 |
| 23 | Clean-tree precondition + backup hash + tracked-status check in 0.2 | Update §0.2 |
| 24 | Per-step "files created" list for rollback | Update §9 |
| 25 | Import order spec (core first, then llm) | Add to §3.2 |
| 26 | Rename spec for shadowed test + count change note | Update §0.3 |
| 27 | Phase 1 "about 60 lines" → define floor or drop | Update §1 exit gate |
| 28 | Phase 1 review checkpoint → mark optional | Update §1 |
| 29 | Add ~5 open questions (doc gate, slow test frequency, main location, helper scripts permanence, importer rewrites timing) | Update §11 |
| 30 | Backfill_events must be in smoke test list | Update §7.4 |

### Defer or Simplify (carry from V1)

| # | Item | Recommendation |
|---|------|----------------|
| 31 | Phase 5 (shim removal + route split) | Defer until Phase 4 stable |
| 32 | Frontend split (index.html) | Out of scope (already decided) |
| 33 | Test file split | Out of scope (already decided) |
| 34 | Route table as dict | Use plain list of tuples (already decided) |

### Not Checked (gaps in review)

- Exact inline `onclick` count in index.html
- Whether `projects/` is git-tracked or untracked
- Whether any non-Python file outside `products/novel_master/` imports `studio`
- Full test-file patch inventory (partial coverage)

---

## Verdict

**V2 is execution-ready after fixing the 10 blockers and the 20 high-value items.** The plan's structure, layering direction, safety rules, and scope decisions are sound. The remaining issues are all *specification gaps* — places where an agent could interpret the plan differently or satisfy a gate trivially. None require architectural rethinking.

The most dangerous failure mode remains the same as V1: **false greens from patch targets not reaching moved code.** V2's Rules A/B are the correct fix, but the gate wording must be tightened to target patched names specifically (not blanket `from core import`), include `canon` alongside `core`/`llm`, and add `EVENT_LOG_LOCK` to the list.

**Recommended scope:** Phases 0-4 deliver ~90% of the benefit. The "stop after Phase 4" decision point is the plan's strongest risk control and should be treated as a hard gate, not a suggestion.