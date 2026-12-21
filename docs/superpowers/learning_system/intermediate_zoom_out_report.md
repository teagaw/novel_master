# Goldfish Review Report — Stage 8 (Final Zoom-Out), Round 2

**Target:** `C:\Users\QQQ\Desktop\novel_master\docs\superpowers\learning_system\design_draft.md` (lines 1–262)
**Mode:** REVIEW
**Date:** 2026-12-13
**Reviewer:** `egm-zoom-out`

**Delivery note:** the first Stage 8 attempt ended with a provider usage error and produced no review. The reviewer was dispatched again in a fresh session and completed. Stage 5 findings B1–B2 were never delivered by `egm-zoom-out`; this stage cannot assess them.

**Status key:** `left` = the same failure remains; `new` = a new failure or a new instance on the same mechanism.

Context for the objective is sufficient. No premature-optimization finding: no cache, queue, shard, or async path. Revision 2 addresses none of the prior blockers; it partly addresses Stage 5 note 6 for lessons only.

## Blockers

### B1. Gate 3 cannot accept the module graph; the harness import makes it worse

- **Status:** S5-B3 and S5 note 2 — left; new instance. Lines 77–81, 168; also line 78.
- **Finding:** `learning.py` must be above `core` (0) and below `skills`/`scenes` (1); no integer layer passes gate 3, and a fractional layer is a hack. Line 78 puts the harness in `learning.py`, which must import `generation`/`analysis`; gate 3 walks nested imports, so that edge fails even after renumbering. Adding the module to `REFACTOR_MAP.md` does not make gates 5/13/16/17 inspect it (they glob top-level `*.py`); gate 3 is the only table reader.
- **Alternative:** Split the store from a standalone `refactor_snapshots/learning_eval.py` (the existing script home, skipped by gate 3) and regenerate the layer table once.

### B2. `LEARNING_LOCK` in `core.py` still breaks gate 17

- **Status:** S5-B4 — left. Lines 100, 168, 205.
- **Finding:** A second `threading.Lock()` in `core.py` makes gate 17 compare `["core.py","core.py","web_ui.py"]`; line 168 now asserts the passing result.
- **Alternative:** `LEARNING_LOCK = EVENT_LOG_LOCK`.

### B3. The G8/G10 fixture measures a different context than the pinned pairs

- **Status:** New. Lines 49, 159, 161.
- **Finding:** The harness rebinds `core.BASE` to a "minimal fixture project"; the selector and `retrieve_relevant_scenes` read through `project_base`/`kb_path` (`skills.py` 12–13; `scenes.py` 77–124), so the control arm is not the live prompt that generated the pinned pre texts. Both arms measure a different skills/canon/history context; no gate reads eval fixtures.
- **Alternative:** Copy the active project's skills, canon, structure, and history into the fixture and require the control output hash to equal each pair's pre hash; or run against a read-only snapshot.

### B4. The candidate cannot enter the treatment arm

- **Status:** New; S5 note 1. Lines 141–145, 178, 237.
- **Finding:** `build_context_block(target, text)` has no include/candidate argument and reads only active lessons; G8's "active + candidate" and G12's mounted lesson cannot be produced. The harness must mutate the live manifest before the decision or reimplement selection. Even if injected, the 8,000 cap can drop it (S5 note 1), making treatment equal control.
- **Alternative:** An explicit candidate/overlay argument and a per-pair guard that `applied` contains it and the fingerprints differ.

### B5. The rating record has no rating fields

- **Status:** S5-B5 — left. Lines 42, 107, 134, 153.
- **Finding:** The record still has no `rating`/`feedback`; `save_feedback` (`scenes.py` 45–47) stores both and `recent_feedback` renders both.
- **Alternative:** One rating line and a ledger-reading `recent_feedback`.

### B6. A rejection with no text change writes no signal

- **Status:** S5-B6 — left. Lines 42, 153.
- **Finding:** The hook fires only on a text diff; `apply_reconciliation` (`generation.py` 223–243) always saves the snapshot, so a reject-all with no edit writes nothing despite "including an empty accepted list."
- **Alternative:** Record before the diff check.

### B7. Curation precedes the fixed set, and the gate 12 sequence cannot pass

- **Status:** S5-B7 and B8 — left. Lines 161, 176, 255.
- **Finding:** Curation precedes the fixed set, so the "current prompt" for the pairs is already curated and R14/CUJ 6 lose the before arm. CUJ 6's copy → run gates → update hash → commit cannot pass: dirty skills fail 9/11 and gate 12 holds the old hash.
- **Alternative:** Pin the fixed set first; compute the new checksum outside the gate, update the literal, then run on a clean tree.

### B8. The fixed set stores no generation input

- **Status:** S5-B9 — left. Lines 159–161.
- **Finding:** Pairs store only pre/post and hashes; no direction/brief, canon hashes, or call, so two-arm generation is unreproducible. Building pairs edits live scenes and needs an unlisted gate-12 re-baseline.
- **Alternative:** Store the generation input (or message hash) and build pairs in the sandbox.

### B9. G9 has no harness step, fallback provenance, or deletion rule

- **Status:** S5-B10 — left; new deletion instance. Lines 48, 159.
- **Finding:** The harness runs writing arms only; G9 has no scoring step. `normalize_analysis` (`analysis.py` 361–366) always synthesizes a plan, so a missing plan passes. Separately, "quote the passage the author changed" cannot hold for deletions; a deletion-only pair can never pass, biasing 7/10.
- **Alternative:** Add the chapter-analysis step, a `plan_origin` flag, and derive spans from a diff; exclude deletion-only pairs.

### B10. No `LEARNING_ROOT`; the path rule is unresolved

- **Status:** S5-B11 — left. Lines 49, 88–100.
- **Finding:** If paths follow `core.BASE`, the harness writes runs into the temp fixture and cannot find `learning/eval/fixed/`; if `__file__`, the map's single-BASE rule is broken and nothing is redirected.
- **Alternative:** Declare the root and the path rule.

### B11. G8 and G6 still disagree on promotion

- **Status:** S5-B12 — left. Lines 45, 47, 237.
- **Finding:** G8 requires 8/10; G6/CUJ 3 allow an unverified promotion; no precedence.
- **Alternative:** Reserve `unverified` for a non-active candidate state.

### B12. The duplicate selector bypasses the cap

- **Status:** New. Lines 136–145; `skills.py` 55; `generation.py` 326; `analysis.py` 375; `import_pipeline.py` 94, 158; `web_ui.py` 49; `chat_context`.
- **Finding:** `build_context_block` is added beside `skills_prompt_block`, which still serves six call sites; G5's "one selector" and the cap are bypassed.
- **Alternative:** Make the old function delegate to the new one or migrate all callers.

### B13. The backup target can break gate 12

- **Status:** New. Line 204; `gates_phase2.py` 19–21, 100–103.
- **Finding:** R2 copies `learning/` into the external backup, whose root is the gate-12 `projects` checksum (125 files). If it lands under that root, the backup count/hash changes and gate 12 fails.
- **Alternative:** A sibling `pre-refactor/learning` target.

## Majors

1. **Stage 5 note 3 — left (167).** `prompt_snapshot.build` sets `core.BASE=tmp` after import (46–49); a lesson in git-ignored `learning/` is absent on a clean checkout, and the temp lesson is not created. Embed the fixture or write it into tmp.
2. **Stage 5 note 4 — left (134).** `output_sha256 == pre_sha256` cannot hold because `split_scene_and_choices` (`generation.py` 126–155) strips markers. Hash the saved scene text.
3. **Stage 5 notes 5 and 15 — left/new (45 vs 115).** The run schema lacks `temperature`, `arm`, and `unverified`, while G8 compares temperature and G6 promises the flag in the record.
4. **Stage 5 note 6 — partly addressed for lessons (130); left for skills (44, 77, 88–98).** Skill `scope`/`priority` still have no home; `skills_curation.md` puts them in a separate JSON manifest the layout never adds. Use one `learning/skills.json`.
5. **Stage 5 note 7 — left (141).** `target: str` is undefined (`write`/`analyze`/`both` vs `scene`/`analysis`/`chat`); scope filtering can drop all triggered skills. Name the enum.
6. **Stage 5 notes 8 and 9 — left (134, 153).** `save_snapshot(n, text)` has no metadata parameters; the choke point cannot receive six fields without a signature change and four other callers. The `(pre,post)` dedupe drops a second save with a different decision, contradicting "every explicit save." Use an explicit `record_edit` at the accept seams; key on decision/run.
7. **Stage 5 note 10 — left (46–47, 161).** One exclusion makes the denominator 9; 8/10 is impossible, with no minimum `n_disjoint`. Use 8 of `n_disjoint` with a declared minimum, else `contaminated`.
8. **Stage 5 note 11 — left (14, 48).** The Overview promises "patterns" and "new directions"; G9 measures quotes, ≤5 weaknesses, and a plan only. Add a patterns field/criterion or drop the promise.
9. **Stage 5 notes 12 and new (41, 172).** The rename list is in a Technical Plan that does not exist; the rename is cosmetic because the root problem is the 12,000-char slice, which G1 fixes without touching module/route/tests. Keep `analyze_novel`, relabel the UI, and inline the list if the rename is kept.
10. **Stage 5 notes 13 and 19 — left (47, 191; `concept_anchor.md` 10).** The anchor defines "better" on a blind set; G8 is visible and rejects blind A/B. No deviation is recorded. Hide arm labels until the preference is recorded, or record the deviation.
11. **Stage 5 note 14 — left (149).** Activation "requires an approval" but there is no load-time check; a hand edit activates. The same paragraph self-approves a narrower reading of the `AGENTS.md` prompt freeze. Reject active lessons without an approval id; record the human decision.

## Not Assessed

- Stage 5 B1–B2, not delivered.
- Whether `consolidated_review_report.md` resolves these; not supplied as a target.
- Frontend labels beyond `web_ui.py`.
- All 30 skill frontmatters.
- The actual backup contents.
