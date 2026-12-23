"""Guards the short risks list that replaced the retired risk ledger (0.142.0).

Conductor keeps risks in the sketchbook instead of a ledger: the rule sits in the start
guide's sketchbook section and carries its three obligations (write the risk down, read
the list back before Ready and at the finish, never invent a risk to fill it), and the
sketchbook template there has the matching section. The same release removed the step
check, so no Conductor guide may carry its heading or the gate command. This checks presence of the wording, not that a model follows it.
"""
from pathlib import Path
import unittest

REPO = Path(__file__).resolve().parents[4]
CONDUCTOR = REPO / "skills" / "conductor"
SKILL = CONDUCTOR / "SKILL.md"
REFS = CONDUCTOR / "references"


def flat(text):
    """Whitespace-normalized text, so a rewrap of the prose is not a rule change."""
    return " ".join(text.split())


class RisksInViewTests(unittest.TestCase):
    def setUp(self):
        text = (REFS / "start.md").read_text(encoding="utf-8")
        self.sketchbook = text[text.index("### The sketchbook"):text.index("### Show it")]
        self.prose = flat(self.sketchbook)
        self.start = flat(text)

    def test_the_rule_carries_its_three_obligations(self):
        for phrase in (
            # Write it down, in the sketchbook.
            "A risk goes in when the person or the work names something that could sink the work or hurt later.",
            # Both read-back moments, and the open-risk answer they have to produce.
            "Say which are still open before Ready and at the finish.",
            # The empty list is allowed, so nothing is manufactured to fill it.
            "An empty list is fine; never invent one.",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.prose)

    def test_ready_and_the_finish_each_read_them_back(self):
        ready = self.start[self.start.index("## Ready, and the go"):]
        self.assertIn("the risks still open", ready)
        # The sketchbook, risks included, is read back before Ready rather than recalled.
        self.assertIn("Read it back before saying where things stand, saying Ready or briefing anyone.", self.prose)
        self.assertIn("Read the risks back and say which are still open.",
                      flat((REFS / "finish.md").read_text(encoding="utf-8")))

    def test_it_is_not_a_ledger(self):
        self.assertIn("No sizing, columns or tiers, and it gates nothing.", self.prose)

    def test_rehearsal_holds_the_risks(self):
        self.assertIn("the goals, limits, design and risks. No gates and no set order.", self.start)

    def test_the_template_has_the_section(self):
        self.assertIn("## Risks to keep in view", self.sketchbook)
        # One line per risk, its treatment or acceptance, and when it was named.
        self.assertIn("One line per risk: the risk in a plain sentence, what is being done about it or "
                      "\"accepted\", and the date.", self.prose)

    def test_the_step_check_is_gone(self):
        for path in [SKILL, *sorted(REFS.glob("*.md"))]:
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertNotIn("Check where the work stands", text)
                self.assertNotIn("gate.py", text)


if __name__ == "__main__":
    unittest.main()
