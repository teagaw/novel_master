# Unfinished Audit Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the six audit gaps and the verification/docs gaps: improve-accept audit loss, unaudited added/imported scenes, one-way chat, write-only usage log, CLI check parity, dead exports, `web_ui.main` coverage, and stale dependency docs.

**Architecture:** One shared audit applier in `generation.py` writes events, rebuilds state, and applies canon extras. `add_scene`, `import_novel`, and the accept-improvement route call it; generation keeps its current incremental path. Chat gains a recent-notes helper that feeds `showrunner_prompt` through a new optional block, and chat context gains event-log fact support. New prompt blocks are omitted when empty so gate 2 hashes stay unchanged.

**Tech Stack:** Python 3 stdlib, `http.server`, vanilla JS in `index.html`, pytest.

**Spec:** Conversation audit of 2026-12-07 (the six gaps and verification gaps), reproduced in Review Focus.

## Global Constraints

- No new dependencies. `requirements.txt` stays `httpx`, `python-dotenv`, `pytest`.
- Prompts are frozen: any new block must be absent when its input is empty, so `refactor_snapshots/prompt_snapshot.py` hashes stay identical.
- `studio.__all__` is frozen by gate 15 (`shim_surface.json`). Do not add or remove façade names.
- Never stage or edit the frozen `projects/default/` files.
- Run every command from the repository root. Full suite: `python -m pytest -q -p no:cov`.
- Run all gates after the final task: prompt snapshot, `gates_phase2.py`, `check_facade.py`, `replay_entry_points.py`, `check_headers.py`.
- Keep `usage_log.jsonl`, `.coverage`, and `.opencode/` unstaged.

## Review Focus

- **Import runtime:** auditing every imported scene is one auditor call per scene; a long draft takes minutes. Test with a fake LLM, not real latency. Approved 2026-12-07: audit every scene; the UI warns that import takes longer.
- **Accept replacement:** accepting an improved scene nullifies that scene's old events before appending new ones, then rebuilds state. A non-empty audit that omits old facts will erase them. `None` and `{}` must fall back to plain save so an auditor failure never wipes canon.
- **Chat notes source:** generation uses the previous scene's chat, improve uses the current scene's chat. Notes from other scenes are intentionally ignored; test the boundary scene 1.
- **Fact support cost:** chat scans the event log for up to three character names per request. Large logs cost reads, not LLM calls; test empty and populated logs.
- **Usage parsing:** malformed lines and missing numeric fields must not crash the endpoint; test both.
- **Prompt baseline:** every new block must be byte-identical when empty; gate 2 is the proof.

---

### Task 1: Shared audit applier

**Files:**
- Modify: `generation.py`
- Test: `test_edge_generation.py`

**Interfaces:**
- Produces: `apply_scene_audit(n: int, audit: dict | None, replace: bool = False) -> dict` — appends audit events, rebuilds state from the event log, writes `state`, applies canon extras, returns the rebuilt state.
- Consumes: `append_event`, `apply_proposals`, `next_event_id` (from `events`), `apply_audit_extras` (from `canon`), `rebuild_state_from_events` (already imported from `state`), `atomic_write`, `kb_path`.
- `replace=True` reads the log once, collects every non-retcon event of scene `n`, and passes `{"op": "nullify", "target_event_id": id, "scene": n}` proposals to `apply_proposals` — no new retcon writer.

- [ ] **Step 1: Write failing tests**

```python
def test_apply_scene_audit_appends_events_and_rebuilds_state(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    audit = {"events": [{"type": "action", "summary": "Ada finds a key",
                         "state_updates": {"c1": {"inventory_add": ["key"]}}}]}
    state = generation.apply_scene_audit(1, audit)
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert log[0]["scene"] == 1
    assert log[0]["state_updates"]["c1"]["inventory_add"] == ["key"]
    assert state["c1"]["inventory"] == ["key"]


def test_apply_scene_audit_replace_nullifies_old_events(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    events.append_event({"event_id": 1, "scene": 1, "type": "action", "summary": "old",
                         "state_updates": {"c1": {"inventory_add": ["old"]}}})
    state = generation.apply_scene_audit(
        1, {"events": [{"type": "action", "summary": "new",
                        "state_updates": {"c1": {"inventory_add": ["new"]}}}]}, replace=True)
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(e["type"] == "retcon" and e["nullifies_event_id"] == 1 for e in log)
    assert "old" not in state["c1"]["inventory"]
    assert "new" in state["c1"]["inventory"]


def test_apply_scene_audit_scene_level_updates_survive_rebuild(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    state = generation.apply_scene_audit(1, {"state_updates": {"c1": {"location": "tower"}}})
    assert state["c1"]["location"] == "tower"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_generation.py::test_apply_scene_audit_appends_events_and_rebuilds_state test_edge_generation.py::test_apply_scene_audit_replace_nullifies_old_events test_edge_generation.py::test_apply_scene_audit_scene_level_updates_survive_rebuild`
Expected: FAIL with `AttributeError: module 'generation' has no attribute 'apply_scene_audit'`.

- [ ] **Step 3: Implement**

In `generation.py`, add `from datetime import datetime, timezone`, `from canon import apply_audit_extras`, and extend the events import with `append_event, apply_proposals, next_event_id`. Add `apply_scene_audit`; add `"apply_scene_audit"` to `__all__`.

Rules: copy the record shape from `web_ui.generate_one_stream` lines 98-106 — `{"event_id": next_event_id(), "scene": n, "ts": now, **ev}`, then `state_updates` = the event's own dict, else the audit's scene-level dict, else `{}`. If scene-level updates exist and no event carries them, append one synthetic `type: "state"` event so rebuild keeps them. Call `apply_audit_extras(audit)` only for a non-empty dict. Rebuild with `rebuild_state_from_events()` and always write `state`.

- [ ] **Step 4: Run tests to verify they pass**

Run the same three tests plus `python -m pytest -q -p no:cov test_edge_generation.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add generation.py test_edge_generation.py
git commit -m "Add shared scene audit applier"
```

---

### Task 2: Accept improvement applies its audit

**Files:**
- Modify: `web_ui.py`, `index.html`
- Test: `test_edge_web.py`

**Interfaces:**
- Consumes: `generation.apply_scene_audit(scene, audit, replace=True)`.
- `/api/save_scene` accepts optional `audit: dict`; a non-empty dict applies replacement canon and updates meta (`hash`, `status: "accepted"`, audit fields, clears `analysis` and `analysis_signature`). `None`, `{}`, or absent keeps the current dirty-save behavior.
- `index.html` stores `window._improvedAudit = d.audit || null` in `showImproveBanner`, sends it in `acceptImproved`, and clears it on accept/reject.

- [ ] **Step 1: Write failing route test**

```python
import events  # add to test_edge_web.py imports

def test_save_scene_with_audit_replaces_events_and_meta(project, monkeypatch):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    (project / "scenes" / "scene_01.md").write_text("old", encoding="utf-8")
    (project / "scenes" / "scene_01_meta.json").write_text(json.dumps(
        {"scene": 1, "hash": "old", "status": "accepted", "events": [], "analysis": {"overall_rating": 5}}),
        encoding="utf-8")
    events.append_event({"event_id": 1, "scene": 1, "type": "action", "summary": "old",
                         "state_updates": {"c1": {"inventory_add": ["old"]}}})
    h, data = _post(monkeypatch, "/api/save_scene", body={
        "scene": 1, "text": "new",
        "audit": {"events": [{"type": "action", "summary": "new",
                              "state_updates": {"c1": {"inventory_add": ["new"]}}}]}})
    assert h.status == 200 and data["ok"] is True
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "accepted" and "analysis" not in meta
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(e["type"] == "retcon" and e["nullifies_event_id"] == 1 for e in log)


def test_save_scene_rejects_non_dict_audit(project, monkeypatch):
    (project / "scenes" / "scene_01.md").write_text("old", encoding="utf-8")
    h, data = _post(monkeypatch, "/api/save_scene", body={"scene": 1, "text": "new", "audit": "x"})
    assert h.status == 400
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_web.py::test_save_scene_with_audit_replaces_events_and_meta test_edge_web.py::test_save_scene_rejects_non_dict_audit`
Expected: FAIL — the route ignores `audit` (200 but old meta/log) and accepts the string.

- [ ] **Step 3: Implement**

`web_ui.py`: import `apply_scene_audit` from `generation`; validate `audit` is `None` or `dict`; after writing text, if `audit` is a non-empty dict call the applier with `replace=True`, update meta, and return `dirty: False`; otherwise keep `studio.detect_edit(scene)`.

`index.html`: set/clear `_improvedAudit` in `showImproveBanner`, `acceptImproved`, and `rejectImproved`.

- [ ] **Step 4: Run tests**

Run: `python -m pytest -q -p no:cov test_edge_web.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add web_ui.py index.html test_edge_web.py
git commit -m "Apply improvement audit on accept"
```

---

### Task 3: Audit added scenes

**Files:**
- Modify: `generation.py`
- Test: `test_edge_generation.py`

**Interfaces:**
- `add_scene` runs the auditor on the final text (improved or raw), calls `apply_scene_audit(n, audit)`, writes audit fields into meta, and returns `"audit": audit`.
- Auditor failure is non-fatal: scene still saves with empty audit fields.

- [ ] **Step 1: Write failing tests**

```python
def test_add_scene_audits_final_text(project, monkeypatch):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    monkeypatch.setattr(generation.llm, "llm_call",
                        lambda *a, **k: json.dumps({"events": [{"type": "action", "summary": "Ada arrives",
                                                                 "state_updates": {"c1": {"location": "gate"}}}]}))
    result = generation.add_scene("Prose.")
    assert result["audit"]["events"][0]["summary"] == "Ada arrives"
    meta = json.loads((project / "scenes" / "scene_01_meta.json").read_text(encoding="utf-8"))
    assert meta["events"][0]["summary"] == "Ada arrives"


def test_add_scene_auditor_failure_is_non_fatal(project, monkeypatch):
    monkeypatch.setattr(generation.llm, "llm_call", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    result = generation.add_scene("Prose.")
    assert result["ok"] is True and result["audit"] is None
```

Update existing add-scene tests: `test_add_scene_plain` must patch `generation.llm.llm_call` to return `{"events": []}` and expect `{"ok": True, "scene": 1, "text": "Prose.", "choices": [], "audit": None}`. Improve fakes return prose when `json_mode` is falsy and audit JSON when `json_mode=True`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_generation.py -k add_scene`
Expected: FAIL — no audit key, no event log, and plain tests attempt a real LLM call.

- [ ] **Step 3: Implement**

After the improve/raw branch resolves `text`, load `chars` (secrets stripped) and `language` if not already loaded, call `auditor_prompt(text, chars, language)` with `scene_ref=n, json_mode=True`, parse with `parse_json_robust`, catch broad exceptions with `core.log_failure`, call `apply_scene_audit`, and build meta from the audit.

- [ ] **Step 4: Run tests**

Run: `python -m pytest -q -p no:cov test_edge_generation.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add generation.py test_edge_generation.py
git commit -m "Audit added scenes"
```

---

### Task 4: Audit imported scenes

**Files:**
- Modify: `import_pipeline.py`, `index.html`
- Test: `test_edge_import_pipeline.py`

**Interfaces:**
- `import_novel` calls the auditor per scene, applies `apply_scene_audit(i, audit)`, and writes audit fields into that scene's meta.
- Auditor failure is non-fatal; the scene still imports with empty audit fields.
- The import loading text says canon extraction may take a while.

- [ ] **Step 1: Update the test harness and write failing tests**

Extend `_patch_import` so `fake_kb` maps `scenes` → `project/scenes`, `lore` → `project/lore.md`, and every other key → `project/<key>`; patch `import_pipeline.llm.llm_call` to return `{"events": []}` by default.

```python
def test_import_audits_each_scene(project, monkeypatch):
    _patch_import(monkeypatch, project)
    monkeypatch.setattr(import_pipeline.llm, "llm_call",
                        lambda *a, **k: json.dumps({"events": [{"type": "action", "summary": "S"}]}))
    import_pipeline.import_novel("First.\n\n---\n\nSecond.")
    log = [json.loads(l) for l in (core.kb_path("events") / "event_log.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [e["scene"] for e in log] == [1, 2]
    for n in (1, 2):
        meta = json.loads((project / "scenes" / f"scene_{n:02d}_meta.json").read_text(encoding="utf-8"))
        assert meta["events"][0]["summary"] == "S"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_import_pipeline.py -k import`
Expected: FAIL — no event log, meta events empty.

- [ ] **Step 3: Implement**

Import `apply_scene_audit` from `generation`. In the import loop, after writing the scene, call `studio.auditor_prompt(scene_text, [], language)`, then `llm.llm_call(core.CONFIG["auditor_model"], msgs, core.CONFIG["max_tokens_auditor"], 0.2, scene_ref=i, json_mode=True)`, parse with `core.parse_json_robust`, catch broad exceptions with `studio.log_failure`, apply the audit, then write meta with `characters_present`, `location`, and `events` from the audit. Update the import loading/alert text in `index.html` to mention canon extraction.

- [ ] **Step 4: Run tests**

Run: `python -m pytest -q -p no:cov test_edge_import_pipeline.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add import_pipeline.py index.html test_edge_import_pipeline.py
git commit -m "Audit imported scenes"
```

---

### Task 5: Chat notes feed generation; remove dead markers; use `_detect_language`

**Files:**
- Modify: `chat.py`, `generation.py`, `web_ui.py`, `cli.py`, `import_pipeline.py`
- Test: `test_edge_chat.py`, `test_edge_generation.py`, `test_edge_cli.py`, `test_edge_web.py`, `test_edge_import_pipeline.py`

**Interfaces:**
- Produces: `chat.recent_chat_notes(scene: int, limit: int = 6, max_chars: int = 1500) -> str` — formatted `Author:`/`Assistant:` lines from the last messages, or `""`.
- `showrunner_prompt(..., chat_notes: str = "")` adds an `AUTHOR CHAT NOTES` block only when non-empty.
- `add_scene(..., chat_notes: str = "")` forwards it.
- Generation paths: web/CLI use scene `n - 1` (empty for scene 1), improve uses scene `n`, add uses the caller-supplied previous-scene notes.
- `chat_context` no longer reads `chat_markers`; `chat_prompt` no longer emits a markers note.
- `_detect_language` is used by `chat_context` and by the web chat route for the user message.

- [ ] **Step 1: Write failing tests**

```python
def test_recent_chat_notes_formats_and_limits(project):
    chat.append_chat(1, [{"role": "user", "content": "Keep it tense"},
                         {"role": "assistant", "content": "Agreed"}])
    notes = chat.recent_chat_notes(1)
    assert "Author: Keep it tense" in notes and "Assistant: Agreed" in notes


def test_recent_chat_notes_empty(project):
    assert chat.recent_chat_notes(1) == ""


def test_showrunner_prompt_includes_chat_notes():
    msgs = generation.showrunner_prompt("", [], {}, "", "go", chat_notes="Keep it tense")
    assert "AUTHOR CHAT NOTES" in msgs[0]["content"] and "Keep it tense" in msgs[0]["content"]


def test_showrunner_prompt_omits_empty_chat_notes():
    msgs = generation.showrunner_prompt("", [], {}, "", "go")
    assert "AUTHOR CHAT NOTES" not in msgs[0]["content"]
```

Also add one wiring test per path: web generation captures `chat_notes == "NOTE"` when `chat.recent_chat_notes(previous)` is patched; CLI prompt contains "NOTE"; improve prompt contains "NOTE"; add_scene route forwards it.

Update marker tests: delete `markers` assertions and the non-list markers test; add `assert "markers" not in chat.chat_context(1)`.

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_chat.py test_edge_generation.py test_edge_cli.py test_edge_web.py test_edge_import_pipeline.py -k "chat_notes or markers or detect_language"`
Expected: FAIL — missing helper/parameter and markers still present.

- [ ] **Step 3: Implement**

Add the helper and exports; add the prompt parameter and conditional block; wire the four callers; delete the markers read/key/note; replace the inline Arabic check in `chat_context` with `_detect_language`; override `ctx["language"]` in the web chat route when the user message is Arabic. Import `chat` in `web_ui`, `cli`, and `import_pipeline`.

- [ ] **Step 4: Run tests**

Run: `python -m pytest -q -p no:cov test_edge_chat.py test_edge_generation.py test_edge_cli.py test_edge_web.py test_edge_import_pipeline.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add chat.py generation.py web_ui.py cli.py import_pipeline.py test_edge_chat.py test_edge_generation.py test_edge_cli.py test_edge_web.py test_edge_import_pipeline.py
git commit -m "Feed chat notes into generation"
```

---

### Task 6: Wire fact support into chat

**Files:**
- Modify: `chat.py`
- Test: `test_edge_chat.py`

**Interfaces:**
- `chat_context` adds `"fact_support": list[dict]` for up to three character names, using `events.find_fact_support`.
- `chat_prompt` adds a `FACT SUPPORT` block only when the list is non-empty.

- [ ] **Step 1: Write failing tests**

```python
def test_chat_context_collects_fact_support(project):
    (project / "characters.json").write_text(json.dumps([{"id": "c1", "name": "Ada"}]), encoding="utf-8")
    events.append_event({"event_id": 1, "scene": 1, "type": "action", "summary": "Ada finds the key"})
    ctx = chat.chat_context(1)
    assert ctx["fact_support"][0]["summary"] == "Ada finds the key"


def test_chat_prompt_includes_fact_support():
    ctx = {"scene_text": "", "lore": "", "chars": [], "skills": "", "analysis": None,
           "plan": "", "language": "en", "fact_support": [{"summary": "Ada finds the key"}]}
    msgs = chat.chat_prompt(ctx, [], "why?")
    assert "FACT SUPPORT" in msgs[0]["content"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_chat.py -k fact_support`
Expected: FAIL — no `fact_support` key or prompt block.

- [ ] **Step 3: Implement**

Import `find_fact_support` from `events`. In `chat_context`, collect `find_fact_support(name)[:3]` for the first three character dicts with a non-empty string name. In `chat_prompt`, serialize at most 1500 chars and append the block after characters when non-empty.

- [ ] **Step 4: Run tests**

Run: `python -m pytest -q -p no:cov test_edge_chat.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add chat.py test_edge_chat.py
git commit -m "Wire fact support into chat context"
```

---

### Task 7: Read the usage log

**Files:**
- Modify: `llm.py`, `web_ui.py`, `index.html`
- Test: `test_edge_llm.py`, `test_edge_web.py`

**Interfaces:**
- Produces: `llm.usage_summary() -> dict` with `calls`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `cost_usd`, and `by_model` (same counters per model). Missing file returns zeros; malformed lines are skipped.
- `GET /api/usage` returns the summary.
- The top bar shows cumulative tokens and cost and refreshes with `loadStatus`.

- [ ] **Step 1: Write failing tests**

```python
def test_usage_summary_missing_file(project):
    (project / "usage_log.jsonl").unlink()
    assert llm.usage_summary()["calls"] == 0


def test_usage_summary_totals_and_skips_garbage(project):
    (project / "usage_log.jsonl").write_text(
        '{"model":"m","prompt_tokens":10,"completion_tokens":5,"total_tokens":15,"cost_usd":0.5}\n'
        'not json\n'
        '{"model":"m","prompt_tokens":2,"completion_tokens":3,"total_tokens":null,"cost_usd":0.25}\n',
        encoding="utf-8")
    d = llm.usage_summary()
    assert d["calls"] == 2 and d["total_tokens"] == 20
    assert d["cost_usd"] == 0.75 and d["by_model"]["m"]["calls"] == 2


def test_get_usage_route(monkeypatch):
    monkeypatch.setattr(web_ui.llm, "usage_summary", lambda: {"calls": 1})
    h, data = _get(monkeypatch, "/api/usage")
    assert h.status == 200 and data == {"calls": 1}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest -q -p no:cov test_edge_llm.py -k usage test_edge_web.py::test_get_usage_route`
Expected: FAIL — no `usage_summary` and 404 route.

- [ ] **Step 3: Implement**

Add `usage_summary` to `llm.py` and its `__all__`; add the GET route; add `<span class="status" id="usageLabel"></span>` and `loadUsage()` in `index.html`, called from `loadStatus`.

- [ ] **Step 4: Run tests**

Run: `python -m pytest -q -p no:cov test_edge_llm.py test_edge_web.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add llm.py web_ui.py index.html test_edge_llm.py test_edge_web.py
git commit -m "Show usage totals from the usage log"
```

---

### Task 8: CLI deterministic checks

**Files:**
- Modify: `cli.py`
- Test: `test_edge_cli.py`

**Interfaces:**
- After generation, CLI prints `Scene checks: <issues>` when `analysis.deterministic_scene_checks(scene, chars, genre)` is non-empty, matching the web path.

- [ ] **Step 1: Write failing test**

```python
def test_main_prints_deterministic_scene_checks(project, monkeypatch, capsys):
    _patch(monkeypatch, ["", "", "q"], [_scene_raw("Prose."), "{}"])
    cli.main()
    out = capsys.readouterr().out
    assert "Scene checks:" in out and "no dialogue detected" in out
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest -q -p no:cov test_edge_cli.py::test_main_prints_deterministic_scene_checks`
Expected: FAIL — no `Scene checks:` line.

- [ ] **Step 3: Implement**

Import `deterministic_scene_checks` from `analysis`; after saving/audit and before voice checks, print the joined issues.

- [ ] **Step 4: Run test**

Run: `python -m pytest -q -p no:cov test_edge_cli.py`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add cli.py test_edge_cli.py
git commit -m "Run deterministic scene checks in the CLI"
```

---

### Task 9: Cover `web_ui.main`, guards, and refresh docs

**Files:**
- Modify: `test_edge_web.py`, `FILE_DEPENDENCY_MAP.md`, `README.md`

**Interfaces:**
- Tests cover: port already in use returns without serving; normal path rebuilds state and serves until `KeyboardInterrupt`; the `web_ui` `__main__` guard runs `main`.
- `FILE_DEPENDENCY_MAP.md` reflects `generation → skills`, `chat → events`, `cli/import_pipeline/web_ui → chat`, and `import_pipeline/web_ui → generation`.

- [ ] **Step 1: Write failing tests**

```python
def test_main_refuses_when_port_in_use(project, monkeypatch, capsys):
    class S:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def settimeout(self, t): pass
        def connect_ex(self, addr): return 0
    monkeypatch.setattr(web_ui.socket, "socket", lambda: S())
    web_ui.main()
    assert "already running" in capsys.readouterr().out


def test_main_rebuilds_and_serves(project, monkeypatch, capsys):
    class S:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def settimeout(self, t): pass
        def connect_ex(self, addr): return 1
    class Srv:
        def __init__(self, addr, handler): self.addr = addr
        def serve_forever(self): raise KeyboardInterrupt
    monkeypatch.setattr(web_ui.socket, "socket", lambda: S())
    monkeypatch.setattr(web_ui, "ThreadingHTTPServer", Srv)
    monkeypatch.setattr(web_ui.studio, "rebuild_state_from_events", lambda: {})
    monkeypatch.setattr(web_ui.studio, "atomic_write", lambda *a, **k: None)
    web_ui.main()
    out = capsys.readouterr().out
    assert "State rebuilt" in out and "Stopped." in out
```

- [ ] **Step 2: Run tests to verify they characterize `main`**

Run: `python -m pytest -q -p no:cov test_edge_web.py -k main`
Expected: PASS — these lock existing behavior. If a test fails, fix the test harness (fake socket/server), not `main`; `main` is out of scope for behavior changes.

- [ ] **Step 3: Add the guard test**

```python
def test_web_ui_main_guard(project, monkeypatch, capsys):
    import http.server, runpy
    class S:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def settimeout(self, t): pass
        def connect_ex(self, addr): return 1
    class Srv:
        def __init__(self, addr, handler): pass
        def serve_forever(self): raise KeyboardInterrupt
    monkeypatch.setattr(web_ui.socket, "socket", lambda: S())
    monkeypatch.setattr(http.server, "ThreadingHTTPServer", Srv)
    monkeypatch.setattr(web_ui.studio, "rebuild_state_from_events", lambda: {})
    monkeypatch.setattr(web_ui.studio, "atomic_write", lambda *a, **k: None)
    runpy.run_module("web_ui", run_name="__main__")
    assert "Stopped." in capsys.readouterr().out
```

- [ ] **Step 4: Update docs**

`FILE_DEPENDENCY_MAP.md` rows:
- `generation.py` imports: add `canon`, `skills`.
- `chat.py` imports: add `events`.
- `import_pipeline.py` imports: add `chat`, `generation`.
- `web_ui.py` imports: add `chat`, `generation`.
- `cli.py` imports: add `chat`.
- Incoming: `events` by `chat`; `generation` by `import_pipeline`, `web_ui`; `chat` by `cli`, `import_pipeline`, `web_ui`.
- Call graph rows for the same files.

`README.md`: add one line under the usage log bullet: the web UI top bar shows cumulative tokens and cost.

- [ ] **Step 5: Run the full suite and all gates**

```bash
python -m pytest -q -p no:cov
python refactor_snapshots/prompt_snapshot.py
python refactor_snapshots/gates_phase2.py
python refactor_snapshots/check_facade.py
python refactor_snapshots/replay_entry_points.py
$mods = (Get-ChildItem -Path . -Filter *.py | Where-Object { $_.Name -notlike 'test_*' } | ForEach-Object { $_.Name })
python refactor_snapshots/check_headers.py $mods
```

Expected: all tests pass; prompt baseline matches; `FAILED GATES: none`; facade, replay, and headers clean.

Then a live smoke, after the gates (never during them): start `python web_ui.py`, wait for the port, `GET http://127.0.0.1:8765/api/status`, confirm JSON with `project` and `scenes`, stop the process. If port 8765 is already in use by the user's own server, skip and say so.

- [ ] **Step 6: Commit**

```bash
git add test_edge_web.py FILE_DEPENDENCY_MAP.md README.md
git commit -m "Cover web_ui main and refresh dependency docs"
```

---

## Self-Review Notes

- All six audit gaps and four verification gaps map to tasks 1–9.
- New prompt blocks are conditional on non-empty input; gate 2 is the byte-identity proof.
- `studio.__all__` is untouched; new helpers live in their owning modules and are imported directly by higher layers.
- Import auditing is the one product-cost decision: one auditor call per scene. If that is rejected, replace Task 4's loop with an explicit per-scene backfill route and keep Task 3.
