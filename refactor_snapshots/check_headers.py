"""Step 6.0.6 gate 26: fresh-import check plus AST header check.

Usage: python refactor_snapshots/check_headers.py <module files>
A nonzero exit means a finding. Binding categories are defined in PHASE6_MAP.md.
"""
import ast
import builtins
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ALLOWLIST = HERE / "header_allowlist.json"
BUILTINS = set(dir(builtins)) | {
    "__name__", "__file__", "__doc__", "__all__", "__package__", "__builtins__",
}


def bound_names(tree):
    bound = set(BUILTINS)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                bound.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            bound.add(node.name)
            args = node.args
            for arg in list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs):
                bound.add(arg.arg)
            if args.vararg:
                bound.add(args.vararg.arg)
            if args.kwarg:
                bound.add(args.kwarg.arg)
        elif isinstance(node, ast.Lambda):
            args = node.args
            for arg in list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs):
                bound.add(arg.arg)
            if args.vararg:
                bound.add(args.vararg.arg)
            if args.kwarg:
                bound.add(args.kwarg.arg)
        elif isinstance(node, ast.ClassDef):
            bound.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            bound.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            bound.add(node.name)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            bound.update(node.names)
    return bound


def header_findings(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
    bound = bound_names(tree)
    return sorted({f"{path.name}:{node.lineno} {node.id}"
                   for node in ast.walk(tree)
                   if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
                   and node.id not in bound})


def main():
    if not sys.argv[1:]:
        print("usage: python refactor_snapshots/check_headers.py <module files>", file=sys.stderr)
        return 2
    allowed = set()
    if ALLOWLIST.exists():
        allowed = set(json.loads(ALLOWLIST.read_text(encoding="utf-8")).get("allow", []))
    fails = []
    paths = [Path(p) if Path(p).is_absolute() else ROOT / p for p in sys.argv[1:]]
    for path in paths:
        proc = subprocess.run([sys.executable, "-c", f"import {path.stem}"],
                              cwd=ROOT, capture_output=True, text=True)
        if proc.returncode != 0:
            tail = proc.stderr.strip().splitlines()
            fails.append(f"{path.name}: import failed: {tail[-1] if tail else proc.returncode}")
        for finding in header_findings(path):
            if finding not in allowed:
                fails.append(finding)
    for finding in fails:
        print("FAIL " + finding)
    if not fails:
        print(f"PASS {len(paths)} modules: imports and headers clean")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
