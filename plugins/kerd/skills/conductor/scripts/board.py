#!/usr/bin/env python3
"""See Kerd workers in a project or see what needs you across all projects."""

import sys

if sys.version_info < (3, 10):  # before anything an older Python can't load
    sys.exit("The live view needs Python 3.10 or newer; this is Python %d.%d.%d." % sys.version_info[:3])

import argparse
from contextlib import contextmanager
from copy import copy
import curses
from dataclasses import dataclass
from datetime import datetime, timezone
import errno
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import select
import shlex
import signal
import subprocess
import termios
import threading
import time
import unicodedata

try:
    import readline  # noqa: F401  (enables editing in input())
except ImportError:
    pass

import capacity
import needs
from jobs import GIT_PLACE, NOTE_LIMIT, Jobs, ask, git, known_projects, main_checkout, project_index

SCRIPT = Path(__file__).resolve()
SEPARATOR = " · "
REDRAW = 2
RESULT_GRACE = 0.5
CAPACITY_INTERVAL = 300
WINDOW_NAME = "kerd jobs"
WINDOW_OPTION = "@kerd-jobs-project"
KEYS = "↑/↓ j/k Move  Enter Open  n Note  q Quit"
ALL_KEYS = "↑/↓ j/k Move  Enter Project  q Quit"
ALL_WINDOW = "kerd all"
ALL_REDRAW = 5  # One read of ten projects costs half a second of Git.
GIT_TIMEOUT = 5
PROJECT_STALE = 15
SESSION_INTERVAL = 10
SESSION_TIMEOUT = 5
CLAUDE_UNREAD = "Claude sessions couldn't be read."
DAY = 86400
WEEK = 7 * DAY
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


def worker_result_path(git_dir, job_id):
    return Path(git_dir) / "cross-llm" / "requests" / job_id / "result.json"


class ViewJobs(Jobs):
    """Use Jobs' state transitions and open checks without saving a refresh."""

    def __init__(self, project, *, plain_folder=False, run_git=git):
        if plain_folder:
            self.root, self.common, self.state = Path(project), None, None
        else:
            super().__init__(project, create=False, run_git=run_git)
        self.finishing = {}

    def list(self, *, fields=()):
        return super().list(fields=fields) if self.state is not None else []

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
        result = worker_result_path(job["git_dir"], job_id)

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


def clip(value, width, *, keep_end=False):
    line = plain(value)
    if width < 1:
        return ""
    if width_of(line) <= width:
        return line
    kept = []
    for char in reversed(line) if keep_end else line:
        width -= cells(char)
        if width < 1:
            break
        kept.append(char)
    if keep_end:
        return "…" + "".join(reversed(kept)).lstrip()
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


def run_records(folder, trouble=None):
    """Every readable run record. `trouble` collects the ones that exist but can't be read."""
    try:
        paths = [folder / name for name in os.listdir(folder) if name.endswith(".json")]
    except FileNotFoundError:
        return
    except OSError:
        if trouble is not None:
            trouble.append(folder)
        return
    for path in paths:
        try:
            modified = path.stat().st_mtime
            record = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, ValueError, RecursionError):
            if trouble is not None:
                trouble.append(path)
            continue
        if not isinstance(record, dict) or not isinstance(record.get("state"), str) or not record["state"]:
            if trouble is not None:
                trouble.append(path)
            continue
        yield path, record, modified


def record_time(record, *fields, fallback=None):
    return next((at for key in fields if (at := timestamp(record.get(key))) is not None), fallback)


def read_run(folder, now):
    """Prefer the newest run still going, with a one-day look back for those that ended."""
    newest = None
    for path, record, modified in run_records(folder):
        active = record["state"] not in ("finished", "stopped")
        if not active:
            end = timestamp(record.get("end"))
            ended = record_time(record, "finished_at", "ended_at", "finished", "ended",
                                fallback=end if end is not None and end <= now else modified)
            if not 0 <= now - ended <= 86400:
                continue
        started = record_time(record, "created_at", "started_at", "start", "created", "started", fallback=modified)
        order = (active, started, modified, path.name)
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


def screen_lines(project, rows, selected, job, capacity_line, message, width, height, run=None, keys=KEYS):
    """Return the text for a screen, independently of curses."""
    if width_of(capacity_line) > width:
        capacity_line = capacity_line.replace(SEPARATOR, "·")
    summary, activity, attention = run if run is not None else (None, [], 0)
    header = [heading(project, rows, width, attention), clip(capacity_line, width)]
    footer = ([clip(message, width)] if message else []) + [clip(keys, width)]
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


def age(since, now):
    if since is None:
        return "time unknown"
    minutes = int(max(0, now - since) / 60)
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    return f"{hours}h" if hours < 24 else f"{hours // 24}d"


def modified(path):
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def count_of(count, noun):
    return f"{count} {noun}{'s' if count != 1 else ''}"


class Sessions:
    """One bounded Claude listing at a time. Publish the last good list as a unit."""

    def __init__(self):
        self.result = None, None, ""
        self.next_read = 0
        self.thread = self.child = None
        self.closed = threading.Event()

    def poll(self, now):
        rows, checked, message = self.result
        if now >= self.next_read and (self.thread is None or not self.thread.is_alive()):
            self.next_read = now + SESSION_INTERVAL
            self.thread = threading.Thread(target=self.read)
            self.thread.start()
        if checked is not None and message == CLAUDE_UNREAD:
            message += f" Last read {age(checked, now)} ago."
        return rows, message

    def read(self):
        try:
            with capacity.Child(("claude", "agents", "--json"), SESSION_TIMEOUT) as child:
                self.child = child
                if self.closed.is_set():
                    child.kill()
                child.proc.stdin.close()
                lines = []
                while (line := child.line()) is not None:
                    lines.append(line)
                if child.proc.wait(max(0, child.deadline - time.monotonic())):
                    raise ValueError("Claude could not list its sessions")
            rows = json.loads("\n".join(lines))
            if not isinstance(rows, list):
                raise ValueError("Claude did not return a session list")
        except (*ERRORS, capacity.Unread, RecursionError):
            rows, checked, _ = self.result
            self.result = rows if rows is not None else (), checked, CLAUDE_UNREAD
        else:
            valid = [row for row in rows if valid_session(row)]
            skipped = len(rows) - len(valid)
            detail = f"{skipped} {'entry' if skipped == 1 else 'entries'} skipped."
            self.result = valid, time.monotonic(), f"Claude sessions: {detail}" if skipped else ""
        finally:
            self.child = None

    def close(self):
        self.closed.set()
        if (child := self.child) is not None:
            child.kill()
        if self.thread is not None:
            self.thread.join()


def session_id(row):
    return row.get("sessionId") or row.get("id")


def valid_session(row):
    if not isinstance(row, dict):
        return False
    cwd, ident = row.get("cwd"), session_id(row)
    return (isinstance(cwd, str) and cwd.startswith("/") and "\0" not in cwd
            and isinstance(ident, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]*", ident) is not None)


def open_folder(path):
    return path.is_dir() and os.access(path, os.R_OK | os.X_OK)


def ask_table(folder, trouble):
    """The nearest Asks table used by needs.py, with its folder and file time."""
    top, _ = needs.find_git(folder)
    current = folder
    while True:
        path = current / "TODO.md"
        try:
            with path.open(encoding="utf-8", errors="replace") as stream:
                text = stream.read()
                if re.search(r"^###\s+Asks\s*$", text, re.M):
                    return list(needs.ask_rows(text)), current, os.fstat(stream.fileno()).st_mtime
        except (FileNotFoundError, NotADirectoryError):
            pass
        except OSError:
            trouble.append(path)
        if top is None or str(current) == top or current == current.parent:
            return [], folder, None
        current = current.parent


def session_activity(row, folder, home, now):
    ident = session_id(row)
    began = row.get("startedAt")
    began = timestamp(began / 1000) if type(began) in (int, float) else None
    slug = re.sub(r"[^a-zA-Z0-9]", "-", row["cwd"])
    at = modified(home / ".claude/projects" / slug / (ident + ".jsonl"))
    at = began if at is None else at
    label, label_at = needs.session_label(folder, ident, full=True)
    status = row.get("status")
    blocked = row.get("state") == "blocked" and row.get("kind") == "background"
    if blocked or status not in ("busy", "waiting"):
        status = "idle"
    latest = max((stamp for stamp in (at, label_at) if stamp is not None), default=None)
    if latest is not None and now - latest > WEEK and status == "idle" and not label:
        status = "old"
    try:
        started = datetime.fromtimestamp(began).strftime("%b %d %H:%M") if began is not None else "unknown"
    except (ValueError, OSError, OverflowError):
        started = "unknown"
    return status, at, label, label_at, f"Started {started}{SEPARATOR}{row['cwd']}"


@dataclass
class ProjectRow:
    root: Path
    group: str
    key: tuple
    text: str = ""
    since: float | None = None
    working: str = ""
    details: tuple = ()


def all_run_details(store, waits, activity, now, trouble):
    active = []
    for path, run, changed in run_records(store.common / "kerd-runs", trouble):
        plan = run.get("plan") if isinstance(run.get("plan"), dict) else {}
        title = plan.get("title") or "Untitled run"
        starting = run["state"] == "starting" and now - changed < 10
        if not starting:
            activity.append(changed)
        if not starting and run["state"] not in ("finished", "stopped"):
            if run_alive(path.with_suffix(".live")) is False:
                if now - changed <= DAY:
                    waits.append((("run", path.stem), f"Run {title} stopped unexpectedly", changed, ()))
            else:
                active.append((changed, run_lines(run, now)[0]))
        pieces = run.get("pieces")
        if isinstance(pieces, dict) and now - changed <= WEEK:
            titles = {p.get("id"): p.get("title") for p in items(plan.get("pieces"))
                      if isinstance(p, dict) and isinstance(p.get("id"), str)}
            for ident, piece in pieces.items():
                if not isinstance(piece, dict) or piece.get("state") != "parked":
                    continue
                since = record_time(piece, "finished", "finished_at", fallback=changed)
                questions = piece.get("questions")
                questions = questions if isinstance(questions, list) else [questions]
                asked = False
                for i, question in enumerate(questions):
                    if isinstance(question, dict):
                        question = question.get("question") or question.get("text")
                    if isinstance(question, str) and question.strip():
                        asked = True
                        waits.append((("parked", path.stem, ident, i), question, since, ()))
                if not asked and now - changed <= DAY:
                    piece_title = piece.get("title") or titles.get(ident) or ident
                    waits.append((("parked", path.stem, ident), f"{piece_title} · set aside", since, ()))
    summary = ""
    if active:
        _, (title, _, done, end) = max(active)
        summary = f"{title[0].lower() + title[1:]}: {done}, {end}"
    return summary


def job_view_time(job, fallback):
    if (job["state"] in ("passed", "check_failed", "out_of_bounds") or job.get("collected_at")
            or job.get("stopped") == "collecting"):
        return fallback
    ended = timestamp(job.get("returned_at"))
    if ended is not None:
        return ended
    # The job record can still say that its starter disappeared after the worker
    # published a result. The timestamp is useful even if its state is uncertain.
    if job["state"] in ("failed", "uncertain") and job.get("git_dir"):
        try:
            worker = ask.read(worker_result_path(job["git_dir"], job["id"]))
        except (OSError, ValueError, RecursionError):
            worker = None
        if isinstance(worker, dict):
            return record_time(worker, "finished_at", fallback=fallback)
    return fallback


def project_rows(store, folders, sessions, home, now, trouble):
    waits, activity, details, labeled = [], [], [], set()
    seen_asks = set()
    old = busy = running = 0
    for row, folder in sessions:
        status, at, label, label_at, detail = session_activity(row, folder, home, now)
        if status == "old":
            old += 1
            continue
        details.append(detail)
        if at is not None:
            activity.append(at)
        busy += status == "busy"
        if label or status == "waiting":
            if label:
                labeled.add(label.casefold())
            waiting_for = row.get("waitingFor")
            reason = ("asks for input" if not isinstance(waiting_for, str)
                      or waiting_for.strip().casefold() in ("", "input needed")
                      else f"waiting for {waiting_for}")
            waits.append((("session", session_id(row)), label or reason,
                          label_at if label_at is not None else at, (detail,)))

    for folder in folders:
        questions, source, at = ask_table(folder, trouble)
        for text, asked in questions:
            question = needs.clean(text, None)
            key = question.casefold()
            labels = {key, needs.clean(question).casefold(), needs.clean(question, needs.STORED_LABEL_MAX).casefold()}
            if question and key not in seen_asks and not labels.intersection(labeled):
                seen_asks.add(key)
                since = timestamp(asked)
                waits.append((("ask", key), question, at if since is None else since, (str(source),)))

    run = ""
    if store.common is not None:
        for job in store.list(fields=("returned_at", "collected_at", "git_dir", "stopped")):
            at = modified(store.state / (job["id"] + ".json"))
            at = job_view_time(job, timestamp(job["created_at"]) if at is None else at)
            if at is not None:
                activity.append(at)
            rank, _, state = state_of(job)
            running += rank == 1
            if rank == 0 and (at is None or now - at <= DAY):
                label = f"{job['name'] or job['id']} {state}"
                waits.append((("job", job["id"]), label, at, ()))
        run = all_run_details(store, waits, activity, now, trouble)

    work = ["session busy" if busy == 1 else f"{busy} sessions busy"] if busy else []
    if running:
        work.append(f"{count_of(running, 'job')} running")
    if run:
        work.append(run)
    if waits:
        also = ", ".join([part.removesuffix(" running") for part in work])
        rows = [ProjectRow(store.root, "Needs you", key, label, since, also, detail or tuple(details))
                for key, label, since, detail in waits]
    elif work:
        rows = [ProjectRow(store.root, "Working", (), ", ".join(work), details=tuple(details))]
    elif activity or details:
        rows = [ProjectRow(store.root, "Idle", (), since=max(activity, default=None), details=tuple(details))]
    else:
        rows = []
    return rows, old


class Projects:
    def __init__(self):
        self.stores = {}
        self.closed = threading.Event()
        self.git_lock = threading.Lock()

    def checkout(self, folder):
        deadline = time.monotonic() + GIT_TIMEOUT

        def lookup(directory, *args):
            with self.git_lock:
                return git(directory, *args, timeout=deadline - time.monotonic(), cancel=self.closed)

        store = ViewJobs(folder, run_git=lookup)
        store.root = main_checkout(store.root, run_git=lookup)
        if not open_folder(store.root):
            raise OSError("The main checkout couldn't be read")
        return store

    def close(self):
        self.closed.set()
        # Wait for a Git pipe to close and its child to be reaped, even when we
        # cannot join a reader that might be blocked in filesystem I/O.
        if self.git_lock.acquire(timeout=1):
            self.git_lock.release()

    def read(self, sessions, home, index, now):
        stores, checkouts, folders, grouped = {}, {}, {}, {}
        unread = set()

        def locate(path, waiting=False):
            folder = key = Path(path)
            try:
                folder = key = folder.resolve()
                if not open_folder(folder):
                    if not waiting:
                        try:
                            folder.stat()
                        except FileNotFoundError:
                            return None
                    raise OSError("The folder couldn't be read")
                checkout, _ = needs.find_git(folder, strict=True)
                key = Path(checkout) if checkout is not None else folder
                if key not in checkouts:
                    checkouts[key] = self.checkout(key) if checkout is not None else ViewJobs(key, plain_folder=True)
            except ERRORS:
                unread.add(key)
                checkouts.setdefault(key, ViewJobs(key, plain_folder=True))
            store = checkouts[key]
            previous = self.stores.get(store.root)
            if previous is not None and previous.common == store.common:
                store = previous
            stores.setdefault(store.root, store)
            folders.setdefault(store.root, {store.root}).add(folder)
            return store.root, folder

        for folder in known_projects(index):
            if self.closed.is_set():
                break
            locate(folder)
        for row in sessions:
            if self.closed.is_set():
                break
            if location := locate(row["cwd"], row.get("status") == "waiting"):
                root, folder = location
                grouped.setdefault(root, {}).setdefault(session_id(row), (row, folder))

        rows, old_sessions, old_projects = [], 0, 0
        for root, store in stores.items():
            if self.closed.is_set():
                break
            project_folders = sorted(folders[root])
            project_sessions = grouped.get(root, {}).values()
            trouble = []
            try:
                found, old = project_rows(store, project_folders, project_sessions, home, now, trouble)
            except ERRORS:
                unread.add(root)
                if store.common is None:
                    continue
                stores[root] = ViewJobs(root, plain_folder=True)
                try:
                    found, old = project_rows(stores[root], project_folders, project_sessions, home, now, trouble)
                except ERRORS:
                    continue
            if trouble:
                unread.add(root)
            rows.extend(found)
            old_sessions += old
            old_projects += bool(old)
        self.stores = stores
        groups = ("Needs you", "Working", "Idle")
        rows.sort(key=lambda row: (groups.index(row.group),
                                   row.since if row.since is not None else math.inf,
                                   str(row.root).casefold(), row.key))
        return rows, old_sessions, old_projects, tuple(sorted(unread, key=lambda p: (p.name.casefold(), str(p))))


def project_line(row, selected, width, now):
    prefix = "> " if selected else "  "
    project = clip(row.root.name or str(row.root), max(8, width // 3))
    prefix += project + SEPARATOR
    if row.group == "Working":
        return clip(prefix + row.text, width)
    duration = age(row.since, now)
    if row.group == "Idle":
        return clip(prefix + duration, width)
    tail = SEPARATOR + duration
    question = clip(row.text, width - width_of(prefix + tail))
    if row.working:
        note = SEPARATOR + "also working"
        room = width - width_of(prefix + question + tail)
        if room >= width_of(note):
            tail += clip(note + ": " + row.working, room) if room >= width_of(note) + 4 else note
    return clip(prefix + question + tail, width)


def all_screen(rows, selected, usage, message, old_sessions, old_projects, now, width, height, *,
               reading=False, unread=(), stale=None):
    counts = {group: len({row.root for row in rows if row.group == group})
              for group in ("Needs you", "Working", "Idle")}
    header = [SEPARATOR.join(("All projects", f"{counts['Needs you']} need you",
                              f"{counts['Working']} working", f"{counts['Idle']} idle")), usage]
    if reading:
        header[0] = "All projects"
    footer = []
    if old_sessions:
        footer.append(f"Older than a week: {count_of(old_sessions, 'session')} in {count_of(old_projects, 'project')}")
    if message:
        footer.append(message)
    if stale is not None:
        footer.append(f"Projects last read {stale} ago")
    if unread:
        names = ", ".join(path.name or str(path) for path in unread)
        footer.append(f"{count_of(len(unread), 'project')} couldn't be read: {names}")
    footer += ["Codex sessions omitted: open status unavailable.", ALL_KEYS]
    details = list(rows[selected].details) if rows else []
    if details and rows[selected].key[:1] == ("ask",):
        details[0] = clip(details[0], width, keep_end=True)
    # Keep a row and its section heading visible in smaller terminals.
    detail_room = min(max(0, height - len(header) - len(footer) - 3), height // 3)
    details = details[:detail_room]
    if details:
        details.insert(0, "")
    room = max(0, height - len(header) - len(details) - len(footer))
    body, group, position = [], None, 0
    for i, row in enumerate(rows):
        if row.group != group:
            group = row.group
            body.append((group, group, True))
        if i == selected:
            position = len(body)
        body.append((group, project_line(row, i == selected, width, now), False))
    if not body:
        body.append(("", "Reading…" if reading else "Nothing open.", True))
    start = max(0, position - room + 1)
    if room >= 2 and not body[start][2]:
        group = body[start][0]
        body[start] = group, group, True
    return [clip(line, width) for line in
            (header + [line for _, line, _ in body[start:start + room]] + details + footer)[:height]]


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


def all_window():
    if not os.environ.get("TMUX"):
        return shlex.join([sys.executable, "-B", str(SCRIPT), "--all"])
    session = tmux_session()
    socket = os.environ["TMUX"].rsplit(",", 2)[0]
    key = hashlib.sha256(os.fsencode(socket) + b"\0" + os.fsencode(session)).hexdigest()
    directory = project_index().parent
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(directory / f"all-window-{key}.lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        windows = tmux("list-windows", "-t", session, "-F", "#{window_id}\t#{window_name}")
        for line in windows.splitlines():
            target, _, name = line.partition("\t")
            if name == ALL_WINDOW:
                tmux("select-window", "-t", target)
                return "Opened the board in kerd all."
        new_window(session, ALL_WINDOW, window_command("board", "--all"))
    finally:
        os.close(fd)
    return "Opened the board in kerd all."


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


class BackToProjects(Exception):
    pass


@contextmanager
def exit_signals():
    def leave(*_):
        raise LeaveBoard

    signals = (signal.SIGHUP, signal.SIGTERM)
    previous = {sig: signal.signal(sig, leave) for sig in signals}
    try:
        yield
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def hide_cursor():
    try:
        curses.curs_set(0)
    except curses.error:
        pass


def screen_size(window):
    """The terminal's real size: curses on Linux can lose a resize that arrives between a redraw and a key wait."""
    try:
        width, height = os.get_terminal_size(sys.__stdout__.fileno())
    except (AttributeError, OSError, ValueError):
        return window.getmaxyx()
    if width and height and (height, width) != window.getmaxyx():
        try:
            curses.resize_term(height, width)
            window.clear()
        except curses.error:
            pass
    return window.getmaxyx()


def draw(window, lines, again):
    window.erase()
    for i, line in enumerate(lines):
        try:
            window.addstr(i, 0, line)
        except (curses.error, UnicodeError):
            pass  # The terminal can resize between measuring and drawing.
    window.refresh()
    window.timeout(max(1, math.ceil((again - time.monotonic()) * 1000)))
    try:
        return window.get_wch()
    except curses.error:
        return None


class Board:
    def __init__(self, store, *, shared_capacity=None):
        self.store = store
        self.capacity = Capacity() if shared_capacity is None else shared_capacity
        self.can_go_back = shared_capacity is not None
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
        self.run_panel = (read_run(self.store.common / "kerd-runs", time.time())
                          if self.store.common is not None else None)
        self.selected = next((i for i, row in enumerate(self.rows) if row["id"] == chosen),
                             min(self.selected, max(0, len(self.rows) - 1)))
        self.details()

    def view(self, window):
        hide_cursor()
        again = 0
        while True:
            now = time.monotonic()
            if now >= again:
                self.refresh()
                again = self.store.next_refresh(now)
            height, width = screen_size(window)
            usage = self.capacity.poll(now)
            keys = KEYS + "  b/← Back" if self.can_go_back else KEYS
            lines = screen_lines(self.store.root.name, self.rows, self.selected, self.job,
                                 usage, self.message, width, height, self.run_panel, keys)
            key = draw(window, lines, again)
            if self.can_go_back and key in ("b", curses.KEY_LEFT):
                raise BackToProjects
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
        try:
            with exit_signals():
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
            if not self.can_go_back:
                self.capacity.close()


class AllBoard:
    def __init__(self):
        self.projects, self.sessions = Projects(), Sessions()
        self.home, self.index = Path.home(), project_index()
        self.rows, self.selected = [], 0
        self.old_sessions = self.old_projects = 0
        self.unread = ()
        self.checked = None
        self.capacity = Capacity()
        self.stores = {}
        self.snapshot = self.shown = None
        self.reader = None
        self.requested = None
        self.again = 0

    def read_projects(self, sessions):
        rows = self.projects.read(sessions or (), self.home, self.index, time.time())
        self.snapshot = sessions, rows, self.projects.stores, time.monotonic()

    def refresh(self, now):
        sessions, self.message = self.sessions.poll(now)
        if (now >= self.again or sessions is not self.requested) and (
                self.reader is None or not self.reader.is_alive()):
            self.again = now + ALL_REDRAW
            self.requested = sessions
            self.reader = threading.Thread(target=self.read_projects, args=(sessions,), daemon=True)
            self.reader.start()
        snapshot = self.snapshot
        if snapshot is None or snapshot is self.shown:
            return
        self.shown = snapshot
        chosen = self.rows[self.selected] if self.rows else None
        _, (self.rows, self.old_sessions, self.old_projects, self.unread), self.stores, self.checked = snapshot
        self.selected = min(self.selected, max(0, len(self.rows) - 1))
        if chosen is not None:
            for i, row in enumerate(self.rows):
                if (row.root, row.key) == (chosen.root, chosen.key):
                    self.selected = i
                    break
            else:
                self.selected = next((i for i, row in enumerate(self.rows) if row.root == chosen.root), self.selected)

    def view(self, window):
        hide_cursor()
        while True:
            now = time.monotonic()
            self.refresh(now)
            height, width = screen_size(window)
            reading = self.shown is None or self.shown[0] is None
            stale = None
            if self.checked is not None and now - self.checked > PROJECT_STALE:
                lag = now - self.checked
                stale = f"{int(lag)}s" if lag < 60 else age(self.checked, now)
            lines = all_screen(self.rows, self.selected, self.capacity.poll(now), self.message,
                               self.old_sessions, self.old_projects, time.time(), width, height,
                               reading=reading, unread=self.unread, stale=stale)
            self.selected, action = handle_key(draw(window, lines, now + 0.1), self.selected, len(self.rows))
            if action == "quit":
                return None
            if action == "open":
                store = copy(self.stores[self.rows[self.selected].root])
                store.finishing = {}
                return store

    def run(self):
        try:
            with exit_signals():
                while (store := curses.wrapper(self.view)) is not None:
                    try:
                        Board(store, shared_capacity=self.capacity).run()
                    except BackToProjects:
                        continue
                    break
        except LeaveBoard:
            pass
        finally:
            self.projects.close()
            self.sessions.close()
            self.capacity.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--project")
    mode.add_argument("--all", action="store_true")
    parser.add_argument("--window", action="store_true")
    args = parser.parse_args(argv)
    for variable in GIT_PLACE:
        os.environ.pop(variable, None)
    try:
        if args.all:
            if args.window:
                print(all_window())
            else:
                AllBoard().run()
        elif args.window:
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
