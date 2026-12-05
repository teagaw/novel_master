# Repository relocation verification

Date: 2026-12-05.

## Move

- Source: worktree `C:\Users\QQQ\.local\share\opencode\worktree\f72fe4\phase6-extensibility`, branch `phase6/extensibility`.
- Method: `git subtree split --prefix=products/novel_master -b novel-master-history`, fetched into a new repository at `C:\Users\QQQ\Desktop\novel_master`.
- Imported product history: 65 commits. The new repository has no remote.
- The target path uses the user's spelling `novel_master`; the design doc used `NOVEL MASTER`. The user's path wins.

## Tracked documents

`git ls-files docs/superpowers` lists 30 files: Novel Studio modularization plans and Phase 6 plans v1–v6, top-level reviews, the `phase6_plan_v1_egm/` directory, the handoff brief, the split design and this verification file. Unrelated monorepo plans and `p2a-agent-plan/` were left in Just Money.

## Frozen data and gate 12

The three frozen files were copied from the source worktree and committed once as the new baseline:

- `projects/default/kb/characters/state.json`
- `projects/default/scenes/scene_28_meta.json`
- `projects/default/usage_log.jsonl`

Gate 12 passes with `30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f` over 125 files. The backup directory is configurable through `NOVEL_MASTER_BACKUP`; the fallback is the original machine path. Those three files have not been staged since the baseline commit.

## Line-ending fix

After the split, Git rewrote `extensions.json` line endings and gate 2 rejected its new SHA-256 (`b5d551d1…`). The exact approved bytes were restored, SHA-256 `1f2a440218394b7f44d6a5eeb4f0787140cce4de150261a960a467c151afde7e`, and `.gitattributes` marks the byte-sensitive files as `-text` so future checkouts cannot change them. Gate 2 then matched `[clarify_pov]`.

## Shortcut

`C:\Users\QQQ\Desktop\Novel Studio.lnk` pointed to `C:\Users\QQQ\Desktop\Novel Studio.bat`, whose working directory was `C:\Users\QQQ\Desktop\JUST MONEY\products\novel_master`. Both were updated to `C:\Users\QQQ\Desktop\novel_master`; the `.lnk` working directory and the `.bat` `cd /d` line now point to the new repository.

## Gate results

- `python -m pytest -q -p no:cov` → 112 passed, 1 deselected.
- `python refactor_snapshots/prompt_snapshot.py` → baseline matches `[clarify_pov]`, `analysis_prompt` hash `8d52b1b9fd55eed682a67f2969720cf2edc177adcf1a8d39096f5d627af12322`.
- `python refactor_snapshots/gates_phase2.py` → all gates pass, no failed gates.
- `python refactor_snapshots/check_facade.py` → all checks pass.
- `python refactor_snapshots/replay_entry_points.py` → GATE 20 PASS, records identical.
- `python refactor_snapshots/check_headers.py <18 modules>` → PASS.
- Port 8765 not listening during verification.

Just Money's branch, worktree and uncommitted files were left as they were; the split created a local branch there but did not change the checkout.
