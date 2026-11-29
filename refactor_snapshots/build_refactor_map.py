"""Phase 1: build the dependency map data.

Read-only with respect to runtime code. Parses studio.py and its importers with
AST, applies the Phase 1 destination decision, and proves there is no upward or
sideways import in the derived graph.
"""
import ast
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "refactor_snapshots"

DEST = {
    # core
    "_projects_dir": "core",
    "_active_project_file": "core",
    "project_base": "core",
    "project_config": "core",
    "project_language": "core",
    "project_genre": "core",
    "project_subgenre": "core",
    "genre_style_rules": "core",
    "log_failure": "core",
    "atomic_write": "core",
    "sha256_file": "core",
    "parse_json_robust": "core",
    "kb_path": "core",
    # llm
    "api_keys": "llm",
    "llm_call": "llm",
    "log_usage": "llm",
    # scenes
    "next_scene_number": "scenes",
    "snapshot_path": "scenes",
    "save_snapshot": "scenes",
    "git_commit_scene": "scenes",
    "feedback_path": "scenes",
    "save_feedback": "scenes",
    "recent_feedback": "scenes",
    "detect_edit": "scenes",
    "retrieve_relevant_scenes": "scenes",
    "flag_downstream": "scenes",
    "scan_for_edits": "scenes",
    "aggregated_feedback_constraints": "scenes",
    # state
    "load_state": "state",
    "apply_state_updates": "state",
    "rebuild_state_from_events": "state",
    # canon
    "apply_audit_extras": "canon",
    "canon_context": "canon",
    # structure
    "_structure_path": "structure",
    "_scene_numbers": "structure",
    "_default_structure": "structure",
    "get_structure": "structure",
    "_save_structure": "structure",
    "_find_part": "structure",
    "_find_chapter": "structure",
    "create_part": "structure",
    "rename_part": "structure",
    "delete_part": "structure",
    "create_chapter": "structure",
    "rename_chapter": "structure",
    "delete_chapter": "structure",
    "set_active_chapter": "structure",
    "generate_chapter_summary": "structure",
    "delete_scene": "structure",
    # events
    "next_event_id": "events",
    "append_event": "events",
    "apply_proposals": "events",
    "find_fact_support": "events",
    "_nullified_ids": "events",
    # analysis
    "voice_check": "analysis",
    "npc_check": "analysis",
    "knowledge_check": "analysis",
    "deterministic_scene_checks": "analysis",
    "analysis_prompt": "analysis",
    "deterministic_analysis_metrics": "analysis",
    "_is_analysis_placeholder": "analysis",
    "normalize_analysis": "analysis",
    "analyze_scene": "analysis",
    "save_analysis_plan": "analysis",
    "load_analysis": "analysis",
    # generation
    "showrunner_prompt": "generation",
    "auditor_prompt": "generation",
    "reconciler_prompt": "generation",
    "split_scene_and_choices": "generation",
    "reconcile_scene": "generation",
    "apply_reconciliation": "generation",
    "add_scene": "generation",
    # skills
    "skills_dir": "skills",
    "list_skills": "skills",
    "load_active_skills": "skills",
    "skills_prompt_block": "skills",
    "save_skill": "skills",
    "delete_skill": "skills",
    # hints
    "list_hints": "hints",
    "_write_hints": "hints",
    "save_hint": "hints",
    "delete_hint": "hints",
    "resolve_hint": "hints",
    "hint_audit": "hints",
    # chat
    "chat_path": "chat",
    "load_chat": "chat",
    "append_chat": "chat",
    "clear_chat": "chat",
    "_validate_action": "chat",
    "split_chat_reply": "chat",
    "_detect_language": "chat",
    "chat_context": "chat",
    "chat_prompt": "chat",
    # projects
    "list_projects": "projects",
    "project_summaries": "projects",
    "active_project_name": "projects",
    "switch_project": "projects",
    "create_project": "projects",
    "delete_project": "projects",
    "create_style_from_samples": "projects",
    "list_branches": "projects",
    "current_branch": "projects",
    "create_branch": "projects",
    "switch_branch": "projects",
    # cli
    "main": "cli",
}

DEST_GLOBALS = {
    "BASE": "core",
    "CONFIG": "core",
    "EVENT_LOG_LOCK": "core",
    "DIMENSION_KEYS": "core",
    "IMPROVE_OPTIONS": "core",
    "API_KEY": "llm",
    "BASE_URL": "llm",
    "_SCENE_FILE_RE": "projects",
    "ANALYSIS_PLACEHOLDERS": "analysis",
    "CHAT_ACTIONS": "chat",
}

LAYERS = {
    "core": 0,
    "llm": 1,
    "scenes": 1,
    "skills": 1,
    "state": 1,
    "canon": 2,
    "structure": 2,
    "events": 2,
    "analysis": 3,
    "generation": 3,
    "hints": 3,
    "chat": 4,
    "projects": 4,
    "import_pipeline": 5,
    "web_ui": 6,
    "cli": 6,
}
EXEMPT = {"studio": "compatibility facade", "backfill_events": "script importing the facade"}

MOVES_AT = {
    "BASE": "2.1", "CONFIG": "2.1", "EVENT_LOG_LOCK": "2.1",
    "DIMENSION_KEYS": "2.1", "IMPROVE_OPTIONS": "2.1",
    "API_KEY": "2.2", "BASE_URL": "2.2", "llm_call": "2.2",
    "canon_context": "Phase 3 (canon step)",
}

STUDIO_SRC = (ROOT / "studio.py").read_text(encoding="utf-8")
TREE = ast.parse(STUDIO_SRC, filename="studio.py")

defs = {}
globals_ = {}
for node in TREE.body:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        defs[node.name] = {"kind": "function", "start": node.lineno, "end": node.end_lineno}
    elif isinstance(node, ast.ClassDef):
        defs[node.name] = {"kind": "class", "start": node.lineno, "end": node.end_lineno}
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                globals_[t.id] = {"line": node.lineno, "end": node.end_lineno,
                                  "value": ast.unparse(node.value)[:100]}
    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        globals_[node.target.id] = {"line": node.lineno, "end": node.end_lineno,
                                    "value": ast.unparse(node.value)[:100] if node.value else ""}

missing = sorted(set(defs) - set(DEST))
extra = sorted(set(DEST) - set(defs))
assert not missing, f"definitions without destination: {missing}"
assert not extra, f"destinations without definition: {extra}"
assert set(DEST_GLOBALS) == set(globals_), (set(globals_) ^ set(DEST_GLOBALS))
for m in set(DEST.values()) | set(DEST_GLOBALS.values()):
    assert m in LAYERS, m

def calls_of(node):
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            out.add(n.func.id)
    return out

def loads_of(node):
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            out.add(n.id)
    return out

edges = {}
global_reads = {}
for node in TREE.body:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        edges[node.name] = sorted(calls_of(node) & set(defs))
        global_reads[node.name] = sorted(loads_of(node) & set(globals_))

# Cross-module call edges and violations.
cross_edges = []
violations = []
for caller, callees in sorted(edges.items()):
    for callee in callees:
        a, b = DEST[caller], DEST[callee]
        if a == b:
            continue
        cross_edges.append({"caller": caller, "caller_module": a,
                            "callee": callee, "callee_module": b,
                            "caller_layer": LAYERS[a], "callee_layer": LAYERS[b]})
        if LAYERS[a] <= LAYERS[b]:
            violations.append(("call", caller, a, callee, b))

# Global-read edges and violations.
global_edges = []
for reader, names in sorted(global_reads.items()):
    for g in names:
        if g not in DEST_GLOBALS:
            continue
        a, b = DEST[reader], DEST_GLOBALS[g]
        if a == b:
            continue
        global_edges.append({"reader": reader, "reader_module": a,
                             "global": g, "global_module": b,
                             "reader_layer": LAYERS[a], "global_layer": LAYERS[b]})
        if LAYERS[a] <= LAYERS[b]:
            violations.append(("global", reader, a, g, b))

# Module-level global reads (assignments at top level).
module_global_edges = [
    {"reader": "core.CONFIG", "reader_module": "core", "global": "BASE", "global_module": "core"},
    {"reader": "llm.BASE_URL", "reader_module": "llm", "global": "CONFIG", "global_module": "core"},
    {"reader": "llm.API_KEY", "reader_module": "llm", "global": "os.environ", "global_module": "stdlib"},
]
for e in module_global_edges:
    if e["reader_module"] == e["global_module"]:
        continue
    if e["global_module"] in LAYERS and LAYERS[e["reader_module"]] <= LAYERS[e["global_module"]]:
        violations.append(("module_global", e["reader"], e["reader_module"],
                           e["global"], e["global_module"]))

# Importers: imported names, attribute accesses, calls.
IMPORTERS = ["web_ui.py", "import_pipeline.py", "backfill_events.py"]
external = {}
for name in IMPORTERS:
    tree = ast.parse((ROOT / name).read_text(encoding="utf-8"), filename=name)
    attrs, imported = set(), {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "studio":
            for a in node.names:
                imported[a.asname or a.name] = a.name
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "studio":
            attrs.add(node.attr)
    external[name] = {"attrs": sorted(attrs), "imported": dict(sorted(imported.items()))}

for path in sorted(ROOT.glob("test_*.py")):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
    attrs, imported = set(), {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "studio":
            for a in node.names:
                imported[a.asname or a.name] = a.name
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "studio":
            attrs.add(node.attr)
    external[path.name] = {"attrs": sorted(attrs), "imported": dict(sorted(imported.items()))}

all_accessed = set()
for v in external.values():
    all_accessed |= set(v["attrs"])
all_accessed.discard("__file__")

guarded_names = set(DEST_GLOBALS) | {"llm_call", "canon_context"}
shim_surface = sorted(all_accessed - guarded_names)

# Readers for guarded names.
internal_callers = defaultdict(list)
for caller, callees in edges.items():
    for callee in callees:
        internal_callers[callee].append(caller)

def external_readers(name):
    out = []
    for mod, v in sorted(external.items()):
        if name in v["attrs"]:
            out.append(mod)
    return out

guarded = []
inv = json.loads((OUT / "patch_inventory.json").read_text(encoding="utf-8"))
patch_counts = Counter(e["target"].replace("studio.", "") for e in inv["entries"])
for name in sorted(guarded_names):
    if name in DEST_GLOBALS:
        kind = "global"
        owner = DEST_GLOBALS[name]
        readers = sorted(global_reads.get(name, []))
        for fn, names in global_reads.items():
            if name in names and fn not in readers:
                readers.append(fn)
        reasons = ["module_level_non_callable"]
        if name in {"BASE", "CONFIG"}:
            reasons.append("patch_target")
        if name == "BASE":
            readers = sorted(set(readers) | {"CONFIG (module-level)"})
        if name == "CONFIG":
            readers = sorted(set(readers) | {"BASE_URL (module-level)"})
    else:
        kind = "function"
        owner = DEST[name]
        readers = sorted(internal_callers.get(name, []))
        reasons = ["patch_target"]
    guarded.append({
        "name": name, "kind": kind, "owner": owner,
        "guarded_because": reasons,
        "internal_readers": readers,
        "external_readers": external_readers(name),
        "patch_sites": patch_counts.get(name, 0),
        "moves_at": MOVES_AT.get(name, "Phase 3/4 (" + owner + " step)"),
    })

# Patch inventory + transition table.
inv = json.loads((OUT / "patch_inventory.json").read_text(encoding="utf-8"))

# Map each patch site to its enclosing function and the consumers in the same test.
def enclosing(tree, lineno):
    best = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.lineno <= lineno <= (node.end_lineno or node.lineno):
                if best is None or node.lineno >= best.lineno:
                    best = node
    return best

def attr_calls(node):
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            base = n.func.value
            if isinstance(base, ast.Name) and base.id in {"studio", "web_ui", "import_pipeline", "backfill_events"}:
                out.add(f"{base.id}.{n.func.attr}")
    return out

test_trees = {p.name: ast.parse(p.read_text(encoding="utf-8"), filename=p.name)
              for p in sorted(ROOT.glob("test_*.py"))}

def test_callers(fname, helper):
    tree = test_trees[fname]
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            for n in ast.walk(node):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == helper:
                    out.add(node.name)
    return sorted(out)

def target_after(target, phase):
    if target == "studio.BASE":
        return "core.BASE" if phase >= 2 else "studio.BASE"
    if target == "studio.CONFIG":
        return "core.CONFIG" if phase >= 2 else "studio.CONFIG"
    if target == "studio.llm_call":
        return "llm.llm_call" if phase >= 2 else "studio.llm_call"
    if target == "studio.canon_context":
        return "canon.canon_context" if phase >= 3 else "studio.canon_context"
    return target

transition = []
for e in inv["entries"]:
    tree = test_trees[e["file"]]
    fn = enclosing(tree, e["line"])
    fname = fn.name if fn else "<module>"
    consumers = set()
    tests = []
    if fname.startswith("test_"):
        consumers |= attr_calls(fn)
        tests = [fname]
    else:
        tests = test_callers(e["file"], fname)
        for t in tests:
            for node in ast.walk(test_trees[e["file"]]):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == t:
                    consumers |= attr_calls(node)
    consumers.discard(e["target"].replace("studio.", "studio."))
    exemption = None
    if e["file"] == "test_analysis_context.py" and e["target"] == "studio.canon_context":
        exemption = "guard-style: the test asserts analyze_novel never calls canon_context; break-the-mock is a no-op by design. The patch must point at canon.canon_context."
    transition.append({
        "file": e["file"], "line": e["line"], "test": fname, "tests_affected": tests,
        "kind": e["kind"], "target_now": e["target"],
        "after_phase2": target_after(e["target"], 2),
        "after_phase3": target_after(e["target"], 3),
        "after_phase4": target_after(e["target"], 4),
        "consumers": sorted(consumers),
        "exemption": exemption,
    })

# __all__ per module.
module_all = defaultdict(list)
for name, mod in DEST.items():
    module_all[mod].append(name)
for name, mod in DEST_GLOBALS.items():
    module_all[mod].append(name)
module_all = {m: sorted(ns) for m, ns in sorted(module_all.items())}
module_all["studio"] = shim_surface
for m in module_all:
    if m not in {"studio"}:
        assert m in LAYERS, m

definitions = []
for name, v in sorted(defs.items(), key=lambda kv: kv[1]["start"]):
    definitions.append({"name": name, "kind": "function", "start": v["start"],
                        "end": v["end"], "destination": DEST[name]})
for name, v in sorted(globals_.items(), key=lambda kv: kv[1]["line"]):
    definitions.append({"name": name, "kind": "global", "start": v["line"],
                        "end": v["end"], "destination": DEST_GLOBALS[name]})
definitions.sort(key=lambda d: (d["start"], d["name"]))

data = {
    "source": "studio.py",
    "definitions": definitions,
    "counts": {"functions": len(defs), "globals": len(globals_),
               "definitions": len(definitions), "cross_edges": len(cross_edges),
               "global_edges": len(global_edges)},
    "layers": LAYERS,
    "exempt": EXEMPT,
    "cross_edges": cross_edges,
    "global_edges": global_edges,
    "module_global_edges": module_global_edges,
    "violations": violations,
    "external": external,
    "all_accessed": sorted(all_accessed),
    "guarded": guarded,
    "shim_surface": shim_surface,
    "transition": transition,
    "module_all": module_all,
}

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "refactor_map_data.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
(OUT / "guarded_names.json").write_text(json.dumps({
    "guarded": guarded,
    "external_patch_targets": [
        {"name": "builtins.input", "kind": "external", "owner": "builtins",
         "guarded_because": ["patch_target"],
         "note": "Not defined in a project module; never moves. Included so the guarded set covers every Phase 0.6 patch target."}
    ],
}, indent=2) + "\n", encoding="utf-8")
(OUT / "shim_surface.json").write_text(json.dumps({
    "post_transition_surface": shim_surface,
    "pre_refactor_accessed": sorted(all_accessed | {"__file__"}),
    "pre_refactor_imported_names": {m: v["imported"] for m, v in sorted(external.items())},
    "module_attributes": ["__file__"],
    "note": "No importer uses 'from studio import ...'; every importer uses 'import studio' plus attribute access. The pre-refactor list is therefore the attribute-access set. The post-transition surface removes every guarded name.",
}, indent=2) + "\n", encoding="utf-8")
(OUT / "transition_table.json").write_text(json.dumps({
    "source": "patch_inventory.json + test AST",
    "entries": transition,
    "exemptions": [t for t in transition if t["exemption"]],
    "note": "after_phaseN is the patch target once that phase's extraction has landed. A target that has not moved yet keeps its current module. builtins.input never moves.",
}, indent=2) + "\n", encoding="utf-8")
(OUT / "module_all.json").write_text(json.dumps(module_all, indent=2) + "\n", encoding="utf-8")

print("counts:", json.dumps(data["counts"]))
print("violations:", len(violations))
for v in violations:
    print("  VIOLATION", v)
print("shim surface:", len(shim_surface))
print("guarded:", len(guarded))
print("transition entries:", len(transition))
print("modules:", ", ".join(f"{m}={len(ns)}" for m, ns in module_all.items()))
print("patch targets:", Counter(t["target_now"] for t in transition))
