"""Conductor before a long proposal or a drawing, and Visuals before a drawing, read one short page.

These check that the page is reachable from those two skills, stays short,
and keeps the limits that stop it taking over. They check wording, not what a session does.
"""
from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[3]
TELLING = SKILLS / "visuals" / "references" / "telling.md"
SHOWING = SKILLS / "conductor" / "references" / "showing.md"
VISUALS = SKILLS / "visuals" / "SKILL.md"
CONDUCTOR = SKILLS / "conductor" / "SKILL.md"
WORD_LIMIT = 730


def flat(path):
    return " ".join(path.read_text(encoding="utf-8").split())


class TellingTests(unittest.TestCase):
    def test_proposing_and_explaining_open_it_without_a_drawing(self):
        self.assertIn("| About to draw, or to propose or explain at length | [showing.md](references/showing.md) |", flat(CONDUCTOR))
        text = flat(SHOWING)
        self.assertIn("Read [telling it so it lands](../../visuals/references/telling.md) before you write or draw, "
                      "whether or not there will be a picture", text)
        self.assertIn("A small answer or an ordinary next step needs none of this.", text)
        self.assertTrue((SHOWING.parent / "../../visuals/references/telling.md").resolve().is_file())

    def test_visuals_reads_it_before_drawing(self):
        self.assertIn("Before drawing, read [telling it so it lands](references/telling.md)", flat(VISUALS))
        self.assertTrue((VISUALS.parent / "references/telling.md").is_file())

    def test_text_only_work_stops_before_the_drawing_instructions(self):
        text = flat(SHOWING)
        stop = text.index("**The rest of this guide is for a drawing.** When none is due under this or the start guide, "
                          "stop here: read no pattern and open no drawing tool.")
        self.assertLess(text.index("telling.md"), stop)
        for order in ("## Visuals belong throughout", "Read [the sibling visual skill]"):
            self.assertGreater(text.index(order), stop)

    def test_the_method_is_there(self):
        text = flat(TELLING)
        for part in ("Who is reading, and what should they see or decide?",
                     "What is happening? Look at the real thing",
                     "What should be happening?",
                     "How big is the difference?",
                     "Why there? Keep asking while the evidence holds.",
                     "“Not known yet, measure this first” can be the whole proposal.",
                     "Where does it first go wrong?",
                     "Tie each change to the cause it removes.",
                     "Stop where the evidence or your authority stops, and say so.",
                     "## Choose the story by what the reader needs",
                     "Each part should lead to the next.",
                     "What should they notice in five seconds?"):
            with self.subTest(part=part):
                self.assertIn(part, text)

    def test_every_story_keeps_its_order(self):
        rows = [line for line in TELLING.read_text(encoding="utf-8").splitlines() if line.startswith("| ")][2:]
        self.assertEqual([row.strip("| ").split(" | ")[0] for row in rows],
                         ["agree to a change", "put something back as it should be", "see what changed",
                          "understand something complex", "meet something new", "choose a direction",
                          "know where things stand"])
        for row in rows:
            with self.subTest(row=row):
                self.assertIn("→", row)

    def test_the_page_stays_short(self):
        self.assertLessEqual(len(TELLING.read_text(encoding="utf-8").split()), WORD_LIMIT)

    def test_it_never_supplies_facts_or_takes_over_the_project(self):
        text = flat(TELLING)
        for rule in ("never as a source of facts",
                     "Stay in the project's style and tools and in words the reader knows",
                     "don't bring up Toyota or this page unless asked",
                     "Kerd's own rules come first: when a drawing is due, the decision block, a report's opening "
                     "lines, a drawing's heading and look, and anything the person asked to see in full.",
                     "This page never adds a drawing, drops a required part or adds a question.",
                     "Colours, outlines and heading follow Visuals and the project's look.",
                     "If one sentence is enough, write the sentence.",
                     "Say what is assumed."):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)


if __name__ == "__main__":
    unittest.main()
