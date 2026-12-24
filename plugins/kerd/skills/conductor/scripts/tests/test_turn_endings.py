"""Guards the two turn endings real use showed missing (0.153.1, from 2026-09-24:
ten status prompts across four sessions): a named wait on a job, and a line to
the person after answering a partner. Wording only: whether a session follows it
shows in real use."""
from pathlib import Path
import unittest

REPO_ROOT = Path(__file__).resolve().parents[4]


def normalize(text):
    return " ".join(text.split())


def read(relative):
    return normalize((REPO_ROOT / relative).read_text(encoding="utf-8"))


class TurnEndingTests(unittest.TestCase):
    def test_skill_names_the_wait_and_the_partner_reply(self):
        text = read("skills/conductor/SKILL.md")
        for fragment in ("**Waiting on a job:** first start everything else the authority covers that doesn't depend on it, and look for its result between pieces of work.",
                         "Then name the job, how the session resumes and when (“return time unknown” and the next check, rather than a guess)",
                         "Claim an automatic wake-up only where the route gives one",
                         "never on a suggestion",
                         "After a partner's reply, tell the person what it said, what it changes and what comes next (an arrival notice needs no answer)",
                         "A turn that sends jobs has one ending: the grid, its Fit lines, and, while any job still runs, that it can be stopped, then this wait, then the full bubble of any question still open.",
                         "Quiet endings (Switch Out's box, agreed completion) stay"):
            self.assertIn(fragment, text)

    def test_wait_only_after_independent_work_starts(self):
        # Real use, 2026-09-26: a correctly named wait sat behind one CI watcher
        # while independent work could run; the person had to ask.
        text = read("skills/conductor/SKILL.md")
        self.assertLess(text.index("first start everything else the authority covers"),
                        text.index("Then name the job, how the session resumes"))
        self.assertIn("Wait only when nothing else can move.", text)
        self.assertIn("what was done meanwhile or why nothing else can move", text)

    def test_ci_goes_to_a_worker(self):
        # Real use, 2026-10-09: "i constantly tell it to move on when it starts CI work";
        # wording that said "watch in the background" failed twice, so the job now goes to a worker.
        skill = read("skills/conductor/SKILL.md")
        self.assertIn("A CI run, deploy or test run expected to take over about a minute goes to a background "
                      "worker (`kerd:haiku-low`, model haiku, on Claude Code; elsewhere a worker with the access "
                      "it needs, or say what is missing) that runs or watches it and returns pass or fail from the run's own exit code "
                      "(output sent to a file, never piped), the run's ID and the failing lines, or why they couldn't be read", skill)
        self.assertIn("Never run a watcher (`gh run watch`), a `sleep` or a wait loop yourself, in the background either.", skill)
        self.assertIn("Leave files a local run is using alone, or do conflicting work in a separate worktree", skill)
        self.assertIn("Short checks stay inline", skill)
        self.assertNotIn("watched in the background", skill)

    def test_genuine_question_is_open(self):
        # Real use, 2026-09-26: an unblocked genuine question was worded "X, or Y?".
        text = normalize((REPO_ROOT / "skills/conductor/references/questions.md").read_text(encoding="utf-8"))
        self.assertIn("The same holds for a genuine question: it is open, never a two-way pick", text)
        self.assertIn("Where two routes are known, recommend one in the block and ask for approval", text)

    def test_steps_for_the_person_say_where(self):
        # Real use, 2026-10-06 to 10-07 (eight sittings reviewed): six "lost"
        # episodes in four sittings after steps that never said which machine or
        # app, steps in prose under a how-did-it-go bubble, or a step left out.
        text = normalize((REPO_ROOT / "skills/conductor/references/questions.md").read_text(encoding="utf-8"))
        self.assertIn("**Steps the person does themselves.**", text)
        self.assertIn("number them, one action each, and start each with where it happens", text)
        self.assertIn("leave none out, an approval on a second device included", text)
        self.assertIn("When the steps are already authorized work for the person to carry out, the bubble asks about their outcome and nothing else", text)
        self.assertIn("Steps that propose a consequential operation still end on the decision block and its approval bubble", text)

    def test_declined_switch_out_is_not_repeated(self):
        # Real use, 2026-09-27: after "no" to Switch Out, it was asked again on the
        # person's follow-up "results?"; his terms (22:30): defer until the next piece of
        # work is done or another ~100k tokens are spent, not every mini turn.
        text = normalize((REPO_ROOT / "skills/conductor/references/finish.md").read_text(encoding="utf-8"))
        self.assertIn("A declined Switch Out is not asked again as filler", text)
        self.assertIn("it comes back only once the next piece of work they chose is finished or about 100k more tokens have been spent", text)
        self.assertIn("never on the answer to a follow-up question", text)
        self.assertIn("When the next item cannot start yet (it is scheduled for later or waits on someone else), the ending names it and when it can start", text)

    def test_finished_work_runs_switch_out_unasked(self):
        # Real use, 2026-10-08 recheck: five of five apple-music sittings (0.175.0 to
        # 0.177.2) asked "Shall I switch out now?" after the work was done; the
        # 2026-10-03 ruling (run it, never ask) lived only in Kerd's own records.
        text = normalize((REPO_ROOT / "skills/conductor/references/finish.md").read_text(encoding="utf-8"))
        self.assertIn("**Switch Out at the end is run, not asked.**", text)
        self.assertIn("Remaining authorized work comes first", text)
        self.assertIn("runs Switch Out itself through the host's skill mechanism, saying so", text)
        # 2026-11-13: qualified by the host limitation (a host that cannot start the skill hands it over in a bubble).
        self.assertIn("Where the host can start the skill, it never asks “Shall I switch out now?” or puts the Switch Out into an approval bubble", text)
        self.assertIn("Around 200k tokens never interrupts unfinished work, and a concert keeps its own Roll", text)
        self.assertIn("a contributing partner session never starts one, and Out's existing-owner check still applies", text)
        self.assertIn("“Not yet”, or a request to keep the session open, holds. A declined Switch Out is not asked again", text)
        self.assertIn("Out's own saves and pushes keep their existing authority", text)
        switch = normalize((REPO_ROOT / "skills/switch/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("Out is also started unasked when the sitting's agreed work is complete with nothing outstanding", switch)
        self.assertIn("or the session controlling finished work that starts Out itself, owns it", switch)
        out = normalize((REPO_ROOT / "skills/switch/references/out.md").read_text(encoding="utf-8"))
        self.assertIn("a contributing partner session never starts one", out)

    def test_wait_names_what_was_done_meanwhile(self):
        # Real use, 2026-10-12: 11 of 48 wait lines put "Then <next step>" where the meanwhile clause belongs, mostly re-waits after a worker's notification.
        # Real use, 2026-10-09 13:5x: two turns ended on a bare test wait while records were still to do; the person asked "so what will you do instead of wait".
        conductor = read("skills/conductor/SKILL.md")
        for fragment in ("and what was done meanwhile or why nothing else can move, on every re-wait too, one right after a notification included.",
                         "“Then <next step>” does not stand in for that",
                         "a host rule that allows named waits says how to end a turn, not when waiting is allowed"):
            self.assertIn(fragment, conductor)

    def test_agent_carries_the_partner_ending(self):
        agent = normalize((REPO_ROOT / "skills/agent/SKILL.md").read_text(encoding="utf-8"))
        self.assertIn("a turn that took in a partner's contribution still ends with a line to the person", agent)


if __name__ == "__main__":
    unittest.main()
