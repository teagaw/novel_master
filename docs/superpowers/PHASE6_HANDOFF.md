# PHASE 6 HANDOFF BRIEF — read this before doing anything

**Purpose:** You are being asked to use the same session that produced the Novel Studio Modularization Plan v5 to produce **Phase 6 Extensibility Plan v1**. This file is the complete handoff: project, history, current state, constraints, and the exact deliverable. **Do not write implementation code in this turn.** Produce a plan, then submit it for review.

---

## 1. Mission (one paragraph)

The Novel Studio backend has just finished a 5-phase modularization: a 2,455-line `studio.py` god module was split into 14 layered modules behind a 103-line compatibility facade. The user now wants the project to be **easy to extend with new features** — not merely easy to navigate. Phase 6 will add explicit extension points (analysis dimensions, improve options, chat actions, web routes, and LLM providers). Before Phase 6 is built, the user explicitly requires a **fresh review-and-plan loop**: review the existing extensibility design, then write a new, authoritative **V1 plan** for Phase 6. Your job in this session is to produce that plan.

---

## 2. Non-negotiable user requirements (carry these forward)

- Free/free-tier models only. No paid services, no new dependencies.
- The user has full authority over prose. Their edits are canon; the AI learns from them.
- Long-running actions must show progress indicators / ETA.
- Analysis must be critical: 3–5 issues minimum, ratings, point breakdown, editable improvement plan.
- Skills are always loaded and used.
- `analyze_novel` and `analyze_scene` produce the same output format.
- Chat is proposal-only: the user confirms every action; per-scene persistent history.
- Full-output enforcement: complete deliverables, no placeholders, no skipped sections.
- Deletion uses simple confirmation; app opens in Chrome; home page entry (Continue / Start New / Improve).
- **Response style (if continuing in the same mode):** lead with the next action, number multi-step work, restate state, suppress tangents, give concrete time estimates, show visible wins.
- **Process decision recorded 2026-11-30:** Phase 6 does **not** start from `EXTENSIBILITY_DESIGN.md` as an approved build spec. It is an input to a fresh review-and-plan loop. No Phase 6 code until the new V1 plan is reviewed and approved.

---

## 3. Iron-hand blocker rule (applies to every plan you write or review)

> A finding is a blocker only if all three are present: (1) the specific step, or a required step that is absent from the plan; (2) the concrete failure path; (3) how the gates would catch it, or why they would miss it. If the plan has no gates, (3) is how the author would notice.
>
> A finding missing any element is **not** a blocker.

Review output must be exactly three sections: **Blockers** (may be empty), **Notes**, **Unassessed**. A finding missing an element is a Note or Unassessed, never a blocker. Blocker format: **Step:**, **What goes wrong:**, **Gate visibility:**, **Fix:**.

---

## 4. Repository and session facts

| Item | Value |
| --- | --- |
| Workspace | `C:\Users\QQQ\Desktop\JUST MONEY` |
| Product | `products/novel_master/` |
| Branch | `refactor/modularize` |
| HEAD | `7b570ea` — "Phase 4 complete: record final gate results" |
| Tags | `pre-refactor` at `205eee9`; `refactor-phase4-done` at HEAD |
| Frozen data | three pre-existing dirty files under `products/novel_master/projects/` — do not commit or modify them |
| Backup | `C:\Users\QQQ\Desktop\JUST MONEY-backups\pre-refactor\projects` |
| `projects/` checksum | `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files |
| Server | nothing listening on port 8765; keep it stopped |
| Slow test | `test_generate_one_stream` is deselected by `pytest.ini`; never run it against real data |

---

## 5. What the project is

Novel Studio is an AI-assisted novel co-writing studio. The backend generates scenes with a "showrunner" model, audits them with a "state auditor" model, updates canon/state/event logs, supports author edits with reconciliation, analysis with ratings, chat about the work, projects, skills, hints, structure (parts/chapters/scenes), and a terminal plus HTTP UI. The frontend is `web_ui.py` (still a single module; `generate_one_stream` remains there as recorded debt). Models come from OpenRouter via `llm.py`.

---

## 6. Authoritative documents (read these before planning)

| Path | What it contains |
| --- | --- |
| `docs/superpowers/plans/Novel Studio Modularization Plan v5.md` | The authoritative plan that governed Phases 0–4 (374 lines). Its structure — phases, gates, rules, review loop — is the model for the Phase 6 V1 plan. |
| `docs/superpowers/reviews/modularization_plan_v5_review.md` | Zero-blocker review of v5; shows the expected review format and how blockers were resolved. |
| `products/novel_master/REFACTOR_MAP.md` | AST-derived dependency map: 115 definitions with one destination each, call graph, layer JSON block, guarded set, shim surface, transition table, `__all__` lists, module reasons, break-the-mock exemptions. |
| `products/novel_master/REFACTOR_NOTES.md` | Live record of every phase, gate result, decision, debt, and the process decision about Phase 6. |
| `products/novel_master/EXTENSIBILITY_DESIGN.md` | The **input** to the new loop: five extension points, data contract, module changes, guarded-name impact, tests, effort estimates, and non-goals. Treat it as a draft to review, not a spec to execute. |
| `products/novel_master/ARCHITECTURE.md` | Layer diagram, guarded-name convention, frozen-at-import values, shared state, facade definition, known debt. |
| `products/novel_master/layers.json` | Authoritative layer table (16 modules + 2 exempt). |
| `refactor_snapshots/guarded_names.json` | 12 guarded names + external `builtins.input`, with owners, readers, patch-site counts, move phases. |
| `refactor_snapshots/shim_surface.json` | 82-name post-transition facade surface + pre-refactor access list. |
| `refactor_snapshots/transition_table.json` | 58 patch sites with target before/after each phase, consumers, and exemptions. |
| `refactor_snapshots/module_all.json` | `__all__` for every module. |

---

## 7. What has already been done (full commit trail)

- **Phase 0** (8 commits, `c7ccdb1` → `58880d5`): claims verified, backup/checksum, test renames, 5 characterization tests, AST patch inventory, immutable prompt baseline, entry-point smoke record, final baseline.
- **Phase 1** (`83c0732`): read-only dependency map, gate 18 (115/115 names), zero cycles, guarded set, shim surface, transition table, module `__all__` lists. Map sent to human; no Phase 2 until explicit instruction.
- **Design step** (`94aa694`): `EXTENSIBILITY_DESIGN.md` written after the user said they want easy feature addition. Later amended by a process decision: fresh review/plan loop for Phase 6.
- **Phase 2** (`ee87a96`, `e3d8bf6`): `core.py` and `llm.py` extracted. Rules A/B applied to all readers and patches. Both `load_dotenv` calls preserved in order; `llm.py` reads `core.CONFIG` through the module. API_KEY/BASE_URL frozen at import, values verified unchanged.
- **Phase 3** (`5bfef95`, `8a5aff8`, `713fde4`, `155e01f`, `d9724bd`, `b18f775`): `scenes.py`, `skills.py`, `state.py`, `canon.py`, `structure.py`, `events.py`. Guarded `canon_context` patch re-pointed to `canon.canon_context`; guard exemption verified.
- **Phase 4** (`da3d3a5` → `7b570ea`): `analysis.py`, `generation.py`, `hints.py`, `chat.py`, `projects.py`, `cli.py`; 4.w entry replay; 4.x `layers.json` + `test_architecture.py`; 4.y docs; 4.z facade compaction to 103 lines and gate 15 verification. Tagged `refactor-phase4-done`.

---

## 8. Current architecture (what the V1 plan extends)

```
L6  web_ui.py (GEN_LOCK)            cli.py (main, own __main__ guard)
L5  import_pipeline.py
L4  chat.py                         projects.py
L3  analysis.py  generation.py      hints.py
L2  canon.py     structure.py       events.py
L1  llm.py       scenes.py          skills.py    state.py
L0  core.py  (BASE, CONFIG, EVENT_LOG_LOCK, DIMENSION_KEYS, IMPROVE_OPTIONS, paths, pure helpers)
exempt: studio.py (facade), backfill_events.py (script)
```

- Imports point downward only; same-layer imports forbidden. `test_architecture.py` enforces this permanently via `layers.json`.
- **Guarded names:** `BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `DIMENSION_KEYS`, `IMPROVE_OPTIONS` (core); `API_KEY`, `BASE_URL`, `llm_call` (llm); `canon_context` (canon); `_SCENE_FILE_RE` (projects); `ANALYSIS_PLACEHOLDERS` (analysis); `CHAT_ACTIONS` (chat); external `builtins.input`. Every reader uses `import M` then `M.name`; `from M import <guarded>` is forbidden. The facade re-exports no guarded name.
- **Facade:** `studio.py` = 103 lines: grouped unguarded re-exports, `__all__` = 82 names, verbatim `if __name__ == "__main__":` guard calling `main` from `cli`, including the `KeyboardInterrupt` handler that prints `Interrupted. State saved up to last accepted scene.` and exits 0.
- **Shared state:** `core.BASE` (root), `core.CONFIG` (single config load), `core.EVENT_LOG_LOCK` (one definition), `web_ui.GEN_LOCK` (server only), skills live under the active project's `skills/`.
- **Frozen-at-import:** `llm.API_KEY` and `llm.BASE_URL`, evaluated after both `load_dotenv` calls. Do not move config reads into call time.

---

## 9. Verification baseline (the V1 plan must preserve every one)

Run from `products/novel_master` with `python -m pytest -q -p no:cov`: **76 passed, 1 deselected**.

| Gate | Check | Current result |
| --- | --- | --- |
| 1 | Tests match per-file baseline (see `REFACTOR_NOTES.md` §0.9, updated at 4.x) | 76 passed, 1 deselected |
| 2 | `python refactor_snapshots/prompt_snapshot.py` — hashes vs immutable `prompt_baseline.json` | baseline matches |
| 3 | Import direction, from `layers.json` | pass |
| 4 | Fresh-interpreter import of every listed module | 18 modules pass |
| 5 | No `from M import <guarded>` | pass |
| 8 | `hasattr(studio, name)` for all 82 surface names | pass |
| 9 | No data/config file changed by a step | pass (three frozen `projects/` files are pre-existing) |
| 10 | One `EVENT_LOG_LOCK = ` in `core.py` | `core.py:94` |
| 11 | No dependency file changed | pass |
| 12 | `projects/` checksum with the exact Phase 0.2 formula | `30a1c68d…409f`, 125 files, matches backup |
| 13a/13b | No `studio.<moved guarded>`; no bare guarded name without import | pass |
| 14 | `core.py` stdlib-only | pass |
| 15a/15b | Facade: no `import *`, ≤150 lines, `__all__` = surface, no guarded re-export, no definitions beyond guard | pass (103 lines) |
| 16 | Every module's `__all__` covers imported names | pass |
| 17 | Locks: only `core.py` and `web_ui.py`; consumers use `core.EVENT_LOG_LOCK` | pass |
| 18 | Map completeness — **inactive from Phase 2** | historical only |
| 20 | Entry-point replay vs `entry_points.json` | records identical |

Gate scripts available: `refactor_snapshots/gates_phase2.py`, `check_facade.py`, `replay_entry_points.py`, `break_the_mock.py`, `break_the_mock_llm.py`, `check_guard_canon.py`, `check_move.py`, `prompt_snapshot.py`.

---

## 10. Phase 6 input design (summarize, review, do not yet execute)

`EXTENSIBILITY_DESIGN.md` proposes five extension points:

| Point | Home | New guarded names | Effect |
| --- | --- | --- | --- |
| E1 analysis dimensions | `extensions.json` → core-derived `DIMENSION_KEYS` | `core.EXTENSIONS` | One data entry adds a dimension; `analysis_prompt` schema generated from data; **prompt hash changes deliberately in the feature commit**. |
| E2 improve options | `extensions.json` → `core.IMPROVE_OPTIONS` | `core.EXTENSIONS` | One data entry adds an instruction. |
| E3 chat actions | `extensions.json` + handler in `chat.py` | `chat.HANDLERS` | One entry + one handler + one test. |
| E4 web routes | `ROUTES` list in `web_ui.py` | `web_ui.ROUTES` | One tuple adds a route; first-match-wins preserved; `GEN_LOCK` stays. |
| E5 LLM providers | `PROVIDERS` dict in `llm.py` | `llm.PROVIDERS` | One adapter + one entry; separate approval because the call path and frozen values are involved. |

Data file: `products/novel_master/extensions.json`, validated at load (no dynamic imports, no code execution, graceful empty default). Skills and genres are already data-only extension points. Non-goals: arbitrary plugins, package system, config that executes code, data migrations, free changes to prompt text.

Effort estimates in the design: E1 30–45 min, E2 20–30 min, E3 20–30 min, E4 30–45 min, E5 45–60 min.

---

## 11. Your exact deliverable

1. **Review** `EXTENSIBILITY_DESIGN.md` using the iron-hand blocker rule. Write the review to `docs/superpowers/reviews/phase6_extensibility_design_review.md` with exactly three sections: **Blockers**, **Notes**, **Unassessed**. Resolve every blocker by editing the design (or record how the plan will resolve it), then re-review until zero blockers. This mirrors what was done for v5.
2. **Write** `docs/superpowers/plans/Phase 6 Extensibility Plan v1.md`. It must:
   - Be self-contained: restate the goal, non-goals, current architecture, and the rules below so a fresh agent can execute it cold.
   - Follow the v5 structure: scope, decisions, target architecture, numbered phases (6.1–6.5), rules that prevent false greens, execution rules, gates with a phase matrix, risks, rollback, success criteria, open questions, execution order.
   - Keep Phases 2–4's proven rules: Rule A (module-attribute access for guarded names), Rule B (patch targets move with readers), break-the-mock for every moved patch target, named exemptions with invalid values, one numbered step per commit, move-purity gate, frozen prompts, no data/config edits, no new dependencies, gates that cannot run are failures, and stop-and-report on blockers.
   - Define the exact plan amendment: add Phase 6 to the gate matrix, extend §11 decisions (guarded values, no facade re-export of guarded names, prompt changes only in an explicit dimension commit), extend §10 success criteria, and update the Phase 0.9 baseline table when `test_extensibility.py` is added.
   - Specify per-extension-point tests and break-the-mock checks.
   - State the ordering: E1–E4 first, then E5 with a separate human approval; Phase 5 (facade removal / web_ui split) remains a separate decision.
   - Include a mandatory human checkpoint: stop after the plan is written and send it for review. **Do not implement Phase 6.**
3. **Report** the review path and the plan path, plus any blockers found and how they were resolved. End your turn.

---

## 12. Pitfalls already discovered (do not repeat)

- Generated module headers initially omitted `os`, `datetime/timezone`, `Path`, and cross-module imports; gate 1 caught each one. The V1 plan must require an import-complete header check before moving bodies.
- `split_scene_and_choices` belongs to `generation`, not `scenes`; `flag_downstream` belongs to `scenes`, not `events`. Trust `REFACTOR_MAP.md`, not intuition.
- `studio.py` grew to 520 lines after moves because blank gaps were left; it needed an explicit compaction step to reach 103 lines. Phase 6 additions to the facade must keep it ≤150 lines.
- `backfill_events.py` had a local `BASE` that looked like a guarded-name leak; it was renamed to `SCRIPT_DIR`. Avoid reintroducing guarded-named locals in scripts.
- Gate 18 is inactive from Phase 2 onward; running it produces expected failures because the map is historical.
- The three frozen `projects/` files show up in `git diff`; they are pre-existing and checksum-verified, not step changes.

---

## 13. What the external AI must NOT do

- Do not write Phase 6 implementation code in the plan session.
- Do not touch `projects/`, `config.json`, `genres.json`, `characters.json`, or skill markdown.
- Do not add dependencies or paid services.
- Do not re-export guarded names from the facade or use `from M import <guarded>`.
- Do not change prompt strings without treating the prompt-baseline update as an explicit, reviewed feature step.
- Do not start the web server on port 8765.
- Do not run the slow network test against real project data.
- Do not resurrect Phase 5 (facade removal) as part of Phase 6.

---

## 14. Quick start command list (for verification only)

```bash
cd "C:\Users\QQQ\Desktop\JUST MONEY\products\novel_master"
python -m pytest -q -p no:cov
python refactor_snapshots/prompt_snapshot.py
python refactor_snapshots/gates_phase2.py
python refactor_snapshots/check_facade.py
python refactor_snapshots/replay_entry_points.py
```

Expected: 76 passed / 1 deselected, prompt baseline matches, all gates pass, entry-point records identical.

**End of brief.** Produce the review and the V1 plan; stop for human review before any code.
