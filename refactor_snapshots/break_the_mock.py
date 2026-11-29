"""Break-the-mock check for Phase 2.1 moved patch targets.

Mutates test sources in place, runs pytest, then restores from an in-memory
backup in a finally block. Broken values stay under tmp_path, so no project
data can be touched.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = sys.argv[1]

files = sorted(ROOT.glob("test_*.py"))
backup = {p: p.read_text(encoding="utf-8") for p in files}
counts = {}


def run():
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cov"],
                          cwd=ROOT, capture_output=True, text=True)
    tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    return proc.returncode, tail


try:
    if TARGET == "BASE":
        old = 'monkeypatch.setattr(core, "BASE", tmp_path)'
        new = 'monkeypatch.setattr(core, "BASE", None)'
        for p in files:
            s = backup[p]
            counts[p.name] = s.count(old)
            p.write_text(s.replace(old, new), encoding="utf-8")
        print("mutated BASE sites:", sum(counts.values()))
    elif TARGET == "CONFIG":
        old = '''    monkeypatch.setattr(core, "CONFIG", {
        "showrunner_model": "test-showrunner",
        "auditor_model": "test-auditor",
        "max_tokens_showrunner": 200,
        "max_tokens_auditor": 200,
        "temperature": 0.7,
    })'''
        new = '    monkeypatch.setattr(core, "CONFIG", {})'
        p = ROOT / "test_characterization.py"
        s = backup[p]
        assert old in s, "CONFIG block not found"
        p.write_text(s.replace(old, new), encoding="utf-8")
        print("mutated CONFIG sites: 1")
    else:
        raise SystemExit("target must be BASE or CONFIG")

    rc, tail = run()
    print("pytest rc:", rc)
    print("pytest tail:", tail)
    if TARGET == "BASE":
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cov"],
                              cwd=ROOT, capture_output=True, text=True)
        failed = [ln.split("::")[-1].split()[0] for ln in proc.stdout.splitlines()
                  if ln.startswith("FAILED ")]
        print("failed tests:", ",".join(sorted(failed)))
    if rc == 0:
        print("BREAK-THE-MOCK FAIL: suite still green with broken", TARGET)
    else:
        print("BREAK-THE-MOCK PASS: suite fails with broken", TARGET)
finally:
    for p, s in backup.items():
        p.write_text(s, encoding="utf-8")
    print("test sources restored")
