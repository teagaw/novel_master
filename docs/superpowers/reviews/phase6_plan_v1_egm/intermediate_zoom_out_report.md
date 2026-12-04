# Stage 8 — Intermediate Zoom Out Review

Target: `Phase 6 Extensibility Plan v1.md` (full file). Standard: zoom-out-standard.md.
Reviewer: `egm-zoom-out`, Mode: REVIEW, with `zoom_out_report.md`, `comprehension_report.md`, and `critic_report.md` supplied as required context.

## Blockers

### B1 — E3 has no confirm-dispatch step (carried, not mitigated)
- **Scope:** §6.3.1–6.3.3 (lines 158–160), §3.1 `chat_actions.handler` (line 59), §6.0.3 map (line 137).
- **Failure path:** The plan assumes per-action application code exists for `chat.HANDLERS` and that confirming calls exactly one handler. Real confirmation goes through `/api/save_plan` → `analysis.save_analysis_plan`, hardwired to `rewrite_plan` with only `scene` and `plan`. A new action validates and is offered to the model, but confirming never calls its handler — E3 is an architectural dead-end. Adding a generic endpoint is itself blocked by gate 22's immutable `api_baseline.json`, which has no baseline-update route.
- **Gate visibility:** Gate 21's "confirming calls exactly one" test calls `chat.HANDLERS[...]` directly, so it stays green; gate 22 stays empty-diff; chat tests cover parsing only.
- **Fix:** Add a Phase 6.3 step defining the confirm path (generic `action.type` → `chat.HANDLERS[type](args)`), with an explicit approved API baseline update, or drop handler/confirm invariants and scope E3 to data-validated proposals. Correct §6.0.3 to map the real application path.

### B2 — Gate 21 activates before `test_extensibility.py` exists (carried, not mitigated)
- **Scope:** §7 matrix line 190, gate 21 line 177, step 6.1.4 line 148, rule 8 line 123.
- **Failure path:** Gate 21 cannot run at 6.1.1 because its test file does not exist; rule 8 reverts 6.1.1; steps 6.1.2–6.1.4 become unreachable and E1 never lands. Re-verified: no `test_extensibility.py` in the repo.
- **Gate visibility:** Gate 21 red as "cannot run" — visible but spurious; only a plan edit fixes it.
- **Fix:** Move gate 21 to `| 6.1.4`, keep `24, 25, 26 | 6.1.1`, and accept reduced coverage for 6.1.1–6.1.3.

### B3 — Gate 23 depends on a file no step creates, and gate 2 is never rewired (carried, not mitigated)
- **Scope:** matrix line 190, gate 23 line 179, §3.4 line 88, Rule C line 107.
- **Failure path:** `prompt_baselines.json` does not exist, so gate 2/23 cannot run at 6.1.1 and rule 8 reverts. At 6.1.5 a real dimension changes the prompt hash; gate 2 still reads immutable `prompt_baseline.json`, goes red, and rule 8 reverts the human-approved change. Re-verified: only the singular file exists.
- **Gate visibility:** Gate 2/23 red at 6.1.1 and again at 6.1.5 with no way to distinguish approved change from regression.
- **Fix:** Add a prerequisite step creating and seeding `prompt_baselines.json`, rewire `prompt_snapshot.py`/gate 2 to the latest approved baseline, and activate gate 23 only from that step.

## Notes

1. Major — 6.0.2 reconciliation vs §3.1 deliberate overrides; pre-record the three known differences as decided.
2. Major — Rule B break-the-mock mandated but gate 7 absent from §7; §9 still specifies the checks.
3. Major — stale-cache progress/ETA promised with no implementing step; surfaced as Q3, not silently claimed.
4. Major — gate 22 has no baseline-update protocol for a deliberately added route; v1 only patches routes in tests, so deferred.
5. Major — fail-loud `extensions.json` makes one typo an import-time outage; explicit open question Q5.
6. Major — Rule E patch guidance conflicts with schema source and ordered-vs-set dimension keys; gates catch drift.
7. Major — §12 success criterion #3 misstates where routes and providers live.
8. Major — `CHAT_ACTIONS` ↔ `chat.HANDLERS` derivation unmapped by a step; stated gate-21 invariants would catch drift.
9. Nit — route contract `(method, matcher, handler)` with undefined matcher vs design's `(method, path, handler)`.
10. Nit — altitude: five extension points, two baseline files, and six new gates for a goal already partly met by skills/genres; approval gates contain the speculative scope.

## Unassessed

1. Real confirm path in `web_ui.py` and whether any generic dispatch exists (bodies not opened).
2. `index.html` hardcoding of dimensions/options/actions.
3. Whether `chat_prompt` enumerates action types.
4. Ephemeral-port feasibility without editing `web_ui.py`.
5. Whether the route `if`-chain is expressible as tuples.
6. Whether missing ratings raise or zero.
7. Whether four new guarded names change the 12-name set / 82-name surface.
8. E5 call path, frozen values, free-tier adapters (deliberately deferred).

Skipped: no gate/test execution and no `web_ui.py`/`chat.py`/`index.html` reads. Risk: one read of those files would confirm B1 and resolve the UI/progress notes.
