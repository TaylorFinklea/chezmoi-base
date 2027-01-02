# Local data

## First boot

Use the matching overlay README and the [base overview](../README.md). Keep automatic sync off during recovery. Check each existing checkout with `git status -sb` before pulling. A restored checkout may have unpublished commits or local edits. Keep those intact until reviewed.

- Use Git and SSH access for the private overlay. Install Homebrew, chezmoi and uv. The checked-in Skill runner uses uv with Python 3.11 or newer and PyYAML. A first run may need network access.
- In Keychain Access, create or restore a generic password item with service `git-user-email`, account equal to the local macOS short username and the desired Git email as its value. The Git configuration template reads that item while rendering. A successful ownership check alone does not prove rendering works.
- Create `~/.config/chezmoi-compose` if absent. Use the two files for the selected role below. Check existing files before editing. Keep credentials out of TOML, shell arguments and Git.
- Do not copy another machine’s state database or Skill ledger. Let the runner establish local state. Review a restored home as an existing installation, including any files that apps rewrote.

## Local files

Local composition TOML and persistent state live outside every source repository:

```text
~/.config/chezmoi-compose/base.toml
~/.config/chezmoi-compose/personal.toml
~/.config/chezmoi-compose/work.toml
~/.local/state/chezmoi-compose/base.boltdb
~/.local/state/chezmoi-compose/personal.boltdb
~/.local/state/chezmoi-compose/work.boltdb
```

With no environment overrides, `chezmoi-compose preflight`, `diff`, and `verify` select the TOML and persistent-state file for each source:

| Source | TOML | Persistent state |
| --- | --- | --- |
| base | `~/.config/chezmoi-compose/base.toml` | `~/.local/state/chezmoi-compose/base.boltdb` |
| personal overlay | `~/.config/chezmoi-compose/personal.toml` | `~/.local/state/chezmoi-compose/personal.boltdb` |
| work overlay | `~/.config/chezmoi-compose/work.toml` | `~/.local/state/chezmoi-compose/work.boltdb` |

The TOML files are local composition inputs. The XDG state files are operational state, not managed configuration or targets written by chezmoi. Do not add either to a source repository. The runner's read-only commands (`preflight`, `diff`, `verify`) never write managed targets to `HOME`; `sync` and `apply` are the only writer subcommands.

On a personal Mac use `base.toml` and `personal.toml`. On a work Mac use `base.toml` and `work.toml`.

Personal `base.toml`

```toml
[data]
machine_role = "personal"
```

Work `base.toml`

```toml
[data]
machine_role = "work"
```

`personal.toml`

```toml
[data]
ai_profile = "personal"
machine_role = "personal"
```

`work.toml`

```toml
[data]
ai_profile = "work"
machine_role = "work"
```

## Verify before writing

Start with the [role-specific commands](../README.md#start-on-a-replacement-mac). A nonzero diff can signal pending Skill changes. Inspect the output for errors and stop if configuration, credentials or sources are missing. Keep the diff private. Neither preflight nor diff activates files.

To check ownership without using live state or writing managed files, set temporary paths for one command. This still reads the selected local TOML files. Use `work` instead of `personal` for the work catalog check.

```sh
scratch=$(mktemp -d)
mkdir "$scratch/home"
CHEZMOI_DESTINATION="$scratch/home" CHEZMOI_STATE_ROOT="$scratch/state" \
  "$HOME/git/chezmoi-base/scripts/chezmoi-compose" preflight personal
```

For the first live sync, review the files and scripts with the owner. Base includes Homebrew installation or upgrade of Herdr components and a Claude desktop shortcut hook. A temporary destination alone cannot isolate every script. Do not run installation hooks as a recovery test.

The owner can authorize one interactive `scripts/chezmoi-compose sync personal` or `scripts/chezmoi-compose sync work` from the base checkout after reviewing the selected role. A sync may pull newer source before writing. Use the explicit role, particularly when both overlays exist. Stop for conflicts. Recheck the composed diff and run `verify` for the same role afterward.

## Later maintenance

The installed `~/.local/bin/chezmoi-sync` shim calls the same sync runner. The daily launch agent is separate from first setup. Leave it inactive unless scheduled sync is wanted and approved. Its log is `~/.local/state/chezmoi-compose/sync.log`. Unattended conflicts remain pending and produce a notification and exit code 2. Inspect them interactively with the owner.
