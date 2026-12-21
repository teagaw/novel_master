# Round 4 — Consolidated review report

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 5, lines 1–435
**Stages:** design (`round4_design_report.md`), structural (`round4_structural_report.md`), style (`round4_style_report.md`), zoom-out (`round4_zoom_out_report.md`)
**Standard:** `AGENTS.md` three-element blocker test
**Verdict:** not clean. 7 unique blockers, 25 notes, 12 open unassessed items. The four reviewers produced 10 blocker instances (design 5, structural 2, style 0, zoom-out 3); three are duplicates and merged below. No contested blockers. Round 4 does not count toward the two consecutive clean rounds.

## Blockers

### R4-B1. G8 run and promotion are not bound to the lesson or version [`D`, blocker 1]

- **Step:** `promote(lesson_id, version, run_id=None, unverified=False)` (line 290) checks only `run`'s `decision == "promote"` and `eligibility(lesson_id)` count ≥ 8 (lines 185, 290). The eval run record (line 296) has no candidate version; `learning_eval.py run --lesson <id>` takes no version while rendering `include=["<id>@v<NNNN>"]`.
- **Failure:** a passing run for lesson A v0001 permits `POST /api/lesson/promote` for B v0002 with A's `run_id`; B's pointer moves with no comparison of B. A v0002 can use A v0001's run, and a nonexistent version can be activated.
- **Gate:** `test_learning.py` covers approvals, `unverified`, contamination, rollback only; `--self-check` covers control hash, candidate presence, decision math only; gates 2/9/11/12 do not inspect approval/run joins.
- **Verified:** line 290 `promote` checks run decision only; line 296 `run` has no `--version` flag.

### R4-B2. Pinned control-block hash invalidates every fixed pair after the first active lesson [`D`, blocker 2; `Z`, blocker 1]

- **Step:** `finalize` pins `control_block_sha256` from `build_context_block(..., include=[])` at step 3 while no lesson is active (lines 187, 296); the selector includes active lessons in that block (line 169). Promotion moves the pointer (line 290); no step recomputes or separates the pin from active lesson content.
- **Failure:** after the G12 lesson is promoted, or any lesson in step 6, the control arm renders with the active lesson; its block no longer equals the step-3 pin, so every pair fails the control-hash check (line 187) and becomes invalid. Fewer than 8 pairs remain; no future G8 evaluation can pass.
- **Gate:** `--self-check` uses a fresh no-active-lesson fixture; G8 verification (line 414) covers only the G12 run before promotion. No post-promotion rerun test.

### R4-B3. Evidence hashes are ambiguous against fixed-set hashes [`D`, blocker 3]

- **Step:** identity (line 155) defines lesson evidence as `{signal_id, sha256}`, while a signal carries `pre_sha256` and `post_sha256` (line 107) and a fixed-set entry stores both (line 187). `eligibility` (line 290) does not say which field `sha256` denotes or which fixed-set hash it is compared against; `save_version` does not validate the hash against the signal.
- **Failure:** a signal recorded with `pre_sha256` in evidence may not match `eligibility`'s comparison against the fixed entry's `post_sha256` (or vice versa), so the taught pair stays eligible and counts in the 8-pair promotion score, defeating G7/G8 circularity protection. A fixture can encode either convention.
- **Gate:** `test_learning.py` only asserts its own "teaching entry" is excluded; no cross-hash test. Gates 2/12 do not inspect evidence.
- **Link:** zoom-out lists the same identity question under Unassessed.

### R4-B4. `/api/chat_draft` is omitted from selector and run logging [`D`, blocker 4]

- **Step:** G5 (line 44) requires applied/excluded/fingerprint on every call; `runs.jsonl` (line 128) is one record per prompt call at every call site listed. The `web_ui.py` change list (line 322) covers generation, `/api/chat`, analysis, save, feedback, apply, lessons, but not `/api/chat_draft` (`web_ui.py:441–474`), which calls `chat.draft_chat_prompt` (`chat.py:249–267`) and `llm.llm_call(..., log=False)` directly.
- **Failure:** draft chat bypasses the cap and all active chat lessons, writes no selector fingerprint or run record, and is absent from `usage_log.jsonl`; a chat lesson promotion changes `/api/chat` but not draft chat.
- **Gate:** `prompt_snapshot.py` builds `chat_prompt` only; no listed test covers draft-chat selector/run; gates 2/9/11/12 do not scan runtime `llm_call` sites.
- **Verified:** `web_ui.py:441`, `chat.py:249` exist; `web_ui.py` bullet omits them.

### R4-B5. `recent_feedback` leaks ratings across projects [`D`, blocker 5; `Z`, blocker 3]

- **Step:** `learning/signals.jsonl` is one shared file (line 290) with `project` on each record (line 117); `recent_feedback(n=5)` (line 310) merges all rating records with legacy files by `ts` without filtering to `core.project_base().name`. Legacy files were per-project under `projects/<project>/scenes/`.
- **Failure:** rate a scene in project A, switch to project B: A's ratings enter B's `feedback_constraints` prompt (`generation.py:66`, `web_ui.py:50`, `import_pipeline.py:167`) and feedback display, violating N4 and per-project identity.
- **Gate:** planned tests (line 351) cover order and tie-break only; no cross-project test; gates do not inspect rating filtering.

### R4-B6. "Commit 0" contradicts the per-file step labels [`S`, blocker 1]

- **Step:** line 286 says "Step numbers are the ones in Delivery order. G1 and G2 are commit 0, ahead of the learning loop," but Delivery order has steps 1–7 and no commit 0 (lines 200–208). Per-file labels put G1/G2 work in ordinary steps: `CHAPTER_MAX_CHARS` — `core.py` step 1 (line 306); `guarded_names.json` step 1 (line 342); slice removal — `analysis.py` steps 1 and 3 (line 314); guard + rename — `import_pipeline.py` steps 1, 2, 3, 5 (line 316); route rename — `web_ui.py` steps 2, 3, 5, 6 (line 322); `index.html` steps 1 and 6 (line 324); acceptance tests — step 3 (line 204); test renames (lines 346–349) carry no step; only `check_guard_canon.py` is labelled commit 0 (line 340).
- **Failure:** building commit 0 as stated (G1+G2 before step 1) puts the `import_pipeline.py` guard in before `core.CHAPTER_MAX_CHARS` exists (step 1, line 306), raising `AttributeError` on every non-empty `analyze_chapter` call (e.g. `test_edge_import_pipeline.py:199,211,218,226,235,246`, `test_analysis_context.py:51`). Following the per-file labels leaves `check_guard_canon.py:17` targeting `test_analyze_chapter_ignores_active_project_canon` before the test is renamed; `check_guard_canon.py` reports rc=4 (`UNEXPECTED: guard was called`).
- **Gate:** pytest fails on the `AttributeError` / missing node id; `check_guard_canon.py` reports rc=4. No plan step resolves which set is commit 0.

### R4-B7. Gate-2 baseline is updated before the G9 `patterns` template edit, and line 330 contradicts line 328 [`S`, blocker 2; `Z`, blocker 2; `D`, notes 2 and 4]

- **Step:** line 328 says the short analysis fixture (`SCENE`, `prompt_snapshot.py:32–33`, ~110 chars) means removing `[:12000]` (`analysis.py:229`) does not move the hash; line 330 says "The analysis hash moves for both the G1 slice removal and the G9 `patterns` schema addition," and N5 (line 59) says both are re-pinned in the same baseline commit. `prompt_baselines.json` is updated in step 2 and gate 2's baseline "updated once in the human-approved commit" (line 193), but `analysis_prompt`'s `patterns` schema edit (`analysis.py:194–198`, G9) is labelled step 3 (line 314; harness/analysis work steps 204, 296), and no later step revises `prompt_baselines.json`.
- **Failure:** after the step-2 baseline update, the step-3 `patterns` line changes the analysis digest; `python refactor_snapshots/prompt_snapshot.py` prints `MISMATCH against baseline entry ...` and exits 1 (`prompt_snapshot.py:109–113`), forcing an unplanned second baseline approval/commit (AGENTS.md: prompts frozen outside a human-approved baseline commit). Moving `patterns` into step 2 contradicts its step-3 label; line 330's G1 claim stays false.
- **Gate:** `prompt_snapshot.py` exit 1 catches the ordering only after implementation.

## Notes

1. **`add_scene(improve=False)` "makes no model call" (line 312) vs `generation.py:342`** — auditor always runs and `test_edge_generation.py:269–277` expects audit output; intended meaning is no showrunner call/record. Narrow the wording.
2. **`prompt_baselines.json` field count (line 330)** — each entry has five top-level fields (`name`, `extensions_sha256`, `extension_keys`, `prompt_hashes`, `approval`), so four—not three—are unchanged. (The line 330 hash claim is R4-B7.)
3. **`record_hypothesis` step assignment (lines 290, 296)** — listed step 3 for the harness call site, then under the step-5 write side. Implement by step 3 or `learning_eval.py analyze` fails.
4. **`/api/apply_proposals` 404/meta load vs `test_apply_proposals_route`** — `test_edge_web.py:785–797` posts scene 1 in an empty project; a route-side existence/meta load returns 404 unless the test adds scene/meta setup or the check moves inside `apply_reconciliation`. State which; pytest catches it.
5. **`record_edit` missing-snapshot vs empty snapshot file (lines 179, 290)** — both arrive as `pre_text: ""`; only an explicit flag or snapshot-path check distinguishes them. Low likelihood; the absent-snapshot test covers the common case.
6. **Unvalidated evidence provenance (line 290)** — `save_version` accepts arbitrary `{signal_id, sha256}`; validating signal existence (not a hypothesis id) would make G7 explicit.
7. **`apply_reconciliation` meta without `"analysis"` (line 312)** — literal `meta["analysis"]["plan_edited"]` raises `KeyError` after state writes and escapes the outer except, skipping snapshot refresh; use safe access and test meta without analysis.
8. **Fixture skill missing from root `skills_manifest.json`** — manifest resolves from repo root during `prompt_snapshot.build`; `fixture_skill.md` unlisted defaults to `scope: both, priority: 1`; the selector assertion catches failure at gate 2.
9. **Selector return annotation omits `overage` (line 166 vs 308, 382, 387); chat still slices at 8,000 (line 318)** — duplicate summary diverges; overage returns > 8,000 when core alone overflows; add an overage test.
10. **`learning_eval.py` bypasses static gates** — under `refactor_snapshots/` it is excluded from gates 3 and 26 by design; acceptable while it stays a standalone downward-importing script; no static gate catches future drift.
11. **Duplicated contracts / dense entries (lines 165–166, 169, 298, 308, 382, 385–387; 290, 296, 308)** — selector/capture contracts restated with frozen line numbers (drift already produced R4-B7); one authoritative contract; split dense paragraphs into sub-bullets.
12. **Gate 26 row (line 196) mislabels gate 26** — gate 26 is `check_headers.py` (fresh-import + AST check), and AGENTS.md's `$mods` includes `learning.py`; the GitNexus sentence is unrelated.
13. **Rating schema omits `missing_scene` (lines 117, 120, 179 vs 290, 351)** — add `"missing_scene": false` to the schema and state it at line 120.
14. **Manual-save wording (line 179 vs 322)** — manual branch has `detect_edit`, no `save_snapshot`; comparison is against pre-write `pre`.
15. **`learning_eval.py` bootstrap not cited (lines 185, 296)** — cite `prompt_snapshot.py:14–15` ROOT insert alongside 46–49, or the root run fails `import core`.
16. **"Regenerate the edge counts with the checker" names no runnable tool (lines 336, 342)** — map scripts parse old `studio.py`/JSON; `REFACTOR_MAP.md` §1.5 and `ARCHITECTURE.md:32–56` drift; no gate reads them.
17. **`skills_curation.md` wording drift (item 2 line 73, item 5 line 80 vs plan 312–316, 387)** — target `"chat"` vs `"analyze"`, slice `[:500]` vs `[:2000]`; scope map identical, plan authoritative; reconcile docs.
18. **Abbreviated section references (lines 298, 332 vs `skills_curation.md:68`, 29)** — headings are "Loader changes this classification needs" and "Triggered (active, scope-limited)".
19. **G2 rename summary and grep scope (lines 198, 376)** — summary omits `index.html` and `check_guard_canon.py`; acceptance grep excludes `refactor_snapshots`.
20. **"On every call" in G5 broader than `runs.jsonl` scope (lines 44 vs 128)** — auditor/reconciler calls log only in `usage_log.jsonl`; say "on every selector call".
21. **Label wording (line 41 vs 324, 365)** — G2 says "reads Chapter"; the exact replacement is `Analyze Chapter`.
22. **Unquantified fixture claim (line 36)** — "far shorter than 12,000 characters"; use the actual length or "under 12,000".
23. **Redundant estimate qualifiers (lines 24, 282)** — drop "approximate" and "about" in "approximate estimate" / "estimated at about 3.4 KB".
24. **Rhetorical flourish (line 26)** — "and it is gone at the moment it becomes useful"; replace with the concrete loss.
25. **Line anchors conflate import, definition, call site (line 312)** — `generation.py:326` is the call site, not the import; `add_scene` definition is line 295, improve-branch call 333.

## Contested

None.

## Unassessed

- Whether the ten-pair fixed set leaves at least 7 counted G9 pairs once deletion-only pairs and `plan_origin: "fallback"` responses are excluded; more than 3 exclusions makes "at least 7" impossible.
- Whether the 100,000-character guard fits the configured model's real token/context budget.
- Whether the curated 30-file edits yield the claimed ~3.4 KB core block, fit the 8,000-character cap, and keep gate 12's count at 125; all 30 frontmatter declarations of `trigger: always` not read (relied on `skills_curation.md:11`).
- Block-size claims (17.3 KB, ~3.4 KB; lines 24, 280–282) not measured.
- Whether the proposed `prompt_snapshot` fixture files and manual G12 manifest/approval files load through the real selectors with the exact schema future `learning.py` implements; unexecuted.
- Gate 12's 125-file checksum and external backup not executed; only `gates_phase2.py:102–103` read. External backup directory presence/writability and the restore drill are outside the repository; no repository script implements the R2 copy to `pre-refactor/learning`.
- G9's "normalized text overlaps a changed span" has no normalization or offset-mapping definition, nor a deletion-only detector; deterministic scoring unverifiable from plan text.
- Prior review reports (`consolidated_review_report.md`, `goldfish_review_report.md`, others) not read by any reviewer; whether revision 5 resolves earlier findings is unchecked.
- Related documents (`skills_curation.md`, `concept_anchor.md`, `concepts_brief.md`) partially unread; the 5/18/7 counts, trigger lists, loader-change item 4, and blind-set preference not checked by style.
- External anchors not verified by style: `index.html:633`, `:1905`, test-file line lists in the G2 rename section, `refactor_snapshots/check_guard_canon.py:17`, `REFACTOR_MAP.md:1157`, `layers.json`, gate behaviors in the gate impact table.
- Gate suite not run by any reviewer; findings are static against the plan and cited source lines.
