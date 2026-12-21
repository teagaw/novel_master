# Skill corpus curation (3A)

* **Author:** teagaw
* **Date:** 2026-12-10
* **Status:** proposal for the human-approved curation commit. Not applied.

## What this is

A content-based classification of the 30 files in `projects/default/skills/`. I read every file. This is a judgment about overlap, scope, and prompt value, not a measurement. The only way to know whether the curated set is better is the fixed-set comparison in Step 1 of the brief; revert if it is worse.

Current state: 30 files, every one `trigger: always`, about 17.3 KB of bodies injected into every generation and analysis prompt. `skills_prompt_block` has no cap, and gate 2 builds every prompt with `skills=""`, so no gate sees this block.

Proposed state: 5 always-on core skills (about 3.4 KB), 18 triggered skills, 7 merged or retired. A hard 8,000-character cap, measured before it is fixed.

## Core (always on, scope both)

These apply to almost every scene. Keep them short; trim anything the model already knows or the canonical context already supplies.

| File | Why core | Action |
|---|---|---|
| `story_contract.md` | Project-wide genre, tone, POV, tense, and hard no's. Highest precedence. | Fill the bracketed `[fill in during setup]` placeholders from the project contract or remove them. They are currently injected literally. |
| `scene_craft.md` | The master scene checklist: goal, conflict, change, POV, sensory detail, hook, closing line. | Absorb the useful lines from `scene_diagnosis.md`: "could it be cut, moved, or merged?" and the filler test. |
| `voice_consistency.md` | Dialogue voice is the most scene-specific failure mode; it uses the character voice contracts. | Trim lines duplicated in `character_management.md`; keep the mechanical checks (sentence length, forbidden words, formality). |
| `character_management.md` | Character voice, arc, motivation, secrets, and physical consistency in one place. | Absorb `character_arc.md`'s agency and flaw questions. |
| `world_consistency.md` | Don't contradict established lore, rules, locations, or terms. | Keep. This is the canon guard. |

Estimated core block: 3,382 bytes of bodies, about 3.5 KB with wrappers. That is roughly an 80% cut before the cap.

## Triggered (active, scope-limited)

These inject only when the context names the craft area. Triggers are comma-separated and matched case-insensitively as substrings. Scope is `write`, `analyze`, or `both`. Priority 3 is highest; it decides order under the cap after the core.

| File | Trigger(s) | Scope | Priority | Why |
|---|---|---|---|---|
| `beats.md` | `beat, beats, beat sheet, outline` | write | 2 | Scene planning and beat structure. |
| `book_bible.md` | `bible, lore, knowledge base, canon` | both | 1 | Building or updating the project bible. |
| `continuity_check.md` | `continuity, timeline, object ownership, character knowledge` | analyze | 3 | Manuscript continuity. Absorb `revision_continuity.md`. |
| `dev_edit.md` | `developmental, dev edit, revision, review` | both | 3 | Developmental edit checklist. Absorb the sensitivity and permissions lines from `editorial_review.md`. |
| `feedback_triage.md` | `feedback, beta, critique` | analyze | 1 | Processing reader or beta feedback. |
| `gaps.md` | `gap, gaps, missing scene, unresolved, payoff, dropped thread` | analyze | 2 | Missing scenes, setups, and payoffs. |
| `hint_ledger.md` | `hint, hints, planted, resolve hint` | write | 1 | App-specific hint mechanics. Only fires when hints are in play. |
| `line_editing.md` | `line edit, line-edit, prose, sentence, rhythm, word choice, copyedit` | both | 3 | Line-level prose checks. |
| `plausibility.md` | `plausib, logic, believable, plot hole, contradiction` | analyze | 3 | Internal logic and believability. |
| `plot_structure.md` | `plot, outline, structure, three-act, subplot, promise` | both | 2 | Plot and structure. Absorb `arc_mapping.md`. |
| `pressure.md` | `pressure, tension, stakes, pacing, escalate, predictable` | both | 3 | Tension, stakes, and escalation. Absorb `conflict_check.md`. |
| `provenance.md` | `provenance, source tag, implied, new element` | both | 1 | Tagging knowledge as notes, implied, or new. |
| `reader_panel.md` | `reader, beta, reaction, first-time reader` | analyze | 1 | Simulated first-time reader. Not evidence. |
| `relationships.md` | `relationship, romance, romantic, dynamic, subtext` | both | 2 | Relationship dynamics and subtext. |
| `research.md` | `research, history, historical, culture, cultural, science, scientific, anachronism` | both | 1 | Factual grounding and accuracy. |
| `story_analysis.md` | `story analysis, manuscript, overall story, spine, plot thread` | analyze | 2 | Whole-story analysis checklist. |
| `theme_craft.md` | `theme, thematic, meaning, motif, subtext` | both | 2 | Theme and motif. |
| `worldbuilding.md` | `worldbuilding, world-building, magic system, culture, faction, location, lore` | write | 2 | Creating new world elements. |

## Merged or retired

Set `active: false`; do not delete. The merged content moves into the target file in the same commit.

| File | Into | Why |
|---|---|---|
| `arc_mapping.md` | `plot_structure.md` | Its rising action, midpoint, and climax checks are a subset of plot structure. |
| `character_arc.md` | `character_management.md` | Duplicate arc checklist; character management already covers voice, arc, motivation, and secrets. |
| `conflict_check.md` | `pressure.md` | `pressure` covers conflict, stakes, and escalation more completely. |
| `editorial_review.md` | `dev_edit.md` | The review umbrella duplicates dev edit and line editing; keep only the sensitivity and permissions lines. |
| `manuscript_organize.md` | none | Folder organization, not prose or analysis craft. Reactivate if the author uses it in chat. |
| `revision_continuity.md` | `continuity_check.md` | Duplicate continuity checklist with a revision angle. |
| `scene_diagnosis.md` | `scene_craft.md` | Subset of the master scene checklist; keep the "cut, move, merge" and filler tests. |

## Loader changes this classification needs

The current loader matches one substring, has no scope, no priority, and no cap. Without these small changes, the classification is theater: triggers that do not fire, and no control over the block.

1. **Comma-separated triggers.** `load_active_skills` splits `trigger` on commas and matches any. This is about three lines plus a test.
2. **Scope.** Read `scope` and skip mismatches. Call sites pass `write` for generation and improve, `analyze` for scene and chapter, and `chat` for chat (mapped to `{analyze, both}`).
3. **Priority and cap.** Sort `always` first, then priority descending, then name. In `build_context_block` (with `skills_prompt_block` kept as a wrapper), add whole items until the cap (start at 8,000); stop at the first item that would exceed it and record it as excluded. Do not truncate a body mid-sentence. Core skills are included first and are not dropped; if core alone exceeds the cap, include it and flag the overage. Active lessons render after core and before triggered skills; `active_lessons=False` renders the skills-only base block for the fixed set.
4. **Manifest instead of new frontmatter.** Keep `name`, `trigger`, and `active` as the only frontmatter keys, so the existing skill editor does not drop the new fields on save. Put `scope` and `priority` in a small JSON manifest outside `projects/`, keyed by filename. Defaults for an unlisted file: `scope: both`, `priority: 1`.
5. **Better trigger context.** Pass the analysis level plus the scene or chapter text, not only `scene_text[:500]`:
   - scene analysis: `level + " " + scene_text` (full scene)
   - chapter analysis: the full chapter text
   - generation: `direction + " " + brief + " " + genre`
   - improve: `improve_dir + " " + text[:500]`
   - chat: unchanged, `"chat " + scene_text[:200]`
   - draft chat: `"chat " + message + " " + text[:500]`

## Rollout

1. Measure the current rendered block with one representative generation context and one analysis context. Record chars and approximate tokens.
2. Apply the classification and the loader changes in one branch. Add tests: core always included, triggered fires on its trigger, scope filters, cap stops at a whole skill, retired skills excluded.
3. Update the hardcoded gate 12 checksum, copy the curated `projects/` to the external backup, and commit the skills and the literal in the same human-approved commit. The file count stays 125; only the bytes change.
4. Review the pre- and post-curation prompt renders and compare the author's reading, not gate pass rates; the fixed set is built from the curated prompt after this review.
5. If the curated set is worse, revert the commit. The old corpus is in git and the gate 12 checksum returns with the revert; re-copy the reverted `projects/` to the external backup, because the backup is outside version control.

## Honest caveats

- I cannot tell which of these rules are actually helping. Most of the bodies are generic writing-course advice the model already knows. The curation's real value is deleting duplicates and keeping project-specific constraints, not retagging.
- `story_contract.md` currently injects unfilled placeholders. That is a concrete defect, not a style issue.
- The trigger vocabulary is a first pass. It needs a firing test: for each triggered skill, one fixture sentence that should fire it and one that should not.
- If you want a leaner corpus, the next candidates to retire are the process skills: `book_bible`, `feedback_triage`, `provenance`, `reader_panel`, and `manuscript_organize`. They are useful in chat, but not in scene generation.
