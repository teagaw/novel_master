"""Phase 3.4 guard exemption check for canon_context."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
p = ROOT / "test_analysis_context.py"
s = p.read_text(encoding="utf-8")
old = '''    def fake_canon():
        return "DUSKPORT LORE ABOUT MAREN AND WARDENS", [{"name": "Maren"}], {}, [{"scene": 1}]'''
new = '''    def fake_canon():
        raise RuntimeError("BROKEN GUARD MOCK")'''
assert old in s
try:
    p.write_text(s.replace(old, new), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cov",
                           "test_analysis_context.py::test_analyze_chapter_ignores_active_project_canon"],
                          cwd=ROOT, capture_output=True, text=True)
    tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    print("guard pytest rc:", proc.returncode, tail)
    print("EXPECTED EXEMPTION: guard not called, test still green" if proc.returncode == 0
          else "UNEXPECTED: guard was called")
finally:
    p.write_text(s, encoding="utf-8")
    print("test source restored")
