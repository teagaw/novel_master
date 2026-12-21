# Round 6 — Structural stage report

**Reviewer:** `egm-structural` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 7, lines 1–457
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 3 blockers, 6 notes, 5 unassessed.

## Blockers

### S1. `REFACTOR_MAP.md` says `core` “stays at `-1`”, but the current layer block has `"core": 0`

- **Step:** update the gate-3 layer block in `REFACTOR_MAP.md`: add `learning` at `0`, and (per line 81) move `core` to `-1`.
- **Failure:** an implementer who applies line 356 literally leaves `"core": 0` and adds `"learning": 0`. `learning.py` imports only `core` (line 291), so gate 3 compares `0 <= 0` (`gates_phase2.py:62`) and reports `learning->core` as a same-layer import.
- **Gate:** gate 3 and `test_architecture.py::test_import_direction` both fail immediately; fix the wording to “core becomes `-1`”.

### S2. `index.html` is tagged “steps 1 and 6” although the reject-all capture it specifies is step-5 work

- **Step:** Delivery order step 5 is “ledger, capture hooks, ratings” (line 207); step 6 is “Lesson store, lifecycle UI, approvals” (line 208). No step-5 entry names `index.html`, yet line 344 requires `applyProposals()` to drop `.filter(p=>p.accepted)` and the early return and post all proposals, and `discardRecon()` (`index.html:1400–1423`) to POST an empty accepted list.
- **Failure:** following the per-file step tags, the JS changes wait until step 6; at the end of step 5, reject-all in the UI still closes the panel without POSTing, and `applyProposals()` with nothing checked still alerts and returns, so G3’s “including reject-all” is not reachable from the app.
- **Gate:** `test_edge_web.py` posts an empty accepted list directly to `/api/apply_proposals`, and no gate or test loads `index.html` JS; gates stay green while the UI path writes no signal. Tag `index.html` “steps 1, 5, and 6”.

### S3. Lesson store and approvals are scheduled to both step 5 and step 6

- **Step:** line 294 labels `learning.py`’s “Step 5 write side” as owning “the lesson manifest, immutable version files, and approvals” (`save_version`, `promote`, `reject`, `rollback`, loader checks), and line 306 tags `test_learning.py` step 5 with tests for version immutability, the three approval records, rollback, and contamination. Delivery order puts “Ledger, capture hooks, ratings” in step 5 (line 207) and “Lesson store, lifecycle UI, approvals” in step 6 (line 208), and line 287 says step numbers are Delivery order’s.
- **Failure:** following Delivery order, step 5 omits the `learning.py` write-side lesson store/approvals while the step-5 test file exercises them; following line 294, step 6’s deliverables are pulled into step 5. Either the step-5 tests fail against missing functions, or both code and tests slip to step 6 without the plan noticing.
- **Gate:** pytest catches the missing functions if `test_learning.py` is written as tagged at step 5; if code and tests are both deferred, step 5’s gate passes with the step-5 lifecycle verification absent, and no gate checks step assignment. Assign lesson store/approvals to one step in both sections.

## Notes

1. **Fixture lesson metadata placement.** Line 348 could be read as putting `target: both` and `priority: 1` in the lesson file frontmatter, contradicting line 154 (“Lesson files carry only `name` in frontmatter. Status, target, priority, and evidence live in the manifest”). Unlikely: line 154, the manifest schema (line 133), and the `read_lessons` contract are explicit, and the prompt_snapshot “selector returns the fixture” assertion (gate 2) fails if the lesson does not render.
2. **`/api/lessons` response omits `name`.** Line 415 lists fields without `name` while `list_lessons()` includes it (line 292). Unlikely: the route can return `list_lessons()` verbatim and the panel spec (line 344) implies the full lesson list, so the table looks abbreviated.
3. **Gate 2 row “updated once” vs all three entries.** Line 194 says the pinned baseline entry is updated once while line 350 says all three `prompt_baselines.json` entries change. Unlikely: line 350 explicitly names all three and gives the per-entry procedure, and gate 2 selects one entry by `extensions.json` hash.
4. **`/api/chat` anchor.** Line 342 anchors `/api/chat` at `web_ui.py:507`; the route starts at 475 and 507 is the `llm.llm_call` line inside it. Unlikely: the anchor is inside the route at the model call after which the run record is written, matching the other route anchors.
5. **Step 1 does not name `learning_eval.py`.** Line 203 does not name it though line 308 tags it steps 1 and 3 and line 309 says `measure` writes `curation.json` at step 1. Unlikely to change behavior: line 203 only requires the measurement fields and `curation.json`, and line 309 fixes the `measure` fields.
6. **“Other three fields” ambiguity.** Line 350 could mean entry fields or the three unchanged prompt hashes. Unlikely: the clause follows “in every entry’s `prompt_hashes`”, which has exactly five keys, of which two are named.

## Unassessed

- Whether any references to `analyze_novel` or `/api/analyze_novel` remain in files not listed in the G2 rename list; the reviewer’s toolset denied `grep`, so only the listed files and the five runtime/test locations were checked.
- Whether all 30 files under `projects/default/skills/` declare `trigger: always` and their rendered size is 17.3 KB; the bodies were not opened or measured.
- Whether `projects/default` is not a git repository (line 26); git commands could not be run read-only.
- Whether gate 12’s external backup currently matches the recorded checksum and whether the default `NOVEL_MASTER_BACKUP` path exists; no execution.
- Whether the harness sandboxing (temporary `core.BASE`, redirected usage log, real `projects/` hash assertion) prevents live-state writes at runtime; verified only against the cited source anchors.
