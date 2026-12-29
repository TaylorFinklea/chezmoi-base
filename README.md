# chezmoi-base

This public repository contains generic configuration only.

It is composed with exactly one overlay: either private personal or private work. It never contains Hermes, credentials, personal identifiers, work identifiers, or private remote URLs.

Public clone URL: https://github.com/TaylorFinklea/chezmoi-base.git

## Shared Codex workflow

Base owns `~/.codex/AGENTS.md` and the native agent definitions in
`~/.codex/agents/`. Both profiles render the same "Roles and model routing"
section, from `.chezmoitemplates/agent-routing.md`, into the Codex and OpenCode
instructions. Native Codex agents use GPT-6.3 Astra for planning,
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

## Normal daily composition

The runner supports `preflight`, `diff`, and `verify`; it never runs `apply`. With no environment overrides, those commands use the per-source TOML files in `~/.config/chezmoi-compose` and per-source persistent state in `~/.local/state/chezmoi-compose`. The state files are operational state, not managed configuration or targets written by chezmoi.

```bash
# Personal Mac: base + private personal overlay
~/git/chezmoi-base/scripts/chezmoi-compose preflight personal
~/git/chezmoi-base/scripts/chezmoi-compose diff personal
~/git/chezmoi-base/scripts/chezmoi-compose verify personal

# Work Mac: base + private work overlay
~/git/chezmoi-base/scripts/chezmoi-compose preflight work
~/git/chezmoi-base/scripts/chezmoi-compose diff work
~/git/chezmoi-base/scripts/chezmoi-compose verify work
```

These normal commands do not write managed targets to `HOME`.
Each successful preflight runs target-ownership validation before `skillsync check`. Work preflight validates its catalog and lock without reading work Skill sources unless `--require-sources` is supplied. `diff` appends the non-applying `skillsync diff`. `sync` requires a source-validating Skills check before any apply, then runs `skillsync sync --non-interactive` only after repository updates, preflight, and a clean chezmoi sync; Skills conflicts are reported, notified, and left untouched.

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

## Isolated validation

Validation that needs direct `chezmoi apply` commands uses a separate temporary destination and state directory: set both `CHEZMOI_DESTINATION` and `CHEZMOI_STATE_ROOT` to `mktemp -d` paths for the runner, pass explicit temporary `--persistent-state` files to each direct apply, and remove both directories with an `EXIT` cleanup trap. The complete personal and work recipes are in [docs/local-data.md](docs/local-data.md).

Neither normal composition nor isolated validation permits a managed target write to `HOME`. A later human-reviewed, targeted apply is required after source ownership is established.
