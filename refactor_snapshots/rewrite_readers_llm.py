"""Phase 2.2 Rules A/B: re-point llm_call patches and calls to llm.llm_call."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

for name in ("import_pipeline.py", "web_ui.py"):
    p = ROOT / name
    s = p.read_text(encoding="utf-8")
    assert "studio.llm_call" in s, name
    s = s.replace("studio.llm_call", "llm.llm_call")
    if "import llm\n" not in s:
        s = s.replace("import studio\n", "import studio\nimport llm\n", 1)
    p.write_text(s, encoding="utf-8")
    print("updated", name)

for p in sorted(ROOT.glob("test_*.py")):
    s = p.read_text(encoding="utf-8")
    new = s.replace('monkeypatch.setattr(studio, "llm_call"',
                    'monkeypatch.setattr(llm, "llm_call"')
    if new != s:
        if "import llm\n" not in new:
            new = new.replace("import studio\n", "import studio\nimport llm\n", 1)
        p.write_text(new, encoding="utf-8")
        print("updated", p.name)
