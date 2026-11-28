"""Phase 0.8: record safe, repeatable entry-point smokes.

Writes refactor_snapshots/entry_points.json. Phase 4 gate 20 replays these.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "refactor_snapshots" / "entry_points.json"

GUARD = (
    "import builtins, runpy\n"
    "def _interrupt(*a, **k):\n"
    "    raise KeyboardInterrupt\n"
    "builtins.input = _interrupt\n"
    'runpy.run_path("studio.py", run_name="__main__")\n'
)


def run(name, argv):
    env = os.environ.copy()
    env["OPENROUTER_API_KEY"] = ""
    env["OPENROUTER_API_KEYS"] = ""
    proc = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True,
                          timeout=60, env=env)
    return {
        "name": name,
        "command": " ".join(argv),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
    }


records = [
    run("import_studio", [sys.executable, "-c", "import studio"]),
    run("guard_keyboard_interrupt", [sys.executable, "-c", GUARD]),
]

payload = {
    "documented_entry_point": "python studio.py (README.md line 20)",
    "records": records,
    "sigint_note": (
        "Real console Ctrl+C delivery is unavailable in this non-interactive shell "
        "(GenerateConsoleCtrlEvent is a no-op here). The guard path was exercised by "
        "raising KeyboardInterrupt from input() in a fresh subprocess."
    ),
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
for r in records:
    print(r["name"], "rc=", r["returncode"])
    print("  stdout:", repr(r["stdout"]))
    if r["stderr"]:
        print("  stderr:", repr(r["stderr"]))
