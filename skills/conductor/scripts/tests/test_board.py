"""Board text and keys, a real terminal, and fake tmux and provider commands."""

import contextlib
import curses
import errno
import fcntl
import io
import json
import os
from pathlib import Path
import pty
import select
import shlex
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import threading
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import board


def row(name, state, created="2026-12-24T10:00:00+00:00", /, **extra):
    return dict(id=name, name=name, state=state, created_at=created, provider="codex", model="gpt-6.2-sol",
                effort="medium", why="Check the export", detail=None, seconds=4500) | extra


SAMPLE_ROWS = board.ordered([
    row("export", "check_failed", why="Verify the records export", seconds=252),
    row("records", "running", provider="claude", model="sonnet", why="Describe the record format"),
    row("review", "preparing", provider="gemini", model="gemini-pro", seconds=4, why="Review the draft"),
    row("guide", "returned", why="Review the usage guide", seconds=800),
    row("examples", "passed", why="Check the examples", seconds=58),
])
SAMPLE_DETAIL = SAMPLE_ROWS[0] | {
    "role": "Builder", "folder": "/work/river/export", "changed": ["records.py", "test_records.py"],
    "checks": ["python3 test_records.py"], "check_results": [{"command": "python3 test_records.py", "exit_code": 1}],
    "reply": "The export writes a single file.\nOne check found a missing field.\nThe patch is ready.",
    "conductor_notes": [{"text": "Keep the original field name."}],
}
SAMPLE_CAPACITY = "Claude 34% · Codex 61% · Gemini 36%, save it"
RUN_NOW = 1798117200
SAMPLE_RUN = {
    "plan": {"title": "Night export"}, "state": "waiting", "end": RUN_NOW + 3600,
    "pieces": {"export": {"state": "review"}, "schema": {"state": "done"},
               "index": {"title": "Index", "state": "parked", "reason": "Needs a decision",
                         "questions": ["Keep the old index?"]}},
    "waiting": [{"piece": "export", "title": "Export", "for": "reviewer", "since": RUN_NOW - 1800},
                {"piece": "schema", "title": "Schema", "for": "approval", "since": RUN_NOW - 1500}],
    "sleep": {"until": RUN_NOW + 300, "why": "Give the provider time to reset"},
    "free": [{"provider": "codex", "why": "No piece is ready"},
             {"provider": "gemini", "why": "Waiting for review"}],
}


class TextTests(unittest.TestCase):
    def test_jobs_are_grouped_and_newest_first_in_each_group(self):
        rows = board.ordered([
            row("done", "passed"), row("back", "returned"),
            row("running", "running", "2026-12-24T12:00:00+02:00"),
            row("starting", "preparing", "2026-12-24T11:30:00+01:00"),
            row("checks", "check_failed"), row("outside", "out_of_bounds", "2026-12-24T13:00:00+00:00"),
            row("failed", "failed", "2026-12-24T11:00:00+00:00"),
            row("bad", "uncertain", None, name=None, why=None, detail="The record can't be read"),
        ])
        self.assertEqual([r["id"] for r in rows],
                         ["outside", "failed", "checks", "bad", "starting", "running", "back", "done"])
        self.assertEqual(board.heading("River", rows, 100), "River · 2 running · 4 needs attention · 1 back · 1 done")
        labels = [board.job_line(r, False, 100) for r in rows]
        for line, label in zip(labels, ("went outside its files", "failed", "checks failed", "unclear",
                                        "starting", "running", "back (not checked yet)", "done")):
            self.assertIn(label + " · ", line)
        self.assertIn("unclear · bad", labels[3])
        self.assertIn("The record can't be read", labels[3])

    def test_render_has_capacity_detail_notes_and_keys_at_both_widths(self):
        for width in (100, 50, 40):
            with self.subTest(width=width):
                lines = board.screen_lines("River", SAMPLE_ROWS, 0, SAMPLE_DETAIL,
                                           SAMPLE_CAPACITY, "", width, 24)
                self.assertTrue(all(board.width_of(line) <= width for line in lines), lines)
                self.assertEqual(len(lines), 24)
                attention = "1 needs attention" if width >= 50 else "1 attention"
                for part in ("2 running", attention, "1 back", "1 done"):
                    self.assertIn(part, lines[0])
                self.assertIn("Claude 34%", lines[1])
                self.assertIn("Codex 61%", lines[1])
                self.assertIn("checks failed · export", lines[2])
                text = "\n".join(lines)
                for part in ("Builder", "Codex · gpt-6.2-sol · medium", "Verify the records export",
                             "/work/river/export", "records.py", "failed (exit 1)", "The export writes",
                             "Keep the original field name", "Enter Open", "n Note", "q Quit"):
                    self.assertIn(part, text)

    def test_clipping_uses_cells_and_strips_controls(self):
        self.assertEqual(board.clip("界界界x", 6), "界界…")
        self.assertEqual(board.clip("e\u0301🐟x", 4), "e\u0301🐟x")
        self.assertEqual(board.clip("start\x1b\x07\t\n\u202e界\ud800end", 100), "start  界end")
        self.assertEqual(board.clip("hello", 0), "")
        lines = board.screen_lines("界\x1bRiver", [], 0, None, "reading…", "", 40, 10)
        self.assertIn("No jobs yet.", lines)
        self.assertNotIn("\x1b", "\n".join(lines))
        self.assertEqual(len(board.screen_lines("River", [], 0, None, "", "", 1, 1)), 1)

    def test_keys_move_and_open_only_when_there_is_a_job(self):
        for key, selected, count, result in [
            ("j", 0, 3, (1, None)), ("k", 1, 3, (0, None)), (curses.KEY_UP, 0, 3, (0, None)),
            (curses.KEY_DOWN, 2, 3, (2, None)), ("\n", 1, 3, (1, "open")),
            ("\r", 1, 3, (1, "open")), (curses.KEY_ENTER, 1, 3, (1, "open")), ("n", 1, 3, (1, "note")),
            ("\n", 0, 0, (0, None)), ("n", 0, 0, (0, None)), (curses.KEY_RESIZE, 1, 3, (1, None)),
            ("q", 0, 0, (0, "quit")),
        ]:
            with self.subTest(key=key):
                self.assertEqual(board.handle_key(key, selected, count), result)

    def test_the_selected_job_follows_its_id_after_refresh(self):
        running = row("chosen", "running")
        other = row("other", "passed")
        store = mock.Mock()
        store.common = ROOT
        store.list.side_effect = [[running], [running, other | {"state": "failed"}]]
        store.status.return_value = running
        view = board.Board(store)
        view.refresh()
        view.refresh()
        self.assertEqual(view.selected, 1)
        store.status.assert_called_with("chosen")
        lines = board.screen_lines("River", view.rows, 1, view.job, "reading…", "", 50, 8)
        self.assertTrue(any(line.startswith(">* running · chosen") for line in lines))

    def test_run_panel_prioritizes_attention_and_counts_even_the_hidden_entries(self):
        panel = board.run_lines(SAMPLE_RUN, RUN_NOW)
        summary, activity, attention = panel
        self.assertEqual(summary[:3], ("Run Night export", "waiting", "1 of 3 done"))
        self.assertEqual(attention, 2)
        self.assertEqual(activity[:2], ["! parked · Index · Needs a decision · Keep the old index?",
                                        "! waiting 30m · Export · reviewer"])
        self.assertTrue(activity[2].startswith("sleeping until "))
        self.assertEqual(activity[3:], ["waiting 25m · Schema · approval", "free · Codex · No piece is ready",
                                        "free · Gemini · Waiting for review"])
        for width in (100, 50):
            screen = board.screen_lines("River", SAMPLE_ROWS, 0, SAMPLE_DETAIL, SAMPLE_CAPACITY, "",
                                        width, 15, panel)
            self.assertIn("3 needs attention", screen[0])
            self.assertTrue(screen[2].startswith("Run Night"))
            self.assertIn("1 of 3 done", screen[2])
            self.assertIn("ends ", screen[2])
            self.assertEqual(screen[6], "and 3 more")
            self.assertIn("checks failed", screen[7])
            self.assertTrue(all(board.width_of(line) <= width for line in screen))

    def test_partial_run_data_keeps_missing_times_and_reasons_readable(self):
        summary, activity, attention = board.run_lines(
            {"state": "waiting_for_review", "plan": [], "pieces": {"x": None},
             "sleep": {"why": "later", "until": "invalid"}, "waiting": [{"piece": "x", "since": []}],
             "free": ["codex", {"provider": "claude"}]}, RUN_NOW)
        self.assertEqual(summary, ("Run Untitled run", "waiting for review", "0 of 1 done", "ends time unknown"))
        self.assertEqual(activity, ["sleeping until time unknown: later", "waiting · x · reason unknown",
                                    "free · Claude · reason unknown"])
        self.assertEqual(attention, 0)

    def test_a_capacity_read_runs_away_from_the_view_and_is_throttled(self):
        started, finish = threading.Event(), threading.Event()

        def gather(*args):
            started.set()
            finish.wait(5)
            return [{"provider": "claude", "week_left": 34, "now": "yes"},
                    {"provider": "codex", "week_left": 61, "now": "yes"},
                    {"provider": "gemini", "week_left": 36, "now": "save"}]

        cache = board.Capacity()
        with mock.patch.object(board.capacity, "gather", side_effect=gather) as read:
            self.addCleanup(finish.set)
            self.assertEqual(cache.poll(10), "reading…")
            self.assertTrue(started.wait(2))
            self.assertEqual(cache.poll(250), "reading…")
            finish.set()
            cache.thread.join(2)
            self.assertEqual(cache.poll(309), SAMPLE_CAPACITY)
            self.assertEqual(read.call_count, 1)
            cache.poll(310)
            cache.thread.join(2)
            self.assertEqual(read.call_count, 2)

    def test_capacity_has_a_plain_failure_and_preserves_partial_results(self):
        self.assertEqual(board.capacity_text([]), "couldn't read")
        self.assertEqual(board.capacity_text([{"provider": "codex", "week_left": 61, "now": "yes"}]),
                         "Claude couldn't read · Codex 61% · Gemini couldn't read")
        cache = board.Capacity()
        with mock.patch.object(board.capacity, "gather", side_effect=RuntimeError("usage failed")):
            cache.poll(0)
            cache.thread.join(2)
        self.assertEqual(cache.poll(1), "couldn't read")


FAKE_TMUX = '''
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
with open(os.environ["TMUX_LOG"], "a") as log:
    log.write(json.dumps(args) + "\\n")
tag = Path(os.environ["TMUX_TAG"])
if args[0] == "display-message":
    print("$72")
elif args[0] == "list-windows":
    print(tag.read_text() if tag.exists() else "")
elif args[0] == "new-window":
    print("@42")
elif args[0] == "set-option":
    tag.write_text(args[-1])
else:
    sys.exit(3)
'''


class ProjectTests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix="kerd-board-test-")
        self.addCleanup(area.cleanup)
        self.area = Path(area.name).resolve()
        self.project = self.area / "River's project;"
        self.project.mkdir()
        subprocess.run(["git", "init", "-q", str(self.project)], check=True, timeout=15)
        self.store = board.Jobs(self.project)
        self.bin = self.area / "bin"
        self.bin.mkdir()
        settings = mock.patch.dict(os.environ, {
            "PATH": os.pathsep.join([str(self.bin), os.environ["PATH"]]),
            "TMUX": "", "TMUX_PANE": "",
            "TMUX_LOG": str(self.area / "tmux.log"), "TMUX_TAG": str(self.area / "tmux.tag"),
        })
        settings.start()
        self.addCleanup(settings.stop)

    def record(self, name="export", **changes):
        job = row(name, "returned", project=str(self.project), folder=str(self.project), role="Builder",
                  version=1, write=True, allow=[], checks=[], context=[], notes=[], collecting=False,
                  timeout_minutes=60, base=None, branch=None, git_dir=str(self.store.common),
                  returned_at="2026-12-24T11:00:00+00:00", session_id="test-session", worker_status="completed",
                  reply="One reply", stopped=None, check_copy=None) | changes
        self.store.save(job)
        return job["id"]

    def test_run_selection_prefers_newest_unfinished_and_ignores_damage_and_old_finishes(self):
        folder = self.store.common / "kerd-runs"
        folder.mkdir()

        def fixture(name, state, created, **extra):
            path = folder / (name + ".json")
            path.write_text(json.dumps({"plan": {"title": name}, "state": state, "created_at": created} | extra))
            return path

        (folder / "damaged.json").write_text("{")
        newest = fixture("recent", "finished", RUN_NOW - 60, finished_at=RUN_NOW - 5)
        older = fixture("older", "running", RUN_NOW - 500)
        current = fixture("current", "running", RUN_NOW - 400)
        fixture("old-finish", "finished", RUN_NOW - 30, end=RUN_NOW - 86401)
        view = board.Board(board.ViewJobs(self.project))
        view.refresh()
        picked = board.read_run(folder, RUN_NOW)
        self.assertEqual(picked[0][:2], ("Run current", "stopped unexpectedly"))
        self.assertFalse(current.with_suffix(".live").exists())
        self.assertIsNotNone(view.run_panel)
        current.unlink()
        older.unlink()
        self.assertEqual(board.read_run(folder, RUN_NOW)[0][:2], ("Run recent", "finished"))
        newest.unlink()
        self.assertIsNone(board.read_run(folder, RUN_NOW))

    def test_run_lock_probe_leaves_the_runners_lock_and_file_alone(self):
        folder = self.store.common / "kerd-runs"
        folder.mkdir()
        record = folder / "run.json"
        record.write_text(json.dumps(SAMPLE_RUN))
        live = record.with_suffix(".live")
        code = ("import fcntl, sys; lock = open(sys.argv[1], 'w'); "
                "fcntl.lockf(lock, fcntl.LOCK_EX); print('ready', flush=True); sys.stdin.read()")
        with subprocess.Popen([sys.executable, "-B", "-c", code, str(live)], text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as runner:
            try:
                self.assertTrue(select.select([runner.stdout], [], [], 5)[0])
                self.assertEqual(runner.stdout.readline().strip(), "ready")
                for _ in range(2):
                    self.assertEqual(board.read_run(folder, RUN_NOW)[0][1], "waiting")
            finally:
                runner.communicate(timeout=5)
        self.assertTrue(live.exists())
        for state in ("waiting", "starting", "running", "finishing"):
            record.write_text(json.dumps(SAMPLE_RUN | {"state": state}))
            self.assertEqual(board.read_run(folder, RUN_NOW)[0][1], "stopped unexpectedly", state)

    def test_run_the_person_stopped_leaves_after_a_day(self):
        folder = self.store.common / "kerd-runs"
        folder.mkdir()
        record = folder / "run.json"
        for ago, shown in ((3600, True), (90000, False)):
            record.write_text(json.dumps(SAMPLE_RUN | {"state": "stopped", "end": RUN_NOW - ago}))
            os.utime(record, (RUN_NOW - ago,) * 2)
            run = board.read_run(folder, RUN_NOW)
            self.assertEqual(run and run[0][1], "stopped" if shown else None)

    def test_nonzero_conversation_reports_exit_before_collecting_note(self):
        job_id = self.record()
        with contextlib.redirect_stdout(io.StringIO()) as printed, \
                mock.patch("builtins.input", side_effect=["Keep it", "", "yes"]):
            answer = board.converse(self.project, job_id, str(self.project), ["/bin/sh", "-c", "exit 7"])
        self.assertEqual(answer, "Sent to Conductor.")
        self.assertLess(printed.getvalue().index("exit code 7"), printed.getvalue().index("export"))
        self.assertEqual(self.store.read_notes(job_id)[0]["text"], "Keep it")

    def script(self, name, source):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + source, encoding="utf-8")
        path.chmod(0o755)

    def fake_tmux(self):
        source = self.area / "tmux.py"
        source.write_text(FAKE_TMUX, encoding="utf-8")
        self.script("tmux", f'exec {shlex.quote(sys.executable)} -B {shlex.quote(str(source))} "$@"\n')
        os.environ.update(TMUX="fake-server", TMUX_PANE="%12")

    def test_read_only_refresh_observes_return_and_unreadable_record_without_writing(self):
        job_id = self.record(state="running", returned_at=None)
        path = self.store.path(job_id)
        old = path.read_bytes()
        self.store.path("cut").write_text("{")
        self.store.path("utf8").write_bytes(b"\xff")
        runner = self.store.common / "cross-llm" / "requests" / job_id / "result.json"
        runner.parent.mkdir(parents=True)
        runner.write_text(json.dumps({"status": "completed", "session_id": "test-session",
                                      "finished_at": "2026-12-24T11:00:00+00:00", "reply": "Returned"}))

        view = board.ViewJobs(self.project)
        records = {record["id"]: record for record in view.list()}
        self.assertEqual(records[job_id]["state"], "returned")
        self.assertEqual((records["cut"]["state"], records["utf8"]["state"]), ("uncertain", "uncertain"))
        self.assertEqual(view.status(job_id)["reply"], "Returned")
        self.assertEqual(path.read_bytes(), old)
        self.assertFalse(self.store.path(job_id, ".lock").exists())

    def test_damaged_notes_are_named_on_the_row_and_job_state_stays_readable(self):
        job_id = self.record()
        self.store.path(job_id, ".notes").write_text("[")
        view = board.ViewJobs(self.project)
        row, = view.list()
        self.assertEqual(row["state"], "returned")
        self.assertIn("Notes can't be read", board.job_line(row, True, 40))
        board_view = board.Board(view)
        board_view.refresh()
        self.assertIn(job_id, board_view.job["notes_error"])

    def test_view_rechecks_the_runner_during_the_result_grace_without_sleeping(self):
        for name in ("finishing", "interrupted"):
            self.record(name=name, state="running", returned_at=None)
            runner = self.store.common / "cross-llm" / "requests" / name / "result.json"
            runner.parent.mkdir(parents=True)
            board.ask.save(runner, {"status": "running"})
        view = board.ViewJobs(self.project)
        with mock.patch.object(board.time, "monotonic", return_value=100) as clock, \
                mock.patch.object(board.time, "sleep", side_effect=AssertionError("the view cannot sleep per job")):
            self.assertEqual([row["state"] for row in view.list()], ["running", "running"])
            self.assertAlmostEqual(view.next_refresh(100), 100.05)
            clock.return_value = 100.25
            board.ask.save(self.store.common / "cross-llm" / "requests" / "finishing" / "result.json",
                           {"status": "completed"})
            states = {row["id"]: row["state"] for row in view.list()}
            self.assertEqual(states, {"finishing": "returned", "interrupted": "running"})
            clock.return_value = 100.5
            self.assertEqual(view.status("interrupted")["state"], "uncertain")
            self.assertEqual(view.next_refresh(100.5), 102.5)

    def test_hup_and_term_exit_through_curses_and_capacity_cleanup(self):
        for sig in (signal.SIGHUP, signal.SIGTERM):
            with self.subTest(signal=sig):
                view = board.Board(board.ViewJobs(self.project))
                previous = signal.getsignal(sig)
                with mock.patch.object(board.curses, "wrapper", side_effect=lambda *_: signal.raise_signal(sig)), \
                        mock.patch.object(view.capacity, "close") as close:
                    self.assertIsNone(view.run())
                    close.assert_called_once()
                self.assertIs(signal.getsignal(sig), previous)

    def test_window_outside_tmux_prints_one_shell_quoted_command(self):
        output = board.board_window(self.project)
        self.assertEqual(shlex.split(output), [sys.executable, "-B", str(board.SCRIPT), "--project", str(self.project)])

    def test_window_tags_the_returned_window_and_checks_the_tag_before_opening_again(self):
        self.fake_tmux()
        self.assertIn("Opened", board.board_window(self.project))
        self.assertIn("already open", board.board_window(self.project))
        calls = [json.loads(line) for line in (self.area / "tmux.log").read_text().splitlines()]
        self.assertEqual(calls[0], ["display-message", "-p", "-t", "%12", "#{session_id}"])
        self.assertEqual(calls[1], ["list-windows", "-t", "$72", "-F", "#{@kerd-jobs-project}"])
        new = calls[2]
        self.assertEqual(new[:10], ["new-window", "-d", "-P", "-F", "#{window_id}", "-t", "$72:",
                                    "-n", "kerd jobs", "--"])
        self.assertEqual(json.loads(new[-1])[-2:], ["--project", str(self.project)])
        self.assertEqual(calls[3], ["set-option", "-w", "-t", "@42", board.WINDOW_OPTION,
                                    os.fsencode(self.store.common).hex()])
        self.assertEqual(calls[4:], calls[:2])

    def test_tmux_worker_command_resumes_in_its_folder_and_saves_only_the_approved_note(self):
        self.fake_tmux()
        job_id = self.record()
        opened = board.ViewJobs(self.project).open(job_id)
        command = board.opened_command(opened)
        self.script("codex", 'printf "%s\\n" "$PWD" "$@"\n')
        board.window_conversation(self.project, job_id, "export", opened["folder"], command)
        calls = [json.loads(line) for line in (self.area / "tmux.log").read_text().splitlines()]
        new = calls[-1]
        self.assertEqual(new[:9], ["new-window", "-P", "-F", "#{window_id}", "-t", "$72:",
                                    "-n", "export", "--"])
        for answer in ("n", "y"):
            worker = subprocess.run(new[9:], input=f"Use this.\nKeep the field.\n{answer}\n", text=True,
                                    check=True, capture_output=True, timeout=15)
            self.assertIn(f"{self.project}\nresume\ntest-session\n--sandbox\nworkspace-write", worker.stdout)
            self.assertIn(board.PROMPT, worker.stdout)
            self.assertIn("Use this.\nKeep the field.\nSend this to Conductor? y/n", worker.stdout)
            notes = self.store.read_notes(job_id)
            self.assertEqual([note["text"] for note in notes], [] if answer == "n" else ["Use this.\nKeep the field."])

    def test_note_can_be_skipped_without_confirming(self):
        job_id = self.record()
        with mock.patch("builtins.input", return_value="") as read, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(board.ask_note(self.project, job_id), "")
        read.assert_called_once_with(board.PROMPT + "\n")
        self.assertNotIn("person_notes", self.store.load(job_id))

    def test_flush_reports_and_discards_an_unterminated_pasted_line(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        original = termios.tcgetattr(slave)
        os.write(master, b"extra without Enter")
        with mock.patch.object(board.sys.stdin, "fileno", return_value=slave):
            self.assertTrue(board.flush_input())
            self.assertFalse(board.flush_input())
        self.assertEqual(termios.tcgetattr(slave), original)

    def test_note_names_job_validates_confirmation_and_retries_the_same_text(self):
        job_id = self.record()
        answers = ["first\nsecond\nextra", "maybe", "YeS", "yes"]
        with mock.patch.object(board.Jobs, "note", autospec=True) as save, \
                mock.patch("builtins.input", side_effect=answers) as read, \
                contextlib.redirect_stdout(io.StringIO()) as output:
            save.side_effect = [OSError("disk full"), {"text": "first\nsecond"}]
            self.assertEqual(board.ask_note(self.project, job_id), "Sent to Conductor.")
        self.assertEqual([c.args[2] for c in save.call_args_list], ["first\nsecond"] * 2)
        self.assertIn("export", output.getvalue())
        self.assertIn("left out", output.getvalue())
        self.assertIn("disk full", output.getvalue())
        self.assertEqual(sum("Send this" in c.args[0] for c in read.call_args_list), 2)
        with mock.patch("builtins.input", side_effect=["hello", "", "NO"]), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(board.ask_note(self.project, job_id), "Not sent.")
        with mock.patch("builtins.input", side_effect=["x" * 2001, ""]) as read, contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "2,000"):
                board.ask_note(self.project, job_id)
            self.assertEqual(read.call_count, 2)

    def test_converse_does_not_raise_keyboard_interrupt_in_its_parent(self):
        job_id = self.record()
        real = subprocess.run

        def run(command, **kwargs):
            if command != ["worker"]:
                return real(command, **kwargs)
            self.assertIsNot(signal.getsignal(signal.SIGINT), signal.SIG_IGN)
            signal.raise_signal(signal.SIGINT)
            finished.append(True)
            return real([sys.executable, "-I", "-B", "-c",
                         "import signal; assert signal.getsignal(signal.SIGINT) != signal.SIG_IGN"], **kwargs)
        finished = []
        with mock.patch.object(board.subprocess, "run", side_effect=run), mock.patch.object(board, "ask_note"):
            board.converse(self.project, job_id, str(self.project), ["worker"])
        self.assertEqual(finished, [True])

    def test_window_bootstraps_ignore_modules_in_the_starting_folder(self):
        self.fake_tmux()
        job_id = self.record()
        board.window_conversation(self.project, job_id, job_id, str(self.project), ["/bin/sh", "-c", ":"])
        new = json.loads((self.area / "tmux.log").read_text().splitlines()[-1])
        (self.project / "json.py").write_text("raise RuntimeError('loaded working-directory json')")
        done = subprocess.run(new[new.index("--") + 1:], cwd=self.project, input="\n", text=True,
                              capture_output=True, timeout=8)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(board.PROMPT, done.stdout)
        payload = json.loads(new[-1])
        self.assertIn("-I", payload[:3])
        direct = subprocess.run(payload, cwd=self.project, input="\n", text=True, capture_output=True, timeout=8)
        self.assertEqual(direct.returncode, 0, direct.stderr)

    def test_conversation_lock_refuses_a_second_process_while_notes_still_work(self):
        self.fake_tmux()
        job_id = self.record()
        self.script("worker", "echo started\nread line\n")
        board.window_conversation(self.project, job_id, job_id, str(self.project), ["worker"])
        new = json.loads((self.area / "tmux.log").read_text().splitlines()[-1])
        command = new[new.index("--") + 1:]
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as first:
            try:
                self.assertTrue(select.select([first.stdout], [], [], 8)[0])
                self.assertEqual(first.stdout.readline(), "started\n")
                child = subprocess.run(command, input="\n", text=True, capture_output=True, timeout=8)
                self.assertIn("already open", child.stdout)
                self.assertNotIn("started", child.stdout)
                with self.assertRaisesRegex(board.ask.Busy, "already open"):
                    board.check_conversation(self.store, job_id)
                with self.assertRaisesRegex(board.ask.Busy, "already open"):
                    board.converse(self.project, job_id, str(self.project), ["/bin/sh", "-c", ":"])
                self.store.note(job_id, "Still able to write")
                with self.store.lock(job_id, wait=0):
                    self.assertIsNone(first.poll())
                first.communicate("\n\n", timeout=8)
                self.assertEqual(first.returncode, 0)
            finally:
                if first.poll() is None:
                    first.kill()
        with mock.patch("builtins.input", return_value=""), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(board.converse(self.project, job_id, str(self.project), ["/bin/sh", "-c", ":"]), "")

    def test_tmux_conversation_start_error_waits_for_enter(self):
        self.fake_tmux()
        job_id = self.record()
        board.window_conversation(self.project, job_id, job_id, str(self.project), ["/nonexistent-worker"])
        new = json.loads((self.area / "tmux.log").read_text().splitlines()[-1])
        with subprocess.Popen(new[new.index("--") + 1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True) as child:
            try:
                if select.select([child.stdout], [], [], 8)[0]:
                    first = child.stdout.readline()
                else:
                    self.fail("No error printed")
                self.assertIn("couldn't start", first)
                self.assertIsNone(child.poll())
                self.assertIn("Press Enter", child.stdout.read(len("Press Enter")))
                child.communicate("\n", timeout=8)
                self.assertEqual(child.returncode, 2)
            finally:
                if child.poll() is None:
                    child.kill()

    def test_real_curses_draws_resizes_handles_open_errors_and_leaves_on_q(self):
        active = self.record(name="active", state="running", returned_at=None, reply=None)
        self.record(name="back")
        runner = self.store.common / "cross-llm" / "requests" / active / "result.json"
        runner.parent.mkdir(parents=True)
        runner.write_text('{"status":"running","owner_pid":1}')
        lock = self.store.common / "cross-llm" / "sessions" / (active + ".lock")
        lock.parent.mkdir()
        held = lock.open("w")
        self.addCleanup(held.close)
        fcntl.flock(held, fcntl.LOCK_EX)
        for provider in ("codex", "claude", "agy"):
            self.script(provider, 'if [ "$1" = resume ]; then echo "Conversation resumed"; else sleep 20; fi\n')
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 100, 0, 0))
        try:
            child = subprocess.Popen([sys.executable, "-B", str(board.SCRIPT), "--project", str(self.project)],
                                     stdin=slave, stdout=slave, stderr=slave, start_new_session=True,
                                     env={**os.environ, "TERM": "xterm", "PYTHONIOENCODING": "utf-8"})
        finally:
            os.close(slave)

        def stop():
            if child.poll() is None:
                child.kill()
                child.wait(timeout=10)

        self.addCleanup(stop)
        output = bytearray()

        def see(part, timeout=8):
            deadline = time.monotonic() + timeout
            while part not in output and time.monotonic() < deadline:
                if select.select([master], [], [], 0.1)[0]:
                    try:
                        chunk = os.read(master, 8192)
                    except OSError as error:
                        if error.errno != errno.EIO:
                            raise
                        break
                    if not chunk:
                        break
                    output.extend(chunk)
            self.assertIn(part, output, output.decode(errors="replace"))

        see(b"running")
        see(b"active")
        os.write(master, b"\r")
        see(b"conversation can't")
        fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 19, 40, 0, 0))
        os.kill(child.pid, signal.SIGWINCH)
        output.clear()
        see(b"active")
        # A resize whose signal never arrives is still drawn, at the next redraw.
        fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 21, 60, 0, 0))
        output.clear()
        see(b"active")
        os.write(master, b"j\r")
        see(b"Conversation resumed")
        see(b"What did you decide?")
        os.write(master, b"\n")
        output.clear()
        see(b"active")
        os.write(master, b"n")
        see(b"What did you decide?")
        os.write(master, b"Keep the original format.\nUse this version.\nyes\nq\n")
        see(b"Extra input was left out.")
        see(b"Send this to Conductor? y/n")
        self.assertEqual(self.store.read_notes("back"), [])
        os.write(master, b"y\nq\n")
        see(b"Sent to Conductor.")
        output.clear()
        os.write(master, b"q")
        see(b"\x1b[?1049l")
        try:
            self.assertEqual(child.wait(timeout=6), 0, output.decode(errors="replace"))
        except subprocess.TimeoutExpired:
            self.fail(output.decode(errors="replace"))
        self.assertEqual(self.store.load(active)["state"], "running")
        self.assertEqual([note["text"] for note in self.store.read_notes("back")],
                         ["Keep the original format.\nUse this version."])


MIXED_USAGE = "Claude 31% · Codex 57% · Gemini 34%, save it"
LONG_LABEL = "Pick the tester list and confirm who can run the live release checklist before Friday afternoon"

MIXED_SCREEN = """All projects · 3 need you · 2 working · 2 idle
Claude 31% · Codex 57% · Gemini 34%, save it
Needs you
> launch · Confirm the release date · 7h
{tester}
  alapah · asks for input · 25m
Working
  cosplay · session busy
  Kerd · 2 sessions busy, run First run: 2 of 3 done, ends 14:50
Idle
  obair · 5h
  apple-music · 3h

{folder}
Older than a week: 2 sessions in 2 projects
Codex sessions omitted: open status unavailable.
↑/↓ j/k Move  Enter Project  q Quit"""


class AllProjectsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="kerd-all-test-")
        self.addCleanup(temp.cleanup)
        self.area = Path(temp.name).resolve()
        self.home = self.area / "home"
        self.home.mkdir()
        self.bin = self.area / "bin"
        self.bin.mkdir()
        environment = mock.patch.dict(os.environ, {
            "HOME": str(self.home), "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "TMUX": "", "TMUX_PANE": "",
        })
        environment.start()
        self.addCleanup(environment.stop)
        self.index = board.project_index()
        self.now = board.datetime(2026, 12, 24, 13, 50).timestamp()
        self.projects = board.Projects()

    def git(self, folder, *arguments):
        return subprocess.run(["git", "-C", str(folder), *arguments], capture_output=True, check=True, timeout=10)

    def repo(self, name):
        folder = self.area / name
        folder.mkdir()
        self.git(folder, "init", "-q")
        return folder

    def file(self, path, contents, ago=0):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
        os.utime(path, (self.now - ago, self.now - ago))
        return path

    def session(self, folder, ident, status, ago, **extra):
        slug = "".join(c if c.isascii() and c.isalnum() else "-" for c in str(folder))
        self.file(self.home / ".claude/projects" / slug / (ident + ".jsonl"), "opaque transcript", ago)
        return {"cwd": str(folder), "sessionId": ident, "status": status, "kind": "interactive",
                "startedAt": int((self.now - 36000) * 1000), "name": "Saved title, never show"} | extra

    def asks(self, folder, question, ago):
        self.file(folder / "TODO.md",
                  f"## Now\n### Asks\n\n| Id | Question |\n| --- | --- |\n| 1 | {question} |\n", ago)

    def run_record(self, folder, name, **changes):
        return self.file(folder / ".git/kerd-runs" / f"{name}.json", json.dumps(SAMPLE_RUN | changes))

    def fake_claude(self, command):
        program = self.file(self.bin / "claude", '#!/bin/sh\ntest "$*" = "agents --json" || exit 7\n' + command)
        program.chmod(0o700)

    def view(self, screen, draw):
        window = mock.Mock()
        window.getmaxyx.return_value = 24, 80
        with mock.patch.object(screen.capacity, "poll", return_value=MIXED_USAGE), \
                mock.patch.object(board, "hide_cursor"), mock.patch.object(board, "draw", side_effect=draw), \
                mock.patch.object(time, "time", return_value=self.now):
            return screen.view(window)

    def fake_git(self, body):
        real = shlex.quote(shutil.which("git"))
        program = self.file(self.bin / "git", '#!/bin/sh\n' + body + f'\nexec {real} "$@"\n')
        program.chmod(0o700)

    def stall_git(self, root):
        pids = self.area / "git-pids"
        lock = self.area / "git-child.lock"
        sleeper = ("import fcntl, sys, time; lock = open(sys.argv[1], 'w'); "
                   "fcntl.flock(lock, fcntl.LOCK_EX); lock.write('ready'); lock.flush(); time.sleep(20)")
        self.fake_git(f'''
if [ "${{1:-}}" = "-C" ]; then test "$2" = {shlex.quote(str(root))}; else test "$PWD" = {shlex.quote(str(root))}; fi
if [ "$?" -eq 0 ]; then
    {shlex.quote(sys.executable)} -B -c {shlex.quote(sleeper)} {shlex.quote(str(lock))} &
    child=$!
    while [ ! -s {shlex.quote(str(lock))} ]; do /bin/sleep 0.01; done
    echo "$$ $child" > {shlex.quote(str(pids))}
    wait
    exit 7
fi
''')

        def cleanup():
            if pids.exists():
                for pid in pids.read_text().split():
                    with contextlib.suppress(ProcessLookupError):
                        os.kill(int(pid), signal.SIGKILL)

        self.addCleanup(cleanup)
        return pids

    def assert_git_stopped(self, pids):
        parent, _ = map(int, pids.read_text().split())
        with self.assertRaises(ProcessLookupError):
            os.kill(parent, 0)
        with (self.area / "git-child.lock").open("rb") as lock:
            deadline = time.monotonic() + 0.5
            while True:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    self.assertLess(time.monotonic(), deadline, "Git's child is still running")
                    time.sleep(0.01)
        pids.unlink()

    def test_hung_git_leaves_other_projects_current_and_keeps_keys_working(self):
        slow, current = [self.repo(name) for name in ("3of3", "Kerd")]
        rows = [self.session(slow, "blocked", "waiting", 300, waitingFor="approval"),
                self.session(current, "free", "idle", 120)]
        self.asks(current, "Review the export", 60)
        self.file(self.index, json.dumps([str(slow), str(current)]))
        pids = self.stall_git(slow)
        screen = board.AllBoard()
        deadline = time.monotonic() + 9
        moving, final = [], []

        def draw(_window, lines, _again):
            self.assertLess(time.monotonic(), deadline, lines)
            if "1 project couldn't be read: 3of3" in lines:
                if moving:
                    final.extend(lines)
                    return "q"
                moving.append(True)
                return "j"
            self.assertIn("Reading…", lines)
            self.assertIn(board.ALL_KEYS, lines)
            time.sleep(0.01)
            return "k"

        with mock.patch.object(screen.sessions, "poll", return_value=(rows, "")), \
                mock.patch.object(board.curses, "wrapper", side_effect=lambda _view: self.view(screen, draw)):
            screen.run()
        self.assertIn("  3of3 · waiting for approval · 5m", final)
        self.assertIn("> Kerd · Review the export · 1m", final)
        self.assertTrue(all(board.width_of(line) <= 80 for line in final))
        self.assert_git_stopped(pids)

    def test_quit_stops_git_and_its_child_during_the_first_read(self):
        root = self.repo("stuck")
        self.file(self.index, json.dumps([str(root)]))
        pids = self.stall_git(root)
        screen = board.AllBoard()
        deadline = time.monotonic() + 2

        def quit_after_git_starts(_window, _lines, _again):
            self.assertLess(time.monotonic(), deadline)
            if pids.exists() and pids.read_text().strip():
                return "q"
            time.sleep(0.01)
            return "j"

        with mock.patch.object(screen.sessions, "poll", return_value=([], "")), \
                mock.patch.object(board.curses, "wrapper",
                                  side_effect=lambda _view: self.view(screen, quit_after_git_starts)):
            screen.run()
        self.assertLess(time.monotonic(), deadline)
        self.assert_git_stopped(pids)

    def test_stale_projects_and_claude_failure_can_both_show(self):
        screen = board.AllBoard()
        sessions = []
        with mock.patch.object(time, "monotonic", return_value=10):
            screen.read_projects(sessions)
        screen.requested, screen.again = sessions, float("inf")
        with mock.patch.object(screen.sessions, "poll", return_value=(sessions, "Claude sessions couldn't be read.")), \
                mock.patch.object(time, "monotonic", return_value=130):
            screen.refresh(130)
            with mock.patch.object(screen, "refresh"):
                drawn = []
                self.view(screen, lambda _window, lines, _again: drawn.extend(lines) or "q")
        self.assertIn("Projects last read 2m ago", drawn)
        self.assertIn("Claude sessions couldn't be read.", drawn)

    def test_git_and_job_read_failures_keep_waiting_sessions_and_name_both_projects(self):
        broken, damaged = [self.repo(name) for name in ("3of3", "alapah")]
        base = Path(board.needs.needs_base(broken))
        self.file(base / board.needs.session_file("one"), "Confirm the release date\n", 3600)
        sessions = [self.session(broken, "one", "waiting", 30),
                    self.session(damaged, "two", "waiting", 120)]
        self.file(self.index, json.dumps([str(broken), str(damaged)]))
        self.fake_git(f'''
if [ "${{1:-}}" = "-C" ]; then test "$2" = {shlex.quote(str(broken))}; else test "$PWD" = {shlex.quote(str(broken))}; fi
if [ "$?" -eq 0 ]; then echo "Git cannot read this project" >&2; exit 128; fi
''')
        screen = board.AllBoard()
        list_jobs = board.ViewJobs.list

        def list_or_fail(store, **kwargs):
            if store.common is not None and store.root == damaged:
                raise OSError("The job records could not be read")
            return list_jobs(store, **kwargs)

        drawn = []
        with mock.patch.object(board.ViewJobs, "list", autospec=True, side_effect=list_or_fail):
            screen.read_projects(sessions)
        with mock.patch.object(screen.sessions, "poll", return_value=(sessions, "")):
            screen.requested, screen.again = sessions, float("inf")
            self.view(screen, lambda _window, lines, _again: drawn.extend(lines) or "q")
        self.assertIn("2 projects couldn't be read: 3of3, alapah", drawn)
        self.assertIn("> 3of3 · Confirm the release date · 1h", drawn)
        self.assertIn("  alapah · asks for input · 2m", drawn)

    def test_question_gets_space_before_two_busy_sessions_and_a_run(self):
        kerd = self.repo("Kerd")
        self.file(Path(board.needs.needs_base(kerd)) / board.needs.session_file("question"),
                  "Confirm the release date\n", 5 * 3600)
        sessions = [self.session(kerd, "question", "waiting", 0),
                    self.session(kerd, "busy1", "busy", 20), self.session(kerd, "busy2", "busy", 10)]
        self.run_record(kerd, "first", plan={"title": "First run"}, end=self.now + 3600,
                        pieces={"a": {"state": "done"}, "b": {"state": "done"}, "c": {"state": "review"}})
        with mock.patch.object(board, "run_alive", return_value=True):
            rows, old, projects, _ = self.projects.read(sessions, self.home, self.index, self.now)
        lines = board.all_screen(rows, 0, MIXED_USAGE, "", old, projects, self.now, 80, 24)
        self.assertIn("> Kerd · Confirm the release date · 5h · also working: 2 sessions busy, run Fir…", lines)
        self.assertIn("also working", board.project_line(rows[0], True, 55, self.now))

    def test_asks_are_ordered_by_asked_and_use_file_time_if_a_cell_is_unreadable(self):
        older, newer = [self.repo(name) for name in ("older", "newer")]
        def todo(folder, question, asked, ago):
            self.file(folder / "TODO.md", "## Now\n### Asks\n"
                      "| Ask id | Question | Default | Why | Blocks | Kind | Asked | Answer where |\n"
                      "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
                      f"| first | {question} | yes | | | decision | {asked} | here |\n", ago)
        asked = board.datetime.fromtimestamp(self.now - 2 * board.DAY, board.timezone.utc).isoformat(timespec="seconds")
        todo(older, "Keep the original date?", asked, 60)
        todo(newer, "Publish the list?", "unknown", 5 * 3600)
        self.file(self.index, json.dumps([str(older), str(newer)]))
        rows = self.projects.read([], self.home, self.index, self.now)[0]
        self.assertEqual([board.project_line(r, False, 80, self.now) for r in rows], [
            "  older · Keep the original date? · 2d", "  newer · Publish the list? · 5h"])

    def test_a_file_that_may_hold_a_question_but_cannot_be_read_names_the_project(self):
        tasks, runs, closed, empty = [self.repo(name) for name in ("tasks", "runs", "closed", "empty")]
        self.file(empty / ".git/kerd-runs/empty.json", "{}")
        self.file(closed / ".git/kerd-runs/run.json", "{}").parent.chmod(0)
        self.addCleanup((closed / ".git/kerd-runs").chmod, 0o700)
        self.file(tasks / "TODO.md", "# TODO\n").chmod(0)
        self.file(runs / ".git/kerd-runs/broken.json", "{")
        self.file(self.index, json.dumps([str(p) for p in (tasks, runs, closed, empty, self.repo("fine"))]))
        *_, unread = self.projects.read([], self.home, self.index, self.now)
        self.assertEqual([path.name for path in unread], ["closed", "empty", "runs", "tasks"])

    def test_a_late_failed_collection_counts_from_the_failure(self):
        job = {"state": "uncertain", "stopped": "collecting", "returned_at": "2026-12-20T10:00:00+00:00"}
        self.assertEqual(board.job_view_time(job, self.now), self.now)
        self.assertLess(board.job_view_time(job | {"stopped": None}, self.now), self.now - board.DAY)

    def test_an_ask_from_a_worktree_names_the_folder_with_the_table(self):
        main = self.repo("main")
        self.git(main, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init", "--allow-empty")
        linked = self.area / "linked"
        self.git(main, "worktree", "add", "-q", "--detach", str(linked))
        subfolder = linked / "subfolder"
        subfolder.mkdir()
        self.asks(linked, "Is the original list final?", 3600)
        rows, old, projects, _ = self.projects.read(
            [self.session(subfolder, "copy", "idle", 0)], self.home, self.index, self.now)
        self.assertEqual((rows[0].root, rows[0].text, rows[0].details),
                         (main, "Is the original list final?", (str(linked),)))
        lines = board.all_screen(rows, 0, MIXED_USAGE, "", old, projects, self.now, 40, 24)
        self.assertTrue(any(line.endswith("/linked") for line in lines), lines)

    def test_label_in_another_checkout_carries_the_saved_timestamp_into_the_view(self):
        main = self.repo("main")
        self.git(main, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "init", "--allow-empty")
        linked = self.area / "linked"
        self.git(main, "worktree", "add", "-q", "--detach", str(linked))
        self.file(Path(board.needs.needs_base(main)) / board.needs.session_file("copy"),
                  "Is the original list final?\n", 3600)
        rows = self.projects.read([self.session(linked, "copy", "idle", 0)], self.home, self.index, self.now)[0]
        self.assertEqual((rows[0].group, rows[0].text, rows[0].since),
                         ("Needs you", "Is the original list final?", self.now - 3600))

    def test_an_old_idle_session_with_an_open_label_still_needs_you(self):
        root = self.repo("Kerd")
        self.file(Path(board.needs.needs_base(root)) / board.needs.session_file("waiting"),
                  "Is the original list final?\n", 8 * board.DAY)
        session = self.session(root, "waiting", "idle", 8 * board.DAY)
        rows, old, _, _ = self.projects.read([session], self.home, self.index, self.now)
        self.assertEqual(old, 0)
        self.assertEqual([(r.group, r.text) for r in rows], [("Needs you", "Is the original list final?")])

    def test_uncollected_job_uses_the_workers_finish_time_and_keeps_record_time_as_fallback(self):
        root = self.repo("Kerd")
        self.file(self.index, json.dumps([str(root)]))
        store = board.Jobs(root)
        for name, status, finish, saved in (
                ("old-start", "running", self.now - 60, self.now - 2 * board.DAY),
                ("no-finish", "running", None, self.now - 3600),
                ("dead-start", "preparing", self.now - 120, self.now - 2 * board.DAY)):
            job = row(name, status, project=str(root), folder=str(root), role="Reviewer",
                      write=False, allow=[], checks=[], context=[], notes=[], collecting=False, timeout_minutes=60,
                      base=None, branch=None, git_dir=str(store.common), returned_at=None, session_id=None,
                      worker_status="running", reply=None, stopped=None, check_copy=None)
            store.save(job)
            os.utime(store.path(name), (saved, saved))
            finished = board.datetime.fromtimestamp(finish, board.timezone.utc).isoformat() if finish is not None else None
            self.file(store.common / "cross-llm/requests" / name / "result.json",
                      json.dumps({"status": "failed", "finished_at": finished}))
        rows = self.projects.read([], self.home, self.index, self.now)[0]
        self.assertEqual([(r.text, board.age(r.since, self.now)) for r in rows],
                         [("no-finish failed", "1h"), ("dead-start unclear", "2m"), ("old-start failed", "1m")])
        self.assertEqual(store.load("old-start")["state"], "running")

    def test_a_starting_run_gets_ten_seconds_to_take_the_live_lock(self):
        root = self.repo("Kerd")
        self.file(self.index, json.dumps([str(root)]))
        self.run_record(root, "start", state="starting", pieces={})
        self.assertEqual(self.projects.read([], self.home, self.index, self.now + 9)[0], [])
        rows = self.projects.read([], self.home, self.index, self.now + 11)[0]
        self.assertEqual([r.text for r in rows], ["Run Night export stopped unexpectedly"])

    def test_mixed_screen_at_eighty_columns_and_no_writes(self):
        launch, testers, kerd = [self.repo(name) for name in ("launch", "3of3", "Kerd")]
        self.git(kerd, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-q", "--allow-empty", "-m", "Initial")
        linked = self.area / "kerd copy"
        self.git(kerd, "worktree", "add", "-q", "--detach", str(linked))
        self.asks(launch, "Confirm the release date", 7 * 3600)
        self.asks(testers, LONG_LABEL, 6 * 3600)
        base = Path(board.needs.needs_base(testers))
        self.file(base / board.needs.session_file("tester"), LONG_LABEL + "\n", 5 * 3600)
        self.file(base / board.needs.session_file("closed"), "Old label from closed session", 10)

        store = board.Jobs(testers)
        job = row("review", "running", project=str(testers), folder=str(testers), role="Reviewer",
                  write=False, allow=[], checks=[], context=[], notes=[], collecting=False, timeout_minutes=60,
                  base=None, branch=None, git_dir=str(store.common), returned_at=None, session_id=None,
                  worker_status="running", reply=None, stopped=None, check_copy=None)
        store.save(job)
        request = store.common / "cross-llm/requests/review/result.json"
        self.file(request, '{"status":"running"}')
        lock = self.file(store.common / "cross-llm/sessions/review.lock", "")
        lock = lock.open("rb")
        self.addCleanup(lock.close)
        fcntl.flock(lock, fcntl.LOCK_EX)

        run = self.run_record(kerd, "first", plan={"title": "First run"}, end=self.now + 3600,
                              pieces={"a": {"state": "done"}, "b": {"state": "done"}, "c": {"state": "review"}})
        sessions = [self.session(self.area / "alapah", "wait", "waiting", 25 * 60, waitingFor="input needed"),
                    self.session(testers, "tester", "idle", 60), self.session(kerd, "busy1", "busy", 20),
                    self.session(linked, "busy2", "busy", 10),
                    self.session(self.area / "cosplay", "busy3", "busy", 1),
                    self.session(self.area / "obair", "idle1", "idle", 5 * 3600),
                    self.session(self.area / "apple-music", "idle2", "idle", 3 * 3600),
                    self.session(self.area / "old1", "blocked", None, 8 * 86400, state="blocked", kind="background"),
                    self.session(self.area / "old2", "old", "idle", 9 * 86400),
                    self.session(self.area / "gone", "missing", "busy", 0)]
        for name in ("alapah", "cosplay", "obair", "apple-music", "old1", "old2"):
            (self.area / name).mkdir()
        self.file(self.index, json.dumps([str(launch), str(kerd), str(self.area / "deleted")]))
        before = {path: (path.stat().st_mtime_ns, path.stat().st_size)
                  for path in self.area.rglob("*") if path.is_file()}
        with mock.patch.object(board, "run_alive", return_value=True):
            rows, old, projects, unread = self.projects.read(sessions, self.home, self.index, self.now)
        self.assertEqual(unread, ())
        for width in (80, 140):
            with self.subTest(width=width):
                screen = board.AllBoard()
                screen.shown = (sessions, (rows, old, projects, unread), self.projects.stores, None)
                screen.rows, screen.old_sessions, screen.old_projects = rows, old, projects
                screen.message = ""
                window = mock.Mock()
                window.getmaxyx.return_value = 24, width
                with mock.patch.object(screen, "refresh"), mock.patch.object(screen.capacity, "poll", return_value=MIXED_USAGE), \
                        mock.patch.object(board, "hide_cursor"), mock.patch.object(board, "draw", return_value="q") as draw, \
                        mock.patch.object(time, "time", return_value=self.now):
                    screen.view(window)
                lines = draw.call_args.args[1]
                tester = ("  3of3 · Pick the tester list and confirm who can run the live release che… · 5h"
                          if width == 80 else f"  3of3 · {LONG_LABEL} · 5h · also working: 1 job")
                expected = MIXED_SCREEN.format(tester=tester, folder=board.clip(str(launch), width, keep_end=True))
                self.assertEqual("\n".join(lines), expected)
                self.assertTrue(all(board.width_of(line) <= width for line in lines))
        self.assertEqual(board.needs.read_labels(testers, "tester"), [LONG_LABEL[:board.needs.LABEL_MAX].rstrip()])
        self.assertEqual(board.needs.asks_questions((testers / "TODO.md").read_text()), ["Pick the tester list and confirm"])
        self.assertEqual(rows[4].root, kerd)
        self.assertEqual(len(rows[4].details), 2)
        self.assertIn(str(linked), rows[4].details[1])
        self.assertRegex(rows[2].details[0], r"^Started .+ 03:50 · ")
        self.assertNotIn("Saved title", str(rows))
        self.assertFalse((kerd / ".git/kerd-jobs").exists())
        self.assertFalse(run.with_suffix(".live").exists())
        after = {path: (path.stat().st_mtime_ns, path.stat().st_size)
                 for path in self.area.rglob("*") if path.is_file()}
        self.assertEqual(after, before)

    def test_parked_questions_and_dead_runs_from_records_without_sessions(self):
        root = self.repo("orch\x1bestra")
        self.file(self.index, json.dumps([str(root)]))
        self.run_record(root, "dead", plan={"title": "Night run"},
                        pieces={"one": {"state": "parked", "finished": self.now - 7200,
                                        "questions": ["Keep the list?", {"question": "Use the new set?"}]}})
        rows, old, projects, _ = self.projects.read([], self.home, self.index, self.now)
        self.assertEqual([row.text for row in rows], [
            "Keep the list?", "Use the new set?", "Run Night run stopped unexpectedly"])
        self.assertEqual([row.since for row in rows], [self.now - 7200, self.now - 7200, self.now])
        lines = board.all_screen(rows, 2, MIXED_USAGE, "", old, projects, self.now, 40, 7)
        self.assertTrue(any(line.startswith("> ") for line in lines))
        self.assertNotIn("\x1b", "\n".join(lines))

    def test_young_background_blocked_uses_ascii_transcript_path(self):
        root = self.repo("jeûné")
        session = self.session(root, "agent", "waiting", 900, state="blocked", kind="background",
                               startedAt=int((self.now - 9 * 86400) * 1000))
        rows, old, _, _ = self.projects.read([session], self.home, self.index, self.now)
        self.assertEqual((rows[0].group, rows[0].since, old), ("Idle", self.now - 900, 0))

    def test_attention_expires_from_the_last_record_change(self):
        root = self.repo("old-trouble")
        self.file(self.index, json.dumps([str(root)]))
        plan = {"title": "Run", "pieces": [{"id": "limit", "title": "Check the export"}]}
        question = self.run_record(root, "question", state="finished", plan=plan, pieces={
            "ask": {"state": "parked", "finished": self.now - 2 * board.WEEK,
                    "questions": ["How many testers?"]}})
        no_question = self.run_record(root, "no-question", state="finished", plan=plan,
                                      pieces={"limit": {"state": "parked", "questions": []}})
        dead = self.run_record(root, "dead", state="running", plan={"title": "Overnight"}, pieces={})
        job = self.file(root / ".git/kerd-jobs/broken.json", "{}", 0)

        def waits():
            rows, _, _, _ = self.projects.read([], self.home, self.index, self.now)
            return {r.text for r in rows if r.group == "Needs you"}

        failed = row("broken", "failed")
        with mock.patch.object(board.ViewJobs, "list", return_value=[failed]):
            self.assertEqual(waits(), {"How many testers?", "Check the export · set aside",
                                       "Run Overnight stopped unexpectedly", "broken failed"})
            for path in (question, no_question, dead, job):
                os.utime(path, (self.now - 2 * board.DAY,) * 2)
            self.assertEqual(waits(), {"How many testers?"})
            os.utime(question, (self.now - board.WEEK - 1,) * 2)
            self.assertEqual(waits(), set())

    def test_initial_read_and_keys_while_project_lookup_is_blocked(self):
        screen = board.AllBoard()
        started, release = threading.Event(), threading.Event()

        def read(*_):
            started.set()
            release.wait(3)
            return [], 0, 0, ()

        def quit_screen(_window, lines, _again):
            self.assertTrue(started.wait(1))
            self.assertFalse(release.is_set())
            self.assertEqual(lines[0], "All projects")
            self.assertIn("Reading…", lines)
            self.assertNotIn("Nothing open.", lines)
            return "q"

        window = mock.Mock()
        window.getmaxyx.return_value = 24, 80
        try:
            with mock.patch.object(screen.sessions, "poll", return_value=(None, "")), \
                    mock.patch.object(screen.projects, "read", side_effect=read), \
                    mock.patch.object(screen.capacity, "poll", return_value=MIXED_USAGE), \
                    mock.patch.object(board, "hide_cursor"), mock.patch.object(board, "draw", side_effect=quit_screen):
                self.assertIsNone(screen.view(window))
                self.assertTrue(screen.reader.is_alive())
        finally:
            release.set()
            screen.reader.join(3)

    def test_project_uses_overview_capacity_and_only_overview_closes_it(self):
        screen = board.AllBoard()
        store = board.ViewJobs(self.area, plain_folder=True)
        with mock.patch.object(board.curses, "wrapper", return_value=store), \
                mock.patch.object(board.Board, "run", autospec=True) as run, \
                mock.patch.object(screen.capacity, "close") as close:
            screen.run()
        project = run.call_args.args[0]
        self.assertIs(project.capacity, screen.capacity)
        self.assertTrue(project.can_go_back)
        close.assert_called_once()
        window = mock.Mock()
        window.getmaxyx.return_value = 24, 80
        with mock.patch.object(project.capacity, "poll", return_value=MIXED_USAGE), \
                mock.patch.object(board, "hide_cursor"), mock.patch.object(board, "draw", return_value="q") as draw, \
                mock.patch.object(project.capacity, "close") as close, \
                mock.patch.object(board.curses, "wrapper", side_effect=lambda view: view(window)):
            project.run()
        self.assertIn(MIXED_USAGE, draw.call_args.args[1])
        close.assert_not_called()

    def test_claude_failure_keeps_the_previous_list_and_throttles_queries(self):
        session = {"cwd": str(self.area), "sessionId": "fake", "status": "idle"}
        payload = self.file(self.area / "agents.json", json.dumps([session]))
        self.fake_claude(f'exec /bin/cat {shlex.quote(str(payload))}\n')
        source = board.Sessions()
        self.addCleanup(source.close)
        start = time.monotonic()
        source.poll(start)
        source.thread.join(3)
        self.assertFalse(source.thread.is_alive())
        self.assertEqual(source.poll(start + 1), ([session], ""))
        first = source.thread
        self.fake_claude('echo nonsense\n')
        source.poll(start + 9)
        self.assertIs(first, source.thread)
        source.poll(start + 10)
        source.thread.join(3)
        self.assertEqual(source.poll(start + 11), ([session], "Claude sessions couldn't be read. Last read 0m ago."))

    def test_one_broken_claude_entry_does_not_hide_the_valid_waiting_session(self):
        root = self.repo("Kerd")
        session = self.session(root, "valid", "waiting", 300)
        payload = self.file(self.area / "agents.json", json.dumps([{"sessionId": "bad", "cwd": 17}, session]))
        self.fake_claude(f'exec /bin/cat {shlex.quote(str(payload))}\n')
        source = board.Sessions()
        self.addCleanup(source.close)
        start = time.monotonic()
        source.poll(start)
        source.thread.join(3)
        self.assertFalse(source.thread.is_alive())
        sessions, message = source.poll(start + 1)
        rows, old, projects, _ = self.projects.read(sessions, self.home, self.index, self.now)
        lines = board.all_screen(rows, 0, MIXED_USAGE, message, old, projects, self.now, 80, 24)
        self.assertIn("Claude sessions: 1 entry skipped.", lines)
        self.assertIn("> Kerd · asks for input · 5m", lines)

    def test_missing_or_hung_claude_reports_failure_and_the_empty_board_still_renders(self):
        for hang in (False, True):
            with self.subTest(hang=hang):
                if hang:
                    self.fake_claude("/bin/sleep 20\n")
                source = board.Sessions()
                self.addCleanup(source.close)
                with mock.patch.dict(os.environ, {"PATH": str(self.bin)}), mock.patch.object(board, "SESSION_TIMEOUT", 0.2):
                    start = time.monotonic()
                    self.assertEqual(source.poll(start), (None, ""))
                    source.thread.join(3)
                    self.assertFalse(source.thread.is_alive())
                    sessions, message = source.poll(start + 1)
                self.assertEqual(message, "Claude sessions couldn't be read.")
                rows, old, projects, _ = self.projects.read(sessions, self.home, self.index, self.now)
                self.assertIn("Nothing open.", board.all_screen(rows, 0, MIXED_USAGE, message, old, projects, self.now, 80, 24))

    def test_all_window_opens_then_reuses_the_one_named_window(self):
        calls, launched = [], []

        def tmux(*args):
            calls.append(args)
            if args[0] == "list-windows":
                return "@5\tkerd all" if launched else "@3\tother"
            return "$5" if args[0] == "display-message" else ""

        with mock.patch.dict(os.environ, {"TMUX": "fake"}), mock.patch.object(board, "tmux", side_effect=tmux), \
                mock.patch.object(board, "new_window", side_effect=lambda *args: launched.append(args)):
            self.assertEqual(board.all_window(), "Opened the board in kerd all.")
            self.assertEqual(board.all_window(), "Opened the board in kerd all.")
        self.assertEqual(launched, [("$5", "kerd all", board.window_command("board", "--all"))])
        self.assertIn(("select-window", "-t", "@5"), calls)
        self.assertFalse(any(call[0] == "wait-for" for call in calls))

    def test_all_window_releases_its_file_lock_if_killed(self):
        program = """
import board, time
board.tmux_session = lambda: "$5"
def tmux(*args):
    if args[0] == "list-windows":
        print("locked", flush=True)
        time.sleep(20)
    return ""
board.tmux = tmux
board.all_window()
"""
        env = {**os.environ, "TMUX": "fake"}
        child = subprocess.Popen([sys.executable, "-B", "-c", program], cwd=ROOT, env=env, stdout=subprocess.PIPE)
        try:
            self.assertTrue(select.select([child.stdout], [], [], 3)[0])
            self.assertEqual(child.stdout.readline(), b"locked\n")
            locks = list(self.index.parent.glob("*.lock"))
            self.assertEqual(len(locks), 1)
            with locks[0].open("rb") as lock:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                child.kill()
                child.wait(timeout=3)
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=3)
            child.stdout.close()

    def test_terminal_drills_into_a_project_and_returns_while_claude_hangs(self):
        root = self.repo("project-from-index")
        # The board runs as its own process, on the real clock, and lists a
        # stopped run for one day: the record must be from now, not self.now.
        os.utime(self.run_record(root, "dead", plan={"title": "Night run"}, pieces={}))
        self.file(self.index, json.dumps([str(root)]))
        self.fake_claude("exec /bin/sleep 30\n")
        for provider in ("agy", "codex"):
            fake = self.file(self.bin / provider, "#!/bin/sh\nexit 1\n")
            fake.chmod(0o700)
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        try:
            child = subprocess.Popen([sys.executable, "-B", str(board.SCRIPT), "--all"], stdin=slave, stdout=slave,
                                     stderr=slave, start_new_session=True, env={**os.environ, "TERM": "xterm"})
        finally:
            os.close(slave)

        def stop():
            if child.poll() is None:
                child.kill()
                child.wait(timeout=5)

        self.addCleanup(stop)

        def see(text, timeout=4):
            output, expected = bytearray(), text.encode()
            deadline = time.monotonic() + timeout
            while expected not in output and time.monotonic() < deadline:
                if select.select([master], [], [], 0.1)[0]:
                    output.extend(os.read(master, 8192))
            self.assertIn(expected, output, output.decode(errors="replace"))

        see("Run Night run stopped unexpectedly")
        os.write(master, b"\r")
        see("No jobs yet.")
        os.write(master, b"b")
        see("All projects")
        os.write(master, b"\r")
        see("No jobs yet.")
        os.write(master, b"\x1bOD")
        see("All projects")
        os.write(master, b"q")
        see("\x1b[?1049l")
        self.assertEqual(child.wait(timeout=3), 0)
        self.assertFalse((root / ".git/kerd-jobs").exists())


class OldPythonTests(unittest.TestCase):
    def test_an_older_python_gets_one_sentence_and_no_traceback(self):
        script = str(ROOT / "board.py")
        pretend = ("import runpy, sys; sys.version_info = (3, 9, 6, 'final', 0); "
                   f"runpy.run_path({script!r}, run_name='__main__')")
        commands = [[sys.executable, "-B", "-c", pretend]]
        old = subprocess.run(["/usr/bin/python3", "-c", "import sys; print(sys.version_info < (3, 10))"],
                             capture_output=True, text=True) if Path("/usr/bin/python3").exists() else None
        if old and old.stdout.strip() == "True":
            commands.append(["/usr/bin/python3", "-B", script, "--help"])
        for command in commands:
            with self.subTest(command=command[0]):
                done = subprocess.run(command, capture_output=True, text=True, timeout=30)
                self.assertEqual((done.returncode, done.stdout), (1, ""))
                self.assertRegex(done.stderr, r"\AThe live view needs Python 3\.10 or newer; this is Python 3\.\d+\.\d+\.\n\Z")


if __name__ == "__main__":
    unittest.main()
