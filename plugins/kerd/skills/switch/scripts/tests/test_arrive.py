"""`handoff.py arrive`: every fact an arrival needs, once, in parts a host does not cut.

Temporary repos with a local bare remote only; HOME is temporary, so no real
chief-of-staff config, Git config or pairing is read. Dates are passed in, never
today's. The case that matters most: a check that could not be made must read
"unknown: <reason>", never "none".
"""

import argparse
import contextlib
import datetime
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


handoff = load("switch_handoff_for_arrive", "handoff.py")
arrive = load("switch_arrive_tested", "arrive.py")

TODAY = datetime.date(2026, 12, 22)
NOW = 1_800_000_000.0
DAY = 86400
LIVE_ID = "11111111-1111-4111-8111-111111111111"
STALE_ID = "22222222-2222-4222-8222-222222222222"
ROOT_CANNOT_BLOCK = os.geteuid() == 0


def days_ago(count):
    return (TODAY - datetime.timedelta(days=count)).isoformat()


class Case(unittest.TestCase):
    branch = "main"

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="switch-arrive-test-")
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name).resolve()
        self.home = self.folder / "home"
        self.home.mkdir()
        environment = patch.dict(os.environ, {"HOME": str(self.home), "GIT_CONFIG_GLOBAL": "/dev/null",
                                              "GIT_CONFIG_NOSYSTEM": "1"})
        environment.start()
        self.addCleanup(environment.stop)
        for name in ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID"):
            os.environ.pop(name, None)
        self.root = self.folder / "project"
        self.remote = self.folder / "remote.git"
        self.git(self.folder, "init", "--bare", "-q", "-b", self.branch, str(self.remote))
        self.git(self.folder, "init", "-q", "-b", self.branch, str(self.root))
        self.configure(self.root)
        self.git(self.root, "remote", "add", "origin", str(self.remote))

    def git(self, root, *args, env=None):
        bare = (Path(root) / "HEAD").is_file() and (Path(root) / "objects").is_dir()
        result = subprocess.run(["git", "--git-dir" if bare else "-C", str(root), *args],
                                capture_output=True, text=True, env={**os.environ, **(env or {})})
        if result.returncode:
            self.fail(f"Fixture git {args[0]} failed: {result.stderr}")
        return result.stdout.strip()

    def configure(self, root):
        for key, value in (("user.name", "Isolated Test"), ("user.email", "test@example.invalid"),
                           ("commit.gpgsign", "false"), ("core.hooksPath", "/dev/null")):
            self.git(root, "config", key, value)

    def write(self, relative, text, root=None):
        path = (root or self.root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def save(self, message="save", date=None, push=True, root=None):
        root = root or self.root
        env = None
        if date:
            env = {"GIT_AUTHOR_DATE": date + "T12:00:00", "GIT_COMMITTER_DATE": date + "T12:00:00"}
        self.git(root, "add", "--all")
        self.git(root, "commit", "-q", "--allow-empty", "-m", message, env=env)
        if push:
            self.git(root, "push", "-q", "origin", "HEAD")
        return self.git(root, "rev-parse", "HEAD")

    def record(self, args=None, shape="inline", phase="design", extra=""):
        """A CONTEXT.md in either saved shape, or with no read_args."""
        text = "# Larder: context\n\n## Current state\n\nBuilding the shopping list.\n\n"
        if phase:
            text += f"Phase: {phase}\n\n"
        text += extra
        if args is not None:
            array = json.dumps(args)
            if shape == "inline":
                text += f"read_args: `{array}`\n"
            else:
                text += ("**Measured** 2026-12-22: 10 bytes. `read_args`:\n\n```\n"
                         + array.replace(', "--file"', ',\n "--file"') + "\n```\n")
        return self.write("CONTEXT.md", text)

    def project(self, logs=("2026-12-20",), args="default", shape="inline", **kw):
        self.write("README.md", "# Larder\n\nA pantry tracker.\n")
        self.write("TODO.md", "# TODO\n\n## Now\n\n- [ ] TODO-NOW-ITEM\n\n## Backlog\n\n- [ ] BACKLOG-ITEM\n")
        for day in logs:
            self.write(f"kivna/sessions/{day}.md", f"# {day}\n\nLOG-{day}\n")
        if args == "default":
            args = ["--record", "CONTEXT.md", "--section", "TODO.md", "## Now"]
        self.record(args, shape, **kw)
        return self.save("project", date=days_ago(1))

    def assemble(self, **kw):
        kw.setdefault("today", TODAY)
        kw.setdefault("now", NOW)
        return arrive.assemble(handoff, str(self.root), **kw)

    def fact(self, name, **kw):
        return self.assemble(**kw)["facts"][name]

    def cli(self, *extra):
        out, err = io.StringIO(), io.StringIO()
        argv = ["handoff.py", "--project", str(self.root), *extra]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = handoff.main()
        return code, out.getvalue(), err.getvalue()

    def assertUnknown(self, value):
        self.assertTrue(value.startswith("unknown: "), value)
        self.assertGreater(len(value), len("unknown: "))

    def block(self, path):
        if ROOT_CANNOT_BLOCK:
            self.skipTest("running as root: permissions do not block reads")
        mode = path.stat().st_mode & 0o7777
        os.chmod(path, 0)
        self.addCleanup(os.chmod, path, mode)

    def opens(self, **kw):
        return self.assemble(**kw)["opens"]


class SourceTests(Case):
    def test_inline_read_args_are_followed_and_each_source_appears_once(self):
        self.project()
        result = self.assemble()
        self.assertEqual(result["status"], "ok", result["reasons"])
        text = result["text"]
        self.assertEqual(text.count("Building the shopping list."), 1)
        self.assertEqual(text.count("- [ ] TODO-NOW-ITEM"), 1)
        self.assertNotIn("BACKLOG-ITEM", text)

    def test_fenced_read_args_across_lines_are_followed(self):
        self.write("docs/extra.md", "EXTRA-SOURCE\n")
        self.project(args=["--record", "CONTEXT.md", "--file", "docs/extra.md",
                           "--section", "TODO.md", "## Now"], shape="fenced")
        result = self.assemble()
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertEqual(result["text"].count("EXTRA-SOURCE"), 1)

    def test_no_read_args_is_none_and_still_gives_record_active_list_and_newest_log(self):
        self.project(logs=("2026-12-10", "2026-12-20"), args=None)
        result = self.assemble()
        self.assertEqual(result["facts"]["Read args"], "none")
        for marker in ("Building the shopping list.", "TODO-NOW-ITEM", "LOG-2026-12-20"):
            self.assertEqual(result["text"].count(marker), 1, marker)
        self.assertNotIn("LOG-2026-12-10", result["text"])

    def test_an_unknown_flag_is_reported_and_not_run(self):
        self.write("docs/extra.md", "EXTRA-SOURCE\n")
        self.project(args=["--record", "CONTEXT.md", "--run-this", "docs/extra.md", "--sync",
                           "--project", "/elsewhere", "--section", "TODO.md", "## Now"])
        result = self.assemble()
        value = result["facts"]["Read args"]
        self.assertIn("not run", value)
        for word in ("--run-this docs/extra.md", "--sync", "--project /elsewhere"):
            self.assertIn(word, value)
        self.assertNotIn("EXTRA-SOURCE", result["text"])
        self.assertIn("TODO-NOW-ITEM", result["text"])
        self.assertTrue(result["facts"]["Sync"].startswith("not requested; this computer's copy"))

    def test_a_read_args_that_will_not_parse_is_unknown_not_none(self):
        self.project(args=None, extra='read_args: `["--record", `\n')
        self.assertUnknown(self.fact("Read args"))

    def test_two_different_read_args_are_unknown_and_neither_is_run(self):
        self.write("docs/a.md", "SOURCE-A\n")
        self.write("docs/b.md", "SOURCE-B\n")
        self.project(args=["--record", "CONTEXT.md", "--file", "docs/a.md"],
                     extra='read_args: `["--record", "CONTEXT.md", "--file", "docs/b.md"]`\n\n')
        result = self.assemble()
        self.assertUnknown(result["facts"]["Read args"])
        self.assertNotIn("SOURCE-A", result["text"])
        self.assertNotIn("SOURCE-B", result["text"])

    def test_an_untracked_saved_source_is_named_not_shown(self):
        self.project(args=["--record", "CONTEXT.md", "--file", "secret.env"])
        self.write(".git/info/exclude", "secret.env\n")
        self.write("secret.env", "SECRET-VALUE\n")
        result = self.assemble()
        self.assertEqual(result["status"], "partial")
        self.assertIn("secret.env", " ".join(result["reasons"]))
        self.assertNotIn("SECRET-VALUE", result["text"])
        self.assertIn("Building the shopping list.", result["text"])

    def test_a_missing_saved_source_leaves_the_others_readable(self):
        self.project(args=["--record", "CONTEXT.md", "--file", "gone.md", "--section", "TODO.md", "## Now"])
        result = self.assemble()
        self.assertEqual(result["status"], "partial")
        self.assertIn("gone.md", " ".join(result["reasons"]))
        self.assertIn("TODO-NOW-ITEM", result["text"])

    def test_a_missing_record_that_was_named_is_not_a_fresh_start(self):
        result = self.assemble(record="docs/handoff.md")
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["facts"]["First arrival"].startswith("no"), result["facts"]["First arrival"])


class KeptOutPathTests(Case):
    """Files kept out of Git on purpose are in the saved list, so the first arrival syncs and prints once."""

    def measured(self, *preserve):
        return handoff.measure(self.root, "CONTEXT.md", sections=[("TODO.md", "## Now")], preserve=preserve)

    def saved_with(self, *preserve):
        """A project whose saved list is what `measure` returned for these paths."""
        self.project()
        for path in preserve:
            self.write(path, "x\n")
        args = self.measured(*preserve)["read_args"]
        self.record(args)
        self.git(self.root, "commit", "-q", "-m", "list", "--", "CONTEXT.md")
        self.git(self.root, "push", "-q", "origin", "HEAD")
        return args

    def test_a_given_path_is_saved_and_the_next_arrival_syncs(self):
        args = self.saved_with("--help", "draft.patch")
        self.assertEqual(args, ["--record", "CONTEXT.md", "--section", "TODO.md", "## Now",
                                "--preserve=--help", "--preserve", "draft.patch"])
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertTrue(result["facts"]["Sync"].startswith("synced"))
        self.assertEqual(result["facts"]["Kept local only"], "--help, draft.patch")

    def test_any_other_unsaved_file_still_stops_the_sync(self):
        self.saved_with("draft.patch")
        self.write("new-work.md", "x\n")
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["facts"]["Sync"].startswith("not synced"))
        self.assertIn("new-work.md", " ".join(result["reasons"]))

    def test_an_incoming_file_of_the_same_name_still_stops_it_and_keeps_the_local_one(self):
        self.saved_with("draft.patch")
        other = self.folder / "other"
        self.git(self.folder, "clone", "-q", str(self.remote), str(other))
        self.configure(other)
        self.write("draft.patch", "INCOMING\n", root=other)
        self.save("incoming", root=other)
        before = self.git(self.root, "rev-parse", "HEAD")
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(self.git(self.root, "rev-parse", "HEAD"), before)
        self.assertEqual((self.root / "draft.patch").read_text(), "x\n")

    def test_with_none_given_the_list_is_as_before(self):
        self.project()
        self.assertEqual(self.measured()["read_args"], ["--record", "CONTEXT.md", "--section", "TODO.md", "## Now"])

    def test_a_tracked_or_missing_path_is_refused(self):
        self.project()
        for path in ("README.md", "gone.md"):
            with self.subTest(path=path), self.assertRaises(handoff.HandoffError):
                self.measured(path)

    def test_a_section_joined_with_equals_is_still_refused(self):
        self.project(args=["--record", "CONTEXT.md", "--section=bad", "--preserve", "draft.patch"])
        self.write("draft.patch", "x\n")
        result = self.assemble(sync=True)
        self.assertUnknown(result["facts"]["Read args"])
        self.assertTrue(result["facts"]["Sync"].startswith("not synced"))

    def test_a_path_that_starts_with_dashes_survives_into_the_next_part(self):
        self.project()
        self.write("--help", "x\n")
        self.write("TODO.md", "# TODO\n\n## Now\n\n" + "- [ ] a long line of open work\n" * 2000)
        self.git(self.root, "commit", "-q", "-am", "long")
        _, out, _ = self.cli("arrive", "--preserve=--help")
        command = shlex.split(out.rstrip().splitlines()[-1])
        self.assertIn("--preserve=--help", command)
        code, out, _ = self.cli(*command[command.index("arrive"):])
        self.assertEqual(code, 0)
        self.assertIn("KERD ARRIVAL PART 2 of", out)


class DisplayTests(Case):
    def name(self):
        return self.fact("Project")

    def test_readme_heading_with_markup_removed(self):
        self.project()
        self.write("README.md", "Intro\n\n```\n# not this\n```\n\n## **The** [Larder](x) `app`\n")
        self.assertEqual(self.name(), "The Larder app")

    def test_notes_file_then_folder_then_your_project(self):
        self.project()
        (self.root / "README.md").write_text("no heading here\n")
        self.write("Notes.md", "# Corner Shop\n")
        self.write("customer-quotes.md", "# Quotes\n")
        self.assertEqual(self.name(), "Corner Shop")
        (self.root / "Notes.md").unlink()
        self.assertEqual(self.name(), "Your project")  # the folder is called "project"

    def test_front_matter_is_not_the_name(self):
        self.project()
        self.write("README.md", "---\ntitle: Example\n---\n\n# Larder\n")
        self.assertEqual(self.name(), "Larder")

    def test_unreadable_readme_is_unknown(self):
        self.project()
        self.block(self.root / "README.md")
        self.assertUnknown(self.name())

    def test_phase_value_none_and_unknown(self):
        self.project()
        self.assertEqual(self.fact("Phase"), "design")
        self.record(None, phase=None)
        self.assertEqual(self.fact("Phase"), "none")
        self.block(self.root / "CONTEXT.md")
        result = self.assemble()
        self.assertUnknown(result["facts"]["Phase"])
        self.assertUnknown(result["facts"]["Read args"])
        self.assertUnknown(result["facts"]["Notes commit"])
        self.assertEqual(result["status"], "partial")

    def test_a_detached_head_and_a_failed_branch_read(self):
        head = self.project()
        self.assertEqual(self.fact("Branch"), "main")
        self.git(self.root, "checkout", "-q", "--detach", head)
        self.assertEqual(self.fact("Branch"), "detached HEAD")
        with patch.object(handoff, "current_branch", side_effect=handoff.HandoffError("boom")):
            self.assertEqual(self.fact("Branch"), "unknown: boom")

    def test_oversized_sources_are_named(self):
        self.project()
        self.assertEqual(self.fact("Oversized sources"), "none")
        self.record(["--record", "CONTEXT.md"], extra="x" * 40000 + "\n\n")
        self.save("big")
        self.assertIn("CONTEXT.md", self.fact("Oversized sources"))

    def test_oversized_is_unknown_for_a_source_that_was_not_read(self):
        self.project(args=["--record", "CONTEXT.md", "--file", "gone.md"])
        self.assertUnknown(self.fact("Oversized sources"))

    def test_one_fact_failing_hides_no_other(self):
        self.project()
        with patch.object(handoff, "current_branch", side_effect=RuntimeError("odd")):
            facts = self.assemble()["facts"]
        self.assertUnknown(facts["Branch"])
        self.assertEqual(facts["Phase"], "design")
        self.assertEqual(facts["Project"], "Larder")


class ReviewTests(Case):
    def review(self, logs, **kw):
        self.project(logs=logs)
        facts = self.assemble(**kw)["facts"]
        return facts["Weekly review"], facts["Weekly review leads"]

    def test_two_logs_show_no_line_and_three_do(self):
        line, leads = self.review((days_ago(20), days_ago(10)))
        self.assertTrue(line.startswith("none"), line)
        self.assertTrue(leads.startswith("no"), leads)
        self.write(f"kivna/sessions/{days_ago(9)}.md", "third\n")
        self.save("third")
        self.assertIn("(weekly review): never run", self.fact("Weekly review"))

    def test_six_days_is_too_young(self):
        line, leads = self.review((days_ago(6), days_ago(3), days_ago(1)))
        self.assertTrue(line.startswith("none"), line)

    def test_seven_days_shows_the_line_and_it_falls_due_today(self):
        line, leads = self.review((days_ago(7), days_ago(3), days_ago(1)))
        self.assertIn("never run", line)
        self.assertTrue(leads.startswith("yes"), leads)

    def test_fourteen_days_the_latest_due_day_counts(self):
        line, leads = self.review((days_ago(14), days_ago(10), days_ago(1)))
        self.assertIn("never run", line)
        self.assertTrue(leads.startswith("yes"), leads)
        self.assertIn(days_ago(0), leads)  # 14 days after the oldest log, not only day 7

    def test_a_log_on_the_due_day_means_it_had_its_turn(self):
        line, leads = self.review((days_ago(14), days_ago(9), days_ago(0)))
        self.assertIn("never run", line)
        self.assertTrue(leads.startswith("no"), leads)
        self.assertIn(days_ago(0), leads)

    def test_an_older_context_commit_counts_and_does_not_lead_before_a_due_day(self):
        self.write("CONTEXT.md", "early\n")
        self.save("first", date=days_ago(30))
        line, leads = self.review((days_ago(3), days_ago(2), days_ago(1)))
        self.assertIn("never run", line)
        self.assertTrue(leads.startswith("no"), leads)

    def test_a_failed_git_read_is_unknown(self):
        self.project(logs=(days_ago(3), days_ago(2), days_ago(1)))
        real = handoff.git

        def failing(root, *args):
            if args[0] == "log":
                raise handoff.HandoffError("log broke")
            return real(root, *args)

        with patch.object(handoff, "git", failing):
            facts = self.assemble()["facts"]
        self.assertUnknown(facts["Weekly review"])
        self.assertUnknown(facts["Weekly review leads"])

    def test_a_review_record_sets_the_age_and_the_due_day(self):
        self.write(f"docs/work/weekly-review/{days_ago(20)}.md", "old\n")
        self.write(f"docs/work/weekly-review/{days_ago(8)}.md", "newest\n")
        self.write("docs/work/weekly-review/decisions.md", "ledger\n")
        line, leads = self.review((days_ago(9), days_ago(5), days_ago(2)))
        self.assertIn("last one 8 days ago", line)
        self.assertTrue(leads.startswith("yes"), leads)  # it fell due yesterday; no log since
        self.write(f"kivna/sessions/{days_ago(1)}.md", "on the due day\n")
        self.save("out")
        leads = self.fact("Weekly review leads")
        self.assertTrue(leads.startswith("no"), leads)

    def test_a_recent_review_shows_no_line(self):
        self.write(f"docs/work/weekly-review/{days_ago(6)}.md", "newest\n")
        line, leads = self.review((days_ago(20), days_ago(10), days_ago(8)))
        self.assertTrue(line.startswith("none"), line)
        self.assertIn("6 days ago", line)

    def test_unreadable_folders_are_unknown_never_never_run(self):
        for folder in ("docs/work/weekly-review", "kivna/sessions"):
            with self.subTest(folder=folder):
                (self.root / folder).mkdir(parents=True, exist_ok=True)
                if not (self.root / "CONTEXT.md").exists():
                    self.project(logs=(days_ago(20), days_ago(10), days_ago(8)))
                if ROOT_CANNOT_BLOCK:
                    self.skipTest("running as root")
                path = self.root / folder
                os.chmod(path, 0)
                try:
                    facts = self.assemble()["facts"]
                finally:
                    os.chmod(path, 0o755)
                self.assertUnknown(facts["Weekly review"])
                self.assertUnknown(facts["Weekly review leads"])
                self.assertNotIn("never run", facts["Weekly review"])

    def test_an_unreadable_or_broken_vault_json_is_unknown(self):
        self.project(logs=(days_ago(20), days_ago(10), days_ago(8)))
        config = self.write("kivna/vault.json", "{not json")
        self.save("config")
        self.assertUnknown(self.fact("Weekly review"))
        config.write_text('{"work_notes": "vault", "vault": "/nowhere-at-all", "folder": "x"}')
        self.save("config2")
        self.assertUnknown(self.fact("Weekly review"))
        config.write_text("{}")
        self.save("config3")
        self.assertIn("never run", self.fact("Weekly review"))
        self.block(config)
        self.assertUnknown(self.fact("Weekly review"))


class TroubleTests(Case):
    def test_a_dirty_tree_is_partial_does_no_sync_and_still_reads(self):
        self.project()
        self.write("TODO.md", "# TODO\n\n## Now\n\n- [ ] UNSAVED-ITEM\n")
        with patch.object(handoff, "fast_forward") as fast_forward:
            result = self.assemble(sync=True)
        self.assertEqual(result["status"], "partial")
        fast_forward.assert_not_called()
        self.assertIn("TODO.md", " ".join(result["reasons"]))
        self.assertIn("UNSAVED-ITEM", result["text"])
        self.assertIn("LOCAL", result["text"])
        self.assertTrue(result["facts"]["Sync"].startswith("not synced"), result["facts"]["Sync"])
        self.assertIn("references/in-blocked.md", result["opens"])

    def test_a_failed_fetch_is_partial_and_reads_the_local_copy(self):
        self.project()
        self.git(self.root, "remote", "set-url", "origin", str(self.folder / "missing.git"))
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["facts"]["Sync"].startswith("not synced"), result["facts"]["Sync"])
        self.assertIn("Building the shopping list.", result["text"])
        self.assertIn("LOCAL", result["text"])

    def test_sync_fast_forwards_and_reads_the_newer_record_and_its_read_args(self):
        self.project()
        other = self.folder / "other"
        self.git(self.folder, "clone", "-q", str(self.remote), str(other))
        self.configure(other)
        self.write("docs/new.md", "ARRIVED-FROM-ELSEWHERE\n", root=other)
        self.write("CONTEXT.md", 'Phase: build\n\nread_args: `["--record", "CONTEXT.md", "--file", "docs/new.md"]`\n',
                   root=other)
        newest = self.save("elsewhere", root=other)
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertEqual(self.git(self.root, "rev-parse", "HEAD"), newest)
        self.assertIn("ARRIVED-FROM-ELSEWHERE", result["text"])
        self.assertEqual(result["facts"]["Phase"], "build")
        self.assertTrue(result["facts"]["Sync"].startswith("synced"), result["facts"]["Sync"])
        # A second identical call reads the same text, so parts keep their digest.
        self.assertEqual(self.assemble(sync=True)["text"], result["text"])

    def test_without_a_start_point_an_untracked_list_is_still_not_shown(self):
        self.write("code.py", "x\n")
        self.save("code")
        self.write(".git/info/exclude", "TODO.md\n")
        self.write("TODO.md", "## Now\n\n- [ ] UNSAVED-LIST\n")
        result = self.assemble()
        self.assertEqual(result["facts"]["Record"], "none (CONTEXT.md does not exist)")
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("UNSAVED-LIST", result["text"])

    def test_preserved_paths_do_not_count_as_unsaved(self):
        self.project()
        self.write("local.patch", "kept\n")
        self.assertEqual(self.assemble()["status"], "partial")
        self.assertEqual(self.assemble(preserve=["local.patch"])["status"], "ok")

    def test_a_saved_preserved_path_missing_on_this_computer_hides_nothing(self):
        # The start point travels to a second computer; the files it keeps out of Git do not.
        self.project(args=["--record", "CONTEXT.md", "--file", "TODO.md",
                           "--preserve", "only-on-the-other-mac.patch"])
        result = self.assemble()
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertEqual(result["facts"]["Read args"], "the record's saved selection")
        self.assertNotIn("Kept local only", result["facts"])

    def test_a_missing_preserved_path_is_reported_and_others_still_count(self):
        self.project()
        self.write("local.patch", "kept\n")
        result = self.assemble(preserve=["local.patch", "not-here.patch"])
        self.assertEqual(result["status"], "partial")
        reasons = " ".join(result["reasons"])
        self.assertIn("not-here.patch", reasons)
        self.assertNotIn("local.patch,", reasons)

    def test_a_saved_scope_applies_before_the_unsaved_check(self):
        self.write("team/TODO.md", "## Now\n\n- [ ] SCOPED-ITEM\n")
        self.write("team/CONTEXT.md", 'Phase: scoped\n\nread_args: `["--record", "team/CONTEXT.md", '
                                      '"--section", "team/TODO.md", "## Now", "--scope", "team"]`\n')
        self.save("scoped")
        self.write("other-project.txt", "someone else's unsaved work\n")
        result = self.assemble(record="team/CONTEXT.md")
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertEqual(result["facts"]["Phase"], "scoped")

    def test_a_folder_that_is_not_a_repository_still_reads_and_says_so(self):
        plain = self.folder / "plain"
        self.write("CONTEXT.md", "Phase: here\n", root=plain)
        result = arrive.assemble(handoff, str(plain), today=TODAY, now=NOW)
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["reasons"], [arrive.NO_GIT])
        self.assertEqual(result["facts"]["Roll"], "none")
        self.assertIn("Phase: here", result["text"])

    def test_it_writes_nothing(self):
        self.project()

        def snapshot():
            return sorted((str(path.relative_to(self.folder)), path.stat().st_mtime_ns)
                          for path in self.folder.rglob("*")
                          if path.is_file() and path.name != "index")

        before = snapshot()
        self.assemble()
        code, out, err = self.cli("arrive")
        self.assertEqual(code, 0, err)
        self.assertEqual(snapshot(), before)
        self.assertFalse((self.root / ".git/kerd-agent").exists())


class NotesTests(Case):
    def setUp(self):
        super().setUp()
        self.vault = self.folder / "vault"
        self.git(self.folder, "init", "-q", "-b", "main", str(self.vault))
        self.configure(self.vault)
        self.write("kerd/work/item/work.md", "PRIVATE-NOTE\n", root=self.vault)
        self.notes_head = self.save("notes", push=False, root=self.vault)

    def noted(self, commit):
        self.write("kivna/vault.json", json.dumps({"vault": str(self.vault), "folder": "kerd",
                                                   "work_notes": "vault"}))
        self.project(args=["--record", "CONTEXT.md", "--file", "notes:item/work.md"],
                     extra=f"**Notes commit:** `{commit}` (pass as `--notes-commit`)\n\n" if commit else "")

    def test_saved_notes_are_read(self):
        self.noted(self.notes_head)
        result = self.assemble()
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertIn("PRIVATE-NOTE", result["text"])
        self.assertIn(self.notes_head, result["facts"]["Notes commit"])

    def test_notes_in_another_copy_of_the_project_are_left_out_and_say_why(self):
        self.noted(self.notes_head)
        self.git(self.vault, "remote", "add", "origin", str(self.remote))
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("PRIVATE-NOTE", result["text"])
        self.assertIn("is another copy of this project", " ".join(result["reasons"]))
        self.assertIn("Building the shopping list.", result["text"])

    def test_unsaved_notes_are_named_and_left_out(self):
        self.noted(self.notes_head)
        self.write("kerd/work/item/work.md", "PRIVATE-NOTE changed\n", root=self.vault)
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("PRIVATE-NOTE", result["text"])
        self.assertIn("notes:item/work.md", result["text"])
        self.assertTrue(result["facts"]["Sync"].startswith("not synced"), result["facts"]["Sync"])
        self.assertIn("Building the shopping list.", result["text"])

    def test_every_note_left_out_is_named_in_the_reasons(self):
        self.write("kerd/work/item/second.md", "SECOND-NOTE\n", root=self.vault)
        head = self.save("two notes", push=False, root=self.vault)
        self.write("kivna/vault.json", json.dumps({"vault": str(self.vault), "folder": "kerd",
                                                   "work_notes": "vault"}))
        self.project(args=["--record", "CONTEXT.md", "--file", "notes:item/work.md",
                           "--file", "notes:item/second.md"], extra=f"Notes commit: {head}\n\n")
        self.write("kerd/work/item/work.md", "changed\n", root=self.vault)
        reasons = " ".join(self.assemble()["reasons"])
        self.assertIn("notes:item/work.md", reasons)
        self.assertIn("notes:item/second.md", reasons)

    def test_notes_missing_the_recorded_commit_are_left_out(self):
        self.noted("a" * 40)
        self.write("kivna/sessions/2026-12-01.md", "x\n")
        self.write("kivna/sessions/2026-12-02.md", "x\n")
        self.save("logs")
        result = self.assemble()
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("PRIVATE-NOTE", result["text"])
        self.assertUnknown(result["facts"]["Weekly review"])  # a vault behind could hold a newer review

    def test_a_short_notes_commit_cannot_be_trusted(self):
        self.noted(self.notes_head[:10])
        result = self.assemble()
        self.assertEqual(result["status"], "partial")
        self.assertUnknown(result["facts"]["Notes commit"])
        self.assertNotIn("PRIVATE-NOTE", result["text"])

    def test_sync_brings_the_notes_up_to_the_recorded_commit(self):
        remote = self.folder / "vault.git"
        self.git(self.folder, "init", "--bare", "-q", "-b", "main", str(remote))
        self.git(self.vault, "remote", "add", "origin", str(remote))
        self.git(self.vault, "push", "-q", "origin", "main")
        other = self.folder / "vault-elsewhere"
        self.git(self.folder, "clone", "-q", str(remote), str(other))
        self.configure(other)
        self.write("kerd/work/item/work.md", "NEWER-NOTE\n", root=other)
        self.noted(self.save("newer notes", root=other))
        behind = self.assemble()
        self.assertEqual(behind["status"], "partial")
        self.assertNotIn("PRIVATE-NOTE", behind["text"])
        synced = self.assemble(sync=True)
        self.assertEqual(synced["status"], "ok", synced["reasons"])
        self.assertIn("NEWER-NOTE", synced["text"])
        self.assertTrue(synced["facts"]["Notes sync"].startswith("synced"), synced["facts"]["Notes sync"])

    def test_a_record_kept_in_untrusted_notes_gives_no_phase(self):
        self.write("kivna/vault.json", json.dumps({"vault": str(self.vault), "folder": "kerd",
                                                   "work_notes": "vault"}))
        self.write("kerd/work/start.md", f"Phase: SECRET-PHASE\nNotes commit: {'b' * 40}\n", root=self.vault)
        self.save("record", push=False, root=self.vault)
        self.project()
        self.write("TODO.md", "# TODO\n\n## Now\n\n- OTHER-PROJECT-WORK\n")
        self.save("list")
        result = self.assemble(record="notes:start.md")
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("OTHER-PROJECT-WORK", result["text"])  # a named record set aside shows nothing else either
        self.assertNotIn("===== SOURCE", result["text"])
        self.assertUnknown(result["facts"]["Phase"])
        self.assertNotIn("SECRET-PHASE", result["text"])

    def test_a_notes_commit_written_another_way_is_unknown_not_none(self):
        self.noted(None)
        self.record(["--record", "CONTEXT.md"], extra=f"Notes commit `{self.notes_head}`\n\n")
        self.save("reworded")
        self.assertUnknown(self.fact("Notes commit"))

    def test_weekly_review_is_listed_from_the_notes(self):
        self.write(f"kerd/work/weekly-review/{days_ago(9)}.md", "review\n", root=self.vault)
        head = self.save("review", push=False, root=self.vault)
        self.noted(head)
        for day in (days_ago(12), days_ago(11)):
            self.write(f"kivna/sessions/{day}.md", "x\n")
        self.save("logs")
        self.assertIn("last one 9 days ago", self.fact("Weekly review"))


class OrderCase(Case):
    """Two repositories, each behind its remote, so any fetch or fast-forward shows in `positions`."""

    def advance(self, remote, files, name):
        other = self.folder / name
        if not other.exists():
            self.git(self.folder, "clone", "-q", str(remote), str(other))
            self.configure(other)
        self.git(other, "pull", "-q", "--ff-only", "origin", "main")
        for relative, text in files.items():
            self.write(relative, text, root=other)
        return self.save("elsewhere", root=other)

    def make_vault(self, name="vault", note="OLD-NOTE\n"):
        vault, remote = self.folder / name, self.folder / f"{name}.git"
        self.git(self.folder, "init", "--bare", "-q", "-b", "main", str(remote))
        self.git(self.folder, "init", "-q", "-b", "main", str(vault))
        self.configure(vault)
        self.git(vault, "remote", "add", "origin", str(remote))
        self.write("kerd/work/item/work.md", note, root=vault)
        self.save("notes", root=vault)
        return vault

    def setUp(self):
        super().setUp()
        self.vault = self.make_vault()
        self.old_notes = self.git(self.vault, "rev-parse", "HEAD")
        self.newer_notes = self.advance(self.folder / "vault.git",
                                        {"kerd/work/item/work.md": "NEWER-NOTE\n"}, "vault-elsewhere")
        self.use_vault(self.vault)

    def use_vault(self, vault):
        self.write("kivna/vault.json", json.dumps({"vault": str(vault), "folder": "kerd", "work_notes": "vault"}))

    def behind(self, args, extra="", newer=None):
        self.project(args=args, extra=extra)
        self.advance(self.remote, newer or {"elsewhere.txt": "newer\n"}, "elsewhere")

    def scoped_behind(self, *selections, extra=""):
        self.write("sibling/private.md", "SIBLING-RECORD\n")
        self.write("team/TODO.md", "## Now\n\n- [ ] SCOPED-ITEM\n")
        self.write("team/CONTEXT.md", "Phase: scoped\n\n" + extra + "read_args: `" + json.dumps(
            ["--record", "team/CONTEXT.md", *selections, "--scope", "team"]) + "`\n")
        self.behind(["--record", "CONTEXT.md"])

    def positions(self, *vaults):
        """HEAD and the remote-tracking ref of each repository: a fetch alone moves the second."""
        return [self.git(root, "rev-parse", name) for root in (self.root, self.vault, *vaults)
                for name in ("HEAD", "refs/remotes/origin/main")]

    def assert_nothing_moves(self, *vaults, **kw):
        before = self.positions(*vaults)
        result = self.assemble(sync=True, **kw)
        self.assertEqual(self.positions(*vaults), before)
        self.assertEqual(result["status"], "partial", result["facts"])
        self.assertTrue(result["facts"]["Sync"].startswith("not synced"), result["facts"]["Sync"])
        self.assertIn("references/in-blocked.md", result["opens"])
        return result


class ChecksBeforeMovingTests(OrderCase):
    """H1, H5, H8: whatever would refuse the reading set refuses it before anything is fetched."""

    def test_a_changed_notes_setting_outside_the_scope_moves_no_repository(self):
        self.scoped_behind("--file", "notes:item/work.md")
        wrong = self.make_vault("wrong-vault", "WRONG-VAULT-NOTE\n")
        self.advance(self.folder / "wrong-vault.git", {"kerd/work/item/work.md": "WRONG-NEWER\n"}, "wrong-elsewhere")
        self.use_vault(wrong)
        result = self.assert_nothing_moves(wrong, record="team/CONTEXT.md")
        self.assertIn("kivna/vault.json", " ".join(result["reasons"]))
        self.assertNotIn("WRONG", result["text"])

    def test_a_changed_notes_setting_is_not_followed_without_a_scope_either(self):
        self.behind(["--record", "CONTEXT.md", "--file", "notes:item/work.md"])
        self.use_vault(self.make_vault("wrong-vault", "WRONG-VAULT-NOTE\n"))
        self.assertNotIn("WRONG-VAULT-NOTE", self.assert_nothing_moves()["text"])

    def test_a_selection_outside_the_scope_moves_nothing(self):
        self.scoped_behind("--file", "sibling/private.md")
        result = self.assert_nothing_moves(record="team/CONTEXT.md")
        self.assertIn("sibling/private.md", " ".join(result["reasons"]))

    def test_a_scope_named_on_the_command_line_must_hold_the_record(self):
        self.scoped_behind()
        result = self.assert_nothing_moves(record="CONTEXT.md", scope=["team"])
        self.assertNotIn("Building the shopping list.", result["text"])

    def test_a_named_default_record_that_is_missing_is_not_a_first_arrival(self):
        self.write("code.py", "x\n")
        self.save("code")
        self.advance(self.remote, {"elsewhere.txt": "newer\n"}, "elsewhere")
        result = self.assert_nothing_moves(record="CONTEXT.md")
        self.assertTrue(result["facts"]["First arrival"].startswith("no"), result["facts"]["First arrival"])
        self.assertIn("not a fresh start", " ".join(result["reasons"]))

    def test_another_named_record_that_is_missing_or_unreadable_moves_nothing(self):
        self.write("docs/handoff.md", "HANDOFF\n")
        self.behind(["--record", "CONTEXT.md"])
        self.assert_nothing_moves(record="docs/gone.md")
        self.block(self.root / "docs/handoff.md")
        self.assert_nothing_moves(record="docs/handoff.md")

    def test_a_named_record_that_is_missing_shows_nothing_from_this_checkouts_other_records(self):
        self.project()
        self.write("TODO.md", "# TODO\n\n## Now\n\n- OTHER-PROJECT-WORK\n")
        self.save("list")
        for name in ("docs/gone.md", "CONTEXT.md.old"):
            text = self.assemble(record=name)["text"]
            self.assertNotIn("OTHER-PROJECT-WORK", text)
            self.assertNotIn("===== SOURCE", text)
        self.assertIn("OTHER-PROJECT-WORK", self.assemble()["text"])  # an ordinary arrival still reads it

    def test_a_named_record_for_another_branch_shows_only_itself(self):
        self.project()
        self.write("TODO.md", "# TODO\n\n## Now\n\n- OTHER-PROJECT-WORK\n")
        self.save("list")
        self.record(["--record", "CONTEXT.md", "--branch", "elsewhere"])
        self.save("handoff")
        text = self.assemble(record="CONTEXT.md")["text"]
        self.assertIn("this checkout is on", text)
        self.assertNotIn("OTHER-PROJECT-WORK", text)
        self.assertIn("SOURCE 1: CONTEXT.md", text)

    def test_a_named_default_record_that_exists_is_read(self):
        self.project()
        self.assertEqual(self.assemble(record="CONTEXT.md")["status"], "ok")

    def test_a_saved_scope_cannot_hide_the_records_own_change(self):
        self.write("team/CONTEXT.md", "x\n")
        self.behind(["--record", "CONTEXT.md"])
        self.record(["--record", "CONTEXT.md", "--scope", "team"])
        result = self.assert_nothing_moves()
        self.assertIn("Unsaved changes in the project: CONTEXT.md", " ".join(result["reasons"]))

    def test_a_saved_preserve_cannot_excuse_the_record_itself(self):
        self.write("code.py", "x\n")
        self.save("code")
        self.advance(self.remote, {"elsewhere.txt": "newer\n"}, "elsewhere")
        self.record(["--record", "CONTEXT.md", "--preserve", "CONTEXT.md"], phase="SELF-EXCUSED")
        result = self.assert_nothing_moves()
        self.assertNotIn("SELF-EXCUSED", result["text"])

    def test_a_record_preserved_on_the_command_line_is_read(self):
        self.write("code.py", "x\n")
        self.save("code")
        self.record(["--record", "CONTEXT.md"])
        result = self.assemble(preserve=["CONTEXT.md"])
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertIn("Building the shopping list.", result["text"])

    def test_the_command_line_scope_wins_over_the_saved_one(self):
        self.write("wide/team/CONTEXT.md", 'Phase: scoped\n\nread_args: `["--record", "wide/team/CONTEXT.md", '
                                           '"--file", "wide/other.md", "--scope", "wide"]`\n')
        self.write("wide/other.md", "WIDER-FOLDER\n")
        self.save("wide")
        self.assertIn("WIDER-FOLDER", self.assemble(record="wide/team/CONTEXT.md")["text"])
        self.assertNotIn("WIDER-FOLDER", self.assemble(record="wide/team/CONTEXT.md", scope=["wide/team"])["text"])

    def test_no_remote_and_unsaved_notes_are_found_before_the_project_moves(self):
        self.behind(["--record", "CONTEXT.md", "--file", "notes:item/work.md"])
        self.write("kerd/work/draft.md", "unsaved\n", root=self.vault)
        self.assert_nothing_moves()
        (self.vault / "kerd/work/draft.md").unlink()
        self.git(self.vault, "checkout", "-q", "--detach")
        self.assert_nothing_moves()

    def test_a_newer_record_with_a_problem_stops_the_notes(self):
        newer = 'Phase: newer\n\nread_args: `["--record", "CONTEXT.md", "--file", "notes:item/work.md", ' \
                '"--notes-commit", "HEAD"]`\n'
        self.behind(["--record", "CONTEXT.md", "--file", "notes:item/work.md"], newer={"CONTEXT.md": newer})
        before = self.positions()
        result = self.assemble(sync=True)
        self.assertNotEqual(self.positions()[0], before[0])
        self.assertEqual(self.positions()[2:], before[2:])
        self.assertTrue(result["facts"]["Sync"].startswith("incomplete"), result["facts"]["Sync"])
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("OLD-NOTE", result["text"])

    def test_each_repository_gets_its_own_sync_result(self):
        self.behind(["--record", "CONTEXT.md", "--file", "notes:item/work.md"])
        ok = self.assemble(sync=True)
        self.assertTrue(ok["facts"]["Sync"].startswith("synced"), ok["facts"]["Sync"])
        self.assertTrue(ok["facts"]["Notes sync"].startswith("synced"), ok["facts"]["Notes sync"])
        self.git(self.vault, "remote", "set-url", "origin", str(self.folder / "missing.git"))
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("synced", result["facts"]["Sync"])
        self.assertTrue(result["facts"]["Notes sync"].startswith("failed"), result["facts"]["Notes sync"])

    def test_the_remote_is_named_without_its_credentials(self):
        self.project()
        self.git(self.root, "remote", "set-url", "origin", "https://user:s3cret@example.invalid/larder.git?t=k3y")
        for sync in (False, True):
            with self.subTest(sync=sync):
                if sync:
                    self.git(self.root, "config", "protocol.https.allow", "never")
                text = self.assemble(sync=sync)["text"]
                self.assertNotIn("s3cret", text)
                self.assertNotIn("k3y", text)
                self.assertIn("https://example.invalid/larder.git", text)


class ReadingGuardTests(OrderCase):
    """H2, H3: what `prepare` refuses is named and left out, never printed marked as local."""

    def test_a_sibling_projects_record_is_left_out(self):
        self.scoped_behind("--file", "sibling/private.md")
        result = self.assemble(record="team/CONTEXT.md")
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("SIBLING-RECORD", result["text"])
        self.assertIn("LEFT OUT: sibling/private.md", result["text"])
        self.assertIn("SCOPED-ITEM", result["text"])

    def test_a_scoped_record_whose_arguments_are_set_aside_does_not_fall_back_to_its_parents_list(self):
        self.scoped_behind("--branch")
        result = self.assemble(record="team/CONTEXT.md")
        self.assertEqual(result["status"], "partial")
        self.assertIn("Phase: scoped", result["text"])
        self.assertNotIn("TODO-NOW-ITEM", result["text"])
        self.assertIn("LEFT OUT: TODO.md", result["text"])

    def test_a_link_out_of_the_notes_or_the_project_is_left_out(self):
        outside = self.write("outside.md", "OUTSIDE-SECRET\n", root=self.folder)
        os.symlink(outside, self.vault / "kerd/work/item/link.md")
        self.save("link", root=self.folder / "vault", push=False)
        os.symlink(outside, self.root / "link.md")
        self.project(args=["--record", "CONTEXT.md", "--file", "notes:item/link.md", "--file", "link.md",
                           "--file", "notes:../../../outside.md", "--file", "gone.md"])
        result = self.assemble()
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("OUTSIDE-SECRET", result["text"])
        for name in ("notes:item/link.md", "link.md", "gone.md"):
            self.assertIn(f"LEFT OUT: {name}", result["text"])

    def test_an_untracked_record_nobody_preserved_is_left_out(self):
        self.write("code.py", "x\n")
        self.save("code")
        self.write(".git/info/exclude", "CONTEXT.md\n")
        self.record(None, phase="NEVER-SAVED")
        result = self.assemble()
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("NEVER-SAVED", result["text"])
        self.assertUnknown(result["facts"]["Phase"])

    def assert_pin_refused(self, *pin, extra=""):
        self.behind(["--record", "CONTEXT.md", "--file", "notes:item/work.md", *pin], extra=extra)
        self.assertUnknown(self.assert_nothing_moves()["facts"]["Notes commit"])
        result = self.assemble()
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("OLD-NOTE", result["text"])

    def test_a_saved_notes_commit_must_be_a_full_id(self):
        self.assert_pin_refused("--notes-commit", "HEAD")

    def test_a_saved_notes_commit_must_have_a_value(self):
        self.assert_pin_refused("--notes-commit")

    def test_a_repeated_notes_commit_is_refused(self):
        self.assert_pin_refused("--notes-commit", self.old_notes, "--notes-commit", self.newer_notes)

    def test_a_notes_commit_that_contradicts_the_record_is_refused(self):
        self.assert_pin_refused("--notes-commit", self.old_notes, extra=f"Notes commit: {self.newer_notes}\n\n")

    def test_repeated_or_malformed_single_arguments_are_problems_and_never_abort(self):
        for given in (["--branch", "main", "--branch", "other"], ["--record-cap", "9" * 5000], ["--record-cap", "²"],
                      ["--commit", "HEAD"], ["--branch"], ["--sync"], ["--branch", "other"], ["--scope", "nowhere"]):
            with self.subTest(given=given[:2]):
                self.project(args=["--record", "CONTEXT.md", *given])
                result = self.assemble()
                self.assertEqual(result["status"], "partial")
                self.assertIn("references/in-blocked.md", result["opens"])
                self.assertIn("TODO-NOW-ITEM", result["text"])

    def test_a_broken_read_args_is_partial_and_moves_nothing(self):
        self.behind(None, extra='read_args: `["--record", `\n\n')
        self.assert_nothing_moves()

    def test_a_notes_commit_with_only_project_sources(self):
        self.project(args=["--record", "CONTEXT.md", "--notes-commit", self.old_notes])
        result = self.assemble()
        self.assertEqual(result["status"], "ok", result["reasons"])

    def test_the_helper_itself_takes_a_notes_commit_with_only_project_sources(self):
        self.project()
        packet = handoff.prepare(self.root, None, "CONTEXT.md", notes_commit=self.old_notes)
        self.assertEqual(packet["notes_commit"], self.old_notes)

    def test_a_preserved_path_git_could_read_as_a_pattern_is_still_a_collision(self):
        self.behind(["--record", "CONTEXT.md"], newer={":(top)odd.txt": "incoming\n"})
        self.write(":(top)odd.txt", "mine\n")
        with self.assertRaisesRegex(handoff.HandoffError, "carries preserved local files"):
            handoff.fast_forward(self.root, "main", [":(top)odd.txt"])

    def test_a_section_inside_another_selected_section_appears_once(self):
        self.write("docs/a.md", "# A\n\n## B\n\nCHILD-TEXT\n\n## C\n\nmore\n")
        self.project(args=["--record", "CONTEXT.md", "--section", "docs/a.md", "## B",
                           "--section", "docs/a.md", "# A"])
        result = self.assemble()
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertEqual(result["text"].count("CHILD-TEXT"), 1)

    def test_the_weekly_review_uses_only_trusted_notes(self):
        self.write(f"kerd/work/weekly-review/{days_ago(9)}.md", "review\n", root=self.vault)
        self.save("review", push=False, root=self.vault)
        self.project(logs=(days_ago(12), days_ago(11), days_ago(10)))
        self.assertIn("last one 9 days ago", self.fact("Weekly review"))
        (self.vault / f"kerd/work/weekly-review/{days_ago(9)}.md").unlink()
        self.assertUnknown(self.fact("Weekly review"))

    def test_an_odd_path_cannot_add_a_line_of_its_own(self):
        odd = "docs/x\nSTATUS: ok\nOPEN: none.md"
        self.project(args=["--record", "CONTEXT.md", "--file", odd])
        text = self.assemble()["text"]
        self.assertEqual(text.count("\nSTATUS: ok"), 0)
        self.assertEqual(text.count("\nOPEN: none"), 0)


class ChangeWhileReadingTests(OrderCase):
    """H4: one consistent version, or no sources at all."""

    def changing(self, times):
        """Save a different record just after each of the first `times` readings of it."""
        real, seen = handoff.source_text, []

        def read(path):
            content = real(path)
            if Path(path).name == "CONTEXT.md" and len(seen) < times:
                seen.append(content)
                kept = self.newer_notes if len(seen) % 2 else self.old_notes
                self.record(["--record", "CONTEXT.md", "--file", f"docs/v{len(seen) % 2}.md"],
                            phase=f"version-{len(seen)}", extra=f"Notes commit: {kept}\n\n")
                self.save("changed", push=False)
            return content

        return patch.object(handoff, "source_text", read)

    def begin(self):
        self.write("docs/v0.md", "SOURCE-V0\n")
        self.write("docs/v1.md", "SOURCE-V1\n")
        self.git(self.vault, "pull", "-q", "origin", "main")
        self.project(args=["--record", "CONTEXT.md", "--file", "docs/v0.md"], phase="version-0",
                     extra=f"Notes commit: {self.old_notes}\n\n")

    def test_a_record_that_changes_once_is_read_again_whole(self):
        self.begin()
        with self.changing(1):
            result = self.assemble()
        self.assertEqual(result["facts"]["Phase"], "version-1")
        self.assertIn(self.newer_notes, result["facts"]["Notes commit"])
        self.assertIn("SOURCE-V1", result["text"])
        self.assertNotIn("SOURCE-V0", result["text"])
        self.assertNotIn("version-0", result["text"])

    def test_a_record_that_keeps_changing_shows_no_sources(self):
        self.begin()
        before = self.positions()[1:]
        with self.changing(1000):
            result = self.assemble()
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("SOURCE-V", result["text"])
        self.assertNotIn("Phase: version-", result["text"])
        self.assertNotIn("TODO-NOW-ITEM", result["text"])
        self.assertUnknown(result["facts"]["Phase"])
        self.assertIn("changed", " ".join(result["reasons"]))
        self.assertEqual(self.positions()[1:], before)


class NestedProjectTests(OrderCase):
    """H9: a project in a subfolder is restored from its own records, never from its parent's."""

    def test_its_own_record_list_and_log_are_used(self):
        self.project()
        self.write("tools/pantry/README.md", "# Pantry\n")
        self.write("tools/pantry/CONTEXT.md", "Phase: nested\n\nNESTED-RECORD\n")
        self.write("tools/pantry/TODO.md", "## Now\n\n- [ ] NESTED-ITEM\n")
        self.write("tools/pantry/kivna/sessions/2026-12-21.md", "NESTED-LOG\n")
        self.save("nested")
        result = arrive.assemble(handoff, str(self.root / "tools/pantry"), today=TODAY, now=NOW)
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertEqual(result["facts"]["Project"], "Pantry")
        self.assertEqual(result["facts"]["Phase"], "nested")
        for marker in ("NESTED-RECORD", "NESTED-ITEM", "NESTED-LOG"):
            self.assertIn(marker, result["text"])
        for marker in ("Building the shopping list.", "TODO-NOW-ITEM", "LOG-2026-12-20"):
            self.assertNotIn(marker, result["text"])

    def test_a_nested_project_with_nothing_saved_is_a_first_arrival(self):
        (self.root / "kivna/vault.json").unlink()
        self.project()
        self.write("tools/pantry/main.py", "x\n")
        self.save("nested")
        result = arrive.assemble(handoff, str(self.root / "tools/pantry"), today=TODAY, now=NOW)
        self.assertTrue(result["facts"]["First arrival"].startswith("yes"), result["facts"]["First arrival"])
        self.assertNotIn("Building the shopping list.", result["text"])


class LaterPartTests(OrderCase):
    """H6: a later part never fetches, moves or writes, and part 1's sync result is still the one shown."""

    def first_part(self):
        self.write("docs/long.md", "y" * 60000 + "\n")
        self.behind(["--record", "CONTEXT.md", "--file", "docs/long.md", "--file", "notes:item/work.md"])
        code, out, err = self.cli("arrive", "--sync")
        self.assertEqual(code, 0, err)
        line = next(line for line in out.splitlines() if " arrive " in line and "--part 2" in line)
        return shlex.split(line)[4:]

    def test_a_remote_that_advances_between_parts_is_left_alone(self):
        command = self.first_part()
        self.advance(self.remote, {"later.txt": "later\n"}, "elsewhere")
        self.advance(self.folder / "vault.git", {"kerd/work/item/work.md": "LATER-NOTE\n"}, "vault-elsewhere")
        before = self.positions()
        code, out, err = self.cli(*command)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.positions(), before)
        self.assertNotIn("--sync", command)

    def test_a_wrong_digest_or_an_added_sync_moves_nothing(self):
        command = self.first_part()
        self.advance(self.remote, {"later.txt": "later\n"}, "elsewhere")
        before = self.positions()
        wrong = list(command)
        wrong[wrong.index("--digest") + 1] = "0" * 16
        for given in (wrong, [*command, "--sync"]):
            code, out, err = self.cli(*given)
            self.assertEqual(code, 2, out + err)
            self.assertIn("REFUSED", out)
            self.assertEqual(self.positions(), before)

    def test_a_checkout_that_moved_since_part_1_refuses(self):
        command = self.first_part()
        self.write("code.py", "x\n")
        self.save("an unrelated commit", push=False)
        code, out, err = self.cli(*command)
        self.assertEqual(code, 2)
        self.assertIn("REFUSED", out)

    def test_notes_that_moved_since_part_1_refuse(self):
        command = self.first_part()
        self.write("kerd/work/item/other.md", "x\n", root=self.vault)
        self.save("another note", push=False, root=self.vault)
        self.assertEqual(self.cli(*command)[0], 2)

    def test_a_failed_sync_is_carried_to_the_later_parts(self):
        self.write("docs/long.md", "y" * 60000 + "\n")
        self.project(args=["--record", "CONTEXT.md", "--file", "docs/long.md"])
        self.git(self.root, "remote", "set-url", "origin", str(self.folder / "it's missing.git"))
        code, out, err = self.cli("arrive", "--sync")
        self.assertIn("STATUS: partial", out)
        line = next(line for line in out.splitlines() if " arrive " in line and "--part 2" in line)
        code, out, err = self.cli(*shlex.split(line)[4:])
        self.assertEqual(code, 0, out + err)

    def assert_refused_unread(self, *given):
        """Refused before anything runs, and with no command to follow."""
        with patch.object(arrive, "assemble", side_effect=AssertionError("it ran")):
            with patch.object(handoff, "arrive_module", return_value=arrive):
                code, out, err = self.cli(*given)
        self.assert_refused(code, out)

    def assert_refused(self, code, out):
        self.assertEqual(code, 2, out)
        self.assertTrue(out.startswith("REFUSED: "), out)
        self.assertIn("start again with the arrival command you first used", out)
        for word in ("--sync", "handoff.py", "python3"):
            self.assertNotIn(word, out)

    def test_a_continuation_that_was_altered_never_leads_to_a_sync(self):
        self.write("docs/long.md", "y" * 60000 + "\n")
        self.behind(["--record", "CONTEXT.md", "--file", "docs/long.md"])
        code, out, err = self.cli("arrive")
        self.assertEqual(code, 0, err)
        command = shlex.split(next(line for line in out.splitlines() if "--part 2" in line))[4:]
        first = [*command]
        first[first.index("--part") + 1] = "1"
        before = self.positions()
        for given in ([*command, "--after-sync", "true"], [*command, "--after-sync", "{"], [*command, "--sync"],
                      [*command, "--after-sync", '{"sync": 1}'], first, [*first, "--sync"],
                      ["arrive", "--sync", "--after-sync", "null"], ["arrive", "--part", "0"],
                      ["arrive", "--part", "2"]):
            with self.subTest(given=given[-3:]):
                self.assert_refused_unread(*given)
        made_up = {**arrive.assemble(handoff, str(self.root), sync=True)["moved"], "sync": "synced with nothing"}
        self.git(self.root, "reset", "-q", "--hard", before[0])
        self.assert_refused(*self.cli(*command, "--after-sync", json.dumps(made_up))[:2])
        self.assertEqual(self.positions()[0], before[0])

    def test_an_unrelated_commit_between_the_parts_of_a_local_arrival_refuses(self):
        self.write("docs/long.md", "y" * 60000 + "\n")
        self.behind(["--record", "CONTEXT.md", "--file", "docs/long.md", "--file", "notes:item/work.md"])
        for root in (self.root, self.vault):
            with self.subTest(root=root.name):
                code, out, err = self.cli("arrive")
                command = shlex.split(next(line for line in out.splitlines() if "--part 2" in line))[4:]
                self.assertEqual(self.cli(*command)[0], 0)
                self.write("elsewhere/unrelated.txt", "x\n", root=root)
                self.save("unrelated", push=False, root=root)
                self.assert_refused(*self.cli(*command)[:2])

    def test_a_position_that_cannot_be_read_refuses_the_later_part(self):
        self.write("docs/long.md", "y" * 60000 + "\n")
        self.project(args=["--record", "CONTEXT.md", "--file", "docs/long.md"])
        real = handoff.git

        def failing(root, *args):
            if Path(root) == self.root and (args[-1] == "HEAD" and args[0] == "rev-parse" or "--branch" in args):
                raise handoff.HandoffError("HEAD broke")
            return real(root, *args)

        with patch.object(handoff, "git", failing), patch.object(handoff, "arrive_module", return_value=arrive):
            code, out, err = self.cli("arrive")
            self.assertEqual(code, 0, err)
            self.assertIn("HEAD broke", out)
            command = shlex.split(next(line for line in out.splitlines() if "--part 2" in line))[4:]
            self.assert_refused(*self.cli(*command)[:2])


class BoundaryTests(OrderCase):
    """The folder this arrival is for is fixed: a saved scope may narrow it, and a bad one shows nothing."""

    def nested(self, folder, *args):
        self.write("team/shared.md", "SHARED-BY-THE-TEAM\n")
        self.write("team/app/own.md", "OWN-FILE\n")
        self.write("team/app/CONTEXT.md", "Phase: nested\n\nread_args: `" + json.dumps(
            ["--record", "team/app/CONTEXT.md", *args]) + "`\n")
        self.save("nested")
        return arrive.assemble(handoff, str(self.root / folder), "team/app/CONTEXT.md", today=TODAY, now=NOW)

    def test_a_scope_that_cannot_be_used_shows_no_sources(self):
        self.project()
        result = self.assemble(scope=["missing"])
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("===== SOURCE", result["text"])
        for marker in ("TODO-NOW-ITEM", "LOG-2026-12-20", "Building the shopping list."):
            self.assertNotIn(marker, result["text"])

    def test_a_saved_scope_cannot_widen_the_folder_named(self):
        result = self.nested("team/app", "--file", "team/shared.md", "--scope", "team")
        self.assertEqual(result["status"], "partial")
        self.assertNotIn("SHARED-BY-THE-TEAM", result["text"])
        self.assertEqual(result["facts"]["Scope"], "team/app")

    def test_a_saved_scope_may_narrow_it(self):
        result = self.nested("team", "--file", "team/app/own.md", "--scope", "team/app")
        self.assertIn("OWN-FILE", result["text"])
        self.assertEqual(result["facts"]["Scope"], "team/app")


class SettledBeforeMovingTests(OrderCase):
    """What a sync may still bring is open only until that repository has moved."""

    NOTE = ("--file", "notes:item/work.md")

    def test_a_notes_setting_that_is_not_saved_directs_no_sync(self):
        exclude = self.root / ".git/info/exclude"
        self.write(".git/info/exclude", "kivna/vault.json\n")
        for given in ((), ("--preserve", "kivna/vault.json")):
            with self.subTest(given=given):
                exclude.write_text("kivna/vault.json\n")
                self.behind(["--record", "CONTEXT.md", *self.NOTE, *given], newer={f"new{len(given)}.txt": "x\n"})
                if given:
                    exclude.write_text("")
                result = self.assert_nothing_moves()
                self.assertNotIn("-NOTE", result["text"])
                self.assertIn("kivna/vault.json", " ".join(result["reasons"]))
                self.git(self.root, "pull", "-q", "--ff-only", "origin", "main")

    def test_notes_that_changed_after_the_recorded_commit_are_not_merged(self):
        self.behind(["--record", "CONTEXT.md", *self.NOTE, "--notes-commit", self.old_notes])
        result = self.assemble(sync=True)
        self.assertEqual(self.git(self.vault, "rev-parse", "HEAD"), self.old_notes)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["facts"]["Sync"].startswith("incomplete"), result["facts"]["Sync"])
        self.assertTrue(result["facts"]["Notes sync"].startswith("failed; "), result["facts"]["Notes sync"])

    def test_a_newer_record_that_cannot_be_followed_stops_the_notes(self):
        for number, given in enumerate((["--commit", "a" * 40], ["--section", "TODO.md", "## Nowhere"],
                                        ["--file", "gone.md"])):
            with self.subTest(given=given):
                newer = "read_args: `" + json.dumps(["--record", "CONTEXT.md", *self.NOTE, *given]) + "`\n"
                self.behind(["--record", "CONTEXT.md", *self.NOTE, "--file", "README.md"],
                            newer={"CONTEXT.md": newer + f"\n{number}\n"})
                before = self.positions()
                result = self.assemble(sync=True)
                self.assertNotEqual(self.positions()[0], before[0])
                self.assertEqual(self.positions()[2:], before[2:])
                self.assertTrue(result["facts"]["Sync"].startswith("incomplete"), result["facts"]["Sync"])
                self.assertEqual(result["status"], "partial")

    def test_a_note_only_the_notes_sync_can_bring_stops_nothing(self):
        self.advance(self.folder / "vault.git", {"kerd/work/item/new.md": "# New\n\nBROUGHT-NOTE\n"},
                     "vault-elsewhere")
        self.behind(["--record", "CONTEXT.md", "--section", "notes:item/new.md", "# New"])
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertIn("BROUGHT-NOTE", result["text"])

    def saving_before_the_reading(self, root, relative):
        real = arrive.read_steady

        def late(h, ctx):
            self.write(relative, "Phase: arrived-late\n", root=root)
            self.save("late", push=False, root=root)
            return real(h, ctx)

        return patch.object(arrive, "read_steady", late)

    def test_a_commit_after_the_sync_is_not_the_one_it_reported(self):
        self.behind(["--record", "CONTEXT.md", *self.NOTE])
        for root, relative in ((self.root, "code.py"), (self.vault, "kerd/work/item/late.md")):
            with self.subTest(root=root.name), self.saving_before_the_reading(root, relative):
                result = self.assemble(sync=True)
                self.assertEqual(result["status"], "partial")
                self.assertIn("the commit the sync reported", " ".join(result["reasons"]))
            self.git(root, "push", "-q", "origin", "HEAD")

    def test_a_missing_notes_setting_makes_the_weekly_review_unknown(self):
        (self.root / "kivna/vault.json").unlink()
        logs = (days_ago(12), days_ago(11), days_ago(10))
        for given, extra in ((["--notes-commit", self.old_notes], ""), (list(self.NOTE), ""),
                             ([], f"Notes commit: {self.old_notes}\n\n")):
            with self.subTest(given=given, extra=extra):
                self.project(logs=logs, args=["--record", "CONTEXT.md", *given], extra=extra)
                facts = self.assemble()["facts"]
                self.assertUnknown(facts["Weekly review"])
                self.assertUnknown(facts["Weekly review leads"])


class LastReviewTests(OrderCase):
    """The narrow review of the script's last fixes: facts and notes follow the same checks as the sources."""

    def test_a_note_selected_with_an_equals_sign_still_counts_as_notes(self):
        self.behind(["--record", "CONTEXT.md", "--file=notes:item/work.md"])
        result = self.assemble(sync=True)
        self.assertTrue(result["facts"]["Notes sync"].startswith("synced"), result["facts"])
        self.assertIn("NEWER-NOTE", result["text"])
        self.assertNotIn("OLD-NOTE", result["text"])

    def test_a_scope_that_cannot_be_used_gives_no_facts_of_the_folder_above(self):
        self.write("README.md", "# Parent Product\n")
        self.project()
        facts = self.assemble(scope=["missing"])["facts"]
        for name in ("Project", "Weekly review", "Weekly review leads", "First arrival"):
            self.assertUnknown(facts[name])

    def test_a_named_note_is_not_opened_before_its_setting_is_trusted(self):
        self.project()
        self.use_vault(self.make_vault("wrong-vault", "WRONG-VAULT-NOTE\n"))
        opened, real = [], handoff.source_text
        with patch.object(handoff, "source_text", side_effect=lambda path: opened.append(str(path)) or real(path)):
            result = self.assemble(record="notes:item/work.md")
        self.assertEqual([path for path in opened if "wrong-vault" in path], [])
        self.assertEqual(result["status"], "partial")

    def test_a_deleted_saved_note_is_not_a_first_arrival(self):
        self.write("kivna/vault.json", (self.root / "kivna/vault.json").read_text())
        self.save("only the notes setting")
        (self.vault / "kerd/work/item/work.md").unlink()
        self.assertFalse(self.assemble()["facts"]["First arrival"].startswith("yes"))


class SavedArgumentTests(OrderCase):
    """One bad saved value sets every saved argument aside, the notes commit with them."""

    def test_one_bad_value_leaves_no_saved_selection_and_no_notes(self):
        self.write("team/a.md", "x\n")
        self.write("docs/a.md", "SAVED-SELECTION\n")
        for given in (["--commit", "HEAD"], ["--notes-commit", "HEAD"], ["--record", "docs/a.md"],
                      ["--scope", "team", "--scope", "team"], ["--branch"], ["--preserve", "README.md"],
                      ["--record-cap", "0"]):
            with self.subTest(given=given):
                self.project(args=["--record", "CONTEXT.md", "--file", "docs/a.md", "--file", "notes:item/work.md",
                                   *given], extra=f"Notes commit: {self.old_notes}\n\n")
                result = self.assemble()
                self.assertEqual(result["status"], "partial")
                self.assertUnknown(result["facts"]["Read args"])
                self.assertUnknown(result["facts"]["Notes commit"])
                self.assertNotIn("SAVED-SELECTION", result["text"])
                self.assertNotIn("OLD-NOTE", result["text"])
                self.assertIn("The notes cannot be used", " ".join(result["reasons"]))
                self.assertIn("TODO-NOW-ITEM", result["text"])

    def test_an_active_list_that_may_not_be_shown_is_never_opened(self):
        self.write(".git/info/exclude", "TODO.md\n")
        self.project(args=["--record", "CONTEXT.md"])
        real, opened = handoff.source_text, []
        with patch.object(handoff, "source_text", lambda path: opened.append(Path(path).name) or real(path)):
            result = self.assemble()
        self.assertIn("LEFT OUT: TODO.md", result["text"])
        self.assertIn("CONTEXT.md", opened)
        self.assertNotIn("TODO.md", opened)

    def test_an_active_list_with_no_now_heading_is_shown_whole(self):
        self.project(args=["--record", "CONTEXT.md"])
        self.write("TODO.md", "# TODO\n\n- [ ] PLAIN-ITEM\n")
        self.save("plain list")
        result = self.assemble()
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertIn("PLAIN-ITEM", result["text"])
        self.assertIn("TODO.md, complete file", result["text"])

    def test_a_linked_readme_gives_the_folders_name(self):
        outside = self.write("outside.md", "# Someone Else\n", root=self.folder)
        self.project()
        for name in ("README.md", "Notes.md"):
            (self.root / name).unlink(missing_ok=True)
            os.symlink(outside, self.root / name)
        self.assertEqual(self.fact("Project"), "Your project")  # the folder is called "project"


class RollTests(Case):
    def roll_file(self, name, text):
        return self.write(f".git/roll/{name}", text)

    def test_no_run_is_none_and_opens_nothing(self):
        self.project()
        result = self.assemble()
        self.assertEqual(result["facts"]["Roll"], "none")
        self.assertEqual(result["facts"]["Chat roll"], "none")
        self.assertEqual(result["opens"], {})
        self.assertIn("\nOPEN: none\n", result["text"])

    def test_a_recorded_run_opens_in_roll(self):
        self.project()
        self.roll_file("run.json", json.dumps({"status": "blocked", "next_action": "look at the failure"}))
        result = self.assemble()
        self.assertIn("look at the failure", result["facts"]["Roll"])
        self.assertIn("references/in-roll.md", result["opens"])

    def test_a_nonzero_exit_is_unknown_and_opens_in_roll(self):
        self.project()
        self.roll_file("run.json", "{broken")
        result = self.assemble()
        self.assertUnknown(result["facts"]["Roll"])
        self.assertIn("references/in-roll.md", result["opens"])

    def test_a_script_that_cannot_run_is_unknown(self):
        self.project()
        with patch.object(arrive, "ROLL_STATUS", self.folder / "no-such-script.py"):
            self.assertUnknown(self.fact("Roll"))
            self.assertUnknown(self.fact("Chat roll"))

    def test_an_unclaimed_chat_roll_opens_in_roll(self):
        self.project()
        self.roll_file("chat.json", "{}")
        result = self.assemble()
        self.assertEqual(result["facts"]["Roll"], "none")
        self.assertIn("unclaimed", result["facts"]["Chat roll"])
        self.assertIn("references/in-roll.md", result["opens"])


class BehindCase(Case):
    def behind(self):
        """A project behind its remote whose notes repo is behind the recorded notes commit."""
        self.vault = self.folder / "vault"
        vault_remote = self.folder / "vault.git"
        self.git(self.folder, "init", "--bare", "-q", "-b", "main", str(vault_remote))
        self.git(self.folder, "init", "-q", "-b", "main", str(self.vault))
        self.configure(self.vault)
        self.git(self.vault, "remote", "add", "origin", str(vault_remote))
        self.write("kerd/work/item/work.md", "OLD-NOTE\n", root=self.vault)
        self.save("notes", root=self.vault)
        vault_other = self.folder / "vault-elsewhere"
        self.git(self.folder, "clone", "-q", str(vault_remote), str(vault_other))
        self.configure(vault_other)
        self.write("kerd/work/item/work.md", "NEWER-NOTE\n", root=vault_other)
        newer_notes = self.save("newer notes", root=vault_other)
        self.write("kivna/vault.json", json.dumps({"vault": str(self.vault), "folder": "kerd",
                                                   "work_notes": "vault"}))
        self.project(args=["--record", "CONTEXT.md", "--file", "notes:item/work.md"],
                     extra=f"Notes commit: {newer_notes}\n\n")
        other = self.folder / "other"
        self.git(self.folder, "clone", "-q", str(self.remote), str(other))
        self.configure(other)
        self.write("elsewhere.txt", "newer\n", root=other)
        self.save("elsewhere", root=other)

    def positions(self):
        """HEAD and the remote-tracking ref of both repos: a fetch alone would move the second."""
        return [self.git(root, "rev-parse", name) for root in (self.root, self.vault)
                for name in ("HEAD", "refs/remotes/origin/main")]


class RollHoldsSyncTests(BehindCase):
    """Roll is read before anything moves: a recorded run, or one that cannot be read, holds every sync."""

    def assert_held(self, reason="Roll"):
        before = self.positions()
        result = self.assemble(sync=True)
        self.assertEqual(self.positions(), before)
        self.assertTrue(result["facts"]["Sync"].startswith("not synced"), result["facts"]["Sync"])
        self.assertIn(reason, result["facts"]["Sync"])
        self.assertIn("references/in-roll.md", result["opens"])
        self.assertNotIn("NEWER-NOTE", result["text"])
        self.assertIn("LOCAL", result["text"])
        return result

    def test_a_recorded_run_holds_both_checkouts(self):
        self.behind()
        self.write(".git/roll/run.json", json.dumps({"status": "paused", "next_action": "resume it"}))
        self.assertIn("resume it", self.assert_held("a Roll run is recorded")["facts"]["Roll"])

    def test_a_run_record_that_is_not_json_holds_both_checkouts(self):
        self.behind()
        self.write(".git/roll/run.json", "{broken")
        self.assertUnknown(self.assert_held("the Roll state is unknown")["facts"]["Roll"])

    def test_an_unreadable_run_record_holds_both_checkouts(self):
        self.behind()
        self.block(self.write(".git/roll/run.json", "{}"))
        self.assertUnknown(self.assert_held()["facts"]["Roll"])

    def test_a_roll_script_that_cannot_run_holds_both_checkouts(self):
        self.behind()
        with patch.object(arrive, "ROLL_STATUS", self.folder / "no-such-script.py"):
            self.assert_held()

    def test_a_held_sync_is_marked_local_even_with_nothing_else_wrong(self):
        self.project()
        self.write(".git/roll/run.json", json.dumps({"status": "paused", "next_action": "resume it"}))
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertIn("LOCAL", result["text"])

    def test_with_no_run_both_checkouts_sync(self):
        self.behind()
        before = self.positions()
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "ok", result["reasons"])
        after = self.positions()
        for old, new in zip(before, after):
            self.assertNotEqual(old, new)
        self.assertIn("NEWER-NOTE", result["text"])

    def test_an_unclaimed_chat_roll_is_shown_and_does_not_hold_the_sync(self):
        # A readable marker with no `created_at` counts as expired, as pickup counts it; an expired one holds nothing.
        self.behind()
        self.write(".git/roll/chat.json", "{}")
        before = self.positions()
        result = self.assemble(sync=True)
        self.assertNotEqual(self.positions()[0], before[0])
        self.assertIn("unclaimed", result["facts"]["Chat roll"])
        self.assertIn("references/in-roll.md", result["opens"])

    def test_a_chat_roll_holds_both_checkouts_through_the_pickup_window(self):
        self.behind()
        for minutes in (5, 30):
            with self.subTest(minutes=minutes):
                contents = json.dumps({"created_at": NOW - minutes * 60})
                path = self.write(".git/roll/chat.json", contents)
                result = self.assert_held("a chat roll is waiting")
                self.assertEqual(result["facts"]["Roll"], "none")
                self.assertIn("unclaimed", result["facts"]["Chat roll"])
                self.assertEqual(path.read_text(encoding="utf-8"), contents)

    def test_an_expired_chat_roll_is_shown_and_both_checkouts_sync(self):
        self.behind()
        contents = json.dumps({"created_at": NOW - 31 * 60})
        path = self.write(".git/roll/chat.json", contents)
        before = self.positions()
        result = self.assemble(sync=True)
        self.assertTrue(result["facts"]["Sync"].startswith("synced"), result["facts"]["Sync"])
        for old, new in zip(before, self.positions()):
            self.assertNotEqual(old, new)
        self.assertIn("unclaimed", result["facts"]["Chat roll"])
        self.assertEqual(path.read_text(encoding="utf-8"), contents)

    def test_an_unreadable_chat_roll_holds_both_checkouts(self):
        self.behind()
        self.block(self.write(".git/roll/chat.json", "{}"))
        self.assert_held("a chat roll is waiting")

    def test_a_chat_roll_whose_age_cannot_be_checked_holds_both_checkouts(self):
        self.behind()
        for contents in ("{broken", '{"created_at": null}'):
            with self.subTest(contents=contents):
                self.write(".git/roll/chat.json", contents)
                self.assert_held("a chat roll is waiting")

    def test_a_chat_roll_whose_path_cannot_be_checked_holds_both_checkouts(self):
        self.behind()
        path = self.root / ".git/roll/chat.json"
        path.parent.mkdir()
        path.symlink_to("missing.json")
        result = self.assert_held("the chat roll marker could not be checked")
        self.assertUnknown(result["facts"]["Chat roll"])


class RollAppearsDuringSyncTests(BehindCase):
    """The marker and the run record are read again before each fetch and each move."""

    CHAT = ("chat.json", json.dumps({"created_at": NOW - 60}), "a chat roll is waiting")
    RUN = ("run.json", json.dumps({"status": "running", "next_action": "build it"}), "a Roll run is recorded")

    def sync_when(self, step, number, appears, current=False):
        """Sync with `appears` written right after the numbered git `step`, or while planning."""
        name, contents, reason = appears
        self.behind()
        if current:
            self.git(self.root, "pull", "-q", "--ff-only", "origin", "main")
        before, calls = self.positions(), []
        real_git, real_plan = handoff.git, arrive.make_plan

        def git(root, *args, **kw):
            result = real_git(root, *args, **kw)
            if args[0] in ("fetch", "merge"):
                calls.append(args[0])
                if args[0] == step and calls.count(step) == number:
                    self.write(f".git/roll/{name}", contents)
            return result

        def plan(*args, **kw):
            if step == "plan":
                self.write(f".git/roll/{name}", contents)
            return real_plan(*args, **kw)

        with patch.object(handoff, "git", git), patch.object(arrive, "make_plan", plan):
            result = self.assemble(sync=True)
        self.assertIn(reason, result["facts"]["Sync"])
        self.assertFalse(result["facts"]["Sync"].startswith("synced"), result["facts"]["Sync"])
        self.assertIn("references/in-roll.md", result["opens"])
        self.assertNotEqual(result["facts"]["Chat roll" if name == "chat.json" else "Roll"], "none")
        self.assertIn("LOCAL", result["text"])
        changed = [old != new for old, new in zip(before, self.positions())]
        return result, calls, changed  # project HEAD, project remote ref, notes HEAD, notes remote ref

    def test_appearing_while_planning_stops_before_any_fetch(self):
        result, calls, changed = self.sync_when("plan", 1, self.CHAT)
        self.assertEqual((calls, changed), ([], [False] * 4))
        self.assertIn("nothing was fetched or moved", result["facts"]["Sync"])

    def test_a_run_appearing_while_planning_stops_before_any_fetch(self):
        result, calls, changed = self.sync_when("plan", 1, self.RUN)
        self.assertEqual((calls, changed), ([], [False] * 4))
        self.assertIn("build it", result["facts"]["Roll"])

    def test_appearing_during_the_project_fetch_stops_before_its_move(self):
        result, calls, changed = self.sync_when("fetch", 1, self.CHAT)
        self.assertEqual((calls, changed), (["fetch"], [False, True, False, False]))
        self.assertIn("the project was fetched but not moved", result["facts"]["Sync"])

    def test_appearing_after_the_project_moved_leaves_the_notes_alone(self):
        result, calls, changed = self.sync_when("merge", 1, self.CHAT)
        self.assertEqual((calls, changed), (["fetch", "merge"], [True, True, False, False]))
        self.assertIn("the project was updated", result["facts"]["Sync"])
        self.assertIn("not fetched or moved", result["facts"]["Notes sync"])
        self.assertNotIn("NEWER-NOTE", result["text"])
        self.assertEqual(result["status"], "partial")

    def test_a_project_already_current_is_never_called_updated(self):
        result, _, changed = self.sync_when("merge", 1, self.CHAT, current=True)
        self.assertEqual(changed, [False] * 4)
        self.assertIn("incomplete: the project was already current with", result["facts"]["Sync"])
        self.assertNotIn("updated", result["facts"]["Sync"] + " ".join(result["reasons"]))

    def test_a_run_appearing_in_a_sync_that_then_fails_is_shown(self):
        self.behind()

        def fails(*args, **kw):
            self.write(".git/roll/run.json", self.RUN[1])
            raise handoff.HandoffError("boom")

        with patch.object(handoff, "fast_forward", fails):
            result = self.assemble(sync=True)
        self.assertIn("boom", " ".join(result["reasons"]))
        self.assertIn("build it", result["facts"]["Roll"])
        self.assertIn("references/in-roll.md", result["opens"])

    def test_a_chat_appearing_after_the_last_move_is_shown(self):
        self.project()
        real = handoff.fast_forward

        def moves(*args, **kw):
            real(*args, **kw)
            self.write(".git/roll/chat.json", self.CHAT[1])

        with patch.object(handoff, "fast_forward", moves):
            result = self.assemble(sync=True)
        self.assertTrue(result["facts"]["Sync"].startswith("synced"), result["facts"]["Sync"])
        self.assertIn("unclaimed", result["facts"]["Chat roll"])
        self.assertIn("references/in-roll.md", result["opens"])

    def test_appearing_during_the_notes_fetch_stops_before_their_move(self):
        result, calls, changed = self.sync_when("fetch", 2, self.RUN)
        self.assertEqual((calls, changed), (["fetch", "merge", "fetch"], [True, True, False, True]))
        self.assertIn("fetched but not moved", result["facts"]["Notes sync"])
        self.assertNotIn("NEWER-NOTE", result["text"])


class TeamTests(Case):
    def bind(self, alias, sid, age_days, provider="codex", **extra):
        state = self.root / ".git/kerd-agent"
        for folder in (state, state / "partners"):
            folder.mkdir(mode=0o700, exist_ok=True)
        path = state / "partners" / (alias + ".json")
        path.write_text(json.dumps({"alias": alias, "provider": provider, "id": sid,
                                    "project": str(self.root), "partner_role": "expert review", **extra}))
        os.utime(path, (NOW - age_days * DAY, NOW - age_days * DAY))
        return path

    def test_no_store_is_none_and_no_store_is_made(self):
        self.project()
        self.assertEqual(self.fact("Pairings"), "none")
        self.assertFalse((self.root / ".git/kerd-agent").exists())

    def test_live_and_stale_pairings(self):
        self.project()
        self.bind("live", LIVE_ID, 1)
        self.bind("old", STALE_ID, 30, provider="claude")
        result = self.assemble()
        value = result["facts"]["Pairings"]
        self.assertIn("codex, expert review (live)", value)
        self.assertIn("You: retire 1 stale pairing (old), set aside, recoverable", value)
        self.assertNotIn(LIVE_ID, result["text"])
        self.assertNotIn(STALE_ID, result["text"])
        self.assertIn("references/in-team.md", result["opens"])

    def test_only_stale_pairings_open_nothing(self):
        self.project()
        self.bind("old", STALE_ID, 30)
        self.bind("older", LIVE_ID, 40, provider="claude")
        result = self.assemble()
        self.assertIn("You: retire 2 stale pairings (old, older), set aside, recoverable",
                      result["facts"]["Pairings"])
        self.assertNotIn("references/in-team.md", result["opens"])

    def test_a_stale_binding_with_a_handoff_still_opens_in_team(self):
        self.project()
        self.bind("old", STALE_ID, 30, handoff={"record": "CONTEXT.md"})
        for number in range(5):  # enough stale pairings that they are only counted
            self.bind(f"older-{number}", f"{number}2222222-2222-4222-8222-222222222222", 30)
        result = self.assemble()
        self.assertIn("references/in-team.md", result["opens"])
        self.assertIn("old: stale, a handoff is designated", result["facts"]["Pairings"])
        self.assertIn("retire 6 stale pairings (6)", result["facts"]["Pairings"])

    def test_a_binding_that_cannot_be_read_again_is_not_passed_over(self):
        self.project()
        self.bind("old", STALE_ID, 30, handoff={"record": "CONTEXT.md"})
        agent = arrive.load_agent()
        with patch.object(arrive, "load_agent", return_value=agent):
            real, seen = agent.read_json, []

            def once(path):
                if path.name == "old.json":
                    seen.append(path)
                    if len(seen) % 2 == 0:
                        raise OSError("gone")
                return real(path)

            with patch.object(agent, "read_json", once):
                self.assertUnknown(self.fact("Pairings"))

    def test_a_binding_without_a_session_is_not_this_session(self):
        self.project()
        self.bind("half", "", 0, provider="claude")
        self.assertNotIn("this session", self.opens()["references/in-team.md"])

    def test_this_session_is_never_offered_for_retirement(self):
        self.project()
        self.bind("me", STALE_ID, 30, provider="claude")
        os.environ["CLAUDE_CODE_SESSION_ID"] = STALE_ID
        result = self.assemble()
        self.assertNotIn("retire", result["facts"]["Pairings"])
        self.assertIn("references/in-team.md", result["opens"])

    def test_a_broken_binding_is_unresolved(self):
        self.project()
        self.bind("live", LIVE_ID, 1)
        (self.root / ".git/kerd-agent/partners/broken.json").write_text("{nope")
        result = self.assemble()
        self.assertIn("broken: unresolved", result["facts"]["Pairings"])
        self.assertIn("references/in-team.md", result["opens"])

    def test_unreadable_request_records_leave_staleness_unknown(self):
        self.project()
        self.bind("old", STALE_ID, 30)
        requests = self.root / ".git/kerd-agent/requests"
        requests.mkdir(mode=0o700)
        (requests / "bad.json").write_text("{nope")
        result = self.assemble()
        self.assertIn("staleness unknown", result["facts"]["Pairings"])
        self.assertNotIn("retire", result["facts"]["Pairings"])
        self.assertIn("references/in-team.md", result["opens"])

    def test_an_unreadable_store_is_unknown(self):
        self.project()
        self.bind("live", LIVE_ID, 1)
        self.block(self.root / ".git/kerd-agent/partners")
        result = self.assemble()
        self.assertUnknown(result["facts"]["Pairings"])
        self.assertIn("references/in-team.md", result["opens"])


class ChiefOfStaffTests(Case):
    def config(self, text=None, **values):
        path = self.write(".config/kerd/chief-of-staff.json", "", root=self.home)
        path.write_text(text if text is not None else
                        json.dumps({"repo": str(self.folder / "cos"), "projects": "all", **values}))
        return path

    def signal(self):
        result = self.assemble()
        return result["facts"]["Chief of staff"], result["opens"].get("references/in-chief-of-staff.md")

    def test_no_config_is_none(self):
        self.project()
        self.assertEqual(self.signal(), ("none", None))

    def test_on_in_another_project_opens_nothing(self):
        self.project()
        self.config()
        value, opened = self.signal()
        self.assertTrue(value.startswith("on"), value)
        self.assertIsNone(opened)

    def test_its_own_project(self):
        self.project()
        self.config(repo=str(self.root))
        value, opened = self.signal()
        self.assertIn("this is the chief of staff's own project", value)
        self.assertIsNotNone(opened)

    def test_a_config_error(self):
        self.project()
        self.config("{nope")
        value, opened = self.signal()
        self.assertIn("config error", value)
        self.assertIsNotNone(opened)

    def test_a_relay_warning(self):
        self.write("kivna/vault.json", '{"chief_of_staff_relay": "all"}')
        self.project()
        self.config()
        value, opened = self.signal()
        self.assertIn("relay warning", value)
        self.assertIsNotNone(opened)

    def test_two_queue_lists(self):
        self.write("docs/work/queue.md", "by hand\n")
        self.project()
        self.config()
        value, opened = self.signal()
        self.assertIn("two queue lists", value)
        self.assertIsNotNone(opened)

    def test_a_helper_that_cannot_run_is_unknown(self):
        self.project()
        self.config()
        with patch.object(handoff, "COS_SCRIPT", self.folder / "no-cos.py"):
            value, opened = self.signal()
        self.assertUnknown(value)
        self.assertIsNotNone(opened)

    def test_a_config_that_cannot_be_checked_is_unknown(self):
        self.project()
        path = self.config()
        self.block(path.parent)
        self.assertUnknown(self.signal()[0])


class FirstArrivalTests(Case):
    def test_nothing_saved_here(self):
        self.write("main.py", "print()\n")
        self.save("code")
        result = self.assemble()
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertTrue(result["facts"]["First arrival"].startswith("yes"), result["facts"]["First arrival"])
        self.assertEqual(result["facts"]["Phase"], "none")
        self.assertEqual(result["facts"]["Read args"], "none")

    def unsaved_first_arrival(self):
        self.write("main.py", "print()\n")
        self.save("code")
        other = self.folder / "other"
        self.git(self.folder, "clone", "-q", str(self.remote), str(other))
        self.configure(other)
        self.write("elsewhere.txt", "newer\n", root=other)
        self.save("elsewhere", root=other)
        self.write("draft.py", "unsaved\n")

    def test_unsaved_files_alone_leave_a_first_arrival_ok_without_a_sync(self):
        self.unsaved_first_arrival()
        before = [self.git(self.root, "rev-parse", name) for name in ("HEAD", "refs/remotes/origin/main")]
        for sync in (False, True):
            with self.subTest(sync=sync):
                result = self.assemble(sync=sync)
                self.assertEqual(result["status"], "ok", result["reasons"])
                self.assertEqual(result["reasons"], [])
                self.assertTrue(result["facts"]["First arrival"].startswith("yes"))
                self.assertIn("\nNote: Unsaved changes in the project: draft.py.", result["text"])
                self.assertNotIn("references/in-blocked.md", result["opens"])
                self.assertNotIn("see STATUS", result["facts"]["Sync"])
                if sync:
                    self.assertTrue(result["facts"]["Sync"].startswith("not synced"), result["facts"]["Sync"])
        self.assertEqual(
            [self.git(self.root, "rev-parse", name) for name in ("HEAD", "refs/remotes/origin/main")], before)

    def test_unsaved_files_and_another_reason_stay_partial(self):
        self.unsaved_first_arrival()
        result = self.assemble(preserve=["not-here.patch"])
        self.assertTrue(result["facts"]["First arrival"].startswith("yes"))
        self.assertEqual(result["status"], "partial")
        self.assertIn("draft.py", " ".join(result["reasons"]))
        self.assertIn("references/in-blocked.md", result["opens"])

    def test_unsaved_files_stay_partial_when_first_arrival_is_unknown(self):
        self.unsaved_first_arrival()
        os.symlink(self.folder / "not-mounted", self.root / "kivna")
        result = self.assemble()
        self.assertUnknown(result["facts"]["First arrival"])
        self.assertEqual(result["status"], "partial")
        self.assertIn("references/in-blocked.md", result["opens"])

    def test_a_repository_with_no_commit_yet(self):
        result = self.assemble()
        self.assertTrue(result["facts"]["First arrival"].startswith("yes"), result["facts"]["First arrival"])

    def test_records_or_work_records_mean_not_first(self):
        for relative in ("CONTEXT.md", "TODO.md", "kivna/sessions/2026-12-01.md", "docs/work/a/work.md"):
            with self.subTest(relative=relative):
                path = self.write(relative, "x\n")
                value = self.fact("First arrival")
                self.assertTrue(value.startswith("no"), value)
                path.unlink()
                parent = path.parent
                while parent != self.root:
                    parent.rmdir()
                    parent = parent.parent

    def test_records_in_the_folder_named_inside_a_larger_repository_are_not_missed(self):
        self.write("tools/pantry/CONTEXT.md", "x\n")
        self.save("nested")
        result = arrive.assemble(handoff, str(self.root / "tools/pantry"), today=TODAY, now=NOW)
        self.assertEqual(result["facts"]["First arrival"], "no (tools/pantry/CONTEXT.md exists)")

    def test_an_unreadable_folder_is_unknown_not_first(self):
        folder = self.root / "kivna"
        folder.mkdir()
        self.block(folder)
        result = self.assemble()
        self.assertUnknown(result["facts"]["First arrival"])

    def test_a_link_that_leads_nowhere_is_unknown_not_absent(self):
        os.symlink(self.folder / "not-mounted", self.root / "kivna")
        facts = self.assemble()["facts"]
        self.assertUnknown(facts["First arrival"])
        self.assertUnknown(facts["Weekly review"])

    def test_a_deleted_saved_record_is_not_a_first_arrival(self):
        for relative in ("CONTEXT.md", "TODO.md", "kivna/sessions/2026-12-01.md", "docs/work/a/work.md"):
            for staged in (False, True):
                with self.subTest(relative=relative, staged=staged):
                    self.write(relative, "## Now\n\nx\n")
                    self.save("saved", push=False)
                    self.git(self.root, "rm", "-q", relative)
                    if not staged:
                        self.git(self.root, "reset", "-q")
                    result = self.assemble()
                    self.assertTrue(result["facts"]["First arrival"].startswith("no"), result["facts"])
                    self.assertEqual(result["status"], "partial")
                    self.save("removed", push=False)
                    self.assertTrue(self.fact("First arrival").startswith("yes"))

    def test_an_unreadable_work_folder_is_unknown(self):
        folder = self.root / "docs/work"
        folder.mkdir(parents=True)
        self.block(folder)
        self.assertUnknown(self.fact("First arrival"))


class NotReadyTests(Case):
    """A first arrival where Git isn't set up, has no commits or has no remote, beside the faults that look like it."""

    def assertPlain(self, result):
        for word in ("fatal", "not a git repository", "single revision"):
            self.assertNotIn(word, result["text"])

    def assertFault(self, result):
        self.assertEqual(result["status"], "partial")
        self.assertUnknown(result["facts"]["First arrival"])
        self.assertNotIn(arrive.NO_GIT, result["text"])
        self.assertNotIn(arrive.NO_COMMITS, result["text"])

    def at(self, folder, **kw):
        return arrive.assemble(handoff, str(folder), today=TODAY, now=NOW, **kw)

    def test_a_folder_without_git_gets_one_plain_sentence(self):
        plain = self.folder / "plain"
        self.write("notes.txt", "x\n", root=plain)
        for logs in (0, 3):
            for day in range(1, logs + 1):
                self.write(f"kivna/sessions/{days_ago(day)}.md", "x\n", root=plain)
            for sync in (False, True):
                with self.subTest(logs=logs, sync=sync):
                    result = self.at(plain, sync=sync)
                    self.assertPlain(result)
                    self.assertEqual(result["reasons"][0], arrive.NO_GIT)
                    self.assertEqual(len(result["reasons"]), 2 if logs else 1)  # a log Git doesn't hold is named
                    self.assertEqual(result["text"].count("isn't tracked by Git yet"), 1)
                    self.assertEqual(list(result["opens"]), ["references/in-blocked.md"])
        self.assertFalse((plain / ".git").exists())

    def test_without_commits_it_is_a_new_project(self):
        for files in (False, True):
            if files:
                self.write("main.py", "x\n")
            for sync in (False, True):
                with self.subTest(files=files, sync=sync):
                    result = self.assemble(sync=sync)
                    self.assertPlain(result)
                    self.assertEqual((result["status"], result["reasons"]), ("ok", []))
                    self.assertTrue(result["facts"]["First arrival"].startswith("yes"))
                    self.assertIn("\nNote: " + arrive.NO_COMMITS, result["text"])
                    self.assertEqual("main.py" in result["note"], files)
                    self.assertEqual(result["opens"], {})
                    if sync:
                        self.assertEqual(result["facts"]["Sync"], "not synced: nothing is committed here yet, so "
                                         f"origin ({self.remote}) was not checked; this computer\u2019s copy")

    def test_session_logs_without_a_commit_show_no_git_error(self):
        for day in range(3):
            self.write(f"kivna/sessions/{days_ago(day)}.md", "x\n")
        self.assertPlain(self.assemble(sync=True))

    def test_without_a_remote_the_ordinary_first_arrival_is_shown(self):
        self.git(self.root, "remote", "remove", "origin")
        for step in ("no commit", "committed", "unsaved"):
            if step == "committed":
                self.save("code", push=False)
            if step == "unsaved":
                self.write("draft.py", "x\n")
            with self.subTest(step=step):
                result = self.assemble(sync=True)
                self.assertPlain(result)
                self.assertEqual((result["status"], result["reasons"]), ("ok", []))
                self.assertTrue(result["facts"]["First arrival"].startswith("yes"))
                self.assertEqual(result["facts"]["Sync"], arrive.ONLY_HERE)
                self.assertEqual(result["opens"], {})

    def test_a_saved_project_without_a_remote_is_read_as_usual(self):
        self.project()
        self.git(self.root, "remote", "remove", "origin")
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "ok", result["reasons"])
        self.assertEqual(result["facts"]["Sync"], arrive.ONLY_HERE)
        self.assertIn("TODO-NOW-ITEM", result["text"])

    def test_a_remote_that_cannot_be_used_is_still_reported(self):
        self.project()
        self.git(self.root, "remote", "rename", "origin", "elsewhere")
        result = self.assemble(sync=True)
        self.assertEqual(result["reasons"], ["The project cannot be synced: no remote named origin is set up"])
        self.git(self.root, "remote", "rename", "elsewhere", "origin")
        self.git(self.root, "remote", "set-url", "origin", str(self.folder / "missing.git"))
        result = self.assemble(sync=True)
        self.assertEqual(result["status"], "partial")
        self.assertIn("Sync failed: ", result["text"])

    def test_a_broken_repository_is_a_fault_not_a_new_project(self):
        self.save("code")
        ref, head = self.root / ".git/refs/heads/main", self.root / ".git/HEAD"
        good, was = ref.read_bytes(), head.read_bytes()
        remote_ref = self.root / ".git/refs/remotes/origin/main"
        remote_ref.unlink()  # so nothing but the damage itself tells
        for name, path, content in (("empty branch", ref, b""), ("lost branch", ref, None),
                                    ("missing commit", ref, b"1" * 40 + b"\n"), ("broken HEAD", head, b"junk\n")):
            with self.subTest(name):
                path.unlink() if content is None else path.write_bytes(content)
                for sync in (False, True):
                    self.assertFault(self.assemble(sync=sync))
                ref.write_bytes(good)
                head.write_bytes(was)

    def test_other_folders_git_cannot_read_are_faults(self):
        broken = self.folder / "broken"
        (broken / ".git").mkdir(parents=True)
        inside = broken / "inside"
        inside.mkdir()
        for folder in (broken, inside, self.remote):
            with self.subTest(folder=folder.name):
                self.assertFault(self.at(folder, sync=True))
        plain = self.folder / "plain"
        plain.mkdir()
        with patch.dict(os.environ, {"PATH": str(self.home)}):
            self.assertFault(self.at(plain))

    def test_a_first_commit_that_was_undone_is_a_new_project_again(self):
        self.save("code", push=False)
        self.git(self.root, "update-ref", "-d", "HEAD")
        self.assertEqual(self.assemble()["status"], "ok")

    def test_a_lost_branch_without_a_reflog_is_not_known_to_be_new(self):
        self.save("first", push=False)
        self.save("second", push=False)
        ref, log = self.root / ".git/refs/heads/main", self.root / ".git/logs/HEAD"
        was = log.read_text()
        for packed in (False, True):
            if packed:
                self.git(self.root, "repack", "-adq")
            good = ref.read_bytes() if ref.exists() else good
            ref.unlink()
            log.unlink()
            with self.subTest(packed=packed):
                for sync in (False, True):
                    result = self.assemble(sync=sync)
                    self.assertFault(result)
                    self.assertIn("whether this is a new project is not known", result["text"])
            ref.write_bytes(good)
            log.write_text(was)

    def test_undone_history_of_more_than_the_first_commit_is_not_known_to_be_new(self):
        self.save("first", push=False)
        self.save("second", push=False)
        self.git(self.root, "update-ref", "-d", "HEAD")
        self.assertFault(self.assemble())

    def test_an_undone_first_commit_does_not_hide_another_lost_one(self):
        self.save("first", push=False)
        self.git(self.root, "commit-tree", "-m", "lost", "HEAD^{tree}")
        self.git(self.root, "update-ref", "-d", "HEAD")
        self.assertFault(self.assemble())

    def test_staged_files_alone_are_still_a_new_project(self):
        self.write("main.py", "x\n")
        self.git(self.root, "add", "main.py")
        result = self.assemble(sync=True)
        self.assertEqual((result["status"], result["reasons"]), ("ok", []))

    def test_a_failed_remote_lookup_leaves_the_records_shown_and_a_hold_first(self):
        self.project()
        real = handoff.git

        def broken(root, *args):
            if args == ("remote",):
                raise handoff.HandoffError("the remotes could not be read")
            return real(root, *args)

        for held in (False, True):
            with self.subTest(held=held), patch.object(handoff, "git", broken), \
                    patch.object(handoff, "fast_forward") as fast_forward:
                run = "a run is recorded" if held else "none"
                with patch.object(arrive, "roll_state", return_value=(run, "none")):
                    result = self.assemble(sync=True)
                fast_forward.assert_not_called()
                self.assertEqual(result["status"], "partial")
                self.assertIn("The project cannot be synced: the remotes could not be read", result["text"])
                self.assertIn("TODO-NOW-ITEM", result["text"])
                self.assertTrue(result["facts"]["Sync"].startswith(
                    "not synced: a Roll run is recorded" if held else "not synced: see STATUS"), result["facts"]["Sync"])

    def test_a_missing_remote_claims_only_what_git_knows(self):
        self.project()
        self.git(self.root, "remote", "remove", "origin")
        self.assertEqual(self.assemble(sync=True)["facts"]["Sync"],
                         "not synced: this folder has no Git remote set up, so Kerd used the copy on this computer")
        guide = " ".join((SCRIPTS.parent / "references/in.md").read_text(encoding="utf-8").split())
        self.assertIn("So does a remote the records don't expect, or an expected one not set up. "
                      "Otherwise “no Git remote set up” is no warning.", guide)

    def test_earlier_work_on_another_branch_is_not_a_new_project(self):
        self.save("code")
        self.git(self.root, "checkout", "-q", "--orphan", "fresh")
        result = self.assemble()
        self.assertFault(result)
        self.assertPlain(result)

    def test_the_guide_offers_git_only_on_a_yes(self):
        guide = " ".join((SCRIPTS.parent / "references/in-blocked.md").read_text(encoding="utf-8").split())
        self.assertIn("**This folder isn't tracked by Git yet.** Give the `STATUS` sentence as printed. Only when the "
                      "person started this arrival and named no handoff, show no arrival screen and ask", guide)
        self.assertIn("Run `git -C <project> init` only on that yes", guide)
        self.assertIn("a named handoff stops as below, and an automatic arrival asks nothing.", guide)


class PartTests(Case):
    def big(self):
        lines = "".join(f"line {n:05d} " + "é" * 40 + "\n" for n in range(330))
        self.write("docs/big.md", lines)
        self.write("docs/long.md", "y" * 30000 + "\n")
        self.project(args=["--record", "CONTEXT.md", "--file", "docs/big.md", "--file", "docs/long.md"])

    def follow(self, output):
        lines = output.splitlines()
        command = next((line for line in lines if " arrive " in line and "--part" in line), None)
        return None if command is None else shlex.split(command)

    def body(self, output):
        """A part less its own first line and closing lines."""
        return output.split("\n", 1)[1].rsplit("\nEND OF ", 1)[0]

    def test_parts_stay_under_the_size_split_at_line_ends_and_rejoin(self):
        self.big()
        code, out, err = self.cli("arrive")
        self.assertEqual(code, 0, err)
        outputs = [out]
        while (command := self.follow(outputs[-1])) is not None:
            self.assertEqual(command[0], "python3")
            self.assertTrue(Path(command[1]).is_absolute())
            self.assertEqual(command[2:4], ["--project", str(self.root)])
            code, out, err = self.cli(*command[4:])
            self.assertEqual(code, 0, out + err)
            outputs.append(out)
        total = len(outputs)
        self.assertGreaterEqual(total, 3)
        for number, output in enumerate(outputs, 1):
            self.assertLessEqual(len(output.encode("utf-8")), 24000)
            self.assertIn(f"PART {number} of {total}", output.splitlines()[0])
        self.assertIn("STATUS: ok", outputs[0])
        self.assertNotIn("STATUS:", outputs[1])
        # Put back together, the parts are the whole arrival and nothing else.
        self.assertEqual("".join(self.body(output) for output in outputs), self.assemble(today=None, now=None)["text"])

    def test_a_changed_source_makes_a_later_part_refuse(self):
        self.big()
        code, out, err = self.cli("arrive")
        command = self.follow(out)
        self.write("docs/big.md", "changed\n")
        self.save("changed")
        code, out, err = self.cli(*command[4:])
        self.assertEqual(code, 2)
        self.assertIn("REFUSED", out)
        self.assertIn("start again", out)
        self.assertNotIn("changed\n=====", out)
        self.assertLessEqual(len(out.encode()), 24000)

    def test_a_later_part_without_its_digest_or_past_the_end_refuses(self):
        self.big()
        code, out, err = self.cli("arrive", "--part", "2")
        self.assertEqual(code, 2)
        self.assertIn("REFUSED", out)
        command = self.follow(self.cli("arrive")[1])[4:]
        command[command.index("--part") + 1] = "99"
        code, out, err = self.cli(*command)
        self.assertEqual(code, 2)
        self.assertIn("REFUSED", out)

    def test_the_next_command_repeats_every_argument_but_the_sync(self):
        self.big()
        self.write("local note.patch", "kept\n")
        code, out, err = self.cli("arrive", "--record", "CONTEXT.md", "--sync", "--preserve", "local note.patch")
        command = self.follow(out)
        self.assertNotIn("--sync", command)  # what part 1's sync did is handed on instead
        self.assertTrue(json.loads(command[command.index("--after-sync") + 1])["sync"].startswith("synced"))
        self.assertEqual(command[command.index("--preserve") + 1], "local note.patch")
        self.assertEqual(command[command.index("--record") + 1], "CONTEXT.md")
        code, out, err = self.cli(*command[4:])
        self.assertEqual(code, 0, out + err)
        command[command.index("--digest") + 1] = "moved"
        code, out, err = self.cli(*command[4:])
        self.assertEqual(code, 2)
        self.assertNotIn("handoff.py", out)  # a refusal never hands on a command, so never a sync either

    def test_long_arguments_never_push_a_part_over_the_size(self):
        self.big()
        for size, expected in ((8, 0), (34, 2)):
            kept = [self.write("/".join(["k" * 200] * 3 + [f"{n:03d}-" + "k" * 200]), "x\n") for n in range(size)]
            given = [word for path in kept for word in ("--preserve", str(path.relative_to(self.root)))]
            code, out, err = self.cli("arrive", *given)
            self.assertEqual(code, expected, err)
            self.assertLessEqual(len(out.encode()), 24000)


if __name__ == "__main__":
    unittest.main()
