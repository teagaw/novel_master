"""Generation prompts, scene creation, and reconciliation.

Extracted verbatim from studio.py. Reads scenes/state/events/canon/llm/core
(downward); no same-layer imports.
"""
import json
import re
from datetime import datetime, timezone

import core
import llm
from canon import apply_audit_extras
from core import atomic_write, genre_style_rules, kb_path, parse_json_robust, project_base, project_genre, project_language, project_subgenre, project_writing_directives, sha256_file
from events import append_event, apply_proposals, next_event_id
from scenes import flag_downstream, git_commit_scene, next_scene_number, recent_feedback, retrieve_relevant_scenes, save_snapshot, snapshot_path
from skills import skills_prompt_block
from state import apply_state_updates, load_state, rebuild_state_from_events


def showrunner_prompt(lore: str, chars: list, state: dict, history: str, direction: str, brief: str = "",
                      feedback: str = "", npc_registry: dict = None, plot_threads: list = None,
                      timeline: list = None, language: str = "en", genre: str = "",
                      subgenre: str = "", skills_block: str = "", feedback_constraints: str = "",
                      writing_directives: str = "", chat_notes: str = "") -> list:
    # Strip private fields (secrets) so character knowledge stays isolated (§7.1/§10).
    safe_chars = [{k: v for k, v in c.items() if k not in ("secrets",)} for c in chars]
    char_block = json.dumps(safe_chars, indent=2)
    state_block = json.dumps(state, indent=2)
    npc_block = json.dumps(npc_registry or {}, indent=2) if npc_registry else "(none)"
    threads_block = json.dumps(plot_threads or [], indent=2) if plot_threads else "(none)"
    timeline_block = json.dumps((timeline or [])[-5:], indent=2) if timeline else "(none)"
    if language == "ar-eg":
        lang_directive = ("LANGUAGE: Write ALL prose, dialogue, choices, and summaries in Egyptian Arabic (عامية مصرية). "
                          "Use colloquial Egyptian dialect, NOT formal Arabic (فصحى). "
                          "Characters speak naturally in Egyptian vernacular. "
                          "Narration can be slightly more formal but still accessible. "
                          "Do NOT use Gulf, Levantine, or Maghrebi dialect. Egyptian only.")
    else:
        lang_directive = "LANGUAGE: Write in English."
    style_rules = genre_style_rules(genre, subgenre)
    style_block = f"GENRE STYLE RULES ({genre}" + (f" / {subgenre}" if subgenre else "") + "):\n" + style_rules if style_rules else ""
    skills_block_full = skills_block if skills_block else ""
    feedback_block = f"FEEDBACK CONSTRAINTS (from reader ratings — address these):\n{feedback_constraints}" if feedback_constraints else ""
    writing_block = (f"\nWRITING CONSTRAINTS (from project settings — obey strictly):\n{writing_directives}"
                     if writing_directives else "")
    chat_block = (f"\nAUTHOR CHAT NOTES (author discussion about the previous scene — honor it):\n{chat_notes}\n"
                  if chat_notes.strip() else "")
    system = f"""You are the Showrunner of a novel. You write ONE scene at a time.

{lang_directive}{writing_block}

{style_block}

{skills_block_full}

{feedback_block}{chat_block}

WORLD LORE:
{lore}

CHARACTERS (voice contracts - obey them strictly):
{char_block}

CURRENT CHARACTER STATE:
{state_block}

NPC REGISTRY (minor characters, factions, grudges):
{npc_block}

ACTIVE PLOT THREADS (mysteries, promises, foreshadowing, conflicts):
{threads_block}

RECENT TIMELINE (last 5 entries):
{timeline_block}

RULES:
- Write {core.CONFIG.get("scene_word_target", "600-800 words (soft target; dramatic purpose decides)")}.
- Obey world lore and character voices. No purple prose. Short sentences.
- Characters know ONLY what their knowledge ledger says they know. Do not leak secrets.
- Violence has consequences. Magic drains stamina.
- End the scene at a decision point.
- Output format (strict):
  SCENE:
  <prose>

  CHOICES:
  1. <choice>
  2. <choice>
  3. <choice>
  (generate 3 to 5 choices that arise naturally from the scene's tension; always allow custom input)
"""
    brief_block = f"\nSCENE BRIEF (author constraints - obey strictly):\n{brief}\n" if brief.strip() else ""
    feedback_block = f"\nAUTHOR FEEDBACK ON RECENT SCENES (apply these lessons):\n{feedback}\n" if feedback.strip() else ""
    user = f"""RECENT STORY SO FAR (last scenes):
{history if history else "(none yet - this is scene 1)"}

DIRECTOR DIRECTION FOR THIS SCENE:
{direction}
{brief_block}
{feedback_block}
Write the scene now."""
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]

def auditor_prompt(scene_text: str, chars: list, language: str = "en") -> list:
    safe_chars = [{k: v for k, v in c.items() if k not in ("secrets",)} for c in chars]
    if language == "ar-eg":
        lang_note = "The scene is in Egyptian Arabic. Extract facts in Egyptian Arabic where applicable."
    else:
        lang_note = "The scene is in English."
    system = ("You are a data extraction engine. " + lang_note + " Read the scene. Extract ONLY hard factual state changes.\n" +
              'If a change is ambiguous, flag it as UNCERTAIN. Do not infer. Do not interpret metaphor.\n' +
              'Output strict JSON only, no markdown fences, matching this schema:\n' +
              '{\n' +
              '  "events": [{"type": "action|dialogue|discovery|injury|item_gain|item_loss|relationship_change|location_change", "actor": "char_id or null", "summary": "short factual", "target": "char_id or null", "uncertain": false, "state_updates": {"char_id": {"location": "str or null", "inventory_add": [], "inventory_remove": [], "status": "str or null", "relationships": {"other_char_id": "str"}}}}],\n' +
              '  "characters_present": ["char_id"],\n' +
              '  "location": "str",\n' +
              '  "plot_threads": [{"id": "thread_id", "type": "mystery|promise|foreshadowing|conflict|object", "description": "short", "status": "open|resolved", "characters": ["char_id"], "introduced_scene": 1}],\n' +
              '  "timeline_entry": {"scene": 1, "date": "day 3", "duration": "1 hour", "location": "Salt Market", "characters_present": ["c1"]},\n' +
              '  "npc_updates": [{"name": "NPC Name", "voice_tags": ["gruff", "merchant"], "faction": "Merchant Council", "grudge": "none", "last_interaction_scene": 1}],\n' +
              '  "knowledge_updates": {"char_id": {"learned": ["fact the character now knows"], "suspected": ["fact they now suspect"]}}\n' +
              '}\n\n' +
              'Put state_updates INSIDE each event (per-event deltas). If an event has no state change, set "state_updates": {}. Do NOT use a top-level state_updates field.')
    user = f"CHARACTERS: {json.dumps(safe_chars)}\n\nSCENE:\n{scene_text}\n\nExtract now."
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]

def split_scene_and_choices(raw: str):
    # Split on CHOICES: marker
    m = re.search(r"SCENE:\s*(.*?)\n\s*CHOICES:\s*(.*)", raw, re.DOTALL | re.IGNORECASE)
    if m:
        scene = m.group(1).strip()
        choices_raw = m.group(2).strip()
    else:
        lines = raw.splitlines()
        cut = len(lines)
        for i in range(len(lines) - 1, -1, -1):
            if re.match(r"\s*\d+\.\s", lines[i]):
                cut = i
            else:
                if cut != len(lines):
                    break
        scene = "\n".join(lines[:cut]).strip()
        choices_raw = "\n".join(lines[cut:]).strip()
    choices = []
    for line in choices_raw.splitlines():
        line = line.strip()
        mm = re.match(r"(\d+)\.\s*(.+)", line)
        if mm:
            choices.append(mm.group(2).strip())
    scene = re.sub(r"^SCENE:\s*", "", scene, flags=re.IGNORECASE).strip()
    lowered = scene.lower()
    if (re.match(r"^(here'?s\s+(a\s+)?thinking process|thinking process:)", scene, re.IGNORECASE)
            or "<prose>" in lowered or "<choice>" in lowered
            or scene.lstrip().startswith("`")):
        return "", choices
    return scene, choices

def reconciler_prompt(original: str, edited: str, chars: list, events: list) -> list:
    safe_chars = [{k: v for k, v in c.items() if k not in ("secrets",)} for c in chars]
    orig_short = original[:1200]
    edited_short = edited[:1200]
    events_short = json.dumps(events[:10])[:800]
    system = "You are a JSON-only API. Compare two versions of a scene. Output ONLY a valid JSON object. No analysis, no explanation, no markdown. Just JSON."
    system += "\nSchema: {\"summary\":\"...\",\"passages_changed\":[\"...\"],\"affected_events\":[104],\"proposals\":[{\"proposal_id\":\"p1\",\"op\":\"nullify\",\"target_event_id\":104,\"description\":\"...\",\"confidence\":0.9,\"auto_safe\":false,\"downstream_entities\":[\"key\"]}],\"downstream_entities\":[\"key\"]}"
    system += "\nops: add|modify|remove|nullify. auto_safe=true only for spelling/grammar rewording. Be conservative."
    user = "CHARACTERS: " + json.dumps(safe_chars) + "\n\nORIGINAL:\n" + orig_short + "\n\nEDITED:\n" + edited_short + "\n\nEVENTS: " + events_short + "\n\nOutput JSON now."
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]

def reconcile_scene(n: int) -> dict | None:
    """Generate reconciliation proposals for an edited (dirty) scene.

    Returns a dict with summary, passages_changed, affected_events, proposals,
    downstream_entities, downstream_scenes. Returns None if no snapshot/original.
    """
    scene_path = kb_path("scenes") / f"scene_{n:02d}.md"
    snap = snapshot_path(n)
    meta_path = kb_path("scenes") / f"scene_{n:02d}_meta.json"
    if not scene_path.exists() or not snap.exists() or not meta_path.exists():
        return None
    original = snap.read_text(encoding="utf-8")
    edited = scene_path.read_text(encoding="utf-8")
    if original.strip() == edited.strip():
        # no actual change; clear dirty
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            meta["status"] = "accepted"
            meta["hash"] = sha256_file(scene_path)
            atomic_write(meta_path, json.dumps(meta, indent=2))
            save_snapshot(n, edited)
        except (json.JSONDecodeError, OSError):
            pass
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    _cp = kb_path("characters")
    chars = json.loads(_cp.read_text(encoding="utf-8")) if _cp.exists() else []
    # Prefer events from the event log (which have event_ids) over meta.events (legacy)
    events = []
    log_path = kb_path("events") / "event_log.jsonl"
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
                if ev.get("scene") == n:
                    events.append(ev)
            except json.JSONDecodeError:
                continue
    if not events:
        events = meta.get("events", []) or []
    try:
        raw = llm.llm_call(core.CONFIG["auditor_model"], reconciler_prompt(original, edited, chars, events),
                       core.CONFIG["max_tokens_auditor"], 0.2, json_mode=True)
        data = parse_json_robust(raw)
    except Exception as e:  # broad: reconciler/auditor failure -> report, don't crash
        return {"error": str(e)}
    entities = data.get("downstream_entities", []) or []
    downstream = flag_downstream(entities, after_scene=n)
    data["downstream_scenes"] = downstream
    data["scene"] = n
    return data

def apply_reconciliation(proposals: list[dict], scene: int | None = None,
                        downstream_entities: list[str] | None = None) -> dict:
    """Apply accepted proposals: append retcons, rebuild state, refresh snapshot/hash.

    Returns {applied, rebuilt, flagged_scenes}.
    """
    accepted = [p for p in proposals if p.get("accepted", True)]
    applied = apply_proposals([{**p, "scene": scene} for p in accepted])
    new_state = rebuild_state_from_events()
    atomic_write(kb_path("state"), json.dumps(new_state, indent=2))
    # clear dirty + update hash/snapshot for the reconciled scene
    if scene is not None:
        sp = kb_path("scenes") / ("scene_%02d.md" % scene)
        mp = kb_path("scenes") / ("scene_%02d_meta.json" % scene)
        if sp.exists() and mp.exists():
            try:
                meta = json.loads(mp.read_text(encoding="utf-8"))
                meta["status"] = "reconciled"
                meta["hash"] = sha256_file(sp)
                atomic_write(mp, json.dumps(meta, indent=2))
                save_snapshot(scene, sp.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError, ValueError):
                pass
    entities = downstream_entities or []
    for p in accepted:
        entities = entities + (p.get("downstream_entities") or [])
    flagged = flag_downstream(entities, after_scene=scene) if entities else []
    return {"applied": applied, "rebuilt": True, "flagged_scenes": flagged}

def apply_scene_audit(n: int, audit: dict | None, replace: bool = False) -> dict:
    """Append an auditor result's events for scene n, rebuild and write state, then apply
    canon extras (plot threads, timeline, knowledge, NPCs). With replace, nullify the
    scene's existing non-retcon events first. Returns the rebuilt state.
    """
    audit = audit or {}
    if replace:
        log_path = kb_path("events") / "event_log.jsonl"
        stale = []
        if log_path.exists():
            for line in log_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if ev.get("scene") == n and ev.get("type") != "retcon":
                    stale.append(ev.get("event_id"))
        apply_proposals([{"op": "nullify", "target_event_id": eid, "scene": n} for eid in stale])
    now = datetime.now(timezone.utc).isoformat()
    scene_updates = audit.get("state_updates") or {}
    if not isinstance(scene_updates, dict):
        scene_updates = {}
    carried = False
    for ev in audit.get("events") or []:
        su = ev.get("state_updates")
        if su is None:
            su = scene_updates
            carried = True
        record = {"event_id": next_event_id(), "scene": n, "ts": now, **ev}
        record["state_updates"] = su if isinstance(su, dict) else {}
        append_event(record)
    if scene_updates and not carried:
        append_event({"event_id": next_event_id(), "scene": n, "ts": now, "type": "state",
                      "summary": "state updates", "state_updates": scene_updates})
    new_state = rebuild_state_from_events()
    atomic_write(kb_path("state"), json.dumps(new_state, indent=2))
    if audit:
        apply_audit_extras(audit)
    return new_state

def add_scene(text: str, improve: bool = False, options: list = None, direction: str = "",
              chat_notes: str = "") -> dict:
    """Add a new scene to the current project from draft text. Optionally improve it."""
    if options is None:
        options = []
    text = text.strip()
    if not text:
        return {"ok": False, "error": "Empty text"}
    n = next_scene_number()
    base = project_base()
    chars_path = kb_path("characters")
    chars = json.loads(chars_path.read_text(encoding="utf-8")) if chars_path.exists() else []
    chars = [{k: v for k, v in c.items() if k != "secrets"} for c in chars]
    # If improve, run through showrunner
    if improve:
        state = load_state()
        lore_path = kb_path("lore")
        lore = lore_path.read_text(encoding="utf-8") if lore_path.exists() else ""
        npc_path = kb_path("npc_registry")
        npc_registry = json.loads(npc_path.read_text(encoding="utf-8")) if npc_path.exists() else {}
        threads_path = kb_path("plot_threads")
        plot_threads = json.loads(threads_path.read_text(encoding="utf-8")) if threads_path.exists() else []
        timeline_path = kb_path("timeline")
        timeline = json.loads(timeline_path.read_text(encoding="utf-8")) if timeline_path.exists() else []
        language = project_language()
        genre = project_genre()
        subgenre = project_subgenre()
        instructions = [core.IMPROVE_OPTIONS.get(o, o) for o in options if o in core.IMPROVE_OPTIONS]
        if direction:
            instructions.append(direction)
        improve_dir = "Improve this scene. " + " ".join(instructions) if instructions else "Improve this scene's prose quality."
        skills_block = skills_prompt_block(improve_dir + " " + text[:500])
        history = retrieve_relevant_scenes(improve_dir, chars, 3)
        msgs = showrunner_prompt(lore, chars, state, history, improve_dir, "", "",
                                 npc_registry, plot_threads, timeline, language, genre, subgenre,
                                 skills_block, feedback_constraints=recent_feedback(3),
                                 writing_directives=project_writing_directives(),
                                 chat_notes=chat_notes)
        raw = llm.llm_call(core.CONFIG["showrunner_model"], msgs, core.CONFIG["max_tokens_showrunner"], core.CONFIG["temperature"])
        text, choices = split_scene_and_choices(raw)
    else:
        choices = []
    sp = kb_path("scenes") / ("scene_%02d.md" % n)
    atomic_write(sp, text)
    save_snapshot(n, text)
    audit = None
    try:
        raw = llm.llm_call(core.CONFIG["auditor_model"], auditor_prompt(text, chars, project_language()),
                           core.CONFIG["max_tokens_auditor"], 0.2, scene_ref=n, json_mode=True)
        parsed = parse_json_robust(raw)
        if isinstance(parsed, dict) and parsed.get("events"):
            audit = parsed
    except Exception as e:  # broad: auditor failure must not lose the prose
        core.log_failure("add_scene audit", e)
    if audit:
        apply_scene_audit(n, audit)
    meta = {"scene": n, "hash": sha256_file(sp), "status": "accepted",
            "characters_present": (audit or {}).get("characters_present", []),
            "location": (audit or {}).get("location"),
            "events": (audit or {}).get("events", []), "choices": choices}
    atomic_write(kb_path("scenes") / ("scene_%02d_meta.json" % n), json.dumps(meta, indent=2))
    git_commit_scene(n, "added scene %d" % n)
    return {"ok": True, "scene": n, "text": text, "choices": choices, "audit": audit}

__all__ = [
    "add_scene",
    "apply_reconciliation",
    "apply_scene_audit",
    "auditor_prompt",
    "reconcile_scene",
    "reconciler_prompt",
    "showrunner_prompt",
    "split_scene_and_choices",
]
