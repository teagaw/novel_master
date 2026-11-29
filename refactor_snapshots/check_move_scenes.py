"""Verify Phase 3.1 moved bodies are byte-identical to the pre-step studio.py."""
import ast
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
old = subprocess.run(["git", "show", "HEAD:products/novel_master/studio.py"],
                     cwd=ROOT.parent.parent, capture_output=True, text=True,
                     encoding="utf-8").stdout
new = (ROOT / "scenes.py").read_text(encoding="utf-8")

def defs(src):
    lines = src.splitlines(keepends=True)
    tree = ast.parse(src)
    out = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            out[node.name] = "".join(lines[node.lineno - 1:node.end_lineno]).rstrip()
    return out

o, n = defs(old), defs(new)
assert set(n) <= set(o), sorted(set(n) - set(o))
bad = [k for k in n if o.get(k) != n[k]]
print("functions compared:", len(n))
print("byte-identical:", len(n) - len(bad))
print("different:", bad)
assert not bad, bad
print("MOVE PURITY PASS")
