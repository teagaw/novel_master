# Round 5 — Zoom-out stage report

**Reviewer:** `egm-zoom-out` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 6, lines 1–455
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 8 blockers, 5 notes, 5 unassessed.

## Blockers

### Z1. Base-block hash contradicts `include=[]`

- **Step/absence:** The selector contract has no way to suppress active lessons, and line 169 says `include=[]` still renders them; yet `finalize`/`run` define `base_block_sha256` as the skills-only block "with active lessons treated as absent."
- **Failure:** After any lesson is promoted, control-arm rendering with `include=[]` includes that lesson, so its block hash differs from the pinned skills-only `base_block_sha256`; `run` refuses to spend and the fixed set/pair check fails. There is no way to satisfy both line 169 and the pinned-hash assertion.
- **Gate:** The planned post-promotion fixed-set rerun test (line 305; Verification line 434) fails; the contradiction cannot pass its own acceptance test.

### Z2. Partial rejection loses rejected proposals before capture

- **Step/absence:** The UI plan only says to remove the early return and post empty lists; it does not remove `.filter(p=>p.accepted)` at `index.html:1407` or specify posting all proposals with their checked flags.
- **Failure:** If the author accepts 2 of 3 proposals, the client POSTs only the accepted two. `apply_reconciliation` receives only those, so the ledger cannot store the rejected proposal verbatim and the `"accepted": false` schema case never reaches the server.
- **Gate:** Planned tests cover accept-all and reject-all only (lines 305, 368, 429); no partial-reject or UI test catches it.

### Z3. `save_version` mutates live active metadata without moving the pointer

- **Step/absence:** `save_version` updates existing `target`/`priority` and replaces `evidence` while "never mov[ing] the pointer"; `/api/lesson/save` skips `promote` for a contaminated active lesson.
- **Failure:** Saving a contaminated active lesson writes a new version, leaves the old version active, but changes the manifest fields the selector reads for ordering (`priority`) and scope (`target`), and changes the evidence driving contamination/eligibility. The live prompt set changes without an approval/pointer move, contrary to G6/G7 (lines 45–46) and the approval-gated loader (line 301).
- **Gate:** The contaminated-save test only asserts the version was written and pointer unchanged (line 305); no test or gate checks manifest metadata immutability.

### Z4. `holdout` validation conflicts with its schema

- **Step/absence:** `save_version` says "each evidence entry is validated against an existing author signal in `signals.jsonl` whose `pre_sha256` or `post_sha256` equals its `sha256`," but `holdout` entries are fixed-set ids such as `["eval-03"]`, not `{signal_id, sha256}` signal entries.
- **Failure:** Literal validation refuses every valid holdout list as an unknown signal (or crashes looking for `sha256`); alternatively an implementer special-cases holdout and leaves holdout ids unvalidated and unused (`eligibility` only reads `teaching`/`anchor`).
- **Gate:** No holdout validation or use appears in the test list (line 305) or G7 verification (line 433).

### Z5. Apply capture can be skipped when meta is unreadable or missing

- **Step/absence:** Capture is placed inside the `scene` block immediately before `save_snapshot` at line 243; the existing `sp.exists() and mp.exists()` guard and `json.loads(meta)` occur before that point.
- **Failure:** A direct `apply_reconciliation([...], scene=n)` with missing/corrupt meta (the existing bad-meta test returns `rebuilt: True`) or with scene/meta absent writes state and reports success without appending a signal, violating G3's "one record for every explicit apply call" (line 42). The new route only states a 404 for an unknown scene number (line 341).
- **Gate:** Planned tests cover missing snapshots and empty accepted lists (lines 305, 368, 429), not corrupt/missing meta or the direct seam; gates miss it.

### Z6. `analyze_scene` becomes unbounded after the shared slice removal

- **Step/absence:** Removing `[:12000]` in shared `analysis_prompt` and explicitly passing the full scene in `analyze_scene` affects `/api/analyze_scene` (`web_ui.py:424–440`), but the 100,000-character `CHAPTER_MAX_CHARS` guard is added only to `import_pipeline.analyze_chapter`.
- **Failure:** A saved scene over 100,000 characters now sends its entire text to `auditor_model` with no pre-flight rejection, reversing the existing 12k truncation protection and creating the overflow/cost path R5 (line 234) aims to guard.
- **Gate:** The guard test is only in `test_edge_import_pipeline.py` (line 365); the `test_edge_analysis.py` fixture only tests >12,000 characters (line 372); no over-limit `analyze_scene` test or gate catches it.

### Z7. CUJ6 revert cannot restore the external backup

- **Step/absence:** The three-step procedure copies `projects/` to the external backup, updates the checksum literal, and commits skills/literal/backup "together," then claims reverting the commit makes "the backup and checksum return with it." No step restores the external backup directory on revert.
- **Failure:** After curation is committed and then reverted, Git restores the pre-curation skills and checksum literal, but the external backup remains the curated copy; `live != backup`, so gate 12 fails. The procedure needs a post-revert backup refresh or a tracked backup mechanism.
- **Gate:** Gate 12 (`live == backup == (recorded, 125)`) catches this as a failure on the clean-tree step, so the documented revert procedure cannot complete cleanly.

### Z8. `draft_chat_prompt` change is missing from the `chat.py` plan and conflicts with N5

- **Step/absence:** `web_ui.py` is told to pass `ctx["block"]` into `chat.draft_chat_prompt`, but the `chat.py` changed-file entry lists only `chat_context` and the `chat_prompt` slice removal; `draft_chat_prompt` currently takes four arguments and never accepts or renders skills. N5 also says only the slice removal and `patterns` are template changes.
- **Failure:** Following the `chat.py` entry leaves a 4-argument function, so the new `/api/chat_draft` call raises `TypeError`; adding a parameter without inserting the block into the draft prompt silently runs draft chat without the selected skills, violating G5's one-selector contract.
- **Gate:** `prompt_snapshot.py` does not pin `draft_chat_prompt`; the planned `/api/chat_draft` test only checks the run record (line 368), and gate 2 cannot see the missing block.

## Notes

1. `promote` trusts the recorded run's `decision == "promote"` without recomputing preferences from the stored pairs; unlikely to matter because `learning/` is author-owned local state, the eligibility count is recomputed, and an explicit `unverified` override exists.
2. Legacy analyses whose `skills_sig` lacks the `sha256:` prefix are never marked stale after promotion; the compatibility test (line 375) deliberately requires this, and it only affects pre-upgrade caches.
3. Reject-all still calls the existing unconditional state/meta/snapshot writes in `generation.py:231–243`, including the allowlisted frozen `state.json`; likely harmless because rebuilt state JSON is deterministic, and the design treats apply writes as authoring covered by the re-baseline procedure (line 181).
4. The `reconcile_scene` no-change branch (`generation.py:188`) refreshes a snapshot without a signal, as line 331 states; that path is proposal generation rather than an explicit apply/manual save, so it does not violate G3 as written.
5. The `/api/save_scene` audit path still writes the scene before `apply_scene_audit`; an audit failure can leave an edit uncaptured, but that is pre-existing route failure behavior outside the successful accept/manual-save paths this design changes.

## Unassessed

- Multi-project lesson scope: `manifest.json`, `read_lessons`, and `build_context_block` have no project parameter, while signals carry `project` and N4 excludes cross-project synchronization; whether active lessons apply globally or per project could not be determined.
- G9's "normalized text overlaps a changed span" does not define the normalization/overlap rule precisely enough to verify scoring determinism or the "at least 7" rule without a reference implementation.
- For `unverified: true`, unclear whether the approval record written by `promote` itself satisfies line 301's "requires an explicit approval," or whether a separate record is expected.
- The harness temp-tree layout is described differently in lines 185 and 315 (copy of active project at `BASE` vs root containing `active_project.txt` plus the active project); could not verify every path-derived read is redirected until implemented.
- Whether 100,000 characters fits the configured model's context at the configured `max_tokens_analysis` is a provider/config constraint not verifiable from the repository.
