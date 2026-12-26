from types import SimpleNamespace

import pytest
from google.genai import errors

from src import llm


class FakeModels:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def generate_content(self, model, contents, config):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def make_client(outcomes):
    return SimpleNamespace(models=FakeModels(outcomes))


def reply(text):
    return SimpleNamespace(text=text, candidates=[SimpleNamespace(finish_reason="STOP")])


def test_returns_stripped_text():
    client = make_client([reply("  hello  ")])
    assert llm.generate("system", "user", client=client) == "hello"


def test_rate_limit_is_retried(monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)
    limit = errors.ClientError(429, {"error": {"message": "quota"}})
    client = make_client([limit, limit, reply("ok")])
    assert llm.generate("system", "user", client=client) == "ok"
    assert client.models.calls == 3


def test_bad_key_is_not_retried(monkeypatch):
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)
    client = make_client([errors.ClientError(403, {"error": {"message": "denied"}})])
    with pytest.raises(errors.ClientError):
        llm.generate("system", "user", client=client)
    assert client.models.calls == 1


def test_empty_reply_raises_a_clear_error():
    client = make_client([reply(None)])
    with pytest.raises(RuntimeError, match="no text"):
        llm.generate("system", "user", client=client)
