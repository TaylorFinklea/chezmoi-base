#!/usr/bin/env python3
"""Check the Herdr active-agents toggle against a stand-in for Herdr's socket."""

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "dot_config/herdr/scripts/executable_toggle-active-agents.py"
CONFIG = ROOT / "dot_config/herdr/config.toml"


class FakeHerdr:
    """Holds one agent view and follows Herdr's set and clear rules."""

    def __init__(self, path, view=None, error=None):
        self.view = view
        self.error = error
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(path)
        self.server.listen()
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            try:
                client, _ = self.server.accept()
            except OSError:
                return
            with client, client.makefile("rb") as requests:
                request = json.loads(requests.readline())
                client.sendall(json.dumps(self.reply(request)).encode() + b"\n")

    def reply(self, request):
        if self.error:
            return {"id": request["id"], "error": self.error}
        params = request["params"]
        if request["method"] == "agent.view.set":
            self.view = params
        elif request["method"] != "agent.view.clear":
            return {"id": request["id"], "error": {"code": "unknown_method"}}
        elif self.view and params["source"] == self.view["source"]:
            self.view = None
        view = self.view or {}
        return {
            "id": request["id"],
            "result": {"type": "agent_view", "active": bool(view), "source": view.get("source")},
        }


class ToggleTest(unittest.TestCase):
    def setUp(self):
        # Unix socket paths are short, so stay out of the long macOS temp folder.
        folder = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "s")

    def herdr(self, **state):
        fake = FakeHerdr(self.path, **state)
        self.addCleanup(fake.server.close)
        return fake

    def toggle(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            env={**os.environ, "HERDR_SOCKET_PATH": self.path},
            capture_output=True,
            text=True,
            timeout=20,
        )

    def test_turns_on_then_off(self):
        fake = self.herdr()
        self.assertEqual(self.toggle().returncode, 0)
        view = fake.view or {}
        self.assertEqual(view["filter"]["values"], ["blocked", "done", "idle"])
        self.assertEqual(view["sort"], [{"field": "state_change_seq", "order": "desc"}])
        self.assertEqual(self.toggle().returncode, 0)
        self.assertIsNone(fake.view)

    def test_replaces_a_view_from_another_tool(self):
        fake = self.herdr(view={"source": "other:tool"})
        self.assertEqual(self.toggle().returncode, 0)
        self.assertEqual((fake.view or {}).get("label"), "recent")

    def test_reports_failures(self):
        self.assertNotEqual(self.toggle().returncode, 0)
        self.herdr(error={"code": "invalid_agent_view", "message": "no"})
        result = self.toggle()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid_agent_view", result.stderr)

    def test_config_runs_the_script(self):
        name = SCRIPT.name.removeprefix("executable_")
        self.assertTrue(re.search(rf"\.config/herdr/scripts/{re.escape(name)}\b", CONFIG.read_text()))
        self.assertTrue(os.access(SCRIPT, os.X_OK))


if __name__ == "__main__":
    unittest.main()
