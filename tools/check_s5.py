"""S5-04 supplied check: play through the front proxy and wait for the sphinx verdict.

Usage: uv run python tools/check_s5.py east east east east   (route of levels/sphinx.json)
"""
import json
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:18080/api/"


def request(route, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(BASE + route, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=5) as response:
        return response.status, json.load(response)


def play(moves):
    for attempt in range(60):
        try:
            _, frame = request("state")
            break
        except (URLError, OSError):
            if attempt == 59:
                raise
            time.sleep(1)
    assert frame["state"]["turn"] == 0, "Start a fresh game"
    for move in moves:
        _, frame = request("actions", {"action": move})
    dialogue = frame["state"]["interaction"]
    assert dialogue and dialogue["status"] == "question", "Check the route to the exit"
    code, _ = request("answer", {"interaction_id": dialogue["id"], "answer": "echo"})
    assert code == 202, "Expected an asynchronous verdict"
    for _ in range(50):
        _, frame = request("state")
        if frame["state"]["status"] == "won":
            print("Victory!")
            return
        time.sleep(0.1)
    raise RuntimeError("The simulated sphinx did not accept the answer")


if __name__ == "__main__":
    play(sys.argv[1:])
