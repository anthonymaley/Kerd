"""Worker jobs, tested with a fake worker and throwaway projects. Never calls a model."""
import contextlib
import fcntl
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("jobs", ROOT / "jobs.py")
jobs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jobs)

# Plays codex or claude: runs the Python after "DO:" in its prompt, in its own folder, then answers.
WORKER = '''
import json, os, sys, time, uuid
from pathlib import Path
provider, prompt = sys.argv[1], sys.stdin.read()
sid = str(uuid.uuid4())
def git(*args):
    import subprocess
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def write(path, text="changed\\n"):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text)
exec(prompt.partition("DO:")[2])
if provider == "codex":
    print(json.dumps({"type": "thread.started", "thread_id": sid}))
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": prompt}}))
    print(json.dumps({"type": "turn.completed", "usage": {}}))
else:
    print(json.dumps({"type": "system", "subtype": "init", "session_id": sid, "model": "fixture"}))
    print(json.dumps({"type": "result", "session_id": sid, "result": prompt, "subtype": "success", "usage": {}}))
'''


def git(folder, *args):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           *args], check=True, capture_output=True, text=True, timeout=30).stdout


class JobsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One small project, copied for each test."""
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        # git's own folder: on macOS the git on PATH is a launcher that doubles the time of each call.
        cls.git_folder = git(ROOT, "--exec-path").strip()
        cls.template = Path(temp.name) / "project"
        for path, content in {"src/a.txt": "one\ntwo\nthree\nfour\n", "src/b.txt": "b\n", "other/c.txt": "c\n",
                              "CLAUDE.md": "rules\n", "notes.md": "notes\n", ".gitignore": "*.log\ncache/\n"}.items():
            (cls.template / path).parent.mkdir(parents=True, exist_ok=True)
            (cls.template / path).write_text(content)
        git(cls.template, "init", "-q", "-b", "main")
        git(cls.template, "add", "-A")
        git(cls.template, "commit", "-q", "-m", "base")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name).resolve()
        self.home, self.project = self.temp / "home", self.temp / "project"
        self.home.mkdir()
        shutil.copytree(self.template, self.project)
        shims = self.temp / "bin"
        shims.mkdir()
        (self.temp / "worker.py").write_text(WORKER)
        for provider in ("codex", "claude"):
            shim = shims / provider
            shim.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} "
                            f"{shlex.quote(str(self.temp / 'worker.py'))} {provider}\n")
            shim.chmod(0o755)
        shim = shims / "agy"  # the shared fake, which refuses a launch without Gemini's limits; it can't edit
        shim.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} "
                        f"{shlex.quote(str(ROOT / 'tests/fake_cli.py'))} gemini \"$@\"\n")
        shim.chmod(0o755)
        environment = mock.patch.dict(os.environ, {
            "HOME": str(self.home), "PATH": os.pathsep.join([str(shims), self.git_folder, os.environ["PATH"]]),
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
        environment.start()
        self.addCleanup(environment.stop)

    def commit(self):
        git(self.project, "add", "-A")
        git(self.project, "commit", "-q", "-m", "base")

    # Helpers

    def cli(self, *args, project=None, process=False):
        args = ["--project", str(project or self.project), *args]
        if not process:  # the same main(), without paying for a new Python each time
            with mock.patch.object(sys, "argv", ["jobs.py", *args]), \
                    contextlib.redirect_stdout(io.StringIO()) as printed:
                return jobs.main(), json.loads(printed.getvalue())
        done = subprocess.run([sys.executable, "-B", str(ROOT / "jobs.py"), *args],
                              capture_output=True, text=True, timeout=40)
        self.assertEqual(done.stderr, "")
        return done.returncode, json.loads(done.stdout)

    def arguments(self, do="", write=True, allow=("src",), checks=(), provider="codex", name="job", extra=()):
        prompt = self.temp / f"prompt-{time.monotonic_ns()}.md"
        prompt.write_text(f"The work.\nDO:{do}")
        args = ["start", "--name", name, "--provider", provider, "--model", "m-1", "--effort", "medium",
                "--role", "builder", "--prompt-file", str(prompt), "--why", "it has room", *extra]
        if write:
            args += ["--write"]
            for path in allow:
                args += ["--allow", path]
        for check in checks:
            args += ["--check", check]
        return args

    def start(self, do="", process=False, **options):
        code, job = self.cli(*self.arguments(do, **options), process=process)
        self.assertEqual((code, job.get("state")), (0, "running"), job)
        return job

    def settled(self, job_id, project=None):
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            code, job = self.cli("status", job_id, project=project)
            if job["state"] not in ("preparing", "running"):
                return job
            time.sleep(0.1)
        self.fail(f"job did not settle: {job}")

    def finish(self, do="", **options):
        job = self.start(do, **options)
        self.assertEqual(self.settled(job["id"])["state"], "returned")
        return self.cli("collect", job["id"])

    def outside(self, do, *paths, **options):
        marker = self.temp / "check-ran"
        code, job = self.finish(do, checks=[f"touch {shlex.quote(str(marker))}"], **options)
        self.assertEqual((code, job["state"]), (1, "out_of_bounds"), job)
        self.assertEqual(sorted(job["out_of_bounds"]), sorted(paths))
        self.assertFalse(marker.exists(), "a check ran after the worker went out of bounds")
        self.assertIsNone(job["patch"])
        self.nothing_disposable_is_left()
        return job

    def nothing_disposable_is_left(self):
        self.assertEqual([p.name for p in (self.home / ".cache/kerd/jobs").glob("*-check-*")], [])
        self.assertNotIn("-check-", git(self.project, "worktree", "list"))

    def record(self, job_id):
        return self.project / ".git/kerd-jobs" / f"{job_id}.json"

    def rewrite(self, job_id, **changes):
        path = self.record(job_id)
        path.write_text(json.dumps({**json.loads(path.read_text()), **changes}))

    def crash(self, target, args):
        """Run the command in a real process that is killed when it reaches `target`."""
        code = ("import os, signal, sys\n"
                f"sys.path.insert(0, {str(ROOT)!r}); import jobs\n"
                "die = lambda *a, **k: os.kill(os.getpid(), signal.SIGKILL)\n"
                f"{target} = die\n"
                f"sys.argv = ['jobs.py', '--project', {str(self.project)!r}, *{list(args)!r}]\n"
                "jobs.main()\n")
        done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, -signal.SIGKILL, done.stdout + done.stderr)

    def only_job(self):
        code, rows = self.cli("list", "--json")
        self.assertEqual(len(rows), 1)
        return rows[0]

    # Starting

    def test_an_editing_job_works_in_its_own_copy_and_passes(self):
        (self.project / "notes.md").write_text("not committed\n")
        job = self.start("write('src/a.txt'); write('src/new file.txt')", checks=["cat src/a.txt", "true"],
                         process=True)
        self.assertEqual(Path(job["folder"]), self.home / ".cache/kerd/jobs" / job["id"])
        self.assertEqual(job["branch"], "kerd-job/" + job["id"])
        self.assertIn("uncommitted work (1 paths)", job["notes"][0])
        self.settled(job["id"])
        code, done = self.cli("collect", job["id"], process=True)
        self.assertEqual((code, done["state"]), (0, "passed"), done)
        self.assertEqual(done["changed"], ["src/a.txt", "src/new file.txt"])
        self.assertEqual([(c["exit_code"], c["last_lines"]) for c in done["check_results"]], [(0, ["changed"]), (0, [])])
        self.nothing_disposable_is_left()
        self.assertEqual((self.project / "src/a.txt").read_text(), "one\ntwo\nthree\nfour\n")
        git(self.project, "apply", "--check", done["patch"])
        git(self.project, "apply", done["patch"])
        self.assertEqual((self.project / "src/new file.txt").read_text(), "changed\n")
        self.assertEqual(git(self.project, "rev-parse", "main"), git(self.project, "rev-parse", job["branch"]))

    def test_the_record_is_private_and_shared_by_every_copy(self):
        job = self.start()
        self.settled(job["id"], project=job["folder"])
        self.cli("collect", job["id"], project=job["folder"])
        folder = self.project / ".git/kerd-jobs"
        self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700)
        for path in folder.iterdir():
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600, path)
        self.assertEqual(json.loads(self.record(job["id"]).read_text())["version"], 1)
        self.assertEqual(self.only_job()["id"], job["id"])

    def test_the_base_can_be_an_older_commit(self):
        first = git(self.project, "rev-parse", "HEAD").strip()
        (self.project / "src/a.txt").write_text("later\n")
        self.commit()
        job = self.start("write('src/seen', Path('src/a.txt').read_text())", extra=["--base", first])
        self.settled(job["id"])
        self.assertEqual(self.cli("collect", job["id"])[1]["changed"], ["src/seen"])
        self.assertEqual((Path(job["folder"]) / "src/seen").read_text(), "one\ntwo\nthree\nfour\n")

    def test_start_refuses_before_anything_is_made(self):
        cases = {"no allow": self.arguments(allow=()), "bad base": self.arguments(extra=["--base", "nowhere"]),
                 "base as option": self.arguments(extra=["--base=--all"]),
                 "provider": self.arguments(provider="nobody"), "name": self.arguments(name="a/../b"),
                 "option name": self.arguments(name="x;y"), "context": self.arguments(extra=["--context", "missing.md"]),
                 "model": self.arguments(extra=["--model", "a b"]),
                 "no time": self.arguments(extra=["--timeout", "0"]),
                 "not a time": self.arguments(extra=["--timeout", "nan"]),
                 "read-only allow": self.arguments(write=False, extra=["--allow", "src"]),
                 "read-only check": self.arguments(write=False, checks=["true"])}
        for path in ("", " ", ".", "/etc", "../x", "src/../../x", ".git", "src/.GIT/config", "a\nb", "src/.."):
            cases[f"allow {path!r}"] = self.arguments(allow=(path,))
        for label, args in cases.items():
            with self.subTest(label):
                code, answer = self.cli(*args)
                self.assertEqual((code, answer["status"]), (2, "error"), answer)
        self.assertEqual(self.cli("list", "--json"), (0, []))
        self.assertFalse((self.home / ".cache").exists())
        self.assertEqual(git(self.project, "branch", "--list", "kerd-job/*"), "")

    def test_an_allowed_path_that_leads_out_through_a_link_is_refused(self):
        os.symlink(self.temp, self.project / "away")
        self.commit()
        code, job = self.cli(*self.arguments(allow=("away",)))
        self.assertEqual((code, job["state"]), (1, "failed"))
        self.assertIn("leads out of the project", job["detail"])

    def test_two_starts_at_once_do_not_clash(self):
        command = [sys.executable, "-B", str(ROOT / "jobs.py"), "--project", str(self.project)]
        running = [subprocess.Popen(command + self.arguments("write('src/a.txt')" if write else "", write=write), stdout=subprocess.PIPE,
                                    text=True) for write in (True, True, True, False)]
        started = [json.loads(p.communicate(timeout=30)[0]) for p in running]
        self.assertEqual([p.returncode for p in running], [0] * 4, started)
        self.assertEqual(len({job["id"] for job in started}), 4)
        self.assertEqual(json.loads((self.home / ".cache/kerd/projects.json").read_text()), [str(self.project)])
        for job in started[:3]:
            self.settled(job["id"])
            self.assertEqual(self.cli("collect", job["id"])[1]["state"], "passed")

    def test_index_remembers_main_checkouts_from_concurrent_starts(self):
        other, linked = self.temp / "other", self.temp / "linked"
        git(self.project, "worktree", "add", "--quiet", "--detach", str(linked))
        git(self.project, "clone", "--quiet", "--local", str(self.project), str(other))
        using = [subprocess.Popen([sys.executable, "-B", str(ROOT / "jobs.py"), "--project", str(root),
                                   *self.arguments("", write=False)], stdout=subprocess.PIPE, text=True)
                 for root in (linked, other)]
        for child in using:
            output, _ = child.communicate(timeout=30)
            self.assertEqual(child.returncode, 0, output)
        paths = json.loads((self.home / ".cache/kerd/projects.json").read_text())
        self.assertCountEqual(paths, [str(self.project), str(other)])

    def test_unavailable_project_index_does_not_stop_a_job(self):
        cache = self.home / ".cache"
        cache.write_text("This path is a file.")
        code, job = self.cli(*self.arguments("", write=False))
        self.assertEqual(code, 0, job)
        self.assertIn(job["state"], ("running", "returned"))

    def test_a_held_index_lock_only_delays_a_job_briefly(self):
        path = jobs.project_index()
        path.parent.mkdir(parents=True)
        with path.with_suffix(".lock").open("wb") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            command = [sys.executable, "-B", str(ROOT / "jobs.py"), "--project", str(self.project),
                       *self.arguments("", write=False)]
            child = subprocess.run(command, capture_output=True, text=True, timeout=4)
            self.assertEqual(child.returncode, 0, child.stderr)
            self.assertIn(json.loads(child.stdout)["state"], ("running", "returned"))
            self.assertFalse(path.exists())

    def test_the_workers_page_is_short_and_says_what_it_must(self):
        (self.project / "notes.md").write_text("edited since\n")
        job = self.start("", allow=["src"] + [f"d{i}" for i in range(50)], checks=["one\ntwo", "true"],
                         extra=["--context", "src/a.txt", "notes.md"])
        reply = self.settled(job["id"])["reply"]
        page = reply.partition("Task:\n")[2].partition("The work.")[0]
        self.assertLess(len(page.splitlines()), 40)
        for part in ('"CLAUDE.md"', '"src/a.txt"', json.dumps(str(self.project / "notes.md")), '"d49"',
                     '"one\\ntwo"', "could not do, find"):
            self.assertIn(part, page)
        self.assertNotIn("AGENTS.md", page)
        self.assertIn("after 60 minutes", page)

    # Limits

    def test_every_kind_of_change_outside_is_caught(self):
        for name in ("edited", "deleted", "mode", "moved", "unwatched", "skipped", "staged", "undone", "committed"):
            (self.project / "other" / name).write_text(f"{name}\n")
        self.commit()
        in_the_folder = {
            "other/new": "write('other/new')",
            "other/edited": "write('other/edited')",
            "other/deleted": "os.remove('other/deleted')",
            "other/mode": "os.chmod('other/mode', 0o755)",
            "other/b.txt": "os.rename('src/b.txt', 'other/b.txt')",
            "other/moved": "git('mv', 'other/moved', 'src/moved')",
            "src2/x": "write('src2/x')",
            "src.txt": "write('src.txt')",
            "a b\nc": "write('a b\\nc')",
            "other/unwatched": "git('update-index', '--assume-unchanged', 'other/unwatched'); write('other/unwatched')",
            "other/skipped": "git('update-index', '--skip-worktree', 'other/skipped'); write('other/skipped')"}
        self.outside("; ".join(in_the_folder.values()), *in_the_folder)
        # Committed or staged, and then put back in the folder.
        self.outside("write('other/committed'); git('commit', '-qam', 'x'); git('checkout', 'HEAD~1', '.'); "
                     "write('other/staged'); write('other/undone'); git('add', '-A'); write('other/undone', 'undone\\n')",
                     "other/committed", "other/staged", "other/undone")
        self.outside("write('other/committed'); git('commit', '-qam', 'x'); git('checkout', '--detach', 'HEAD~1')",
                     "other/committed")

    def test_a_rename_lists_both_sides(self):
        self.assertEqual(self.outside("os.rename('src/b.txt', 'other/b.txt')", "other/b.txt")["changed"],
                         ["other/b.txt", "src/b.txt"])

    def test_links_out_of_the_copy(self):
        self.outside("os.symlink('/etc', 'src/link'); os.symlink('../../elsewhere', 'src/near')",
                     "src/link", "src/near")
        self.outside("os.symlink(os.path.abspath('src/a.txt'), 'src/link')", "src/link")
        self.outside("import shutil; shutil.rmtree('src'); os.symlink('/tmp', 'src')", "src")
        self.outside("os.symlink('/etc', 'src/link'); git('add', '-A'); git('commit', '-qm', 'x'); "
                     "os.remove('src/link')", "src/link")

    def test_a_link_inside_the_copy_and_one_already_there_are_fine(self):
        os.symlink("/etc", self.project / "old-link")
        self.commit()
        code, job = self.finish("os.symlink('a.txt', 'src/link')")
        self.assertEqual((code, job["state"], job["changed"]), (0, "passed", ["src/link"]))

    def test_an_allowed_file_does_not_allow_a_folder_in_its_place(self):
        self.outside("os.remove('src/a.txt'); write('src/a.txt/extra')", "src/a.txt/extra", allow=["src/a.txt"])
        code, job = self.finish("os.remove('src/a.txt'); write('src/a.txt/extra')", checks=["test -f src/a.txt/extra"])
        self.assertEqual((job["state"], job["changed"]), ("passed", ["src/a.txt", "src/a.txt/extra"]), job)
        code, job = self.finish("import shutil; shutil.rmtree('src'); os.symlink('other', 'src')", checks=["cat src/c.txt"])
        self.assertEqual((job["state"], job["changed"]), ("passed", ["src", "src/a.txt", "src/b.txt"]), job)

    def test_work_undone_in_the_folder_is_a_note_not_a_change(self):
        code, job = self.finish("write('src/a.txt'); git('add', '-A'); write('src/a.txt', 'one\\ntwo\\nthree\\nfour\\n'); "
                                "write('src/new')")
        self.assertEqual((job["state"], job["changed"]), ("passed", ["src/new"]))
        self.assertIn('not in the patch: "src/a.txt"', job["detail"])

    def test_a_repository_inside_the_copy_is_out_of_bounds(self):
        self.outside("git('init', '-q', 'src/inner'); write('src/inner/x')", "src/inner")
        self.outside("git('init', '-q', 'src/inner'); write('src/inner/x'); git('-C', 'src/inner', 'add', '-A'); "
                     "git('-C', 'src/inner', 'commit', '-qm', 'x'); git('add', '-A')", "src/inner")

    def test_a_copy_pointed_at_another_repository_is_uncertain(self):
        job = self.start("time.sleep(1); write('.git', 'gitdir: %s\\n')" % (self.project / ".git"))
        self.assertEqual(self.settled(job["id"])["state"], "uncertain")
        self.assertEqual(self.cli("collect", job["id"])[0], 2)

    def test_a_copy_replaced_after_it_returned_is_refused(self):
        job = self.start("write('src/a.txt')")
        self.settled(job["id"])
        folder = Path(job["folder"])
        folder.rename(folder.with_name("moved"))
        for replace in (lambda: folder.symlink_to(self.project), lambda: folder.symlink_to(folder.with_name("moved")),
                        lambda: git(self.temp, "clone", "-q", str(self.project), str(folder)), lambda: None):
            replace()
            for action in ("collect", "open"):
                with self.subTest(action=action):
                    self.assertEqual(self.cli(action, job["id"])[0], 2)
            if folder.is_symlink():
                folder.unlink()
            elif folder.exists():
                shutil.rmtree(folder)

    def test_ignored_files_are_a_note(self):
        code, job = self.finish("write('other/x.log'); write('cache/y'); "
                                "os.symlink('/etc', 'cache/link'); write('src/a.txt')")
        self.assertEqual((job["state"], job["changed"]), ("passed", ["src/a.txt"]))
        self.assertEqual(sorted(job["ignored"]), ["cache/", "other/x.log"])

    def test_every_kind_of_change_reaches_the_checks_and_the_project_through_the_patch(self):
        (self.project / "src/image").write_bytes(bytes(range(256)) * 8)
        (self.project / "src/gone").write_text("gone\n")
        self.commit()
        code, job = self.finish(
            "Path('src/a b\\nc').write_bytes(bytes(range(256))); os.rename('src/b.txt', 'src/moved'); "
            "Path('src/image').write_bytes(bytes(range(255, -1, -1)) * 8); os.chmod('src/a.txt', 0o755); "
            "os.remove('src/gone'); os.symlink('a.txt', 'src/link'); git('add', '-A'); git('commit', '-qm', 'x')",
            checks=["test -x src/a.txt && test ! -e src/gone && test ! -e src/b.txt && cat src/moved && readlink src/link",
                    f"cmp src/image {shlex.quote(str(self.home))}/.cache/kerd/jobs/job-????????/src/image"])
        self.assertEqual((job["state"], job["changed"]), ("passed", ["src/a b\nc", "src/a.txt", "src/b.txt", "src/gone",
                                                                     "src/image", "src/link", "src/moved"]), job)
        self.assertEqual(job["check_results"][0]["last_lines"], ["b", "a.txt"])
        git(self.project, "apply", job["patch"])
        self.assertEqual((self.project / "src/a b\nc").read_bytes(), bytes(range(256)))
        self.assertEqual((self.project / "src/image").read_bytes(), bytes(range(255, -1, -1)) * 8)
        self.assertTrue(os.access(self.project / "src/a.txt", os.X_OK))
        self.assertFalse((self.project / "src/b.txt").exists())

    def test_measuring_leaves_nothing_in_the_project(self):
        before = git(self.project, "count-objects")
        self.outside("write('src/a.txt'); write('large', 'x' * 100000)", "large")
        self.assertEqual(git(self.project, "count-objects"), before)

    # Checks

    def test_a_failing_check_keeps_its_own_exit_code_and_last_lines(self):
        code, job = self.finish("write('src/a.txt')", checks=["seq 1 100; echo bad >&2; exit 7", "true"])
        self.assertEqual((code, job["state"]), (1, "check_failed"))
        first, second = job["check_results"]
        self.assertEqual((first["exit_code"], first["last_lines"][-2:], len(first["last_lines"])), (7, ["100", "bad"], 20))
        self.assertEqual(second["exit_code"], 0)
        self.assertTrue(Path(job["patch"]).exists())

    def test_a_check_that_hangs_is_stopped_with_what_it_started(self):
        job = self.start("write('src/a.txt')")
        self.settled(job["id"])
        self.rewrite(job["id"], checks=["echo begun; sleep 60 & echo $! > ../child; wait", "sleep 60 & echo $! > ../left"])
        here = jobs.Jobs(self.project)
        here.check_seconds = 1
        begun = time.monotonic()
        done = here.collect(job["id"])
        self.assertLess(time.monotonic() - begun, 15)
        self.assertEqual(done["state"], "check_failed")
        self.assertEqual([(c["exit_code"], c["timed_out"]) for c in done["check_results"]], [(None, True), (0, False)])
        self.assertEqual(done["check_results"][0]["last_lines"][0], "begun")
        for name in ("child", "left"):
            pid = int((Path(job["folder"]).parent / name).read_text())
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    break
                time.sleep(0.05)
            else:
                self.fail(f"{name} outlived its check")

    def test_checks_run_in_a_clean_copy_that_holds_only_the_patch(self):
        code, job = self.finish(
            "write('src/a.txt'); write('src/x.log'); os.mkfifo('other/pipe'); os.mkdir('other/empty')",
            checks=["test ! -e src/x.log && test ! -e other/pipe && test ! -e other/empty && cat src/a.txt",
                    "echo made > other/made; echo again > src/a.txt", "pwd; git status --porcelain"])
        self.assertEqual((job["state"], job["changed"]), ("passed", ["src/a.txt"]), job)
        self.assertEqual(job["check_results"][0]["last_lines"], ["changed"])
        self.assertTrue(job["check_results"][2]["last_lines"][0].startswith(job["folder"] + "-check-"))
        self.assertFalse((Path(job["folder"]) / "other/made").exists())
        self.assertEqual((Path(job["folder"]) / "src/a.txt").read_text(), "changed\n")
        self.assertEqual(self.cli("collect", job["id"])[1]["state"], "passed")
        self.nothing_disposable_is_left()

    def test_what_the_worker_left_running_cannot_reach_a_check(self):
        begun, wrote = self.temp / "check-begun", self.temp / "wrote"
        late = ("import os, time, pathlib\n"
                f"while not os.path.exists({str(begun)!r}): time.sleep(0.02)\n"
                "pathlib.Path('src/a.txt').write_text('late'); pathlib.Path('other/race').write_text('late')\n"
                f"pathlib.Path({str(wrote)!r}).write_text('x')\n")
        code, job = self.finish(
            "import subprocess; write('src/a.txt'); "
            f"subprocess.Popen([sys.executable, '-c', {late!r}], start_new_session=True, "
            "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)",
            checks=[f"touch {shlex.quote(str(begun))}; for i in $(seq 200); do test -e {shlex.quote(str(wrote))} && break; "
                    f"sleep 0.05; done; test -e {shlex.quote(str(wrote))} && test ! -e other/race && cat src/a.txt"])
        self.assertEqual((job["state"], job["changed"]), ("passed", ["src/a.txt"]), job)
        self.assertEqual(job["check_results"][0]["last_lines"], ["changed"])
        self.assertIn("+changed", Path(job["patch"]).read_text())

    def test_a_patch_that_does_not_apply_fails_the_checks(self):
        job = self.start("write('src/a.txt')", checks=["true"])
        self.settled(job["id"])
        real = jobs.Jobs.save_patch
        with mock.patch.object(jobs.Jobs, "save_patch",
                               lambda here, job_id, patch: real(here, job_id, patch.replace(b"-one", b"-other"))):
            code, job = self.cli("collect", job["id"])
        self.assertEqual((code, job["state"], job["check_results"]), (1, "check_failed", None))
        self.assertIn("doesn't apply", job["detail"])
        self.nothing_disposable_is_left()

    def test_a_check_copy_that_cannot_be_removed_is_named(self):
        locked = "mkdir locked; touch locked/x; chmod 500 locked"
        code, job = self.finish("write('src/a.txt')", checks=[locked])
        left = Path(job["check_copy"])
        self.addCleanup((left / "locked").chmod, 0o700)
        self.assertEqual(job["state"], "passed")
        self.assertIn(f"could not be removed: {left}", job["detail"])

    def test_collecting_again_measures_again(self):
        code, job = self.finish("write('src/a.txt')", checks=["test ! -e src/bad"])
        self.assertEqual(job["state"], "passed")
        (Path(job["folder"]) / "src/bad").write_text("x")
        self.assertEqual(self.cli("collect", job["id"])[1]["state"], "check_failed")
        (Path(job["folder"]) / "bad").write_text("x")
        code, job = self.cli("collect", job["id"])
        self.assertEqual((job["state"], job["patch"], job["check_results"]), ("out_of_bounds", None, None))

    # Read-only jobs

    def test_a_read_only_job_runs_in_the_project_and_passes_when_nothing_changed(self):
        (self.project / "notes.md").write_text("not committed\n")
        (self.project / "extra").write_text("untracked\n")
        job = self.start(write=False)
        self.assertEqual((Path(job["folder"]), job["branch"], job["notes"]), (self.project, None, []))
        self.assertNotIn("before", job)
        self.settled(job["id"])
        self.commit()  # the same content, now committed, is not a change
        code, job = self.cli("collect", job["id"])
        self.assertEqual((code, job["state"]), (0, "passed"), job)

    def test_changes_during_a_read_only_job_are_named_and_do_not_fail_it(self):
        (self.project / "notes.md").write_text("not committed\n")
        code, job = self.finish("write('notes.md', 'again\\n'); os.remove('src/a.txt'); write('new')", write=False)
        self.assertEqual((code, job["state"]), (0, "passed"))
        self.assertEqual(job["changed"], ["new", "notes.md", "src/a.txt"])
        self.assertIn("doesn't show who changed them", job["detail"])

    def test_a_read_only_job_works_before_the_first_commit(self):
        shutil.rmtree(self.project / ".git")
        git(self.project, "init", "-q")
        self.assertEqual(self.finish(write=False)[1]["state"], "passed")
        self.assertEqual(self.cli(*self.arguments())[0], 2)

    # Crashes

    def test_a_crash_while_starting_reads_as_uncertain(self):
        for target in ("jobs.Jobs.make_copy", "jobs.ask.Bridge.run", "jobs.Jobs.follow"):
            with self.subTest(target):
                # The worker outlives the crash, and must not make the dead start look alive.
                self.crash(target, self.arguments("time.sleep(1); write('src/a.txt')"))
                job = self.only_job()
                self.assertEqual(job["state"], "uncertain")
                self.assertEqual(self.cli("open", job["id"])[0], 2)
                if target == "jobs.Jobs.follow":  # the worker did begin, and can be collected once it says so
                    deadline = time.monotonic() + 10
                    while self.cli("collect", job["id"])[0] == 2 and time.monotonic() < deadline:
                        time.sleep(0.05)
                    self.assertEqual(self.cli("status", job["id"])[1]["state"], "passed")
                else:
                    self.assertEqual(self.cli("collect", job["id"])[0], 2)
                    self.assertEqual(self.cli("status", job["id"])[1]["state"], "uncertain")
                self.record(job["id"]).unlink()

    def test_a_crash_before_the_first_record_launches_nothing(self):
        self.crash("jobs.Jobs.save", self.arguments())
        self.assertEqual(self.cli("list", "--json"), (0, []))
        self.assertFalse((self.home / ".cache").exists())

    def test_a_crash_while_collecting_reads_as_uncertain_and_can_be_collected_again(self):
        job = self.start("write('src/a.txt')", checks=["true"])
        self.settled(job["id"])
        for target in ("jobs.Jobs.limits", "jobs.Jobs.save_patch", "jobs.Jobs.check"):
            with self.subTest(target):
                self.crash(target, ["collect", job["id"]])
                self.assertEqual(self.cli("status", job["id"])[1]["state"], "uncertain")
                self.assertEqual(self.cli("collect", job["id"])[1]["state"], "passed")
                self.nothing_disposable_is_left()

    def test_a_collection_killed_during_a_check_can_be_collected_again(self):
        begun, wrote = self.temp / "check-begun", self.temp / "wrote"
        first = f"test -e {begun} || {{ touch {begun}; sleep 1.5; echo late > src/a.txt; touch {wrote}; }}; cat src/a.txt"
        job = self.start("write('src/a.txt')", checks=[first])
        self.settled(job["id"])
        collector = subprocess.Popen([sys.executable, "-B", str(ROOT / "jobs.py"), "--project", str(self.project),
                                      "collect", job["id"]], stdout=subprocess.DEVNULL)
        deadline = time.monotonic() + 10
        while not begun.exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertTrue(self.cli("status", job["id"])[1]["collecting"])
        code, refused = self.cli("open", job["id"])
        self.assertEqual(code, 2)
        self.assertIn("being collected", refused["error"])
        collector.kill()
        collector.wait(10)
        stopped = self.cli("status", job["id"])[1]
        self.assertEqual(stopped["state"], "uncertain")
        self.assertTrue(Path(stopped["check_copy"]).is_dir())
        code, done = self.cli("collect", job["id"])
        self.assertEqual((done["state"], done["check_results"][0]["last_lines"]), ("passed", ["changed"]), done)
        while not wrote.exists() and time.monotonic() < deadline:  # the first check, still running
            time.sleep(0.02)
        self.assertTrue(wrote.exists())
        self.assertEqual((Path(job["folder"]) / "src/a.txt").read_text(), "changed\n")
        self.nothing_disposable_is_left()

    def test_a_worker_past_its_time_limit_reads_as_failed(self):
        job = self.start("time.sleep(30)", extra=["--timeout", "0.01"])
        self.assertEqual(job["timeout_minutes"], 0.01)
        done = self.settled(job["id"])
        self.assertEqual((done["state"], done["detail"]), ("failed", "Stopped at its time limit of 0.01 minutes"))

    def test_a_worker_that_is_killed_reads_as_uncertain(self):
        job = self.start("time.sleep(30)")
        result = Path(job["folder"], git(job["folder"], "rev-parse", "--git-dir").strip(),
                      "cross-llm/requests", job["id"], "result.json")
        deadline = time.monotonic() + 10
        while "process_id" not in (worker := json.loads(result.read_text())) and time.monotonic() < deadline:
            time.sleep(0.02)
        os.kill(worker["owner_pid"], signal.SIGKILL)
        os.killpg(worker["process_id"], signal.SIGKILL)
        # Even when another process has since been given its number.
        time.sleep(0.1)
        result.write_text(json.dumps({**worker, "owner_pid": os.getpid()}))
        self.assertEqual(self.settled(job["id"])["state"], "uncertain")

    def test_a_worker_that_fails_reads_as_failed(self):
        job = self.start("sys.exit(3)")
        self.assertEqual(self.settled(job["id"])["state"], "failed")
        self.assertEqual(self.cli("collect", job["id"])[0], 2)
        self.assertEqual(self.cli("open", job["id"])[0], 2)

    def test_a_start_that_cannot_make_its_copy_reads_as_failed(self):
        (self.home / ".cache").write_text("in the way")
        code, job = self.cli(*self.arguments())
        self.assertEqual((code, job["state"]), (1, "failed"))

    def test_collect_refuses_while_the_worker_runs(self):
        job = self.start("time.sleep(1)")
        code, answer = self.cli("collect", job["id"])
        self.assertEqual(code, 2)
        self.assertIn("running", answer["error"])
        self.assertEqual(self.cli("open", job["id"])[0], 2)
        self.settled(job["id"])

    # Looking

    def test_a_note_is_saved_during_collection_without_changing_the_job_record(self):
        job_id = self.start(checks=["true"])["id"]
        self.settled(job_id)
        self.assertEqual(self.only_job()["unread_notes"], 0)
        real_check = jobs.Jobs.check
        message = "Use the smaller change.\nKeep the old format."

        def check(store, command, folder):
            before = self.record(job_id).read_bytes()
            self.assertTrue(json.loads(before)["collecting"])
            done = subprocess.run([sys.executable, "-B", str(ROOT / "jobs.py"), "--project", str(self.project),
                                   "note", job_id, "--text", message], capture_output=True, text=True, timeout=3)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertEqual(self.record(job_id).read_bytes(), before)
            return real_check(store, command, folder)

        with mock.patch.object(jobs.Jobs, "check", check):
            code, record = self.cli("collect", job_id)
        self.assertEqual((code, record["state"]), (0, "passed"), record)
        self.assertNotIn("person_notes", record)
        notes = json.loads(self.record(job_id).with_suffix(".notes").read_text())
        self.assertEqual([(n["text"], n["read_at"]) for n in notes], [(message, None)])
        self.assertEqual(self.only_job()["unread_notes"], 1)

    def test_notes_are_oldest_first_across_jobs_and_mark_only_those_printed(self):
        first = self.start(name="first")["id"]
        second = self.start(name="second")["id"]
        for job_id, note in ((second, "earlier"), (first, "next"), (second, "last")):
            self.assertEqual(self.cli("note", job_id, "--text", note)[0], 0)
        code, rows = self.cli("notes", "--unread")
        self.assertEqual(code, 0)
        self.assertEqual([(r["id"], r["name"], r["text"]) for r in rows],
                         [(second, "second", "earlier"), (first, "first", "next"), (second, "second", "last")])
        self.assertTrue(all(r["read_at"] is None for r in rows))
        self.assertEqual(self.cli("notes", "--unread", "--mark-read"), (0, rows))
        self.assertEqual(self.cli("notes", "--unread"), (0, []))
        _, seen = self.cli("notes")
        self.assertTrue(all(r["read_at"] for r in seen))
        self.assertEqual(self.cli("note", first, "--text", "new")[0], 0)
        code, marked = self.cli("notes", "--unread", "--mark-read")
        self.assertEqual((code, [r["text"] for r in marked]), (0, ["new"]))
        self.assertEqual(self.cli("notes")[1][:3], seen)
        self.assertEqual([r["unread_notes"] for r in self.cli("list", "--json")[1]], [0, 0])
        self.record(first).with_suffix(".notes").write_text("{")
        with contextlib.redirect_stderr(io.StringIO()) as warning:
            self.assertEqual(self.cli("notes"), (0, [r for r in seen if r["id"] == second]))
        self.assertIn(first, warning.getvalue())
        self.assertEqual(self.cli("status", first)[0], 0)
        self.settled(first)
        self.settled(second)

    def test_invalid_notes_do_not_change_the_record(self):
        job = self.start()["id"]
        self.settled(job)
        old = self.record(job).read_bytes()
        for message in ("", " \n ", "字" * 2001):
            with self.subTest(length=len(message)):
                self.assertEqual(self.cli("note", job, "--text", message)[0], 2)
                self.assertEqual(self.record(job).read_bytes(), old)
        self.assertEqual(self.cli("note", "missing", "--text", "A note")[0], 2)
        self.assertEqual(self.cli("note", job, "--text", "字" * 2000)[0], 0)

    def test_notes_that_could_not_be_printed_stay_unread(self):
        job = self.start()["id"]
        self.settled(job)
        self.cli("note", job, "--text", "Read this")
        with self.assertRaises(BrokenPipeError), jobs.Jobs(self.project).notes(unread=True, mark_read=True) as rows:
            self.assertEqual(len(rows), 1)
            raise BrokenPipeError
        self.assertEqual(self.cli("notes", "--unread")[1], rows)
        store = jobs.Jobs(self.project)
        with store.notes(unread=True, mark_read=True) as rows:
            self.assertEqual([row["text"] for row in rows], ["Read this"])
            store.note(job, "Arrived while printing")
        self.assertEqual([row["text"] for row in self.cli("notes", "--unread")[1]], ["Arrived while printing"])

    def test_concurrent_notes_do_not_overwrite_each_other(self):
        job = self.start()["id"]
        command = [sys.executable, "-B", str(ROOT / "jobs.py"), "--project", str(self.project), "note", job, "--text"]
        processes = [subprocess.Popen([*command, str(i)], stdout=subprocess.PIPE, text=True) for i in range(5)]
        for process in processes:
            process.communicate(timeout=30)
            self.assertEqual(process.returncode, 0)
        self.assertEqual({row["text"] for row in self.cli("notes", "--unread")[1]}, set("01234"))
        self.assertEqual(self.settled(job)["id"], job)

    def test_list_is_newest_first_and_reads_plainly(self):
        first, second = self.start(name="first"), self.start(name="second")
        self.settled(first["id"])
        self.settled(second["id"])
        good = json.loads(self.record(first["id"]).read_text())
        for name, content in {"cut": "{", "array": "[]", "empty": "{}", "text": '"x"', "date": json.dumps(
                {**good, "id": "date", "created_at": "x"}), "type": json.dumps({**good, "id": "type", "why": 5})}.items():
            self.record(name).write_text(content)
        rows = self.cli("list", "--json")[1]
        self.assertEqual([row["name"] for row in rows], ["second", "first"] + [None] * 6)
        self.assertEqual({row["state"] for row in rows[2:]}, {"uncertain"})
        self.assertIsInstance(rows[0]["seconds"], int)
        plain = subprocess.run([sys.executable, "-B", str(ROOT / "jobs.py"), "--project", str(self.project), "list"],
                               capture_output=True, text=True, timeout=30)
        lines = plain.stdout.splitlines()
        self.assertEqual((plain.returncode, len(lines)), (0, 9))
        for part in ("second", "codex", "m-1", "medium", "returned", "it has room"):
            self.assertIn(part, lines[1])

    def test_open_gives_each_provider_the_access_it_had(self):
        settings = shlex.quote('{"permissions":{"allow":[]},"allowNonWorkspaceAccess":false}')
        tools = {True: "Read,Glob,Grep,Edit,Write", False: "Read,Glob,Grep"}
        allowed = {True: "'Read,Glob,Grep,Edit(./**),Write(./**)'", False: "Read,Glob,Grep"}
        for provider in ("codex", "claude", "gemini"):
            for write in (True, False):
                with self.subTest(provider=provider, write=write):
                    job = self.start(provider=provider, write=write)
                    done = self.settled(job["id"])
                    self.assertEqual(done["state"], "returned", done)
                    session = done["session_id"]
                    command = {
                        "codex": f"codex resume {session} --sandbox {'workspace-write' if write else 'read-only'}",
                        "claude": f"claude --permission-mode dontAsk --tools {tools[write]} --allowedTools {allowed[write]} "
                                  f"--strict-mcp-config --model m-1 --effort medium --resume {session}",
                        "gemini": f"agy --mode {'accept-edits' if write else 'plan'} --sandbox --settings {settings} "
                                  f"--no-server --model m-1-medium --conversation {session}"}[provider]
                    code, answer = self.cli("open", job["id"])
                    self.assertEqual((code, answer["command"]), (0, f"cd {shlex.quote(job['folder'])} && {command}"))
        self.rewrite(job["id"], provider="nobody")
        self.assertEqual(self.cli("open", job["id"])[0], 2)

    def test_a_claude_worker_runs_the_same_way(self):
        code, job = self.finish("write('src/a.txt')", provider="claude", process=True)
        self.assertEqual((job["state"], job["changed"]), ("passed", ["src/a.txt"]))

    def test_unknown_and_unsafe_ids_are_refused(self):
        for job_id in ("nothing", "../../config", ""):
            for action in ("status", "collect", "open"):
                with self.subTest(job_id=job_id, action=action):
                    self.assertEqual(self.cli(action, job_id)[0], 2)

    def test_git_settings_left_by_a_hook_do_not_misdirect_it(self):
        with mock.patch.dict(os.environ, {"GIT_DIR": str(self.temp / "nowhere"), "GIT_INDEX_FILE": "nothing"}):
            job = self.start("write('src/a.txt')", process=True)
        self.settled(job["id"])
        self.assertEqual(self.cli("collect", job["id"])[1]["state"], "passed")


if __name__ == "__main__":
    unittest.main()
