"""Ordinary choices are taken and listed, not asked (approved 2026-12-23).

146 questions waited over an hour in 24 days; about 13 were ordinary and the person took the
recommended answer on all of them. These tests guard the wording: all the conditions, in every skill
that asks, the list that lets the person reverse one, and no picker while something is
outstanding. Whether a session obeys it shows only in a real run (evals/ordinary-*).
"""
from pathlib import Path
import re
import unittest

SKILLS = Path(__file__).resolve().parents[3]
REFS = SKILLS / "conductor" / "references"


def flat(path):
    return " ".join(path.read_text(encoding="utf-8").split())


class OrdinaryChoiceTests(unittest.TestCase):
    def test_every_skill_carries_the_same_rule_with_every_condition(self):
        rules = set()
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            rule = flat(path).split("**Asking the person:** ", 1)[1].split(" Every question is one", 1)[0]
            rules.add(re.sub(r"\]\([^)]*#ordinary-choices\)", "]", rule))
        self.assertEqual(len(rules), 1)
        rule = rules.pop()
        for condition in ("taken, not asked", "Decided for you", "all of these", "inside agreed work", "can be undone",
                          "costs nothing", "no push, merge, release, install, live change, deletion or message to anyone",
                          "no fact only the person has", "goes against nothing they decided or keep for themselves",
                          "doesn't settle the work's direction or what a product looks like, does or reports",
                          "one clearly best answer", "Never ordinary: a permission or guard prompt",
                          "any question this skill says to ask", "In doubt, ask."):
            with self.subTest(condition=condition):
                self.assertIn(condition, rule)

    def test_the_guide_names_what_is_never_ordinary(self):
        text = flat(REFS / "questions.md")
        for phrase in ("Never ordinary: a guard or permission prompt; approval of a brief, a plan or a go;",
                       "Taking a choice never widens what was agreed.", "If one is in doubt, ask.",
                       "When they reverse one, change it",
                       "“do weekly totals start on Sunday?” (it changes the numbers)"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_no_picker_while_something_is_outstanding(self):
        self.assertIn("**No picker while something is running, awaited or due.**", flat(REFS / "questions.md"))
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            with self.subTest(skill=path.parent.name):
                self.assertIn("and nothing is running, awaited or due", flat(path))

    def test_reports_the_concert_and_switch_carry_the_list(self):
        self.assertIn("**Decided for you** list follows", flat(SKILLS / "conductor" / "SKILL.md"))
        self.assertIn("then the full bubble of any question still open", flat(SKILLS / "conductor" / "SKILL.md"))
        self.assertIn("Silence approves nothing", flat(REFS / "work-record.md"))
        self.assertIn("list it under **Decided for you**", flat(REFS / "execution.md"))
        self.assertIn("in this order: the list, the full bubble of any question still open, then the box",
                      flat(SKILLS / "switch" / "references" / "out.md"))
        self.assertIn("no report has listed (small work with no sketchbook or mark included)",
                      flat(SKILLS / "switch" / "references" / "out.md"))
        self.assertIn("`## Decided for you` in `CONTEXT.md`", flat(SKILLS / "switch" / "references" / "out.md"))
        self.assertIn("- `decided`: the lines under", flat(SKILLS / "switch" / "references" / "in.md"))


if __name__ == "__main__":
    unittest.main()
