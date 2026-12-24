"""Guards Kerd's written question form: `> 💬 **The question?**` as the last prose line.

Every skill entry point carries the shared rule, including the clause allowing a
native picker to follow the bubble, and links to Conductor's question surface; the
legacy forms it replaced, and the withdrawn picker ban, do not come back. This checks
written structure and known legacy text, not model behavior or pronoun semantics.
"""
from pathlib import Path
import re
import unittest

REPO = Path(__file__).resolve().parents[4]
SKILLS = REPO / "skills"
# The detail moved from journey.md to questions.md when Conductor was split by stage.
QUESTIONS = SKILLS / "conductor" / "references" / "questions.md"
ANCHOR = "question-surface-and-host-adaptation"
QUESTION_CONTEXT_RULE = (
    "**Putting a decision to the person:** a consequential question — its answer commits to work, "
    "spends real effort, releases or deletes something, or reverses a ruling — comes after a "
    "decision block: Problem, Facts (with how we know the problem is real and how strong that "
    "evidence is), Known options (or \u201cneeds study\u201d), Recommendation, Why, Cost, What we "
    "lose, Input (who else checked it, or nobody yet). Its bubble is the Recommendation sentence "
    "ending \u201c— approve?\u201d, every operation included, or one genuine question the "
    "recommendation depends on; never a smaller or softer question than the real decision, and "
    "never without the block the first time it is asked (a later restatement is the bubble alone). A factual question or a small, "
    "easily undone step stays one line — see [the question form]({link})."
)


def flat(text):
    """Whitespace-normalized text, so a rewrap of the prose is not a rule change."""
    return " ".join(text.split())


LEGACY = (
    "bounded card",
    "plain-text question",
    "answer panel",
    "email-forward blockquote",
    "email-style blockquote",
    "no native picker or multi-select control replaces the bubble",
    "Fix all? [",
    "> Where is your Obsidian vault?",
    "💬 **Fix all of these?**",
)


class QuestionFormTests(unittest.TestCase):
    def test_every_skill_entry_point_carries_the_rule_and_link(self):
        entries = sorted(SKILLS.glob("*/SKILL.md"))
        self.assertEqual(len(entries), 8)
        for path in entries:
            with self.subTest(skill=path.parent.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("**Asking the person:**", text)
                self.assertIn("`> 💬 **<Project>: the question? (answer in <window>, when not this one)** Yes = <what happens> · No = <what happens>`", text)
                self.assertIn("a genuine question is open (\u201cWhat should it show?\u201d), never \u201cX, or Y?\u201d", text)
                self.assertIn("questions.md#" + ANCHOR, text)
                relative_questions = (
                    "references/questions.md"
                    if path.parent.name == "conductor"
                    else "../conductor/references/questions.md"
                )
                expected = QUESTION_CONTEXT_RULE.format(
                    link=relative_questions + "#" + ANCHOR
                )
                self.assertEqual(text.count(expected), 1)

    def test_a_check_asks_whether_the_stated_result_happened(self):
        """Static wording guard; it does not prove a model follows the form."""
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            with self.subTest(skill=path.parent.name):
                self.assertIn(
                    "a check the person runs, its expected result already written above, asks whether that result happened",
                    path.read_text(encoding="utf-8"),
                )
        prose = flat(QUESTIONS.read_text(encoding="utf-8"))
        for phrase in (
            "the bubble asks whether it did, naming that result",
            "it reads as a pop quiz and makes the person report detail the session knows",
            "On a no, ask what they saw.",
            "A genuine unknown, where the session cannot say what to expect, keeps its open question.",
        ):
            self.assertIn(phrase, prose)

    def test_the_linked_section_states_the_decision_block(self):
        """Static wording guard; it does not prove a model follows the form."""
        prose = flat(QUESTIONS.read_text(encoding="utf-8"))
        for phrase in (
            "it is open, never a two-way pick",
            "is put as a **decision block** immediately above its bubble",
            "including how we know the problem is real and how strong that evidence is",
            "Options are facts about the terrain, not choices handed over.",
            "Problem, Recommendation, Why, Cost and What we lose are always present",
            "Nothing unrelated intervenes between that block and the bubble",
            "**The bubble never loads the answer.**",
            "it never asks something smaller or softer than the real decision",
            "it never appears without the block above it",
            "it does not need a ceremonial block",
            "the Recommendation and the bubble still carry exactly one proposal",
            "Switch In's arrival is exempt from the decision block:",
            "choosing work opens Shape for it only",
            "block's Recommendation sentence ending **“— approve?”**",
            "After an approval bubble the picker carries the approval and its "
            "refusal, each saying what happens",
            "never the Known options, which are facts rather than a menu",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(flat(phrase), prose)
        labels = ["**Problem:**", "**Facts:**", "**Known options:**", "**Recommendation:**",
                  "**Why:**", "**Cost:**", "**What we lose:**", "**Input:**"]
        positions = [prose.index(label) for label in labels]
        self.assertEqual(positions, sorted(positions), "labels must keep the template's order")

    def test_the_old_capsule_rule_does_not_return(self):
        """The capsule let the bubble restate the proposal as its own yes/no."""
        for path in sorted(SKILLS.rglob("*.md")):
            if "archive" in path.parts:
                continue
            text = flat(path.read_text(encoding="utf-8"))
            for legacy in ("Keeping the decision with the question",
                           "name the concrete action and target in the bubble",
                           "The bubble names the concrete action and target"):
                with self.subTest(file=str(path.relative_to(REPO)), legacy=legacy):
                    self.assertNotIn(flat(legacy), text)

    def test_the_linked_section_exists_and_shows_the_form(self):
        text = QUESTIONS.read_text(encoding="utf-8")
        headings = {re.sub(r"[^a-z0-9 -]", "", h.lower()).strip().replace(" ", "-")
                    for h in re.findall(r"^## (.+)$", text, flags=re.M)}
        self.assertIn(ANCHOR, headings)
        # An approval bubble carries its outcomes; an open question has none.
        self.assertRegex(text, r"(?m)^> 💬 \*\*[^*]+ — approve\?\*\* Yes = .+ · No = .+$")
        for line in re.findall(r"(?m)^> 💬 \*\*.+$", text):
            if "approve?**" in line:
                with self.subTest(approval=line[:60]):
                    self.assertRegex(line, r" Yes = .+ · No = .+$")
        # Exact prose, compared whitespace-normalized so a rewrap is not a failure.
        prose = flat(text)
        for phrase in (
            "It holds one of two questions",
            "the last prose line of the message, with the block above it as ordinary Markdown",
            "the host's native picker (`AskUserQuestion` in Claude Code) follows the bubble in the same turn",
            "never replaces or precedes the bubble",
            # The two bounds that stop a picker becoming a menu or widening consent.
            "never narrows a question meant to stay open",
            "never broadens what an approval",
            "the free-form answer always stays open",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(flat(phrase), prose)

    def test_every_skill_entry_point_carries_the_picker_clause(self):
        """The bubble rule alone is not the whole rule: a choice gets a picker (0.207.0)."""
        entries = sorted(SKILLS.glob("*/SKILL.md"))
        self.assertGreaterEqual(len(entries), 8)
        for path in entries:
            with self.subTest(skill=path.parent.name):
                prose = flat(path.read_text(encoding="utf-8"))
                self.assertIn("the last prose line of the message", prose)
                self.assertIn(
                    flat(
                        "when the person is choosing (yes/no and approvals included), the "
                        "answer belongs in this window, the host has a picker, the turn is not "
                        "a scheduled or automatic run and nothing is running, awaited or due (an open "
                        "picker holds back messages and finished jobs; this limits every picker Kerd's "
                        "guides name; the bubble is restated each turn and its picker returns once nothing "
                        "is outstanding), the host's native picker follows the "
                        "bubble in the same turn, carrying those same options each with its "
                        "outcome, the recommendation first and marked, a free-form answer "
                        "always open, never replacing or preceding it"
                    ),
                    prose,
                )

    def test_options_in_hand_are_listed_and_the_bubble_asks_about_the_recommendation(self):
        """Standing ruling 2026-10-06: never ask bare when options are in hand; the bubble
        then asks about the recommendation, not an open question that ignores the list
        (Anthony 2026-10-06 11:41, "why ask an opposing question after listing option?")."""
        clause = flat(
            "when options are in hand (open work, known routes, candidates), list them "
            "above the question with one recommendation; a question that chooses among them "
            "(which work, which route) asks about that recommendation (“Start with the export "
            "fix?”), never an open question that ignores the list, while a missing fact, a "
            "pick-several choice and Switch In’s fixed arrival question keep their own "
            "question; ask with no list only when none are in hand"
        )
        for path in sorted(SKILLS.glob("*/SKILL.md")):
            with self.subTest(skill=path.parent.name):
                self.assertIn(clause, flat(path.read_text(encoding="utf-8")))
        questions = flat(QUESTIONS.read_text(encoding="utf-8"))
        self.assertIn(flat("When the question chooses among them (which work, which route), the "
                           "bubble asks about that recommendation (“Start with the export fix?”); "
                           "an open question after the list reads as ignoring it."), questions)
        # Codex review 2026-10-06 11:51: options never settle a missing fact; the
        # preserved exceptions are pinned so the rule cannot swallow them.
        for kept in ("Options do not settle a missing fact: a fact the work needs still gets its "
                     "actual question, a pick-several choice still asks which, and Switch In’s "
                     "fixed “Start a Conductor session?” stays as it is.",
                     "A missing fact still needs its actual question, not confirmation of a guess."):
            self.assertIn(flat(kept), questions)
        self.assertIn(flat("Ask with no list only when none are in hand."),
                      questions)
        sites = {
            SKILLS / "conductor" / "references" / "start.md":
                "list it above the bubble with one recommendation and ask about that "
                "recommendation instead (“Start with <it>?”)",
            SKILLS / "conductor" / "references" / "understanding.md":
                "While no work is chosen yet and recorded candidate work exists, list it with one "
                "recommendation and ask about that recommendation instead (“Start with <it>?”). "
                "Once work is chosen, an unclear outcome for it still gets the open question; "
                "other candidates do not turn it back into a work choice.",
        }
        for path, phrase in sites.items():
            with self.subTest(outcome_site=path.name):
                text = flat(path.read_text(encoding="utf-8"))
                self.assertIn(flat(phrase), text)
        self.assertIn("and wait. Write no guessed brief.", flat((SKILLS / "conductor" / "references" / "start.md").read_text(encoding="utf-8")))

    def test_the_arrival_bubble_may_carry_a_picker(self):
        """Switch's arrival is the most-asked Kerd question; its picker allowance
        was withdrawn once by mistake. Switch's In guide states it; Conductor's question
        guide points there instead of keeping a second copy."""
        questions = flat(QUESTIONS.read_text(encoding="utf-8"))
        self.assertIn("Its screen and picker are Switch's own ([the arrival]"
                      "(../../switch/references/in.md#welcome-back-the-screen-summary)).", questions)
        in_out = flat((SKILLS / "switch" / "references" / "in.md").read_text(encoding="utf-8"))
        self.assertIn("follow the rendered output with up to four options: **“Yes — <the "
                      "recommended work>”**, naming the work it opens; any “Answer: <question>” "
                      "option for a question still waiting (above), then up to two other open "
                      "items from this arrival's weighing, as room allows, each named by the work "
                      "it opens with "
                      "a one-line why; and **“Something else”**, which opens Conductor to ask "
                      "what", in_out)
        self.assertIn("Picking any work opens Conductor at Shape for that work and approves "
                      "none of its operations", in_out)
        self.assertIn("A plain yes still means the recommendation.", in_out)
        self.assertIn("the saved choices stay candidates, and the recommendation stays one item",
                      in_out)
        self.assertIn("The picker never replaces or precedes the bubble, and never stands in "
                      "for the screen: a picker with no screen in the reply above it is a "
                      "skipped arrival.", in_out)
        # The standing two-option rule was replaced in 0.167.0; it must not come back.
        for text in (questions, in_out):
            self.assertNotIn("exactly two options", text)
        # The Yes names the work it opens, so it cannot read as approving an
        # unnamed task's operations; Something else still routes through Conductor.
        self.assertIn("Yes — <the recommended work>", in_out)
        for text in (questions, in_out):
            self.assertNotIn("Not now", text)

    def test_the_arrival_screen_is_reply_text_before_the_picker(self):
        """2026-10-03/04: arrivals rendered the screen in a shell call, left it in
        the folded tool result and opened with the picker, so the person saw a
        question and no summary. The rule is stated wherever Switch states the picker."""
        rule = ("The screen is reply text: paste the rendered output into the message "
                "itself, before the picker in the same message; output left in a tool "
                "result has not been shown, since the host folds it away.")
        for path in (SKILLS / "switch" / "SKILL.md",
                     SKILLS / "switch" / "references" / "in.md"):
            with self.subTest(path=path.relative_to(REPO)):
                self.assertIn(rule, flat(path.read_text(encoding="utf-8")))

    def test_bubble_questions_are_never_inside_code_fences(self):
        """A fenced bubble renders as literal Markdown, not a question (e.g. Tend's report)."""
        for path in sorted(SKILLS.rglob("*.md")):
            if "archive" in path.parts:
                continue
            fence = None  # the opening line of the code fence we are inside, if any
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                stripped = line.lstrip()
                if stripped.startswith("```"):
                    fence = None if fence is not None else stripped
                    continue
                # A ```markdown fence is a deliberate example of the rendered form.
                if fence is not None and not fence.startswith("```markdown") and stripped.startswith("> 💬"):
                    with self.subTest(file=str(path.relative_to(REPO)), line=number):
                        self.fail("speech-bubble question inside a non-markdown code fence")

    def test_legacy_question_forms_do_not_return(self):
        """Skills and the user guide both: the guide shows people the questions they will see."""
        guide = sorted((REPO / "docs" / "guide").glob("*.md"))
        for path in sorted(SKILLS.rglob("*.md")) + guide:
            if "archive" in path.parts:
                continue
            text = flat(path.read_text(encoding="utf-8"))
            for legacy in LEGACY:
                with self.subTest(file=str(path.relative_to(REPO)), legacy=legacy):
                    self.assertNotIn(flat(legacy), text)


if __name__ == "__main__":
    unittest.main()
