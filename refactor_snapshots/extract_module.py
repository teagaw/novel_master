"""Generic Phase 3/4 extractor: move a module's definitions from studio.py verbatim.

Usage: python refactor_snapshots/extract_module.py <module>
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
module = sys.argv[1]
HEADERS = {
    "structure": '''"""Scene/part/chapter structure index and CRUD.

Extracted verbatim from studio.py in Phase 3.5. Imports only core (downward).
"""
import json
from pathlib import Path

from core import atomic_write, kb_path, project_base


''',
    "events": '''"""Append-only event-log helpers and fact support.

Extracted verbatim from studio.py in Phase 3.6. Imports only core (downward).
EVENT_LOG_LOCK is guarded and read as core.EVENT_LOG_LOCK.
"""
import json
import re
from pathlib import Path

import core
from core import kb_path


''',
}
assert module in HEADERS, module

src = (ROOT / "studio.py").read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")
data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
names = sorted({d["name"] for d in data["definitions"] if d["destination"] == module})
print(module, "names:", len(names), names)

segments = [(n.lineno, "".join(lines[n.lineno - 1:n.end_lineno]))
            for n in tree.body if getattr(n, "name", None) in names]
segments.sort(key=lambda x: x[0])
assert len(segments) == len(names)
loads = set()
for _, seg in segments:
    for n in ast.walk(ast.parse(seg)):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            loads.add(n.id)
print("loads:", sorted(loads & {"json", "re", "os", "Path", "datetime", "timezone",
                                  "atomic_write", "kb_path", "project_base", "core"}))

body = "\n\n".join(seg.rstrip() for _, seg in segments) + "\n"
out = HEADERS[module] + body + "\n__all__ = [\n" + "".join(f'    "{n}",\n' for n in names) + "]\n"
(ROOT / f"{module}.py").write_text(out, encoding="utf-8")
print("wrote", f"{module}.py", len(out.splitlines()), "lines")
