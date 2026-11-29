"""Generic Phase 3/4 helper: move a module's definitions out of studio.py.

Usage: python refactor_snapshots/rewrite_studio_module.py <module>
Adds a grouped unguarded re-export and leaves studio.__all__ unchanged.
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
module = sys.argv[1]
path = ROOT / "studio.py"
src = path.read_text(encoding="utf-8")
tree = ast.parse(src, filename="studio.py")
data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
names = sorted({d["name"] for d in data["definitions"] if d["destination"] == module})
assert names, module

remove = set()
for node in tree.body:
    if getattr(node, "name", None) in names:
        remove.update(range(node.lineno, node.end_lineno + 1))
assert remove, module
out = "".join(ln for i, ln in enumerate(src.splitlines(keepends=True), 1) if i not in remove)

block = f"\n# {module} helpers (unguarded; facade re-export).\nfrom {module} import (\n"
block += "".join(f"    {n},\n" for n in names)
block += ")\n"
anchor = "import llm\n"
assert anchor in out
out = out.replace(anchor, anchor + block, 1)
path.write_text(out, encoding="utf-8")
print(f"moved {len(names)} {module} definitions into {module}.py and re-exported them")
