"""Skill file loading and prompt-block assembly.

Extracted verbatim from studio.py in Phase 3.2. Imports only core (downward);
no guarded names are owned here. Skills are also an existing data-only
extension point: adding a markdown file is enough to register a skill.
"""
from pathlib import Path

from core import atomic_write, kb_path


def skills_dir() -> "Path":
    return kb_path("skills")

def list_skills() -> list:
    sd = skills_dir()
    if not sd.exists():
        return []
    out = []
    for p in sorted(sd.glob("*.md")):
        text = p.read_text(encoding="utf-8")
        meta = {"name": p.stem, "trigger": "", "active": True, "body": text}
        if text.startswith("---"):
            parts = text.split("---", 2)
            if len(parts) >= 3:
                for line in parts[1].strip().splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        k = k.strip().lower()
                        v = v.strip()
                        if k == "name":
                            meta["name"] = v
                        elif k == "trigger":
                            meta["trigger"] = v
                        elif k == "active":
                            meta["active"] = v.lower() in ("true", "1", "yes")
                meta["body"] = parts[2].strip()
        out.append({"file": p.name, "name": meta["name"], "trigger": meta["trigger"],
                    "active": meta["active"], "body": meta["body"]})
    return out

def load_active_skills(context: str = "") -> list:
    skills = list_skills()
    active = []
    for s in skills:
        if not s["active"]:
            continue
        trigger = s["trigger"].lower()
        if not trigger or trigger == "always":
            active.append(s)
        elif context and trigger in context.lower():
            active.append(s)
    return active

def skills_prompt_block(context: str = "") -> str:
    skills = load_active_skills(context)
    if not skills:
        return ""
    parts = ["APPLICABLE WRITING/BRIEFING SKILLS (follow these):"]
    for s in skills:
        parts.append("\n--- Skill: " + s["name"] + " ---\n" + s["body"])
    return "\n".join(parts)

def save_skill(filename: str, name: str, trigger: str, active: bool, body: str):
    sd = skills_dir()
    sd.mkdir(parents=True, exist_ok=True)
    path = sd / filename
    content = "---\nname: " + name + "\ntrigger: " + trigger + "\nactive: " + str(active).lower() + "\n---\n\n" + body + "\n"
    atomic_write(path, content)

def delete_skill(filename: str) -> bool:
    p = skills_dir() / filename
    if p.exists():
        p.unlink()
        return True
    return False

__all__ = [
    "delete_skill",
    "list_skills",
    "load_active_skills",
    "save_skill",
    "skills_dir",
    "skills_prompt_block",
]
