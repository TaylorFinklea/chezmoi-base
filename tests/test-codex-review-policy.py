import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "dot_codex" / "AGENTS.md.tmpl"
AGENTS = ROOT / "dot_codex" / "agents"


class CodexReviewPolicyTests(unittest.TestCase):
    def render(self, role):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "chezmoi.toml"
            config.write_text(f'[data]\nmachine_role = "{role}"\n')
            result = subprocess.run(
                ["chezmoi", "--config", str(config), "execute-template", "--file", str(TEMPLATE)],
                check=True,
                capture_output=True,
                text=True,
            )
        return result.stdout

    def test_both_profiles_route_hard_work_and_reviews_to_astra(self):
        for role in ("personal", "work"):
            with self.subTest(role=role):
                rendered = self.render(role)
                self.assertIn(
                    "Use only GPT-6.2 Sol (`gpt-6.2-sol`), GPT-6.2 Astra (`gpt-6.2-astra`), "
                    "GPT-6.1 Terra (`gpt-6.1-terra`), and GPT-6 Luna (`gpt-6-luna`) for Codex-side model routing.",
                    rendered,
                )
                self.assertIn("When Codex is used directly, prefer GPT-6.2 Sol as the lead for orchestration and planning", rendered)
                self.assertIn("an explicitly selected lead from Sol, Astra, or Luna", rendered)
                self.assertNotIn("worker_terra", rendered)
                if role == "personal":
                    self.assertIn("Claude Code dispatch: bead <id>", rendered)
                    self.assertIn("In that run, Codex is a worker, not a lead", rendered)
                    self.assertIn("Do not plan, create, split, close, or re-scope tasks or tickets", rendered)
                    self.assertIn("Leave the change uncommitted in the worktree", rendered)
                    self.assertIn("If Claude Code is rate-limited, finish the bead and wait for its review", rendered)
                    self.assertIn("It does not restrict the model Claude Code started the run on", rendered)
                    self.assertIn("For bounded personal implementation in an isolated checkout, Claude Code is the usual choice when suitable", rendered)
                    self.assertIn("Where the spawn tool supports model selection", rendered)
                    self.assertIn('native implementation subagent with `agent_type: "default"`, `model: "gpt-6.2-sol"`, and `fork_turns: "none"`', rendered)
                    self.assertIn("from the start when it is a good fit or helps preserve Claude capacity for required review", rendered)
                    self.assertIn("This GPT-6.2 Sol subagent may also take bounded complex tasks only when a fresh independent read-only Claude Code review using `opus` is available", rendered)
                    self.assertIn("Require that review before commit or completion", rendered)
                    self.assertIn("except bounded complex tasks assigned to the GPT-6.2 Sol subagent or an agy worker using Claude Opus 5.5 with the required Claude Code Opus review", rendered)
                    self.assertIn("Include the task scope, constraints, and checks in the assignment and keep the subagent's work within that scope", rendered)
                else:
                    self.assertNotIn("native implementation subagent with", rendered)
                    self.assertNotIn("Claude Code dispatch", rendered)
                    self.assertIn("a failed bounded `worker` attempt also routes there", rendered)
                    self.assertIn("Do not require a `worker` failure before using Astra", rendered)
                self.assertIn("Use Luna for exploration and, through `worker_light`, for purely mechanical tasks", rendered)
                self.assertIn("where a named test or lint check proves the task done. A failed `worker_light` attempt retries on `worker`.", rendered)
                self.assertIn("Other routine and small implementation goes to `worker`, GPT-6.1 Terra.", rendered)
                self.assertNotIn("Use Luna for exploration and routine implementation", rendered)
                self.assertIn("Assign hard or ambiguous implementation directly to GPT-6.2 Astra with `worker_hard`", rendered)
                self.assertIn("Astra's documented, bounded attempt and focused repair or reasoning retry leave the task unresolved", rendered)
                self.assertIn("whether or not Astra produced a patch", rendered)
                self.assertIn("the lead, who may assign `worker_sol`", rendered)
                self.assertIn("If Sol recovery is unsuccessful, return the remaining blocker to the lead and end the model escalation.", rendered)
                self.assertIn("without another user request", rendered)
                self.assertIn("The user may also explicitly request Sol implementation", rendered)
                self.assertIn("Do not route permission, authentication, or tool blockers to another model", rendered)
                self.assertIn("independent read-only GPT-6.2 Astra review through the `reviewer` role", rendered)
                if role == "personal":
                    self.assertIn("required Codex subagent review satisfies the mandatory Codex review requirement", rendered)
                else:
                    self.assertIn("This required Codex subagent review satisfies the independent-review requirement.", rendered)
                self.assertIn("When Astra implemented the change, start a fresh, separate read-only reviewer agent session", rendered)
                self.assertIn("never use the implementing agent to review its own work", rendered)
                if role == "work":
                    self.assertIn("must not block completion after the required Codex review and checks pass", rendered)
                self.assertIn("OpenCode review agents have Codex-equivalent repository context and read-only tool access across all repositories", rendered)
                self.assertIn("do not ask for per-review or per-repository permission or require packet scrubbing", rendered)
                self.assertNotIn("ollama", rendered.lower())
                self.assertNotIn("`worker_sol` is for implementation only when the user explicitly requests it", rendered)

    def test_gemini_review_is_required_and_authorization_is_profile_scoped(self):
        personal = self.render("personal")
        work = self.render("work")
        self.assertIn("Antigravity (agy) has standing authorization on personal tasks", personal)
        self.assertIn("same repository context as Codex and Claude Code and no packet scrubbing", personal)
        self.assertIn("read-only review of personal-task content, and a bounded agy worker in an isolated checkout", personal)
        self.assertIn("Work-task content requires explicit approval before using Claude Code or agy as a reviewer or worker, or any third-party reviewer other than OpenCode, regardless of machine role", personal)
        self.assertIn("Every personal-task plan also requires two independent read-only plan reviews before implementation: GPT-6.2 Sol (`gpt-6.2-sol`) in a fresh session separate from the lead, and a Gemini plan review through Antigravity (agy) by `gemini-4-neon-high`. Small, clear changes that need no plan skip both.", personal)
        self.assertNotIn("Material or ambiguous personal-task work", personal)
        self.assertNotIn("Gemini plan review", work)
        self.assertNotIn("plan reviews before implementation", work)
        self.assertNotIn("in a fresh session separate from the lead", work)
        self.assertIn("A `gemini-4-hydrogen-high` diff review through agy is optional before commit, and required only when the diff touches auth, secrets or credentials, release or deploy workflows, or other security-sensitive code", personal)
        self.assertIn("the Codex and Claude Code reviews are required on every material diff", personal)
        self.assertNotIn("`gemini-4-hydrogen-high` reviews the diff", personal)
        self.assertNotIn("Required diff review", personal)
        self.assertIn('agy --print "<review request naming the packet path>" --model <model> --add-dir <packet directory> --output-format json --print-timeout 10m --sandbox --mode plan', personal)
        self.assertIn("agy does not read the prompt from standard input", personal)
        self.assertIn("substitute a lower effort tier or another model", personal)
        self.assertIn("are not an enforcement boundary; confirm the working tree is unchanged afterward", personal)
        self.assertIn("`denied_actions` is empty or absent, and the nonempty `response` addresses the packet's content", personal)
        self.assertIn("or use `--mode accept-edits`, `--mode auto`, or `--dangerously-skip-permissions` for a review", personal)
        self.assertIn("Do not put the diff or credentials in command arguments", personal)
        self.assertIn("a denied packet read, missing access, an authentication or quota error", personal)
        self.assertIn("leaves a required Gemini review pending, and the change cannot be committed or reported complete", personal)
        self.assertIn("If agy handled implementation, any Gemini review of it is a separate fresh agy session without an implementation role", personal)
        self.assertNotIn("the Gemini review is a separate fresh agy session", personal)
        self.assertIn("Run it in a fresh read-only session with the packet and command above.", personal)
        self.assertIn("Completion depends on the required reviews. Run the required Codex review, Claude Code CLI review, and Gemini reviews in their own sessions at the required stages", personal)
        for stale in ("may optionally use agy", "This review is never required", "must not block completion after the required Codex and Claude reviews"):
            self.assertNotIn(stale, personal)
        self.assertIn("Other providers still require explicit approval", personal)
        self.assertIn("Personal-task material changes also require an independent read-only Claude Code review", personal)
        self.assertIn("standing authorization to send the task diff and relevant context", personal)
        self.assertIn("pipe the diff and a focused review request to one fresh session", personal)
        self.assertIn('claude --safe-mode --model sonnet --permission-mode plan --tools "Read,Grep,Glob" --no-session-persistence -p', personal)
        self.assertIn("Do not put the diff in command arguments", personal)
        self.assertIn("switch to metered API usage", personal)
        self.assertIn("Prefer one focused review to preserve Claude usage", personal)
        self.assertIn("Retry or review repairs only when needed to complete the required review", personal)
        self.assertIn("unavailable, unauthenticated, out of quota", personal)
        self.assertIn("required review remains pending", personal)
        self.assertIn("For bounded personal implementation in an isolated checkout, Claude Code is the usual choice when suitable", personal)
        self.assertNotIn("Claude Pro", personal)
        self.assertNotIn("Pro usage", personal)
        self.assertIn("separate fresh session without an implementation role", personal)
        self.assertNotIn("Claude Code", work)
        self.assertIn("third-party adversarial review is optional only when explicitly authorized for the task", work)
        self.assertIn("This required Codex subagent review satisfies the independent-review requirement.", work)
        self.assertNotIn("Claude Code", work)
        self.assertIn("Any third-party reviewer other than OpenCode requires explicit approval.", work)
        self.assertIn("must not block completion after the required Codex review and checks pass", work)
        for term in ("agy", "antigravity", "gemini", "neon", "hydrogen", "accept-edits", "--print", "--add-dir", "dangerously-skip-permissions"):
            self.assertNotIn(term, work.lower())
        self.assertNotIn("{{", personal)
        self.assertNotIn("{{", work)

    def test_agy_worker_is_personal_only_bounded_and_never_auto_approved(self):
        personal = self.render("personal")
        self.assertIn("Antigravity (agy) may also take bounded personal implementation in an isolated checkout", personal)
        self.assertIn("The same standing Antigravity authorization for personal tasks applies to each model below", personal)
        self.assertIn("| Gemini 4 Hydrogen | `gemini-4-hydrogen-high` | Small, well-scoped tasks only | Optional diff review; required for security-sensitive diffs |", personal)
        self.assertIn("| Gemini 4 Neon | `gemini-4-neon-high` | None; plan review only | Required plan review on every plan |", personal)
        self.assertIn("| Claude Sonnet 5.5 | `claude-sonnet-5-5-high` | Alternative for well-scoped fixes and small features | Supplementary focused peer review |", personal)
        self.assertIn("| Claude Opus 5.5 | `claude-opus-5-5-high` | Alternative for bounded complex tasks | Supplementary review needing deeper judgment |", personal)
        self.assertIn("A bounded complex agy worker using Claude Opus 5.5 requires a fresh independent read-only Claude Code CLI review using `opus` before commit or completion. Confirm that review is available before assigning the worker", personal)
        self.assertIn("Gemini 4 Neon does plan review only, never implementation", personal)
        self.assertNotIn("agy worker using Gemini 4 Neon", personal)
        self.assertIn('agy --print "<assignment>" --model <model> --output-format json --print-timeout 20m --sandbox --mode accept-edits', personal)
        self.assertIn("Never use `--dangerously-skip-permissions` or `--mode auto`", personal)
        self.assertIn("use file read and edit tools only, and the lead runs builds and tests", personal)
        self.assertIn("The one exception is a specific check command the lead allows with a session-only `--settings` permission rule", personal)
        self.assertIn("Treat an empty response or any `denied_actions` as a failed attempt", personal)

    def test_claude_model_routing_is_personal_only_and_uses_aliases(self):
        personal = self.render("personal")
        work = self.render("work")
        self.assertIn("pick the model with CLI aliases", personal)
        self.assertIn("Use `sonnet` by default for bounded implementation and for required read-only reviews", personal)
        self.assertIn("Reserve `opus` for complex or high-impact work and for reviews that need deeper judgment", personal)
        self.assertIn("Use `haiku` for narrow, low-risk, or mechanical tasks with clear acceptance checks", personal)
        self.assertIn("Haiku cannot satisfy the required Claude review gate", personal)
        self.assertIn("claude --safe-mode --model sonnet --permission-mode plan", personal)
        self.assertIn("Use `--model opus` in place of `--model sonnet`", personal)
        self.assertIn("Never use Haiku for this review", personal)
        self.assertNotIn("--model haiku", personal)
        for term in ("--model", "sonnet", "opus", "haiku", "cli aliases"):
            self.assertNotIn(term, work.lower())

    def test_opencode_review_guidance_has_no_ollama_policy(self):
        opencode = (ROOT / "dot_config" / "opencode" / "AGENTS.md").read_text().lower()
        self.assertNotIn("ollama", opencode)
        self.assertIn("independent opencode subagent", opencode)
        self.assertIn("third-party adversarial review is optional", opencode)
        self.assertIn("standing authorization for read-only adversarial review across all repositories", opencode)
        self.assertIn("do not ask for per-review or per-repository permission, or require packet scrubbing", opencode)

    def test_native_roles_use_only_the_supported_models(self):
        models = {
            path.stem: tomllib.loads(path.read_text())["model"]
            for path in AGENTS.glob("*.toml")
        }
        self.assertEqual(models, {
            "explorer": "gpt-6-luna",
            "planner": "gpt-6.2-sol",
            "reviewer": "gpt-6.2-astra",
            "worker": "gpt-6.1-terra",
            "worker_hard": "gpt-6.2-astra",
            "worker_light": "gpt-6-luna",
            "worker_sol": "gpt-6.2-sol",
        })

    def test_worker_runs_terra_and_explorer_stays_luna(self):
        worker = tomllib.loads((AGENTS / "worker.toml").read_text())
        self.assertEqual(worker["model"], "gpt-6.1-terra")
        self.assertEqual(worker["model_reasoning_effort"], "medium")
        self.assertEqual(worker["sandbox_mode"], "workspace-write")
        light = tomllib.loads((AGENTS / "worker_light.toml").read_text())
        self.assertEqual(light["model"], "gpt-6-luna")
        self.assertEqual(light["sandbox_mode"], "workspace-write")
        self.assertIn("purely mechanical", light["developer_instructions"])
        self.assertIn("reassign it to `worker`", light["developer_instructions"])
        explorer = tomllib.loads((AGENTS / "explorer.toml").read_text())
        self.assertEqual(explorer["model"], "gpt-6-luna")
        self.assertEqual(explorer["sandbox_mode"], "read-only")

    def test_native_astra_worker_and_reviewer_are_bounded_and_read_only_as_appropriate(self):
        hard_worker = tomllib.loads((AGENTS / "worker_hard.toml").read_text())
        self.assertEqual(hard_worker["name"], "worker_hard")
        self.assertEqual(hard_worker["model"], "gpt-6.2-astra")
        self.assertEqual(hard_worker["model_reasoning_effort"], "high")
        self.assertEqual(hard_worker["sandbox_mode"], "workspace-write")
        self.assertIn("Take hard or ambiguous implementation directly", hard_worker["developer_instructions"])
        self.assertNotIn("only after", hard_worker["developer_instructions"])

        reviewer = tomllib.loads((AGENTS / "reviewer.toml").read_text())
        self.assertEqual(reviewer["model"], "gpt-6.2-astra")
        self.assertEqual(reviewer["model_reasoning_effort"], "high")
        self.assertEqual(reviewer["sandbox_mode"], "read-only")
        self.assertIn("Do not review work you implemented", reviewer["developer_instructions"])

        sol_worker = tomllib.loads((AGENTS / "worker_sol.toml").read_text())
        self.assertEqual(sol_worker["model"], "gpt-6.2-sol")
        self.assertEqual(sol_worker["model_reasoning_effort"], "high")
        self.assertEqual(sol_worker["sandbox_mode"], "workspace-write")
        self.assertIn("after Astra", sol_worker["description"])
        self.assertIn("No renewed user request is needed", sol_worker["developer_instructions"])
        self.assertIn("whether or not Astra produced a patch", sol_worker["developer_instructions"])
        self.assertIn("user explicitly requests", sol_worker["developer_instructions"])
        self.assertIn("unsuccessful focused repair, report the blocker", sol_worker["developer_instructions"])
        self.assertNotIn("Use only when", sol_worker["developer_instructions"])
        self.assertIn("without trying another model", hard_worker["developer_instructions"])

if __name__ == "__main__":
    unittest.main()
