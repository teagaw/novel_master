"""Hint ledger IO and audit.

Extracted verbatim from studio.py. Imports core and scenes (downward).
"""
import json

from core import atomic_write, kb_path
from scenes import next_scene_number


def list_hints() -> list:
    p = kb_path("hints")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []

def _write_hints(hints: list):
    atomic_write(kb_path("hints"), json.dumps(hints, indent=2))

def save_hint(hint_id: str, surface: str, truth: str, planted_in: int = 0) -> dict:
    hints = list_hints()
    entry = next((h for h in hints if h.get("id") == hint_id), None)
    if entry is None:
        entry = {"id": hint_id, "status": "open", "resolved_in": None}
        hints.append(entry)
    entry.update(surface=surface, truth=truth, planted_in=planted_in)
    _write_hints(hints)
    return entry

def delete_hint(hint_id: str) -> bool:
    hints = list_hints()
    kept = [h for h in hints if h.get("id") != hint_id]
    if len(kept) == len(hints):
        return False
    _write_hints(kept)
    return True

def resolve_hint(hint_id: str, resolved_in: int) -> bool:
    hints = list_hints()
    entry = next((h for h in hints if h.get("id") == hint_id), None)
    if entry is None:
        return False
    entry["status"] = "resolved"
    entry["resolved_in"] = resolved_in
    _write_hints(hints)
    return True

def hint_audit() -> list:
    latest = next_scene_number() - 1
    return [{"id": h.get("id", ""),
             "issue": "unresolved since scene " + str(h.get("planted_in", 0))}
            for h in list_hints()
            if h.get("status") != "resolved" and latest - h.get("planted_in", 0) >= 5]

__all__ = [
    "_write_hints",
    "delete_hint",
    "hint_audit",
    "list_hints",
    "resolve_hint",
    "save_hint",
]
