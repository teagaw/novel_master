# Round 5 — Consolidated review report

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 6, lines 1–455
**Stages:** design (`round5_design_report.md`), structural (`round5_structural_report.md`), style (`round5_style_report.md`), zoom-out (`round5_zoom_out_report.md`)
**Standard:** `AGENTS.md` three-element blocker test
**Verdict:** not clean. 12 unique blockers, 20 notes, 13 open unassessed items. The four reviewers produced 17 blocker instances (design 4, structural 3, style 2, zoom-out 8); five are duplicates and merged. No contested blockers. Round 5 does not count toward the two consecutive clean rounds.

## Blockers

### R5-B1. `/api/chat_draft` passes a block to `draft_chat_prompt`, but no step changes that function [`D`, B1; `T`, B1; `Z`, B8]

- **Step:** line 341 tells `web_ui.py` to pass `ctx["block"]` into `chat.draft_chat_prompt`; the `chat.py` entry (line 337) covers only `chat_context` and the `[:2000]` removal. `chat.draft_chat_prompt(draft, analysis, history, message)` (`chat.py:249`) takes four arguments and never renders skills; `prompt_snapshot.py` does not pin it; the planned `/api/chat_draft` test (line 368) checks only the run record.
- **Failure:** a five-argument call raises `TypeError` at `web_ui.py:467`, caught at 472, so every `/api/chat_draft` returns 500; the four-argument stub `fake_prompt` at `test_edge_web.py:893` makes the route test fail. Keeping the four-argument call silently omits the block while still writing a run record claiming the selector fields. N5 also says only the slice removal and `patterns` are template changes.
- **Gate:** pytest catches the `TypeError`; the silent variant passes because no test asserts the block in the draft prompt and gate 2 does not render `draft_chat_prompt`.

### R5-B2. Apply capture can be skipped when meta is missing or unreadable [`D`, B2; `Z`, B5]

- **Step:** line 331 places `learning.record_edit` "immediately before the `save_snapshot` at line 243", which is inside `if sp.exists() and mp.exists():` (`generation.py:237`) and inside the `try:` whose broad `except (json.JSONDecodeError, OSError, ValueError)` is line 244. G3 (line 42) requires one record for every explicit apply call.
- **Failure:** with scene present and meta missing, the guard is false and proposals/state are written with no signal; with malformed meta, line 239 raises before the record, the except swallows it, and the function returns `rebuilt: True`. The existing `test_apply_reconciliation_bad_meta_is_swallowed` passes with zero records.
- **Gate:** planned tests cover missing snapshots and empty accepted lists only (lines 305, 368, 429); no corrupt/missing-meta or direct-seam test; gates do not read `learning/`.

### R5-B3. `/api/chat` run-record fields come from an unpinned `chat_context` shape [`D`, B3]

- **Step:** line 337 says `chat_context` returns `applied`, `excluded`, and `fingerprint` "in the context" without pinning key names or nesting; line 341 says the route (line 507) writes the run record from those fields. No step updates the partial `studio.chat_context` stubs (`test_edge_web.py:853, 871, 966, 985`) or defines fallbacks.
- **Failure:** subscripting the keys raises `KeyError` → 500 in every existing `/api/chat` test; `.get(..., default)` passes but writes empty selector fields for partial contexts, and the new chat run-record test does not exercise omitted fields.
- **Gate:** no test pins the context key shape or the defaults; the prompt gate cannot see run records.

### R5-B4. G9 weakness-cap test is claimed but unscheduled [`D`, B4]

- **Step:** G9 (line 48) requires the five-weakness cap; Verification row G9 (line 435) claims "weakness cap and `patterns` preservation tests"; the `test_edge_analysis.py` bullet (line 372) schedules only the `patterns` test, and the current file has no >5-weakness case.
- **Failure:** if `normalize_analysis` omits or misapplies the truncation, every scheduled test passes and the cap is unverified.
- **Gate:** the prompt snapshot has no weaknesses list; the verification claim is not backed by a scheduled test.

### R5-B5. Manual saves with no snapshot file lose their known pre-edit text [`S`, B1]

- **Step:** `/api/save_scene` passes the pre-write scene text as `pre` (lines 179, 341), while `record_edit` unconditionally treats an absent `scene_NN_snapshot.md` as a missing snapshot and records `pre_sha256: null`, `pre_text: ""`, `missing_snapshot: true` (line 294). No source condition is specified.
- **Failure:** on a scene without a snapshot, a manual save discards the supplied pre text/hash; the ledger misses the actual pre-edit text required by G3/CUJ 2 and cannot join earlier runs.
- **Gate:** `test_edge_web.py` save-capture additions check only decision and `plan_origin`; `test_learning.py` locks the missing-snapshot null branch separately. Pytest can pass while manual saves record null pre data.

### R5-B6. The harness cannot render the skills-only base block once any lesson is active [`S`, B2; `Z`, B1]

- **Step:** the selector exposes only `target`, `text`, `include`, and line 169 says `include=[]` still renders active lessons; `finalize`/`run` require a skills-only block "with active lessons treated as absent" for `base_block_sha256` (lines 185–187, 310–311). No parameter or procedure exists for that render.
- **Failure:** after the first promotion, the control render includes the active lesson, differs from the pinned skills-only hash, and `run` refuses to spend or omits the check; the fixed set/pair check cannot be satisfied.
- **Gate:** gate 2 does not execute the harness; `--self-check` passes before any lesson is active; the planned post-promotion rerun test fails by construction.

### R5-B7. Delivery step 2 depends on `record_run`, scheduled for step 3 [`S`, B3]

- **Step:** `learning.py` adds `record_run` in step 3 (line 292); `cli.py` writes a run record in step 2 (line 339), and `test_edge_cli.py` covers it in step 2 (line 374). Delivery order runs step 2 before step 3.
- **Failure:** at the step-2 commit, a successful CLI call reaches a missing `learning.record_run` and raises `AttributeError`, so step 2 cannot be green.
- **Gate:** pytest catches it immediately; either `record_run` moves to step 2 or the CLI logging/test moves to step 3.

### R5-B8. Partial rejection loses rejected proposals before capture [`Z`, B2]

- **Step:** the `index.html` plan only removes the early return and posts empty lists; it does not remove `.filter(p=>p.accepted)` at `index.html:1407` or specify posting all proposals with their flags.
- **Failure:** accepting 2 of 3 proposals posts only the accepted two; `apply_reconciliation` never sees the rejected proposal, so the ledger cannot store it verbatim and the `"accepted": false` schema case never reaches the server.
- **Gate:** planned tests cover accept-all and reject-all only; no partial-reject or UI test.

### R5-B9. `save_version` mutates live active metadata without moving the pointer [`Z`, B3]

- **Step:** `save_version` updates an existing lesson's `target`/`priority` and replaces `evidence` while never moving the pointer; `/api/lesson/save` skips `promote` for a contaminated active lesson.
- **Failure:** saving a contaminated active lesson writes a new version but changes the manifest fields the selector reads for ordering and scope and the evidence driving contamination, so the live prompt set changes with no approval or pointer move, contrary to G6/G7.
- **Gate:** the contaminated-save test checks only that the version was written and the pointer unchanged; no test checks manifest metadata immutability.

### R5-B10. `holdout` validation conflicts with its schema [`Z`, B4]

- **Step:** `save_version` validates "each evidence entry" against an author signal's `pre_sha256`/`post_sha256`, but `holdout` entries are fixed-set ids such as `["eval-03"]` (lines 133, 136), not signal entries.
- **Failure:** literal validation refuses every valid holdout list as an unknown signal; special-casing leaves holdout ids unvalidated and unused (`eligibility` reads only `teaching`/`anchor`).
- **Gate:** no holdout validation or use appears in the test list or G7 verification.

### R5-B11. `analyze_scene` becomes unbounded after the shared slice removal [`T`, B2; `Z`, B6]

- **Step:** line 333 removes `[:12000]` from the shared `analysis_prompt` and passes the full scene in `analyze_scene`; the 100,000-character guard is added only to `import_pipeline.analyze_chapter`. `/api/analyze_scene` (`web_ui.py:424–440`) reads the whole scene file and sends it to `auditor_model`.
- **Failure:** a 200k–2M-character scene (the body cap is 2 MB) yields an oversized prompt and provider context error or large bill, where the chapter path returns `chapter_too_long` for the same size; R5's guard does not cover it.
- **Gate:** the guard test lives only in `test_edge_import_pipeline.py`; the `test_edge_analysis.py` fixture asserts full text at >12,000 and pins unboundedness; no oversized-scene test.

### R5-B12. CUJ6 revert cannot restore the external backup [`Z`, B7]

- **Step:** the three-step procedure copies `projects/` to the external backup, updates the checksum literal, and commits skills/literal/backup "together," then says a revert makes "the backup and checksum return with it." No step restores the external backup directory.
- **Failure:** after curation is committed and reverted, git restores the pre-curation skills and literal, but the backup remains the curated copy; `live != backup`, so gate 12 fails on the clean-tree step.
- **Gate:** gate 12 catches it, so the documented revert procedure cannot complete cleanly.

## Notes

1. **Stale module prose.** `skills.py:3` says "Imports only core (downward)" while the plan adds `import learning`; `REFACTOR_MAP.md` §1.6's `__file__`/`BASE` claim is contradicted by `LEARNING_ROOT` and the manifest path; the plan updates only the JSON, counts sentence, and §1.5 table. No gate parses prose.
2. **`REFACTOR_MAP.md` line 355 wording.** "`core` becomes `-1` and `learning` becomes `0`; every existing module keeps its number" contradicts itself because `core` is existing; gate 3 rejects a same-layer edge, so the mistake cannot pass silently.
3. **`prompt_baselines.json` field count and dormant entries.** Each entry has five prompt hashes; two change, leaving three unchanged, not four. `prompt_snapshot.py` checks only the entry selected by the current `extensions.json` hash, so the other two entries need an explicit computation procedure; gate 2 will not detect stale dormant hashes.
4. **`guarded_names.json` `patch_sites: 0`.** The autouse fixture monkeypatches `core.LEARNING_ROOT` and `prompt_snapshot.build` assigns it, so zero is wrong metadata; no gate inspects `patch_sites`.
5. **Lesson rendering format unspecified.** The skill header/body format is pinned, but the lesson separator/spacing is not; gate 2 pins whatever is implemented, so the gap is pre-pin reviewability.
6. **`/api/save_scene` manual-branch `plan_origin`.** Line 341 says "from the loaded meta (otherwise `model`)" without stating that `plan_edited: true` maps to `author` as the schema says; the apply path states the mapping.
7. **`prompt_snapshot.build(tmp)` runs twice.** Append-mode fixture approvals or lesson versions would make the two builds differ; the double build returns `NONDETERMINISTIC`, so it fails loudly; fixture writes should use `atomic_write`.
8. **`load_analysis` vs `analyze_scene` empty-block asymmetry.** The empty-block bypass is retained in `analyze_scene` while `load_analysis` computes a fingerprint; with the curated core set the block is never empty in production.
9. **Pre-curation measurement schema.** Step 1 records `curation.json`, but `measure` lists selector-only fields while `build_context_block` lands in step 2; specify that step 1 measures the existing uncapped `skills_prompt_block` and fills the selector fields later.
10. **Unlisted fixture-skill fallback wording.** Line 327 states defaults only when `skills_manifest.json` is absent; line 347 relies on a per-file default for an unlisted skill. Say "missing manifest or unlisted skill."
11. **Shipped `scene_28_meta.json` has no `skills_sig`.** The legacy rule covers only a prefixless stored value, not an absent key; treat absent as legacy so a re-analysis of the frozen scene is not marked stale (the stale flag is memory-only and the meta write would turn gate 12 red).
12. **Legacy cache test passes vacuously.** `test_old_cache_returned_as_is` has no skills file, so the empty-block bypass returns before the `skills_sig` comparison; add a skill file to exercise the prefixless rule.
13. **One-skill corpus pin.** `prompt_snapshot.build` writes only the fixture skill, so a selector change affecting multi-skill order/priority/triggers does not move the hash; `test_edge_skills.py` covers those and gate 9/11/12 pin the 30 files.
14. **`recent_feedback` return wording.** Line 329 says it "returns the last `n` records"; the current return is a newline-joined string consumed by `showrunner_prompt`. Say "renders."
15. **`/api/feedback` 0→None.** The current route passes `0`; the plan passes `None`, and `test_edge_web.py:582` asserts `rating == 0`. The feedback-test update is listed; confirm the assertion changes.
16. **`promote` trusts the recorded decision.** It does not recompute preferences from stored pairs; `learning/` is author-owned local state, eligibility is recomputed, and `unverified` exists, so the risk is low.
17. **Legacy `skills_sig` without the prefix is never stale.** Deliberate per the compatibility test; affects only pre-upgrade caches.
18. **Reject-all writes frozen `state.json`.** The existing unconditional state/meta/snapshot writes run on reject-all; rebuilt state JSON is deterministic and the design treats apply writes as authoring, so likely harmless.
19. **`reconcile_scene` no-change branch refreshes a snapshot without a signal.** Line 331 states it; that path is proposal generation, not an explicit apply/manual save, so it does not violate G3.
20. **`/api/save_scene` audit path writes the scene before `apply_scene_audit`.** An audit failure can leave an edit uncaptured; pre-existing route behavior outside the successful paths this design changes.

## Unassessed

- Runtime correctness of the not-yet-written `learning.py` and `refactor_snapshots/learning_eval.py` (lock discipline, atomic/idempotent appends, contamination and decision math).
- Whether the 30 files and trigger lists in `skills_curation.md` match `projects/default/skills/` and whether the substring triggers fire on realistic scene/chapter text.
- Gate 12's refreshed `recorded` checksum and the external backup state under `NOVEL_MASTER_BACKUP`; not inspected.
- The `index.html` lesson panel and `applyProposals` behavior beyond the renamed anchors.
- G9's "normalized text overlaps a changed span" has no normalization/offset definition; scoring determinism unverifiable without a reference implementation.
- Multi-project lesson scope: `manifest.json`, `read_lessons`, and `build_context_block` have no project parameter while signals carry `project`; global vs per-project active lessons undetermined.
- `unverified: true` semantics: whether the `promote` approval record itself satisfies "requires an explicit approval" or a separate record is expected.
- Harness temp-tree layout differs between lines 185 and 315 (copy of the active project at `BASE` vs a root containing `active_project.txt` plus the project); path redirection unverified until implemented.
- Whether 100,000 characters fits the configured model context at `max_tokens_analysis`; provider/config constraint.
- Provider behavior on an oversized analyze prompt: raises or truncates, and token cost (no keys/network).
- Whether shipped meta files other than `scene_28_meta.json` carry analyses without `skills_sig` (only `scene_01` and `scene_28` read).
- Whether `index.html` or any route still reads `scene_NN_feedback.json` after `save_feedback` stops writing it (JS not read).
- Whether `learning_eval.py`'s temp root copies the active project's `kb/styles`; determines whether the harness block equals the live block.
