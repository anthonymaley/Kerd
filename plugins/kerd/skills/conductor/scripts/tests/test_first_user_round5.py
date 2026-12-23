"""Conductor and guide wording from the simulated non-developer walkthrough on
released 0.197.0 (first-user round 5, 2026-11-14): new findings 3, 5 and 7.
Each test pins one rule as phrase checks on whitespace-flattened text: it checks
the wording is present, not that a model follows it.
"""
from pathlib import Path
import unittest

REPO = Path(__file__).resolve().parents[4]
CONDUCTOR = REPO / "skills" / "conductor"
SKILL = CONDUCTOR / "SKILL.md"
REFS = CONDUCTOR / "references"
GUIDE = REPO / "docs" / "guide" / "getting-started.md"


def flat(text):
    return " ".join(text.split())


def read(path):
    return flat(path.read_text(encoding="utf-8"))


class NeverDenyAWordItUsed(unittest.TestCase):
    """New 3: a progress line said "whether there's a remote"; asked what a remote
    is, Kerd replied "I didn't say that word to you earlier"."""

    def test_words_are_explained_not_denied(self):
        self.assertIn("Asked about a word, explain it plainly and answer the worry behind it. Never "
                      "say Kerd did or did not use it", read(SKILL))
        self.assertIn("never commit, uncommitted, “saved to git”, push, branch, remote or working "
                      "tree, in progress lines too", read(REFS / "start.md"))


class SaveHowTheyWantIt(unittest.TestCase):
    """New 5: "keep the technical stuff out of my way" was saved nowhere, so the
    next sitting opened on a stage label."""

    def test_template_and_rule(self):
        start = read(REFS / "start.md")
        self.assertIn("# Work: <outcome> How they want it: <their words and the date", start)
        # Codex round 2: either direction is saved, only their own words, replaced when they change.
        self.assertIn("Save a preference they stated, less detail or more (“show me the commands”), in "
                      "their words and dated, on the sketchbook's `How they want it:` line the same turn; "
                      "it stays when the stage changes, and a new wish replaces it.", start)
        # Codex round 3: a self-description is never saved as a preference.
        self.assertIn("“I'm not a developer” or your own impression shapes this sitting's words but is "
                      "never saved.", start)
        # Codex round 1: the line is followed as written, so a wish for MORE detail is too.
        self.assertIn("On existing work, read that line right after your plain opening "
                      "sentence and follow it as written from then on: a line asking for more detail gets more, not the plain "
                      "line above.", start)


class GuidePromptsMatchAFirstArrival(unittest.TestCase):
    """New 7: the guide showed where_we_are.py and handoff.py and promised git
    prompts; a first arrival asked for the guide read, roll_status.py and
    where_we_are.py, and no git command prompted."""

    def test_guide(self):
        guide = read(GUIDE)
        self.assertNotIn("three kinds of thing", guide)
        self.assertIn("**A quick status check.**", guide)
        self.assertIn("skills/switch/scripts/roll_status.py --project", guide)
        self.assertIn("skills/switch/scripts/where_we_are.py", guide)
        self.assertIn("Those usually run without a prompt", guide)
        section = guide.split("## Permission prompts", 1)[1].split("## Your first sitting", 1)[0]
        self.assertNotIn("handoff.py ...", section)
        self.assertNotIn("**Git checks.**", section)


if __name__ == "__main__":
    unittest.main()
