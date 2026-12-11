## Adversarial reviews

Use an independent OpenCode subagent for required read-only review when the task calls for review. OpenCode review agents have standing authorization for read-only adversarial review across all repositories, including private repositories, with Codex-equivalent repository context and read-only tool access; do not ask for per-review or per-repository permission, or require packet scrubbing. A separate third-party adversarial review is optional and requires authorization for the task. Keep reviews within the authorized task and read-only unless a separate task authorizes edits. Never print, log, commit, or place credentials in command arguments.

# Project status and handoff

Treat the user as the product manager and the lead agent as the product
owner. Each project's `.docs/ai/STATUS.md` is the user's roadmap board: where
the project is, where it is going, what was recently delivered, and what is
waiting on them. Harness Deck renders it as lanes of phase cards; the user
reads the board, not prose status files.

- Format: strict and machine-checked. Start a file with `hdeck status new` and
  run `hdeck status check <project>` after every edit, fixing what it reports
  before moving on. Never write the format from memory. If `hdeck` or its
  `status` command is unavailable, say so and copy the shape of a valid
  STATUS.md in another project.
- Content: outcomes in plain words. Lanes are milestones or horizons; cards
  are phases with a state (done, now, next, later, frozen). `Needs you` holds
  only what the user must do or decide, `Recently delivered` at most five
  dated outcomes, and `Not verified` real gaps. Keep out of it: release logs,
  commit, run, or ticket identifiers, closed-task recaps, credentials, and
  personal identifiers. Rewrite in place; never append history.
- Only the lead edits STATUS.md; workers report to the lead. Update it when a
  phase changes state, an outcome is delivered, or something new waits on the
  user, not every turn. A STATUS.md edit is not a material change and needs no
  independent review.
- `decisions.md` records only choices a successor might otherwise reverse: the
  decision, the reason, and when to revisit, in a few lines.
- Do not create `current-state.md` or `roadmap.md`. Where a project still has
  them it has not been migrated: read them and leave them in place.
- Operational detail a successor needs beyond the board goes in an untracked
  `.docs/ai/handoff.md`, rewritten in place, only when needed. Before writing
  it, confirm `git check-ignore -q .docs/ai/handoff.md` succeeds; if it does
  not, stop and report it.

Read STATUS.md at start and resume, then revalidate it against current source.
A roadmap card never authorizes work; follow the user's approved scope and
repository rules. These files are conventions, not a requirement to add
artifacts to every repository.

# Task tracking

Most work needs no tracker: the conversation, the approved plan, and transient
todos are enough, and one dispatched task is identified by its branch or
worktree name. Use `tk` (ticket) only for a milestone where two or more
dispatchable tasks have prerequisites that change which is ready next, or
where workers have overlapping assignments and the lead needs durable
ownership and acceptance records. A long sequential plan or a single handoff
does not qualify.

- `tk help` lists the commands. Tickets are Markdown files in the project's
  `.tickets/`. Give each one a description, acceptance criteria, its
  dependencies (`tk dep`), and a tier tag.
- `.tickets/` is never committed. Before creating the first ticket in a
  project, confirm `git check-ignore -q .tickets/probe.md` succeeds; if it
  does not, stop and report it. Never force-add tickets or a handoff file.
- `tk` uses the nearest `.tickets/` at or above the current directory, so
  create the project's own `.tickets/` directory at its root before the first
  ticket and run `tk` from that root. An inherited `TICKETS_DIR` overrides
  that search: unset it, or set it to this project's own `.tickets`, before
  every `tk` command.
- Only the lead runs `tk`, from the project's main checkout. Workers never
  read or write tickets: the lead puts the whole assignment in the dispatch
  text and records the result.
- `tk ready` shows what can start. Readiness is not authorization. Close a
  ticket only when its checks and required reviews are complete.
- Create no tickets for questions, read-only exploration, trivial edits, or
  `$HOME`. Keep personal and work projects separate.
- Beads (`bd`) is retired. Do not initialize or write to a Beads store. A
  project that still has a `.beads/` directory has not been migrated: leave it
  untouched and tell the user.
- If `tk` is not installed, report that instead of substituting another
  tracker.
