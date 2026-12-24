"""Newcomer-facing wording from the first-user walkthrough (2026-11-13) and the first
weekly review's findings #3 and #4. Each test pins one rule as phrase checks on
whitespace-flattened text: it checks the wording is present, not that a model
follows it.
"""
from pathlib import Path
import re
import unittest

REPO = Path(__file__).resolve().parents[4]
CONDUCTOR = REPO / "skills" / "conductor"
SKILL = CONDUCTOR / "SKILL.md"
REFS = CONDUCTOR / "references"
AGENT = REPO / "skills" / "agent" / "SKILL.md"


def flat(text):
    return " ".join(text.split())


def read(path):
    return flat(path.read_text(encoding="utf-8"))


def section(path, heading):
    text = path.read_text(encoding="utf-8")
    start = text.index(heading)
    rest = text[start + len(heading):]
    level = heading.split(" ", 1)[0]
    ends = [i for i in (rest.find("\n" + level + " "), rest.find("\n## ")) if i != -1]
    return flat(rest[: min(ends)] if ends else rest)


class InlineEntryIsOnePlainLine(unittest.TestCase):
    """Walkthrough #6: one inline task showed a Controller/model/effort grid, a Fit
    line and the journey line; the person had to ask what they meant."""

    def test_the_start_guide_gives_inline_work_one_plain_line(self):
        entry = section(REFS / "start.md", "## The entry line")
        self.assertIn("When Conductor does the work itself, that is all: no grid, no Fit line, no "
                      "model or effort evidence and no journey line.", entry)
        self.assertIn("“**Conductor · Shape — fix the heading.** I'll make the edit myself, "
                      "check the diff and stop before committing.”", entry)
        view = section(REFS / "orchestration.md", "## One visible startup view")
        self.assertIn("**Work Conductor does itself gets one plain line**, the entry line and its "
                      "sentence: no grid, no Fit line, no model or effort evidence.", view)

    def test_grid_and_pair_evidence_are_conditional_on_dispatch(self):
        orchestration = read(REFS / "orchestration.md")
        self.assertIn("Work Conductor does itself needs none of it.", orchestration)
        self.assertIn("When contributors are dispatched, state the main pair's fit and evidence limits briefly", orchestration)
        self.assertIn("When contributors are dispatched, disclose a missing model profile there, or one "
                      "read from a `shipped` or `stale-cache` copy.", orchestration)
        self.assertIn("When contributors are dispatched, show the person a short useful explanation as "
                      "the Fit line under the work grid", read(REFS / "guidance" / "model-choice.md"))
        self.assertIn("say so in one clause on the startup view's Fit line when contributors are "
                      "dispatched; inline work with nothing dispatched keeps this internal.",
                      read(REFS / "guidance" / "README.md"))
        self.assertIn("That assessment happens for every job given to a helper, never for work Conductor "
                      "does itself; state the brief task-based reason for retaining or inheriting a pair "
                      "in its Fit line.", read(REFS / "model-jobs.md"))
        # The missing profile is said on the Fit line, and a report where helpers ran carries the evidence.
        fit = orchestration[orchestration.index("- **Fit lines** sit"):orchestration.index("- **Every native Claude")]
        self.assertIn("disclose a missing model profile there", fit)
        self.assertIn("The grid, Fit lines, `Change read ·` line and evidence come after the three lines, "
                      "never before them", read(REFS / "execution.md"))
        self.assertIn("show the helper's `summary` line with the return and record it in the sketchbook",
                      read(REFS / "review.md"))

    def test_old_inline_controller_example_is_gone(self):
        view = section(REFS / "orchestration.md", "## One visible startup view")
        self.assertNotIn("Include a controller row even when no worker launches", view)
        self.assertNotIn("Fit · Controller", view)
        self.assertNotIn("Live effort unknown unless verified", view)

    def test_dispatch_still_shows_the_grid_and_fit_lines(self):
        view = section(REFS / "orchestration.md", "## One visible startup view")
        self.assertIn("**When Conductor dispatches contributors**", view)
        self.assertIn("**In a go that will dispatch**, the grid and Fit lines sit inside the decision block, "
                      "above the bubble: a row for the controller and every composer, player and reviewer "
                      "job it will send.", view)
        self.assertIn("A grid row naming a model without its Fit line is incomplete.", view)
        self.assertIn("Exactly one row per grid is the controller row", view)
        self.assertIn("**Fit lines** sit directly under the grid, one for the controller and each model job", view)
        # The example obeys the rule: a Fit line for the controller and every job in it.
        raw = (REFS / "orchestration.md").read_text(encoding="utf-8")
        jobs = [row.split("|")[1].strip() for row in raw.splitlines()
                if row.startswith("| ") and not row.startswith(("| Task", "| ---"))]
        fits = re.findall(r"^Fit · (.+?) — ", raw, re.M)
        self.assertEqual(fits, jobs)
        self.assertGreaterEqual(len(jobs), 3)
        self.assertIn("If the go will start helpers, open the staffing guide before writing this: the "
                      "block also carries who does each job.", read(REFS / "start.md"))

    def test_go_without_ready_still_shows_the_grid(self):
        """Eval conductor-go, 4 of 4 runs: a go in the opening prompt showed no grid
        or Fit line (three still dispatched), since the go text assumed a Ready."""
        view = section(REFS / "orchestration.md", "## One visible startup view")
        for phrase in ("**A go whose staffing for this work is not on screen** (a go in the opening message",
                       "Start the work in the same turn and show the grid at the end of that response; the "
                       "go is not put to the person again",
                       "assignments its sketchbook already records under that go without showing them again",
                       "a job not in that record gets its row and Fit line"):
            self.assertIn(phrase, view)
        # The grid that go gets holds the controller and every job sent, each with its Fit line.
        self.assertIn("show one Markdown grid: the controller, any composer call, and every player and "
                      "reviewer.", view)
        self.assertIn("a row whose model, effort or route has changed is shown again, with its Fit line, "
                      "at the end of the response that dispatches it", view)

    def test_grid_ends_the_response_that_dispatches(self):
        """On Claude Code 2.1.319 (15 conductor-go traces + 4 probes), multi-line text
        after a tool result and before another tool call reached the trace only as a
        one-sentence summary: a grid written before the Agent call never showed. Rows
        are chosen before the call and shown at the end of the response that sends it."""
        old_order = ("Before the first `Agent` call", "before the first `Agent` call",
                     "before its dispatch", "Fit line first",
                     "before dispatching it if its model", "in a Fit line before re-dispatch",
                     "send the `Agent` calls in the background",
                     "prose between tool calls reaches the person only as a short summary")
        files = {"SKILL.md": read(SKILL)}
        files.update({path.name: read(path) for path in sorted(REFS.glob("*.md"))})
        for name, text in files.items():
            for phrase in old_order:
                self.assertNotIn(phrase, text, f"{name} still asks for the grid before dispatch")
        view = section(REFS / "orchestration.md", "## One visible startup view")
        for phrase in ("**Where the grid goes once work starts.** Each row is chosen before its call "
                       "and shown after it.",
                       "Start every dispatch the go covers on a background route the person can stop: "
                       "`Agent` with `run_in_background`, the Agent helper's `start` (it returns at once), "
                       "`jobs.py start` for a CLI worker that edits, or `ask.py run … --background` for one that only reads",
                       "Then end that response with the grid and its Fit lines, with no tool call after them, and last, if a "
                       "job is still running, one line saying it can be stopped and the named wait",
                       "A route, CLI or partner, that cannot run in the background has its row shown as "
                       "the turn's first text, before any tool call of that turn, or the response says "
                       "plainly that its row could not be shown first",
                       "on Claude Code, longer text written between two tool calls has reached the person "
                       "only as a one-sentence summary",
                       "a row whose model, effort or route has changed is shown again, with its Fit line, "
                       "at the end of the response that dispatches it",
                       "changes on retry, shown at the end of the response that dispatches it"):
            self.assertIn(phrase, view)
        self.assertIn("state each change's reason in a Fit line at the end of the response that "
                      "re-dispatches it, and record it with the step", files["review.md"])
        self.assertIn("Omit `--background` for foreground work, never for a dispatch a go covers",
                      files["model-jobs.md"])


class DocWordsAreGlossedOnce(unittest.TestCase):
    """Walkthrough #7: the session said Shape/Agree/Deliver and never the words the
    README teaches (rehearsal, sketchbook, concert)."""

    def test_the_start_guide_names_each_doc_word_with_its_gloss(self):
        words = section(REFS / "start.md", "## Plain words")
        self.assertIn("First time each matters in a sitting, name Kerd's word once with its meaning", words)
        for gloss in ("“this is rehearsal: we work out what you want”",
                      "“I keep our notes, the sketchbook, at <where the record actually lives>”",
                      "“the concert: I build what we agreed apart from your files, and it joins them when you say”"):
            self.assertIn(gloss, words)
        self.assertIn("The stage names Understand, Shape, Agree, Deliver and Complete stay as they are", words)
        rehearsal = section(REFS / "start.md", "## Rehearsal")
        self.assertIn("**Rehearsal** (Understand to Agree)", rehearsal)
        self.assertIn("The **concert** (Deliver)", rehearsal)
        # Small work ships in rehearsal, so the gloss does not say "before anything is built".
        self.assertNotIn("before anything is built", words)


class FinishNamesSwitchOut(unittest.TestCase):
    """Walkthrough #12: a finished export ended on “tell me next week”, with no Out
    and no mention of it. Reconciled with “Switch Out at the end is run, not asked”."""

    def test_finish_runs_out_and_names_the_command(self):
        finish = section(REFS / "finish.md", "## Put the work down")
        self.assertIn("A next item that waits for later (“next week”, someone else's answer) "
                      "does not hold the Out back.", finish)
        # That waiting item is named before the Out runs.
        self.assertIn("It saves the item the finish named as the proposed next step.", finish)
        self.assertIn("the ending names it and when it can start", read(REFS / "finish.md"))
        self.assertIn("Say it in plain words and name the command, so a newcomer learns how to put work "
                      "down: “That's done. I'm putting this down for today with `/kerd:switch out`, "
                      "so `/kerd:switch in` picks it up next time.”", finish)
        self.assertIn("Where the host gives no way to start the skill, the turn ends on the one question", finish)
        # The existing ruling still stands beside it, qualified by the host limitation.
        self.assertIn("**Switch Out at the end is run, not asked.**", finish)
        self.assertIn("Where the host can start the skill, it never asks", finish)
        self.assertIn("`> 💬 **<Project>: put this down for today with /kerd:switch out?** Yes = your place is saved for next time · No = the session stays open`", finish)


class WeeklyReviewWaitsForHistory(unittest.TestCase):
    """Switch's threshold (P1, 2026-11-13): no weekly review line before 3 session logs
    and 7+ days of history; Conductor's route says the same."""

    def test_the_guide_carries_switchs_threshold(self):
        # The definition is Switch In's lookup, pointed to rather than restated loosely; the
        # weekly guide holds the one copy, and SKILL.md only opens it.
        self.assertIn("as [Switch In's lookup](../../switch/references/in-blocked.md) reads it: the oldest "
                      "dated session log, or CONTEXT.md's first commit when older (fewer than 3 logs: "
                      "not offered)", read(REFS / "weekly-review.md"))
        for path in (SKILL, REFS / "weekly-review.md"):
            self.assertNotIn("first Kerd record", read(path))


class QuestionsAboutTheWorkNotThePerson(unittest.TestCase):
    """Weekly review #3: “Is the standing Codex reviewer setup the part that's
    confusing you?”, a bare “the reviewer is running”, and a wake instruction that
    never named which Codex window."""

    RULE = "never ask whether the person is confused: answer what they asked, with one recommendation;"

    def test_asking_line_in_conductor_and_agent(self):
        for path in (SKILL, AGENT):
            with self.subTest(skill=path.parent.name):
                text = path.read_text(encoding="utf-8")
                asking = flat(text[text.index("**Asking the person:**"):].split("\n", 1)[0])
                self.assertIn(self.RULE, asking)

    def test_agent_says_which_session_and_names_the_window(self):
        agent = read(AGENT)
        self.assertIn("When starting a worker or reviewer, say in one line which session it is "
                      "(a fresh one-off, or which partner by alias), its model, effort and access", agent)
        self.assertIn("never a bare “the reviewer is running”", agent)
        self.assertIn("When asking the person to type in a partner's window, name that window "
                      "by its thread title", agent)


class LiteralGitPathsWhereCommandsAreWritten(unittest.TestCase):
    """Weekly review #4: six misses of the literal-path git rule, each costing a
    second approval when the guard refused."""

    def test_rule_and_rerun_live_in_the_delivery_guide(self):
        rule = section(REFS / "execution.md", "## Write git commands with the repo's literal path")
        self.assertIn("name the repo by its literal absolute path (`git -C /abs/path …`)", rule)
        self.assertIn("When the guard refuses a command only for its form", rule)
        self.assertIn("rerun the same command with the literal path under the approval that "
                      "already covered it", rule)
        self.assertIn("is not a form refusal and goes back to the person", rule)

    def test_start_guide_carries_the_short_rule(self):
        # Rehearsal runs git commands too, and entry opens no second guide, so the start
        # guide states the short rule itself; the guard's detail stays in the concert guide.
        start = read(REFS / "start.md")
        self.assertIn("Name a repo by its literal path in any git command that changes it (`git -C "
                      "/abs/path …`), never a shell variable. When a git guard refuses a command only for "
                      "that form, run the same command with the literal path under the same approval; "
                      "every other refusal is the person's decision.", start)
        self.assertNotIn("an ask nobody answers within 30 s refuses the command", start)


if __name__ == "__main__":
    unittest.main()
