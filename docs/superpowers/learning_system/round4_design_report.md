# Round 4 — Design stage report

**Reviewer:** `egm-design` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 5, lines 1–435
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 5 blockers, 7 notes, 5 unassessed.

## Blockers

### D1. G8 run and promotion are not bound to the lesson or version

- **Affected:** lines 125, 141, 171, 185, 187, 290, 296; `promote`, `learning_eval.py run`, run/eval record schemas.
- **Step/defect:** `promote(lesson_id, version, run_id=None, unverified=False)` only checks that the run's `decision` is `"promote"` and that `eligibility(lesson_id)` returns at least 8 pairs. It does not verify that the run belongs to `lesson_id`, that it tested the requested `version`, or that the version file exists. The eval run record contains no candidate version, and `learning_eval.py run --lesson <id>` has no version argument while rendering `include=["<id>@v<NNNN>"]`.
- **Failure:** After a passing run for lesson A v0001, the author calls `POST /api/lesson/promote` for lesson B v0002 with A v0001's `run_id`. B has no incriminating evidence, so eligibility returns 10; the run decision is `"promote"`, so `promote` appends an approval and flips B's pointer without any comparison of B. Similarly, A v0002 can be activated using A v0001's run, and promoting a nonexistent version moves the pointer to a version that cannot load.
- **Gate:** `test_learning.py` covers approval presence, unverified activation, contamination, and rollback only; `learning_eval.py --self-check` checks control hash, candidate presence, and decision math only. Gates 2, 9, 11, and 12 do not inspect runtime approval/run joins. No gate detects the mismatch.
- **Recommendation:** Add `--version` (or explicit include) to the harness; record `lesson_id` and candidate `version` in eval results; have `promote` load the eval run by `run_id`, require matching lesson/version and an existing version file, and add mismatch tests.

### D2. Pinned control-block hash invalidates every fixed pair after the first active lesson

- **Affected:** lines 169, 185, 187, 296; fixed-set `control_block_sha256` and `build_context_block(..., include=[])`.
- **Step/defect:** `finalize` records one `control_block_sha256` per pair from the block rendered with `include=[]` at step 3. `run` treats a pair as invalid unless the current control block—also rendered with `include=[]`—equals that pinned hash. `include=[]` includes active lessons, but the plan has no re-pin or rebuild step after a lesson is promoted.
- **Failure:** Step 4 G12 passes and its lesson is promoted, or step 6 activates any lesson. The next candidate evaluation renders the control arm with that newly active lesson; its block differs from the step-3 pinned hash, so all ten pairs fail the control check. The harness cannot reach eight completed pairs, so no subsequent lesson can be evaluated or promoted. Bypassing the check would instead make the control arm differ from the pinned baseline.
- **Gate:** `--self-check` uses a fresh fixture with no active lessons, and the verification plan records only the one G12 run; no test covers a second evaluation after an activation. Gates 2 and 12 do not inspect eval runs.
- **Recommendation:** Define the control baseline explicitly: recompute and validate the control block per run and record its hash in the run record, rebuild/re-pin the fixed set when the active set changes, or freeze the control arm to curated-only. Add a post-promotion rerun test.

### D3. Evidence hashes are ambiguous against fixed-set hashes

- **Affected:** lines 46–47, 109, 158, 187, 290, 294; `eligibility`, signal schema, fixed-set schema.
- **Step/defect:** Evidence entries are `{signal_id, sha256}`, but a signal records both `pre_sha256` and `post_sha256`, and a fixed-set entry also stores both. `eligibility(lesson_id, fixed_set)` does not define which field the evidence hash represents or which fixed-set field it is compared against. `save_version` also does not validate that the hash matches the referenced signal.
- **Failure:** A signal from a fixed-set scene records `pre_sha256` in evidence, while eligibility compares only the fixed entry's `post_sha256` (or vice versa). The taught pair remains eligible and can be counted in the eight-pair promotion score, defeating G7/G8 circularity protection. A test fixture can silently encode whichever convention the implementation chooses, so the mismatch surfaces only in production evidence.
- **Gate:** `test_learning.py` only asserts that "its teaching entry" is excluded in its own fixture; there is no cross-hash or both-hash test. Gates 2 and 12 do not inspect manifests or evidence.
- **Recommendation:** Specify named hash semantics and exclude a fixed entry if any of its pre/post hashes matches any recorded author-evidence hash; validate evidence against the signal ledger; test both pre and post cases.

### D4. `/api/chat_draft` is omitted from selector and run logging

- **Affected:** lines 44, 128, 171, 318, 322, 387; `web_ui.py:441–474`; `chat.py:249–267`; `refactor_snapshots/prompt_snapshot.py:66–75`.
- **Step/defect:** G5 requires the selector's applied ids, excluded ids, and fingerprint on every call, and `runs.jsonl` is described as one record per prompt call "at every call site below." The `web_ui.py` change list covers generation, `/api/chat`, analysis, save, feedback, apply, and lesson routes, but not `/api/chat_draft`. That route calls `chat.draft_chat_prompt` and then `llm.llm_call(..., log=False)` with no selector block or run record.
- **Failure:** The author pastes a draft and asks a draft-chat question. The call bypasses the cap and all active chat lessons (`target="chat"` maps to `{analyze, both}`), writes no fingerprint/run record, and is not even entered in `usage_log.jsonl` because `log=False`. A later chat lesson promotion changes `/api/chat` but not draft chat, and the call cannot be attributed to an active set.
- **Gate:** `prompt_snapshot.py` builds `chat_prompt` only, not `draft_chat_prompt`; the listed tests add no draft-chat selector/run assertion; gates 2, 9, 11, and 12 do not scan runtime `llm_call` sites.
- **Recommendation:** Either bring `/api/chat_draft` through `build_context_block("chat", ...)` and record a run (decide `log` behavior), or explicitly exempt it in G5/runs and explain why; add a test for that decision.

### D5. `recent_feedback` has no project filter on the shared ledger

- **Affected:** lines 158, 290, 310; `scenes.py:45–57`; shared `learning/signals.jsonl`.
- **Step/defect:** `learning/signals.jsonl` is a single file outside `projects/`, and every record carries `project`. The step-5 `recent_feedback` specification says it returns the last `n` rating records after merging legacy files by `ts`, with no filter by the active project.
- **Failure:** Author rates a scene in project A, then switches to project B. `recent_feedback` returns A's rating and feedback, so `showrunner_prompt` feedback constraints, `improve_scene`, and CLI generation in B receive A's notes. Legacy merge is per-project, so the ledger path newly leaks cross-project feedback despite N4 and per-project identity.
- **Gate:** Planned tests cover order and tie-breaking only; gates 9, 11, and 12 see no changed project files and do not inspect runtime ledger reads. No cross-project test exists.
- **Recommendation:** Filter rating records to `core.project_base().name` before merging and sorting, and add a two-project test.

## Notes

1. **`add_scene(improve=False)` "makes no model call" (line 312) vs `generation.py:342`.** Scenario: implementer reads it literally; `generation.py:342` always calls the auditor and `test_edge_generation.py:269–277` expects audit output for `improve=False`. Does not hold: surrounding "writes no record" plus the auditor-only `usage_log` rule make the meaning "no showrunner call/run record", and a literal implementation is caught by pytest; narrow the wording.
2. **`prompt_baselines.json` change (line 330).** Scenario: each entry has five top-level fields (`name`, `extensions_sha256`, `extension_keys`, `prompt_hashes`, `approval`), so four—not three—remain unchanged. Also line 330 says the G1 slice removal moves the analysis hash while line 328 correctly notes the short fixture means the slice alone cannot move it; documentation error, not a runtime path, and gate 2 catches a baseline mismatch.
3. **`record_hypothesis` step assignment (lines 290, 296).** Scenario: the file list says it is step 3 for the harness call site, then lists it under the step-5 write side. Does not hold: the first statement resolves the intent; implement it by step 3 or `learning_eval.py analyze` fails when it calls `record_hypothesis`.
4. **Delivery-order labels.** Scenario: G1/G2 are called "commit 0" (line 286), while the G1/G2 acceptance tests are placed in step 3 (line 204), and `analysis.py` is labeled steps 1 and 3 while `prompt_baselines.json` updates in step 2. Does not hold: the explicit N5/baseline instruction makes the intended order recoverable, but the step labels should be reconciled (see structural S1/S2).
5. **New 404 on unknown `/api/apply_proposals` scene (line 322).** Scenario: existing `test_edge_web.py:785–797` posts scene 1 in an empty project and monkeypatches `apply_reconciliation`, so the test needs a scene/meta fixture or the route check will change its result. Does not hold: pytest catches this during step 5.
6. **`record_edit` missing-snapshot signal (lines 179, 290).** Scenario: with only `pre_text`, a missing snapshot and an empty snapshot file both arrive as `""` unless `record_edit` also inspects the snapshot path or accepts an explicit flag. Does not hold: the absent-snapshot test covers the common case, and implementers can inspect the file path.
7. **Unvalidated evidence provenance.** Scenario: `save_version` accepts an arbitrary `evidence` dict and does not verify each `signal_id` exists in the author signal ledger rather than being a hypothesis id. Does not hold: only the local author calls the API and hypotheses use a separate log, so accidental confirmation is unlikely; validation would make G7 explicit.

## Unassessed

- Whether the ten-pair fixed set will leave at least seven counted G9 pairs once deletion-only pairs and `plan_origin: "fallback"` responses are excluded; if more than three pairs are excluded, "at least 7" is impossible and G9 always fails.
- Whether the 100,000-character guard fits the configured model's actual token/context budget; the design records only a character guard and calls it revisable.
- Whether the curated 30-file skill edits produce the claimed roughly 3.4 KB core block and fit the 8,000-character cap while keeping the gate-12 checksum count at 125.
- Whether the proposed `prompt_snapshot` fixture files and manual G12 manifest/approval files load through the real selectors with the exact schema the future `learning.py` implements.
- Whether the external backup directory is present and writable and whether the restore drill succeeds; outside the repository and not exercised by the design review.
