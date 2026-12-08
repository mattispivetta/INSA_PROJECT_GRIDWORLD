"""S5: addresses read from the environment, so the same code runs on the host and in containers."""
import json
import sys

import pytest

from gridworld import llm_support, web_support


class FakeApp:
    def __init__(self):
        self.calls = []

    def run(self, **kwargs):
        self.calls.append(kwargs)


def run_launcher(monkeypatch):
    """Run launch() on N0 without opening a server; return the arguments given to run()."""
    app = FakeApp()
    monkeypatch.setattr(sys, "argv", ["api_render", "--level", "levels/n0.json"])
    web_support.launch(lambda engine: app)
    return app.calls[0]


def test_api_listens_on_loopback_by_default(monkeypatch):
    monkeypatch.delenv("GRIDWORLD_BIND", raising=False)
    call = run_launcher(monkeypatch)
    assert call["host"] == "127.0.0.1"
    assert call["port"] == 8000


def test_container_sets_bind_address(monkeypatch):
    monkeypatch.setenv("GRIDWORLD_BIND", "0.0.0.0")
    assert run_launcher(monkeypatch)["host"] == "0.0.0.0"


@pytest.mark.parametrize(("base", "expected"), [
    (None, "http://127.0.0.1:11434/api/chat"),
    ("http://127.0.0.1:11435", "http://127.0.0.1:11435/api/chat"),
    ("http://ollama:11434/", "http://ollama:11434/api/chat"),
], ids=["default", "host-container", "compose-trailing-slash"])
def test_ollama_url_from_environment(monkeypatch, base, expected):
    if base is None:
        monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    else:
        monkeypatch.setenv("OLLAMA_BASE_URL", base)
    assert llm_support.chat_url() == expected


def test_llm_json_posts_to_configured_url(monkeypatch):
    seen = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            content = json.dumps({"question": "Q?", "expected_answer": "a cup"})
            return json.dumps({"done": True, "message": {"content": content}}).encode()

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        return Response()

    monkeypatch.setenv("OLLAMA_BASE_URL", "http://ollama:11434")
    monkeypatch.setattr(llm_support, "urlopen", fake_urlopen)
    result = llm_support.llm_json("prompt", {}, "riddle")
    assert seen["url"] == "http://ollama:11434/api/chat"
    assert result == {"question": "Q?", "expected_answer": "a cup"}
