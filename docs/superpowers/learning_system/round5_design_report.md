# Round 5 — Design stage report

**Reviewer:** `egm-design` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 6, lines 1–455
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 4 blockers, 8 notes, 4 unassessed.

## Blockers

### D1. `draft_chat_prompt` receives `ctx["block"]` with no change step and no test coverage

- **Step:** line 341 (`web_ui.py`) says `/api/chat_draft` passes `ctx["block"]` into `chat.draft_chat_prompt`, but the `chat.py` entry (line 337) only changes `chat_context` and the `chat_prompt` slice; no step adds a `draft_chat_prompt` parameter or states where the block enters its system prompt (`chat.py:249` currently takes four arguments and builds from analysis + draft only), and no planned test (lines 368, 373) asserts the block in the draft-chat prompt.
- **Failure:** adding a required fifth argument raises `TypeError` at `test_edge_chat.py:359, 369, 374, 384, 391` and in the `/api/chat_draft` stub `fake_prompt(draft, analysis, history, message)` at `test_edge_web.py:893`, turning the route into a 500 and failing pytest. Adding an optional argument and leaving the prompt unchanged (or choosing an arbitrary insertion point) silently omits the selector block from draft chat.
- **Gate:** in the optional-argument case no gate catches it: `prompt_snapshot.py` renders only showrunner, auditor, analysis, reconciler, and `chat_prompt` — not `draft_chat_prompt` — and the verification table / test bullets contain no draft-chat prompt assertion. In the required-argument case pytest catches it, but the plan gives no instruction for the five existing call sites/stub.

### D2. `apply_reconciliation` writes the ledger record inside the `mp.exists()` guard and broad `except`

- **Step:** line 331 places `learning.record_edit` "immediately before the `save_snapshot` at line 243", which in `generation.py` is inside `if sp.exists() and mp.exists():` (line 237) and inside the `try:` (lines 238–243) whose `except (json.JSONDecodeError, OSError, ValueError)` is line 244. G3 (line 42) requires one append-only record for every explicit apply call; no step places the record where a missing or unreadable meta file cannot skip it.
- **Failure:** scene present, meta missing → guard false → proposals are applied at line 230 and state rebuilt, but no signal is recorded. Malformed meta JSON → line 239 raises before the record call, the broad except swallows it, and the function returns `rebuilt: True`. Both violate G3 ("accepted, rejected, and edited outcomes" / every explicit apply call).
- **Gate:** `test_learning.py` (line 305) and verification row G3 (line 429) cover accepted, reject-all, missing-snapshot, and empty-list only; `test_edge_web.py` (line 368) adds missing-snapshot and empty-list only; the existing `test_apply_reconciliation_bad_meta_is_swallowed` asserts only `rebuilt is True` and still passes with zero records. Route 404 handling does not cover direct calls to the public facade.

### D3. `/api/chat` run-record fields come from an unpinned `chat_context` shape, and existing tests stub partial contexts

- **Step:** line 337 says `chat_context` returns the selector's `applied`, `excluded`, and `fingerprint` "in the context" without pinning key names or nesting; line 341 says the `/api/chat` route (line 507) writes the run record "from the selector fields `chat_context` returns". No step updates the partial `studio.chat_context` stubs in `test_edge_web.py` (lines 853 `{}`, 871, 966, 985) or defines a fallback for absent keys.
- **Failure:** if the route subscripts the keys (e.g., `ctx["applied"]`, `ctx["fingerprint"]`), every existing `/api/chat` test raises `KeyError` → 500 → the status assertion at `test_edge_web.py:966`/neighbors fails. If the route uses `ctx.get(..., default)` like existing lines 498/500/512, existing tests pass but any context missing those keys writes a record with empty selector fields; the one new chat run-record test (line 368) does not exercise omitted fields.
- **Gate:** the prompt gate cannot see run records, and the plan specifies neither the context key names nor a test asserting the defaults for the existing partial stubs, so the silent-empty variant passes every gate.

### D4. G9 weakness-cap test is claimed in Verification but absent from the scheduled test changes

- **Step:** G9 (line 48) requires "No more than five weaknesses are returned, and `normalize_analysis` enforces the cap." Verification row G9 (line 435) claims "weakness cap and `patterns` preservation tests", but the `test_edge_analysis.py` bullet (line 372) schedules only the `patterns` preserve/default test; `test_edge_analysis.py` today (lines 225–273) has no case with more than five weaknesses.
- **Failure:** if `normalize_analysis` omits the truncation, truncates at the wrong count, or filters after truncation, all scheduled tests pass and the cap is unverified.
- **Gate:** the prompt snapshot contains no weaknesses list, and the verification table's claim does not schedule the test. The plan's test list and its verification proof disagree.

## Notes

1. **Stale module prose.** `skills.py:3` says "Imports only core (downward)" while the plan adds `import learning` at line 337, and `REFACTOR_MAP.md` §1.6's `__file__`/`BASE` claim is contradicted by the new `LEARNING_ROOT` and manifest paths; the plan updates only the layer JSON, the counts sentence, and the §1.5 table (and calls three added names "both"). Does not hold as a blocker: no gate parses prose, and gate 3's actual source, the JSON block, is explicitly updated.
2. **`REFACTOR_MAP.md` line 355 wording.** "`core` becomes `-1` and `learning` becomes `0`; every existing module keeps its number" contradicts itself because `core` is existing. Does not hold: the explicit first clause states the value, and gate 3 / `test_architecture.py` reject a same-layer `core → learning` import, so the mistake cannot pass silently.
3. **`prompt_baselines.json` "the other four fields" (line 349).** Each entry has five prompt hashes, two of which change, leaving three unchanged prompt hashes (plus entry metadata). Does not hold: the same sentence names the two changing hashes in all three entries, and gate 2 compares actual hashes, so only the count word is loose.
4. **`guarded_names.json` `patch_sites: 0` (line 361).** `conftest.py`'s new autouse fixture monkeypatches `core.LEARNING_ROOT` and `prompt_snapshot.build` assigns it, so zero is wrong metadata. Does not hold: gates 13/17 read the name list, not `patch_sites`, and no gate inspects that field.
5. **Lesson rendering format unspecified.** The plan pins the skill header/body format (`--- Skill: <name> ---`, line 370) but not the lesson header/body separator or spacing. Does not hold: `prompt_snapshot.py` (line 347) includes a fixture lesson and passes the block to `analysis_prompt` and `showrunner_prompt`, so the implemented format becomes hash-pinned at gate 2; the gap is pre-pin reviewability, not gate detection.
6. **`/api/save_scene` manual-branch `plan_origin`.** Line 341 says `decision="edited"` with `plan_origin` "from the loaded meta (otherwise `model`)" without stating whether `plan_edited` true maps to `author` as the schema (line 112) says. Does not hold: the test bullet (line 368) says "origin from meta" and the apply path states the mapping explicitly; wording gap unlikely to fail a gate.
7. **`prompt_snapshot.build(tmp)` runs twice on one tmp dir.** If the fixture approvals are appended rather than overwritten, the second build has duplicate approval lines; the loader accepts any matching promote approval and the prompt hashes are unchanged, so the double build is harmless. If the fixture format were wrong, line 347's "selector returns the fixture" assertion fails gate 2 immediately.
8. **`load_analysis` vs `analyze_scene` empty-block asymmetry.** `analyze_scene` retains the empty-block bypass while `load_analysis` computes a fingerprint and can mark a cache stale; with the curated core set the block is never empty in production, so the divergence is behavior-only.

## Unassessed

- Runtime correctness of the not-yet-written `learning.py` and `refactor_snapshots/learning_eval.py` (lock discipline, atomic/idempotent appends, contamination and decision math) — specification only.
- Whether the 30 files named at line 351 and the trigger lists in `skills_curation.md` exactly match `projects/default/skills/` and whether the substring triggers fire on realistic scene/chapter text — not verified beyond the stated 5/18/7 counts.
- The refreshed gate 12 `recorded` checksum and external backup state under `NOVEL_MASTER_BACKUP` — depends on the future curation commit and backup directory, not inspected.
- The new lesson panel and `applyProposals` changes in `index.html` beyond the two renamed anchors — no markup/JS behavior review possible from the plan alone.
