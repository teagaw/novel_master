"""Phase 2.1: rewrite studio.py to import core, drop moved defs, and qualify guarded names.

Rules A/B: every read of a core-owned guarded name becomes core.<name>.
Unguarded moved functions are re-exported explicitly; guarded names are not.
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
path = ROOT / "studio.py"
src = path.read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")

data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
core_names = {d["name"] for d in data["definitions"] if d["destination"] == "core"}
shim = json.loads((ROOT / "refactor_snapshots" / "shim_surface.json").read_text(encoding="utf-8"))["post_transition_surface"]
guarded = {"BASE", "CONFIG", "EVENT_LOG_LOCK", "DIMENSION_KEYS", "IMPROVE_OPTIONS"}

# Line ranges of moved top-level definitions.
remove_lines = set()
moved_order = []
for node in tree.body:
    name = None
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        name = node.name
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                name = t.id
    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        name = node.target.id
    if name in core_names:
        remove_lines.update(range(node.lineno, node.end_lineno + 1))
        moved_order.append(name)

# Byte offsets of guarded Load names outside moved regions.
offsets = []
pos = 0
line_starts = [0]
for line in lines:
    pos += len(line)
    line_starts.append(pos)

def absolute(lineno, col):
    return line_starts[lineno - 1] + col

for node in ast.walk(tree):
    if not isinstance(node, ast.Name) or not isinstance(node.ctx, ast.Load):
        continue
    if node.id not in guarded:
        continue
    if node.lineno in remove_lines:
        continue
    offsets.append((absolute(node.lineno, node.col_offset), node.id))

assert offsets, "no guarded reads found"
out = src
for start, name in sorted(offsets, reverse=True):
    end = start + len(name)
    assert out[start:end] == name, (start, name, out[start:start + 20])
    out = out[:start] + "core." + name + out[end:]

# Remove moved top-level definitions, keeping blank-line structure tidy.
new_lines = [ln for i, ln in enumerate(out.splitlines(keepends=True), start=1)
             if i not in remove_lines]
out = "".join(new_lines)

# Insert the core import and grouped unguarded re-exports after the last existing import.
import ast as _ast
tmp_tree = _ast.parse(out, filename="studio.py")
last_import = 0
for node in tmp_tree.body:
    if isinstance(node, (_ast.Import, _ast.ImportFrom)):
        last_import = max(last_import, node.end_lineno)
out_lines = out.splitlines(keepends=True)
insert_at = sum(len(l) for l in out_lines[:last_import])
unguarded_core = sorted(core_names - guarded)
reexport = (
    "\n\nimport core\n\n"
    "# Unguarded core helpers. Guarded names are read as core.<name>.\n"
    "from core import (\n"
    + "".join(f"    {n},\n" for n in unguarded_core)
    + ")\n"
)
out = out[:insert_at] + reexport + out[insert_at:]

# Append __all__ equal to the Phase 1.7 surface.
all_block = "\n\n__all__ = [\n" + "".join(f'    "{n}",\n' for n in shim) + "]\n"
out = out.rstrip() + "\n" + all_block

path.write_text(out, encoding="utf-8")
print("removed:", sorted(moved_order))
print("guarded reads qualified:", len(offsets))
print("re-exported unguarded core names:", len(unguarded_core))
print("__all__ names:", len(shim))
