# Round 6 — Design stage report

**Reviewer:** `egm-design` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 7, lines 1–457
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 0 blockers, 8 notes, 3 unassessed.

## Blockers

None.

## Notes

1. **CUJ 6 sequencing prose.** CUJ 6 (line 283) says "run the gates on the clean tree, then commit." The 30 skill edits make gates 9/11 red until committed, but lines 196, 352, and 354 explicitly document that red-then-green order and the gate itself blocks the pre-commit run. This is contradictory sequencing prose, not an uncaught path.
2. **Layer-table wording.** Current `layers.json` and `REFACTOR_MAP.md` §1.3 have `core: 0`, while lines 81, 195, 356, and 358 say `core` "stays at `-1`". The target values (`core: -1`, `learning: 0`) are explicit, and gate 3 (`gates_phase2.py:62`) plus `test_architecture.py` reject any same-layer `learning -> core` import, so a missed edit fails loudly.
3. **Fixture lesson metadata placement.** Line 348 writes `target: both` and `priority: 1` into the fixture lesson version file while line 154 says lesson files carry only `name`. Line 348 also requires asserting the selector returns the fixture, and gate 2 pins the rendered block, so a loader mismatch fails gate 2 instead of silently changing prompts.
4. **Fixture skill trigger.** The fixture skill's `trigger` is unspecified at line 348. If it is neither core nor triggered it will not render, but the selector-returns-fixture assertion catches that immediately at gate 2.
5. **Dormant baseline entries.** Gate 2 checks only the entry matching the shipped `extensions.json`, so an error in the `default` or `point_of_view` hashes surfaces only when that entry becomes selected. Line 350 supplies the per-entry render context and the live entry is gated; this is manual-step risk.
6. **Route meta parse before apply.** `/api/apply_proposals` "loads the meta" at line 342 and could fail on malformed JSON before `apply_reconciliation`'s own meta try at line 332. The route only needs existence/404, `apply_reconciliation` owns parsing, and line 370 adds a bad-meta apply test, so the plan expects that path to be covered.
7. **Legacy `skills_sig` after curation.** A prefixless or absent `skills_sig` keeps an old analysis fresh after curation (lines 334, 376). The plan explicitly defines that as legacy-valid and updates `test_extensibility.py` to test it, so it is deliberate compatibility behavior.
8. **`import_pipeline.py:94` anchor.** The existing `skills_prompt_block` call spans lines 93–94, but the plan also gives the function line (85) and the G2 grep catches stale `analyze_novel` references, so this is citation precision only.

## Unassessed

- Human approval of the narrowed prompt-freeze interpretation recorded in `goldfish_review_report_round5.md` (line 176): the file was not supplied and was not read, so that authorization claim is unverified.
- Whether the definitions available at step 2 can exactly reproduce the historical render for inactive baseline entries from their stored `extension_keys` and `extensions_sha256` alone, since `prompt_baselines.json` does not store the old `extensions.json` bodies.
- Skipped executing gates/tests and reading prior-round reports; the main residual risk is that the line 176 human-approval claim is unsupported in the supplied material.
