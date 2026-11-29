"""Phase 4.x helper: extract the layer table JSON block from REFACTOR_MAP.md once."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
text = (ROOT / "REFACTOR_MAP.md").read_text(encoding="utf-8")
blocks = re.findall(r"```json\n(.*?)\n```", text, flags=re.S)
layers = next(json.loads(b) for b in blocks if '"layers"' in b)
(ROOT / "layers.json").write_text(json.dumps(layers, indent=2) + "\n", encoding="utf-8")
print("wrote layers.json", len(layers["layers"]), "modules,", len(layers["exempt"]), "exempt")
