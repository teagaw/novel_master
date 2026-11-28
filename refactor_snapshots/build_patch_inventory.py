"""Phase 0.6: AST-generated inventory of every test patch target.

Writes refactor_snapshots/patch_inventory.json. This file is the source of the
Phase 1 transition table and of the guarded-name list.
"""
import ast
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "refactor_snapshots" / "patch_inventory.json"

REPORTED_PRE_0_5 = {"studio.BASE": 43, "studio.llm_call": 6}

PATCH_FUNCS = {
    "mock.patch", "patch", "unittest.mock.patch",
    "mock.patch.object", "patch.object", "unittest.mock.patch.object",
}


def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return None


def string_arg(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


entries = []
for path in sorted(ROOT.glob("test_*.py")):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = dotted(node.func)
        if name and name.endswith(".setattr") and len(node.args) >= 2:
            obj = dotted(node.args[0])
            attr = string_arg(node.args[1])
            if obj and attr:
                entries.append({
                    "file": path.name, "line": node.lineno,
                    "kind": "setattr", "target": f"{obj}.{attr}",
                })
        elif name in PATCH_FUNCS and node.args:
            if name.endswith(".object") and len(node.args) >= 2:
                obj = dotted(node.args[0])
                attr = string_arg(node.args[1])
                if obj and attr:
                    entries.append({
                        "file": path.name, "line": node.lineno,
                        "kind": "patch.object", "target": f"{obj}.{attr}",
                    })
            else:
                target = string_arg(node.args[0])
                if target:
                    entries.append({
                        "file": path.name, "line": node.lineno,
                        "kind": "patch", "target": target,
                    })

entries.sort(key=lambda e: (e["file"], e["line"]))
by_target = Counter(e["target"] for e in entries)
by_file = Counter(e["file"] for e in entries)
delta = {t: by_target.get(t, 0) - n for t, n in REPORTED_PRE_0_5.items()}

payload = {
    "generated_from": "test_*.py (AST)",
    "entries": entries,
    "counts_by_target": dict(sorted(by_target.items())),
    "counts_by_file": dict(sorted(by_file.items())),
    "total": len(entries),
    "reported_pre_0_5": REPORTED_PRE_0_5,
    "delta_from_0_5": delta,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
print(json.dumps({k: payload[k] for k in
                  ("total", "counts_by_target", "counts_by_file", "delta_from_0_5")}, indent=2))
