"""Restate, don't repeat, and every ask a clear bubble (0.207.0, 2026-11-29; replaced 0.205.0's marked
NEEDS YOU / STILL NEEDS YOU endings and one-line restatements, which replaced Ask once).

The person (2026-11-29 09:32): "i think we need better question prompts still"; 09:45: "the question
needs to be clear, if there are choices, just show a picker". An open question's decision block is
shown once; while it waits, every later turn ends on its same full bubble (and picker where the answer
belongs in this window), never a one-line summary, never a time or a pointer. A turn needing the person
ends with one bubble per item; there is no NEEDS YOU text block. A scheduled check with nothing new ends
on one line naming the next check, followed by any open question's bubble with no picker.
Switch In's fixed arrival question and the decision block's first asking are untouched.
This checks presence and placement of the wording, not that a model follows it.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[4]
SKILLS = ROOT / "skills"
CONDUCTOR = SKILLS / "conductor" / "SKILL.md"
SWITCH = SKILLS / "switch" / "SKILL.md"
AGENT = SKILLS / "agent" / "SKILL.md"
IN = SKILLS / "switch" / "references" / "in.md"
# The detail moved from journey.md to questions.md when Conductor was split by stage.
QUESTIONS = SKILLS / "conductor" / "references" / "questions.md"
FINISH = SKILLS / "conductor" / "references" / "finish.md"
README = ROOT / "README.md"

RULE = (
    "**Restate, don't repeat:** a question's decision block is shown once. Whenever an open question is "
    "still waiting in a later turn, the turn ends on its same full bubble, written out again (and its "
    "picker where the answer belongs in this window), never a one-line summary, never “asked 10:20” and "
    "never a pointer to scroll back; the decision block comes again only when a fact behind it changes, "
    "then as a fresh question. A scheduled or recurring check that finds nothing new ends on one line "
    "naming the next check, never a new question; when one is open, its full bubble follows that line, "
    "with no picker, so the loop never holds (“Nothing new · next check 14:05”, then the bubble). "
    "Switch In's question belongs to an arrival the person started; an arrival a scheduled or automatic "
    "run starts asks nothing new: it ends on a named wait line followed by the full bubble of any "
    "question still open, with no picker — see [restate, don't repeat]({link}). "
    "**Turn endings:** a turn that needs the person ends with one bubble per item waiting on them, each "
    "written out in full, then the picker where it applies; there is no `NEEDS YOU` text block, the "
    "bubble is the marker; every other turn ends “Nothing needs you” plus what happens next, or a named "
    "wait. Quiet endings (Switch Out's box, agreed completion) stay. This session sets and clears only "
    "its own label: when its turn ends needing the person, run `python3 <conductor skill "
    "dir>/scripts/needs.py set --project <project> \"<short label>\"`; when the answer arrives or "
    "nothing needs them, `needs.py clear --project <project>`."
)

OLD_FORMS = ("▌ NEEDS YOU", "▌ STILL NEEDS YOU", "one-line restatement",
             "state the question itself in one line with what yes does")


def flat(text):
    return " ".join(text.split())


def read(path):
    text = path.read_text(encoding="utf-8")
    if path == IN:
        # Switch In is one guide plus the ones it opens for a flag; the rule may sit in any of them.
        text = "\n".join(p.read_text(encoding="utf-8") for p in [IN, *sorted(IN.parent.glob("in-*.md"))])
    return flat(text)


def guide_section(heading):
    text = QUESTIONS.read_text(encoding="utf-8")
    start = text.index(heading + "\n")
    rest = text[start + len(heading) + 1:]
    end = re.search(r"^#{2,3} ", rest, re.M)
    return flat(rest[:end.start()] if end else rest)


class RestateRuleTests(unittest.TestCase):
    def test_conductor_switch_and_agent_carry_the_same_rule(self):
        for path, link in ((CONDUCTOR, "references/questions.md#restate-dont-repeat"),
                           (SWITCH, "../conductor/references/questions.md#restate-dont-repeat"),
                           (AGENT, "../conductor/references/questions.md#restate-dont-repeat")):
            with self.subTest(skill=path.parent.name):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(text.count(RULE.format(link=link)), 1)

    def test_rule_sits_with_the_question_form_before_must_hold(self):
        for path in (CONDUCTOR, SWITCH, AGENT):
            with self.subTest(skill=path.parent.name):
                body = path.read_text(encoding="utf-8").split("\n---\n", 1)[1]
                paragraphs = [p for p in body.split("\n\n") if p.strip()]
                deciding = next(i for i, p in enumerate(paragraphs)
                                if p.startswith("**Putting a decision to the person:**"))
                self.assertTrue(paragraphs[deciding + 1].startswith("**Restate, don't repeat:**"))
                self.assertLess(body.index("**Restate, don't repeat:**"), body.index("\n## "))

    def test_the_old_one_line_and_marked_forms_are_gone_from_every_skill(self):
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            text = path.read_text(encoding="utf-8")
            for old in OLD_FORMS:
                with self.subTest(skill=path.parent.name, old=old):
                    self.assertNotIn(old, text)

    def test_report_ending_shows_the_same_bubble_again(self):
        skill = read(CONDUCTOR)
        self.assertIn("its decision block once: one already asked and unanswered ends the turn on the "
                      "same full bubble again", skill)

    def test_conductor_stays_under_the_limit(self):
        """Room was made by tightening: the whole file (frontmatter too) stays at 500 lines or fewer."""
        text = CONDUCTOR.read_text(encoding="utf-8")
        self.assertLessEqual(len(text.splitlines()), 500)
        self.assertLess(len(text.split("\n---\n", 1)[1].splitlines()), 500)


class RestateGuideTests(unittest.TestCase):
    def setUp(self):
        self.section = guide_section("### Restate, don't repeat")

    def test_the_guide_section_exists_and_is_listed(self):
        text = QUESTIONS.read_text(encoding="utf-8")
        self.assertIn("- [Restate, don't repeat](#restate-dont-repeat): an open question is restated "
                      "as its full bubble, never one line;", text)
        self.assertIn('<a id="ask-once"></a>', text)
        self.assertLess(text.index("## Question surface and host adaptation"), text.index("### Restate, don't repeat"))

    def test_restated_as_the_full_bubble_never_a_line_time_or_pointer(self):
        for phrase in ("A question's decision block is shown once.",
                       "the turn ends on the same full bubble, written out again",
                       "never a one-line summary, never “asked 10:20” and never a pointer to scroll back",
                       "Put the decision block in full again only when a fact behind it changes",
                       "Then it is a fresh question, with its block, saying what changed.",
                       "Time passing is not a changed fact, and neither is a new turn, a roll or a new "
                       "report."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.section)

    def test_turn_endings_have_no_marked_block(self):
        for phrase in ("ends with one bubble per item waiting on them, each written out in full, "
                       "followed by the picker where it applies",
                       "There is no `NEEDS YOU` / `STILL NEEDS YOU` text block: the bubble is the marker",
                       "Every other turn ends with “Nothing needs you” plus what happens next",
                       "The quiet endings stay as they are: Switch Out's closing box and an agreed completion.",
                       "scripts/needs.py set --project <project> \"<short label>\"",
                       "`needs.py clear --project <project>`"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.section)
        self.assertNotIn("Precedence: a scheduled", flat(QUESTIONS.read_text(encoding="utf-8")))

    def test_a_quiet_scheduled_check_carries_the_bubble_without_a_picker(self):
        self.assertIn("finds nothing new ends on one line naming the next check and when it runs "
                      "(“Nothing new; next check 14:05.”), never a new question and never a repeat of "
                      "the decision block. When a question is open, that line is followed by its full "
                      "bubble, with no picker, so the loop never holds on an answer", self.section)

    def test_fixed_questions_and_the_first_asking_are_untouched(self):
        self.assertIn("Switch In's question belongs to an arrival the person started: they ran Switch "
                      "In, so its question answers their own request and is not a repeat.", self.section)
        self.assertIn("An arrival a scheduled or automatic run starts asks nothing new: it ends on a named "
                      "wait line followed by the full bubble of any question still open, with no picker, "
                      "the same order as a quiet scheduled check.", self.section)
        self.assertIn("Nothing follows Switch Out's box: a question still open at Out is its full bubble "
                      "placed just above the box", self.section)
        self.assertIn("Switch In’s fixed “Start a Conductor session?” stays as it is.", read(QUESTIONS))
        self.assertIn("A question still waiting from an earlier sitting is not dropped at arrival",
                      self.section)
        self.assertIn("its full bubble is placed just above the box and the box's next step names it",
                      flat((SKILLS / "switch" / "references" / "out.md").read_text(encoding="utf-8")))
        self.assertIn("a question still waiting on the person from an earlier sitting is one of them",
                      read(IN))
        self.assertIn("A question still waiting on the person is never omitted from the screen and always "
                      "has a picker option, ahead of the other open items, labelled “Answer: <its "
                      "question>”", read(IN))
        self.assertIn("the answer is recorded as a fact, not a work choice", read(IN))
        self.assertIn("The picker's four places go in this order: the recommendation, up to two waiting "
                      "questions, the weekly review line when shown", read(IN))
        self.assertIn("A third or later waiting question stays on screen in Open work, is answered by "
                      "typing, and leads the next arrival's picker.", read(IN))
        self.assertIn("it never appears without the block above it the first time it is asked, or when a "
                      "fact behind it changes", read(QUESTIONS))
        self.assertIn("A declined Switch Out is not asked again as filler", read(FINISH))
        self.assertIn("The screen ends on the single question, as a bold speech-bubble blockquote", read(IN))

    def test_with_a_chief_of_staff_the_table_never_replaces_asking_here(self):
        self.assertIn("goes in the project's `### Asks` table through `cos.py ask`, never by hand",
                      self.section)
        self.assertIn("The table never replaces asking here: the person is still asked once, in this "
                      "window.", self.section)

    def test_switch_in_ruling_on_automatic_arrivals(self):
        guide = read(IN)
        self.assertIn("The question belongs to an arrival the person started. An arrival a scheduled or "
                      "automatic run starts asks nothing new: set `\"automatic\": true` in the summary, "
                      "which leaves every arrival question off the screen, the first-arrival one included",
                      guide)
        self.assertIn("and no picker follows. After the unchanged screen, in the caller's own lines, "
                      "end on a named wait line followed by the full bubble of any question still open, "
                      "with no picker", guide)
        self.assertIn("For an ordinary arrival the person started, the complete stdout", guide)
        self.assertIn("On an ordinary arrival, where the host offers a native picker", guide)
        self.assertIn("`\"automatic\": true` appears only when a scheduled or automatic run, not the "
                      "person, started the arrival", guide)
        self.assertIn("Ordinary In always supplies this question", guide)

    def test_report_and_finish_endings_point_at_it(self):
        # The report shape moved into SKILL.md, whose own restate rule sits above it.
        self.assertIn("the turn ends on a bubble asking exactly that, in the same words, its decision block "
                      "once: one already asked and unanswered ends the turn on the same full bubble again",
                      read(CONDUCTOR))
        for path in sorted((SKILLS / "conductor" / "references").glob("*.md")):
            for old in OLD_FORMS[:3]:
                with self.subTest(guide=path.name, old=old):
                    self.assertNotIn(old, read(path))

    def test_feed_is_per_session(self):
        self.assertIn("`needs.py set` refuses without a session id", self.section)
        self.assertIn("shows this session's question plus the Asks table's open rows", self.section)

    def test_readme_describes_the_rule(self):
        readme = read(README)
        what = readme[readme.index("## What Kerd lets you do"):readme.index("## What it writes")]
        for phrase in ("**Every question is a clear bubble, with a picker when you're choosing.**",
                       "readable without scrolling back", "a picker follows with the recommendation first",
                       "never one line and never \"asked 10:20\"", "Nothing needs you",
                       "\"💬 Needs you\" item in the status line", "set on this machine at release"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, what)
        self.assertNotIn("STILL NEEDS YOU", what)


class BubbleFormTests(unittest.TestCase):
    """The bubble stands on its own, and a choice gets a picker (2026-11-29 09:45)."""

    def setUp(self):
        self.surface = guide_section("## Question surface and host adaptation")

    def test_the_bubble_names_project_window_and_outcomes(self):
        self.assertIn("`> 💬 **<Project>: <the question>? (answer in <window>)** Yes = <what happens> · "
                      "No = <what happens>`", self.surface)
        for phrase in ("**The bubble stands on its own.**", "No internal labels",
                       "an open question (a missing fact, “What should the export show?”) has none",
                       "Krutho: should the Mac app send the \"got it\" receipt"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.surface)

    def test_a_choice_gets_a_picker_in_the_same_turn(self):
        for phrase in ("**A picker whenever the person is choosing.**",
                       "(`AskUserQuestion` in Claude Code) follows the bubble in the same turn",
                       "The recommendation is the first option, marked “(Recommended)”",
                       "One bubble and one picker question per item waiting on the person",
                       "never holds its loop on a picker",
                       "every item still gets its bubble, the most urgent first",
                       "a later restatement is the bubble alone",
                       "An open question with no options in hand (a missing fact) takes no picker."):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.surface)

    def test_every_skill_entry_point_states_the_bubble_and_picker(self):
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            text = flat(path.read_text(encoding="utf-8"))
            if "**Asking the person:**" not in text:
                continue
            with self.subTest(skill=path.parent.name):
                self.assertIn("standing on its own: the subject in product words, no internal labels, "
                              "nothing that needs the scrollback", text)
                self.assertIn("the host's native picker follows the bubble in the same turn", text)


if __name__ == "__main__":
    unittest.main()
