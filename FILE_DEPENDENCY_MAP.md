# FILE_DEPENDENCY_MAP.md — file-to-file feeding map

Built from the GitNexus window on 2026-12-05: project `novel_master`,
index `C:\Users\QQQ\.gitnexus\uploads\novel_master`, 2202 nodes / 3239 edges.
Cross-checked against the local import statements after the 2026-12-07 audit-fix
series; every application-module import edge below matches. Call edges are
resolved static calls only; dynamic dispatch and attribute calls can be missing.

## Layer model (who may import whom)

```
L6  web_ui.py
    cli.py
L5  import_pipeline.py
L4  chat.py              projects.py
L3  analysis.py          generation.py       hints.py
L2  canon.py             structure.py        events.py
L1  llm.py               scenes.py           skills.py      state.py
L0  core.py
exempt facade: studio.py
exempt script: backfill_events.py
```

Imports point downward only. `studio.py` (facade) and `backfill_events.py`
(script) are exempt. Nothing at L0–L4 imports `studio` or `web_ui`.

## Outgoing imports: what each file feeds from

| File | Imports |
| --- | --- |
| `core.py` | stdlib only |
| `llm.py` | `core` |
| `scenes.py` | `core` |
| `skills.py` | `core` |
| `state.py` | `core` |
| `events.py` | `core` |
| `structure.py` | `core` |
| `canon.py` | `core`, `state` |
| `analysis.py` | `canon`, `core`, `llm`, `state` |
| `generation.py` | `canon`, `core`, `events`, `llm`, `scenes`, `skills`, `state` |
| `hints.py` | `core`, `scenes` |
| `chat.py` | `core`, `events`, `skills`, `state` |
| `projects.py` | `core`, `skills` |
| `import_pipeline.py` | `chat`, `core`, `generation`, `llm`, `studio` |
| `web_ui.py` | `chat`, `core`, `generation`, `import_pipeline`, `llm`, `studio` |
| `cli.py` | `analysis`, `canon`, `chat`, `core`, `events`, `generation`, `llm`, `scenes`, `state` |
| `studio.py` | `analysis`, `canon`, `chat`, `cli`, `core`, `events`, `generation`, `hints`, `llm`, `projects`, `scenes`, `skills`, `state`, `structure` |
| `backfill_events.py` | `studio` |

## Incoming imports: who feeds from each file

| File | Imported by |
| --- | --- |
| `core.py` | `analysis`, `canon`, `chat`, `cli`, `events`, `generation`, `hints`, `import_pipeline`, `llm`, `projects`, `prompt_snapshot.py`, `scenes`, `skills`, `state`, `structure`, `studio`, `test_adversarial`, `test_adversarial_novels`, `test_chat`, `test_extensibility`, `test_fail_safes`, `test_studio`, `web_ui` |
| `llm.py` | `analysis`, `cli`, `generation`, `import_pipeline`, `studio`, `test_adversarial`, `test_adversarial_novels`, `test_analysis_context`, `test_characterization`, `test_extensibility`, `test_studio`, `web_ui` |
| `scenes.py` | `cli`, `generation`, `hints`, `studio` |
| `state.py` | `analysis`, `canon`, `chat`, `cli`, `generation`, `studio` |
| `skills.py` | `chat`, `generation`, `projects`, `studio` |
| `canon.py` | `analysis`, `cli`, `generation`, `studio`, `test_analysis_context` |
| `analysis.py` | `cli`, `studio`, `test_extensibility` |
| `events.py` | `chat`, `cli`, `generation`, `studio` |
| `generation.py` | `cli`, `import_pipeline`, `studio`, `test_extensibility`, `web_ui` |
| `hints.py` | `studio` |
| `projects.py` | `studio` |
| `structure.py` | `studio` |
| `chat.py` | `cli`, `import_pipeline`, `studio`, `web_ui` |
| `import_pipeline.py` | `test_analysis_context`, `test_characterization`, `test_extensibility`, `web_ui` |
| `web_ui.py` | `test_characterization`, `test_extensibility`, `test_studio` |
| `studio.py` | `backfill_events`, `check_facade.py`, `import_pipeline`, `prompt_snapshot.py`, `test_adversarial`, `test_adversarial_novels`, `test_analysis_context`, `test_characterization`, `test_chat`, `test_extensibility`, `test_fail_safes`, `test_studio`, `web_ui` |

## Call graph: what calls into what

File-level `CALLS` edges, self-edges removed.

| Caller | Calls into |
| --- | --- |
| `analysis.py` | `canon`, `core`, `llm` |
| `canon.py` | `core`, `state` |
| `chat.py` | `core`, `events`, `skills`, `state` |
| `cli.py` | `analysis`, `canon`, `chat`, `core`, `events`, `generation`, `llm`, `scenes`, `state` |
| `events.py` | `core` |
| `generation.py` | `canon`, `core`, `events`, `llm`, `scenes`, `skills`, `state` |
| `hints.py` | `core`, `scenes` |
| `import_pipeline.py` | `chat`, `generation`, `llm` |
| `llm.py` | `core` |
| `projects.py` | `core`, `skills` |
| `scenes.py` | `core` |
| `skills.py` | `core` |
| `state.py` | `core` |
| `structure.py` | `core` |
| `web_ui.py` | `chat`, `core`, `generation`, `llm` |

## Entry-to-exit flows

- **Web:** `web_ui.py` → `import_pipeline` / `generation` / `chat` → `llm`, `scenes`, `state`, `events` → `core`.
- **Terminal:** `cli.py` → `generation`, `chat`, `analysis`, `canon`, `events`, `scenes`, `state`, `llm` → `core`.
- **Compatibility:** `studio.py` re-exports all 14 implementation modules; it adds no runtime path of its own.
- **Script:** `backfill_events.py` → `studio` → facade surface.

## Change-impact ranking

Highest fan-in first, from the import graph.

1. `core.py` — imported by 23 files. Any change is global.
2. `llm.py` — imported by 12 files. Transport and frozen `API_KEY` / `BASE_URL`.
3. `state.py` — imported by 6 files.
4. `scenes.py` and `skills.py` — imported by 4 files each.
5. `canon.py`, `analysis.py`, `events.py`, `generation.py` — imported by 3–4 files each.
6. `hints.py`, `projects.py`, `structure.py` — imported only by the facade outside their own layer. `chat.py` is also imported by `cli`, `import_pipeline`, and `web_ui`.
7. `import_pipeline.py`, `web_ui.py` — top consumers; changing them affects nothing below.

## Tests and scripts

- `test_extensibility.py` → `analysis`, `core`, `generation`, `import_pipeline`, `llm`, `studio`, `web_ui`.
- `test_characterization.py` → `core`, `import_pipeline`, `llm`, `studio`, `web_ui`.
- `test_analysis_context.py` → `canon`, `import_pipeline`, `llm`, `studio`.
- `test_studio.py` → `core`, `llm`, `studio`, `web_ui`.
- `test_adversarial*.py`, `test_chat.py`, `test_fail_safes.py` → `core`, `llm`, `studio`.
- `test_relocation.py` → `refactor_snapshots/gates_phase2.py`.
- `refactor_snapshots/prompt_snapshot.py` → `core`, `studio`.
- `refactor_snapshots/check_facade.py` → `studio`.

## Reproduce in the GitNexus window

Open `http://localhost:4747`, click **Query**, paste, then Ctrl+Enter twice
(first updates state, second runs) or press Ctrl+Enter then click Run.

```cypher
MATCH (a:File)-[:CodeRelation {type:'IMPORTS'}]->(b:File)
RETURN a.filePath AS importer, collect(b.filePath) AS imports
ORDER BY importer
```

```cypher
MATCH (a:Function)-[:CodeRelation {type:'CALLS'}]->(b:Function)
RETURN a.filePath AS caller, collect(DISTINCT b.filePath) AS callees
ORDER BY caller
```

## Limits

- The index is of an uploaded copy, not the Desktop working tree. The
  import edges match local HEAD `a8b3774`; re-index after code moves.
- 88 import edges were returned; 3239 total graph edges. The map shows
  file-level dependencies, not every node.
- `CALLS` edges only include statically resolved calls. Calls through
  variables, `getattr`, or framework dispatch are not listed.
