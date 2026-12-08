"""Edge cases for llm.py: key rotation, retries, response parsing, usage log."""
import json

import httpx
import pytest

import core
import llm


class FakeResponse:
    def __init__(self, data=None, status=200):
        self._data = data or {}
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "status", request=httpx.Request("POST", "http://x"),
                response=httpx.Response(self.status_code))

    def json(self):
        return self._data


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def post(self, url, headers=None, json=None):
        self.calls.append({"url": url, "headers": headers, "body": json})
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def _install(monkeypatch, responses):
    client = FakeClient(responses)
    monkeypatch.setattr(llm.httpx, "Client", lambda timeout: client)
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)
    return client


def _ok(content="hello", usage=None):
    return FakeResponse({"choices": [{"message": {"content": content}}],
                         "usage": usage or {}})


# ---------- api_keys ----------

def test_api_keys_empty(monkeypatch):
    monkeypatch.setattr(llm, "API_KEY", "")
    monkeypatch.setenv("OPENROUTER_API_KEYS", "")
    monkeypatch.setitem(core.CONFIG, "key_fallbacks", [])
    assert llm.api_keys() == []


def test_api_keys_multiple_and_fallback_order(monkeypatch):
    monkeypatch.setattr(llm, "API_KEY", "base")
    monkeypatch.setenv("OPENROUTER_API_KEYS", " a, b ,, ")
    monkeypatch.setenv("FALLBACK_ONE", "f1")
    monkeypatch.delenv("FALLBACK_TWO", raising=False)
    monkeypatch.setitem(core.CONFIG, "key_fallbacks", ["FALLBACK_ONE", "FALLBACK_TWO"])
    assert llm.api_keys() == ["base", "a", "b", "f1"]


def test_api_keys_does_not_duplicate_base_key(monkeypatch):
    monkeypatch.setattr(llm, "API_KEY", "a")
    monkeypatch.setenv("OPENROUTER_API_KEYS", "a,b")
    monkeypatch.setitem(core.CONFIG, "key_fallbacks", [])
    assert llm.api_keys() == ["a", "b"]


def test_api_keys_fallback_duplicate_skipped(monkeypatch):
    monkeypatch.setattr(llm, "API_KEY", "")
    monkeypatch.setenv("OPENROUTER_API_KEYS", "a")
    monkeypatch.setenv("FB", "a")
    monkeypatch.setitem(core.CONFIG, "key_fallbacks", ["FB"])
    assert llm.api_keys() == ["a"]


# ---------- llm_call ----------

def test_llm_call_without_keys_raises(monkeypatch):
    monkeypatch.setattr(llm, "api_keys", lambda: [])
    with pytest.raises(RuntimeError, match="No API keys found"):
        llm.llm_call("m", [], 10, 0.1)


def test_llm_call_success_and_usage_log(project, monkeypatch):
    (project / "usage_log.jsonl").touch()
    client = _install(monkeypatch, [_ok("result", {"prompt_tokens": 10,
                                                   "completion_tokens": 5,
                                                   "total_tokens": 15})])
    monkeypatch.setattr(llm, "api_keys", lambda: ["k"])
    assert llm.llm_call("m", [{"role": "user"}], 10, 0.1, scene_ref=3) == "result"
    call = client.calls[0]
    assert call["url"] == llm.BASE_URL + "/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer k"
    assert call["body"] == {"model": "m", "messages": [{"role": "user"}],
                            "max_tokens": 10, "temperature": 0.1}
    entry = json.loads((project / "usage_log.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert entry["model"] == "m"
    assert entry["scene_ref"] == 3
    assert entry["prompt_tokens"] == 10
    assert entry["completion_tokens"] == 5
    assert entry["total_tokens"] == 15


def test_llm_call_json_mode_sets_response_format(project, monkeypatch):
    client = _install(monkeypatch, [_ok()])
    monkeypatch.setattr(llm, "api_keys", lambda: ["k"])
    llm.llm_call("m", [], 10, 0.1, json_mode=True)
    assert client.calls[0]["body"]["response_format"] == {"type": "json_object"}


def test_llm_call_log_false_skips_usage_log(project, monkeypatch):
    _install(monkeypatch, [_ok("result", {"prompt_tokens": 10, "completion_tokens": 5})])
    monkeypatch.setattr(llm, "api_keys", lambda: ["k"])
    assert llm.llm_call("m", [], 10, 0.1, log=False) == "result"
    assert (project / "usage_log.jsonl").read_text(encoding="utf-8") == ""


def test_llm_call_reasoning_fallback(project, monkeypatch):
    _install(monkeypatch, [FakeResponse({"choices": [{"message": {"reasoning": "thought"}}]})])
    monkeypatch.setattr(llm, "api_keys", lambda: ["k"])
    assert llm.llm_call("m", [], 10, 0.1) == "thought"


def test_llm_call_empty_content_retries_then_raises(project, monkeypatch):
    _install(monkeypatch, [_ok("  "), _ok("  ")])
    monkeypatch.setattr(llm, "api_keys", lambda: ["k"])
    with pytest.raises(RuntimeError, match="empty content"):
        llm.llm_call("m", [], 10, 0.1)


def test_llm_call_no_choices_surfaces_provider_message(project, monkeypatch):
    _install(monkeypatch, [
        FakeResponse({"error": {"message": "provider down"}}),
        FakeResponse({"error": {"message": "provider down"}}),
    ])
    monkeypatch.setattr(llm, "api_keys", lambda: ["k"])
    with pytest.raises(RuntimeError, match="provider down"):
        llm.llm_call("m", [], 10, 0.1)


def test_llm_call_retries_after_non_retryable_error(project, monkeypatch):
    _install(monkeypatch, [ValueError("boom"), _ok("second")])
    monkeypatch.setattr(llm, "api_keys", lambda: ["k"])
    assert llm.llm_call("m", [], 10, 0.1) == "second"


def test_llm_call_rotates_key_on_429(project, monkeypatch):
    error = httpx.HTTPStatusError("429", request=httpx.Request("POST", "http://x"),
                                  response=httpx.Response(429))
    client = _install(monkeypatch, [error, _ok("ok")])
    monkeypatch.setattr(llm, "api_keys", lambda: ["first", "second"])
    assert llm.llm_call("m", [], 10, 0.1) == "ok"
    assert [c["headers"]["Authorization"] for c in client.calls] == [
        "Bearer first", "Bearer second"]


@pytest.mark.parametrize("status", [402, 408, 500, 502, 503])
def test_llm_call_rotates_on_other_retryable_statuses(project, monkeypatch, status):
    error = httpx.HTTPStatusError("err", request=httpx.Request("POST", "http://x"),
                                  response=httpx.Response(status))
    client = _install(monkeypatch, [error, _ok("ok")])
    monkeypatch.setattr(llm, "api_keys", lambda: ["a", "b"])
    assert llm.llm_call("m", [], 10, 0.1) == "ok"
    assert client.calls[-1]["headers"]["Authorization"] == "Bearer b"


def test_llm_call_attempt_cap(project, monkeypatch):
    client = _install(monkeypatch, [ValueError("one"), ValueError("two"), ValueError("three")])
    monkeypatch.setattr(llm, "api_keys", lambda: ["a", "b", "c", "d"])
    with pytest.raises(ValueError, match="three"):
        llm.llm_call("m", [], 10, 0.1)
    assert len(client.calls) == 3


# ---------- log_usage ----------

def test_log_usage_prices_known_model(project, monkeypatch):
    (project / "usage_log.jsonl").touch()
    monkeypatch.setitem(core.CONFIG, "pricing_per_1m_tokens", {"m": {"input": 2.0, "output": 4.0}})
    llm.log_usage("m", {"prompt_tokens": 1_000_000, "completion_tokens": 500_000,
                        "total_tokens": 1_500_000}, scene_ref=2)
    entry = json.loads((project / "usage_log.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert entry["cost_usd"] == 4.0
    assert entry["scene_ref"] == 2


def test_log_usage_unknown_model_and_missing_usage(project):
    (project / "usage_log.jsonl").touch()
    llm.log_usage("unknown", {})
    entry = json.loads((project / "usage_log.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert entry["prompt_tokens"] == 0
    assert entry["completion_tokens"] == 0
    assert entry["cost_usd"] == 0
    assert entry["ts"].endswith("+00:00")


# ---------- usage_summary ----------

def test_usage_summary_missing_file(project):
    (project / "usage_log.jsonl").unlink()
    assert llm.usage_summary()["calls"] == 0


def test_usage_summary_totals_and_skips_garbage(project):
    (project / "usage_log.jsonl").write_text(
        '{"model":"m","prompt_tokens":10,"completion_tokens":5,"total_tokens":15,"cost_usd":0.5}\n'
        'not json\n'
        '{"model":"m","prompt_tokens":2,"completion_tokens":3,"total_tokens":null,"cost_usd":0.25}\n',
        encoding="utf-8")
    d = llm.usage_summary()
    assert d["calls"] == 2 and d["total_tokens"] == 20
    assert d["cost_usd"] == 0.75 and d["by_model"]["m"]["calls"] == 2
