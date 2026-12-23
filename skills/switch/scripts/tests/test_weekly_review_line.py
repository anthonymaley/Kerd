"""Switch In offers the weekly review as one Open work line when it is due.

Agreed with Anthony on 2026-11-03: none, or a newest record 7 days old or more, adds
a single Open work line that runs as a Conductor route. Since 2026-11-27 a due review
leads at the first sitting after it falls due each week: in 34 arrivals across four
projects it had never been recommended and never picked. Since the 2026-11-13
first-user walkthrough the line waits for history (3+ session logs, 7+ days) and is
named as Kerd's look back, not a "weekly review" meeting.

The arrival script works out the line and whether it leads (test_arrive.py runs those
rules). This checks that the guides use the script's answer and that the by-hand
route still carries the rules, not that a model follows them.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
SWITCH = ROOT / "skills/switch"


def flat(rel):
    return " ".join((SWITCH / rel).read_text(encoding="utf-8").split())


class WeeklyReviewLineTests(unittest.TestCase):
    def test_in_uses_the_scripts_line_and_works_nothing_out(self):
        text = flat("references/in.md")
        for phrase in (
            "**Weekly review.** Unless it is none or unknown, its line goes in Open work once, as printed, "
            "and always in the picker; picked, Conductor runs it.",
            "When `Weekly review leads` is yes it is the recommendation, ahead of everything, and what would "
            "have led is the picker's first other option.",
            "Otherwise it is never recommended.",
            "the script settles the name, review dates, staleness and first arrival",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)
        for gone in ("7 days", "session logs", "14+", "Weekly review: never run"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, text)

    def test_the_facts_it_reads_are_the_scripts(self):
        script = (SWITCH / "scripts/arrive.py").read_text(encoding="utf-8")
        self.assertIn('facts["Weekly review"], facts["Weekly review leads"]', script)
        self.assertIn('REVIEW_LINE = "Kerd\'s look back at recent sessions (weekly review): "', script)

    def test_by_hand_the_rules_still_hold(self):
        text = flat("references/in-blocked.md")
        for phrase in (
            "no line with fewer than 3 dated logs in `kivna/sessions/`, or less than 7 days since the first "
            "Kerd record (the oldest log, or the first commit of `CONTEXT.md` when older)",
            "look at the newest dated name in `notes:weekly-review/` when `work_notes` is set, else "
            "`docs/work/weekly-review/`",
            "None, or 7 days old or more, gives one line: “Kerd's look back at recent sessions (weekly "
            "review): last one N days ago”, or “never run”.",
            "It leads only when no session log is dated on or after its latest due day, counted every 7 days "
            "from the newest review, or from the oldest log when there is none.",
            # Review round 1, item 2: a failed read must not become "never run".
            "A look that failed is unknown, so no line.",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_conductor_says_the_same(self):
        conductor = " ".join((ROOT / "skills/conductor/SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn("recommends first at the first sitting after it falls due each week", conductor)
        self.assertTrue((ROOT / "skills/conductor/references/weekly-review.md").is_file())


if __name__ == "__main__":
    unittest.main()
