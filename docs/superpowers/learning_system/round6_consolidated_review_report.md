# Round 6 — Consolidated review report

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 7, lines 1–457
**Standard:** `AGENTS.md` three-element blocker test
**Stages:** design (0 blockers / 8 notes / 3 unassessed), structural (3 / 6 / 5), style (0 / 6 / 3), zoom-out (2 / 6 / 5).

**Result: 5 unique blockers, 21 notes, 16 unassessed. Round 6 is not clean.**

## Blockers

| # | Blocker | Stage | Line(s) |
|---|---|---|---|
| B1 | `REFACTOR_MAP.md` says `core` “stays at `-1`” but the current layer block has `"core": 0`; applying it literally makes gate 3 reject `learning -> core` as same-layer | structural S1 | 356 (also 81, 195, 358); `REFACTOR_MAP.md:1130` |
| B2 | `index.html` is tagged “steps 1 and 6” although the reject-all capture it specifies is step-5 work; no step-5 entry names `index.html` | structural S2 | 344 vs 207–208 |
| B3 | Lesson store and approvals are scheduled to both step 5 and step 6 | structural S3 | 294, 306 vs 207–208 |
| B4 | `pin` captures no `messages`/`base_context`; `finalize` has no data source for the fields it must record, so no valid fixed-set pair can exist | zoom-out Z1 | 188, 310–311, 88–99, 122–128 |
| B5 | `promote` trusts the stored run `decision` and never recomputes wins over the current eligible set; a post-run evidence change can activate a version below 8-of-eligible | zoom-out Z2 | 297–298, 312, G8 line 47 |

All five satisfy the three-element test: each names the step, the failure path, and why the gates miss it (B1/B2/B3: no gate checks step assignment; B4: `--self-check` never exercises `pin`→edit→`finalize`; B5: tests cover `count < 8` but not post-run evidence change).

## Notes (deduplicated, ranked)

1. **CUJ 6 sequencing prose.** “Run the gates on the clean tree, then commit” contradicts gates 9/11 being red until the curation commit; lines 196/352/354 already document red-then-green. Wording only.
2. **Fixture lesson metadata placement.** Line 348 can read as putting `target`/`priority` in the lesson frontmatter, contradicting line 154; gate 2’s selector assertion catches a loader mismatch.
3. **Fixture skill trigger.** Unspecified at line 348; if neither core nor triggered it will not render, but the selector-returns-fixture assertion catches it.
4. **Dormant baseline entries.** Gate 2 checks only the selected entry, so errors in `default`/`point_of_view` hashes surface only when selected; line 350 gives the per-entry procedure.
5. **Gate 2 “updated once” vs all three entries.** Line 194 says one entry, line 350 names all three; `prompt_hashes` has five keys of which two are named.
6. **Route meta parse before apply.** `/api/apply_proposals` “loads the meta” before `apply_reconciliation`’s own meta try; the bad-meta apply test covers the path.
7. **Legacy `skills_sig`.** A prefixless/absent signature stays legacy-valid after curation; deliberate compatibility behavior with a test update.
8. **`import_pipeline.py:94` anchor.** The existing call spans 93–94; citation precision only.
9. **`/api/lessons` omits `name`.** Line 415’s field list is abbreviated relative to `list_lessons()`; the route can return it verbatim.
10. **`/api/chat` anchor.** 507 is the `llm_call` line inside the route starting at 475.
11. **Step 1 does not name `learning_eval.py`.** It is tagged steps 1 and 3; step 1 only requires its measurement output.
12. **G5 measurement wording.** “Confirmed or revised by the pre-curation measurement” names the wrong measurement; step 2 re-runs `measure`.
13. **CUJ 6 “3.4 KB”.** No derivation; G5 makes size contingent on measurement and R14 has the author review renders.
14. **G6 `retired` status.** Nothing produces it; `reject` leaves `candidate`.
15. **Selector rules stated three times.** Lines 170/328/409; line 170 names §Selector interface normative.
16. **Problem Statement duplication.** Line 24 states the no-cap fact twice; only the per-call record is new.
17. **Register.** Line 102 “stay quiet” is the only colloquial phrase.
18. **No-op audited save.** Records `edited` with equal hashes; harmless because `record_edit` dedupes and evidence must be cited explicitly.
19. **R11 slug not enforced by `promote`.** R11 phrases it as a manual comparison; process, not a code invariant.
20. **Run↔capture join.** No stored key joins `output_sha256` to saved text; v1 joins by `run_id` on the signal and does not rely on the hash join.
21. **`scene_too_long` vs `chapter_too_long`.** Different routes; intentional naming.

## Unassessed (merged)

- Human approval of the narrowed prompt-freeze interpretation in `goldfish_review_report_round5.md` line 176 (file not read).
- Whether inactive baseline entries’ historical renders can be reproduced from `extension_keys`/`extensions_sha256` alone.
- Whether any `analyze_novel` references remain outside the G2 rename list (reviewer had no `grep`).
- Whether all 30 shipped skills declare `trigger: always` and render at 17.3 KB; rendered size unmeasured.
- Whether `projects/default` is not a git repository.
- Whether gate 12’s external backup currently matches the recorded checksum / default backup path exists.
- Whether harness sandboxing actually prevents live-state writes at runtime.
- Whether the 100,000-character guard matches provider acceptance and the measured `largest_chapter_chars`.
- Whether extra `llm_call` sites exist in `canon.py`/`events.py`/`state.py` beyond the eight covered.
- Operational restore drill for `learning/`; live UI behavior of the lesson panel and reject-all.
- Explicit test that harness run records carry temp vs live project name.
- External line anchors and sibling documents not re-read by the style stage.
- Gate suite, harness, and tests were not executed in any stage.
