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
    "person_notes": [{"text": "Keep the original field name."}],
}
SAMPLE_CAPACITY = "Claude 34% · Codex 61% · Gemini 36%, save it"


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
        self.assertEqual(board.heading("River", rows, 100), "River · 2 running · 4 needs attention · 2 done")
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
                for part in ("2 running", "1 needs attention", "2 done"):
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
        store.list.side_effect = [[running], [running, other | {"state": "failed"}]]
        store.status.return_value = running
        view = board.Board(store)
        view.refresh()
        view.refresh()
        self.assertEqual(view.selected, 1)
        store.status.assert_called_with("chosen")
        lines = board.screen_lines("River", view.rows, 1, view.job, "reading…", "", 50, 8)
        self.assertTrue(any(line.startswith(">> running · chosen") for line in lines))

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
            notes = self.store.load(job_id).get("person_notes", [])
            self.assertEqual([note["text"] for note in notes], [] if answer == "n" else ["Use this.\nKeep the field."])

    def test_note_can_be_skipped_without_confirming(self):
        job_id = self.record()
        with mock.patch("builtins.input", return_value="") as read, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(board.ask_note(self.project, job_id), "")
        read.assert_called_once_with(board.PROMPT + "\n")
        self.assertNotIn("person_notes", self.store.load(job_id))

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
        os.write(master, b"j\r")
        see(b"Conversation resumed")
        see(board.PROMPT.encode())
        os.write(master, b"\n")
        output.clear()
        see(b"active")
        os.write(master, b"n")
        see(board.PROMPT.encode())
        os.write(master, b"Keep the original format.\n\ny\n")
        see(b"Sent to Conductor.")
        output.clear()
        os.write(master, b"q")
        see(b"\x1b[?1049l")
        try:
            self.assertEqual(child.wait(timeout=6), 0, output.decode(errors="replace"))
        except subprocess.TimeoutExpired:
            self.fail(output.decode(errors="replace"))
        self.assertEqual(self.store.load(active)["state"], "running")
        self.assertEqual([note["text"] for note in self.store.load("back")["person_notes"]],
                         ["Keep the original format."])


if __name__ == "__main__":
    unittest.main()
