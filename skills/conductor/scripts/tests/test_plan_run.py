"""Plan runs with a controlled clock, fake jobs and throwaway Git repositories."""

import contextlib
from datetime import datetime, timedelta, timezone
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
import plan_run as run


START = datetime(2036, 1, 1, tzinfo=timezone.utc)
PASS = '{"verdict":"pass","findings":["Keep this finding."]}'
CLAUDE = {"provider": "claude", "model": "opus", "effort": "high"}
CODEX = {"provider": "codex", "model": "gpt-6.2-sol", "effort": "medium"}
GEMINI = {"provider": "gemini", "model": "gemini-helium", "effort": "medium"}


def git(folder, *args):
    return run.git_line(folder, *args)


class Clock:
    def __init__(self):
        self.time = START
        self.sleeps = []

    def now(self):
        return self.time

    def after(self, minutes):
        return (START + timedelta(minutes=minutes)).isoformat()

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.time += timedelta(seconds=seconds)


def row(provider, verdict="yes", **extra):
    return {"provider": provider, "now": verdict, "why": "fixture: " + verdict, "week_left": 80, **extra}


def piece(ident, *, builders=(CODEX,), reviewers=(CLAUDE,), after=(), tries=2, minutes=1, checks=("true",)):
    return {"id": ident, "title": "Piece " + ident, "step": f"steps/{ident}.md", "allow": ["out"],
            "context": ["base.txt"], "after": list(after), "checks": list(checks), "tries": tries, "minutes": minutes,
            "builders": list(builders), "reviewers": list(reviewers)}


def check(command, folder):
    result = subprocess.run(["/bin/sh", "-c", command], cwd=folder, capture_output=True, text=True, timeout=5)
    return {"command": command, "exit_code": result.returncode, "timed_out": False,
            "last_lines": (result.stdout + result.stderr).splitlines()[-20:]}


class FakeJobs:
    """A disk-backed fake of Jobs' public methods, so a killed runner loses none of its jobs."""

    def __init__(self, folder, case):
        self.folder, self.case = folder, case

    def start(self, name, provider, model, effort, role, prompt, why, **options):
        ident = re.search(r"^PIECE (\S+)$", prompt, re.MULTILINE)[1]
        previous = [job for job in self.case.jobs if job["piece"] == ident and job["role"] == role]
        scripts = self.case.answers.get((ident, role), [])
        script = scripts[len(previous)] if len(previous) < len(scripts) else {}
        path = self.case.jobs_dir / f"{name}-fixture.json"
        patch = self.case.jobs_dir / (name + ".patch")
        modified = f"out/{ident}"
        patch.write_bytes((f"diff --git a/{modified} b/{modified}\nnew file mode 100644\n"
                           f"--- /dev/null\n+++ b/{modified}\n@@ -0,0 +1 @@\n+{ident}\n").encode())
        if "patch" in script:
            patch.write_bytes(script["patch"].encode())
        job = {"id": path.stem, "name": name, "piece": ident, "role": role, "provider": provider, "model": model,
               "effort": effort, "state": "running", "folder": str(self.folder), "prompt": prompt, "why": why,
               "detail": None, "result_state": "passed", "polls": 0, "running_polls": 0,
               "reply": PASS if role == "reviewer" else "Finished the task.", "options": options,
               "at": self.case.clock.now().isoformat(), "patch": str(patch), "changed": [modified] if role == "builder" else [],
               "check_results": [{"command": command.strip(), "exit_code": 0, "last_lines": ["build evidence"]}
                                 for command in options.get("checks", [])]}
        job.update({key: value for key, value in script.items() if key != "patch"})
        self.save(job)
        if self.case.start_hook:
            self.case.start_hook(job)
        return job

    def save(self, job):
        run.atomic(self.case.jobs_dir / (job["id"] + ".json"), json.dumps(job))

    def load(self, ident):
        return json.loads((self.case.jobs_dir / (ident + ".json")).read_text())

    def list(self):
        return self.case.jobs

    def status(self, ident):
        job = self.load(ident)
        if self.case.poll_hook:
            self.case.poll_hook(job)
        if job["state"] == "running":
            job["polls"] += 1
            if job["polls"] > job["running_polls"]:
                job["state"] = job.get("return_state", "returned")
            self.save(job)
        return job

    def collect(self, ident):
        job = self.load(ident)
        if job["state"] != "returned" and job.get("stopped") != "collecting":
            raise AssertionError(f"Collected {ident} twice or before it returned.")
        job["state"] = job["result_state"]
        job.pop("stopped", None)
        self.save(job)
        if self.case.collect_hook:
            self.case.collect_hook(job)
        return job

    def cancel(self, job):
        job["state"] = "failed"
        job["detail"] = "Cancelled fixture."
        job["cancelled"] = True
        job["worker_status"] = "cancelled"
        self.save(job)


class Case:
    def __init__(self, folder, template):
        self.root = folder
        self.project = folder / "project"
        shutil.copytree(template, self.project)
        self.runs = folder / "runs"
        self.jobs_dir = folder / "fake-jobs"
        self.jobs_dir.mkdir()
        self.source = folder / "plan.json"
        (folder / "steps").mkdir()
        self.clock = Clock()
        self.answers = {}
        self.records = run.Records(self.project)
        self.reads = []
        self.reader = lambda: [row(provider) for provider in ("codex", "claude", "gemini")]
        self.start_hook = self.poll_hook = self.collect_hook = None

    @property
    def jobs(self):
        return sorted((json.loads(path.read_text()) for path in self.jobs_dir.glob("*.json")),
                      key=lambda job: (job["at"], Path(self.jobs_dir / (job["id"] + ".json")).stat().st_mtime_ns))

    def plan(self, *pieces, minutes=180, **extra):
        result = {"version": 1, "title": "Agreed plan", "base": "main", "end": self.clock.after(minutes),
                  "final_checks": ["printf 'final evidence\\n'"], "pieces": list(pieces), **extra}
        for spec in pieces:
            path = self.root / spec["step"]
            path.write_text(f"PIECE {spec['id']}\nUse the base file.\n\n## Right looks like\nExact example.\n")
        self.source.write_text(json.dumps(result), encoding="utf-8")
        return result

    def create(self):
        validated = run.read_plan(self.project, self.source, self.clock.now)
        self.records.directory.mkdir(mode=0o700, exist_ok=True)
        return self.records.create(validated, self.clock.now, self.runs)["id"]

    def make_jobs(self, folder):
        return FakeJobs(folder, self)

    def capacity(self):
        self.reads.append(self.clock.now())
        return self.reader()

    def runner(self, ident, **extra):
        options = {"clock": self.clock.now, "pause": self.clock.sleep, "reader": self.capacity,
                   "jobs": self.make_jobs, "cancel": self.make_jobs(self.project).cancel, "check": check, **extra}
        return run.Runner(self.records, self.records.load(ident), **options)

    def finish(self, **options):
        ident = self.create()
        self.runner(ident, **options).run()
        return self.records.load(ident)


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="kerd-plan-fixture-")
        cls.addClassCleanup(temp.cleanup)
        git_path = git(SCRIPTS, "--exec-path")
        environment = mock.patch.dict(os.environ, {"PATH": git_path + os.pathsep + os.environ["PATH"],
                                                    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
        environment.start()
        cls.addClassCleanup(environment.stop)
        cls.template = Path(temp.name).resolve() / "template"
        cls.template.mkdir()
        git(cls.template, "init", "-q", "-b", "main")
        git(cls.template, "config", "user.name", "Plan Fixture")
        git(cls.template, "config", "user.email", "plan@example.invalid")
        (cls.template / "base.txt").write_text("agreed base\n")
        git(cls.template, "add", "base.txt")
        git(cls.template, "commit", "-qm", "base")

    def setUp(self):
        home = tempfile.TemporaryDirectory(prefix="kerd-plan-home-")
        self.addCleanup(home.cleanup)
        environment = mock.patch.dict(os.environ, {"HOME": home.name})
        environment.start()
        self.addCleanup(environment.stop)

    def case(self):
        temp = tempfile.TemporaryDirectory(prefix="kerd-plan-test-")
        self.addCleanup(temp.cleanup)
        return Case(Path(temp.name).resolve(), self.template)

    def test_all_validation_errors_are_reported_before_creating_anything(self):
        c = self.case()
        spec = c.plan(piece("duplicate"), piece("loop"), piece("other"))
        spec.update(version=True, title="", base="absent", end=c.clock.after(-1), final_checks=[],
                    practice_limits={"other": {"jobs": 0, "minutes": False}})
        a, b, third = spec["pieces"]
        a.update(checks=[], after=["loop", "missing"], allow=["../escape"], minutes=True, tries=0,
                 reviewers=[CODEX], builders=[CODEX])
        b.update(after=["duplicate"])
        third.update(id="duplicate", title="", context=["/somewhere"])
        a["builders"] = [CODEX, {"provider": "other", "model": "bad model", "effort": ""}]
        third["reviewers"] = [{**GEMINI, "model": "gemini-4-carbon", "effort": "xhigh"}]
        spec["pieces"].append({**third, "id": "bad/id", "step": "/step.md"})
        (c.root / a["step"]).write_text("```md\n## Right looks like\n```\n")
        (c.root / b["step"]).unlink()
        c.source.write_text(json.dumps(spec))
        output = io.StringIO()
        with mock.patch.object(run, "now", c.clock.now), contextlib.redirect_stderr(output):
            self.assertEqual(run.main(["--project", str(c.project), "start", str(c.source)]), 2)
        for part in ("version must be 1", "needs a title", "branch or commit", "end time has passed",
                     "Final checks must be a nonempty list", "unknown provider", "positive whole number of jobs",
                     "practice limit", "needs a '## Right looks like' heading", "could not be read",
                     "context path", "allow path", "positive whole number of tries", "number of minutes",
                     "no reviewer from another provider", "id 'duplicate' repeats", "invalid id", "step path relative",
                     "unknown after piece 'missing'", "Circular after", "invalid model name",
                     "invalid effort", "does not support xhigh"):
            with self.subTest(part=part):
                self.assertIn(part, output.getvalue())
        self.assertFalse(c.records.directory.exists())
        self.assertFalse(c.runs.exists())
        self.assertEqual(git(c.project, "branch", "--list", "kerd-run/*"), "")

    def test_validation_enforces_offset_types_repeat_fields_and_base_context(self):
        c = self.case()
        spec = c.plan(piece("a"))
        spec["end"] = "2036-01-01T10:00"
        spec["pieces"][0]["context"] = ["untracked", "base.txt"]
        spec["pieces"][0]["checks"] = [0, " ", "true"]
        spec["pieces"][0]["after"] = [4]
        (c.project / "untracked").write_text("local work")
        c.source.write_text('{"title":"repeat",' + json.dumps(spec)[1:])
        with self.assertRaises(run.InvalidPlan) as caught:
            c.create()
        for message in ("repeats the field", "with an offset", "was not found in the base",
                        "entry 1, must be nonempty", "entry 2, must be nonempty", "invalid after id"):
            self.assertIn(message, str(caught.exception))

    def test_plan_steps_and_branch_are_snapshots_and_commits_have_configured_identity(self):
        c = self.case()
        spec = c.plan(piece("later", after=("first",)), piece("first"), piece("last"))
        original = c.source.read_text()
        ident = c.create()
        branch_base = git(c.project, "rev-parse", "main")
        git(c.project, "commit", "-qm", "new tip", "--allow-empty")
        new_main = git(c.project, "rev-parse", "main")
        c.source.write_text("{}")
        for item in spec["pieces"]:
            (c.root / item["step"]).write_text("EDITED AFTER START")
        (c.project / "base.txt").write_text("uncommitted work")
        c.runner(ident).run()
        record = c.records.load(ident)
        self.assertEqual(record["plan_text"], original)
        self.assertEqual([job["piece"] for job in c.jobs if job["role"] == "builder"], ["first", "later", "last"])
        for job in c.jobs:
            self.assertIn("Exact example.", job["prompt"])
            self.assertNotIn("EDITED AFTER START", job["prompt"])
            if job["role"] == "reviewer":
                self.assertNotIn("write", job["options"])
                self.assertEqual(job["folder"], record["worktree"])
                self.assertIn("Build check results\ntrue — passed\nbuild evidence", job["prompt"])
                self.assertIn("Patch\ndiff --git", job["prompt"])
                # A real reviewer (2026-12-24) looked for the new file, didn't find it and sent good work back.
                self.assertIn("It is not applied yet", job["prompt"])
                self.assertIn('Use "pass" only when every example', job["prompt"])
        self.assertEqual(c.jobs[0]["options"]["base"], branch_base)
        self.assertEqual(git(c.project, "rev-parse", "main"), new_main)
        self.assertEqual((c.project / "base.txt").read_text(), "uncommitted work")
        path = Path(record["worktree"])
        self.assertEqual(git(path, "log", "-3", "--format=%an <%ae>%n%B"),
                         ("Plan Fixture <plan@example.invalid>\nComplete plan piece last\n\n"
                          "Plan Fixture <plan@example.invalid>\nComplete plan piece later\n\n"
                          "Plan Fixture <plan@example.invalid>\nComplete plan piece first\n"))
        report = c.records.path(ident, ".md").read_text()
        self.assertIn("## Done\n\n- Piece later\n- Piece first\n- Piece last", report)
        self.assertIn("Keep this finding.", report)
        self.assertIn("final evidence", report)
        self.assertTrue(all(state["state"] == "done" for state in record["pieces"].values()))

    def test_selects_the_first_builder_with_room_and_never_its_provider_for_review(self):
        c = self.case()
        c.plan(piece("a", builders=(CODEX, CLAUDE), reviewers=(CLAUDE, GEMINI, CODEX)))
        with (c.root / "steps/a.md").open("a") as step:
            step.write("Gemini data: approved\n")
        c.reader = lambda: [row("codex", "wait"), row("claude"), row("gemini")]
        record = c.finish()
        self.assertEqual([(job["provider"], job["role"]) for job in c.jobs],
                         [("claude", "builder"), ("gemini", "reviewer")])
        self.assertEqual(len(c.reads), 2)
        when = record["events"]
        self.assertEqual([e["role"] for e in when if e["kind"] == "switch"], ["builder", "reviewer"])
        self.assertTrue(any("would review its own provider" in e["why"] for e in when))
        self.assertEqual(record["pieces"]["a"]["state"], "done")

    def test_fallback_order_and_small_job_limit(self):
        for answer, minutes, expected in (("yes", 5, "gemini"), ("save", 5, "codex"), ("save", 31, "gemini")):
            with self.subTest(answer=answer, minutes=minutes):
                c = self.case()
                c.plan(piece("a", builders=(CODEX, GEMINI), minutes=minutes))
                with (c.root / "steps/a.md").open("a") as step:
                    step.write("Gemini data: public\n")
                c.reader = lambda: [row("codex", "small only"), row("gemini", answer), row("claude", "use first")]
                record = c.finish()
                self.assertEqual(c.jobs[0]["provider"], expected)
                self.assertEqual(record["pieces"]["a"]["state"], "done")

    def test_save_is_used_before_sleeping_for_a_reset(self):
        c = self.case()
        c.plan(piece("a"))
        c.reader = lambda: [row("claude"), row("codex", "save", week_resets=c.clock.after(3))
                            if c.clock.now().isoformat() < c.clock.after(3) else row("codex")]
        record = c.finish()
        self.assertEqual(c.jobs[0]["at"], c.clock.after(0))
        self.assertFalse(any(e["kind"] == "sleep" for e in record["events"]))

    def test_there_must_be_an_independent_reviewer_before_a_build_can_start(self):
        c = self.case()
        c.plan(piece("a", reviewers=(CODEX, CLAUDE)))
        c.reader = lambda: [row("codex", week_left=19), row("claude", "unknown")]
        record = c.finish()
        self.assertFalse(c.jobs)
        self.assertIn("below 20%", str(record["events"]).lower())
        self.assertIn("no independent reviewer", str(record["events"]).lower())
        self.assertEqual([e["until"] for e in record["events"] if e["kind"] == "sleep"][:2],
                         [c.clock.after(0.5), c.clock.after(1.5)])
        self.assertEqual(record["pieces"]["a"]["state"], "pending")
        self.assertEqual(len(record["final_checks"]), 1)

    def test_a_model_limit_can_disqualify_a_model_with_room_at_its_provider(self):
        c = self.case()
        c.plan(piece("a", builders=(CLAUDE, {**CLAUDE, "model": "sonnet"}), reviewers=(CODEX,)))
        c.reader = lambda: [row("claude", models=[{"name": "Opus", "left": 5, "resets": c.clock.after(20)}]),
                            row("codex")]
        record = c.finish()
        self.assertEqual(c.jobs[0]["model"], "sonnet")
        self.assertTrue(any("model limit" in e["why"] for e in record["events"]))

    def test_gemini_does_not_get_private_material_without_an_explicit_decision(self):
        c = self.case()
        c.plan(piece("a", builders=(GEMINI, CODEX)))
        with self.assertRaisesRegex(run.InvalidPlan, "Gemini data: public.*Gemini data: approved"):
            c.finish()
        c.plan(piece("a", reviewers=(CODEX, GEMINI, {**CLAUDE, "model": "fable"})))
        with self.assertRaises(run.InvalidPlan) as caught:
            c.finish()
        self.assertIn("Fable usage credits: approved", str(caught.exception))
        self.assertIn("no reviewer from another provider", str(caught.exception))
        output = io.StringIO()
        with contextlib.redirect_stdout(output), self.assertRaises(SystemExit):
            run.main(["start", "--help"])
        for line in ("Gemini data: public", "Gemini data: approved", "Fable usage credits: approved"):
            self.assertIn(line, " ".join(output.getvalue().split()))

    def test_practice_limit_forces_one_builder_switch_and_one_sleep(self):
        c = self.case()
        c.plan(piece("a"), piece("b", builders=(CODEX, GEMINI)), piece("c"),
               practice_limits={"codex": {"jobs": 1, "minutes": 6}})
        with (c.root / "steps/b.md").open("a") as step:
            step.write("Gemini data: public\n")
        record = c.finish()
        self.assertEqual([job["provider"] for job in c.jobs if job["role"] == "builder"], ["codex", "gemini", "codex"])
        sleeps = [e for e in record["events"] if e["kind"] == "sleep"]
        self.assertEqual(len(sleeps), 1)
        self.assertIn("practice limit", sleeps[0]["why"])
        self.assertEqual(sleeps[0]["until"], c.clock.after(6))
        switched_away = next(e for e in record["events"] if e["kind"] == "switch" and e["piece"] == "b")
        self.assertIn("practice limit", switched_away["why"])
        self.assertEqual(c.jobs[-1]["at"], c.clock.after(6))

    def test_capacity_is_read_again_when_a_reset_arrives_early_or_moves_later(self):
        for early in (True, False):
            with self.subTest(early=early):
                c = self.case()
                c.plan(piece("a"), minutes=40)
                def capacity():
                    minutes = (c.clock.now() - START).total_seconds() / 60
                    reset = 25 if early or minutes >= 5 else 5
                    available = minutes >= (7 if early else 25)
                    return [row("claude"), row("codex") if available else
                            row("codex", "wait", short_resets=c.clock.after(reset))]
                c.reader = capacity
                record = c.finish()
                scheduled = [at for e in record["events"] if e["kind"] == "sleep" for at in e["wakeups"]]
                self.assertEqual(scheduled, [c.clock.after(m) for m in ([10] if early else [5, 15, 25])])
                self.assertEqual(c.jobs[0]["at"], c.clock.after(10 if early else 25))

    def test_stale_reading_gets_retried_before_starting_jobs(self):
        c = self.case()
        c.plan(piece("a"))
        def capacity():
            if len(c.reads) == 1:
                c.clock.sleep(301)
            return [row("claude"), row("codex")]
        c.reader = capacity
        record = c.finish()
        self.assertEqual(c.jobs[0]["at"], (START + timedelta(seconds=331)).isoformat())
        self.assertTrue(any("over five minutes" in event["why"] for event in record["events"]))

    def test_a_reset_that_leaves_too_little_time_stops_without_sleeping(self):
        c = self.case()
        c.plan(piece("a", minutes=15), minutes=35)
        c.reader = lambda: [row("codex", "wait", short_resets=c.clock.after(6)), row("claude")]
        record = c.finish()
        self.assertFalse(c.jobs)
        self.assertFalse(c.clock.sleeps)
        self.assertIn("needs a suitable builder", record["finish_reason"])

    def test_attempts_use_facts_and_two_failed_jobs_cool_down_that_provider(self):
        c = self.case()
        c.plan(piece("a", builders=(CODEX, GEMINI), tries=3))
        with (c.root / "steps/a.md").open("a") as step:
            step.write("Gemini data: approved\n")
        c.answers[("a", "builder")] = [
            {"result_state": "out_of_bounds", "out_of_bounds": {"outlier": "outside the allowed paths"}},
            {"result_state": "check_failed", "check_results": [
                {"command": "test something", "exit_code": 7, "last_lines": ["line 1", "actual failure"]}]}]
        record = c.finish()
        builds = [job for job in c.jobs if job["role"] == "builder"]
        self.assertEqual([job["provider"] for job in builds], ["codex", "codex", "gemini"])
        self.assertIn("'outlier': outside the allowed paths", builds[1]["prompt"])
        self.assertIn("test something — failed (exit 7)\nline 1\nactual failure", builds[2]["prompt"])
        self.assertEqual(record["providers"]["codex"]["until"], c.clock.after(30))
        self.assertEqual(record["pieces"]["a"]["state"], "done")

    def test_empty_patch_or_exhausted_tries_parks_only_that_piece(self):
        c = self.case()
        c.plan(piece("a", tries=1), piece("b", after=("a",)), piece("c"))
        c.answers[("a", "builder")] = [{"changed": []}]
        record = c.finish()
        self.assertEqual([job["piece"] for job in c.jobs], ["a", "c", "c"])
        self.assertIn("changed nothing", record["pieces"]["a"]["reason"])
        self.assertEqual(record["pieces"]["b"]["state"], "pending")
        self.assertEqual(record["pieces"]["c"]["state"], "done")

    def test_oversize_patch_parks_before_review(self):
        c = self.case()
        c.plan(piece("a"))
        c.answers[("a", "builder")] = [{"patch": "x" * (run.PATCH_BYTES + 1)}]
        record = c.finish()
        self.assertEqual([job["role"] for job in c.jobs], ["builder"])
        self.assertIn("over 200 KB", record["pieces"]["a"]["reason"])

    def test_unreadable_review_is_asked_once_more_then_parked(self):
        c = self.case()
        c.plan(piece("a"))
        c.answers[("a", "reviewer")] = [{"reply": PASS + "\nextra"}, {"reply": '{"verdict":"pass","findings":42}'}]
        record = c.finish()
        self.assertEqual([job["role"] for job in c.jobs], ["builder", "reviewer", "reviewer"])
        self.assertIn("second review", record["pieces"]["a"]["reason"])
        self.assertEqual(len(record["pieces"]["a"]["attempts"]), 1)

    def test_changes_then_pass_delivers_findings_to_next_builder(self):
        c = self.case()
        c.plan(piece("a"))
        c.answers[("a", "reviewer")] = [{"reply": '{"verdict":"changes","findings":["Adjust the edge."]}'}]
        record = c.finish()
        self.assertEqual([job["role"] for job in c.jobs], ["builder", "reviewer", "builder", "reviewer"])
        self.assertIn("Adjust the edge.", c.jobs[2]["prompt"])
        self.assertNotIn("The patch from try", c.jobs[0]["prompt"])
        self.assertNotIn("earlier tries were refused", c.jobs[1]["prompt"])
        self.assertIn("why earlier tries were refused", c.jobs[3]["prompt"])
        self.assertIn("Judge all of it against the task above", c.jobs[3]["prompt"])
        self.assertIn("Adjust the edge.", c.jobs[3]["prompt"])
        self.assertEqual(record["pieces"]["a"]["state"], "done")
        self.assertEqual(len(record["pieces"]["a"]["attempts"]), 2)
        report = c.records.path(record["id"], ".md").read_text()
        self.assertIn("Adjust the edge.", report)
        self.assertIn("Keep this finding.", report)

    @staticmethod
    def new_file(text):
        return ("diff --git a/out/a b/out/a\nnew file mode 100644\n--- /dev/null\n+++ b/out/a\n"
                f"@@ -0,0 +1 @@\n+{text}\n")

    def test_the_next_try_starts_from_the_work_a_reviewer_sent_back(self):
        # 2026-12-24: a second builder got only the findings, began again and lost what the first had right.
        c = self.case()
        c.plan(piece("a", tries=3))
        c.answers[("a", "builder")] = [{"patch": self.new_file("first words")},
                                       {"result_state": "failed", "detail": "The check failed."}]
        c.answers[("a", "reviewer")] = [{"reply": '{"verdict":"changes","findings":["Adjust the edge."]}'}]
        ident = c.create()
        class Killed(BaseException):
            pass
        def stop(job):
            if len(c.jobs) == 3:
                raise Killed
        c.start_hook = stop
        with self.assertRaises(Killed):
            c.runner(ident).run()
        saved = c.records.load(ident)["pieces"]["a"]["last_patch"]
        c.start_hook = None
        c.runner(ident).run()
        record = c.records.load(ident)
        builds = [job for job in c.jobs if job["role"] == "builder"]
        self.assertEqual(len(builds), 3)
        for build in builds[1:]:  # The failed second try had no work to pass on, so the third still gets the first's.
            self.assertIn(f"The patch from try 1, made on commit {saved['base']}", build["prompt"])
            self.assertIn("+first words", build["prompt"])
        self.assertEqual(record["pieces"]["a"]["state"], "done")
        self.assertNotIn("last_patch", record["pieces"]["a"])

    def test_earlier_work_is_only_passed_on_when_small_and_dropped_when_parked(self):
        c = self.case()
        c.plan(piece("a", tries=2))
        c.answers[("a", "builder")] = [{"patch": self.new_file("x" * (run.EARLIER_PATCH_BYTES + 1))}]
        reply = json.dumps({"verdict": "changes", "findings": ["old " * run.EARLIER_WORDS + "Newest finding."]})
        c.answers[("a", "reviewer")] = [{"reply": reply}, {"reply": reply}]
        record = c.finish()
        second = c.jobs[2]["prompt"]
        self.assertNotIn("The patch from try", second)
        self.assertIn("(older remarks left out)", second)
        self.assertIn("Newest finding.", second)
        self.assertLess(len(second), run.EARLIER_WORDS + 5000)
        self.assertEqual(record["pieces"]["a"]["state"], "parked")
        self.assertNotIn("last_patch", record["pieces"]["a"])

    def test_build_and_review_questions_park_just_their_piece_and_dependencies(self):
        c = self.case()
        c.plan(piece("a"), piece("wait-a", after=("a",)), piece("b"), piece("wait-b", after=("b",)), piece("c"))
        c.answers[("a", "builder")] = [{"reply": "Some context.\nQUESTION:  Which value?\nQUESTION: Then what?"}]
        c.answers[("b", "reviewer")] = [{"reply": '{"verdict":"question","findings":["Who owns this decision?"]}'}]
        record = c.finish()
        self.assertEqual([job["piece"] for job in c.jobs], ["a", "b", "b", "c", "c"])
        self.assertEqual(record["pieces"]["a"]["questions"], [" Which value?", "Then what?"])
        self.assertEqual(record["pieces"]["b"]["questions"], ["Who owns this decision?"])
        self.assertEqual(record["pieces"]["wait-b"]["state"], "pending")
        report = c.records.path(record["id"], ".md").read_text()
        self.assertIn("     Which value?\n", report)
        self.assertIn("    Who owns this decision?\n", report)
        self.assertIn("Piece wait-a · after Piece a, which is parked", run.status(c.records, record))

    def test_acceptance_check_failure_undoes_the_patch_and_provides_last_lines(self):
        c = self.case()
        c.plan(piece("a", tries=1, checks=("test -f out/a && echo acceptance-failed && exit 9",)))
        record = c.finish()
        self.assertEqual(record["pieces"]["a"]["state"], "parked")
        self.assertIn("acceptance-failed", record["pieces"]["a"]["reason"])
        worktree = Path(record["worktree"])
        self.assertFalse((worktree / "out/a").exists())
        self.assertEqual(git(worktree, "status", "--porcelain"), "")
        self.assertEqual(git(worktree, "rev-list", "--count", "HEAD"), "1")
        self.assertNotIn("The patch from try", "".join(job["prompt"] for job in c.jobs))

    def test_branch_move_before_review_rebases_without_using_a_try(self):
        c = self.case()
        c.plan(piece("a"))
        def move(job):
            if job["role"] == "builder" and len(c.jobs) == 1:
                git(Path(job["folder"]), "commit", "-qm", "another tip", "--allow-empty")
        c.start_hook = move
        record = c.finish()
        self.assertEqual(record["pieces"]["a"]["state"], "done")
        self.assertEqual([job["role"] for job in c.jobs], ["builder", "reviewer"])
        self.assertEqual(len(record["pieces"]["a"]["attempts"]), 1)
        self.assertNotEqual(c.jobs[0]["options"]["base"], record["pieces"]["a"]["attempts"][0]["base"])
        self.assertEqual(git(Path(record["worktree"]), "log", "-2", "--format=%s"),
                         "Complete plan piece a\nanother tip")

    def test_checks_cannot_change_the_tree_accepted_by_the_reviewer(self):
        c = self.case()
        c.plan(piece("a", tries=1, checks=("echo different > out/a; git add out/a",)))
        record = c.finish()
        self.assertEqual(record["pieces"]["a"]["state"], "parked")
        self.assertIn("other than the reviewed patch", record["pieces"]["a"]["reason"])
        self.assertEqual(git(Path(record["worktree"]), "status", "--porcelain"), "")

    def test_end_arrives_during_a_build_and_only_final_checks_follow(self):
        c = self.case()
        c.plan(piece("a", minutes=5), piece("b"), minutes=10)
        c.answers[("a", "builder")] = [{"running_polls": 20}]
        c.start_hook = lambda _: c.clock.sleep(11 * 60)
        record = c.finish()
        self.assertEqual(len(c.jobs), 1)
        self.assertTrue(c.jobs[0]["cancelled"])
        self.assertEqual(record["finish_reason"], "The end time arrived.")
        self.assertEqual(record["pieces"]["a"]["attempts"], [])
        self.assertEqual(record["providers"], {})
        self.assertEqual(record["final_checks"][0]["exit_code"], 0)
        self.assertEqual(run.details(record, "done"), [])

    def test_no_review_starts_that_cannot_finish_before_the_end(self):
        c = self.case()
        c.plan(piece("a", minutes=5), minutes=10)
        c.start_hook = lambda _: c.clock.sleep(6 * 60)
        record = c.finish()
        self.assertEqual([job["role"] for job in c.jobs], ["builder"])
        self.assertIn("too little time", record["finish_reason"])
        self.assertEqual(record["pieces"]["a"]["state"], "review")

    def test_uncertain_job_parks_its_piece_and_is_not_relaunched(self):
        c = self.case()
        c.plan(piece("a"), piece("b"))
        c.answers[("a", "builder")] = [{"return_state": "uncertain", "detail": "Lost contact."}]
        record = c.finish()
        self.assertEqual([job["piece"] for job in c.jobs], ["a", "b", "b"])
        self.assertIn("Lost contact.", record["pieces"]["a"]["reason"])
        self.assertEqual(record["pieces"]["b"]["state"], "done")

    def test_stop_after_job_and_stop_now_follow_the_same_record_on_resume(self):
        for immediate in (False, True):
            with self.subTest(immediate=immediate):
                c = self.case()
                c.plan(piece("a", tries=1), practice_limits={"codex": {"jobs": 1, "minutes": 60}})
                ident = c.create()
                c.answers[("a", "builder")] = [{"running_polls": 2}]
                def stop(job):
                    if len(c.jobs) == 1 and job["polls"] == 0:
                        args = ["--project", str(c.project), "stop", ident]
                        if immediate:
                            args += ["--now"]
                        with contextlib.redirect_stdout(io.StringIO()):
                            self.assertEqual(run.main(args), 0)
                c.poll_hook = stop
                with c.records.lock(), c.records.lock(ident):
                    c.runner(ident).run()
                record = c.records.load(ident)
                self.assertEqual(record["state"], "stopped")
                self.assertEqual(bool(c.jobs[0].get("cancelled")), immediate)
                self.assertEqual(record["final_checks"], [])
                c.poll_hook = None
                self.resume(c, ident)
                resumed = c.records.load(ident)
                self.assertEqual(resumed["pieces"]["a"]["state"], "done")
                self.assertFalse(any(event["kind"] == "sleep" for event in resumed["events"]))
                roles = [job["role"] for job in c.jobs]
                self.assertEqual(roles, ["builder", "builder", "reviewer"] if immediate else ["builder", "reviewer"])


    def test_three_piece_rehearsal(self):
        c = self.case()
        c.plan(*(piece(k, builders=(CODEX, CLAUDE), reviewers=(CLAUDE, CODEX), minutes=20)
                 for k in "abc"), minutes=120, practice_limits={"codex": {"jobs": 2, "minutes": 60}})
        record = c.finish()
        self.assertEqual([(j["piece"], j["role"], j["provider"]) for j in c.jobs], [
            ("a", "builder", "codex"), ("a", "reviewer", "claude"),
            ("b", "builder", "codex"), ("b", "reviewer", "claude"),
            ("c", "builder", "claude"), ("c", "reviewer", "codex")])
        self.assertEqual(git(Path(record["worktree"]), "rev-list", "--count", "HEAD"), "4")
        self.assertEqual(sum(e["kind"] == "switch" and e.get("role") == "builder" for e in record["events"]), 1)
        cycles = [e for e in record["events"] if e["kind"] == "sleep"]
        self.assertEqual(len(cycles), 1)
        self.assertEqual({e["expected_reset"] for e in cycles}, {c.clock.after(60)})
        self.assertEqual(c.jobs[-1]["at"], c.clock.after(60))

    def test_waiting_reviews_and_long_pieces_do_not_hold_other_pieces(self):
        c = self.case()
        c.plan(piece("a", minutes=10), piece("long", minutes=40),
               piece("b", builders=(CODEX,), reviewers=(GEMINI,)), minutes=60)
        with (c.root / "steps/b.md").open("a") as step:
            step.write("Gemini data: public\n")
        c.reader = lambda: [row("codex"), row("gemini"),
                            row("claude", "wait", short_resets=c.clock.after(30))
                            if c.clock.now().isoformat() < c.clock.after(30) else row("claude")]
        record = c.finish()
        self.assertEqual([(j["piece"], j["role"]) for j in c.jobs],
                         [("a", "builder"), ("b", "builder"), ("b", "reviewer"), ("a", "reviewer")])
        self.assertEqual(record["pieces"]["a"]["attempts"][0]["base"], record["pieces"]["b"]["commit"])

    def test_unapplicable_patch_is_rebuilt_without_charging_for_the_stale_build(self):
        c = self.case()
        c.plan(piece("a", tries=1))
        c.answers[("a", "builder")] = [{}, {"patch": (
            "diff --git a/out/a b/out/a\n--- a/out/a\n+++ b/out/a\n@@ -1 +1 @@\n-other\n+a\n")}]
        def move(job):
            if len(c.jobs) == 1:
                folder = Path(job["folder"])
                (folder / "out").mkdir()
                (folder / "out/a").write_text("other\n")
                git(folder, "add", "out/a")
                git(folder, "commit", "-qm", "move the run tip")
        c.start_hook = move
        record = c.finish()
        state = record["pieces"]["a"]
        self.assertEqual(state["state"], "done")
        self.assertEqual(run.tries_used(state), 1)
        self.assertEqual([job["role"] for job in c.jobs], ["builder", "builder", "reviewer"])
        self.assertIn("patch no longer applies", c.jobs[1]["prompt"])
        self.assertIn("fit it to how they are now", c.jobs[1]["prompt"])
        self.assertIn("git apply failed", state["attempts"][0]["failure"])

    def test_equal_builders_prefer_the_one_with_a_reviewer_available_now(self):
        c = self.case()
        c.plan(piece("a", builders=(CODEX, CLAUDE), reviewers=(GEMINI, CODEX), minutes=20), minutes=120)
        with (c.root / "steps/a.md").open("a") as step:
            step.write("Gemini data: public\n")
        c.reader = lambda: [row("codex"), row("claude"),
                            row("gemini", "wait", short_resets=c.clock.after(30))]
        record = c.finish()
        self.assertEqual([j["provider"] for j in c.jobs], ["claude", "codex"])
        self.assertEqual(record["pieces"]["a"]["state"], "done")

    def test_failed_capacity_is_retried_past_six_reads(self):
        c = self.case()
        c.plan(piece("a"), minutes=90)
        def capacity():
            if len(c.reads) <= 7:
                raise RuntimeError("usage unavailable")
            return [row("codex"), row("claude")]
        c.reader = capacity
        record = c.finish()
        self.assertEqual(c.jobs[0]["at"], c.clock.after(38.5))
        self.assertTrue(any("six" in e["why"].lower() for e in record["events"]))

    def test_checks_undo_other_tracked_and_new_unignored_files(self):
        c = self.case()
        (c.project / ".gitignore").write_text("*.ignored\n")
        git(c.project, "add", ".gitignore")
        git(c.project, "commit", "-qm", "ignore local files")
        c.plan(piece("a", tries=1, checks=("echo altered > base.txt; touch generated fresh.ignored; exit 7",)),
               piece("b"))
        def leave_ignored(job):
            if job["piece"] == "a" and job["role"] == "builder":
                (Path(job["folder"]) / "existing.ignored").write_text("keep this\n")
        c.start_hook = leave_ignored
        record = c.finish()
        folder = Path(record["worktree"])
        self.assertEqual((folder / "base.txt").read_text(), "agreed base\n")
        self.assertFalse((folder / "generated").exists())
        self.assertEqual((folder / "existing.ignored").read_text(), "keep this\n")
        self.assertTrue((folder / "fresh.ignored").is_file())
        self.assertEqual(record["pieces"]["b"]["state"], "done")

    def test_dirty_worktree_stops_before_the_next_job(self):
        c = self.case()
        c.plan(piece("a"))
        def dirty(job):
            if job["role"] == "builder":
                (Path(job["folder"]) / "untracked").touch()
        c.collect_hook = dirty
        record = c.finish()
        self.assertEqual(len(c.jobs), 1)
        self.assertEqual(record["state"], "stopped")
        self.assertIn("clean", run.status(c.records, record))

    def test_start_ignores_dead_jobs_and_names_unreadable_runs(self):
        c = self.case()
        c.plan(piece("a"))
        ident = c.create()
        record = c.records.load(ident)
        record["job"] = {"id": "old-worker", "name": "old-worker"}
        c.records.save(record)
        c.records.path("broken").write_text("{")
        args = ["--project", str(c.project), "start", str(c.source)]
        with (mock.patch.object(run, "Jobs") as jobs,
              mock.patch.object(run, "launch_runner") as launch,
              contextlib.redirect_stderr(io.StringIO()) as output):
            jobs.return_value.status.return_value = {"state": "returned"}
            self.assertEqual(run.main(args), 0)
            jobs.assert_called_with(c.project)
            launch.assert_called_once()
            self.assertIn("broken", output.getvalue())
            jobs.return_value.status.return_value = {"state": "running"}
            self.assertEqual(run.main(args), 2)

    def test_interrupted_collection_is_retried_once(self):
        c = self.case()
        c.plan(piece("a"))
        c.answers[("a", "builder")] = [{"return_state": "uncertain", "stopped": "collecting"}]
        record = c.finish()
        self.assertEqual(record["pieces"]["a"]["state"], "done")
        self.assertEqual([j["role"] for j in c.jobs], ["builder", "reviewer"])

    def test_launch_error_reaches_the_parking_reason(self):
        c = self.case()
        c.plan(piece("a"))
        with mock.patch.object(FakeJobs, "start", side_effect=ValueError("bad launch parameters")):
            record = c.finish()
        self.assertIn("bad launch parameters", record["pieces"]["a"]["reason"])

    def test_fenced_verdict_is_read_but_prompt_asks_for_no_fence(self):
        c = self.case()
        c.plan(piece("a"))
        c.answers[("a", "reviewer")] = [{"reply": "```json\n" + PASS + "\n```"}]
        record = c.finish()
        self.assertEqual(record["pieces"]["a"]["state"], "done")
        self.assertIn("code fence", c.jobs[-1]["prompt"].lower())
        self.assertEqual(len(c.jobs), 2)

    def test_live_waiting_free_and_finished_status(self):
        c = self.case()
        c.plan(piece("a"), piece("b", after=("a",)), minutes=45)
        c.reader = lambda: [row("claude"), row("codex", "wait", short_resets=c.clock.after(25))]
        ident = c.create()
        snapshots = []
        original = c.records.save
        def capture(record):
            original(record)
            if record.get("sleep"):
                snapshots.append(c.records.load(ident))
        c.records.save = capture
        c.runner(ident).run()
        self.assertGreaterEqual(len(snapshots), 2)
        first, second = snapshots[:2]
        self.assertEqual(first["waiting"][0]["piece"], "a")
        self.assertEqual(first["waiting"][0]["since"], second["waiting"][0]["since"])
        self.assertIn("Codex", first["waiting"][0]["for"])
        self.assertEqual(first["waiting"][1]["piece"], "b")
        self.assertEqual([p["provider"] for p in first["free"]], ["claude"])
        self.assertTrue(first["free"][0]["why"])
        with c.records.lock(ident):
            self.assertIn("Waiting", run.status(c.records, first))
        final = c.records.load(ident)
        status = run.status(c.records, final)
        self.assertNotIn("Piece a — waiting for a builder", status)
        self.assertIn("Final checks", status)
        self.assertIn("passed", status)
        self.assertEqual((final["waiting"], final["free"]), ([], []))

    def test_python_helpers_start_in_isolated_mode(self):
        c = self.case()
        c.plan(piece("a"))
        ident = c.create()
        with mock.patch.object(run.subprocess, "Popen") as start, contextlib.redirect_stdout(io.StringIO()):
            run.launch_runner(c.records, c.records.load(ident), ())
            self.assertIn("-I", start.call_args.args[0])
        with mock.patch.object(run.subprocess, "check_output", return_value=b"{}") as check:
            c.runner(ident, locks=(1,)).check("true", c.project)
            self.assertIn("-I", check.call_args.args[0])

    def test_bad_reading_retry_ladder_restarts_after_good_reading(self):
        c = self.case()
        c.plan(piece("a"), minutes=60)
        def capacity():
            count = len(c.reads)
            codex = row("codex", "unknown") if count <= 6 or count == 8 else row("codex")
            claude = row("claude", "wait", short_resets=c.clock.after(30)) if count == 7 else row("claude")
            # A clean Codex reading resets its retry count even if Codex cannot take this job yet.
            if count == 7:
                codex = row("codex", "wait", short_resets=c.clock.after(35))
            return [codex, claude]
        c.reader = capacity
        c.finish()
        deltas = [(b - a).total_seconds() for a, b in zip(c.reads, c.reads[1:])]
        self.assertEqual(deltas[:8], [30, 60, 120, 300, 600, 600, 390, 30])

    def test_three_tiny_files_status_and_report_are_short(self):
        c = self.case()
        c.clock.time = datetime(2036, 1, 1, 12, 17, 30).astimezone()
        pieces = [piece(name, builders=({**CODEX, "effort": "low"}, CLAUDE),
                        reviewers=(CLAUDE, CODEX)) for name in ("one", "two", "three")]
        for item in pieces:
            item["title"] = f"Make {item['id']}.txt"
        c.plan(*pieces, title="Rehearsal: three tiny files",
               end=(c.clock.now() + timedelta(minutes=38, seconds=30)).isoformat())
        c.reader = lambda: [row("codex", "unknown") if len(c.reads) == 1 else row("codex"),
                            row("claude"), row("gemini")]
        c.answers[("three", "reviewer")] = [{"reply": '{"verdict":"question","findings":["Please confirm."]}'}]
        ident = c.create()
        snapshots = {}
        original = c.records.save
        def capture(record):
            original(record)
            job = record.get("job")
            state = "sleeping" if record.get("sleep") else job["role"] if job else record["state"]
            if record.get("job") or state in ("sleeping", "finished"):
                snapshots.setdefault(state, (c.records.load(ident), c.clock.now()))
        c.records.save = capture
        with c.records.lock(ident):
            c.runner(ident).run()
            outputs = {}
            for phase, (record, clock) in snapshots.items():
                extra = {"builder": 40, "sleeping": 60, "reviewer": 15}.get(phase, 0)
                with mock.patch.object(run, "now", return_value=clock + timedelta(seconds=extra)):
                    outputs[phase] = run.status(c.records, record)
        sleeping = outputs["sleeping"]
        self.assertIn("sleeping until 12:18, ends 12:56", sleeping)
        self.assertIn("Why: Codex's usage couldn't be read", sleeping)
        self.assertIn("Make two.txt · 1m · Codex's usage couldn't be read", sleeping)
        self.assertIn("Claude · can't build: nobody free to review it", sleeping)
        self.assertIn("Gemini · not in this plan", sleeping)
        self.assertIn("Now: Codex gpt-6.2-sol, low, building Make one.txt for 40s", outputs["builder"])
        self.assertIn("Why this one: first choice", outputs["builder"])
        self.assertIn("Now: Claude opus, high, reviewing Make one.txt", outputs["reviewer"])
        self.assertIn("its turn is next", outputs["reviewer"])
        self.assertIn("Done 2 of 3 · parked 1", outputs["finished"])
        self.assertIn("Parked · Make three.txt", outputs["finished"])
        self.assertNotIn("Now:", outputs["finished"])
        for record, _ in snapshots.values():
            reasons = [item["for"] for item in record["waiting"]] + [item["why"] for item in record["free"]]
            if record.get("sleep"):
                reasons.append(record["sleep"]["why"])
            self.assertTrue(all(len(reason) <= 70 for reason in reasons), reasons)
        report = run.report(snapshots["finished"][0])
        self.assertIn("Done 2 of 3 · parked 1", report.split("## Done", 1)[0])
        self.assertIn("fixture: unknown", report.split("## Choices, switches and sleeps", 1)[1])
        if os.environ.get("KERD_SHOW_STATUS_FIXTURES"):
            for phase in ("sleeping", "builder", "reviewer", "finished"):
                print("\n" + outputs[phase])

    def test_passing_checks_remove_new_unignored_files_before_next_job(self):
        c = self.case()
        (c.project / ".gitignore").write_text("*.ignored\n")
        git(c.project, "add", ".gitignore")
        git(c.project, "commit", "-qm", "ignore local files")
        c.plan(piece("a", checks=("touch coverage.log scratch.ignored",)), piece("b"))
        c.start_hook = lambda job: (Path(job["folder"]) / "existing.ignored").write_text("keep\n")
        record = c.finish()
        folder = Path(record["worktree"])
        self.assertFalse((folder / "coverage.log").exists())
        self.assertEqual((folder / "existing.ignored").read_text(), "keep\n")
        self.assertTrue((folder / "scratch.ignored").exists())
        self.assertEqual(record["pieces"]["b"]["state"], "done")

    def test_unremovable_check_output_stops_with_a_reason_before_committing(self):
        c = self.case()
        c.plan(piece("a", checks=("touch coverage.log",)), piece("b"))
        unlink = Path.unlink
        def deny(path, *args, **kwargs):
            if path.name == "coverage.log":
                raise PermissionError("coverage.log cannot be removed")
            return unlink(path, *args, **kwargs)
        with mock.patch.object(Path, "unlink", deny):
            record = c.finish()
        self.assertEqual(record["state"], "stopped")
        self.assertIn("coverage.log cannot be removed", run.status(c.records, record))
        self.assertEqual(run.details(record, "done"), [])
        self.resume(c, record["id"])
        self.assertEqual(run.details(c.records.load(record["id"]), "done"), ["Piece a", "Piece b"])

    def test_weekly_and_short_limits_need_the_later_reset(self):
        for short_left in (5, 80):
            with self.subTest(short_left=short_left):
                c = self.case()
                c.plan(piece("a", minutes=20), minutes=180)
                c.reader = lambda: [row("codex"), row("claude", "wait", week_left=5, short_left=short_left,
                                                     short_resets=c.clock.after(120), week_resets=c.clock.after(4320))]
                c.finish()
                self.assertEqual(c.jobs, [])
                self.assertFalse(c.clock.sleeps)

    def test_expired_short_reset_gets_another_read_without_authorizing_a_build(self):
        c = self.case()
        c.plan(piece("a"), minutes=45)
        c.reader = lambda: [row("codex"), row("claude", "wait", short_left=5,
                            short_resets=c.clock.after(0), week_resets=c.clock.after(4320))
                            if len(c.reads) == 1 else row("claude")]
        record = c.finish()
        self.assertEqual(c.jobs[0]["at"], c.clock.after(10))
        self.assertEqual(record["pieces"]["a"]["state"], "done")

    def test_resume_acknowledges_stop_left_by_a_dead_runner(self):
        c = self.case()
        c.plan(piece("a"))
        ident = c.create()
        c.records.path(ident, ".stop-now").write_text(c.clock.now().isoformat())
        self.resume(c, ident)
        self.assertEqual(c.records.load(ident)["pieces"]["a"]["state"], "done")

    def test_rebased_patch_keeps_prefixes_under_git_noprefix(self):
        c = self.case()
        git(c.project, "config", "diff.noprefix", "true")
        c.plan(piece("a", tries=1))
        def move(job):
            if len(c.jobs) == 1:
                git(Path(job["folder"]), "commit", "-qm", "new tip", "--allow-empty")
        c.start_hook = move
        record = c.finish()
        self.assertIn("diff --git a/out/a b/out/a", c.jobs[1]["prompt"])
        self.assertEqual(record["pieces"]["a"]["state"], "done")

    def test_builds_reserve_time_for_reviews_already_waiting(self):
        c = self.case()
        c.plan(*(piece(k, minutes=30) for k in "abcd"), minutes=180)
        c.reader = lambda: [row("codex"), row("claude", "wait", short_resets=c.clock.after(120))
                            if c.clock.now().isoformat() < c.clock.after(120) else row("claude")]
        c.start_hook = lambda job: c.clock.sleep(1800) if job["role"] == "reviewer" else None
        record = c.finish()
        self.assertEqual([j["piece"] for j in c.jobs if j["role"] == "builder"], ["a", "b"])
        self.assertEqual(run.details(record, "done"), ["Piece a", "Piece b"])

    def test_parked_dependency_and_pieces_that_cannot_fit_show_the_real_blocker(self):
        c = self.case()
        c.plan(piece("a"), piece("b", after=("a",)), piece("long", minutes=40), piece("c"), minutes=60)
        c.answers[("a", "builder")] = [{"reply": "QUESTION: Please confirm."}]
        ident = c.create()
        seen = []
        c.start_hook = lambda job: seen.append(c.records.load(ident)) if job["piece"] == "c" else None
        with c.records.lock(ident):
            c.runner(ident).run()
            self.assertNotIn("long", [item["piece"] for item in seen[0]["waiting"]])
            self.assertIn("after Piece a, which is parked", [item["for"] for item in seen[0]["waiting"]])
            with mock.patch.object(run, "now", c.clock.now):
                rendered = run.status(c.records, seen[0])
                self.assertIn("Can't fit before the end · Piece long", rendered)

    def resume(self, case, ident):
        with (mock.patch.object(run, "launch_runner", side_effect=lambda *_: case.runner(ident).run()),
              contextlib.redirect_stdout(io.StringIO())):
            self.assertEqual(run.main(["--project", str(case.project), "resume", ident]), 0)

    def kill(self, function):
        pid = os.fork()
        if pid == 0:
            try:
                function()
            except BaseException:
                import traceback
                traceback.print_exc()
            os._exit(90)
        _, status = os.waitpid(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), -signal.SIGKILL)

    def test_resume_after_kill_at_every_saved_boundary(self):
        baseline = self.case()
        baseline.plan(piece("a"))
        ident = baseline.create()
        saved = []
        original = baseline.records.save

        def count(record):
            original(record)
            saved.append(record.get("accepting") or record["state"])

        baseline.records.save = count
        baseline.runner(ident).run()
        # Repeat against a fresh repo for each boundary in the happy path, including
        # the pre-launch intent, collection, application, ref change and final checks.
        for boundary, what in enumerate(saved, 1):
            with self.subTest(boundary=boundary, what=what):
                c = self.case()
                c.plan(piece("a"))
                ident = c.create()

                def interrupted():
                    original_save = c.records.save
                    count = 0

                    def save_and_kill(record):
                        nonlocal count
                        original_save(record)
                        count += 1
                        if count == boundary:
                            os.kill(os.getpid(), signal.SIGKILL)

                    c.records.save = save_and_kill
                    c.runner(ident).run()

                self.kill(interrupted)
                before = c.records.load(ident)
                if before["state"] != "finished":
                    self.assertIn("stopped unexpectedly", run.status(c.records, before))
                self.resume(c, ident)
                record = c.records.load(ident)
                self.assertEqual(record["state"], "finished")
                self.assertEqual(len(c.jobs), len({job["role"] for job in c.jobs}))
                log = git(Path(record["worktree"]), "log", "--format=%s")
                self.assertLessEqual(log.count("Complete plan piece a"), 1)
                state = record["pieces"]["a"]
                if before["job"] and not before["job"]["id"]:
                    self.assertEqual(state["state"], "parked")
                    self.assertIn("uncertain", state["reason"])
                else:
                    self.assertEqual(state["state"], "done")
                    self.assertEqual(log.count("Complete plan piece a"), 1)
                self.assertTrue(c.records.path(ident, ".md").is_file())
                self.assertEqual(len(record["final_checks"]), 1)

    def test_resume_finds_a_job_saved_by_jobs_before_the_runner_got_the_id(self):
        c = self.case()
        c.plan(piece("a"))
        ident = c.create()

        def interrupted():
            c.start_hook = lambda job: os.kill(os.getpid(), signal.SIGKILL)
            c.runner(ident).run()

        self.kill(interrupted)
        self.assertIsNone(c.records.load(ident)["job"]["id"])
        self.assertEqual(len(c.jobs), 1)
        self.resume(c, ident)
        record = c.records.load(ident)
        self.assertEqual([job["role"] for job in c.jobs], ["builder", "reviewer"])
        self.assertEqual(record["pieces"]["a"]["state"], "done")

    def test_resume_removes_new_files_and_the_worktree_index_lock(self):
        c = self.case()
        c.plan(piece("a"))
        ident = c.create()

        def interrupted():
            runner = c.runner(ident)
            git_call = runner.git

            def partial_apply(*args, **kwargs):
                if args[:2] == ("apply", "--index"):
                    path = runner.folder / "out/a"
                    path.parent.mkdir()
                    path.write_text("a\n")
                    (runner.folder / "out/generated").write_text("a new file")
                    index = Path(runner.line("rev-parse", "--absolute-git-dir")) / "index.lock"
                    index.touch()
                    os.kill(os.getpid(), signal.SIGKILL)
                return git_call(*args, **kwargs)

            runner.git = partial_apply
            runner.run()

        self.kill(interrupted)
        self.resume(c, ident)
        record = c.records.load(ident)
        path = Path(record["worktree"])
        self.assertFalse((path / "out/generated").exists())
        self.assertFalse((Path(git(path, "rev-parse", "--absolute-git-dir")) / "index.lock").exists())
        self.assertEqual((path / "out/a").read_text(), "a\n")
        self.assertEqual(git(path, "rev-list", "--count", "HEAD"), "2")
        self.assertEqual(len(c.jobs), 2)
        self.assertTrue(any(e["kind"] == "undo" for e in record["events"]))

    def test_resume_recognizes_ref_updated_before_runner_saved_done(self):
        c = self.case()
        c.plan(piece("a"))
        ident = c.create()

        def interrupted():
            runner = c.runner(ident)
            runner.accepted = lambda commit: os.kill(os.getpid(), signal.SIGKILL)
            runner.run()

        self.kill(interrupted)
        before = c.records.load(ident)
        proposed = before["apply"]["commit"]
        self.assertEqual(git(Path(before["worktree"]), "rev-parse", "HEAD"), proposed)
        self.resume(c, ident)
        self.assertEqual(c.records.load(ident)["pieces"]["a"]["commit"], proposed)
        self.assertEqual(git(Path(before["worktree"]), "rev-list", "--count", "HEAD"), "2")

    def test_repo_lock_refuses_a_second_start_or_resume(self):
        c = self.case()
        c.plan(piece("a"))
        ident = c.create()
        with c.records.lock(), c.records.lock(ident), contextlib.redirect_stderr(io.StringIO()) as output:
            for command in (("start", str(c.source)), ("resume", ident)):
                self.assertEqual(run.main(["--project", str(c.project), *command]), 2)
            self.assertIn("already running", output.getvalue())

    def test_a_surviving_child_lock_cannot_make_a_dead_runner_look_live(self):
        c = self.case()
        c.plan(piece("a"))
        ident = c.create()
        record = c.records.load(ident)
        record.update(owner=1234, state="running")
        c.records.save(record)
        with c.records.lock(), c.records.lock(ident):
            self.assertIn("stopped unexpectedly", run.status(c.records, record))

    def test_real_jobs_and_ask_run_only_fake_clis(self):
        c = self.case()
        home = c.root / "home"
        home.mkdir()
        script = c.root / "worker.py"
        script.write_text("""
import json, pathlib, sys, uuid
provider, prompt = sys.argv[1], sys.stdin.read()
sid = str(uuid.uuid4())
if provider == 'codex':
    assert 'workspace-write' in sys.argv
    assert 'Exact example.' in prompt
    pathlib.Path('out').mkdir()
    pathlib.Path('out/a').write_bytes(bytes(range(256)))
    print(json.dumps({'type':'thread.started','thread_id':sid}))
    print(json.dumps({'type':'item.completed','item':{'type':'agent_message','text':'Edited out/a.'}}))
    print(json.dumps({'type':'turn.completed'}))
else:
    assert sys.argv[sys.argv.index('--tools') + 1] == 'Read,Glob,Grep'
    assert 'GIT binary patch' in prompt and 'Build check results' in prompt
    print(json.dumps({'type':'system','subtype':'init','session_id':sid,'model':'fixture-opus'}))
    print(json.dumps({'type':'result','subtype':'success','session_id':sid,
                      'result':json.dumps({'verdict':'pass','findings':['Binary fixture checked.']})}))
""")
        commands = {provider: [sys.executable, "-B", str(script), provider] for provider in ("codex", "claude")}
        commands["gemini"] = [sys.executable, "-B", str(SCRIPTS / "tests/fake_cli.py"), "gemini"]
        cmd = f"{shlex.quote(sys.executable)} -B -c " + shlex.quote(
            "from pathlib import Path; assert Path('out/a').read_bytes() == bytes(range(256))")
        c.plan(piece("a", checks=(cmd,)))
        ident = c.create()
        with mock.patch.dict(os.environ, {"HOME": str(home)}):
            runner = c.runner(ident, jobs=lambda folder: run.Jobs(folder, commands))
            # The fake clock controls job time; briefly yield so the fake subprocesses can return.
            runner.pause = lambda _: time.sleep(0.02)
            runner.run()
        record = c.records.load(ident)
        self.assertEqual(record["pieces"]["a"]["state"], "done")
        self.assertEqual((Path(record["worktree"]) / "out/a").read_bytes(), bytes(range(256)))
        self.assertIn("Binary fixture checked.", c.records.path(ident, ".md").read_text())
        self.assertIn("fixture-opus", c.records.path(ident, ".md").read_text())

    def test_start_detaches_and_writes_status_report_and_log_with_fake_cli_tools(self):
        c = self.case()
        home, shims = c.root / "home", c.root / "bin"
        home.mkdir()
        shims.mkdir()
        launch = c.root / "provider.py"
        launch.write_text("""
import json, pathlib, sys
provider, *args = sys.argv[1:]
if provider == 'codex' and args[0] == 'app-server':
    for line in sys.stdin:
        request = json.loads(line)
        if request.get('id') == 1:
            print(json.dumps({'id': 1, 'result': {}}), flush=True)
        if request.get('id') == 2:
            print(json.dumps({'id': 2, 'result': {'rateLimits': {
                'primary': {'usedPercent': 0, 'windowDurationMins': 10080, 'resetsAt': 0},
                'secondary': None}}}), flush=True)
            break
elif provider == 'claude' and '/usage' in args:
    print(json.dumps({'is_error': False, 'subtype': 'success', 'num_turns': 0,
        'result': 'You are currently using your subscription to power your Claude Code usage\\n'
                  'Current week (all models): 0% used\\nWhat\\'s contributing to your usage?'}))
elif provider == 'agy' and 'usage' in args:
    print('Gemini Models\\tWeekly Limit Remaining\\t100%\\nGemini Models\\tFive Hour Limit Remaining\\t100%')
elif provider == 'claude':
    assert 'Exact example.' in sys.stdin.read()
    pathlib.Path('out').mkdir()
    pathlib.Path('out/a').write_text('from Claude\\n')
    print(json.dumps({'type':'system','subtype':'init','session_id':'claude-fixture','model':'fixture-opus'}))
    print(json.dumps({'type':'result','subtype':'success','session_id':'claude-fixture','result':'Wrote the file.'}))
elif provider == 'codex':
    assert '--sandbox' in args and 'read-only' in args
    assert 'from Claude' in sys.stdin.read()
    print(json.dumps({'type':'thread.started','thread_id':'codex-fixture'}))
    print(json.dumps({'type':'item.completed','item':{'type':'agent_message',
          'text':json.dumps({'verdict':'pass','findings':[]})}}))
    print(json.dumps({'type':'turn.completed'}))
else:
    raise AssertionError((provider, args))
""")
        # Supply a reset still ahead of the fixture's real clock on the detached test path.
        code = launch.read_text().replace("'resetsAt': 0", f"'resetsAt': {int(time.time() + 300)}")
        launch.write_text(code)
        for provider in ("claude", "codex", "agy"):
            shim = shims / provider
            shim.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} -B "
                            f"{shlex.quote(str(launch))} {provider} \"$@\"\n")
            shim.chmod(0o700)
        caffeinate = shims / "caffeinate"
        caffeinate.write_text("#!/bin/sh\ntest \"$1 $2\" = '-i -w'\n")
        caffeinate.chmod(0o700)
        c.plan(piece("a", builders=(CLAUDE,), reviewers=(CODEX,)), end=(run.now() + timedelta(minutes=10)).isoformat())
        env = {**os.environ, "HOME": str(home), "PATH": str(shims) + os.pathsep + os.environ["PATH"]}
        cli = [sys.executable, "-B", str(SCRIPTS / "plan_run.py"), "--project", str(c.project)]
        result = subprocess.run([*cli, "start", str(c.source)], env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((home / ".cache/kerd/projects.json").read_text()), [str(c.project)])
        ident, proc = re.search(r"Run (\w+) started as process (\d+)", result.stdout).groups()
        self.assertEqual(os.getsid(int(proc)), int(proc))
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            record = c.records.load(ident)
            if record["state"] == "finished" or "stopped unexpectedly" in run.status(c.records, record):
                break
            time.sleep(0.05)
        self.assertEqual(record["state"], "finished", c.records.path(ident, ".log").read_text())
        self.assertEqual(record["pieces"]["a"]["state"], "done", record["finish_reason"])
        self.assertNotIn("capacity", record)
        for action, expected in (("status", "Done 1 of 1 · parked 0"), ("report", "## Final checks")):
            args = [action] if action == "status" else [action, ident]
            result = subprocess.run([*cli, *args], env=env, capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(expected, result.stdout)
        self.assertTrue(c.records.path(ident, ".log").is_file())


class OldPythonTests(unittest.TestCase):
    def test_an_older_python_gets_one_sentence_and_no_traceback(self):
        script = str(SCRIPTS / "plan_run.py")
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
                self.assertRegex(done.stderr, r"\AA plan that runs without you needs Python 3\.10 or newer; this is Python 3\.\d+\.\d+\.\n\Z")


if __name__ == "__main__":
    unittest.main()
