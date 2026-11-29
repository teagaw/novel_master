"""Break-the-mock for Phase 2.2: make every llm_call fake raise."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
files = sorted(ROOT.glob("test_*.py"))
backup = {p: p.read_text(encoding="utf-8") for p in files}
needle = 'monkeypatch.setattr(llm, "llm_call",'
replacement = ('monkeypatch.setattr(llm, "llm_call", '
               'lambda *a, **k: (_ for _ in ()).throw(RuntimeError("BROKEN MOCK")))')
count = 0
try:
    for p in files:
        lines = backup[p].splitlines(keepends=True)
        out = []
        for ln in lines:
            if needle in ln:
                indent = ln[:len(ln) - len(ln.lstrip())]
                out.append(indent + replacement + "\n")
                count += 1
            else:
                out.append(ln)
        p.write_text("".join(out), encoding="utf-8")
    print("mutated llm_call sites:", count)
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cov"],
                          cwd=ROOT, capture_output=True, text=True)
    tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    print("pytest rc:", proc.returncode)
    print("pytest tail:", tail)
    failed = [ln.split("::")[-1].split()[0] for ln in proc.stdout.splitlines()
              if ln.startswith("FAILED ")]
    print("failed tests:", ",".join(sorted(failed)))
    print("BREAK-THE-MOCK PASS" if proc.returncode else "BREAK-THE-MOCK FAIL: suite still green")
finally:
    for p, s in backup.items():
        p.write_text(s, encoding="utf-8")
    print("test sources restored")
