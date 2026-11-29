# EXTENSIBILITY_DESIGN.md — making features cheap to add

Status: **design only**. No runtime code changed. No plan amendment applied. Awaiting approval.

## 1. Goal and non-goals

**Goal:** adding a feature on a known axis becomes *one data file or one module plus its test*, and the gates prove nothing else moved.

**Non-goals (do not build):**
- Loading plugins from arbitrary user paths or `importlib` on external files. That is a code-execution boundary and a new attack surface.
- A package/plugin system, inheritance hierarchy, service locator, or dependency-injection container.
- Config that executes code. Data files may only contain strings, numbers, booleans, lists, and objects.
- Free changes to prompt text. Prompts stay frozen; adding a dimension changes the snapshot only in the commit that deliberately adds it.
- Migrations for `projects/`, `config.json`, or saved state. Those stay frozen under the existing gates.

Honest limit: a genuinely new *kind* of feature still means writing code in the relevant module. This design removes the need to edit unrelated modules to hook that code in. It cannot make arbitrary features free.

## 2. What already works (no code needed)

Two axes are already extensible by data alone, and they are the model to copy:

| Axis | How you add a feature today | Where |
| --- | --- | --- |
| Skill | Drop a `.md` file into `skills/`. `list_skills` and `load_active_skills` pick it up on next load. | `skills.py` |
| Genre | Add a key with `subgenres` and `style_rules` to `genres.json`. `genre_style_rules` reads it. | `genres.json` |

No design work is needed for these. Document them in `ARCHITECTURE.md` at 4.y so users know they exist.

## 3. The extension points to add

Five known axes currently require editing several files. Each becomes one registration site.

| # | Axis | Today | After | Files to touch for one new feature |
| --- | --- | --- | --- | --- |
| E1 | Analysis dimension | `core.DIMENSION_KEYS`, hardcoded schema in `analysis_prompt`, `normalize_analysis`, prompt baseline | `extensions.json` dimension entry; schema and normalizer both read it | `extensions.json` + `prompt_baseline.json` (deliberate) |
| E2 | Improve option | `core.IMPROVE_OPTIONS` dict, read by `add_scene` and `import_pipeline` | `extensions.json` option entry | `extensions.json` |
| E3 | Chat action | `chat.CHAT_ACTIONS`, `_validate_action`, `split_chat_reply` | `extensions.json` entry + one handler function and one `HANDLERS` entry in `chat.py` | `extensions.json` + `chat.py` + test |
| E4 | Web route | handler plus route branch in `web_ui.py` | one `(method, path, handler)` tuple in `ROUTES` | `web_ui.py` + test (Phase 5.3 already plans this) |
| E5 | LLM provider | `llm.llm_call`, `api_keys`, `config.json` model strings | one adapter function and one `PROVIDERS` entry in `llm.py` | `llm.py` + test, separate approval |

E1–E4 are low risk. E5 changes the call path and the frozen `API_KEY`/`BASE_URL` semantics, so it stays a separate approval after E1–E4 are green.

## 4. Data contract

New file at product root: `products/novel_master/extensions.json`.

```json
{
  "analysis_dimensions": [
    {"key": "prose_quality", "label": "Prose quality", "prompt_hint": "1-10", "default_weight": 1.0},
    {"key": "dialogue", "label": "Dialogue", "prompt_hint": "1-10", "default_weight": 1.0}
  ],
  "improve_options": [
    {"key": "add_details", "instruction": "Add more sensory details, description, and atmosphere."}
  ],
  "chat_actions": [
    {"name": "rewrite_plan", "description": "Rewrite the improvement plan"}
  ]
}
```

Validation at load, in `core.py`, stdlib only:
- Every `key` and `name` is a non-empty string, unique within its list.
- No field named `module`, `path`, `import`, or `command` is accepted; unknown fields are dropped.
- A missing or malformed file yields empty lists, never an exception at import. A malformed *entry* is skipped and logged through `core.log_failure`.
- The shipped file is generated from today's constants, in today's order, so the first load is behavior-identical.

`genres.json`, `skills/`, and `projects/` are untouched by this file.

## 5. Exact module changes

All of these happen in **Phase 6**, after Phase 4 is green. Phases 2–4 stay move-only.

### 5.1 `core.py` (E1, E2, E3)
- Add `EXTENSIONS = _load_extensions()` at module level, reading `BASE / "extensions.json"` with `json` and `pathlib` only.
- Derive the existing guarded names from it:
  - `DIMENSION_KEYS = {d["key"] for d in EXTENSIONS["analysis_dimensions"]}`
  - `IMPROVE_OPTIONS = {o["key"]: o["instruction"] for o in EXTENSIONS["improve_options"]}`
- The derived values are byte-identical to today's, so every current test and the prompt snapshot stay green in the migration commit.
- `core` stays stdlib-only (gate 14).

### 5.2 `analysis.py` (E1)
- `analysis_prompt` builds the `dimensions` schema fragment from `core.EXTENSIONS["analysis_dimensions"]` instead of hardcoding it. The generated fragment must reproduce the current string exactly: `"prose_quality":1-10,"dialogue":1-10,...` with no spaces after commas.
- `normalize_analysis` reads the same list; no second source of truth.
- Adding a dimension after Phase 6 is then one data entry plus a deliberate prompt-baseline update.

### 5.3 `chat.py` (E3)
- `CHAT_ACTIONS` derived from the data file; `HANDLERS` maps action name to a function defined in `chat.py`.
- `_validate_action` checks membership in `CHAT_ACTIONS`.
- `split_chat_reply` dispatches through `HANDLERS`.
- An unknown action still degrades exactly as today; no new exception path.

### 5.4 `web_ui.py` (E4)
- `ROUTES` is a plain list of `(method, path, handler)` tuples in the existing first-match-wins order.
- Route matching iterates that list; no other behavior changes.
- `GEN_LOCK` stays in `web_ui.py`. This is already Phase 5.3 in the plan; Phase 6 adopts it as an extension point.

### 5.5 `llm.py` (E5 — separate approval)
- `PROVIDERS` maps a model prefix to one adapter function. The default adapter is today's `httpx` call, unchanged.
- `llm_call` selects the adapter by prefix and calls it with the same arguments.
- `API_KEY` and `BASE_URL` stay frozen at import for the default adapter. An adapter that needs no key must say so explicitly.
- No change to `api_keys()` output for the default provider (Phase 2 already records the before/after values).

## 6. Guarded-name and facade impact

New module-level non-callable values are guarded by the plan's own definition, so they must be added to `guarded_names.json` in the commit that introduces them:

| Name | Owner | Phase | Facade re-export? |
| --- | --- | --- | --- |
| `EXTENSIONS` | core | 6.1 | No (guarded) |
| `HANDLERS` | chat | 6.3 | No (guarded) |
| `ROUTES` | web_ui | 6.4 | n/a (web_ui is not the facade) |
| `PROVIDERS` | llm | 6.5 | No (guarded) |

`DIMENSION_KEYS`, `IMPROVE_OPTIONS`, and `CHAT_ACTIONS` keep their current names and owners; only their initial values become derived. `studio.__all__` does not gain any guarded name. Gates 5, 8, 13, and 15b keep working against the extended `guarded_names.json`.

## 7. Prompt snapshot discipline

- The migration commit must leave `prompt_baseline.json` **unchanged**. If a hash moves, the migration is wrong and the step is reverted.
- A later dimension addition moves `analysis_prompt`'s hash. That hash update is committed **in the same commit** as the dimension entry, with the diff shown in the commit message. This is the deliberate price of extending a prompt-driven system.
- No other extension point changes a prompt.

## 8. Tests required per extension point

| Point | Test | Break-the-mock |
| --- | --- | --- |
| E1 | Register a fake dimension; assert it appears in the schema and survives normalization | Point `core.EXTENSIONS` at an empty dict; the dimension test must fail |
| E2 | Register a fake option; assert `add_scene` includes its instruction | Point `core.EXTENSIONS` at an empty dict; the option test must fail |
| E3 | Register a fake action with a stub handler; assert validation and dispatch | Point `chat.HANDLERS` at an empty dict; the action test must fail |
| E4 | Add a fake route; assert first-match-wins against an overlapping real route | Remove the tuple; the route test must fail |
| E5 | Register a fake provider; assert prefix dispatch | Point `llm.PROVIDERS` at an empty dict; the provider test must fail |

Baseline impact: add `test_extensibility.py` and update the Phase 0.9 per-file table in the same commit (as 4.x does for `test_architecture.py`). Gate 1 then compares against the updated table.

## 9. Worked examples

**Add an analysis dimension `theme_coherence`:** add one entry to `extensions.json`; update `prompt_baseline.json` for `analysis_prompt` only; run gates 1, 2, 5, 13. Two files changed.

**Add chat action `summarize`:** add one entry to `extensions.json`; add `def summarize(...)` and one `HANDLERS["summarize"]` line in `chat.py`; add one test. Three files changed, no other module touched.

**Add a local LLM provider:** add one adapter function and one `PROVIDERS` entry in `llm.py`; add one test. Two files changed, separate approval because the call path changes.

## 10. Plan amendments required

Before any Phase 6 code:
1. Add a `## Phase 6: Extension points` section to the plan with steps 6.1–6.5, one numbered step per commit.
2. Extend §11 decisions: extension values are guarded, the facade never re-exports them, and prompts change only in an explicit dimension commit.
3. Extend §10 success criteria: every extension point has a dispatch test and a break-the-mock result.
4. Extend §7.1 gate matrix: gates 5, 8, 13, 15b, 16, 18 remain active; gate 18 becomes inactive after Phase 1 (it already is).
5. Update the Phase 0.9 baseline table when `test_extensibility.py` is added.

Phases 2–4 need no change: they remain move-only, which preserves gate 6 and the existing checkpoints.

## 11. Effort and sequencing

| Step | Work | Estimate |
| --- | --- | --- |
| Design (this document) | done | — |
| 6.1 | `extensions.json`, `core.EXTENSIONS`, derived `DIMENSION_KEYS`/`IMPROVE_OPTIONS`, migration tests | 30–45 min |
| 6.2 | `analysis.py` schema from data + baseline-preserving check | 20–30 min |
| 6.3 | chat action registry and dispatch | 20–30 min |
| 6.4 | web route list | 30–45 min |
| 6.5 | LLM provider registry (separate approval) | 45–60 min |

Phase 6 starts only after Phase 4 is green and the human explicitly approves this design and the plan amendments.

## 12. What I did not check

I did not verify that `extensions.json` generation reproduces every current string byte-for-byte; that is the first check in step 6.1 and the reason the migration commit must leave the prompt hash unchanged. I did not design format migrations or an arbitrary-plugin loader; both are out of scope above.
