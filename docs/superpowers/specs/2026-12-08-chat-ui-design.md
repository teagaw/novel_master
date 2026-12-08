# Chat UI redesign — design

**Date:** 2026-12-08
**Status:** proposed

## Intent

Both chat surfaces render each message as a bare 12px div with only a faint
background tint to distinguish author from assistant. In an Arabic RTL
conversation the author cannot tell who said what, and the 200 to 240px log is
too small to read a substantive reply. The Improve modal chat and the Studio
chat must read as one continuous conversation with clear speaker identity.

## Goals

- Clear speaker identity on every message in both surfaces.
- Comfortable reading: larger log, 14px text, 1.6 line height, generous padding.
- Arabic messages lay out RTL with Arabic speaker labels; English stays LTR.
- A typing bubble while the request is pending, so the UI acknowledges the send.
- One shared renderer so modal and Studio cannot drift apart.

## Non-goals

- No new chat surface, drawer, or navigation.
- No change to prompts, endpoints, transport, or stored message shape.
- No new dependencies and no new CSS file.
- No redesign of unrelated UI.

## Constraints

- Everything lives in `index.html`; the repo has no JS test harness.
- Reuse the existing CSS variables in `:root` (`--bg-card`, `--bg-input`,
  `--border`, `--text`, `--text-muted`, `--accent`, `--r-md`, `--sp-*`).
- The document's `dir` is set from the project language, but the modal can hold
  an Arabic draft while the project is English. Speaker labels and message
  direction must therefore be decided per message, not from `document.dir`.
- No `DESIGN.md` or `PRODUCT.md` exists; the existing tokens are the system.

## Approaches

1. **Both surfaces, one renderer** (chosen). `renderChatMessages(logEl, msgs)`
   replaces the loop in `renderChat` and `renderDraftChat`. The two senders keep
   their own state and requests but share rendering, typing indicator, and
   scroll behavior. Both conversations look and behave identically, which
   matters because the modal transcript is copied into Studio on import.
2. **Modal only.** Smaller diff, but Studio chat stays unreadable and the
   conversation changes appearance mid-flow. Rejected.
3. **Dedicated chat drawer.** A full panel with its own header and composer.
   Higher polish, but a new surface and more risk than this problem needs.
   Rejected.

## Design

### Shared renderer

`renderChatMessages(logEl, messages)`:

- Clear `logEl`, then for each message create a row with `display:flex` and
  `justify-content:flex-end` for `role === "user"`, `flex-start` otherwise.
- Set the row's `dir` from the message text: RTL when it contains a character
  in `\\u0600-\\u06ff`, otherwise LTR. This makes the user bubble sit on the
  reading side in both languages.
- Inside the row: a small label above the bubble and the bubble itself.
  Labels: `أنت` / `المساعد` for Arabic, `You` / `AI` otherwise. The user label
  uses `--accent`, the assistant label uses `--text-muted`.
- Bubble: `font-size:14px`, `line-height:1.6`, `padding:10px 12px`,
  `border-radius:var(--r-md)`, max-width 90%, `white-space:pre-wrap`.
  User fill `--bg-input` with `--accent` border; assistant fill `--bg-card`
  with `--border` border.
- Escape all content with `esc` before insertion.
- Scroll to the bottom after rendering.

### Typing indicator

Each sender appends a small assistant row with the assistant label and a
`...` (or `جارٍ الكتابة...` when the message is Arabic) immediately after
sending, and removes it when the response arrives or fails. The indicator is
DOM only and is never added to `draftChatHistory` or to the persisted chat.

### Layout changes

- Modal `#draftChatLog` and Studio `#chatLog`: `max-height:320px`,
  `padding:var(--sp-2)`, `display:flex; flex-direction:column; gap:var(--sp-2)`.
- The existing input and Send button stay where they are.

## Risks

- Chat history already stored with old messages renders through the new
  renderer unchanged, since only presentation changes.
- The per-message direction check is approximate for mixed-language messages;
  it follows the first Arabic character found, which matches the author's
  dominant language in practice.
- Long replies now occupy more vertical space; the log scrolls and the modal
  itself already scrolls.

## Verification

- No JS tests exist. Verify the served page contains the new renderer and
  speaker labels, then have the author click through modal chat, import, and
  Studio chat with both Arabic and English messages.
