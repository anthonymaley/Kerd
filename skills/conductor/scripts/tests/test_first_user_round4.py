"""Conductor wording from the simulated non-developer walkthrough rerun on 0.197.0
(first-user round 4, 2026-11-14): round-3 rows 3 and 18, new findings 1, 4 and 7.
Each test pins one rule as phrase checks on whitespace-flattened text: it checks
the wording is present, not that a model follows it.
"""
from pathlib import Path
import re
import unittest

REPO = Path(__file__).resolve().parents[4]
CONDUCTOR = REPO / "skills" / "conductor"
SKILL = CONDUCTOR / "SKILL.md"
REFS = CONDUCTOR / "references"


def flat(text):
    return " ".join(text.split())


def read(path):
    return flat(path.read_text(encoding="utf-8"))


class PlainEntryForANonTechnicalPerson(unittest.TestCase):
    """New 1: after "keep the technical stuff out of my way", the first turn opened
    with a stage label, agents, "rehearsal" and "the sketchbook"."""

    def test_start_guide(self):
        start = read(REFS / "start.md")
        self.assertIn("**A person who wants the technical detail kept out of the way** (they said "
                      "so, or are plainly not technical) gets one plain line in their own terms", start)
        self.assertIn("No stage label, no mention of agents or helpers unless one is started, and no "
                      "rehearsal or sketchbook words until they matter to something the person does.", start)


class DraftIsDoneWhenAccepted(unittest.TestCase):
    """Row 3 + new 7: the put-down came before the person read the first draft, and a
    revision held Out back for the brief's open items."""

    def test_finish_guide(self):
        finish = read(REFS / "finish.md")
        self.assertIn("**A draft for review is done when it is accepted.** When the work is a draft "
                      "the person will review, the goal is met when they accept it, not when it is "
                      "first written", finish)
        self.assertIn("Items an accepted draft still marks to confirm (TO CONFIRM, a date to check, "
                      "an answer someone owes) don't hold the Out back: they become open work", finish)


class OneQuestionPerAsk(unittest.TestCase):
    """New 4: "Is February 10, 2027 the right date, and should I put this down…?"."""

    def test_default_goes_under_decided_for_you(self):
        self.assertIn("**One question per ask.** A fact Conductor can default (the year of a date, a "
                      "file name) is stated under Decided for you as the default it took, not bundled into the "
                      "put-down question.", read(REFS / "finish.md"))


class StaleHeaderLinesAreRewritten(unittest.TestCase):
    """Row 18: "Drafting the brief itself is not yet approved" and "ASKED, pending"
    stayed after he approved and answered; Out only appended a settled section."""

    def test_start_guide(self):
        self.assertIn("rewrite in that same turn every line the answer changes: stage, activity, "
                      "pending question, next action, any “not yet approved”. A note added below "
                      "doesn't fix a line above that still says waiting.", read(REFS / "start.md"))


class SkillLimits(unittest.TestCase):
    def test_description_and_body_fit(self):
        text = SKILL.read_text(encoding="utf-8")
        description = re.search(r'^description: "(.*)"$', text, re.M).group(1)
        self.assertLessEqual(len(description), 1024)
        self.assertLessEqual(len(text.splitlines()), 500)


if __name__ == "__main__":
    unittest.main()
