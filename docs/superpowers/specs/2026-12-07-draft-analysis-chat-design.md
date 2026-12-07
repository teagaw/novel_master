# Draft Analysis Chat — design

**Date:** 2026-12-07
**Status:** approved

## Intent

After "Analyze Draft" shows scores for a pasted draft, the author wants to discuss
the analysis with the AI before deciding to import. Today the Improve modal's
results step offers only Cancel and Start Improvement; chat exists only in Studio,
tied to a saved scene.

The same discussion should continue after import: the modal conversation is copied
into the new project's scene 1 chat, and the draft analysis remains available as
chat context until scene 1 has an analysis of its own.

## Goals

- Chat about the pasted draft and its analysis inside the Analysis Results step.
- On import, carry the modal transcript into scene 1 and open Studio chat.
- Let Studio chat use the draft analysis when the scene has none.
- Keep scene analysis authoritative when both exist.
- Persist the carried transcript with the project; keep the modal-only chat ephemeral.

## Non-goals

- No project-level chat surface.
- No persistence of the pre-import chat before import.
- No changes to scene chat prompts, the frozen prompt baseline, or `studio.__all__`.
- No new dependencies.
- No writes to project data before the author clicks Start Improvement.

## Approaches considered

1. **Reuse `/api/chat` with a temporary scene** — rejected: writes and deletes
   project data and pulls unrelated canon into a draft discussion.
2. **Import first, then chat** — rejected alone: loses the analysis moment and
   forces an import before any discussion.
3. **New draft-chat endpoint + modal UI, plus transcript carry-over on import**
   — chosen. Isolated from scene chat, no project writes pre-import, and the
   discussion survives into the project.

## Design

### Prompt

`chat.draft_chat_prompt(draft, analysis, history, message) -> list`

- System message: candid co-writer; explain scores, cite the draft, propose
  concrete revisions, do not rewrite wholesale unless asked; reply in the
  author's language (Egyptian Arabic when the message is Arabic, else English).
- Includes `ANALYSIS:` (compact JSON, max 4000 chars) when the analysis dict is
  non-empty, and `DRAFT:` (max 12000 chars).
- History: last 10 turns, roles `user`/`assistant`, string content only, each
  capped at 4000 chars.
- Final message is the author's question.

### Endpoints

`POST /api/chat_draft` — body `{text, analysis, message, history}`.

- 400 when text or message is missing/blank; 400 when message exceeds 4000 chars.
- Text capped at 20000 chars; non-dict analysis becomes `{}`; history sanitized
  as above.
- Calls `llm.llm_call(core.CONFIG["auditor_model"], msgs,
  core.CONFIG.get("max_tokens_analysis", 1500), 0.7)`.
- Returns `{reply}`; any failure returns 500 JSON `{error}`.
- Writes nothing.

`POST /api/seed_chat` — body `{scene, messages}`.

- 400 for scene < 1 or an empty/invalid message list.
- Keeps at most 20 valid `user`/`assistant` messages with string content.
- Appends `{ts, role, content, actions: []}` entries via `chat.append_chat`.
- Returns `{ok: true, count}`.

`POST /api/chat` — optional `analysis` dict.

- Used only when the scene context has no analysis; then it also fills `plan`
  from `analysis["improvement_plan"]` when the plan is empty.
- A scene's own analysis always wins.

### Frontend

- Analysis Results step gains a chat log, input, and Send button.
- `lastDraftAnalysis` and `draftChatHistory` live in page memory; both reset
  when the modal opens and after each successful analysis.
- After import and project switch: store the analysis under
  `sessionStorage["draftAnalysis:<project>"]`, seed scene 1 with the transcript
  (only when non-empty), open Studio at scene 1, show the chat panel, focus input.
- `sendChat` sends the stored draft analysis for the current project.
- Endpoint errors render inline in the chat log, including the missing-key message.

## Risks and limits

- The carried analysis is a snapshot; later scene analysis takes precedence.
- SessionStorage is per tab; a new tab falls back to normal scene chat.
- The transcript is copied once; no ongoing sync between modal and Studio.
- The pre-import chat is lost if the author closes the modal without importing.
