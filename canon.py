"""Canon-state IO: audit-extra writes and canon context assembly.

Extracted verbatim from studio.py in Phase 3.4. Imports core and state
(downward). canon_context is a guarded patch target: readers use
canon.canon_context, never a copied import.
"""
import json

import core
from core import atomic_write, kb_path
from state import load_state


def apply_audit_extras(audit: dict):
    # Apply plot_threads, timeline, npc_updates from an auditor result to their JSON files.
    if not audit:
        return
    new_threads = audit.get("plot_threads") or []
    if new_threads:
        p = kb_path("plot_threads")
        existing = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
        by_id = {t.get("id"): t for t in existing if t.get("id")}
        for t in new_threads:
            if t.get("id"):
                by_id[t["id"]] = t
        merged = list(by_id.values()) + [t for t in new_threads if not t.get("id")]
        atomic_write(p, json.dumps(merged, indent=2))
    te = audit.get("timeline_entry")
    if te:
        p = kb_path("timeline")
        existing = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
        existing = [e for e in existing if e.get("scene") != te.get("scene")]
        existing.append(te)
        atomic_write(p, json.dumps(existing, indent=2))

    # character knowledge
    ku = audit.get("knowledge_updates") or {}
    if ku:
        p = kb_path("character_knowledge")
        existing = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        for cid, upd in ku.items():
            if cid not in existing:
                existing[cid] = {"known": [], "suspected": [], "misconceptions": []}
            for fact in (upd.get("learned") or []):
                if fact not in existing[cid].setdefault("known", []):
                    existing[cid]["known"].append(fact)
            for fact in (upd.get("suspected") or []):
                if fact not in existing[cid].setdefault("suspected", []):
                    existing[cid]["suspected"].append(fact)
        atomic_write(p, json.dumps(existing, indent=2))

    npc_updates = audit.get("npc_updates") or []
    if npc_updates:
        p = kb_path("npc_registry")
        existing = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        for npc in npc_updates:
            name = npc.get("name")
            if name:
                existing[name] = npc
        atomic_write(p, json.dumps(existing, indent=2))

def canon_context() -> tuple:
    lore_path = kb_path("lore")
    lore = lore_path.read_text(encoding="utf-8") if lore_path.exists() else ""
    chars_path = kb_path("characters")
    try:
        chars = json.loads(chars_path.read_text(encoding="utf-8")) if chars_path.exists() else []
    except (json.JSONDecodeError, OSError):
        chars = []
    chars = [{k: v for k, v in c.items() if k != "secrets"} for c in chars]
    state = load_state() if kb_path("state").exists() else None
    events = []
    log_path = kb_path("events") / "event_log.jsonl"
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return lore, chars, state, events

__all__ = [
    "apply_audit_extras",
    "canon_context",
]
