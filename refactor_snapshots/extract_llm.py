"""Phase 2.2 helper: extract llm.py from studio.py, preserving load_dotenv order."""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "studio.py").read_text(encoding="utf-8")
lines = src.splitlines(keepends=True)
tree = ast.parse(src, filename="studio.py")

names = {"API_KEY", "BASE_URL", "api_keys", "llm_call", "log_usage"}
segments = []
for node in tree.body:
    name = None
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        name = node.name
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                name = t.id
    if name in names:
        segments.append((node.lineno, "".join(lines[node.lineno - 1:node.end_lineno])))
segments.sort(key=lambda x: x[0])
assert len(segments) == 5, segments

dotenv = [ln.rstrip() for ln in lines if "load_dotenv(" in ln]
assert len(dotenv) == 2, dotenv

header = '''"""LLM transport and key handling.

Extracted verbatim from studio.py in Phase 2.2. Owns API_KEY and BASE_URL
(frozen at import, after both load_dotenv calls) and the three transport
functions. Reads core.CONFIG through the module; no second config load.
"""
import os
import time
from datetime import datetime, timezone

import httpx
from dotenv import load_dotenv

import core
from core import kb_path, log_failure


'''
body = "\n\n".join(seg.rstrip() for _, seg in segments) + "\n"
out = header + "\n".join(dotenv) + "\n\n\n" + body + "\n"
out += ('__all__ = ["API_KEY", "BASE_URL", "api_keys", "llm_call", "log_usage"]\n')
(ROOT / "llm.py").write_text(out, encoding="utf-8")
print("wrote llm.py", len(out.splitlines()), "lines")
print("load_dotenv order:")
for ln in dotenv:
    print(" ", ln)
