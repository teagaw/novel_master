"""Analysis prompts, metrics, normalization, and deterministic checks.

Extracted verbatim from studio.py. Reads canon/llm/state/core (downward).
ANALYSIS_PLACEHOLDERS is guarded and is not re-exported by the facade.
"""
import hashlib
import json
import re

import canon
import core
import llm
from core import atomic_write, kb_path, parse_json_robust, project_language, sha256_file
from skills import skills_prompt_block
from state import load_state


def voice_check(scene: str, chars: list) -> list[dict]:
    """Rule-based voice check: verify each character's dialogue matches their voice contract.

    Returns a list of issues: [{"character": name, "issue": str, "severity": "warn|error"}].
    """
    issues = []
    lines = scene.splitlines()
    char_names = {c["name"]: c for c in chars}
    for line in lines:
        for name, c in char_names.items():
            contract = c.get("voice_contract", {})
            forbidden = contract.get("forbidden_words", [])
            # only check lines where this character speaks (name appears before a quote)
            idx = line.lower().find(name.lower())
            if idx < 0:
                continue
            # find the first quote after the character name
            quote_start = line.find('"', idx)
            if quote_start < 0:
                continue
            # extract the quoted speech
            quote_end = line.find('"', quote_start + 1)
            if quote_end < 0:
                quote_end = len(line)
            speech = line[quote_start + 1:quote_end]
            if not speech.strip():
                continue
            # check forbidden words in the quoted speech only
            speech_lower = speech.lower()
            for fw in forbidden:
                if fw.lower() in speech_lower:
                    issues.append({"character": name, "issue": f"forbidden word '{fw}' in dialogue", "severity": "warn"})
            # check sentence length of the quoted speech
            wc = len(speech.split())
            sl = contract.get("sentence_length", "")
            if "short" in sl and wc > 25:
                issues.append({"character": name, "issue": f"sentence too long ({wc} words, contract says short)", "severity": "warn"})
            if "long" in sl and wc < 5:
                issues.append({"character": name, "issue": f"sentence too short ({wc} words, contract says long)", "severity": "warn"})
    # deduplicate
    seen = set()
    unique = []
    for iss in issues:
        key = (iss["character"], iss["issue"])
        if key not in seen:
            seen.add(key)
            unique.append(iss)
    return unique

def npc_check(scene: str, npc_registry: dict) -> list[dict]:
    """Rule-based NPC consistency check: verify NPC dialogue matches registry voice tags/faction.

    For each NPC in the registry, checks if their name appears in the scene and
    whether their dialogue contains words inconsistent with their voice tags or faction.
    """
    issues = []
    scene_lower = scene.lower()
    for name, info in (npc_registry or {}).items():
        if name.lower() not in scene_lower:
            continue
        voice_tags = info.get("voice_tags", [])
        faction = info.get("faction", "")
        # check voice tags: if an NPC has a "formal" tag, flag informal words
        informal_markers = {"gonna", "yeah", "stuff", "kinda", "like", "dude", "bro"}
        formal_markers = {"therefore", "furthermore", "moreover", "indeed", "perhaps"}
        for tag in voice_tags:
            tag_lower = tag.lower()
            if tag_lower in ("formal", "noble", "educated"):
                for marker in informal_markers:
                    if marker in scene_lower and name.lower() in scene_lower:
                        idx = scene_lower.find(name.lower())
                        window = scene_lower[max(0, idx - 100):idx + 200]
                        if marker in window:
                            issues.append({"character": name, "issue": f"informal word '{marker}' used by formal NPC", "severity": "warn"})
            if tag_lower in ("rough", "street", "working-class", "crude"):
                for marker in formal_markers:
                    if marker in scene_lower and name.lower() in scene_lower:
                        idx = scene_lower.find(name.lower())
                        window = scene_lower[max(0, idx - 100):idx + 200]
                        if marker in window:
                            issues.append({"character": name, "issue": f"formal word '{marker}' used by rough NPC", "severity": "warn"})
        # check faction consistency: if NPC is in a faction, flag mentions of opposing faction loyalty
        if faction:
            opposing = {"Merchant Council": ["unmarked", "rebel"], "Wardens": ["unmarked", "smuggler"],
                        "Unmarked": ["warden", "council"]}
            for opp_word in opposing.get(faction, []):
                if opp_word in scene_lower and name.lower() in scene_lower:
                    idx = scene_lower.find(name.lower())
                    window = scene_lower[max(0, idx - 150):idx + 150]
                    if opp_word in window:
                        issues.append({"character": name, "issue": f"NPC of faction '{faction}' references opposing concept '{opp_word}'", "severity": "info"})
    # deduplicate
    seen = set()
    unique = []
    for iss in issues:
        key = (iss["character"], iss["issue"])
        if key not in seen:
            seen.add(key)
            unique.append(iss)
    return unique

def knowledge_check(scene: str, chars: list, knowledge: dict) -> list[dict]:
    """Rule-based knowledge-boundary check: flag characters referencing facts they shouldn't know."""
    issues = []
    scene_lower = scene.lower()
    for c in chars:
        cid = c["id"]
        cname = c["name"].lower()
        k = knowledge.get(cid, {})
        allowed = set(w.lower() for f in (k.get("known", []) + k.get("suspected", [])) for w in f.split() if len(w) > 4)
        for other in chars:
            if other["id"] == cid:
                continue
            for secret in other.get("secrets", []):
                for sw in [w for w in secret.lower().split() if len(w) > 4]:
                    if sw in scene_lower and cname in scene_lower and sw not in allowed:
                        idx = scene_lower.find(cname)
                        if idx >= 0:
                            window = scene_lower[max(0, idx - 200):idx + 200]
                            if sw in window:
                                issues.append({"character": c["name"], "issue": "may reference '" + sw + "' from " + other["name"] + "'s secrets (not in known/suspected)", "severity": "warn"})
    seen = set()
    unique = []
    for iss in issues:
        key = (iss["character"], iss["issue"])
        if key not in seen:
            seen.add(key)
            unique.append(iss)
    return unique

def deterministic_scene_checks(scene_text: str, chars: list, genre: str = "") -> list:
    checks = []
    if len(scene_text.split()) < 100:
        checks.append("short scene (under 100 words)")
    if any(len(s.split()) > 45 for s in re.split(r"[.!?]+", scene_text)):
        checks.append("very long sentence (over 45 words)")
    if not any(mark in scene_text for mark in ('"', "\u201c", "\u00ab")):
        checks.append("no dialogue detected")
    words = scene_text.lower().split()
    repeats = sum(1 for a, b in zip(words, words[1:]) if a == b and len(a) > 2)
    if repeats >= 3:
        checks.append("repeated consecutive words")
    return checks

def dimension_schema():
    parts = [f'"{key}":1-10' for key in core.base_dimension_order()]
    for entry in core.EXTENSIONS.get("analysis_dimensions", []):
        parts.append(f'"{entry["key"]}":1-10 ({entry["label"]}: {entry["prompt_hint"]})')
    return "{" + ",".join(parts) + "}"


def analysis_prompt(scene_text: str, chars: list, level: str = "developmental",
                    language: str = "en", lore: str = "", state: dict = None,
                    events: list = None, metrics: dict = None,
                    skills_block: str = "") -> list:
    safe_chars = [{k: v for k, v in c.items() if k not in ("secrets",)} for c in (chars or [])]
    purity = (" Do not mix languages. Keep every word in the requested language, except short direct "
              "quotations copied verbatim from the source text.")
    if language == "ar-eg":
        lang_directive = "LANGUAGE: Write your analysis and improvement plan in Egyptian Arabic dialect." + purity
    else:
        lang_directive = "LANGUAGE: Write your analysis and improvement plan in English." + purity
    level_focus = {
        "developmental": "Focus on structure, pacing, character arcs, and plot logic.",
        "line": "Focus on prose quality, voice consistency, rhythm, and word choice.",
        "copyedit": "Focus on grammar, consistency, formatting, and continuity errors.",
        "proofread": "Focus on typos, punctuation, and surface-level errors only.",
    }.get(level, "Focus on all aspects.")
    events_str = json.dumps((events or [])[:10])[:800]
    lore_short = (lore or "")[:600]
    state_str = json.dumps(state or {}, indent=2)[:600]
    system = (
        "You are a JSON-only API. Analyze the provided scene. Output ONLY a valid JSON object. "
        "No thinking, no explanation, no markdown. Just JSON.\n\n"
        ""
        "NOW ANALYZE THIS SCENE. Output JSON only. No thinking. Just JSON.\n"
        "Schema: {\"overall_rating\":1-10,\"dimensions\":" + dimension_schema() + ","
        "\"strengths\":[\"<exact quote from THIS text>\"],"
        "\"weaknesses\":[{\"issue\":\"<exact quote from THIS text>\",\"severity\":\"major|minor\"}],"
        "\"improvement_plan\":\"<1. concrete change for THIS text>\\n2. <another change>\","
        "\"level\":\"developmental\"}\n"
        "Rules: overall_rating = unweighted mean of dimensions. Never reuse the placeholder example text. "
        "Strengths and weaknesses must quote words that actually appear in THIS scene. No generic praise. "
        "Weaknesses cite specific text and explain WHY. improvement_plan REQUIRED, never empty. "
        "Default to finding 3-5 issues. If fewer, include coverage_note. "
        "Check: motivations, power balance, unmotivated decisions, emotional arc. "
        "If Arabic: check grammar, spelling, dialect naturalness. "
        f"Critique level: {level}. {level_focus}. "
        + (skills_block + "\n" if skills_block else "")
        + ("Ground in provided lore, characters, events. Do not invent canon. "
           if (lore or chars or state or events) else
           "No external canon is supplied. Treat the text as self-contained: judge only its own internal "
           "consistency, characters, and rules. Do not compare it to any other world, book, or character. ")
        + lang_directive + " "
        "Output JSON now. No thinking. Just JSON."
    )

    metrics_str = json.dumps(metrics or {}, indent=2)[:400]
    canon_parts = []
    if lore_short.strip():
        canon_parts.append(f"LORE: {lore_short}")
    if safe_chars:
        canon_parts.append(f"CHARACTERS: {json.dumps(safe_chars)}")
    if state_str.strip() and state_str.strip() != "{}":
        canon_parts.append(f"STATE: {state_str}")
    if events_str.strip() and events_str.strip() != "[]":
        canon_parts.append(f"EVENTS: {events_str}")
    canon_block = "\n\n".join(canon_parts) + "\n\n" if canon_parts else ""
    user = (
        canon_block +
        f"METRICS (computed): {metrics_str}\n\n"
        f"SCENE:\n{scene_text}\n\n"
        "Output JSON now."
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]

def deterministic_analysis_metrics(scene_text: str, chars: list) -> dict:
    """Compute deterministic metrics for a scene. No LLM needed."""
    words = scene_text.split()
    wc = len(words)
    sentences = [s.strip() for s in scene_text.replace("!", ".").replace("?", ".").split(".") if s.strip()]
    sc = len(sentences)
    avg_sl = round(wc / sc, 1) if sc > 0 else 0
    # dialogue ratio
    dialogue_chars = 0
    in_quote = False
    for ch in scene_text:
        if ch in ('"', '\u00ab', '\u201c'):
            in_quote = not in_quote
        elif in_quote:
            dialogue_chars += 1
    dialogue_ratio = round(dialogue_chars / len(scene_text) * 100, 1) if scene_text else 0
    # top words (excluding stop words)
    stop_words = {"the", "a", "an", "is", "was", "were", "are", "be", "been", "being",
                  "have", "has", "had", "do", "does", "did", "will", "would", "could",
                  "should", "may", "might", "can", "shall", "to", "of", "in", "for",
                  "on", "with", "at", "by", "from", "as", "into", "through", "during",
                  "before", "after", "above", "below", "between", "under", "again",
                  "further", "then", "once", "here", "there", "when", "where", "why",
                  "how", "all", "each", "few", "more", "most", "other", "some", "such",
                  "no", "nor", "not", "only", "own", "same", "so", "than", "too", "very",
                  "just", "and", "but", "or", "if", "because", "while", "although",
                  "the", "that", "this", "these", "those", "it", "its", "he", "she",
                  "they", "them", "their", "we", "us", "our", "you", "your", "i", "me",
                  "my", "him", "her", "his", "hers", "was", "were", "had", "did",
                  "the", "and", "of", "to", "in", "a", "that", "it", "for", "on",
                  "with", "as", "by", "at", "from", "this", "an", "be", "or", "which",
                  "but", "not", "are", "was", "were", "has", "have", "had", "will",
                  "would", "could", "should", "may", "might", "can", "shall", "do",
                  "does", "did", "if", "then", "than", "so", "such", "no", "nor",
                  "not", "only", "own", "same", "too", "very", "just", "now", "here",
                  "there", "when", "where", "why", "how", "all", "each", "few", "more",
                  "most", "other", "some", "up", "out", "about", "into", "over", "after",
                  "before", "between", "under", "above", "below", "to", "from", "off",
                  "further", "once", "he", "she", "it", "they", "we", "you", "i", "me",
                  "him", "her", "us", "my", "your", "his", "her", "its", "our", "their",
                  # Arabic stop words
                  "في", "من", "إلى", "على", "عن", "مع", "هذا", "هذه", "ذلك", "تلك",
                  "هو", "هي", "هم", "هن", "أنا", "نحن", "أنت", "أنتم", "التي", "الذي",
                  "الذين", "اللذين", "اللتين", "اللواتي", "كانت", "كان", "يكون", "تكون",
                  "قد", "لم", "لن", "لا", "ما", "مما", "إذ", "إذا", "إن", "أن", "لكن",
                  "لكي", "كي", "حتى", "أو", "أم", "بل", "ثم", "أيضا", "فقط", "حول",
                  "حده", "حول", "عند", "عندما", "حيث", "هنا", "هناك", "كل", "بعض",
                  "غير", "أي", "أيا", "من", "لقد", "لما", "لئلا", "لعل", "لئن", "أجل",
                  "بسبب", "بفضل", "بلا", "بدون", "ضمن", "خلال", "بين", "أمام", "خلف",
                  "فوق", "تحت", "داخل", "خارج", "أمام", "وراء", "بجوار", "بجانب",
                  }
    _strip_chars = '.,!?;:"' + "'()[]{}"
    from collections import Counter
    word_counts = Counter(w.lower().strip(_strip_chars) for w in words if w.lower().strip(_strip_chars) not in stop_words and len(w) > 2)
    top_words = [w for w, _ in word_counts.most_common(10)]
    # Character mentions
    char_mentions = {}
    for c in chars:
        name = c.get("name", "")
        if name:
            char_mentions[name] = scene_text.lower().count(name.lower())
    return {
        "word_count": wc,
        "sentence_count": sc,
        "avg_sentence_length": avg_sl,
        "dialogue_ratio": dialogue_ratio,
        "top_words": top_words,
        "character_mentions": char_mentions,
    }

ANALYSIS_PLACEHOLDERS = {
    "specific strength citing exact text",
    "specific issue citing exact text",
    "numbered list of concrete changes",
    "major or minor",
    "major|minor",
}

def _is_analysis_placeholder(value) -> bool:
    if not isinstance(value, str):
        return True
    text = value.strip()
    return (not text or text in ANALYSIS_PLACEHOLDERS
            or (text.startswith("<") and text.endswith(">")))

def normalize_analysis(data: dict, metrics: dict) -> dict:
    dims = data.get("dimensions") if isinstance(data.get("dimensions"), dict) else {}
    # Handle models that emit dimensions as flat top-level keys
    if not dims:
        flat = {k: data[k] for k in core.DIMENSION_KEYS if k in data}
        if flat:
            dims = flat
            data["dimensions"] = dims
    for key in list(dims):
        try:
            dims[key] = max(1, min(10, int(dims[key])))
        except (TypeError, ValueError):
            dims[key] = 5
    data["dimensions"] = dims
    if dims:
        data["overall_rating"] = round(sum(dims.values()) / len(dims))
    elif data.get("overall_rating") is None:
        data["overall_rating"] = None
        data["llm_error"] = data.get("llm_error") or "Model returned no dimension ratings"
    if data["overall_rating"] is not None:
        try:
            data["overall_rating"] = max(1, min(10, int(data["overall_rating"])))
        except (TypeError, ValueError):
            data["overall_rating"] = None
    if not isinstance(data.get("strengths"), list):
        data["strengths"] = []
    if not isinstance(data.get("weaknesses"), list):
        data["weaknesses"] = []
    data["strengths"] = [s for s in data["strengths"] if not _is_analysis_placeholder(s)]
    data["weaknesses"] = [w for w in data["weaknesses"]
                          if isinstance(w, dict) and not _is_analysis_placeholder(w.get("issue"))]
    for weakness in data["weaknesses"]:
        if _is_analysis_placeholder(weakness.get("severity")):
            weakness["severity"] = "minor"
    # Convert top-level issue/severity into a weakness if none survived filtering
    if not data["weaknesses"] and data.get("issue"):
        issue = data["issue"]
        if not _is_analysis_placeholder(issue):
            data["weaknesses"] = [{"issue": issue, "severity": data.get("severity", "minor") if not _is_analysis_placeholder(data.get("severity")) else "minor"}]
    plan = data.get("improvement_plan")
    if _is_analysis_placeholder(plan):
        data["improvement_plan"] = ""
    if not isinstance(data.get("improvement_plan"), str) or not data["improvement_plan"].strip():
        issues = [w.get("issue", "") for w in data["weaknesses"]
                  if isinstance(w, dict) and w.get("issue")]
        data["improvement_plan"] = ("\n".join(f"{i+1}. Address: {iss}" for i, iss in enumerate(issues))
                                    if issues else
                                    "1. Review and refine prose quality.\n2. Check character voice consistency.")
    data["metrics"] = metrics
    return data

def analyze_scene(n: int, level: str = "developmental") -> dict | None:
    scene_path = kb_path("scenes") / f"scene_{n:02d}.md"
    if not scene_path.exists():
        return None
    scene_text = scene_path.read_text(encoding="utf-8")
    if len(scene_text) > core.CHAPTER_MAX_CHARS:
        return {"error": "scene_too_long", "limit": core.CHAPTER_MAX_CHARS,
                "input_chars": len(scene_text), "scene": n}
    skills_block = skills_prompt_block(scene_text[:500])
    skills_sig = hashlib.sha256(skills_block.encode("utf-8")).hexdigest()
    meta_path = kb_path("scenes") / f"scene_{n:02d}_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    current_hash = sha256_file(scene_path)
    cached = meta.get("analysis")
    if cached and cached.get("scene_hash") == current_hash:
        if meta.get("analysis_signature", core.base_signature()) == core.analysis_signature():
            if not skills_block or cached.get("skills_sig") == skills_sig:
                return cached
    lore, chars, state, all_events = canon.canon_context()
    events = [ev for ev in all_events if ev.get("scene") == n]
    metrics = deterministic_analysis_metrics(scene_text, chars)
    language = project_language()
    msgs = analysis_prompt(scene_text, chars, level, language, lore, state, events, metrics,
                           skills_block)
    data = {}
    error = ""
    for _attempt in range(2):
        try:
            raw = llm.llm_call(core.CONFIG["auditor_model"], msgs, core.CONFIG.get("max_tokens_analysis", 4000), 0.2, json_mode=True)
            parsed = parse_json_robust(raw)
            if isinstance(parsed, dict) and not parsed.get("error") and (parsed.get("dimensions") or any(k in parsed for k in core.DIMENSION_KEYS)):
                data = parsed
                break
            if isinstance(parsed, dict) and not parsed.get("error") and not data:
                data = parsed
        except Exception as e:
            error = str(e)
            break
    if not data:
        return {"error": error or "Model returned no analysis", "scene": n}
    data = normalize_analysis(data, metrics)
    run = int(meta.get("chat_run_counter", 0)) + 1
    meta["chat_run_counter"] = run
    data["scene"] = n
    data["level"] = level
    data["scene_hash"] = current_hash
    data["analysis_run"] = run
    data["skills_sig"] = skills_sig
    if data.get("overall_rating") is not None:
        meta["analysis"] = data
        meta["analysis_signature"] = core.analysis_signature()
        atomic_write(meta_path, json.dumps(meta, indent=2))
    return data

def save_analysis_plan(n: int, plan: str) -> bool:
    meta_path = kb_path("scenes") / f"scene_{n:02d}_meta.json"
    if not meta_path.exists():
        return False
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False
    if "analysis" not in meta:
        meta["analysis"] = {}
    meta["analysis"]["improvement_plan"] = plan
    meta["analysis"]["plan_edited"] = True
    atomic_write(meta_path, json.dumps(meta, indent=2))
    return True

def load_analysis(n: int) -> dict | None:
    meta_path = kb_path("scenes") / f"scene_{n:02d}_meta.json"
    if not meta_path.exists():
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    data = meta.get("analysis")
    if not isinstance(data, dict):
        return data
    stored = meta.get("analysis_signature", core.base_signature())
    if stored == core.analysis_signature():
        return data
    result = dict(data)
    dims = data.get("dimensions") if isinstance(data.get("dimensions"), dict) else {}
    result["stale"] = True
    result["missing_dimensions"] = sorted(k for k in core.DIMENSION_ORDER if k not in dims)
    result["rated_total"] = len(dims)
    result["rated_denominator"] = len(core.DIMENSION_ORDER)
    return result

__all__ = [
    "ANALYSIS_PLACEHOLDERS",
    "_is_analysis_placeholder",
    "analysis_prompt",
    "analyze_scene",
    "deterministic_analysis_metrics",
    "deterministic_scene_checks",
    "knowledge_check",
    "load_analysis",
    "normalize_analysis",
    "npc_check",
    "save_analysis_plan",
    "voice_check",
]
