"""Choosing work loads Conductor's SKILL.md and the start guide, and nothing else.

A yes at Switch In once made the session read five guides (about 173 KB) before its first
useful sentence, because each guide ordered the next. These tests keep the sizes, the first
instruction, one trigger per guide, the absence of read orders on entry, and the approval
rules in the text that is always loaded. They check wording; whether a session obeys it
shows only in a real run.
"""
from pathlib import Path
import re
import unittest

SKILLS = Path(__file__).resolve().parents[3]
CONDUCTOR = SKILLS / "conductor"
SKILL = CONDUCTOR / "SKILL.md"
REFS = CONDUCTOR / "references"
SWITCH_IN = SKILLS / "switch" / "references" / "in.md"
SKILL_LIMIT = 20_000  # 18_700 until the ordinary-choice rule, which must be loaded before any question
START_LIMIT = 16_500
GUIDE_LINK = re.compile(r"\]\((?!https?:)([^)\s]*\.md[^)\s]*)\)")

# What must open each guide: a phrase only that guide's row may carry.
OPENED_BY = {
    "start.md": "Entering or resuming work",
    "orchestration.md": "About to start a helper",
    "execution.md": "The go is given",
    "review.md": "a commit, push, merge or release is next",
    "finish.md": "The agreed result is in place",
    "showing.md": "About to draw",
    "questions.md": "A question the rules above don't settle",
    "understanding.md": "Large or unclear work",
    "model-jobs.md": "A helper from another provider",
    "work-record.md": "A chief of staff is on",
    "unattended-plan.md": "Work to run while the person is away",
    "managed-conductor.md": "A managed run",
    "weekly-review.md": "The weekly review",
}

# Names a guide other than the start guide goes by, in a link or in plain words.
GUIDE = re.compile(
    r"\b(?:orchestration|execution|review|finish|showing|questions|understanding|model-jobs|work-record|"
    r"managed-conductor|unattended-plan|weekly-review|journey|entry)\.md\b"
    r"|\b(?:staffing|concert|review|finish|showing|questions?|understanding|model[- ]jobs|work[- ]record|"
    r"journey|entry|orchestration|execution) guides?\b", re.I)
READ = re.compile(r"\b(?:read|open|load|reopen)\b", re.I)
ARRIVE = re.compile(
    r"\bon (?:arrival|entry|entering|resum\w+|a yes)\b|\bat entry\b|\bwhen (?:entering|resuming|you enter|you resume)\b"
    r"|\b(?:entering|resuming) (?:or resuming )?work\b|\bwhen this (?:guide|skill|file) opens\b|\b(?:every|each) (?:entry|resume)\b|\bright away\b|\bstraight away\b"
    r"|\bbefore (?:your|the|any) (?:first|other)\b|\bfirst (?:thing|of all)\b|\bas soon as (?:work|you|the person)\b"
    r"|\b(?:always|immediately)\b", re.I)


def flat(text):
    return " ".join(text.split())


def body(path):
    return re.sub(r"\A---\n.*?\n---\n", "", path.read_text(encoding="utf-8"), flags=re.S)


def sentences(text):
    """Sentences of the prose, each list item, table row and heading on its own."""
    blocks = re.split(r"\n\s*\n|\n(?=\s*(?:[-*]|\d+\.)\s)|\n(?=\|)|\n(?=#)|(?<=\n)(?=#)", text)
    return [s for b in blocks for s in re.split(r"(?<=[.!?:;])\s+", flat(b)) if s]


def entry_orders(text):
    """Sentences that say to read a guide other than the start guide when work is entered."""
    return [s for s in sentences(text) if GUIDE.search(s) and READ.search(s) and ARRIVE.search(s)]


def rows():
    table = body(SKILL).split("## Open one file when", 1)[1]
    lines = [line for line in table.splitlines() if line.startswith("|")][2:]
    found = {}
    for line in lines:
        trigger, opens = [cell.strip() for cell in line.strip("|").split(" | ", 1)]
        links = GUIDE_LINK.findall(opens)
        assert len(links) == 1 and not GUIDE_LINK.findall(trigger), f"one guide per row: {line[:80]}"
        name = links[0].removeprefix("references/")
        assert name not in found, f"{name} has two rows"
        found[name] = trigger
    return found


def triggers(cell):
    """The separate events in a row's When cell, normalized for comparison."""
    parts = re.split(r";|\. |, or |, | or ", flat(cell).lower())
    return {re.sub(r"^(?:or|and|a|an|the|to|you) ", "", p.strip(" .,")) for p in parts if p.strip(" .,")}


class LighterStartTests(unittest.TestCase):
    def test_the_two_files_stay_small(self):
        self.assertLessEqual(len(SKILL.read_bytes()), SKILL_LIMIT)
        self.assertLessEqual(len((REFS / "start.md").read_bytes()), START_LIMIT)

    def test_the_first_message_is_the_entry_line_with_the_start_guide_read(self):
        # Three runs of three opened in silence while the entry line lived only in start.md
        # (2026-12-23); with it asked for here, in the message that reads the guide, three of three said it.
        # Line by line: text straight under the heading, with no blank line, counts too.
        lines = [line for line in body(SKILL).splitlines() if line.strip()]
        self.assertEqual(lines[0], "# Conductor")
        self.assertTrue(lines[1].startswith("**Your first message is words, then a read.** "
                                            "Write the entry line to the person"), lines[1])
        text = body(SKILL)
        first = flat(text[text.index("**Your first message"):].split("\n\n", 1)[0])
        # A saved wish for less detail can't be known before the notes are read, so existing work opens plainly.
        self.assertIn("On existing work, or for someone who wants less technical detail, make it one plain sentence "
                      "with no stage label", first)
        self.assertIn("In that same message, before any other tool call, read "
                      "[the start guide](references/start.md) in full", first)
        self.assertIn("Open no other guide on entry", first)

    def test_the_start_guide_opens_no_other_guide(self):
        text = body(REFS / "start.md")
        self.assertEqual(GUIDE_LINK.findall(text), ["../SKILL.md#open-one-file-when"])
        self.assertIn("Do not open them now.", flat(text))
        # Named in plain words, a guide is opened only under a stated condition.
        for sentence in sentences(text):
            if GUIDE.search(sentence):
                with self.subTest(sentence=sentence):
                    self.assertRegex(sentence, r"^(?:- )?(?:If|When|To start) ")

    def test_every_guide_has_one_row_and_waits_for_it(self):
        found = rows()
        # The managed decision contract is given to a managed worker by its driver, not opened here.
        self.assertEqual(set(found), {p.name for p in REFS.glob("*.md")} - {"managed-decision.md"})
        self.assertEqual(set(found), set(OPENED_BY))

    def test_no_two_rows_share_a_trigger(self):
        found = rows()
        for name, phrase in OPENED_BY.items():
            with self.subTest(guide=name):
                self.assertEqual([n for n, cell in found.items() if phrase in cell], [name])
        seen = {}
        for name, cell in found.items():
            for event in triggers(cell):
                self.assertNotIn(event, seen, f"{name} and {seen.get(event)} both open on: {event}")
                seen[event] = name
        # A helper that edits files is staffing and review work; it does not start a concert.
        self.assertNotIn("helper", found["execution.md"])
        self.assertNotIn("edit", found["execution.md"])

    def test_no_guide_orders_reading_on_entry(self):
        for path in [SKILL, *sorted(REFS.glob("*.md")), SWITCH_IN]:
            text = body(path)
            if path == SKILL:
                # The rows have their own test; prose after the table counts like any other.
                text = "\n".join(line for line in text.splitlines() if not line.startswith("|"))
            with self.subTest(guide=path.name):
                self.assertEqual(entry_orders(text), [])

    def test_the_entry_order_check_catches_an_order(self):
        for order in ("On arrival, open orchestration.md and execution.md.",
                      "Read [the concert guide](execution.md) on every entry.",
                      "Before your first reply, read the staffing guide.",
                      "Always open the review guide.",
                      "When this guide opens, read review.md.",
                      "- When resuming, load\n  `finish.md` in full."):
            with self.subTest(order=order):
                self.assertEqual(len(entry_orders("Some text.\n\n" + order + "\n")), 1)
        self.assertEqual(entry_orders("If the go will start helpers, open the staffing guide."), [])

    def test_switch_in_hands_over_without_naming_a_guide(self):
        text = flat(body(SWITCH_IN))
        self.assertIn("Name no Kerd guide for it to read: Conductor opens its own start guide first, "
                      "and any other only when its stage comes.", text)
        self.assertIn("read Conductor's SKILL.md and its start guide, nothing more, and disclose the fallback", text)


class ApprovalRulesStayLoadedTests(unittest.TestCase):
    """The rules that protect the person's approval are in SKILL.md itself, never only behind a link."""

    def test_what_needs_a_yes_is_in_the_always_loaded_text(self):
        text = SKILL.read_text(encoding="utf-8")
        section = flat(text[text.index("## What needs the person's yes"):text.index("## Every turn")])
        for rule in (
            "**Choosing is not approving.**",
            "approves none of its operations",
            "A yes to a fact settles the fact; it is not permission for work",
            "“Go” or “okay” answers the live question, not an older one",
            "The same instruction again after it is done is not a new build",
            "A new limit rules what comes next and undoes nothing: say what was already done.",
            "**Only on their go, each one named:** a push, merge, release, deploy or live change, an install or "
            "new dependency, a deletion, spending",
            "**A waiver skips the review only.** Record it. The push still needs its own go.",
            "check that the checked-out branch is the recorded one",
            "`kerd:effort-<level>`",
            "`CLAUDE_CODE_SUBAGENT_MODEL_FORCE`",
            "If they asked for a plan only, stop at the plan.",
            "is offered as a question first, with the change shown",
            "**A concert runs on its own branch.**",
            "`kerd:<model>-<effort>`",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, section)
        self.assertRegex(section, r"\*\*Every `Agent` call names its model")
        self.assertIn("**When a tool call is denied:** the denial is the person's decision", flat(text))
        self.assertIn("Never offer or use another tool, a shell command or any other route to get the same thing",
                      flat(text))
        self.assertIn("Nor for a merge, a deletion, spending or anything sent.", flat(text))

    def test_an_approval_picker_never_offers_the_known_options(self):
        self.assertIn("An approval's picker offers the approval and its refusal, never the block's Known options.",
                      flat(body(SKILL)))

    def test_small_fixes_picked_at_switch_in_open_at_shape(self):
        start = flat(body(REFS / "start.md"))
        self.assertIn("**Asked for a small, clear change, in their own words:** make it and check it", start)
        self.assertIn("Picking a small fix at Switch In is choosing it, not asking for the edit: it opens at "
                      "Shape like any other work.", start)
        self.assertIn("A small fix needs no sketchbook.", start)

    def test_the_description_keeps_its_approval_words(self):
        description = SKILL.read_text(encoding="utf-8").split("---", 2)[1]
        for phrase in ("choosing work never approves its operations, and a push or merge happens only on the "
                       "person's go",
                       "Every native Claude Agent call names an explicit model"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, description)


class ReviewGuideTests(unittest.TestCase):
    """The checks before relying on a result sit in one guide, opened by the event itself."""

    def test_the_row_names_every_moment(self):
        row = rows()["review.md"]
        for moment in ("Reviews need planning, or a helper's brief asks for findings",
                       # Before the edit: a baseline taken afterwards can't show what was there.
                       "you are about to make a protected change yourself (create, rename or delete project files, "
                       "touch a binary, linked or ignored one, or edit in bulk or by pattern",
                       "the sketchbook and its papers don't count",
                       "a result or a review has come back, or was waived",
                       "a job or a step failed",
                       "staging, a commit, push, merge or release is next"):
            with self.subTest(moment=moment):
                self.assertIn(moment, row)

    def test_the_guide_holds_what_the_first_review_found_missing(self):
        text = flat(body(REFS / "review.md"))
        for rule in (
            "`agent.py --project /PROJECT partners`",
            "Read every review a gate asked for before acting on that gate.",
            "only while the reviewed files and the evidence stay the same",
            "Any change after it, a requested correction included, reopens every gate it covered",
            "A session that picks work up checks this before acting on an old verdict.",
            "report the observed model and effort beside the requested ones. Every mismatch is a finding.",
            "never send the job again automatically",
            "`requested_model: null` means the call left out `model` only when that job's record parsed "
            "without a model-related gap",
            "For every returned edit, and for your own bulk deletions, renames, pattern-driven edits, new files, "
            "binaries, symlinks and ignored-path changes",
            "**Three failed attempts at the same step and check** end the attempts.",
            "If the independent review could not run, or ran only in part, say which part is missing",
            "An agreed brief, an accepted review or a waiver is not that go.",
            "Before staging, look at the intended diff and the named destination.",
            "Prefer a follow-up commit for a correction.",
        ):
            with self.subTest(rule=rule):
                self.assertIn(rule, text)

    def test_review_partners_are_found_without_a_helper_or_a_commit(self):
        # Second review, H1: a partner who reviews at the end was never looked for on inline work.
        self.assertIn("**Look for review partners once, before authorized work starts,** however small",
                      flat(body(REFS / "start.md")))
        self.assertIn("With none, open it anyway where a mistake would cost the person dearly",
                      flat(body(REFS / "start.md")))
        self.assertIn("If nobody has looked for this project's review partners yet, look now",
                      flat(body(REFS / "finish.md")))

    def test_a_waiver_is_recorded_and_settles_only_its_gate(self):
        self.assertIn("**A waiver skips the review only.** Record it.", flat(body(SKILL)))
        self.assertIn("A review the person waived, with the waiver recorded, is settled for that gate.",
                      flat(body(REFS / "review.md")))

    def test_no_other_guide_keeps_a_second_copy(self):
        for path in [SKILL, *sorted(REFS.glob("*.md"))]:
            if path.name == "review.md":
                continue
            text = flat(body(path))
            for heading in ("## Read the whole change", "## Review, prove and improve", "## When a step fails"):
                with self.subTest(guide=path.name, heading=heading):
                    self.assertNotIn(heading, text)
            self.assertNotIn("change_read.py --project ROOT compare", text, path.name)


if __name__ == "__main__":
    unittest.main()
