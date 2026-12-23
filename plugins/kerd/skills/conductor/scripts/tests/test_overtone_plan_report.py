"""Guards Conductor's report of the score to overtone's `plan` tool (2026-10-08,
approved 17:35): Claude Code gives TaskCreate, TaskUpdate and TodoWrite only to
older models, so on Opus 5.5 and Sonnet 5.5 overtone's plan view stayed empty
unless Conductor reports the score itself. Wording only: whether a session
follows it shows in real use."""
from pathlib import Path
import unittest

REPO_ROOT = Path(__file__).resolve().parents[4]


def normalize(text):
    return " ".join(text.split())


class OvertonePlanReportTests(unittest.TestCase):
    def setUp(self):
        self.text = normalize((REPO_ROOT / "skills/conductor/references/execution.md").read_text(encoding="utf-8"))

    def test_reports_at_the_go_each_acceptance_and_the_finish(self):
        for fragment in ("**The score in overtone.**",
                         "When overtone's `plan` tool (`mcp__overtone__plan`) is available, report the score to it",
                         "At the go, send the title and the tasks in order",
                         "After each accepted task, send it as accepted",
                         "At the end, send `finished: true`"):
            self.assertIn(fragment, self.text)

    def test_subjects_equal_the_agent_description(self):
        self.assertIn("Each task's subject is the exact Agent `description` that task will be dispatched with", self.text)

    def test_never_delays_work_and_absent_tool_is_nothing(self):
        self.assertIn("The report is never a reason to delay work", self.text)
        self.assertIn("Without the tool there is nothing to do", self.text)

    def test_players_report_their_steps(self):
        # Live trial 2026-10-08: a player briefed "if it is available" never called
        # the step tool, though it was in its tool list; its bar stayed empty.
        self.assertIn("Each player's brief tells it to call overtone's `step` tool (`mcp__overtone__step`) after each step of its job", self.text)
        self.assertIn('not "if available"', self.text)

    def test_sits_at_the_start_of_the_concert(self):
        # The go is when the plan is first sent, so it is said before the playing starts.
        go = self.text.index("At the go, start `concert/<work>`")
        report = self.text.index("**The score in overtone.**")
        fan_out = self.text.index("Fan out every independent part of the score")
        self.assertLess(go, report)
        self.assertLess(report, fan_out)


if __name__ == "__main__":
    unittest.main()
