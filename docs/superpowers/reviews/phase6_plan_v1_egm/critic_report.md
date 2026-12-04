# Stage 7 — Critic Review

Target: `Phase 6 Extensibility Plan v1.md`, FeatureRange lines 1–130.
Reviewers: `egm-design` (feature-spec-standard), `egm-structural` (feature-spec-standard), `egm-style` (no standard). All Mode: REVIEW, fresh sessions.

## egm-design — Blockers

### Blocker 1 — Baseline protocol has no step that rewires gate 2
- **Scope:** §3.4 lines 86–88, Rule C line 107; downstream §6.1.5 line 149, gate 23 line 179.
- **Step:** Rule C defines a baseline commit that adds a new baseline file and updates `prompt_baselines.json` while never editing immutable `prompt_baseline.json`. No numbered step creates `prompt_baselines.json` or edits `prompt_snapshot.py` to consult it.
- **Failure path:** Gate 2's script reads only `prompt_baseline.json`. At an approved baseline commit (6.1.5) a real dimension changes `analysis_prompt`'s hash; gate 2 still compares against the immutable baseline, goes red, and rule 8 reverts the step. A legitimate human-approved prompt change can never land; the only way to green it would be editing the immutable baseline — the exact failure B1 claims to fix.
- **Gate visibility:** Gate 2 red; no gate distinguishes an approved baseline from a regression. Gate 23's stated semantics are never implemented by a step.
- **Fix:** Add an explicit prerequisite step creating `prompt_baselines.json` and rewiring `prompt_snapshot.py`/gate 23 to read the latest approved baseline, plus a test that an approved baseline commit leaves gate 2 green while an unapproved hash change leaves it red.

### Blocker 2 — Mandatory "Alternatives Considered" section absent
- **Scope:** §1 lines 9–35, §3.1–3.6 lines 49–96.
- **Step:** The plan commits to one architecture (`extensions.json` parsed in core plus in-code registries, base values in code) and offers no alternatives analysis.
- **Failure path:** The feature-spec standard's Alternatives Rule is mandatory; a fresh engineer cannot confirm why code-only registries, reuse of the working skills/genres data-only pattern, or executable config were rejected, so the approval decision is uninformed.
- **Gate visibility:** No execution gate checks alternatives; only this document-standard review catches it.
- **Fix:** Add an "Alternatives Considered" section with each rejected viable design and concrete complexity/cost/scalability trade-offs before approval.

**egm-design Notes:** base-in-code vs derive-from-file conflict (likely stop-and-report at 6.0.2); chat_actions shape mismatch; stale-cache behavior on reordered/extra keys undefined; E5 step-less but gated; fail-loud file at import is an open question; uniqueness only within a section; no cost/quota analysis (deliberately skipped).

## egm-design — Unassessed

Reconciliation outcome at 6.0.2; `prompt_snapshot.py` internals; real code shapes and cache sites; `index.html` hardcoding; guarded-name/transition/facade baselines; existing HTTP-route test coverage.

## egm-structural — Blockers

None. Within lines 1–130 the heading hierarchy is sequential, tables/lists well-formed, numbered items 1–14 have no gaps, and in-range cross-references resolve. Every candidate failure path was ruled out because non-goals, stop-and-report rule 4, or gates catch it.

## egm-structural — Notes

1. Major — no "Alternatives Considered" section (feature-spec-standard lines 13–21); rejected options not compared to the existing skills/genres data-only pattern. Blocker scenario ruled out via non-goals and gates.
2. Major — §3.1 data-contract table does not match `EXTENSIBILITY_DESIGN.md` §4; line 53 flags it and 6.0.2 reconciles. Blocker scenario ruled out via required step and rule 4.
3. Major — no business-problem statement in the audited range; §0 says facts come from a separate brief. Blocker scenario ruled out via §2/§3 restatement and 6.0.2.
4. Nit — no consolidated Risks section inside lines 1–130 (full §10 Risks is at line 211).
5. Nit — two H3 labeling conventions coexist (§1 unnumbered, §3 decimal).
6. Nit — eight-plus user requirements packed into one run-on sentence.
7. Nit — line 3 merges Target and Status metadata.

## egm-structural — Unassessed

Sections 6–14 outside FeatureRange; claim that shipped file is `{"version": 1}`; whether the standard's example headings are literal requirements; link compliance (no links in range).

## egm-style — Blockers

None within lines 1–130. Every candidate failure path is covered by reconciliation step 6.0.2, stop-and-report rule 4, or deferral beyond line 130, so element (1) of the iron-hand test fails.

## egm-style — Notes

1. Major — §3.1 shape table reads as definitive while conceding it is unverified; mark provisional or use the design's real field names.
2. Nit — first-person authorial voice and "your agent" in §0; relocate to neutral source-of-record statement.
3. Nit — §1 line 26 chains eight requirements into one sentence; split into bullets.
4. Nit — header line 3 conflates Target, Status, and an unverified B1–B4 self-assessment.
5. Nit — "cheap" in §1 Goal is subjective; use the measurable form from the design.
6. Nit — "trust `REFACTOR_MAP.md` over intuition" is subjective; state the rule directly.

## egm-style — Unassessed

Steps beyond line 130, reconciliation step 6.0.2, whether `chat_prompt` enumerates actions, whether gate 26 exists and runs, guarded-name recording steps, and whether `index.html` hardcodes extension lists.
