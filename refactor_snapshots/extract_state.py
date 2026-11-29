"""Phase 3.3 helper: extract state.py from studio.py, verbatim bodies."""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
module = "state"
src = (ROOT / "studio.py").read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")

data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
names = sorted({d["name"] for d in data["definitions"] if d["destination"] == module})
print(module, "names:", names)

segments = [(n.lineno, "".join(lines[n.lineno - 1:n.end_lineno]))
            for n in tree.body if getattr(n, "name", None) in names]
segments.sort(key=lambda x: x[0])
assert len(segments) == len(names)

loads = set()
for _, seg in segments:
    for n in ast.walk(ast.parse(seg)):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            loads.add(n.id)
print("loads:", sorted(loads & {"json", "re", "os", "Path", "kb_path", "core", "llm", "scenes"}))

header = '''"""Character-state IO and event-log rebuild helpers.

Extracted verbatim from studio.py in Phase 3.3. Imports only core (downward);
no guarded names are owned here.
"""
import json

from core import kb_path


'''
body = "\n\n".join(seg.rstrip() for _, seg in segments) + "\n"
out = header + body + "\n__all__ = [\n" + "".join(f'    "{n}",\n' for n in names) + "]\n"
(ROOT / f"{module}.py").write_text(out, encoding="utf-8")
print("wrote", f"{module}.py", len(out.splitlines()), "lines")
