"""Phase 4.y: update living docs to the layered architecture."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

p = ROOT / "README.md"
s = p.read_text(encoding="utf-8")
if "ARCHITECTURE.md" not in s:
    s = s.replace("python studio.py\n",
                  "python studio.py\n\nThe backend is layered; see `ARCHITECTURE.md`. "
                  "`studio.py` is a compatibility facade, not the implementation.\n", 1)
p.write_text(s, encoding="utf-8")
print("updated README.md")

p = ROOT / "novel_studio_master_plan.md"
s = p.read_text(encoding="utf-8")
s = re.sub(r"- `studio\.py` - terminal walking skeleton[^\n]*",
           "- Backend is layered (`core`, `llm`, `scenes`, `skills`, `state`, `canon`, "
           "`structure`, `events`, `analysis`, `generation`, `hints`, `chat`, "
           "`projects`, `cli`); `studio.py` is the compatibility facade. "
           "See `ARCHITECTURE.md`.", s)
s = s.replace("47 fast tests across test_studio.py, test_adversarial.py, test_adversarial_novels.py - all PASSING.",
              "76 fast tests across the test suite - all PASSING (see `REFACTOR_NOTES.md`).")
p.write_text(s, encoding="utf-8")
print("updated novel_studio_master_plan.md")

p = ROOT / "failsafe_plan.md"
s = p.read_text(encoding="utf-8")
s = s.replace("studio.llm_call", "llm.llm_call")
s = s.replace("studio.auditor_prompt", "generation.auditor_prompt")
s = s.replace("### `studio.py`", "### `llm.py` and `generation.py`")
p.write_text(s, encoding="utf-8")
print("updated failsafe_plan.md")
