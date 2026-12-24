#!/usr/bin/env python3
"""Worker jobs: each in its own copy, inside its limits, on one record for the project."""

import argparse
from contextlib import contextmanager
from datetime import datetime
import fcntl
import json
import math
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask  # noqa: E402

VERSION = 1
RULE_FILES = ("CLAUDE.md", "AGENTS.md", "CONTEXT.md")
JOB_MINUTES = 60
CHECK_SECONDS = 900  # each check
TAIL_LINES = 20
NOTE_LIMIT = 2000
LINK, REPOSITORY = "120000", "160000"  # git's file modes
# What a readable record holds. Others are looked up only once they have been set.
FIELDS = {**dict.fromkeys(("id", "name", "provider", "model", "effort", "role", "why", "state", "project",
                           "folder", "created_at"), str),
          **dict.fromkeys(("allow", "checks", "context", "notes"), list),
          **dict.fromkeys(("write", "collecting"), bool), "timeout_minutes": (int, float),
          **dict.fromkeys(("base", "branch", "git_dir", "detail", "returned_at", "session_id", "worker_status",
                           "reply", "stopped", "check_copy"), (str, type(None)))}
# How ask.py makes a worker answer once and print events, with how many values each flag takes.
# The rest of its command is the access the worker had.
PRINT_FLAGS = {"-p": 0, "--print=": 0, "--verbose": 0, "--output-format": 1, "--input-format": 1,
               "--permission-prompts": 1}
# Set by git around its own hooks; they would aim every git call here at the wrong copy.
GIT_PLACE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_PREFIX",
             "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE")


def git(folder, *args, env=None, timeout=None, cancel=None):
    """Run git without the project's hooks, and return its raw output."""
    command = ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
               "-c", "core.fileMode=true", "-c", "core.symlinks=true", "-c", "core.safecrlf=false",
               "-c", "core.compression=0", *args]
    environment = {**os.environ, **(env or {})}
    if cancel is None:
        done = subprocess.run(command, cwd=folder, env=environment, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=timeout)
    else:
        # Let Git change directory after launch so a stuck checkout doesn't block Popen.
        command[1:1] = ["-C", os.fspath(folder)]
        done = cancellable_git(command, environment, timeout, cancel)
    if done.returncode:
        message = done.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"git {args[0]} failed: {message or done.returncode}")
    return done.stdout


def cancellable_git(command, env, timeout, cancel):
    deadline = time.monotonic() + timeout if timeout is not None else math.inf
    if cancel.is_set() or deadline <= time.monotonic():
        raise subprocess.TimeoutExpired(command, timeout)
    child = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, start_new_session=True)
    try:
        while not cancel.is_set():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                out, err = child.communicate(timeout=min(remaining, 0.1))
            except subprocess.TimeoutExpired:
                continue
            return subprocess.CompletedProcess(command, child.returncode, out, err)
        raise subprocess.TimeoutExpired(command, timeout)
    except BaseException:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass  # macOS refuses the signal when the group is already exiting.
        try:
            child.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            pass  # A process blocked inside the kernel may take longer to die.
        raise
    finally:
        child.stdout.close()
        child.stderr.close()


def git_line(folder, *args, run_git=git):
    return os.fsdecode(run_git(folder, *args)).removesuffix("\n")


def main_checkout(folder, *, run_git=git):
    first = run_git(folder, "worktree", "list", "--porcelain", "-z").split(b"\0", 1)[0]
    if not first.startswith(b"worktree "):
        raise ValueError("Git did not identify the main checkout")
    return Path(os.fsdecode(first[len(b"worktree "):])).resolve()


def project_index():
    return Path.home() / ".cache/kerd/projects.json"


def known_projects(path):
    try:
        paths = ask.read(path)
    except (OSError, ValueError, RecursionError):
        return []
    if not isinstance(paths, list):
        return []
    return [p for p in paths if isinstance(p, str) and p.startswith("/") and "\0" not in p]


def remember_project(folder):
    """Index the main checkout even when work starts in a disposable worktree."""
    try:
        root = str(main_checkout(folder))
        path = project_index()
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(path.with_suffix(".lock"), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            deadline = time.monotonic() + 1
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        return
                    time.sleep(0.05)
            paths = known_projects(path)
            if root not in paths:
                ask.save(path, sorted({*paths, root}))
        finally:
            os.close(fd)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        pass  # Discovery is best effort and must never stop a job or run.


def split(output):
    return [os.fsdecode(part) for part in output.split(b"\0") if part]


def raw_changes(output):
    """git's `--raw -z` output as {path: "new mode, new object"}."""
    fields = split(output)
    return {path: " ".join(meta.split()[1:4:2]) for meta, path in zip(fields[::2], fields[1::2])}


def text(label, value):
    if not value.strip() or "\0" in value:
        raise ValueError(f"{label} is required")
    return value.strip()


def word(label, value, pattern):
    if not re.fullmatch(pattern, value):
        raise ValueError(f"{label} {value!r} has characters Kerd doesn't accept there")
    return value


def plain_path(label, value):
    if not value.strip() or not value.isprintable():
        raise ValueError(f"{label} {value!r} is empty or has unprintable characters")
    return value


def allowed_path(value):
    """A file, or a folder and everything in it, relative to the project."""
    plain_path("An allowed path", value)
    parts = [part for part in value.split("/") if part not in ("", ".")]
    if value.startswith("/") or not parts or ".." in parts or ".git" in [p.lower() for p in parts]:
        raise ValueError(f"Allowed path {value!r} must name a file or folder inside the project, "
                         "without a leading /, '..' or .git")
    return "/".join(parts)


def inside(path, allowed, files=()):
    """An allowed path that is a file in the base allows that file only, not a folder put in its place."""
    return any(path == a or (a not in files and path.startswith(a + "/")) for a in allowed)


def leaves(folder, path, target=None):
    """Whether a path, or a link there with this target, resolves outside the folder."""
    start = os.path.join(folder, path) if target is None else os.path.join(folder, os.path.dirname(path), target)
    root = os.path.realpath(folder)
    return os.path.commonpath([root, os.path.realpath(start)]) != root


def quoted(items):
    """Names on one line, whatever is in them."""
    return ", ".join(json.dumps(item, ensure_ascii=False) for item in items)


def reopened(command):
    """ask.py's own command for a worker, as a conversation with a person instead."""
    kept, parts = [], iter(command)
    for part in parts:
        if part in PRINT_FLAGS:
            for _ in range(PRINT_FLAGS[part]):
                next(parts)
        else:
            kept.append(part)
    return kept


def standard_page(job):
    """What every worker is told before its task. Lists stay on one line, so it can't outgrow a page."""
    folder = Path(job["folder"])
    rules = [name for name in RULE_FILES if (folder / name).is_file()]
    lines = [f"This is one Kerd job, {job['id']}. Work only in this folder: {folder}",
             f"It is stopped after {job['timeout_minutes']:g} minutes."]
    if job["write"]:
        lines += [f"It is your own copy of the project, made from commit {job['base'][:12]}. "
                  "Work not committed by then isn't in it."]
    lines += ["", "Read first:"]
    if rules:
        lines += [f"- the project's rules: {quoted(rules)}"]
    if job["context"]:
        lines += [f"- for this task: {quoted(job['context'])}"]
    if not rules and not job["context"]:
        lines += ["- nothing in particular; this project has no rule files"]
    lines += ["", "Limits:"]
    if job["write"]:
        lines += [f"- You may change only these files, or folders and what is in them: {quoted(job['allow'])}",
                  "- Afterwards Kerd lists every path that differs from that commit. One change anywhere else, "
                  "or a new link that is absolute or points out of this folder, fails the whole job, even if it helps.",
                  "- Don't commit, push, merge or change branch."]
        if job["checks"]:
            lines += ["- These checks will then be run in a clean copy that has your changes and no ignored files: "
                      + quoted(job["checks"])]
        else:
            lines += ["- No checks were set, so say how you tested your work."]
    else:
        lines += ["- You may not change any file."]
    lines += ["- If the task can't be done inside these limits, stop and say so.",
              "", "In your answer:",
              "- Say what you did and what shows it is right.",
              "- Say plainly what you could not do, find, read or test. Never fill a gap with a guess.",
              "", "The task:"]
    return "\n".join(lines)


class Jobs:
    RAW = ("--raw", "-z", "--no-abbrev", "--no-renames", "--ignore-submodules=none")

    def __init__(self, project=".", commands=None, *, create=True, run_git=git):
        self.root = Path(git_line(project, "rev-parse", "--show-toplevel", run_git=run_git)).resolve()
        # Every copy of a project shares this folder, so they all see the same list.
        self.common = Path(self.root, git_line(self.root, "rev-parse", "--git-common-dir", run_git=run_git)).resolve()
        self.state = self.common / "kerd-jobs"
        if create:
            self.state.mkdir(mode=0o700, exist_ok=True)
        self.commands = commands
        self.check_seconds = CHECK_SECONDS

    # The record

    def path(self, job_id, suffix=".json"):
        return self.state / (ask.name(job_id) + suffix)

    def load(self, job_id):
        try:
            job = ask.read(self.path(job_id))
        except ValueError:
            raise ValueError(f"The record of job {job_id} can't be read") from None
        if job is None:
            raise ValueError(f"No job {job_id} in this project")
        if isinstance(job, dict) and job.get("version", VERSION) != VERSION:
            raise ValueError(f"The record of job {job_id} was written by another version of Kerd")
        if not isinstance(job, dict) or job.get("id") != job_id or not all(
                field in job and isinstance(job[field], kind) for field, kind in FIELDS.items()):
            raise ValueError(f"The record of job {job_id} is damaged")
        return job

    def save(self, job, **changes):
        job.update(changes)
        ask.save(self.path(job["id"]), job)

    @contextmanager
    def lock(self, job_id, wait=5.0):
        """Held while a job is started or collected. The system frees it if that process dies.

        A record lock, not ask.py's flock: the worker is forked during a start, and a flock
        would pass to it and make a dead start look alive.
        """
        fd = os.open(self.path(job_id, ".lock"), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            deadline = time.monotonic() + wait
            while True:
                try:
                    fcntl.lockf(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError as exc:
                    if not isinstance(exc, (BlockingIOError, PermissionError)):
                        raise
                    if time.monotonic() >= deadline:
                        raise ask.Busy(f"Job {job_id} is being started or collected") from None
                    time.sleep(0.05)
            yield
        finally:
            os.close(fd)

    # What is in a folder

    @contextmanager
    def measured(self, folder, git_dir, base):
        """Yield (run git, paths that differ from base) for what is in the folder now.

        It uses its own index, so nothing a worker did to the real one can hide a change,
        and its own object store, so measuring leaves nothing behind in the project.
        """
        with tempfile.TemporaryDirectory(prefix="kerd-job-") as temp:
            store = str(self.common / "objects").replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            env = {"GIT_DIR": str(git_dir), "GIT_WORK_TREE": str(folder),
                   "GIT_INDEX_FILE": os.path.join(temp, "index"),
                   "GIT_OBJECT_DIRECTORY": os.path.join(temp, "objects"),
                   "GIT_ALTERNATE_OBJECT_DIRECTORIES": f'"{store}"'}
            os.mkdir(env["GIT_OBJECT_DIRECTORY"])

            def run(*args, **more):
                return git(folder, *args, env={**env, **more})

            run("read-tree", base)
            # git lists a repository inside the folder as "name/" and can't look into it.
            nested = [p for p in split(run("ls-files", "-o", "--exclude-standard", "-z")) if p.endswith("/")]
            run("add", "-A", "--", ".", *[":(exclude,literal)" + p.rstrip("/") for p in nested])
            changes = raw_changes(run("diff-index", "--cached", *self.RAW, base))
            changes.update({p.rstrip("/"): f"{REPOSITORY} unknown" for p in nested})
            yield run, changes

    def limits(self, job, run, changes):
        """What breaks the limits, what git ignores, and what was committed or staged but isn't in the folder."""
        base, folder = job["base"], job["folder"]
        # A change can be committed or staged and then undone in the folder, so look at each.
        sources = [changes, raw_changes(run("diff-index", "--cached", *self.RAW, base,
                                            GIT_INDEX_FILE=os.path.join(job["git_dir"], "index")))]
        for commit in ("HEAD", "refs/heads/" + job["branch"]):
            sources.append(raw_changes(run("diff-tree", "-r", *self.RAW, base, commit)))
        entries = [entry.partition("\t") for entry in split(run("ls-tree", "-z", base, "--", *job["allow"]))]
        files = [path for meta, _, path in entries if meta.split()[1] != "tree"]
        broken = {}
        for source in sources:
            for path, value in source.items():
                mode, blob = value.split()
                target = os.fsdecode(run("cat-file", "blob", blob)) if mode == LINK else None
                if not inside(path, job["allow"], files):
                    broken[path] = "outside the allowed paths"
                elif mode == REPOSITORY:
                    broken[path] = "a separate git repository, so its contents can't be checked"
                elif target and (os.path.isabs(target) or leaves(folder, path, target)):
                    broken[path] = "a link that is absolute or points out of the copy"
        ignored = split(run("ls-files", "-o", "-i", "--exclude-standard", "--directory", "-z"))
        return broken, ignored, sorted(set().union(*sources) - changes.keys())

    # Starting

    def start(self, name, provider, model, effort, role, prompt, why,
              context=(), write=False, allow=(), checks=(), base=None, timeout=JOB_MINUTES):
        word("Name", name, r"[A-Za-z0-9][A-Za-z0-9_-]{0,59}")
        word("Model", model, r"[A-Za-z0-9][A-Za-z0-9._:/@\[\]-]{0,99}")
        word("Effort", effort, r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")
        role, why = text("A role", role), text("A reason (--why)", why)
        text("A task", prompt)
        if not (math.isfinite(timeout) and timeout > 0):
            raise ValueError("--timeout must be a number of minutes above 0")
        known = ask.Bridge(self.root, self.commands).commands
        if provider not in known:
            raise ValueError(f"Provider {provider!r} is not one this Kerd can start: {', '.join(known)}")
        if not write and (allow or checks or base):
            raise ValueError("--allow, --check and --base are only for a job that may edit (--write)")
        if write and not allow:
            raise ValueError("A job that may edit needs at least one --allow path")
        allow = list(dict.fromkeys(allowed_path(value) for value in allow))
        checks = [text("A check", command) for command in checks]
        context = [plain_path("A context file", value) for value in context]
        for value in context:
            if not (self.root / value).is_file():
                raise ValueError(f"Context file {value!r} was not found in the project")
        commit = self.commit(base or "HEAD")
        if write and not commit:
            raise ValueError(f"Base {base or 'HEAD'!r} is not a commit in this project")

        job_id = self.new_id(name)
        copy = (Path.home() / ".cache/kerd/jobs").resolve() / job_id
        job = {"version": VERSION, "id": job_id, "name": name, "provider": provider, "model": model,
               "effort": effort, "role": role, "why": why, "state": "preparing", "detail": None,
               "project": str(self.root), "folder": str(copy if write else self.root), "write": write,
               "allow": allow, "checks": checks, "context": context, "base": commit,
               "timeout_minutes": timeout, "branch": f"kerd-job/{job_id}" if write else None,
               "git_dir": None, "check_copy": None, "notes": [],
               "created_at": ask.now(), "returned_at": None, "session_id": None, "worker_status": None,
               "reply": None, "stopped": None, "collecting": False}
        with self.lock(job_id):
            self.save(job)
            remember_project(self.root)
            starter = os.getpid()
            bridge = None
            try:
                if write:
                    self.make_copy(job, copy)
                else:
                    self.look_before(job)
                self.save(job)
                bridge = ask.Bridge(job["folder"], self.commands)
                worker = bridge.run(provider, f"{standard_page(job)}\n\n{prompt}", role, job_id, job_id,
                                    write, model, effort, timeout=timeout * 60, background=True)
                self.follow(job, worker)
            except BaseException as exc:
                if os.getpid() != starter:
                    os._exit(1)  # the forked worker: this record belongs to the process that started it
                launched = bridge and bridge.request_path(job_id).exists()
                self.save(job, state="uncertain" if launched else "failed", stopped="starting" if launched else None,
                          detail=f"Starting stopped: {exc or type(exc).__name__}")
                if not isinstance(exc, Exception):
                    raise
        return job

    def commit(self, ref):
        if ref.startswith("-"):
            return None
        try:
            return git_line(self.root, "rev-parse", "--verify", "--quiet", ref + "^{commit}")
        except (RuntimeError, ValueError):
            return None

    def new_id(self, name):
        while True:
            job_id = f"{name}-{uuid.uuid4().hex[:8]}"
            try:
                os.close(os.open(self.path(job_id, ".lock"), os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600))
                return job_id
            except FileExistsError:
                continue

    def make_copy(self, job, copy):
        copy.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        left = split(git(self.root, "--no-optional-locks", "status", "--porcelain", "-z", "--no-renames"))
        git(self.root, "worktree", "add", "--quiet", "-b", job["branch"], str(copy), job["base"])
        job["git_dir"] = git_line(copy, "rev-parse", "--absolute-git-dir")
        if left:
            job["notes"].append(f"The project has uncommitted work ({len(left)} paths). It is not in this job's copy.")
        for path in job["allow"]:
            if leaves(copy, path):
                raise ValueError(f"Allowed path {path!r} leads out of the project through a link")
        # Name a context file by its place in the copy only when the copy has the same text.
        job["context"] = [value if not os.path.isabs(value) and not leaves(copy, value) and (copy / value).is_file()
                          and (copy / value).read_bytes() == (self.root / value).read_bytes()
                          else str((self.root / value).resolve()) for value in job["context"]]

    def look_before(self, job):
        job["git_dir"] = git_line(self.root, "rev-parse", "--absolute-git-dir")
        # A project with no commit yet is compared with git's empty tree.
        job["base"] = job["base"] or git_line(self.root, "hash-object", "-t", "tree", "/dev/null")
        with self.measured(self.root, job["git_dir"], job["base"]) as (_, changes):
            job["before"] = changes

    # Following

    def bridge(self, job):
        """The worker's Bridge, once its folder is seen to be the one the job was given."""
        folder = Path(job["folder"])
        if not job["git_dir"]:
            raise ValueError(f"The folder of job {job['id']} was never made ready, so no worker began")
        if folder.resolve() != folder or not folder.is_dir():
            raise ValueError(f"The folder job {job['id']} worked in is gone, or a link has taken its place: {folder}")
        bridge = ask.Bridge(folder, self.commands)
        if bridge.state.parent.resolve() != Path(job["git_dir"]).resolve():
            raise ValueError(f"The folder of job {job['id']} no longer belongs to its own git folder")
        return bridge

    def worker(self, job):
        """The worker's own record, with a worker whose process is gone never read as running."""
        bridge = self.bridge(job)
        deadline = None
        while True:
            record = bridge.status(job["id"])
            if record["status"] not in ("starting", "running"):
                return record
            try:
                # The worker holds this for its whole life, and frees it just before saving its result.
                with ask.exclusive(bridge.session_path(job["id"]).with_suffix(".lock")):
                    pass
            except ask.Busy:
                return record
            deadline = deadline or time.monotonic() + 2
            if time.monotonic() >= deadline:
                return {**record, "status": "interrupted", "error": "The worker's process is gone"}
            time.sleep(0.05)

    def follow(self, job, worker):
        status = worker["status"]
        state = {"starting": "running", "running": "running", "completed": "returned",
                 "failed": "failed", "cancelled": "failed", "timed_out": "failed"}.get(status, "uncertain")
        error = worker.get("error")
        if status == "timed_out":
            error = f"Stopped at its time limit of {job['timeout_minutes']:g} minutes"
        self.save(job, state=state, worker_status=status, session_id=worker.get("session_id"),
                  reply=worker.get("reply"), returned_at=worker.get("finished_at"),
                  detail=error if error is None or isinstance(error, str) else json.dumps(error))

    def refresh(self, job):
        """Bring a record up to date. Call with its lock held, which proves no one else is on it."""
        if job["state"] == "preparing":
            self.save(job, state="uncertain", stopped="starting",
                      detail="Kerd stopped while starting this job; a worker may or may not have begun")
        elif job["collecting"]:
            self.save(job, state="uncertain", stopped="collecting", collecting=False,
                      detail="Kerd stopped while collecting this job; collect it again")
        elif job["state"] == "running" or (job["state"] == "uncertain" and not job["stopped"]):
            try:
                self.follow(job, self.worker(job))
            except (ValueError, OSError, RuntimeError, ask.Busy, subprocess.SubprocessError) as exc:
                self.save(job, state="uncertain", detail=f"The worker's own record can't be read: {exc}")
        return job

    def status(self, job_id):
        self.load(job_id)
        try:
            with self.lock(job_id, wait=0):
                return self.refresh(self.load(job_id))
        except ask.Busy:
            return self.load(job_id)

    # Collecting

    def collect(self, job_id):
        self.load(job_id)
        with ask.shutdown_signals(), self.lock(job_id):
            job = self.refresh(self.load(job_id))
            if job["state"] == "uncertain":
                worker = self.worker(job)  # only its own word that it finished can settle this
                if worker["status"] != "completed":
                    raise ValueError(f"Job {job_id} is uncertain and its worker's record says {worker['status']}. "
                                     f"Look in {job['folder']}")
                self.follow(job, worker)
            if job["state"] in ("running", "failed"):
                raise ValueError(f"Job {job_id} has nothing to collect: it is {job['state']}. "
                                 f"{job['detail'] or ''}".strip())
            self.bridge(job)
            self.save(job, state="returned", collecting=True, stopped=None, detail=None, changed=None,
                      out_of_bounds=None, ignored=None, check_results=None, patch=None, collected_at=None)
            try:
                result = self.judge_copy(job) if job["write"] else self.judge_project(job)
                self.save(job, collecting=False, collected_at=ask.now(), **result)
            except BaseException as exc:
                self.save(job, state="uncertain", stopped="collecting", collecting=False,
                          detail=f"Collecting stopped: {exc or type(exc).__name__}")
                if not isinstance(exc, Exception):
                    raise
            return job

    def judge_project(self, job):
        with self.measured(job["folder"], job["git_dir"], job["base"]) as (_, after):
            before = job["before"]
            changed = sorted(p for p in before.keys() | after.keys() if before.get(p) != after.get(p))
        return {"state": "passed", "changed": changed,
                "detail": "These files in the project changed since this read-only job began. Others work in that "
                          "folder too, so this doesn't show who changed them." if changed else None}

    def judge_copy(self, job):
        said = self.discard(job)  # left by a collection that was stopped
        with self.measured(job["folder"], job["git_dir"], job["base"]) as (run, changes):
            broken, ignored, left_out = self.limits(job, run, changes)
            result = {"changed": sorted(changes), "ignored": ignored, "out_of_bounds": broken}
            if left_out:
                said.append(f"Committed or staged, but not in the folder now, so not in the patch: {quoted(left_out)}.")
            if broken:
                said.append("The worker went outside its limits, so no check was run.")
                return {**result, "state": "out_of_bounds", "detail": " ".join(said)}
            tree = os.fsdecode(run("write-tree")).strip()
            patch = run("diff-tree", "-r", "-p", "--binary", "--full-index", "--no-renames",
                        "--no-ext-diff", "--no-textconv", job["base"], tree)
        result["patch"] = str(self.save_patch(job["id"], patch))
        if not changes:
            said.append("The worker changed nothing.")
        if not job["checks"]:
            said.append("No checks were set, so none were run.")
        # Only the patch leaves the worker's copy, so the checks see what it holds and nothing else.
        self.save(job, check_copy=f"{job['folder']}-check-{uuid.uuid4().hex[:8]}")
        try:
            git(self.root, "worktree", "add", "--quiet", "--detach", job["check_copy"], job["base"])
            try:
                if patch:
                    git(job["check_copy"], "apply", "--index", "--binary", "--whitespace=nowarn", result["patch"])
            except RuntimeError as exc:
                said.append(f"The patch doesn't apply to a clean copy, so no check was run: {exc}")
                passed = False
            else:
                result["check_results"] = [self.check(command, job["check_copy"]) for command in job["checks"]]
                passed = all(check["exit_code"] == 0 for check in result["check_results"])
        finally:
            said += self.discard(job)
        return {**result, "state": "passed" if passed else "check_failed", "detail": " ".join(said) or None}

    def discard(self, job):
        """Remove the copy made for the checks, and say where it is if that fails."""
        copy = job["check_copy"]
        if not copy or not copy.startswith(job["folder"] + "-check-"):
            return []
        try:
            git(self.root, "worktree", "remove", "--force", copy)
        except RuntimeError:
            pass  # it may never have been made
        if os.path.lexists(copy):
            return [f"A copy made for the checks could not be removed: {copy}."]
        self.save(job, check_copy=None)
        return []

    def save_patch(self, job_id, patch):
        path = self.path(job_id, ".patch")
        fd, temp = tempfile.mkstemp(dir=self.state, prefix=".writing-")
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(patch)
            os.replace(temp, path)
        finally:
            if os.path.exists(temp):
                os.unlink(temp)
        return path

    def check(self, command, folder):
        begun = time.monotonic()
        # Output goes to a file: a pipe could be held open by something the check left running.
        with tempfile.TemporaryFile() as output:
            proc = subprocess.Popen(["/bin/sh", "-c", command], cwd=folder, stdin=subprocess.DEVNULL,
                                    stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
            timed_out = False
            try:
                proc.wait(self.check_seconds)
            except subprocess.TimeoutExpired:
                timed_out = True
            finally:
                try:
                    ask.Bridge.stop(proc)  # and anything the check left running
                except PermissionError:
                    pass  # macOS refuses a signal to a group that is already exiting
            output.seek(max(0, output.seek(0, os.SEEK_END) - 16_000))
            lines = output.read().decode("utf-8", errors="replace").splitlines()
        return {"command": command, "exit_code": None if timed_out else proc.returncode, "timed_out": timed_out,
                "seconds": round(time.monotonic() - begun, 1), "last_lines": lines[-TAIL_LINES:]}

    # Looking

    def read_notes(self, job_id):
        try:
            source = self.path(job_id, ".notes").read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        except (OSError, ValueError):
            raise ValueError(f"The notes of job {job_id} can't be read") from None
        try:
            notes = json.loads(source)
        except (ValueError, RecursionError):
            notes = None
        if not isinstance(notes, list) or not all(
                isinstance(note, dict) and isinstance(note.get("text"), str) and isinstance(note.get("at"), str)
                and "read_at" in note and isinstance(note["read_at"], (str, type(None))) for note in notes):
            raise ValueError(f"The notes of job {job_id} can't be read")
        return notes

    @contextmanager
    def notes_lock(self, job_id):
        fd = os.open(self.path(job_id, ".notes.lock"), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def note(self, job_id, message):
        if not message.strip():
            raise ValueError("Write something for Conductor")
        if len(message) > NOTE_LIMIT:
            raise ValueError("A note can have at most 2,000 characters")
        self.load(job_id)
        with self.notes_lock(job_id):
            notes = self.read_notes(job_id)
            note = {"text": message, "at": ask.now(), "read_at": None}
            ask.save(self.path(job_id, ".notes"), [*notes, note])
        return note

    @contextmanager
    def notes(self, unread=False, mark_read=False):
        """Print a snapshot, then mark its entries in their append-only lists."""
        rows, changes = [], []
        for path in sorted(self.state.glob("*.notes")):
            try:
                notes = self.read_notes(path.stem)
                job = self.load(path.stem)
            except (ValueError, OSError) as error:
                print(error, file=sys.stderr)
                continue
            selected = [(i, note) for i, note in enumerate(notes) if not unread or note["read_at"] is None]
            rows.extend({**note, "id": job["id"], "name": job["name"]} for _, note in selected)
            if mark_read and selected:
                changes.append((job["id"], selected))
        yield sorted(rows, key=lambda row: row["at"])
        if changes:
            stamp = ask.now()
            for job_id, selected in changes:
                with self.notes_lock(job_id):
                    notes = self.read_notes(job_id)
                    for i, note in selected:
                        if i >= len(notes) or any(notes[i][key] != note[key] for key in ("at", "text")):
                            raise ValueError(f"The notes of job {job_id} changed after they were printed")
                        notes[i]["read_at"] = stamp
                    ask.save(self.path(job_id, ".notes"), notes)

    def list(self, *, fields=()):
        rows = []
        keys = ("id", "name", "provider", "model", "effort", "state", "why", "detail", "created_at", *fields)
        for path in self.state.glob("*.json"):
            try:
                job = self.status(path.stem)
                seconds = self.seconds(job)
            except (ValueError, OSError) as exc:
                job, seconds = {"id": path.stem, "state": "uncertain", "detail": str(exc)}, None
            notes_error = None
            try:
                unread = sum(note["read_at"] is None for note in self.read_notes(path.stem))
            except ValueError as error:
                unread, notes_error = 0, str(error)
            rows.append({key: job.get(key) for key in keys} | {"seconds": seconds, "unread_notes": unread,
                                                             "notes_error": notes_error})
        return sorted(rows, key=lambda row: (row["created_at"] or "", row["id"]), reverse=True)

    @staticmethod
    def seconds(job):
        end = job["returned_at"] or (ask.now() if job["state"] in ("preparing", "running") else None)
        if not end:
            return None
        return round((datetime.fromisoformat(end) - datetime.fromisoformat(job["created_at"])).total_seconds())

    def open(self, job_id):
        job = self.status(job_id)
        session = job["session_id"]
        if job["state"] in ("preparing", "running", "uncertain"):
            raise ValueError(f"Job {job_id} is {job['state']}, so its conversation can't be opened safely")
        if not session or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]*", session):
            raise ValueError(f"Job {job_id} has no conversation to open")
        if job["collecting"]:
            raise ValueError(f"Job {job_id} is being collected; open its conversation when that has finished")
        bridge = self.bridge(job)
        if job["provider"] == "codex":  # the person is there to answer an approval
            command = ["codex", "resume", session, "--sandbox", "workspace-write" if job["write"] else "read-only"]
        elif job["provider"] in bridge.commands:
            model, effort = job["model"], job["effort"]
            if job["provider"] == "gemini":
                model = ask.gemini_model(model, effort)
            command = reopened(bridge.command(job["provider"], session, job["write"], model, effort))
        else:
            raise ValueError(f"Kerd doesn't know how to open a {job['provider']} conversation")
        return {"id": job_id, "folder": job["folder"],
                "command": f"cd {shlex.quote(job['folder'])} && {shlex.join(command)}"}


def table(rows):
    if not rows:
        return "No jobs yet."

    def cell(value):
        return "".join(c for c in " ".join(str(value or "-").split()) if c.isprintable())

    def took(seconds):
        if seconds is None:
            return "-"
        minutes, rest = divmod(seconds, 60)
        return f"{minutes // 60}h {minutes % 60}m" if minutes >= 60 else f"{minutes}m {rest}s"

    lines = [("ID", "NAME", "PROVIDER", "MODEL", "EFFORT", "STATE", "TOOK", "WHY")]
    lines += [tuple(cell(row[key]) for key in ("id", "name", "provider", "model", "effort", "state"))
              + (took(row["seconds"]), cell(row.get("notes_error") or row["why"])) for row in rows]
    widths = [max(len(line[i]) for line in lines) for i in range(len(lines[0]) - 1)]
    return "\n".join("  ".join([c.ljust(w) for c, w in zip(line, widths)] + [line[-1]]) for line in lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=".")
    sub = parser.add_subparsers(dest="action", required=True)
    start = sub.add_parser("start", help="Start one worker in the background and return at once")
    for option in ("--name", "--provider", "--model", "--effort", "--role", "--prompt-file", "--why"):
        start.add_argument(option, required=True)
    start.add_argument("--context", metavar="FILE", nargs="+", action="extend", default=[],
                       help="Files to read first, relative to the project")
    start.add_argument("--write", action="store_true", help="Let it edit, in its own copy")
    start.add_argument("--allow", metavar="PATH", nargs="+", action="extend", default=[],
                       help="A file or folder it may change, relative to the project")
    start.add_argument("--check", metavar="COMMAND", action="append", default=[],
                       help="A shell command, quoted as one, to run in the copy when it has returned; repeatable")
    start.add_argument("--base", help="Commit the copy is made from; HEAD if not given")
    start.add_argument("--timeout", metavar="MINUTES", type=float, default=JOB_MINUTES,
                       help=f"Stop the worker after this long; {JOB_MINUTES} if not given")
    sub.add_parser("status", help="Where a job stands").add_argument("id")
    sub.add_parser("collect", help="Check a returned job against its limits").add_argument("id")
    sub.add_parser("list", help="All jobs, newest first").add_argument("--json", action="store_true")
    sub.add_parser("open", help="Print the command that reopens a worker's conversation").add_argument("id")
    note = sub.add_parser("note", help="Add a note for Conductor")
    note.add_argument("id")
    note.add_argument("--text", required=True)
    notes = sub.add_parser("notes", help="Print notes for Conductor, oldest first")
    notes.add_argument("--unread", action="store_true")
    notes.add_argument("--mark-read", action="store_true")
    args = parser.parse_args()
    for variable in GIT_PLACE:
        os.environ.pop(variable, None)
    printed = False
    try:
        jobs = Jobs(args.project)
        if args.action == "start":
            result = jobs.start(args.name, args.provider, args.model, args.effort, args.role,
                                Path(args.prompt_file).read_text(encoding="utf-8"), args.why,
                                args.context, args.write, args.allow, args.check, args.base, args.timeout)
        elif args.action == "list":
            result = jobs.list()
            if not args.json:
                print(table(result))
                return 0
        elif args.action == "note":
            result = jobs.note(args.id, args.text)
        elif args.action == "notes":
            with jobs.notes(args.unread, args.mark_read) as rows:
                print(json.dumps(rows, indent=2), flush=True)
                printed = True
            return 0
        else:
            result = getattr(jobs, args.action)(args.id)
        if isinstance(result, dict):
            result.pop("before", None)  # the folder's state before a read-only job; only collect needs it
        print(json.dumps(result, indent=2))
        bad = isinstance(result, dict) and result.get("state") in ("check_failed", "out_of_bounds", "failed", "uncertain")
        return 1 if bad else 0
    except KeyboardInterrupt:
        print(json.dumps({"status": "error", "error": "Stopped"}), file=sys.stderr if printed else sys.stdout)
        return 130
    except BrokenPipeError:
        return 2
    except (ValueError, ask.Busy, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "busy" if isinstance(exc, ask.Busy) else "error", "error": str(exc)}),
              file=sys.stderr if printed else sys.stdout)
        return 2


if __name__ == "__main__":
    sys.exit(main())
