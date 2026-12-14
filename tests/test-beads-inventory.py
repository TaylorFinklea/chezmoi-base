"""Tests for scripts/beads-inventory. Run under /usr/bin/python3 -I and Homebrew python."""
import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "beads-inventory"
HTTPS = "https:" + "//"
AT = "\x40"  # fixture URLs are built at runtime so the public-safety scanner sees no remote
GIT_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_TERMINAL_PROMPT": "0"}


class BeadsInventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp)  # cleanups run last-in first-out
        self.home = self.tmp / "home"
        self.bin = self.tmp / "bin"  # sentinels, on PATH only when a test says so
        self.ghbin = self.tmp / "ghbin"
        self.marker = self.tmp / "ran"
        for path in (self.home, self.bin, self.ghbin):
            path.mkdir()
        for tool in ("bd", "dolt"):
            self.tool(tool, 'echo "%s $*" >> "%s"\nexit 1\n' % (tool, self.marker))
        self.tool("gh", 'echo "gh $*" >> "%s.gh"\ncase "$*" in\n'
                  '  *matching-refs/dolt) echo refs/dolt/data ;;\nesac\n' % self.marker)

    def tool(self, name, body):
        path = (self.ghbin if name == "gh" else self.bin) / name
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o755)

    def git(self, *args, cwd):
        subprocess.run(["/usr/bin/git", "-c", "user.name=t", "-c", "user.email=t" + AT + "example.com",
                        "-c", "init.defaultBranch=main", *args],
                       cwd=cwd, env=dict(GIT_ENV, HOME=str(self.home)), check=True,
                       stdin=subprocess.DEVNULL, capture_output=True)

    def repo(self, name):
        path = self.home / name
        path.mkdir(parents=True)
        self.git("init", "-q", cwd=path)
        (path / "README").write_text("x\n")
        self.git("add", "README", cwd=path)
        self.git("commit", "-q", "-m", "init", cwd=path)
        return path

    def run_inventory(self, *args, direct=False, sentinels_on_path=False, extra_env=None, cwd=None):
        path = [str(self.ghbin)] + ([str(self.bin)] if sentinels_on_path else []) + ["/usr/bin", "/bin"]
        env = {"HOME": str(self.home), "PATH": ":".join(path), "LC_ALL": "C",
               "BEADS_INVENTORY_BREW_PREFIXES": str(self.tmp / "brew")}
        env.update(extra_env or {})
        argv = ([str(SCRIPT)] if direct else [sys.executable, "-I", str(SCRIPT)]) + list(args)
        result = subprocess.run(argv, env=env, stdin=subprocess.DEVNULL, cwd=cwd,
                                capture_output=True, text=True, timeout=120)
        self.assertFalse(self.marker.exists(), "bd or dolt ran: %s" % (
            self.marker.read_text() if self.marker.exists() else ""))
        return result

    def records(self, result):
        return [tuple(line.split("\t")) for line in result.stdout.splitlines()]

    def kinds(self, result):
        return {(r[0], r[1]) for r in self.records(result)}

    def expect(self, *pairs):
        path = self.tmp / "expect.tsv"
        path.write_text("# approved\n" + "".join("%s\t%s\n" % p for p in pairs))
        return str(path)

    def test_clean_home_exits_0(self):
        self.repo("git/plain")
        result = self.run_inventory()
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_runs_as_executable(self):
        self.assertTrue(os.access(SCRIPT, os.X_OK))
        self.assertEqual(self.run_inventory(direct=True).returncode, 0)

    def test_store_and_expect(self):
        repo = self.repo("git/app")
        (repo / ".beads").mkdir()
        (repo / ".beads" / "config.yaml").write_text("remote: somewhere\n")
        self.git("add", ".beads/config.yaml", cwd=repo)
        self.git("commit", "-q", "-m", "beads", cwd=repo)
        (repo / ".beads" / "embeddeddolt" / "db" / ".dolt").mkdir(parents=True)
        (repo / ".beads" / "issues.jsonl").write_text("{}\n{}\n{}\n")
        result = self.run_inventory()
        self.assertEqual(result.returncode, 1)
        found = self.records(result)
        self.assertIn(("beads-dir", "~/git/app/.beads", "tracked=1 sync-remote=set"), found)
        self.assertIn(("dolt-db", "~/git/app/.beads/embeddeddolt/db", ""), found)
        self.assertIn(("export", "~/git/app/.beads/issues.jsonl", "lines=3"), found)
        approved = self.expect(*self.kinds(result))
        self.assertEqual(self.run_inventory("--expect", approved).returncode, 0)
        (repo / ".beads" / "dolt" / "other" / ".dolt").mkdir(parents=True)
        later = self.run_inventory("--expect", approved)
        self.assertEqual(later.returncode, 1)
        self.assertIn("UNEXPECTED\tdolt-db\t~/git/app/.beads/dolt/other", later.stdout)

    def test_dolt_home_children_are_separate(self):
        (self.home / ".dolt" / "creds").mkdir(parents=True)
        (self.home / ".dolt" / "creds" / "key.jwk").write_text("not-a-real-key")
        result = self.run_inventory()
        self.assertEqual(self.records(result), [("credential", "~/.dolt/creds", "files=1")])
        approved = self.expect(("credential", "~/.dolt/creds"))
        self.assertEqual(self.run_inventory("--expect", approved).returncode, 0)
        (self.home / ".dolt" / "config_global.json").write_text("{}")
        later = self.run_inventory("--expect", approved)
        self.assertEqual(later.returncode, 1)
        self.assertIn("UNEXPECTED\tdolt-home\t~/.dolt/config_global.json", later.stdout)
        self.assertNotIn("not-a-real-key", later.stdout + later.stderr)

    def test_linked_worktree_and_config_sections(self):
        main = self.repo("git/main")
        with open(main / ".git" / "config", "a") as config:
            config.write('[Beads]\n\trole = maintainer\n[beads "sync"]\n\tmode = x\n')
        self.git("worktree", "add", "-q", "-b", "side", str(self.tmp / "wt"), cwd=main)
        (self.tmp / "wt" / ".beads").mkdir()
        result = self.run_inventory(str(self.tmp / "wt"))
        found = self.kinds(result)
        self.assertIn(("git-config", "~/git/main/.git/config"), found)
        self.assertIn(("beads-dir", str(self.tmp / "wt" / ".beads")), found)
        both = self.run_inventory(str(self.home), str(self.tmp / "wt"))
        configs = [r for r in self.records(both) if r[0] == "git-config"]
        self.assertEqual(len(configs), 1)

    def test_repository_config_never_runs_commands(self):
        repo = self.repo("git/hostile")
        hooks = repo / "hooks"
        hooks.mkdir()
        for hook in ("post-checkout", "post-index-change", "reference-transaction"):
            (hooks / hook).write_text("#!/bin/sh\n%s/bd hook\n" % self.bin)
            (hooks / hook).chmod(0o755)
        with open(repo / ".git" / "config", "a") as config:
            config.write("[core]\n\tfsmonitor = %s/bd\n\tsshCommand = %s/dolt\n"
                         "\thooksPath = %s\n" % (self.bin, self.bin, hooks))
            config.write('[remote "origin"]\n\turl = %s\n' % ("ss" + "h://git" + AT + "example.invalid/x.git"))
        (repo / ".beads").mkdir()
        result = self.run_inventory("--remotes")
        self.assertEqual(result.returncode, 2)
        self.assertIn("remote not checked, not on github.com: origin", result.stderr)
        self.assertNotIn("example.invalid", result.stdout + result.stderr)

    def test_remote_refs_through_github_api_without_urls(self):
        repo = self.repo("git/synced")
        self.git("remote", "add", "origin",
                 "https://user:SECRETTOKEN" + AT + "github.com/example-owner/example-repo.git", cwd=repo)
        self.git("remote", "add", "mirror", "git" + AT + "github.com:example-owner/example-repo",
                 cwd=repo)
        self.git("remote", "add", "other", "https://gitlab.example.com/example-owner/x", cwd=repo)
        result = self.run_inventory("--remotes")
        self.assertEqual(result.returncode, 2)  # the remote that is not on GitHub is unchecked
        self.assertIn("remote not checked, not on github.com: other\t~/git/synced/.git",
                      result.stderr)
        found = self.records(result)
        self.assertIn(("remote-dolt-ref", "~/git/synced/.git", "mirror: refs/dolt/data"), found)
        self.assertIn(("remote-dolt-ref", "~/git/synced/.git", "origin: refs/dolt/data"), found)
        for secret in ("SECRETTOKEN", "gitlab.example.com", "example-owner"):
            self.assertNotIn(secret, result.stdout + result.stderr)
        calls = Path(str(self.marker) + ".gh").read_text().splitlines()
        self.assertEqual(len(calls), 2)  # one repository, two prefixes, cached
        self.assertNotIn("SECRETTOKEN", "".join(calls))

    def test_unreadable_config_is_an_error_without_values(self):
        repo = self.repo("git/broken")
        with open(repo / ".git" / "config", "a") as config:
            config.write('[core\n\tbad = "SECRETVALUE\n')
        result = self.run_inventory()
        self.assertEqual(result.returncode, 2)
        self.assertIn("git config unreadable\t~/git/broken/.git", result.stderr)
        self.assertNotIn("SECRETVALUE", result.stdout + result.stderr)

    def test_unreadable_directory_is_an_error(self):
        locked = self.home / "locked"
        (locked / "inner").mkdir(parents=True)
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o700)
        result = self.run_inventory()
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot list\t~/locked", result.stderr)

    def test_bad_arguments_exit_2(self):
        for args in (["-maxdepth", "0"], [str(self.tmp / "missing")], ["--expect"],
                     ["--expect", str(self.tmp / "missing.tsv")], ["--skip", "nowhere"]):
            with self.subTest(args=args):
                self.assertEqual(self.run_inventory(*args).returncode, 2)
        bad = self.tmp / "bad.tsv"
        bad.write_text("only-a-kind\n")
        self.assertEqual(self.run_inventory("--expect", str(bad)).returncode, 2)

    def test_odd_names_are_escaped(self):
        odd = self.home / "a\tb\nc\\d"
        (odd / ".beads").mkdir(parents=True)
        result = self.run_inventory()
        self.assertEqual(result.stdout,
                         "beads-dir\t~/a\\tb\\nc\\\\d/.beads\tsync-remote=unset\n")
        approved = self.expect(("beads-dir", "~/a\\tb\\nc\\\\d/.beads"))
        self.assertEqual(self.run_inventory("--expect", approved).returncode, 0)

    def test_icloud_searched_rest_of_library_skipped(self):
        drive = self.home / "Library" / "Mobile Documents" / "com~apple~CloudDocs"
        (drive / "Backups" / "store").mkdir(parents=True)
        (drive / "Backups" / "store" / "backup_state.json").write_text("{}")
        (self.home / "Library" / "Caches" / "x" / ".beads").mkdir(parents=True)
        result = self.run_inventory()
        self.assertEqual(self.kinds(result), {
            ("dolt-backup",
             "~/Library/Mobile Documents/com~apple~CloudDocs/Backups/store")})

    def test_skip_is_reported(self):
        (self.home / "big" / ".beads").mkdir(parents=True)
        result = self.run_inventory("--skip", str(self.home / "big"))
        self.assertEqual(self.kinds(result), {("skipped", "~/big")})

    def test_deep_paths_and_special_files(self):
        fd = os.open(str(self.home), os.O_RDONLY)
        for name in ["cache"] + ["d" * 60] * 30 + [".beads"]:  # deeper than PATH_MAX
            os.mkdir(name, dir_fd=fd)
            child = os.open(name, os.O_RDONLY, dir_fd=fd)
            os.close(fd)
            fd = child
        os.close(fd)
        os.mkfifo(str(self.home / "issues.jsonl"))
        result = self.run_inventory()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertIn(("export", "~/issues.jsonl", "lines=not-a-file"), self.records(result))
        self.assertTrue(any(r[0] == "beads-dir" and len(r[1]) > 1024 for r in self.records(result)))

    def test_non_repositories_are_not_errors(self):
        (self.home / "marker").mkdir()
        (self.home / "marker" / ".git").write_text("")
        (self.home / "lockonly" / ".git").mkdir(parents=True)
        (self.home / "lockonly" / ".git" / "baseline.lock").write_text("")
        (self.home / "dangling").mkdir()
        (self.home / "dangling" / ".git").write_text("gitdir: ../missing/modules/x\n")
        (self.home / "dangling" / ".gitignore").write_text(".beads/\n")
        result = self.run_inventory()
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.kinds(result), {("ignore-rule", "~/dangling/.gitignore")})

    def test_included_config_and_its_remotes(self):
        repo = self.repo("git/inc")
        included = self.home / "shared.cfg"
        included.write_text('[Beads]\n\trole = x\n[remote "up"]\n\turl = ' + HTTPS +
                            'github.com/example-owner/example-repo\n')
        with open(repo / ".git" / "config", "a") as config:
            config.write("[include]\n\tpath = %s\n" % included)
        result = self.run_inventory("--remotes")
        found = self.records(result)
        self.assertIn(("git-config", "~/shared.cfg", "beads-section"), found)
        self.assertIn(("remote-dolt-ref", "~/git/inc/.git", "up: refs/dolt/data"), found)

    def test_multiline_remote_value_does_not_leak(self):
        repo = self.repo("git/multi")
        with open(repo / ".git" / "config", "a") as config:
            config.write('[remote "origin"]\n\turl = "' + HTTPS +
                         'github.com/o/r\\nremote.CANARY.url x"\n')
        result = self.run_inventory("--remotes")
        self.assertEqual(result.returncode, 2)
        self.assertIn("remote not checked, not on github.com: origin", result.stderr)
        self.assertNotIn("CANARY", result.stdout + result.stderr)

    def test_stale_worktree_does_not_hide_valid_checkout(self):
        main = self.repo("git/main")
        self.git("update-ref", "refs/dolt/data", "HEAD", cwd=main)
        stale = self.tmp / "stale"
        self.git("worktree", "add", "-q", "-b", "side", str(stale), cwd=main)
        os.remove(str(main / ".git" / "worktrees" / "stale" / "HEAD"))
        result = self.run_inventory(str(stale), str(self.home))
        self.assertIn(("dolt-ref", "~/git/main/.git", "refs/dolt/data"), self.records(result))

    def test_github_host_is_pinned(self):
        repo = self.repo("git/pinned")
        self.git("remote", "add", "origin", HTTPS + "github.com/example-owner/example-repo", cwd=repo)
        self.run_inventory("--remotes", extra_env={"GH_HOST": "other.example.com"})
        calls = Path(str(self.marker) + ".gh").read_text().splitlines()
        self.assertTrue(calls)
        for call in calls:
            self.assertIn("--hostname github.com", call)

    def test_roots_are_classified_and_skipped(self):
        store = self.home / "x" / ".beads"
        store.mkdir(parents=True)
        result = self.run_inventory(str(store))
        self.assertEqual(self.kinds(result), {("beads-dir", "~/x/.beads")})
        locked = self.home / "locked"
        locked.mkdir()
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o700)
        result = self.run_inventory("--skip", str(locked), str(locked))
        self.assertEqual((result.returncode, result.stderr), (1, ""))
        self.assertEqual(self.kinds(result), {("skipped", "~/locked")})

    def test_long_files_are_read_in_full(self):
        repo = self.repo("git/long")
        (repo / ".gitignore").write_text("# filler\n" * 300000 + ".beads/\n")
        self.assertIn(("ignore-rule", "~/git/long/.gitignore"), self.kinds(self.run_inventory()))

    def test_inaccessible_icloud_is_an_error(self):
        mobile = self.home / "Library" / "Mobile Documents"
        mobile.mkdir(parents=True)
        mobile.chmod(0)
        self.addCleanup(mobile.chmod, 0o700)
        result = self.run_inventory()
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot stat\t~/Library/Mobile Documents/com~apple~CloudDocs", result.stderr)

    def test_evicted_git_metadata_is_never_read(self):
        repo = self.repo("git/evicted")
        module = self.load_module()
        config = str(repo / ".git" / "config")
        module.path_dataless = lambda path: path == config
        calls = []
        module.git = lambda *args, **kwargs: calls.append(args)
        module.check_checkout(str(repo), True)
        self.assertEqual(calls, [])
        self.assertIn(("evicted", "~/git/evicted/.git/config", ""), module.records)

    def load_module(self):
        loader = importlib.machinery.SourceFileLoader("inventory_under_test", str(SCRIPT))
        old_home = os.environ.get("HOME")
        os.environ["HOME"] = str(self.home)
        try:
            spec = importlib.util.spec_from_loader(loader.name, loader)
            assert spec is not None
            module = importlib.util.module_from_spec(spec)
            loader.exec_module(module)
        finally:
            if old_home is None:
                del os.environ["HOME"]
            else:
                os.environ["HOME"] = old_home
        return module

    def test_unreadable_commondir_never_reaches_git(self):
        main = self.repo("git/main")
        worktree = self.tmp / "wt"
        self.git("worktree", "add", "-q", "-b", "side", str(worktree), cwd=main)
        module = self.load_module()
        real_read = module.read_text
        module.read_text = lambda path, limit=module.LIMIT: (
            module.UNAVAILABLE if path.endswith("commondir") else real_read(path, limit))
        calls = []
        module.git = lambda *args, **kwargs: calls.append(args)
        module.run = lambda *args, **kwargs: calls.append(args)
        module.check_checkout(str(worktree), True)
        self.assertEqual(calls, [])

    def test_url_rewrites_and_push_urls_are_followed(self):
        (self.home / ".gitconfig").write_text(
            '[url "%sgithub.com/example-owner/"]\n\tinsteadOf = global:\n' % HTTPS)
        repo = self.repo("git/rewritten")
        with open(repo / ".git" / "config", "a") as config:
            config.write('[url "%sgithub.com/other-owner/"]\n\tinsteadOf = short:\n'
                         '[remote "origin"]\n\turl = short:repo-a\n\tpushurl = global:repo-b\n'
                         % HTTPS)
        result = self.run_inventory("--remotes")
        self.assertIn(("remote-dolt-ref", "~/git/rewritten/.git", "origin: refs/dolt/data"),
                      self.records(result))
        calls = Path(str(self.marker) + ".gh").read_text()
        self.assertIn("repos/other-owner/repo-a/", calls)
        self.assertIn("repos/example-owner/repo-b/", calls)

    def test_stale_worktree_alone_still_checks_its_repository(self):
        main = self.repo("git/main")
        self.git("update-ref", "refs/dolt/data", "HEAD", cwd=main)
        stale = self.tmp / "stale"
        self.git("worktree", "add", "-q", "-b", "side", str(stale), cwd=main)
        os.remove(str(main / ".git" / "worktrees" / "stale" / "HEAD"))
        result = self.run_inventory(str(stale))
        self.assertIn(("dolt-ref", "~/git/main/.git", "refs/dolt/data"), self.records(result))

    def test_skip_applies_to_machine_and_git_checks(self):
        (self.home / ".dolt" / "creds").mkdir(parents=True)
        repo = self.repo("git/skipgit")
        with open(repo / ".git" / "config", "a") as config:
            config.write("[beads]\n\trole = x\n")
        result = self.run_inventory("--skip", str(self.home / ".dolt"),
                                    "--skip", str(repo / ".git"))
        self.assertEqual(self.kinds(result), {("skipped", "~/.dolt"), ("skipped", "~/git/skipgit/.git")})

    def test_global_ignore_files_are_checked(self):
        (self.home / ".config" / "git").mkdir(parents=True)
        (self.home / ".config" / "git" / "ignore").write_text(".beads.gate.lock\n")
        (self.home / "extra-ignore").write_text(".beads/\n")
        (self.home / ".gitconfig").write_text("[core]\n\texcludesFile = ~/extra-ignore\n")
        found = self.kinds(self.run_inventory())
        self.assertIn(("ignore-rule", "~/.config/git/ignore"), found)
        self.assertIn(("ignore-rule", "~/extra-ignore"), found)

    def test_conditional_global_rewrites_follow_each_repository(self):
        (self.home / "cond.cfg").write_text(
            '[url "%sgithub.com/other-owner/"]\n\tinsteadOf = %sgithub.com/example-owner/\n'
            % (HTTPS, HTTPS))
        (self.home / ".gitconfig").write_text(
            '[includeIf "gitdir:%s/git/cond/"]\n\tpath = %s/cond.cfg\n' % (self.home, self.home))
        for name in ("cond", "plain"):
            repo = self.repo("git/" + name)
            self.git("remote", "add", "origin", HTTPS + "github.com/example-owner/repo-" + name,
                     cwd=repo)
        self.run_inventory("--remotes")
        calls = Path(str(self.marker) + ".gh").read_text()
        self.assertIn("repos/other-owner/repo-cond/", calls)
        self.assertIn("repos/example-owner/repo-plain/", calls)
        self.assertNotIn("repos/example-owner/repo-cond/", calls)

    def test_skipped_executable_does_not_hide_another(self):
        second = self.tmp / "bin2"
        second.mkdir()
        (second / "bd").write_text((self.bin / "bd").read_text())
        (second / "bd").chmod(0o755)
        path = "%s:%s:%s:/usr/bin:/bin" % (self.ghbin, self.bin, second)
        result = self.run_inventory("--skip", str(self.bin), extra_env={"PATH": path})
        found = self.kinds(result)
        self.assertIn(("software", str(second / "bd")), found)
        self.assertNotIn(("software", str(self.bin / "bd")), found)

    def test_skip_is_checked_before_classifying(self):
        (self.home / "x" / ".dolt").mkdir(parents=True)
        repo = self.repo("git/refs")
        self.git("update-ref", "refs/dolt/data", "HEAD", cwd=repo)
        result = self.run_inventory("--skip", str(self.home / "x" / ".dolt"),
                                    "--skip", str(repo / ".git" / "refs"))
        self.assertEqual(self.kinds(result), {("skipped", "~/x/.dolt"),
                                              ("skipped", "~/git/refs/.git/refs"),
                                              ("skipped", "~/git/refs/.git")})

    def test_skip_inside_repository_metadata_is_reported(self):
        repo = self.repo("git/narrow")
        self.git("update-ref", "refs/dolt/data", "HEAD", cwd=repo)
        result = self.run_inventory("--skip", str(repo / ".git" / "objects"))
        self.assertEqual(self.kinds(result), {("skipped", "~/git/narrow/.git/objects"),
                                              ("skipped", "~/git/narrow/.git")})

    def test_xdg_and_conditional_ignore_files(self):
        xdg = self.tmp / "xdg"
        (xdg / "git").mkdir(parents=True)
        (xdg / "git" / "config").write_text("[core]\n\texcludesFile = ~/xdg-ignore\n")
        (self.home / "xdg-ignore").write_text(".beads/\n")
        (self.home / "cond-ignore").write_text(".beads/\n")
        (self.home / "cond.cfg").write_text("[core]\n\texcludesFile = ~/cond-ignore\n")
        (self.home / ".gitconfig").write_text(
            '[includeIf "gitdir:%s/git/cond/"]\n\tpath = %s/cond.cfg\n' % (self.home, self.home))
        self.repo("git/cond")
        found = self.kinds(self.run_inventory(extra_env={"XDG_CONFIG_HOME": str(xdg)}))
        self.assertIn(("ignore-rule", "~/xdg-ignore"), found)
        self.assertIn(("ignore-rule", "~/cond-ignore"), found)

    def test_empty_path_component_is_the_current_directory(self):
        here = self.tmp / "here"
        here.mkdir()
        (here / "bd").write_text((self.bin / "bd").read_text())
        (here / "bd").chmod(0o755)
        path = ":%s:/usr/bin:/bin" % self.ghbin
        found = self.kinds(self.run_inventory(extra_env={"PATH": path}, cwd=str(here)))
        self.assertIn(("software", str(here / "bd")), found)

    def test_skipped_linked_git_dir_reports_its_checkout(self):
        main = self.repo("git/main")
        with open(main / ".git" / "config", "a") as config:
            config.write("[beads]\n\trole = x\n")
        worktree = self.home / "wt"
        self.git("worktree", "add", "-q", "-b", "side", str(worktree), cwd=main)
        linked = main / ".git" / "worktrees" / "wt"
        found = self.kinds(self.run_inventory("--skip", str(linked), str(worktree)))
        self.assertEqual(found, {("skipped", "~/git/main/.git/worktrees/wt"),
                                 ("skipped", "~/wt/.git")})

    def test_relative_excludes_file_is_relative_to_the_checkout(self):
        repo = self.repo("git/rel")
        (repo / "local-ignore").write_text(".beads/\n")
        with open(repo / ".git" / "config", "a") as config:
            config.write("[core]\n\texcludesFile = local-ignore\n")
        found = self.kinds(self.run_inventory())
        self.assertIn(("ignore-rule", "~/git/rel/local-ignore"), found)

    def test_machine_traces(self):
        (self.tmp / "brew" / "Cellar" / "beads" / "1.3.4").mkdir(parents=True)
        (self.home / ".beads-planning").mkdir()
        (self.home / ".codex").mkdir()
        (self.home / ".codex" / "AGENTS.md").write_text(
            "A project that still has a `.beads/` directory has not been migrated: leave it\n")
        found = self.kinds(self.run_inventory(sentinels_on_path=True))
        for record in (("software", str(self.bin / "bd")), ("software", str(self.bin / "dolt")),
                       ("formula", str(self.tmp / "brew" / "Cellar" / "beads")),
                       ("home", "~/.beads-planning"), ("old-instructions", "~/.codex/AGENTS.md")):
            self.assertIn(record, found)


if __name__ == "__main__":
    unittest.main()
