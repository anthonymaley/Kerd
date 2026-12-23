"""Conductor wording from the simulated non-developer walkthrough on 0.196.0
(first-user round 3, 2026-11-14), findings 2, 3, 6, 9 and 18. Each test pins one
rule as phrase checks on whitespace-flattened text: it checks the wording is
present, not that a model follows it.
"""
from pathlib import Path
import unittest

REPO = Path(__file__).resolve().parents[4]
CONDUCTOR = REPO / "skills" / "conductor"
SKILL = CONDUCTOR / "SKILL.md"
REFS = CONDUCTOR / "references"


def flat(text):
    return " ".join(text.split())


def read(path):
    return flat(path.read_text(encoding="utf-8"))


class WorkFolderAndDeliverable(unittest.TestCase):
    """#2: a brief landed at docs/work/overture/launch-brief.md, a name the person
    never used, and not where he would look."""

    def test_the_sketchbook_rule_names_the_folder_and_the_deliverables_place(self):
        # One copy, in the start guide's sketchbook section.
        start = read(REFS / "start.md")
        self.assertIn("Name `<work>` from the person's own words, never a label they have not used.", start)
        self.assertIn("Something they will use themselves (a brief, a plan, a letter) goes beside "
                      "their own files, and code where the project keeps code, unless they name "
                      "another place.", start)
        self.assertIn("Drawings, drafts, evidence and every other working paper go in that same place", start)
        self.assertIn("`<notes root>/<work>/work.md`, pointed to as `notes:<work>/work.md`, when "
                      "`kivna/vault.json` carries `\"work_notes\": \"vault\"`", start)
        self.assertNotIn("with only the sketchbook in the work folder", start)


class FinishedRevisionPutsWorkDown(unittest.TestCase):
    """#3: a finished revision ended in git words with no Out and no put-down."""

    def test_finished_revision_fires_the_out(self):
        finish = read(REFS / "finish.md")
        self.assertIn("when the agreed goal is met and nothing is outstanding (no job, review or "
                      "answer pending), a finished revision or requested change to delivered work "
                      "included, the controlling session runs Switch Out itself", finish)
        # SKILL.md says it where the finish guide is opened, so the guide is not missed.
        self.assertIn("or a requested change to delivered work is made. Open it before the last "
                      "report: finished work ends in `/kerd:switch out`, run by you, unasked", read(SKILL))

    def test_saved_words_not_git_words(self):
        start = read(REFS / "start.md")
        self.assertIn("To someone who has not used git's words in this work, say what it means for "
                      "their files (“saved on this computer”, “not saved yet”), never commit, "
                      "uncommitted, “saved to git”, push, branch, remote or working tree, in progress "
                      "lines too.", start)
        self.assertIn("Someone who uses those words gets them back.", start)


class EditOnlyTheAgreedFiles(unittest.TestCase):
    """#6: revising the brief, Conductor also changed the person's notes.md unasked."""

    def test_source_material_change_is_a_question_first(self):
        skill = read(SKILL)
        self.assertIn("**Stay inside the agreed work:** the files it covers, its own records and any "
                      "change the request explicitly asks for. A change to the person's own source "
                      "material outside that scope (their notes, data or other documents), even one "
                      "the work implies, is offered as a question first, with the change shown, never "
                      "made and reported afterwards.", skill)
        # Ordinary implementation is not limited to files named one by one.
        for path in (SKILL, *sorted(REFS.glob("*.md"))):
            self.assertNotIn("Edit only the files the agreed work names", read(path), path.name)


class AskTheReadingFormatOnce(unittest.TestCase):
    """#9: a brief for sales and comms was written as .md without asking how they read."""

    def test_format_question_before_drafting(self):
        self.assertIn("A document for other people, its format open and able to change the result: "
                      "before drafting, ask once what they will read it in (a shared doc, slides, an "
                      "email, a PDF). Never when the context sets it or they said to go ahead: use "
                      "what the context sets, or Markdown, and say which.", read(REFS / "start.md"))


class PositionLineFollowsApproval(unittest.TestCase):
    """#18: the sketchbook still read "Waiting on the owner's reaction" after he approved."""

    def test_position_updated_in_the_same_turn(self):
        self.assertIn("When they approve or answer, rewrite in that same turn every line the answer "
                      "changes", read(REFS / "start.md"))


class OneLineBeforeDispatchGridAfter(unittest.TestCase):
    """Review r2: Agent's one-line session note before dispatch and Conductor's
    grid-at-the-end rule read as one rule across the two skills."""

    def test_agent_and_conductor_agree(self):
        agent = read(REPO / "skills" / "agent" / "SKILL.md")
        self.assertIn("That one line can come before the dispatch, since a single line before a "
                      "tool call is shown as written; under Conductor, the grid and Fit lines end "
                      "the response that sends the job", agent)
        self.assertIn("../conductor/references/orchestration.md#one-visible-startup-view", agent)
        orchestration = read(REFS / "orchestration.md")
        self.assertIn("One line before the calls says who is starting, on which model, and what they may edit", orchestration)
        self.assertIn("Agent's one-line session note is fine too", orchestration)
        self.assertIn("Only the grid and Fit lines wait for the end.", orchestration)


class FirstUseGlossUsesTheRealPlace(unittest.TestCase):
    """Review r2: the gloss named a fixed docs/work path and "branch" to a person who
    never used git's words."""

    def test_gloss_names_the_actual_place_and_plain_words(self):
        start = read(REFS / "start.md")
        self.assertIn("“I keep our notes, the sketchbook, at <where the record actually lives>”", start)
        self.assertIn("“the concert: I build what we agreed apart from your files, and it joins "
                      "them when you say” (or “on its own branch” to someone who uses git's words)", start)
        self.assertNotIn("the sketchbook, at docs/work/<work>/work.md", start)


if __name__ == "__main__":
    unittest.main()
