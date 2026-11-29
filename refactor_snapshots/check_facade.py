"""Phase 4.z gate 15: facade definition, shim surface, no guarded re-exports."""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
path = ROOT / "studio.py"
src = path.read_text(encoding="utf-8")
tree = ast.parse(src, filename="studio.py")
surface = json.loads((ROOT / "refactor_snapshots" / "shim_surface.json").read_text(encoding="utf-8"))["post_transition_surface"]
guarded = {g["name"] for g in
           json.loads((ROOT / "refactor_snapshots" / "guarded_names.json").read_text(encoding="utf-8"))["guarded"]}

fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (" | " + detail if detail else ""))
    if not ok:
        fails.append(name)

check("15b line count <=150", len(src.splitlines()) <= 150, str(len(src.splitlines())))

allowed = (ast.Import, ast.ImportFrom, ast.If)
bad = [type(n).__name__ for n in tree.body
       if not isinstance(n, allowed)
       and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
                and isinstance(n.value.value, str))
       and not (isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "__all__" for t in n.targets))]
check("15b no other definitions", not bad, ", ".join(bad))

allv = next(ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "__all__" for t in n.targets))
check("15b __all__ equals surface", sorted(allv) == sorted(surface),
      f"{len(allv)} vs {len(surface)}")

bad = []
for n in ast.walk(tree):
    if isinstance(n, ast.ImportFrom):
        for a in n.names:
            if a.name == "*":
                bad.append("import *")
            if a.name in guarded:
                bad.append(f"{n.module}.{a.name}")
check("15a/15b no import * or guarded re-export", not bad, ", ".join(bad))

guard = next(n for n in tree.body if isinstance(n, ast.If))
called = [n.func.id for n in ast.walk(guard)
          if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
check("15b guard calls main", "main" in called, ", ".join(called))
main_from_cli = any(isinstance(n, ast.ImportFrom) and n.module == "cli"
                    and any(a.name == "main" for a in n.names) for n in tree.body)
check("15b main imported from cli", main_from_cli)

import studio
missing = [n for n in surface if not hasattr(studio, n)]
check("gate8 shim surface present", not missing, ", ".join(missing[:10]))

print("\nFAILED:", fails if fails else "none")
sys.exit(1 if fails else 0)
