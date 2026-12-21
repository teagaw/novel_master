# Round 6 — Style stage report

**Reviewer:** `egm-style` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 7, lines 1–457
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 0 blockers, 6 notes, 3 unassessed.

## Blockers

None.

## Notes

1. **G5 measurement wording (line 44).** “Confirmed or revised by the pre-curation measurement” can read as if the 8,000 cap and 5/18/7 counts are fixed by the step-1 measurement alone. It does not hold as a blocker because step 2 re-runs `measure` and fills `applied`, `excluded`, `cap`, and `core_chars` (lines 204, 309), and R14 (line 244) has the author review before/after renders before the commit. Calibrate to “the measurements recorded in `learning/curation.json`”.
2. **CUJ 6 size figure (line 283).** “The always-on block is estimated at 3.4 KB” can read as an agreed post-curation target. It does not hold because G5 makes counts and cap contingent on measurement and R14 requires author review of the renders; nothing derives 3.4 KB, and “always-on block” (5 core) is not distinguished from the full curated block. Calibrate: state the basis or drop the figure.
3. **G6 `retired` status (line 45).** An implementer could build a retirement transition or UI branch for a state nothing produces. It does not hold as a blocker: no goal, route, or CUJ requires retirement, `reject` leaves the entry `candidate` (lines 265, 299), and no manifest example or route emits `retired`. Calibrate: name the transition or drop `retired` from the enumeration.
4. **Selector rules stated three times (lines 170, 328, 409).** The `skills.py` entry could drift from the normative contract after an edit. It does not hold as a failure now: line 170 names §Selector interface (line 399) as normative and the three restatements currently match. Drop the restated order/cap/include rules in line 328 and point to §Selector interface. The same applies to the `LEARNING_ROOT` non-following-`BASE` statement at lines 49, 102, 316, 326, and 356; keep only the sites that carry distinct facts.
5. **Problem Statement duplication (line 24).** Line 24 says “concatenates every body with no cap or eviction” and then “No cap, eviction, or per-call record exists under current rules”; only the per-call record is new. The second sentence was meant to add the audit gap, which it does after trimming “cap, eviction,”. Drop those two words.
6. **Register (line 102).** “stay quiet” is the only colloquial register in an otherwise dry document; replace with “pass unchanged” (as in line 43).

## Unassessed

- External line anchors were not checked against source: `generation.py:243/188/295/333/326`, `web_ui.py:890–895/49/63/507/441/693/751/744`, `analysis.py:229`, `prompt_snapshot.py:14–15, 46–49`, `import_pipeline.py:85/94/158`, `chat.py:155/177`, `cli.py:60/71`, `index.html:633/1905/1407`, `REFACTOR_MAP.md:1157`, `check_guard_canon.py:17`, and the G2 rename test line list.
- Referenced sibling documents were not read: `skills_curation.md` (§Triggered, §Loader changes item 4), `concepts_brief.md`, `concept_anchor.md`, the round-5 reports, `REFACTOR_NOTES.md`, and `REFACTOR_MAP.md` §1.5/§1.6.
- Source-level gate facts were not verified: the 30 `trigger: always` declarations, the 17.3 KB estimate, the 125-file checksum, gate numbering and behavior, and the `EVENT_LOG_LOCK` name.
- Internal anchors verified against the current file: §Selector interface (399), §G2 rename list (379), Proposed Architecture (67), Detailed Implementation Plan (285), delivery step numbers (203–209), and all goal/non-goal/risk IDs.
- Skipped source-level and sibling-document verification; a wrong external line number or unstated measurement basis would pass this style review.
