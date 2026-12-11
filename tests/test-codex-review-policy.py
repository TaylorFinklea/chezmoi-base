import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CODEX = ROOT / "dot_codex" / "AGENTS.md.tmpl"
OPENCODE = ROOT / "dot_config" / "opencode" / "AGENTS.md.tmpl"
ROUTING = ROOT / ".chezmoitemplates" / "agent-routing.md"
AGENTS = ROOT / "dot_codex" / "agents"
BEGIN = "<!-- agent-routing:begin -->"
END = "<!-- agent-routing:end -->"
RETIRED = ("gpt-6.2-sol", "gpt-6.2-astra", "gpt-6.1-terra", "worker_sol")


class CodexReviewPolicyTests(unittest.TestCase):
    def render(self, role, template):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "chezmoi.toml"
            config.write_text(f'[data]\nmachine_role = "{role}"\n')
            result = subprocess.run(
                ["chezmoi", "--config", str(config), "--source", str(ROOT),
                 "execute-template", "--file", str(template)],
                check=True,
                capture_output=True,
                text=True,
            )
        return result.stdout

    def test_shared_routing_for_both_profiles(self):
        for role in ("personal", "work"):
            expected = self.render(role, ROUTING)
            for template in (CODEX, OPENCODE):
                with self.subTest(role=role, template=template):
                    rendered = self.render(role, template)
                    self.assertEqual(rendered.count(BEGIN), 1)
                    self.assertEqual(rendered.count(END), 1)
                    self.assertIn(expected, rendered)
                    self.assertNotIn("### Work content", rendered)
                    self.assertEqual("Ollama Cloud overflow" in rendered, role == "personal")
                    self.assertNotIn("{{", rendered)
                    for token in RETIRED:
                        self.assertNotIn(token, rendered.lower())
                    never, = [line for line in expected.splitlines() if line.startswith("- Never:")]
                    for name in ("GPT-6.2 Sol", "GPT-6.2 Astra", "GPT-6.1 Terra"):
                        self.assertIn(name, never)
                        self.assertEqual(rendered.count(name), 1)
                    self.assertIn("at most 20 added plus deleted lines", rendered)
                    self.assertIn("the next task goes to the lane with fewer of the last 20", rendered)
                    self.assertIn("Dispatched <role>: task <id> (tier: <tier>, lane: <lane>)", rendered)
                    self.assertIn("GPT-6.3 Astra under an Opus lead, Opus 5.5 under an Astra lead", rendered)
                    self.assertIn('--safe-mode --permission-mode plan --tools "Read,Grep,Glob" --no-session-persistence', rendered)
                    self.assertIn("Use the subscription sign-in only: never an API key or metered API usage", rendered)
                    self.assertIn("An implementer leaves its change uncommitted", rendered)
                    self.assertIn("The architect writes the plan, Neon reviews it", rendered)
                    self.assertIn("each in a fresh read-only session with no implementation role", rendered)
                    self.assertIn("GPT-6.3 Astra at high, and Sonnet 5.5 at high", rendered)
                    diff_review = rendered.split("### Diff review\n", 1)[1].split("\n### ", 1)[0]
                    self.assertIn("If one provider is out of quota, Neon fills its review slot; for work-task content, Providers below decides who fills it instead.", diff_review)
                    self.assertIn("If a required review cannot be filled, the change stays uncommitted "
                                  "and is reported as blocked.", diff_review)
                    providers = rendered.split("### Providers\n", 1)[1].split(END, 1)[0]
                    self.assertIn("OpenCode review agents may add read-only reviews beyond the required ones. They have standing", providers)
                    self.assertIn("across all repositories", providers)
                    self.assertIn("packet scrubbing", providers)
                    self.assertIn("Apart from those OpenCode review agents, work-task content goes to a provider other than the lead's own only "
                                  "with the user's explicit approval for that task, on any machine.", providers)
                    if role == "personal":
                        self.assertIn("On personal tasks, the lead may send personal-task plans, diffs, and tasks "
                                      "to Claude Code, Codex, Antigravity, and the Ollama Cloud workers above", providers)
                    else:
                        self.assertNotIn("On personal tasks,", rendered)
                        self.assertNotIn("Ollama Cloud", rendered)
                    if template == CODEX:
                        self.assertIn("Add a `Reviewed-by` trailer only for a review that actually completed.", rendered)
                        decisions = rendered.split("## Decisions and safety\n", 1)[1].split("\n## ", 1)[0]
                        self.assertIn("- Do not push, merge, publish, deploy, send communications, purchase, "
                                      "or change production without explicit authorization. Which providers may "
                                      "receive task content is set by Providers, under Roles and model routing below.\n",
                                      decisions)
                        self.assertNotRegex(decisions, r"OpenCode|Claude Code|Antigravity|Ollama Cloud")
                        for heading in ("### Runs dispatched by Claude Code",
                                        "### Antigravity model selection", "## Independent review"):
                            self.assertNotIn(heading, rendered)
                    else:
                        self.assertIn("OpenCode review subagents may add read-only reviews", rendered)
                        self.assertIn("required plan and diff reviews and which providers may receive task content", rendered)
                        self.assertNotRegex(rendered.lower(), r"third-party[^.\n]*review[^.\n]*optional")
                        self.assertIn("never print, log, commit, or place credentials in command arguments", rendered)

    def test_invalid_machine_role_fails_closed(self):
        for template in (CODEX, OPENCODE):
            with self.subTest(template=template):
                with self.assertRaises(subprocess.CalledProcessError) as error:
                    self.render("invalid", template)
                self.assertIn("Set data.machine_role to personal or work", error.exception.stderr)

    def test_native_roles(self):
        self.assertFalse((AGENTS / "worker_sol.toml").exists())
        roles = {}
        for path in AGENTS.glob("*.toml"):
            source = path.read_text()
            for token in RETIRED:
                self.assertNotIn(token, source.lower())
            self.assertNotRegex(source, r"\b(Sol|Terra|GPT-6\.2 Astra)\b")
            agent = tomllib.loads(source)
            self.assertEqual(agent["name"], path.stem)
            roles[path.stem] = (agent["model"], agent["model_reasoning_effort"], agent["sandbox_mode"])
        self.assertEqual(roles, {
            "explorer": ("gpt-6-luna", "medium", "read-only"),
            "planner": ("gpt-6.3-astra", "xhigh", "read-only"),
            "reviewer": ("gpt-6.3-astra", "high", "read-only"),
            "worker": ("gpt-6.3-astra", "medium", "workspace-write"),
            "worker_hard": ("gpt-6.3-astra", "high", "workspace-write"),
            "worker_light": ("gpt-6-luna", "high", "workspace-write"),
        })

    def test_native_role_boundaries(self):
        planner = tomllib.loads((AGENTS / "planner.toml").read_text())
        self.assertIn("architect", planner["description"])
        self.assertIn("Write the plan or design", planner["developer_instructions"])
        self.assertIn("Do not dispatch other agents", planner["developer_instructions"])
        reviewer = tomllib.loads((AGENTS / "reviewer.toml").read_text())
        instructions = " ".join(reviewer["developer_instructions"].split())
        self.assertIn("fresh session", instructions)
        self.assertIn("Never review work implemented in this session", instructions)
        light = tomllib.loads((AGENTS / "worker_light.toml").read_text())
        self.assertIn("purely mechanical", light["developer_instructions"])
        self.assertIn("reassign it to `worker`", light["developer_instructions"])
        hard = tomllib.loads((AGENTS / "worker_hard.toml").read_text())
        self.assertIn("retry a failed Standard task", hard["developer_instructions"])
        self.assertIn("without trying another model", hard["developer_instructions"])


if __name__ == "__main__":
    unittest.main()
