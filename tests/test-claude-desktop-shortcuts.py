import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "private_dot_local" / "bin" / "executable_claude-desktop-shortcuts"
RUN_SCRIPT = ROOT / "run_onchange_after_claude-desktop-shortcuts.sh.tmpl"
EXPECTED = {
    "next_session": "cmd+j",
    "previous_session": "cmd+k",
    "command_palette": "shift+cmd+p",
    "toggle_terminal_pane": "ctrl+`",
    "toggle_preview_pane": "shift+cmd+b",
}


class ClaudeDesktopShortcutsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.config = Path(self.directory.name) / "claude_desktop_config.json"

    def tearDown(self):
        self.directory.cleanup()

    def run_script(self, *args, running="0", extra_env=None):
        env = {**os.environ, "CLAUDE_DESKTOP_CONFIG": str(self.config), "CLAUDE_DESKTOP_RUNNING": running}
        env.update(extra_env or {})
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True)

    def fake_bin(self, osascript_body):
        """A PATH dir with a fake osascript and an open that logs its calls."""
        bin_dir = Path(self.directory.name) / "bin"
        bin_dir.mkdir(exist_ok=True)
        (bin_dir / "osascript").write_text(f"#!/bin/sh\nstate={self.directory.name}/quit\n{osascript_body}\n")
        (bin_dir / "open").write_text(f"#!/bin/sh\necho \"$@\" >> {self.directory.name}/open.log\n")
        for name in ("osascript", "open"):
            os.chmod(bin_dir / name, 0o755)
        return {"PATH": f"{bin_dir}:{os.environ['PATH']}"}

    def write(self, data, trailing_newline=False):
        self.config.write_text(json.dumps(data, indent=2, ensure_ascii=False) + ("\n" if trailing_newline else ""))
        os.chmod(self.config, 0o600)

    def test_merges_and_keeps_other_settings(self):
        self.write({
            "coworkUserFilesPath": "/tmp/files",
            "preferences": {
                "keepMe": True,
                "epitaxyPrefs": {"other": "é", "customShortcuts": {"toggle_sidebar": "cmd+shift+s"}},
            },
        })
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.config.read_text()
        data = json.loads(text)
        self.assertEqual(data["coworkUserFilesPath"], "/tmp/files")
        self.assertTrue(data["preferences"]["keepMe"])
        epitaxy = data["preferences"]["epitaxyPrefs"]
        self.assertEqual(epitaxy["other"], "é")
        self.assertEqual(epitaxy["customShortcuts"], {"toggle_sidebar": "cmd+shift+s", **EXPECTED})
        self.assertIn("\n  \"preferences\"", text)
        self.assertIn("é", text)
        self.assertFalse(text.endswith("\n"))
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)

    def test_creates_missing_sections_and_keeps_trailing_newline(self):
        self.write({"coworkUserFilesPath": "/tmp/files"}, trailing_newline=True)
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        text = self.config.read_text()
        self.assertTrue(text.endswith("}\n"))
        self.assertEqual(json.loads(text)["preferences"]["epitaxyPrefs"]["customShortcuts"], EXPECTED)

    def test_second_run_does_not_rewrite(self):
        self.write({"preferences": {}})
        self.assertEqual(self.run_script().returncode, 0)
        before = self.config.stat().st_mtime_ns
        result = self.run_script()
        self.assertEqual(result.returncode, 0)
        self.assertIn("already set", result.stdout)
        self.assertEqual(self.config.stat().st_mtime_ns, before)

    def test_refuses_while_claude_runs(self):
        self.write({"preferences": {}})
        original = self.config.read_text()
        result = self.run_script(running="1")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Claude is running", result.stdout)
        result = self.run_script("--if-idle", running="1")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.config.read_text(), original)

    def test_missing_config(self):
        self.assertEqual(self.run_script().returncode, 1)
        self.assertEqual(self.run_script("--if-idle").returncode, 0)
        self.assertFalse(self.config.exists())

    def test_refuses_unexpected_types_without_writing(self):
        for prefs in ([{"keep": 1}], {"epitaxyPrefs": "x"}, {"epitaxyPrefs": {"customShortcuts": ["cmd+j"]}}):
            with self.subTest(prefs=prefs):
                self.write({"preferences": prefs})
                original = self.config.read_text()
                result = self.run_script()
                self.assertEqual(result.returncode, 1)
                self.assertIn("not a JSON object", result.stdout)
                self.assertEqual(self.run_script("--if-idle").returncode, 0)
                self.assertEqual(self.config.read_text(), original)

    def test_null_sections_are_created(self):
        self.write({"preferences": {"epitaxyPrefs": {"customShortcuts": None}}})
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(json.loads(self.config.read_text())["preferences"]["epitaxyPrefs"]["customShortcuts"], EXPECTED)

    def test_malformed_config_is_left_alone(self):
        self.config.write_text("{ not json")
        result = self.run_script("--if-idle")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.run_script().returncode, 1)
        self.assertEqual(self.config.read_text(), "{ not json")

    def test_if_idle_never_fails_on_odd_configs(self):
        self.config.write_text("[" * 5000 + "]" * 5000)
        self.assertEqual(self.run_script("--if-idle").returncode, 0)
        unreadable = {"CLAUDE_DESKTOP_CONFIG": str(Path(self.directory.name) / ("x" * 300) / "c.json")}
        self.assertEqual(self.run_script("--if-idle", extra_env=unreadable).returncode, 0)

    def test_undecodable_osascript_output_counts_as_running(self):
        self.write({"preferences": {}})
        original = self.config.read_text()
        result = self.run_script("--if-idle", running="", extra_env=self.fake_bin("printf '\\377\\376'"))
        self.assertEqual(result.returncode, 0)
        self.assertIn("Claude is running", result.stdout)
        self.assertEqual(self.config.read_text(), original)

    def test_refuses_symlinked_config(self):
        target = Path(self.directory.name) / "real.json"
        target.write_text(json.dumps({"preferences": {}}))
        self.config.symlink_to(target)
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertIn("symlink", result.stdout)
        self.assertTrue(self.config.is_symlink())
        self.assertEqual(json.loads(target.read_text()), {"preferences": {}})

    def test_only_explicit_false_counts_as_closed(self):
        self.write({"preferences": {}})
        original = self.config.read_text()
        for body in ("exit 0", "echo maybe", "echo false; exit 1"):
            with self.subTest(body=body):
                result = self.run_script(running="", extra_env=self.fake_bin(body))
                self.assertIn("Claude is running", result.stdout)
                self.assertEqual(self.config.read_text(), original)
        result = self.run_script(running="", extra_env=self.fake_bin("echo false"))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("shortcuts set", result.stdout)

    def restart_inline(self):
        # Running while $state is absent; "quit" creates it.
        body = 'case "$2" in *quit*) touch "$state";; *) [ -e "$state" ] && echo false || echo true;; esac'
        env = {**self.fake_bin(body), "CLAUDE_DESKTOP_SHORTCUTS_DETACHED": "1"}
        return self.run_script("--restart", running="", extra_env=env)

    def test_restart_quits_writes_and_reopens(self):
        self.write({"preferences": {}})
        result = self.restart_inline()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(json.loads(self.config.read_text())["preferences"]["epitaxyPrefs"]["customShortcuts"], EXPECTED)
        self.assertEqual((Path(self.directory.name) / "open.log").read_text(), "-b com.anthropic.claudefordesktop\n")

    def test_restart_reopens_even_when_the_write_fails(self):
        self.config.write_text("{ not json")
        result = self.restart_inline()
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.config.read_text(), "{ not json")
        self.assertTrue((Path(self.directory.name) / "open.log").exists())

    def render_run_script(self, *flags):
        chezmoi_config = Path(self.directory.name) / "chezmoi.toml"
        chezmoi_config.write_text("")
        result = subprocess.run(
            ["chezmoi", "--config", str(chezmoi_config), "--source", str(ROOT), *flags,
             "execute-template", "--file", str(RUN_SCRIPT)],
            capture_output=True, text=True, check=True,
        )
        return result.stdout

    @unittest.skipUnless(sys.platform == "darwin", "the run script renders only on macOS")
    def test_run_script_renders_for_home_and_tracks_the_command(self):
        rendered = self.render_run_script()
        self.assertIn("--if-idle", rendered)
        self.assertRegex(rendered, r"claude-desktop-shortcuts sha256: [0-9a-f]{64}")

    def test_run_script_is_empty_for_a_temporary_destination(self):
        destination = Path(self.directory.name) / "destination"
        destination.mkdir()
        self.assertEqual(self.render_run_script("--destination", str(destination)).strip(), "")


if __name__ == "__main__":
    unittest.main()
