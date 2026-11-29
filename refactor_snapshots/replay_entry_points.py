"""Phase 4.w: replay the 0.8 entry points and compare with the baseline."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "refactor_snapshots" / "entry_points.json"
saved = BASE.read_text(encoding="utf-8")
try:
    proc = subprocess.run([sys.executable, "refactor_snapshots/entry_point_smoke.py"],
                          cwd=ROOT, capture_output=True, text=True)
    print("harness rc:", proc.returncode)
    now = json.loads(BASE.read_text(encoding="utf-8"))
    old = json.loads(saved)
    same = now["records"] == old["records"]
    print("records identical:", same)
    for r in now["records"]:
        print(" ", r["name"], "rc=", r["returncode"], "stdout_tail=",
              repr(r["stdout"].strip().splitlines()[-1] if r["stdout"].strip() else ""))
    print("GATE 20 PASS" if same else "GATE 20 FAIL: entry-point output changed")
finally:
    BASE.write_text(saved, encoding="utf-8")
    print("baseline entry_points.json restored")
