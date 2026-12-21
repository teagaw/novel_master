**What this proposes**
Novel Studio is a local desktop authoring app; this design adds a "learning" loop in which the author's own edits and ratings become evidence, stored as append-only JSONL signals and a versioned lesson store in a top-level `learning/` directory (outside `projects/`, git-ignored) so the existing regression gates stay green. A single selector in `skills.py` replaces today's uncapped always-on skill concatenation with an 8,000-character, whole-item block that reports applied/excluded ids and a fingerprint per call, and every model run records that fingerprint. Chapters become the sole analysis unit, receive all submitted text (with a 100,000-character guard), and are renamed `analyze_chapter`. Lessons move through `candidate`/`active`/`retired` via an immutable-version file plus a manifest pointer and approval record, and may only be promoted if the author prefers the treatment in 8 of 10 pinned pre/post pairs, with contaminated evidence excluded. Distillation is deferred until a hand-written lesson (G12) wins that comparison, otherwise the build stops.

**How the existing system works, per this document**
Skills live in `projects/default/skills/`, all 30 declared `trigger: always`, and `skills_prompt_block` concatenates them uncapped (~17.3 KB per call). Accepted proposals overwrite the pre-edit snapshot via `apply_reconciliation`, `save_feedback` overwrites one rating file per scene, and cached analyses are returned by `load_analysis` without rechecking the skill signature. Gates 9/11 fail on any dirty file under `projects/` or listed config/`skills/*.md` paths, and gate 12 hashes 125 files under `projects/`; analysis embeds only `scene_text[:12000]`, though `analyze_novel` is named for a whole novel; `parts → chapters → scenes` already exists in `structure.py`.

## Findings

1. **Blocker** — Gate Impact table (163–172) and G4 (43): gates 2, 3, 5, 9, 11, 12, 13, 16, 17, 26 carry the entire safety argument but are never defined, and the `AGENTS.md` link lists commands, not per-gate checks. A reader cannot judge "unchanged" or know what gates 3/5/13/16/17 inspect after `learning.py` joins `REFACTOR_MAP.md`.

2. **Blocker** — Records (104–128) vs G3 (42): G3 requires one ledger record "for every rating," but only the reconcile-shaped Signal schema is shown; no rating record shape, fields, or join key is specified beyond `post_sha256`.

3. **Blocker** — G7/G8/G9 (46–48, 161): contaminated fixed-set entries are excluded from a lesson's test, yet thresholds stay "8 of 10" and "7 of 10" with no denominator rule. The document cannot be followed once a pair is dropped.

4. **Major** — "the curation commit" (24, 44, 176): load-bearing but undefined; G5's counts and cap are "confirmed or revised" by a measurement whose owner, timing, and artifact are never stated.

5. **Major** — One prompt selector (44, 77, 138–145): `build_context_block`'s `target` values, "scope," the source of per-lesson `priority`, and what the fingerprint hashes are all unstated, so neither the return dict nor ordering is verifiable.

6. **Major** — Analysis cache (145, R12 at 214, CUJ 4 at 243): `load_analysis` "marks a mismatch `stale`; no write to `projects/`," but where cached analyses live is never said, leaving the no-write claim uncheckable.

7. **Major** — G9 (48, 161): "must quote the passage the author changed" assumes one passage per pair; a scene edit is usually several, and no rule covers multi-passage or full-rewrite pairs.

8. **Major** — Problem (26) vs Capture points (153): the problem names `apply_reconciliation` as the overwrite, the fix names `scenes.save_snapshot`; the reader must infer the routing on which the only capture hook depends.

9. **Major** — Prompt governance (149): "The reading is approved at this gate" has no clear antecedent (gate 2? this review?), yet it is the sole basis for narrowing the prompt-freeze rule.

10. **Major** — G7/N9 (46, 63): model findings become "hypotheses with a provenance tag," but no store, record type, or field for hypotheses is defined anywhere in Records or Storage layout.

11. **Nit** — G8 (47): "ties are recorded" but not counted; with 10 pairs and 8 required, a tie's arithmetic effect is unstated.

12. **Nit** — 81 and 153: "every edge stays downward" and "`/api/save_scene` with audit" rely on project conventions that are neither stated nor linked.

Skipped: nothing outside the file was consulted, as required. Risk: the document's strongest sections (problem statement, gates argument) depend on numbered gates the reader must take on faith; if the host has the gate numbering elsewhere, findings 1 and 4 shrink.
