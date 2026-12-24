"""Learning-system evaluation harness (steps 1 and 3).

Standalone script: run from the repository root.
  python refactor_snapshots/learning_eval.py measure
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core
import skills


MEASURE_CONTEXT = ""


def _largest_chapter_chars() -> int:
    structure_path = core.project_base() / "structure.json"
    if not structure_path.exists():
        return 0
    structure = json.loads(structure_path.read_text(encoding="utf-8"))
    scenes = core.kb_path("scenes")
    largest = 0
    for part in structure.get("parts", []):
        for chapter in part.get("chapters", []):
            total = 0
            for number in chapter.get("scenes", []):
                scene_path = scenes / f"scene_{int(number):02d}.md"
                if scene_path.exists():
                    total += len(scene_path.read_text(encoding="utf-8"))
            largest = max(largest, total)
    return largest


def measure() -> dict:
    block = skills.skills_prompt_block(MEASURE_CONTEXT)
    payload = {
        "measured_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "context": MEASURE_CONTEXT,
        "chars": len(block),
        "approx_tokens": len(block) // 4,
        "block_sha256": hashlib.sha256(block.encode("utf-8")).hexdigest(),
        "largest_chapter_chars": _largest_chapter_chars(),
    }
    core.atomic_write(core.LEARNING_ROOT / "curation.json", json.dumps(payload, indent=2) + "\n")
    print(json.dumps(payload, indent=2))
    return payload


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["measure"]:
        measure()
        return 0
    print("usage: python refactor_snapshots/learning_eval.py measure", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
