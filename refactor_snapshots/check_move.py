"""Verify a Phase 3/4 module's moved bodies are byte-identical to HEAD studio.py."""
import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
module = sys.argv[1]
old = subprocess.run(["git", "show", "HEAD:products/novel_master/studio.py"],
                     cwd=ROOT.parent.parent, capture_output=True, text=True,
                     encoding="utf-8").stdout
new = (ROOT / f"{module}.py").read_text(encoding="utf-8")

def defs(src):
    lines = src.splitlines(keepends=True)
    return {n.name: "".join(lines[n.lineno - 1:n.end_lineno]).rstrip()
            for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}

o, n = defs(old), defs(new)
assert set(n) <= set(o), sorted(set(n) - set(o))
bad = [k for k in n if o[k] != n[k]]
print(f"{module}: {len(n)} functions compared, {len(n)-len(bad)} byte-identical, different={bad}")
assert not bad, bad
print("MOVE PURITY PASS:", module)
