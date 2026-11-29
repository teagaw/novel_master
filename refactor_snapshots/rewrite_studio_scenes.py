"""Phase 3.1: move scenes-owned definitions out of studio.py and re-export them."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
path = ROOT / "studio.py"
src = path.read_text(encoding="utf-8")
tree = ast.parse(src, filename="studio.py")
data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
names = sorted({d["name"] for d in data["definitions"] if d["destination"] == "scenes"})

remove = set()
for node in tree.body:
    if getattr(node, "name", None) in names:
        remove.update(range(node.lineno, node.end_lineno + 1))
out = "".join(ln for i, ln in enumerate(src.splitlines(keepends=True), 1) if i not in remove)

block = "\n# Scenes helpers (unguarded; facade re-export).\nfrom scenes import (\n"
block += "".join(f"    {n},\n" for n in names)
block += ")\n"
out = out.replace("import llm\n", "import llm\n" + block, 1)
path.write_text(out, encoding="utf-8")
print("removed", len(names), "scenes definitions; added grouped re-export")
