# Anchored concept: Novel Studio learning loop

## Goal

Make Novel Studio better at two things:

1. **Writing**: scenes that are more specific, more immersive, and more likely to hold a reader.
2. **Analysis**: scene, chapter, and novel analysis that recognizes patterns, cites evidence, explains what weakens or strengthens the text, and proposes concrete improvements or new directions.

"Better" is judged by the author on a fixed, blind test set. It is not judged by the model's own scores or by gate pass rates.

## Existing seams

- `skills.py` loads per-project markdown skills with `trigger` and `active` metadata. `skills_prompt_block()` injects the active skills into prompts.
- `generation.showrunner_prompt()` already accepts `feedback`, `feedback_constraints` (reader ratings), `skills_block`, `writing_directives`, and `chat_notes`.
- `analysis.analysis_prompt()` already accepts a `skills_block`, asks for strengths that quote the source, weaknesses with severity, and a concrete improvement plan. `deterministic_analysis_metrics()` computes word, sentence, dialogue, and character-mention metrics.
- `extensions.json` holds frozen analysis dimensions and improve options; gate 2 pins its SHA-256.
- `refactor_snapshots/prompt_snapshot.py` pins the analysis prompt hash.
- `projects/default/kb/skills/` is the per-project skill directory; adding a markdown file registers a skill.

## Proposed loop

1. **Capture signal**: author edits and corrections to scenes, accept/reject decisions, author ratings, reader ratings, analysis findings, and accepted improvement plans.
2. **Distill**: periodically turn that signal into a small set of versioned, author-approved craft lessons (markdown skill files) plus a structured analysis pattern taxonomy. Candidate patterns: promise/payoff, tension curve, causality, point of view, character agency, pacing, sensory specificity, reader questions, and scene/sequel structure.
3. **Retrieve**: select relevant lessons for each writing or analysis call using the existing tag/trigger matching. No new dependency.
4. **Gate**: evaluate every prompt, skill, or taxonomy change on a fixed blind test set (a few scenes, one chapter, one full-novel analysis) plus the existing gate suite. Compare candidate against current and keep only measured improvements.
5. **Analyze**: reports separate observed evidence from inference, quote exact text, classify patterns, and output ranked strengths, weaknesses, and a concrete revision or creation plan.

## Constraints

- Prompts are frozen outside a human-approved baseline commit.
- `extensions.json` is pinned by gate 2.
- The three files named in `REFACTOR_NOTES.md` are frozen.
- No new dependencies. `requirements.txt` is `httpx`, `python-dotenv`, `pytest`.
- Local-first; free-tier models rotate.
- Gate runs must not listen on port 8765.
- Out of scope initially: fine-tuning, a vector database or embeddings, and third-party novel corpora unless the author supplies them or the licensing is clear.

## Open decisions to pressure-test

- What exactly gets stored and versioned, and where.
- How lessons are distilled without prompt bloat or overfitting to one project.
- How the test set stays fixed, blind, and small enough to rate by hand.
- How to prevent the analysis from learning to game its own rubric.
- Whether the learning machinery belongs in project data, code, or a separate tool.
- How to roll back a lesson or prompt change that fails the gate.
