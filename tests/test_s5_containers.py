"""S5-01: the API address comes from GRIDWORLD_BIND, so the same code runs on the host and in a container."""
import sys

from gridworld import web_support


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
