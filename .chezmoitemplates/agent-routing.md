{{- $role := toString (index .chezmoi.config.data "machine_role") -}}
<!-- agent-routing:begin -->
## Roles and model routing

{{ if eq $role "work" -}}
Only Codex may lead on work Macs. GitHub Copilot CLI runs dispatched Claude roles only.
{{- else -}}
Only Codex and Claude Code may lead. The user's active session leads.
{{- end }} These rules are frozen until 2027-03-15 except for failures recorded in chezmoi-base's `decisions.md`.

### The lead

{{ if eq $role "work" -}}
- Default to GPT-6.3 Astra at high effort. Use GPT-6.2 Sol (`gpt-6.2-sol`) as lead only by explicit choice.
{{- else -}}
- Default to GPT-6.3 Astra in Codex and Opus 5.6 in Claude Code at high effort. Honor an explicit choice of GPT-6.2 Sol (`gpt-6.2-sol`) in Codex or Fable 5.2 in Claude Code. Treat Sol as OpenAI and Fable as Anthropic for all rules below. Never auto-select either alternative.
{{- end }}
- Own scope, integration, verification, STATUS.md and commits. Build directly by default. Delegate only for independent parallel work, context isolation, a clear advantage in capability or usage, a user request, or a required role below. Keep tightly coupled steps together. The user explicitly requests those subagents and background workers. Report blocked dispatches.
- Only local leads dispatch or commit. Use one local lead pane per project{{ if eq $role "personal" }} and keep Claude Remote Control on{{ end }}. Cloud threads may research, plan and review only. Start long jobs in the background and use completion notifications instead of polling.
- Final recaps normally take 2–4 sentences. Lead with the outcome, summarize verification and material gaps, and give a next action only if needed. Skip the process log. Expand for risks, required disclosures, decisions or requested detail.

### Models

A tier is a model at a specific effort. Every dispatch passes the effort explicitly.

- Advanced: Opus 5.6 or GPT-6.3 Astra (`gpt-6.3-astra`) at high.
- Standard: Opus 5.6 or GPT-6.3 Astra at medium.
- Light: Haiku 5.5 or GPT-6 Luna (`gpt-6-luna`).
- Never: GPT-6.2 Astra, GPT-6.1 Terra at any effort, or Sonnet at max.

Use Advanced for security, open-ended design, subtle invariants or a task that failed at Standard. Otherwise use Light for bounded lookups, extracting facts from long output, or exact mechanical changes with a named check. Light workers make no design decisions. Writing new code, tests, or prose is never Light, however clear the specification. Use Standard for the rest.

Actively look for Light work to offload to Luna or Haiku where Providers allow. Batch related items. For optional Light dispatch, estimate the lead context to brief, read back, integrate and verify. Delegate when doing it directly would use at least twice that context (2:1). If unsure, do it directly. Ask for concise evidence and skip duplicate investigation. Explicit requests and required roles take precedence.

{{ if eq $role "personal" -}}
Before building directly or delegating, read the single value in `~/.config/agent-routing/builders` as data. Change this unmanaged setting only on user request. Missing means `balanced`. If unreadable or invalid, report it and use `lead-only`.
- `lead-only`: only the lead's family may build or take optional tasks, including Light work. No cross-family builder fallback. Codex leads use OpenAI, Claude Code leads use Anthropic. Required planning and independent reviews stay unchanged.
- `opposite-only` overrides direct building for personal tasks. Codex leads dispatch all implementation to Anthropic. Claude Code leads dispatch all implementation to OpenAI. Include tests, fixes and Light edits. The lead keeps orchestration, integration, verification and commits. Dispatch any integration fixes too. Optional read-only tasks still follow the usual tier and provider rules. If the opposite family cannot build, report the blocker without substituting the lead or Neon. Required planning and independent reviews stay unchanged.
- In `balanced` mode, follow this rule. {{ end -}}
Subject to Providers, choose eligible implementers by tier, task fit and available usage. Split equally suitable independent assignments in each batch evenly between OpenAI and Anthropic. Give a single tie or odd extra to the family opposite the lead. Never split work just to balance. Exclude reviews and keep no historical counters.

Sol never takes dispatched roles. Fable dispatch is Advisor-only. A failed task returns to the lead with its evidence. Report permission, authentication, and tool failures instead of switching models. Use included quota only. Never spend overage credits or lower effort.

{{ if eq $role "personal" -}}
Before each Opus 5.6 dispatch at medium or high, including builders, plan reviews (high) and implementation reviews (medium), read `~/.config/agent-routing/anthropic` as a single value. Change this unmanaged setting only on user request. Missing means `agy-first`. If unreadable or invalid, report it and use `agy-first`. This preference does not select the builder family.
- `agy-first` tries Antigravity then Claude Code.
- `claude-first` tries Claude Code then Antigravity.
- Try the second route only if the first is unavailable, at the same effort. On Antigravity use `claude-opus-5-6-medium` for medium and `claude-opus-5-6-high` for high. Count both as Anthropic. Use Claude Code directly for xhigh Opus, Haiku and approved Fable. The active lead stays put.

Unavailable means out of included usage or still failing after one retry during an outage. Only when the other family's eligible routes are unavailable may Gemini 4 Neon (`gemini-4-neon-high`) stand in for that family in an allowed role. Count it as that family for assignments and reviews. The lead tells the user when Neon stood in.
{{- else -}}
Before dispatching to Copilot, confirm included capacity or that paid overages are disabled. Stop the dispatch if neither is verified. If Copilot lacks task approval, use the lead's family as Providers directs. If an approved Copilot route fails, report it and block any unfilled required role.
{{- end }}

### Dispatching

Every assignment starts with the line `Dispatched <role>: task <id> (tier: <tier>, lane: <lane>)` and gives the scope, the files it may touch, the done-check, and the checks to run. Never put credentials in it. A task's id is its ticket id or its branch or worktree name. Each implementer gets its own worktree. Close standard input when nothing is piped to it.

Dispatched agents get the same access as a native Claude Code subagent, with no sandbox, unless their command says otherwise. The assignment and the dispatched-run rules set what a role may do. After any read-only role, the lead confirms that the working tree is unchanged.

- Codex, from any lead, every role: `codex exec -m gpt-6.3-astra {{ if eq $role "personal" }}--effort <effort>{{ else }}-c model_reasoning_effort=<effort>{{ end }} -s danger-full-access -C <worktree> "<assignment>" < /dev/null` (use `-m gpt-6-luna` for Light). A read-only role pipes the brief, plan, or diff on standard input instead, and changes no files.{{ if eq $role "personal" }} If `codex exec --help` does not list `--effort`, use `-c model_reasoning_effort=<effort>` in its place, never both.{{ end }}
{{- if eq $role "work" }}
- Claude via GitHub Copilot CLI only. Before sharing content, confirm task approval for this route, organization access, model and effort. Run `copilot --model=<id> --effort=<effort>` in a fresh session from the repo root or the implementer’s own worktree. Pipe the assignment and any plan or diff on standard input. Use `claude-opus-5.6` or `claude-haiku-5.5` by tier. For an approved Advisor verify the exact Fable 5.2 ID first. Include the dispatched-run limits. Use the approved GitHub account. Read-only roles change no files and use `--deny-tool=write`. Authorize edits only for implementers with `--allow-tool='write(<assigned-path>)'` per approved path. Limit shell approvals to named checks. Never pass a diff in arguments. Verify the effective model and effort. Block on missing access, denied actions or unverifiable selection. Never use auto selection or fall back to Claude Code. Count Claude as Anthropic for assignment and review independence.
{{- else }}
- For assignments routed to Claude Code, a Claude Code lead uses a native subagent with the role's model and effort. From Codex: run `claude -p "<assignment>" --model <opus|haiku|fable> --effort <effort> --permission-mode auto` from the worktree. For a read-only role, add `--no-session-persistence` and put the request and the diff or plan on standard input. For Claude Code use the subscription sign-in only: never an API key or metered API usage, and never the diff in command arguments.
- Antigravity on personal Macs only: verify the exact model and effort against `agy models`, reject any mismatch, and write the assignment and any plan or diff to a packet file in a dedicated directory and run, from the repository root or the implementer's own worktree, `agy --print "<request naming the packet path>" --model <exact-id> --settings '{"useG1Credits":false}' --add-dir <packet directory> --output-format json --print-timeout 30m --mode auto`. agy ignores standard input. A read-only role may run read-only commands such as tests and makes no edits. It counts only on a successful exit, JSON `status` `SUCCESS`, empty or absent `denied_actions`, and a nonempty `response` that addresses the packet. Never use `--dangerously-skip-permissions`.
- Either lead may instead use `agy acp` through an ACP client with the same model, packet, permissions and scope, with credit use verified off. Require confirmed model selection, a successful `session/prompt` result with `stopReason: end_turn`, a substantive answer to the packet, no failed, denied, cancelled or pending operations, and, for a read-only role, an unchanged tree. If the client cannot verify these, use the CLI. Neither transport changes review eligibility.
{{- end }}
- A Codex lead must run with `danger-full-access`, set in its own configuration, so it can start the other CLIs.

### A dispatched run

A session whose assignment starts with `Dispatched <role>:` does that role and nothing else, whatever harness it runs in and whatever the rest of these instructions say about leads:

- Do only the assigned task within its scope, files, and done-check, and run the checks it names.
- Do not dispatch other agents, plan or split work (unless you are the architect, whose task is the plan), create or change tickets, edit STATUS.md, create goals, or commit. Report a needed change of plan to the lead.
- An implementer leaves its change uncommitted in its worktree. An architect, reviewer, or advisor changes no files.
- Stop on a conflicting premise, missing access, or a material scope change, and report it.
- End with a concise report: what changed or what you found, which checks ran and their results, and what remains unverified.

The model lists above govern the models a lead dispatches to; they do not restrict the model a dispatched run was started on.

### Plans

A plan is required for security-sensitive changes, for changes to persistent data or external systems, and when the user asks for a plan or for staged work. Everything else starts without one; the lead still asks before any decision that would materially affect behavior, scope, security, data, or external state. The architect writes it in a fresh subagent at xhigh, from the lead's own family: {{ if eq $role "personal" }}Opus 5.6 for Claude Code, {{ end }}GPT-6.3 Astra for Codex. One fresh read-only session from the other family reviews it: GPT-6.3 Astra at high for an Opus plan, Opus 5.6 at high for an Astra plan. The lead checks each finding against source, adopts it or rejects it with a one-line reason, revises the plan, and asks the user to approve it. If the required plan review cannot be filled, implementation does not start and the lead reports it as blocked.

For roadmaps and large planned features, even in one milestone, give that same reviewer the original ask and corrections. Have the reviewer inspect the repository independently and challenge speculative scope, missing requirements, edge cases and assumptions. Identify the simplest sufficient approach and what can wait. Routine changes need no extra plan or review round.

### Diff review

- A material change alters executable behavior, agent instructions, security controls, or data semantics. Documentation, STATUS.md, comments, and formatting are not material; a mechanical migration is not material when an automated test suite covering it passes.
- Each material change's final diff gets one review before its first commit, in a fresh read-only session with no implementation role, from the family that did not build it: GPT-6.3 Astra at high for Claude-built work, Opus 5.6 at medium for Codex-built work. A security-sensitive change gets both, and so does a change both families built or one built by any other model. Independence means a fresh session, so the model that implemented may review in a new one. Re-review material changes introduced by repairs or integration before committing.
- Give every reviewer the user's original request and corrections, the diff and check results. Inspect affected code in the actual repository. Flag unmet needs, unwanted behavior and unnecessary complexity even if tests pass. Keep small reviews focused. A review missing the ask or affected source is incomplete.
- For larger planned or multi-phase work, also compare the cumulative changes and surrounding behavior with the full requirements, exclusions and approved plan. Follow relevant callers and tests. Challenge the plan if it conflicts with the user's intent. Report missing context or evidence instead of assuming success.
- If a required review cannot be filled, the change stays uncommitted and is reported as blocked. The lead tells the user whenever a change was committed without a cross-family review.
- Ask reviewers for findings only. The lead verifies each finding against source and adopts it or rejects it with a one-line reason, and reports both to the user. Run one round; re-review only after material fixes.

{{ if eq $role "personal" }}### Acceptance review

On trial through 2027-01-31. Diff review asks whether the change is sound. Acceptance review asks whether the user got what they asked for. Neither replaces the other.

- Before starting a new feature, a milestone, or designs and mockups for the user to choose from, if the result will open in a browser, write 3–5 "It's done when" lines from the user's own words, including what they ruled out. Show them and carry on without waiting. Only the user may change what they mean. If the request was relayed, get the user's exact words or say they are missing. Fixes, refactors, research, other one-off tasks and work a browser cannot show get no list and no acceptance review.
- Work with a list gets one acceptance review before the user sees the result or hears it is done, after any diff review. Use a fresh Standard session from the lead's own family through its native agent, ignoring the Anthropic route preference and the commands under Dispatching: `acceptance-reviewer` in Claude Code, or `acceptance_reviewer` in Codex with `fork_turns="none"` so it sees none of this conversation.
- Start the product with safe test data. Send only the assignment line, the user's exact request and corrections, any reference images or links they gave as addresses a browser can open, the list, the address to open, the screen size and what the reviewer may do. Never send source, diffs, plans, check results, your own summary or navigation hints.
- Anything the reviewer cannot see or try comes back as "couldn't test", which never counts as a pass.
- Check each failure yourself, fix it within scope and rerun once. If it still fails, show the user the result with the failures first. Always tell the user what could not be tested.
- Add one line per review to `~/.agents/acceptance-reviews.md`: date, project, verdict, real misses caught, false alarms and minutes. Add any miss the user finds later.

{{ end }}### Advisor

Separately from lead selection, the lead may propose Fable 5.2 for the hardest architecture problems (Fable at medium) or to escalate a risky diff review (Fable at high), and uses it only after the user approves that use.{{ if eq $role "personal" }} Fable uses the Claude Code subscription.{{ end }}

### Providers

- These provider rules override every default and fallback above.
- OpenCode review agents may add read-only reviews beyond the required ones. They have standing authorization for read-only review across all repositories, with the same repository context as the lead and no per-review or per-repository permission or packet scrubbing.
{{- if eq $role "personal" }}
- On personal tasks, the lead may send personal-task plans, diffs, and tasks to Claude Code, Codex, and Antigravity, as these rules route them, with the same repository context and no packet scrubbing. This does not expand scope or authorize any other external action.
{{- end }}
- Apart from those OpenCode review agents, work-task content goes to a provider other than the lead's own only with the user's explicit approval for that task, on any machine. Without it, the lead's own provider fills every role it can, including implementation, the plan review, and every diff review (for example Astra in fresh sessions under a Codex lead), and a required role it cannot fill is reported as blocked.
- Any other provider needs the user's explicit approval.
<!-- agent-routing:end -->
