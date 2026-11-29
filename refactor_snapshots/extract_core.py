"""Phase 2.1 helper: extract the verbatim core.py definitions from studio.py."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "studio.py").read_text(encoding="utf-8")
tree = ast.parse(src, filename="studio.py")
lines = src.splitlines(keepends=True)

data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
core_names = {d["name"] for d in data["definitions"] if d["destination"] == "core"}
print("core names:", len(core_names), sorted(core_names))

segments = []
for node in tree.body:
    name = None
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        name = node.name
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                name = t.id
    if name in core_names:
        start, end = node.lineno - 1, node.end_lineno
        segments.append((node.lineno, "".join(lines[start:end])))
segments.sort(key=lambda x: x[0])
assert {ast.parse(seg).body[0].name if hasattr(ast.parse(seg).body[0], "name") else
        ast.parse(seg).body[0].targets[0].id for _, seg in segments} == core_names

# Names actually loaded in the moved bodies, to pick imports.
loads = set()
for _, seg in segments:
    for n in ast.walk(ast.parse(seg)):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            loads.add(n.id)
print("loads:", sorted(loads))

header = ('"""Core state and stdlib-only helpers.\n\n'
          'Extracted verbatim from studio.py in Phase 2.1. Owns BASE, CONFIG,\n'
          'EVENT_LOG_LOCK, DIMENSION_KEYS, IMPROVE_OPTIONS, and the path helpers.\n'
          'No project imports; no environment reads. Guarded names are read as\n'
          'core.<name> by every consumer.\n'
          '"""\n'
          'import hashlib\n'
          'import json\n'
          'import os\n'
          'import re\n'
          'import tempfile\n'
          'import threading\n'
          'from datetime import datetime, timezone\n'
          'from pathlib import Path\n\n\n')

body = "\n\n".join(seg.rstrip() for _, seg in segments) + "\n"
all_names = sorted(core_names)
all_block = "__all__ = [\n" + "".join(f'    "{n}",\n' for n in all_names) + "]\n"
out = header + body + "\n\n" + all_block
(ROOT / "core.py").write_text(out, encoding="utf-8")
print("wrote core.py", len(out.splitlines()), "lines")
