# Current State

**Branch:** `main`
**Updated:** 2026-11-27

## Active work

Both profiles now limit source routing to GPT-6.2 Sol, GPT-6.2 Astra,
GPT-6.1 Terra (the `worker` role, and personal Small beads Claude Code
dispatches with `codex exec`), and GPT-6 Luna. Sol leads direct Codex use and handles bounded recovery after
Astra. Astra owns hard implementation and independent review in separate
sessions. Since 2026-12-07 (source only, not yet pushed or applied), `worker`
runs GPT-6.1 Terra, Luna is the explorer and the `worker_light` role for
purely mechanical tasks, and personal
Codex runs dispatched by Claude Code work one bead and plan nothing. Review and activation evidence for this
source change belongs to `chezmoi-base-ndl`.

Gemini routing through Antigravity (`agy`) is tracked in `chezmoi-base-2rn`,
with the personal instructions and review skill in `chezmoi-personal-2xq`.
Since 2026-12-07, on personal tasks every plan gets a fresh GPT-6.2 Sol
review and a Neon plan review (small, clear changes that need no plan skip
both), and the Hydrogen diff review is optional, required only for
security-sensitive diffs; the Codex and Claude Code reviews stay required on
every material diff. `agy` may also take bounded implementation in an isolated
checkout. The personal Codex instructions with the
Antigravity model table were applied and verified from `c25139d`.

The previous Claude Code routing rollout is tracked in `chezmoi-base-c77`,
with personal instruction and skill alignment in `chezmoi-personal-3f9`.
That rollout added the focused Claude Code review for material personal
changes and reserved Claude Pro capacity for required reviews. The issues
retain the source, review, and activation receipts.

The previous review-policy rollout is tracked in `chezmoi-base-bac`, with personal
skill and instruction changes in `chezmoi-personal-nrf`. It established native
Terra review and optional read-only Antigravity (`agy`) review for personal
tasks, and preserved the work third-party approval boundary.
Reviewed source commits and the owner-approved personal activation are verified
against rendered instructions and the skill ownership record. See the issues
for evidence. Future live operations need fresh exact-command approval;
work-machine activation remains unverified.

The prior Sol / Terra 6.1 / Luna routing change is tracked in `chezmoi-base-lgp`;
the Sol recovery clarification is tracked in `chezmoi-base-3g0`.
Base owns the shared instructions and native agent
definitions. `worker_hard` avoids the retired Terra filename still removed by
both overlays. Under the prior routing, the lead could assign `worker_sol`
after Terra's bounded attempt and focused repair or reasoning retry left the
task unresolved, or when the owner explicitly requested Sol implementation.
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
