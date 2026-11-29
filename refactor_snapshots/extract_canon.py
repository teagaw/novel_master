"""Phase 3.4 helper: extract canon.py from studio.py, verbatim bodies."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "studio.py").read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")

data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
names = sorted({d["name"] for d in data["definitions"] if d["destination"] == "canon"})
print("canon names:", names)

segments = [(n.lineno, "".join(lines[n.lineno - 1:n.end_lineno]))
            for n in tree.body if getattr(n, "name", None) in names]
segments.sort(key=lambda x: x[0])
assert len(segments) == len(names)

header = '''"""Canon-state IO: audit-extra writes and canon context assembly.

Extracted verbatim from studio.py in Phase 3.4. Imports core and state
(downward). canon_context is a guarded patch target: readers use
canon.canon_context, never a copied import.
"""
import json

import core
from core import atomic_write, kb_path
from state import load_state


'''
body = "\n\n".join(seg.rstrip() for _, seg in segments) + "\n"
out = header + body + "\n__all__ = [\n" + "".join(f'    "{n}",\n' for n in names) + "]\n"
(ROOT / "canon.py").write_text(out, encoding="utf-8")
print("wrote canon.py", len(out.splitlines()), "lines")
