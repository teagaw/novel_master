# Round 4 — Style stage report

**Reviewer:** `egm-style` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 5, lines 1–435
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 0 blockers, 8 notes, 5 unassessed.

## Blockers

None. No style or calibration finding meets the three-element blocker test.

## Notes

1. **Duplicate selector contract diverges on the return keys (lines 165–166 vs 308, 382).** The signature comment at lines 165–166 omits `"overage"`, while lines 308 and 382 include it, and the cap/order/fallback rules are restated at lines 44, 169, 298, 308, and 385–387. Scenario considered: an implementer follows the line 165 comment and omits `overage`, or a later edit drifts one copy. Does not hold as a blocker because the detailed entry and selector interface both specify `overage` and test coverage is listed at line 350. Action: make one section normative and replace the other copies with a cross-reference.

2. **"On every call" in G5 is broader than `runs.jsonl` scope (lines 44 vs 128).** Line 44 says applied ids, excluded ids, and fingerprint are recorded "on every call", while line 128 says auditor and reconciler calls are logged in `usage_log.jsonl` only. Scenario considered: a reader logs a selector record for auditor or reconciler calls. Unlikely because line 128 scopes the run log to the listed call sites and auditor/reconciler calls do not render the selector block. Action: change line 44 to "on every selector call".

3. **Acceptance label wording differs from the rename list (line 41 vs 324, 365).** G2 acceptance says "the analysis label reads Chapter", while the UI change and rename list say `Analyze Chapter`. Scenario considered: a test asserts the exact string `Chapter` or an implementer shortens the label. Unlikely because line 365 gives the exact replacement `Analyze Draft` → `Analyze Chapter`. Action: calibrate line 41 to cite `Analyze Chapter`.

4. **Unquantified comparative claim about the analysis fixture (line 36).** "its analysis fixture is far shorter than 12,000 characters" uses an evaluative intensifier with no measured value; `prompt_snapshot.py` holds the fixture, but no number appears in the plan. Scenario considered: a reader cannot tell how much margin exists before the 12,000-character slice would move the pinned hash. Not a blocker because the slice removal is explicitly tested by the new long fixture in G1. Action: calibrate to the actual fixture length or "under 12,000 characters".

5. **Redundant estimate qualifiers (lines 24, 282).** "An approximate estimate" duplicates the same concept, and "estimated at about 3.4 KB" repeats an estimate hedge. Scenario considered: a reader treats 17.3 KB as a measured value; line 24 already says step 1 records the measured value, so the qualifier only adds noise. Action: drop "approximate" and "about" (retain the estimate/measurement distinction stated in the sentence).

6. **Rhetorical flourish on snapshot loss (line 26).** "and it is gone at the moment it becomes useful" is a subjective flourish after the concrete overwrite location is already named. Scenario considered: a reader looks for the timing or decision that makes the lost text useful; the concrete consequence is already in the same paragraph. Action: drop the clause or replace with the specific loss ("overwritten before a lesson can cite it").

7. **Line anchors conflate import, definition, and call site (line 312).** "`generation.py:326` imports `build_context_block` from `skills`, calls ..." cites a line that is currently the `skills_prompt_block` call site, not an import location; "`add_scene` (line 333)" cites the model call inside the function, while `def add_scene` is at line 295. Scenario considered: an implementer places the import at line 326 or edits the wrong line. Unlikely because the call expression is quoted verbatim. Action: calibrate to "add `import skills` at module top; replace the call at line 326" and cite the `add_scene` improve-branch call at line 333 separately.

8. **Dense single-paragraph file entries (lines 290, 296, 308).** The `learning.py` and `learning_eval.py` entries pack many function contracts into one bullet and one long paragraph, which makes scanning the required signatures harder than the surrounding tables. Scenario considered: an implementer misses a clause such as the idempotency rule or rollback `restores` field. Unlikely because clauses are semicolon-delimited and `test_learning.py` lists coverage. Editorial action only: split into sub-bullets per symbol.

## Unassessed

- Related documents referenced by the plan (`skills_curation.md`, `concept_anchor.md`, `concepts_brief.md`) were not read; the 5/18/7 counts, trigger lists, loader-change item 4, and blind-set preference could not be checked against the target.
- External anchors not read were not verified: `index.html:633` and `:1905`, the test-file line lists in the G2 rename section, `refactor_snapshots/check_guard_canon.py:17`, `REFACTOR_MAP.md:1157`, `layers.json`, and the gate behaviors cited in the gate impact table.
- The 30 skill filenames and count match line 332, but frontmatter was not inspected, so the claim that all 30 declare `trigger: always` remains unverified.
- Prior reports were not read per protocol; whether `goldfish_review_report.md` records the resolution-gate approval stated at line 175 could not be verified.
- Risk: all findings above are editorial scope and anchor-calibration items; the only unverified material is external code and related-document evidence, not the plan's operative steps.
