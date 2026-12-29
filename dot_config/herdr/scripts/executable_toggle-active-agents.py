#!/usr/bin/env python3
"""Toggle Herdr's agent list between every agent and the active ones.

Active means blocked, working, or done but not looked at yet. The view lives in
the Herdr server, so a server restart shows every agent again.
"""

import json
import os
import socket
import sys

SOURCE = "dotfiles:active-agents"
VIEW = {
    "source": SOURCE,
    "label": "active",
    "filter": {"op": "in", "field": "status", "values": ["blocked", "done", "working"]},
    "sort": [
        {"field": "attention", "order": "desc"},
        {"field": "state_change_seq", "order": "desc"},
    ],
}


def call(method, params):
    request = {"id": SOURCE, "method": method, "params": params}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect(os.environ["HERDR_SOCKET_PATH"])
        client.sendall(json.dumps(request).encode() + b"\n")
        with client.makefile("rb") as replies:
            reply = json.loads(replies.readline())
    if "error" in reply:
        raise RuntimeError(reply["error"])
    return reply["result"]


def main():
    # Herdr has no call that reads the current view. Clearing a source that owns
    # nothing changes nothing and reports the view that is on.
    current = call("agent.view.clear", {"source": SOURCE + ":probe"})
    if current.get("source") == SOURCE:
        call("agent.view.clear", {"source": SOURCE})
    else:
        call("agent.view.set", VIEW)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        sys.exit(f"toggle-active-agents: {error!r}")
