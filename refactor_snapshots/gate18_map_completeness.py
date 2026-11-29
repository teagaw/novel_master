"""Gate 18: every top-level definition/assignment in studio.py is in REFACTOR_MAP.md."""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / "REFACTOR_MAP.md"
SRC = ROOT / "studio.py"

text = MAP.read_text(encoding="utf-8")
blocks = re.findall(r"```json\n(.*?)\n```", text, flags=re.S)
definitions = None
layers = None
for b in blocks:
    try:
        obj = json.loads(b)
    except json.JSONDecodeError:
        continue
    if isinstance(obj, dict) and "definitions" in obj:
        definitions = obj["definitions"]
    if isinstance(obj, dict) and "layers" in obj:
        layers = obj

if definitions is None:
    print("FAIL: no definitions JSON block in REFACTOR_MAP.md", file=sys.stderr)
    raise SystemExit(1)
if layers is None:
    print("FAIL: no layers JSON block in REFACTOR_MAP.md", file=sys.stderr)
    raise SystemExit(1)

tree = ast.parse(SRC.read_text(encoding="utf-8"), filename="studio.py")
ast_names = []
for node in tree.body:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        ast_names.append(node.name)
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                ast_names.append(t.id)
    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        ast_names.append(node.target.id)

mapped = [d["name"] for d in definitions]
missing = sorted(set(ast_names) - set(mapped))
extra = sorted(set(mapped) - set(ast_names))
dupes = sorted({n for n in mapped if mapped.count(n) > 1})
bad_dest = sorted(d["name"] for d in definitions
                  if not d.get("destination") or d["destination"] not in layers["layers"])

print(f"AST names: {len(ast_names)}")
print(f"Mapped names: {len(mapped)}")
print(f"Missing: {len(missing)} {missing}")
print(f"Extra: {len(extra)} {extra}")
print(f"Duplicates: {len(dupes)} {dupes}")
print(f"Bad destinations: {len(bad_dest)} {bad_dest}")
print("Layers include cli:", "cli" in layers["layers"])
print("Exempt entries:", sorted(layers["exempt"]))

if missing or extra or dupes or bad_dest or "cli" not in layers["layers"]:
    raise SystemExit(1)
print("GATE 18 PASS: every AST name has exactly one destination")
