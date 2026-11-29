"""Permanent architecture tests (gate 3 and gate 14), reading layers.json."""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAYERS = json.loads((ROOT / "layers.json").read_text(encoding="utf-8"))


def project_modules():
    return {p.stem: p for p in ROOT.glob("*.py")}


def imported_modules(tree):
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module.split(".")[0])
    return out


def test_import_direction():
    """No listed module imports upward or sideways from another listed module."""
    bad = []
    for mod, path in project_modules().items():
        if mod in LAYERS["exempt"] or mod not in LAYERS["layers"]:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for target in imported_modules(tree):
            if target not in LAYERS["layers"] or target in LAYERS["exempt"]:
                continue
            if LAYERS["layers"][mod] <= LAYERS["layers"][target]:
                bad.append(f"{mod}->{target}")
    assert not bad, f"upward or sideways imports: {bad}"


def test_core_stdlib_only():
    """core.py imports only the standard library and no project module."""
    tree = ast.parse((ROOT / "core.py").read_text(encoding="utf-8"), filename="core.py")
    bad = []
    for node in ast.walk(tree):
        mods = []
        if isinstance(node, ast.Import):
            mods = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods = [node.module.split(".")[0]]
        for m in mods:
            if m not in sys.stdlib_module_names or m in LAYERS["layers"]:
                bad.append(m)
    assert not bad, f"non-stdlib or project import in core: {bad}"
