import datetime as dt
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import capacity as c

NOW = dt.datetime(2026, 12, 24, 15, 0, tzinfo=dt.timezone.utc)
HALF = NOW + dt.timedelta(days=3.5)   # half the week still to run
SHORT = NOW + dt.timedelta(hours=3)


def codex(primary, secondary=None, **more):
    return {"rateLimits": {"limitId": "codex", "primary": primary, "secondary": secondary, **more}}


def window(used=38, minutes=10080, resets=HALF.timestamp()):
    return {"usedPercent": used, "windowDurationMins": minutes, "resetsAt": resets}


def running(pid):
    """Still executing: a dead process nobody has collected yet doesn't count."""
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(state) and not state.startswith("Z")


def ends(pid):
    for _ in range(60):
        if not running(pid):
            return True
        time.sleep(0.05)
    return False


FORKS = ("import subprocess,sys,time\n"
         "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'])\n"
         "open(%r,'w').write(str(p.pid)); time.sleep(60)")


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
            note = Path(folder) / "pid"
            began = time.monotonic()
            with self.assertRaisesRegex(c.Unread, "in time"):
                c.read_codex((sys.executable, "-c", FORKS % str(note)), timeout=2)
            self.assertLess(time.monotonic() - began, 6)
            self.assertTrue(ends(int(note.read_text())), "a grandchild outlived the read")

    def test_terminating_the_script_stops_its_children_promptly(self):
        with tempfile.TemporaryDirectory() as folder:
            notes, script = [Path(folder) / "one", Path(folder) / "two"], Path(folder) / "run.py"
            one, two = (repr(FORKS % str(note)) for note in notes)
            script.write_text(
                f"import sys; sys.path.insert(0, {str(Path(c.__file__).parent)!r}); import capacity as c\n"
                f"c.read_codex.__defaults__ = ((sys.executable, '-c', {one}), 50)\n"
                f"c.read_gemini.__defaults__ = ((sys.executable, '-c', {two}), 50)\n"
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
                self.assertTrue(ends(int(note.read_text())), "a grandchild outlived the script")

    def test_a_buffered_reply_after_the_deadline_is_late(self):
        with c.Child((sys.executable, "-c", "import time; time.sleep(9)"), 5) as child:
            child.buffer, child.deadline = b'{"id": 1, "result": {}}\n', time.monotonic() - 1
            with self.assertRaisesRegex(c.Unread, "in time"):
                child.answer(1)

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
                    codex(window(minutes=True)), codex(window(minutes=float("inf"))), codex(window(used=140)),
                    codex(window(used=True)), codex(window(used=float("nan"))), codex(window(used=10 ** 400)),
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

    def test_only_the_gemini_rows_count(self):
        found = c.read_gemini((sys.executable, "-c", f"print({self.ROWS!r})"))
        self.assertEqual((found["week"][0], found["short"][0]), (63.0, 5.0))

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
    def test_bad_figures_are_unread_not_a_crash(self):
        for week in (None, ["N/A", "2026-12-26T17:00-05:00"], ["65", "Saturday"], ["65", "2026-12-26"],
                     ["65", "2026-12-26T17:00"], ["65", "2026-12-26T17:00+00:99"],
                     ["65", "2026-12-26T17:00+24:00"], ["nan", "2026-12-26T17:00Z"]):
            with self.assertRaises(c.Unread):
                c.read_claude(week, None)
        self.assertEqual(c.moment("2026-12-26T17:00:01.5Z").microsecond, 500000)
        self.assertEqual(c.read_claude(["65%", "2026-12-26T17:00-05:00"], None)["week"][0], 65.0)

    def test_without_the_short_figure_it_is_unknown_not_room(self):
        row = c.assess("claude", {"week": (10.0, HALF)}, 2, NOW)
        self.assertEqual((row["now"], row["short"]), ("unknown", "unknown"))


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
