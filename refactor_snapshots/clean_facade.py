"""Phase 4.z: compact studio.py into the facade definition (gate 15b)."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
path = ROOT / "studio.py"
src = path.read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")

def src_of(node):
    return "".join(lines[node.lineno - 1:node.end_lineno]).rstrip()

def compact_import(node):
    if isinstance(node, ast.Import):
        return [ast.unparse(node)]
    names = [a.name + (f" as {a.asname}" if a.asname else "") for a in node.names]
    if len(names) == 1:
        return [f"from {node.module} import {names[0]}"]
    out = [f"from {node.module} import ("]
    line = "   "
    for nm in names:
        piece = " " + nm + ","
        if len(line) + len(piece) > 100:
            out.append(line)
            line = "   " + piece
        else:
            line += piece
    out.append(line)
    out.append(")")
    return out

imports = []
for n in tree.body:
    if isinstance(n, (ast.Import, ast.ImportFrom)):
        imports.extend(compact_import(n))
docs = [src_of(n) for n in tree.body if isinstance(n, ast.Expr)
        and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)]
all_names = None
for n in tree.body:
    if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "__all__" for t in n.targets):
        all_names = ast.literal_eval(n.value)
guards = [src_of(n) for n in tree.body if isinstance(n, ast.If)]
assert all_names is not None and len(guards) == 1 and len(docs) == 1

all_lines = ["__all__ = ["]
line = "   "
for nm in all_names:
    piece = f' "{nm}",'
    if len(line) + len(piece) > 100:
        all_lines.append(line)
        line = "   " + piece
    else:
        line += piece
all_lines.append(line)
all_lines.append("]")

out = "#!/usr/bin/env python3\n" + docs[0] + "\n\n"
out += "\n".join(imports) + "\n\n"
out += "\n".join(all_lines) + "\n\n"
out += guards[0] + "\n"
path.write_text(out, encoding="utf-8")
print("wrote facade:", len(out.splitlines()), "lines")
print("imports:", len(imports), "guard:", guards[0].splitlines()[0])
