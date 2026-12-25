"""tools/release.py: real exit codes, exact-commit CI lookup, nothing outward on a refusal."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import release  # noqa: E402

GATE = """name: entry-gate
on: [push]
jobs:
  gate:
    steps:
      - uses: actions/checkout@v4
      - name: First
        run: {first}
      - name: Second
        run: {second}
      - name: Release rules
        run: python3 tools/release_check.py
"""

RELEASE_CHECK_STUB = "import sys\nprint('release: clean')\nsys.exit(int(__import__('os').environ.get('STUB_RULES', '0')))\n"
CODEX_STUB = ("import os, sys, pathlib\n"
              "pathlib.Path(os.environ['FAKE_CODEX_LOG']).write_text(os.getcwd() + ' ' + ' '.join(sys.argv[1:]))\n"
              "import subprocess\n"
              "recursion = subprocess.run(['git', 'config', 'push.recurseSubmodules'], capture_output=True, text=True).stdout.strip()\n"
              "pathlib.Path(os.environ['FAKE_CODEX_LOG'] + '.git').write_text(recursion + ' ' + os.environ.get('GIT_NO_REPLACE_OBJECTS', ''))\n"
              "print('codex stub published')\n")
# Stands in for the Codex package builder: every file under skills/ is an input.
CODEX_BUILD = "docs/work/model-ready-work/packaging/build.py"
CODEX_BUILD_STUB = ("from pathlib import Path\nPACK = Path(__file__).resolve().parents[1]\n"
                    "def inputs(pack):\n    repo = pack.parents[2]\n"
                    "    return {p.relative_to(repo): p for p in (repo / 'skills').rglob('*') if p.is_file()}\n")

FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
state = json.load(open(os.environ['FAKE_GH_STATE']))
args = sys.argv[1:]
with open(os.environ['FAKE_GH_STATE'] + '.calls', 'a') as calls:
    calls.write(' '.join(args) + '\\n')
if args[:2] == ['run', 'list']:
    if state.get('list_fails'):
        sys.exit(1)
    if state.get('list_fails_later'):
        state['list_fails'] = True
        json.dump(state, open(os.environ['FAKE_GH_STATE'], 'w'))
    if state.get('on_list'):
        os.system(state['on_list'])
    print(json.dumps(state['runs']))
    if state.get('later_runs'):
        state['runs'] += state.pop('later_runs')
        json.dump(state, open(os.environ['FAKE_GH_STATE'], 'w'))
elif args[:2] == ['run', 'view'] and '--log-failed' in args:
    print('step Skill unit tests\\nFAIL: test_something')
elif args[:2] == ['run', 'view']:
    if state.get('on_view'):
        os.system(state['on_view'])
    run = [r for r in state['runs'] if str(r['databaseId']) == args[2]][0]
    seq = state.get('attempts')
    attempt = seq.pop(0) if seq else run.get('attempt', 1)
    if seq is not None:
        json.dump(state, open(os.environ['FAKE_GH_STATE'], 'w'))
    print(json.dumps({'status': run['status'], 'conclusion': run['conclusion'], 'headSha': run['headSha'],
                      'attempt': attempt}))
"""

# Stands in for tools/plugin_release.py: logs what origin/main held when it ran,
# then appends one commit (carrying release.json) to origin's plugin branch.
PLUGIN_STUB = """import json, os, subprocess, sys
args = sys.argv[1:]
ref = args[args.index('--ref') + 1]
def g(*a, input=None):
    return subprocess.run(['git', *a], input=input, capture_output=True, text=True, check=True).stdout.strip()
remote = args[args.index('--remote') + 1] if '--remote' in args else g('remote', 'get-url', 'origin')
main = g('ls-remote', remote, 'refs/heads/main').split()
with open(os.environ['FAKE_PLUGIN_LOG'], 'a') as log:
    log.write(json.dumps({'ref': g('rev-parse', ref), 'main_at_call': main[0] if main else None,
                          'publish': '--publish' in args, 'cwd': os.getcwd(),
                          'remote': args[args.index('--remote') + 1] if '--remote' in args else None,
                          'expect': args[args.index('--expect-tip') + 1] if '--expect-tip' in args else None}) + '\\n')
if os.environ.get('FAKE_PLUGIN_FAIL'):
    sys.exit('Not completed: stub refused')
if os.environ.get('FAKE_PLUGIN_MOVE_FIRST'):
    # Another publisher lands on the plugin branch after ship checked its tip.
    empty = g('mktree', input='')
    g('push', '-q', remote, g('commit-tree', empty, '-m', 'someone else') + ':refs/heads/plugin', '--force')
expect = args[args.index('--expect-tip') + 1] if '--expect-tip' in args else None
listed = g('ls-remote', remote, 'refs/heads/plugin').split()
if expect is not None and (listed[0] if listed else 'none') != expect:
    sys.exit('Not completed: Remote plugin tip moved. Not appended')
version = json.loads(g('show', ref + ':.claude-plugin/plugin.json'))['version']
release = g('hash-object', '-w', '--stdin', input=json.dumps({'version': version, 'source_commit': g('rev-parse', ref)}))
manifest = g('rev-parse', ref + ':.claude-plugin/plugin.json')
hooks = g('hash-object', '-w', '--stdin', input='{}')
tree = g('mktree', input='040000 tree ' + g('mktree', input='100644 blob ' + manifest + '\\tplugin.json\\n')
         + '\\t.claude-plugin\\n040000 tree ' + g('mktree', input='100644 blob ' + hooks + '\\thooks.json\\n')
         + '\\thooks\\n100644 blob ' + release + '\\trelease.json\\n')
parents = []
if listed and not os.environ.get('FAKE_PLUGIN_ROOTLESS'):
    g('fetch', '-q', remote, 'refs/heads/plugin')
    parents = ['-p', listed[0]]
made = g('commit-tree', tree, *parents, '-m', 'plugin ' + version)
g('push', '-q', '--force', remote, made + ':refs/heads/plugin')
print('Published plugin branch: ' + ('e' * 40 if os.environ.get('FAKE_PLUGIN_LIE') else made))
"""

FAKE_CLAUDE = """#!/bin/sh
echo "$@" >> "$FAKE_CLAUDE_LOG"
"""


def release_source():
    return Path(release.__file__).read_text()


def sh(cwd, *cmd):
    # A bare fixture remote is named with --git-dir, which safe.bareRepository=explicit allows.
    if cmd[0] == "git" and (Path(cwd) / "HEAD").is_file() and (Path(cwd) / "objects").is_dir():
        cmd = ("git", "--git-dir", str(cwd), *cmd[1:])
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.repo = base / "repo"
        self.remote = base / "remote.git"
        self.bin = base / "bin"
        self.bin.mkdir()
        sh(base, "git", "init", "-q", "--bare", "-b", "main", str(self.remote))
        sh(base, "git", "init", "-q", "-b", "main", str(self.repo))
        for key, value in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            sh(self.repo, "git", "config", key, value)
        self.write(".claude-plugin/plugin.json", '{\n  "name": "kerd",\n  "version": "1.2.3"\n}\n')
        self.write(".claude-plugin/marketplace.json",
                   '{\n  "metadata": {\n    "version": "1.2.3"\n  },\n  "plugins": [\n    {"name": "kerd", "source": {"source": "url", "url": "https://example.invalid/Kerd.git"}, "version": "1.2.3"},\n'
                   '    {"name": "other", "version": "0.1.0"}\n  ]\n}\n')
        self.write("README.md", "# Kerd\n\n## What's New (v1.2.3)\n\nEvery release, newest first.\n\n### v1.2.3\n\nOld note.\n")
        self.write("CHANGELOG.md", "# Changelog\n\n## 1.2.3\n\nOld note.\n")
        self.write("tools/release_check.py", RELEASE_CHECK_STUB)
        self.write("tools/codex_release.py", CODEX_STUB)
        self.write("tools/plugin_release.py", PLUGIN_STUB)
        self.write(CODEX_BUILD, CODEX_BUILD_STUB)
        self.write("skills/agent/SKILL.md", "fixture\n")
        self.write("kivna/vault.json", '{"private_paths": []}\n')
        self.gate("echo '3 tests'", "echo 'All green.'")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "start")
        sh(self.repo, "git", "remote", "add", "origin", str(self.remote))
        sh(self.repo, "git", "push", "-q", "origin", "main")
        gh = self.bin / "gh"
        gh.write_text(FAKE_GH)
        gh.chmod(0o755)
        claude = self.bin / "claude"
        claude.write_text(FAKE_CLAUDE)
        claude.chmod(0o755)
        self.state = base / "gh-state.json"
        self.claude_log = base / "claude.log"
        self.installed = base / "installed_plugins.json"
        self.codex_log = base / "codex-called.txt"
        self.plugin_log = base / "plugin-called.jsonl"
        self.env = {"KERD_RELEASE_GH": str(gh), "KERD_RELEASE_CLAUDE": str(claude), "KERD_RELEASE_POLL": "0",
                    "FAKE_GH_STATE": str(self.state), "FAKE_CLAUDE_LOG": str(self.claude_log),
                    "KERD_RELEASE_INSTALLED": str(self.installed), "FAKE_CODEX_LOG": str(self.codex_log),
                    "FAKE_PLUGIN_LOG": str(self.plugin_log)}
        old = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)
        self.addCleanup(lambda: [os.environ.pop(k) if v is None else os.environ.__setitem__(k, v) for k, v in old.items()])

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def gate(self, first, second):
        self.write(".github/workflows/gate.yml", GATE.format(first=first, second=second))

    def gh_runs(self, runs, **extra):
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        runs = [{"createdAt": now, **r} for r in runs]
        self.state.write_text(json.dumps({"runs": runs, **extra}))

    def call(self, function, *args, **kw):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = function(*args, **kw)
            except release.Refused as error:
                code, err = 2, io.StringIO(str(error))
        return code, out.getvalue() + err.getvalue()

    def head(self):
        return sh(self.repo, "git", "rev-parse", "HEAD")

    def install_record(self, sha):
        self.installed.write_text(json.dumps({"plugins": {"kerd@kerd-marketplace": [{"gitCommitSha": sha}]}}))

    def remote_head(self):
        return sh(self.remote, "git", "rev-parse", "main")

    def commit(self, message="change"):
        self.write("change.txt", message)
        sh(self.repo, "git", "add", "change.txt")
        sh(self.repo, "git", "commit", "-qm", message)

    # check

    def test_check_reads_the_workflow_steps_and_passes_only_when_each_exits_zero(self):
        code, out = self.call(release.check, self.repo, Path(self.tmp.name) / "logs")
        self.assertEqual(code, 0, out)
        self.assertIn("ok: First — exit 0; 3 tests", out)
        self.assertIn("check: 3 of 3 steps passed", out)

    def test_check_fails_on_a_failing_step_even_when_a_later_one_passes(self):
        self.gate("echo '5 tests'; exit 1", "echo 'All green.'")
        code, out = self.call(release.check, self.repo, Path(self.tmp.name) / "logs")
        self.assertEqual(code, 1)
        self.assertIn("FAILED: First — exit 1", out)
        self.assertIn("check: 2 of 3 steps passed", out)

    def test_a_piped_step_is_judged_by_its_pipeline_as_ci_would(self):
        # The workflow's own command decides; the script adds no pipe of its own.
        self.gate("exit 1", "true")
        code, _ = self.call(release.check, self.repo, Path(self.tmp.name) / "logs")
        self.assertEqual(code, 1)

    def test_check_refuses_a_workflow_with_no_steps(self):
        self.write(".github/workflows/gate.yml", "name: entry-gate\n")
        code, out = self.call(release.check, self.repo)
        self.assertEqual(code, 2)
        self.assertIn("no run steps", out)

    # prep

    def test_prep_bumps_all_three_fields_and_writes_the_same_note_twice(self):
        note = Path(self.tmp.name) / "note.md"
        note.write_text("**New thing.** It does a thing.\n")
        code, out = self.call(release.prep, self.repo, "1.2.4", note.read_text(), run_check=False)
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads((self.repo / ".claude-plugin/plugin.json").read_text())["version"], "1.2.4")
        market = json.loads((self.repo / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual((market["metadata"]["version"], market["plugins"][0]["version"], market["plugins"][1]["version"]),
                         ("1.2.4", "1.2.4", "0.1.0"))
        readme = (self.repo / "README.md").read_text()
        self.assertIn("## What's New (v1.2.4)", readme)
        self.assertLess(readme.index("### v1.2.4\n\n**New thing.** It does a thing.\n"), readme.index("### v1.2.3"))
        changelog = (self.repo / "CHANGELOG.md").read_text()
        self.assertLess(changelog.index("## 1.2.4\n\n**New thing.** It does a thing.\n"), changelog.index("## 1.2.3"))

    def test_prep_refuses_an_older_version_and_changes_nothing(self):
        before = (self.repo / "README.md").read_text()
        code, out = self.call(release.prep, self.repo, "1.2.3", "note", run_check=False)
        self.assertEqual(code, 2)
        self.assertIn("not newer", out)
        self.assertEqual((self.repo / "README.md").read_text(), before)

    def test_prep_refuses_drifted_manifests_before_writing_anything(self):
        self.write(".claude-plugin/plugin.json", '{\n  "version": "1.2.2"\n}\n')
        code, out = self.call(release.prep, self.repo, "1.2.4", "note", run_check=False)
        self.assertEqual(code, 2)
        self.assertNotIn("1.2.4", (self.repo / "README.md").read_text())

    # ship

    def test_ship_refuses_uncommitted_tracked_changes_without_pushing(self):
        self.commit()
        self.write("README.md", "edited\n")
        code, out = self.call(release.ship, self.repo)
        self.assertEqual(code, 2)
        self.assertIn("uncommitted", out)
        self.assertNotEqual(self.remote_head(), self.head())

    def test_ship_refuses_publishing_from_a_branch_other_than_main(self):
        sh(self.repo, "git", "switch", "-qc", "concert/x")
        code, out = self.call(release.ship, self.repo, codex=True)
        self.assertEqual(code, 2)
        self.assertIn("main only", out)

    def test_ship_refuses_when_the_release_check_fails(self):
        os.environ["STUB_RULES"] = "1"
        self.addCleanup(os.environ.pop, "STUB_RULES")
        self.commit()
        code, out = self.call(release.ship, self.repo)
        self.assertEqual(code, 2)
        self.assertNotEqual(self.remote_head(), self.head())

    def test_ship_waits_for_the_run_of_this_exact_commit_then_publishes(self):
        self.commit()
        sha = self.head()
        self.gh_runs([{"databaseId": 7, "headSha": "0" * 40, "status": "completed", "conclusion": "success", "event": "push"}],
                     later_runs=[{"databaseId": 9, "headSha": sha, "status": "completed", "conclusion": "success",
                                  "event": "push", "createdAt": "x"}])
        self.install_record(sha)
        code, out = self.call(release.ship, self.repo, codex=True, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.remote_head(), sha)
        self.assertIn("ci: run 9 attempt 1 passed", out)
        called = self.codex_log.read_text()
        self.assertIn(f"--ref {sha} --remote {self.remote} --publish", called)  # the address ship checked
        self.assertNotIn(str(self.repo.resolve()) + " ", called)  # ran from a worktree at the commit, not the tree
        self.assertIn("plugin update kerd@kerd-marketplace", self.claude_log.read_text())

    def test_ship_publishes_nothing_when_ci_fails_and_prints_the_failing_lines(self):
        self.commit()
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": self.head(), "status": "completed",
                                      "conclusion": "failure", "event": "push"}])
        code, out = self.call(release.ship, self.repo, codex=True, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 1)
        self.assertIn("FAIL: test_something", out)
        self.assertFalse(self.codex_log.exists())
        self.assertFalse(self.claude_log.exists())

    def test_ship_never_takes_another_commits_run_and_times_out_honestly(self):
        self.commit()
        self.gh_runs([{"databaseId": 7, "headSha": "0" * 40, "status": "completed", "conclusion": "success", "event": "push"}])
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=0)
        self.assertEqual(code, 3)
        self.assertIn("no new entry-gate run", out)
        self.assertFalse(self.codex_log.exists())

    def test_ship_stops_when_gh_cannot_be_read_and_says_it_pushed(self):
        self.commit()
        self.gh_runs([], list_fails_later=True)
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=5)
        self.assertEqual(code, 4)
        self.assertEqual(self.remote_head(), self.head())
        self.assertIn("published: nothing", out)
        self.assertFalse(self.codex_log.exists())

    def test_ship_ignores_an_older_run_for_the_same_commit_after_a_new_push(self):
        self.commit()
        self.gh_runs([{"databaseId": 9, "headSha": self.head(), "status": "completed", "conclusion": "success",
                       "event": "push", "createdAt": "2020-01-01T00:00:00Z"}])
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=0)
        self.assertEqual(code, 3)
        self.assertFalse(self.codex_log.exists())

    def test_ship_says_when_the_remote_already_held_the_commit(self):
        self.commit()
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.gh_runs([{"databaseId": 9, "headSha": self.head(), "status": "completed", "conclusion": "success",
                       "event": "push", "createdAt": "2020-01-01T00:00:00Z"}])
        code, out = self.call(release.ship, self.repo, deadline_seconds=0)
        self.assertEqual(code, 0, out)
        self.assertIn("already holds", out)

    def test_ship_pushes_the_checked_commit_not_whatever_the_branch_holds(self):
        self.commit()
        sha = self.head()
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": sha, "status": "completed", "conclusion": "success", "event": "push"}])
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.remote_head(), sha)
        self.assertIn(f"pushed: {sha[:8]} to main", out)

    def test_ship_stops_on_an_unknown_run_status(self):
        self.commit()
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": self.head(), "status": "mystery", "conclusion": None, "event": "push"}])
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=5)
        self.assertEqual(code, 4)
        self.assertFalse(self.codex_log.exists())

    def test_ship_does_not_update_the_plugin_when_the_branch_moved_during_ci(self):
        self.commit()
        sha = self.head()
        other = Path(self.tmp.name) / "other"
        mover = (f"git clone -q {self.remote} {other} && cd {other} && git -c user.email=t@e -c user.name=t "
                 f"commit -q --allow-empty -m moved && git push -q origin HEAD:main")
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": sha, "status": "completed", "conclusion": "success",
                                      "event": "push"}], on_view=mover)
        code, out = self.call(release.ship, self.repo, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 4, out)
        self.assertIn("changed before claude", out)
        self.assertFalse(self.claude_log.exists())

    def test_ship_refuses_a_deadline_that_is_not_a_number(self):
        self.commit()
        code, out = self.call(release.ship, self.repo, deadline_seconds=float("nan"))
        self.assertEqual(code, 2)
        self.assertNotEqual(self.remote_head(), self.head())

    def test_a_hung_gh_is_bounded(self):
        self.assertIn("timeout=60", release_source())

    def test_prep_refuses_an_unreadable_workflow_before_writing(self):
        self.write(".github/workflows/gate.yml", GATE.format(first="true", second="true") + "      - run: echo hidden\n")
        before = (self.repo / "README.md").read_text()
        code, out = self.call(release.prep, self.repo, "1.2.4", "note")
        self.assertEqual(code, 2)
        self.assertIn("unnamed", out)
        self.assertEqual((self.repo / "README.md").read_text(), before)


    def test_a_pipe_fails_when_any_part_of_it_fails(self):
        self.gate("false | true", "true")
        code, out = self.call(release.check, self.repo, Path(self.tmp.name) / "logs")
        self.assertEqual(code, 1, out)

    def test_a_name_never_carries_over_to_an_unnamed_run_step(self):
        self.write(".github/workflows/gate.yml", "jobs:\n  g:\n    steps:\n      - name: Checkout\n        uses: x@v1\n"
                   "      - run: echo hidden\n")
        code, out = self.call(release.check, self.repo)
        self.assertEqual(code, 2)
        self.assertIn("unnamed", out)

    def test_a_folded_run_block_is_refused(self):
        self.gate("|-", "true")
        code, out = self.call(release.check, self.repo)
        self.assertEqual(code, 2)
        self.assertIn("multi-line", out)

    def test_gh_unreadable_before_the_push_refuses_without_pushing(self):
        self.commit()
        self.gh_runs([], list_fails=True)
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=5)
        self.assertEqual(code, 2)
        self.assertNotEqual(self.remote_head(), self.head())

    def test_a_malformed_run_list_entry_stops_without_publishing(self):
        self.commit()
        self.state.write_text(json.dumps({"runs": [], "later_runs": [["not", "a", "run"]]}))
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=5)
        self.assertEqual(code, 4)
        self.assertIn("published: nothing", out)
        self.assertFalse(self.codex_log.exists())

    def test_a_rerun_after_the_green_read_stops_the_publish(self):
        self.commit()
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": self.head(), "status": "completed",
                                      "conclusion": "success", "event": "push"}], attempts=[1, 2])
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=5)
        self.assertEqual(code, 4, out)
        self.assertIn("changed before the codex publish", out)
        self.assertFalse(self.codex_log.exists())

    def test_a_plugin_installed_from_another_commit_is_reported_with_what_was_published(self):
        self.commit()
        sha = self.head()
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": sha, "status": "completed",
                                      "conclusion": "success", "event": "push"}])
        self.install_record("f" * 40)
        code, out = self.call(release.ship, self.repo, codex=True, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 4, out)
        self.assertIn(f"codex at {sha[:8]}", out)
        self.assertIn("not the checked", out)

    def test_a_run_command_continued_on_the_next_line_is_refused(self):
        self.gate("true\n          && false", "true")
        code, out = self.call(release.check, self.repo)
        self.assertEqual(code, 2)
        self.assertIn("continued", out)

    def test_an_unreadable_attempt_stops_before_publishing(self):
        self.commit()
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": self.head(), "status": "completed",
                                      "conclusion": "success", "event": "push"}], attempts=[None, None])
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=5)
        self.assertEqual(code, 4, out)
        self.assertIn("unreadable attempt", out)
        self.assertFalse(self.codex_log.exists())

    def test_a_missing_claude_is_a_stop_line_that_lists_what_was_published(self):
        self.commit()
        sha = self.head()
        os.environ["KERD_RELEASE_CLAUDE"] = str(Path(self.tmp.name) / "no-such-claude")
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": sha, "status": "completed",
                                      "conclusion": "success", "event": "push"}])
        code, out = self.call(release.ship, self.repo, codex=True, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 1, out)
        self.assertIn("could not start", out)
        self.assertIn(f"published: codex at {sha[:8]}", out)

    def test_a_rerun_between_the_two_plugin_commands_stops_the_second(self):
        self.commit()
        sha = self.head()
        self.install_record(sha)
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": sha, "status": "completed",
                                      "conclusion": "success", "event": "push"}], attempts=[1, 1, 2])
        code, out = self.call(release.ship, self.repo, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 4, out)
        self.assertEqual(self.claude_log.read_text().count("\n"), 1)

    # the plugin branch (marketplace kerd source with "ref": "plugin")

    def use_plugin_ref(self, ref="plugin", version="1.2.4", extra="", url=None):
        source = {"source": "url", "url": url or f"file://{self.remote}", "ref": ref}
        self.write(".claude-plugin/plugin.json", json.dumps({"name": "kerd", "version": version}))
        self.write(".claude-plugin/marketplace.json", json.dumps(
            {"metadata": {"version": version}, "plugins": [{"name": "kerd", "source": {**source, **json.loads(extra or "{}")},
                                                             "version": version}]}))
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", f"switch to {ref}")

    def plugin_calls(self):
        if not self.plugin_log.exists():
            return []
        return [json.loads(line) for line in self.plugin_log.read_text().splitlines()]

    def remote_plugin(self):
        out = sh(self.remote, "git", "for-each-ref", "--format=%(objectname)", "refs/heads/plugin")
        return out or None

    def green(self, sha):
        self.gh_runs([], later_runs=[{"databaseId": 9, "headSha": sha, "status": "completed",
                                      "conclusion": "success", "event": "push"}])

    def test_first_switch_creates_the_plugin_branch_before_main_moves(self):
        served = self.remote_head()
        self.use_plugin_ref()
        sha = self.head()
        self.green(sha)
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        calls = self.plugin_calls()
        self.assertEqual([c["ref"] for c in calls], [served, sha])
        # The first build ran while origin/main still served the old release.
        self.assertEqual(calls[0]["main_at_call"], served)
        self.assertEqual(calls[1]["main_at_call"], sha)
        self.assertTrue(all(c["publish"] for c in calls))
        first = sh(self.remote, "git", "rev-parse", "plugin^")
        self.assertEqual([c["expect"] for c in calls], ["none", first])
        self.assertNotIn(str(self.repo.resolve()), calls[1]["cwd"])  # run from a worktree at the commit
        self.assertEqual(sh(self.remote, "git", "rev-list", "--count", "plugin"), "2")
        self.assertEqual(self.remote_head(), sha)

    def test_a_failed_first_build_leaves_main_unpushed(self):
        served = self.remote_head()
        self.use_plugin_ref()
        self.green(self.head())
        os.environ["FAKE_PLUGIN_FAIL"] = "1"
        self.addCleanup(os.environ.pop, "FAKE_PLUGIN_FAIL", None)
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 1, out)
        self.assertIn("main not pushed", out)
        self.assertEqual(self.remote_head(), served)
        self.assertIsNone(self.remote_plugin())

    def test_with_the_branch_present_the_append_waits_for_green_ci(self):
        self.use_plugin_ref(version="1.2.4")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.green(self.head())
        self.assertEqual(self.call(release.ship, self.repo, deadline_seconds=5)[0], 0)  # creates plugin from 1.2.4
        self.plugin_log.unlink()
        self.use_plugin_ref(version="1.2.5")
        sha = self.head()
        self.gh_runs([], later_runs=[{"databaseId": 11, "headSha": sha, "status": "completed",
                                      "conclusion": "failure", "event": "push"}])
        before = self.remote_plugin()
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 1, out)
        self.assertEqual(self.plugin_calls(), [])
        self.assertEqual(self.remote_plugin(), before)

    def test_plugin_install_is_checked_against_the_plugin_branch_commit(self):
        self.use_plugin_ref()
        sha = self.head()
        self.green(sha)
        self.install_record(sha)  # main's commit is no longer what users install
        code, out = self.call(release.ship, self.repo, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 4, out)
        tip = self.remote_plugin()
        self.assertIn(f"not the plugin branch commit {tip[:8]}", out)

    def test_plugin_install_from_the_plugin_branch_commit_passes(self):
        self.use_plugin_ref()
        sha = self.head()
        self.green(sha)
        # The fake claude records the plugin tip as installed, as a real update would.
        claude = self.bin / "claude"
        claude.write_text(FAKE_CLAUDE + f'tip=$(git --git-dir {self.remote} rev-parse plugin)\n'
                          f'printf \'{{"plugins": {{"kerd@kerd-marketplace": [{{"gitCommitSha": "%s"}}]}}}}\' "$tip" > {self.installed}\n')
        code, out = self.call(release.ship, self.repo, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        self.assertIn(f"Claude Code plugin at {self.remote_plugin()[:8]}", out)

    def test_without_the_ref_main_is_still_what_is_installed(self):
        self.commit()
        sha = self.head()
        self.green(sha)
        self.install_record(sha)
        code, out = self.call(release.ship, self.repo, plugin=True, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.plugin_calls(), [])
        self.assertIsNone(self.remote_plugin())

    def test_an_unreadable_marketplace_refuses_before_pushing(self):
        before = self.remote_head()
        self.gh_runs([])  # gh answers, so only the marketplace can refuse
        for name, text in (("broken", "{not json"), ("unknown ref", None), ("pinned", None)):
            with self.subTest(name):
                if text:
                    self.write(".claude-plugin/marketplace.json", text)
                    sh(self.repo, "git", "commit", "-qam", name)
                elif name == "unknown ref":
                    self.use_plugin_ref(ref="codex")
                else:
                    self.use_plugin_ref(extra='{"sha": "' + "a" * 40 + '"}')
                code, out = self.call(release.ship, self.repo, deadline_seconds=0)
                self.assertEqual(code, 2, out)
                self.assertIn("marketplace.json", out)
                self.assertEqual(self.remote_head(), before)
                self.assertEqual(self.plugin_calls(), [])
                sh(self.repo, "git", "reset", "-q", "--hard", before)

    def test_a_rerun_before_the_append_stops_it(self):
        self.use_plugin_ref(version="1.2.4")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.green(self.head())
        self.assertEqual(self.call(release.ship, self.repo, deadline_seconds=5)[0], 0)
        self.plugin_log.unlink()
        before = self.remote_plugin()
        self.use_plugin_ref(version="1.2.5")
        self.gh_runs([], later_runs=[{"databaseId": 12, "headSha": self.head(), "status": "completed",
                                      "conclusion": "success", "event": "push"}], attempts=[1, 2])
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 4, out)
        self.assertIn("before the plugin append", out)
        self.assertEqual(self.plugin_calls(), [])
        self.assertEqual(self.remote_plugin(), before)

    def test_main_already_naming_a_missing_branch_says_so_and_creates_it_after_ci(self):
        self.use_plugin_ref()
        sha = self.head()
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.gh_runs([{"databaseId": 9, "headSha": sha, "status": "completed", "conclusion": "success",
                       "event": "push", "createdAt": "2020-01-01T00:00:00Z"}])
        code, out = self.call(release.ship, self.repo, deadline_seconds=0)
        self.assertEqual(code, 0, out)
        self.assertIn("does not exist", out)
        self.assertEqual([c["ref"] for c in self.plugin_calls()], [sha])

    def test_the_ref_must_name_the_repository_ship_pushes_to(self):
        before = self.remote_head()
        self.gh_runs([])
        cases = {
            "another repository": ({"url": "https://github.com/someone/Kerd.git"}, "but ship pushes to origin"),
            "git-subdir source": ({"source": "git-subdir", "path": "plugin"}, "url or github only"),
            "github elsewhere": ({"source": "github", "repo": "someone/Kerd"}, "but ship pushes to origin"),
            "unparseable url": ({"url": "not a url"}, "cannot compare"),
        }
        for name, (extra, message) in cases.items():
            with self.subTest(name):
                self.use_plugin_ref(extra=json.dumps(extra))
                code, out = self.call(release.ship, self.repo, deadline_seconds=0)
                self.assertEqual(code, 2, out)
                self.assertIn(message, out)
                self.assertEqual(self.remote_head(), before)
                self.assertEqual(self.plugin_calls(), [])
                sh(self.repo, "git", "reset", "-q", "--hard", before)

    def test_repository_identity_reads_the_usual_spellings_as_one(self):
        same = ["https://github.com/anthonymaley/Kerd.git", "https://github.com/anthonymaley/Kerd",
                "git@github.com:anthonymaley/Kerd.git", "ssh://git@github.com/AnthonyMaley/kerd.git",
                "https://github.com/anthonymaley/Kerd/"]
        self.assertEqual(len({release.repository_identity(u) for u in same}), 1)
        self.assertNotEqual(release.repository_identity("https://github.com/anthonymaley/Other.git"),
                            release.repository_identity(same[0]))
        self.assertNotEqual(release.repository_identity("https://gitlab.com/anthonymaley/Kerd.git"),
                            release.repository_identity(same[0]))
        self.assertIsNone(release.repository_identity("not a url"))

    def test_a_plugin_tip_that_moves_after_the_check_is_not_appended_to(self):
        self.use_plugin_ref(version="1.2.4")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.green(self.head())
        self.assertEqual(self.call(release.ship, self.repo, deadline_seconds=5)[0], 0)
        checked = self.remote_plugin()
        self.plugin_log.unlink()
        self.use_plugin_ref(version="1.2.5")
        self.green(self.head())
        os.environ["FAKE_PLUGIN_MOVE_FIRST"] = "1"
        self.addCleanup(os.environ.pop, "FAKE_PLUGIN_MOVE_FIRST", None)
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 1, out)
        self.assertIn("moved", out)
        moved = self.remote_plugin()
        self.assertNotEqual(moved, checked)
        self.assertEqual(sh(self.remote, "git", "log", "-1", "--format=%s", "plugin"), "someone else")
        self.assertEqual(self.plugin_calls()[0]["expect"], checked)

    def ship_first_plugin(self, version="1.2.4"):
        """origin/main and origin/plugin at `version`, as after a finished first switch."""
        self.use_plugin_ref(version=version)
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.green(self.head())
        self.assertEqual(self.call(release.ship, self.repo, deadline_seconds=5)[0], 0)
        self.plugin_log.unlink()
        return self.remote_plugin()

    def assert_refused_before_main_moves(self, message):
        before_main, before_plugin = self.remote_head(), self.remote_plugin()
        self.gh_runs([])
        code, out = self.call(release.ship, self.repo, deadline_seconds=0)
        self.assertEqual(code, 2, out)
        self.assertIn(message, out)
        self.assertEqual(self.remote_head(), before_main)
        self.assertEqual(self.remote_plugin(), before_plugin)
        self.assertEqual(self.plugin_calls(), [])

    def test_same_version_changed_source_refuses_before_main_moves(self):
        self.ship_first_plugin("1.2.4")
        self.commit("changed without a version bump")
        self.assert_refused_before_main_moves("not newer than 1.2.4 on origin/plugin")

    def test_a_lower_version_than_the_plugin_branch_refuses_before_main_moves(self):
        self.ship_first_plugin("1.2.5")
        self.use_plugin_ref(version="1.2.4")
        self.assert_refused_before_main_moves("not newer than 1.2.5")

    def test_a_first_switch_without_a_newer_version_refuses(self):
        self.use_plugin_ref(version="1.2.3")  # origin/main already serves 1.2.3
        self.assert_refused_before_main_moves("not newer than 1.2.3")

    def plant_plugin_tip(self, files):
        """Put a commit holding `files` on origin's plugin branch, as a stray publisher might."""
        planted = Path(tempfile.mkdtemp(dir=self.tmp.name, prefix="planted-"))
        sh(Path(self.tmp.name), "git", "init", "-q", "-b", "plugin", str(planted))
        for name, text in files.items():
            path = planted / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        sh(planted, "git", "add", "-A")
        sh(planted, "git", "-c", "user.email=t@e", "-c", "user.name=t", "-c", "commit.gpgsign=false",
           "commit", "-qm", "planted")
        sh(planted, "git", "push", "-q", "--force", str(self.remote), "HEAD:refs/heads/plugin")

    def test_an_existing_plugin_tip_that_is_not_a_valid_package_refuses(self):
        base = self.remote_head()
        good = {".claude-plugin/plugin.json": json.dumps({"name": "kerd", "version": "1.2.3"}),
                "hooks/hooks.json": "{}",
                "release.json": json.dumps({"version": "1.2.3", "source_commit": base})}
        cases = {
            "no release.json": ({k: v for k, v in good.items() if k != "release.json"}, "release.json"),
            "versions disagree": ({**good, ".claude-plugin/plugin.json": json.dumps({"name": "kerd", "version": "9.9.9"})},
                                  "does not match"),
            "no hooks": ({k: v for k, v in good.items() if k != "hooks/hooks.json"}, "hooks/hooks.json"),
            "unknown source": ({**good, "release.json": json.dumps({"version": "1.2.3", "source_commit": "d" * 40})},
                               "not in this checkout"),
        }
        self.use_plugin_ref(version="1.2.4")
        for name, (files, message) in cases.items():
            with self.subTest(name):
                self.plant_plugin_tip(files)
                self.assert_refused_before_main_moves(message)

    def test_an_existing_plugin_tip_built_outside_main_history_refuses(self):
        side = Path(self.tmp.name) / "side"
        sh(Path(self.tmp.name), "git", "clone", "-q", str(self.remote), str(side))
        sh(side, "git", "checkout", "-q", "--orphan", "elsewhere")
        sh(side, "git", "-c", "user.email=t@e", "-c", "user.name=t", "-c", "commit.gpgsign=false",
           "commit", "-qm", "unrelated")
        unrelated = sh(side, "git", "rev-parse", "HEAD")
        sh(side, "git", "push", "-q", str(self.remote), "HEAD:refs/heads/elsewhere")
        sh(self.repo, "git", "fetch", "-q", "origin", "elsewhere")
        self.plant_plugin_tip({".claude-plugin/plugin.json": json.dumps({"name": "kerd", "version": "1.2.3"}),
                               "hooks/hooks.json": "{}",
                               "release.json": json.dumps({"version": "1.2.3", "source_commit": unrelated})})
        self.use_plugin_ref(version="1.2.4")
        self.assert_refused_before_main_moves("not in origin/main's history")

    def test_a_push_url_ship_cannot_prove_refuses(self):
        self.use_plugin_ref(version="1.2.4")
        elsewhere = Path(self.tmp.name) / "elsewhere.git"
        sh(Path(self.tmp.name), "git", "init", "-q", "--bare", str(elsewhere))
        sh(self.repo, "git", "remote", "set-url", "--push", "origin", str(elsewhere))
        self.assert_refused_before_main_moves("can't prove where the push goes")
        sh(self.repo, "git", "config", "--unset-all", "remote.origin.pushurl")
        sh(self.repo, "git", "config", "--add", "remote.origin.pushurl", str(self.remote))
        sh(self.repo, "git", "config", "--add", "remote.origin.pushurl", str(elsewhere))
        self.assert_refused_before_main_moves("2 push URLs")
        sh(self.repo, "git", "config", "--unset-all", "remote.origin.pushurl")
        self.green(self.head())
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        self.assertEqual({c["remote"] for c in self.plugin_calls()}, {str(self.remote)})

    def test_the_publisher_must_name_the_commit_origin_now_holds(self):
        for flag, message in (("FAKE_PLUGIN_LIE", "not the published"), ("FAKE_PLUGIN_ROOTLESS", "has parents")):
            with self.subTest(flag):
                self.tmp_reset()
                tip = self.ship_first_plugin("1.2.4")
                self.use_plugin_ref(version="1.2.5")
                self.green(self.head())
                os.environ[flag] = "1"
                try:
                    code, out = self.call(release.ship, self.repo, plugin=True, deadline_seconds=5)
                finally:
                    os.environ.pop(flag)
                self.assertEqual(code, 1, out)
                self.assertIn(message, out)
                self.assertFalse(self.claude_log.exists())

    # private paths: ship refuses before its first push

    def vault(self, **settings):
        self.write("kivna/vault.json", json.dumps(settings))
        sh(self.repo, "git", "add", "-f", "kivna/vault.json")
        sh(self.repo, "git", "commit", "-qm", "vault settings")

    def add_file(self, name, text="x"):
        self.write(name, text)
        sh(self.repo, "git", "add", "-f", name)
        sh(self.repo, "git", "commit", "-qm", "a file")

    def assert_ship_refuses(self, message):
        before = sh(self.repo, "git", "ls-remote", "origin")
        self.green(self.head())
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 2, out)
        self.assertIn(message, out)
        self.assertEqual(sh(self.repo, "git", "ls-remote", "origin"), before)
        self.assertFalse(self.plugin_log.exists())

    def assert_ships(self):
        self.green(self.head())
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.remote_head(), self.head())

    def test_ship_refuses_a_private_path_in_any_commit_it_would_publish(self):
        for name in (".env", ".playwright-mcp/page.yml", "docs/secret.md", "sweep/a/b.md", "caf\u00e9.md"):
            with self.subTest(name):
                self.tmp_reset()
                self.vault(private_paths=["docs/secret.md", "sweep/", "caf\u00e9.md"])
                self.add_file(name)
                self.commit("after it")
                self.assert_ship_refuses("private")

    def test_ship_refuses_a_private_file_added_then_deleted_before_the_push(self):
        self.add_file(".env")
        sh(self.repo, "git", "rm", "-qf", ".env")
        sh(self.repo, "git", "commit", "-qm", "gone again")
        self.assert_ship_refuses(".env")

    def test_ship_refuses_a_private_file_a_merge_brings_or_makes(self):
        sh(self.repo, "git", "checkout", "-qb", "side")
        self.add_file(".env")
        sh(self.repo, "git", "checkout", "-q", "main")
        self.commit("main moves")
        sh(self.repo, "git", "merge", "-q", "--no-edit", "side")
        self.assert_ship_refuses(".env")
        self.tmp_reset()
        sh(self.repo, "git", "checkout", "-qb", "side")
        self.add_file("fine.md")
        sh(self.repo, "git", "checkout", "-q", "main")
        self.commit("main moves")
        sh(self.repo, "git", "merge", "-q", "--no-commit", "--no-ff", "side")
        self.write(".env", "x")
        sh(self.repo, "git", "add", "-f", ".env")
        sh(self.repo, "git", "commit", "-qm", "merge")
        self.assert_ship_refuses(".env")

    def test_ship_refuses_before_the_plugin_branch_is_made(self):
        self.use_plugin_ref(version="1.2.4")
        self.add_file(".env")
        self.assert_ship_refuses(".env")

    def test_ship_refuses_a_private_list_it_cannot_read(self):
        for text in ("{ broken", "[]", '{"private_paths": "x"}', '{"private_paths": ["../x"]}',
                     '{"private_paths": ["a*"]}', '{"private_paths": ["/abs"]}', '{"private_paths": [], "vault": "notes"}',
                     '{"private_paths": [], "vault": "~"}', '{"private_paths": [], "work_notes": "vault"}'):
            with self.subTest(text):
                self.tmp_reset()
                self.write("kivna/vault.json", text)
                sh(self.repo, "git", "commit", "-qam", "vault settings")
                self.assert_ship_refuses("kivna/vault.json")
        self.tmp_reset()
        sh(self.repo, "git", "rm", "-q", "kivna/vault.json")
        sh(self.repo, "git", "commit", "-qm", "no list")
        self.assert_ship_refuses("kivna/vault.json")

    def test_a_path_taken_off_the_list_in_the_same_release_is_still_private(self):
        self.vault(private_paths=["docs/secret.md"])
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.vault(private_paths=[])
        self.add_file("docs/secret.md")
        self.assert_ship_refuses("docs/secret.md")

    def test_ship_refuses_a_file_in_a_vault_inside_the_repository(self):
        self.vault(private_paths=[], vault=str(self.repo / "notes"))
        self.add_file("notes/a.md")
        self.assert_ship_refuses("notes/a.md")
        self.tmp_reset()
        self.vault(private_paths=[], vault=str(self.repo.parent))
        self.commit()
        self.assert_ship_refuses("vault")

    def test_ship_refuses_a_new_work_folder_when_working_notes_live_in_the_vault(self):
        self.add_file("docs/work/old/work.md")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.vault(private_paths=[], vault="~/elsewhere/vault", work_notes="vault")
        self.add_file("docs/work/old/more.md")
        self.add_file("docs/work/question-sets/feature.md")
        self.assert_ships()
        self.add_file("docs/work/new/work.md")
        self.assert_ship_refuses("docs/work/new/work.md")

    def test_ship_passes_names_that_only_look_private_and_a_public_file_removed(self):
        self.add_file("docs/secret.md")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.vault(private_paths=["docs/secret.md", "sweep/"], vault="~/elsewhere/vault")
        sh(self.repo, "git", "rm", "-q", "docs/secret.md")
        sh(self.repo, "git", "commit", "-qm", "take it out")
        for name in (".env.example", "docs/.env", "sweeping.md", "docs/secret.md.txt"):
            self.add_file(name)
        self.assert_ships()

    def test_a_remote_commit_not_in_this_checkout_refuses(self):
        other = Path(self.tmp.name) / "other"
        sh(self.repo.parent, "git", "clone", "-q", str(self.remote), str(other))
        for key, value in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            sh(other, "git", "config", key, value)
        sh(other, "git", "commit", "-q", "--allow-empty", "-m", "elsewhere")
        sh(other, "git", "push", "-q", "origin", "main")
        self.commit()
        self.assert_ship_refuses("not in this checkout")

    # the same repository, spelled two ways, and lists kept from the remote

    def test_the_remote_list_counts_when_fetch_and_push_urls_are_spelled_differently(self):
        self.vault(private_paths=["hush.txt"])
        sh(self.repo, "git", "push", "-q", "origin", "main")
        sh(self.repo, "git", "remote", "set-url", "--push", "origin", f"file://{self.remote}")
        self.vault(private_paths=[])
        self.add_file("hush.txt")
        self.assert_ship_refuses("hush.txt")

    def test_a_branch_new_to_the_remote_still_answers_to_the_remote_list(self):
        sh(self.repo, "git", "branch", "side")
        self.vault(private_paths=["hush.txt"])
        sh(self.repo, "git", "push", "-q", "origin", "main")
        sh(self.repo, "git", "checkout", "-q", "side")
        self.add_file("hush.txt")
        self.assert_ship_refuses("hush.txt")

    def test_a_branch_new_to_the_remote_ships_when_nothing_is_private(self):
        sh(self.repo, "git", "checkout", "-qb", "side")
        self.commit()
        self.green(self.head())
        code, out = self.call(release.ship, self.repo, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        self.assertEqual(sh(self.remote, "git", "rev-parse", "side"), self.head())

    def test_a_push_url_naming_another_repository_refuses_without_the_plugin_branch_too(self):
        elsewhere = self.elsewhere()
        sh(self.repo, "git", "remote", "set-url", "--push", "origin", str(elsewhere))
        self.commit()
        self.assert_ship_refuses("can't prove where the push goes")
        self.assertEqual(sh(elsewhere, "git", "for-each-ref"), "")

    # the push goes to the destination and tip that were checked, or not at all

    def elsewhere(self):
        path = Path(self.tmp.name) / "elsewhere.git"
        sh(self.repo.parent, "git", "init", "-q", "--bare", "-b", "main", str(path))
        return path

    def test_a_remote_rewound_after_the_check_is_not_pushed_to(self):
        old = self.remote_head()
        self.commit("published")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.commit("release")
        self.gh_runs([], on_list=f"git --git-dir {self.remote} update-ref refs/heads/main {old}")
        code, out = self.call(release.ship, self.repo, deadline_seconds=0)
        self.assertEqual(code, 2, out)
        self.assertIn("changed after it was checked", out)
        self.assertEqual(self.remote_head(), old)

    def test_a_push_url_changed_after_the_check_is_not_pushed_to(self):
        before, elsewhere = self.remote_head(), self.elsewhere()
        self.commit("release")
        for url, message in ((elsewhere, "can't prove where the push goes"), (f"file://{self.remote}", "destination changed")):
            with self.subTest(str(url)):
                self.gh_runs([], on_list=f"git -C {self.repo} config remote.origin.pushurl {url}")
                code, out = self.call(release.ship, self.repo, deadline_seconds=0)
                self.assertEqual(code, 2, out)
                self.assertIn(message, out)
                self.assertEqual(self.remote_head(), before)
                self.assertEqual(sh(elsewhere, "git", "for-each-ref"), "")
                sh(self.repo, "git", "config", "--unset-all", "remote.origin.pushurl")

    def test_a_remote_rewound_at_the_last_moment_is_caught_by_the_push_itself(self):
        old = self.remote_head()
        self.commit("published")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.commit("release")
        self.gh_runs([])
        real = release.run

        def racing(cmd, root, **kw):
            if cmd[0] == "git" and "push" in cmd:
                sh(self.remote, "git", "update-ref", "refs/heads/main", old)
            return real(cmd, root, **kw)

        with patch.object(release, "run", racing):
            code, out = self.call(release.ship, self.repo, deadline_seconds=0)
        self.assertEqual(code, 1, out)
        self.assertIn("published: nothing", out)
        self.assertEqual(self.remote_head(), old)

    def test_ship_never_moves_a_branch_backwards_or_sideways(self):
        start = self.head()
        self.commit("published")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        sh(self.repo, "git", "reset", "-q", "--hard", start)
        self.assert_ship_refuses("not an ancestor")
        self.commit("sideways")
        self.assert_ship_refuses("not an ancestor")

    def test_a_url_rewrite_that_would_redirect_the_push_refuses(self):
        elsewhere = self.elsewhere()
        # origin's own URL is rewritten once to the remote; pushing to that would be rewritten again.
        sh(self.repo, "git", "remote", "set-url", "origin", "kerd:")
        sh(self.repo, "git", "config", f"url.{self.remote}.insteadOf", "kerd:")
        self.commit()
        self.assert_ships()
        sh(self.repo, "git", "config", f"url.{elsewhere}.pushInsteadOf", str(self.remote))
        self.commit("again")
        self.assert_ship_refuses("can't prove where the push goes")
        self.assertEqual(sh(elsewhere, "git", "for-each-ref"), "")

    # generated packages answer to the private list as well

    def test_a_private_source_is_not_packaged_even_when_main_is_already_published(self):
        self.use_plugin_ref()
        self.add_file("skills/agent/private.md")
        self.vault(private_paths=["skills/agent/private.md"])
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.gh_runs([{"databaseId": 9, "headSha": self.head(), "status": "completed", "conclusion": "success",
                       "event": "push"}])
        code, out = self.call(release.ship, self.repo, deadline_seconds=0)
        self.assertEqual(code, 2, out)
        self.assertIn("skills/agent/private.md", out)
        self.assertIn("plugin package", out)
        self.assertEqual(self.plugin_calls(), [])

    def test_a_private_source_is_not_put_in_the_codex_package(self):
        self.add_file("skills/agent/private.md")
        self.vault(private_paths=["skills/agent/private.md"])
        sh(self.repo, "git", "push", "-q", "origin", "main")
        for already in (True, False):
            with self.subTest(already=already):
                if not already:
                    self.commit()
                before = self.remote_head()
                self.gh_runs([{"databaseId": 9, "headSha": self.head(), "status": "completed",
                               "conclusion": "success", "event": "push"}])
                code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=0)
                self.assertEqual(code, 2, out)
                self.assertIn("skills/agent/private.md", out)
                self.assertIn("codex package", out)
                self.assertFalse(self.codex_log.exists())
                self.assertEqual(self.remote_head(), before)

    def test_the_first_plugin_build_from_what_main_serves_is_checked_too(self):
        self.add_file("skills/agent/private.md")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        self.vault(private_paths=["skills/agent/private.md"])
        sh(self.repo, "git", "rm", "-q", "skills/agent/private.md")
        sh(self.repo, "git", "commit", "-qm", "take it out")
        self.use_plugin_ref()
        self.assert_ship_refuses("skills/agent/private.md")

    def test_a_codex_package_whose_sources_cannot_be_listed_refuses(self):
        self.write(CODEX_BUILD, "raise SystemExit('no')\n")
        sh(self.repo, "git", "commit", "-qam", "broken builder")
        before = self.remote_head()
        self.green(self.head())
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=5)
        self.assertEqual(code, 2, out)
        self.assertIn("codex package", out)
        self.assertEqual(self.remote_head(), before)

    # the publishers run by hand, without ship

    def by_hand(self, name, *args):
        """The real publisher, run from the fixture's own tools/ folder."""
        tools = Path(release.__file__).parent
        for file in ("release.py", "codex_release.py", "plugin_release.py"):
            (self.repo / "tools" / file).write_text((tools / file).read_text())
        return subprocess.run([sys.executable, f"tools/{name}_release.py", str(self.repo.parent / "out"), *args],
                              cwd=self.repo, capture_output=True, text=True)

    def test_a_publisher_run_by_hand_refuses_a_private_source(self):
        self.use_plugin_ref()
        self.add_file("skills/agent/private.md")
        self.vault(private_paths=["skills/agent/private.md"])
        sh(self.repo, "git", "push", "-q", "origin", "main")
        before = sh(self.repo, "git", "ls-remote", "origin")
        for name in ("codex", "plugin"):
            for remote in ((), ("--remote", str(self.remote))):
                with self.subTest(name=name, remote=remote):
                    result = self.by_hand(name, *remote, "--publish")
                    self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                    self.assertIn(f"private paths in the files the {name} package is built from", result.stderr)
                    self.assertIn("skills/agent/private.md", result.stderr)
                    self.assertFalse((self.repo.parent / "out").exists())
                    self.assertEqual(sh(self.repo, "git", "ls-remote", "origin"), before)

    def test_a_publisher_run_by_hand_refuses_a_list_it_cannot_read(self):
        self.write("kivna/vault.json", "{ broken")
        for name in ("codex", "plugin"):
            with self.subTest(name):
                result = self.by_hand(name, "--publish")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("cannot read the private paths", result.stderr)

    def test_a_publisher_run_by_hand_refuses_a_push_url_naming_another_repository(self):
        sh(self.repo, "git", "remote", "set-url", "--push", "origin", str(self.repo.parent / "fork.git"))
        for name in ("codex", "plugin"):
            with self.subTest(name):
                result = self.by_hand(name, "--publish")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("can't prove where the push goes", result.stderr)

    def test_a_publisher_builds_the_commit_that_was_checked(self):
        import codex_release
        import plugin_release
        for module in (codex_release, plugin_release):
            with self.subTest(module.__name__), \
                    patch.object(release, "check_package", return_value=("checked", "there")) as check, \
                    patch.object(module, "prepare", side_effect=ValueError("stop")) as prepare, \
                    patch.object(sys, "argv", ["publish", str(self.repo.parent / "out"), "--publish"]), \
                    redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                module.main()
            self.assertEqual(check.call_args.args[2:], ("HEAD", None))
            self.assertEqual(prepare.call_args.args[1], "checked")

    def test_a_clean_codex_package_is_published_by_hand_to_the_named_address(self):
        self.write(CODEX_BUILD, CODEX_BUILD_STUB + "def build_marketplace(out):\n    out.mkdir()\n"
                   "    (out / 'START.md').write_text('x')\n")
        self.write(".claude-plugin/marketplace.json",
                   json.dumps({"metadata": {"version": "1.2.3"}, "plugins": [{"name": "kerd", "version": "1.2.3"}]}))
        sh(self.repo, "git", "commit", "-qam", "a builder")
        sh(self.repo, "git", "push", "-q", "origin", "main")
        sh(self.repo, "git", "remote", "set-url", "origin", str(self.repo.parent / "elsewhere.git"))
        who = {f"GIT_{role}_{what}": "t@example.com" for role in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}
        with patch.dict(os.environ, who):
            result = self.by_hand("codex", "--remote", str(self.remote), "--publish")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("refs/heads/codex", sh(self.repo, "git", "ls-remote", str(self.remote)))

    # names and settings are read exactly or refused

    def test_a_path_that_starts_with_notes_is_a_vault_note(self):
        self.add_file("notes:plan/work.md")
        self.assert_ship_refuses("notes:plan/work.md")

    def test_a_private_name_holding_a_carriage_return_is_matched_exactly(self):
        self.vault(private_paths=["docs/odd\rname.md"])
        self.add_file("docs/odd\rname.md")
        self.assert_ship_refuses("docs/odd\\rname.md")

    def test_ambiguous_private_entries_refuse(self):
        for entry in (" docs/a.md", "docs/a.md ", "docs/a.md\r", "\tdocs/a.md", "docs/a\0b.md", "   "):
            with self.subTest(repr(entry)):
                self.tmp_reset()
                self.vault(private_paths=[entry])
                self.assert_ship_refuses("not a plain path")

    def test_an_unusable_vault_path_is_a_plain_refusal(self):
        for vault in ("/notes\0here", "/notes\nhere", "~/notes ", " ~/notes", "   ", "/x\ud800"):
            with self.subTest(repr(vault)):
                self.tmp_reset()
                self.vault(private_paths=[], vault=vault)
                self.assert_ship_refuses("vault")

    def test_a_path_that_cannot_be_resolved_is_a_plain_refusal(self):
        for error in (OSError("loop"), RuntimeError("Symlink loop"), ValueError("embedded null byte")):
            with self.subTest(repr(error)), patch.object(release.Path, "resolve", side_effect=error):
                with self.assertRaises(release.Refused):
                    release.vault_folders(self.repo, "~/notes")

    def test_settings_that_are_not_utf8_refuse(self):
        (self.repo / "kivna/vault.json").write_bytes(b'{"private_paths": ["caf\xe9.md"]}')
        sh(self.repo, "git", "commit", "-qam", "latin-1")
        self.assert_ship_refuses("kivna/vault.json")

    def test_a_source_url_that_cannot_be_a_path_is_no_identity(self):
        self.assertIsNone(release.repository_identity("file:///a\0b"))

    # submodules and replaced history

    def test_ship_never_pushes_a_submodule(self):
        child_remote = Path(self.tmp.name) / "child.git"
        sh(self.repo.parent, "git", "init", "-q", "--bare", "-b", "main", str(child_remote))
        child = self.repo / "child"
        sh(self.repo, "git", "init", "-q", "-b", "main", str(child))
        for key, value in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            sh(child, "git", "config", key, value)
        sh(child, "git", "remote", "add", "origin", str(child_remote))
        sh(child, "git", "commit", "-q", "--allow-empty", "-m", "public")
        sh(child, "git", "push", "-q", "-u", "origin", "main")
        published = sh(child, "git", "rev-parse", "HEAD")
        sh(child, "git", "commit", "-q", "--allow-empty", "-m", "unpublished")
        self.write(".gitmodules", f'[submodule "child"]\n\tpath = child\n\turl = {child_remote}\n')
        sh(self.repo, "git", "add", ".gitmodules", "child")
        sh(self.repo, "git", "commit", "-qm", "a submodule")
        sh(self.repo, "git", "config", "push.recurseSubmodules", "on-demand")
        self.assert_ships()
        self.assertEqual(sh(child_remote, "git", "rev-parse", "main"), published)

    def test_the_publishers_run_without_submodule_recursion_or_replaced_objects(self):
        sh(self.repo, "git", "config", "push.recurseSubmodules", "on-demand")
        self.commit()
        self.green(self.head())
        code, out = self.call(release.ship, self.repo, codex=True, deadline_seconds=5)
        self.assertEqual(code, 0, out)
        self.assertEqual(Path(str(self.codex_log) + ".git").read_text(), "no 1")

    def hidden_env(self):
        """.env added then removed; returns (the commit that adds it, the one before, the one after)."""
        before = self.head()
        self.add_file(".env")
        bad = self.head()
        sh(self.repo, "git", "rm", "-qf", ".env")
        sh(self.repo, "git", "commit", "-qm", "gone again")
        return bad, before, self.head()

    def test_a_replacement_object_does_not_hide_a_private_file(self):
        bad, before, _after = self.hidden_env()
        clean = sh(self.repo, "git", "commit-tree", f"{before}^{{tree}}", "-p", before, "-m", "clean")
        sh(self.repo, "git", "replace", bad, clean)
        self.assert_ship_refuses(".env")

    def test_a_graft_does_not_hide_a_private_file(self):
        _bad, before, after = self.hidden_env()
        grafts = self.repo / ".git/info/grafts"
        grafts.parent.mkdir(exist_ok=True)
        grafts.write_text(f"{after} {before}\n")
        self.assert_ship_refuses(".env")

    # every version of the list in the outgoing commits counts

    def test_a_rule_added_and_removed_with_its_file_still_counts(self):
        self.write("kivna/vault.json", '{"private_paths": ["hush.txt"]}\n')
        self.write("hush.txt", "x")
        sh(self.repo, "git", "add", "-A")
        sh(self.repo, "git", "commit", "-qm", "rule and file")
        self.write("kivna/vault.json", '{"private_paths": []}\n')
        sh(self.repo, "git", "rm", "-q", "hush.txt")
        sh(self.repo, "git", "commit", "-qam", "neither")
        self.assert_ship_refuses("hush.txt")

    def test_an_unreadable_version_of_the_list_in_between_refuses(self):
        for text in ("{ broken", '{"private_paths": "x"}', '{"private_paths": [" x"]}', "[]"):
            with self.subTest(text):
                self.tmp_reset()
                self.write("kivna/vault.json", text)
                sh(self.repo, "git", "commit", "-qam", "broken")
                self.vault(private_paths=[])
                self.assert_ship_refuses("kivna/vault.json")

    def test_a_list_that_was_a_link_in_between_refuses(self):
        (self.repo / "kivna/vault.json").unlink()
        (self.repo / "kivna/vault.json").symlink_to("elsewhere.json")
        sh(self.repo, "git", "commit", "-qam", "a link")
        (self.repo / "kivna/vault.json").unlink()
        self.vault(private_paths=[])
        self.assert_ship_refuses("not a plain file")

    def test_an_older_version_from_before_the_list_existed_adds_nothing(self):
        self.write("kivna/vault.json", '{"vault": "~/elsewhere/vault"}')
        sh(self.repo, "git", "commit", "-qam", "older shape")
        self.vault(private_paths=[])
        self.assert_ships()

    def test_a_rename_into_a_private_place_refuses(self):
        self.vault(private_paths=["sweep/"])
        self.add_file("docs/open.md", "the same text\n" * 20)
        sh(self.repo, "git", "push", "-q", "origin", "main")
        sh(self.repo, "git", "config", "diff.renames", "copies")
        (self.repo / "sweep").mkdir()
        sh(self.repo, "git", "mv", "docs/open.md", "sweep/open.md")
        sh(self.repo, "git", "commit", "-qm", "moved")
        self.assert_ship_refuses("sweep/open.md")

    def test_log_settings_do_not_change_what_the_check_sees(self):
        sh(self.repo, "git", "config", "log.showSignature", "true")
        sh(self.repo, "git", "config", "diff.relative", "true")
        self.add_file(".env")
        self.assert_ship_refuses(".env")

    def tmp_reset(self):
        """A fresh fixture inside one test, for subtests that each need a clean remote."""
        self.doCleanups()
        self.setUp()

if __name__ == "__main__":
    unittest.main()
