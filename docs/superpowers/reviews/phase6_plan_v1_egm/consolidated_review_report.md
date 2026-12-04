# Consolidated Review — Phase 6 Extensibility Plan v1

Review mode: Consolidated all rubrics (EGM Stages 5–9, uninterrupted).
Target: `docs/superpowers/plans/Phase 6 Extensibility Plan v1.md`.
Artifact directory: `docs/superpowers/reviews/phase6_plan_v1_egm/`.
Source reports: `zoom_out_report.md`, `comprehension_report.md`, `critic_report.md`, `intermediate_zoom_out_report.md`, `implementation_readiness_report.md`.
No implementation code was changed. The plan is **not approved as written**.

## 🔴 Blockers (deduplicated)

### B1 — E3 has no confirm-dispatch step; a registered chat action is never invoked
- Sources: Stage 5 B1, Stage 8 B1.
- Fix: Add a Phase 6.3 step defining the confirm path — generic `action.type` → `chat.HANDLERS[type](args)` wired into the real confirmation handler with action type and args — with an explicit approved API baseline update for gate 22. Correct §6.0.3 to map `/api/save_plan` → `analysis.save_analysis_plan`. Alternative: drop handler/confirm invariants and scope E3 to data-validated proposals only.

### B2 — Gate 21 activates before its test file exists
- Sources: Stage 5 B2, Stage 8 B2, Stage 9 readiness B3.
- Fix: Move gate 21 to `6.1.4`, or name `test_extensibility.py` as the target of 6.0.5 with at least one passing test there. Keep `24, 25, 26 | 6.1.1`.

### B3 — Baseline protocol is declarative only: no step creates `prompt_baselines.json` or rewires gate 2
- Sources: Stage 5 B3, Stage 7 design B1, Stage 8 B3, Stage 9 readiness B1, Stage 9 codebase B1.
- Verified fact: only `refactor_snapshots/prompt_baseline.json` exists; `prompt_snapshot.py:16` hardcodes that path.
- Fix: Add a prerequisite step (6.0.x or start of 6.1.1) creating/seeding the index with the current hash and approval record, rewiring `prompt_snapshot.py` to select the latest human-approved baseline, and activating gate 23 only from that step. Add a test that an approved baseline commit leaves gate 2 green while an unapproved hash change leaves it red.

### B4 — Gate 24's "recorded empty default" hash has no recording step or named location
- Sources: Stage 9 readiness B4, Stage 9 style B2.
- Fix: Fix the exact shipped `extensions.json` bytes; record their SHA-256 in a named artifact within 6.1.1; name that artifact in gate 24.

### B5 — Mandatory "Alternatives Considered" section absent
- Sources: Stage 7 design B2 (Blocker); Stage 7 structural Note 1 (same gap as Note).
- Fix: Add an "Alternatives Considered" section with concrete complexity/cost/scalability trade-offs for: code-only registries, reuse of the working skills/genres data-only pattern, and executable config. Before approval.

### B6 — Gate 25 fails at 6.3.1 and 6.4.1: new guarded names are not recorded in their creating commits
- Source: Stage 9 readiness B2.
- Fix: Amend 6.3.1 and 6.4.1 to add `chat.HANDLERS` and `web_ui.ROUTES` rows (owner, readers, patch sites, phase) to `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md` in the same commit.

### B7 — Gate 26's AST undefined-name checker has no creating or identifying step
- Source: Stage 9 readiness B5.
- Fix: Add a numbered step naming the exact checker script and command before gate 26 activates.

### B8 — Step 6.1.1 supplies no string-length limit values
- Sources: Stage 9 style B1; Stage 9 readiness Note 3 (Major).
- Fix: State exact integers (or name the single authoritative file) for key/label/description/instruction limits.

### B9 — Gate 9 is not reconciled with the new `extensions.json`
- Source: Stage 9 codebase B2.
- Fix: In §7, reference v5's narrower gate 9 definition (`projects/`, `config.json`, `genres.json`, `characters.json`, skill markdown) and explicitly exempt `extensions.json` and `refactor_snapshots/` artifacts.

## 🟡 Major findings (not blockers under the iron-hand rule)

1. **Reconciliation contradictions** — §6.0.2 "any difference is stop-and-report" conflicts with pre-recorded deliberate overrides (malformed→empty vs fail-loud, unknown fields dropped vs error, `{"version":1}` vs derived base values, design's same-commit baseline edit vs plan's separate commit). Fix: pre-resolve in a reconciliation artifact or scope 6.0.2 to *unexpected* differences. Sources: Stage 5 Notes 1/9, Stage 7 design Note 1, Stage 7 structural Notes 2/3, Stage 8 Notes 1/6, Stage 9 codebase Note 1, Stage 9 style Note 1.
2. **Rule E / dimension-key representation** — schema reads `core.EXTENSIONS` but tests patch `DIMENSION_KEYS`; set vs ordered list makes hash randomization a stale-cache risk. Fix: name the schema's source object and derive the signature from an explicit ordered base list plus file order. Sources: Stage 5 Notes 3/8, Stage 7 comprehension Note 2, Stage 8 Note 6, Stage 9 readiness Note 2, Stage 9 codebase Note 5.
3. **Break-the-mock mandated but gate 7 absent from active list.** Fix: add gate 7 to the matrix or record why §9's manual checks suffice. Sources: Stage 5 Note 3, Stage 8 Note 2.
4. **Chat test count 15 vs authoritative 16.** Fix: say 16. Sources: Stage 5 Note 9, Stage 7 comprehension Finding 4, Stage 8 structural Note 6, Stage 9 readiness Note 6, Stage 9 codebase Note 3.
5. **Success criterion #3 inaccurate** — claims "no edits outside `extensions.json`" for routes/providers; fix wording. Sources: Stage 5 Note 4, Stage 7 structural, Stage 8 Note 7, Stage 9 readiness Note 7, Stage 9 style Note 1.
6. **Gate 22 has no baseline-update protocol for a deliberately added route.** Sources: Stage 5 Note 2, Stage 8 Note 4.
7. **Progress/ETA and stale-cache display promised with no implementing step** (`index.html` out of scope; synchronous `/api/analyze_scene`). Sources: Stage 5 Note 1, Stage 8 Note 3.
8. **Fail-loud `extensions.json` makes one typo an import-time outage** — open question, needs human decision and mitigation. Sources: Stage 5 Note 6, Stage 8 Note 5.
9. **"Phase 5.1 spec" undefined in 6.0.4** — not in scope, not linked. Sources: Stage 7 comprehension Finding 2, Stage 9 readiness Note 4, Stage 9 style Unassessed 1.
10. **Route matcher representation undefined** — `(method, matcher, handler)` vs design's `(method, path, handler)`. Sources: Stage 7 comprehension Finding 3, Stage 8 Note 9, Stage 9 readiness Note 5.
11. **"Guarded name" never defined in the plan.** Source: Stage 7 comprehension Finding 1.
12. **No consolidated Target Scope & File Boundary table.** Source: Stage 9 codebase Note 2.
13. **§14 execution order never applies the §8 plan amendment.** Source: Stage 9 readiness Note 1.
14. **Acronym EGM, undefined actor ("your agent"), and unlinked authoritative docs.** Sources: Stage 7 comprehension Findings 6–8.
15. **E5 is deliberately step-less** — acceptable only if approval explicitly excludes it. Sources: Stage 7 design Note 4, Stage 9 codebase Note 4.

## 🟢 Nits

Subjective phrasing ("cheap", "over intuition", "with attention to", first-person caveats); metadata conflation on line 3; run-on requirement sentence; two H3 conventions; opaque blocker IDs; "Known" off-scale in risk table; open-ended characterization-test wording; entry-point replay defined after first use; undefined gate 14 / `GEN_LOCK`; stale-cache edge cases; hash algorithm unnamed; uniqueness scoped within sections.

## Traceability matrix

| Raw finding | Consolidated item |
| --- | --- |
| Stage 5 B1; Stage 8 B1 | B1 |
| Stage 5 B2; Stage 8 B2; Stage 9 readiness B3 | B2 |
| Stage 5 B3; Stage 7 design B1; Stage 8 B3; Stage 9 readiness B1; Stage 9 codebase B1 | B3 |
| Stage 9 readiness B4; Stage 9 style B2 | B4 |
| Stage 7 design B2; Stage 7 structural Note 1 | B5 |
| Stage 9 readiness B2 | B6 |
| Stage 9 readiness B5 | B7 |
| Stage 9 style B1; Stage 9 readiness Note 3 | B8 |
| Stage 9 codebase B2 | B9 |
| Stage 5 Notes 1/9; Stage 7 design Note 1; Stage 7 structural Notes 2/3; Stage 8 Notes 1/6; Stage 9 codebase Note 1; Stage 9 style Note 1 | Major 1 |
| Stage 5 Notes 3/8; Stage 7 comprehension Note 2; Stage 8 Note 6; Stage 9 readiness Note 2 | Major 2 |
| Stage 5 Note 3; Stage 8 Note 2 | Major 3 |
| Stage 5 Note 9; Stage 7 comprehension Note 4; Stage 9 readiness Note 6; Stage 9 codebase Note 3 | Major 4 |
| Stage 5 Note 4; Stage 8 Note 7; Stage 9 readiness Note 7; Stage 9 style Note 1 | Major 5 |
| Stage 5 Note 2; Stage 8 Note 4 | Major 6 |
| Stage 5 Note 1; Stage 8 Note 3 | Major 7 |
| Stage 5 Note 6; Stage 8 Note 5 | Major 8 |
| Stage 7 comprehension Note 2; Stage 9 readiness Note 4; Stage 9 style Unassessed 1 | Major 9 |
| Stage 7 comprehension Note 3; Stage 8 Note 9; Stage 9 readiness Note 5 | Major 10 |
| Stage 7 comprehension Note 1 | Major 11 |
| Stage 9 codebase Note 2 | Major 12 |
| Stage 9 readiness Note 1 | Major 13 |
| Stage 7 comprehension Notes 6–8 | Major 14 |
| Stage 7 design Note 4; Stage 9 codebase Note 4 | Major 15 |

## Unassessed (carried forward)

Runtime verification of `[VERIFY]` items; `index.html` hardcoding; `chat_prompt` action enumeration; route expressibility and ephemeral-port feasibility; real cache read/write sites; `IMPROVE_OPTIONS` readers; E5 feasibility; whether any gate scripts beyond the handoff list already exist. The highest-value next check is one direct read of `web_ui.py`, `chat.py`, and `index.html`, which would confirm B1 and resolve several Notes.

## Disposition

Nine blockers, fifteen majors, and a set of nits. The plan must be revised and re-reviewed before implementation. Per the user's process decision, no Phase 6 code may be written until a revised plan is approved.
