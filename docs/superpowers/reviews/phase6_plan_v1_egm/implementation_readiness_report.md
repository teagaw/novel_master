# Stage 9 — Implementation Readiness Test

Target: `Phase 6 Extensibility Plan v1.md`, DetailedRange lines 131–255.
Reviewers: `egm-implementation-readiness` (implementation-readiness-standard), `egm-codebase-details` (implementation-readiness-standard), `egm-style` (no standard). All Mode: REVIEW, fresh sessions.

## egm-implementation-readiness — Blockers

1. **Gate 23 active from 6.1.1 with no artifact-creating or gate-2-rewiring step.** `prompt_baselines.json` does not exist; `prompt_snapshot.py` reads only `prompt_baseline.json`. At 6.1.1 gate 23 cannot run → rule 8 reverts. At 6.1.5 an approved dimension changes the hash, gate 2 goes red, or the agent edits the immutable baseline — the failure B1 claims to fix. Fix: prerequisite step creating/seeding the index and rewiring gate 2 tooling; 6.1.5 performs the change.
2. **Gate 25 fails at 6.3.1 and 6.4.1.** Only 6.1.1 records a new guarded name; `chat.HANDLERS` and `web_ui.ROUTES` are created without rows in `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md`, so gate 25 reverts those steps. Fix: amend both steps with exact rows and patch-site values.
3. **Gate 21 active from 6.1.1; test file created at 6.1.4; 6.0.5 names no file.** Fix: name `test_extensibility.py` in 6.0.5 with a passing test, or move gate 21 activation to 6.1.4.
4. **Gate 24's "recorded empty default" hash is never recorded.** Fix: fix exact shipped bytes and record SHA-256 in a named artifact inside 6.1.1; name it in gate 24.
5. **Gate 26's AST undefined-name checker has no creating or identifying step.** Fix: add a numbered step naming the exact checker script and command before 6.1.1.

**Notes (Major):** §14 execution order never applies the §8 plan amendment; §3.1 field names differ from the design and every step written against them must be re-derived; 6.1.1 "set the string-length limits" leaves integers undecided; 6.0.4 cites a Phase 5.1 spec not in scope; 6.4.1 matcher representation undefined; 15-vs-16 chat tests; success criterion #3 contradicts Rule C; hash algorithm unspecified; open questions supply defaults. **Unassessed:** pre-existing checker/index, route expressibility, `index.html`, cache paths, `chat_prompt` action enumeration, E5 feasibility.

## egm-codebase-details — Blockers

1. **Baseline protocol has no executable step.** Verified: `refactor_snapshots/prompt_snapshot.py:16` hardcodes `BASELINE = ROOT / "refactor_snapshots" / "prompt_baseline.json"`; no `prompt_baselines.json` exists. Gate 2 cannot pass an approved baseline commit; gate 24 has no recorded hash. Fix: prerequisite step creating the index, rewiring the script, recording the shipped hash, and gating gate 2 after a baseline commit.
2. **Gate 9 not reconciled with `extensions.json`.** The handoff defines gate 9 as "no data/config file changed by a step"; 6.1.1 creates a data/config file, so gate 9 reverts it and E1 cannot start. Fix: reference v5's narrower definition (`projects/`, `config.json`, `genres.json`, `characters.json`, skill markdown) and exempt `extensions.json` and `refactor_snapshots/` artifacts.

**Notes (Major):** 6.0.2 self-contradictory and would halt at the first step; no consolidated Target Scope & File Boundary table; E5 has no step list (explicitly deferred). **Nit:** 15 vs 16 chat tests. **Unassessed:** all runtime paths and [VERIFY] items; cache writers; `chat_prompt`; `index.html`; ephemeral port; `IMPROVE_OPTIONS` true reader.

## egm-style — Blockers

1. **6.1.1 "Set the string-length limits" supplies no values.** Rule 5 defers the maximum to 6.1.1, which names no integers; implementer invents them; gates are insensitive because the shipped file has no string fields. Fix: state exact integers or name the authoritative file.
2. **Gate 24's "recorded empty default" has no antecedent or location.** Fix: add to 6.1.1 "Record the SHA-256 of the shipped `extensions.json` in `<named file>` under `<named key>`" and name it in gate 24.

**Notes (Major):** success criterion #3 self-contradictory; "registry" in 6.3.1 ambiguous. **Nits:** "with attention to" in §6.5; blocker IDs B3/B2/B4 opaque; "recording current behavior" open-ended; "Known" off-scale. **Unassessed:** Phase 5.1 spec existence; chat-test count; byte-identical claims.
