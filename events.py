"""Append-only event log operations and fact support.

Extracted verbatim from studio.py. EVENT_LOG_LOCK stays in core and is read
as core.EVENT_LOG_LOCK. Imports only core (downward).
"""
import json
import os
from datetime import datetime, timezone

import core
from core import kb_path


def next_event_id() -> int:
    with core.EVENT_LOG_LOCK:
        ids = []
        p = kb_path("events") / "event_log.jsonl"
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    ids.append(int(json.loads(line).get("event_id", 0)))
                except (json.JSONDecodeError, ValueError, OSError):
                    pass
        return (max(ids) + 1) if ids else 1

def append_event(record: dict):
    """Append one record to event_log.jsonl under lock with fsync."""
    with core.EVENT_LOG_LOCK:
        p = kb_path("events") / "event_log.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record) + "\n"
        with p.open("a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())

def find_fact_support(entity: str) -> list[dict]:
    """Return event-log entries + source scenes that support a given fact/entity."""
    results = []
    p = kb_path("events") / "event_log.jsonl"
    if not p.exists():
        return results
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "retcon":
            continue
        summary = (ev.get("summary") or "").lower()
        if entity.lower() in summary:
            results.append({
                "event_id": ev.get("event_id"),
                "scene": ev.get("scene"),
                "type": ev.get("type"),
                "summary": ev.get("summary"),
                "source_scene_file": f"scene_{ev.get('scene', 0):02d}.md" if ev.get("scene") else None,
                "nullified": ev.get("event_id") in _nullified_ids(),
            })
    return results

def _nullified_ids() -> set:
    ids = set()
    p = kb_path("events") / "event_log.jsonl"
    if not p.exists():
        return ids
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "retcon" and ev.get("nullifies_event_id") is not None:
            ids.add(ev["nullifies_event_id"])
    return ids

def apply_proposals(proposals: list[dict]) -> int:
    """Apply accepted proposals: append retcons/new events. Returns count applied."""
    applied = 0
    valid_ids = set()
    pp = kb_path("events") / "event_log.jsonl"
    if pp.exists():
        for line in pp.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                valid_ids.add(int(json.loads(line).get("event_id", 0)))
            except (json.JSONDecodeError, ValueError, OSError):
                pass
    for prop in proposals:
        op = prop.get("op")
        tid = prop.get("target_event_id")
        if op in ("nullify", "modify", "remove") and tid is not None:
            if tid not in valid_ids:
                continue
            rec = {
                "event_id": next_event_id(),
                "scene": prop.get("scene"),
                "ts": datetime.now(timezone.utc).isoformat(),
                "type": "retcon",
                "actor": None,
                "target": None,
                "summary": prop.get("description", "retcon"),
                "uncertain": False,
                "nullifies_event_id": tid,
                "reason": prop.get("reason", "author_edit"),
            }
            append_event(rec)
            applied += 1
        elif op == "add":
            rec = {
                "event_id": next_event_id(),
                "scene": prop.get("scene"),
                "ts": datetime.now(timezone.utc).isoformat(),
                "type": "action",
                "actor": None,
                "target": None,
                "summary": prop.get("description", "added by author edit"),
                "uncertain": False,
                "nullifies_event_id": None,
                "reason": prop.get("reason", "author_edit"),
            }
            append_event(rec)
            applied += 1
    return applied

__all__ = [
    "_nullified_ids",
    "append_event",
    "apply_proposals",
    "find_fact_support",
    "next_event_id",
]
