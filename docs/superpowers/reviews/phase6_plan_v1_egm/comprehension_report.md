# Stage 6 — Comprehension Test

Target: `Phase 6 Extensibility Plan v1.md`, FeatureRange lines 1–130, DetailedRange lines 131–255.
Reviewer: `egm-comprehension` (Mode: REVIEW, fresh session, no conversation history).

## What this proposes

The document is a v1 execution plan for "Phase 6 Extensibility" of the Novel Studio backend. It adds five extension points — analysis dimensions (E1), improve options (E2), chat actions (E3), web routes (E4) and LLM providers (E5) — driven by a new data file `extensions.json` plus small in-code registries, while keeping all default behavior and prompt hashes byte-identical. It is organized as prerequisites (6.0), one-step-per-commit phases (6.1–6.4), a separately-approved provider phase (6.5), existing gates 1–20 plus new gates 21–26, rules for the executing agent, risks/rollback/success criteria, and it ends with a human approval gate before any code is written. The plan is explicitly provisional: it admits its facts come only from a handoff brief, marks data-shape claims `[VERIFY]`, and defers contradictions to a reconciliation step (6.0.2) where the real design file wins on shape and the code wins overall.

## How the existing system works, per this document

The backend is 16 layered modules (L0 `core` through L6 `web_ui`/`cli`) behind a 103-line `studio.py` compatibility facade, with imports restricted downward by `layers.json` and `test_architecture.py`. `core` owns shared values such as `BASE`, `CONFIG`, `EVENT_LOG_LOCK`, `DIMENSION_KEYS` and `IMPROVE_OPTIONS`; `llm.API_KEY` and `llm.BASE_URL` are "frozen at import", and guarded names must always be read as `module.name` so test patches are visible. Today, adding a dimension, option, action, route or provider means editing several modules and prompt baselines; the plan treats the 76-test baseline, the immutable prompt baseline(s), and the frozen `projects/` data as things that must not change. Phase 5 (facade removal, `web_ui` split) is explicitly out of scope and left as a separate decision.

No section was unparaphrasable. No finding satisfies all three iron-hand blocker elements; all are clarity/self-containment gaps.

## Findings

1. **Severity:** Major
   **Affected Scope:** §2 line 43; §4 Rule A (lines 102–103); §5 rule 1; §6.1.1 (line 145); §6.5 (line 169); §7 gate 25 (line 181); §8 (line 197).
   **Discrepancy Description & Rationale:** "Guarded name" is the backbone of the plan's rules and gates, yet the plan never defines it. It states "Guarded names: 12, plus external `builtins.input`" as if the reader already knows both the definition and the set; the actual definition ("a test patch target or any module-level non-callable value") exists only in `ARCHITECTURE.md`, which the plan neither quotes nor links. A fresh reader cannot tell why `core.EXTENSIONS`, `chat.HANDLERS`, `web_ui.ROUTES` and `llm.PROVIDERS` must be recorded or what Rule A's scope is. Not a blocker: a missing definition, not a step with a concrete failure path that a gate would miss.

2. **Severity:** Major
   **Affected Scope:** §6.0.4 (line 138), against §1 (lines 21, 35) and §5 rule 12 (line 127).
   **Discrepancy Description & Rationale:** The step begins "Using the Phase 5.1 spec", but no such spec is included, named by path, or linked anywhere in the plan — and the plan simultaneously says Phase 5 is a separate decision and not part of Phase 6. A naive reader cannot locate the artifact on which the API snapshot depends, nor tell whether the snapshot format is predefined or must be invented. Not a blocker: the rest of the step specifies the procedure concretely enough to execute.

3. **Severity:** Major
   **Affected Scope:** §6.4.1 (line 164), §3.2 (line 79), §9 (line 208), §12 (line 236); compare `EXTENSIBILITY_DESIGN.md` §5.4.
   **Discrepancy Description & Rationale:** The route contract is stated two ways: the plan says `ROUTES` holds `(method, matcher, handler)` tuples, but "matcher" is never defined (type, construction, or how it expresses query strings/trailing slashes/prefixes), and elsewhere the plan only says "one tuple for a route". The design document it defers to uses `(method, path, handler)`. A fresh implementer cannot tell whether to store a path string or a matcher object. Not a blocker: gate 22 would catch behavioral drift, so this causes rework rather than silent breakage.

4. **Severity:** Major
   **Affected Scope:** §6.3.1 (line 158), versus the baseline the plan itself cites (§2 line 42 and handoff §9 / `REFACTOR_NOTES.md` §0.9).
   **Discrepancy Description & Rationale:** The step asserts "the existing 15 chat tests pass without edits other than patch targets", but the authoritative per-file baseline records `test_chat.py = 16` as part of the 76-test total. A reader cross-checking the plan against its own stated source gets contradictory counts. Not a blocker: gate 1 checks the 76-test total, so a genuinely failing chat test would surface.

5. **Severity:** Nit — "Frozen at import" is used as a known invariant but never defined in the plan (definition lives in `ARCHITECTURE.md`, unlinked).
6. **Severity:** Nit — "EGM review" uses the acronym without expansion.
7. **Severity:** Nit — The plan addresses "your agent" but never identifies that actor (human, implementing subagent, or orchestrator).
8. **Severity:** Nit — Several authoritative documents are named without paths: "the brief", `EXTENSIBILITY_DESIGN.md`, `REFACTOR_MAP.md`, `REFACTOR_NOTES.md`, "the handoff table".
9. **Severity:** Nit — "Entry-point replay" and "the Phase 0.9 baseline table" are used before they are defined at §7/gate 20.
10. **Severity:** Nit — §6.0.4 never names the handler or which fixture data is copied to temp.
11. **Severity:** Nit — "Core stdlib-only gate" (gate 14) and `GEN_LOCK` are referenced without definition or link.

Skipped: the reviewer did not open `test_chat.py` or code; the 15-vs-16 count rests on the handoff/notes baseline. Risk: if the true chat-test count is 15, finding 4 is moot.
