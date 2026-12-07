"""Terminal entry point.

Extracted verbatim from studio.py. Implements cli.py per plan section 3.5:
imports project modules, never the facade, and owns its own __main__ guard.
"""
import builtins
import json
from datetime import datetime, timezone

import canon
from canon import apply_audit_extras
import chat
import core
import llm
from analysis import deterministic_scene_checks, knowledge_check, npc_check, voice_check
from core import atomic_write, kb_path, parse_json_robust, project_genre, project_language, project_subgenre, project_writing_directives, sha256_file
from events import append_event, next_event_id
from generation import auditor_prompt, showrunner_prompt, split_scene_and_choices
from scenes import next_scene_number, recent_feedback, retrieve_relevant_scenes, save_snapshot
from skills import skills_prompt_block
from state import apply_state_updates, load_state


def main():
    _lp = kb_path("lore")
    lore = _lp.read_text(encoding="utf-8") if _lp.exists() else ""
    _cp = kb_path("characters")
    chars = json.loads(_cp.read_text(encoding="utf-8")) if _cp.exists() else []
    state = load_state()

    print("=" * 60)
    print("NOVEL STUDIO - Phase 0 (terminal)")
    print("=" * 60)
    print(f"Model: {core.CONFIG['showrunner_model']}")
    print(f"API key: {'set' if llm.API_KEY else 'MISSING - set OPENROUTER_API_KEY'}")
    print()

    while True:
        n = next_scene_number()
        print(f"\n--- Generating Scene {n:02d} ---")
        suggested = ""
        lc = kb_path("last_choice")
        if lc.exists():
            suggested = lc.read_text(encoding="utf-8").strip()
        prompt = "Director direction"
        if suggested:
            prompt += f" [Enter = '{suggested[:60]}']"
        prompt += ": "
        direction = input(prompt).strip()
        if not direction:
            direction = suggested if suggested else "Continue the story naturally from where it left off."
        brief = input("Scene brief (optional constraints, or Enter to skip): ").strip()

        npc_registry = json.loads((kb_path("npc_registry")).read_text(encoding="utf-8")) if (kb_path("npc_registry")).exists() else {}
        plot_threads = json.loads((kb_path("plot_threads")).read_text(encoding="utf-8")) if (kb_path("plot_threads")).exists() else []
        timeline = json.loads((kb_path("timeline")).read_text(encoding="utf-8")) if (kb_path("timeline")).exists() else []
        language = project_language()
        genre = project_genre()
        subgenre = project_subgenre()
        skills_block = skills_prompt_block(direction + " " + brief + " " + genre)

        history = retrieve_relevant_scenes(direction, chars, 5)
        chat_notes = chat.recent_chat_notes(n - 1) if n > 1 else ""
        msgs = showrunner_prompt(lore, chars, state, history, direction, brief, "",
                                 npc_registry, plot_threads, timeline, language, genre, subgenre,
                                 skills_block, feedback_constraints=recent_feedback(5),
                                 writing_directives=project_writing_directives(),
                                 chat_notes=chat_notes)
        print("Calling Showrunner...")
        try:
            raw = llm.llm_call(core.CONFIG["showrunner_model"], msgs, core.CONFIG["max_tokens_showrunner"], core.CONFIG["temperature"], scene_ref=n)
        except Exception as e:  # broad: provider/parse failure -> log and skip scene
            print(f"ERROR: {e}")
            continue

        scene, choices = split_scene_and_choices(raw)
        print("\n" + "=" * 60)
        print(scene)
        print("=" * 60)

        # State Auditor
        print("\nRunning State Auditor...")
        audit = None
        try:
            a_raw = llm.llm_call(core.CONFIG["auditor_model"], auditor_prompt(scene, chars, language), core.CONFIG["max_tokens_auditor"], 0.2, scene_ref=n, json_mode=True)
            audit = parse_json_robust(a_raw)
        except Exception as e:  # broad: auditor/parse failure -> skip state update
            print(f"Auditor failed: {e}. State not updated this scene.")

        # Save scene
        scene_path = kb_path("scenes") / f"scene_{n:02d}.md"
        atomic_write(scene_path, scene)
        save_snapshot(n, scene)
        meta = {
            "scene": n,
            "hash": sha256_file(scene_path),
            "status": "accepted",
            "characters_present": (audit or {}).get("characters_present", []),
            "location": (audit or {}).get("location"),
            "events": (audit or {}).get("events", []),
            "choices": choices,
        }
        atomic_write(kb_path("scenes") / f"scene_{n:02d}_meta.json", json.dumps(meta, indent=2))

        # Append events (with monotonic event_id; store per-event state_updates for rebuildability)
        scene_level_updates = (audit or {}).get("state_updates", {}) or {}
        for ev in (audit or {}).get("events", []):
            ev_su = ev.get("state_updates")
            if ev_su is None:
                ev_su = scene_level_updates
            ev_record = {"event_id": next_event_id(), "scene": n, "ts": datetime.now(timezone.utc).isoformat(), **ev}
            ev_record["state_updates"] = ev_su if isinstance(ev_su, dict) else {}
            append_event(ev_record)

        # Apply state updates (per-event, with scene-level fallback for old auditor output)
        if audit:
            applied_any = False
            for ev in (audit or {}).get("events", []):
                su = ev.get("state_updates")
                if su is None:
                    su = (audit or {}).get("state_updates", {}) or {}
                if isinstance(su, dict) and su:
                    apply_state_updates(state, su)
                    applied_any = True
            if not applied_any and (audit or {}).get("state_updates"):
                apply_state_updates(state, audit["state_updates"])
                applied_any = True
            if applied_any:
                atomic_write(kb_path("state"), json.dumps(state, indent=2))
            apply_audit_extras(audit)
        # Phase 3: voice + knowledge + NPC checks (rule-based, no LLM)
        det_issues = deterministic_scene_checks(scene, chars, genre)
        if det_issues:
            print("Scene checks: " + "; ".join(det_issues))
        v_issues = voice_check(scene, chars)
        k_path = kb_path("character_knowledge")
        knowledge = json.loads(k_path.read_text(encoding="utf-8")) if k_path.exists() else {}
        k_issues = knowledge_check(scene, chars, knowledge)
        npc_path = kb_path("npc_registry")
        npc_reg = json.loads(npc_path.read_text(encoding="utf-8")) if npc_path.exists() else {}
        n_issues = npc_check(scene, npc_reg)
        all_issues = v_issues + k_issues + n_issues
        if all_issues:
            print("  Checks:")
            for iss in all_issues:
                print(f"    [{iss['severity']}] {iss['character']}: {iss['issue']}")

        # Print choices
        print("\nCHOICES:")
        for i, c in enumerate(choices, 1):
            print(f"  {i}. {c}")
        print("  (or type your own direction)")

        # Wait for input for NEXT scene
        ans = input("\nYour choice for next scene (number or text, 'q' to quit): ").strip()
        if ans.lower() in ("q", "quit", "exit"):
            print("Saved. Goodbye.")
            break
        # store chosen direction by writing a tiny pending file? Just keep in loop variable via re-prompt next iteration.
        # We'll pass direction via env-ish: write to a pending file.
        if ans.isdigit() and 1 <= int(ans) <= len(choices):
            chosen = choices[int(ans) - 1]
        else:
            chosen = ans if ans else "Continue the story naturally."
        # Save chosen direction as next default by appending to a scratch file (optional)
        (kb_path("last_choice")).write_text(chosen, encoding="utf-8")

__all__ = [
    "main",
]


if __name__ == "__main__":
    main()
