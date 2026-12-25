import copy
import json
import os
import plistlib
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "dot_codex" / "statusline.py"
THEME = ROOT / "dot_codex" / "themes" / "neon-arcade-blue.tmTheme"
ZED = json.loads((ROOT / "dot_config/zed/themes/neon-arcade-blue.json").read_text())
STYLE = ZED["themes"][0]["style"]
SYNTAX = {name: rule["color"] for name, rule in STYLE["syntax"].items()}
PATH, BRANCH, MODEL = STYLE["info"], STYLE["success"], SYNTAX["keyword"]
STATE, TEXT, MUTED = STYLE["text.accent"], STYLE["text"], STYLE["text.muted"]
SUBDUED = SYNTAX["comment"]
OK, WARN, DANGER = STYLE["success"], STYLE["warning"], STYLE["error"]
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
        self.home = temp.name
        self.repo = Path(self.home) / "demo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/feature/one")

        self.start("UTC")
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
                "permissions": {
                    "display_name": "Workspace",
                    "type": "managed",
                    "file_system": {"type": "restricted"},
                    "network": "restricted",
                },
                "approval": {"policy": "on-request", "reviewer": "user"},
                "usage": {
                    "context": {"used_tokens": 48200, "used_percentage": 24},
                    "total": {
                        "total_input_tokens": 120000,
                        "cache_read_input_tokens": 90000,
                        "cache_write_input_tokens": 10000,
                        "other_input_tokens": 20000,
                        "output_tokens": 3456,
                    },
                    "cost": {"total_cost_usd": 1.234, "total_credits": 50},
                },
            },
        }

    def start(self, tz, home=None):
        # A bogus GIT_DIR must not redirect the branch lookup.
        env = dict(os.environ, TZ=tz, LC_ALL="C", GIT_DIR="/nonexistent")
        env["HOME"] = self.home if home is None else home
        self.server = subprocess.Popen(
            [sys.executable, "-u", str(SCRIPT)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            env=env,
        )
        self.addCleanup(self.stop, self.server)
        self.request_id = 0

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, env=env)

    def stop(self, server):
        server.stdin.close()
        server.wait(timeout=5)
        server.stdout.close()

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

    def groups(self, state):
        """Return each row as groups of exact label text, padding included."""
        return [
            [[f["children"][0] for f in group["children"]] for group in row["children"]]
            for row in self.tree(state)["children"]
        ]

    def rows(self, state):
        """Return each row as (text, color) pairs, ignoring groups and padding."""
        tree = self.tree(state)
        return [
            [
                (f["children"][0].strip(), f["props"]["color"])
                for group in row["children"]
                for f in group["children"]
            ]
            for row in (tree["children"] if tree else [])
        ]

    def bottom(self, state):
        return [text for text, _ in self.rows(state)[1]]

    def access(self, state):
        """Return the permissions and approval labels, which precede the version."""
        return self.rows(state)[1][3:-1]

    def path(self, cwd):
        self.state["thread"]["workspace"] = {"cwd": cwd}
        text, color = self.rows(self.state)[0][-1]
        self.assertEqual(color, PATH)
        return text

    def weekly(self, state):
        return [text for text, _ in self.rows(state)[0] if text.startswith("7d")]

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
                    ("demo", PATH),
                    ("⎇ feature/one", BRANCH),
                    ("Model X high", MODEL),
                    ("ctx 24% ▓░░░░ 48k", OK),
                    ("7d 35% left ▓▓░░░ →Tue 3:20p", WARN),
                    ("Fix footer", TEXT),
                    ("~/demo", PATH),
                ],
                [
                    ("working", STATE),
                    ("thread 123k", MUTED),
                    ("est $1.23", MUTED),
                    ("Workspace", MUTED),
                    ("Ask on request", MUTED),
                    ("Codex v1.2.3", SUBDUED),
                ],
            ],
        )

    def test_group_layout(self):
        self.assertEqual(
            self.groups(self.state),
            [
                [
                    [" demo", "⎇ feature/one", "Model X high"],
                    ["ctx 24% ▓░░░░ 48k", "7d 35% left ▓▓░░░ →Tue 3:20p"],
                    ["Fix footer", "~/demo "],
                ],
                [
                    [" working"],
                    ["thread 123k", "est $1.23"],
                    ["Workspace", "Ask on request", "Codex v1.2.3 "],
                ],
            ],
        )
        rows = self.tree(self.state)["children"]
        layout = {"gap": 4, "rowGap": 0, "wrap": "wrap", "justify": "between"}
        self.assertEqual(
            [row["props"] for row in rows],
            [
                {**layout, "background": STYLE["surface.background"]},
                {**layout, "background": STYLE["background"]},
            ],
        )
        for row in rows:
            for group in row["children"]:
                self.assertEqual(group["type"], "row")
                self.assertEqual(
                    group["props"], {"gap": 2, "rowGap": 0, "wrap": "wrap"}
                )
            # Edge spaces survive only where whitespace is preserved.
            labels = [f for group in row["children"] for f in group["children"]]
            preserved = [f["props"].get("preserveWhitespace", False) for f in labels]
            middle = [False] * (len(labels) - 2)
            self.assertEqual(preserved, [True, *middle, True])

    def test_missing_fields_keep_groups_clean(self):
        thread = self.state["thread"]
        thread["name"] = None
        thread["workspace"] = {}
        thread["agent"] = {}
        thread["usage"] = {"context": {"used_tokens": 48200}}
        self.state["app"] = {}
        # Empty groups vanish, and padding moves to the remaining edges.
        self.assertEqual(
            self.groups(self.state),
            [
                [
                    [" Model X high"],
                    ["ctx 48k", "7d 35% left ▓▓░░░ →Tue 3:20p "],
                ],
                [[" Workspace", "Ask on request "]],
            ],
        )

    def test_changing_snapshots(self):
        self.rows(self.state)
        self.git("symbolic-ref", "HEAD", "refs/heads/two")
        changed = copy.deepcopy(self.state)
        changed["app"]["cli_version"] = "1.3.0"
        changed["thread"]["agent"]["state"] = "ready"
        changed["thread"]["name"] = "x" * 100
        top, bottom = self.rows(changed)
        self.assertEqual(
            [text for text, _ in top],
            [
                "demo", "⎇ two", "Model X high",
                "ctx 24% ▓░░░░ 48k", "7d 35% left ▓▓░░░ →Tue 3:20p",
                "x" * 23 + "…", "~/demo",
            ],
        )
        self.assertEqual(bottom[0], ("ready", STATE))
        self.assertEqual(bottom[-1], ("Codex v1.3.0", SUBDUED))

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
            [[(self.repo.parent.name, PATH), ("Model X", MODEL), ("~", PATH)]],
        )

    def test_overage_and_colors(self):
        for percent, text, color in (
            (0, "ctx 0% ░░░░░ 48k", OK),
            (50, "ctx 50% ▓▓▓░░ 48k", WARN),
            (80, "ctx 80% ▓▓▓▓░ 48k", DANGER),
            (130, "ctx 130% ▓▓▓▓▓ 48k", DANGER),
        ):
            self.state["thread"]["usage"]["context"]["used_percentage"] = percent
            self.assertEqual(self.rows(self.state)[0][3], (text, color))

    def test_context_count_without_percentage(self):
        context = self.state["thread"]["usage"]["context"]
        context["used_percentage"] = None
        self.assertEqual(self.rows(self.state)[0][3], ("ctx 48k", MUTED))
        del context["used_percentage"]
        self.assertEqual(self.rows(self.state)[0][3], ("ctx 48k", MUTED))

    def test_weekly_remaining_and_colors(self):
        for used, text, color in (
            (0, "7d 100% left ▓▓▓▓▓", OK),
            (49, "7d 51% left ▓▓▓░░", OK),
            (50, "7d 50% left ▓▓▓░░", WARN),
            (61, "7d 39% left ▓▓░░░", WARN),
            (80, "7d 20% left ▓░░░░", DANGER),
            (100, "7d 0% left ░░░░░", DANGER),
            (130, "7d 0% left ░░░░░", DANGER),
        ):
            limits = [limit("codex", window(used, 10080))]
            self.state["account"]["rate_limits"] = limits
            self.assertEqual(self.rows(self.state)[0][4], (text, color))

    def test_reset_uses_local_time(self):
        for tz, expected in (
            ("XST+3:20", "Tue 12:00p"),
            ("XST+15:15", "Tue 12:05a"),
            ("XST+16", "Mon 11:20p"),
        ):
            self.start(tz)
            self.assertEqual(
                self.weekly(self.state), [f"7d 35% left ▓▓░░░ →{expected}"]
            )

    def test_thread_tokens_and_cost(self):
        usage = self.state["thread"]["usage"]
        usage["total"] = {"total_input_tokens": 0, "output_tokens": 0}
        usage["cost"] = {"total_cost_usd": 0}
        self.assertEqual(self.bottom(self.state)[1:3], ["thread 0", "est $0.00"])
        usage["total"] = {"total_input_tokens": 1_200_000, "output_tokens": 50_000}
        usage["cost"] = {"total_cost_usd": 12.5}
        self.assertEqual(self.bottom(self.state)[1:3], ["thread 1.2M", "est $12.50"])
        # Credits are not dollars, and a partial total would understate usage.
        for total, cost in (
            (None, None),
            ({}, {}),
            ({"total_input_tokens": 5}, {"total_credits": 9}),
        ):
            usage["total"], usage["cost"] = total, cost
            self.assertEqual(
                self.bottom(self.state)[1:],
                ["Workspace", "Ask on request", "Codex v1.2.3"],
            )

    def test_full_access_is_highlighted(self):
        thread = self.state["thread"]
        thread["permissions"] = {"display_name": "Full Access", "type": "disabled"}
        thread["approval"] = {"policy": "never", "reviewer": "user"}
        self.assertEqual(
            self.access(self.state), [("Full Access", DANGER), ("Never ask", MUTED)]
        )
        # The type decides the color, not the name.
        thread["permissions"] = {"display_name": "Full Access", "type": "external"}
        self.assertEqual(self.access(self.state)[0], ("Full Access", MUTED))

    def test_approval_modes(self):
        for policy, reviewer, expected in (
            ("on-request", "user", "Ask on request"),
            ("never", "user", "Never ask"),
            ("untrusted", "user", "Ask if untrusted"),
            ("granular", "user", "Granular"),
            ("on-request", "auto-review", "Approve for me"),
            # With no requests, there is nothing for a reviewer to approve.
            ("never", "auto-review", "Never ask"),
        ):
            with self.subTest(policy=policy, reviewer=reviewer):
                approval = {"policy": policy, "reviewer": reviewer}
                self.state["thread"]["approval"] = approval
                self.assertEqual(
                    self.access(self.state), [("Workspace", MUTED), (expected, MUTED)]
                )

    def test_approval_is_not_repeated(self):
        thread = self.state["thread"]
        thread["approval"] = {"policy": "on-request", "reviewer": "auto-review"}
        for name in ("Approve for me", "Workspace (approve for me)"):
            thread["permissions"]["display_name"] = name
            self.assertEqual(self.access(self.state), [(name, MUTED)])
        # Only the text on screen counts, after spaces collapse and names shorten.
        thread["permissions"]["display_name"] = "Approve  for\nme"
        self.assertEqual(self.access(self.state), [("Approve for me", MUTED)])
        name = "Workspace with a long profile description: Approve for me"
        thread["permissions"]["display_name"] = name
        self.assertEqual(
            self.access(self.state),
            [(name[:39] + "…", MUTED), ("Approve for me", MUTED)],
        )

    def test_missing_approval_or_permissions(self):
        thread = self.state["thread"]
        # Approval is never inferred from permissions, or from a partial value.
        thread["permissions"] = {"display_name": "Full Access", "type": "disabled"}
        for approval in (None, {}, {"reviewer": "auto-review"}, {"policy": "new"}):
            thread["approval"] = approval
            self.assertEqual(self.access(self.state), [("Full Access", DANGER)])
        del thread["approval"]
        self.assertEqual(self.access(self.state), [("Full Access", DANGER)])
        thread["permissions"] = None
        self.assertEqual(self.access(self.state), [])
        thread["approval"] = {"policy": "never", "reviewer": "user"}
        self.assertEqual(self.access(self.state), [("Never ask", MUTED)])

    def test_path_abbreviates_home_only_at_a_boundary(self):
        self.start("UTC", home="/profiles/me")
        for cwd, expected in (
            ("/profiles/me", "~"),
            ("/profiles/me/", "~"),
            ("/profiles/me/git/demo", "~/git/demo"),
            ("/profiles/meg/demo", "/profiles/meg/demo"),
            ("/srv/profiles/me/demo", "/srv/profiles/me/demo"),
            ("/", "/"),
        ):
            with self.subTest(cwd=cwd):
                self.assertEqual(self.path(cwd), expected)
        self.start("UTC", home="/")
        self.assertEqual(self.path("/srv/demo"), "/srv/demo")

    def test_long_path_keeps_its_end(self):
        self.start("UTC", home="/profiles/me")
        text = self.path("/profiles/me/" + "nested/" * 20 + "my-project")
        self.assertEqual(text, "…" + ("nested/" * 20 + "my-project")[-39:])
        self.assertTrue(text.endswith("/my-project"))
        exact = "/" + "x" * 39
        self.assertEqual(self.path(exact), exact)

    def test_weekly_limit_and_resets(self):
        limits = self.state["account"]["rate_limits"]
        # Past, absent and out-of-range resets drop only the arrow.
        for reset in (time.time() - 60, None, 1e300):
            limits[1] = limit("codex", window(32, 10080, reset))
            self.assertEqual(self.weekly(self.state), ["7d 68% left ▓▓▓░░"])
        # Unknown durations are hidden; unrelated limits never count.
        limits[1] = limit("codex", window(5, 60), window(5, None))
        self.assertEqual(self.weekly(self.state), [])
        del limits[1]
        self.assertEqual(limits, [limit("other", window(98, 10080))])
        self.assertEqual(self.weekly(self.state), [])

    def test_five_hour_limit_is_ignored(self):
        five_hour = window(32, 300, WEEKLY_RESET)
        weekly = window(65, 10080, WEEKLY_RESET)
        for windows, expected in (
            ((five_hour,), []),
            ((five_hour, weekly), ["7d 35% left ▓▓░░░ →Tue 3:20p"]),
            ((weekly, five_hour), ["7d 35% left ▓▓░░░ →Tue 3:20p"]),
        ):
            self.state["account"]["rate_limits"] = [limit("codex", *windows)]
            self.assertEqual(self.weekly(self.state), expected)
            for row in self.rows(self.state):
                self.assertFalse(any("5h" in text for text, _ in row))


class ThemeTest(unittest.TestCase):
    def setUp(self):
        self.theme = plistlib.loads(THEME.read_bytes())
        self.globals, *self.rules = self.theme["settings"]

    def test_theme_matches_zed(self):
        self.assertEqual(self.theme["name"], ZED["themes"][0]["name"])
        self.assertNotIn("scope", self.globals)
        self.assertEqual(self.globals["settings"]["background"], STYLE["background"])
        self.assertEqual(self.globals["settings"]["foreground"], STYLE["text"])
        colors = {
            scope.strip(): rule["settings"].get("foreground")
            for rule in self.rules
            for scope in rule["scope"].split(",")
        }
        for scope, expected in {
            "comment": SYNTAX["comment"],
            "keyword": SYNTAX["keyword"],
            "keyword.operator": SYNTAX["operator"],
            "entity.name.function": SYNTAX["function"],
            "entity.name.type": SYNTAX["type"],
            "entity.name.function.constructor": SYNTAX["constructor"],
            "string": SYNTAX["string"],
            "constant.numeric": SYNTAX["number"],
            "constant.language": SYNTAX["boolean"],
            "constant": SYNTAX["constant"],
            "entity.name.tag": SYNTAX["tag"],
            "variable": SYNTAX["variable"],
            "variable.other.member": SYNTAX["property"],
            "markup.inserted": STYLE["created"],
            "markup.deleted": STYLE["deleted"],
            "markup.changed": STYLE["modified"],
            "invalid": STYLE["error"],
            "codex.accent": STYLE["text.accent"],
            "codex.secondary": STYLE["text.muted"],
            "codex.info": STYLE["info"],
            "codex.success": STYLE["success"],
            "codex.warning": STYLE["warning"],
            "codex.danger": STYLE["error"],
        }.items():
            with self.subTest(scope=scope):
                self.assertEqual(colors.get(scope), expected)

    def test_only_zed_colors(self):
        palette = set(re.findall(r"#[0-9A-F]{6}\b", json.dumps(ZED)))
        for path in (THEME, SCRIPT):
            used = set(re.findall(r"#[0-9A-Fa-f]{6,8}\b", path.read_text()))
            self.assertTrue(used)
            self.assertLessEqual(used, palette, path.name)


if __name__ == "__main__":
    unittest.main()
