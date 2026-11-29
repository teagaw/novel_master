"""Character-state IO and event-log rebuild helpers.

Extracted verbatim from studio.py in Phase 3.3. Imports only core (downward);
no guarded names are owned here.
"""
import json

from core import kb_path


def load_state() -> dict:
    p = kb_path("state")
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    # seed from characters.json
    cp = kb_path("characters")
    chars = json.loads(cp.read_text(encoding="utf-8")) if cp.exists() else []
    state = {c["id"]: {"location": "unknown", "inventory": [], "relationships": {}, "status": "alive"} for c in chars}
    return state

def apply_state_updates(state: dict, updates: dict):
    for cid, u in (updates or {}).items():
        if cid not in state:
            state[cid] = {"location": "unknown", "inventory": [], "relationships": {}, "status": "alive"}
        if u.get("location"):
            state[cid]["location"] = u["location"]
        if u.get("status"):
            state[cid]["status"] = u["status"]
        inv = state[cid].setdefault("inventory", [])
        for item in (u.get("inventory_add") or []):
            if item not in inv:
                inv.append(item)
        for item in (u.get("inventory_remove") or []):
            if item in inv:
                inv.remove(item)
        rels = state[cid].setdefault("relationships", {})
        for other, val in (u.get("relationships") or {}).items():
            rels[other] = val

def rebuild_state_from_events() -> dict:
    """Rebuild character_state.json from the append-only event log (sec 6.1/9.3).

    Seeds state from characters.json, then applies events in event_id order,
    skipping any event whose event_id is in the nullified set (retcons).
    """
    _cp = kb_path("characters")
    chars = json.loads(_cp.read_text(encoding="utf-8")) if _cp.exists() else []
    state = {c["id"]: {"location": "unknown", "inventory": [], "relationships": {}, "status": "alive"} for c in chars}

    p = kb_path("events") / "event_log.jsonl"
    if not p.exists():
        return state

    events = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    nullified = {e.get("nullifies_event_id") for e in events
                 if e.get("type") == "retcon" and e.get("nullifies_event_id") is not None}

    for ev in sorted(events, key=lambda e: e.get("event_id", 0)):
        if ev.get("event_id") in nullified:
            continue
        if ev.get("type") == "retcon":
            continue
        # Minimal projection: apply location/status/inventory/relationship hints from summary is not
        # automatic; the State Auditor's state_updates are the source. For rebuild we re-apply
        # stored state_updates if present on the event record.
        apply_state_updates(state, ev.get("state_updates") or {})
    return state

__all__ = [
    "apply_state_updates",
    "load_state",
    "rebuild_state_from_events",
]
