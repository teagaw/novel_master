"""Generic Phase 3/4 migrator: extract one module and update the facade.

Usage: python refactor_snapshots/migrate_module.py <module>
Bodies move verbatim. Guarded globals are not re-exported.
"""
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
module = sys.argv[1]

HEADERS = {
    "structure": '''"""Structure index and chapter/part/scene CRUD.

Extracted verbatim from studio.py. Imports only core (downward).
delete_scene lives here because it needs _structure_path/_save_structure.
"""
import json
from pathlib import Path

from core import atomic_write, kb_path, project_base


''',
    "events": '''"""Append-only event log operations and fact support.

Extracted verbatim from studio.py. EVENT_LOG_LOCK stays in core and is read
as core.EVENT_LOG_LOCK. Imports only core (downward).
"""
import json
import os
from datetime import datetime, timezone

import core
from core import kb_path


''',
    "analysis": '''"""Analysis prompts, metrics, normalization, and deterministic checks.

Extracted verbatim from studio.py. Reads canon/llm/state/core (downward).
ANALYSIS_PLACEHOLDERS is guarded and is not re-exported by the facade.
"""
import json
import os
import re

import canon
from canon import apply_audit_extras
import core
import llm
from core import atomic_write, kb_path, parse_json_robust, project_language, sha256_file
from state import load_state


''',
    "generation": '''"""Generation prompts, scene creation, and reconciliation.

Extracted verbatim from studio.py. Reads scenes/state/events/llm/core
(downward); no same-layer imports.
"""
import json
import re
from pathlib import Path

import core
import llm
from core import atomic_write, genre_style_rules, kb_path, parse_json_robust, project_base, project_genre, project_language, project_subgenre, sha256_file
from events import apply_proposals
from scenes import flag_downstream, git_commit_scene, next_scene_number, recent_feedback, retrieve_relevant_scenes, save_snapshot, snapshot_path
from state import apply_state_updates, load_state, rebuild_state_from_events


''',
    "hints": '''"""Hint ledger IO and audit.

Extracted verbatim from studio.py. Imports core and scenes (downward).
"""
import json

from core import atomic_write, kb_path
from scenes import next_scene_number


''',
    "chat": '''"""Chat history, action validation, reply parsing, and prompts.

Extracted verbatim from studio.py. Reads skills/state/core (downward).
CHAT_ACTIONS is guarded and is not re-exported by the facade.
"""
import json
import re
from pathlib import Path

import core
from core import kb_path, project_language, sha256_file
from skills import skills_prompt_block
from state import load_state


''',
    "projects": '''"""Project discovery, creation, deletion, and git branch helpers.

Extracted verbatim from studio.py. Reads skills/core (downward).
_SCENE_FILE_RE is guarded and is not re-exported by the facade.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import core
from core import _active_project_file, _projects_dir, atomic_write, kb_path, log_failure, project_base
from skills import save_skill


''',
    "cli": '''"""Terminal entry point.

Extracted verbatim from studio.py. Implements cli.py per plan section 3.5:
imports project modules, never the facade, and owns its own __main__ guard.
"""
import builtins
import json
from datetime import datetime, timezone

import canon
import core
import llm
from analysis import knowledge_check, npc_check, voice_check
from core import atomic_write, kb_path, parse_json_robust, project_genre, project_language, project_subgenre, sha256_file
from events import append_event, next_event_id
from generation import auditor_prompt, showrunner_prompt, split_scene_and_choices
from scenes import next_scene_number, recent_feedback, retrieve_relevant_scenes, save_snapshot
from state import apply_state_updates, load_state


''',
}

data = json.loads((ROOT / "refactor_snapshots" / "refactor_map_data.json").read_text(encoding="utf-8"))
guarded_names = {g["name"] for g in
                 json.loads((ROOT / "refactor_snapshots" / "guarded_names.json").read_text(encoding="utf-8"))["guarded"]}
names = sorted({d["name"] for d in data["definitions"] if d["destination"] == module})
assert names, module

path = ROOT / "studio.py"
src = path.read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")
segments = []
for node in tree.body:
    found = set()
    if getattr(node, "name", None) in names:
        found.add(getattr(node, "name"))
    elif isinstance(node, ast.Assign):
        found = {t.id for t in node.targets if isinstance(t, ast.Name) and t.id in names}
    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        if node.target.id in names:
            found.add(node.target.id)
    if found:
        segments.append((node.lineno, "".join(lines[node.lineno - 1:node.end_lineno])))
segments.sort(key=lambda x: x[0])
assert len(segments) == len(names), (module, len(segments), len(names))

header = HEADERS[module]
body = "\n\n".join(seg.rstrip() for _, seg in segments) + "\n"
out = header + body + "\n__all__ = [\n" + "".join(f'    "{n}",\n' for n in names) + "]\n"
if module == "cli":
    out += '\n\nif __name__ == "__main__":\n    main()\n'
(ROOT / f"{module}.py").write_text(out, encoding="utf-8")

# Update studio.py: remove moved defs, re-export unguarded names only.
remove = set()
for node in tree.body:
    hit = getattr(node, "name", None) in names
    if isinstance(node, ast.Assign):
        hit = hit or any(isinstance(t, ast.Name) and t.id in names for t in node.targets)
    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        hit = hit or node.target.id in names
    if hit:
        remove.update(range(node.lineno, node.end_lineno + 1))
src2 = "".join(ln for i, ln in enumerate(src.splitlines(keepends=True), 1) if i not in remove)
unguarded = [n for n in names if n not in guarded_names]
if unguarded:
    block = f"\n# {module} helpers (unguarded; facade re-export).\nfrom {module} import (\n"
    block += "".join(f"    {n},\n" for n in unguarded)
    block += ")\n"
    src2 = src2.replace("import llm\n", "import llm\n" + block, 1)
else:
    src2 = src2.replace("import llm\n", f"import llm\nimport {module}\n", 1)
path.write_text(src2, encoding="utf-8")
print(f"{module}: moved {len(names)} defs, re-exported {len(unguarded)} unguarded names")
