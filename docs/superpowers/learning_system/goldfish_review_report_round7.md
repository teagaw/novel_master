# Goldfish review report — round 7

**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 9 (459 lines)
**Sources:** `round7_design_report.md` — 7 blockers, 7 notes, 5 unassessed; `round7_structural_report.md` — 0 blockers, 4 notes, 0 unassessed; `round7_style_report.md` — style stage not completed (provider free-usage limit); zoom-out not run.
**Resolution mode:** `auto accept` (standing instruction, as in rounds 3–6).

**Status: resolved. 7 design blocker decisions (D1–D7), 4 structural notes applied. Revision 10 applies them. Per the user decision of 2026-12-24, revision 10 is implementation-ready and no round 8 is run.**

## Blocker decisions

### D1 — `record_edit` idempotency lost distinct proposal sets

**Taken: key idempotency on the full record identity; keep the post-`save_snapshot` retry.**

G3, §Capture points, and `record_edit` now use the key `(project, scene, decision, plan_origin, pre_sha256, post_sha256, proposals_sha256, run_id)`, where `proposals_sha256` is the SHA-256 of `json.dumps(proposals, sort_keys=True, ensure_ascii=False)` (null for `None`). When `pre_sha256 == post_sha256`, a full-key match is tried first, then an existing signal matching the same fields with `post_sha256` and `proposals_sha256`/`run_id` but ignoring `pre_sha256` — the retry after `save_snapshot` — and otherwise the call appends. A different proposal set, run id, plan origin, or decision always appends. `test_learning.py` gains the different-proposal and different-run-id cases.

### D2 — Run records had no source for `lesson_id` or `unverified`

**Taken: replace the single `lesson_id` with a selector-provided `lessons` list plus a boolean `unverified`.**

`build_context_block` returns `lessons: [{lesson_id, version, unverified}]` and `unverified: bool`. Run records store `lessons` and `unverified` copied from `ctx["lessons"]`/`ctx["unverified"]`; a candidate mounted through `include` is `unverified: true` only when it is the active version. The selector contract, `skills.py`, `chat.py`, the `/api/chat` route, `analysis.py`, and the partial `chat_context` test stubs are updated; with no rendered lesson the fields are `[]` and `false`.

### D3 — `rollback` left the manifest `unverified` flag stale

**Taken: derive `unverified` from the restored version's promotion approval on every pointer move.**

`promote` writes its `unverified` flag into the manifest in the same atomic pointer write. `rollback` copies the target version's matching promotion approval flag into both its approval record (`unverified`) and the manifest in the same atomic write. The manifest description, approval description, `rollback` signature, CUJ 4, the rollback route, G6, and the tests (both directions: unverified→verified→rollback and verified→unverified→rollback) are updated.

### D4 — `base_messages_sha256` was stored but never checked

**Taken: verify the messages digest before spending and refuse tampered pairs.**

§Evaluation defines `base_messages_sha256` as the SHA-256 of `json.dumps(messages, sort_keys=True, ensure_ascii=False).encode("utf-8")`, matching `prompt_snapshot.digest`. `finalize` stores it; the `run` path recomputes it over the stored `messages` and asserts it alongside `base_block_sha256` before any model call; a mismatch makes the pair invalid. `--self-check` mutates one stored message and expects refusal; G8 records the tamper test.

### D5 — `record_run` had no failure-isolation or ordering contract

**Taken: make `record_run` best-effort and name its call-site ordering.**

`record_run` appends under `LEARNING_LOCK`, catches any append error, writes it to stderr, and still returns the generated `run_id`. Call sites invoke it once per model call after parsing the model response and before writing the output or returning, and never repeat the model call when only the record fails. Tests cover an append I/O failure at the unit level and a route run that still returns the output with one model call.

### D6 — G9 quote matching was not implementable as written

**Taken: define normalization, the offset map, overlap, repeats, and deletion-only precisely.**

Changed spans are the `[i1, i2)` ranges in the pre-edit text from `difflib.SequenceMatcher(None, pre, post, autojunk=False).get_opcodes()` for every non-`equal` opcode. Normalization collapses each maximal whitespace run to one space and leaves all other characters unchanged; a parallel index map sends each normalized character to its original offset range. A quote matches when its normalized form occurs at least once and any occurrence's mapped range intersects a changed span; a repeated phrase matches if any occurrence overlaps; an empty normalized quote never matches; a deletion-only pair (all non-equal opcodes `delete`) is excluded from numerator and denominator. The harness implements `quote_overlaps_changed_span(pre, post, quote)` and `--self-check` exercises a whitespace-collapsed quote, a repeated phrase inside and outside a changed span, a deletion-only pair, and overlapping spans.

### D7 — Non-selected prompt baselines could not be rendered or checked

**Taken: add a named key-filtered renderer and make gate 2 check every baseline entry.**

`prompt_snapshot.py` gains `render_for_keys(keys)`: it filters the shipped `extensions.json` sections by entry `key`, temporarily sets `core.EXTENSIONS` and `core.DIMENSION_ORDER` for one render, restores them in `finally`, renders the default for `[]`, and fails naming a key absent from the shipped file. `build(tmp, extension_keys=None)` uses it, and `main()` renders and matches every `prompt_baselines.json` entry with its own `extension_keys`, exiting 1 naming the first mismatch. The step-2 baseline update uses `render_for_keys(entry["extension_keys"])`, and the gate impact table and G5 verification record the all-entry check.

## Structural note resolutions

| # | Note | Resolution |
|---|---|---|
| 1 | `guarded_names.json` partial fields | All eight fields (`name`, `kind`, `owner`, `guarded_because`, `internal_readers`, `external_readers`, `patch_sites`, `moves_at`) listed for all three new entries. |
| 2 | No recorder named for non-selected baselines | `render_for_keys` named in `prompt_snapshot.py`; gate 2 iterates every entry (same change as D7). |
| 3 | Gate impact table omitted gates 10 and 14 | Added a `10, 14` row: gate 10 sees one `EVENT_LOG_LOCK = ` line, gate 14 sees no new import (`os` already imported). |
| 4 | G3 “schema in Proposed Architecture” imprecise | Now points to “the Signal schema in §Records”. |

## Application notes

- Revision 10 applies D1–D7 and the four structural notes; no source code, tests, or sibling documents change in this pass.
- Design-stage notes 1–7 (live analysis hypotheses, stored analysis `run_id` propagation, evidence disjointness, excluded-id format, fresh-root creation, legacy `skills_sig`, malformed `patterns`) are not blockers and were not applied; they remain implementation checks.
- Round 7 style did not complete (provider free-usage limit) and zoom-out did not run; the round already had 7 design blockers, so the clean-round count was zero regardless.
- Per the user decision, the review loop stops here: revision 10 is implementation-ready and no round 8 runs.
