#!/usr/bin/env python3
import argparse
import os
import posixpath
import re
import stat
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote, unquote_to_bytes, urlsplit


FORBIDDEN_BASENAMES = {
    ".env",
    "auth.json",
    "state.db",
    "state.db-wal",
    "state.db-shm",
}
ALLOWED_EMAIL_DOMAINS = {"example.com", "example.org", "example.net"}
SCRIPT_PATH = Path(__file__).resolve()

CREDENTIAL_PATTERNS = (
    ("openai-credential", re.compile(rb"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}")),
    ("github-credential", re.compile(rb"(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{20,}")),
    ("slack-credential", re.compile(rb"(?<![A-Za-z0-9])xox[a-z]-[A-Za-z0-9-]{10,}")),
    ("google-credential", re.compile(rb"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{30,}")),
    ("aws-access-key", re.compile(rb"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}(?![A-Za-z0-9])")),
)
EMAIL_PATTERN = re.compile(rb"(?i)(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@(?P<domain>[A-Za-z0-9.-]+)")
TEXT_PATTERNS = (
    ("private-path", re.compile(rb"/Users/|/home/")),
    ("git-remote", re.compile(rb"git@")),
    ("ssh-url", re.compile(rb"ssh://")),
)
HTTPS_URL_PATTERN = re.compile(rb"(?i)(?<![A-Za-z0-9])https://[^\s<>\"']+")
CANONICAL_HTTPS_GIT_REMOTE = b"https://github.com/TaylorFinklea/chezmoi-base.git"
ALLOWED_DOCUMENTATION_GIT_REMOTES = frozenset(
    {
        b"https://github.com/Yelp/detect-secrets",
        b"https://github.com/apple/swift-async-algorithms",
        b"https://github.com/astral-sh/ruff-pre-commit",
        b"https://github.com/folke/lazy.nvim.git",
        b"https://github.com/koalaman/shellcheck-precommit",
        b"https://github.com/pointfreeco/swift-concurrency-extras.git",
        b"https://github.com/rhysd/actionlint",
        b"https://github.com/alexwforsythe/tmux-which-key.git",
        b"https://github.com/christoomey/vim-tmux-navigator.git",
        b"https://github.com/tmux-plugins/tmux-continuum.git",
        b"https://github.com/tmux-plugins/tmux-resurrect.git",
        b"https://github.com/tmux-plugins/tmux-sensible.git",
        b"https://github.com/tmux-plugins/tpm.git",
        b"https://github.com/zizmorcore/zizmor-pre-commit",
    }
)
FORGE_REPOSITORY_PATH_LENGTHS = {
    "github.com": (2, 2),
    "gitlab.com": (2, None),
    "bitbucket.org": (2, 2),
    "codeberg.org": (2, 2),
}
FORGE_HOST_DOT_EQUIVALENTS = str.maketrans({"。": ".", "．": ".", "｡": "."})
CHEZMOI_TARGET_ATTRIBUTE_PREFIXES = (
    "private_",
    "executable_",
    "readonly_",
    "encrypted_",
    "exact_",
    "create_",
    "modify_",
    "remove_",
    "symlink_",
    "empty_",
)
CHEZMOI_SCRIPT_STATE_PREFIXES = (
    "run_",
    "once_",
    "onchange_",
    "before_",
    "after_",
    "ignore_",
)


def decode_target_component(component):
    while True:
        if component.startswith("literal_"):
            return component[len("literal_") :].removesuffix(".tmpl")
        if component.startswith(CHEZMOI_SCRIPT_STATE_PREFIXES):
            return None
        for prefix in CHEZMOI_TARGET_ATTRIBUTE_PREFIXES:
            if component.startswith(prefix):
                component = component[len(prefix) :]
                break
        else:
            if component.startswith("dot_"):
                return "." + component[len("dot_") :].removesuffix(".tmpl")
            return component.removesuffix(".tmpl")


def path_rules(relative_path):
    rules = set()
    decoded_parts = tuple(
        decode_target_component(component) for component in relative_path.parts
    )
    if None in decoded_parts:
        return rules
    for component in decoded_parts:
        if component == ".hermes" or component.endswith("_dot_hermes"):
            rules.add("hermes-path")
    if decoded_parts and decoded_parts[-1] in FORBIDDEN_BASENAMES:
        rules.add("sensitive-basename")
    return rules


def normalize_forge_hostname(hostname):
    normalized = (
        unicodedata.normalize("NFKC", unquote(hostname))
        .translate(FORGE_HOST_DOT_EQUIVALENTS)
        .casefold()
        .rstrip(".")
    )
    try:
        return normalized.encode("idna").decode("ascii").removeprefix("www.")
    except UnicodeError:
        return None


def is_forge_repository(hostname, path):
    path_lengths = FORGE_REPOSITORY_PATH_LENGTHS.get(
        normalize_forge_hostname(hostname)
    )
    if path_lengths is None:
        return False
    minimum, maximum = path_lengths
    normalized_path = posixpath.normpath(path)
    path_parts = tuple(part for part in normalized_path.split("/") if part)
    return len(path_parts) >= minimum and (maximum is None or len(path_parts) <= maximum)


def is_non_ascii_https_git_remote(candidate):
    remainder = candidate[len(b"https://") :]
    path_start = min(
        (
            index
            for separator in (b"/", b"?", b"#")
            if (index := remainder.find(separator)) != -1
        ),
        default=len(remainder),
    )
    authority = remainder[:path_start]
    path = remainder[path_start:].split(b"?", 1)[0].split(b"#", 1)[0]
    decoded_path = unquote_to_bytes(path)
    hostname_with_port = unquote_to_bytes(authority).rsplit(b"@", 1)[-1]
    try:
        hostname = hostname_with_port.partition(b":")[0].decode("utf-8")
    except UnicodeDecodeError:
        hostname = ""
    is_forge_url = is_forge_repository(
        hostname, decoded_path.decode("utf-8", "ignore")
    )
    return any(byte > 127 for byte in candidate) and (
        decoded_path.rstrip(b"/").endswith(b".git") or is_forge_url
    )


def has_https_url_credentials(candidate):
    remainder = candidate[len(b"https://") :]
    authority_end = min(
        (
            index
            for separator in (b"/", b"?", b"#")
            if (index := remainder.find(separator)) != -1
        ),
        default=len(remainder),
    )
    return b"@" in remainder[:authority_end]


def https_url_rules(contents):
    rules = set()
    for match in HTTPS_URL_PATTERN.finditer(contents):
        raw_candidate = match.group()
        candidate = raw_candidate.rstrip(b"`.,;:!?)]}")
        if has_https_url_credentials(candidate):
            rules.add("url-credentials")
        canonical_remote = CANONICAL_HTTPS_GIT_REMOTE
        is_delimited = (
            contents[match.start() - 1 : match.start()] in (b"'", b'"', b"<")
            or contents[match.end() : match.end() + 1] in (b"'", b'"', b">")
        )
        is_canonical_remote = raw_candidate == canonical_remote and not is_delimited
        is_documentation_remote = candidate in ALLOWED_DOCUMENTATION_GIT_REMOTES
        is_allowed_remote = is_canonical_remote or is_documentation_remote
        if candidate.startswith(canonical_remote) and not is_canonical_remote:
            rules.add("git-remote")
            continue
        if is_non_ascii_https_git_remote(candidate):
            rules.add("git-remote")
            continue
        try:
            url = candidate.decode("ascii")
            parsed = urlsplit(url)
        except (UnicodeDecodeError, ValueError):
            continue
        if parsed.username is not None or parsed.password is not None:
            rules.add("url-credentials")
        decoded_path = unquote(parsed.path)
        is_forge_url = is_forge_repository(parsed.hostname or "", decoded_path)
        is_git_remote = decoded_path.rstrip("/").endswith(".git") or is_forge_url
        if is_git_remote and not is_allowed_remote:
            rules.add("git-remote")
    return rules


def text_rules(contents):
    rules = {name for name, pattern in CREDENTIAL_PATTERNS if pattern.search(contents)}
    for match in EMAIL_PATTERN.finditer(contents):
        domain = match.group("domain").rstrip(b".").decode("ascii").lower()
        # A domain with no dot can't be a real email host (owner/repo@ref,
        # actions/checkout@v4, shadcn@latest, entity.@count, and similar
        # technical @-syntax all lack a TLD); requiring one drops that noise
        # without missing any real address, which always has a dotted host.
        if "." in domain and domain not in ALLOWED_EMAIL_DOMAINS:
            rules.add("private-email")
            break
    rules.update(name for name, pattern in TEXT_PATTERNS if pattern.search(contents))
    rules.update(https_url_rules(contents))
    return rules


LOCAL_STATE_DIRS = {".beads", ".tickets"}
LOCAL_HANDOFF_FILE = Path(".docs/ai/handoff.md")


def ignored_untracked_root_beads_files(root):
    """Return ignored, untracked local agent-state files at the repository root.

    Covers a root .tickets directory (tk tickets), a root .beads directory
    (a Beads store not yet migrated), and .docs/ai/handoff.md. These are
    deliberately kept out of source control. Only omit
    these exact ignored paths when scanning the Git worktree root; non-Git and
    nested scan roots retain the normal full-tree scan. Tracked or force-staged
    files are not returned by `git ls-files --others` and remain scan targets.
    """
    env = os.environ.copy()
    for name in (
        "GIT_COMMON_DIR",
        "GIT_CEILING_DIRECTORIES",
        "GIT_DIR",
        "GIT_DISCOVERY_ACROSS_FILESYSTEM",
        "GIT_INDEX_FILE",
        "GIT_PREFIX",
        "GIT_WORK_TREE",
    ):
        env.pop(name, None)

    try:
        top_level = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
            env=env,
        )
    except OSError:
        return set()
    if top_level.returncode != 0:
        return set()
    try:
        if Path(os.fsdecode(top_level.stdout).strip()).resolve() != root.resolve():
            return set()
    except (OSError, ValueError):
        return set()

    try:
        ignored = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "--others",
                "--ignored",
                "--exclude-standard",
                "-z",
                "--",
                ":(top,literal).beads",
                ":(top,literal).tickets",
                ":(top,literal).docs/ai/handoff.md",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
            env=env,
        )
    except OSError:
        return set()
    if ignored.returncode != 0:
        return set()

    paths = set()
    for raw_path in ignored.stdout.split(b"\0"):
        if not raw_path:
            continue
        relative_path = Path(os.fsdecode(raw_path))
        if relative_path.parts and relative_path.parts[0] in LOCAL_STATE_DIRS:
            paths.add(relative_path)
        elif relative_path == LOCAL_HANDOFF_FILE:
            paths.add(relative_path)
    return paths


def tracked_local_state_paths(root):
    """Return index paths under a root .tickets directory or the handoff file.

    Tickets and handoff notes are local agent state and never belong in a
    commit. Git commits the index, not the working tree, so this names any
    such path the index holds, whatever its working copy looks like now.

    Only a scan of the Git worktree root consults the index; a non-Git or
    nested scan root returns no paths. At a worktree root an unreadable index
    is reported rather than treated as empty, so the check fails closed.
    Returns (paths, index_readable).
    """
    env = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith("GIT_") or name == "GIT_INDEX_FILE"
    }
    try:
        top_level = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
            env=env,
        )
    except OSError:
        return set(), True
    if top_level.returncode != 0:
        return set(), True
    try:
        if Path(os.fsdecode(top_level.stdout).strip()).resolve() != root.resolve():
            return set(), True
    except (OSError, ValueError):
        return set(), True
    try:
        tracked = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "--cached",
                "-z",
                "--",
                ":(top,literal).tickets",
                ":(top,literal).docs/ai/handoff.md",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
            env=env,
        )
    except OSError:
        return set(), False
    if tracked.returncode != 0:
        return set(), False
    return {os.fsdecode(raw) for raw in tracked.stdout.split(b"\0") if raw}, True


def scan(root):
    violations = set()
    try:
        root_mode = root.lstat().st_mode
    except OSError:
        print(".: unreadable-root")
        return 1
    if stat.S_ISLNK(root_mode):
        print(".: symlink-root")
        return 1
    if not stat.S_ISDIR(root_mode):
        print(".: unreadable-root")
        return 1
    ignored_beads_files = ignored_untracked_root_beads_files(root)
    tracked_local_state, index_readable = tracked_local_state_paths(root)
    violations.update((path, "tracked-local-state") for path in tracked_local_state)
    if not index_readable:
        violations.add((".", "unreadable-index"))

    def record_walk_error(error):
        filename = getattr(error, "filename", None)
        if filename is None:
            relative_path = Path(".")
        else:
            error_path = Path(filename)
            if not error_path.is_absolute():
                error_path = root / error_path
            try:
                relative_path = error_path.relative_to(root)
            except ValueError:
                relative_path = Path(".")
        violations.add((str(relative_path), "unreadable-directory"))

    def scan_root_tests_symlinks():
        tests_path = root / "tests"
        try:
            tests_mode = tests_path.lstat().st_mode
        except FileNotFoundError:
            return
        except OSError:
            violations.add(("tests", "unreadable-path"))
            return
        if stat.S_ISLNK(tests_mode):
            violations.update(
                ("tests", rule) for rule in path_rules(Path("tests")) | {"symlink"}
            )
            return
        if not stat.S_ISDIR(tests_mode):
            return

        directories = [tests_path]
        while directories:
            directory_path = directories.pop()
            relative_directory = directory_path.relative_to(root)
            try:
                with os.scandir(directory_path) as entries:
                    names = sorted(entry.name for entry in entries)
            except OSError:
                violations.add((str(relative_directory), "unreadable-directory"))
                continue
            for name in names:
                path = directory_path / name
                relative_path = path.relative_to(root)
                try:
                    mode = path.lstat().st_mode
                except OSError:
                    violations.add((str(relative_path), "unreadable-path"))
                    continue
                if stat.S_ISLNK(mode):
                    violations.update(
                        (str(relative_path), rule)
                        for rule in path_rules(relative_path) | {"symlink"}
                    )
                elif stat.S_ISDIR(mode):
                    directories.append(path)

    scan_root_tests_symlinks()

    for directory, directory_names, file_names in os.walk(
        root, topdown=True, onerror=record_walk_error, followlinks=False
    ):
        directory_path = Path(directory)
        retained_directories = []
        for name in sorted(directory_names):
            path = directory_path / name
            relative_path = path.relative_to(root)
            try:
                if stat.S_ISLNK(path.lstat().st_mode):
                    violations.update(
                        (str(relative_path), rule)
                        for rule in path_rules(relative_path) | {"symlink"}
                    )
                    continue
            except OSError:
                violations.add((str(relative_path), "unreadable-path"))
                continue
            if name in {".git", ".DS_Store", "__pycache__"} or relative_path.parts[0] in {
                ".worktrees",
                "ai-scratch",
            }:
                continue
            retained_directories.append(name)
        directory_names[:] = retained_directories
        for name in sorted(file_names):
            path = directory_path / name
            try:
                relative_path = path.relative_to(root)
                mode = path.lstat().st_mode
                if stat.S_ISLNK(mode):
                    violations.update(
                        (str(relative_path), rule)
                        for rule in path_rules(relative_path) | {"symlink"}
                    )
                    continue
                if name in {".git", ".DS_Store"} or not stat.S_ISREG(mode):
                    continue
            except (OSError, ValueError):
                relative_path = path.relative_to(root) if path.is_absolute() else path
                violations.add((str(relative_path), "unreadable-path"))
                continue
            if path.resolve() == SCRIPT_PATH:
                continue
            if relative_path in ignored_beads_files:
                continue

            rules = path_rules(relative_path)
            try:
                contents = path.read_bytes()
            except OSError:
                rules.add("unreadable-file")
                contents = b""
            rules.update(text_rules(contents))
            violations.update((str(relative_path), rule) for rule in rules)

    for relative_path, rule in sorted(violations):
        print(f"{relative_path}: {rule}")
    return 1 if violations else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Reject unsafe public chezmoi source content")
    parser.add_argument(
        "--root",
        type=Path,
        default=SCRIPT_PATH.parent.parent,
        help="repository root to scan",
    )
    args = parser.parse_args(argv)
    return scan(args.root)


if __name__ == "__main__":
    sys.exit(main())
