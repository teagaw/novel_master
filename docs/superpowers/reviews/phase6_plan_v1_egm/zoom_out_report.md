# Stage 5 — Initial Zoom Out Review

Target: `Phase 6 Extensibility Plan v1.md` (full file, lines 1–255).
FeatureRange 1–130, DetailedRange 131–255.
Reviewers: `egm-zoom-out`, `egm-inventive-catalyst` (Mode: REVIEW, fresh sessions, no conversation history).

## Blockers

### B1 — E3 has no confirm-dispatch step; a registered chat-action handler is never invoked
- **Step:** 6.3.1 / 6.3.3 and §3.1 `chat_actions.handler`.
- **What goes wrong:** The plan assumes per-action application code exists to move into `chat.HANDLERS` and that confirmation calls exactly one handler. In the real code there is no such path: `web_ui` POST `/api/chat` calls `split_chat_reply` at proposal time and returns `actions` to the frontend; the only application is `/api/save_plan` → `analysis.save_analysis_plan`, hardwired to `rewrite_plan` with only `scene` and `plan`. A new action entry plus handler has no route that invokes it on confirmation, so the extension point is inert.
- **Gate visibility:** Gate 22 (API snapshot, active from 6.0.4) forbids a new generic confirm endpoint unless its baseline is explicitly updated; existing chat tests cover only parsing/validation; the proposed 6.3.3 test would call `chat.HANDLERS[...]` directly, not the real confirm path. Gate 21 stays green while the feature does nothing.
- **Fix:** Add a Phase 6.3 step defining the confirm path — a generic entry point mapping `action.type` to `chat.HANDLERS[...]`(args), wired to the application with action type and args — and update the 6.0.4 API baseline explicitly. Correct 6.0.3 to map the real application path (`save_analysis_plan` via `/api/save_plan`). Alternatively drop the handler/confirm invariants and scope E3 to data-validated proposals only.

### B2 — Gate 21 activates before `test_extensibility.py` exists
- **Step:** §7 phase matrix (line 190) activates gate 21 at 6.1.1; gate 21 (line 177) requires `test_extensibility.py` to pass; the file is first created at 6.1.4 (line 148); execution rule 8 (line 123) makes an unrunnable gate a failure that reverts the step.
- **What goes wrong:** A correct 6.1.1 loader is committed, gate 21 cannot run because the test file is absent, and rule 8 reverts the step. Steps 6.1.2–6.1.4 are unreachable, so E1 can never land. Verified: no `test_extensibility.py` exists in the repo.
- **Gate visibility:** Gate 21 goes red as "cannot run" at 6.1.1; the failure is visible but spurious — no code change can satisfy it, only a plan edit.
- **Fix:** Split the matrix row: keep `24, 25, 26 | 6.1.1` and move gate 21 to `| 6.1.4`, the commit that creates its artifact. Trade-off: gate 21 provides no coverage for 6.1.1–6.1.3, which rely on gates 24/25/26 until then.

### B3 — Gate 23 depends on `prompt_baselines.json`, which has no creation step
- **Step:** Phase matrix activates gate 23 at 6.1.1; gate 23 (line 179) redefines gate 2 to compare against "the latest baseline listed in `prompt_baselines.json`"; §3.4 makes only the singular immutable `prompt_baseline.json`; no step in §6 creates the plural index.
- **What goes wrong:** At 6.1.1 gate 2/23 cannot run against a missing index, so rule 8 reverts the step. If the agent improvises the file, gate 23 says only a baseline commit with recorded human approval may change it, so its own creation has no approval path. Verified: only `prompt_baseline.json` exists.
- **Gate visibility:** Gate 2/23 is red at 6.1.1 as "cannot run"; again a plan defect, not a code defect.
- **Fix:** Add a prerequisite step (in 6.0.1 or a new 6.0.6) that creates `prompt_baselines.json` seeded with the existing hash and its approval record, and activate gate 23 only from that step. Trade-off: a new human-approval-controlled artifact must be kept in sync with the immutable baseline.

## Notes

1. §6.0.2's "any difference in the rules is a stop-and-report" conflicts with §3.1's deliberate overrides: the design says malformed file yields empty lists, unknown fields are dropped, and the shipped file is generated from constants; the plan says `ExtensionsError`, unknown keys are an error, and `{"version": 1}`. A literal cold executor halts before E1. Scope reconciliation to *unexpected* differences and pre-record these three as decided.
2. Rule E says tests patch derived `DIMENSION_KEYS`, but 6.1.2 builds the schema from the dimension structure (`core.EXTENSIONS`); patching only the set won't change the schema, and a set cannot yield the byte-identical ordered string. Add one sentence naming the object the schema reads and patch both in tests.
3. `DIMENSION_KEYS` is a set (design §5.1) while §3.5 requires a hash of "ordered dimension keys". If derived from set iteration, hash randomization marks every cache stale across restarts; a single-process test stays green. Derive from an explicit ordered base list plus file order.
4. §3.1 uses `dimensions`/`key`/`description` and `chat_actions`/`key`/`handler`; design §4 uses `analysis_dimensions`/`prompt_hint`/`default_weight` and `chat_actions`/`name`. 6.0.2 reconciles in favor of the design, but no downstream step shows how the extra fields feed the byte-identical schema and unweighted total.
5. Gate 22 has no baseline-update protocol for deliberately added routes; a future real route makes the immutable `api_baseline.json` diff non-empty with no analogue of Rule C/gate 23.
6. Rule B (break-the-mock) is mandated in §4/§9 but gate 7 is absent from the §7 active gate list. Inherited from the handoff table.
7. §12 success criterion #3 claims adding a route needs no edits outside `extensions.json` (plus one tuple); routes actually live in `web_ui.ROUTES` and providers in `llm.py`. Reword to "one data entry for E1–E3, one code registration for E4/E5".
8. `_validate_action` contains rewrite_plan-specific argument validation; the plan never moves validation into the registry, so "one entry + one handler" likely needs a third edit per action.
9. Fail-loud `extensions.json` (rule 6) turns one typo into a total app outage; the liability is only an open question, not a mitigation.
10. Gate 24 checks a "recorded empty default" hash but no step records it; trivially curable at 6.1.1.
11. "Never touch `projects/`" (§5 rule 6) versus §3.5 cache writes into scene meta JSON: compatible if read as an agent-edit rule, but a cold executor could skip the signature entirely.
12. Stale-cache display and progress/ETA are promised UI behaviors with no implementing step (index.html out of scope, no progress channel on synchronous `/api/analyze_scene`). Scope tension deferred to the human.
13. §3.1 pins a concrete regex and §4 Rule E names a concrete function — code-level detail in a high-altitude plan.
14. "One tuple adds a route" is promised before 6.4.1 verifies the matcher can express the query-string/prefix conditions present in `do_GET`/`do_POST`.
15. §6.3.1 says "15 chat tests"; `test_chat.py` and the handoff record 16. Check gate 1's baseline table against the real count.

## Unassessed

1. Whether `index.html` hardcodes dimension names, improve options, or action types; not read (~2300 lines), deferred to 6.0.3/open Q3.
2. Whether `parse_json_robust`/`normalize_analysis` raise or silently zero a missing dimension rating; discovery delegated to 6.0.3.
3. Whether the `web_ui.py` if-chain uses conditions a `(method, matcher, handler)` tuple cannot express; 6.4.1 stop-and-report is the only safeguard.
4. Whether the HTTP handler can start on an ephemeral port without editing `web_ui.py`.
5. Whether `chat_prompt` enumerates action types (design review Note 7 was itself unassessed).
6. Whether any existing test exercises HTTP routes (B3's premise).
7. Whether adding guarded names changes the 12-name guarded set or 82-name facade surface beyond the four names in §8.
8. E5 provider adapters are deliberately unspecified until separate approval; call-path and free-tier adapter claims could not be assessed.

Skipped by reviewers: no frontend read, no gate/test execution. Risk: B1 and Note 1 would be confirmed or refined by one read of `index.html`.
