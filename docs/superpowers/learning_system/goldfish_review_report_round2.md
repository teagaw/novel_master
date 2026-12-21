# Goldfish Annotated Review Report

**Target:** `docs/superpowers/learning_system/design_draft.md` (full file, lines 1–262)
**Source:** `consolidated_review_report.md` (round 2, Stages 5–8)
**Status:** resolved — 42 fixes applied, C8 amended per the human decision, N21 contested with its fallback note applied, N23/N26 declined, 4 cross-references.

**Resolution:** The human approved `auto accept with C8 amended and N21 applied`. C8 was applied as two activation paths (the G8 comparison or an explicit `unverified: true` approval; `contaminated` blocks both), not the stricter single-path text in that finding. N21 is contested; the draft records the loader fallback. N23 and N26 were declined. Revision 3 of the design draft carries the edits.

## Prioritized Findings & AI Suggestions

### C1. Gate 3 cannot place `learning.py`; the harness import worsens it [`egm-design`, `egm-structural`, `egm-style`, `egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 77–81, 168; `REFACTOR_MAP.md` 1127–1151; `gates_phase2.py:62`
* **Discrepancy Description:** No integer layer satisfies `learning → core` and `skills/scenes → learning`; putting the harness in `learning.py` adds an upward import.
* **Rationale:** Gate 3 fails, or silently skips the module if unlisted.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** A table renumbering is checkable and does not change any code path; the harness must not live in a layer-checked module because it imports `generation` and `analysis`.
* **Proposed Edit:**
  * Location: lines 81, 168; new `REFACTOR_MAP.md` layer entry
  * Change: Replace line 81 with: "`learning.py` imports only `core`. `skills.py`, `scenes.py`, `analysis.py`, `generation.py`, `import_pipeline.py`, and `web_ui.py` may import `learning`. In the gate 3 table, `core` is `-1`, `learning` is `0`, and the existing layers are unchanged, so every edge is strictly downward. The evaluation harness is `refactor_snapshots/learning_eval.py`, which gate 3 does not scan because it is not a top-level module. `learning.py` is added to `REFACTOR_MAP.md`; gates 5, 13, and 16 already glob top-level `*.py`, and gate 17 is unaffected (see C2)."
  * Location: line 168
  * Change: Replace the cell with: "`learning.py` is added to `REFACTOR_MAP.md` at layer 0 with `core` at -1. The harness is `refactor_snapshots/learning_eval.py`."

### C2. Gate 17 fails when the lock lives in `core.py` [`egm-zoom-out`, `egm-design`] — Severity: Blocker

* **Affected Scope:** lines 100, 168, 205; `gates_phase2.py:156–163`; `core.py:104`
* **Discrepancy Description:** A second `threading.Lock()` in `core.py` makes gate 17 see three lock sites.
* **Rationale:** Gate 17 compares the sorted file list to `["core.py", "web_ui.py"]`.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** `core.EVENT_LOG_LOCK` already exists; an alias adds no new lock site and keeps one definition.
* **Proposed Edit:**
  * Location: lines 100, 205
  * Change: Replace "one `LEARNING_LOCK` in `core.py`" with "`LEARNING_LOCK = EVENT_LOG_LOCK` in `core.py` (an alias, not a second `threading.Lock()`)".
  * Location: line 168
  * Change: Append "`LEARNING_LOCK` aliases `EVENT_LOG_LOCK`, so gate 17's lock-site list is unchanged."

### C3. The fixed set stores no generation input [`egm-design`, `egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 47, 159–161; `fixed_set.json`
* **Discrepancy Description:** Pairs hold only pre/post text and hashes; neither arm's prompt can be reconstructed.
* **Rationale:** 8/10 and G12 cannot run or be audited; `output_sha256` cannot tie to an input.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Storing the exact message list per pair is the smallest reproducible record; hashes alone are not reconstructible.
* **Proposed Edit:**
  * Location: line 161; add a fixed-set entry schema after the paragraph
  * Change: "Each `fixed_set.json` entry stores `id`, `pre_sha256`, `post_sha256`, and `messages` — the exact message list that produced the draft. The harness sends `messages` to both arms; the treatment arm appends the candidate lesson to the skills block. If a pair's messages cannot be stored, the pair is invalid."

### C4. The harness import recipe cannot start [`egm-design`] — Severity: Blocker

* **Affected Scope:** lines 49, 159; `core.py:106`; `llm.py:19–25`; `prompt_snapshot.py:46–49`
* **Discrepancy Description:** `core` reads `BASE/config.json` and `llm` freezes the key at import; the design copies only `genres.json`.
* **Rationale:** The harness raises `FileNotFoundError` or has no key before the first call.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** `prompt_snapshot.py` proves the working order: import first, then replace `BASE`.
* **Proposed Edit:**
  * Location: line 159
  * Change: Replace "It sets `core.BASE` to a temporary directory before importing the pipeline" with "It imports `core`, `llm`, and the pipeline first, then sets `core.BASE` to a temporary directory, following `prompt_snapshot.py:46–49`. The fixture contains `config.json`, `extensions.json`, `genres.json`, and the project tree. The API key comes from `.env` or the process environment before import."

### C5. The sandbox fixture changes the context both arms measure [`egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 49, 159–161; `skills.py:12–13`; `scenes.py:77–124`
* **Discrepancy Description:** The selector reads the fixture's skills/canon/history, not the context that produced the pinned pre texts.
* **Rationale:** Both arms measure a different prompt; a pass or fail is uninterpretable.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Copying the active project reproduces the pinned context; the control-hash check makes the match checkable.
* **Proposed Edit:**
  * Location: line 159
  * Change: "The fixture is a copy of the active project: `config.json`, `extensions.json`, `genres.json`, `skills/`, canon, `structure.json`, and the scene history. Before scoring, the control arm must reproduce each pair's `pre_sha256`; a mismatch invalidates the pair."

### C6. The candidate cannot enter the treatment arm [`egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 141–145, 178, 237
* **Discrepancy Description:** `build_context_block(target, text)` reads only active lessons and has no candidate argument; the cap can drop the candidate.
* **Rationale:** Treatment equals control, or the harness must mutate the live manifest.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** An explicit overlay keeps the live store untouched and makes the arm difference checkable.
* **Proposed Edit:**
  * Location: lines 141–142
  * Change: `build_context_block(target: str, text: str, include: list[str] | None = None) -> dict`; add "`include` mounts a candidate lesson for evaluation only and does not change the manifest."
  * Location: line 145, after the overage sentence
  * Change: "The harness passes the candidate id in `include`; for every valid pair, `applied` must contain it and the two block fingerprints must differ."

### C7. `LEARNING_ROOT` conflicts with the sandboxed `core.BASE` [`egm-design`, `egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 49, 88–100, 159
* **Discrepancy Description:** No rule says whether learning state follows `core.BASE` or `__file__`.
* **Rationale:** The harness reads an empty store or writes into the live ledger during tests.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One constant with one stated precedence removes the ambiguity; an environment override keeps tests isolated.
* **Proposed Edit:**
  * Location: after line 100
  * Change: "`LEARNING_ROOT = Path(__file__).resolve().parent / "learning"` is defined in `core.py`. It does not follow `core.BASE`; the harness reads `eval/fixed/` from the real root and writes `eval/runs/` there. `NOVEL_MASTER_LEARNING_ROOT` overrides it for tests. `core.BASE` continues to govern only `projects/`."

### C8. The promotion predicate is contradictory and not computable [`egm-design`, `egm-style`, `egm-comprehension`, `egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 45–47, 51, 161, 209, 237
* **Discrepancy Description:** G8 requires 8/10; G6 allows unverified promotion; G7 forbids contaminated promotion; the denominator and ties are undefined.
* **Rationale:** One exclusion makes 8/10 unreachable; 7 wins plus 3 ties is neither pass nor fail.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One predicate with an eligibility floor makes every decision reproducible and keeps the freeze.
* **Proposed Edit:**
  * Location: G6 line 45 and G8 line 47
  * Change: Replace "A promotion without an A/B carries `unverified: true`" with "An untested lesson may be stored as a candidate with `unverified: true`; it cannot become active until it passes the G8 comparison. The flag is shown in the UI and written to the run record."
  * Location: G8 line 47
  * Change: Replace the threshold sentence with "Promotion requires the author to prefer the treatment in at least 8 of the eligible pairs. A pair is eligible unless its hash appears in the lesson's teaching or anchor sources. Ties count as non-treatment. If fewer than 8 pairs remain, the lesson is `contaminated` and cannot be promoted."
  * Location: line 161
  * Change: "A lesson whose teaching or anchor hash matches a fixed-set entry is excluded from that entry. With fewer than 8 eligible pairs left, it is `contaminated`."

### C9. The rating record has no rating fields [`egm-zoom-out`, `egm-comprehension`] — Severity: Blocker

* **Affected Scope:** lines 42, 107, 134, 153; `scenes.py:45–47`
* **Discrepancy Description:** The signal schema has no `rating` or `feedback`; `save_feedback` stores both; `recent_feedback` renders both.
* **Rationale:** Ratings cannot be reconstructed or joined; a missing rating renders 0/10.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One rating line type with the same join key closes the gap and preserves existing behavior.
* **Proposed Edit:**
  * Location: after the Signal schema (line 108)
  * Change: Add: `{"signal_id":"...","ts":"...","project":"default","scene":7,"source":"rating","rating":8,"feedback":"...","post_sha256":"..."}`; "`rating` is an integer 1–10 or `null` when the author gave feedback without a rating; a null rating is not zero."
  * Location: line 153
  * Change: After "`save_feedback` appends a rating record", add "with the fields above; `recent_feedback` reads the ledger and renders `no rating` for null."

### C10. A rejection with no text change writes no signal [`egm-zoom-out`, `egm-style`] — Severity: Blocker

* **Affected Scope:** lines 42, 153; `generation.py:223–243`
* **Discrepancy Description:** The hook fires only on a text diff; reject-all calls `save_snapshot` with equal text.
* **Rationale:** The cleanest negative signal is lost despite "including an empty accepted list."
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Recording the decision before the diff check costs one line and covers the stated route.
* **Proposed Edit:**
  * Location: G3 line 42
  * Change: "one append-only ledger record is written for every explicit apply call, including reject-all, and for every rating. A manual save writes a record when the text differs."
  * Location: line 153
  * Change: "`save_snapshot` calls `learning.record_edit` before the diff check on every apply call; equal pre/post text is recorded with `decision: "rejected"` and equal hashes."

### C11. Curation precedes the fixed set it must be measured against [`egm-zoom-out`, `egm-comprehension`] — Severity: Blocker

* **Affected Scope:** lines 24, 44, 161, 176, 253–255
* **Discrepancy Description:** Step 1 curates and re-baselines gate 12; step 2 builds the pairs from the now-curated prompt.
* **Rationale:** R14 and CUJ 6 lose the before arm; the revert criterion cannot be evaluated.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Pinning the pairs first preserves the comparison; the measurement then has a defined artifact.
* **Proposed Edit:**
  * Location: lines 176–177
  * Change: "1. Measure the current block and record it in `learning/curation.json`; build and pin the fixed set from the current prompt. 2. Curate the corpus, enforce the cap, and re-baseline gate 12. 3. Build the harness."
  * Location: line 44
  * Change: "The counts and cap are confirmed or revised by the pre-curation measurement recorded in `learning/curation.json`."
  * Location: after line 255
  * Change: "The 'curation commit' is the human-approved commit that changes `projects/default/skills/`, the gate 12 checksum and file count, and the external backup."

### C12. The gate 12 re-baseline sequence cannot pass [`egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** line 255; `gates_phase2.py:76–85, 102–103`
* **Discrepancy Description:** CUJ 6 runs the gates before updating the checksum; dirty skills fail 9/11 and gate 12 holds the old hash.
* **Rationale:** The confirmation run cannot pass; the likely workaround weakens the allowlist.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Computing the checksum outside the gate and committing it with the skills is the only sequence that passes on a clean tree.
* **Proposed Edit:**
  * Location: line 255
  * Change: "The gate 12 re-baseline is two-phase: (1) copy `projects/` to the external backup; (2) after the skill edits, compute the new `(sha256, count)` with a standalone script outside the gates, update `gates_phase2.py`, and commit the skills, the literal, and the backup record together; (3) run the gates on the clean tree."

### C13. G9 has no scoring step, provenance, matcher, or deletion rule [`egm-design`, `egm-structural`, `egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 14, 48, 159–161; `analysis.py:358–366`
* **Discrepancy Description:** G9 appears in no evaluation step; `normalize_analysis` synthesizes a plan; no quote matcher; deletions cannot pass; the five-weakness cap is not enforced; patterns are unmeasured.
* **Rationale:** G9 is unmeasured or falsely passes.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** A diff-based matcher plus a stored origin flag makes the criterion reproducible.
* **Proposed Edit:**
  * Location: line 48
  * Change: Replace G9 with: "For each fixed-set pair, `analyze_chapter` runs on the pre-edit text. Changed spans are the `difflib.SequenceMatcher` non-equal blocks; a quote matches when its normalized text overlaps a changed span. The lesson passes when at least 7 of the eligible pairs match and no more than five weaknesses are returned. `normalize_analysis` enforces the cap. Plans with `plan_origin: "fallback"` are excluded. Deletion-only pairs are excluded from the quote metric. The analysis must name at least one pattern with a quote from the chapter."
  * Location: line 159, after the harness paragraph
  * Change: "The harness also runs the G9 analysis pass on the ten pre-edit texts and stores quote matches, weakness counts, plan origin, and pass/fail in the run record."

### C14. The evidence taxonomy and record schemas are inconsistent [`egm-style`, `egm-structural`, `egm-comprehension`] — Severity: Blocker

* **Affected Scope:** lines 46–47, 104–128, 161; manifest sample at 121
* **Discrepancy Description:** "fixed set", "pinned set", and "holdout" name one artifact; sources are promised by id and hash but stored as ids; `anchor` and `holdout` are undefined; hypotheses have no store.
* **Rationale:** The contamination test cannot run against the stated schema.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One term, hash-bearing evidence objects, and a hypothesis record remove every ambiguity.
* **Proposed Edit:**
  * Location: G7 line 46, line 121, line 161
  * Change: Use "fixed set" only. Manifest evidence becomes `{"teaching":[{"signal_id":"9f2c...","sha256":"..."}],"anchor":[{"signal_id":"...","sha256":"..."}],"holdout":["eval-03"]}`. Add "`teaching` holds signals that produced the lesson; `anchor` holds disjoint author signals that confirm it; `holdout` lists fixed-set entries used only for testing and never as evidence."
  * Location: after the Approval schema (line 128)
  * Change: Add a hypothesis record: `{"hypothesis_id":"...","ts":"...","run_id":"...","finding":"...","quotes":["..."],"provenance":"model"}` stored in `learning/hypotheses.jsonl`; "a model finding is stored here, not in `signals.jsonl`, and cannot confirm a lesson."

### C15. G1 and G2 have no owned, gate-backed acceptance; G2's rename is cosmetic [`egm-structural`, `egm-style`, `egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 40–41, 167, 172, 257–262
* **Discrepancy Description:** Gate 2's fixture is ~120 characters; the rename list is deferred to an absent Technical Plan; a partial rename passes.
* **Rationale:** Both goals can be declared done while the slice or a label remains.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** A grep-based acceptance test and the long fixture are cheap and checkable.
* **Proposed Edit:**
  * Location: G1 line 40
  * Change: Append "Acceptance: a test builds the analysis prompt from a fixture longer than 12,000 characters and asserts the full fixture appears; the delivery order includes that test."
  * Location: G2 line 41
  * Change: Append "Acceptance: `grep -rn analyze_novel` returns no runtime reference; `POST /api/analyze_chapter` succeeds; the analysis label reads Chapter. The call sites are `import_pipeline.analyze_novel`, `web_ui.py:890–895`, and the tests named in the Technical Plan."
  * Location: line 172
  * Change: "The G2 rename updates `import_pipeline`, `web_ui`, and their tests; the Technical Plan lists each test rename."

### C16. The 17.3 KB baseline is unmeasured provenance [`egm-style`] — Severity: Blocker

* **Affected Scope:** lines 24, 44, 176, 253; `skills_curation.md` 5, 9, 85
* **Discrepancy Description:** The draft says the figure "is 17.3 KB" and "the curation commit records the measured value," but the classification is a judgment and the measurement is unexecuted.
* **Rationale:** G5's cap and counts rest on a number nobody took.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Labeling the figures as estimates and naming the measurement step is accurate and preserves the design.
* **Proposed Edit:**
  * Location: line 24
  * Change: "An estimate of the rendered bodies is 17.3 KB per generation and analysis call; delivery step 1 records the measured value in `learning/curation.json`."
  * Location: line 253
  * Change: "the current block is estimated at 17.3 KB" (unchanged) and "the always-on block is estimated at about 3.4 KB" at line 255.

### C17. The duplicate selector bypasses the cap [`egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** lines 136–145; `skills.py:55`; `generation.py:326`; `analysis.py:375`; `import_pipeline.py:94, 158`; `web_ui.py:49`; `chat.py:155`; `cli.py:60`
* **Discrepancy Description:** `build_context_block` is added beside `skills_prompt_block`, which still serves seven call sites.
* **Rationale:** G5's "one selector" and the cap are bypassed on every unmigrated path.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One implementation with the old name delegating preserves callers while enforcing the cap.
* **Proposed Edit:**
  * Location: line 145
  * Change: "`skills_prompt_block` becomes a thin wrapper that calls `build_context_block` with the inferred target, and its seven call sites are migrated or delegate. The old concatenation is deleted; a test asserts one selector implementation."
  * Location: line 77
  * Change: "Prompt selector | `skills.py` | One entry point; `skills_prompt_block` delegates."

### C18. The backup target can break gate 12 [`egm-zoom-out`] — Severity: Blocker

* **Affected Scope:** line 204; `gates_phase2.py:19–21, 100–103`
* **Discrepancy Description:** R2 copies `learning/` into the external backup, whose root is the gate 12 `projects` checksum.
* **Rationale:** If the copy lands under that root, the count and hash change and gate 12 fails.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** A sibling target keeps the gate root unchanged.
* **Proposed Edit:**
  * Location: line 204
  * Change: "The external backup procedure copies `projects/` to `pre-refactor/projects` and `learning/` to the sibling `pre-refactor/learning`; the learning copy is never under the gate 12 projects root. `NOVEL_MASTER_BACKUP` remains the override."

### N1. The gate numbering is undefined in the document [`egm-comprehension`, `egm-style`] — Severity: Major

* **Affected Scope:** lines 163–172, 257–262
* **Discrepancy Description:** Gates 2, 3, 5, 9, 11, 12, 13, 16, 17, and 26 carry the safety argument but are not defined.
* **Rationale:** A fresh reader cannot judge "unchanged."
* **AI Suggestion:** PROPOSE FIX
* **Justification:** A link and one sentence give the reader the definition without duplicating the gate code.
* **Proposed Edit:**
  * Location: line 163 and Related Documents
  * Change: "Gate numbers refer to the checks in `refactor_snapshots/gates_phase2.py`." Add that file to Related Documents.

### N2. Selector inputs and manifest fields are undefined [`egm-comprehension`, `egm-zoom-out`] — Severity: Major

* **Affected Scope:** lines 44, 77, 88–98, 138–145
* **Discrepancy Description:** `target` values, skill `scope`/`priority`, and the fingerprint inputs are unstated.
* **Rationale:** Scope filtering can drop every triggered skill; the fingerprint cannot be reproduced.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Naming the enum and the manifest makes the selector testable.
* **Proposed Edit:**
  * Location: line 77 and after line 98
  * Change: "`target` is one of `write`, `analyze`, or `chat`." Add `learning/skills.json` with `{"name","scope","priority","trigger"}` per shipped skill; "the fingerprint is SHA-256 over the rendered block and the ordered applied ids."

### N3. The analysis cache location is undefined [`egm-comprehension`, `egm-style`] — Severity: Major

* **Affected Scope:** line 145, R12 line 214, CUJ 4 line 243
* **Discrepancy Description:** `load_analysis` "marks a mismatch `stale`; no write to `projects/`," but the cache location is never stated.
* **Rationale:** The no-write claim cannot be checked.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One sentence names the existing store and the lazy behavior.
* **Proposed Edit:**
  * Location: line 145
  * Change: "Analyses live in `projects/<project>/scenes/scene_NN_analysis.json`; `load_analysis` returns the stored copy and marks it `stale` in memory when the fingerprint differs. It writes nothing."

### N4. The capture routing is inferred [`egm-comprehension`, `egm-style`] — Severity: Major

* **Affected Scope:** lines 26, 153
* **Discrepancy Description:** The problem names `apply_reconciliation`; the fix names `save_snapshot`.
* **Rationale:** The reader must infer the routing on which capture depends.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One sentence closes the inference.
* **Proposed Edit:**
  * Location: line 153
  * Change: "`apply_reconciliation` and `/api/save_scene` both pass through `save_snapshot`; the audit flag is the existing `audit` parameter."

### N5. Activation has no load-time enforcement [`egm-zoom-out`] — Severity: Major

* **Affected Scope:** line 149
* **Discrepancy Description:** "Requires an approval record" is a file convention; a hand edit activates a lesson.
* **Rationale:** The freeze depends on a check that does not exist.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** A read-time check turns the convention into an invariant.
* **Proposed Edit:**
  * Location: line 149
  * Change: "The loader rejects an active lesson without a matching approval id in `approvals.jsonl`; the error names the lesson and the missing approval."

### N6. The prompt-freeze closure is self-approved [`egm-comprehension`, `egm-style`] — Severity: Major

* **Affected Scope:** line 149
* **Discrepancy Description:** "The reading is approved at this gate" has no antecedent.
* **Rationale:** The sentence is the sole basis for narrowing the freeze.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Naming the gate and the approver makes the claim checkable.
* **Proposed Edit:**
  * Location: line 149
  * Change: Replace with "This reading requires human approval at the resolution gate; the approval is recorded in `goldfish_review_report.md`."

### N7. `prompt_snapshot`'s lesson fixture has no stable root [`egm-zoom-out`] — Severity: Major

* **Affected Scope:** line 167; `prompt_snapshot.py:46–49`
* **Discrepancy Description:** A lesson in git-ignored `learning/` is absent on a clean checkout; the temp lesson is not created.
* **Rationale:** Gate 2 cannot see a lesson on a fresh checkout.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Writing the fixture into the temp root is consistent with the existing pattern.
* **Proposed Edit:**
  * Location: line 167
  * Change: "`prompt_snapshot.py` writes one static skill and one static lesson into its temp root before rendering; the fixture is not read from `learning/`."

### N8. The run-to-capture join is undefined [`egm-zoom-out`] — Severity: Major

* **Affected Scope:** line 134; `generation.py:126–155`
* **Discrepancy Description:** `output_sha256 == pre_sha256` cannot hold because `split_scene_and_choices` strips markers.
* **Rationale:** The join never matches.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Hashing the saved scene text is the value both sides can compute.
* **Proposed Edit:**
  * Location: line 134
  * Change: "A run joins a capture when the hash of the saved scene text equals `pre_sha256`; the raw model response is hashed separately."

### N9. The run record is narrower than the claim [`egm-design`] — Severity: Major

* **Affected Scope:** lines 90, 112–116, 145; `generation.py:212, 342`
* **Discrepancy Description:** The schema lacks `temperature`, `arm`, and `unverified`; records are written only for three selector calls.
* **Rationale:** G6 and G8 cannot be proven from the record.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Adding the fields and naming the covered calls makes the record sufficient.
* **Proposed Edit:**
  * Location: line 115
  * Change: Add `"temperature":0.8,"arm":"treatment","unverified":false`; append "Run records cover `showrunner_prompt`, `analysis_prompt`, and `chat_prompt`; auditor and reconciler calls are logged in `usage_log.jsonl` only."

### N10. `save_snapshot` cannot receive the capture metadata [`egm-zoom-out`] — Severity: Major

* **Affected Scope:** lines 134, 153; `scenes.py:26–27`
* **Discrepancy Description:** `save_snapshot(n, text)` has no metadata parameters; the `(pre,post)` dedupe drops a second save with a different decision.
* **Rationale:** The choke point cannot receive the fields, and the dedupe contradicts "every explicit save."
* **AI Suggestion:** PROPOSE FIX
* **Justification:** An explicit `record_edit` at the accept seams avoids widening a shared primitive.
* **Proposed Edit:**
  * Location: line 153
  * Change: "`save_snapshot` keeps its signature; the accept seams call `learning.record_edit(scene, metadata, pre_text, post_text)` immediately before it. `record_edit` keys on `(signal_id)` and never dedupes a distinct decision; a repeat of the same `(pre,post,decision)` is idempotent."

### N11. The fixed-set exclusion rule is duplicated [`egm-structural`] — Severity: Major

* **Affected Scope:** lines 46, 161
* **Discrepancy Description:** The exclusion rule is stated twice near-verbatim.
* **Rationale:** Two normative copies drift.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Keep one copy in G7 and let Evaluation reference it.
* **Proposed Edit:**
  * Location: line 161
  * Change: Replace the second copy with "Eligibility follows G7."

### N12. The G5 measurement has no owner or artifact [`egm-comprehension`] — Severity: Major

* **Affected Scope:** lines 24, 44, 176
* **Discrepancy Description:** The measurement's owner, timing, and output are unstated.
* **Rationale:** The cap cannot be confirmed.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Delivery step 1 now names the artifact and the author.
* **Proposed Edit:**
  * Location: line 176
  * Change: "1. The author measures the current block and records `block_chars` and `item_count` in `learning/curation.json`; the same record holds the pin for the fixed set."

### N13. "Run" names two artifacts [`egm-structural`] — Severity: Major

* **Affected Scope:** lines 90, 97, 115, 213, 237
* **Discrepancy Description:** `runs.jsonl` has a schema; `eval/runs/<run_id>.json` exists only in prose.
* **Rationale:** R11 and CUJ 3 cannot tell which store they read.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One sentence separates the per-call log from the experiment summary.
* **Proposed Edit:**
  * Location: after line 116
  * Change: "`runs.jsonl` is the append-only per-call log. `eval/runs/<run_id>.json` is the experiment summary (pairs, arms, preferences, decision) and is written once per evaluation session."

### N14. R13 and R15 contradict each other [`egm-structural`] — Severity: Major

* **Affected Scope:** lines 215, 217
* **Discrepancy Description:** R13 says "re-run G12 twice"; R15 says "G12 runs once."
* **Rationale:** The verification and budget disagree.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One run is the budget; a re-run is only for a changed candidate.
* **Proposed Edit:**
  * Location: line 215
  * Change: "Run G12 once; re-run only if the candidate lesson or model slug changes."

### N15. Gates 9/11 coverage is overstated [`egm-style`] — Severity: Major

* **Affected Scope:** line 28; `gates_phase2.py:40–42, 80`
* **Discrepancy Description:** `state.json`, `scene_28_meta.json`, and `usage_log.jsonl` are allowlisted.
* **Rationale:** A write to them passes 9/11; only gate 12 catches it.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Naming the allowlist makes the claim accurate.
* **Proposed Edit:**
  * Location: line 28
  * Change: "Gates 9 and 11 fail on every changed path under `projects/` except the three allowlisted baseline files (`state.json`, `scene_28_meta.json`, `usage_log.jsonl`); gate 12 catches all."

### N16. "The author's paired preference is the only accepted signal" contradicts G6/G7 [`egm-style`] — Severity: Major

* **Affected Scope:** line 196
* **Discrepancy Description:** G6 allows unverified promotion and G7 lets author edits confirm lessons.
* **Rationale:** The absolute contradicts the stated lifecycle.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** "Only promotion evidence" is the accurate scope.
* **Proposed Edit:**
  * Location: line 196
  * Change: "The author's paired preference is the only promotion evidence."

### N17. The 100,000-character guard is presented as covering real chapters [`egm-style`] — Severity: Major

* **Affected Scope:** line 192
* **Discrepancy Description:** No observed chapter length is cited.
* **Rationale:** The guard is an assumption presented as a fact.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Labeling it an assumption is accurate.
* **Proposed Edit:**
  * Location: line 192
  * Change: "A 100,000-character guard is the v1 assumption; the author's chapters and the largest observed size are recorded in `learning/curation.json`, and the guard is revised if that size exceeds it."

### N18. Superlatives stand in for mechanism [`egm-style`] — Severity: Major

* **Affected Scope:** line 26
* **Discrepancy Description:** "The best learning signal" and "the clearest evidence of taste" are unmeasured.
* **Rationale:** The mechanism is stronger than the superlative.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** The overwrite fact is verifiable.
* **Proposed Edit:**
  * Location: line 26
  * Change: "**The pre-edit text is destroyed.** When the author accepts a model proposal, `apply_reconciliation` overwrites the pre-edit snapshot at `generation.py:243`. The diff between the model draft and the kept text is the only record of the author's edit, and it is gone at the moment it becomes useful."

### N19. A 20-call session has no failure handling [`egm-design`] — Severity: Major

* **Affected Scope:** line 159; `llm.py:49–53`
* **Discrepancy Description:** `llm_call` stops after three attempts across keys; a mid-run 429 aborts the session.
* **Rationale:** The experiment can stop with no valid decision.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Recording completed pairs and a minimum floor makes a partial run usable.
* **Proposed Edit:**
  * Location: line 159
  * Change: Append "The harness records completed pairs and resumes an interrupted session. A decision requires at least 8 completed eligible pairs; fewer is recorded as `incomplete`."

### N20. The concept anchor's blind set is deliberately violated without a record [`egm-style`, `egm-zoom-out`] — Severity: Major

* **Affected Scope:** line 47, Alternatives line 191; `concept_anchor.md:10`
* **Discrepancy Description:** The anchor defines "better" on a blind set; G8 is visible; no deviation is recorded.
* **Rationale:** The most important design deviation is silent.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One line records the human decision and its cost.
* **Proposed Edit:**
  * Location: line 191
  * Change: Append "This overrides `concept_anchor.md`'s blind-set preference; the author's recorded decision is the justification, and the cost is that arm knowledge can bias the preference."

### N21. The loader path is correct; the reviewer's nit is not carried [`egm-design`] — Severity: Nit

* **Affected Scope:** line 24; `core.py:288–311`
* **Discrepancy Description:** The reviewer said the loader reads `projects/default/kb/skills/`; `kb_path("skills")` tries that path and falls back to `projects/default/skills/`, where the 30 files live.
* **Rationale:** The draft's path is accurate; the finding is based on the first candidate path only.
* **AI Suggestion:** CONTEST
* **Justification:** `core.kb_path("skills")` returns `projects/default/skills/` when `kb/styles` is absent; no `kb/styles` directory exists in the repository. Add the fallback so a reader does not repeat the mistake.
* **Proposed Edit:**
  * Location: line 24
  * Change: "All 30 files in `projects/default/skills/` (`core.kb_path("skills")` falls back here) declare `trigger: always`".

### N22. The two-attempt loop is described imprecisely [`egm-style`] — Severity: Nit

* **Affected Scope:** line 207; `llm.py:49–53`
* **Discrepancy Description:** The code allows two attempts per key and three total.
* **Rationale:** "Two-attempt loop" understates the total.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One phrase fixes it.
* **Proposed Edit:**
  * Location: line 207
  * Change: "the existing two-attempts-per-key, three-total loop is unchanged."

### N23. Line 69 restates G1–G12 [`egm-style`] — Severity: Nit

* **Discrepancy Description:** The architecture preamble repeats the goals in one sentence.
* **Rationale:** Redundancy, not a defect.
* **AI Suggestion:** DECLINE
* **Justification:** The sentence frames the architecture; removing it does not improve the document.

### N24. "The protocol is tiered" is undefined [`egm-style`] — Severity: Nit

* **Affected Scope:** line 65, R15 line 217
* **Discrepancy Description:** The tiers are never listed.
* **Rationale:** The mitigation cites N11, which adds nothing.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** Three tiers can be named in one sentence.
* **Proposed Edit:**
  * Location: line 65
  * Change: "The protocol is tiered: G12 runs once; a promotion runs only when the author requests it; a small change runs no evaluation."

### N25. `## The Problem` deviates from the standard [`egm-structural`] — Severity: Nit

* **Affected Scope:** line 20
* **Discrepancy Description:** The standard heading is "Problem Statement."
* **Rationale:** Content is present.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** One-line rename.
* **Proposed Edit:**
  * Location: line 20
  * Change: "## Problem Statement".

### N26. Line 100 gives a redundant reason [`egm-style`] — Severity: Nit

* **Affected Scope:** line 100
* **Discrepancy Description:** "No `skills/` segment" is unnecessary because `learning/` is git-ignored.
* **Rationale:** Harmless redundancy.
* **AI Suggestion:** DECLINE
* **Justification:** The sentence states the gate condition explicitly, which helps a reader who does not know the ignore rule.

### N27. The prompt snapshot lesson fixture has no stable root — see N7.

### N28. The run-to-capture join is undefined — see N8.

### N29. `save_snapshot` metadata and dedupe — see N10.

### N30. The Overview promises patterns that G9 does not measure [`egm-zoom-out`] — Severity: Major

* **Affected Scope:** lines 14, 48
* **Discrepancy Description:** The Overview promises patterns and new directions; G9 measures quotes, weaknesses, and a plan.
* **Rationale:** A headline outcome has no criterion.
* **AI Suggestion:** PROPOSE FIX
* **Justification:** C13 already adds the pattern criterion; keep the promise.
* **Proposed Edit:**
  * Location: line 48
  * Change: Covered by C13: "The analysis must name at least one pattern with a quote from the chapter."

### N31. Approval is not enforced at load time — see N5.

## Resolution

Applied on 2026-12-13: every PROPOSE FIX item except N23 and N26; C8 amended; N21's fallback note applied. The draft is revision 3. The draft was re-read after the edits, and a scan found no remaining instances of the removed wording (`8 of 10`, `dirty file`, `approved at this gate`, `A promotion without`, `by signal id and content hash`, `no disjoint entry`, `two-attempt loop`, `Re-run G12 twice`, `only accepted signal`).
