# Novel Master repository split — design

Status: design, awaiting human approval. No repository has been created yet.

## Intent and why

`products/novel_master/` is a complete product with its own code, data, tests, gates, plans and review history, but it lives inside the Just Money monorepo. The human wants it as its own repository so it can evolve independently, including the planned reference-library / reader-judgment work. The approval trail and the plans that produced the current code must travel with it; losing them would make the gated commits meaningless.

## Goals

- Create a new local-only Git repository at `C:\Users\QQQ\Desktop\NOVEL MASTER`.
- Preserve the 65 commits that touch `products/novel_master/`, including all Phase 6 baseline, feature and fix commits.
- Make every relevant plan and review a tracked file in the new repository.
- Leave the Just Money repository and its working tree unchanged.
- Re-run the full gate suite in the new repository and show it green.

## Non-goals

- No GitHub remote, no push, no publishing. A remote is a separate later decision.
- No product changes, no new features, no dependency changes in the code itself.
- No deletion or rewriting of history in Just Money.
- No changes to the external backup of `projects/`.

## Constraints found

- 65 commits touch `products/novel_master/`; 236 files are tracked there.
- No module outside `products/novel_master/` imports it.
- Only `docs/superpowers/plans/Novel Studio Modularization Plan v5.md` is tracked outside the product directory; Phase 6 plans v1–v6, reviews v1–v6, the design review, the handoff brief and the modularization reviews are untracked in the main checkout and must be copied explicitly.
- Some files hardcode the old absolute path: `README.md`, `REFACTOR_NOTES.md`, `implementation_readiness_report.md`, and `refactor_snapshots/gates_phase2.py` (gate 12 backup path).
- Three files under `projects/` are intentionally dirty in the current checkout and match the external backup. `git subtree split` would carry the committed versions instead, which would make gate 12 fail in the new repository.

## Approaches considered

1. **`git subtree split` into a new repository.** Produces a synthetic branch containing only the product directory's history; the original repository is untouched. Chosen.
2. **Copy the current files into a fresh repository.** Fast, but discards all 65 commits and the approval trail.
3. **`git filter-repo` in a throwaway clone.** Also preserves history, but rewrites commits and is destructive if done in place; no advantage over approach 1 here.

## Decisions

- **Split point:** current `phase6/extensibility` HEAD in the worktree (`3bddc0f` at design time), which includes every Phase 6 step and the final review fixes.
- **History:** `git subtree split --prefix=products/novel_master -b novel-master-history` run in the worktree. The new repository fetches that branch as its starting history, then drops the temporary source reference. Just Money keeps its own history and branch untouched.
- **Layout in the new repository:** the product files move from `products/novel_master/` to the repository root, because `BASE = Path(__file__).parent` assumes the code and its data sit together. Plans and reviews go under `docs/superpowers/plans/` and `docs/superpowers/reviews/`, the handoff under `docs/superpowers/`, and this design under `docs/superpowers/specs/`. All of them are committed, which is what "trackable" means here.
- **Frozen data:** the three frozen `projects/` files are copied from the current checkout into the new repository and committed once as the initial data baseline. From that commit onward they are frozen and never staged again. This preserves gate 12's checksum; leaving them out would break it.
- **Absolute paths:** actionable path text (`README.md` instructions, gate 12's backup location) is made relative or configurable. Gate 12 accepts the backup directory from an environment variable, with the current machine path as fallback. Historical records in `REFACTOR_NOTES.md` and review reports are left as historical text; rewriting them would falsify what was recorded.
- **AGENTS.md:** the new repository gets a small project guide covering the frozen data, gate commands, no server on 8765, and no new dependencies. It does not claim a GitNexus index, because the new repository is not indexed.
- **Documentation scope:** bring every `docs/superpowers/plans/Novel Studio*`, `docs/superpowers/plans/Phase 6*`, `docs/superpowers/reviews/` file and subdirectory (including `phase6_plan_v1_egm/`), `docs/superpowers/PHASE6_HANDOFF.md`, and `docs/superpowers/specs/`. Leave unrelated product docs (`2026-06-13-*`, `2026-11-18-home-page.md`, `p2a-agent-plan/`) in Just Money. This is my call: "plans and reviews" means the Novel Studio approval trail, not every document in the monorepo.
- **Gate 9/11:** fixing it is in scope. After the move, `ROOT.parent.parent` is not a repository, so the gate would pass without checking anything. The new repository's copy must run `git status` from its own root and exempt frozen paths without the `products/novel_master/` prefix, plus assert the status command actually ran. A vacuous green is not acceptable.
- **Desktop shortcut:** repointing is in scope. If a desktop shortcut or launcher targets the Just Money path, update it to the new repository so the documented launch still works. This is the only permitted change outside the new repository; record the old and new targets in the verification file.
- **Verification record:** gate results go into a new `docs/superpowers/RELOCATION_VERIFICATION.md` in the new repository. Historical `REFACTOR_NOTES.md` and review reports stay as written; appending a new section to them would blur what was recorded at the time.
- **Verification:** in the new repository, run the full gate suite — pytest, prompt snapshot, structural gates, facade, entry-point replay, header checker — plus the `projects/` checksum and a check that every plan and review in the scope above is tracked.

## Left to the builder

- Exact git commands and commit messages; the temp branch name may change if it collides.
- The environment-variable name for the backup directory.
- The precise order in which plan/review files are copied and committed.
- Whether to add a `.gitignore` entry for local scratch files.

## Acceptance

- `C:\Users\QQQ\Desktop\NOVEL MASTER` is a Git repository with no remote.
- `git log --oneline` shows the imported Phase 6 commits, not a single snapshot commit.
- Every copied plan and review appears in `git ls-files`.
- The full gate suite is green, with the same checksum as the original backup.
- Just Money's branch, worktree and uncommitted files are unchanged.
