# Novel Studio Modularization Plan v3 — EGM Review Report

Reviewed by 4 EGM sub-agents (structural, test-validity, risk, scope/instruction-clarity) against the actual source code and the V2 review.

## Executive Summary

V3 is **execution-ready after a small set of precision fixes.** All 9 V2 structural blockers and all 10 V2 test/risk/scope blockers are resolved. The layering is sound, Rules A/B are formalized and generalized, the gate set is materially stronger (12 gates, up from 7), and the "stop after Phase 4" decision point remains the plan's strongest risk control.

**However, 7 new issues were found** that must be resolved before execution. The most dangerous is the **`parse_json_robust → DIMENSION_KEYS` upward dependency**: if `parse_json_robust` moves to `core.py` (V3's stated plan) without also moving `DIMENSION_KEYS` (defined in the analysis section at line 1923), `core` would import `analysis` — violating layering, breaking the stdlib-only AST gate, and making the import-direction check fail. The second most dangerous is the **Rule A false-green window**: the grep-based check only catches `from M import name` but misses consumers that keep using `studio.<guarded>` (shim copy) after extraction — the largest silent-regression window.

---

## Findings by Reviewer

### 1. Structural Review (egm-structural)

**V2 blockers — all 6 resolved:**
1. `llm.py → core.CONFIG` — V3 makes llm L1, reads `core.CONFIG` (§3.1 lines 74, 97). ✓
2. Scenes/structure cycle — `delete_scene` moves to `structure.py` (§3.1 line 100). ✓
3. `add_scene` orchestration — goes to `generation.py` (§3.1 line 101). ✓
4. Unassigned functions — Phase 1.1 explicitly lists all (§6 Phase 1, line 217). ✓
5. Rule A too narrow — generalized to all modules with guarded names (§4 lines 133-140). ✓
6. `llm.py` L0→L0 — made L1 (§3.1 line 74). ✓

**`state.py` (new module):** Justified — `load_state` (540) and `apply_state_updates` (959) are used by canon, events, analysis, chat. Only position below all consumers without bloating core. ~38 lines, conflicts with "merge under 40 lines" gate — Phase 1 must document justification. Creates no new cross-layer issues. ✓

**NEW structural issues V3 introduced:**

1. **`parse_json_robust` (core) depends on `DIMENSION_KEYS` (analysis).** `parse_json_robust` (837) references `DIMENSION_KEYS` at line 865; defined at line 1923. If `parse_json_robust` moves to `core.py` without moving the constant, `core` imports `analysis` (upward) — violates layering and breaks stdlib-only AST gate. **Fix:** move `DIMENSION_KEYS` to `core.py` (pure constant) or drop the scoring bonus.
2. **`llm.BASE_URL` is a cached copy of `core.CONFIG`.** `BASE_URL = CONFIG["openrouter_base_url"]` at line 350; used in `llm_call` at 423. V3 says `llm` "reads `core.CONFIG` at call time" (line 11) but only covers `CONFIG`, not `BASE_URL`. If a test patches `core.CONFIG`, `llm_call` still uses stale `BASE_URL`. **Fix:** make `llm_call` read `core.CONFIG["openrouter_base_url"]` at call time, or document `BASE_URL` as independently patched.
3. **`canon_context` guard target must follow the move.** `test_analysis_context.py:47` patches `studio.canon_context` as a guard. V3 Rule B exempts break-the-mock but requires patch to point at `canon.canon_context`. If extraction re-points `studio.canon_context` only via shim re-export, the guard may silently stop firing. **Verify during Phase 2.**
4. **`aggregated_feedback_constraints` / `recent_feedback` ordering unresolved.** V3 defers assignment (line 102). `aggregated_feedback_constraints` (1703) calls `recent_feedback` (509). If `recent_feedback` lands in a module above its caller, upward import. **Fix:** place `recent_feedback` in `scenes.py` (L1, file IO) and aggregator in `generation.py` or `analysis.py` (L3).
5. **`EVENT_LOG_LOCK` consumers must use module-attribute access.** `next_event_id` (979), `append_event` (995), `append_chat` (2248) all use `EVENT_LOG_LOCK`. After extraction, all must reference `core.EVENT_LOG_LOCK`, not `from core import EVENT_LOG_LOCK`. V3 Rule A covers it, but chat (L4) using a core lock is an extra cross-layer edge. **List in Phase 1.2.**
6. **`core.py` stdlib-only check must account for `DIMENSION_KEYS` and `log_usage`.** `log_usage` (450) uses `CONFIG` and `kb_path`. If misplaced, AST gate fails. **Decide placement in Phase 1.**
7. **`main` is ~136 lines (1046-1182), so V3's "≤50 lines" rule sends it to `cli.py`.** Adds a module not in §3.1's layer table. `cli.py` must be classified (L5/L6) and added to import-direction check (gate 3) and smoke test (gate 4).

**`__all__` requirement (§1.9):** Adequate if Phase 1's map is single source of truth and underscore names are explicitly listed. Two gaps:
- No automated gate verifies `__all__` completeness (gate 8 only checks `hasattr(studio, name)` for shim surface). Recommend adding check: `set(__all__)` ⊇ names imported by other project modules.
- Shim re-exports "every name in Phase 1.7 shim surface" regardless of `__all__` — they can diverge. Keep in sync in the map.

**Secondary unassigned helpers:** `retrieve_relevant_scenes` (909), `reconcile_scene` (1282), `apply_proposals` (1338), `apply_reconciliation` (1390), `voice_check` (551), `npc_check` (601), `knowledge_check` (654), `deterministic_scene_checks` (1707), `find_fact_support` (1195), `_nullified_ids` (1224), `flag_downstream` (1242), `scan_for_edits` (1270), `log_usage` (450), `atomic_write` (373), `sha256_file` (390), `log_failure` (353), `next_scene_number` (468), `IMPROVE_OPTIONS` (28). V3 says "every function gets one destination" but doesn't assign these explicitly. Risk: omissions in map → shim `hasattr` gate still passes but callers break.

### 2. Test Validity Review (egm-implementation-readiness)

**V2 recommendations — all 10 addressed:**
1. Gate 5 wording (target patched names + include canon) — Rule A generalized (§4, gate 5). ✓
2. Guard exemption — Rule B (§4, line 145). ✓
3. Shim hasattr gate — Gate 8 (line 260). ✓
4. Data/config exclusion gate — Gate 9 (line 261). ✓
5. EVENT_LOG_LOCK singleton gate — Gate 10 (line 262). ✓
6. generate_one_stream mock spec — Phase 0.5 (lines 189-195). ✓
7. Prompt snapshot mock spec — Phase 0.7 (lines 198-205). ✓
8. Snapshot script update per extraction — Phase 0.7 (line 204). ✓
9. Final baseline after Phase 0 — Phase 0.9 (line 209). ✓
10. Rename spec — Phase 0.3 (line 185). ✓

**NEW test validity issues V3 missed:**

1. **Rule A grep doesn't catch consumers keeping `studio.<guarded>`.** Gate 5 only greps `from M import name`. After extraction, `web_ui.py` still calling `studio.llm_call` (it does today at web_ui.py:55, :66) is a copy, but gate 5 won't flag it. A patch to `llm.llm_call` won't reach `web_ui.generate_one_stream`. **This is the largest silent-regression window.** Fix: add gate — after each extraction, consumers must reference moved guarded names as `core.X`/`llm.X`/`canon.X`, never `studio.X`.
2. **Break-the-mock wording slightly off for data patches.** Gate 7 says "temporarily make the mock raise"; for `BASE` patches (values, not callables), should say "break the mock (for data patches, point BASE at nonexistent path)."
3. **generate_one_stream fast test missing terminal event assertion.** Should assert generator's terminal event is `("done", …)` and no real `projects/` path touched. `git_commit_scene` (486) no-ops without `.git`, so `tmp_path` is safe, but spec should state this.
4. **generate_one_stream wiring note missing.** Both `web_ui.generate_one_stream` and the fast test must move from `studio.llm_call` to `llm.llm_call` in same commit (Rule B analog for test scaffolding).
5. **Prompt snapshot script freshness not gated.** If it keeps patching `studio.BASE` after `BASE` moves to `core`, it silently stops pinning. Gate 2 only compares output hashes, which may still match.
6. **Baseline 0.4 labeled "interim"** — minor clarity suggestion. Gate 1 compares against 0.9 (final), but 0.4 is labeled as collection, not interim discovery.
7. **Remaining gate gaps:**
   - New lock instances: gate 10 counts `EVENT_LOG_LOCK = ` but not `threading.Lock()` elsewhere. Add `grep -rn "threading.Lock()"`.
   - Core stdlib-only: Phase 2 mentions AST check but not in 12 permanent gates.
   - Shim content: gate 8 checks `hasattr` but not "only re-exports + main, ≤100 lines, no import *" until manual Phase 4.z step. Add script gate.
   - Rule A import variants: tighten gate 5 to regex covering aliases/parentheses, or replace grep with AST check for `ImportFrom` nodes.

**What would let a regression slip silently today:**
- Consumer keeping `studio.llm_call`/`studio.CONFIG` after extraction (passes all 12 gates, breaks real patch propagation).
- Hand-edited Rule A list or stale patch inventory.
- Weakened assertion with unchanged test count.
- Forgotten snapshot-script update.

### 3. Risk Review (egm-codebase-details)

**V2 risk findings — all 10 addressed:**
1. `llm.py → core.CONFIG` — V3 explicit (lines 97, 116). ✓
2. Clean-tree precondition — V3 has (line 180). ✓
3. Backup hash verification — V3 has (line 181). ✓
4. Tracked-status check — V3 has (line 179). ✓
5. Import-time side effects spec — V3 has (lines 112-119). ✓
6. Per-step "files created" — V3 has (line 286). ✓
7. Rollback file-scoped — V3 has (line 287). ✓
8. Slow test never runs against real data — V3 has rule 10 (line 160) and 0.2 (line 183). ✓
9. More modules — acknowledged (line 280). ✓
10. `__all__` introduction risk — procedurally addressed (line 217). ✓

**NEW risks V3 introduced:**

1. **`BASE_URL` import-time freezing in `llm.py`.** `BASE_URL = CONFIG["openrouter_base_url"]` (350) evaluated once at import. Patching `core.CONFIG` after import won't update `BASE_URL`. Either make `llm_call` read `core.CONFIG["openrouter_base_url"]` at call time, or document `BASE_URL` as independently patched.
2. **`log_usage` placement unspecified.** Uses `CONFIG` for pricing (450-466). Not in V3's placement table or unassigned list. If it stays in `studio.py` or moves to a module that imports `CONFIG` by value, pricing reads won't follow `core.CONFIG` patches.
3. **`state.py` adds module to AST check.** If the map's L1 row omits `state.py`, AST script won't check it. Must be listed.
4. **`__all__` omission of underscore names.** V3 requires them (lines 135, 217) but the list is long and scattered. Gate 8 checks `hasattr(studio, name)` but not `__all__` completeness. Missing entry won't fail until Phase 5 removes shim.
5. **More modules = more failure points.** V3 adds `state.py`. Mitigation: one module per commit + hard stop after Phase 4. Both present.

**Phase 0.1 threshold too coarse:** "Any 2 of 6 fail → stop." Claims 5 and 6 are load-bearing (if either fails, layer table is wrong). Should be "any 1 of claims 5 or 6 fails → stop" or at least "no load-bearing claim may fail."

**Phase 0.2 adequate** with 3 residual gaps (clean tree, backup hash, tracked status — all addressed in V3). Fast test must also pin `CONFIG` (guarded names).

**"Stop after Phase 4" still strongest risk control.** ✓ Keep as hard gate.

**Backup checksum gate (gate 12):** Adequate for detecting data mutation, but:
- Runs only at phase end, not per step. A data mutation in step 2.3 sits undetected. Gate 9 (data/config exclusion) catches tracked-file changes per step, but if `projects/` is untracked, gate 9 won't see it. Checksum is the only net. **Recommend:** run checksum check after any step that executes the test suite.
- Gate 12 says "projects/ itself is unchanged from the start" but doesn't specify comparison method. Should reuse exact hash formula from 0.2.

### 4. Scope/Instruction Clarity (egm-comprehension)

**V2 scope findings — all 12 addressed:**
1. "No renames" non-goal → reworded (line 32). ✓
2. ARCHITECTURE.md no owner → Phase 4.y (line 240). ✓
3. "Thin shim" unmeasurable → defined (line 127, 296). ✓
4. "Stop and report" no destination → REFACTOR_NOTES.md ## Blocked (line 154). ✓
5. Baseline discrepancy undefined → collect real counts (line 187). ✓
6. 0.1 threshold vague → "any 2 of 6" (line 175). ✓
7. 0.5 no expected behavior → specified (lines 189-195). ✓
8. 0.7 "run twice" no failure action → "stop and report" (line 203). ✓
9. "About 60 lines" vague → "under 40 lines" (line 221). ✓
10. 1.0 checkpoint optional → mandatory (line 219). ✓
11. Open questions incomplete → 4 questions (lines 312-317). ✓
12. Rule 4 misreadable → reworded (line 154). ✓

**NEW scope/instruction issues V3 introduced:**

1. **"About 50 lines or fewer" on main decision** (line 103, 306). Same vagueness fixed for module size but not here. **Fix:** "50 lines or fewer."
2. **Gate 3 dual source-of-truth** (line 255). "reads the layer table from REFACTOR_MAP.md (or a JSON copy)" — who produces JSON, whether committed, which is authoritative unspecified. **Fix:** require single fenced JSON block inside REFACTOR_MAP.md.
3. **File locations unspecified** (lines 166, 215, 154, 286). REFACTOR_NOTES.md and REFACTOR_MAP.md have no paths. **Fix:** state "project root (products/novel_master/)."
4. **Mandatory Phase 1 checkpoint vs autonomous execution** (line 219). Conflicts with §12 "Phases 2-4, one numbered step per turn." **Confirm intent** or add "skip only if human pre-approved" clause.
5. **"And similar" docs list** (line 240). "Update the other docs that describe the old structure (novel_studio_master_plan.md and similar)" leaves doc set undefined. **Fix:** specify grep-based discovery rule.
6. **ARCHITECTURE.md success criterion not fully measurable** (line 299). "Matches final structure; old docs no longer describe old layout" requires human judgment. **Fix:** add objective check (grep for old module names).
7. **Shim's `__all__` unspecified** (line 127). V3 requires `__all__` for every extracted module but says nothing about shim. **Fix:** one line in §3.4.

**Nits:**
- Phase 0.3 rename convention discretionary (line 185). Pin suggestion.
- Phase 0.1 "Record yes/no with evidence" no format (line 166). Add table template.
- Phase 0.8 route inventory for optional Phase 5 sits in Phase 0 (line 207). Consider deferring.
- Gate 6 "roughly equal" fuzzy (line 258). Add concrete ratio.
- Phase 1 exit gate "unless the map justifies it" soft escape hatch (line 221). Require justification in REFACTOR_MAP.md.

**Open questions:** Substantially complete. 4 questions remain. Missing: path conventions, shim `__all__`, which docs count as "old structure" docs. Add 3.

**Over-engineered:** None major. Only candidate: Phase 0.8 route inventory (serves optional Phase 5). Mandatory checkpoint (M4) may be over-conservative.

**Success criteria:** Mostly measurable. "No weakened assertions" (line 293) and "ARCHITECTURE.md matches" (line 299) partially subjective. Tighten per M6.

**Bottom line:** V3 successfully resolves all 12 V2 scope findings. Remaining work is specification tightening (7 major + 6 nits). No new blockers. Execution-ready once applied.

---

## Consolidated Recommendations (Priority Order)

### Blockers (must fix before execution)

| # | Issue | Source | Action |
|---|-------|--------|--------|
| 1 | `parse_json_robust → DIMENSION_KEYS` upward dependency | Structural | Move `DIMENSION_KEYS` to `core.py` or drop scoring bonus |
| 2 | `llm.BASE_URL` cached copy of `core.CONFIG` | Structural, Risk | Make `llm_call` read `core.CONFIG["openrouter_base_url"]` at call time, or document as independently patched |
| 3 | `log_usage` placement unspecified | Risk | Assign explicitly in Phase 1 (uses CONFIG + kb_path) |
| 4 | Rule A doesn't catch consumers keeping `studio.<guarded>` | Test | Add gate: consumers must reference moved guarded names as `core.X`/`llm.X`/`canon.X`, never `studio.X` |
| 5 | "About 50 lines" qualifier on main decision | Scope | Change to "50 lines or fewer" |
| 6 | Gate 3 dual source-of-truth for layer table | Scope | Require single fenced JSON block inside REFACTOR_MAP.md |
| 7 | File locations unspecified (REFACTOR_NOTES, REFACTOR_MAP) | Scope | State "project root (products/novel_master/)" |
| 8 | `aggregated_feedback_constraints`/`recent_feedback` ordering unresolved | Structural | Place `recent_feedback` in scenes.py (L1), aggregator in generation.py/analysis.py (L3) |
| 9 | `cli.py` not in layer table | Structural | Classify (L5/L6), add to gate 3 and gate 4 |
| 10 | Phase 0.1 threshold too coarse for load-bearing claims | Risk, Scope | "Any 1 of claims 5 or 6 fails → stop" |

### High Value (should fix)

| # | Issue | Action |
|---|-------|--------|
| 11 | Break-the-mock wording for data patches | Say "break the mock (for data patches, point BASE at nonexistent path)" |
| 12 | generate_one_stream fast test: add terminal event assertion + wiring note | Update §0.5 |
| 13 | Prompt snapshot script freshness not gated | Add check that patch targets track extracted module |
| 14 | New lock instances gate | Add `grep -rn "threading.Lock()"` should only show core.py |
| 15 | Core stdlib-only AST check not in permanent gates | Add as gate |
| 16 | Shim content not gated until manual Phase 4.z | Add script gate (re-exports + main only, ≤100 lines, no import *) |
| 17 | Rule A import variants (aliases, parentheses) | Tighten gate 5 to regex or replace with AST check |
| 18 | `__all__` completeness gate | Add check: `set(__all__)` ⊇ names imported by other project modules |
| 19 | Shim `__all__` unspecified | One line in §3.4 |
| 20 | Mandatory Phase 1 checkpoint vs autonomous execution | Confirm intent or add "skip only if human pre-approved" |
| 21 | "And similar" docs list | Specify grep-based discovery rule |
| 22 | ARCHITECTURE.md success criterion not measurable | Add objective check (grep for old module names) |
| 23 | Baseline 0.4 labeled "interim" | Minor clarity |
| 24 | Backup checksum cadence | Run after any step executing test suite, not just phase boundaries |
| 25 | `state.py` size conflict with merge-under-40 gate | Phase 1 must document justification |
| 26 | EVENT_LOG_LOCK consumers must use module-attribute access | List as cross-layer edge in Phase 1.2 |
| 27 | Phase 0.3 rename convention discretionary | Pin suggestion |
| 28 | Phase 0.1 "Record yes/no" no format | Add table template |
| 29 | Phase 1 exit gate "unless map justifies it" soft escape | Require justification in REFACTOR_MAP.md |
| 30 | Open questions: add 3 (path conventions, shim __all__, which docs count) | Update §11 |

### Defer or Simplify (carry from V1/V2)

| # | Item | Recommendation |
|---|------|----------------|
| 31 | Phase 5 (shim removal + route split) | Defer until Phase 4 stable |
| 32 | Frontend split (index.html) | Out of scope |
| 33 | Test file split | Out of scope |
| 34 | Route table as dict | Use plain list of tuples |
| 35 | Phase 0.8 route inventory | Consider deferring to Phase 5.1 |

### Not Checked (gaps in review)

- Exact inline `onclick` count in index.html
- Whether `projects/` is git-tracked or untracked
- Whether any non-Python file outside `products/novel_master/` imports `studio`
- Full test-file patch inventory (partial coverage)

---

## Verdict

**V3 is execution-ready after fixing the 10 blockers and applying the 20 high-value recommendations.** The plan has progressively improved across three revisions:

- **V1:** Sound direction, but 9 blockers (shim won't work, patch traps, stdlib contradiction, unassigned functions, etc.)
- **V2:** Fixed all 9, but introduced 10 new issues (llm dependency, scenes cycle, Rule A narrowness, etc.)
- **V3:** Fixed all 10, but introduced 7 new precision issues (parse_json_robust dependency, BASE_URL caching, Rule A grep gaps, etc.)

Each revision has fewer and less severe issues. The remaining problems are all **specification precision gaps** — places where an agent could interpret the plan differently or satisfy a gate trivially. None require architectural rethinking.

The most dangerous failure mode remains **false greens from patch targets not reaching moved code** (the `studio.<guarded>` consumer problem). V3's Rules A/B are the correct fix, but the gate wording must be tightened to catch attribute access through the wrong module, not just `from M import name`.

**Recommended scope:** Phases 0-4 deliver ~90% of the benefit. The "stop after Phase 4" decision point is the plan's strongest risk control and should be treated as a hard gate. Phase 5 (shim removal) should only be attempted after the extracted structure has been used in daily work.