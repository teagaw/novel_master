# Phase 6 design reconciliation

Compared: `EXTENSIBILITY_DESIGN.md` (design only) with sections 4.1–4.8 of `Phase 6 Extensibility Plan v6.md`. Step 6.0.3, no runtime code changed. Source: the plan's section 4.2 lists the already-decided differences; any difference not listed here is a stop-and-report under rule 4.

## Authoritative data names

The design's names win for data field names. The plan's working names map as follows:

| Design name | Plan working name | Decision |
| --- | --- | --- |
| `analysis_dimensions` | `dimensions` | **Use `analysis_dimensions`** as the shipped section key. The plan's `dimensions` is only a working label in prose, tests and code comments. |
| `prompt_hint` | `description` | **Use `prompt_hint`** as the dimension entry field. Its text is the schema hint that 6.1.2 appends for extension dimensions. The shipped `point_of_view` text from plan section 4.8 is the value of `prompt_hint`. |
| `default_weight` | (none) | **Reject as an unknown field** at this time. The current code has no per-dimension weighting in the point total, and accepting the field would either be dead data or a silent behavior change. If a future plan adds weighting, it must be a deliberate prompt change with its own baseline commit. |
| `improve_options` | `improve_options` | Same name. Entries use `key` and `instruction` from the design, plus `label`, which the plan deliberately retains (section 4.2) so the 6.2.5 UI can render a human-readable option. |
| `chat_actions` | (none) | Deferred with E3; no field is accepted in v1 of `extensions.json`. |

Entry keys remain `key`, unique within a section, matching `^[a-z][a-z0-9_]{1,31}$`. The shipped keys are `point_of_view` and `clarify_pov` exactly as written in plan section 4.8; only the field names above change.

## Deliberate differences already decided in plan section 4.2

- **Malformed file.** Design: malformed file or entry falls back to empty lists and logs through `core.log_failure`. Plan: commit-time pre-flight rejects a bad shipped file (gate 24(d)); runtime edit logs the named file/section/entry through `core.log_failure`, loads no extensions, and shows the error at 6.2.5. The runtime half keeps the design's availability behavior; the commit half closes the typo-before-commit gap.
- **Shipped file.** Design: generated from today's constants. Plan: exact bytes `{"version": 1}` plus LF until 6.1.6, then an approved file. This makes default behavior equal today's by construction.
- **Prompt baseline.** Design: update `prompt_baseline.json` in the dimension commit. Plan: separate human-approved baseline entry in `prompt_baselines.json`, keyed by the shipped file's SHA-256, with inline hashes; `prompt_baseline.json` stays byte-identical (Rule C, gate 23).
- **Derived values.** Design derives into `DIMENSION_KEYS`/`IMPROVE_OPTIONS` from `core.EXTENSIONS`. Plan also adds `DIMENSION_ORDER` for stable order and `EXTENSION_LIMITS` for bounded data; both are guarded names recorded at 6.1.1.
- **Source object.** Design iterates `core.EXTENSIONS["analysis_dimensions"]`. Plan's schema and cache signature read the derived `DIMENSION_ORDER`, never set iteration.
- **Chat-action dispatch.** Design dispatches through `HANDLERS` in `chat.py`. Out of scope: E3 is deferred with the requirements recorded in plan section 3.2.
- **Web routes and LLM providers.** Design's E4/E5 are deferred with their own plans; free-tier only, frozen import-time values preserved.

## Additions in the plan that the design does not cover

- Cache signature in `meta["analysis_signature"]`, stale marking on `load_analysis`, and signature-checked re-analysis in `analyze_scene` (plan section 4.6). No data migration.
- A new read-only route and `index.html` edit at 6.2.5 for the option list and stale badge. No existing route or payload shape changes outside the stale fields.
- 200 entries per section and a 1 MB file cap (Q5), enforced by `validate_extensions(data, *, path=None)`.
- Hybrid validation: one shared pure validator for import-time fallback and commit-time pre-flight.

## Deferred points

E3 (chat actions), E4 (web routes), E5 (LLM providers) are not implemented in v6; section 3.2 of the plan records what each future plan needs. No `chat_actions` field is accepted in `extensions.json` v1.

## Result

Every difference between the design and the plan is listed above or in plan section 4.2. No unrecorded difference was found. Step 6.0.3 may proceed without stop-and-report; the authoritative names in the first table govern steps 6.1.1 and 6.2.1.
