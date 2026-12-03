"""Phase 0.7: deterministic snapshot of the five prompt builders.

First run writes refactor_snapshots/prompt_baseline.json.
Every later run compares against that file and exits 1 on any difference.
The baseline is never overwritten; delete it only with a human decision.
"""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
INDEX = ROOT / "refactor_snapshots" / "prompt_baselines.json"
DEFAULT_EXTENSIONS = b'{"version": 1}\n'
REAL_GENRES = ROOT / "genres.json"

CHARS = [
    {"id": "c1", "name": "Mira", "role": "protagonist", "voice": "clipped",
     "voice_contract": {"sentence_length": "short"}, "secrets": ["she is the heir"],
     "goals": ["find the archive"], "speech_quirks": ["answers with questions"]},
]
STATE = {"c1": {"location": "glass market", "inventory": ["token"],
                "relationships": {"c2": "wary"}, "status": "alive"}}
LORE = "# World Lore\n\nThe city is built of glass. Light is currency.\n"
EVENTS = [{"event_id": 1, "scene": 1, "type": "action", "actor": "c1",
           "summary": "Mira entered the glass market", "target": None,
           "uncertain": False, "state_updates": {"c1": {"location": "glass market"}}}]
METRICS = {"words": 42, "sentences": 5, "avg_sentence_words": 8.4, "dialogue_ratio": 0.2}
SCENE = ('SCENE:\nMira stepped into the glass market. "You are late," said Orin.\n\n'
         "CHOICES:\n1. Follow Orin.\n2. Leave.\n3. Ask about the package.\n")
EDITED = SCENE.replace("You are late", "You are early")
HISTORY = [
    {"role": "user", "content": "Why is the pacing score low?", "actions": []},
    {"role": "assistant", "content": "The middle sags.", "actions": []},
]


def digest(messages):
    blob = json.dumps(messages, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def build(tmp):
    import core
    import studio
    core.BASE = tmp
    genres = json.loads(REAL_GENRES.read_text(encoding="utf-8"))
    genre = sorted(genres)[0]
    ctx = {
        "scene_text": SCENE,
        "lore": LORE,
        "chars": CHARS,
        "state": STATE,
        "analysis": {"overall_rating": 6, "dimensions": {"pacing": 5},
                     "improvement_plan": "Tighten act two."},
        "plan": "Tighten act two.",
        "skills": "",
        "language": "en",
        "scene_hash": None,
        "analysis_run": 1,
        "markers": [],
    }
    builders = {
        "showrunner_prompt": studio.showrunner_prompt(
            LORE, CHARS, STATE, "--- Scene 01 ---\nMira waits.", "Open on the market",
            "Keep it tense", "Scene 1: 6/10 - more tension", {}, [], [], "en", genre, "", "", ""),
        "auditor_prompt": studio.auditor_prompt(SCENE, CHARS, "en"),
        "analysis_prompt": studio.analysis_prompt(
            SCENE, CHARS, "developmental", "en", LORE, STATE, EVENTS, METRICS),
        "reconciler_prompt": studio.reconciler_prompt(SCENE, EDITED, CHARS, EVENTS),
        "chat_prompt": studio.chat_prompt(ctx, HISTORY, "Why is the pacing score low?"),
    }
    return {name: digest(messages) for name, messages in builders.items()}


def shipped_extension_key():
    path = ROOT / "extensions.json"
    if not path.exists() or path.read_bytes() == DEFAULT_EXTENSIONS:
        return "absent-or-default"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def selected_entry():
    key = shipped_extension_key()
    entries = [e for e in json.loads(INDEX.read_text(encoding="utf-8"))["entries"]
               if e["extensions_sha256"] == key]
    if len(entries) != 1:
        print(f"NO BASELINE ENTRY for extensions {key}", file=sys.stderr)
        return None
    return entries[0]


def main():
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        shutil.copy(REAL_GENRES, tmp / "genres.json")
        first = build(tmp)
        second = build(tmp)
    if first != second:
        print("NONDETERMINISTIC: two runs in one process differ", file=sys.stderr)
        print(json.dumps({"first": first, "second": second}, indent=2), file=sys.stderr)
        return 1
    entry = selected_entry()
    if entry is None:
        return 1
    if first != entry["prompt_hashes"]:
        print(f"MISMATCH against baseline entry {entry['name']}", file=sys.stderr)
        print(json.dumps({"baseline": entry["prompt_hashes"], "now": first}, indent=2),
              file=sys.stderr)
        return 1
    print(f"baseline matches [{entry['name']}]:", json.dumps(first, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
