"""Chat history, action validation, reply parsing, and prompts.

Extracted verbatim from studio.py. Reads skills/state/core (downward).
CHAT_ACTIONS is guarded and is not re-exported by the facade.
"""
import json
import os
import re
from pathlib import Path

import core
from core import kb_path, project_language, sha256_file
from events import find_fact_support
from skills import skills_prompt_block
from state import load_state


def chat_path(scene: int) -> Path:
    return kb_path("scenes") / f"scene_{scene:02d}_chat.jsonl"

CHAT_ACTIONS = {"rewrite_plan"}

def load_chat(scene: int) -> list:
    p = chat_path(scene)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out

def append_chat(scene: int, messages: list):
    p = chat_path(scene)
    p.parent.mkdir(parents=True, exist_ok=True)
    with core.EVENT_LOG_LOCK:
        with p.open("a", encoding="utf-8") as f:
            for m in messages:
                f.write(json.dumps(m, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

def clear_chat(scene: int) -> bool:
    p = chat_path(scene)
    if p.exists():
        p.unlink()
        return True
    return False

def recent_chat_notes(scene: int, limit: int = 6, max_chars: int = 1500) -> str:
    """Format the last chat messages as Author/Assistant notes for generation."""
    lines = []
    for m in load_chat(scene)[-limit:]:
        if not isinstance(m, dict):
            continue
        role = m.get("role")
        content = m.get("content")
        if role not in ("user", "assistant") or not isinstance(content, str) or not content.strip():
            continue
        lines.append(("Author: " if role == "user" else "Assistant: ") + content.strip())
    return "\n".join(lines)[:max_chars]

def _validate_action(action: dict) -> dict | None:
    if not isinstance(action, dict):
        return None
    kind = action.get("type")
    if kind not in CHAT_ACTIONS:
        return None
    args = action.get("args")
    if not isinstance(args, dict):
        args = {}
    if kind == "rewrite_plan":
        text = args.get("text")
        if not isinstance(text, str) or not text.strip():
            return None
        if len(text) > 4000:
            return None
        return {"type": "rewrite_plan", "args": {"text": text}}
    return None

def split_chat_reply(raw: str) -> tuple:
    if not raw:
        return "", []
    first_line = raw.strip().splitlines()[0].lower() if raw.strip() else ""
    reasoning_markers = ("here's a thinking process", "thinking process:", "analyze user input",
                         "analyze the request", "let's outline", "let's write", "i need to",
                         "the user is asking", "step 1:", "1. **")
    if any(first_line.startswith(m) for m in reasoning_markers):
        return "The model returned reasoning instead of a reply. Try again.", []
    actions = []
    text = raw
    matches = list(re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL | re.IGNORECASE))
    if matches:
        last = matches[-1]
        try:
            obj = json.loads(last.group(1))
            if isinstance(obj, dict) and isinstance(obj.get("actions"), list):
                actions = [a for a in (_validate_action(x) for x in obj["actions"]) if a]
                text = raw[:last.start()].strip()
        except (json.JSONDecodeError, ValueError):
            pass
    else:
        m = re.search(r"\{[^{}]*\"actions\"\s*:\s*\[.*\]\s*\}\s*$", raw, re.DOTALL)
        if m:
            try:
                obj = json.loads(m.group(0))
                if isinstance(obj, dict) and isinstance(obj.get("actions"), list):
                    actions = [a for a in (_validate_action(x) for x in obj["actions"]) if a]
                    text = raw[:m.start()].strip()
            except (json.JSONDecodeError, ValueError):
                pass
    return text, actions

def _detect_language(text: str) -> str:
    if any("\u0600" <= c <= "\u06ff" for c in text):
        return "ar-eg"
    return "en"

def chat_context(scene: int, include_analysis: bool = True, plan: str = "") -> dict:
    scene_path = kb_path("scenes") / f"scene_{scene:02d}.md"
    scene_text = (scene_path.read_text(encoding="utf-8") if scene_path.exists() else "")[:4000]
    lore_path = kb_path("lore")
    lore = lore_path.read_text(encoding="utf-8") if lore_path.exists() else ""
    chars_path = kb_path("characters")
    try:
        chars = json.loads(chars_path.read_text(encoding="utf-8")) if chars_path.exists() else []
    except (json.JSONDecodeError, OSError):
        chars = []
    chars = [{k: v for k, v in c.items() if k != "secrets"} for c in chars if isinstance(c, dict)]
    fact_support = []
    for c in chars[:3]:
        name = c.get("name")
        if isinstance(name, str) and name.strip():
            fact_support.extend(find_fact_support(name)[:3])
    state = load_state() if kb_path("state").exists() else None
    meta_path = kb_path("scenes") / f"scene_{scene:02d}_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    analysis = meta.get("analysis") if include_analysis else None
    if not isinstance(analysis, dict):
        analysis = None
    if not plan.strip():
        plan = (analysis or {}).get("improvement_plan", "") if isinstance(analysis, dict) else ""
    scene_hash = meta.get("analysis", {}).get("scene_hash") if isinstance(meta.get("analysis"), dict) else None
    analysis_run = meta.get("chat_run_counter", 0) if isinstance(meta.get("chat_run_counter"), int) else 0
    if not analysis_run and isinstance(analysis, dict):
        analysis_run = analysis.get("analysis_run", 0)
    language = project_language()
    if _detect_language(scene_text) == "ar-eg":
        language = "ar-eg"
    skills = skills_prompt_block("chat " + scene_text[:200])
    return {
        "scene": scene,
        "scene_text": scene_text,
        "lore": lore,
        "chars": chars,
        "state": state,
        "analysis": analysis,
        "plan": plan,
        "skills": skills,
        "language": language,
        "scene_hash": scene_hash,
        "analysis_run": analysis_run,
        "fact_support": fact_support,
    }

def chat_prompt(ctx: dict, history: list, message: str) -> list:
    scene_text = ctx["scene_text"]
    total = len(scene_text)
    scene_slice = scene_text[:4000]
    lore_slice = (ctx["lore"] or "")[:1500]
    chars_slice = json.dumps(ctx["chars"] or [])[:2000]
    skills_slice = (ctx["skills"] or "")[:2000]
    analysis_slice = json.dumps(ctx["analysis"], ensure_ascii=False)[:2000] if ctx["analysis"] else ""
    plan_slice = (ctx["plan"] or "")[:1500]
    lang = ctx["language"]
    lang_directive = ("Egyptian Arabic dialect" if lang == "ar-eg" else "English")
    fact_support = ctx.get("fact_support") or []
    fact_block = ""
    if fact_support:
        fact_block = ("\n\nFACT SUPPORT (event-log evidence; cite it when relevant):\n"
                      + json.dumps(fact_support, ensure_ascii=False)[:1500])
    stale_note = ""
    if ctx.get("analysis") and ctx.get("scene_hash"):
        current_hash = sha256_file(kb_path("scenes") / f"scene_{ctx['scene']:02d}.md") if (kb_path("scenes") / f"scene_{ctx['scene']:02d}.md").exists() else None
        if current_hash and current_hash != ctx["scene_hash"]:
            stale_note = "WARNING: the scene text changed after this analysis; scores may refer to prose that no longer exists.\n\n"
    system = (
        "You are a candid co-writer discussing a scene with its author. "
        "Explain scores, defend them when asked, and revise the improvement plan when the author "
        "gives context. Hold your assessment unless the author gives new information about the text; "
        "say plainly when you are conceding. Chat never alters stored scores — only the improvement "
        "plan. If you mention score changes, it is just text; the stored rating is never modified. "
        "Discuss in " + lang_directive + ". Do not mix languages except direct quotations from the "
        "source text. The scene text provided is the first " + str(len(scene_slice)) + " of " + str(total) +
        " characters; say so when the relevant passage is beyond what is visible. "
        "Do not output a thinking process, plan, or reasoning transcript. "
        "If you want to propose an app action, append a single trailing fenced ```json block of the "
        "form {\"actions\":[{\"type\":\"...\",\"args\":{...}}]}. Never claim an action was executed; "
        "always propose. "
        "Never modify prose, lore, or state. "
        "Actions available: rewrite_plan {text: non-empty string, max 4000 chars}."
        + fact_block
    )
    parts = []
    if stale_note:
        parts.append(stale_note)
    if scene_slice:
        parts.append("SCENE (first " + str(len(scene_slice)) + " of " + str(total) + " chars):\n" + scene_slice)
    if analysis_slice:
        parts.append("ANALYSIS:\n" + analysis_slice)
    if plan_slice:
        parts.append("IMPROVEMENT PLAN:\n" + plan_slice)
    if lore_slice:
        parts.append("LORE:\n" + lore_slice)
    if chars_slice and chars_slice != "[]":
        parts.append("CHARACTERS:\n" + chars_slice)
    if skills_slice:
        parts.append(skills_slice)
    context = "\n\n".join(parts)
    messages = [{"role": "system", "content": system}]
    # Keep the latest action-bearing message whole; reduce older ones to a note.
    latest_action_idx = -1
    for i in range(len(history) - 1, -1, -1):
        if isinstance(history[i], dict) and history[i].get("actions"):
            latest_action_idx = i
            break
    for i, m in enumerate(history):
        if not isinstance(m, dict):
            continue
        role = m.get("role", "user")
        if role not in ("user", "assistant"):
            role = "user"
        content = m.get("content", "")
        if i != latest_action_idx and m.get("actions"):
            content = "[proposed a plan rewrite]"
        if role == "user":
            content = content[:1500]
        else:
            content = content[:500]
        messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": context + "\n\nAUTHOR MESSAGE:\n" + message})
    return messages

def draft_chat_prompt(draft: str, analysis: dict, history: list, message: str) -> list:
    """Chat about a pasted draft and its analysis, before any project exists."""
    lang = "Egyptian Arabic" if _detect_language(message) == "ar-eg" else "English"
    system = ("You are a candid co-writer discussing a draft with its author. "
              "Explain the scores, cite specific lines from the draft, and propose concrete revisions. "
              "Do not rewrite the whole draft unless asked. Ask a clarifying question when it helps. "
              f"Reply in {lang}.")
    if isinstance(analysis, dict) and analysis:
        system += "\n\nANALYSIS:\n" + json.dumps(analysis, ensure_ascii=False)[:4000]
    system += "\n\nDRAFT:\n" + (draft or "")[:12000]
    messages = [{"role": "system", "content": system}]
    for m in (history or [])[-10:]:
        if not isinstance(m, dict) or m.get("role") not in ("user", "assistant"):
            continue
        content = m.get("content")
        if isinstance(content, str) and content.strip():
            messages.append({"role": m["role"], "content": content[:4000]})
    messages.append({"role": "user", "content": message})
    return messages

__all__ = [
    "CHAT_ACTIONS",
    "_detect_language",
    "_validate_action",
    "append_chat",
    "chat_context",
    "chat_path",
    "chat_prompt",
    "clear_chat",
    "draft_chat_prompt",
    "load_chat",
    "recent_chat_notes",
    "split_chat_reply",
]
