"""Phase 3.1 helper: extract scenes.py from studio.py, verbatim bodies."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "studio.py").read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")

data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
names = sorted({d["name"] for d in data["definitions"] if d["destination"] == "scenes"})
print("scenes names:", len(names), names)

segments = []
for node in tree.body:
    name = getattr(node, "name", None)
    if name in names:
        segments.append((node.lineno, "".join(lines[node.lineno - 1:node.end_lineno])))
segments.sort(key=lambda x: x[0])
assert len(segments) == len(names)

loads = set()
for _, seg in segments:
    for n in ast.walk(ast.parse(seg)):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            loads.add(n.id)
print("external-ish loads:", sorted(loads & {"json", "re", "os", "datetime", "timezone",
                                              "kb_path", "atomic_write", "sha256_file",
                                              "project_base", "core", "llm", "subprocess"}))

header = '''"""Scene file IO and retrieval helpers.

Extracted verbatim from studio.py in Phase 3.1. Owns scene/feedback files,
edit detection, retrieval, snapshots, and git commit of accepted scenes.
Imports only core (downward); no guarded names are owned here.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from core import atomic_write, kb_path, project_base, sha256_file


'''
body = "\n\n".join(seg.rstrip() for _, seg in segments) + "\n"
out = header + body + "\n__all__ = [\n" + "".join(f'    "{n}",\n' for n in names) + "]\n"
(ROOT / "scenes.py").write_text(out, encoding="utf-8")
print("wrote scenes.py", len(out.splitlines()), "lines")
