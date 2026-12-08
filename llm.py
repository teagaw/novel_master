"""LLM transport and key handling.

Extracted verbatim from studio.py in Phase 2.2. Owns API_KEY and BASE_URL
(frozen at import, after both load_dotenv calls) and the three transport
functions. Reads core.CONFIG through the module; no second config load.
"""
import json
import os
import time
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv

import core
from core import kb_path, log_failure


load_dotenv(core.BASE / ".env")
load_dotenv(core.BASE.parent.parent / ".env")  # repo root


API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()

BASE_URL = core.CONFIG["openrouter_base_url"]

def api_keys() -> list[str]:
    # Return the list of API keys to try, in order (rotation).
    keys = []
    multi = os.getenv("OPENROUTER_API_KEYS", "").strip()
    if multi:
        keys.extend(k.strip() for k in multi.split(",") if k.strip())
    if API_KEY and API_KEY not in keys:
        keys.insert(0, API_KEY)
    # config fallbacks: list of env var names
    for var in (core.CONFIG.get("key_fallbacks") or []):
        v = os.getenv(var, "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys

def llm_call(model: str, messages: list, max_tokens: int, temperature: float, scene_ref=None,
             json_mode: bool = False, log: bool = True) -> str:
    keys = api_keys()
    if not keys:
        raise RuntimeError("No API keys found. Set OPENROUTER_API_KEY or OPENROUTER_API_KEYS in .env.")
    last_err = None
    attempt = 0
    for key in keys:
        for _ in range(2):
            if attempt >= 3:
                break
            attempt += 1
            headers = {
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://local.novel-studio",
                "X-Title": "Novel Studio Phase0",
            }
            payload = {
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            try:
                timeout = httpx.Timeout(120.0, connect=15.0, read=60.0, write=15.0)
                with httpx.Client(timeout=timeout) as c:
                    r = c.post(f"{BASE_URL}/chat/completions", headers=headers, json=payload)
                    r.raise_for_status()
                    data = r.json()
                if not data.get("choices"):
                    last_err = RuntimeError(data.get("error", {}).get("message", "no choices"))
                    log_failure("llm_call response with " + model, last_err)
                else:
                    usage = data.get("usage", {})
                    if log:
                        log_usage(model, usage, scene_ref=scene_ref)
                    msg = data["choices"][0]["message"]
                    content = msg.get("content") or msg.get("reasoning") or ""
                    if content.strip():
                        return content
                    last_err = RuntimeError("empty content")
                    log_failure("llm_call content with " + model, last_err)
            except Exception as e:  # broad: retry on any provider/parse failure
                last_err = e
                log_failure("llm_call attempt with " + model, e)
                # retryable? rotate key on 429/402/timeout
                status = getattr(getattr(e, "response", None), "status_code", None)
                if status in (429, 402, 408, 500, 502, 503):
                    break  # try next key
            if attempt < 3:
                time.sleep(2 ** (attempt - 1))
    raise last_err if last_err else RuntimeError("llm_call failed")

def log_usage(model: str, usage: dict, scene_ref=None):
    pricing = core.CONFIG.get("pricing_per_1m_tokens", {}).get(model, {"input": 0.0, "output": 0.0})
    pt = usage.get("prompt_tokens") or 0
    ct = usage.get("completion_tokens") or 0
    cost = (pt * pricing.get("input", 0.0) + ct * pricing.get("output", 0.0)) / 1_000_000
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "model": model,
        "scene_ref": scene_ref,
        "prompt_tokens": pt,
        "completion_tokens": ct,
        "total_tokens": usage.get("total_tokens"),
        "cost_usd": round(cost, 6),
    }
    with (kb_path("usage_log")).open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

def usage_summary() -> dict:
    """Cumulative calls, tokens, and cost from the usage log (malformed lines skipped)."""
    summary = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
               "total_tokens": 0, "cost_usd": 0.0, "by_model": {}}
    p = kb_path("usage_log")
    if not p.exists():
        return summary
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict):
            continue
        model = entry.get("model") if isinstance(entry.get("model"), str) else "unknown"
        pt = entry.get("prompt_tokens") if isinstance(entry.get("prompt_tokens"), int) else 0
        ct = entry.get("completion_tokens") if isinstance(entry.get("completion_tokens"), int) else 0
        tt = entry.get("total_tokens")
        if not isinstance(tt, int):
            tt = pt + ct
        cost = entry.get("cost_usd") if isinstance(entry.get("cost_usd"), (int, float)) else 0.0
        for bucket in (summary, summary["by_model"].setdefault(model, {
                "calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
                "total_tokens": 0, "cost_usd": 0.0})):
            bucket["calls"] += 1
            bucket["prompt_tokens"] += pt
            bucket["completion_tokens"] += ct
            bucket["total_tokens"] += tt
            bucket["cost_usd"] += cost
    summary["cost_usd"] = round(summary["cost_usd"], 6)
    for bucket in summary["by_model"].values():
        bucket["cost_usd"] = round(bucket["cost_usd"], 6)
    return summary

__all__ = ["API_KEY", "BASE_URL", "api_keys", "llm_call", "log_usage", "usage_summary"]
