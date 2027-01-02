# chezmoi-base

This public repository contains generic configuration only.

It is composed with exactly one overlay: either private personal or private work. It never contains Hermes, credentials, personal identifiers, work identifiers, or private remote URLs.

Public clone URL: https://github.com/TaylorFinklea/chezmoi-base.git

## Shared Codex workflow

Base owns `~/.codex/AGENTS.md` and the native agent definitions in
`~/.codex/agents/`. The shared template `.chezmoitemplates/agent-routing.md` renders the
role-specific routing rules for Codex and OpenCode. Native Codex agents use GPT-6.3 Astra for planning,
implementation, and review, and GPT-6 Luna for exploration and mechanical work.
They run without a sandbox; the routing section and each agent's instructions
set what a role may do. Permission, authentication, and tool blockers go to the
lead without model escalation. Native goals track approved work, while
repository-specific `AGENTS.md` files remain separate.

On personal Macs, base also owns the acceptance reviewer for both harnesses:
`~/.claude/agents/acceptance-reviewer.md` and
`~/.codex/agents/acceptance_reviewer.toml`. It checks finished work in a browser
against the user's request, without shell access. Keep both instruction bodies
identical.

Codex owns its `config.toml`, plugins, connections, permissions, and runtime
state. Those files are not copied between machines or managed by base.

## Start on a replacement Mac

1. Read [the project board](.docs/ai/STATUS.md) and [decisions](.docs/ai/decisions.md). Use the current overlay README for private setup. The designs in `docs/superpowers/` are historical.
2. Put this checkout at `~/git/chezmoi-base` and the matching overlay alongside it. Never clone the personal overlay on a work Mac. Use just one role per composition.
3. Follow [local setup and verification](docs/local-data.md) to create the two local TOML files and prepare Keychain. Install Git, Homebrew, chezmoi and uv first.
4. Run the checks for your role in a private terminal. Diff output can contain local data. Review changes before enabling any writer.

```sh
cd ~/git/chezmoi-base
# Personal Mac
scripts/chezmoi-compose preflight personal --require-sources
scripts/chezmoi-compose diff personal
```

```sh
cd ~/git/chezmoi-base
# Work Mac
scripts/chezmoi-compose preflight work
# Continue after the separate work Skill sources are available
scripts/chezmoi-compose preflight work --require-sources
scripts/chezmoi-compose diff work
```

## What the runner does

| Command | Effect |
| --- | --- |
| `preflight` | Detects ownership collisions and validates Skill catalogs and locks. Work source validation needs `--require-sources`. |
| `diff` | Runs preflight and previews both sources and Skill changes. Differences are expected on a new machine. |
| `verify` | Checks the two chezmoi sources against the destination. Check Skill drift separately with the composed diff. |
| `sync` | Pulls clean branches by fast-forward, checks sources, writes clean changes, runs scripts and syncs Skills. Interactive conflicts require an owner decision. |
| `apply` | Writes only the absolute targets named in the command after preflight. The runner forces those targets, so inspect them first. |

For an interactive live operation, restate the exact command, role and scope and get fresh approval for that one operation. Keep conflicting files intact until the owner chooses. Avoid single-source updates, bare applies and headless activation. After activation, run `scripts/chezmoi-compose verify` with the role, then repeat the composed diff. See [AGENTS.md](AGENTS.md) for boundaries and checks.

## Skill catalog locking

After changing one Skill, run `skillsync lock --skill NAME` with the usual
profile and repository arguments. It updates only that Skill in its owning
lockfile. Use `--all` only for an intentional full refresh; bare `lock` refuses
to choose a scope.

An overlay catalog may set a top-level `disabled_targets` list (for example
`disabled_targets = ["pi"]`). That profile's `sync`, `diff`, `migrate`, and
`audit` then ignore those targets (including audit's runtime adapter for that
harness) for every composed Skill, base and overlay; a Skill with no remaining
target is simply not materialized. Lock content is
unchanged and stays profile-independent. The base catalog may not declare it.
