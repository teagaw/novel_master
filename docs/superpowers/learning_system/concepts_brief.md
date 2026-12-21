# Novel Studio learning system

* **Author:** teagaw
* **Date:** 2026-12-10

## Overview

Novel Studio is a local-first, scene-by-scene AI novel co-writer. This concept adds a learning system to it. The goal is two measurable improvements:

1. **Writing:** scenes that are more specific, more immersive, and more likely to hold a reader.
2. **Analysis:** scene and chapter analysis that recognizes patterns, quotes evidence, explains what weakens or strengthens the text, and proposes concrete improvements or new directions. The chapter is the top unit; the project is the novel.

"Learning" here means the agent accumulates author-approved craft lessons and analysis patterns from evidence. It does not mean fine-tuning, and it does not mean the model grading itself.

The concept originally proposed a five-stage loop: capture, distill, retrieve, gate, analyze. The seven Goldfish reviews found that three of those stages already exist in shipped code, that the named seam is the wrong path, and that the proposed store collides with the repository's data gates. The reviews also found that the measurement plan is circular: the teaching set and the test set draw from the same small body of author attention, and model-generated findings can confirm themselves.

The revised concept keeps the goal and changes the instrument. The learning state lives outside `projects/`; the existing skills, feedback, and analysis paths are consumed rather than rebuilt; the author's edits become the ground truth for analysis; and every promotion is an author decision backed by a visible side-by-side comparison on a fixed set, the same model for both arms, and a written record.

## Analysis

### 1. The named seam is the wrong path, and the learning store has no gate-safe home

`skills.skills_dir()` resolves through `core.kb_path("skills")`, whose mapping is `("styles", "skills")`. The live directory today is `projects/default/skills/`. It holds 30 markdown files, and all 30 declare `trigger: always`. The concept named `projects/default/kb/skills/`, which nothing reads. A lesson written there would be silently inert.

The larger problem is the gate suite. Gate 9/11 fails on any dirty path under `projects/` and any dirty path containing `/skills/` that ends in `.md`. Gate 12 hashes every file under `projects/` against a fixed 125-file checksum. The first captured rating, lesson, test artifact, or re-analysis under `projects/` turns the suite red. The loop's own operation would make the loop's stated regression gate unusable.

The reviews agree on the shape of the fix: master learning state in a top-level directory outside `projects/`, with no `/skills/` path component, and extend the loader to read the approved lesson set from there. `projects/` stays read-only for the loop, so gate 12 is untouched. If any project write is unavoidable, it needs a named allowlist and an explicitly human-approved re-baseline, not a silent checksum edit.

The reviews also agree on a correction to the concept: the existing 30 always-on skills are already an uncapped prompt tax. Any new lesson store has to cap the rendered block and rank what enters it, or it adds to the problem it is meant to solve. The 3A decision curates the corpus now: 5 always-on core skills, 18 triggered skills, and 7 merged or retired. The full table, trigger vocabulary, scopes, and loader changes are in `skills_curation.md`. The always-on block drops from about 17.3 KB to about 3.4 KB before the cap.

### 2. The evidence model is circular

The concept says lessons are distilled from author edits, ratings, and analysis findings, then judged on a fixed, author-reviewed set. The reviews found three leaks:

- **Contamination:** a lesson distilled from the author's edit to scene 12 can be tested on a set containing scene 12 or its chapter. Nothing records which scene produced which lesson. The lesson passes because it encodes the correction the author already made.
- **Self-confirmation:** an analysis finding can become a lesson, enter the analysis prompt, and reappear as a finding in the next analysis. Consistency then looks like improvement.
- **Simulated readers:** `reader_panel.md` is a model skill, not a human reader. "Reader ratings" as a second human signal does not exist in the repo today.

The proposed fix is a provenance split:

- **Teaching corpus:** scenes the author edits or rates. Only author-originated evidence can confirm a lesson.
- **Anchor set:** a small frozen set that is never taught on and never used for distillation.
- **Fresh holdout:** material written or edited after the lesson was frozen, used to test transfer.
- **Model findings:** stored as hypotheses with a provenance tag. They can suggest a lesson but cannot confirm one. An author edit or explicit promotion of a model-suggested lesson counts as author confirmation; the lesson's provenance still records the model origin.

For analysis, the strongest independent label is the author's own edit: did the analysis flag the passage the author actually changed? That gives a recall measure. A precision guard is required, because an analysis that flags everything would score well on recall alone.

### 3. Evaluation is underpowered, unbounded, and unsafe

The concept says every change is kept only on measured improvement. The reviews found no harness for that claim:

- One generation per case at temperature 0.8 on a free-tier model that rotates cannot separate a lesson effect from sampling noise.
- The model slug is not recorded with the result. A model swap mid-comparison measures the model, not the lesson.
- No baseline outputs are persisted; the baseline is re-run live each time.
- A full evaluation run writes live state: `llm.log_usage` appends to the frozen `usage_log.jsonl`, `analyze_scene` can write scene meta, and `add_scene` writes scene, events, state, and snapshot.
- There is no decision record and no default-inactive rule. The author's choice of a visible comparison removes blinding, so expectation bias is an accepted risk.

The fix is a tiered protocol:

- **Tier 0 (every change):** deterministic checks only. Tests, prompt snapshot, lesson-schema validation, block-budget assertion, quote verification, cache-signature check.
- **Tier 1 (every lesson promotion):** visible scene A/B on a small fixed set, two to three pairs, both arms in one session on the same model slug. The author sees the arms and the active lesson set, picks the result, and promotes, rejects, or edits the lesson. The decision and pair outputs are recorded. A candidate stays inactive until the author promotes it; promotion without an A/B is recorded as unverified.
- **Tier 2 (milestones):** chapter milestones with more samples, a held-out refresh set, and a written decision rule.

Evaluation runs in a temporary `core.BASE` with a fixture project, copied `genres.json`, and a redirected usage log. The harness asserts that `projects/` hashes to its pre-run value and that the resolved project path is the fixture, not `default`. It runs offline, never through the web server, because `GEN_LOCK` is server-only and the author can edit scenes mid-run.

### 4. Retrieval and the prompt budget are not real

`load_active_skills` injects every skill whose trigger is empty or `always`. All 30 shipped skills are `always`. `skills_prompt_block` concatenates every body with no cap. The analysis trigger is matched only against `scene_text[:500]`, and the generation trigger against direction, brief, and genre. Pattern vocabulary such as "promise/payoff" will rarely appear verbatim in that window.

Gate 2 cannot see any of this: `prompt_snapshot.py` builds the showrunner and analysis prompts with `skills=""`. A skill-only change leaves every pinned hash identical. The gate meant to freeze prompts is blind to the learning channel.

The fix is a bounded retrieval contract: explicit tags, writing-versus-analysis scope, a hard character or token cap, deterministic top-k, a capped privileged `always` class, candidate lessons inactive by default, and a per-call record of which lessons were injected. A gate check should compare the rendered block or the live lesson-set hash against an approved value. The existing 30-file block should be measured before a budget is set.

### 5. The analysis unit is a chapter, and the 12k cap must go

The hierarchy the concept describes already exists: `projects/default/structure.json` is `parts → chapters → scenes`, and `structure.py` provides part and chapter CRUD. The project is the novel; the chapter is the top unit of analysis above the scene. No new data model is needed.

Two corrections follow. First, `import_pipeline.analyze_novel(text)`, the `/api/analyze_novel` route, and the UI label are misnamed: the pasted draft is a chapter, not a whole novel. They become `analyze_chapter`, with callers and tests updated. The existing pasted-draft path stays; project-chapter assembly is not added.

Second, `analysis_prompt` embeds only `scene_text[:12000]`. That slice is removed so the full chapter reaches the model. This is a prompt-builder change, but the gate 2 snapshot uses a short test scene, so the pinned `analysis_prompt` hash is unchanged and the gate cannot see it. A test with a fixture over 12,000 characters must assert the full text is present, and an approval note must record the change. The actual input length is recorded with every chapter analysis. There is no whole-novel target and no chunked map-reduce pipeline.

### 6. Signal capture is lossy and partly synthetic

The current stores cannot support the loop as drawn:

- `save_feedback` overwrites one rating file per scene; a second rating erases the first.
- `apply_reconciliation` overwrites the pre-edit snapshot, so the author-to-model diff is gone after acceptance. `projects/default` has no `.git`, so scene commits are a no-op.
- Rejected proposals are dropped; `apply_reconciliation` treats a missing `accepted` flag as true.
- `normalize_analysis` fabricates a plan when the model omits one, so "accepted plans" can be machine text.
- `analyze_chapter` (renamed from `analyze_novel`) persists nothing; `analyze_scene` overwrites its cache.
- Choice direction is stored, but not which choice the author picked.

The fix is an append-only signal ledger outside `projects/`, with explicit `accept`, `reject`, and `edit` records for scenes and proposals and `promote`, `retire`, and `edit` records for lessons, stable ids (`scene`, `analysis_run`, `proposal_id`, `plan_id`), rater identity, content hashes, the preserved pre-edit text, and the plan's origin (`model` or `fallback`). The edit diff must be captured before the snapshot is overwritten. The event log is not a learning store and must not be used as one.

### 7. Versioning, rollback, and attribution

The markdown skill format carries only `name`, `trigger`, and `active`. `save_skill` overwrites in place, unknown frontmatter is dropped, and evaluation runs are silent. The analysis cache signature hashes only `DIMENSION_ORDER`, so a taxonomy, prompt, or lesson change can leave stale analyses marked fresh. The usage log records no prompt hash, skill list, run id, arm, or cache status.

The fix is a lesson manifest outside `projects/`: immutable version files, one current pointer per lesson, status (`candidate`, `active`, `retired`), approval reference, evidence links, content hash, and a rollback that is a pointer flip followed by cache invalidation. The author edits a lesson by saving a new version; editing an active lesson moves the pointer in the same action with an approval record, while a proposed lesson starts inactive. The lesson editor writes the learning store, not `projects/`. Per-call telemetry in a non-frozen JSONL records run id, arm, prompt hash, skill manifest, model and parameters, scene reference, cache hit, attempts, latency, and outcome. A model change starts a new baseline epoch.

### 8. Taxonomy and prompt changes collide with gate 2

`extensions.json` has a closed schema: only `analysis_dimensions` and `improve_options`, validated at import. Gate 2 selects a baseline solely by the shipped `extensions.json` SHA-256. A prompt-string edit without an extensions byte change has no legal baseline entry, and a second entry with the same hash makes gate 2 fail.

The pattern taxonomy therefore should not go into `extensions.json`. It needs its own versioned JSON store with its own hash, and that hash must participate in the analysis cache signature. If prompt code changes, `prompt_baselines.json` needs a selector independent of the extensions hash, with one atomic promotion commit containing prompt text, new entry, eval record, and approval. V1 avoids this by being data-only.

### 9. Maintainability and registration

Any new module must join `layers.json` (gate 3 and the architecture test), obey downward-only imports and guarded-name rules, keep the facade surface unchanged, and pass the header checker. A new lock belongs in `core.py`. The clean split is pure retrieval in `skills.py`, an offline distillation entry point that imports downward, and no new facade names. A learning module that is imported by `analysis.py` or `generation.py` would create a same-layer or upward edge.

### 10. The manual baseline is missing

The author already has `/api/skills`, `/api/save_skill`, and `/api/feedback`: they can edit a skill by hand and rate a scene. The concept never shows that automatic distillation beats that manual path. The brief should require a baseline: measure the current 30-skill block, rate the fixed set under the current prompts, and have the author edit one lesson by hand and compare one scene. If that does not move the result, the premise is unproven and the build should stop.

### 11. Inventive contradictions and the ideal final result

The reviews found five real contradictions, not false ones:

- **Evidence independence vs. signal volume:** the teaching corpus and the test set come from the same author attention.
- **Lesson coverage vs. prompt attention budget:** every lesson that always fires dilutes every prompt.
- **Measurement stability vs. free-tier availability:** a rotating model breaks cross-time comparison.
- **Change detection vs. cache reuse:** a taxonomy or prompt change can hide behind a fresh-looking cache.
- **Regression assurance vs. data mutability:** the gate suite's frozen data is exactly what the loop writes.

The resolutions are segmentation by provenance and time, preliminary action (persist baseline outputs, precompute the lesson manifest), dynamics (a hard per-call budget), and an intermediary (the manifest pointer). The secondary trade-offs are real: the teaching corpus shrinks, the author must label edits, selection can miss the right lesson, re-baselining costs author time, and the gate suite may need two definitions, one for code invariants and one for a designated data baseline.

The ideal final result: the author writes and edits normally; every edit becomes a labeled example automatically; the prompt sees a bounded, recorded subset of lessons; every gate result names the lessons that produced it; the test set is never the teaching set; and rollback is one pointer flip.

### 12. What the brief carries forward

1. A storage map outside `projects/` for signals, lesson versions, manifest, taxonomy, eval fixtures, eval results, and approvals, with the function that reads each.
2. A lesson schema with stable id, version, status, scope, evidence, approval, and one current pointer.
3. A provenance ledger; only author-originated evidence confirms a lesson.
4. A hard prompt budget, tag-based selection, writing-versus-analysis scope, precedence, applied-lesson ids per call, and a curated 30-file corpus (5 core, 18 triggered, 7 retired).
5. A tiered evaluation protocol with a fixed author-reviewed set, same-model arms, K samples, default-inactive candidates, and a decision record.
6. A sandboxed harness that never writes live canon or the frozen files.
7. The chapter is the analysis unit: `analyze_novel` becomes `analyze_chapter`, and the 12,000-character cap is removed with a long-input test. No whole-novel target.
8. A taxonomy store separate from `extensions.json`, with its hash in the cache signature.
9. A manifest-based lifecycle with one-action rollback and cache invalidation.
10. A manual baseline and a kill criterion before any distillation code.

## Goals vs. Non-Goals

**In-scope goals**

- More specific, more immersive scenes that hold a reader.
- Analysis that recognizes scene and chapter patterns, quotes evidence, and separates observation from inference.
- Concrete strengths, weaknesses, and revision or creation plans.
- Author-approved lessons learned from author edits, ratings, and decisions.
- A fixed, visible evaluation that the author can run and whose lessons the author can edit.
- A curated skill corpus with a small always-on core and a hard prompt budget.
- A gate-safe, local-first design with no new dependencies.
- Scene and chapter analysis, with the chapter as the top unit. Whole-novel analysis is not a target.

**Out-of-scope non-goals**

- Fine-tuning or weight changes.
- Embeddings, a vector database, or a new retrieval dependency.
- Third-party novel corpora unless the author supplies them or the licensing is clear.
- Automatic promotion of lessons or model self-scoring.
- A scheduler, background queue, or server-side learning loop.
- Cross-project lesson synchronization.
- Prompt-code changes in v1.
- A simulated reader panel presented as human evidence.
- A full evaluation run on every small change; the protocol is tiered.
- Whole-novel or chunked map-reduce analysis; the chapter is the top unit.

## Alternatives Weighed

- **RAG with a vector store:** deferred. The corpus is small, the existing tag matching is already present, and no evaluation yet shows recall is the bottleneck.
- **Fine-tuning:** rejected. It needs dependency and data volume the repository does not have, and it would bypass the author-approval gate.
- **Lessons under `projects/default/skills/`:** rejected. Gate 9/11 and gate 12 would fail on the first write, and the loader path is already under a checksum.
- **Taxonomy in `extensions.json`:** rejected. The schema is closed, gate 2 pins the file, and a new dimension changes the cache denominator and all cached analyses.
- **Automatic distillation in v1:** deferred. The circularity risk is highest before the manual baseline and provenance ledger exist.
- **Whole-novel analysis:** rejected. The anchor's "novel analysis" was a misreading of the unit. The project is the novel; the chapter is the analysis target. The 12,000-character cap is removed instead of designing chunking.
- **Leaving the 30 always-on skills as-is (3B/3C):** rejected. They are an uncapped prompt tax of about 17.3 KB, and tag retrieval cannot work while every skill fires on every call.
- **One sample per A/B at every change:** rejected. At temperature 0.8 on a rotating free model, it measures noise.
- **Fully blind A/B:** rejected by the author. A visible comparison is chosen so the author can see which lessons are active and edit them directly; expectation bias is an accepted risk.
- **Model self-score as the gate:** rejected. It is not independent and would reward self-imitation.
- **"Reader ratings" as a second source:** rejected unless a real reader and format are defined. The shipped reader panel is model-originated.
- **Prompt-code edits in v1:** deferred. Gate 2 cannot express a prompt-only iteration without an extensions byte change.
- **A new dependency or a scheduler:** rejected. The repository allows neither.

## Key Decisions & Staging for Next Steps

**Decisions carried into the draft**

1. Master learning state lives in a top-level directory outside `projects/`, with no `/skills/` path component. The loader reads the approved lesson set from there after the project skills. `projects/` stays read-only for the loop; gate 12 is untouched.
2. Chapter is the analysis unit. `analyze_novel` becomes `analyze_chapter`; the route and UI label follow; the `scene_text[:12000]` slice in `analysis_prompt` is removed. This is the one prompt-builder change in the plan and ships with a >12,000-character test and an approval note. No other prompt code changes.
3. Lessons are immutable version files with one manifest pointer per lesson. Status is `candidate`, `active`, or `retired`. The author edits a lesson directly; saving creates a new version and moves the active pointer in the same action, with an approval record. Earlier versions remain for rollback. Proposed lessons start as candidates and stay inactive until the author promotes them.
4. Evidence is split into teaching, anchor, and holdout corpora. Only author-originated evidence can confirm a lesson. Model findings are hypotheses.
5. Retrieval uses explicit tags, writing-versus-analysis scope, a hard budget, deterministic top-k, a capped `always` class, and a per-call record of applied lesson ids. Candidate lessons are inactive by default. Under 3A the 30-file corpus is curated first: 5 always-on core, 18 triggered, 7 merged or retired; triggers are comma-separated and matched against the analysis level, the scene or chapter text, and the author's direction. Scope and priority live in a manifest outside `projects/` so the existing skill editor does not drop them. See `skills_curation.md`.
6. Evaluation is tiered: deterministic checks on every change; a visible scene A/B on promotion; chapter milestones later. Both arms use the same model in the same session. The author makes the promotion decision; candidates stay inactive by default; promotion without an A/B is marked unverified.
7. Evaluation runs in a temp `core.BASE` with a fixture project, copied `genres.json`, and a redirected usage log. The harness asserts `projects/` is unchanged and never starts the web server.
8. Analysis ground truth is the author's edit diff: recall of changed passages plus a precision guard, with a small author-labeled sample for validity and severity. Synthesized fallback plans are excluded.
9. The taxonomy is a separate versioned JSON store, not an `extensions.json` section, and its hash participates in the analysis cache signature.
10. After the 3A curation and its before/after check, the first learning stage is measurement and a manual baseline. No distillation code until a hand-edited lesson beats the current prompt on the fixed set.

**Staging**

- **Step 0 — Chapter analysis:** rename `analyze_novel` to `analyze_chapter`, update the route, UI label, callers, and tests, remove the 12,000-character cap in `analysis_prompt`, and add a >12,000-character test. This is independent of the learning loop and ships first.
- **Step 1 — Skill curation (3A):** measure the current 17.3 KB block, apply the 5 core / 18 triggered / 7 retired classification, add multi-trigger, scope, priority, and the 8,000-character cap, update the gate 12 checksum and backup in one human-approved commit, then run the fixed set before and after. Revert if the curated set is worse.
- **v0 — Manual baseline:** after curation, have the author edit one lesson by hand and compare one scene on the fixed set. Kill if nothing moves.
- **v1 — Capture and contain:** append-only signal ledger, external lesson store, loader merge, hard prompt budget, schema validation, deterministic gates.
- **v2 — Manual distillation and author-reviewed scene A/B:** the author writes and edits lessons from captured edits; Tier 1 comparison; manifest and rollback.
- **v3 — Assisted distillation and analysis patterns:** candidate lessons generated from author evidence, quote verification, pattern taxonomy, cache-signature integration.

**Open decisions for the draft**

- Exact directory name and layout for the learning store, and the loader merge order.
- The final trigger vocabulary and cap value after the firing test.
- Per-project lessons versus a global lesson library, and the merge/override rule.
- Which fixed scenes and chapter items form the author-reviewed set.
- Whether prompt-code changes are ever in scope, and the baseline selector if they are.
- Whether chapter analysis later assembles a project chapter from its scenes or stays pasted-text only.
- Whether "reader ratings" are dropped or a real reader format is defined.
- The named approver and the durable approval format.
