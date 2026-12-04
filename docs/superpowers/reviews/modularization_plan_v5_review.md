# Novel Studio Modularization Plan v5 — EGM Review Report (notes addressed)

**Iron-hand rule applied.** A finding is a blocker only if this report can state (1) the step or required-but-absent step, (2) the concrete failure path, and (3) which gate turns red or why none catches it. Everything else is a Note or Unassessed, one line each, ranked by plausibility.

**Inputs.** Four EGM reviewers re-reviewed the edited plan and reported zero blockers. All 15 Notes from that review have now been addressed in the plan with 20 targeted edits (374-line file). Two Unassessed items were resolved by direct verification; the rest are assigned to a named gate or phase step below. This report supersedes earlier versions.

**Direct verification performed 2026-11-28.** `git status --porcelain` shows uncommitted edits in `studio.py`, `import_pipeline.py`, and three tracked `projects/` files; `git ls-files products/novel_master/projects` returns 125 files; no process is listening on 8765. `python -m pytest --collect-only -q -p no:cov` collects 68 of 69 tests with 1 deselected (the slow test).

## Blockers

None. All five earlier blockers remain closed and the 20 note-addressing edits introduced no new blocker.

## Notes

1. **[addressed]** 0.5a's state-write/events assertions needed fake audit JSON with `state_updates`; the bullet now requires an event with non-empty `state_updates` and pins `BASE` to `tmp_path`.
2. **[addressed]** The Phase 5.2 entry-point replay was not a numbered gate; it is now gate 20, active at 4.w and Phase 5.2, with a definition in §7.2 and a matrix row.
3. **[addressed]** Gate 16's scope was ambiguous for importers; §7.2 now scopes it to modules that declare `__all__` and requires `studio.py` to declare one from Phase 2.
4. **[addressed]** §9 rollback could not restore a deleted facade; §9 now requires deleted files in the step list and restores them by path from the last-green commit.
5. **[addressed]** Phase 0.6 had no expected delta after 0.5; §0.6 now states that the reported 43/6 counts predate 0.5 and the post-0.5 totals are the baseline.
6. **[addressed]** Gate 15a was weaker before 4.z; §7.2 now states the intermediate state is intentional and the "no definitions" clause belongs to 15b at 4.z.
7. **[addressed]** 0.5c's flat keys might not exercise line 86; the bullet now requires at least one `DIMENSION_KEYS` member.
8. **[addressed]** 0.5b's `main` smoke needed a scripted input sequence; the bullet now specifies direction, brief, `q`.
9. **[addressed]** 0.5a said "Pin `CONFIG`" but not `BASE`; the bullet now pins `BASE` to `tmp_path`.
10. **[addressed]** §8's entry-point risk row was stale for Phase 5; its mitigation now includes the gate 20 replay at Phase 5.2.
11. **[addressed]** Gate 4 listed `studio` at 5.2 despite the deletion option; the matrix row now drops a deleted facade from the module list.
12. **[addressed]** Gate 15b omitted the ≤50-line `main` exception; §7.2 now adds it to the allowed definitions when Phase 1 keeps `main` in the shim.
13. **[addressed]** §2 reported `main` as 136 lines; §2, §3.2, and §11 now say 135, matching `studio.py:1046–1180`.
14. **[addressed]** Phase 1.9's `__all__` list had no cross-reference to step 2.3; item 1.9 now states that `studio.py`'s list equals the item 1.7 surface.
15. **[addressed]** Phase 3/4 extractions had no numbered step IDs; they are now numbered 3.1/3.2/… and 4.1/4.2/…, one commit per step.

## Unassessed

1. **Resolved by direct command:** git state — 125 tracked project files, uncommitted edits in `studio.py`/`import_pipeline.py` and three project-data files; Phase 0.2's human prerequisite is still required.
2. **Resolved by direct command:** 68/69 tests collected, 1 deselected; no listener on 8765, so Phase 0.2's server-stop check already passes.
3. **Deferred to gate 7 / §10:** whether break-the-mock actually fails all 49 patch sites; gate 7 requires the result per moved target in the commit message and §10 requires every target to pass.
4. **Deferred to Phase 0.7 / gate 2:** prompt-snapshot determinism and immutable-baseline mechanics; Phase 0.7 runs twice and stops on a difference, gate 2 diffs the baseline.
5. **Deferred to Phase 0.9 / gate 1:** whether 0.5a and 0.5c pass and leave real `projects/` untouched; Phase 0.9 records the baseline and gate 1 compares per-file counts.
6. **Deferred to Phase 1.1 / gate 18:** machine-readable destinations; Phase 1.1 now writes a machine-readable destination list and gate 18 checks completeness against it.
7. **Deferred to Phase 1.7 / gates 8, 15b, 16:** machine-readable shim surface; Phase 1.7 now writes a machine-readable file those gates read.
8. **Deferred to execution of gates 16 and 13b:** their implemented behavior; §7.2 now scopes gate 16 and assigns gate 13b ownership from `guarded_names.json`.
9. **Human decision:** whether Phase 5 runs and whether the facade is deleted or reduced to the guard; §11 open question 3 and §12 step 4 defer this after Phase 4.
