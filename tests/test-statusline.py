import copy
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "dot_codex" / "statusline.py"
STATE_KEY = "com.openai/codex-statusline-state"
# 2100-01-05T15:20:00Z, a Tuesday far enough ahead to count as a future reset.
WEEKLY_RESET = 4102845600


def window(percent, minutes, resets_at=None):
    return {"used_percent": percent, "window_minutes": minutes, "resets_at": resets_at}


def limit(limit_id, primary=None, secondary=None):
    return {
        "limit_id": limit_id,
        "limit_name": None,
        "primary_limit": primary,
        "secondary_limit": secondary,
    }


class StatuslineTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "demo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/feature/one")

        # A bogus GIT_DIR must not redirect the branch lookup.
        env = dict(os.environ, TZ="UTC", LC_ALL="C", GIT_DIR="/nonexistent")
        self.server = subprocess.Popen(
            [sys.executable, "-u", str(SCRIPT)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            env=env,
        )
        self.addCleanup(self.stop)
        self.request_id = 0
        entrypoint = self.request("tools/list")["result"]["tools"][0]["_meta"]
        self.uri = entrypoint["openai/ui"]["entrypoints"][0]["resourceUri"]
        self.state = {
            "app": {"cli_version": "1.2.3", "display_mode": "standard"},
            "config": {"statusline_items": []},
            "account": {
                "rate_limits": [
                    limit("other", window(98, 10080)),
                    limit("codex", window(65, 10080, WEEKLY_RESET)),
                ]
            },
            "thread": {
                "id": "t1",
                "name": "Fix footer",
                "agent": {"state": "working"},
                "model": {
                    "display_name": "Model X",
                    "provider": "test",
                    "reasoning_level": "high",
                },
                "workspace": {"cwd": str(self.repo)},
                "permissions": {"display_name": "Workspace", "type": "disabled"},
                "usage": {"context": {"used_tokens": 48200, "used_percentage": 24}},
            },
        }

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, env=env)

    def stop(self):
        self.server.stdin.close()
        self.server.wait(timeout=5)
        self.server.stdout.close()

    def request(self, method, params=None):
        self.request_id += 1
        message = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {},
        }
        self.server.stdin.write(json.dumps(message).encode() + b"\n")
        self.server.stdin.flush()
        reply = json.loads(self.server.stdout.readline())
        self.assertEqual(reply["id"], self.request_id)
        return reply

    def tree(self, state):
        reply = self.request(
            "resources/read", {"uri": self.uri, "_meta": {STATE_KEY: state}}
        )
        (content,) = reply["result"]["contents"]
        self.assertEqual(content["uri"], self.uri)
        self.assertEqual(content["mimeType"], "application/json")
        return json.loads(content["text"])

    def rows(self, state):
        """Return each row as (text, color) pairs."""
        tree = self.tree(state)
        return [
            [(f["children"][0], f["props"]["color"]) for f in row["children"]]
            for row in (tree["children"] if tree else [])
        ]

    def usage(self, state):
        return [text for text, _ in self.rows(state)[-1]]

    def test_discovery(self):
        info = self.request("initialize")["result"]["serverInfo"]
        self.assertEqual(info["name"], "codex-footer")
        (tool,) = self.request("tools/list")["result"]["tools"]
        self.assertEqual((tool["name"], tool["title"]), ("statusline", "Codex Dashboard"))
        self.assertEqual(
            tool["_meta"]["openai/ui"]["entrypoints"],
            [{"type": "statusline", "resourceUri": self.uri}],
        )
        self.assertEqual(self.request("nope")["error"]["code"], -32601)
        bad = self.request("resources/read", {"uri": "ui://other"})
        self.assertEqual(bad["error"]["code"], -32602)

    def test_full_snapshot(self):
        self.assertEqual(
            self.rows(self.state),
            [
                [
                    ("demo", "status-path"),
                    ("⎇ feature/one", "status-branch"),
                    ("Model X high", "status-model"),
                    ("working", "status-state"),
                    ("Workspace", "status-mode"),
                    ("Codex v1.2.3", "status-metadata"),
                ],
                [
                    ("ctx 24% ▓░░░░ 48k", "green"),
                    ("7d 65% ▓▓▓░░ →Tue", "yellow"),
                    ("Fix footer", "status-thread"),
                ],
            ],
        )
        for row in self.tree(self.state)["children"]:
            self.assertEqual(row["props"], {"gap": 2, "rowGap": 0, "wrap": "wrap"})

    def test_changing_snapshots(self):
        self.rows(self.state)
        self.git("symbolic-ref", "HEAD", "refs/heads/two")
        changed = copy.deepcopy(self.state)
        changed["app"]["cli_version"] = "1.3.0"
        changed["thread"]["agent"]["state"] = "ready"
        changed["thread"]["name"] = "x" * 100
        identity, usage = self.rows(changed)
        self.assertEqual(
            [text for text, _ in identity],
            ["demo", "⎇ two", "Model X high", "ready", "Workspace", "Codex v1.3.0"],
        )
        self.assertEqual(usage[-1], ("x" * 23 + "…", "status-thread"))

    def test_missing_fields(self):
        for empty in ({}, {"thread": None, "account": None, "app": None}):
            self.assertIsNone(self.tree(empty))
        sparse = {
            "account": {"rate_limits": [limit("codex")]},
            "thread": {
                "name": None,
                "model": {"display_name": "Model X"},
                "workspace": {"cwd": str(self.repo.parent)},
                "usage": {"context": {}},
            },
        }
        self.assertEqual(
            self.rows(sparse),
            [[(self.repo.parent.name, "status-path"), ("Model X", "status-model")]],
        )

    def test_overage_and_colors(self):
        for percent, text, color in (
            (0, "ctx 0% ░░░░░ 48k", "green"),
            (50, "ctx 50% ▓▓▓░░ 48k", "yellow"),
            (80, "ctx 80% ▓▓▓▓░ 48k", "red"),
            (130, "ctx 130% ▓▓▓▓▓ 48k", "red"),
        ):
            self.state["thread"]["usage"]["context"]["used_percentage"] = percent
            self.assertEqual(self.rows(self.state)[1][0], (text, color))

    def test_context_count_without_percentage(self):
        context = self.state["thread"]["usage"]["context"]
        context["used_percentage"] = None
        self.assertEqual(self.rows(self.state)[1][0], ("ctx 48k", "status-usage"))
        del context["used_percentage"]
        self.assertEqual(self.rows(self.state)[1][0], ("ctx 48k", "status-usage"))

    def test_weekly_limit_and_resets(self):
        self.state["thread"]["name"] = None
        limits = self.state["account"]["rate_limits"]
        # Past, absent and out-of-range resets drop only the arrow.
        for reset in (time.time() - 60, None, 1e300):
            limits[1] = limit("codex", window(32, 10080, reset))
            self.assertEqual(self.usage(self.state)[1:], ["7d 32% ▓▓░░░"])
        # Unknown durations are hidden; unrelated limits never count.
        limits[1] = limit("codex", window(5, 60), window(5, None))
        self.assertEqual(self.usage(self.state)[1:], [])
        del limits[1]
        self.assertEqual(limits, [limit("other", window(98, 10080))])
        self.assertEqual(self.usage(self.state)[1:], [])

    def test_five_hour_limit_is_ignored(self):
        self.state["thread"]["name"] = None
        five_hour = window(32, 300, WEEKLY_RESET)
        weekly = window(65, 10080, WEEKLY_RESET)
        for windows, expected in (
            ((five_hour,), []),
            ((five_hour, weekly), ["7d 65% ▓▓▓░░ →Tue"]),
            ((weekly, five_hour), ["7d 65% ▓▓▓░░ →Tue"]),
        ):
            self.state["account"]["rate_limits"] = [limit("codex", *windows)]
            self.assertEqual(self.usage(self.state)[1:], expected)


if __name__ == "__main__":
    unittest.main()
