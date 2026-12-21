# Round 3 — Design Critic stage report

**Reviewer:** `egm-design` (fresh session)
**Target:** `docs/superpowers/learning_system/design_draft.md`, revision 4, lines 1–422
**Standard:** `AGENTS.md` three-element blocker test
**Result:** 3 blockers, 4 notes, 5 unassessed.

## Blockers

### D1. The reconciliation capture seam reads the wrong text and then skips itself

- **Step:** `generation.py` bullet (line 310) says `apply_reconciliation` reads the scene file before the apply as `pre` "(not the snapshot)" and after as `post`, then calls `record_edit` before `save_snapshot` at `generation.py:243`. `learning.py` bullet (line 288) says a call with `pre_sha256 == post_sha256` and no existing signal is skipped and returns `None`.
- **Failure path:** `apply_reconciliation` (`generation.py:223–250`) only appends events, rebuilds state, and refreshes meta/snapshot; it never edits `scene_NN.md`. So `pre` and `post` are the same bytes on every call, `record_edit` always returns `None`, and G3's record for every apply (including reject-all) is never written. The pre-edit draft lives in the snapshot, which line 243 overwrites; line 310's "not the snapshot" is backwards.
- **Gate:** no gate reads `learning/`; the planned tests call `record_edit` directly or assert the retry appends nothing, and no test asserts that an accepted or rejected apply emits a signal.
- **Parent verification:** confirmed against `generation.py:179–180` (original = snapshot, edited = scene file) and `generation.py:229–243`.

### D2. The fixed set is pinned before curation, but the harness defines the control arm two incompatible ways

- **Step:** delivery step 1 pins the ten pairs from the current prompt; step 2 curates; step 4 runs G12. Evaluation (line 183) requires the control arm's rendered pre-selector block hash to equal the pinned `control_block_sha256`. Harness bullet (line 294) says `run` rebuilds both arms from stored inputs with `include=[]`; Evaluation (line 185) says the harness sends stored `messages` to both arms.
- **Failure path:** rebuilding the control block from the live curated corpus changes the block after step 2, so every pair fails the hash and G12 is `incomplete`; replaying stored `messages` passes the hash but measures the pre-curation block, so a promotion decision can invert once live. R14's before/after curation comparison has no executable mechanism.
- **Gate:** `--self-check` catches the invalid-pair branch at step 3; the replay branch passes self-check, and no test compares the eval block with the live curated block.

### D3. Gate 2's lesson fixture is written to a root the selector does not read

- **Step:** gate impact (line 191) and the `prompt_snapshot.py` bullet (line 326) write a static lesson under the temp root; `core.py` bullet (line 304) keeps `LEARNING_ROOT` independent of `core.BASE`; `skills.py` bullet (line 306) reads `core.LEARNING_ROOT` at call time.
- **Failure path:** `build()` only sets `core.BASE = tmp` today; if the implementation follows that shape, the lesson fixture under `tmp` is never read and gate 2 pins a block with no lesson. If the selector is called without redirecting `LEARNING_ROOT`, it reads the repo's git-ignored `learning/` and the gate depends on untracked local state.
- **Gate:** gate 2 is the only prompt pin; the failure mode is a passing gate; no test asserts the fixture lesson appears in the gate-2 render.
- **Parent verification:** the plan's `prompt_snapshot.py` bullet does say "set `core.LEARNING_ROOT = tmp / "learning"`" and "assert the selector returns the fixture". The reviewer's step description omits that sentence and describes the current `build()` instead. **Contested as written; the plan already contains the fix.** The only open question is whether `core` is already imported when `build()` runs, which the reviewer lists as unassessed.

## Notes

1. **Chapter run record lacks selector fields** (lines 314 vs 306/125). The chapter record needs `fingerprint`/`applied`/`excluded`, but line 94 is specified as the string-only wrapper. Local call swap; nothing reads `runs.jsonl` yet.
2. **Chat 8,000 slice can cut core in the overage case** (lines 316 vs 167). Only when core alone exceeds 8,000; the mismatch is visible in the record.
3. **Analysis storage claim is wrong** (line 167): analyses live in `scene_NN_meta.json` under `meta["analysis"]`, not `scene_NN_analysis.json`. A new file under `projects/` would fail gate 12, so it cannot ship silently.
4. **Header still says revision 3** (line 4). No code or gate consequence.

## Unassessed

- Whether `prompt_snapshot.py` can set `NOVEL_MASTER_LEARNING_ROOT` before `core` is imported; `build()` imports core inside the function, but the gate runner may have imported it already.
- Whether gate 13b / `guarded_names.json` requires the three new `core` globals.
- Whether `/api/apply_proposals` clients send `accepted: false` or omit the key; `apply_reconciliation:229` defaults a missing key to accepted.
- Gate 2's baseline entry format and update procedure; `skills_curation.md`'s classification and size estimates.
- No gate run and no harness prototype.
