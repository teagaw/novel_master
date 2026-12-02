# Phase 6 map and confirmations

Created at step 6.0.4. No runtime file was edited here. This is the authority for the implementer detail deferred by the plan: constants, binding categories, readers/writers, and the base labels. Where plan section 4 still shows working field names, `PHASE6_RECONCILIATION.md` governs the names actually shipped.

## Reported citations (plan section 2)

All were confirmed against the source at tag `refactor-phase4-done`; none rejected.

| Reported claim | Source | Result |
| --- | --- | --- |
| Prompt snapshot hardcodes its baseline path | `refactor_snapshots/prompt_snapshot.py:16` (`BASELINE = ROOT / "refactor_snapshots" / "prompt_baseline.json"`) | Confirmed |
| No `prompt_baselines.json` and no `test_extensibility.py` | `refactor_snapshots/` listing | Confirmed |
| `DIMENSION_KEYS` is a set | `core.py:158` | Confirmed |
| `CHAT_ACTIONS` is a set | `chat.py:20` (`{"rewrite_plan"}`) | Confirmed |
| Unknown improve keys are silently dropped | `import_pipeline.py:132` and `generation.py:270`, both `[core.IMPROVE_OPTIONS.get(o, o) for o in options if o in core.IMPROVE_OPTIONS]` | Confirmed |
| Hardcoded schema order | `analysis.py:184` | Confirmed, order below |
| Six hardcoded improve options in the UI | `index.html:652-657` | Confirmed; `add_characters` absent |
| Analysis panel renders dimensions generically | `index.html:1196-1207`, iterating `Object.entries(dims)` and deriving the label with `k.replace(/_/g,' ')` | Confirmed |
| `web_ui.py` has its own `BASE` | `web_ui.py:13` | Confirmed (deferred E4 only) |

## Exact constants (plan section 4.1)

- Section key: `analysis_dimensions` (design name); improve section: `improve_options`.
- Dimension entry fields: `key`, `label`, `prompt_hint`. `default_weight` is rejected as unknown; see the reconciliation document.
- Improve entry fields: `key`, `label`, `instruction`.
- Key regex: `^[a-z][a-z0-9_]{1,31}$`, unique within a section, never equal to a base key.
- File cap: 1048576 bytes. Entries per section: 200. `label` 1–60 characters, `prompt_hint` 1–400, `instruction` 1–2000.
- Version: `1`. Unknown top-level keys and entry fields are errors. A missing file means no extensions.
- Default bytes: `{"version": 1}` followed by one LF, UTF-8.

## Schema order

Base dimensions as written at `analysis.py:184`, in this order:

`prose_quality`, `dialogue`, `pacing`, `character_voice`, `continuity`, `immersion`, `motivation`, `power_balance`.

`DIMENSION_ORDER` is this tuple plus extension dimensions in file order. `DIMENSION_KEYS` stays a set derived from it; `analysis.py:313` and `core.py:148` use it in order-independent membership/dict-building.

## Readers and writers

`IMPROVE_OPTIONS`:

- Defined `core.py:20` (seven keys; `add_details`, `add_characters`, `fix_continuity`, `expand`, `rewrite_dialogue`, `change_tone`, `tighten_pacing`).
- Read `import_pipeline.py:132` (`improve_scene`) and `generation.py:270` (`add_scene`), both with the silent filter. No other reader.

`meta["analysis"]`:

- Writer `analysis.py:399-401` in `analyze_scene` (full analysis dict, including `scene_hash` and `analysis_run`), guarded by a non-null `overall_rating`.
- Writer `analysis.py:404-417` in `save_analysis_plan` (sets `improvement_plan` and `plan_edited` on the existing dict; does not re-rate). This is the non-rating writer that must preserve the stored signature.
- Reader `analysis.py:419-427` `load_analysis`, returned verbatim by `web_ui.py:241-247` at `/api/analysis/<n>`.
- Reader `chat.py:122-128` `chat_context`, reading the raw cached dict. It is not a payload path for the stale fields.
- No other writer found in the current `.py` files. If 6.1.1 discovers one, stop and report under rule 4.

`core.log_failure` exists at `core.py:98` with signature `(context: str, error: Exception)`; the runtime fallback must pass a message naming file, section and entry in `context` and the validation error in `error`.

## Base improve-option labels

From `index.html:652-657`, the six visible checkbox values and their labels:

| Key | Label |
| --- | --- |
| `add_details` | Add details & description |
| `rewrite_dialogue` | Rewrite dialogue |
| `fix_continuity` | Fix continuity |
| `expand` | Expand scenes |
| `tighten_pacing` | Tighten pacing |
| `change_tone` | Change tone |

The seventh base key, `add_characters`, is absent from that list. Its human label is `Add characters`.

## Binding categories for `check_headers.py`

A bare loaded name is considered bound if any of these applies in the enclosing scope:

1. Imported at module level (`import x`, `from x import y`) or inside a function.
2. Defined by `def`, `class`, or a lambda assignment.
3. Assigned at module level or in the current function block, including augmented assignment and tuple unpacking.
4. A function parameter, including `*` and `**` parameters.
5. A comprehension target (`for x in ...`) or a walrus target (`(x := ...)`).
6. Bound by `except E as e`, `with C as c`, or a `for`/`async for` statement.
7. Declared `global` or `nonlocal`.
8. A Python builtin (`len`, `print`, `str`, `isinstance`, ...) or a module-level dunder (`__name__`, `__file__`, `__all__`).
9. An attribute root whose name is imported or defined elsewhere in the same file.

Anything else is a finding. False positives go to `refactor_snapshots/header_allowlist.json` with a reason, and the AST check must also be proved to fail on a scratch module that omits an import.

## Progress/ETA check

Ruling: the existing Analyze action satisfies the plan's progress-and-ETA requirement as written, so no stop-and-report is triggered.

Evidence: `index.html:1167-1181` calls `showLoading('Analyzing scene...', 'This may take 1-2 minutes.')`, writes an `Analyzing...` message into the visible analysis panel, and hides the overlay in `finally`. `/api/analyze_scene` (`web_ui.py:393-409`) is synchronous; there is no incremental percentage. The plan requires progress and an ETA, not a percentage; the overlay and the 1–2 minute estimate meet that wording. Cost if wrong: a reviewer who expects incremental progress would treat the re-analysis as a new long-running action, which would need its own step and gate outside this plan.

## Frontend notes (not acted on)

- Hardcoded option list: `index.html:652-657` (six of seven base options).
- Generic dimension rendering: `index.html:1196-1207`.
- Base dimension label derivation: `k.replace(/_/g,' ')` at `index.html:1203`; the new route uses the same derivation for base dimensions.
- The stale badge and error text are rendered at 6.2.5; no frontend file changes here.
