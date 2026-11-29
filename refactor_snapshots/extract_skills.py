"""Phase 3.2 helper: extract skills.py from studio.py, verbatim bodies."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "studio.py").read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")

data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
names = sorted({d["name"] for d in data["definitions"] if d["destination"] == "skills"})
print("skills names:", len(names), names)

segments = []
for node in tree.body:
    if getattr(node, "name", None) in names:
        segments.append((node.lineno, "".join(lines[node.lineno - 1:node.end_lineno])))
segments.sort(key=lambda x: x[0])
assert len(segments) == len(names)

loads = set()
for _, seg in segments:
    for n in ast.walk(ast.parse(seg)):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            loads.add(n.id)
print("loads:", sorted(loads & {"json", "re", "os", "Path", "atomic_write", "kb_path",
                                  "core", "llm", "scenes"}))

header = '''"""Skill file loading and prompt-block assembly.

Extracted verbatim from studio.py in Phase 3.2. Imports only core (downward);
no guarded names are owned here. Skills are also an existing data-only
extension point: adding a markdown file is enough to register a skill.
"""
from pathlib import Path

from core import atomic_write, kb_path


'''
body = "\n\n".join(seg.rstrip() for _, seg in segments) + "\n"
out = header + body + "\n__all__ = [\n" + "".join(f'    "{n}",\n' for n in names) + "]\n"
(ROOT / "skills.py").write_text(out, encoding="utf-8")
print("wrote skills.py", len(out.splitlines()), "lines")
