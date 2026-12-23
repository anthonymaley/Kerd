"""A finished revision of delivered work ends in Switch Out, in the same turn.

First-user round 6 (a simulated first-user walkthrough, Proposal 2; sitting-2 reruns
2026-11-21): 0 of 4 revisions of an accepted brief ran Out; two ended with no
question, two asked "Put this down for today…?" though Claude Code can start Out.
A handoff saying "Edit launch-brief.md only" also kept Kerd's records out. The rule
is pinned once, in Conductor's finish guide, which SKILL.md's table opens for a requested
change to delivered work; the eval case is evals/conductor-revision-out. These check the words, not that a model follows them.
"""
from pathlib import Path
import unittest

REPO = Path(__file__).resolve().parents[4]
CONDUCTOR = REPO / "skills" / "conductor"

RULE = (
    "A requested change to delivered work is finished when the change is made and shown; then, "
    "while these conditions hold (nothing else outstanding, remaining authorized work first, a "
    "draft not yet accepted waits for acceptance, a request to keep the session open holds, this "
    "session owns the Out), run `/kerd:switch out` in that same turn after a short Found line, "
    "unasked. A handoff that limits which files the work edits never limits Out, and Out keeps its "
    "own save authority: it still asks before saving the person's own files."
)
# Codex review of 45636539..9e111bc0 (High): the sentence read as overriding the rules
# around it. Each condition it stays subject to is named in it.
CONDITIONS = (
    "nothing else outstanding", "remaining authorized work first",
    "a draft not yet accepted waits for acceptance", "a request to keep the session open holds",
    "this session owns the Out", "Out keeps its own save authority",
    "it still asks before saving the person's own files",
)
FALLBACK = "`> 💬 **<Project>: put this down for today with /kerd:switch out?** Yes = your place is saved for next time · No = the session stays open`"


def flat(text):
    return " ".join(text.split())


def section(text, start, end):
    return flat(text[text.index(start):text.index(end)])


class RevisionEndsInOut(unittest.TestCase):
    def test_the_finish_guide_carries_it_once(self):
        text = (CONDUCTOR / "references" / "finish.md").read_text(encoding="utf-8")
        self.assertEqual(flat(text[text.index("## Put the work down"):]).count(RULE), 1)
        everything = [CONDUCTOR / "SKILL.md", *sorted((CONDUCTOR / "references").glob("*.md"))]
        self.assertEqual(sum(flat(p.read_text(encoding="utf-8")).count(RULE) for p in everything), 1)

    def test_skill_opens_the_finish_guide_for_a_revision(self):
        text = (CONDUCTOR / "SKILL.md").read_text(encoding="utf-8")
        row = [line for line in text.splitlines() if "(references/finish.md)" in line]
        self.assertEqual(len(row), 1)
        self.assertIn("a requested change to delivered work is made. Open it before the last report", row[0])
        self.assertIn("finished work ends in `/kerd:switch out`, run by you, unasked", row[0])

    def test_it_stays_subject_to_the_surrounding_conditions(self):
        for condition in CONDITIONS:
            with self.subTest(condition=condition):
                self.assertIn(condition, RULE)
        # The unasked Out comes only after the conditions, never before them.
        self.assertLess(RULE.index("while these conditions hold"), RULE.index("run `/kerd:switch out`"))

    def test_put_down_question_stays_only_for_hosts_without_a_skill_start(self):
        guide = flat((CONDUCTOR / "references" / "finish.md").read_text(encoding="utf-8"))
        self.assertEqual(guide.count(FALLBACK), 1)
        before = guide[:guide.index(FALLBACK)]
        self.assertTrue(before.rstrip().endswith("Where the host gives no way to start the skill, the turn "
                                        "ends on the one question"))
        # The new rule comes before the fallback, so the run-it-yourself case is read first.
        self.assertLess(guide.index(RULE), guide.index(FALLBACK))


if __name__ == "__main__":
    unittest.main()
