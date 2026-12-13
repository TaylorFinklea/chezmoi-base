import re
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
                    self.assertIn("| Architect | Writes the plan or design for work that needs one | The lead's own family "
                                  "at xhigh, in a fresh subagent: Opus 5.5 under a Claude lead (Claude Code, or OpenCode on "
                                  "a Claude model), GPT-6.3 Astra under an OpenAI lead (Codex, or OpenCode on an OpenAI "
                                  "model), GPT-6.3 Astra under any other lead |", rendered)
                    self.assertIn("| Plan reviewers | Adversarial review of the plan, in parallel | The two families that did "
                                  "not write the plan: GPT-6.3 Astra at high and Gemini 4 Neon (`gemini-4-neon-high`) for an "
                                  "Opus plan; Opus 5.5 at high and Gemini 4 Neon for an Astra plan |", rendered)
                    self.assertNotIn("| Plan reviewer |", rendered)
                    self.assertNotIn("The family that is not leading", rendered)
                    self.assertIn("Gemini 4 Neon as one of the two plan reviewers, and for diff review only to fill a missing "
                                  "slot, never implementation.", rendered)
                    self.assertIn("(unless you are the architect, whose task is the plan)", rendered)
                    self.assertIn("Dispatched agents get the same access as a native Claude Code subagent, with no sandbox, "
                                  "unless their command says otherwise.", rendered)
                    self.assertNotIn("Every dispatched agent gets the same access", rendered)
                    for stale in ("propose a short plan", "propose up to three"):
                        self.assertNotIn(stale, rendered)
                    self.assertIn("After any read-only role, the lead confirms that the working tree is unchanged.", rendered)
                    dispatching = rendered.split("### Dispatching\n", 1)[1].split("\n### ", 1)[0]
                    self.assertIn('`codex exec -m gpt-6.3-astra -c model_reasoning_effort=<effort> -s danger-full-access '
                                  '-C <worktree> "<assignment>" < /dev/null`', dispatching)
                    self.assertIn("A read-only role pipes the brief, plan, or diff on standard input instead, and changes no files.",
                                  dispatching)
                    self.assertIn('`claude -p "<assignment>" --model <opus|haiku|fable> --effort <effort> '
                                  '--permission-mode auto`', dispatching)
                    self.assertIn("For a read-only role, add `--no-session-persistence` and put the request and the diff "
                                  "or plan on standard input.", dispatching)
                    self.assertIn("never the diff in command arguments", dispatching)
                    agy, = [line for line in dispatching.splitlines() if line.startswith("- Gemini,")]
                    self.assertIn("--output-format json --print-timeout 10m --mode auto`", agy)
                    self.assertNotIn("--sandbox", agy)
                    self.assertIn("it may run read-only commands such as tests, and makes no edits", agy)
                    self.assertIn("JSON `status` `SUCCESS`, empty or absent `denied_actions`, and a nonempty `response` "
                                  "that addresses the packet", agy)
                    self.assertIn("Never use `--dangerously-skip-permissions`, and confirm the working tree is unchanged "
                                  "afterward.", agy)
                    self.assertIn("- A Codex lead must run with `danger-full-access`, set in its own configuration, so it "
                                  "can start the other CLIs.", dispatching)
                    for flag in ("-s read-only", "--safe-mode", "--permission-mode plan",
                                 "--permission-mode acceptEdits", "--allowedTools", "--sandbox", "--mode plan"):
                        self.assertNotIn(flag, rendered)
                    sandboxed = [line for line in rendered.splitlines() if "-s workspace-write" in line]
                    if role == "personal":
                        self.assertEqual(len(sandboxed), 1)
                        self.assertTrue(sandboxed[0].startswith("- Ollama Cloud overflow, when both lanes are saturated: "
                                                                "`codex exec -p ollama-worker -s workspace-write -C <worktree>"),
                                        sandboxed[0])
                        self.assertIn("It stays sandboxed because its models are the least trusted; everything else runs "
                                      "without a sandbox, as Dispatching describes.", sandboxed[0])
                    else:
                        self.assertEqual(sandboxed, [])
                    self.assertIn("Use the subscription sign-in only: never an API key or metered API usage", rendered)
                    self.assertIn("An implementer leaves its change uncommitted", rendered)
                    plans = rendered.split("### Plans\n", 1)[1].split("\n### ", 1)[0]
                    for sentence in (
                        "The architect always writes the plan, in a fresh subagent, and both plan reviewers review it, "
                        "in parallel, each in a fresh read-only session.",
                        "The lead checks each finding against source, adopts it or rejects it with a one-line reason, "
                        "revises the plan, and asks the user to approve it.",
                        "If one plan reviewer's provider is out of quota, the lead asks the user whether to go ahead on "
                        "the other review or wait.",
                        "For work-task content without the user's approval for other providers, Providers below applies "
                        "to plan review as it does to diff review: the lead's own provider fills both plan-review slots "
                        "in fresh read-only sessions, and the lead tells the user the plan had no cross-family review.",
                    ):
                        self.assertIn(sentence, plans)
                    for stale in ("Neon reviews it", "short plan", "write a plan itself", "goes ahead",
                                  "Providers below still decides who may review"):
                        self.assertNotIn(stale, rendered)
                    self.assertIn("| Diff reviewer | Findings-only review of a material diff before commit | "
                                  "GPT-6.3 Astra at high, and Claude Opus 5.5 at medium |", rendered.splitlines())
                    diff_review = rendered.split("### Diff review\n", 1)[1].split("\n### ", 1)[0]
                    self.assertIn("Each material task's final diff gets two reviews before its first commit, each in a "
                                  "fresh read-only session with no implementation role: GPT-6.3 Astra at high, "
                                  "and Opus 5.5 at medium.", diff_review)
                    self.assertIn("If one provider is out of quota, Neon fills its review slot; for work-task content, Providers below decides who fills it instead.", diff_review)
                    self.assertIn("If a required review cannot be filled, the change stays uncommitted "
                                  "and is reported as blocked.", diff_review)
                    providers = rendered.split("### Providers\n", 1)[1].split(END, 1)[0]
                    self.assertIn("OpenCode review agents may add read-only reviews beyond the required ones. They have standing", providers)
                    self.assertIn("across all repositories", providers)
                    self.assertIn("packet scrubbing", providers)
                    self.assertIn("Without it, the lead's own provider fills every role it can, including both plan reviews "
                                  "and both diff reviews", providers)
                    self.assertIn("Apart from those OpenCode review agents, work-task content goes to a provider other than the lead's own only "
                                  "with the user's explicit approval for that task, on any machine.", providers)
                    if role == "personal":
                        self.assertIn("On personal tasks, the lead may send personal-task plans, diffs, and tasks "
                                      "to Claude Code, Codex, Antigravity, and the Ollama Cloud workers above", providers)
                    else:
                        self.assertNotIn("On personal tasks,", rendered)
                        self.assertNotIn("Ollama Cloud", rendered)
                    if template == CODEX:
                        self.assertIn("For ambiguous or explicitly staged work, get a reviewed plan as Plans describes, "
                                      "present it as up to three outcome-based milestones with observable acceptance "
                                      "criteria, and wait for approval.", rendered)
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

    def assert_retired_models_only_on_never_line(self, label, text):
        never = [line for line in text.splitlines() if line.startswith("- Never:")]
        self.assertEqual(len(never), 1, label)
        for model in ("Sol", "Terra", "Sonnet"):
            self.assertRegex(never[0], rf"\b{model}\b", label)
        for line in text.splitlines():
            if re.search(r"\b(Sol|Terra|Sonnet)\b", line) and not line.startswith("- Never:"):
                self.fail(f"{label} names Sol, Terra, or Sonnet outside the Never line: {line!r}")

    def test_retired_models_only_on_never_line(self):
        self.assert_retired_models_only_on_never_line("template", ROUTING.read_text())
        for role in ("personal", "work"):
            rendered = self.render(role, ROUTING)
            self.assert_retired_models_only_on_never_line(f"rendered {role} block", rendered)
        for path in AGENTS.glob("*.toml"):
            self.assertNotRegex(path.read_text(), r"\b(Sol|Terra|Sonnet)\b", path.name)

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
            "explorer": ("gpt-6-luna", "medium", "danger-full-access"),
            "planner": ("gpt-6.3-astra", "xhigh", "danger-full-access"),
            "reviewer": ("gpt-6.3-astra", "high", "danger-full-access"),
            "worker": ("gpt-6.3-astra", "medium", "danger-full-access"),
            "worker_hard": ("gpt-6.3-astra", "high", "danger-full-access"),
            "worker_light": ("gpt-6-luna", "high", "danger-full-access"),
        })

    def test_native_role_boundaries(self):
        planner = tomllib.loads((AGENTS / "planner.toml").read_text())
        self.assertIn("Architect", planner["description"])
        planner_instructions = " ".join(planner["developer_instructions"].split())
        self.assertIn("Write the plan or design", planner_instructions)
        self.assertIn("Under a Codex lead you are the lead's own model family", planner_instructions)
        self.assertIn("two plan reviewers review your plan, and the lead checks their findings", planner_instructions)
        self.assertNotIn("from the other families", planner_instructions)
        self.assertIn("Change no files.", planner_instructions)
        self.assertIn("Do not dispatch other agents", planner_instructions)
        self.assertNotIn("not leading", planner_instructions)
        explorer = tomllib.loads((AGENTS / "explorer.toml").read_text())
        self.assertIn("Do not edit files, alter Git state, run deployments, or expand into implementation.",
                      " ".join(explorer["developer_instructions"].split()))
        reviewer = tomllib.loads((AGENTS / "reviewer.toml").read_text())
        instructions = " ".join(reviewer["developer_instructions"].split())
        self.assertIn("fresh session", instructions)
        self.assertIn("Never review work implemented in this session", instructions)
        self.assertIn("Do not recursively delegate, edit files, alter Git state, push, or rerun successful checks "
                      "without a reason.", instructions)
        self.assertNotRegex(instructions, r"(?i)\byou may edit\b")
        light = tomllib.loads((AGENTS / "worker_light.toml").read_text())
        self.assertIn("purely mechanical", light["developer_instructions"])
        self.assertIn("reassign it to `worker`", light["developer_instructions"])
        hard = tomllib.loads((AGENTS / "worker_hard.toml").read_text())
        self.assertIn("retry a failed Standard task", hard["developer_instructions"])
        self.assertIn("without trying another model", hard["developer_instructions"])


if __name__ == "__main__":
    unittest.main()
