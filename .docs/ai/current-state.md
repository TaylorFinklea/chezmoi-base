# Current State

**Branch:** `main`
**Updated:** 2026-11-16

## Active work

Review-policy simplification is tracked in `chezmoi-base-bac`, with personal
skill and instruction changes in `chezmoi-personal-nrf`. Independent native
reviewer subagents satisfy the required review. Personal Antigravity (`agy`)
review is optional, read-only, and nonblocking; work retains its third-party
approval boundary. Earlier provider-specific review mandates are superseded.
Reviewed source commits and the owner-approved personal activation are verified
against rendered instructions and the skill ownership record. See the issues
for evidence. Future live operations need fresh exact-command approval;
work-machine activation remains unverified.

The Sol / Terra 6.1 / Luna routing change is tracked in `chezmoi-base-lgp`;
the Sol recovery clarification is tracked in `chezmoi-base-3g0`.
Base owns the shared instructions and native agent
definitions. `worker_hard` avoids the retired Terra filename still removed by
both overlays. The lead may assign `worker_sol` when Terra's documented
bounded attempt and focused repair or reasoning retry leave the task
unresolved, as well as when the owner explicitly requests Sol implementation.
Verification and review evidence, source commit receipts, and the activation
handoffs belong to those issues. After the owner reported personal activation
complete, read-only verification confirmed the installed instructions and all
three changed agent definitions match reviewed source commit `923bbd1`.
The recovery clarification is included in the verified 2026-11-16 personal
activation.
Work-machine activation and runtime remain unverified.

[BEADS-DEFAULT](roadmap.md#now) uses separate per-project personal/work stores.
Codex review-policy source verification is tracked in `chezmoi-base-i2b` and
`chezmoi-personal-in6`. Current activation and publication receipts, remaining
scope decisions, and rollout status live in `chezmoi-base-8s0`.

**Resume:** Read the rollout issue before another live operation; prior
exact-target apply approval is consumed when that operation finishes.
Revalidate current sources and live targets before any newly authorized
rollout. Work activation and runtime must be verified on that machine,
never by applying its overlay to personal HOME.

## Blockers

- Work-machine runtime cannot be qualified by local source checks.

## Evidence and limits

- Separate temporary project stores passed creation, dependency, claim,
  close/reopen, persistence, and cross-store visibility checks. Both profile
  preflights and rendered ownership checks passed with isolated configuration;
  the compose suite, public-safety scanner, and 53 scanner tests passed.
- Reviewed base and work commits were pushed and verified at `origin/main`;
  the personal repository was not pushed. The authorized three-target
  personal apply succeeded; live Codex, OpenCode, and HOME instructions matched
  their reviewed sources. The personal merge preserved unrelated live policy.
- Initial isolated fixtures had no Git remotes. A real base-project init showed
  that Beads 1.2.2 infers a Dolt remote from Git origin even with `--sandbox`.
  No task data was pushed. The inferred remote was removed, local-only mode and
  contributor role were verified, and this project's embedded store was kept
  outside public Git. No hooks or archives were installed or imported.
- The corrected recipe passed a fake-origin regression, local embedded-store
  and contributor-role checks, policy parity, shell syntax, and diff hygiene.
  The compose suite and 53 public-safety tests passed; the public scanner passed
  on a source snapshot excluding the ignored local task database.
- A subsequent authorized apply stopped at the scanner before changing either
  target: the live checkout's ignored local Beads database was being scanned.
  Scanner integration must preserve checks on every tracked or staged file;
  current resolution and rollout evidence belong to the issue above.

Keep this file as a compact entry point and handoff. The roadmap retains project
direction and milestone references; Beads owns actionable tasks. Native Goals
retain the approved thread outcome and lifecycle.
