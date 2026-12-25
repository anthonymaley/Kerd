import datetime as dt
import fcntl
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import capacity as c

NOW = dt.datetime(2026, 12, 24, 15, 0, tzinfo=dt.timezone.utc)
HALF = NOW + dt.timedelta(days=3.5)   # half the week still to run
SHORT = NOW + dt.timedelta(hours=3)


def codex(primary, secondary=None, **more):
    return {"rateLimits": {"limitId": "codex", "primary": primary, "secondary": secondary, **more}}


def window(used=38, minutes=10080, resets=HALF.timestamp()):
    return {"usedPercent": used, "windowDurationMins": minutes, "resetsAt": resets}


def ends(note):
    """The grandchild holds the file lock until it exits."""
    with note.open() as ready:
        for _ in range(60):
            try:
                fcntl.flock(ready, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                time.sleep(0.05)
            else:
                return True
    return False


HOLDS_LOCK = """\
import fcntl, sys, time
with open(sys.argv[1], "w") as ready:
    fcntl.flock(ready, fcntl.LOCK_EX)
    ready.write("ready")
    ready.flush()
    time.sleep(60)
"""
FORKS = ("import subprocess,sys,time\n"
         f"subprocess.Popen([sys.executable, '-c', {HOLDS_LOCK!r}, %r])\n"
         "time.sleep(60)")


def judge(week, short=None, **more):
    return c.assess("codex", {"week": (100 - week, HALF), "short": short, **more}, 1, NOW)


SERVER = """
import sys, json
seen = []
for line in sys.stdin:
    m = json.loads(line); seen.append(m["method"])
    if m["method"] == "initialize":
        print(json.dumps({"method": "note"})); print(json.dumps({"id": True, "error": {}}))
        print(json.dumps({"id": 1, "result": {}}), flush=True)
    if m["method"] == "account/rateLimits/read" and seen[:2] == ["initialize", "initialized"]:
        print(json.dumps(%s), flush=True)
"""


class Codex(unittest.TestCase):
    def ask(self, reply, timeout=10):
        return c.read_codex((sys.executable, "-c", SERVER % repr(reply)), timeout)

    def test_live_exchange_in_order(self):
        self.assertEqual(self.ask({"id": 2, "result": codex(window(12))})["week"], (12.0, HALF))

    def test_an_error_or_a_reply_to_something_else_is_refused(self):
        with self.assertRaises(c.Unread):
            self.ask({"id": 2, "result": codex(window()), "error": {"code": 1}})
        with self.assertRaises(c.Unread):
            self.ask({"id": 3, "result": codex(window())}, timeout=1)

    def test_a_hang_stops_on_time_and_takes_its_children_with_it(self):
        with tempfile.TemporaryDirectory() as folder:
            note = Path(folder) / "ready"
            began = time.monotonic()
            with self.assertRaisesRegex(c.Unread, "in time"):
                c.read_codex((sys.executable, "-c", FORKS % str(note)), timeout=2)
            self.assertLess(time.monotonic() - began, 6)
            self.assertEqual(note.read_text(), "ready")
            self.assertTrue(ends(note), "a grandchild outlived the read")

    def test_terminating_the_script_stops_its_children_promptly(self):
        with tempfile.TemporaryDirectory() as folder:
            notes = [Path(folder) / name for name in c.PROVIDERS]
            script = Path(folder) / "run.py"
            readers = "".join(f"c.read_{name}.__defaults__ = ((sys.executable, '-c', {FORKS % str(note)!r}), 50)\n"
                              for name, note in zip(c.PROVIDERS, notes))
            script.write_text(
                f"import sys; sys.path.insert(0, {str(Path(c.__file__).parent)!r}); import capacity as c\n"
                f"{readers}"
                "c.main(['--plan', 'claude=1', '--plan', 'codex=1', '--plan', 'gemini=1'])\n")
            run = subprocess.Popen([sys.executable, "-B", str(script)], stdout=subprocess.DEVNULL)
            for _ in range(200):
                if all(note.exists() and note.read_text() for note in notes):
                    break
                time.sleep(0.05)
            began = time.monotonic()
            run.send_signal(signal.SIGTERM)
            self.assertEqual(run.wait(8), 143)
            self.assertLess(time.monotonic() - began, 5)
            for note in notes:
                self.assertEqual(note.read_text(), "ready")
                self.assertTrue(ends(note), "a grandchild outlived the script")

    def test_a_buffered_reply_after_the_deadline_is_late(self):
        with c.Child((sys.executable, "-c", "import time; time.sleep(9)"), 5) as child:
            child.buffer, child.deadline = b'{"id": 1, "result": {}}\n', time.monotonic() - 1
            with self.assertRaisesRegex(c.Unread, "in time"):
                child.answer(1)

    def test_stopping_while_a_child_is_starting_kills_it_after_registration(self):
        popen = subprocess.Popen

        def start_during_stop(*args, **kwargs):
            proc = popen(*args, **kwargs)
            self.assertFalse(c.CHILDREN)
            with self.assertRaises(SystemExit) as stop:
                c.stop()
            self.assertEqual(stop.exception.code, 143)
            return proc

        command = (sys.executable, "-c", "import time; time.sleep(60)")
        with patch.object(c, "STOPPING", c.threading.Event()), patch.object(c, "CHILDREN", set()), \
                patch.object(c.subprocess, "Popen", side_effect=start_during_stop):
            with c.Child(command, 5) as child:
                self.assertIn(child, c.CHILDREN)
                self.assertEqual(child.proc.wait(3), -signal.SIGKILL)

    def test_missing_silent_or_flooding_command(self):
        flood = "import sys\nwhile True: sys.stdout.write('x'*65536)"
        for command, why in ((("/no/such/codex",), "could not start"), ((sys.executable, "-c", ""), "closed"),
                             ((sys.executable, "-c", flood), "far more")):
            with self.assertRaisesRegex(c.Unread, why):
                c.read_codex(command, timeout=8)

    def test_windows_in_either_slot(self):
        both = c.codex_windows(codex(window(5, 300), window(38)))
        self.assertEqual((both["week"][0], both["short"][0]), (38.0, 5.0))
        self.assertIsNone(c.codex_windows(codex(window()))["short"])

    def test_unknown_or_malformed_windows_are_unread(self):
        for bad in (codex(None), codex(window(5, 300)), codex(window(), window()), codex(window(), window(1, 43200)),
                    codex(window(minutes=True)), codex(window(minutes=float("inf"))),
                    codex(window(used=101)), codex(window(used=140)), codex(window(used=True)),
                    codex(window(used=float("nan"))), codex(window(used=10 ** 400)),
                    codex(window(resets=float("inf"))), codex(window(resets=10 ** 18)), codex(window(resets=None)),
                    codex("x"), codex(window(), limitId="other"), {}, {"rateLimits": []}):
            with self.assertRaises(c.Unread, msg=str(bad)[:90]):
                c.codex_windows(bad)

    def test_a_left_out_slot_is_unknown_but_hides_no_nearly_used_week(self):
        for used, want in ((38, "unknown"), (95, "wait")):
            found = c.codex_windows({"rateLimits": {"limitId": "codex", "primary": window(used)}})
            self.assertEqual(c.assess("codex", found, 1, NOW)["now"], want)

    def test_free_reset_is_shown_only_while_available(self):
        def shown(credits):
            found = c.codex_windows({**codex(window()), "rateLimitResetCredits": credits})
            return c.assess("codex", found, 1, NOW)["free_reset_until"]
        self.assertEqual(shown({"credits": [{"status": "used", "expiresAt": SHORT.timestamp()}, 7,
                                            {"status": "available", "expiresAt": NOW.timestamp() - 9},
                                            {"status": "available", "expiresAt": HALF.timestamp()}]}),
                         HALF.isoformat())
        for damaged in (None, 1, {"credits": 1}, {"credits": {"a": 1}}, {"credits": None}):
            self.assertIsNone(shown(damaged))

    def test_a_reached_limit_survives_unreadable_figures(self):
        for reply in (codex(None, rateLimitReachedType="primary"), codex(window(resets=1), rateLimitReachedType="x"),
                      {**codex(None), "ordinaryUsageAllowed": False}, {"ordinaryUsageAllowed": False}):
            self.assertEqual(c.assess("codex", c.codex_windows(reply), 1, NOW)["now"], "wait")


class Gemini(unittest.TestCase):
    ROWS = ("Gemini Models\tWeekly Limit Remaining\t37%\t2026-12-28T13:25:25Z\n"
            "Gemini Models\tFive Hour Limit Remaining\t95%\t2026-12-24T18:45:10Z\n"
            "Claude and GPT models\tWeekly Limit Remaining\t100%\t\n")

    def test_default_command_disables_the_server(self):
        self.assertEqual(c.read_gemini.__defaults__, (("agy", "--no-server", "usage"), c.TIMEOUT))

    def test_only_the_gemini_rows_count(self):
        found = c.read_gemini((sys.executable, "-c", f"print({self.ROWS!r})"))
        self.assertEqual((found["week"][0], found["short"][0]), (63.0, 5.0))

    def test_weekly_remaining_through_110_percent_keeps_the_reset(self):
        reset = dt.datetime(2026, 12, 28, 13, 25, 25, tzinfo=dt.timezone.utc)
        for remaining, used in (("101", 0.0), ("110", 0.0), ("100", 0.0), ("37.5", 62.5), ("0", 100.0)):
            with self.subTest(remaining=remaining):
                found = c.gemini_windows(self.ROWS.replace("37%", f"{remaining}%"))
                self.assertEqual(found["week"], (used, reset))

    def test_remaining_above_110_percent_is_unread(self):
        for remaining in ("110.1", "111", "250"):
            with self.subTest(remaining=remaining), self.assertRaises(c.Unread):
                c.gemini_windows(self.ROWS.replace("37%", f"{remaining}%"))

    def test_incomplete_changed_or_failed_output_is_unread(self):
        week, short, other = self.ROWS.splitlines()
        for text in (other, week, week + "\n" + week + "\n" + short, self.ROWS.replace("37%", "lots"),
                     self.ROWS.replace("2026-12-28T13:25:25Z", ""), self.ROWS.replace("Z", "")):
            with self.assertRaises(c.Unread):
                c.gemini_windows(text)
        with self.assertRaises(c.Unread):
            c.read_gemini((sys.executable, "-c", f"print({self.ROWS!r}); raise SystemExit(3)"))

    def test_an_unstarted_window_has_no_reset(self):
        text = "\n".join(f"Gemini Models\t{kind} Limit Remaining\t100%\t" for kind in ("Weekly", "Five Hour"))
        row = c.assess("gemini", c.gemini_windows(text), 1, NOW)
        self.assertEqual((row["now"], row["ahead"]), ("yes", 0.0))


class Claude(unittest.TestCase):
    OPENING = "You are currently using your subscription to power your Claude Code usage"
    HEADING = "What's contributing to your usage?"
    USAGE = (f"{OPENING}\n\n"
             "Current week (all models): 65% used · day 5 of 7 · resets Dec 26 at 5pm (America/New_York)\n"
             "Current week (Fable): 8% used · resets Dec 26 at 5pm (America/New_York)\n\n"
             f"{HEADING}\n"
             "...")
    EMPTY_WEEK = "Current week (all models): 0% used"
    CLI = ("claude", "-p", "/usage", "--output-format", "json", "--no-session-persistence",
           "--settings", '{"disableAllHooks":true}')

    def block(self, *lines):
        return "\n".join((self.OPENING, "", *lines, "", self.HEADING))

    def reply(self, **changes):
        return {"is_error": False, "subtype": "success", "total_cost_usd": 0, "num_turns": 0,
                "result": self.USAGE, **changes}

    def command(self, output, code=0):
        return (sys.executable, "-c", f"import sys; assert sys.stdin.read() == ''; "
                f"sys.stdout.write({output!r}); raise SystemExit({code})")

    def cli_row(self, args):
        output = StringIO()
        with patch.object(c, "read_codex", return_value={"week": (0, None), "short": None}), \
                patch.object(c, "read_gemini", return_value={"week": (0, None), "short": None}), \
                patch.object(c.signal, "signal"), redirect_stdout(output):
            self.assertEqual(c.main(["--json", "--plan", "claude=1", "--plan", "codex=1", "--plan", "gemini=1",
                                     *args]), 0)
        return next(row for row in json.loads(output.getvalue()) if row["provider"] == "claude")

    def test_default_cli_reads_one_complete_answer_without_a_session(self):
        self.assertEqual(c.read_claude.__defaults__, (self.CLI, c.TIMEOUT))
        command = self.command(json.dumps(self.reply(result=self.block(self.EMPTY_WEEK)), indent=2))
        with patch.object(c.read_claude, "__defaults__", (command, c.TIMEOUT)):
            row = self.cli_row([])
        self.assertEqual((row["now"], row["week_left"], row["short"]), ("yes", 100, "none"))

    def test_exact_usage_text_uses_the_all_models_week_and_has_no_session(self):
        reset = c.moment("2026-12-26T22:00:00Z")
        self.assertEqual(c.claude_windows(self.USAGE, NOW),
                         {"week": (65, reset), "short": None, "models": {"Fable": (8, reset)}})
        output = json.dumps(self.reply())
        with patch.object(c, "claude_windows", wraps=c.claude_windows) as parse:
            found = c.read_claude(self.command(output))
        self.assertEqual((found["week"][0], found["short"]), (65, None))
        self.assertEqual(parse.call_args.args[0], self.USAGE)

    def test_bad_answers_and_failed_commands_are_unread(self):
        good = json.dumps(self.reply())
        for output in ("", "[]", good + "\n{}", "log\n" + good,
                       *(json.dumps(self.reply(**bad)) for bad in
                         ({"is_error": True}, {"subtype": "error"}, {"num_turns": 1}, {"num_turns": False},
                          {"num_turns": None}, {"result": {}}, {"result": ""}))):
            with self.subTest(output=output), self.assertRaises(c.Unread):
                c.read_claude(self.command(output))
        with self.assertRaisesRegex(c.Unread, "exit 3"):
            c.read_claude(self.command(good, code=3))

    def test_session_line_must_be_readable_and_unique(self):
        session = "Current session: 12% used · resets 3pm (America/New_York)"
        found = c.claude_windows(self.block(self.EMPTY_WEEK, session), NOW)
        self.assertEqual(found["short"], (12, c.moment("2026-12-24T20:00:00Z")))
        for line in (session + "\n" + session, "Current session: unknown", "Current session unavailable",
                     "Current week (all models): 0% used", "Current session: 101% used"):
            with self.subTest(line=line), self.assertRaises(c.Unread):
                c.claude_windows(self.block(self.EMPTY_WEEK, line), NOW)
        with self.assertRaises(c.Unread):
            c.claude_windows("Current week (Fable): 0% used", NOW)

    def test_only_a_complete_understood_block_can_show_no_short_window(self):
        for label in ("5-hour limit", "Session", "current session", "• Current session"):
            line = f"{label}: 97% used · resets 3pm (America/New_York)"
            with self.subTest(label=label):
                found = c.claude_windows(self.block(self.EMPTY_WEEK, line), NOW)
                self.assertNotIn("short", found)
                self.assertEqual(c.assess("claude", found, 1, NOW)["now"], "unknown")
        for text in (f"{self.OPENING}\n{self.EMPTY_WEEK}", f"{self.EMPTY_WEEK}\n{self.HEADING}"):
            with self.subTest(text=text):
                self.assertNotIn("short", c.claude_windows(text, NOW))
        spent = "Current week (all models): 97% used · resets Dec 26 at 5pm (America/New_York)"
        found = c.claude_windows(f"{self.OPENING}\n{spent}", NOW)
        row = c.assess("claude", found, 1, NOW)
        self.assertEqual((row["short"], row["now"]), ("unknown", "wait"))
        found = c.claude_windows(self.block(self.EMPTY_WEEK) + "\nContribution details", NOW)
        self.assertIsNone(found["short"])

    def test_model_weeks_are_reported_without_changing_the_verdict(self):
        reset = " · resets Dec 26 at 5pm (America/New_York)"
        found = c.claude_windows(self.block(self.EMPTY_WEEK, f"Current week (Fable): 100% used{reset}",
                                           f"Current week (Sonnet): 90% used{reset}",
                                           "Current week (Opus): 0% used"), NOW)
        row = c.assess("claude", found, 1, NOW)
        stamp = "2026-12-26T22:00:00+00:00"
        self.assertEqual(row["models"], [{"name": "Fable", "left": 0, "resets": stamp},
                                         {"name": "Sonnet", "left": 10, "resets": stamp},
                                         {"name": "Opus", "left": 100, "resets": None}])
        self.assertEqual((row["short"], row["now"]), ("none", "yes"))
        table = c.table([row])
        local = c.moment(stamp).astimezone().strftime("%a %H:%M")
        self.assertIn(f"Claude's Fable week is nearly gone (0% left, resets {local}).", table)
        self.assertNotIn("Sonnet", table)
        self.assertNotIn("Opus", table)

    def test_unreadable_or_duplicate_model_weeks_make_the_block_incomplete(self):
        valid = "Current week (Fable): 0% used"
        for bad in ("Current week (Fable): 100% used", "Current week (Fable): unknown",
                    "Current week (Fable): 1% used · resets 5pm (America/Unknown)", f"{valid}\n{valid}"):
            with self.subTest(line=bad):
                found = c.claude_windows(self.block(self.EMPTY_WEEK, bad, "Current week (Opus): 0% used"), NOW)
                self.assertNotIn("short", found)
                self.assertEqual(found["models"], {"Opus": (0, None)})

    def test_reset_dates_roll_forward_in_the_named_zone(self):
        for now, reset, want in (
            (NOW, "Dec 26 at 5:30pm (America/New_York)", "2026-12-26T22:30:00Z"),
            (c.moment("2026-12-31T22:00:00Z"), "Jan 1 at 5pm (America/New_York)", "2027-01-01T22:00:00Z"),
            (c.moment("2027-01-01T01:00:00Z"), "Jan 1 at 5pm (America/New_York)", "2027-01-01T22:00:00Z"),
            (c.moment("2026-12-25T04:30:00Z"), "12:30am (America/New_York)", "2026-12-25T05:30:00Z"),
            (c.moment("2026-12-24T20:30:00Z"), "3:30pm (America/New_York)", "2026-12-25T20:30:00Z"),
            (c.moment("2026-11-01T05:45:00Z"), "1:30am (America/New_York)", "2026-11-01T06:30:00Z"),
            (c.moment("2026-03-08T06:00:00Z"), "2:30am (America/New_York)", "2026-03-09T06:30:00Z"),
        ):
            with self.subTest(reset=reset):
                found = c.claude_windows(f"{self.EMPTY_WEEK} · resets {reset}", now)
                self.assertEqual(found["week"][1], c.moment(want))

    def test_bad_reset_shapes_and_zones_are_unread(self):
        for reset in ("Dec 26 at 5pm (America/Unknown)", "Dec 26 at 5pm", "Dec 32 at 5pm (America/New_York)",
                      "Dec 26 at 17:00 (America/New_York)", "Dec 26 at 5:60pm (America/New_York)",
                      "Dec 26 at 5pm (EST) trailing text"):
            with self.subTest(reset=reset), self.assertRaises(c.Unread):
                c.claude_windows(f"{self.EMPTY_WEEK} · resets {reset}", NOW)
        found = c.claude_windows(f"{self.EMPTY_WEEK} · resets Dec 23 at 5pm (America/New_York)", NOW)
        with self.assertRaisesRegex(c.Unread, "further away"):
            c.assess("claude", found, 1, NOW)

    def test_only_an_unused_window_may_omit_its_reset(self):
        session = "Current session: 0% used"
        found = c.claude_windows(self.EMPTY_WEEK + "\n" + session, NOW)
        self.assertEqual(found, {"week": (0, None), "short": (0, None), "models": {}})
        for text in (self.EMPTY_WEEK.replace("0%", "1%"), self.EMPTY_WEEK + "\n" + session.replace("0%", "1%")):
            with self.subTest(text=text), self.assertRaises(c.Unread):
                c.claude_windows(text, NOW)

    def test_bad_figures_are_unread_not_a_crash(self):
        for week in (["N/A", "2026-12-26T17:00-05:00"], ["65", "Saturday"], ["65", "2026-12-26"],
                     ["65", "2026-12-26T17:00"], ["65", "2026-12-26T17:00+00:99"],
                     ["65", "2026-12-26T17:00+24:00"], ["nan", "2026-12-26T17:00Z"]):
            with self.assertRaises(c.Unread):
                c.given_claude(week, None)
        self.assertEqual(c.moment("2026-12-26T17:00:01.5Z").microsecond, 500000)

    def test_usage_above_100_percent_is_unread(self):
        with self.assertRaises(c.Unread):
            c.claude_windows(self.USAGE.replace("65%", "101%"), NOW)

    def test_week_override_skips_the_reader_and_leaves_short_unknown_unless_given(self):
        reset = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)).isoformat()
        with patch.object(c, "read_claude", side_effect=AssertionError("override started Claude")):
            row = self.cli_row(["--claude-week", "10%", reset])
            both = self.cli_row(["--claude-week", "10%", reset, "--claude-short", "20%", reset])
        self.assertEqual(row["week_left"], 90)
        self.assertEqual((row["now"], row["short"]), ("unknown", "unknown"))
        self.assertEqual((both["short"], both["short_left"]), ("read", 80))

    def test_short_override_requires_the_week_override(self):
        stderr = StringIO()
        with patch.object(c, "gather", side_effect=AssertionError("invalid options started readers")), \
                redirect_stderr(stderr), self.assertRaises(SystemExit) as failure:
            c.main(["--claude-short", "20%", "2026-12-24T20:00:00Z"])
        self.assertEqual(failure.exception.code, 2)
        self.assertIn("--claude-short requires --claude-week", stderr.getvalue())


class Verdicts(unittest.TestCase):
    def test_a_reset_in_midweek_shows_at_once(self):
        self.assertEqual((judge(35)["now"], judge(35)["ahead"]), ("save", -15.0))
        self.assertEqual((judge(100)["now"], judge(100)["ahead"]), ("yes", 50.0))

    def test_exactly_level_is_not_overspending(self):
        for left in range(10, 100):
            resets = NOW + c.WEEK * left / 100
            for nudge, want in ((0, "yes"), (-1e-7, "save"), (0.01, "yes")):
                row = c.assess("codex", {"week": (100.0 - left - nudge, resets), "short": None}, 1, NOW)
                if left + nudge >= c.GONE:
                    self.assertEqual(row["now"], want, (left, nudge))

    def test_short_window_rules(self):
        soon = NOW + dt.timedelta(minutes=40)
        for week, short, want in ((80, (95.0, SHORT), "wait"), (80, (80.0, SHORT), "small only"),
                                  (80, (20.0, SHORT), "yes"), (80, (20.0, soon), "use first"),
                                  (30, (20.0, soon), "save"), (80, (80.0, soon), "small only"),
                                  (5, (0.0, SHORT), "wait"), (80, (20.0, NOW), "unknown"),
                                  (80, (20.0, NOW + dt.timedelta(hours=9)), "unknown"), (80, None, "yes")):
            self.assertEqual(judge(week, short)["now"], want, (week, short))

    def test_a_reached_limit_waits_whatever_the_figures_say(self):
        self.assertEqual(judge(90, reached=True)["now"], "wait")

    def test_old_or_impossible_weekly_figures_are_unread(self):
        for resets in (NOW, NOW - dt.timedelta(hours=1), NOW + dt.timedelta(days=8)):
            with self.assertRaises(c.Unread):
                c.assess("codex", {"week": (10.0, resets), "short": None}, 1, NOW)


class Gather(unittest.TestCase):
    def rows(self, sizes, clock=lambda: NOW, **used):
        def reader(value):
            def read():
                if value is None:
                    raise c.Unread("no answer")
                return {"week": (value, HALF), "short": None}
            return read
        return c.gather({name: reader(used.get(name)) for name in c.PROVIDERS}, sizes, clock)

    def test_order_uses_plan_size_and_an_unread_provider_comes_last(self):
        rows = self.rows({"claude": 2.0, "codex": 1.0, "gemini": 1.0}, claude=30, codex=20)
        self.assertEqual([r["provider"] for r in rows], ["claude", "codex", "gemini"])
        rows = self.rows(dict.fromkeys(c.PROVIDERS), claude=30, codex=20)
        self.assertEqual([r["provider"] for r in rows], ["codex", "claude", "gemini"])
        self.assertIsNone(rows[0]["ahead_units"])
        self.assertIn("compared by percent only", c.table(rows))
        self.assertIn("unknown: no answer", c.table(rows))

    def test_a_window_that_resets_while_others_answer_is_not_room(self):
        time_now = [HALF - dt.timedelta(minutes=1)]

        def slow():
            time_now[0] = HALF
            raise c.Unread("no answer")
        rows = c.gather({"claude": slow, "codex": lambda: {"week": (0.0, HALF), "short": None}, "gemini": slow},
                        dict.fromkeys(c.PROVIDERS, 1.0), lambda: time_now[0])
        self.assertEqual({row["now"] for row in rows}, {"unknown"})


class Sizes(unittest.TestCase):
    def test_file_override_and_errors(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "capacity.json"
            self.assertEqual(c.plan_sizes(path, None), dict.fromkeys(c.PROVIDERS))
            path.write_text(json.dumps({"plans": {"claude": 2, "codex": 1}}))
            self.assertEqual(c.plan_sizes(path, ["codex=3"]), {"claude": 2.0, "codex": 3.0, "gemini": None})
            for bad in ("codex=0", "codex=nan", "codex=1e308", "other=1", "codex"):
                with self.assertRaises(SystemExit):
                    c.plan_sizes(path, [bad])
            path.write_text("{")
            with self.assertRaises(SystemExit):
                c.plan_sizes(path, ["codex=1"])
            self.assertEqual(c.plan_sizes(path, ["claude=2", "codex=1", "gemini=1"])["claude"], 2.0)


if __name__ == "__main__":
    unittest.main()
