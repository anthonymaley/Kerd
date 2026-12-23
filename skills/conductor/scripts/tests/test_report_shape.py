"""Guards the shape of Conductor's reports: three opening lines, then five items.

Every report opens with Found, Needs you and Unsure (agreed 2026-11-03), replacing
the earlier result-first, position-second pair; where the work stands folds into Found.

A correction of Conductor's own earlier claim is part of the result, not a sixth item.

SKILL.md states the rules a report of work follows and keeps the two guards that stop
the shape costing anything: the display cap never limits what is read, checked or
recorded, and a limit or failed check still appears. The concert guide shows one report
in shape, and the finish guide uses the same three lines. This checks that the wording and
its anchors are present, not that a model follows them; only a real sitting or an
independent reader shows that.
"""
from pathlib import Path
import unittest

REPO = Path(__file__).resolve().parents[4]
CONDUCTOR = REPO / "skills" / "conductor"
SKILL = CONDUCTOR / "SKILL.md"
CONCERT = CONDUCTOR / "references" / "execution.md"
FINISH = CONDUCTOR / "references" / "finish.md"


def flat(text):
    """Whitespace-normalized text, so a rewrap of the prose is not a rule change."""
    return " ".join(text.split())


class ReportShapeTests(unittest.TestCase):
    def section(self):
        text = SKILL.read_text(encoding="utf-8")
        start = text.index("### The shape of every report")
        end = text.index("## Open one file when")
        self.assertLess(start, end)
        return flat(text[start:end])

    def test_the_section_states_all_the_rules(self):
        section = self.section()
        for rule in (
            "Every report of work (a return, a batch, a review, the finish) opens with three labelled lines",
            "**Found:** what they have now or what was decided, where to look, and where the work stands.",
            "**Needs you:** the decision or approval needed, or \u201cnothing\u201d.",
            "**Unsure:** what you are not sure of in this result, in one line",
            "at most five items, the most important first",
            "A list the person asked for in full is shown in full.",
            "One thing at a time: a side finding gets one line at the end",
            "Taking back something you told them goes in Found too: what you said, what is true, what it changes.",
            "Before sending, read only the three lines and the last line: they must say enough alone, or be rewritten.",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, section)

    def test_a_single_job_restates_where_it_stands(self):
        """The position line was missing in 10 of 10 runs (unattended-sweep evidence,
        report-shape.md); it now folds into Found and is still restated every time."""
        self.assertIn(
            "Even a single job says where it stands: \u201cDone and committed locally, not pushed; "
            "next: the output options.\u201d",
            flat(CONCERT.read_text(encoding="utf-8")),
        )
        self.assertNotIn("Second line: where the work stands", self.section())
        self.assertNotIn("read only the first line and the last line", self.section())

    def test_tidying_the_finished_item_is_not_the_next_item(self):
        """Two of two finishes offered to tidy the finished item (report-shape.md, proposal 2)."""
        text = FINISH.read_text(encoding="utf-8")
        finish = flat(text[text.index("## One clear finish"):text.index("## Put the work down")])
        self.assertIn("Tidying the record of the item just finished is not the next item.", finish)

    def test_the_display_cap_never_limits_what_is_kept(self):
        section = self.section()
        self.assertIn("the rest goes in the sketchbook with a link, and nothing is dropped", section)
        self.assertIn("This limits what is shown, never what is read, checked or admitted", section)

    def test_shape_does_not_license_hiding_a_limit_or_a_blocker(self):
        section = self.section()
        self.assertIn("a failed check, a limit or an unverified claim still appears", section)
        self.assertIn("unless it blocks the work or risks harm; then it goes in Found, beside the result", section)

    def test_a_report_in_shape_is_shown(self):
        text = CONCERT.read_text(encoding="utf-8")
        example = text[text.index("A returned batch, in the shape"):text.index("The grid, Fit lines, `Change read")]
        intro, body = example.split("\n\n", 1)
        self.assertNotIn("**Found:**", intro)
        # The whole example, not only its quoted lines: anything shown outside the quote counts.
        loose = [line for line in body.splitlines() if line.strip() and not line.startswith(">")]
        self.assertEqual(loose, [])
        body = "\n".join(line[1:].strip() for line in body.splitlines())
        # The example itself leads with the result, not the grid.
        self.assertTrue(body.startswith("**Found:** the README is rebuilt"))
        self.assertIn("**Needs you:** nothing.", body)
        self.assertLess(body.index("**Found:**"), body.index("**Needs you:**"))
        self.assertLess(body.index("**Needs you:**"), body.index("**Unsure:**"))
        self.assertLess(body.index("**Unsure:**"), body.index("Change read \u00b7"))
        self.assertNotIn("| Task |", body)
        self.assertIn("come after the three lines, never before them", flat(text))

    def test_a_decision_in_needs_you_is_the_bubble(self):
        section = self.section()
        self.assertIn(
            "When Needs you names a decision, the turn ends on a bubble asking exactly that, in the same words",
            section,
        )
        self.assertIn(
            "When it is \u201cnothing\u201d, the turn carries on or ends on a named wait or a quiet ending "
            "(agreed completion, a pause they asked for, Switch Out's box). Never invent work or a wait to fill it.",
            section,
        )

    def test_the_finish_uses_the_same_lines(self):
        self.assertIn("Use the three lines, then at most five items", flat(FINISH.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
