"""Phase 3.4 Rules A/B: move canon defs, qualify canon_context, re-point its patch."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
path = ROOT / "studio.py"
src = path.read_text(encoding="utf-8")
tree = ast.parse(src, filename="studio.py")
lines = src.splitlines(keepends=True)
line_starts = [0]
for ln in lines:
    line_starts.append(line_starts[-1] + len(ln))

names = {"canon_context", "apply_audit_extras"}
remove = set()
for node in tree.body:
    if getattr(node, "name", None) in names:
        remove.update(range(node.lineno, node.end_lineno + 1))

guarded = {"canon_context"}
offsets = []
for node in ast.walk(tree):
    if (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
            and node.id in guarded and node.lineno not in remove):
        offsets.append((line_starts[node.lineno - 1] + node.col_offset, node.id))

out = src
for start, name in sorted(offsets, reverse=True):
    end = start + len(name)
    assert out[start:end] == name, (start, name)
    out = out[:start] + "canon." + name + out[end:]

out = "".join(ln for i, ln in enumerate(out.splitlines(keepends=True), 1) if i not in remove)
block = "\nimport canon\n# canon_context is guarded; readers use canon.canon_context.\nfrom canon import apply_audit_extras\n"
out = out.replace("import llm\n", "import llm\n" + block, 1)
path.write_text(out, encoding="utf-8")
print("qualified canon_context reads:", len(offsets))
print("canon defs removed; only apply_audit_extras re-exported")

# Test patch target moves to canon.
p = ROOT / "test_analysis_context.py"
s = p.read_text(encoding="utf-8")
assert 'monkeypatch.setattr(studio, "canon_context"' in s
s = s.replace('monkeypatch.setattr(studio, "canon_context"',
              'monkeypatch.setattr(canon, "canon_context"')
if "import canon\n" not in s:
    s = s.replace("import studio\n", "import studio\nimport canon\n", 1)
p.write_text(s, encoding="utf-8")
print("test patch re-pointed to canon.canon_context")
