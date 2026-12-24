# Round 7 — Structural stage report

**Reviewer:** `egm-structural` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 9, lines 1–459
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 0 blockers, 4 notes, 0 unassessed.

## Blockers

None.

Structurally verified clean: heading hierarchy is sequential (H1 → H2 → H3, no skipped levels); every `feature-spec-standard.md` mandatory section is present under its expected heading (Problem Statement, Goals & Non-Goals, Proposed Architecture, Alternatives Considered, Risks & Mitigations); tables and code fences are well formed; all `§` anchors and Related Documents paths resolve.

## Notes

1. **`guarded_names.json` partial fields (line 364).** `LEARNING_ROOT` has only `patch_sites: 2` and `LEARNING_LOCK` has no fields; the parenthetical giving `guarded_because`, `owner`, `patch_sites: 0`, and `moves_at` reads as applying only to `CHAPTER_MAX_CHARS`, while every existing entry carries all seven fields. Does not hold as a blocker: gates 5/13 read only `name`/`owner`, `check_facade` reads names, the map builder is not rerun in v1, and lines 293/328/348 fix the owner and patch sites.
2. **No recorder named for non-selected baseline entries (lines 196, 352).** All three entries must be recomputed with each entry’s `extension_keys`, but no script is named and `prompt_snapshot.py:79–93` validates only the selected entry, so a stale non-selected entry is invisible to gate 2 until `extensions.json` changes. Not a blocker: line 352 forbids updating only the current entry and `analysis_prompt` reads `core.EXTENSIONS`/`core.DIMENSION_ORDER` at call time (`analysis.py:162–166`), so a standalone render is executable; residual is manual execution risk.
3. **Gate impact table omits gates 10 and 14 (lines 194–199).** `core.py` is edited in step 1, yet the table lists 2, 3/5/13/16/17, 9/11/12, and 26. Does not hold: line 328 states gates 10 and 17 are unchanged (`LEARNING_LOCK = EVENT_LOG_LOCK` does not match gate 10’s prefix check at `gates_phase2.py:88–91`) and `os` is already imported at `core.py:10`, so gate 14 sees no new dependency.
4. **G3 “the schema in Proposed Architecture” (line 42) is imprecise.** The section holds seven JSON record blocks (lines 108–156) without naming the Signal block. Not a blocker: the sentence lists the record’s fields and lines 108–115/182 disambiguate.

## Unassessed

None. The reviewer noted it skipped executing the test/gate suite and reading prior review reports; post-change gate states were reasoned about, not run.
