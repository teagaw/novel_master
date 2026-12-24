# Novel Studio learning system

* **Author:** teagaw
* **Status:** Draft — revision 10
* **Date:** 2026-12-24

--------------------------------------------------------------------------------

## Overview

Novel Studio is a local desktop app with remote model calls; the author writes one scene at a time. This design adds a learning system with two outcomes:

1. **Writing:** scenes that are more specific, more immersive, and more likely to hold a reader. The measured proxy is the author's preference on a pinned set of paired scenes (G8).
2. **Analysis:** chapter analysis that names patterns, quotes the evidence, identifies weaknesses, and proposes concrete revisions or new directions.

"Learning" here means the author accumulates approved craft lessons from captured evidence. It does not mean fine-tuning or model self-scoring. Distillation is later work; v1 proves the loop with a hand-edited lesson (G12).

The system reuses what ships today: skills, feedback, analysis, and the project hierarchy. The new parts are an append-only signal ledger, a lesson store outside `projects/`, one bounded prompt selector, and an evaluation harness that runs against a fixture project. The chapter is the analysis unit; the project is the novel.

## Problem Statement

The system cannot accumulate what the author does, and it has no result-level way to tell whether a change helped.

**The prompt block is uncapped and unmeasured.** All 30 files in `projects/default/skills/` (`core.kb_path("skills")` falls back here) declare `trigger: always`, and `skills_prompt_block` concatenates every body with no cap or eviction. An estimate of the rendered bodies is 17.3 KB per generation and analysis call; delivery step 1 records the measured value in `learning/curation.json`. No per-call record exists under current rules, so nothing says what entered a call.

**The pre-edit text is destroyed.** When the author accepts a model proposal, `apply_reconciliation` overwrites the pre-edit snapshot at `generation.py:243`. The diff between the model draft and the kept text is the only record of the author's edit, and it is overwritten before a lesson can cite it. `save_feedback` overwrites one rating file per scene, so a second rating erases the first. `projects/default` is not a git repository, so the scene commits the original concept assumed do not exist.

**There is no gate-safe place to write.** Gates 9 and 11 fail on every changed path under `projects/` except the three allowlisted baseline files (`state.json`, `scene_28_meta.json`, `usage_log.jsonl`), and on any changed `config.json`, `genres.json`, `characters.json`, `requirements.txt`, `pyproject.toml`, or `*/skills/*.md`. Gate 12 hashes every file under `projects/` against a fixed 125-file checksum. The first captured rating or lesson under `projects/` turns the suite red. The seam named in the original concept, `projects/default/kb/skills/`, is also wrong: nothing reads it.

**Analysis is truncated and mis-scoped.** `analysis_prompt` embeds only `scene_text[:12000]`, so a long chapter is analyzed from its opening. `analyze_novel` and its route are named for a whole novel but accept a pasted draft, which is a chapter. The hierarchy `parts → chapters → scenes` already exists in `structure.py` and `projects/default/structure.json`; no new data model is needed.

**Evidence is circular.** A lesson distilled from the author's edit to a scene can be tested on a set containing that scene. A model finding can become a lesson, enter the prompt, and reappear as a finding. The shipped reader panel is a model skill, not a human reader. Nothing records which scene produced which lesson.

**Evaluation is blind.** No result-level record ties an output to the model, the arm, or the lesson set that produced it. There is no fixed set and no decision rule. One sample at temperature 0.8 cannot separate a lesson from sampling noise. A full run also writes live state: `llm.log_usage` appends to the frozen usage log, `analyze_scene` can write scene metadata, and `add_scene` writes scene, events, state, and snapshot.

**The prompt gate does not see learned content.** `prompt_snapshot.py` builds the showrunner and analysis prompts with an empty skills argument, and its analysis fixture is under 12,000 characters, so the gate sees neither the rendered block nor the slice. `analyze_scene` checks a skill signature, but `load_analysis` returns a cached analysis without checking it, so a cache entry can outlive the block that produced it.

## Goals

* **G1 — Full chapter input:** chapter analysis sends all submitted text to the model. A fixture longer than 12,000 characters appears in full in the built prompt. Each run records input characters and SHA-256. Text over 100,000 characters is rejected before the model call with a named `chapter_too_long` error. The limit is a character guard, not a token guarantee; it is revisable with the configured model. Acceptance: a test builds the analysis prompt from a fixture longer than 12,000 characters and asserts the full fixture appears; the delivery order includes that test.
* **G2 — Named analysis:** the chapter path and its label are named `analyze_chapter` / `Analyze Chapter`. The rename list (module, route, UI, callers, tests) lives in the Detailed Implementation Plan. No whole-novel or chunked path is added. Acceptance: the runtime-scoped grep in the Detailed Implementation Plan returns no `analyze_novel` reference; `POST /api/analyze_chapter` succeeds; the analysis label reads `Analyze Chapter`. The current runtime call sites are `import_pipeline.analyze_novel`, `web_ui.py:890–895`, and their tests; the Detailed Implementation Plan lists each test rename.
* **G3 — Edit capture:** one append-only ledger record is written for every explicit apply call, including reject-all, and for every rating. A manual save writes a record when the text differs. The record follows the Signal schema in §Records. It is written before the snapshot is overwritten. A repeated call with identical inputs (same project, scene, decision, plan origin, pre/post hashes, proposal set, and run id) returns the existing record instead of appending; a different decision, proposal set, run id, plan origin, or pre/post text appends a new record. A second rating appends rather than erases. The record covers accepted, rejected, and edited outcomes.
* **G4 — Gate safety:** a learning write changes only files under `learning/`. Gates 9, 11, and 12 pass unchanged after it. `learning/` contains no `projects/` path, no `skills/` directory, and no filename the gates block (`config.json`, `genres.json`, `characters.json`, `requirements.txt`, `pyproject.toml`).
* **G5 — Curated, bounded prompts:** the corpus proposal is 5 always-on core, 18 triggered, 7 merged or retired. One selector renders the block. It is capped at 8,000 characters, includes core first, then active lessons, then triggered skills by priority, includes whole items only, and records applied ids, excluded ids, and a block fingerprint on every selector call. The counts and cap are confirmed or revised by the measurements recorded in `learning/curation.json`.
* **G6 — Lesson lifecycle:** each lesson has immutable version files and one manifest pointer. Status is `candidate` or `active`. Editing an active lesson creates a version and moves the pointer with an approval record; a contaminated lesson saves the version without moving the pointer. Rollback is a pointer flip that restores the manifest's `unverified` flag from the restored version's promotion approval, plus read-time cache invalidation. Activation has three recorded paths: the G8 comparison, an explicit human override with `unverified: true`, and the active-lesson edit above. The manifest `unverified` flag is always the active version's latest promotion approval flag; it is shown in the UI and written to the run record; `contaminated` blocks all three.
* **G7 — Evidence independence:** each lesson records `teaching` and `anchor` sources as lists of `{signal_id, sha256}`; `holdout` lists fixed-set entries used only for testing. A fixed-set entry whose `pre_sha256` or `post_sha256` equals an evidence `sha256` in the lesson's teaching or anchor sources is excluded from that entry's test; `save_version` validates each evidence entry against an existing author signal. If fewer than 8 eligible pairs remain, the lesson is `contaminated` and cannot be promoted by any path. Only author-originated evidence confirms a lesson; findings are stored as hypotheses with a provenance tag and cannot confirm a lesson.
* **G8 — Visible evaluation:** ten pinned pre/post scene pairs form the fixed set. Both arms — current active set, and active set plus the candidate — are generated in one session on the same model slug and temperature. The author sees both outputs and the active set, then promotes, rejects, or edits. Promotion requires the author to prefer the treatment in at least 8 of the eligible pairs. A pair is eligible unless its `pre_sha256` or `post_sha256` equals an evidence `sha256` in the lesson's teaching or anchor sources. Ties count as non-treatment. If fewer than 8 pairs remain, the lesson is `contaminated` and cannot be promoted. Candidates are inactive by default.
* **G9 — Analysis ground truth:** for each fixed-set pair, `analyze_chapter` runs on the pre-edit text. Changed spans are the `[i1, i2)` ranges in the pre-edit text from `difflib.SequenceMatcher(None, pre, post, autojunk=False).get_opcodes()` for every opcode other than `equal`. Normalization collapses each maximal whitespace run to one space and keeps every other character unchanged; a parallel index map sends each normalized character to its original offset range in the pre-edit text. A quote matches when its normalized form (same rule) occurs at least once in the normalized pre-edit text and at least one occurrence's mapped range intersects a changed span; a repeated phrase matches if any occurrence overlaps; an empty normalized quote never matches. A deletion-only pair (all non-equal opcodes are `delete`) is excluded from both the numerator and the denominator. The analysis passes when at least 7 of the counted pairs match. No more than five weaknesses are returned, and `normalize_analysis` enforces the cap. Plans with `plan_origin: "fallback"` are excluded. Each counted response must return `patterns` with at least one entry whose `quote` matches by this rule; a response with no such pattern does not count as a match.
* **G10 — Sandboxed runs:** the evaluation harness runs as a standalone process, imports `core`, `llm`, and the pipeline first, then sets `core.BASE` to a temporary copy of the active project (including `config.json`, `extensions.json`, `genres.json`, skills, canon, structure, and scene history), redirects the usage log, asserts the real `projects/` hash is unchanged before and after, and never starts the web server. `LEARNING_ROOT` does not follow `core.BASE`.
* **G11 — No new dependencies:** the implementation uses the standard library and existing modules only. A single `LEARNING_LOCK = EVENT_LOG_LOCK` in `core.py` guards the new appends.
* **G12 — Manual baseline and kill criterion:** before distillation code, the author hand-edits one lesson and runs the fixed-set comparison from G8. If the treatment does not reach 8 of the eligible pairs, the build stops and the result is recorded.

## Non-Goals

* **N1:** Fine-tuning, weight changes, embeddings, a vector database, or a new retrieval dependency.
* **N2:** A scheduler, background queue, or server-side learning loop.
* **N3:** Automatic promotion of lessons, model self-scoring, or a model finding counted as independent evidence.
* **N4:** Cross-project lesson synchronization.
* **N5:** Prompt-template redesign in v1. The only template changes are the `scene_text[:12000]` slice removal in G1 and the `patterns` field addition in G9; both land before the single step-2 baseline pin. Lesson and skill text is content, not a template.
* **N6:** Whole-novel analysis or chunked map-reduce analysis. The chapter is the top unit.
* **N7:** Project-chapter assembly for the analysis route in v1. The pasted-draft path stays.
* **N8:** A simulated reader panel presented as human evidence; reader ratings stay out unless a real reader and format are defined.
* **N9:** Analysis-pattern lessons in v1 promotion. They are stored as hypotheses; only scene lessons are promotable until an analysis harness exists.
* **N10:** Third-party novel corpora unless the author supplies them or the licensing is clear.
* **N11:** A full evaluation run on every small change. The protocol is tiered: G12 runs once; a promotion runs only when the author requests it; a small change runs no evaluation.
* **N12:** Online or web research in v1. No new outbound call path; web-sourced material can enter only later as a hypothesis with `provenance: "web"` and a `citation`, under the same rule that it cannot confirm a lesson (G7).

## Proposed Architecture

The design adds no new service: the author's edits are ground truth; signals and lessons live outside `projects/`; the corpus is curated before anything is added; each skill/lesson block is capped at 8,000 characters and recorded; evaluation uses a pinned set, both arms on one model, and a human decision; distillation waits until a hand-edited lesson wins.

### System shape

| Part | Owner | Responsibility |
|---|---|---|
| Signal ledger | `learning.py` | Append capture and rating records; write no file under `projects/`. |
| Lesson store | `learning.py` | Immutable version files, one manifest, approval records. |
| Prompt selector | `skills.py` | One entry point; `skills_prompt_block` delegates to `build_context_block`. Load shipped skills and lessons, apply scope, priority, and cap, return block, applied ids, excluded ids, and fingerprint. |
| Evaluation harness | `refactor_snapshots/learning_eval.py` | Build the fixture, run both arms, score, store a run record. Gate 3 does not scan this script. |
| UI | `web_ui.py` | Lesson list, versions, evidence, A/B view, approvals; the Chapter label. |

`learning.py` imports only `core`. `skills.py`, `scenes.py`, `analysis.py`, `generation.py`, `import_pipeline.py`, `chat.py`, `cli.py`, and `web_ui.py` may import `learning`. In the gate 3 table, `core` moves to `-1`, `learning` is `0`, and the existing layers are unchanged, so every edge is strictly downward. The evaluation harness is `refactor_snapshots/learning_eval.py`, which gate 3 does not scan because it is not a top-level module. `learning.py` is added to `REFACTOR_MAP.md`; gates 5, 13, and 16 already glob top-level `*.py`, and gate 17 is unaffected because `LEARNING_LOCK` aliases `EVENT_LOG_LOCK`.

### Storage layout

All learning state is outside `projects/`:

```
learning/
  signals.jsonl          # append-only capture and rating records
  hypotheses.jsonl       # findings with provenance (model or web)
  runs.jsonl             # one record per prompt call
  manifest.json          # lesson pointers, status, evidence
  approvals.jsonl        # append-only human decisions
  curation.json          # measured block, cap decision, chapter sizes
  lessons/<id>/vNNNN.md  # immutable versions
  eval/fixed_set.json    # pinned pairs, messages, and hashes
  eval/fixed/<id>.pre.md
  eval/fixed/<id>.post.md
  eval/fixed/<id>.json   # pin-time base_context and messages sidecar
  eval/runs/<run_id>.json
```

The directory has no `skills/` segment and no blocked filename, so gates 9 and 11 pass unchanged. It is git-ignored; the external backup procedure covers it (R2). The shipped-skill manifest is tracked at the repository root as `skills_manifest.json`, outside `learning/`. `LEARNING_ROOT = Path(__file__).resolve().parent / "learning"` is defined in `core.py`; it does not follow `core.BASE`, and `NOVEL_MASTER_LEARNING_ROOT` overrides it for tests. `atomic_write` guards manifest flips; one `LEARNING_LOCK = EVENT_LOG_LOCK` in `core.py` guards JSONL appends, which use the lock plus append mode.

### Records

Signal (one JSON line):

```json
{"signal_id":"9f2c...","ts":"2026-12-11T10:00:00Z","project":"default","scene":7,"source":"reconcile","decision":"accepted","plan_origin":"model","run_id":"a1b2...","pre_sha256":"...","post_sha256":"...","missing_snapshot":false,"pre_text":"...","post_text":"...","proposals":[{"proposal_id":"p1","accepted":true,"op":"modify","description":"...","confidence":0.9,"auto_safe":false,"downstream_entities":["key"]}]}
```

`plan_origin` is `model`, `author`, or `fallback`; `author` is set when `plan_edited` is true. Proposals are stored verbatim; `proposal_id` is the model's `p1..pN` and is informational only. `pre_sha256` is `null` and `missing_snapshot` is `true` when the pre-edit snapshot was absent.

Rating (one JSON line):

```json
{"signal_id":"...","ts":"2026-12-11T10:00:00Z","project":"default","scene":7,"source":"rating","rating":8,"feedback":"...","post_sha256":"...","missing_scene":false}
```

`rating` is an integer 1–10 or `null` when the author gave feedback without a rating; a null rating is not zero. `post_sha256` is `null` and `missing_scene` is `true` when the scene file is absent.

Run (one JSON line):

```json
{"run_id":"a1b2...","ts":"2026-12-11T10:00:00Z","target":"write","scene":7,"model":"vendor/model:free","temperature":0.8,"arm":"live","lessons":[{"lesson_id":"voice-tension","version":"v0002","unverified":false}],"unverified":false,"fingerprint":"sha256:...","applied":["skill:scene_craft.md","voice-tension@v0002"],"excluded":["pressure"],"input_sha256":"...","input_chars":12345,"output_sha256":"...","project":"default"}
```

`runs.jsonl` is the append-only per-call log with one record per prompt call at every call site below; `scene` is `null` when the call has no scene number; auditor and reconciler calls are logged in `usage_log.jsonl` only. `lessons` lists each rendered lesson's `lesson_id`, `version`, and `unverified` flag, and the top-level `unverified` is true when any rendered lesson is unverified; both are copied from the selector return (`ctx["lessons"]`, `ctx["unverified"]`), never from a separate manifest read. An `include` candidate mounted only for evaluation reports `unverified: true` only when it is the active version; with no rendered lesson, `lessons` is `[]` and `unverified` is `false`. `record_run` catches an append failure, writes it to stderr, and still returns the generated `run_id`, so a logging failure never fails or repeats a paid model call; call sites invoke it once per model call after parsing the response and before writing the output or returning.

Manifest:

```json
{"schema":1,"lessons":{"voice-tension":{"status":"active","active":"v0002","unverified":false,"target":"write","priority":2,"evidence":{"teaching":[{"signal_id":"9f2c...","sha256":"..."}],"anchor":[],"holdout":["eval-03"]},"versions":{"v0001":"sha256:...","v0002":"sha256:..."}}}}
```

`teaching` holds signals that produced the lesson; `anchor` holds disjoint author signals that confirm it; `holdout` lists fixed-set entries used only for testing and never as evidence. `unverified` always mirrors the active version's latest `promote` approval and is restored by `rollback`.

Approval:

```json
{"approval_id":"...","ts":"...","lesson_id":"voice-tension","version":"v0002","action":"promote","run_id":"...","unverified":false}
```

`action` is `promote`, `reject`, or `rollback`. A `promote` record activates `version` and sets the manifest `unverified` to its own flag; a `reject` record leaves the pointer unchanged; a `rollback` record names the target `version`, carries `restores`, the `approval_id` of the promotion approval it restores, and carries `unverified` copied from that approval.

Hypothesis (one JSON line, `learning/hypotheses.jsonl`):

```json
{"hypothesis_id":"...","ts":"...","run_id":"...","finding":"...","quotes":["..."],"provenance":"model","citation":null}
```

A finding is stored here, not in `signals.jsonl`, and cannot confirm a lesson. `provenance` is `model` or `web`; a `web` record carries `citation` (`{url, title, fetched_at}`) and only a future research step (N12) writes one.

Lesson files carry only `name` in frontmatter. Status, target, priority, and evidence live in the manifest, so one owner exists and the skill editor cannot drop unknown keys.

### Identity and joins

A scene has no stored id. Identity is `(project, scene number, pre_sha256, post_sha256)`. Scene numbers are reused after deletion, so a join uses the hashes, never the number alone. A rating joins by `post_sha256`; lesson evidence is a list of `{signal_id, sha256}` where `sha256` matches that author signal's `pre_sha256` or `post_sha256`; a run joins a capture by `run_id` on the signal; the raw model response is hashed separately, and v1 does not store the saved-scene hash in the run record. The proposal set is stored verbatim, so no server-side proposal id is needed.

### One prompt selector

`skills.py` gains the learning root and one entry point:

```python
build_context_block(target: str, text: str, include: list[str] | None = None,
                    active_lessons: bool = True) -> dict
# {"block": str, "applied": [...], "excluded": [...], "fingerprint": "sha256:...", "overage": 0}
```

`target` is one of `write`, `analyze`, or `chat`. `include` mounts a candidate lesson for evaluation only and does not change the manifest. Order is core skills, then active lessons by priority, then triggered skills by priority and name. Items are whole. The first item that would exceed 8,000 characters, and everything after it, is excluded and recorded. Core is never dropped; if core alone exceeds the cap, it is included and the overage is flagged. The fingerprint is SHA-256 over the rendered block and the ordered applied ids. `skills_prompt_block(context, target="write")` becomes a thin wrapper that calls `build_context_block`; every prompt call site calls `build_context_block` directly for the selector fields, the old concatenation is deleted, and a test asserts one selector implementation. `include=[]` still renders active lessons; `active_lessons=False` renders the curated skills only (core and triggered skills, no active lessons) and is used only for the fixed-set base-block pin. An `include` entry for a lesson that is active replaces that lesson's active version in the render, so no lesson renders twice. The selector's input and cap contract is normative in §Selector interface. `analyze_scene` already stores `skills_sig`; `load_analysis` gains the same read-time check and marks a mismatch `stale` in memory. Analyses live in `projects/<project>/scenes/scene_NN_meta.json` under `meta["analysis"]`; it writes nothing.

The harness passes the candidate id in `include`; for every valid pair, `applied` must contain it and the two block fingerprints must differ. `skills_manifest.json` at the repository root holds `{filename: {scope, priority}}` for each shipped skill; triggers stay in each skill's frontmatter, and `skills.py` resolves the manifest from `Path(__file__).resolve().parent / "skills_manifest.json"`, independent of `core.BASE`, so the harness temp root uses the same corpus.

### Prompt governance

There is one rule per artifact. Gate 2 pins prompt templates: `prompt_snapshot.py` writes one static skill and one static lesson into its temp root before rendering, so a renderer change moves a pinned hash. Gate 12 pins the shipped skill corpus under `projects/`, so curation is a re-baselined commit. The lesson manifest pins author content: activation requires an approval record, and the loader rejects an active lesson without a matching approval record in `approvals.jsonl`; every run records the block fingerprint, so a live prompt change is attributable. Lesson content is not a prompt template and changes no repository file, so a promotion does not require a gate 2 baseline. This narrows the freeze rule to templates and shipped skill text; author-owned lesson content is governed by the manifest and approval records. This reading requires human approval at the resolution gate; the approval is recorded in `goldfish_review_report_round5.md`.

### Capture points

`apply_reconciliation` and the audited `/api/save_scene` branch pass through `scenes.save_snapshot`; the audit flag is the existing `audit` parameter. The accept seams call `learning.record_edit(scene, source, decision, pre_text, post_text, plan_origin="model", proposals=None, run_id=None)` before the meta/snapshot write (summary; the Detailed Implementation Plan is authoritative). Callers pass `scene`, `source`, `decision`, `plan_origin`, `proposals`, and `run_id` when known. This covers `/api/apply_proposals` (including an empty accepted list), `/api/save_scene` with audit, and any future accept flow. The manual-save route compares the saved text with the pre-write text (`pre`) and calls `record_edit` when they differ. `record_edit` generates a `signal_id` and treats a call as a retry only when its full key — `(project, scene, decision, plan_origin, pre_sha256, post_sha256, proposals_sha256, run_id)`, with `proposals_sha256` the SHA-256 of `json.dumps(proposals, sort_keys=True, ensure_ascii=False)` (null for `None`) — matches an existing signal; it returns that signal instead of appending. When `pre_sha256 == post_sha256`, it first tries the full key, then returns the existing signal matching `(project, scene, decision, plan_origin, post_sha256, proposals_sha256, run_id)` ignoring `pre_sha256` (the retry after `save_snapshot`), and otherwise appends. Any different decision, plan origin, proposal set, or run id appends a new signal. `save_snapshot` keeps its signature. `add_scene` and the import path have no prior snapshot and write no signal. `save_feedback` appends a rating record with the fields above instead of `projects/<project>/scenes/scene_NN_feedback.json`; `recent_feedback` filters to the active project, reads the ledger, renders `no rating` for null, and merges legacy files.

Accepting an edit also writes scene, meta, state, and snapshot under `projects/`. That is authoring, not a learning write: it is outside G4 and follows the existing human-approved re-baseline procedure when committed.

### Evaluation

The harness is a standalone process. It imports `core`, `llm`, and the pipeline first, then sets `core.BASE` to a temporary copy of the active project — `config.json`, `extensions.json`, `genres.json`, skills, canon, structure, and scene history — following `prompt_snapshot.py:14–15` (ROOT insert) and `46–49`. The API key comes from `.env` or the process environment before import. It redirects the usage log and runs both arms sequentially. It asserts the real `projects/` hash is unchanged. Fixed-set pairs are copied from `learning/eval/fixed/`; the index pins both scene hashes, the stored `messages` must match `base_messages_sha256` (SHA-256 of `json.dumps(messages, sort_keys=True, ensure_ascii=False).encode("utf-8")`, the canonicalization `prompt_snapshot.digest` uses), and the curated base block rendered with `include=[]` and `active_lessons=False` must equal the entry's pinned `base_block_sha256` or the pair is invalid; the block hash covers the rendered block only, not the selector fingerprint. Results go to `learning/eval/runs/<run_id>.json` with `lesson_id`, candidate `version` and `candidate_sha256`, the live `control_block_sha256`, arm outputs, model slug, fingerprints, preferences, and the decision. The harness also runs the G9 analysis pass on the ten pre-edit texts and stores quote matches, weakness counts, plan origin, and pass/fail. It records completed pairs and resumes an interrupted session; a decision requires at least 8 completed eligible pairs, and fewer is recorded as `incomplete`. The web server is never started.

The fixed set is ten (model draft, author-kept text) pairs, built after curation and pinned in step 3. The author builds them once: the curated prompt generates a draft for ten approved scenes, and the author edits each to the version they would keep. Each `fixed_set.json` entry stores `id`, `pre_sha256`, `post_sha256`, `base_context`, `base_messages_sha256`, `base_block_sha256`, and `messages` — `base_context` is the selector text that produced the draft (the generation direction, brief, and genre, or the improve context), and `messages` is the exact message list that produced the draft, with the selector block replaced by a single `{{skills}}` slot. `pin` stores `base_context` and `messages` in `learning/eval/fixed/<id>.json` at generation time; `finalize` copies both into `fixed_set.json`. `finalize` renders each pair's curated base block (`active_lessons=False`, `include=[]`) with the entry's `base_context` and records its `base_block_sha256`; a later promotion therefore does not invalidate the fixed set. The harness renders the slot for each arm with `active_lessons=True`: control `include=[]`, treatment `include=["<id>@v<NNNN>"]`; it recomputes each pair's base block from `base_context` with `active_lessons=False` and its `base_messages_sha256` over the stored `messages`, asserts the pinned `base_block_sha256` and `base_messages_sha256` before spending, and records the live control block hash in the run result. A pair is invalid when its stored `messages` are absent or malformed, its sidecar is missing, its `base_messages_sha256` does not match the digest of its stored `messages`, or its base-block check fails. The pairs are never used as lesson evidence. Eligibility follows G7.

### Gate impact

| Gate | Effect |
|---|---|
| 2 | `prompt_snapshot.py` writes one static skill and one static lesson into its temp root before rendering, and renders and matches every `prompt_baselines.json` entry with that entry's `extension_keys` (a stale non-selected entry fails); the pinned baseline entries are updated once in the human-approved step 2 commit, after both template changes land. |
| 3, 5, 13, 16, 17 | `learning.py` joins `REFACTOR_MAP.md` at layer 0 with `core` at -1; `LEARNING_LOCK` aliases `EVENT_LOG_LOCK`, so gate 17's lock-site list is unchanged. |
| 10, 14 | Unchanged: `LEARNING_LOCK = EVENT_LOG_LOCK` is not an `EVENT_LOG_LOCK = ` line, so gate 10 still finds one lock singleton; `os` is already imported in `core.py`, so gate 14 sees no new dependency. |
| 9, 11, 12 | Unchanged for learning writes. The step 2 curation commit is the one authoring re-baseline: gate 9/11 is red while its 30 skill edits are uncommitted and green after the commit; gate 12's hash and the external backup are refreshed in that commit. |
| 26 | `refactor_snapshots/check_headers.py` (fresh-import and unbound-name AST check) covers `learning.py` because the AGENTS.md `$mods` glob includes every top-level non-test `*.py`. No GitNexus index is configured. |

The G2 rename updates `import_pipeline`, `web_ui`, `index.html`, `refactor_snapshots/check_guard_canon.py`, and the tests; the Detailed Implementation Plan lists each test rename.

### Delivery order

1. Add `learning/` to `.gitignore`, measure the current block with `refactor_snapshots/learning_eval.py measure` over the existing `skills_prompt_block` (recording `chars`, `approx_tokens`, `block_sha256`, `context`, and `largest_chapter_chars`), record `learning/curation.json`, and land G1/G2: the slice removal, the `analyze_chapter` rename with route and label, `CHAPTER_MAX_CHARS` and the chapter guard, `check_guard_canon.py`, the test renames, the long-chapter fixture, and the G1/G2 acceptance tests.
2. Curate the corpus, enforce the cap, land the G9 `patterns` schema edit, re-run `measure` to fill the selector fields (`applied`, `excluded`, `cap`, `core_chars`) in `curation.json`, pin `prompt_baselines.json`, and re-baseline gate 12.
3. Build the harness and build and finalize the fixed set from the curated prompt.
4. Run the G12 experiment with one hand-written lesson mounted as a candidate; the author writes `learning/lessons/g12/v0001.md` and its `manifest.json` entry directly, in the format `read_lessons` reads, because the step 5 helpers do not exist yet.
5. If it wins: ledger, capture hooks (including the `index.html` apply-all and reject-all posting), ratings, lesson store, approvals.
6. Lifecycle UI: lesson panel, A/B view, promote, reject, and rollback controls.
7. Distillation, with analysis-pattern lessons deferred (N9).

## Alternatives Considered

| Option | Why it was rejected |
|---|---|
| Learning data under `projects/` | Every capture would dirty the tree, fail gates 9 and 11, and change gate 12's 125-file checksum. Each write would need a re-baseline, so the gate stops detecting accidental changes. The top-level `learning/` directory costs one path constant and keeps the checksum meaningful. |
| A separate git repository or worktree for learning data | Adds a second version-control state, a second backup, and cross-repository drift with no gate benefit. The gates already only scan this repository's `projects/` and tracked paths. |
| SQLite instead of append-only files | `sqlite3` is standard library, but the file is binary, needs migrations, and cannot be read or diffed line by line. At this scale, one JSON object per line plus `atomic_write` is smaller and restart-safe. |
| Editing skills and lessons in place | In-place edits lose the previous text and cannot be rolled back or attributed. One immutable file per version costs a few kilobytes per lesson and makes G6's rollback a pointer flip. |
| Blind A/B | The author is the ground truth and asked to see both arms; hiding the active set would make the result unauditable. A blind UI adds code and hides the lesson set the author needs to judge. This overrides `concept_anchor.md`'s blind-set preference; the author's recorded decision is the justification, and the cost is that arm knowledge can bias the preference. |
| Chunked map-reduce chapter analysis | Adds call cost, a chunk-boundary continuity problem, and a second analysis schema with no evidence it beats one full-text call. A 100,000-character guard is the v1 assumption; the author's chapter sizes and the largest observed size are recorded in `learning/curation.json` as `largest_chapter_chars`, the core block size as `core_chars`, and the cap decision as `cap`; the guard is revised if that size exceeds it. Chunking stays out of v1. |
| Same-project holdout set | Live edits change the scenes and the gate checksum, so a holdout would drift. Pinned copies with hashes are stable and testable. |
| Distillation first | No evidence that a distilled lesson beats a hand-written one. G12 spends one lesson and ten pairs to decide before building the lifecycle. |
| Storing diffs instead of full text | Smaller, but reconstruction needs the pre-edit snapshot, which is the file the design overwrites. Full pre/post text is auditable on its own; a diff is derived on read. |
| Auto-promote on a model score | Forbidden by N3 and circular: the model would grade the lesson that shapes its own prompt. The author's paired preference is the only promotion evidence. |
| Gate 2 includes the live lesson manifest | Every promotion would change a pinned hash and require a repository commit, which makes runtime author control impossible. Gate 2 pins the renderer with a static fixture; the manifest, approvals, and per-run fingerprint govern content. |

## Risks & Mitigations

| ID | Risk | Mitigation | Verification |
|---|---|---|---|
| R1 | The ledger grows without bound; full pre/post text roughly doubles manuscript storage. | One record per explicit apply or manual save; no compaction in v1. | Compare `signals.jsonl` size to the manuscript after 30 days. Residual: disk growth until compaction ships. |
| R2 | `learning/` is git-ignored and has no backup; a disk loss destroys every lesson and signal. | The external backup procedure copies `projects/` to `pre-refactor/projects` and `learning/` to the sibling `pre-refactor/learning`; the learning copy is never under the gate 12 projects root. `NOVEL_MASTER_BACKUP` remains the override. | One restore drill before v1 ships. Residual: the copy is a manual step. |
| R3 | Concurrent requests append or flip the manifest at once (`ThreadingHTTPServer`). | One `LEARNING_LOCK = EVENT_LOG_LOCK` in `core.py`; one JSON line per append; manifest pointer written with `atomic_write`; JSONL appends use the lock plus append mode. | Two-thread append test; manifest flip test. |
| R4 | A crash between the version write and the pointer write leaves a partial state. | Version file is written first; the pointer is replaced atomically; recovery uses the last valid pointer. | Kill between writes and reopen. Residual: a lost version is invisible until the next flip. |
| R5 | A long chapter overflows the provider context or multiplies cost. | 100,000-character pre-flight with `chapter_too_long`; input length and hash recorded; the existing two-attempts-per-key, three-total loop is unchanged. | Fixture at the limit and one over it. Residual: the character guard is not a token estimate. |
| R6 | A lesson promotion changes live prompts outside any review. | Approval record, manifest pointer, per-run fingerprint and applied ids; `unverified` shown in the UI. | Inspect a run record after a promotion. |
| R7 | Evidence is circular: a lesson is tested on the scene that taught it. | Fixed-set hashes are excluded from the lesson's test; fewer than 8 eligible pairs means `contaminated` and no promotion. | Test a lesson whose only source is a fixed-set entry. |
| R8 | The evaluation harness writes live canon. | Standalone process, temporary `core.BASE`, fixture project, redirected usage log, real `projects/` hash assertion. | Run the harness and diff `projects/`. |
| R9 | Manuscript text is stored unencrypted. | Local desktop app; `learning/` inherits the OS account and adds no network path. | Confirm no new outbound call sites. Residual: same exposure as `projects/`. |
| R10 | Author text is committed accidentally. | `learning/` is in `.gitignore`; only code and tests are tracked. | `git status` after a capture. |
| R11 | The configured model changes or is deprecated, making results incomparable. | Run records store the model slug; comparisons are valid only within one slug; a changed slug requires a re-run, and `promote` does not re-check the slug. | Compare slugs in two run records. |
| R12 | A cached analysis outlives the lesson set that produced it. | `load_analysis` recomputes the block fingerprint and marks a mismatch `stale`; no write to `projects/`. | Promote a lesson, reopen an analysis, expect `stale`. |
| R13 | The writing outcome is subjective; the 8/10 rule can promote noise. | Paired preference on ten pinned pairs with a pre-declared threshold; ties count as non-treatment and are recorded; result labelled local to the set. | Run G12 once; re-run only if the candidate lesson or model slug changes. Residual: 8/10 is not a significance test. |
| R14 | The curated corpus is worse than the current one. | Measure the block before and after curation; the author reviews the curated prompts against the pre-curation renders; revert the commit if worse; the three-step procedure restores the checksum and backup. | Record the before/after block size and the author's review. |
| R15 | Evaluation runs are expensive (ten pairs × two arms). | Tiered protocol (N11); G12 runs once; promotion runs only for a candidate the author chooses. | Count generations per run record. |

## Critical User Journeys (CUJs)

### CUJ 1: Analyze a long chapter

* **Given:** the author has a chapter draft longer than 12,000 characters, and the project uses the default chapter and scene structure.
* **When:** the author opens the analysis view, pastes the chapter, and runs analysis.
* **Then:** the built prompt contains the full text; the response records input characters and hash; the result names patterns, quotes passages that appear in the chapter, and returns a non-empty plan. Text over the guard is rejected before the call. The route and label say chapter, not novel.

### CUJ 2: Capture what the author actually kept

* **Given:** the model has produced a scene or a proposal, and the author is reconciling it.
* **When:** the author accepts, rejects, edits, or rates the text and saves.
* **Then:** before `save_snapshot` overwrites the old snapshot, one ledger record stores the schema fields: signal id, project, scene number, pre/post hashes and text, decision, plan origin, the proposals verbatim, and the run id when known. A later rating appends a record.

### CUJ 3: Review, test, and promote a lesson

* **Given:** a candidate lesson exists with its evidence links and provenance, and it is inactive.
* **When:** the author opens the lesson, reads it, optionally edits it, and runs the fixed-set A/B.
* **Then:** the author sees both outputs, the active set, the model slug, the run id, and both block fingerprints. Promotion requires at least 8 of the eligible pairs. Promotion writes an approval and moves the pointer; rejection leaves it candidate; an edit creates a version and moves the pointer with an approval record (a contaminated lesson saves the version without moving it). An untested activation is stored with `unverified: true` and requires an explicit approval; `contaminated` blocks every activation path.

### CUJ 4: Roll back a lesson

* **Given:** an active lesson is producing worse output, and earlier versions exist.
* **When:** the author selects an earlier version and confirms.
* **Then:** the manifest pointer flips, the manifest `unverified` flag becomes the restored version's promotion approval flag, `load_analysis` marks dependent analyses `stale` on the next read, and the next prompt records the rolled-back version id.

### CUJ 5: Run the regression suite after a learning write

* **Given:** the author captured a signal, rated a scene, or promoted a lesson.
* **When:** the gate commands from `AGENTS.md` run on a tree whose only changes are under `learning/`.
* **Then:** gates 9, 11, and 12 pass because no file under `projects/` changed; gate 2 passes because no prompt template changed; the run makes no network call and does not start the web server. A curated-skill commit changes `projects/` and is the one commit that updates gate 12's checksum and the external backup.

### CUJ 6: Curate the skill corpus once

* **Given:** the current block is estimated at 17.3 KB and every skill is always on.
* **When:** the author measures the current block, approves the proposed classification and loader changes, and commits.
* **Then:** the always-on block is measured after curation and recorded in `curation.json`, the cap is enforced, and the block is measured before and after while the author reviews the curated prompts; the fixed set is built from the curated prompt in step 3. The gate 12 re-baseline is three-step: (1) after the skill edits, compute the new `(sha256, count)` with a standalone script outside the gates and update `gates_phase2.py`; (2) copy the curated `projects/` to the external backup; (3) commit the skills, the literal, and the backup record together, then run the gates on the committed tree. The backup is copied after the edits, never before. If the curated set is worse, the commit is reverted (git restores the skills and the checksum literal) and the reverted `projects/` is copied to the external backup again, because the backup is outside version control.

## Detailed Implementation Plan

This plan names every file the build creates, changes, or deletes, with the reason. It uses signatures, schemas, pseudocode, and the required literals for constants; it contains no other implementation code. Step numbers are the ones in Delivery order. G1 and G2 land in step 1, ahead of the learning loop. `learning/` runtime files are created by the app and are not committed.

### Created files

* **`learning.py`** — steps 2, 3, and 5. New top-level module at layer 0; it imports only `core` and reads `core.LEARNING_ROOT` and `core.LEARNING_LOCK` through the module at call time, so tests and the harness can redirect them. Every record's `project` is `core.project_base().name`. `core.LEARNING_LOCK` is held across each scan-and-append and each manifest read-modify-write (`save_version`, `promote`, `rollback`); manifest and pointer writes use `core.atomic_write`. `__all__` lists every public name (gate 16).
  * **Step 2 (selector and run log):** `read_lessons(target: str, include: list[str] | None = None, active_lessons: bool = True) -> list[dict]` (resolves an `include` entry in place of that lesson's active version and omits active lessons when `active_lessons` is false), `lesson_state(lesson_id) -> dict`, `list_lessons() -> list[dict]` (every status with `id`, `name`, `status`, `active`, `unverified`, `target`, `priority`, `versions`, `evidence_count`, `contaminated`, and `eligible_count`), `record_run(record: dict) -> run_id` (appends `runs.jsonl` under `LEARNING_LOCK`; catches any append error, writes it to stderr, and still returns the generated `run_id`, so a logging failure never fails or repeats a paid call; call sites invoke it once after parsing the model response and before the output write or return).
  * **Step 3:** `record_hypothesis(finding, quotes, run_id, provenance="model", citation=None) -> hypothesis_id` (the analysis and harness call sites land there; N12 defers the `web` provenance).
  * **Step 5 write side:** owns the signal ledger, the rating ledger, the run and hypothesis logs, the lesson manifest, immutable version files, and approvals.
    * `record_edit(...) -> signal_id` returns the existing signal when one has the same full key `(project, scene, decision, plan_origin, pre_sha256, post_sha256, proposals_sha256, run_id)` (`proposals_sha256` = SHA-256 of `json.dumps(proposals, sort_keys=True, ensure_ascii=False)`, null for `None`); when `pre_sha256 == post_sha256` and no full-key match exists, it returns the existing signal matching `(project, scene, decision, plan_origin, post_sha256, proposals_sha256, run_id)` (the retry after `save_snapshot`) and otherwise appends; any different decision, plan origin, proposal set, or run id appends a new signal (G3). A missing snapshot is not inferred from empty text: `pre_text` is `str | None`, where `None` means no pre-edit text is known and records `pre_sha256: null`, `pre_text: ""`, and `missing_snapshot: true`; any supplied string, including `""`, is hashed and stored. `apply_reconciliation` passes the snapshot text or `None` when the snapshot is absent; `/api/save_scene` always passes the pre-write text it read.
    * `record_rating(scene, rating: int | None, feedback: str) -> signal_id` reads the current scene file for `post_sha256`; when the file is absent it records `post_sha256: null` and `missing_scene: true`.
    * `save_version(lesson_id: str | None, name, body, target, priority, evidence: dict | None = None) -> (lesson_id, version)` writes a version and never moves the pointer; a new lesson gets a lowercase hyphen slug with a `-2`, `-3` suffix on collision, starts at `v0001`, and enters the manifest as `candidate`; an existing inactive lesson has `target`/`priority` updated; an active lesson accepts only its live `target` and `priority` and unchanged `evidence` (a differing value is refused with `active_lesson_metadata_locked`, 400 at `/api/lesson/save`), so no save changes the live selector or contamination state without a pointer move; `evidence` (`{teaching, anchor, holdout}`) replaces the entry's evidence when given and is otherwise left unchanged; each `teaching`/`anchor` entry is validated against an existing author signal in `signals.jsonl` whose `pre_sha256` or `post_sha256` equals its `sha256`, and each `holdout` entry must name a fixed-set id in `fixed_set.json` (an unknown signal id, hypothesis id, or holdout id is refused).
    * `promote(lesson_id, version, run_id=None, unverified=False) -> dict` is the only forward pointer move; the G8 promotion path, the unverified override, and the active-lesson save call it, and `learning_eval.py run` writes only its record. `promote` requires the version file to exist, loads `fixed_set.json`, and calls `eligibility`; it refuses when `count < 8`; when `run_id` is given it loads the eval run result and requires `lesson_id` and `version` to match the request, `candidate_sha256` to match the version file, and `decision == "promote"`, then recomputes the current eligible set from `fixed_set.json` and counts treatment wins over the currently eligible pairs from the run's stored per-pair preferences, refusing when fewer than 8 treatment wins remain; when `run_id` is absent and `unverified` is not true it refuses; it appends `{approval_id, ts, lesson_id, version, action: "promote", run_id, unverified}` and moves the pointer, setting the manifest `unverified` to that approval's flag in the same atomic write.
    * `reject(lesson_id, version, run_id=None) -> dict` appends `{approval_id, ts, lesson_id, version, action: "reject", run_id, unverified: false}` and leaves the pointer unchanged.
    * `rollback(lesson_id, version) -> dict` requires the target version file and a matching promotion approval, appends `{approval_id, ts, lesson_id, version, action: "rollback", restores: <approval_id>, unverified: <flag>}` with `unverified` copied from that promotion approval, sets the manifest `unverified` to the same flag, and flips the pointer in the same atomic write.
    * `eligibility(lesson_id, fixed_set) -> {"eligible": [ids], "excluded": [{id, reason}], "count": n}` excludes a fixed entry when either the entry's `pre_sha256` or its `post_sha256` equals an evidence `sha256` in the lesson's `teaching` or `anchor`; `holdout` ids are never evidence.
    * The loader accepts a version only when an approval matches `lesson_id`, `version`, and `action == "promote"`; `unverified: true` requires an explicit approval; `contaminated` blocks all three activation paths (G6). `include` may load a candidate version without an approval because it does not change the manifest.

* **`skills_manifest.json`** — step 2. Tracked root manifest keyed by filename with `scope` and `priority` for the curated corpus; defaults are `both` and `1`. It is written in the curation commit and read by `skills.py`; it is outside `projects/` and not git-ignored. The 30-file names are the ones in `skills_curation.md`.

* **`test_learning.py`** — step 5. Unit tests for append and the full-key retry rule, a second explicit reject-all with a different proposal set that appends, a second apply with a different run id that appends, an accepted apply and a reject-all apply that each append one signal, a missing snapshot that records a null pre hash and `missing_snapshot: true` (and an empty snapshot file that records its hash), a null rating, version immutability, the three approval record shapes, the approval requirement, the `unverified` path, evidence written into the manifest and its teaching entry excluded by `eligibility` by either its pre or post hash, a save that refuses an unknown signal id, a hypothesis id, or an unknown holdout id, contamination at fewer than 8 eligible pairs, a contaminated save that writes a version and leaves the manifest entry byte-identical, an active save that changes target/priority/evidence and is refused, a `record_edit` failure that still refreshes the snapshot, a `record_run` append I/O failure that writes to stderr, raises nothing, and returns a generated `run_id`, rollback in both directions that restores `unverified` from the restored version's promotion approval, a `promote` that refuses a `run_id` for another lesson, a `run_id` for another version, and a missing version file, a post-run evidence change that removes a winning pair and leaves fewer than 8 treatment wins refused by `promote`, a partial-reject apply with three proposals and one rejected that applies two and records all three, a post-promotion fixed-set rerun that still validates, a two-thread append, a retry after `save_snapshot` that appends nothing, a two-thread manifest flip that loses no pointer or approval, and that no write lands under `projects/`.

* **`refactor_snapshots/learning_eval.py`** — steps 1 and 3. Standalone harness (G8, G10). It is not a top-level module, so gates 3 and 26 do not scan it; it keeps downward imports only.
  * `measure` writes `learning/curation.json`. At step 1 it measures the existing `skills_prompt_block` and records `measured_at`, `context`, `chars`, `approx_tokens`, `block_sha256`, and `largest_chapter_chars`; the step-2 re-run after curation fills `applied`, `excluded`, `cap`, and `core_chars` with the selector fields.
  * `pin` generates `learning/eval/fixed/<id>.pre.md` and writes `learning/eval/fixed/<id>.json` with `base_context` and `messages` (the exact message list, selector block replaced by `{{skills}}`) captured at generation time, then stops.
  * `finalize` runs only when all ten `<id>.post.md` files exist and differ from their `pre.md` and each `<id>.json` sidecar exists, then copies `base_context` and `messages` from the sidecar and records `pre_sha256`, `post_sha256`, `base_messages_sha256` (SHA-256 of `json.dumps(messages, sort_keys=True, ensure_ascii=False).encode("utf-8")` over the sidecar `messages`), and `base_block_sha256 = "sha256:" + sha256(rendered_block)` in `fixed_set.json`, where `base_block_sha256` hashes that pair's curated skills-only block rendered with `include=[]` and `active_lessons=False` over the entry's `base_context`, not the selector fingerprint.
  * `run --lesson <id> [--version vNNNN] [--resume] [--preferences <file>]` (`version` defaults to the lesson's latest candidate version) renders the stored `messages` slot for each arm from `base_context` with `active_lessons=True` and `include=[]` / `include=["<id>@v<NNNN>"]`, recomputes the pair's base block from `base_context` with `active_lessons=False` and its `base_messages_sha256` over the stored `messages`, and asserts both pinned hashes before spending, prints both arms and the active set, reads `control|treatment|tie` per pair from the file or stdin (`--resume` reuses stored preferences), writes `learning/eval/runs/<run_id>.json` with `lesson_id`, `version`, `candidate_sha256`, the live `control_block_sha256`, `decision`, `eligible_count`, `pairs` (each with `id` and `preference`), both fingerprints, and the candidate's presence in the treatment `applied`, and sets `decision` to `promote` when treatment reaches 8 of the eligible pairs, `reject` otherwise, and `incomplete` under 8. `pairs` stores each pair's `id` and `preference` so `promote` recomputes wins over the current eligible set.
  * `analyze` runs the G9 pass using `quote_overlaps_changed_span(pre, post, quote)` (G9's whitespace-collapse normalization with an index map back to pre-edit offsets; a repeated phrase matches when any occurrence overlaps a changed span; deletion-only pairs are excluded) and calls `learning.record_hypothesis` for each finding, storing the returned id in the result.
  * `--self-check` runs one pair with a stub `llm_call`, exercises the `pin`→edited post→`finalize` round trip through the sidecar, and asserts the base-block hash match, the `base_messages_sha256` refusal when one stored message is altered, the G9 quote-matcher fixtures (a whitespace-collapsed quote, a repeated phrase inside and outside a changed span, a deletion-only pair, overlapping spans), the candidate presence, the decision math, that `promote` refuses a run recorded for another lesson or version, and that `promote` refuses a post-run evidence change that drops treatment wins below 8.

  The process imports `core`, `llm`, and the pipeline first, then sets `core.BASE` to a temp root containing `config.json`, `extensions.json`, `genres.json`, `active_project.txt`, and the active project (ROOT insert pattern at `prompt_snapshot.py:14–15`). The temp tree supplies only path-derived reads; `core.CONFIG` and `core.EXTENSIONS` are loaded at import and are not replaced. It leaves `core.LEARNING_ROOT` on the real root, redirects the usage log through the temp `kb_path("usage_log")`, hashes the real `projects/` before and after, and exits nonzero if the hash moved. It never starts the web server.

* **`learning/`** — steps 1–7. Runtime tree outside `projects/`: `signals.jsonl`, `hypotheses.jsonl`, `runs.jsonl`, `manifest.json`, `approvals.jsonl`, `curation.json`, `lessons/<id>/vNNNN.md`, `eval/fixed_set.json`, `eval/fixed/*.md`, `eval/fixed/*.json`, `eval/runs/*.json`. It is git-ignored; the external backup procedure copies it manually (R2). If `skills_manifest.json` is missing, the selector falls back to `trigger` frontmatter and name order with `scope: both` and `priority: 1` for every skill; an unlisted skill uses the same defaults (see `skills_curation.md` §Loader changes this classification needs, item 4).

### Changed files

* **`.gitignore`** — step 1. Add `learning/`. This lands before the first `curation.json` so no learning file can be committed (R10); step 5 adds nothing else.

* **`ARCHITECTURE.md`** — step 2. Update the layer diagram (`core` L-1, `learning` L0) and the shared-state table.

* **`core.py`** — step 1. Add `LEARNING_ROOT = Path(os.getenv("NOVEL_MASTER_LEARNING_ROOT") or (Path(__file__).resolve().parent / "learning"))`, `LEARNING_LOCK = EVENT_LOG_LOCK`, and `CHAPTER_MAX_CHARS = 100_000`; export all three in `__all__`. `LEARNING_ROOT` does not follow `core.BASE`; it deliberately uses `Path(__file__).resolve().parent`, independent of `BASE`, and the module docstring is updated to allow the `LEARNING_ROOT` environment read; `CHAPTER_MAX_CHARS` is a literal. `LEARNING_LOCK` creates no lock and is not a second `EVENT_LOG_LOCK = ` line, so gates 10 and 17 are unchanged.

* **`skills.py`** — step 2. Add `build_context_block(target, text, include=None, active_lessons=True) -> {"block", "applied", "excluded", "fingerprint", "overage", "lessons", "unverified"}` and keep `skills_prompt_block(context="", target="write")` as a wrapper; its input contract is normative in §Selector interface. Order, cap, and overage follow §Selector interface. An `include` entry for an active lesson replaces that lesson's active version in the render; `active_lessons=False` omits every active lesson and is used only for the fixed-set base block. `fingerprint = "sha256:" + sha256(block + "\x00" + "\x00".join(applied))`. The module adds `import core` and imports `learning` (layer 0), reads `core.LEARNING_ROOT` at call time, and updates the module docstring (line 3) to name the `learning` import. The shipped manifest resolves from `Path(__file__).resolve().parent / "skills_manifest.json"`, independent of `core.BASE`, so the harness temp root uses the same corpus; when the file is absent, the selector falls back to `trigger` frontmatter and name order with `scope: both` and `priority: 1` for every skill, and an unlisted skill uses the same defaults. Lessons render as `"\n--- Lesson: " + name + " (" + version + ") ---\n" + body`, joined like skills; the step-2 fixture pins the format. The old concatenation is deleted; `test_edge_skills.py::test_build_context_block_is_the_only_selector` asserts one implementation. `__all__` gains `build_context_block`. An empty corpus returns `""`, preserving `test_skills_prompt_block_empty`.

* **`scenes.py`** — step 5. The module adds `import learning`; `save_feedback(n, rating, text)` accepts a null rating and calls `learning.record_rating`; it no longer writes `scene_NN_feedback.json`, and `feedback_path` stays for legacy reads. `recent_feedback(n=5)` filters rating records to `project == core.project_base().name`, then renders the last `n` records after merging legacy files by `ts`; `no rating` is the literal rendering for null; a missing `ts` sorts oldest, and equal `ts` values keep file order. Signature and `__all__` otherwise unchanged.

* **`generation.py`** — step 5. `apply_reconciliation` gains no new parameter. After the state write and before the meta/snapshot block, when `scene` is not `None` and the scene file exists, it reads the snapshot as `pre` (the model draft, or `None` when the snapshot is absent) and the scene file as `post` (the kept text), then calls `learning.record_edit` in its own try/except that writes the error to stderr, so a learning failure cannot skip the snapshot refresh and a malformed meta cannot skip the record; the existing broad except continues to cover only the meta and snapshot writes. When the snapshot is missing, `pre_text` is `None`, `pre_sha256` is `null`, and the record carries `missing_snapshot: true`. `plan_edited` comes from the meta read in its own try (`(meta.get("analysis") or {}).get("plan_edited")`, default `false`), not the request body; `source` is `reconcile`. `decision` is `rejected` when the accepted list is empty, `edited` when `plan_edited` is true, and `accepted` otherwise; `plan_origin` is `author` when edited, otherwise the stored `(meta.get("analysis") or {}).get("plan_origin")` (`model` or `fallback`), otherwise `model`. The no-change branch in `reconcile_scene` (line 188) writes no signal. `add_scene` (definition line 295; improve-branch call line 333) has no prior snapshot and writes no capture signal; its improve branch writes a run record with `target="write"`, the showrunner model slug, and the selector fields, and `add_scene(improve=False)` makes no showrunner call and writes no record. The module adds `import learning` and `import skills` at module top; at line 326 it calls `skills.build_context_block("write", improve_dir + " " + text[:500])` and passes `ctx["block"]`.

* **`analysis.py`** — steps 1, 2, and 3. Remove `[:12000]` at line 229 so the prompt carries the full text (G1, step 1). `analyze_scene` rejects a scene over `core.CHAPTER_MAX_CHARS` after reading it and before the selector or model call, returning `{"error": "scene_too_long", "limit": core.CHAPTER_MAX_CHARS, "input_chars": len(scene_text), "scene": n}` (`scene_too_long` is the scene route's error; the chapter route in `import_pipeline` returns `chapter_too_long`). The module adds `import learning`; `analyze_scene` imports `build_context_block` from `skills`, calls `build_context_block("analyze", level + " " + scene_text)` (full scene), passes `ctx["block"]` to `analysis_prompt`, and stores `ctx["fingerprint"]` (not the bare block hash) as `skills_sig`. After the model call it calls `learning.record_run` with `target="analyze"`, the scene number, `input_chars=len(scene_text)`, both hashes, the auditor model slug, the selector fields `applied`, `excluded`, `fingerprint`, `lessons`, and `unverified`, and `arm="live"`, and keeps the returned `run_id` in the analysis meta. `load_analysis` calls the selector with target `analyze` and the same `level + " " + scene_text` input (`level` from the stored analysis, default `developmental`); a fingerprint mismatch is marked `stale` in memory. If the scene file is missing, it skips the fingerprint check and keeps the existing signature result. A stored `skills_sig` without the `"sha256:"` prefix, or an absent one, is legacy and does not make the cache stale; the empty-block bypass in `analyze_scene` is retained for the empty-corpus test, and with the curated core the block is never empty in production. `normalize_analysis` preserves `patterns` (`[{"name","quote"}]`, defaulting to `[]`) and truncates `weaknesses` to five (step 2); it records `plan_origin` as `model` or `fallback` (`fallback` means the plan text was synthesized because the model's plan was missing or blank); `save_analysis_plan` records `author`. `analysis_prompt` adds the `patterns` field to its schema line (G9, step 2, before the baseline pin).

* **`import_pipeline.py`** — steps 1, 2, 3, and 5. Rename `analyze_novel` to `analyze_chapter` (line 85). Add the 100,000-character guard before any model call: `{"error": "chapter_too_long", "limit": core.CHAPTER_MAX_CHARS, "input_chars": len(text)}`; `input_chars` is measured before any strip. Add `import learning` and `import skills`; at lines 93–94, `analyze_chapter` calls `skills.build_context_block("analyze", text)` (the full chapter text) and passes `ctx["block"]`; after the model call it writes the run record with `target="analyze"`, the chapter text metrics, and the selector fields. At line 158, `improve_scene` calls `skills.build_context_block("write", improve_dir + " " + original[:500])` and writes a run record with `target="write"` and the selector fields.

* **`chat.py`** — step 2. `chat_context` imports `build_context_block` from `skills`, calls `build_context_block("chat", "chat " + scene_text[:200])` at line 155, sets `ctx["skills"] = ctx["block"]`, and returns the selector's `applied`, `excluded`, `fingerprint`, `lessons`, and `unverified` as top-level keys; the `/api/chat` route writes the run record. Remove the `[:2000]` slice at line 177 (`skills_slice = ctx["skills"] or ""`), so the whole selector block is carried even when core alone exceeds the cap. `draft_chat_prompt(draft, analysis, history, message, skills_block="")` gains the optional block and appends `"\n\nSKILLS:\n" + skills_block` to its system message after the analysis section and before `DRAFT` when the block is non-empty; the four-argument calls are unchanged.

* **`cli.py`** — step 2. Imports `build_context_block` from `skills` and adds `import learning`. At line 60, call `build_context_block("write", direction + " " + brief + " " + genre)` and pass `ctx["block"]`; after the model call at line 71, write a run record with `target="write"`, the showrunner model slug, and the selector fields.

* **`web_ui.py`** — steps 1, 2, 3, 5, and 6. Adds `import skills`. At line 49, call `skills.build_context_block("write", direction + " " + brief + " " + genre)` and pass `ctx["block"]`; after the model call at line 63, write a run record with `target="write"`, the showrunner model slug, and the selector fields. The `/api/chat` route (line 475; the run record is written after the model call at line 507) reads `ctx.get("applied", [])`, `ctx.get("excluded", [])`, `ctx.get("fingerprint", "")`, `ctx.get("lessons", [])`, and `ctx.get("unverified", False)` and writes a run record with `target="chat"`. The `/api/chat_draft` route (line 441) calls `skills.build_context_block("chat", "chat " + message + " " + text[:500])`, passes `ctx["block"]` into `chat.draft_chat_prompt`, and writes a run record with `target="chat"` and `scene=null`; `llm_call(..., log=False)` is unchanged. Rename `/api/analyze_novel` to `/api/analyze_chapter` and call `import_pipeline.analyze_chapter` (lines 890–895). `/api/feedback` passes `None` when no rating is supplied (line 693). `/api/save_scene` reads the scene text before the write as `pre`, then calls `learning.record_edit` with that `pre` text before `save_snapshot` in the audit branch (line 751) and in the manual branch when the saved text differs from `pre` (line 744 has already overwritten the file, so the comparison uses `pre`); the record is `decision="edited"` with `plan_origin` `author` when the loaded meta has `plan_edited: true` and `model` otherwise; `source` is `save_scene`. An audited save whose text is unchanged records one `edited` signal with equal pre/post hashes; it is not evidence unless the author cites it. `record_edit` is wrapped in its own try/except that writes the error to stderr and continues, so the snapshot refresh cannot be skipped. `/api/apply_proposals` loads the meta and passes nothing new to `apply_reconciliation`; an unknown scene number returns 404, and the existing route test adds scene/meta setup so its monkeypatch still exercises the route. New routes: `GET /api/lessons`, `GET /api/lesson?id=`, `POST /api/lesson/save`, `POST /api/lesson/promote`, `POST /api/lesson/reject`, `POST /api/lesson/rollback`, `GET /api/lesson/eval?id=`. `/api/lesson/save` calls `save_version` with the optional `evidence` field and then `promote(..., unverified=True)` only for an active, non-contaminated lesson because the author edited it; a target, priority, or evidence change to an active lesson is refused with 400 `active_lesson_metadata_locked`; the response adds `activated` and `unverified`; a contaminated lesson saves the version and leaves the pointer and manifest metadata unchanged. It imports `learning` directly; the `studio` facade is unchanged.

* **`index.html`** — steps 1, 5, and 6. Line 633 label `Analyze Draft` becomes `Analyze Chapter`; line 1905 fetch becomes `/api/analyze_chapter`. New lesson panel: list with status and `unverified` badge, detail with versions, evidence links, and the latest A/B run, an editor that saves a version, and promote, reject, and rollback controls. `applyProposals()` removes the early return and the `.filter(p=>p.accepted)` at line 1407, and posts every proposal with its checked `accepted` flag even when the accepted list is empty; `apply_reconciliation` filters accepted proposals for application while the signal stores the full set. `discardRecon()` posts an empty accepted list (or is replaced by a `Reject all` control), so reject-all reaches `/api/apply_proposals`. The harness starts from the command line; the panel reads and displays the latest run record, so no long request or background queue is added (N2). `contaminated` disables promotion (G6); save still writes a version but does not activate it.

* **`conftest.py`** — step 2. Add an autouse `_learning_root` fixture that monkeypatches `core.LEARNING_ROOT` to `tmp_path / "learning"` for every test. This covers tests that use `_pin` rather than the `project` fixture, so no test reads or writes the real learning root.

* **`refactor_snapshots/prompt_snapshot.py`** — step 2. In `build(tmp, extension_keys=None)`, set `core.LEARNING_ROOT = tmp / "learning"`; write the fixture skill as Markdown with frontmatter (`trigger: always`) at `tmp/kb/styles/fixture_skill.md` (the path `kb_path("skills")` resolves to with `core.BASE = tmp`), the lesson version at `tmp/learning/lessons/fixture/v0001.md` with frontmatter `name` only, the manifest entry at `tmp/learning/manifest.json` with `target: both` and `priority: 1`, and the approval at `tmp/learning/approvals.jsonl`, each in the format the loader reads (`save_version`/`promote` stay at step 5, so the fixture writes these files directly); assert the selector returns the fixture (the fixture skill is unlisted in the repository manifest and falls back to `scope: both, priority: 1`); then compute the write and analyze blocks with `build_context_block` and pass them to `showrunner_prompt` and `analysis_prompt`. Each fixture write uses `core.atomic_write`, and the double build in `main` remains the determinism check. The active fixture lesson is included in the pinned blocks; multi-skill ordering, priority, and triggers stay covered by `test_edge_skills.py`. A selector or template change now moves a pinned hash. The analysis fixture stays under 12,000 characters, so removing the slice alone does not move the hash, and the G9 `patterns` schema edit lands in step 2 before this baseline pins. Add `render_for_keys(keys)`: it filters the shipped `extensions.json` sections to entries whose `key` is in `keys`, temporarily sets `core.EXTENSIONS` and `core.DIMENSION_ORDER` to that filtered data for one render, and restores them in a `finally` (`[]` renders the default; a key absent from the shipped file fails naming the key). `build(tmp, extension_keys=None)` uses it (`None` keeps the loaded shipped extensions). `main()` renders and compares every `prompt_baselines.json` entry with its own `extension_keys`, not only the selected entry, and exits 1 naming the first mismatched entry.

* **`refactor_snapshots/prompt_baselines.json`** — step 2. The `showrunner_prompt` and `analysis_prompt` hashes change in every entry's `prompt_hashes` (all three entries), not only `default`; the other three prompt hashes are unchanged. Compute each entry's two hashes with `render_for_keys(entry["extension_keys"])` (the content that produced its `extensions_sha256`), not only the current `extensions.json`; `default` renders with no extensions. Gate 2 re-renders and matches every entry on each run, so a stale or mistyped non-selected hash fails. The analysis hash moves for the G9 `patterns` schema addition; the G1 slice removal does not move it because the fixture is under 12,000 characters.

* **`projects/default/skills/`** — step 2. The 30 tracked files, all modified in place: `story_contract.md`, `scene_craft.md`, `voice_consistency.md`, `character_management.md`, `world_consistency.md`, `beats.md`, `book_bible.md`, `continuity_check.md`, `dev_edit.md`, `feedback_triage.md`, `gaps.md`, `hint_ledger.md`, `line_editing.md`, `plausibility.md`, `plot_structure.md`, `pressure.md`, `provenance.md`, `reader_panel.md`, `relationships.md`, `research.md`, `story_analysis.md`, `theme_craft.md`, `worldbuilding.md`, `arc_mapping.md`, `character_arc.md`, `conflict_check.md`, `editorial_review.md`, `manuscript_organize.md`, `revision_continuity.md`, `scene_diagnosis.md`. The 5 core skills keep `trigger: always`; the 18 triggered files replace `trigger: always` with the comma lists in `skills_curation.md` §Triggered (active, scope-limited); the 7 merged files get `active: false`. No file is deleted, so the count stays 125. This is the human-approved curation commit: gate 9/11 is red while the edits are uncommitted and green after; gate 12's `recorded` hash and the external backup are refreshed in the same commit.

* **`refactor_snapshots/gates_phase2.py`** — step 2. In the curation commit, update the gate 12 `recorded` literal to the new checksum (the count stays 125) and refresh the external backup in the same commit. Gate 3 reads the layer block from `REFACTOR_MAP.md`, so no layer code changes here. Gate 9/11 needs no code change: it is red only while the 30 skill edits are uncommitted and green after the curation commit.

* **`REFACTOR_MAP.md`** — step 2. In the one fenced JSON block gate 3 reads, `learning` is added at `0`; `core` moves from `0` to `-1`; every other existing module keeps its number. Update the counts sentence at line 1157, the §1.5 guarded table to include `LEARNING_ROOT`, `LEARNING_LOCK`, and `CHAPTER_MAX_CHARS`, and the §1.6 prose that says `__file__`/`BASE` is the only path anchor, because `LEARNING_ROOT` and the root manifest do not follow `BASE`; these are prose and no gate reads them, and the map builder is not rerun in v1. The historical transition tables keep `analyze_novel`; they describe the pre-rename state.

* **`layers.json`** — step 2. Regenerated from `REFACTOR_MAP.md` with `refactor_snapshots/extract_layers.py`; `core: -1`, `learning: 0`.

* **`refactor_snapshots/check_guard_canon.py`** — step 1 (the G2 rename commit). Line 17 node id follows the renamed guard test; otherwise the script reports `UNEXPECTED: guard was called` (rc=4).

* **`refactor_snapshots/guarded_names.json`** — step 1. Add three core entries, each with every field (`name`, `kind: "global"`, `owner: "core"`, `guarded_because`, `internal_readers: []`, `external_readers`, `patch_sites`, `moves_at: "step 1"`): `LEARNING_ROOT` (`guarded_because: ["module_level_non_callable", "patch_target"]`, `external_readers: ["skills.py", "learning.py", "conftest.py", "refactor_snapshots/prompt_snapshot.py"]`, `patch_sites: 2` — the `conftest.py` fixture and `prompt_snapshot.build`), `LEARNING_LOCK` (`guarded_because: ["module_level_non_callable"]`, `external_readers: ["learning.py"]`, `patch_sites: 0`), and `CHAPTER_MAX_CHARS` (`guarded_because: ["module_level_non_callable"]`, `external_readers: ["analysis.py", "import_pipeline.py"]`, `patch_sites: 0`).

### Tests

* **`test_edge_import_pipeline.py`** — steps 1, 3, and 5. Rename per §G2 rename list (step 1). Add one guard test: a 100,001-character input returns `chapter_too_long` and makes no `llm_call`; add the boundary pair at 100,000 and 100,001 characters, including trailing whitespace. Add a run-record test: `analyze_chapter` writes the selector fields for the full text, and `improve_scene` writes one with `target="write"`.
* **`test_characterization.py`** — step 1. Rename per §G2 rename list.
* **`test_analysis_context.py`** — step 1. Rename per §G2 rename list.
* **`test_edge_web.py`** — steps 1 and 5. Rename per §G2 rename list (step 1); update the feedback test to assert `rating is None`; add a `/api/save_scene` capture test (decision `edited`, origin from meta) and a manual save on a scene with no snapshot that records the supplied pre text, an apply with no snapshot that records `missing_snapshot` and the decision, a partial-reject apply with three proposals and one rejected that applies two and records all three, an empty accepted list that records `rejected`, a ledger failure that still returns ok and refreshes the snapshot, a `record_run` append failure that still returns the scene or reply and makes one model call, a `plan_origin: author` test for `/api/apply_proposals` (with scene/meta setup so the route test still exercises its monkeypatch), a generation run record, a `/api/chat_draft` run record with `target="chat"` and a test that the block appears in the messages, a chat prompt that carries the whole block at the cap and writes a chat run record, and lesson route tests including a contaminated save, an active metadata refusal, and a reject. Update the four partial `studio.chat_context` stubs to include `applied`, `excluded`, `fingerprint`, `lessons`, and `unverified`, and the `chat.draft_chat_prompt` fake to accept the fifth argument.
* **`test_edge_generation.py`** — step 5. Add an apply test whose meta lacks `"analysis"`; it records `plan_origin: "model"` and still refreshes the snapshot. Add a bad-meta apply that records one signal (the existing swallowed-meta path), and a missing-snapshot apply that records `missing_snapshot: true`.
* **`test_edge_skills.py`** — step 2. Extend for `build_context_block`: order, core-never-dropped, a core-overage case with `overage > 0`, whole-item cut at the cap, `excluded`, fingerprint stability, target filtering, `include`, the include-replaces-active-version rule, the `lessons`/`unverified` return, the `active_lessons=False` skills-only base render, trigger firing, the missing-`skills_manifest.json` fallback and an unlisted skill default, the preserved `--- Skill: <name> ---` header and body format plus the `--- Lesson: <name> (vNNNN) ---` format, and a harness-style temp `core.BASE` that still resolves the repository manifest, so the evaluated block equals the live block for the same inputs.
* **`test_edge_scenes.py`** — step 5. Update feedback tests to the ledger and `no rating`; add a second-rating-appends test, a rating with no scene file that records a null hash, a `recent_feedback(n)` order/tie-break test, and a two-project test asserting ratings do not cross projects.
* **`test_edge_analysis.py`** — steps 1 and 3. Add the >12,000-character prompt test (full fixture appears), a scene guard boundary pair at 100,000 and 100,001 characters (`scene_too_long`, no `llm_call`), a call-site test that `analyze_scene` uses the `analyze` block and stores its fingerprint, a `load_analysis` stale-on-fingerprint test, a missing scene file that returns the cached dict, a legacy test for a prefixless or absent `skills_sig`, and a `normalize_analysis` test that preserves `patterns`, defaults it to `[]`, and truncates seven weaknesses to five.
* **`test_edge_chat.py`** — step 2. Add a test that `chat_context` returns the selector's `applied`/`excluded`/`fingerprint`/`lessons`/`unverified` as top-level keys and the block, and uses the `chat` target; add a `draft_chat_prompt` test that a supplied block appears between the analysis and the draft and that the four-argument call is unchanged.
* **`test_edge_cli.py`** — step 2. Add a test that `main()` writes one run record with `target="write"` and the selector fields.
* **`test_extensibility.py`** — step 2. Update the legacy cache test: write a skill file so the fingerprint comparison runs, and assert a stored `skills_sig` without the `"sha256:"` prefix (and an absent one) stays valid.
* **`test_architecture.py`** — step 2. Assert `learning` is present in the `REFACTOR_MAP.md` JSON block and in `layers.json`, so gate 3 cannot skip it.

### G2 rename list

Runtime and UI:

* `import_pipeline.py:85` — `analyze_novel` becomes `analyze_chapter`.
* `web_ui.py:890` — route string `/api/analyze_novel` becomes `/api/analyze_chapter`.
* `web_ui.py:895` — `import_pipeline.analyze_novel(text)` becomes `import_pipeline.analyze_chapter(text)`.
* `index.html:633` — the label `Analyze Draft` becomes `Analyze Chapter`.
* `index.html:1905` — the fetch URL becomes `/api/analyze_chapter`.

Tests and live checks:

* `test_edge_import_pipeline.py:170, 192, 199, 207, 211, 218, 226, 235, 246`; line 170 is a section comment and line 207 is a `def`.
* `test_characterization.py:176, 181`.
* `test_analysis_context.py:38, 51`.
* `test_edge_web.py:813, 814, 816, 817`.
* `refactor_snapshots/check_guard_canon.py:17`.

Not renamed: `REFACTOR_MAP.md`, `refactor_map_data.json`, `transition_table.json`, the two `build_refactor_map*` scripts, and the plans and reports under `docs/superpowers/`. They record the pre-rename transition, and rewriting them would falsify that record. The acceptance grep therefore covers runtime and tests: `grep -rn analyze_novel --include=*.py --exclude-dir=refactor_snapshots .`, `grep -n analyze_novel index.html`, and `grep -n analyze_novel refactor_snapshots/check_guard_canon.py` all return nothing.

### Selector interface

```python
def build_context_block(target: str, text: str, include: list[str] | None = None,
                        active_lessons: bool = True) -> dict:
    # {"block": str, "applied": [...], "excluded": [...], "fingerprint": "sha256:...",
    #  "overage": int, "lessons": [{"lesson_id", "version", "unverified"}], "unverified": bool}
```

`target` is `write`, `analyze`, or `chat`. `include` loads a candidate version for evaluation without changing the manifest; an entry for an active lesson replaces that lesson's active version in the render. `active_lessons=False` omits every active lesson and renders the curated skills-only base block used by the fixed set. Order and cap are as above. `skills_prompt_block` keeps its name and return type as a thin wrapper for compatibility and the facade; every prompt call site calls `build_context_block` directly for the selector fields.

**Selector contract.** `text` is matched, never inserted. A skill's `trigger` is split on commas, stripped, lowercased, and matched as a substring of `text.lower()`; `always` means core. The text per call site is: scene analysis `level + " " + scene_text` (full scene); chapter analysis the full chapter text; web UI and cli `direction + " " + brief + " " + genre`; generation improve and import-pipeline improve `improve_dir + " " + text[:500]`; chat `"chat " + scene_text[:200]`; draft chat `"chat " + message + " " + text[:500]`. Target maps to scope: `write`→`{write, both}`, `analyze`→`{analyze, both}`, `chat`→`{analyze, both}`. A lesson's `target` is `write`, `analyze`, or `both`, and it is included only when that scope covers the call target. `include` entries are `"<lesson_id>@v<NNNN>"`; an unknown entry is excluded and recorded. `applied` entries are `"<lesson_id>@v<NNNN>"` or `"skill:<filename>"`. `lessons` lists every lesson rendered in `applied` with its `version` and `unverified` flag (the manifest flag when that version is the active one, `false` for a candidate mounted only through `include` that is not active), and `unverified` is true when any entry in `lessons` is unverified; every run record copies both from this return. The return adds `overage: int` (0 when none). Core is never cut; if core alone exceeds 8,000, it is included and `overage` is its excess. Triggered items are whole and selection stops at the first item that would exceed the cap. `load_active_skills` is updated to the same split/substring rule and stays in `__all__`; it does not apply scope or priority. Lessons render as `"\n--- Lesson: " + name + " (" + version + ") ---\n" + body`, joined like skills.

### New routes

| Route | Method | Request | Response |
|---|---|---|---|
| `/api/lessons` | GET | — | `{lessons: [{id, name, status, active, unverified, target, priority, versions, evidence_count, contaminated, eligible_count}]}` |
| `/api/lesson` | GET | `?id=` | manifest entry, version bodies, approvals, `evidence: [{signal_id, sha256, scene, source}]`, latest run |
| `/api/lesson/save` | POST | `{id?, name, body, target, priority, evidence?}` | `{ok, id, version, activated, unverified}`; an active, non-contaminated lesson is activated with `promote(..., unverified=True)`, a contaminated one saves the version and leaves the pointer and manifest metadata unchanged; a target/priority/evidence change to an active lesson returns 400 `active_lesson_metadata_locked` |
| `/api/lesson/promote` | POST | `{id, version, run_id, unverified}` | `{ok, approval_id}`; refuses `contaminated`, a run recorded for another lesson or version, a missing version file, and an unverified activation without `unverified: true` |
| `/api/lesson/reject` | POST | `{id, version, run_id?}` | `{ok, approval_id}`; records action `reject` and leaves the pointer unchanged |
| `/api/lesson/rollback` | POST | `{id, version}` | `{ok}`; pointer flip and manifest `unverified` restored from the target version's promotion approval |
| `/api/lesson/eval` | GET | `?id=` | latest `learning/eval/runs/*.json` record for the lesson |

Validation follows the existing routes: 400 for a bad type or missing id, 404 for an unknown lesson, 500 with the exception text.

### Verification

| Goal | Proof |
|---|---|
| G1 | `test_edge_analysis.py` full-text fixture and scene-guard boundary; `test_edge_import_pipeline.py` guard test; run record records input chars and hash |
| G2 | the scoped greps above; `test_edge_web.py` route test; label at `index.html:633` |
| G3 | `test_learning.py` full-key retry, appends for a different proposal set or run id, and accepted/reject-all apply signals; `test_edge_web.py` save capture, missing snapshot, manual pre text, empty accepted list, partial rejection, a `record_run` failure that still returns the output with one model call; `test_edge_scenes.py` second rating |
| G4 | gate commands on a tree whose only change is under `learning/` |
| G5 | `test_edge_skills.py` cap/order/fingerprint, `lessons`/`unverified` return, and harness-vs-live manifest; `test_learning.py` / `test_edge_web.py` / `test_edge_cli.py` one run record per prompt call site with selector `lessons`/`unverified`; `learning/curation.json` `chars` and `block_sha256`; gate 2 renders every `prompt_baselines.json` entry with its `extension_keys` (a mutated non-selected entry exits 1); the 30 curated files committed, gate 12 matches the refreshed backup, count 125 |
| G6 | `test_learning.py` version, the three approval record shapes, promote writes the manifest flag, rollback restores `unverified` in both directions |
| G7 | `test_learning.py` evidence in `teaching` excluded by `eligibility` on either pre or post hash, unknown signal, hypothesis, or holdout ids refused, contamination at fewer than 8 eligible pairs |
| G8 | `learning_eval.py --self-check` asserts the `pin`→`finalize` sidecar round trip, the `active_lessons=False` base-block hash, the `base_messages_sha256` refusal when one stored message is altered, candidate presence, decision math, lesson/version binding, and the post-run evidence refusal; `test_learning.py` covers mismatch refusal, the post-run evidence change below 8 wins, and a post-promotion rerun; one recorded run writes `learning/eval/runs/` with per-pair preferences and the decision |
| G9 | harness `analyze` writes quote matches, the pattern check, and pass/fail; `learning_eval.py --self-check` exercises the quote matcher on a whitespace-collapsed quote, a repeated phrase inside and outside a changed span, a deletion-only pair, and overlapping spans; `test_edge_analysis.py` weakness cap (seven to five) and `patterns` preservation |
| G10 | harness real-`projects/` hash assertion |
| G11 | `git diff requirements.txt` empty |
| G12 | the one recorded run in `learning/eval/runs/`, with every pair's sidecar consumed by `finalize` |

### Not changed

* `studio.py` and `refactor_snapshots/shim_surface.json` — no new facade name; `web_ui.py` imports `learning` directly, so the gate 8 surface is unchanged.
* `requirements.txt` — no new dependency (G11).
* `config.json`, `genres.json`, `characters.json`, and the three frozen files — untouched (G4, gates 9, 11, and 12).
* `AGENTS.md` — gate commands keep their current form; the new tests run under the existing `pytest` command.
* No file is deleted. `analyze_novel` is renamed, not removed.

## Related Documents

* `docs/superpowers/learning_system/skills_curation.md` — the 30-file classification, trigger table, and loader changes behind G5.
* `docs/superpowers/learning_system/concepts_brief.md` — decisions and staging.
* `docs/superpowers/learning_system/round5_consolidated_review_report.md` — the findings this revision resolves; `goldfish_review_report_round5.md` records the decisions.
* The Detailed Implementation Plan section above — every file changed, created, or deleted, the G2 rename list, and the verification map.
* `refactor_snapshots/gates_phase2.py` — the gate checks referenced by number in this document.
* `AGENTS.md` — gate commands, frozen files, and `NOVEL_MASTER_BACKUP`.
