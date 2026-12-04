# Phase 6 Extensibility Plan v6 — EGM Review

Target: `docs/superpowers/plans/Phase 6 Extensibility Plan v6.md` (536 lines)
Mode: focused delta re-audit after a resolver pass on v5's three blockers. Two reviewers, both fresh sessions. All findings for this version are in this one file.
Scope: the changed areas — §1 non-goals, §6 rule 4, §4.2 field-name row, §4.6 stale-cache bullet, 6.1.3, 6.1.4, 6.2.1, 6.2.5, §11 E2 row, §14 criteria, §17.1, §18.5/18.6. DetailedRange 236–536.

Reviewers: `egm-codebase-details` and `egm-implementation-readiness` (implementation-readiness-standard), with the v5 review, the v5 plan and the authoritative product documents supplied.

## Blockers

**None. All three v5 blockers are closed, and neither reviewer found a new blocker introduced by the fixes.** Both reviewers verified the source paths, not just the plan text.

### B1 — `missing_dimensions` as a Python set breaks JSON serialization: CLOSED

- Source confirmed: `web_ui.py:241-247` passes `load_analysis`'s dict straight to `json.dumps`; a Python `set` raises `TypeError`, and `index.html:1151-1157` swallows the fetch in an empty `catch(e){}`.
- v6 §4.6 line 181 defines `missing_dimensions` as "a JSON-safe sorted list … (never a Python `set`, because `/api/analysis/<n>` serializes this dict)"; `stale` is a bool and the counts are ints, so the dict is serializable.
- 6.2.5 line 265 adds a `GET /api/analysis/<n>` stale-cache serialization assertion; §11 E2 row, §14 criterion and §17.1 restate it. Gate 21 runs `test_extensibility.py`, so the assertion is gated.

### B2 — 6.0.7 cache characterization becomes false at 6.1.6: CLOSED

- Source confirmed: `analysis.py:369-370` returns a cache hit as-is; after `point_of_view` ships, an unsigned cache no longer matches the current signature.
- v6 6.1.3 line 254 deletes the false "passes unchanged" claim and requires conditioning in 6.1.4 line 255 **before any feature commit**: patch the derived `DIMENSION_ORDER`/`DIMENSION_KEYS` to base-only, or change the assertions to the stale/re-analysis result, updating the baseline table. §16 confirms 6.1.4 precedes 6.1.5/6.1.6; Rule C still forbids feature commits from editing tests. Gates 21/1 cover it.

### B3 — 6.2.5 could delete the existing Improve options: CLOSED

- Source confirmed: `core.py:20-28` maps seven base keys to instruction text with no label; `index.html:652-657` hardcodes six visible labels; `add_characters` is the seventh.
- v6 6.2.1 line 261 adds a pure `core.improve_option_labels()` for the seven base keys, explicitly a function and not a guarded value (so gate 25 is not triggered). 6.2.5 pins the full response shape and full effective list, requires the client to post keys, and adds tests that all seven base keys survive and a temporary option appears. `/api/improve_scene` and `/api/add_scene` accept key lists, so no existing request shape changes.

### New-blocker checks

- `core.improve_option_labels()` is callable and no step patches it; under the architecture definition it is not a guarded name.
- `GET /api/extension_options` does not exist today, so it changes no existing payload; §1 and §6 rule 4 explicitly qualify the non-goal outside §4.6's stale fields.
- The stale-GET assertion is feasible without a server: instantiate `web_ui.Handler`, set `path`, stub `_send`/`wfile`, call `do_GET()`; `json.dumps(result)` executes inside the handler, so a set would raise there.

## Notes (deduplicated, most to least plausible)

1. Major (both) — 6.2.5's "client sends keys" test has no named mechanism. The tests are payload-contract tests with no browser runtime, so a static HTML assertion on the template's post body is needed; otherwise a UI posting labels would silently drop `clarify_pov` and no gate would notice. Fix: state the static assertion explicitly.
2. Major (codebase) — the route's `dimensions: [{"key","label"}…]` has no base-label source; today's UI derives labels via `k.replace('_',' ')` (`index.html:1203`). No test checks dimension labels, so this is underspecified rather than broken. Fix: name the source or state it is key-derived.
3. Major (both, carried) — `base_signature` is used as a bare module-level value but is not registered and not computed inline; if created as a module constant, gate 25 turns red at 6.1.1. Safe halt. Fix: compute it inline through `core.analysis_signature()` over the base tuple or register it.
4. Major (readiness, carried) — gate 24(e) activates at 6.1.1 with no feature entry to compare; Rule H could false-red. Fix: state it applies from 6.1.6 and is vacuous while the shipped file is default.
5. Major (codebase) — `improve_option_labels()` strings are not pinned; 6.0.4's deliverables name only "which UI lists are hardcoded," and tests assert non-empty, not correct, labels. Fix: pin the seven strings at 6.0.4.
6. Major (codebase) — "every base key from `core.IMPROVE_OPTIONS`" is ambiguous because that derived dict contains extension keys after 6.2.4; a naive loop could duplicate `clarify_pov` or give it a blank label. Fix: iterate base-label keys and extension entries separately.
7. Minor (both, carried) — §9 "Created: `extensions.json` entries at 6.1.5/6.2.3" mislabels creation (6.1.1) versus shipping (6.1.6/6.2.4); §6.1.1 still points at "6.1.1 of v4," a superseded document; §4.2's field-name row still reads as a contradiction.
8. Nit — `add_characters` labelled "from its key" is ambiguous between the raw key and a derived label.

## Unassessed

1. How the 6.2.5 GET test injects a stale-cache meta file into the handler path under `tmp_path`; decides whether gate 21 truly exercises HTTP serialization.
2. Whether `/api/extension_options` is reachable through `do_GET` routing or only via direct handler calls; gate 22 remains excluded.
3. Whether `analysis_signature()` reads the patched `DIMENSION_ORDER` at call time; the B2 conditioning is unverified at runtime.
4. Whether the label strings transcribed at 6.0.4 match the source text.
5. Whether the four stale fields break `chat_context` or consumers beyond `/api/analysis/<n>`.
6. Whether both shipped entries' scratch hashes fit the 200-entry/1 MB contract; no scratch run.
7. Whether gate 26's AST predicate false-positives on real modules; allowlist untested.

Skipped by both reviewers: no gates, tests, scratch proofs, live HTTP or UI execution. Risk: Notes 1–2 and Unassessed 1 are where a literal-but-different 6.2.5 implementation could leave client-shape or dimension-label guarantees unchecked — each turns a gate red rather than failing silently.

## Consolidated status

Status: **no blockers.** The three v5 blockers are closed by source-verified fixes, and a second delta verification confirmed all fourteen carried-forward majors resolved with no new blocker. v4's three blockers were closed in v5. This was a focused delta re-audit, not a full five-stage review of v6; the remaining items are listed below.

## Second delta verification (`egm-codebase-details`, fresh session)

The reviewer re-read source paths and confirmed: all three v5 blockers remain closed; all fourteen carried-forward majors are resolved with exact locations; no new blocker was introduced. Key confirmations: `core.base_signature()` is a callable, unpatched function, so gate 25 does not apply; the client-key check is a named static assertion; the stale-GET test is driven through `web_ui.Handler.do_GET()` with stubs; the two label groups are explicit and non-overlapping; gate 24(e) is vacuous before 6.1.6.

Five minor notes were raised: six versus seven labels in `index.html:652-657`; gate 24's matrix row versus 24(e)'s later applicability; an `ARCHITECTURE.md` heading quoted without its code spans; a "Gate matrix" leftover in §18.3; and an unpinned predicate for the static client-shape assertion. All five were corrected in v6 after the review: 6.0.4 now asks for the six visible labels plus a human label for `add_characters`; §8.3 names 24(e)'s 6.1.6 applicability; 6.1.1 says append to the existing `## Guarded names` section; §18.3 says Phase matrix; and 6.2.5 states the assertion checks the posted value comes from `key`, not `label`.

Three high-value mechanics were unverified by that reviewer and were also closed in v6 after the review:

1. The stale-GET test now redirects `core.BASE` to `tmp_path` before calling `do_GET()`, so `load_analysis` reads the injected meta file.
2. §4.6 now states `core.analysis_signature()` reads `core.DIMENSION_ORDER` at call time, so patching it to base-only restores the base hash — the 6.1.3/6.1.4 conditioning depends on this.
3. §4.1 rule 5 and 6.2.5 now give `validate_extensions(data, *, path=None)` an optional path for the byte-size limit, and state that the route calls it with the shipped path to produce `error`.

These three post-review edits were made by the parent without a third reviewer pass. Risk: they remain runtime obligations to be proved by gate 21 and the 6.0.5/6.0.6 scratch proofs, not verified facts.

Residual unassessed items: whether the four stale fields break consumers beyond `/api/analysis/<n>`; whether both shipped entries' scratch hashes fit the 200-entry/1 MB contract; whether gate 26's AST predicate false-positives on real modules; and whether `/api/extension_options` is reachable through `do_GET` routing rather than only direct handler calls. None was graded a blocker.

The plan is **not approved**, and no Phase 6 code has been written. Approval remains a human gate.
