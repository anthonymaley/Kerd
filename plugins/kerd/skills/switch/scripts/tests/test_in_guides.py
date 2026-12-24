"""An ordinary Switch In loads SKILL.md, in.md and the script's output, and nothing else.

Before the arrival script, In loaded about 83 KB of guides (SKILL.md 31.8, in.md 40.2,
in-detail.md 11.0) before any project record. These tests hold the size, keep the
approval rules in the file every action loads, and check that each rare guide the
script can name exists and answers what the script reports. They check wording and
links, not that a model follows them.
"""
from pathlib import Path
import re
import unittest

SWITCH = Path(__file__).resolve().parents[2]
REFS = SWITCH / "references"
SCRIPT = (SWITCH / "scripts/arrive.py").read_text(encoding="utf-8")
RARE = ("in-roll.md", "in-team.md", "in-chief-of-staff.md", "in-blocked.md")


def flat(path):
    return " ".join(path.read_text(encoding="utf-8").split())


class SizeTests(unittest.TestCase):
    def test_what_every_arrival_loads_stays_small(self):
        self.assertLessEqual((SWITCH / "SKILL.md").stat().st_size, 10 * 1024)  # 9 KB until the ordinary-choice rule
        self.assertLessEqual((REFS / "in.md").stat().st_size, 11_500)  # 11 KB until `decided`

    def test_the_emptied_guide_is_gone(self):
        self.assertFalse((REFS / "in-detail.md").exists())
        for path in [SWITCH / "SKILL.md", *REFS.glob("*.md")]:
            with self.subTest(path=path.name):
                self.assertNotIn("in-detail", path.read_text(encoding="utf-8"))


class MainFileTests(unittest.TestCase):
    """Approval rules and what each action may never do are never only behind a link."""

    def test_limits(self):
        text = flat(SWITCH / "SKILL.md")
        for phrase in (
            "Choosing work approves no operation: build, install, push, merge, release, deletion and spending "
            "need the person's own go.",
            "**When a tool call is denied:** the denial is the person's decision",
            "Honor the named action; never infer one from a dirty tree or a question about it.",
            "**In** does no project work and doesn't load Conductor to compose.",
            "A missing or mismatched handoff stops it, never a fresh start",
            "a recorded run is never adopted or duplicated",
            "unread is “not known”, never none",
            "it never merges",
            "**To** verifies the saved remote revision before letting go, never kills a pane or guesses a target",
            "a new window grants no new authority",
            "Run records are never deleted or moved by hand.",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)


class RareGuideTests(unittest.TestCase):
    def test_the_script_names_exactly_the_guides_that_exist(self):
        named = set(re.findall(r'open_guide\("([\w-]+\.md)"', SCRIPT))
        self.assertEqual(named, set(RARE))
        self.assertEqual({path.name for path in REFS.glob("in-*.md")}, named)

    def test_in_opens_a_rare_guide_only_on_a_condition(self):
        text = flat(REFS / "in.md")
        self.assertIn("Open another guide only where a line here or the script's `OPEN:` line says so.", text)
        self.assertIn("2. **Open what `OPEN:` names** before weighing anything.", text)
        self.assertIn("arrive --sync", text)
        self.assertIn("1. **Read every part.**", text)

    def test_the_screen_stays_short_and_contradictions_are_settled(self):
        text = flat(REFS / "in.md")
        self.assertIn("- `where`: one or two sentences: what the product does now and what its next milestone "
                      "still needs", text)
        self.assertIn("its `why` is one or two sentences a person can check.", text)
        self.assertIn("settle any contradiction in the start point against current evidence before work "
                      "continues.", text)

    def test_main_and_in_say_the_same_about_opening_guides(self):
        """The guide for a schedule, a handoff that is not there or a script that cannot run has no `OPEN:` line."""
        self.assertIn("then another guide only where In or its script's `OPEN:` line says so;",
                      flat(SWITCH / "SKILL.md"))
        text = flat(REFS / "in.md")
        for phrase in (
            "Missing or different: stop, open [in-blocked.md](in-blocked.md)",
            "If it can't run, or the caller gave you complete records, open `in-blocked.md`.",
            "When a schedule or automatic run started this, not the person, open `in-blocked.md` before rendering",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_a_recorded_or_unknown_run_holds_every_sync(self):
        blocked = flat(REFS / "in-blocked.md")
        self.assertIn("a recorded or unknown one holds every sync", flat(SWITCH / "SKILL.md"))
        self.assertIn("Where it differs from [In](in.md) or [in-blocked.md](in-blocked.md), this guide wins: a "
                      "recorded or unknown run holds every later sync too, by hand included.",
                      flat(REFS / "in-roll.md"))
        self.assertIn("[in-roll.md](in-roll.md) wins over both", blocked)
        self.assertIn("**Sync only when agreed, and never with a recorded or unknown run:** then no step below "
                      "syncs either.", blocked)
        self.assertIn("and `--sync` only when step 2 allowed it", blocked)

    def test_the_remote_is_known_before_a_named_handoff_syncs(self):
        text = flat(REFS / "in.md")
        self.assertIn("run the script with `--record <its path>`, `CONTEXT.md` included, and first without "
                      "`--sync`. Its `Sync` fact names the remote; compare that with any repository the handoff "
                      "names.", text)
        self.assertIn("Unless `Sync` starts with synced (and `Notes sync`, when shown), never call this current "
                      "with GitHub: ATTENTION says it is this computer's copy, and why.", text)

    def test_the_ordinary_path_gets_what_governs_the_work(self):
        self.assertIn("**Get what governs the work** when the printed sources don't hold it: the active list the "
                      "start point names, current decisions, limits and risks, failures and running jobs,",
                      flat(REFS / "in.md"))

    def test_refusing_conductor_takes_a_no(self):
        self.assertIn("(“no, just fix the typo”): ordinary work, with only the approval they stated. They must say "
                      "no to it; naming work alone chooses it.", flat(REFS / "in.md"))

    def test_the_chief_of_staff_signal_reaches_out(self):
        self.assertIn("its Switch In printed `Chief of staff: on`, or `prepare` or `pickup` output carried",
                      flat(REFS / "out.md"))
        self.assertIn("settles a decision, never a push, release, install or live change.", flat(REFS / "in.md"))
        self.assertIn("“whether docs/work/queue.md exists is unknown”", flat(REFS / "in-chief-of-staff.md"))

    def test_a_failed_read_is_never_none(self):
        self.assertIn("`unknown: <reason>` goes in ATTENTION as not known, never as none.", flat(REFS / "in.md"))
        self.assertIn("Unknown is never no run.", flat(REFS / "in-roll.md"))
        self.assertIn("Branch, sync, Roll and pairings are not known, not absent.", flat(REFS / "in-blocked.md"))

    def test_a_held_sync_gives_its_real_reason(self):
        for name in ("in-roll.md", "in-blocked.md"):
            with self.subTest(name=name):
                self.assertRegex(flat(REFS / name), r"[Ii]gnore (any|a) hint .*?pick up with `--sync`")

    def test_a_finished_run_names_its_way_out(self):
        text = flat(REFS / "in-roll.md")
        self.assertIn("**A finished run nobody retired** still holds the sync", text)
        self.assertIn("`roll_retire.py`", text)
        self.assertIn("(../../conductor/references/managed-conductor.md#observe-stop-close)", text)
        self.assertIn("`/kerd:switch roll in`", text)

    def test_partial_and_mismatch(self):
        text = flat(REFS / "in-blocked.md")
        self.assertIn("Run the script again with `--preserve <exact path>` only "
                      "for a path the project's own records already say is kept out of Git on purpose", text)
        self.assertIn("Stop. This is not a fresh start, so show no ordinary arrival, no recommendation", text)

    def test_a_refused_part_starts_again_without_a_printed_command(self):
        text = flat(REFS / "in.md")
        self.assertIn("`REFUSED` means start again with the arrival command you first used.", text)
        self.assertNotIn("the command it prints", text)

    def test_reading_by_hand_keeps_the_scripts_checks(self):
        """Set-aside arguments and a script that can't run must not open what the script would refuse."""
        text = flat(REFS / "in-blocked.md")
        for phrase in (
            "Pass on the full `--notes-commit` the record gives and every `--preserve` and `--scope` this arrival "
            "was run with, so the same checks apply;",
            "use the one they name, never one wider than the folder this arrival is for.",
            "adding `--notes-commit <full sha>` when it records one, the `--preserve` and `--scope` the caller gave "
            "(never a wider scope),",
            "but only files Git tracks (`git ls-files --error-unmatch -- <path>`) inside the project and its scope, "
            "never through a link. The notes can't be checked then: don't read them;",
            "Git's last commit must hold none either: one deleted here is saved work, not a fresh start.",
            "A review is unknown too when step 3 couldn't confirm the notes, or the record names notes and no setting "
            "finds them.",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_facts_are_not_read_as_more_than_they_say(self):
        self.assertIn("One it lists as not read is a gap.", flat(REFS / "in.md"))
        self.assertIn("and from `Sync` whether anything had already moved.", flat(REFS / "in-blocked.md"))
        self.assertIn("Only a folder with no Git repository at all is different: a run is kept inside Git, so none "
                      "can be recorded there.", flat(REFS / "in-roll.md"))

    def test_the_team_guide_says_where_ids_come_from(self):
        """The script's output leaves session IDs out, and succession needs them."""
        text = flat(REFS / "in-team.md")
        self.assertIn("rev-parse --path-format=absolute --git-path kerd-agent/partners", text)
        self.assertIn("`--expected-session`", text)
        self.assertIn("`CLAUDE_CODE_SESSION_ID` or `CODEX_THREAD_ID`", text)
        self.assertIn("**When `Pairings` starts `unknown:`, stop here.** The store couldn't be read, so look for no "
                      "identities and send no notice.", text)
        self.assertIn("when a team row carries `attention`", text)


if __name__ == "__main__":
    unittest.main()
