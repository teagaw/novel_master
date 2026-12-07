# Draft Analysis Chat Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let the author discuss a pasted draft's analysis inside the Improve modal, then carry that conversation and analysis into Studio chat after import.

**Architecture:** A new prompt builder in `chat.py`, two new routes (`/api/chat_draft`, `/api/seed_chat`), an optional draft-analysis fallback in `/api/chat`, and modal/Studio wiring in `index.html`. Draft chat writes nothing; seeding happens only after import, into the new project.

**Tech Stack:** Python stdlib HTTP server, `httpx` via `llm.py`, vanilla JS in `index.html`, pytest.

**Spec:** `docs/superpowers/specs/2026-12-07-draft-analysis-chat-design.md`

## Global Constraints

- No new dependencies.
- Frozen prompts and the prompt baseline are unchanged; `draft_chat_prompt` is a new function, not one of the five hashed builders.
- `studio.__all__` is frozen. New helpers live in `chat.py` and are called as `chat.<name>`.
- Tests use the `project` fixture; no real API calls.
- Never edit or stage `projects/default/` or `projects/default/usage_log.jsonl`.
- Every route returns JSON errors, never a traceback.

## Review Focus

- Empty or non-dict analysis: chat still works, no `ANALYSIS:` section.
- Oversized text/message/history: capped, never sent whole.
- Arabic question: reply directive is Egyptian Arabic.
- Missing key or provider failure: inline error, modal stays usable.
- Import with no modal chat: no seed call, Studio chat opens normally.

---

### Task 1: Draft chat prompt

**Files:**
- Modify: `chat.py` (add `draft_chat_prompt`, add to `__all__`)
- Test: `test_edge_chat.py`

**Interfaces:**
- Produces: `chat.draft_chat_prompt(draft: str, analysis: dict, history: list, message: str) -> list[dict]`

- [ ] **Step 1: Write the failing tests**

```python
def test_draft_chat_prompt_includes_draft_and_analysis():
    msgs = chat.draft_chat_prompt(
        "Mira hides the writ.", {"overall_rating": 5, "improvement_plan": "Tighten act two."},
        [], "Why is pacing low?")
    system, last = msgs[0]["content"], msgs[-1]["content"]
    assert "Mira hides the writ." in system
    assert "Tighten act two." in system
    assert last == "Why is pacing low?"


def test_draft_chat_prompt_arabic_message_directive():
    msgs = chat.draft_chat_prompt("نص", {}, [], "لماذا التقييم منخفض؟")
    assert "Egyptian Arabic" in msgs[0]["content"]


def test_draft_chat_prompt_filters_history_and_omits_empty_analysis():
    msgs = chat.draft_chat_prompt(
        "Draft", {}, [{"role": "system", "content": "no"},
                      {"role": "user", "content": "hi"},
                      {"role": "assistant", "content": 3},
                      "bad"], "more")
    assert [m["role"] for m in msgs] == ["system", "user", "user"]
    assert "ANALYSIS" not in msgs[0]["content"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_chat.py -k draft_chat_prompt`
Expected: FAIL with `AttributeError: module 'chat' has no attribute 'draft_chat_prompt'`.

- [ ] **Step 3: Implement `draft_chat_prompt` in `chat.py`**

System message: candid co-writer instructions, reply-language directive from
`_detect_language(message)` (`"Egyptian Arabic"` when `ar-eg`, else `"English"`),
`ANALYSIS:` JSON slice `[:4000]` only when `analysis` is a non-empty dict, and
`DRAFT:` slice `[:12000]`. Append sanitized history (last 10, roles
`user`/`assistant`, string content, `[:4000]` each), then the message. Add
`"draft_chat_prompt"` to `__all__`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest -q -p no:cov test_edge_chat.py -k draft_chat_prompt`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add chat.py test_edge_chat.py
git commit -m "Add the draft analysis chat prompt"
```

---

### Task 2: `/api/chat_draft`

**Files:**
- Modify: `web_ui.py` (route before `/api/chat`)
- Test: `test_edge_web.py`

**Interfaces:**
- Consumes: `chat.draft_chat_prompt`, `llm.llm_call`
- Produces: `POST /api/chat_draft` → `{reply}` or `{error}`

- [ ] **Step 1: Write the failing tests**

```python
def test_chat_draft_requires_text_and_message(project, monkeypatch):
    h, _ = _post(monkeypatch, "/api/chat_draft", body={"text": "", "message": "hi"})
    assert h.status == 400
    h, _ = _post(monkeypatch, "/api/chat_draft", body={"text": "t", "message": "  "})
    assert h.status == 400
    h, _ = _post(monkeypatch, "/api/chat_draft", body={"text": "t", "message": "x" * 4001})
    assert h.status == 400


def test_chat_draft_sanitizes_history_and_returns_reply(project, monkeypatch):
    seen = {}

    def fake_prompt(draft, analysis, history, message):
        seen.update(draft=draft, analysis=analysis, history=history, message=message)
        return []

    monkeypatch.setattr(chat, "draft_chat_prompt", fake_prompt)
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: "Reply")
    h, data = _post(monkeypatch, "/api/chat_draft", body={
        "text": "D" * 30000, "analysis": {"overall_rating": 5}, "message": "why?",
        "history": [{"role": "user", "content": "hi"},
                    {"role": "system", "content": "no"},
                    {"role": "assistant", "content": 3}, "bad"]})
    assert h.status == 200 and data == {"reply": "Reply"}
    assert len(seen["draft"]) == 20000
    assert seen["history"] == [{"role": "user", "content": "hi"}]
    assert seen["analysis"] == {"overall_rating": 5}
    _post(monkeypatch, "/api/chat_draft",
          body={"text": "t", "analysis": "nope", "message": "why?"})
    assert seen["analysis"] == {}


def test_chat_draft_llm_error_returns_500(project, monkeypatch):
    monkeypatch.setattr(chat, "draft_chat_prompt", lambda *a: [])
    monkeypatch.setattr(web_ui.llm, "llm_call",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no keys")))
    h, data = _post(monkeypatch, "/api/chat_draft", body={"text": "t", "message": "hi"})
    assert h.status == 500 and data == {"error": "no keys"}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_web.py -k chat_draft`
Expected: FAIL, route returns 404/unknown.

- [ ] **Step 3: Implement the route in `web_ui.py`**

Validate per the spec: text/message non-empty strings, message `<= 4000`
(400 `message too long`), text `[:20000]`, non-dict analysis → `{}`, history
sanitized to the last 10 valid turns with content `[:4000]`. Call
`llm.llm_call(core.CONFIG["auditor_model"], msgs,
core.CONFIG.get("max_tokens_analysis", 1500), 0.7)`. Return `{reply}`; wrap the
call in `try/except` returning 500 JSON.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest -q -p no:cov test_edge_web.py -k chat_draft`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add web_ui.py test_edge_web.py
git commit -m "Add the draft analysis chat endpoint"
```

---

### Task 3: `/api/seed_chat`

**Files:**
- Modify: `web_ui.py`
- Test: `test_edge_web.py`

**Interfaces:**
- Consumes: `chat.append_chat(scene, messages)`
- Produces: `POST /api/seed_chat` → `{ok: true, count}` or `{error}`

- [ ] **Step 1: Write the failing tests**

```python
def test_seed_chat_rejects_bad_input(project, monkeypatch):
    h, _ = _post(monkeypatch, "/api/seed_chat", body={"scene": 0, "messages": [{"role": "user", "content": "x"}]})
    assert h.status == 400
    h, _ = _post(monkeypatch, "/api/seed_chat", body={"scene": 1, "messages": [{"role": "system", "content": "x"}]})
    assert h.status == 400


def test_seed_chat_appends_sanitized_messages(project, monkeypatch):
    h, data = _post(monkeypatch, "/api/seed_chat", body={
        "scene": 1, "messages": [
            {"role": "user", "content": "hi", "ts": "x", "actions": [{"bad": 1}]},
            {"role": "system", "content": "no"},
            {"role": "assistant", "content": 3},
            {"role": "assistant", "content": "hello"}]})
    assert h.status == 200 and data == {"ok": True, "count": 2}
    log = chat.load_chat(1)
    assert [m["role"] for m in log] == ["user", "assistant"]
    assert log[0]["content"] == "hi" and log[0]["actions"] == []
    assert log[0]["ts"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_web.py -k seed_chat`
Expected: FAIL, route unknown.

- [ ] **Step 3: Implement the route in `web_ui.py`**

Validate `scene` int `>= 1` and `messages` a non-empty list; keep at most 20
valid entries; build `{ts: now UTC ISO, role, content[:4000], actions: []}`;
call `chat.append_chat`; return `{ok: True, count}`. 400 when nothing valid
remains.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest -q -p no:cov test_edge_web.py -k seed_chat`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add web_ui.py test_edge_web.py
git commit -m "Add the chat seeding endpoint"
```

---

### Task 4: Draft analysis in Studio chat

**Files:**
- Modify: `web_ui.py` (`/api/chat`)
- Test: `test_edge_web.py`

**Interfaces:**
- Consumes: optional `analysis` dict in the `/api/chat` body
- Produces: `ctx["analysis"]` / `ctx["plan"]` fallback when the scene has none

- [ ] **Step 1: Write the failing tests**

```python
def test_chat_uses_draft_analysis_when_scene_has_none(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(studio, "chat_context",
                        lambda *a: {"language": "en", "analysis": None, "analysis_run": 0, "plan": ""})
    monkeypatch.setattr(studio, "load_chat", lambda s: [])
    monkeypatch.setattr(studio, "chat_prompt",
                        lambda ctx, h, m: seen.update(analysis=ctx["analysis"], plan=ctx["plan"]) or [])
    monkeypatch.setattr(studio, "split_chat_reply", lambda raw: ("reply", []))
    monkeypatch.setattr(studio, "append_chat", lambda *a: None)
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: "raw")
    h, _ = _post(monkeypatch, "/api/chat", body={
        "scene": 1, "message": "hi",
        "analysis": {"overall_rating": 5, "improvement_plan": "Tighten"}})
    assert h.status == 200
    assert seen["analysis"]["overall_rating"] == 5
    assert seen["plan"] == "Tighten"


def test_chat_scene_analysis_wins_over_draft_analysis(project, monkeypatch):
    seen = {}
    monkeypatch.setattr(studio, "chat_context",
                        lambda *a: {"language": "en", "analysis": {"overall_rating": 9},
                                    "analysis_run": 0, "plan": "Scene plan"})
    monkeypatch.setattr(studio, "load_chat", lambda s: [])
    monkeypatch.setattr(studio, "chat_prompt",
                        lambda ctx, h, m: seen.update(analysis=ctx["analysis"]) or [])
    monkeypatch.setattr(studio, "split_chat_reply", lambda raw: ("reply", []))
    monkeypatch.setattr(studio, "append_chat", lambda *a: None)
    monkeypatch.setattr(web_ui.llm, "llm_call", lambda *a, **k: "raw")
    _post(monkeypatch, "/api/chat", body={
        "scene": 1, "message": "hi", "analysis": {"overall_rating": 5}})
    assert seen["analysis"]["overall_rating"] == 9
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_web.py -k "draft_analysis or scene_analysis_wins"`
Expected: FAIL, draft analysis missing or `KeyError`.

- [ ] **Step 3: Implement the fallback**

After `ctx = studio.chat_context(...)` in `/api/chat`: if `body["analysis"]` is a
dict and `ctx.get("analysis")` is falsy, set `ctx["analysis"]` to it and, when
`ctx.get("plan")` is empty, set `ctx["plan"]` to its string
`improvement_plan` (else `""`).

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest -q -p no:cov test_edge_web.py -k "draft_analysis or scene_analysis_wins"`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add web_ui.py test_edge_web.py
git commit -m "Use the draft analysis in Studio chat"
```

---

### Task 5: Modal chat and carry-over

**Files:**
- Modify: `index.html` (results step markup, Improve modal JS, Studio chat JS, import completion)

**Interfaces:**
- Consumes: `/api/chat_draft`, `/api/seed_chat`, `/api/chat` `analysis` field
- Produces: modal chat UI; transcript + analysis carried into the imported project

- [ ] **Step 1: Add the modal chat markup**

Inside `#improveStep2`, after `#analysisResults`: a `#draftChatLog` div, an
`#draftChatInput` text input (Enter sends), and a `#draftChatBtn` Send button.

- [ ] **Step 2: Add the modal chat JS**

`lastDraftAnalysis`, `draftChatHistory`, `resetDraftChat()`, `renderDraftChat()`
(escape with `esc`), `sendDraftChat()` posting `{text, analysis, message,
history}` and appending the reply or an inline error. Call `resetDraftChat()`
from `openImproveModal()`, and after a successful `analyzeDraft()` reset then
store `lastDraftAnalysis = d`.

- [ ] **Step 3: Carry the discussion into Studio**

In `startImprovement()` after `switch_project`: store
`sessionStorage["draftAnalysis:" + id.name]`, POST `/api/seed_chat` with
`{scene: 1, messages: draftChatHistory}` only when the history is non-empty,
then after `loadStatus()` call `viewScene(1)`, show `#chatLog`, and focus
`#chatInput`. Wrap the carry-over in `try/except` so import still succeeds.

- [ ] **Step 4: Send the stored analysis with Studio chat**

Track the current project name in `loadStatus()`; in `sendChat()` include
`analysis` parsed from `sessionStorage["draftAnalysis:" + currentProjectName]`
when present, guarding `JSON.parse` with `try/except`.

- [ ] **Step 5: Verify the page serves the new wiring**

Run: `python web_ui.py` (stop any instance first), then
`Invoke-WebRequest http://127.0.0.1:8765/` and confirm the response contains
`chat_draft`, `seed_chat`, `draftChatLog`, and `draftAnalysis:`. Stop the server.
Expected: all four strings present.

- [ ] **Step 6: Commit**

```bash
git add index.html
git commit -m "Discuss the draft analysis in the Improve modal"
```

---

### Task 6: Full verification

**Files:** none.

- [ ] **Step 1: Run the full suite**

Run: `python -m pytest -q -p no:cov`
Expected: all pass (currently 681 passed, 1 deselected; new tests add to the count).

- [ ] **Step 2: Run the gates**

Run: `python refactor_snapshots/prompt_snapshot.py`
Expected: baseline matches.

Run: `python refactor_snapshots/gates_phase2.py`
Expected: `FAILED GATES: none`.

Run: `python refactor_snapshots/check_facade.py`
Expected: `FAILED: none`.

Run: `python refactor_snapshots/replay_entry_points.py`
Expected: `GATE 20 PASS`.

Run: `$mods = (Get-ChildItem -Path . -Filter *.py | Where-Object { $_.Name -notlike 'test_*' } | ForEach-Object { $_.Name }); python refactor_snapshots/check_headers.py $mods`
Expected: imports and headers clean.

- [ ] **Step 3: Restore frozen data if a live check touched it**

If a live check ran against `projects/default/`, restore
`projects/default/usage_log.jsonl` and `projects/default/kb/characters/state.json`
from `C:\Users\QQQ\Desktop\JUST MONEY-backups\pre-refactor\projects\default\`,
then re-run `gates_phase2.py` and confirm gate 12 passes.

- [ ] **Step 4: Commit any remaining changes**

```bash
git status --short
```
Expected: only the CRLF-only `projects/default/usage_log.jsonl` diff and
untracked artifacts.
