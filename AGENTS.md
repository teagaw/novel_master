# Novel Master — project guide

This repository is the Novel Studio backend and its data. It was split from Just Money with full history; see `docs/superpowers/RELOCATION_VERIFICATION.md` once written.

## Hard rules

- The three files under `projects/default/` recorded in `REFACTOR_NOTES.md` are frozen: never stage or edit them. They are the accepted data baseline and gate 12 proves their checksum.
- Run every command from this repository root. `core.BASE` is `Path(__file__).parent`, so the code and its data must stay together.
- Do not start the web server on port 8765 during gate runs.
- No new dependencies. `requirements.txt` is `httpx`, `python-dotenv`, `pytest`.
- Prompts are frozen outside a human-approved baseline commit. Gate 2 selects a baseline by the SHA-256 of the shipped `extensions.json`.
- No GitNexus index is configured for this repository. Any inherited index instructions from Just Money do not apply.

## Gate commands

```powershell
python -m pytest -q -p no:cov
python refactor_snapshots/prompt_snapshot.py
python refactor_snapshots/gates_phase2.py
python refactor_snapshots/check_facade.py
python refactor_snapshots/replay_entry_points.py
$mods = (Get-ChildItem -Path . -Filter *.py | Where-Object { $_.Name -notlike 'test_*' } | ForEach-Object { $_.Name })
python refactor_snapshots/check_headers.py $mods
```

`NOVEL_MASTER_BACKUP` overrides the external backup directory used by gate 12.

## History and documents

Plans, reviews and the handoff brief live under `docs/superpowers/`. They are tracked and are the authority for why the code looks the way it does.
