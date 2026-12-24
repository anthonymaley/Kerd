#!/usr/bin/env python3
"""See a project's workers, open their conversations, and leave notes for Conductor."""

import argparse
from contextlib import contextmanager
import curses
from datetime import datetime, timezone
import errno
import fcntl
import json
import math
import os
from pathlib import Path
import re
import select
import shlex
import signal
import subprocess
import sys
import termios
import threading
import time
import unicodedata

try:
    import readline  # noqa: F401  (enables editing in input())
except ImportError:
    pass

import capacity
from jobs import GIT_PLACE, NOTE_LIMIT, Jobs, ask

SCRIPT = Path(__file__).resolve()
SEPARATOR = " · "
REDRAW = 2
RESULT_GRACE = 0.5
CAPACITY_INTERVAL = 300
WINDOW_NAME = "kerd jobs"
WINDOW_OPTION = "@kerd-jobs-project"
KEYS = "↑/↓ j/k Move  Enter Open  n Note  q Quit"
PROMPT = "What did you decide? One or two lines for Conductor, or press Enter to skip."
ERRORS = (ask.Busy, OSError, RuntimeError, ValueError, subprocess.SubprocessError)
STATES = {
    "check_failed": (0, "!", "checks failed"),
    "out_of_bounds": (0, "!", "went outside its files"),
    "failed": (0, "!", "failed"),
    "uncertain": (0, "?", "unclear"),
    "running": (1, "*", "running"),
    "preparing": (1, "+", "starting"),
    "returned": (2, "~", "back (not checked yet)"),
    "passed": (3, "=", "done"),
}


class ViewJobs(Jobs):
    """Use Jobs' state transitions and open checks without saving a refresh."""

    def __init__(self, project):
        super().__init__(project)
        self.finishing = {}

    def save(self, job, **changes):
        job.update(changes)

    @contextmanager
    def lock(self, job_id, wait=0):
        try:
            fd = os.open(self.path(job_id, ".lock"), os.O_RDWR)
        except FileNotFoundError:
            # A job normally has a lock before its first record is written.
            yield
            return
        try:
            try:
                fcntl.lockf(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except (BlockingIOError, PermissionError):
                raise ask.Busy(f"Job {job_id} is being started or collected") from None
            yield
        finally:
            os.close(fd)

    def worker(self, job):
        """Read the runner's published result and test its existing session lock."""
        if not job["git_dir"] or not Path(job["folder"]).is_dir():
            raise ValueError("The job's folder is gone or was never made ready")
        state = Path(job["git_dir"]) / "cross-llm"
        job_id = job["id"]
        result = state / "requests" / job_id / "result.json"

        def read():
            worker = ask.read(result)
            if not isinstance(worker, dict) or not isinstance(worker.get("status"), str) or any(
                    not isinstance(worker.get(key), (str, type(None)))
                    for key in ("session_id", "reply", "finished_at")):
                raise ValueError("The runner has no readable result")
            return worker

        worker = read()
        if worker["status"] not in ("starting", "running"):
            self.finishing.pop(job_id, None)
            return worker
        try:
            with (state / "sessions" / (job_id + ".lock")).open("rb") as session:
                fcntl.flock(session, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            self.finishing.pop(job_id, None)
            return worker
        except FileNotFoundError:
            pass
        # The runner releases its lock just before writing its final result.
        worker = read()
        if worker["status"] not in ("starting", "running"):
            self.finishing.pop(job_id, None)
            return worker
        now = time.monotonic()
        deadline = self.finishing.setdefault(job_id, now + RESULT_GRACE)
        if deadline is not None and now < deadline:
            return worker
        self.finishing[job_id] = None
        return {**worker, "status": "interrupted", "error": "The worker's process is gone"}

    def next_refresh(self, now):
        deadline = min((deadline for deadline in self.finishing.values() if deadline is not None and deadline > now),
                       default=None)
        return min(deadline, now + 0.05) if deadline is not None else now + REDRAW

    @staticmethod
    def seconds(job):
        try:
            return Jobs.seconds(job)
        except TypeError:
            raise ValueError("The job's times could not be read") from None


def plain(value):
    """Remove terminal controls and keep embedded whitespace on one line."""
    return "".join(c if c.isprintable() else " " if c.isspace() else ""
                   for c in str(value if value is not None else ""))


def cells(char):
    if unicodedata.category(char) in ("Mn", "Me"):
        return 0
    return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1


def width_of(line):
    return sum(map(cells, line))


def clip(value, width):
    line = plain(value)
    if width < 1:
        return ""
    if width_of(line) <= width:
        return line
    kept = []
    for char in line:
        width -= cells(char)
        if width < 1:
            break
        kept.append(char)
    return "".join(kept).rstrip() + "…"


def state_of(row):
    return STATES.get(row["state"], STATES["uncertain"])


def ordered(rows):
    def newest(row):
        try:
            at = datetime.fromisoformat((row["created_at"] or "").replace("Z", "+00:00"))
            if at.tzinfo is None:
                at = at.replace(tzinfo=timezone.utc)
            return at
        except ValueError:
            return datetime.min.replace(tzinfo=timezone.utc)

    return sorted(sorted(rows, key=lambda row: (newest(row), row["id"]), reverse=True),
                  key=lambda row: state_of(row)[0])


def heading(project, rows, width, run_attention=0):
    groups = [state_of(row)[0] for row in rows]
    attention = groups.count(0) + run_attention
    counts = [f"{groups.count(1)} running", f"{attention} needs attention"]
    if back := groups.count(2):
        counts.append(f"{back} back")
    counts.append(f"{groups.count(3)} done")
    totals = SEPARATOR.join(counts)
    room = width - width_of(totals + SEPARATOR)
    if room < 2:
        totals = "·".join(counts)
        room = width - width_of(totals + SEPARATOR)
    if room < 2 and back:
        counts[1] = f"{attention} attention"
        totals = "·".join(counts)
        room = width - width_of(totals + SEPARATOR)
    return clip(clip(project, room) + SEPARATOR + totals if room > 0 else totals, width)


def worker_name(row):
    return SEPARATOR.join(plain(part) for part in ((row.get("provider") or "").capitalize(),
                                                  row.get("model"), row.get("effort")) if part)


def elapsed(seconds):
    if seconds is None:
        return "—"
    minutes, rest = divmod(max(0, seconds), 60)
    return f"{minutes // 60}h {minutes % 60}m" if minutes >= 60 else f"{minutes}m {rest}s"


def job_line(row, chosen, width):
    _, mark, label = state_of(row)
    prefix = f"{'>' if chosen else ' '}{mark} {label}{SEPARATOR}"
    name = plain(row["name"] or row["id"])
    if row.get("notes_error"):
        warning = SEPARATOR + "Notes can't be read"
        if width_of(prefix + warning) >= width:
            prefix = prefix[:3]
        return clip(prefix + clip(name, width - width_of(prefix + warning)) + warning, width)
    duration = elapsed(row["seconds"])
    why = plain(row["why"] or row["detail"] or "")
    who = worker_name(row)
    tail = SEPARATOR.join(part for part in (who, duration, why) if part)
    full = prefix + name + SEPARATOR + tail
    if width >= 70 or width_of(full) <= width:
        return clip(full, width)
    provider = plain((row["provider"] or "").capitalize())
    compact = SEPARATOR.join(part for part in (provider, duration) if part)
    room = width - width_of(prefix + SEPARATOR + compact)
    name = clip(name, max(8, room))
    return clip(prefix + name + SEPARATOR + SEPARATOR.join(part for part in (compact, why) if part), width)


def items(value):
    return value if isinstance(value, list) else []


def detail_lines(job, width, height):
    if not job:
        return []
    if set(job) == {"detail"}:
        return [clip(job["detail"], width)] if height else []

    def labeled(label, value):
        return f"{label}  {plain(value)}"

    def check_line(check):
        if check.get("timed_out"):
            result = "timed out"
        else:
            code = check.get("exit_code")
            result = "passed" if code == 0 else f"failed (exit {code})" if code is not None else "no result"
        return f"{result} · {plain(check.get('command'))}"

    changed = job.get("changed")
    checks = [check_line(c) for c in items(job.get("check_results")) if isinstance(c, dict)]
    if job.get("check_results") is None:
        checks = [f"not run · {plain(c)}" for c in job.get("checks", [])]
    reply = (job.get("reply") or "").splitlines()[:3]
    notes = items(job.get("conductor_notes"))
    note = notes[-1]["text"].splitlines() if notes else []
    worker = labeled("Worker", worker_name(job))
    duration = elapsed(job.get("seconds"))
    worker_lines = [[worker + SEPARATOR + duration]] if width_of(worker + SEPARATOR + duration) <= width else [
        [worker], [labeled("Time", duration)]]
    groups = [
        [labeled("Role", job.get("role"))],
        *worker_lines,
        [labeled("Why", job.get("why"))],
        [labeled("Folder", job.get("folder"))],
        [labeled("Changed", ", ".join(map(plain, items(changed))) or
                 ("no files" if changed == [] else "not checked yet"))],
        [labeled("Checks", checks[0] if checks else "none"), *["        " + c for c in checks[1:]]],
        [labeled("Reply", reply[0] if reply else "no reply yet"), *["       " + line for line in reply[1:]]],
    ]
    if note:
        groups.append([labeled("Note", note[0]), *["      " + line for line in note[1:]]])
    if job.get("notes_error"):
        groups.append([job["notes_error"]])
    if job.get("detail"):
        groups.insert(2 + len(worker_lines), [labeled("Status", job["detail"])])
    extra, lines = max(0, height - len(groups)), []
    for group in groups:
        visible = group[:1 + extra]
        lines.extend(visible)
        extra -= len(visible) - 1
    return [clip(line, width) for line in lines[:height]]


def timestamp(value):
    if type(value) in (int, float) and -62135596800 <= value <= 253402300799:
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except (ValueError, OverflowError, OSError):
            pass
    return None


def local_time(value):
    at = timestamp(value)
    try:
        return datetime.fromtimestamp(at).strftime("%H:%M") if at is not None else "time unknown"
    except (ValueError, OverflowError, OSError):
        return "time unknown"


def run_alive(path):
    """Probe the runner's exclusive record lock without creating its live file."""
    try:
        with path.open("rb") as stream:
            try:
                fcntl.lockf(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except OSError as error:
                return True if error.errno in (errno.EACCES, errno.EAGAIN) else None
    except FileNotFoundError:
        return False
    except OSError:
        return None
    return False


def read_run(folder, now):
    """Prefer the newest run still going, with a one-day look back for those that ended."""
    newest = None
    for path in folder.glob("*.json"):
        try:
            modified = path.stat().st_mtime
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError):
            continue
        if not isinstance(record, dict) or not isinstance(record.get("state"), str) or not record["state"]:
            continue

        def date(*fields, fallback=modified):
            return next((at for key in fields if (at := timestamp(record.get(key))) is not None), fallback)

        active = record["state"] not in ("finished", "stopped")
        if not active:
            end = timestamp(record.get("end"))
            ended = date("finished_at", "ended_at", "finished", "ended",
                         fallback=end if end is not None and end <= now else modified)
            if not 0 <= now - ended <= 86400:
                continue
        order = (active, date("created_at", "started_at", "start", "created", "started"), modified, path.name)
        if newest is None or order > newest[0]:
            newest = order, path, record
    if newest is None:
        return None
    _, path, record = newest
    stopped = record["state"] not in ("finished", "stopped") and run_alive(path.with_suffix(".live")) is False
    return run_lines(record, now, stopped)


def run_lines(run, now, stopped=False):
    """The run heading, then its activity in the order it should be shown."""
    def fields(value):
        return value if isinstance(value, dict) else {}

    def entries(value):
        return [item for item in items(value) if isinstance(item, dict)]

    pieces = fields(run.get("pieces"))
    parked = []
    for key, value in pieces.items():
        piece = fields(value)
        if piece.get("state") != "parked":
            continue
        title = piece.get("title") or key
        reason = piece.get("reason") or "reason unknown"
        questions = piece.get("questions")
        questions = questions if isinstance(questions, list) else [questions]
        questions = [q.get("question") or q.get("text") if isinstance(q, dict) else q for q in questions]
        parked.append(SEPARATOR.join(map(plain, ("! parked", title, reason, *(q for q in questions if q)))))

    waiting = []
    for entry in entries(run.get("waiting")):
        since = timestamp(entry.get("since"))
        minutes = int(max(0, now - since) // 60) if since is not None else None
        duration = f" {minutes}m" if minutes is not None else ""
        piece = plain(entry.get("piece"))
        title = entry.get("title") or fields(pieces.get(piece)).get("title") or piece or "piece"
        line = SEPARATOR.join((f"waiting{duration}", plain(title), plain(entry.get("for") or "reason unknown")))
        waiting.append((minutes if minutes is not None else -1, line))
    waiting.sort(key=lambda entry: entry[0], reverse=True)
    late = ["! " + line for minutes, line in waiting if minutes >= 30]
    sleep = fields(run.get("sleep"))
    sleeping = [f"sleeping until {local_time(sleep.get('until'))}: {plain(sleep.get('why') or 'reason unknown')}"] if sleep else []
    free = [SEPARATOR.join(("free", plain(entry.get("provider") or "provider unknown").capitalize(),
                            plain(entry.get("why") or "reason unknown"))) for entry in entries(run.get("free"))]
    title = plain(fields(run.get("plan")).get("title") or "Untitled run")
    state = "stopped unexpectedly" if stopped else plain(run["state"]).replace("_", " ").replace("-", " ")
    done = sum(fields(piece).get("state") == "done" for piece in pieces.values())
    summary = (f"Run {title}", state, f"{done} of {len(pieces)} done", f"ends {local_time(run.get('end'))}")
    activity = parked + late + sleeping + [line for minutes, line in waiting if minutes < 30] + free
    return summary, activity, len(parked) + len(late)


def run_heading(summary, width):
    title, *facts = summary
    separator = SEPARATOR if width_of(SEPARATOR.join(summary)) <= width else "·"
    tail = separator + separator.join(facts)
    room = width - width_of(tail)
    if room >= 5:
        return clip(title, room) + tail
    # Keep the state visible when a long title and the remaining facts cannot all fit.
    room = min(width_of(title), max(5, width - width_of(separator + facts[0])))
    return clip(clip(title, room) + tail, width)


def screen_lines(project, rows, selected, job, capacity_line, message, width, height, run=None):
    """Return the text for a screen, independently of curses."""
    if width_of(capacity_line) > width:
        capacity_line = capacity_line.replace(SEPARATOR, "·")
    summary, activity, attention = run if run is not None else (None, [], 0)
    header = [heading(project, rows, width, attention), clip(capacity_line, width)]
    footer = ([clip(message, width)] if message else []) + [clip(KEYS, width)]
    limit = min(height // 3, max(0, height - len(header) - len(footer) - 1))
    if summary and limit:
        title = run_heading(summary, width)
        if len(activity) >= limit:
            kept = max(0, limit - 2)
            more = f"and {len(activity) - kept} more"
            if limit == 1:
                title = clip(title, width - width_of(SEPARATOR + more)) + SEPARATOR + more
                activity = []
            else:
                activity = activity[:kept] + [more]
        header.extend(clip(line, width) for line in [title, *activity])
    available = max(0, height - len(header) - len(footer))
    if rows and available:
        count = min(len(rows), max(1, available - 11), max(1, available // 2))
        start = min(max(0, selected - count + 1), len(rows) - count)
        body = [job_line(rows[i], i == selected, width) for i in range(start, start + count)]
        if available > len(body) + 1:
            body += [""] + detail_lines(job, width, available - len(body) - 1)
    else:
        body = [clip("No jobs yet.", width)] if not rows and available else []
    return (header + body + [""] * (available - len(body)) + footer)[-height:] if height else []


def handle_key(key, selected, count):
    if key == "q":
        return selected, "quit"
    if count:
        if key in ("k", curses.KEY_UP):
            return max(0, selected - 1), None
        if key in ("j", curses.KEY_DOWN):
            return min(count - 1, selected + 1), None
        if key in ("\n", "\r", curses.KEY_ENTER):
            return selected, "open"
        if key == "n":
            return selected, "note"
    return selected, None


def capacity_text(rows):
    per_provider = {row["provider"]: row for row in rows}
    if not any(row.get("week_left") is not None or row["now"] == "wait" for row in rows):
        return "couldn't read"
    parts = []
    for provider in capacity.PROVIDERS:
        row = per_provider.get(provider, {})
        left = row.get("week_left")
        advice = {"save": ", save it", "small only": ", small jobs", "wait": ", wait"}.get(row.get("now"), "")
        figure = f"{left:g}%" + advice if left is not None else advice.removeprefix(", ") or "couldn't read"
        parts.append(f"{provider.capitalize()} {figure}")
    return SEPARATOR.join(parts)


class Capacity:
    def __init__(self):
        self.text = "reading…"
        self.next_read = 0
        self.thread = None

    def poll(self, now):
        if now >= self.next_read and (self.thread is None or not self.thread.is_alive()):
            self.next_read = now + CAPACITY_INTERVAL
            self.thread = threading.Thread(target=self.read, daemon=True)
            self.thread.start()
        return self.text

    def read(self):
        try:
            readers = {provider: getattr(capacity, "read_" + provider) for provider in capacity.PROVIDERS}
            rows = capacity.gather(readers, dict.fromkeys(readers), lambda: datetime.now(timezone.utc))
            self.text = capacity_text(rows)
        except Exception:
            self.text = "couldn't read"

    def close(self):
        if self.thread is not None and self.thread.is_alive():
            # gather joins its reader threads. End any outstanding CLI reads when leaving.
            capacity.STOPPING.set()
            for child in list(capacity.CHILDREN):
                child.kill()


def tmux(*arguments):
    done = subprocess.run(["tmux", *arguments], capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(done.stderr.strip() or "tmux couldn't open a window")
    return done.stdout.rstrip("\n")


def tmux_session():
    pane = os.environ.get("TMUX_PANE")
    target = ["-t", pane] if pane else []
    return tmux("display-message", "-p", *target, "#{session_id}")


def new_window(session, name, command, detached=False):
    # Tmux executes multiple command arguments directly. Keep argument text out of its
    # command parser too, which treats an argument ending in a semicolon as syntax.
    launch = "import json, os, sys; args = json.loads(sys.argv[1]); os.execv(args[0], args)"
    focus = ["-d"] if detached else []
    return tmux("new-window", *focus, "-P", "-F", "#{window_id}", "-t", session + ":", "-n", name,
                "--", sys.executable, "-I", "-B", "-c", launch, json.dumps(command))


def window_command(action, *args):
    launch = "import sys; sys.path.insert(0, sys.argv.pop(1)); from board import run_window; sys.exit(run_window(*sys.argv[1:]))"
    return [sys.executable, "-I", "-B", "-c", launch, str(SCRIPT.parent), action, *args]


def board_window(project):
    command = [sys.executable, "-B", str(SCRIPT), "--project", str(Path(project).resolve())]
    if not os.environ.get("TMUX"):
        return shlex.join(command)
    store = Jobs(project)
    command[-1] = str(store.root)
    tag = os.fsencode(store.common).hex()
    session = tmux_session()
    # Two launches for this project may check the same session at once.
    fd = os.open(store.state, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        tags = tmux("list-windows", "-t", session, "-F", "#{" + WINDOW_OPTION + "}").splitlines()
        if tag in tags:
            return "The board is already open in this tmux session."
        window = new_window(session, WINDOW_NAME, window_command("board", *command[-2:]), detached=True)
        tmux("set-option", "-w", "-t", window, WINDOW_OPTION, tag)
    finally:
        os.close(fd)
    return "Opened the board in kerd jobs."


def opened_command(opened):
    # Jobs.open returns shell-quoted words with a fixed cd prefix.
    parts = shlex.split(opened["command"])
    if len(parts) < 4 or parts[:3] != ["cd", opened["folder"], "&&"]:
        raise ValueError("Kerd couldn't read the worker's command")
    return parts[3:]


def flush_input():
    """Discard terminal typeahead, including a pasted line without its final Enter."""
    try:
        fd = sys.stdin.fileno()
        if not os.isatty(fd):
            return False
        original = termios.tcgetattr(fd)
        if original[3] & termios.ICANON:
            mode = original[:]
            mode[3] &= ~termios.ICANON
            mode[6] = original[6][:]
            mode[6][termios.VMIN] = 1
            mode[6][termios.VTIME] = 0
            termios.tcsetattr(fd, termios.TCSANOW, mode)
        try:
            waiting = bool(select.select([fd], [], [], 0)[0])
            termios.tcflush(fd, termios.TCIFLUSH)
            return waiting
        finally:
            if original[3] & termios.ICANON:
                termios.tcsetattr(fd, termios.TCSANOW, original)
                termios.tcflush(fd, termios.TCIFLUSH)
    except (OSError, ValueError, termios.error):
        pass
    return False


def yes_no(question):
    while True:
        flush_input()
        answer = input(question + " ").strip().lower()
        if answer in ("y", "yes", "n", "no"):
            return answer in ("y", "yes")
        print("Please answer yes or no.")


def ask_note(project, job_id):
    try:
        store = Jobs(project)
        print(plain(store.load(job_id)["name"]))
        first = input(PROMPT + "\n")
        if not first.strip():
            if flush_input() or first.count("\n") >= 2:
                return "Not sent. The first line was empty and extra input was left out."
            return ""
        lines = first.split("\n")
        if len(lines) == 1:
            lines.extend(input("Second line, or press Enter to finish.\n").split("\n"))
        message = "\n".join(plain(line) for line in lines[:2]).rstrip("\n")
        queued = flush_input()
        print("\n" + message)
        if len(lines) > 2 or queued:
            print("Only the first two lines will be sent. Extra input was left out.")
        if not message.strip():
            return "Not sent."
        if len(message) > NOTE_LIMIT:
            raise ValueError("A note can have at most 2,000 characters.")
        if not yes_no("Send this to Conductor? y/n"):
            return "Not sent."
        while True:
            try:
                store.note(job_id, message)
                return "Sent to Conductor."
            except ERRORS as error:
                print(plain(f"Couldn't save the note. {error}"))
                if not yes_no("Try saving again? y/n"):
                    return "Not sent."
    except (EOFError, KeyboardInterrupt):
        return ""


def check_conversation(store, job_id):
    try:
        with store.path(job_id, ".open").open("rb") as stream:
            fcntl.flock(stream, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except FileNotFoundError:
        pass
    except BlockingIOError:
        raise ask.Busy("This conversation is already open.") from None


def converse(project, job_id, folder, command):
    store = Jobs(project)
    try:
        with ask.exclusive(store.path(job_id, ".open")):
            previous = signal.signal(signal.SIGINT, lambda *_: None)
            try:
                result = subprocess.run(command, cwd=folder, check=False)
            except OSError as error:
                raise RuntimeError(f"The conversation couldn't start: {error}") from None
            finally:
                signal.signal(signal.SIGINT, previous)
    except ask.Busy:
        raise ask.Busy("This conversation is already open.") from None
    if result.returncode:
        print(f"The conversation ended with exit code {result.returncode}.", flush=True)
    return ask_note(project, job_id)


def window_conversation(project, job_id, name, folder, command):
    # Job names normally meet Jobs.start's name rule. Keep tmux format syntax out of a damaged name.
    title = re.sub(r"[^A-Za-z0-9_-]", "_", name) or job_id
    new_window(tmux_session(), title,
               window_command("conversation", str(project), job_id, folder, *command))
    return f"Opened {name} in tmux."


def wait_to_close():
    flush_input()
    try:
        input("Press Enter to close this window. ")
    except (EOFError, KeyboardInterrupt):
        pass


def run_window(action, *args):
    if action == "board":
        code = main(list(args))
        if code == 2:
            wait_to_close()
        return code
    try:
        message = converse(*args[:3], args[3:])
        if message:
            print(message)
        return 0
    except ERRORS as error:
        print(plain(error), flush=True)
        wait_to_close()
        return 2


class LeaveBoard(Exception):
    pass


class Board:
    def __init__(self, store):
        self.store = store
        self.capacity = Capacity()
        self.rows, self.selected = [], 0
        self.message = ""
        self.job = None
        self.run_panel = None

    def details(self):
        if not self.rows:
            self.job = None
            return
        row = self.rows[self.selected]
        try:
            self.job = self.store.status(row["id"]) | {"seconds": row["seconds"]}
        except ERRORS as error:
            self.job = {"detail": str(error)}
            return
        try:
            self.job["conductor_notes"] = self.store.read_notes(row["id"])
        except ValueError as error:
            self.job["notes_error"] = str(error)

    def refresh(self):
        chosen = self.rows[self.selected]["id"] if self.rows else None
        self.rows = ordered(self.store.list())
        self.run_panel = read_run(self.store.common / "kerd-runs", time.time())
        self.selected = next((i for i, row in enumerate(self.rows) if row["id"] == chosen),
                             min(self.selected, max(0, len(self.rows) - 1)))
        self.details()

    def view(self, window):
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        again = 0
        while True:
            now = time.monotonic()
            if now >= again:
                self.refresh()
                again = self.store.next_refresh(now)
            height, width = window.getmaxyx()
            lines = screen_lines(self.store.root.name, self.rows, self.selected, self.job,
                                 self.capacity.poll(now), self.message, width, height, self.run_panel)
            window.erase()
            for i, line in enumerate(lines):
                try:
                    window.addstr(i, 0, line)
                except (curses.error, UnicodeError):
                    pass  # The terminal can resize between measuring and drawing.
            window.refresh()
            window.timeout(max(1, math.ceil((again - time.monotonic()) * 1000)))
            try:
                key = window.get_wch()
            except curses.error:
                continue
            selected, action = handle_key(key, self.selected, len(self.rows))
            if selected != self.selected:
                self.selected, self.message = selected, ""
                self.details()
            if action == "quit":
                return None
            if action == "note":
                return ask_note, (self.store.root, self.rows[self.selected]["id"])
            if action == "open":
                row = self.rows[self.selected]
                job_id = row["id"]
                try:
                    check_conversation(self.store, job_id)
                    opened = self.store.open(job_id)
                    command = opened_command(opened)
                    if not os.environ.get("TMUX"):
                        return converse, (self.store.root, job_id, opened["folder"], command)
                    self.message = window_conversation(self.store.root, job_id, row["name"] or job_id,
                                                       opened["folder"], command)
                except ERRORS as error:
                    reason, prefix = str(error), f"Job {job_id} "
                    self.message = "This job " + reason[len(prefix):] if reason.startswith(prefix) else reason

    def run(self):
        def leave(*_):
            raise LeaveBoard

        signals = (signal.SIGHUP, signal.SIGTERM)
        previous = {sig: signal.signal(sig, leave) for sig in signals}
        try:
            while (action := curses.wrapper(self.view)) is not None:
                run, arguments = action
                try:
                    self.message = run(*arguments)
                except ERRORS as error:
                    self.message = str(error)
                finally:
                    flush_input()
        except LeaveBoard:
            pass
        finally:
            for sig, handler in previous.items():
                signal.signal(sig, handler)
            self.capacity.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--window", action="store_true")
    args = parser.parse_args(argv)
    for variable in GIT_PLACE:
        os.environ.pop(variable, None)
    try:
        if args.window:
            print(board_window(args.project))
        else:
            Board(ViewJobs(args.project)).run()
        return 0
    except KeyboardInterrupt:
        return 130
    except (*ERRORS, curses.error) as error:
        print(plain(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
