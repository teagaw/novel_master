"""Phase 2.1 Rules A/B: re-point core-owned guarded names in every reader."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Application modules: guarded values move to core; llm_call stays on studio until 2.2.
for name, pairs in {
    "import_pipeline.py": [("studio.CONFIG", "core.CONFIG"),
                           ("studio.DIMENSION_KEYS", "core.DIMENSION_KEYS"),
                           ("studio.IMPROVE_OPTIONS", "core.IMPROVE_OPTIONS")],
    "web_ui.py": [("studio.CONFIG", "core.CONFIG")],
}.items():
    p = ROOT / name
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        s = s.replace(old, new)
    if "import core\n" not in s:
        s = s.replace("import studio\n", "import studio\nimport core\n", 1)
    p.write_text(s, encoding="utf-8")
    print("updated", name)

# Tests: BASE and CONFIG patch targets move to core.
for p in sorted(ROOT.glob("test_*.py")):
    s = p.read_text(encoding="utf-8")
    new = s.replace('monkeypatch.setattr(studio, "BASE"', 'monkeypatch.setattr(core, "BASE"')
    new = new.replace('monkeypatch.setattr(studio, "CONFIG"', 'monkeypatch.setattr(core, "CONFIG"')
    if new != s and "import core\n" not in new:
        new = new.replace("import studio\n", "import studio\nimport core\n", 1)
    if new != s:
        p.write_text(new, encoding="utf-8")
        print("updated", p.name)

# Snapshot script patches BASE directly.
p = ROOT / "refactor_snapshots" / "prompt_snapshot.py"
s = p.read_text(encoding="utf-8")
s = s.replace("    import studio\n    studio.BASE = tmp",
              "    import core\n    import studio\n    core.BASE = tmp")
p.write_text(s, encoding="utf-8")
print("updated prompt_snapshot.py")
