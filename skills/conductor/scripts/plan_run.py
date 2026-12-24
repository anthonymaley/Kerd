#!/usr/bin/env python3
"""Run an agreed plan with fresh builders and independent reviewers."""

import argparse
import base64
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import errno
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

import ask
import capacity
from jobs import Jobs

NAME = r"[A-Za-z0-9][A-Za-z0-9_-]{0,59}"
MODEL = r"[A-Za-z0-9][A-Za-z0-9._:/@\[\]-]{0,99}"
EFFORT = r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}"
RANK = {"use first": 0, "yes": 0, "small only": 1, "save": 2}
SMALL_MINUTES = 30
PATCH_BYTES = 200_000
POLL_SECONDS = 2
WAKE_SECONDS = 600
READ_SECONDS = 25
RUNNING = ("preparing", "running")
ERRORS = (ValueError, OSError, RuntimeError, ask.Busy, subprocess.SubprocessError)
GIT_PLACE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX",
             "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE")


def now():
    return datetime.now(timezone.utc)


def when(value):
    return datetime.fromisoformat(value) if value else None


def local(value):
    return when(value).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z") if value else "—"


def git(folder, *args, data=None, env=None, locks=()):
    command = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
               "-c", "core.fileMode=true", "-c", "core.symlinks=true", *args]
    result = subprocess.run(command, cwd=folder, input=data, stdin=subprocess.DEVNULL if data is None else None,
                            capture_output=True, env=env, pass_fds=locks)
    if result.returncode:
        message = result.stderr.decode(errors="replace").strip()
        raise RuntimeError(f"git {args[0]} failed: {message or result.returncode}")
    return result.stdout


def git_line(folder, *args, **options):
    return os.fsdecode(git(folder, *args, **options)).removesuffix("\n")


def paths(output):
    return [os.fsdecode(path) for path in output.split(b"\0") if path]


def atomic(path, text):
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".writing-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
        directory = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory)
        except OSError as exc:
            if exc.errno not in (errno.EINVAL, errno.ENOTSUP):
                raise
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def word(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and "\0" not in value


def positive(value):
    return type(value) in (int, float) and 0 < value <= sys.float_info.max / 60


def relative(value):
    if not nonempty(value) or not value.isprintable() or value.startswith("/"):
        return None
    parts = Path(value).parts
    if not parts or any(part in ("..", ".git") for part in (p.lower() for p in parts)):
        return None
    return "/".join(parts)


def headings(text):
    """Ignore examples of Markdown headings inside fenced code."""
    fence = None
    for line in text.splitlines():
        code = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)", line)
        if fence:
            if code and code[1][0] == fence[0] and len(code[1]) >= len(fence) and not code[2].strip():
                fence = None
        elif code:
            fence = code[1]
        else:
            yield line


def tree_entries(root, ref):
    entries = {}
    for entry in paths(git(root, "ls-tree", "-rtz", ref)):
        meta, _, path = entry.partition("\t")
        mode, _, oid = meta.split()
        entries[path] = (mode, oid)
    return entries


def tree_path(root, entries, path):
    """Resolve a path in the agreed base, without following links on the host."""
    pending, resolved, followed = path.split("/"), [], 0
    while pending:
        part = pending.pop(0)
        if part == "..":
            if not resolved:
                raise ValueError("leads outside the project through a link")
            resolved.pop()
        elif part not in ("", "."):
            entry = entries.get("/".join([*resolved, part]))
            if entry and entry[0] == "120000":
                target = os.fsdecode(git(root, "cat-file", "blob", entry[1]))
                followed += 1
                if target.startswith("/"):
                    raise ValueError("leads through an absolute link")
                if followed > 40:
                    raise ValueError("leads through a loop of links")
                pending[:0] = target.split("/")
            else:
                resolved.append(part)
    return entries.get("/".join(resolved))


APPROVAL_LINES = ("Gemini data: public", "Gemini data: approved", "Fable usage credits: approved")


def approval_error(worker, brief):
    lines = set(headings(brief))
    if worker["provider"] == "gemini" and not lines.intersection(APPROVAL_LINES[:2]):
        return 'add the exact line "Gemini data: public" or "Gemini data: approved" to the step'
    if worker["provider"] == "claude" and "fable" in worker["model"].lower() and APPROVAL_LINES[2] not in lines:
        return 'add the exact line "Fable usage credits: approved" to the step'
    return None


class InvalidPlan(ValueError):
    pass


def read_plan(root, source, clock=now):
    """Read and validate everything before creating a record or starting anything."""
    source = Path(source).absolute()
    problems = []

    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                problems.append(f"JSON repeats the field {key!r}.")
            result[key] = value
        return result

    def fields(value, label, required, optional=()):
        if not isinstance(value, dict):
            problems.append(f"{label} must be an object.")
            return {}
        for key in required:
            if key not in value:
                problems.append(f"{label} is missing {key!r}.")
        for key in value:
            if key not in required and key not in optional:
                problems.append(f"{label} has an unknown field {key!r}.")
        return value

    def items(value, label, needed=False):
        if not isinstance(value, list) or (needed and not value):
            problems.append(f"{label} must be a {'nonempty ' if needed else ''}list.")
            return []
        return value

    def texts(value, label, needed=False):
        for index, item in enumerate(items(value, label, needed), 1):
            if not nonempty(item):
                problems.append(f"{label}, entry {index}, must be nonempty text.")

    def workers(value, label, brief):
        providers = set()
        for index, worker in enumerate(items(value, label, True), 1):
            desc = f"{label}, entry {index}"
            worker = fields(worker, desc, ("provider", "model", "effort"))
            provider, model, effort = (worker.get(key) for key in ("provider", "model", "effort"))
            if provider not in capacity.PROVIDERS:
                problems.append(f"{desc} needs a provider named claude, codex or gemini.")
            if not word(model, MODEL):
                problems.append(f"{desc} has an empty or invalid model name.")
            if not word(effort, EFFORT):
                problems.append(f"{desc} has an empty or invalid effort.")
            if provider == "gemini" and word(model, MODEL) and word(effort, EFFORT):
                try:
                    ask.gemini_model(model, effort)
                except ValueError as exc:
                    problems.append(f"{desc}: {exc}.")
            if provider in capacity.PROVIDERS and word(model, MODEL) and word(effort, EFFORT):
                error = approval_error(worker, brief) if brief is not None else None
                if error:
                    problems.append(f"{desc} ({model_name(worker)}) is barred. Please {error}.")
                else:
                    providers.add(provider)
        return providers

    try:
        original = source.read_bytes().decode("utf-8")
        plan = json.loads(original, object_pairs_hook=object_pairs)
    except (ValueError, OSError) as exc:
        raise InvalidPlan(f"Could not read plan {source}: {exc}") from None

    plan = fields(plan, "The plan", ("version", "title", "base", "end", "final_checks", "pieces"),
                  ("practice_limits",))
    if type(plan.get("version")) is not int or plan["version"] != 1:
        problems.append("The plan version must be 1.")
    if not nonempty(plan.get("title")):
        problems.append("The plan needs a title.")
    base, entries = None, {}
    ref = plan.get("base")
    if nonempty(ref) and not ref.startswith("-"):
        try:
            base = git_line(root, "rev-parse", "--verify", "--quiet", ref + "^{commit}")
            entries = tree_entries(root, base)
        except RuntimeError:
            base = None
    if not base:
        problems.append("The base must name a branch or commit in this project.")
    end = None
    try:
        if not isinstance(plan.get("end"), str):
            raise capacity.Unread()
        end = capacity.moment(plan["end"])
    except capacity.Unread:
        problems.append("The end must be an ISO date and time with an offset.")
    if end is not None and end <= clock():
        problems.append("The end time has passed.")
    texts(plan.get("final_checks"), "Final checks", True)

    practice = plan.get("practice_limits", {})
    if not isinstance(practice, dict):
        problems.append("Practice limits must be an object keyed by provider.")
    else:
        for provider, limit in practice.items():
            label = f"The practice limit for {provider!r}"
            if provider not in capacity.PROVIDERS:
                problems.append(f"{label} names an unknown provider.")
            limit = fields(limit, label, ("jobs", "minutes"))
            if type(limit.get("jobs")) is not int or limit["jobs"] < 1:
                problems.append(f"{label} needs a positive whole number of jobs.")
            if not positive(limit.get("minutes")):
                problems.append(f"{label} needs a usable positive number of minutes.")

    steps, graph, dependencies = {}, {}, []
    keys = ("id", "title", "step", "allow", "context", "checks", "after", "tries", "minutes", "builders", "reviewers")
    for index, raw_piece in enumerate(items(plan.get("pieces"), "Pieces", True), 1):
        piece = fields(raw_piece, f"Piece {index}", keys)
        ident = piece.get("id")
        label = f"Piece {index}"
        valid_id = word(ident, NAME)
        if not valid_id:
            problems.append(f"{label} has an invalid id. Use letters, digits, hyphens or underscores.")
        else:
            label += f" ({ident})"
            if ident in graph:
                problems.append(f"Piece id {ident!r} repeats.")
            graph.setdefault(ident, [])
        if not nonempty(piece.get("title")):
            problems.append(f"{label} needs a title.")
        brief = None
        step = piece.get("step")
        if not nonempty(step) or not step.isprintable() or Path(step).is_absolute():
            problems.append(f"{label} needs a step path relative to the plan file.")
        else:
            try:
                copy = (source.parent / step).resolve()
                if not copy.is_file():
                    raise ValueError("it must name a file")
                brief = copy.read_bytes().decode("utf-8")
                if not any(re.fullmatch(r" {0,3}##[ \t]+Right looks like(?:[ \t]+#+)?[ \t]*", line)
                           for line in headings(brief)):
                    problems.append(f"{label}'s step {step!r} needs a '## Right looks like' heading.")
                if "\0" in brief:
                    problems.append(f"{label}'s step {step!r} contains a null character.")
                if valid_id:
                    steps[ident] = brief
            except ERRORS as exc:
                problems.append(f"{label}'s step {step!r} could not be read: {exc}.")
        for key in ("allow", "context"):
            for value in items(piece.get(key), f"{label}'s {key} paths", key == "allow"):
                path = relative(value)
                if not path:
                    problems.append(f"{label}'s {key} path {value!r} must be inside the project.")
                elif base:
                    try:
                        entry = tree_path(root, entries, path)
                        if key == "context" and (entry is None or not entry[0].startswith("100")):
                            problems.append(f"{label}'s context file {value!r} was not found in the base.")
                    except ValueError as exc:
                        problems.append(f"{label}'s {key} path {value!r} {exc}.")
        texts(piece.get("checks"), f"{label}'s checks", True)
        for dep in items(piece.get("after"), f"{label}'s after"):
            if not word(dep, NAME):
                problems.append(f"{label} has an invalid after id {dep!r}.")
            else:
                dependencies.append((label, dep))
                if valid_id:
                    graph[ident].append(dep)
        if type(piece.get("tries")) is not int or piece["tries"] < 1:
            problems.append(f"{label} needs a positive whole number of tries.")
        if not positive(piece.get("minutes")):
            problems.append(f"{label} needs a usable positive number of minutes.")
        builders = workers(piece.get("builders"), f"{label}'s builders", brief)
        reviewers = workers(piece.get("reviewers"), f"{label}'s reviewers", brief)
        for builder in sorted(builders):
            if not reviewers - {builder}:
                problems.append(f"{label} has no reviewer from another provider for its {builder} builder.")

    for label, dep in dependencies:
        if dep not in graph:
            problems.append(f"{label} names unknown after piece {dep!r}.")
    # Visit each dependency chain iteratively, including when other fields are invalid.
    seen, visiting = set(), {}
    for ident in graph:
        if ident in seen:
            continue
        stack = [(ident, iter(graph[ident]))]
        visiting[ident] = 0
        while stack:
            current, remaining = stack[-1]
            dep = next(remaining, None)
            if dep is None:
                stack.pop()
                del visiting[current]
                seen.add(current)
            elif dep in visiting:
                cycle = [name for name, _ in stack[visiting[dep]:]] + [dep]
                problems.append("Circular after pieces: " + " → ".join(cycle) + ".")
            elif dep in graph and dep not in seen:
                visiting[dep] = len(stack)
                stack.append((dep, iter(graph[dep])))
    if problems:
        raise InvalidPlan("The plan has these problems:\n" + "\n".join(f"- {problem}" for problem in problems))
    return plan, original, steps, base, end


class Records:
    def __init__(self, project):
        self.root = Path(git_line(project, "rev-parse", "--show-toplevel")).resolve()
        common = Path(self.root, git_line(self.root, "rev-parse", "--git-common-dir")).resolve()
        self.directory = common / "kerd-runs"

    def path(self, ident, suffix=".json"):
        if not word(ident, NAME):
            raise ValueError("Use a run id made of letters, digits, hyphens or underscores.")
        return self.directory / (ident + suffix)

    def load(self, ident):
        try:
            record = json.loads(self.path(ident).read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise ValueError(f"No run {ident} in this project.") from None
        if not isinstance(record, dict) or record.get("id") != ident or record.get("version") != 1:
            raise ValueError(f"Run {ident} has an unreadable record.")
        return record

    def save(self, record):
        atomic(self.path(record["id"]), json.dumps(record, indent=2, allow_nan=False) + "\n")

    def create(self, validated, clock=now, runs=None):
        plan, original, steps, base, end = validated
        ident = uuid.uuid4().hex[:16]
        runs = runs or Path.home() / ".cache/kerd/runs"
        folder = runs.resolve() / ident
        record = {"version": 1, "id": ident, "plan": plan, "plan_text": original, "steps": steps,
                  "base": base, "end": end.isoformat(), "branch": f"kerd-run/{ident}",
                  "worktree": str(folder), "created": clock().isoformat(), "state": "starting",
                  "ready": False, "active": None, "job": None, "apply": None, "sleep": None,
                  "pieces": {p["id"]: {"state": "pending", "attempts": [], "feedback": []} for p in plan["pieces"]},
                  "providers": {}, "last_choice": {}, "events": [], "final_checks": [],
                  "finish_reason": None, "waiting": [], "free": []}
        self.save(record)
        return record

    @contextmanager
    def lock(self, ident=None):
        self.directory.mkdir(mode=0o700, exist_ok=True)
        path = self.path(ident, ".lock") if ident else self.directory / "runner.lock"
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ask.Busy("A plan runner is already running in this repository.") from None
            yield fd
        finally:
            # The detached runner can still hold the same open file description.
            os.close(fd)

    def running(self, ident):
        try:
            with self.lock(ident):
                return False
        except ask.Busy:
            return True

    @contextmanager
    def live(self, ident):
        """A process lock that does not pass to the runner's children."""
        fd = os.open(self.path(ident, ".live"), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            try:
                fcntl.lockf(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ask.Busy("The plan runner is alive.") from None
            yield
        finally:
            os.close(fd)

    def alive(self, ident):
        try:
            with self.live(ident):
                return False
        except ask.Busy:
            return True

    def stop_requests(self, ident):
        requests = {}
        for mode, suffix in (("now", ".stop-now"), ("after job", ".stop")):
            try:
                requests[mode] = self.path(ident, suffix).read_text(encoding="utf-8")
            except FileNotFoundError:
                pass
        return requests

    def write_report(self, ident):
        # Serialize snapshots with the final report, and only read the record after locking.
        fd = os.open(self.path(ident, ".report-lock"), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            output = report(self.load(ident))
            atomic(self.path(ident, ".md"), output)
            return output
        finally:
            os.close(fd)


def read_capacity():
    """The readers in capacity.py have deadlines of their own. Bound the whole read too."""
    script = Path(capacity.__file__).resolve()
    with subprocess.Popen([sys.executable, "-B", str(script), "--json"], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True) as proc:
        try:
            output, error = proc.communicate(timeout=READ_SECONDS)
        except subprocess.TimeoutExpired:
            proc.terminate()  # capacity's signal handler stops each reader's group
            try:
                proc.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
            raise RuntimeError("capacity did not answer in time") from None
    if proc.returncode:
        raise RuntimeError(error.decode(errors="replace").strip() or "capacity could not read usage")
    rows = json.loads(output)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("capacity did not return provider rows")
    return rows


def worker_transport(job):
    folder = Path(job["folder"])
    if not job.get("git_dir") or folder.resolve() != folder or not folder.is_dir():
        raise ValueError("The job's folder could not be verified.")
    actual = Path(git_line(folder, "rev-parse", "--absolute-git-dir")).resolve()
    if actual != Path(job["git_dir"]).resolve():
        raise ValueError("The job's Git directory has changed.")
    return ask.Bridge(folder)


def cancel_job(job):
    """Jobs has no cancel method. Use ask's public cancellation for the recorded job."""
    return worker_transport(job).cancel(job["id"])


def observed_model(job):
    if job.get("git_dir"):
        try:
            return worker_transport(job).status(job["id"]).get("model")
        except ERRORS:
            pass  # Some jobs have no native result or did not record an observed model.
    return None


def model_name(worker):
    return f"{worker['provider']} {worker['model']} ({worker['effort']})"


def check_result(result):
    command = result["command"]
    code = result.get("exit_code")
    outcome = "passed" if code == 0 else "timed out" if result.get("timed_out") else f"failed (exit {code})"
    return f"{command} — {outcome}"


def check_failure(result):
    return "\n".join([check_result(result), *result.get("last_lines", [])])


def verdict_lines(reply):
    lines = reply.rstrip().splitlines()
    if lines and re.fullmatch(r" {0,3}(?:`{3,}|~{3,})[ \t]*", lines[-1]):
        lines.pop()
    return lines


def verdict(reply):
    try:
        value = json.loads(verdict_lines(reply)[-1])
    except (ValueError, IndexError):
        return None
    if (isinstance(value, dict) and value.get("verdict") in ("pass", "changes", "question")
            and isinstance(value.get("findings"), list) and all(isinstance(f, str) for f in value["findings"])):
        return value
    return None


def questions(reply):
    return [line.removeprefix("QUESTION:").removeprefix(" ")
            for line in reply.splitlines() if line.startswith("QUESTION:")]


def reap_workers():
    """Jobs starts its background worker with a fork. Reap returned workers during long runs."""
    try:
        while os.waitpid(-1, os.WNOHANG)[0]:
            pass
    except ChildProcessError:
        pass


class Runner:
    def __init__(self, records, record, clock=now, pause=time.sleep, reader=read_capacity,
                 jobs=Jobs, cancel=cancel_job, check=None, locks=()):
        self.records, self.record = records, record
        self.clock, self.pause, self.reader = clock, pause, reader
        self.make_jobs, self.cancel = jobs, cancel
        self.run_check = check or self.check
        self.locks = locks
        self.folder = Path(record["worktree"])
        self.ref = "refs/heads/" + record["branch"]
        self.end = when(record["end"])
        self.plan = record["plan"]
        self.pieces = {piece["id"]: piece for piece in self.plan["pieces"]}
        kinds = record.get("waiting_kinds", {})
        self.wait_reasons = {item["piece"]: (kinds.get(item["piece"], ""), item["for"])
                             for item in record.get("waiting", [])}
        self.free_options = []
        self.sleep_event = None

    def save(self, **changes):
        self.record.update(changes)
        self.update_live()
        self.records.save(self.record)

    def event(self, kind, why, **details):
        event = {"time": self.clock().isoformat(), "kind": kind, "why": why,
                 "piece": self.record["active"], **details}
        self.record["events"].append(event)
        return event

    def git(self, *args, **options):
        return git(self.folder, *args, locks=self.locks, **options)

    def line(self, *args, **options):
        return os.fsdecode(self.git(*args, **options)).removesuffix("\n")

    def tip(self):
        if self.folder.resolve() != self.folder or self.line("rev-parse", "--show-toplevel") != str(self.folder):
            raise RuntimeError("The run's worktree no longer has its recorded location.")
        common = Path(self.folder, self.line("rev-parse", "--git-common-dir")).resolve()
        if common != self.records.directory.parent or self.line("symbolic-ref", "HEAD") != self.ref:
            raise RuntimeError("The run's worktree no longer belongs to its recorded repository and branch.")
        return self.line("rev-parse", "HEAD")

    def prepare(self):
        if not self.record["ready"]:
            self.event("worktree", f"Prepare {self.record['branch']} at {self.record['base']}.")
            self.save(state="starting")
            self.folder.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not os.path.lexists(self.folder):
                root, base = self.records.root, self.record["base"]
                branch = self.record["branch"]
                existing = git_line(root, "branch", "--list", branch, "--format=%(objectname)")
                if existing and existing != base:
                    raise RuntimeError("The run's branch exists at a different commit.")
                args = [str(self.folder), branch] if existing else ["-b", branch, str(self.folder), base]
                git(root, "worktree", "add", "--quiet", *args, locks=self.locks)
            if self.tip() != self.record["base"] or self.dirty():
                raise RuntimeError("The run's new worktree is incomplete or has changed.")
            self.save(ready=True)
        self.tip()
        self.jobs = self.make_jobs(self.folder)

    def current(self):
        return self.record["pieces"][self.record["active"]]

    def attempt(self):
        return self.current()["attempts"][-1]

    def park(self, reason, asked=()):
        state = self.current()
        state.update(state="parked", reason=reason, questions=list(asked), finished=self.clock().isoformat())
        self.event("parked", reason)
        self.save(active=None, job=None, sleep=None, collecting=None, accepting=None)

    def failed_try(self, reason):
        state = self.current()
        limit = self.pieces[self.record["active"]]["tries"]
        attempt = self.attempt()
        attempt.update(finished=self.clock().isoformat(), failure=reason)
        attempt.pop("patch", None)
        state["feedback"].append(reason)
        if tries_used(state) >= limit:
            self.park(f"Out of tries. {reason}")
        else:
            state["state"] = "pending"
            self.event("retry", reason)
            self.save(job=None, sleep=None, collecting=None, accepting=None)

    def finished(self, reason):
        if self.record["finish_reason"] is None:
            self.event("finishing", reason)
            self.save(finish_reason=reason, state="finishing", active=None, sleep=None)
        for command in self.plan["final_checks"][len(self.record["final_checks"]):]:
            self.tip()
            self.save(checking=command)
            result = self.run_check(command, self.folder)
            self.record["final_checks"].append(result)
            self.save(checking=None)
        self.records.write_report(self.record["id"])
        self.save(state="finished", finished=self.clock().isoformat())

    def check(self, command, folder):
        if not self.locks:
            return self.jobs.check(command, folder)
        # If the runner dies mid-check, retain the locks until the bounded check exits.
        # This keeps a resumed runner from rolling a patch back while its check can still write.
        code = ("import json, sys; sys.path.insert(0, sys.argv[1]); from jobs import Jobs; "
                "print(json.dumps(Jobs(sys.argv[2]).check(sys.argv[3], sys.argv[2])))")
        output = subprocess.check_output([sys.executable, "-I", "-B", "-c", code,
                                          str(Path(__file__).resolve().parent), str(folder), command],
                                         pass_fds=self.locks)
        return json.loads(output)

    def stop_mode(self):
        old = self.record.get("stop_seen", {})
        requests = self.records.stop_requests(self.record["id"])
        return next((mode for mode, token in requests.items() if old.get(mode) != token), None)

    def pause_run(self, reason="Stop requested."):
        self.event("stopped", reason)
        self.save(state="stopped", active=None, sleep=None, stop_reason=reason,
                  stop_seen=self.records.stop_requests(self.record["id"]))
        self.records.write_report(self.record["id"])

    def wait(self, until):
        # Sleep is recorded at its full duration. Short waits keep stop responsive.
        while not self.stop_mode() and (left := (until - self.clock()).total_seconds()) > 0:
            self.pause(min(POLL_SECONDS, left))

    def provider_blocks(self, provider, checked):
        blockers = []
        cooldown = when(self.record["providers"].get(provider, {}).get("until"))
        if cooldown and cooldown > checked:
            blockers.append(("Two jobs failed in a row. Cooling down for 30 minutes", cooldown))
        practice = self.plan.get("practice_limits", {}).get(provider)
        if practice:
            seconds = practice["minutes"] * 60
            cancelled = {event["job"] for event in self.record["events"] if event["kind"] == "cancelled"}
            begins = [when(event["time"]) for event in self.record["events"]
                      if event["kind"] == "begin" and event["provider"] == provider and event["job"] not in cancelled
                      and (checked - when(event["time"])).total_seconds() < seconds]
            if len(begins) >= practice["jobs"]:
                began = sorted(begins)[-practice["jobs"]]
                reset = began + timedelta(seconds=seconds) if seconds <= (self.end - began).total_seconds() else None
                blockers.append((f"practice limit of {practice['jobs']} jobs in {practice['minutes']:g} minutes", reset))
        return blockers

    def room(self, worker, piece, rows, checked):
        """Return rank, reason, next possible opening, and whether that opening is a known reset."""
        provider = worker["provider"]
        blocked = approval_error(worker, self.record["steps"][piece["id"]])
        if blocked:
            return None, blocked, None, False
        row = rows.get(provider, {})
        verdict_now = row.get("now", "unknown")
        rank = RANK.get(verdict_now)
        reason = verdict_now + (f", {row['why']}" if row.get("why") else "")
        resets = [when(row.get(key)) for key in ("short_resets", "week_resets")]
        resets = [reset for reset in resets if reset and reset > checked]
        blockers = self.provider_blocks(provider, checked)
        unknown = verdict_now == "unknown"
        if unknown:
            blockers.append((reason + ". Read again in 10 minutes", checked + timedelta(seconds=WAKE_SECONDS)))
        elif rank is None:
            blockers.append((reason, min(resets, default=None)))
        elif verdict_now == "small only" and piece["minutes"] > SMALL_MINUTES:
            blockers.append((f"{reason}. This job is longer than {SMALL_MINUTES} minutes",
                             when(row.get("short_resets"))))

        model = worker["model"].lower().removeprefix("claude-")
        for limit in row.get("models", []):
            name = limit["name"].lower().replace(" ", "-")
            if (model == name or model.startswith(name + "-")) and limit["left"] < capacity.GONE:
                blockers.append((f"{limit['name']}'s model limit is nearly gone", when(limit["resets"])))

        if blockers:
            notes, wakes = zip(*blockers)
            wake = max(wakes) if all(at and at > checked for at in wakes) else None
            return None, ". ".join(notes), wake, bool(wake and not unknown)
        return rank, reason, None, False

    def capacity_rows(self):
        self.free_options = []
        self.save(reading_capacity=True)
        began = self.clock()
        try:
            rows = {row["provider"]: row for row in self.reader()}
        except ERRORS as exc:
            rows = {}
            self.event("capacity", f"Capacity could not be read: {exc}")
        checked = self.clock()
        if checked - began > timedelta(minutes=5):
            rows = {}
            self.event("capacity", "The reading was over five minutes old.")
        streaks = self.record.setdefault("bad_readings", {})
        for provider in capacity.PROVIDERS:
            if rows.get(provider, {}).get("now", "unknown") == "unknown":
                streaks[provider] = streaks.get(provider, 0) + 1
            else:
                streaks[provider] = 0
        return began, checked, rows

    def choose(self, piece, role, rows, checked):
        eligible, waiting, reasons = [], [], []
        state = self.record["pieces"][piece["id"]]
        attempt = state["attempts"][-1] if role == "reviewer" else None
        duration = timedelta(minutes=piece["minutes"])
        latest = self.end - duration * (2 if role == "builder" else 1)
        for worker in piece[role + "s"]:
            provider = worker["provider"]
            if attempt and provider == attempt["builder"]["provider"]:
                reasons.append(f"{model_name(worker)} would review its own provider's build")
                continue
            rank, why, wake, _ = self.room(worker, piece, rows, checked)
            review_later = False
            if role == "builder":
                reviews = [(other, self.room(other, piece, rows, checked)) for other in piece["reviewers"]
                           if other["provider"] != provider
                           and not approval_error(other, self.record["steps"][piece["id"]])]
                available = [other for other, (level, _, _, _) in reviews if level is not None]
                known = [(at, other) for other, (_, _, at, reset) in reviews
                         if reset and at <= self.end - duration]
                if available:
                    why += f". {model_name(available[0])} can review independently"
                elif known:
                    at, other = min(known, key=lambda option: option[0])
                    why += f". {model_name(other)} can review independently after its reset at {local(at.isoformat())}"
                    review_later = True
                else:
                    # A fresh reading may let a build start, so it must leave both job slots.
                    future = min((at for _, (_, _, at, _) in reviews if at and at <= latest), default=None)
                    detail = ", ".join(f"{model_name(other)} ({reason})" for other, (_, reason, _, _) in reviews)
                    held = rows.get(provider, {}).get("week_left", 100)
                    if held is not None and held < 20:
                        why += ". Below 20% of the week"
                    why += f". There is no independent reviewer with room or a reset in time ({detail})"
                    wake = future if rank is not None else max(wake, future) if wake and future else None
                    rank = None
            if rank is not None:
                eligible.append((rank, review_later, worker, why))
            else:
                reason = f"{model_name(worker)} — {why}"
                reasons.append(reason)
                if wake and wake <= latest:
                    waiting.append((wake, reason))
        if eligible:
            priority, later, worker, why = min(eligible, key=lambda choice: choice[:2])
            for rank, review_later, other, reason in eligible:
                if other != worker and (rank, review_later) != (priority, later):
                    reasons.append(f"{model_name(other)} — {reason}")
            fit = f"Listed as {role} for {piece['title']}. Capacity says {why}."
            return worker, fit + (" " + ". ".join(reasons) + "." if reasons else ""), waiting
        return None, ". ".join(reasons), waiting

    def find_job(self, job):
        """Match the public Jobs list by the unique launch name saved before start."""
        matches = [row["id"] for row in self.jobs.list() if row.get("name") == job["name"]
                   or row["id"].startswith(job["name"] + "-")]
        if len(matches) != 1:
            raise ValueError(f"Could not identify exactly one Jobs record for {job['name']}.")
        job["id"] = matches[0]
        self.begun(job)

    def begun(self, job):
        self.event("begin", job["why"], provider=job["worker"]["provider"], job=job["id"],
                   model=job["worker"]["model"], time=job["started"])
        self.save()

    def prompt(self, piece, role):
        step = self.record["steps"][piece["id"]]
        decision = ("For a decision the step does not settle, put your exact question on a line beginning "
                    "QUESTION: and stop this piece. The runner runs the agreed checks. "
                    "Never dispatch agents, install, push, merge or change branches.")
        if role == "builder":
            feedback = self.current()["feedback"]
            prior = "\n\nWhat happened on prior tries\n" + "\n\n".join(feedback) if feedback else ""
            return f"{step}{prior}\n\n{decision}"
        attempt = self.attempt()
        patch = base64.b64decode(attempt["patch"]).decode("utf-8", errors="backslashreplace")
        checks = "\n\n".join(check_failure(result) for result in attempt["checks"])
        base = attempt["base"]
        build_base = attempt.get("build_base", base)
        if build_base != base:
            checks = f"These results are from the original build at {build_base}.\n{checks}"
        return (f"{step}\n\n{decision}\n"
                'Review the patch independently. End with one JSON line with "verdict" set to "pass", '
                '"changes" or "question", and "findings" set to a list of strings. '
                "Use no code fence. For a question verdict, put the exact question in findings.\n\n"
                f"Build check results\n{checks}\n\nPatch\n{patch}\nRun tip for this review is {base}.")

    def launch(self, piece, role, worker, why, began):
        if self.stop_mode() or not self.fits(piece, role) or self.clock() - began > timedelta(minutes=5):
            return
        tip = self.tip()
        if self.dirty():
            self.pause_run("The run worktree is not clean. Restore it before resuming.")
            return
        if role == "reviewer" and not self.rebase_review(tip):
            return
        prompt = self.prompt(piece, role)
        if self.stop_mode() or not self.fits(piece, role) or self.clock() - began > timedelta(minutes=5):
            return

        initial = piece[role + "s"][0]
        previous = self.record["last_choice"].get(role, initial)
        if previous != worker:
            self.event("switch", why, role=role, previous=previous, worker=worker)
        self.record["last_choice"][role] = worker
        self.event("choice", why, role=role, worker=worker)
        started = self.clock().isoformat()
        state = self.current()
        if role == "builder":
            state["attempts"].append({"builder": worker, "started": started, "base": tip, "reviews": []})
            state.setdefault("started", started)
        name = f"plan-{self.record['id']}-{uuid.uuid4().hex[:20]}"
        job = {"name": name, "id": None, "role": role, "worker": worker, "why": why, "started": started}
        self.free_options = []
        self.save(job=job, sleep=None)
        if self.stop_mode() or not self.fits(piece, role) or self.clock() - began > timedelta(minutes=5):
            if role == "builder":
                state["attempts"].pop()
                if not state["attempts"]:
                    state.pop("started")
            self.event("job withheld", "The stop, end time or reading age prevented this launch.")
            self.save(job=None)
            return
        options = {"context": [relative(p) for p in piece["context"]], "timeout": piece["minutes"]}
        if role == "builder":
            options.update(write=True, base=tip, allow=piece["allow"], checks=piece["checks"])
        try:
            result = self.jobs.start(name, **worker, role=role, prompt=prompt, why=why, **options)
        except ERRORS as exc:
            job["launch_error"] = str(exc)
            self.event("job launch", f"Jobs could not confirm the launch: {exc}")
            self.save()
        else:
            job["id"] = result["id"]
            self.begun(job)

    def provider_result(self, provider, failed):
        streak = self.record["providers"].setdefault(provider, {})
        streak["failures"] = streak.get("failures", 0) + 1 if failed else 0
        if streak["failures"] >= 2:
            streak["until"] = (self.clock() + timedelta(minutes=30)).isoformat()
            self.event("cooldown", f"{provider} had two jobs fail in a row and will wait for 30 minutes.",
                       provider=provider, until=streak["until"])
        else:
            streak.pop("until", None)

    def follow(self):
        job = self.record["job"]
        try:
            if not job["id"]:
                self.find_job(job)
            self.save()
            result = self.jobs.status(job["id"])
            if result["state"] in RUNNING:
                self.follow_running(job, result)
                return
            if result["state"] == "returned":
                self.save(collecting=job["id"])
                result = self.jobs.collect(job["id"])
            if result["state"] == "uncertain" and result.get("stopped") == "collecting":
                if not job.get("retried_collection"):
                    job["retried_collection"] = True
                    self.event("collect retry", "Retry the interrupted collection.", job=job["id"])
                    self.save(collecting=job["id"])
                    result = self.jobs.collect(job["id"])
            self.save(collecting=None, job_result=result)
        except ERRORS as exc:
            launch = f" Launch failed: {job['launch_error']}" if job.get("launch_error") else ""
            self.park(f"Job {job['id'] or job['name']} is uncertain.{launch} {exc}")
            return

    def follow_running(self, job, result):
        at_end = self.clock() >= self.end
        if (self.stop_mode() == "now" or at_end) and not job.get("cancel_sent"):
            reason = "The end time arrived." if at_end else "An immediate stop was requested."
            job["cancel_requested"] = True
            self.event("cancelling", reason, job=job["id"])
            self.save()
            try:
                self.cancel(result)
            except ERRORS as exc:
                # Wait for the original bounded job if the cancellation could not be confirmed.
                self.event("cancellation", f"Cancellation could not be confirmed: {exc}", job=job["id"])
            job["cancel_sent"] = True
            self.save()
        self.pause(POLL_SECONDS)

    def use_result(self):
        job, result = self.record["job"], self.record["job_result"]
        reply = result.get("reply") or ""
        role, state = job["role"], result["state"]
        if (job.get("cancel_requested") or job.get("cancelled")) and result.get("worker_status") == "cancelled":
            if role == "builder":
                current = self.current()
                current["attempts"].pop()
                if not current["attempts"]:
                    current.pop("started", None)
            self.event("cancelled", "The runner cancelled this job.", job=job["id"])
            self.save(job=None, job_result=None, collecting=None, active=None)
            return
        attempt = self.attempt()
        attempt_field = {"job": job["id"], "returned": self.clock().isoformat(), "state": state,
                         "observed_model": observed_model(result)}
        if role == "reviewer":
            answer = verdict(reply) if state == "passed" else None
            attempt["reviews"].append({**attempt_field, "worker": job["worker"], "started": job["started"],
                                       "reply": reply, "verdict": answer})
        else:
            attempt.update(attempt_field)
        self.event("result", f"The {role} job returned {state.replace('_', ' ')}.",
                   job=job["id"], provider=job["worker"]["provider"])
        self.record.update(job_result=None, collecting=None)
        failed = state != "passed" or (role == "builder" and not result.get("changed"))
        self.provider_result(job["worker"]["provider"], failed)
        if state == "uncertain":
            details = [message for message in (result.get("detail"), job.get("launch_error")) if message]
            reason = " ".join([f"Job {job['id']} is uncertain.", *details])
            self.park(reason, questions(reply))
        elif (asked := questions(reply)):
            self.park(f"The {role} asked a question.", asked)
        elif role == "reviewer":
            self.review_result(answer, result)
        elif failed:
            trouble = [f"{path!r}: {why}" for path, why in (result.get("out_of_bounds") or {}).items()]
            trouble += [check_failure(check) for check in result.get("check_results") or []
                        if check["exit_code"] != 0]
            reason = result.get("detail") or (
                "The builder changed nothing." if state == "passed" else f"The build job returned {state}.")
            self.failed_try("\n".join([reason, *trouble]))
        else:
            self.build_result(result)

    def build_result(self, result):
        if not result.get("patch"):
            self.park("Jobs reported changes but supplied no patch.")
            return
        try:
            with open(result["patch"], "rb") as stream:
                patch = stream.read(PATCH_BYTES + 1)
        except OSError as exc:
            self.park(f"The build patch could not be read: {exc}")
            return
        if len(patch) > PATCH_BYTES:
            self.park("The build patch is over 200 KB.")
        elif not patch:
            self.failed_try("The build patch was empty.")
        else:
            checks = result.get("check_results") or []
            expected = [command.strip() for command in self.pieces[self.record["active"]]["checks"]]
            if [check["command"] for check in checks] != expected or any(check["exit_code"] != 0 for check in checks):
                self.park("Jobs passed the build without a passing result for every agreed check.")
                return
            self.attempt().update(patch=base64.b64encode(patch).decode("ascii"), checks=checks,
                                  paths=result["changed"])
            self.current()["state"] = "review"
            self.save(job=None)

    def review_result(self, answer, result):
        if result.get("changed"):
            answer = None
            self.attempt()["reviews"][-1]["verdict"] = None
            self.event("review", "The run worktree changed during the read-only review.")
        if answer is None:
            reason = "The reviewer returned no readable verdict."
            if result.get("detail"):
                reason += " " + result["detail"]
            if len(self.attempt()["reviews"]) >= 2:
                self.park(reason + " The second review also had no usable verdict.")
            else:
                self.event("review retry", reason)
                self.save(job=None)
        elif answer["verdict"] == "question":
            self.park("The reviewer asked a question.", answer["findings"])
        elif answer["verdict"] == "changes":
            self.failed_try("\n".join(["The reviewer requested changes.", *answer["findings"]]))
        else:
            self.current()["state"] = "accept"
            self.save(job=None)

    def fits(self, piece, role):
        slots = 2 if role == "builder" else 1
        return slots * piece["minutes"] * 60 <= (self.end - self.clock()).total_seconds()

    def dirty(self):
        return bool(self.git("status", "--porcelain", "-z", "--untracked-files=all"))

    def rebase_review(self, tip):
        attempt = self.attempt()
        if tip == attempt["base"]:
            return True
        patch = base64.b64decode(attempt["patch"])
        try:
            tree = self.patch_tree(tip, patch)
            changed = paths(self.git("diff-tree", "-r", "--name-only", "--no-renames", "-z", tip, tree))
            if not changed or set(changed) != set(attempt["paths"]):
                raise ValueError("The patch no longer makes the same path changes.")
            patch = self.git("diff", "--binary", "--full-index", "--no-renames", "--no-ext-diff",
                             "--no-textconv", tip, tree)
        except ERRORS as exc:
            reason = f"The patch no longer applies to the new run tip {tip}. {exc}"
            attempt.update(finished=self.clock().isoformat(), failure=reason, uncharged=True)
            attempt.pop("patch")
            self.current()["feedback"].append(reason)
            self.current()["state"] = "pending"
            self.event("rebuild", reason)
            self.save(active=None)
            return False
        if len(patch) > PATCH_BYTES:
            self.park("The patch on the new tip is over 200 KB.")
            return False
        attempt.setdefault("build_base", attempt["base"])
        attempt.update(base=tip, patch=base64.b64encode(patch).decode("ascii"))
        self.event("rebase", f"The patch applies cleanly to the new run tip {tip}.")
        self.save()
        return True

    def patch_tree(self, base, patch):
        # Find the exact index tree the reviewer saw without changing the worktree.
        with tempfile.TemporaryDirectory(dir=self.records.directory, prefix=".patch-") as folder:
            env = {**os.environ, "GIT_INDEX_FILE": str(Path(folder) / "index")}
            self.git("read-tree", base, env=env)
            self.git("apply", "--cached", "--binary", "--whitespace=nowarn", data=patch, env=env)
            return self.line("write-tree", env=env)

    def accept(self, piece):
        attempt = self.attempt()
        base = attempt["base"]
        if self.tip() != base:
            self.failed_try("The run branch moved since the build began.")
            return
        if self.dirty():
            self.failed_try("The run worktree already has tracked changes, so the patch was left alone.")
            return
        patch = base64.b64decode(attempt["patch"])
        self.save(accepting="checking the patch")
        try:
            tree = self.patch_tree(base, patch)
            changed = paths(self.git("diff-tree", "-r", "--name-only", "--no-renames", "-z", base, tree))
            if not changed or set(changed) != set(attempt["paths"]):
                raise ValueError("The reviewed patch does not match the changed paths recorded by Jobs.")
            self.git("apply", "--check", "--index", "--binary", "--whitespace=nowarn", data=patch)
        except ERRORS as exc:
            self.failed_try(f"The reviewed patch could not be applied. {exc}")
            return
        transaction = {"base": base, "tree": tree, "paths": changed, "commit": None, "failure": None,
                       "before_untracked": paths(self.git("ls-files", "--others", "-z"))}
        self.event("apply", "Apply the independently reviewed patch.")
        self.save(apply=transaction, accepting="applying the patch")
        try:
            self.git("apply", "--index", "--binary", "--whitespace=nowarn", data=patch)
            results = []
            attempt["acceptance_checks"] = results
            for command in piece["checks"]:
                self.save(accepting=f"checking {command}")
                results.append(self.run_check(command.strip(), self.folder))
                self.save()
            failures = [check_failure(result) for result in results if result["exit_code"] != 0]
            if failures:
                raise ValueError("\n".join(failures))
            if self.tip() != base:
                raise ValueError("The run branch moved since the build began.")
            if self.line("write-tree") != tree or self.git("diff", "--name-only", "-z"):
                raise ValueError("The checks left tracked changes other than the reviewed patch.")
            # Create the object, then save its identity *before* moving the branch.
            # update-ref compares the old tip even if another process moves it here.
            identity_env = {name: value for name, value in os.environ.items() if not name.startswith(
                ("GIT_AUTHOR_", "GIT_COMMITTER_"))}
            message = "Complete plan piece " + piece["id"] + "\n"
            self.save(accepting="preparing the commit")
            transaction["commit"] = self.line("commit-tree", tree, "-p", base, "--no-gpg-sign",
                                               data=message.encode(), env=identity_env)
            self.save(accepting="committing the patch")
            self.git("update-ref", "-m", message.strip(), self.ref, transaction["commit"], base)
        except ERRORS as exc:
            transaction["failure"] = f"Acceptance failed. {exc}"
            self.save(accepting="undoing the patch")
            self.recover_apply()
        else:
            self.accepted(transaction["commit"])

    def accepted(self, commit):
        finished = self.clock().isoformat()
        attempt = self.attempt()
        attempt.pop("patch", None)
        attempt.update(commit=commit, finished=finished)
        self.current().update(state="done", commit=commit, finished=finished)
        self.event("accepted", f"The reviewed patch passed the run checks and was committed as {commit}.",
                   commit=commit)
        self.save(active=None, apply=None, accepting=None, sleep=None)

    def recover_apply(self):
        tx = self.record["apply"]
        tip = self.tip()  # Never undo across a replacement worktree or another branch.
        commit = tx["commit"]
        if commit and self.committed(tip, commit):
            self.accepted(commit)
            return
        self.event("undo", "Undo the unfinished patch application.")
        self.save(accepting="undoing the patch")
        git_dir = Path(self.line("rev-parse", "--absolute-git-dir")).resolve()
        if git_dir.parent != self.records.directory.parent / "worktrees":
            raise RuntimeError("The run does not have its own worktree index.")
        (git_dir / "index.lock").unlink(missing_ok=True)
        before = set(tx.get("before_untracked", []))
        opaque = tuple(name for name in before if name.endswith("/"))

        def remove_new_files():
            for name in paths(self.git("ls-files", "--others", "--exclude-standard", "-z")):
                if name in before or name.startswith(opaque) or (
                        name.endswith("/") and any(old.startswith(name) for old in before)):
                    continue
                path = self.folder / name.rstrip("/")
                if not path.parent.resolve().is_relative_to(self.folder) or path == self.folder:
                    raise RuntimeError(f"Cannot safely remove new worktree path {name!r}.")
                if path.is_dir() and not path.is_symlink():
                    # Git reports an untracked nested repository as a directory.
                    shutil.rmtree(path)
                else:
                    path.unlink(missing_ok=True)
                parent = path.parent
                while parent != self.folder:
                    try:
                        parent.rmdir()
                    except OSError:
                        break
                    parent = parent.parent

        # Use the restored ignore rules for cleanup. If a generated file obstructs
        # restoration, clear the new unignored paths and try the restore again.
        if self.git("ls-files", "-z") or self.git("ls-tree", "-r", "--name-only", "-z", tip):
            restore = ("restore", "--staged", "--worktree", f"--source={tip}", "--", ":/")
            try:
                self.git(*restore)
            except RuntimeError:
                remove_new_files()
                self.git(*restore)
        remove_new_files()
        self.record.update(apply=None, accepting=None)
        if tx["failure"] or tip != tx["base"]:
            self.failed_try(tx["failure"] or "The run branch moved since the build began.")
        else:
            self.save()

    def committed(self, tip, commit):
        if tip == commit:
            return True
        try:
            return self.line("merge-base", tip, commit) == commit
        except RuntimeError:
            return False

    def update_live(self):
        record = self.record
        if record["state"] != "running":
            record.update(waiting=[], waiting_kinds={}, free=[])
            return
        previous = {item["piece"]: item for item in record.get("waiting", [])}
        kinds = record.get("waiting_kinds", {})
        waiting, current_kinds = [], {}
        for ident, piece in self.pieces.items():
            state = record["pieces"][ident]["state"]
            if state in ("done", "parked", "accept") or (record["job"] and ident == record["active"]):
                self.wait_reasons.pop(ident, None)
                continue
            blockers = [self.pieces[dep]["title"] for dep in piece["after"]
                        if record["pieces"][dep]["state"] != "done"]
            if blockers:
                kind, reason = "dependency", "after " + ", ".join(blockers)
            else:
                role = "reviewer" if state == "review" else "builder"
                kind, reason = self.wait_reasons.get(ident, ("", ""))
                if not kind.startswith(role):
                    kind, reason = role + " turn", f"a {role} slot"
            since = previous[ident]["since"] if ident in previous and kinds.get(ident) == kind else self.clock().isoformat()
            waiting.append({"piece": ident, "title": piece["title"], "for": reason, "since": since})
            current_kinds[ident] = kind
        record.update(waiting=waiting, waiting_kinds=current_kinds,
                      free=[] if record["job"] else self.free_options)

    def candidates(self):
        states = self.record["pieces"]
        for state, role in (("review", "reviewer"), ("pending", "builder")):
            for ident, piece in self.pieces.items():
                if states[ident]["state"] == state and all(states[dep]["state"] == "done" for dep in piece["after"]):
                    yield piece, role

    def schedule(self, candidates):
        began, checked, rows = self.capacity_rows()
        chosen, waits, reasons = None, [], []
        for piece, role in candidates:
            ident = piece["id"]
            if not self.fits(piece, role):
                self.wait_reasons[ident] = (role + " time", "too little time before the end")
                reasons.append(f"{piece['title']} has too little time before the end.")
                continue
            worker, why, future = self.choose(piece, role, rows, checked)
            if worker:
                self.wait_reasons[ident] = (role + " turn", f"a runner slot for {role} {model_name(worker)}")
            else:
                self.wait_reasons[ident] = (role + " capacity", why)
            if worker and chosen is None:
                chosen = piece, role, worker, why, began
            waits.extend(future)
            if not worker:
                reasons.append(f"{piece['title']} needs a suitable {role}. {why}")
                self.note_bad_readings(piece, role)
        if chosen:
            piece, role, worker, _, _ = chosen
            free_reason = f"The next slot is for {model_name(worker)} to work on {piece['title']} as {role}."
        else:
            free_reason = "No piece can use this provider right now. " + " ".join(reasons)
        self.free_options = [{"provider": provider, "why": free_reason}
                             for provider, row in rows.items()
                             if row.get("now") in RANK and not self.provider_blocks(provider, checked)]
        self.save(reading_capacity=False)
        return chosen, waits, reasons

    def note_bad_readings(self, piece, role):
        ident = piece["id"]
        brief = self.record["steps"][ident]
        state = self.record["pieces"][ident]
        excluded = state["attempts"][-1]["builder"]["provider"] if role == "reviewer" else None
        workers = piece[role + "s"] + (piece["reviewers"] if role == "builder" else [])
        providers = {worker["provider"] for worker in workers
                     if worker["provider"] != excluded and not approval_error(worker, brief)}
        streaks = self.record["bad_readings"]
        already = self.record.setdefault("reported_bad_readings", {})
        bad = providers and all(streaks.get(provider, 0) >= 6 for provider in providers)
        if bad and not already.get(ident):
            self.event("capacity", f"Six or more bad readings in a row for all providers needed by {piece['title']}. "
                       "Read again in 10 minutes while the work still fits.", piece=ident)
        already[ident] = bool(bad)

    def run(self):
        self.prepare()
        if self.record["apply"]:
            self.recover_apply()
        if self.record["finish_reason"] is not None:
            self.finished(self.record["finish_reason"])
            return

        self.save(state="running", stop_reason=None, sleep=None)
        while True:
            if self.locks:
                reap_workers()
            if self.record.get("job_result") is not None:
                self.use_result()
                continue
            if self.record["job"]:
                self.follow()
                continue
            accepted = next((ident for ident in self.pieces if self.record["pieces"][ident]["state"] == "accept"), None)
            if accepted:
                self.save(active=accepted)
                self.accept(self.pieces[accepted])
                continue
            if self.stop_mode():
                self.pause_run()
                return
            if self.clock() >= self.end:
                self.finished("The end time arrived.")
                return

            candidates = list(self.candidates())
            self.save(active=None)
            if not candidates:
                self.finished("No further piece can start.")
                return
            if not any(self.fits(piece, role) for piece, role in candidates):
                self.finished("There is too little time before the end for any remaining job.")
                return
            chosen, waiting, reasons = self.schedule(candidates)
            if self.stop_mode() or self.clock() >= self.end:
                continue
            if chosen:
                self.sleep_event = None
                self.save(active=chosen[0]["id"])
                self.launch(*chosen)
                if self.record["state"] == "stopped":
                    return
            elif waiting:
                wake = min(at for at, _ in waiting)
                until = min(wake, self.clock() + timedelta(seconds=WAKE_SECONDS))
                suitable = list(dict.fromkeys(reason for _, reason in sorted(waiting)))
                why = " ".join(reasons)
                if self.sleep_event is None or self.sleep_event["expected_reset"] != wake.isoformat():
                    self.sleep_event = self.event("sleep", why, until=until.isoformat(), expected_reset=wake.isoformat(),
                                                  waiting_for=suitable, wakeups=[])
                self.sleep_event["until"] = until.isoformat()
                self.sleep_event["wakeups"].append(until.isoformat())
                self.save(sleep={"until": until.isoformat(), "why": why, "waiting_for": suitable})
                self.wait(until)
                self.save(sleep=None)
            else:
                self.finished("No remaining job can start before the end. " + " ".join(reasons))
                return


def tries_used(state):
    return sum(not attempt.get("uncharged") for attempt in state["attempts"])


def details(record, group):
    result = []
    states = record["pieces"]
    for piece in record["plan"]["pieces"]:
        ident = piece["id"]
        state = states[ident]
        label = state["state"]
        if group in ("done", "parked") and label == group:
            result.append(piece["title"])
        elif group == "not started" and label == "pending" and not state["attempts"]:
            result.append(piece["title"])
        elif group == "unfinished" and label not in ("done", "parked") and state["attempts"]:
            result.append(piece["title"])
        elif group == "waiting" and label not in ("done", "parked"):
            deps = [p["title"] for p in record["plan"]["pieces"] if p["id"] in piece["after"]
                    and states[p["id"]]["state"] != "done"]
            result.append(piece["title"] + (" (after " + ", ".join(deps) + ")" if deps else ""))
    return result


def status(records, record):
    ident, state = record["id"], record["state"]
    if state not in ("finished", "stopped"):
        live = records.running(ident)
        if live and record.get("owner"):
            live = records.alive(ident)
        if not live:
            state = "stopped unexpectedly"
    lines = [f"{record['plan']['title']} ({ident}) — {state}."]
    active, job = record["active"], record["job"]
    if active and state in ("running", "starting"):
        title = next(piece["title"] for piece in record["plan"]["pieces"] if piece["id"] == active)
        if job:
            lines.append(f"{title} — {job['role']} {model_name(job['worker'])}. {job['why']}")
        else:
            action = record.get("accepting") or {"review": "waiting for review", "accept": "ready to accept"}.get(
                record["pieces"][active]["state"], "waiting for a builder")
            lines.append(f"{title} — {action}.")
    if record["sleep"] and state == "running":
        wait = record["sleep"]
        lines.append(f"Sleeping until {local(wait['until'])}. " + ". ".join(wait["waiting_for"]) + ".")
    for group in ("done", "parked"):
        lines.append(f"{group.capitalize()} — " + (", ".join(details(record, group)) or "none") + ".")
    if state == "running":
        for item in record.get("waiting", []):
            lines.append(f"{item['title']} waits for {item['for']} since {local(item['since'])}.")
    else:
        unfinished = details(record, "waiting")
        if unfinished:
            lines.append("Unfinished — " + ", ".join(unfinished) + ".")
    for item in record.get("free", []):
        if state == "running" and not job:
            lines.append(f"{item['provider']} has room. {item['why']}")
    lines.append(f"Ends {local(record['end'])}.")
    if record.get("stop_reason") and state == "stopped":
        lines.append(record["stop_reason"])
    if record.get("finish_reason"):
        lines.append(record["finish_reason"])
    if record["final_checks"]:
        lines.append("Final checks")
        lines.extend(f"  {check_result(check)}" for check in record["final_checks"])
    return "\n".join(lines)


def report(record):
    lines = [f"# {record['plan']['title']}", ""]
    for group in ("done", "parked", "not started", "unfinished"):
        titles = details(record, group)
        if group != "unfinished" or titles:
            lines += [f"## {group.capitalize()}", "", *[f"- {title}" for title in titles or ["None"]], ""]
    lines += ["## Questions waiting", ""]

    def quote(value):
        lines.extend(["", *("    " + line for line in value.split("\n")), ""])

    asked = False
    for piece in record["plan"]["pieces"]:
        state = record["pieces"][piece["id"]]
        if state.get("questions"):
            asked = True
            lines.append(f"**{piece['title']}**")
            for question in state["questions"]:
                quote(question)
    if not asked:
        lines += ["None", ""]
    lines += ["## Pieces", ""]
    for piece in record["plan"]["pieces"]:
        state = record["pieces"][piece["id"]]
        lines += [f"### {piece['title']}", "",
                  f"- Tries used — {tries_used(state)} of {piece['tries']}."]
        if state.get("started"):
            lines.append(f"- Time — {local(state['started'])} to {local(state.get('finished'))}.")
        if state.get("commit"):
            lines.append(f"- Commit — `{state['commit']}`.")
        if state.get("reason"):
            lines += ["- Parked", ""]
            quote(state["reason"])
        for number, attempt in enumerate(state["attempts"], 1):
            lines.append(f"- Try {number} built by {model_name(attempt['builder'])} at {local(attempt['started'])}.")
            if attempt.get("observed_model"):
                lines.append(f"  The worker reported model `{attempt['observed_model']}`.")
            for review in attempt["reviews"]:
                answer = review["verdict"]["verdict"] if review["verdict"] else "no usable verdict"
                lines.append(f"- Reviewed by {model_name(review['worker'])} at {local(review['started'])} — {answer}.")
                if review.get("observed_model"):
                    lines.append(f"  The worker reported model `{review['observed_model']}`.")
                reply = review["reply"]
                if review["verdict"]:
                    reply = "\n".join(verdict_lines(reply)[:-1])
                if reply:
                    quote(reply)
                for finding in (review["verdict"] or {}).get("findings", []):
                    quote(finding)
            if attempt.get("failure"):
                quote(attempt["failure"])
            for check in attempt.get("acceptance_checks", []):
                lines.append(f"- Run worktree check — {check_result(check)}.")
        lines.append("")
    lines += ["## Choices, switches and sleeps", ""]
    for event in record["events"]:
        kind = event["kind"]
        if kind == "choice":
            what = f"Chose {model_name(event['worker'])} for {event['role']}"
        elif kind == "switch":
            what = f"Switched {event['role']} from {model_name(event['previous'])} to {model_name(event['worker'])}"
        elif kind == "sleep":
            what = f"Sleep until {local(event['until'])}"
        elif kind in ("capacity", "cooldown", "review retry", "cancellation"):
            what = kind.capitalize()
        else:
            continue
        lines.append(f"- {local(event['time'])} — {what}. {event['why']}")
    lines += ["", "## Final checks", ""]
    if record["finish_reason"]:
        lines += [record["finish_reason"], ""]
    if not record["final_checks"]:
        lines.append("Final checks have yet to run.")
    for check in record["final_checks"]:
        lines.append("- " + check_result(check))
        if check["last_lines"]:
            quote("\n".join(check["last_lines"]))
    return "\n".join(lines).rstrip() + "\n"


def detached(project, ident, *descriptors):
    records = Records(project)
    record = records.load(ident)
    fds = tuple(int(fd) for fd in descriptors)
    # ask.py forks the worker; that worker owns its job lock, never the runner's locks.
    def close_after_fork():
        for fd in fds:
            os.close(fd)
    os.register_at_fork(after_in_child=close_after_fork)

    keeper = None
    try:
        with records.live(ident):
            record["owner"] = os.getpid()
            records.save(record)
            if sys.platform == "darwin":
                caffeinate = shutil.which("caffeinate")
                if caffeinate:
                    keeper = subprocess.Popen([caffeinate, "-i", "-w", str(os.getpid())], stdin=subprocess.DEVNULL)
                else:
                    print("caffeinate was not found.", flush=True)
            Runner(records, record, locks=fds).run()
    except ERRORS as exc:
        # Leave the last durable step intact so resume can recover it.
        print(f"Run {ident} stopped unexpectedly: {exc}", file=sys.stderr, flush=True)
        return 1
    finally:
        if keeper is not None:
            keeper.terminate()
            try:
                keeper.wait(timeout=2)
            except subprocess.TimeoutExpired:
                keeper.kill()
                keeper.wait()
    return 0


def launch_runner(records, record, fds):
    ident = record["id"]
    code = ("import sys; sys.path.insert(0, sys.argv[1]); "
            "from plan_run import detached; sys.exit(detached(*sys.argv[2:]))")
    log = records.path(ident, ".log")
    fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(fd, "ab") as output:
        proc = subprocess.Popen([sys.executable, "-I", "-B", "-c", code, str(Path(__file__).resolve().parent),
                                 str(records.root), ident, *map(str, fds)],
                                cwd=records.root, start_new_session=True, stdin=subprocess.DEVNULL,
                                stdout=output, stderr=subprocess.STDOUT, pass_fds=fds)
    print(f"Run {ident} started as process {proc.pid}. Log at {log}.")


def check_other_runs(records, ident=None):
    jobs = None
    for path in records.directory.glob("*.json"):
        if path.stem == ident:
            continue
        running = False
        try:
            other = records.load(path.stem)
            job = other["job"]
            if job:
                jobs = jobs or Jobs(records.root)
                job_id = job.get("id")
                if not job_id:
                    matches = [row["id"] for row in jobs.list() if row.get("name") == job["name"]
                               or row["id"].startswith(job["name"] + "-")]
                    if len(matches) == 1:
                        job_id = matches[0]
                if job_id:
                    running = jobs.status(job_id)["state"] in RUNNING
        except (*ERRORS, KeyError, TypeError, AttributeError) as exc:
            print(f"Skipping unreadable run {path.stem}. {exc}", file=sys.stderr)
        if running:
            raise ValueError(f"Run {other['id']} still has a running job. Resume it before starting another run.")


def request_stop(records, record, immediate):
    ident = record["id"]
    if record["state"] in ("finished", "stopped"):
        print(f"Run {ident} is already {record['state']}.")
        return
    atomic(records.path(ident, ".stop-now" if immediate else ".stop"), now().isoformat() + "\n")
    if immediate:
        try:
            with records.lock(), records.lock(ident):
                # A worker can outlive its runner. Only act directly while holding the locks.
                record = records.load(ident)
                if record["job"]:
                    runner = Runner(records, record)
                    runner.jobs = Jobs(runner.folder)
                    job = record["job"]
                    if not job["id"]:
                        runner.find_job(job)
                    result = runner.jobs.status(job["id"])
                    if result["state"] in RUNNING:
                        job["cancel_requested"] = True
                        runner.save()
                        cancel_job(result)
                        job["cancel_sent"] = True
                        runner.save()
                    elif result["state"] == "uncertain":
                        raise ValueError(f"Stop requested. Job {job['id']} is uncertain. Cancellation is unconfirmed.")
        except ask.Busy:
            pass  # The runner will see the stop request.
    mode = "and cancellation of its current job" if immediate else "after its current job"
    print(f"Stop requested for run {ident} {mode}.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--project", default=".")
    subs = parser.add_subparsers(dest="action", required=True)
    start = subs.add_parser("start", formatter_class=argparse.RawDescriptionHelpFormatter,
                            epilog="Use one exact step line for Gemini and the credits line for Fable.\n"
                                   + "\n".join("  " + line for line in APPROVAL_LINES))
    start.add_argument("plan")
    subs.add_parser("resume").add_argument("run")
    stop = subs.add_parser("stop", allow_abbrev=False)
    stop.add_argument("run")
    stop.add_argument("--now", action="store_true")
    subs.add_parser("status").add_argument("run", nargs="?")
    subs.add_parser("report").add_argument("run")
    args = parser.parse_args(argv)
    for variable in GIT_PLACE:
        os.environ.pop(variable, None)
    try:
        records = Records(args.project)
        if args.action == "start":
            validated = read_plan(records.root, args.plan, now)
            with records.lock() as repo_lock:
                check_other_runs(records)
                record = records.create(validated)
                with records.lock(record["id"]) as run_lock:
                    launch_runner(records, record, (repo_lock, run_lock))
        elif args.action == "resume":
            with records.lock() as repo_lock, records.lock(args.run) as run_lock:
                record = records.load(args.run)
                check_other_runs(records, args.run)
                if record["state"] == "finished":
                    records.write_report(args.run)
                    print(f"Run {args.run} has finished.")
                else:
                    record.update(state="starting", owner=None)
                    records.save(record)
                    launch_runner(records, record, (repo_lock, run_lock))
        elif args.action == "status":
            ident = args.run
            if ident is None:
                found = sorted(records.directory.glob("*.json"), key=lambda path: path.stat().st_mtime_ns, reverse=True)
                ident = next((path.stem for path in found if records.running(path.stem)), found[0].stem if found else None)
            print(status(records, records.load(ident)) if ident else "No plan runs in this repository.")
        elif args.action == "report":
            print(records.write_report(args.run), end="")
        else:
            request_stop(records, records.load(args.run), args.now)
        return 0
    except ERRORS as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
