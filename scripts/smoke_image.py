"""Check a freshly started image through its real MCP endpoint.

Runs inside the container, with only the standard library:

    docker exec -i <container> python - < scripts/smoke_image.py

It creates a deck, so point it only at a container with a throwaway collection.
"""

import json
import os
import time
import urllib.error
import urllib.request

BASE = f"http://127.0.0.1:{os.environ.get('ANKI_MCP_PORT', '8770')}"
DECK = "CI smoke test"
session_id = None


def check(ok, message):
    # Not `assert`: that disappears under PYTHONOPTIMIZE.
    if not ok:
        raise SystemExit(f"FAIL: {message}")
    print(f"ok: {message}")


def wait_until_healthy(seconds=60):
    deadline = time.monotonic() + seconds
    while True:
        try:
            with urllib.request.urlopen(f"{BASE}/healthz", timeout=4) as response:
                return json.load(response)
        except OSError as error:  # includes URLError and the 503 HTTPError
            if time.monotonic() > deadline:
                raise SystemExit(f"FAIL: not healthy after {seconds}s: {error}")
            time.sleep(1)


def post(message, token):
    global session_id
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-06-18",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    request = urllib.request.Request(
        f"{BASE}/mcp", json.dumps({"jsonrpc": "2.0", **message}).encode(), headers
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        session_id = response.headers.get("Mcp-Session-Id") or session_id
        body = response.read().decode()
    # The reply is plain JSON or a server-sent event stream.
    events = [
        line[5:]
        for line in body.splitlines()
        if line.startswith("data:") and line[5:].strip()
    ]
    text = events[-1] if events else body
    return json.loads(text) if text.strip() else {}


def main():
    token = os.environ["ANKI_MCP_BEARER_TOKEN"]
    check(wait_until_healthy().get("collection_open") is True, "collection is open")

    try:
        post({"id": 1, "method": "tools/list"}, token=None)
        status = 200
    except urllib.error.HTTPError as error:
        status = error.code
    check(status == 401, f"a request without a token gets 401 (got {status})")

    reply = post(
        {
            "id": 2,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "ci-smoke", "version": "0"},
            },
        },
        token,
    )
    check("result" in reply, "initialize succeeds")
    post({"method": "notifications/initialized"}, token)

    def call(number, name, arguments):
        reply = post(
            {
                "id": number,
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            },
            token,
        )
        result = reply.get("result")
        # isError is optional in MCP; leaving it out means success.
        check(result is not None and not result.get("isError"), f"{name} succeeds")
        return json.dumps(result)

    call(3, "create_deck", {"name": DECK})
    check(DECK in call(4, "list_decks", {}), "the new deck is listed")
    call(5, "list_note_types", {})


main()
