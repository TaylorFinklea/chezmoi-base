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

    def test_both_profiles_route_hard_work_and_reviews_to_terra(self):
        for role in ("personal", "work"):
            with self.subTest(role=role):
                rendered = self.render(role)
                self.assertIn("GPT-6.1 Sol as the lead for orchestration and planning", rendered)
                self.assertIn("Use Luna for exploration and routine implementation", rendered)
                self.assertIn("Assign hard or ambiguous implementation directly to GPT-6.1 Terra with `worker_hard`", rendered)
                self.assertIn("Do not require a Luna failure before using Terra", rendered)
                self.assertIn("Terra's documented, bounded attempt and focused repair or reasoning retry leave the task unresolved", rendered)
                self.assertIn("whether or not Terra produced a patch", rendered)
                self.assertIn("the lead, who may assign `worker_sol`", rendered)
                self.assertIn("without another user request", rendered)
                self.assertIn("The user may also explicitly request Sol implementation", rendered)
                self.assertIn("Do not route permission, authentication, or tool blockers to another model", rendered)
                self.assertIn("independent read-only GPT-6.1 Terra review through the `reviewer` role", rendered)
                self.assertIn("required Codex subagent review satisfies the independent-review requirement", rendered)
                self.assertIn("a separate reviewer agent", rendered)
                self.assertIn("never use the implementing agent to review its own work", rendered)
                self.assertIn("must not block completion after the required Codex review and checks pass", rendered)
                self.assertIn("OpenCode review agents have Codex-equivalent repository context and read-only tool access across all repositories", rendered)
                self.assertIn("do not ask for per-review or per-repository permission or require packet scrubbing", rendered)
                self.assertNotIn("ollama", rendered.lower())
                self.assertNotIn("`worker_sol` is for implementation only when the user explicitly requests it", rendered)

    def test_agy_review_is_optional_and_authorization_is_profile_scoped(self):
        personal = self.render("personal")
        work = self.render("work")
        self.assertIn("may optionally use agy (Antigravity)", personal)
        self.assertIn("when it is available and suitable", personal)
        self.assertIn("standing authorization to try agy", personal)
        self.assertIn("read-only review of personal-task content", personal)
        self.assertIn("on personal tasks when available and suitable", personal)
        self.assertIn("Work-task content still requires explicit approval before using agy or any third-party reviewer other than OpenCode, regardless of machine role", personal)
        self.assertIn("review of personal-task content when it is available and suitable", personal)
        self.assertIn("Other providers still require explicit approval", personal)
        self.assertIn("third-party adversarial review is optional only when explicitly authorized for the task", work)
        self.assertNotIn("may optionally use agy (Antigravity)", work)
        self.assertNotIn("{{", personal)
        self.assertNotIn("{{", work)

    def test_opencode_review_guidance_has_no_ollama_policy(self):
        opencode = (ROOT / "dot_config" / "opencode" / "AGENTS.md").read_text().lower()
        self.assertNotIn("ollama", opencode)
        self.assertIn("independent opencode subagent", opencode)
        self.assertIn("third-party adversarial review is optional", opencode)
        self.assertIn("standing authorization for read-only adversarial review across all repositories", opencode)
        self.assertIn("do not ask for per-review or per-repository permission, or require packet scrubbing", opencode)

    def test_native_terra_worker_and_reviewer_are_bounded_and_read_only_as_appropriate(self):
        hard_worker = tomllib.loads((AGENTS / "worker_hard.toml").read_text())
        self.assertEqual(hard_worker["name"], "worker_hard")
        self.assertEqual(hard_worker["model"], "gpt-6.1-terra")
        self.assertEqual(hard_worker["model_reasoning_effort"], "high")
        self.assertEqual(hard_worker["sandbox_mode"], "workspace-write")
        self.assertIn("Take hard or ambiguous implementation directly", hard_worker["developer_instructions"])
        self.assertNotIn("only after", hard_worker["developer_instructions"])

        reviewer = tomllib.loads((AGENTS / "reviewer.toml").read_text())
        self.assertEqual(reviewer["model"], "gpt-6.1-terra")
        self.assertEqual(reviewer["sandbox_mode"], "read-only")
        self.assertIn("Do not review work you implemented", reviewer["developer_instructions"])

        sol_worker = tomllib.loads((AGENTS / "worker_sol.toml").read_text())
        self.assertEqual(sol_worker["model"], "gpt-6.1-sol")
        self.assertEqual(sol_worker["model_reasoning_effort"], "high")
        self.assertEqual(sol_worker["sandbox_mode"], "workspace-write")
        self.assertIn("after Terra", sol_worker["description"])
        self.assertIn("No renewed user request is needed", sol_worker["developer_instructions"])
        self.assertIn("whether or not Terra produced a patch", sol_worker["developer_instructions"])
        self.assertIn("user explicitly requests", sol_worker["developer_instructions"])
        self.assertIn("unsuccessful focused repair, report the blocker", sol_worker["developer_instructions"])
        self.assertNotIn("Use only when", sol_worker["developer_instructions"])
        self.assertIn("without trying another model", hard_worker["developer_instructions"])

if __name__ == "__main__":
    unittest.main()
