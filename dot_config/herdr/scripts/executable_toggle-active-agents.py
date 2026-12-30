#!/usr/bin/env python3
"""Toggle Herdr's agent list between every agent and the recent activity.

Recent activity is every agent that is waiting for you or has finished, newest
change first. Herdr calls a finished agent "done" until you look at it and "idle"
after that; both stay, so opening one does not move it. Agents that were opened
but never used are idle too, and Herdr's filters cannot leave them out. The view
lives in the Herdr server, so a server restart shows every agent again.
"""

import json
import os
import socket
import sys

SOURCE = "dotfiles:active-agents"
VIEW = {
    "source": SOURCE,
    "label": "recent",
    "filter": {"op": "in", "field": "status", "values": ["blocked", "done", "idle"]},
    "sort": [{"field": "state_change_seq", "order": "desc"}],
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
