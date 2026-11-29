"""Phase 2.2 Rules A/B: remove llm-owned defs from studio.py and qualify their guarded names."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
path = ROOT / "studio.py"
src = path.read_text(encoding="utf-8")
tree = ast.parse(src, filename="studio.py")
lines = src.splitlines(keepends=True)

names = {"API_KEY", "BASE_URL", "api_keys", "llm_call", "log_usage"}
remove_lines = set()
for node in tree.body:
    name = None
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        name = node.name
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                name = t.id
    if name in names:
        remove_lines.update(range(node.lineno, node.end_lineno + 1))
for i, ln in enumerate(lines, 1):
    if "load_dotenv(" in ln:
        remove_lines.add(i)

line_starts = [0]
for ln in lines:
    line_starts.append(line_starts[-1] + len(ln))

def absolute(lineno, col):
    return line_starts[lineno - 1] + col

guarded = {"API_KEY", "llm_call"}
offsets = []
for node in ast.walk(tree):
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id in guarded:
        if node.lineno in remove_lines:
            continue
        offsets.append((absolute(node.lineno, node.col_offset), node.id))

out = src
for start, name in sorted(offsets, reverse=True):
    end = start + len(name)
    assert out[start:end] == name, (start, name)
    out = out[:start] + "llm." + name + out[end:]

out = "".join(ln for i, ln in enumerate(out.splitlines(keepends=True), 1)
              if i not in remove_lines)

if "import llm\n" not in out:
    out = out.replace("import core\n", "import core\nimport llm\n", 1)

path.write_text(out, encoding="utf-8")
print("removed lines:", len(remove_lines))
print("qualified reads:", len(offsets))
