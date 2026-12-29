# Decisions

> Architecture decision records. Entries are append-only by default, one entry per decision.
> Explicit owner requests for redaction or removal are an exception.

## [2026-08-01] `herdr-ask` converges through both release channels from base

**Context**: Base already manages the shared `herdr-ask` configuration and a
Herdr keybinding that invokes `dev.herdr-ask.open`, but fresh machines received
neither the PATH-visible binary nor the plugin providing that action.

**Decision**: A base-owned run-on-change script pins version 0.1.0, installs or
upgrades `taylorfinklea/tap/herdr-ask`, and installs or refreshes the matching
`TaylorFinklea/herdr-ask` Herdr plugin tag. Normal composed sync runs the script
for both personal and work roles.

**Alternatives considered**: Homebrew only plus changing the keybinding to a
direct popup (rejected — changes the existing plugin-action behavior); plugin
only (rejected — leaves no standalone `herdr-ask` command on PATH); duplicate
package entries in both overlays (rejected — two owners can drift).

**Upgrade rule**: Bump the version literal in the base script when publishing a
new release. Its content change schedules another run on every machine.

## [2026-08-01] OMP is a safe custom Herdr Ask process backend

**Context**: The managed Herdr Ask release is 0.1.0, which has no built-in OMP
adapter. Waiting for a new Herdr Ask release would leave composed machines
without the requested backend.

**Decision**: Configure `omp` through Herdr Ask's existing custom-process
contract. Requests use stdin; the fixed argv enables print mode and disables
sessions, tools, LSP, PTY execution, extensions, skills, and rule discovery.
The Herdr Ask system prompt remains explicit. `model = "auto"` leaves model
selection to OMP unless the user supplies a concrete model.

**Alternative considered**: Treat OMP as Pi's built-in adapter (rejected — that
adapter invokes the `pi` executable and depends on Pi-specific flags and model
discovery). A future first-class OMP adapter may replace this block after it is
released across both Herdr Ask distribution channels.

## [2026-08-10] Share tmux core through base and keep Moshi personal-only

The complete tmux setup is now base-owned: the config, cheatsheet, which-key
menu, TmuxAI config, and TPM plugin externals compose on both personal and
work machines. The personal overlay retains `moshi-status.sh` and adds
`tmux-local.conf`; the shared config sources that file only when present.

This preserves one-target/one-owner composition while keeping Moshi hooks out
of work environments. The public-safety allowlist explicitly admits the six
public plugin repositories used by the base external manifest.

## [2026-10-14] Codex uses only Luna and Sol, with local adversarial review

**Status (2026-10-31)**: The blanket review requirement below is superseded by
the current machine-role-specific policy in `dot_codex/AGENTS.md.tmpl`.
This entry remains as historical rationale; current reviewer and model routing
rules are authoritative.

**Status (2026-11-13)**: The Terra exclusion and Luna-to-Sol escalation below
are superseded by the Sol / Terra 6.1 / Luna routing decision below.

Codex routing uses only Luna 6 and Sol 6.1. Luna implements and explores;
`worker_sol` replaces `worker_terra` as the escalation after a failed Luna
attempt, and `reviewer` runs Sol. Terra is never used, and Astra only when the
owner asks.

Every non-trivial change gets the Sol `reviewer` plus a read-only adversarial
review using a locally available Ollama model: DeepSeek V4.1 Flash, MiniMax M3.1
Flash, or GLM 5.3 Flash. Reviewed commits carry `Reviewed-by:` trailers for both
reviews. Overlays list the two retired agent files in `.chezmoiremove` so
composed applies delete them on both machines.

## [2026-10-31] Markdown is the shared task and handoff record

**Status (2026-11-03)**: The task-status ownership below is superseded by the
Beads-default decision. Markdown handoff and rationale remain in use.

**Context**: The shared workflow needs durable task status and clear handoffs
without maintaining a second task database or duplicating native Goal state.

**Decision**: Where the three-file pattern applies, the roadmap owns task and
milestone status; current state is a compact entry point and handoff; decisions
record durable rationale and dated supersession. The lead assigns work and
maintains status, workers report results and blockers, and status changes are
recorded at meaningful transitions. A roadmap item never authorizes work.

**Rationale**: Plain Markdown fits the existing repositories and remains easy to
review and edit. Keep the contract lean: no mandatory task taxonomy, per-turn
diary, or duplicate native Goal lifecycle.

## [2026-11-03] Beads is the default project tracker in both machine profiles

**Decision**: Codex and OpenCode use Beads by default for actionable project
tasks, dependencies, and status. The lead assigns and updates work; workers
report results and blockers. Readiness is not authorization, and completion
requires the applicable verification and reviews.

Each project keeps its own local embedded Dolt store. Personal and work stores
remain separate, with no global task database, shared server, inferred remote,
or automatic remote sync. New stores are initialized only for approved coding
work in a resolved writable project; existing stores, tracker conflicts, and
historical exports are reconciled rather than overwritten or auto-imported.

Markdown roadmaps retain direction and milestone references, current state
retains the exact next action and concise handoff, and decisions retain durable
rationale. Link Beads IDs without maintaining a second actionable status ledger.
Native Goals continue to own approved thread outcomes and lifecycle.

**Scope**: Shared instruction and profile provisioning sources, isolated
functional verification, and reviewed commits. Live managed-target activation,
publishing, remote backend setup, and bulk initialization remain separate
operations under the repository's authorization rules.

**Bootstrap correction**: Beads 1.2.2's `--sandbox` disables auto-push but does
not prevent initialization from inferring a Dolt remote from Git origin. Use
`BD_DOLT_LOCAL_ONLY=true` for initialization, persist `dolt.local-only` afterward,
and verify no remote was configured. Test with a Git-origin fixture rather than
only repositories without remotes.

**Scanner integration**: Local Beads state is outside published source only
when Git confirms it is both ignored and untracked. Limit that exception to
the project-root `.beads` directory; continue scanning tracked, staged, or
unignored Beads files and all other ignored source files. Retain symlink
rejection and full scanning when Git cannot establish the boundary.

## [2026-11-13] Sol leads, Terra 6.1 implements hard tasks and reviews, Luna handles routine work

**Decision**: Prefer GPT-6.1 Sol for orchestration and planning, preserving an
explicitly selected conversation lead. Luna remains the routine worker and
read-only explorer. GPT-6.1 Terra owns difficult implementation through
`worker_hard` and independent read-only review through `reviewer`. Hard work
can go directly to Terra; a failed Luna attempt is not a prerequisite. A fresh
reviewer agent may use the same model as the implementer, but the implementing
agent cannot provide its own independent review. The lead may assign
`worker_sol` for bounded recovery after Terra's documented attempt and focused
repair or reasoning retry leave the task unresolved, without another owner
request. Explicit owner requests may also select Sol implementation. Terra
reports its attempt and remaining problem to the lead rather than delegating
recursively. Permission, authentication, and tool blockers do not justify a
model change.

**Rationale**: The owner prefers this division of work based on current use.
The owner clarified that Sol must remain available to solve tasks Terra cannot
resolve, rather than requiring another explicit implementation request.
The October Terra retirement concerned the older model and does not apply to
GPT-6.1 Terra. `worker_hard` avoids reviving the retired `worker_terra` target
that both overlays still remove. Model pins and routing live in base; the
app-owned main-model configuration already selects Sol and is not edited.

**Scope**: Both machine profiles receive the same native model routing. Their
existing Ollama authorization and review requirements remain role-specific.
Source validation and independent reviews precede commit. Live activation
requires approval of the exact composed command and targets; work runtime
requires verification on that machine. Beads `chezmoi-base-lgp` holds evidence
and the initial activation handoff; `chezmoi-base-3g0` holds the recovery
clarification and its separate activation handoff.

## [2026-11-16] Native subagent review with optional Antigravity

**Decision**: Independent read-only Codex reviewer subagents satisfy required
review for material changes. Keep the Terra `reviewer` separate from the
implementer. Remove the previous Ollama review requirements, authorizations,
and reviewer model selectors from current instructions and the personal review
skill. This supersedes earlier provider-specific review mandates in this file.

Personal tasks may optionally use Antigravity (`agy`) for an additional
read-only adversarial perspective within the authorized scope. Availability,
authentication, tier, quota, failures, and incomplete optional responses do not
block completion after native review and checks pass. Only completed reviews
may be reported as completed. Work retains its third-party approval boundary;
existing OpenCode review authorization is preserved.

**Rationale**: The owner reported that the required external review was causing
more problems than it fixed. Keep documented CLI plumbing ready for a possible
Antigravity tier upgrade without requiring an upgrade or extra review now.
Generic provider tooling and app-owned configuration are outside this change.

**Scope**: Shared review-policy sources and their personal skill/instruction
siblings, tracked in `chezmoi-base-bac` and `chezmoi-personal-nrf`. Validate and
independently review before local commits. Live application requires approval
of exact commands and targets; source checks do not establish work activation
or successful third-party review.

## [2026-11-17] Required Claude review for personal Codex tasks

Material personal changes require separate read-only reviews
from Terra and Claude Code before commit or completion. Antigravity remains
optional. Work content still requires explicit approval for Claude.

Reserve Claude Pro usage for focused independent reviews.
Claude can also implement a bounded personal task when usage permits and a
fresh reviewer can review the result independently.

Source changes, verification, and activation evidence are tracked in
`chezmoi-base-c77`. This supersedes the prior personal review requirement.

## [2026-11-25] Required Gemini review and bounded agy workers on personal

**Decision**: With Gemini Pro available through Antigravity, material personal
changes require a read-only Gemini review in addition to the Terra and Claude
reviews. Gemini 4 Hydrogen reviews the diff; Gemini 4 Neon reviews the plan for
material or ambiguous work. `agy` has the same standing personal-task
authorization as Codex and Claude Code, and may take bounded implementation in
an isolated checkout: Hydrogen for well-scoped work, Neon for bounded complex
tasks under the same Opus review requirement. This supersedes the optional
Antigravity review from 2026-11-16.

**Rationale**: The owner wants a third independent provider on every material
personal change and will make the gate optional again if it is slow or the
findings are poor. Headless `agy` returns an empty response when a tool needs
a permission, so reviews use a packet file and file tools only, and count only
when the response addresses the packet.

**Scope**: Personal rendering only; work keeps its third-party approval
boundary and its rendering is unchanged. Tracked in `chezmoi-base-2rn` and
`chezmoi-personal-2xq`. Live activation needs separate exact-target approval.

## [2026-11-27] Codex routes through GPT-6.2 Sol, GPT-6.2 Astra, and Luna

Both profiles use GPT-6.2 Sol for lead orchestration, planning, and bounded
recovery. GPT-6.2 Astra handles hard implementation and independent read-only
review in separate sessions. GPT-6 Luna keeps its exploration and routine
worker roles. This supersedes the November 13 native routing decision. The
personal Claude Code instructions also use GPT-6.2 Astra for Codex diff review.
The existing Claude Code and Antigravity review requirements continue to apply.

Source verification and live activation evidence are tracked in `chezmoi-base-ndl`.

## [2026-12-07] Gemini diff review optional on personal; plan review stays required

**Decision**: The Gemini 4 Neon plan review stays required for material or
ambiguous personal work. The Gemini 4 Hydrogen diff review is optional, and
required only when the diff touches auth, secrets or credentials, release or
deploy workflows, or other security-sensitive code. The GPT-6.2 Astra
`reviewer` and Claude Code reviews stay required on every material diff. This
ends the 2026-11-25 trial.

**Rationale**: In the trial, Neon plan reviews caught issues Codex missed,
while Hydrogen diff reviews added little beyond Astra's. Details are kept in
the personal overlay.

**Scope**: Personal rendering only; work rendering is unchanged.

## [2026-12-07] Codex works dispatched beads for Claude; `worker` moves to Terra

**Decision**: On personal tasks Claude Code orchestrates and dispatches about
two thirds of beads to Codex with `codex exec` in their own worktrees. A run
whose assignment starts with `Claude Code dispatch: bead <id>` implements that
one bead, leaves it uncommitted for Claude's review, and plans nothing; the
Sol-led setup still applies when Codex is used directly. The `worker` role
moves from GPT-6 Luna to GPT-6.1 Terra at medium effort on both profiles, at
about half of Sol's usage; Luna stays the read-only `explorer`. Terra is back in
the allowed Codex model list for this role. A new `worker_light` role keeps GPT-6 Luna
(about 1/25 of Sol's usage) for purely mechanical tasks that a named test or
lint check proves done; a failed `worker_light` attempt retries on `worker`. The "Reserve Claude Pro usage" line is dropped.

**Scope**: The dispatch section renders on personal only. The `worker` model
change applies to both profiles, so work routine implementation also moves to
Terra. On work, a mechanical task now goes to Luna `worker_light`, then Terra
`worker` on failure, then Astra `worker_hard` after a failed bounded `worker`
attempt.

## [2026-12-07] Personal plan review on every plan

**Decision**: On personal tasks every plan gets two read-only plan reviews
before implementation: GPT-6.2 Sol in a fresh session separate from the lead,
and Gemini 4 Neon through agy. Small, clear changes that need no plan skip
both. This replaces "material or ambiguous work" as the trigger.

**Scope**: Personal rendering only; work rendering is unchanged.

## [2026-12-11] STATUS.md replaces current-state and roadmap; tk replaces Beads

**Decision**: Each project keeps one strict, machine-checked
`.docs/ai/STATUS.md` that Harness Deck renders as a roadmap board, in place of
`current-state.md` and `roadmap.md`. `tk` tracks tasks only for a milestone
with real dependencies or overlapping worker assignments; Beads is retired.
STATUS.md edits need no independent review. Applies to both profiles.

**Why**: The owner never read the prose status files, and Beads cost most
where it was used most: Dolt plumbing, about fifty instruction lines, and
stores no one could see. Astra and Neon reviewed the direction and the plan.

**Revisit**: if `tk` cannot answer "what is ready" on a real milestone, or the
board goes unread.

## [2026-12-11] Harness-neutral roles; Opus leads, Astra 6.3 and Opus build, Fable advises

**Decision**: One routing section, generated from
`.chezmoitemplates/agent-routing.md` into every harness's instructions,
applies whichever harness leads. The lead orchestrates and delegates by
default; an architect from the other family writes plans and Neon reviews
them; Opus at medium and GPT-6.3 Astra at medium build, split evenly; GPT-6.3
Astra and Sonnet at high review every material diff in fresh sessions; Fable
is used only as an Advisor with approval each time. Sol, Terra, GPT-6.2 Astra
and the security-gated Hydrogen review are retired. Supersedes the
2026-12-07 plan-review and Codex-dispatch entries.

**Why**: Fable's cost on the shared subscription; GPT-6.3 Astra's larger
subscription allowance; avoiding lock-in to one harness. In a blind review
eval of 11 known defects, any Claude reviewer plus Astra caught all 11, Opus
matched Sonnet, higher effort added nothing, and Neon and Hydrogen added
nothing once Astra and a Claude reviewer had run. Artificial Analysis is one
further source for cost against intelligence.

**Revisit**: when the review eval grows past one repository, if Sonnet and
Opus diverge, or if Astra 6.3 medium proves weaker than Sol at building.


## [2026-12-12] The lead's family plans; dispatched agents run unsandboxed

**Decision**: The architect is the lead's own family at xhigh in a fresh
subagent, and the two other families review the plan in parallel (GPT-6.3
Astra and Neon for an Opus plan; Opus and Neon for an Astra plan). Every
dispatched agent gets the same access as a native Claude Code subagent:
Codex `danger-full-access`, agy `--mode auto` without `--sandbox`, headless
Claude `--permission-mode auto`. Ollama Cloud overflow alone stays in
`workspace-write`. Supersedes the plan roles of the 2026-12-11 entry.

**Why**: The lead's family knows the session's context; cross-family review
is where independence matters. Sandboxes blocked legitimate work such as
network tests while Claude workers ran unrestricted. Ollama's models are the
least trusted. Role limits now rest on the assignment and a check that the
working tree is unchanged after a read-only role.

**Revisit**: if a read-only reviewer edits anything, or the plan-review eval
shows Neon adds nothing beside the other cross-family reviewer.

## [2026-12-12] Opus at medium replaces Sonnet as the second diff reviewer

> The Opus and Sonnet version labels below reflect the December 22 upgrade.
> The original decision concerned the previous release.

**Decision**: Every material diff is reviewed by GPT-6.3 Astra at high and
Claude Opus 5.6 at medium. Sonnet 5.6 has no role and stays only on the Never
line (at max). Plan reviewers are unchanged.

**Why**: In the blind review eval, Opus caught what Sonnet caught, and Opus at
medium matched Opus at high. The owner judged the extra subscription cost of
Opus small against one fewer model to track.

**Revisit**: if the shared Claude limit runs short, or a larger review eval
separates Opus at medium from Opus at high.

## [2026-12-12] Routing trimmed: the lead builds, one cross-family review

**Decision**: The lead builds a one-task change itself and dispatches
implementers for tasks that run at the same time, need isolation, suit the
other provider better, or the user wants a worker to build; the 20-line lead
limit is gone. The lead's own family builds by default; the lead may give a
task to the other provider for parallelism, independent execution, task
suitability or usage conservation, and does so when the user asks. There is
no lane balancing and no assignment tracking. The even lane split,
tie-breaks, the next-tier retry and Ollama Cloud overflow are retired; a
failed task returns to the lead. A plan is required only for
security-sensitive changes, changes to persistent data or external systems,
or when the user asks for one or for staged work; the lead's family writes it
at xhigh and one session from the other family reviews it. Each material diff
gets one review from the family that did not build it; a security-sensitive
change, or one built by both families or by any other model, gets both.
Gemini 4 Neon only fills a plan or diff review slot when Claude or Codex is
out of quota. Neon never reviews work-task content without the user's
approval. Provider rules override every default and fallback. Applies to
both machine roles. Supersedes the build-split, plan-review and diff-review
parts of the 2026-12-11 and 2026-12-12 entries above.

**Why**: The owner chose a shorter rule set with less dispatch overhead after
an Astra review of the draft. In the review eval (11 known defects, one
repository) GPT-6.3 Astra at high caught 8 alone, by Astra's reading of the
results, and the cross-family pair caught all 11. One reviewer from the other
family keeps that pair, with the builder's tests and the lead's check standing
in for the same-family review; the eval did not measure that substitution.

**Revisit**: Frozen until 2027-03-15. Change before then only for a failure
recorded here, such as a defect that reached a commit and a second reviewer
would have caught.

## [2026-12-14] Beads archived and removed in stages

**Decision**: Agents never install or run `bd`, because even its read-only
commands write telemetry and `bd export` migrates a store before exporting.
They report any `.beads/` directory or other Beads data to the user without
using, migrating, or deleting it. Beads data is archived privately outside
every repository, restore-tested, and only then removed, one approved stage at
a time on each machine. Old backlogs are closed and not imported into `tk`. The
public-safety scanner still treats an ignored `.beads/` as local state.

**Why**: The 2026-12-11 retirement left stores, settings, software and a
"leave it untouched" rule behind, which kept a retired tool alive on disk and in
the instructions.

**Revisit**: Only to recover archived history; restore it from the archive
rather than reinstalling Beads.

## [2026-12-15] Shared memory is two plain files

**Decision**: Every harness reads `~/.agents/MEMORY.md` for the machine and the
project's committed `.docs/ai/MEMORY.md`, each at most 20 facts and 5,000
bytes. The lead keeps them current as a best effort under a rule in the shared
instructions, with no hooks, loader or rollout tooling. Built-in memory in
Claude Code and Codex stays on.

**Why**: A planned loader with hooks and a journaled rollout grew past 1,000
lines for what instruction files already deliver. The owner compares the shared
files with each harness's own memory before deciding anything further.

**Revisit**: After that comparison, or if agents routinely skip reading or
updating the files.

## [2026-12-15] User-approved routing exception

The owner explicitly approved this change during the freeze. Codex and
Claude Code are the only leads. Prefer direct execution and short recaps.
Keep independent reviews and provider limits, and allow either lead to use
the Gemini CLI or ACP with equivalent evidence. The overlays retired managed
OMP before base removed its shared include. Live installs remain untouched.
Revisit on 2027-03-15 or for a recorded failure.

## [2026-12-16] Delegate for savings before balancing

The previous family preference left cross-family implementation uneven.
The owner approved an exception to the freeze. Use a rough 2:1 lead-context
threshold for optional Light work, then split equally suitable delegated
implementation within each batch. Keep no usage ledger. Work Macs use
Copilot CLI for dispatched Claude roles with per-task approval. Revisit on
2027-03-15 or if handoffs cost more than direct work.

## [2026-12-16] Neon stands in for an unavailable family; DeepSeek retired

The owner approved an exception to the freeze. When the other family is out
of usage or still failing after one retry during an outage, Gemini 4 Neon
takes its place in every role, building included, and counts as that family
for reviews and splits. Sign-in, permission and tool failures are still
reported, and work content still needs the user's approval for each task.
This replaces the quota-only review fallback and "Gemini takes no
implementation". The opt-in Ollama Cloud DeepSeek implementer is removed.
Why: work keeps moving through an outage or usage limit while a second vendor
still builds or reviews, and one rule replaces several special cases. Revisit
on 2027-03-15 or if a Neon-built change ships a defect the usual reviewer
would have caught.

## [2026-12-16] Atuin, the fish history picker and the Rex Codex toggle are base config

The owner moved these from the personal overlay so every machine shares
them. Base owns `~/.config/atuin/` with `auto_sync = true` on work Macs too,
by the owner's choice; a work Mac syncs shell history only if it signs in to
Atuin. Revisit if work history must stay off that account.

## [2026-12-17] Scale review depth and separate personal and work dispatch

The owner approved a freeze exception. Work instructions incorrectly offered
a personal-only fallback. Work Macs use Copilot for approved Claude roles.
Personal Macs try included Antigravity Opus capacity before Claude Code and
can reserve the other family for review. The existing peer challenges scope
on large plans and checks delivery against the original request. Small fixes
keep a focused review. Revisit on 2027-03-15 or if routing goes outside the
chosen provider limits or reviews miss a requested outcome.

## [2026-12-22] Separate personal builder choice from Opus route order

The owner approved a freeze exception because balancing could leave all
implementation with the lead and fixed route order could leave subscription
capacity unused. With `opposite-only`, only the other family implements, even
for fixes. Stop if it cannot build. The independent `anthropic` preference
can put Claude Code first. Defaults and work routing stay unchanged.
Revisit on 2027-03-15 or if either preference is bypassed.

## [2026-12-23] Personal Codex dispatch uses `--effort`

The owner approved a freeze exception limited to two items. Personal
`codex exec` instructions pass `--effort` instead of the config override,
which remains only as the fallback for a CLI without the flag. Work
rendering and native agent TOML stay unchanged. The second item, one
isolated `workspace-write` pilot run, passed on a single offline
regression-test task, and a write outside the workspace was denied.
Network-dependent work remains unproven, and there is no standing
authorization to repeat the pilot. The default stays `danger-full-access`.
Revisit on 2027-03-15 or if a dispatch runs at the wrong effort.

## [2026-12-29] Zellij configuration belongs to base

The owner moved Zellij from the personal overlay to base, as with Rex and
tmux, so every machine gets the same configuration. Rex stays the source for
its keys. The configuration clears `HERDR_ENV` and `REX_BLOCK` inside Zellij
because the Herdr and Rex agent hooks would otherwise report the outer pane.
Revisit if the trial ends without adopting Zellij.

## [2026-12-29] Base owns Herdr again

The owner wants Herdr on every Mac, which reverses the 2026-10-01 retirement.
Base owns the Herdr and Herdr Ask configuration, the Herdr Ask installer, the
pull request popup, and the Claude Code and Codex hook scripts. Each overlay
still registers those hooks, because the settings files that call them differ.
The hook scripts are verbatim installer output: after a Herdr upgrade, run
`herdr integration install <agent>` and copy the new script here. OpenCode's
Herdr plugin stays in the work overlay. Mobile hooks stay personal-only.
Revisit if a work Mac cannot install Herdr.

## [2026-12-29] Acceptance review trial on personal Macs

**Decision**: New features, milestones and designs that open in a browser get
3–5 "It's done when" lines from the owner's words before work starts, and one
acceptance review before the owner sees the result. A fresh native agent from
the lead's own family uses the product without seeing code. One-off tasks are
exempt. The owner approved this freeze exception and chose the lead's family.

**Recorded failure**: Two design rounds in one week broke the owner's stated
wants. One asked for a restrained Linear-like look and included an editorial
page. The other ruled out painted effects and got effects that looked drawn on.
Both requests had been relayed by another session, and the diff review does not
look at the product.

**Evidence**: Three replays of those rounds and a later accepted one, using
only the original requests. The Claude reviewer failed both rejected rounds
every time. The Codex reviewer failed one and never flagged the drawn-on
effects. Neither failed the accepted round. Reviews took 2 to 9 minutes. The
wording was tuned on these same rounds, so this is not independent proof.

**Limits**: Claude's reviewer has browser tools only. Codex's has no shell, but
inherits the parent's other tools, including one that runs code, so there the
rule against reading code is partly an instruction. Chrome DevTools is used
because Safari's server saves screenshots to files the reviewer cannot open.

**Revisit**: 2027-01-31 or ten reviews. Keep it if it caught at least two real
misses. Otherwise narrow or remove it.
