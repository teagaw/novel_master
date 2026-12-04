"""Phase 2 active gates: 3, 5, 9, 10, 11, 12, 13, 14, 16, 17.

Gate 18 is inactive from Phase 2; gate 6 is recorded from git diff; gate 7
results are in REFACTOR_NOTES.md.
"""
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
fails = []


def backup_root() -> Path:
    value = os.environ.get("NOVEL_MASTER_BACKUP")
    return Path(value) if value else Path(r"C:\Users\QQQ\Desktop\JUST MONEY-backups\pre-refactor\projects")


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (" | " + detail if detail else ""))
    if not ok:
        fails.append(name)


text = (ROOT / "REFACTOR_MAP.md").read_text(encoding="utf-8")
blocks = re.findall(r"```json\n(.*?)\n```", text, flags=re.S)
layers = next(json.loads(b) for b in blocks if '"layers"' in b)
guarded = json.loads((ROOT / "refactor_snapshots" / "guarded_names.json").read_text(encoding="utf-8"))["guarded"]
owners = {g["name"]: g["owner"] for g in guarded}
moved = {n for n, owner in owners.items() if owner in {"core", "llm"}}
frozen = {"products/novel_master/projects/default/kb/characters/state.json",
          "products/novel_master/projects/default/scenes/scene_28_meta.json",
          "products/novel_master/projects/default/usage_log.jsonl"}

files = sorted(ROOT.glob("*.py"))
mod_of = {p.stem: p.stem for p in files}
trees = {p.stem: ast.parse(p.read_text(encoding="utf-8"), filename=p.name) for p in files}

# Gate 3: downward-only imports between listed project modules.
bad = []
for mod, tree in trees.items():
    if mod in layers["exempt"] or mod not in layers["layers"]:
        continue
    for node in ast.walk(tree):
        targets = []
        if isinstance(node, ast.Import):
            targets = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            targets = [node.module.split(".")[0]]
        for t in targets:
            if t not in layers["layers"] or t in layers["exempt"]:
                continue
            if layers["layers"][mod] <= layers["layers"][t]:
                bad.append(f"{mod}->{t}@{node.lineno}")
check("gate3 import direction", not bad, ", ".join(bad))

# Gate 5: no `from M import <guarded>`.
bad = []
for p in files:
    for node in ast.walk(trees[p.stem]):
        if isinstance(node, ast.ImportFrom) and node.module in owners:
            for a in node.names:
                if a.name in owners:
                    bad.append(f"{p.name}:{node.lineno} {node.module}.{a.name}")
check("gate5 rule A import", not bad, ", ".join(bad))

# Gate 9/11: no data/config/dependency paths changed (working tree scope).
out = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT.parent.parent,
                     capture_output=True, text=True).stdout
paths = [ln[3:] for ln in out.splitlines()]
blocked = [p for p in paths if p not in frozen and (
    p.startswith("products/novel_master/projects/")
    or p.endswith(("config.json", "genres.json", "characters.json",
                   "requirements.txt", "pyproject.toml"))
    or "/skills/" in p and p.endswith(".md"))]
check("gate9/11 data/config excluded", not blocked, ", ".join(blocked))

# Gate 10: one EVENT_LOG_LOCK definition, in core.py.
locs = [f"{p.name}:{i}" for p in files for i, ln in enumerate(
    p.read_text(encoding="utf-8").splitlines(), 1) if ln.startswith("EVENT_LOG_LOCK = ")]
check("gate10 lock singleton", locs == ["core.py:17"] or (len(locs) == 1 and locs[0].startswith("core.py")),
      ", ".join(locs))

# Gate 12: backup checksum.
def checksum(root):
    rows = [f"{f.relative_to(root).as_posix()}\t{hashlib.sha256(f.read_bytes()).hexdigest()}"
            for f in root.rglob("*") if f.is_file()]
    rows.sort(key=lambda r: r.split("\t")[0])
    return hashlib.sha256(("\n".join(rows) + "\n").encode("utf-8")).hexdigest(), len(rows)

live = checksum(ROOT / "projects")
backup = checksum(backup_root())
recorded = "30a1c68de2616a1c12eda39fd4cb28488af8cd076594dd990390f6ca544e409f"
check("gate12 backup integrity", live == backup == (recorded, 125), str(live))

# Gate 13: no studio.<moved guarded>; no bare guarded Name in a module lacking core import.
bad = []
for p in files:
    for node in ast.walk(trees[p.stem]):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                and node.value.id == "studio" and node.attr in moved):
            bad.append(f"{p.name}:{node.lineno} studio.{node.attr}")
check("gate13a no studio guarded", not bad, ", ".join(bad))
bad = []
for p in files:
    s = p.read_text(encoding="utf-8")
    if "import core\n" in s or p.name == "core.py":
        continue
    for node in ast.walk(trees[p.stem]):
        if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
                and node.id in moved):
            bad.append(f"{p.name}:{node.lineno} {node.id}")
check("gate13b no bare guarded", not bad, ", ".join(bad))

# Gate 14: core stdlib-only.
bad = []
for node in ast.walk(trees["core"]):
    mods = []
    if isinstance(node, ast.Import):
        mods = [a.name.split(".")[0] for a in node.names]
    elif isinstance(node, ast.ImportFrom) and node.module:
        mods = [node.module.split(".")[0]]
    for m in mods:
        if m not in sys.stdlib_module_names:
            bad.append(m)
check("gate14 core stdlib-only", not bad, ", ".join(bad))

# Gate 16: each __all__ covers every name imported from that module.
required = {}
for p in files:
    for node in ast.walk(trees[p.stem]):
        if isinstance(node, ast.ImportFrom) and node.module in mod_of and node.module != p.stem:
            required.setdefault(node.module, set()).update(a.name for a in node.names)
bad = []
for mod, names in required.items():
    tree = trees.get(mod)
    allv = None
    for node in tree.body if tree else []:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "__all__" for t in node.targets):
            allv = set(ast.literal_eval(node.value))
    if allv is None:
        continue
    for n in sorted(names - allv):
        bad.append(f"{mod}.{n}")
check("gate16 __all__ completeness", not bad, ", ".join(bad))

# Gate 17: lock creation sites.
lock_sites = []
for p in files:
    for i, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if "threading.Lock()" in ln:
            lock_sites.append(f"{p.name}:{i}")
check("gate17 lock sites", sorted(s.split(":")[0] for s in lock_sites) == ["core.py", "web_ui.py"],
      ", ".join(lock_sites))

if __name__ == "__main__":
    print("\nFAILED GATES:", fails if fails else "none")
    sys.exit(1 if fails else 0)
