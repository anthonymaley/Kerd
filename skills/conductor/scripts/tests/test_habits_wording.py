"""Guards the habits agreed on 2026-11-03 in Conductor's own files.

Ready lists every open gap at once with its default, inside the go's decision block;
a concert stops only for what costs money or cannot be undone, and takes a free,
reversible default for a gap nobody foresaw, listing it under Unsure; SKILL.md points
at the weekly-review guide for "make this a skill", pasted decision notes and the
weekly review. Wording only: whether a session follows it shows in real use.
"""
from pathlib import Path
import unittest

REPO = Path(__file__).resolve().parents[4]
CONDUCTOR = REPO / "skills" / "conductor"
SKILL = CONDUCTOR / "SKILL.md"
START = CONDUCTOR / "references" / "start.md"
CONCERT = CONDUCTOR / "references" / "execution.md"
WEEKLY = CONDUCTOR / "references" / "weekly-review.md"


def flat(text):
    """Whitespace-normalized text, so a rewrap of the prose is not a rule change."""
    return " ".join(text.split())


class ReadyListsEveryGapTests(unittest.TestCase):
    def test_start_guide_lists_every_gap_with_its_default(self):
        start = flat(START.read_text(encoding="utf-8"))
        for phrase in (
            # Inside the decision block, and the person's to change.
            "decision block. The block carries every open gap at once, one line each with the default you will use",
            "any of which they can change",
            "That one yes approves the go with those defaults.",
            "A gap with no safe default means we are not ready: name it.",
            "One question at a time.",
            "would let the work run without stopping to ask",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, start)
        self.assertNotIn("one or two things still needed", start)


class ConcertStopRuleTests(unittest.TestCase):
    def test_the_concert_states_the_stop_rule(self):
        concert = flat(CONCERT.read_text(encoding="utf-8"))
        for phrase in (
            "## What stops a concert",
            "**Needs you** is only three things: what costs money (a paid job, a purchase, going past an allowance), what cannot be undone or goes outward (a push, a merge, a release, an install, a deletion, anything sent to someone), and what falls outside the agreed authority or outcome",
            "That works because Ready already filled the gaps.",
            "takes a default only when that default stays within the agreed authority, keeps the agreed outcome, costs nothing, can be undone and stays inside the work (nothing pushed, released, installed, deleted or sent to anyone)",
            "and list it under **Unsure** in the next report, so the person can reverse it at the finish.",
            "Any other gap stops that passage only, while the other passages carry on, and comes back to the person as **Needs you** for that one point, not to the start.",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, concert)
        self.assertNotIn("A gap the score cannot answer stops that passage", concert)

    def test_skill_keeps_what_needs_a_yes_and_where_defaults_show(self):
        skill = flat(SKILL.read_text(encoding="utf-8"))
        self.assertIn("**Only on their go, each one named:** a push, merge, release, deploy or live "
                      "change, an install or new dependency, a deletion, spending (a paid job, a purchase, going past an "
                      "allowance) and anything sent to someone.", skill)
        self.assertIn("A default you took without asking goes here.", skill)
        self.assertIn("When it is “nothing”, the turn carries on or ends on a named wait or a quiet ending "
                      "(agreed completion, a pause they asked for, Switch Out's box).", skill)


class ReportShapeInSkillTests(unittest.TestCase):
    def test_skill_names_the_three_lines(self):
        skill = flat(SKILL.read_text(encoding="utf-8"))
        for phrase in ("**Found:**", "**Needs you:**", "**Unsure:**",
                       "Before sending, read only the three lines and the last line",
                       "When Needs you names a decision, the turn ends on a bubble asking exactly that"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, skill)
        self.assertNotIn("first-line-and-last-line", skill)


class WeeklyReviewPointerTests(unittest.TestCase):
    def setUp(self):
        self.text = SKILL.read_text(encoding="utf-8")
        # The detail lives in the weekly guide alone; SKILL.md only opens it.
        self.weekly = flat(WEEKLY.read_text(encoding="utf-8"))

    def test_one_row_opens_the_guide(self):
        row = [line for line in self.text.splitlines() if "(references/weekly-review.md)" in line]
        self.assertEqual(len(row), 1)
        for phrase in ("“make this a skill”", "pasted notes that hold decisions",
                       "recommends first at the first sitting after it falls due each week"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, row[0])

    def test_make_this_a_skill(self):
        for phrase in (
            "it is ordinary Conductor work, built only on the person's go",
            "in the person's own project with Anthropic's skill-creator, asking for its light path: "
            "no full eval or benchmark loop unless the person asks for one",
            "adds two lines: how to run it, and what to check after each run",
            "A host without skill-creator: say so, and follow Anthropic's published skill guidance",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.weekly)

    def test_pasted_decision_notes(self):
        section = self.weekly[self.weekly.index("## Pasted notes that hold decisions When the person"):]
        # Asked once, as a group, by the same rules as the week's missed decisions.
        self.assertIn("Conductor does the same as [missed decisions](#missed-decisions-without-nagging) at once", section)
        self.assertIn("one grouped list, each line saying where it came from, one bubble asking whether they "
                      "are settled, and each answer handled the same way", section)
        rules = self.weekly[self.weekly.index("## Missed decisions without nagging Only"):
                            self.weekly.index("## The review record Each run")]
        self.assertIn("**Settled:** write it into the record it belongs in, shown as a before → after edit", rules)
        self.assertIn("**Solved or drop:** never raised again", rules)
        self.assertIn("a skipped or dropped decision is not asked again", rules)

    def test_weekly_review_route(self):
        for phrase in (
            "offered by Switch In's open work when the last review is 7 days old or more, or none has run, "
            "once the project has history: at least 3 session logs and 7+ days",
            "The review reads the window through five lenses: 1. **Corrections.**",
            "2. **Repeated jobs.**", "3. **Questions.**", "4. **Unsure items.**", "5. **Missed decisions.**",
            "The review writes nothing until the person says go.",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.weekly)

    def test_description_names_the_triggers(self):
        description = self.text.split("\n")[2]
        self.assertTrue(description.startswith("description: "))
        value = description[len("description: "):].strip('"')
        self.assertIn("“make this a skill”", value)
        self.assertIn("weekly review", value)
        self.assertLessEqual(len(value), 1024)
        self.assertNotIn("<", value)
        self.assertNotIn(">", value)


if __name__ == "__main__":
    unittest.main()
