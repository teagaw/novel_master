# Phase 6 Extensibility Design Review

Reviewed against the iron-hand blocker rule: a finding is a blocker only if it states (1) the step or a required step that is absent, (2) the concrete failure path, and (3) how the gates would catch it or why they would miss it. Anything missing an element is a Note or Unassessed.

## Blockers

### B1. E1 has no way to land a deliberate prompt change

- **Step:** E1, "prompt hash changes deliberately in the feature commit".
- **What goes wrong:** Gate 2 diffs the prompt hashes against the immutable `prompt_baseline.json`, so the E1 feature commit turns gate 2 red by design. Execution rule 8 reverts a step whose gate fails, so E1 either cannot land, or the agent edits the "immutable" baseline to make the gate pass and the baseline stops protecting anything.
- **Gate visibility:** Gate 2 is red in both cases. No gate separates an approved baseline change from a real prompt regression, so the only safeguard is the agent's discipline.
- **Fix:** Two-step protocol. Step 6.1.2 makes the schema section of `analysis_prompt` data-driven with **byte-identical output** in the default configuration, so gate 2 stays green. Prompt hashes change only in a separate, human-approved **baseline commit** that adds a new baseline file and an approval entry; the old baseline is never edited. Tests that exercise a new dimension use a temporary extension file and never the shipped one.

### B2. Adding a dimension leaves old cached analyses in a state nothing handles

- **Step:** E1, adding a dimension through `extensions.json`; the design lists "data migrations" as a non-goal and gives no step for existing caches.
- **What goes wrong:** The scene meta JSON files hold cached analyses (reported in the original inventory). After a dimension is added, every cached analysis lacks it. The totals and point breakdown are computed over a different dimension set than the cache was written under, and a reader that indexes by dimension key can raise or display a missing or zero rating without any error.
- **Gate visibility:** The tests build fresh fixtures under the current dimension set. None loads a cache written under an older set, so every gate stays green while real scenes display wrong totals.
- **Fix:** Store a dimension signature (hash of the ordered dimension keys) with each new cache write; a cache with no signature is treated as written under the base dimensions. On read, a cache whose signature differs from the current one is marked stale, with the missing dimensions listed as "not rated" and the total shown over rated dimensions with its denominator, so no migration is needed. Add a characterization test with an old-format cache fixture before any change (6.0.5).

### B3. E4 rewrites routing with no route-level check in place

- **Step:** E4, converting the `if`-chain in `web_ui.py` to a `ROUTES` list.
- **What goes wrong:** First-match-wins order, a dropped branch, or a matcher that treats a query string or trailing slash differently silently changes which handler answers. The design says first-match-wins is "preserved" but names no check that proves it.
- **Gate visibility:** The 76 tests and gates 1 to 17 do not exercise HTTP routes. The entry-point replay (gate 20) covers the terminal entry point only, and the API snapshot was specified for Phase 5.1, which has not run. Nothing turns red.
- **Fix:** Build the Phase 5.1 API snapshot as a Phase 6 prerequisite (6.0.4), on an ephemeral port and never 8765, before touching routing. E4 then requires an empty snapshot diff, plus a test that a shadowed route resolves to the first match.

### B4. E3 lets a data entry and a handler drift apart with no check

- **Step:** E3, "one entry + one handler + one test".
- **What goes wrong:** An entry added to `extensions.json` without a handler (or a handler never listed) passes validation and is offered to the chat model. The user is shown a proposal, confirms it, and the confirm path fails. A handler that runs at proposal time instead would break the proposal-only rule.
- **Gate visibility:** Existing tests cover only the existing action types, and "one test" depends on the author writing it, so a forgotten test leaves every gate green.
- **Fix:** An invariant test iterates both sides: every extension action key has a handler in `chat.HANDLERS`, `chat.py` fails loudly at import if not, and proposing an action never invokes any handler (verified with a recording mock). The invariant runs for every action automatically, so no per-action test can be forgotten.

## Notes

1. **UI may hardcode the lists.** `index.html` (about 2300 lines) may hardcode dimension names, improve options, or action types; if so, a data-only addition works in the API and CLI but never appears in the UI. Plausibility: high. Check in 6.0.3.
2. **Invalid `extensions.json` behavior.** "Graceful empty default" is safe for a missing file, but if it also applies to a malformed file, a typo silently drops an extension. Recommend: missing file means no extensions; a present but invalid file fails loudly at load with the entry named.
3. **Derived guarded values go stale.** `DIMENSION_KEYS` and `IMPROVE_OPTIONS` become values derived from `core.EXTENSIONS` at import. A test that patches only `EXTENSIONS` will not change them. Tests must patch the derived names, or the derivation must be a pure function with its own tests.
4. **E5 and the free-tier requirement.** A provider adapter that needs a paid key conflicts with the "free-tier only, no paid services" requirement. Constrain adapters to free-tier endpoints.
5. **E5 and frozen-at-import values.** Selecting a provider must not move `API_KEY` or `BASE_URL` reads to call time. The default provider's values must stay byte-identical.
6. **Effort estimates (30 to 60 minutes each) are unsupported.** They are guesses until measured; record actuals for E1 to E3.
7. **Chat prompt may list action types.** If `chat_prompt` enumerates actions, E3 changes its hash the same way E1 changes the analysis prompt; the same two-step protocol applies.
8. **Documentation drift.** New guarded names (`core.EXTENSIONS`, `chat.HANDLERS`, `web_ui.ROUTES`, `llm.PROVIDERS`) must be added to `guarded_names.json`, `transition_table.json`, and `ARCHITECTURE.md` in the same commit that creates them.
9. **Progress indicators.** Any stale-cache re-analysis is a long-running action and must show progress and an ETA, per the user requirements.
10. **Key collisions.** An extension key equal to a base key should be an error, not an override, or the same file edit changes built-in behavior.

## Unassessed

1. **Scope of this review.** `EXTENSIBILITY_DESIGN.md` was not available; this review covers the design as summarized in section 10 of the handoff brief. The data contract details, module-change list, test list, and the basis for the effort estimates were not read.
2. Whether `index.html` actually hardcodes dimensions, improve options, or action types (Note 1).
3. The exact current shapes of `DIMENSION_KEYS`, `IMPROVE_OPTIONS`, and `CHAT_ACTIONS`, and every reader of each.
4. Where and how the analysis cache is read and written, and whether any reader indexes by dimension key.
5. Whether `web_ui.py` routes use plain path equality or also prefixes, query strings, or regular expressions, and whether the handler class can run on an ephemeral port without editing `web_ui.py`.
6. Whether `chat_prompt` lists action types (Note 7).
7. Whether any existing test exercises HTTP routes (B3 assumes none).
8. Whether the 82-name facade surface or the 12 guarded names change when the new guarded names are added.
