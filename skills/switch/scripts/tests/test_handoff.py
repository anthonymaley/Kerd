"""Git handoff behavior in temporary repos with a local bare remote only."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "handoff.py"
SPEC = importlib.util.spec_from_file_location("switch_handoff_tested", SCRIPT)
handoff = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(handoff)


class HandoffTests(unittest.TestCase):
    branch = "handoff-trial"

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="switch-handoff-test-")
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name).resolve()
        self.source = self.folder / "source"
        self.dest = self.folder / "destination"
        self.remote = self.folder / "remote.git"
        self.git(self.folder, "init", "--bare", "-q", str(self.remote))
        self.git(self.folder, "init", "-q", "-b", self.branch, str(self.source))
        self.configure(self.source)
        (self.source / "record.md").write_text("Continue the original bounded task.\n")
        (self.source / "result.txt").write_text("original result\n")
        self.commit(self.source, "initial")
        self.git(self.source, "remote", "add", "origin", str(self.remote))
        self.git(self.source, "push", "-q", "-u", "origin", self.branch)
        self.git(self.folder, "clone", "-q", "--branch", self.branch, str(self.remote), str(self.dest))
        self.configure(self.dest)
        self.original = self.git(self.source, "rev-parse", "HEAD")

    def git(self, root, *args):
        # A bare fixture remote is named with --git-dir, which safe.bareRepository=explicit allows.
        bare = (Path(root) / "HEAD").is_file() and (Path(root) / "objects").is_dir()
        result = subprocess.run(["git", "--git-dir" if bare else "-C", str(root), *args], capture_output=True, text=True)
        if result.returncode:
            self.fail(f"Fixture git {args[0]} failed: {result.stderr}")
        return result.stdout.strip()

    def configure(self, root):
        for key, value in (("user.name", "Isolated Test"), ("user.email", "test@example.invalid"),
                           ("commit.gpgsign", "false"), ("core.hooksPath", "/dev/null")):
            self.git(root, "config", key, value)

    def commit(self, root, message):
        self.git(root, "add", "--all")
        self.git(root, "commit", "-q", "-m", message)
        return self.git(root, "rev-parse", "HEAD")

    def publish(self, files=None, push=False, preserve=()):
        return handoff.publish(self.source, self.branch, files or ["record.md", "result.txt"],
                               "Save exact handoff", push=push, preserve=preserve)

    def advance_remote(self):
        (self.source / "record.md").write_text("Continue the next exact bounded action.\n")
        return self.publish(push=True)["commit"]

    def test_explicit_files_are_committed_and_remote_save_is_verified(self):
        (self.source / "result.txt").write_text("completed piece\n")
        result = self.publish(push=True)
        self.assertEqual(result["status"], "saved_to_remote")
        self.assertFalse(result["source_session_exited"])
        self.assertEqual(self.git(self.source, "show", "--format=", "--name-only", "HEAD"), "result.txt")
        self.assertEqual(self.git(self.remote, "rev-parse", f"refs/heads/{self.branch}"), result["commit"])
        self.assertEqual(self.git(self.source, "status", "--porcelain"), "")

    def test_tracked_deletion_can_be_explicitly_saved(self):
        (self.source / "result.txt").unlink()
        self.publish(files=["result.txt"])
        self.assertEqual(self.git(self.source, "show", "--format=", "--name-status", "HEAD"), "D\tresult.txt")

    def test_unassigned_tracked_and_untracked_work_block_without_staging(self):
        for name in ("record.md", "unassigned.txt"):
            with self.subTest(name=name):
                path = self.source / name
                old = path.read_bytes() if path.exists() else None
                path.write_text("unassigned changes")
                with self.assertRaisesRegex(handoff.HandoffError, "Unassigned changes"):
                    self.publish(files=["result.txt"])
                self.assertEqual(self.git(self.source, "diff", "--cached", "--name-only"), "")
                self.assertEqual(self.git(self.source, "rev-parse", "HEAD"), self.original)
                if old is None:
                    path.unlink()
                else:
                    path.write_bytes(old)

    def test_existing_index_is_preserved(self):
        (self.source / "record.md").write_text("staged user work")
        self.git(self.source, "add", "--", "record.md")
        before = self.git(self.source, "diff", "--cached", "--binary")
        with self.assertRaisesRegex(handoff.HandoffError, "Index already contains"):
            self.publish()
        self.assertEqual(self.git(self.source, "diff", "--cached", "--binary"), before)
        self.assertEqual(self.git(self.source, "rev-parse", "HEAD"), self.original)

    def test_wrong_branch_and_detached_head_do_not_checkout_or_commit(self):
        with self.assertRaises(handoff.HandoffError):
            handoff.publish(self.source, "different", ["record.md"], "save")
        self.assertEqual(self.git(self.source, "symbolic-ref", "--short", "HEAD"), self.branch)
        self.git(self.source, "checkout", "-q", "--detach")
        with self.assertRaises(handoff.HandoffError):
            self.publish()
        self.assertEqual(self.git(self.source, "rev-parse", "HEAD"), self.original)

    def test_failed_push_keeps_local_commit_and_remote_unchanged(self):
        self.git(self.source, "remote", "set-url", "--push", "origin", str(self.folder / "missing.git"))
        (self.source / "result.txt").write_text("recoverable local work")
        with self.assertRaises(handoff.HandoffError):
            self.publish(push=True)
        self.assertNotEqual(self.git(self.source, "rev-parse", "HEAD"), self.original)
        self.assertEqual(self.git(self.remote, "rev-parse", f"refs/heads/{self.branch}"), self.original)
        self.assertEqual(self.git(self.source, "status", "--porcelain"), "")
        self.assertEqual((self.source / "result.txt").read_text(), "recoverable local work")

    def test_clean_behind_pickup_fast_forwards_and_loads_new_record(self):
        latest = self.advance_remote()
        result = handoff.pickup(self.dest, self.branch, "record.md", sync=True)
        self.assertEqual(result["status"], "record_loaded")
        self.assertEqual(result["commit"], latest)
        self.assertEqual(result["content"], (self.source / "record.md").read_text())
        self.assertEqual(result["bytes"], len((self.dest / "record.md").read_bytes()))

    def test_acknowledged_untracked_file_is_preserved_and_reported_as_local_only(self):
        (self.source / "local.patch").write_text("kept on this machine\n")
        (self.source / "result.txt").write_text("work to save\n")
        result = self.publish(files=["result.txt"], push=True, preserve=["local.patch"])
        self.assertEqual(result["status"], "saved_to_remote")
        self.assertEqual(result["preserved_local_only"], ["local.patch"])
        self.assertIn("local only", result["note"])
        self.assertEqual(self.git(self.source, "show", "--format=", "--name-only", "HEAD"), "result.txt")
        self.assertEqual((self.source / "local.patch").read_text(), "kept on this machine\n")
        self.assertEqual(self.git(self.source, "ls-files", "--", "local.patch"), "")

    def test_unacknowledged_change_still_blocks_when_another_path_is_preserved(self):
        (self.source / "local.patch").write_text("kept on this machine\n")
        (self.source / "surprise.txt").write_text("nobody decided about this\n")
        (self.source / "result.txt").write_text("work to save\n")
        with self.assertRaisesRegex(handoff.HandoffError, "surprise.txt"):
            self.publish(files=["result.txt"])
        self.assertEqual(self.git(self.source, "diff", "--cached", "--name-only"), "")
        self.assertEqual(self.git(self.source, "rev-parse", "HEAD"), self.original)

    def test_pickup_proceeds_past_preserved_leftovers_without_touching_them(self):
        latest = self.advance_remote()
        (self.dest / "local.patch").write_text("kept at the destination\n")
        result = handoff.pickup(self.dest, self.branch, "record.md", sync=True, preserve=["local.patch"])
        self.assertEqual(result["status"], "record_loaded")
        self.assertEqual(result["commit"], latest)
        self.assertEqual(result["preserved_local_only"], ["local.patch"])
        self.assertEqual((self.dest / "local.patch").read_text(), "kept at the destination\n")

    def test_incoming_revision_carrying_a_preserved_path_stops_the_pickup(self):
        (self.dest / "local.patch").write_text("kept at the destination\n")
        before = self.git(self.dest, "rev-parse", "HEAD")
        (self.source / "local.patch").write_text("a tracked file at the same path\n")
        self.publish(files=["local.patch"], push=True)
        with self.assertRaisesRegex(handoff.HandoffError, "preserved local files"):
            handoff.pickup(self.dest, self.branch, "record.md", sync=True, preserve=["local.patch"])
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)
        self.assertEqual((self.dest / "local.patch").read_text(), "kept at the destination\n")

    def test_preserved_path_must_be_an_existing_untracked_file(self):
        for value, message in (("record.md", "tracked work"), ("absent.txt", "does not exist")):
            with self.subTest(value=value):
                (self.source / "result.txt").write_text("work to save\n")
                with self.assertRaisesRegex(handoff.HandoffError, message):
                    self.publish(files=["result.txt"], preserve=[value])
                self.assertEqual(self.git(self.source, "diff", "--cached", "--name-only"), "")
                self.assertEqual(self.git(self.source, "rev-parse", "HEAD"), self.original)

    def test_record_naming_an_already_contained_revision_is_hinted_not_refused(self):
        """A record whose sitting committed after writing it: hinted, never treated as stale."""
        observed = self.git(self.source, "rev-parse", "HEAD")
        (self.source / "record.md").write_text(
            f"Observed HEAD {observed}. Next action: record the boundary.\n")
        self.publish(files=["record.md"], push=True)
        boundary = self.git(self.source, "rev-parse", "HEAD")
        (self.source / "result.txt").write_text("the boundary this record does not know about\n")
        self.publish(files=["result.txt"], push=True)
        result = handoff.pickup(self.dest, self.branch, "record.md", sync=True)
        self.assertEqual(result["status"], "record_loaded")
        self.assertEqual(result["overtaken_revisions"], [observed])
        self.assertIn("Diagnostic only", result["hint"])
        self.assertNotIn(self.git(self.dest, "rev-parse", "HEAD"), result["overtaken_revisions"])
        self.assertNotEqual(boundary, self.git(self.dest, "rev-parse", "HEAD"))

    def test_foreign_and_current_revisions_are_not_reported_as_overtaken(self):
        """Another project's HEAD is unknown here; this checkout's own revision is not staleness."""
        foreign = "47733d292268f8186c6e0b1e2f6b0e87cdf253da"
        (self.source / "record.md").write_text(f"The other project sits at {foreign}.\n")
        self.publish(files=["record.md"], push=True)
        result = handoff.pickup(self.dest, self.branch, "record.md", sync=True)
        self.assertEqual(result["overtaken_revisions"], [])
        self.assertNotIn("hint", result)
        # A record cannot contain the commit that saves it, so the current-HEAD leg is checked
        # directly rather than through a save that would place the ID one commit behind.
        head = self.git(self.dest, "rev-parse", "HEAD")
        self.assertEqual(handoff.overtaken_revisions(self.dest, f"Saved at {head}.", head), [])

    def test_prepared_packet_carries_the_same_reconciliation_signal(self):
        observed = self.git(self.source, "rev-parse", "HEAD")
        (self.source / "record.md").write_text(f"Observed HEAD {observed}.\n")
        self.publish(files=["record.md"], push=True)
        (self.source / "result.txt").write_text("later boundary\n")
        self.publish(files=["result.txt"], push=True)
        packet = handoff.prepare(self.dest, self.branch, "record.md", sync=True)
        self.assertEqual(packet["status"], "pickup_prepared")
        self.assertEqual(packet["overtaken_revisions"], [observed])
        self.assertIn("Diagnostic only", packet["hint"])

    def test_dirty_pickup_does_not_change_head_or_local_content(self):
        self.advance_remote()
        (self.dest / "record.md").write_text("unsaved destination work")
        with self.assertRaisesRegex(handoff.HandoffError, "Local changes exist"):
            handoff.pickup(self.dest, self.branch, "record.md", sync=True)
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), self.original)
        self.assertEqual((self.dest / "record.md").read_text(), "unsaved destination work")

    def test_exact_revision_pickup_updates_to_the_saved_commit(self):
        latest = self.advance_remote()
        result = handoff.prepare(self.dest, self.branch, "record.md", sync=True, expected_commit=latest)
        self.assertEqual(result["commit"], latest)
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), latest)

    def test_newer_remote_does_not_update_checkout_or_load_a_different_record(self):
        self.advance_remote()
        before = (self.dest / "record.md").read_bytes()
        with patch.object(handoff, "source_text") as read:
            with self.assertRaisesRegex(handoff.HandoffError, "checkout not updated"):
                handoff.prepare(self.dest, self.branch, "record.md", sync=True, expected_commit=self.original)
            read.assert_not_called()
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), self.original)
        self.assertEqual((self.dest / "record.md").read_bytes(), before)
        self.assertEqual(self.git(self.dest, "status", "--porcelain"), "")

    def test_exact_local_pickup_never_silently_uses_another_revision(self):
        latest = self.advance_remote()
        with self.assertRaisesRegex(handoff.HandoffError, "Local revision differs"):
            handoff.pickup(self.dest, self.branch, "record.md", expected_commit=latest)
        result = handoff.pickup(self.dest, self.branch, "record.md", expected_commit=self.original)
        self.assertEqual(result["commit"], self.original)

    def test_revision_must_be_an_exact_commit_not_an_expression(self):
        for revision in ("HEAD", "main", self.original[:8], "--help", "a" * 41, True):
            with self.subTest(revision=revision), patch.object(handoff, "git") as git:
                with self.assertRaisesRegex(handoff.HandoffError, "full Git commit"):
                    handoff.pickup(self.dest, self.branch, "record.md", sync=True, expected_commit=revision)
                git.assert_not_called()

    def test_exact_revision_is_supported_by_the_cli(self):
        latest = self.advance_remote()
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), "prepare",
            "--branch", self.branch, "--record", "record.md", "--commit", latest, "--sync"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["commit"], latest)

    def test_replaced_fetch_head_cannot_change_the_checked_merge_target(self):
        latest = self.advance_remote()
        original = handoff.git
        def replace_fetch(root, *args):
            if args[0] == "merge-base":
                self.git(root, "fetch", "origin", self.original)
            return original(root, *args)
        with patch.object(handoff, "git", side_effect=replace_fetch):
            result = handoff.pickup(self.dest, self.branch, "record.md", sync=True, expected_commit=latest)
        self.assertEqual(result["commit"], latest)

    def test_edit_during_exact_record_read_does_not_return_verified_pickup(self):
        original = handoff.source_text
        def changed(path):
            content = original(path)
            path.write_text("Concurrent edit")
            return content
        with patch.object(handoff, "source_text", side_effect=changed):
            with self.assertRaisesRegex(handoff.HandoffError, "Project changed"):
                handoff.pickup(self.dest, self.branch, "record.md", expected_commit=self.original)

    def test_edit_during_plain_record_read_does_not_return_a_pickup(self):
        original = handoff.source_text
        def changed(path):
            content = original(path)
            path.write_text("Concurrent edit")
            return content
        with patch.object(handoff, "source_text", side_effect=changed):
            with self.assertRaisesRegex(handoff.HandoffError, "Project changed"):
                handoff.pickup(self.dest, self.branch, "record.md")

    def test_commit_during_plain_record_read_does_not_return_a_pickup(self):
        original = handoff.source_text
        calls = []
        def committed(path):
            content = original(path)
            if not calls:
                path.write_text("Newly committed state")
                self.commit(self.dest, "concurrent commit")
            calls.append(path)
            return content
        with patch.object(handoff, "source_text", side_effect=committed):
            with self.assertRaisesRegex(handoff.HandoffError, "Project changed"):
                handoff.pickup(self.dest, self.branch, "record.md")
        self.assertEqual(self.git(self.dest, "status", "--porcelain"), "")

    def test_edit_during_read_of_a_preserved_record_does_not_return_a_pickup(self):
        (self.dest / "local-record.md").write_text("Local only record")
        original = handoff.source_text
        calls = []
        def changed(path):
            content = original(path)
            if not calls:
                path.write_text("Concurrent edit")
            calls.append(path)
            return content
        for commit in (None, self.original):
            calls.clear()
            (self.dest / "local-record.md").write_text("Local only record")
            with self.subTest(expected_commit=commit):
                with patch.object(handoff, "source_text", side_effect=changed):
                    with self.assertRaisesRegex(handoff.HandoffError, "Project changed"):
                        handoff.pickup(self.dest, self.branch, "local-record.md",
                                       preserve=["local-record.md"], expected_commit=commit)
        (self.dest / "local-record.md").write_text("Local only record")
        result = handoff.pickup(self.dest, self.branch, "local-record.md", preserve=["local-record.md"])
        self.assertEqual(result["content"], "Local only record")

    def test_commit_during_the_second_record_read_does_not_return_a_pickup(self):
        original = handoff.source_text
        calls = []
        def second_read_commits(path):
            content = original(path)
            calls.append(path)
            if len(calls) == 2:
                (self.dest / "result.txt").write_text("committed during the second read")
                self.commit(self.dest, "concurrent commit on the second read")
            return content
        with patch.object(handoff, "source_text", side_effect=second_read_commits):
            with self.assertRaisesRegex(handoff.HandoffError, "Project changed"):
                handoff.pickup(self.dest, self.branch, "record.md")
        self.assertEqual(len(calls), 2)

    def test_ahead_pickup_does_not_reset_local_commit(self):
        (self.dest / "result.txt").write_text("destination local commit")
        ahead = self.commit(self.dest, "destination ahead")
        with self.assertRaisesRegex(handoff.HandoffError, "ahead or diverged"):
            handoff.pickup(self.dest, self.branch, "record.md", sync=True)
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), ahead)

    def test_diverged_pickup_does_not_merge_histories(self):
        self.advance_remote()
        (self.dest / "result.txt").write_text("destination divergence")
        diverged = self.commit(self.dest, "destination diverged")
        with self.assertRaisesRegex(handoff.HandoffError, "ahead or diverged"):
            handoff.pickup(self.dest, self.branch, "record.md", sync=True)
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), diverged)

    def test_path_traversal_absolute_directory_and_final_symlink_are_rejected(self):
        (self.source / "alias.md").symlink_to("record.md")
        for path in ("../outside", str(self.source / "record.md"), ".git/config", ".", "alias.md"):
            with self.subTest(path=path):
                with self.assertRaises((handoff.HandoffError, ValueError)):
                    handoff.relative_file(self.source, path)

    def test_escaping_parent_symlink_is_rejected(self):
        (self.source / "external").symlink_to(self.folder)
        (self.folder / "outside.md").write_text("outside content")
        with self.assertRaises(handoff.HandoffError):
            handoff.relative_file(self.source, "external/outside.md")

    def test_directory_symlink_into_git_metadata_cannot_be_loaded_as_record(self):
        (self.dest / "metadata").symlink_to(".git")
        self.commit(self.dest, "directory alias")
        with self.assertRaises(handoff.HandoffError):
            handoff.pickup(self.dest, self.branch, "metadata/config")

    def test_leading_whitespace_filename_cannot_hide_unassigned_work(self):
        (self.source / " stray.txt").write_text("original unassigned file")
        (self.source / "stray.txt").write_text("original assigned file")
        self.commit(self.source, "whitespace filenames")
        (self.source / " stray.txt").write_text("unassigned edit")
        (self.source / "stray.txt").write_text("assigned edit")
        with self.assertRaisesRegex(handoff.HandoffError, "Unassigned changes"):
            self.publish(files=["stray.txt"])

    def test_wrong_pickup_branch_preserves_current_branch_and_commit(self):
        with self.assertRaises(handoff.HandoffError):
            handoff.pickup(self.dest, "different-branch", "record.md", sync=True)
        self.assertEqual(self.git(self.dest, "symbolic-ref", "--short", "HEAD"), self.branch)
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), self.original)

    def test_untracked_destination_work_blocks_pickup(self):
        self.advance_remote()
        (self.dest / "untracked.txt").write_text("unassigned destination work")
        with self.assertRaisesRegex(handoff.HandoffError, "Local changes exist"):
            handoff.pickup(self.dest, self.branch, "record.md", sync=True)
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), self.original)
        self.assertEqual((self.dest / "untracked.txt").read_text(), "unassigned destination work")

    def test_missing_named_record_does_not_fall_back_to_project_context(self):
        (self.dest / "CONTEXT.md").write_text("Run the general project readiness check.\n")
        before = self.commit(self.dest, "legacy project context")
        with self.assertRaises(handoff.HandoffError):
            handoff.pickup(self.dest, self.branch, "missing-handoff.md")
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)
        self.assertEqual(self.git(self.dest, "status", "--porcelain"), "")

    def test_empty_named_record_is_not_a_successful_pickup(self):
        (self.dest / "record.md").write_text(" \n\t\n")
        before = self.commit(self.dest, "blank handoff")
        with self.assertRaisesRegex(handoff.HandoffError, "record is empty"):
            handoff.pickup(self.dest, self.branch, "record.md")
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)

    def test_measure_sizes_each_source_and_compares_to_the_target(self):
        (self.dest / "tasks.md").write_text("# Tasks\n## Now\n" + "x" * 30 + "\n## Backlog\nlong\n")
        result = handoff.measure(self.dest, "record.md", ["result.txt"], [("tasks.md", "## Now")])
        self.assertEqual(result["status"], "measured")
        self.assertEqual([s["file"] for s in result["sources"]], ["record.md", "result.txt", "tasks.md"])
        self.assertEqual(result["sources"][2]["bytes"], len("## Now\n" + "x" * 30 + "\n"))
        self.assertEqual(result["total_bytes"], sum(s["bytes"] for s in result["sources"]))
        self.assertEqual(result["approx_tokens"], -(-result["total_bytes"] // 4))
        self.assertTrue(result["within_target"])
        self.assertIn("not a tokenizer", result["method"])

    def test_measure_over_target_is_information_not_a_refusal(self):
        (self.dest / "big.md").write_text("y" * 4000 + "\n")
        result = handoff.measure(self.dest, "record.md", ["big.md"], target=500)
        self.assertEqual(result["status"], "measured")
        self.assertFalse(result["within_target"])
        self.assertEqual(result["target_tokens"], 500)

    def test_measured_arguments_replay_the_entire_single_heading_section(self):
        content = "## Now\nCurrent task.\n" + "Older detail must not vanish.\n" * 4000
        (self.dest / "tasks.md").write_text(content)
        before = self.commit(self.dest, "single heading with long tail")
        measured = handoff.measure(self.dest, "record.md", sections=[("tasks.md", "## Now")])
        self.assertFalse(measured["within_target"])
        self.assertEqual(measured["sources"][1]["bytes"], len(content.encode("utf-8")))
        self.assertTrue(measured["sources"][1]["reaches_eof"])
        self.assertNotIn("content", measured["sources"][1])
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest),
                                 "prepare", "--branch", self.branch, *measured["read_args"]],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        prepared = json.loads(result.stdout)
        self.assertEqual(prepared["sources"][1]["content"], content)
        self.assertEqual(measured["total_bytes"], sum(
            len(source["content"].encode("utf-8")) for source in prepared["sources"]))
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)
        self.assertEqual(self.git(self.dest, "status", "--porcelain"), "")

    def test_real_heading_boundary_narrows_both_measurement_and_pickup(self):
        current = "## Now\r\nCurrent café.\r\n### Permission\r\nDo not deploy.\r\n"
        content = current + "## Archive\r\n" + "Historical detail.\r\n" * 6000
        (self.dest / "task notes.md").write_bytes(content.encode("utf-8"))
        self.commit(self.dest, "bounded current work")
        measured = handoff.measure(self.dest, "./record.md", sections=[("task notes.md", "## Now  ")])
        self.assertEqual(measured["read_args"], ["--record", "record.md", "--section", "task notes.md", "## Now"])
        self.assertTrue(measured["within_target"])
        self.assertFalse(measured["sources"][1]["reaches_eof"])
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest),
                                 "prepare", "--branch", self.branch, *measured["read_args"]],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        sources = json.loads(result.stdout)["sources"]
        self.assertEqual(sources[1]["content"], current)
        self.assertEqual(measured["total_bytes"], sum(len(s["content"].encode("utf-8")) for s in sources))
        self.assertEqual((self.dest / "task notes.md").read_bytes(), content.encode("utf-8"))

    def test_measure_refuses_a_repeated_source_rather_than_counting_it_twice(self):
        with self.assertRaises(handoff.HandoffError):
            handoff.measure(self.dest, "record.md", ["result.txt", "result.txt"])

    def test_measure_refuses_normalized_file_and_heading_aliases(self):
        (self.dest / "tasks.md").write_text("## Now\nCurrent\n## Later\nLater\n")
        with self.assertRaises(handoff.HandoffError):
            handoff.measure(self.dest, "record.md", ["./record.md"])
        with self.assertRaises(handoff.HandoffError):
            handoff.measure(self.dest, "record.md", sections=[
                ("tasks.md", "## Now"), ("./tasks.md", "## Now  ")])
        result = handoff.measure(self.dest, "record.md", sections=[
            ("tasks.md", "## Now"), ("tasks.md", "## Later")])
        self.assertEqual(len(result["sources"]), 3)

    def test_measure_file_section_overlap_is_disclosed_not_refused(self):
        (self.dest / "tasks.md").write_text("## Now\nCurrent\n")
        result = handoff.measure(self.dest, "record.md", ["tasks.md"], [("tasks.md", "## Now")])
        self.assertIn("overlap", result["method"])
        self.assertEqual(result["total_bytes"], sum(s["bytes"] for s in result["sources"]))

    def test_measure_cli_reports_json_and_a_blocked_failure_exits_two(self):
        ok = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), "measure",
                             "--record", "record.md", "--file", "result.txt", "--target", "10"],
                            capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        packet = json.loads(ok.stdout)
        self.assertEqual(packet["status"], "measured")
        self.assertFalse(packet["within_target"])
        bad = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), "measure",
                              "--record", "record.md", "--file", "missing.md"],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(json.loads(bad.stderr)["status"], "blocked")

    def test_measure_reads_the_working_tree_and_refuses_an_empty_section(self):
        (self.dest / "tasks.md").write_text("## Now\n\n## Later\nbody\n")  # uncommitted on purpose
        with self.assertRaises(handoff.HandoffError):
            handoff.measure(self.dest, "record.md", [], [("tasks.md", "## Now")])
        with self.assertRaises(ValueError):
            handoff.measure(self.dest, "record.md", target=0)

    def test_prepare_preserves_raw_sources_and_nested_section_without_writes(self):
        content = "# Tasks\nintro\n## Now\nCurrent café.\n### Owed\nDo not deploy.\n\n## Later\nNot needed.\n"
        (self.dest / "tasks.md").write_text(content)
        before = self.commit(self.dest, "current tasks")
        result = handoff.prepare(self.dest, self.branch, "record.md", ["result.txt"],
                                 [("tasks.md", "## Now")])
        self.assertEqual(result["status"], "pickup_prepared")
        self.assertFalse(result["synchronized"])
        self.assertEqual(result["sources"][0]["content"], (self.dest / "record.md").read_text())
        self.assertEqual(result["sources"][1]["content"], "original result\n")
        self.assertEqual(result["sources"][2]["content"], "## Now\nCurrent café.\n### Owed\nDo not deploy.\n\n")
        self.assertEqual(result["commit"], before)
        self.assertEqual(self.git(self.dest, "status", "--porcelain"), "")
        self.assertEqual((self.dest / "tasks.md").read_text(), content)

    def test_prepare_cli_returns_source_labels(self):
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), "prepare",
                                 "--branch", self.branch, "--record", "record.md", "--file", "result.txt"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        packet = json.loads(result.stdout)
        self.assertEqual(packet["sources"][1]["file"], "result.txt")
        self.assertEqual(packet["sources"][1]["selection"], "complete file")

    def test_prepare_in_worktree_and_without_sync(self):
        worktree = self.folder / "worktree"
        self.git(self.dest, "worktree", "add", "-q", "-b", "worktree-test", str(worktree))
        self.assertTrue((worktree / ".git").is_file())
        result = handoff.prepare(handoff.root_for(worktree), "worktree-test", "record.md")
        self.assertEqual(result["commit"], self.original)
        self.assertFalse(result["synchronized"])

    def test_prepare_rejects_dirty_tree_wrong_branch_and_missing_extra_source(self):
        for branch, files in (("wrong", []), (self.branch, ["missing.md"]),
                              (self.branch, ["../outside.md"]), (self.branch, [".git/config"])):
            with self.subTest(branch=branch, files=files):
                with self.assertRaises((handoff.HandoffError, ValueError)):
                    handoff.prepare(self.dest, branch, "record.md", files)
        (self.dest / "result.txt").write_text("unsaved")
        with self.assertRaisesRegex(handoff.HandoffError, "Local changes"):
            handoff.prepare(self.dest, self.branch, "record.md")

    def shared_vault(self):
        """The destination as a repo shared by two projects: ours in mine/, another's in theirs/."""
        (self.source / "mine").mkdir()
        (self.source / "mine" / "rec.md").write_text("Our saved place.\n")
        (self.source / "theirs").mkdir()
        (self.source / "theirs" / "notes.md").write_text("Another project's notes.\n")
        self.publish(files=["mine/rec.md", "theirs/notes.md"], push=True)
        self.git(self.dest, "pull", "-q", "--ff-only")
        (self.dest / "theirs" / "work").mkdir()
        (self.dest / "theirs" / "work" / "draft.md").write_text("unsaved, someone else's\n")

    def test_another_projects_unsaved_folder_blocks_an_unscoped_prepare(self):
        self.shared_vault()  # the 2026-11-08 apple-music refusal, reproduced
        with self.assertRaisesRegex(handoff.HandoffError, "Local changes exist"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md")
        with self.assertRaises(handoff.HandoffError):  # --preserve takes files, never a folder
            handoff.prepare(self.dest, self.branch, "mine/rec.md", preserve=["theirs/work"])

    def test_scoped_prepare_ignores_unsaved_work_outside_its_folder(self):
        self.shared_vault()
        packet = handoff.prepare(self.dest, self.branch, "mine/rec.md", scope=["mine"])
        self.assertEqual(packet["status"], "pickup_prepared")
        self.assertEqual(packet["scope"], ["mine"])
        self.assertEqual(packet["sources"][0]["content"], "Our saved place.\n")
        self.assertEqual((self.dest / "theirs" / "work" / "draft.md").read_text(), "unsaved, someone else's\n")

    def test_scoped_prepare_still_refuses_unsaved_work_inside_its_folder(self):
        self.shared_vault()
        (self.dest / "mine" / "rec.md").write_text("edited, not saved\n")
        with self.assertRaisesRegex(handoff.HandoffError, "inside the scope"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", scope=["mine"])
        (self.dest / "mine" / "rec.md").write_text("Our saved place.\n")
        (self.dest / "mine" / "new.md").write_text("untracked in our folder\n")
        with self.assertRaisesRegex(handoff.HandoffError, "inside the scope"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", scope=["mine"])

    def test_scoped_prepare_refuses_a_source_outside_its_folder(self):
        self.shared_vault()
        with self.assertRaisesRegex(handoff.HandoffError, "outside the scope"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", files=["theirs/notes.md"], scope=["mine"])
        with self.assertRaisesRegex(handoff.HandoffError, "outside the scope"):
            handoff.pickup(self.dest, self.branch, "theirs/notes.md", scope=["mine"])
        with self.assertRaisesRegex(handoff.HandoffError, "outside the scope"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", files=["record.md"], scope=["mine"])

    def test_scope_must_be_an_existing_folder_inside_the_project(self):
        self.shared_vault()
        (self.dest / "link").symlink_to(self.dest / "mine")
        for value, message in (("mine/rec.md", "existing folder"), ("absent", "existing folder"),
                               ("../outside", "inside the project"), ("/tmp", "inside the project"),
                               (".git", "inside the project"), (".", "project root"),
                               ("link", "symlink")):
            with self.subTest(value=value):
                with self.assertRaisesRegex(handoff.HandoffError, message):
                    handoff.prepare(self.dest, self.branch, "mine/rec.md", scope=[value])
        with self.assertRaisesRegex(handoff.HandoffError, "once"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", scope=["mine", "mine/"])

    def test_scoped_sync_fast_forwards_but_never_overwrites_unsaved_work_outside(self):
        self.shared_vault()
        (self.source / "mine" / "rec.md").write_text("Our next saved place.\n")
        latest = self.publish(files=["mine/rec.md"], push=True)["commit"]
        packet = handoff.prepare(self.dest, self.branch, "mine/rec.md", sync=True, scope=["mine"])
        self.assertEqual(packet["commit"], latest)
        self.assertEqual(packet["sources"][0]["content"], "Our next saved place.\n")
        before = self.git(self.dest, "rev-parse", "HEAD")
        (self.source / "theirs" / "work").mkdir()
        (self.source / "theirs" / "work" / "draft.md").write_text("their saved copy\n")
        self.publish(files=["theirs/work/draft.md"], push=True)
        with self.assertRaises(handoff.HandoffError):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", sync=True, scope=["mine"])
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)
        self.assertEqual((self.dest / "theirs" / "work" / "draft.md").read_text(), "unsaved, someone else's\n")

    def test_measure_carries_the_scope_into_read_args_for_prepare(self):
        self.shared_vault()
        measured = handoff.measure(self.dest, "mine/rec.md", scope=["mine"])
        self.assertEqual(measured["read_args"], ["--record", "mine/rec.md", "--scope", "mine"])
        with self.assertRaisesRegex(handoff.HandoffError, "outside the scope"):
            handoff.measure(self.dest, "mine/rec.md", files=["theirs/notes.md"], scope=["mine"])
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), "prepare",
                                 "--branch", self.branch, *measured["read_args"]], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_staged_changes_block_even_on_a_preserved_path(self):
        self.shared_vault()
        self.git(self.dest, "rm", "-q", "--cached", "mine/rec.md")  # staged deletion; the file stays on disk
        for scope in ((), ("mine",)):
            with self.subTest(scope=scope):
                with self.assertRaisesRegex(handoff.HandoffError, "Local changes"):
                    handoff.pickup(self.dest, self.branch, "mine/rec.md", preserve=["mine/rec.md"], scope=scope)

    def test_scope_spelled_in_another_case_is_refused(self):
        self.shared_vault()
        if not (self.dest / "MINE").is_dir():
            self.skipTest("case-sensitive filesystem: a differently cased folder does not exist here")
        with self.assertRaisesRegex(handoff.HandoffError, "exactly as the folder is named"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", scope=["MINE"])

    def test_scoped_sync_never_overwrites_an_ignored_file_outside(self):
        self.shared_vault()
        (self.dest / ".git" / "info" / "exclude").write_text("theirs/local.cfg\n")
        (self.dest / "theirs" / "local.cfg").write_text("ignored, local only\n")
        (self.dest / "theirs" / "work" / "draft.md").unlink()
        before = self.git(self.dest, "rev-parse", "HEAD")
        (self.source / "theirs" / "local.cfg").write_text("their tracked copy\n")
        self.publish(files=["theirs/local.cfg"], push=True)
        with self.assertRaises(handoff.HandoffError):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", sync=True, scope=["mine"])
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)
        self.assertEqual((self.dest / "theirs" / "local.cfg").read_text(), "ignored, local only\n")

    def test_scoped_notes_pickup_trusts_only_a_saved_vault_config(self):
        self.shared_vault()
        self.notes()  # commits a tracked kivna/vault.json in dest
        (self.dest / "mine" / "rec.md").write_text("Our saved place.\n")
        packet = handoff.prepare(self.dest, self.branch, "mine/rec.md", files=["notes:plan.md"], scope=["mine"])
        self.assertEqual(packet["status"], "pickup_prepared")
        config = self.dest / "kivna" / "vault.json"
        saved = config.read_text()
        config.write_text(saved.replace("proj", "elsewhere"))
        with self.assertRaisesRegex(handoff.HandoffError, "must be saved, unchanged"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", files=["notes:plan.md"], scope=["mine"])
        config.write_text(saved)
        self.git(self.dest, "rm", "-q", "--cached", "kivna/vault.json")  # untracked, then "preserved"
        with self.assertRaisesRegex(handoff.HandoffError, "must be saved, unchanged"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", files=["notes:plan.md"], scope=["mine"],
                            preserve=["kivna/vault.json"])
        with self.assertRaisesRegex(handoff.HandoffError, "must be saved, unchanged") as refused:
            handoff.prepare(self.dest, self.branch, "mine/rec.md", files=["notes:plan.md"],
                            preserve=["kivna/vault.json"])  # and with no scope
        self.assertNotIn("scope", str(refused.exception))

    def test_scoped_config_refusal_comes_before_any_fast_forward(self):
        self.shared_vault()
        self.notes()
        self.git(self.dest, "push", "-q", "origin", self.branch)
        self.git(self.source, "pull", "-q", "--ff-only")
        (self.source / "mine" / "rec.md").write_text("Our next saved place.\n")
        self.publish(files=["mine/rec.md"], push=True)
        (self.dest / "kivna" / "vault.json").write_text('{"vault": "/elsewhere", "folder": "x", "work_notes": "vault"}')
        before = self.git(self.dest, "rev-parse", "HEAD")
        with self.assertRaisesRegex(handoff.HandoffError, "must be saved, unchanged"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", files=["notes:plan.md"], sync=True,
                            scope=["mine"])
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)

    def test_scoped_pickup_refuses_a_deleted_config_before_any_fast_forward(self):
        self.shared_vault()
        self.notes()
        self.git(self.dest, "push", "-q", "origin", self.branch)
        self.git(self.source, "pull", "-q", "--ff-only")
        (self.source / "mine" / "rec.md").write_text("Our next saved place.\n")
        self.publish(files=["mine/rec.md"], push=True)
        (self.dest / "kivna" / "vault.json").unlink()
        before = self.git(self.dest, "rev-parse", "HEAD")
        with self.assertRaisesRegex(handoff.HandoffError, "deleted here"):
            handoff.prepare(self.dest, self.branch, "mine/rec.md", files=["notes:plan.md"], sync=True,
                            scope=["mine"])
        self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)

    def test_scoped_source_paths_are_validated_whole_before_any_fast_forward(self):
        self.shared_vault()
        (self.dest / "mine" / "link").symlink_to(self.dest / "theirs")
        (self.source / "mine" / "rec.md").write_text("Our next saved place.\n")
        self.publish(files=["mine/rec.md"], push=True)
        before = self.git(self.dest, "rev-parse", "HEAD")
        for value in ("mine/../theirs/notes.md", "mine/link/notes.md"):
            with self.subTest(value=value):
                with self.assertRaises(handoff.HandoffError):
                    handoff.prepare(self.dest, self.branch, "mine/rec.md", files=[value], sync=True,
                                    scope=["mine"])
                self.assertEqual(self.git(self.dest, "rev-parse", "HEAD"), before)

    def test_notes_sync_never_overwrites_an_ignored_file_in_the_vault(self):
        vault = self.notes()
        self.git(self.dest, "push", "-q", "origin", self.branch)
        (vault / ".git" / "info" / "exclude").write_text("other/local.cfg\n")
        (vault / "other").mkdir()
        (vault / "other" / "local.cfg").write_text("ignored, local only\n")
        clone = self.folder / "vault-clone"
        self.git(self.folder, "clone", "-q", "--branch", "main", str(self.notes_remote), str(clone))
        self.configure(clone)
        (clone / "other").mkdir()
        (clone / "other" / "local.cfg").write_text("their tracked copy\n")
        self.commit(clone, "tracked at the ignored path")
        self.git(clone, "push", "-q", "origin", "main")
        with self.assertRaises(handoff.HandoffError):
            handoff.pickup(self.dest, self.branch, "notes:plan.md", sync=True)
        self.assertEqual((vault / "other" / "local.cfg").read_text(), "ignored, local only\n")

    def test_measure_refuses_outside_sources_before_reading_them(self):
        self.shared_vault()
        with patch.object(handoff, "tracked_source", side_effect=AssertionError("read before refusal")), \
                patch.object(handoff, "notes_location", side_effect=AssertionError("config read before refusal")):
            with self.assertRaisesRegex(handoff.HandoffError, "outside the scope"):
                handoff.measure(self.dest, "mine/rec.md", files=["theirs/notes.md", "notes:plan.md"],
                                scope=["mine"])

    def test_scope_is_supported_by_the_cli(self):
        self.shared_vault()
        for command in (["prepare", "--branch", self.branch, "--record", "mine/rec.md", "--scope", "mine"],
                        ["pickup", "--branch", self.branch, "--record", "mine/rec.md", "--scope", "mine"]):
            with self.subTest(command=command[0]):
                result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), *command],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(json.loads(result.stdout)["scope"], ["mine"])

    def test_prepare_reads_utf8_bytes_and_preserves_crlf_through_pipeline(self):
        content = "# Tasks\r\n## Now\r\nCafé 東京.\r\n### Owed\r\nKeep this.\r\n## Later\r\nStop.\r\n"
        (self.dest / "tasks.md").write_bytes(content.encode("utf-8"))
        self.commit(self.dest, "UTF-8 CRLF memory")
        result = handoff.prepare(self.dest, self.branch, "tasks.md", sections=[("tasks.md", "## Now")])
        self.assertEqual(result["sources"][0]["content"], content)
        self.assertEqual(result["sources"][1]["content"],
                         "## Now\r\nCafé 東京.\r\n### Owed\r\nKeep this.\r\n")

    def test_prepare_rejects_non_utf8_instead_of_replacing_characters(self):
        (self.dest / "record.md").write_bytes(b"invalid \xff memory")
        self.commit(self.dest, "invalid text encoding")
        with self.assertRaises(UnicodeDecodeError):
            handoff.prepare(self.dest, self.branch, "record.md")

    def test_prepare_rejects_ignored_sources_even_with_clean_tree(self):
        (self.dest / ".gitignore").write_text("ignored.md\n")
        self.commit(self.dest, "ignore local memory")
        (self.dest / "ignored.md").write_text("## Now\nNot saved.\n")
        self.assertEqual(self.git(self.dest, "status", "--porcelain"), "")
        for record, files, sections in (("ignored.md", [], []),
                                        ("record.md", ["ignored.md"], []),
                                        ("record.md", [], [("ignored.md", "## Now")])):
            with self.subTest(record=record, files=files, sections=sections):
                with self.assertRaises(handoff.HandoffError):
                    handoff.prepare(self.dest, self.branch, record, files, sections)

    def test_prepare_rejects_changes_during_source_read(self):
        (self.dest / "tasks.md").write_text("## Now\nOriginal\n")
        self.commit(self.dest, "task section")
        original_section = handoff.named_section

        def change_during_read(content, heading):
            (self.dest / "record.md").write_text("Concurrent edit")
            return original_section(content, heading)

        with patch.object(handoff, "named_section", side_effect=change_during_read):
            with self.assertRaisesRegex(handoff.HandoffError, "Project changed"):
                handoff.prepare(self.dest, self.branch, "record.md", sections=[("tasks.md", "## Now")])
        self.assertEqual((self.dest / "record.md").read_text(), "Concurrent edit")

    def test_prepare_tracked_check_uses_literal_filename(self):
        (self.dest / "oddx.md").write_text("Tracked")
        self.commit(self.dest, "tracked near-match")
        (self.dest / ".gitignore").write_text("odd?.md\n")
        self.commit(self.dest, "ignore wildcard names")
        (self.dest / "odd?.md").write_text("Not saved")
        self.assertEqual(self.git(self.dest, "status", "--porcelain"), "")
        with self.assertRaises(handoff.HandoffError):
            handoff.prepare(self.dest, self.branch, "record.md", files=["odd?.md"])
        self.git(self.dest, "add", "-f", "--", ":(literal)odd?.md")
        self.commit(self.dest, "explicitly save literal question-mark file")
        result = handoff.prepare(self.dest, self.branch, "record.md", files=["odd?.md"])
        self.assertEqual(result["sources"][1]["content"], "Not saved")

    def test_prepare_rejects_new_commit_during_read_even_when_tree_is_clean(self):
        (self.dest / "tasks.md").write_text("## Now\nOriginal\n")
        self.commit(self.dest, "task section")
        original_section = handoff.named_section

        def commit_during_read(content, heading):
            (self.dest / "record.md").write_text("Newly committed state")
            self.commit(self.dest, "concurrent commit")
            return original_section(content, heading)

        with patch.object(handoff, "named_section", side_effect=commit_during_read):
            with self.assertRaisesRegex(handoff.HandoffError, "Project changed"):
                handoff.prepare(self.dest, self.branch, "record.md", sections=[("tasks.md", "## Now")])
        self.assertEqual(self.git(self.dest, "status", "--porcelain"), "")


    def boundary_cli(self, *extra):
        result = subprocess.run([sys.executable, str(SCRIPT), "--project", str(self.source), "boundary", *extra],
                                capture_output=True, text=True)
        return result.returncode, json.loads(result.stdout) if result.stdout else result.stderr

    def test_boundary_passes_when_pushed_and_clean(self):
        code, result = self.boundary_cli()
        self.assertEqual(code, 0, result)
        self.assertEqual(result["status"], "boundary_ok")
        self.assertTrue(result["fetched"])
        self.assertIn(f"origin/{self.branch}", result["remote_refs_containing_head"])
        self.assertEqual(result["failures"], [])

    def test_boundary_refuses_a_commit_held_only_by_a_deleted_remote_branch(self):
        self.git(self.source, "switch", "-q", "-c", "side")
        (self.source / "result.txt").write_text("side work\n")
        self.commit(self.source, "side")
        self.git(self.source, "push", "-q", "origin", "side")
        self.git(self.folder, "--git-dir", str(self.remote), "branch", "-q", "-D", "side")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1, result)
        self.assertEqual(result["remote_refs_containing_head"], [])

    def test_boundary_refuses_an_unpushed_commit_on_a_clean_tree(self):
        (self.source / "result.txt").write_text("local only\n")
        self.commit(self.source, "unpushed")
        self.assertEqual(self.git(self.source, "status", "--porcelain"), "")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1)
        self.assertEqual(result["remote_refs_containing_head"], [])
        self.assertTrue(any("No branch on a configured remote" in item for item in result["failures"]))

    def test_boundary_refuses_a_dirty_tree_and_staged_work(self):
        for change in ("tracked", "untracked", "staged"):
            with self.subTest(change=change):
                target = self.source / ("new.txt" if change == "untracked" else "result.txt")
                target.write_text(change + "\n")
                if change == "staged":
                    self.git(self.source, "add", "result.txt")
                code, result = self.boundary_cli()
                self.assertEqual(code, 1)
                self.assertEqual(result["unsaved_paths"], [target.name])
                self.assertTrue(any("not clean" in item for item in result["failures"]))
                self.git(self.source, "reset", "-q", "--hard")
                self.git(self.source, "clean", "-qfd")

    def test_boundary_refuses_when_the_fetch_fails_even_if_cached_refs_contain_head(self):
        self.git(self.source, "remote", "set-url", "origin", str(self.folder / "missing.git"))
        code, result = self.boundary_cli()
        self.assertEqual(code, 1)
        self.assertFalse(result["fetched"])
        self.assertIn(f"origin/{self.branch}", result["remote_refs_containing_head"])
        self.assertTrue(any("fetch failed" in item for item in result["failures"]))

    def test_boundary_with_no_remote_is_a_local_only_save(self):
        # First-user walkthrough 2026-11-13, finding 1: a project with no remote
        # was told "Boundary check failed" and to keep the session open forever.
        self.git(self.source, "remote", "remove", "origin")
        (self.source / "result.txt").write_text("local only\n")
        self.commit(self.source, "unpushed, and there is nowhere to push")
        code, result = self.boundary_cli()
        self.assertEqual(code, 0, result)
        self.assertEqual(result["status"], "boundary_local_only")
        self.assertTrue(result["local_only"])
        self.assertFalse(result["fetched"])
        self.assertEqual(result["failures"], [])
        self.assertIn("no Git remote is configured for the project", result["note"])
        self.assertEqual(result["verdicts"], {"project": "local_only"})
        self.assertNotIn("push", json.dumps(result).replace("pushed", ""))

    def test_boundary_with_no_remote_still_refuses_unsaved_work(self):
        self.git(self.source, "remote", "remove", "origin")
        (self.source / "new.txt").write_text("not saved\n")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "boundary_refused")
        self.assertTrue(result["local_only"])
        self.assertEqual(len(result["failures"]), 1)
        self.assertIn("not clean", result["failures"][0])

    def test_boundary_refuses_when_a_remote_appears_during_the_check(self):
        # Review round 1, item 9: the local-only verdict rests on the remote list
        # read first; a remote added mid-check must not leave it standing.
        self.git(self.source, "remote", "remove", "origin")
        original = handoff.local_changes

        def add_remote(root, *scope):
            if not self.git(self.source, "remote"):
                self.git(self.source, "remote", "add", "origin", str(self.remote))
            return original(root, *scope)

        with patch.object(handoff, "local_changes", side_effect=add_remote):
            result = handoff.boundary(handoff.root_for(self.source))
        self.assertEqual(result["status"], "boundary_refused")
        self.assertTrue(any("remotes or their settings (URLs, fetch refspecs) changed during the check" in item for item in result["failures"]))

    def test_boundary_with_a_remote_and_an_unpushed_commit_is_unchanged(self):
        (self.source / "result.txt").write_text("local only\n")
        self.commit(self.source, "unpushed")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "boundary_refused")
        self.assertFalse(result["local_only"])
        self.assertTrue(any("No branch on a configured remote" in item for item in result["failures"]))

    def test_boundary_with_a_remote_that_cannot_be_fetched_is_unchanged(self):
        self.git(self.source, "remote", "set-url", "origin", str(self.folder / "missing.git"))
        (self.source / "result.txt").write_text("local only\n")
        self.commit(self.source, "unpushed")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1)
        self.assertFalse(result["local_only"])
        self.assertTrue(any("fetch failed" in item for item in result["failures"]))

    def test_boundary_leaves_preserved_paths_out_and_counts_stashes_without_refusing(self):
        (self.source / "result.txt").write_text("stashed\n")
        self.git(self.source, "stash", "-q")
        (self.source / "scratch.patch").write_text("kept locally\n")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1, "an unacknowledged local file is unsaved work")
        code, result = self.boundary_cli("--preserve", "scratch.patch")
        self.assertEqual(code, 0, result)
        self.assertEqual(result["stashes"], 1)
        self.assertEqual(result["preserved_local_only"], ["scratch.patch"])
        self.assertEqual((self.source / "scratch.patch").read_text(), "kept locally\n")


    def notes(self, root=None, set_key=True, create=True):
        """A vault notes repo with its own bare remote, and the project's vault.json naming it."""
        root = root or self.dest
        vault = self.folder / "vault"
        self.notes_remote = self.folder / "notes.git"
        if create:
            self.git(self.folder, "init", "--bare", "-q", str(self.notes_remote))
            self.git(self.folder, "init", "-q", "-b", "main", str(vault))
            self.configure(vault)
            work = vault / "proj" / "work"
            work.mkdir(parents=True)
            (work / "plan.md").write_text("# Plan\n## Now\nShip the private notes.\n## Later\nArchive only.\n")
            self.commit(vault, "notes")
            self.git(vault, "remote", "add", "origin", str(self.notes_remote))
            self.git(vault, "push", "-q", "-u", "origin", "main")
        settings = {"vault": str(vault), "folder": "proj", "name": "Proj"}
        if set_key:
            settings["work_notes"] = "vault"
        (root / "kivna").mkdir(exist_ok=True)
        (root / "kivna" / "vault.json").write_text(json.dumps(settings))
        self.commit(root, "vault settings")
        return vault

    def test_notes_root_resolves_when_set_and_is_absent_otherwise(self):
        self.assertIsNone(handoff.notes_location(self.dest))
        vault = self.notes(set_key=False)
        self.assertIsNone(handoff.notes_location(self.dest))
        self.notes(create=False)
        notes_root, notes_repo = handoff.notes_location(self.dest)
        self.assertEqual(notes_root, (vault / "proj" / "work").resolve())
        self.assertEqual(notes_repo, vault.resolve())

    def test_notes_root_missing_or_outside_git_is_an_error_naming_the_path(self):
        vault = self.folder / "vault"
        self.notes(create=False)
        with self.assertRaisesRegex(handoff.HandoffError, "does not exist: .*proj/work"):
            handoff.notes_location(self.dest)
        (vault / "proj" / "work").mkdir(parents=True)
        with self.assertRaisesRegex(handoff.HandoffError, "not in a Git repo: .*proj/work"):
            handoff.notes_location(self.dest)
        with self.assertRaisesRegex(handoff.HandoffError, "Notes root"):
            handoff.measure(self.dest, "record.md", ["notes:plan.md"])

    def test_notes_entries_are_measured_and_prepared_from_the_notes_root(self):
        self.notes()
        measured = handoff.measure(self.dest, "record.md", ["notes:plan.md"], [("notes:plan.md", "## Now")])
        self.assertEqual([s["file"] for s in measured["sources"]], ["record.md", "notes:plan.md", "notes:plan.md"])
        self.assertEqual(measured["read_args"], ["--record", "record.md", "--file", "notes:plan.md",
                                                 "--section", "notes:plan.md", "## Now"])
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest),
                                 "prepare", "--branch", self.branch, *measured["read_args"]],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        sources = json.loads(result.stdout)["sources"]
        self.assertEqual(sources[2]["content"], "## Now\nShip the private notes.\n")
        self.assertEqual(measured["total_bytes"], sum(len(s["content"].encode("utf-8")) for s in sources))

    def test_notes_entries_refused_without_a_notes_root(self):
        for call in (lambda: handoff.measure(self.dest, "record.md", ["notes:plan.md"]),
                     lambda: handoff.prepare(self.dest, self.branch, "record.md", ["notes:plan.md"]),
                     lambda: handoff.pickup(self.dest, self.branch, "notes:plan.md")):
            with self.assertRaisesRegex(handoff.HandoffError, "needs a notes root"):
                call()
        self.notes()
        with self.assertRaises(handoff.HandoffError):
            handoff.measure(self.dest, "record.md", ["notes:../../outside.md"])

    def test_the_sketchbook_record_can_live_in_the_notes_root(self):
        self.notes()
        measured = handoff.measure(self.dest, "notes:plan.md", ["record.md"])
        self.assertEqual(measured["read_args"], ["--record", "notes:plan.md", "--file", "record.md"])
        loaded = handoff.pickup(self.dest, self.branch, "notes:plan.md")
        self.assertIn("Ship the private notes", loaded["content"])
        self.assertEqual(loaded["commit"], self.git(self.dest, "rev-parse", "HEAD"))
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest),
                                 "prepare", "--branch", self.branch, *measured["read_args"]],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        sources = json.loads(result.stdout)["sources"]
        self.assertEqual([s["file"] for s in sources], ["notes:plan.md", "record.md"])
        self.assertEqual(measured["total_bytes"], sum(len(s["content"].encode("utf-8")) for s in sources))

    def test_untracked_notes_file_is_measured_with_a_warning_but_refused_at_pickup(self):
        vault = self.notes()
        work = vault / "proj" / "work"
        (work / "draft.md").write_text("never saved\n")
        measured = handoff.measure(self.dest, "notes:draft.md", ["notes:plan.md"])
        self.assertEqual([s["tracked"] for s in measured["sources"]], [False, True])
        self.assertEqual(len(measured["warnings"]), 1)
        self.assertIn("prepare refuses it until saved", measured["warnings"][0])
        self.assertIn("and so does pickup", measured["warnings"][0])
        # At pickup an unsaved sketchbook is refused, before any of it is read.
        with self.assertRaisesRegex(handoff.HandoffError, "Unsaved changes inside the notes root"):
            handoff.prepare(self.dest, self.branch, "record.md", ["notes:draft.md"])
        with self.assertRaisesRegex(handoff.HandoffError, "Unsaved changes inside the notes root"):
            handoff.pickup(self.dest, self.branch, "notes:draft.md")
        with self.assertRaisesRegex(handoff.HandoffError, "Not tracked in the notes repo"):
            handoff.tracked_source(self.dest, handoff.notes_location(self.dest), "notes:draft.md", None)

    def test_measure_reports_an_untracked_project_file_that_prepare_refuses(self):
        (self.dest / "loose.md").write_text("## Now\nnot saved\n")
        for files, sections in ((["loose.md"], []), ([], [("loose.md", "## Now")])):
            with self.subTest(files=files, sections=sections):
                measured = handoff.measure(self.dest, "record.md", files, sections)
                self.assertFalse(measured["sources"][1]["tracked"])
                self.assertEqual(measured["warnings"], [
                    "loose.md: Not tracked in the project; prepare refuses it until saved, and pickup reads it only as a record named with --preserve"])
                self.assertEqual(measured["status"], "measured")
        self.git(self.dest, "add", "loose.md")
        self.git(self.dest, "commit", "-q", "-m", "tracked now")
        (self.dest / "later.md").write_text("new\n")
        with self.assertRaises(handoff.HandoffError):
            handoff.prepare(self.dest, self.branch, "record.md", ["later.md"])

    def test_notes_pickup_refuses_dirty_notes_and_a_missing_saved_notes_commit(self):
        vault = self.notes()
        self.git(self.dest, "push", "-q", "origin", self.branch)
        work = vault / "proj" / "work"
        (work / "plan.md").write_text("uncommitted vault edit\n")
        with self.assertRaisesRegex(handoff.HandoffError, "Unsaved changes inside the notes root"):
            handoff.pickup(self.dest, self.branch, "notes:plan.md")
        self.git(vault, "checkout", "-q", "--", "proj/work/plan.md")
        (vault / "another-project").mkdir()
        (vault / "another-project" / "x.md").write_text("elsewhere in the vault\n")
        saved = self.git(vault, "rev-parse", "HEAD")
        self.assertEqual(handoff.pickup(self.dest, self.branch, "notes:plan.md", notes_commit=saved)["notes_commit"],
                         saved)
        # Another machine saves newer notes; this one is behind.
        other = self.folder / "vault-other"
        self.git(self.folder, "clone", "-q", "--branch", "main", str(self.notes_remote), str(other))
        self.configure(other)
        (other / "proj" / "work" / "plan.md").write_text("# Plan\n## Now\nNewer sketch.\n")
        newer = self.commit(other, "newer notes")
        self.git(other, "push", "-q", "origin", "main")
        with self.assertRaisesRegex(handoff.HandoffError, "does not contain the saved notes commit"):
            handoff.pickup(self.dest, self.branch, "notes:plan.md", notes_commit=newer)
        self.assertEqual(self.git(vault, "rev-parse", "HEAD"), saved, "no fetch or move without sync")
        loaded = handoff.pickup(self.dest, self.branch, "notes:plan.md", sync=True, notes_commit=newer)
        self.assertEqual((loaded["notes_commit"], loaded["content"]), (newer, "# Plan\n## Now\nNewer sketch.\n"))
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), "prepare",
                                 "--branch", self.branch, "--record", "record.md",
                                 "--section", "notes:plan.md", "## Now", "--notes-commit", newer],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["notes_commit"], newer)

    def test_a_notes_tree_read_that_fails_refuses_the_pickup(self):
        # Final review r3: two failed reads of the notes tree must not compare
        # equal and pass a pickup unproven; only a confirmed absence is None.
        vault = self.notes()
        self.git(self.dest, "push", "-q", "origin", self.branch)
        saved = self.git(vault, "rev-parse", "HEAD")
        original = subprocess.run

        def broken_tree_reads(args, *rest, **kwargs):
            if "ls-tree" in args or any(str(arg).endswith(":proj/work") for arg in args):
                return subprocess.CompletedProcess(args, 128, "", "fatal: bad object\n")
            return original(args, *rest, **kwargs)

        with patch.object(handoff.subprocess, "run", side_effect=broken_tree_reads):
            with self.assertRaises(handoff.HandoffError):
                handoff.pickup(self.dest, self.branch, "notes:plan.md", notes_commit=saved)
            with self.assertRaises(handoff.HandoffError):
                handoff.prepare(self.dest, self.branch, "record.md", sections=[("notes:plan.md", "## Now")],
                                notes_commit=saved)
        location = handoff.notes_location(self.dest)
        self.assertEqual(handoff.notes_tree(location, saved), handoff.notes_tree(location))
        self.assertIsNotNone(handoff.notes_tree(location, saved))
        with self.assertRaises(handoff.HandoffError):
            handoff.notes_tree(location, "0" * 40)

    def test_a_notes_root_missing_at_a_revision_is_confirmed_absent(self):
        vault = self.notes()
        first = self.git(vault, "rev-list", "--max-parents=0", "HEAD")
        location = handoff.notes_location(self.dest)
        self.assertIsNotNone(handoff.notes_tree(location, first))
        self.git(vault, "checkout", "-q", "--orphan", "bare-history")
        self.git(vault, "rm", "-rq", "--cached", ".")
        self.git(vault, "commit", "-q", "--allow-empty", "-m", "nothing committed here")
        self.assertIsNone(handoff.notes_tree(location, "HEAD"))

    def test_saved_notes_commit_pins_the_notes_root_not_the_whole_vault(self):
        vault = self.notes()
        self.git(self.dest, "push", "-q", "origin", self.branch)
        saved = self.git(vault, "rev-parse", "HEAD")
        other = self.folder / "vault-other"
        self.git(self.folder, "clone", "-q", "--branch", "main", str(self.notes_remote), str(other))
        self.configure(other)
        (other / "another-project").mkdir()
        (other / "another-project" / "note.md").write_text("elsewhere in the vault\n")
        elsewhere = self.commit(other, "another project's note")
        self.git(other, "push", "-q", "origin", "main")
        loaded = handoff.pickup(self.dest, self.branch, "notes:plan.md", sync=True, notes_commit=saved)
        self.assertEqual(loaded["notes_commit"], elsewhere)
        (other / "proj" / "work" / "plan.md").write_text("# Plan\n## Now\nChanged after that Out.\n")
        changed = self.commit(other, "later sketchbook change")
        self.git(other, "push", "-q", "origin", "main")
        with self.assertRaisesRegex(handoff.HandoffError,
                                    f"notes changed after this Out \\(recorded {saved}, now {changed}\\)"):
            handoff.pickup(self.dest, self.branch, "notes:plan.md", sync=True, notes_commit=saved)
        self.assertEqual(self.git(vault, "rev-parse", "HEAD"), elsewhere)  # fetched and refused, never merged
        handoff.pickup(self.dest, self.branch, "notes:plan.md", sync=True, notes_commit=changed)
        with self.assertRaisesRegex(handoff.HandoffError, "notes changed after this Out"):
            handoff.prepare(self.dest, self.branch, "record.md", sections=[("notes:plan.md", "## Now")],
                            notes_commit=saved)
        self.assertEqual(handoff.pickup(self.dest, self.branch, "notes:plan.md", notes_commit=changed)["content"],
                         "# Plan\n## Now\nChanged after that Out.\n")

    def test_notes_pickup_sync_refuses_local_notes_ahead_of_the_remote(self):
        vault = self.notes()
        self.git(self.dest, "push", "-q", "origin", self.branch)
        (vault / "proj" / "work" / "plan.md").write_text("# Plan\n## Now\nlocal only\n")
        self.commit(vault, "unpushed notes")
        before = self.git(vault, "rev-parse", "HEAD")
        with self.assertRaisesRegex(handoff.HandoffError, "ahead of or diverged"):
            handoff.pickup(self.dest, self.branch, "notes:plan.md", sync=True)
        self.assertEqual(self.git(vault, "rev-parse", "HEAD"), before)
        with self.assertRaisesRegex(handoff.HandoffError, "full Git commit ID"):
            handoff.pickup(self.dest, self.branch, "notes:plan.md", notes_commit="main")

    def test_notes_root_hardening_refuses_unsafe_folders_symlinks_and_the_project_repo(self):
        vault = self.notes()
        config = self.dest / "kivna" / "vault.json"
        settings = json.loads(config.read_text())
        for folder in ("/abs", "../proj", "proj/../proj", "", ".git"):
            with self.subTest(folder=folder):
                config.write_text(json.dumps({**settings, "folder": folder}))
                with self.assertRaises(handoff.HandoffError):
                    handoff.notes_location(self.dest)
        (vault / "real").mkdir()
        (vault / "real" / "work").mkdir()
        (vault / "linked").symlink_to(vault / "real")
        (vault / "plain").mkdir()
        (vault / "plain" / "work").symlink_to(vault / "real" / "work")
        for folder in ("linked", "plain"):
            with self.subTest(folder=folder):
                config.write_text(json.dumps({**settings, "folder": folder}))
                with self.assertRaisesRegex(handoff.HandoffError, "symlink"):
                    handoff.notes_location(self.dest)
        (self.dest / "inside" / "work").mkdir(parents=True)
        config.write_text(json.dumps({**settings, "vault": str(self.dest), "folder": "inside"}))
        with self.assertRaisesRegex(handoff.HandoffError, "project's own repo"):
            handoff.notes_location(self.dest)
        config.write_text(json.dumps(settings))
        self.assertIsNotNone(handoff.notes_location(self.dest))

    PUBLIC = "https://github.com/Example/Project.git"

    def point_at(self, folder):
        """Name `folder` as the project's private notes; its notes folder exists."""
        (folder / "proj" / "work").mkdir(parents=True, exist_ok=True)
        (self.dest / "kivna").mkdir(exist_ok=True)
        (self.dest / "kivna" / "vault.json").write_text(
            json.dumps({"vault": str(folder), "folder": "proj", "work_notes": "vault"}))

    def assertNotesRefused(self, pattern="another copy of this project"):
        with self.assertRaisesRegex(handoff.HandoffError, pattern) as caught:
            handoff.notes_location(self.dest)
        return str(caught.exception)

    def test_a_linked_worktree_of_the_project_is_refused_as_the_notes_folder(self):
        self.git(self.dest, "remote", "remove", "origin")  # the shared Git folder alone decides
        tree = self.folder / "tree"
        self.git(self.dest, "worktree", "add", "-q", "-b", "notes", str(tree))
        self.point_at(tree)
        self.assertNotesRefused()
        # The same when the project is the linked worktree and the notes folder is its main checkout.
        self.dest, main = tree, self.dest
        self.point_at(main)
        self.assertNotesRefused()

    def test_a_clone_with_the_projects_remote_in_any_spelling_is_refused(self):
        self.git(self.dest, "remote", "set-url", "origin", self.PUBLIC)
        clone = self.folder / "clone"
        self.git(self.folder, "clone", "-q", str(self.remote), str(clone))
        self.point_at(clone)
        for address in ("https://github.com/example/project", "git@github.com:Example/Project.git",
                        "ssh://git@github.com:22/example/project.git/", "ssh://git@ssh.github.com:443/Example/Project",
                        "https://someone:s3cret@GitHub.com/Example/Project.git", "git://www.github.com/example//project"):
            with self.subTest(address=address):
                self.git(clone, "remote", "set-url", "origin", address)
                self.assertNotIn("s3cret", self.assertNotesRefused())
        with self.subTest("a second remote"):
            self.git(clone, "remote", "set-url", "origin", "git@github.com:example/notes.git")
            self.git(clone, "remote", "add", "public", self.PUBLIC)
            self.assertNotesRefused()
            self.git(clone, "remote", "remove", "public")
        with self.subTest("a push address"):
            self.git(clone, "remote", "set-url", "--push", "origin", self.PUBLIC)
            self.assertNotesRefused()
            self.git(clone, "config", "--unset", "remote.origin.pushurl")
        with self.subTest("a shortened address"):
            self.git(clone, "config", "url.https://github.com/.insteadOf", "hub:")
            self.git(clone, "remote", "set-url", "origin", "hub:example/project")
            self.assertNotesRefused()

    def test_every_address_form_of_one_hosted_repository_is_refused(self):
        clone = self.folder / "clone"
        self.git(self.folder, "clone", "-q", str(self.remote), str(clone))
        self.point_at(clone)
        for ours, theirs, says in (
                ("https://dev.azure.com/acme/team/_git/app", "git@ssh.dev.azure.com:v3/acme/team/app", None),
                ("https://acme@dev.azure.com/acme/My%20Team/_git/App", "git@ssh.dev.azure.com:v3/acme/My%20Team/app", None),
                ("https://acme.visualstudio.com/DefaultCollection/team/_git/app",
                 "acme@vs-ssh.visualstudio.com:v3/acme/team/app", None),
                ("https://dev.azure.com/acme/_git/app", "git@ssh.dev.azure.com:v3/acme/app/app", None),
                ("ssh://git@[2001:db8::1]/team/app", "git@[2001:db8::1]:team/app.git", None),
                ("ssh://git@git.example.org:2222/team/app", "ssh://git@git.example.org:3333/team/app",
                 "Cannot tell whether .*only the port")):
            with self.subTest(theirs=theirs):
                self.git(self.dest, "remote", "set-url", "origin", ours)
                self.git(clone, "remote", "set-url", "origin", theirs)
                self.assertNotesRefused(*([says] if says else []))
        self.git(self.dest, "remote", "set-url", "origin", "https://dev.azure.com/acme/team/_git/app")
        self.git(clone, "remote", "set-url", "origin", "git@ssh.dev.azure.com:v3/acme/team/notes")
        self.assertIsNotNone(handoff.notes_location(self.dest))

    def test_an_ssh_nickname_is_looked_up_only_when_the_paths_are_equal(self):
        clone = self.folder / "clone"
        self.git(self.folder, "clone", "-q", str(self.remote), str(clone))
        self.point_at(clone)
        self.git(self.dest, "remote", "set-url", "origin", self.PUBLIC)
        original, asked = subprocess.run, []

        def look(address, answer):
            """notes_location with `ssh -G` giving `answer`: a host name, an exit code or an error."""
            def run(args, *rest, **kwargs):
                if args[0] != "ssh":
                    return original(args, *rest, **kwargs)
                asked.append(args)
                self.assertIn("-G", args)
                self.assertLessEqual(kwargs["timeout"], 10)
                if isinstance(answer, Exception):
                    raise answer
                code = answer if isinstance(answer, int) else 0
                return subprocess.CompletedProcess(args, code, "" if code else f"user git\nhostname {answer}\nport 22\n", "")
            asked.clear()
            self.git(clone, "remote", "set-url", "origin", address)
            with patch.object(handoff.subprocess, "run", side_effect=run):
                return handoff.notes_location(self.dest)

        for address in ("git@github.com.work:Example/project.git", "ssh://git@work-account/example/project"):
            for name in ("github.com", "ssh.github.com"):
                with self.subTest(address=address, name=name), \
                        self.assertRaisesRegex(handoff.HandoffError, "another copy"):
                    look(address, name)
            for failed in (255, "", subprocess.TimeoutExpired("ssh", 5), FileNotFoundError("ssh")):
                with self.subTest(address=address, failed=failed), \
                        self.assertRaisesRegex(handoff.HandoffError, "Cannot tell whether"):
                    look(address, failed)
        with self.assertRaisesRegex(handoff.HandoffError, "Cannot tell whether"):
            look("git@work-account:example/project.git", "work-account")  # no settings for it here
        self.assertIsNotNone(look("git@gitlab.com:example/project.git", "gitlab.com"))
        self.assertEqual(len(asked), 1)
        # Azure's address carries its form's version, which only its own host name explains.
        self.git(self.dest, "remote", "set-url", "origin", "git@ssh.dev.azure.com:v3/acme/team/app")
        for address in ("git@work:v3/acme/team/app", "git@ssh.dev.azure.com.work:v3/acme/team/app"):
            with self.subTest(address=address), self.assertRaisesRegex(handoff.HandoffError, "another copy"):
                look(address, "ssh.dev.azure.com")
        self.git(self.dest, "remote", "set-url", "origin", self.PUBLIC)
        for address in ("git@github.com.work:example/notes.git", "https://gitlab.com/example/project.git"):
            self.assertIsNotNone(look(address, 255))
            self.assertEqual(asked, [], address)

    def save_notes(self, repo, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--project", str(repo), "save", "--branch",
             self.git(repo, "branch", "--show-current"), "--file", "proj/work/plan.md", "--message", "notes",
             "--push", *extra], capture_output=True, text=True)

    def test_saving_notes_for_a_project_refuses_another_copy_of_it_and_saves_nothing(self):
        clone = self.folder / "clone"
        self.git(self.folder, "clone", "-q", "--branch", self.branch, str(self.remote), str(clone))
        self.configure(clone)
        self.point_at(clone)
        (clone / "proj" / "work" / "plan.md").write_text("PRIVATE\n")
        result = self.save_notes(clone, "--notes-for", str(self.dest))
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("another copy of this project", json.loads(result.stderr)["error"])
        self.assertEqual(self.git(clone, "rev-parse", "HEAD"), self.original)
        self.assertEqual(self.git(clone, "diff", "--cached", "--name-only"), "")
        self.assertEqual(self.git(self.remote, "rev-parse", f"refs/heads/{self.branch}"), self.original)
        self.assertEqual(self.save_notes(clone).returncode, 0, "without the argument, save works as before")

    def test_saving_notes_for_a_project_saves_a_separate_repository(self):
        vault = self.notes()
        plan = vault / "proj" / "work" / "plan.md"
        plan.write_text("newer\n")
        (vault / "other-project.md").write_text("not this project's\n")
        self.assertIn("other-project.md", json.loads(self.save_notes(vault).stderr)["error"])
        result = self.save_notes(vault, "--notes-for", str(self.dest))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "saved_to_remote")
        self.assertEqual(self.git(vault, "show", "--format=", "--name-only", "HEAD"), "proj/work/plan.md")
        plan.write_text("newest\n")
        (plan.parent / "loose.md").write_text("undecided\n")
        self.assertIn("proj/work/loose.md", json.loads(self.save_notes(vault, "--notes-for", str(self.dest)).stderr)["error"])
        (plan.parent / "loose.md").unlink()
        before = self.git(vault, "rev-parse", "HEAD")
        result = self.save_notes(vault, "--notes-for", str(self.dest), "--file", "other-project.md")
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("not this project's notes: other-project.md", json.loads(result.stderr)["error"])
        self.assertEqual(self.git(vault, "rev-parse", "HEAD"), before)
        self.assertEqual(self.git(vault, "diff", "--cached", "--name-only"), "")
        # The named project must keep its notes in this very repository.
        for project in (self.source, self.dest):
            with self.subTest(project=project.name):
                repo = vault if project == self.source else self.source
                result = self.save_notes(repo, "--notes-for", str(project))
                self.assertEqual(result.returncode, 2)
                self.assertIn("does not keep its private notes in", json.loads(result.stderr)["error"])

    def test_a_clone_through_a_local_path_is_refused(self):
        clone = self.folder / "clone"
        self.git(self.folder, "clone", "-q", str(self.remote), str(clone))
        self.point_at(clone)
        tree = self.folder / "tree"
        self.git(self.dest, "worktree", "add", "-q", "-b", "side", str(tree))
        # The project's own remote, then the project itself: a push there lands in its branches.
        for address in (str(self.remote), f"file://{self.remote}", "../remote.git", "../remote",
                        str(self.dest), str(self.dest / ".git"), str(tree)):
            with self.subTest(address=address):
                self.git(clone, "remote", "set-url", "origin", address)
                self.assertNotesRefused()

    def test_every_use_of_a_refused_notes_folder_stops_and_nothing_is_saved(self):
        clone = self.folder / "clone"
        self.git(self.folder, "clone", "-q", "--branch", self.branch, str(self.remote), str(clone))
        self.configure(clone)
        self.point_at(clone)
        (clone / "proj" / "work" / "plan.md").write_text("PRIVATE\n")
        self.commit(self.dest, "settings")
        self.git(self.dest, "push", "-q", "origin", self.branch)
        saved = self.git(clone, "rev-parse", "HEAD")
        for args in (["measure", "--record", "record.md", "--file", "notes:plan.md"],
                     ["prepare", "--record", "record.md", "--file", "notes:plan.md", "--sync"],
                     ["pickup", "--record", "notes:plan.md"], ["boundary"]):
            with self.subTest(args=args[0]):
                result = subprocess.run([sys.executable, str(SCRIPT), "--project", str(self.dest), *args],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("another copy of this project", json.loads(result.stderr)["error"])
                self.assertNotIn("PRIVATE", result.stdout + result.stderr)
        self.assertEqual(self.git(clone, "rev-parse", "HEAD"), saved)
        self.assertFalse((self.dest / "docs").exists(), "no fall back to the public notes folder")

    def test_an_ordinary_separate_notes_repository_is_used_as_before(self):
        vault = self.notes()
        expected = ((vault / "proj" / "work").resolve(), vault.resolve())
        self.assertEqual(handoff.notes_location(self.dest), expected)
        self.git(self.dest, "remote", "set-url", "origin", self.PUBLIC)
        for address in ("git@github.com:example/notes.git", "https://github.com/another/project.git",
                        "https://gitlab.com/example/project.git", "git@work-account:example/notes.git",
                        "helper::somewhere/else"):
            with self.subTest(address=address):
                self.git(vault, "remote", "set-url", "origin", address)
                self.assertEqual(handoff.notes_location(self.dest), expected)

    def test_no_remotes_on_either_side_is_a_separate_repository(self):
        vault = self.notes()
        self.git(vault, "remote", "remove", "origin")
        self.assertIsNotNone(handoff.notes_location(self.dest))
        self.git(self.dest, "remote", "remove", "origin")
        self.assertIsNotNone(handoff.notes_location(self.dest))
        for repo in (self.dest, vault):  # a setting with no address is not a remote either side shares
            self.git(repo, "config", "remote.origin.prune", "true")
        self.assertIsNotNone(handoff.notes_location(self.dest))

    def test_a_failed_read_of_either_repository_is_not_known_never_fine(self):
        vault = self.notes()
        original = subprocess.run
        for repo in (self.dest, vault):
            for command in ("remote", "--git-common-dir"):
                def broken(args, *rest, **kwargs):
                    if args[2] == str(repo) and command in args:
                        return subprocess.CompletedProcess(args, 128, "", "fatal: unreadable\n")
                    return original(args, *rest, **kwargs)

                with self.subTest(repo=repo.name, command=command):
                    with patch.object(handoff.subprocess, "run", side_effect=broken):
                        self.assertIn("fatal: unreadable", self.assertNotesRefused("Cannot tell whether"))

    def carry_file(self, text, mode=0o600):
        path = self.folder / "carry.txt"
        path.write_text(text)
        path.chmod(mode)
        return path

    def test_carry_file_must_be_owner_only_and_argv_phrases_are_gone(self):
        self.assertEqual(handoff.carry_phrases(str(self.carry_file("one\r\n\n two \n"))), ["one", " two "])
        with self.assertRaisesRegex(handoff.HandoffError, "0600"):
            handoff.carry_phrases(str(self.carry_file("one\n", 0o644)))
        link = self.folder / "carry-link.txt"
        link.symlink_to(self.carry_file("one\n"))
        with self.assertRaisesRegex(handoff.HandoffError, "symbolic link"):
            handoff.carry_phrases(str(link))
        old = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), "measure",
                              "--record", "record.md", "--carry", "a private phrase"],
                             capture_output=True, text=True)
        self.assertEqual(old.returncode, 2)
        self.assertIn("unrecognized arguments", old.stderr)

    def run_cli(self, *argv):
        return subprocess.run(["python3", str(SCRIPT), *argv], capture_output=True, text=True)

    def test_measure_reports_the_record_size_against_a_cap_without_blocking(self):
        result = handoff.measure(self.dest, "record.md")
        size = len((self.dest / "record.md").read_bytes())
        self.assertEqual((result["record_bytes"], result["record_cap_bytes"], result["record_over_cap"]),
                         (size, 32768, False))
        over = self.run_cli("--project", str(self.dest), "measure", "--record", "record.md",
                            "--record-cap", str(size - 1))
        self.assertEqual(over.returncode, 0, over.stderr)
        packet = json.loads(over.stdout)
        self.assertEqual((packet["record_cap_bytes"], packet["record_over_cap"]), (size - 1, True))
        self.assertEqual(packet["read_args"], ["--record", "record.md"])
        bad = self.run_cli("--project", str(self.dest), "measure", "--record", "record.md", "--record-cap", "0")
        self.assertEqual(bad.returncode, 2)

    def test_each_source_is_flagged_over_the_cap_and_named(self):
        (self.dest / "tasks.md").write_text("## Now\n" + "x" * 50 + "\n\n## Later\nshort\n")
        self.commit(self.dest, "tasks")
        result = handoff.measure(self.dest, "record.md", ["result.txt"], [("tasks.md", "## Now")],
                                 record_cap=40)
        flags = {s["file"]: s["over_cap"] for s in result["sources"]}
        self.assertEqual(flags, {"record.md": False, "result.txt": False, "tasks.md": True})
        self.assertEqual(result["over_cap_sources"], ["tasks.md \u00a7 ## Now"])
        self.assertFalse(result["record_over_cap"])
        whole = handoff.measure(self.dest, "record.md", ["tasks.md"], record_cap=40)
        self.assertEqual(whole["over_cap_sources"], ["tasks.md"])
        self.assertEqual(handoff.measure(self.dest, "record.md")["over_cap_sources"], [])
        packet = json.loads(self.run_cli("--project", str(self.dest), "prepare", "--record", "record.md",
                                         "--section", "tasks.md", "## Now", "--record-cap", "40").stdout)
        self.assertEqual(packet["over_cap_sources"], ["tasks.md \u00a7 ## Now"])
        self.assertEqual([s["over_cap"] for s in packet["sources"]], [False, True])

    def test_pickup_and_prepare_carry_the_record_size_keys(self):
        size = len((self.dest / "record.md").read_bytes())
        for argv in (["pickup"], ["prepare"]):
            with self.subTest(argv=argv):
                result = self.run_cli("--project", str(self.dest), *argv, "--record", "record.md",
                                      "--record-cap", "5")
                self.assertEqual(result.returncode, 0, result.stderr)
                packet = json.loads(result.stdout)
                self.assertEqual((packet["record_bytes"], packet["record_cap_bytes"], packet["record_over_cap"]),
                                 (size, 5, True))
        packet = json.loads(self.run_cli("--project", str(self.dest), "pickup", "--record", "record.md").stdout)
        self.assertEqual((packet["record_cap_bytes"], packet["record_over_cap"]), (32768, False))

    def test_pickup_and_prepare_default_to_the_checked_out_branch(self):
        for action in ("pickup", "prepare"):
            with self.subTest(action=action):
                result = self.run_cli("--project", str(self.dest), action, "--record", "record.md")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["branch"], self.branch)
        wrong = self.run_cli("--project", str(self.dest), "pickup", "--record", "record.md", "--branch", "other")
        self.assertEqual(wrong.returncode, 2, "an explicit branch is still checked")

    def test_a_detached_head_with_no_branch_is_a_clear_error(self):
        self.git(self.dest, "checkout", "-q", "--detach")
        for action in ("pickup", "prepare"):
            with self.subTest(action=action):
                result = self.run_cli("--project", str(self.dest), action, "--record", "record.md")
                self.assertEqual(result.returncode, 2)
                self.assertIn("HEAD is detached", json.loads(result.stderr)["error"])

    def test_project_is_accepted_after_the_subcommand_and_a_conflict_is_an_error(self):
        after = self.run_cli("prepare", "--project", str(self.dest), "--record", "record.md")
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertEqual(json.loads(after.stdout)["status"], "pickup_prepared")
        both = self.run_cli("--project", str(self.dest), "measure", "--project", str(self.dest),
                            "--record", "record.md")
        self.assertEqual(both.returncode, 0, both.stderr)
        clash = self.run_cli("--project", str(self.dest), "measure", "--project", str(self.source),
                             "--record", "record.md")
        self.assertEqual(clash.returncode, 2)
        self.assertIn("different values", json.loads(clash.stderr)["error"])
        none = self.run_cli("measure", "--record", "record.md")
        self.assertNotEqual(none.returncode, 0)

    def test_repeated_project_values_must_agree_on_either_side(self):
        a, b = str(self.dest), str(self.source)
        for argv in (["--project", a, "--project", b, "measure", "--record", "record.md"],
                     ["measure", "--project", a, "--project", b, "--record", "record.md"]):
            with self.subTest(argv=argv):
                result = self.run_cli(*argv)
                self.assertEqual(result.returncode, 2)
                self.assertIn("different values", json.loads(result.stderr)["error"])
        same = self.run_cli("--project", a, "--project", a, "measure", "--project", a, "--project", a,
                            "--record", "record.md")
        self.assertEqual(same.returncode, 0, same.stderr)

    def test_carry_reports_the_holding_source_or_a_miss_without_blocking(self):
        self.notes()
        phrases = self.carry_file("Ship the private notes\nArchive only\n")
        result = subprocess.run(["python3", str(SCRIPT), "--project", str(self.dest), "measure",
                                 "--record", "record.md", "--section", "notes:plan.md", "## Now",
                                 "--carry-file", str(phrases), "--carry-file", "-"],
                                input="original bounded task\n", capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        carry = {item["phrase"]: item for item in json.loads(result.stdout)["carry"]}
        self.assertEqual(carry["Ship the private notes"]["found_in"],
                         [{"file": "notes:plan.md", "selection": "## Now (including child sections)"}])
        self.assertEqual(carry["original bounded task"]["found_in"][0]["file"], "record.md")
        self.assertEqual(carry["Archive only"]["found_in"], [], "outside the selected heading")
        self.assertEqual(carry["Archive only"]["result"], "not in the reading set")
        self.assertEqual(handoff.measure(self.dest, "record.md")["carry"], [])

    def test_boundary_reports_an_unpushed_notes_repo_with_its_name(self):
        vault = self.notes(root=self.source)
        self.git(self.source, "push", "-q", "origin", self.branch)
        code, result = self.boundary_cli()
        self.assertEqual(code, 0, result)
        self.assertEqual(result["notes"]["repo"], str(vault.resolve()))
        self.assertEqual(result["notes_commit"], self.git(vault, "rev-parse", "HEAD"))
        (vault / "proj" / "work" / "plan.md").write_text("changed\n")
        self.commit(vault, "unpushed notes")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1, result)
        self.assertEqual(result["remote_refs_containing_head"], [f"origin/{self.branch}"])
        self.assertEqual(result["notes"]["remote_refs_containing_head"], [])
        self.assertTrue(any(item.startswith(f"Notes repo {vault.resolve()}: ") and "No branch on a configured remote" in item
                            for item in result["failures"]), result["failures"])
        self.assertIsNone(handoff.boundary(self.dest)["notes"])
        self.assertIsNone(handoff.boundary(self.dest)["notes_commit"])

    def test_boundary_combines_each_repos_verdict(self):
        # Review round 2, item 2: the vault gets the same local-only rule, and
        # the combined verdict is ok only when every repo is ok.
        vault = self.notes(root=self.source)
        self.git(self.source, "push", "-q", "origin", self.branch)
        code, result = self.boundary_cli()
        self.assertEqual((code, result["status"]), (0, "boundary_ok"), result)
        self.assertEqual(result["verdicts"], {"project": "ok", "notes": "ok"})

        self.git(vault, "remote", "remove", "origin")  # project pushed, vault has no remote
        code, result = self.boundary_cli()
        self.assertEqual((code, result["status"]), (0, "boundary_local_only"), result)
        self.assertEqual(result["verdicts"], {"project": "ok", "notes": "local_only"})
        self.assertEqual(result["notes"]["verdict"], "local_only")
        self.assertIn("no Git remote is configured for the notes repo", result["note"])
        self.assertFalse(result["local_only"], "the top-level flag stays the project's own")

        self.git(self.source, "remote", "remove", "origin")  # both without a remote
        code, result = self.boundary_cli()
        self.assertEqual((code, result["status"]), (0, "boundary_local_only"), result)
        self.assertEqual(result["verdicts"], {"project": "local_only", "notes": "local_only"})
        self.assertIn("the project or the notes repo", result["note"])

        (vault / "proj" / "work" / "plan.md").write_text("unsaved\n")  # local-only project, refused vault
        code, result = self.boundary_cli()
        self.assertEqual((code, result["status"]), (1, "boundary_refused"), result)
        self.assertEqual(result["verdicts"], {"project": "local_only", "notes": "refused"})

    def test_boundary_with_a_local_only_project_and_an_unpushed_vault_is_refused(self):
        vault = self.notes(root=self.source)
        self.git(self.source, "remote", "remove", "origin")
        (vault / "proj" / "work" / "plan.md").write_text("changed\n")
        self.commit(vault, "unpushed notes")
        code, result = self.boundary_cli()
        self.assertEqual((code, result["status"]), (1, "boundary_refused"), result)
        self.assertEqual(result["verdicts"], {"project": "local_only", "notes": "refused"})

    def test_an_orphaned_tracking_ref_does_not_prove_containment(self):
        # Final cross-cutting review, item 1: a leftover ref under refs/remotes
        # that no configured remote's fetch refreshes must not pass the check.
        commit = self.git(self.source, "rev-parse", "HEAD")
        for name, ref in (("a removed remote", "refs/remotes/gone/main"),
                          ("outside the fetch refspec", "refs/remotes/origin-old/main")):
            with self.subTest(case=name):
                (self.source / "result.txt").write_text(name + "\n")
                self.commit(self.source, "unpushed: " + name)
                self.git(self.source, "update-ref", ref, "HEAD")
                code, result = self.boundary_cli()
                self.assertEqual((code, result["status"]), (1, "boundary_refused"), result)
                self.assertEqual(result["remote_refs_containing_head"], [])
                self.assertTrue(any("No branch on a configured remote" in item for item in result["failures"]))
                self.git(self.source, "update-ref", "-d", ref)
                self.git(self.source, "reset", "-q", "--hard", commit)
        # A ref inside a narrowed refspec of the same remote is outside it too.
        self.git(self.source, "config", "--replace-all", "remote.origin.fetch",
                 f"+refs/heads/{self.branch}:refs/remotes/origin/{self.branch}")
        self.git(self.source, "switch", "-q", "-c", "elsewhere")
        (self.source / "result.txt").write_text("pushed elsewhere\n")
        self.commit(self.source, "on another branch")
        self.git(self.source, "push", "-q", "origin", "elsewhere")
        # The narrowed refspec does not track it, so this local ref is one this
        # fetch never refreshes, whatever the remote holds.
        self.git(self.source, "update-ref", "refs/remotes/origin/elsewhere", "HEAD")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1, result)
        self.assertEqual(result["remote_refs_containing_head"], [])

    def test_configurations_the_check_cannot_prove_are_refused(self):
        # Final review round 2: a stale tracking ref that matches a positive
        # destination must not prove containment when a negative refspec or
        # skipDefaultUpdate keeps it from being refreshed. Kerd refuses these
        # configurations rather than modelling them.
        pushed = self.git(self.source, "rev-parse", "HEAD")
        (self.source / "result.txt").write_text("not on any remote\n")
        self.commit(self.source, "unpushed")
        for setting, value in ((("remote.origin.fetch", "^refs/heads/stale"), "add"),
                               (("remote.origin.skipDefaultUpdate", "true"), "set"),
                               (("remote.origin.skipDefaultUpdate", "yes"), "set"),
                               (("remote.origin.skipDefaultUpdate", ""), "bare")):
            key, val = setting
            with self.subTest(key=key, value=val):
                # The stale ref sits inside origin's positive destination and holds HEAD.
                self.git(self.source, "update-ref", "refs/remotes/origin/stale", "HEAD")
                if value == "add":
                    self.git(self.source, "config", "--add", key, val)
                elif value == "bare":  # `skipDefaultUpdate` with no value means true
                    with open(self.source / ".git" / "config", "a") as stream:
                        stream.write('[remote "origin"]\n\tskipDefaultUpdate\n')
                else:
                    self.git(self.source, "config", key, val)
                result = handoff.boundary(handoff.root_for(self.source))
                self.assertEqual(result["status"], "boundary_refused", result)
                self.assertTrue(any("can't prove the remote refs are current for this configuration" in item
                                    and "push and confirm by hand" in item for item in result["failures"]),
                                result["failures"])
                if value == "add":
                    self.git(self.source, "config", "--unset", key, "^" + __import__("re").escape(val) + "$")
                else:
                    self.git(self.source, "config", "--unset", key)
                self.git(self.source, "update-ref", "-d", "refs/remotes/origin/stale")
        # A refspec form Git itself rejects stops the check with no verdict.
        self.git(self.source, "config", "--add", "remote.origin.fetch", "+refs/*/x/*:refs/remotes/origin/*/x/*")
        with self.assertRaises(handoff.HandoffError):
            handoff.boundary(handoff.root_for(self.source))
        self.git(self.source, "config", "--unset", "remote.origin.fetch", r"\*/x/")
        # Without those settings the same unpushed commit is refused only for
        # not being on the remote, and the pushed one still passes.
        result = handoff.boundary(handoff.root_for(self.source))
        self.assertFalse(any("can't prove" in item for item in result["failures"]))
        self.git(self.source, "reset", "-q", "--hard", pushed)
        code, result = self.boundary_cli()
        self.assertEqual((code, result["status"]), (0, "boundary_ok"), result)

    def test_each_remote_is_fetched_by_name(self):
        calls = []
        original = subprocess.run

        def record(args, *rest, **kwargs):
            if "fetch" in args:
                calls.append(args)
            return original(args, *rest, **kwargs)

        self.git(self.source, "remote", "add", "backup", str(self.remote))
        with patch.object(handoff.subprocess, "run", side_effect=record):
            handoff.boundary(handoff.root_for(self.source))
        fetched = sorted(args[-1] for args in calls)
        self.assertEqual(fetched, ["backup", "origin"])
        self.assertFalse(any("--all" in args for args in calls))

    def test_boundary_refuses_when_a_remote_url_or_refspec_changes_during_the_check(self):
        # Final cross-cutting review, item 3: names alone are not the remote list.
        original = handoff.local_changes
        for key, value in (("remote.origin.url", str(self.folder / "elsewhere.git")),
                           ("remote.origin.fetch", "+refs/heads/x:refs/remotes/origin/x")):
            with self.subTest(key=key):
                before = self.git(self.source, "config", "--get", key)

                def change(root, *scope):
                    self.git(self.source, "config", key, value)
                    return original(root, *scope)

                with patch.object(handoff, "local_changes", side_effect=change):
                    result = handoff.boundary(handoff.root_for(self.source))
                self.git(self.source, "config", key, before)
                self.assertEqual(result["status"], "boundary_refused")
                self.assertTrue(any("settings (URLs, fetch refspecs) changed during the check" in item
                                    for item in result["failures"]), result["failures"])

    def test_boundary_refuses_a_vault_config_it_cannot_read(self):
        # Final review, item 1: only a confirmed-absent kivna/vault.json means
        # "no notes repo"; anything else refuses rather than skipping the vault.
        self.git(self.source, "remote", "remove", "origin")
        config = self.source / "kivna" / "vault.json"
        config.parent.mkdir(exist_ok=True)
        cases = (("a directory", lambda: config.mkdir()),
                 ("malformed JSON", lambda: config.write_text("{not json")),
                 ("not an object", lambda: config.write_text("[]")),
                 ("unreadable", lambda: (config.write_text("{}"), config.chmod(0))))
        for name, make in cases:
            with self.subTest(case=name):
                make()
                code, result = self.boundary_cli()
                self.assertEqual(code, 2, result)
                self.assertIn("vault.json", result)
                if config.is_dir():
                    config.rmdir()
                else:
                    config.chmod(0o600)
                    config.unlink()
        code, result = self.boundary_cli()
        self.assertEqual((code, result["status"]), (0, "boundary_local_only"), result)

    def test_boundary_refuses_when_the_vault_config_changes_during_the_check(self):
        # Final review, item 3: vault.json is read before the checks and again after.
        self.git(self.source, "remote", "remove", "origin")
        original = handoff.local_changes

        def write_config(root, *scope):
            config = self.source / "kivna" / "vault.json"
            if not config.exists():
                config.parent.mkdir(exist_ok=True)
                config.write_text("{}")
            return original(root, *scope)

        with patch.object(handoff, "local_changes", side_effect=write_config):
            result = handoff.boundary(handoff.root_for(self.source))
        self.assertEqual(result["status"], "boundary_refused")
        self.assertTrue(any("vault.json changed during the check" in item for item in result["failures"]))

    def test_boundary_rereads_the_project_after_the_notes_check(self):
        # Final review, item 2: the notes fetch can take a minute; a project
        # commit or edit during it must refuse.
        vault = self.notes(root=self.source)
        self.git(self.source, "push", "-q", "origin", self.branch)
        original = handoff.repo_checks
        for change in ("commit", "edit"):
            with self.subTest(change=change):
                def during_notes(root, *args, **kwargs):
                    if Path(root).resolve() == vault.resolve():
                        (self.source / "result.txt").write_text(change + " during the notes check\n")
                        if change == "commit":
                            self.commit(self.source, "landed during the notes check")
                    return original(root, *args, **kwargs)

                with patch.object(handoff, "repo_checks", side_effect=during_notes):
                    result = handoff.boundary(handoff.root_for(self.source))
                self.assertEqual(result["status"], "boundary_refused")
                self.assertEqual(result["verdicts"]["project"], "refused")
                self.assertEqual(result["verdicts"]["notes"], "ok")
                words = "HEAD moved" if change == "commit" else "working tree changed"
                self.assertTrue(any(words in item for item in result["failures"]), result["failures"])
                self.git(self.source, "reset", "-q", "--hard", f"origin/{self.branch}")

    def test_a_detached_head_is_no_branch_and_a_failed_read_refuses(self):
        # Final review, item 7.
        self.git(self.source, "checkout", "-q", "--detach")
        self.assertIsNone(handoff.current_branch(self.source))
        with self.assertRaises(handoff.HandoffError):
            handoff.current_branch(self.folder / "not-a-repo")

    def test_boundary_refuses_when_head_moves_during_the_check(self):
        # Review round 2, item 3: containment is checked against the captured
        # commit and HEAD is read again at the end.
        original = handoff.local_changes

        def commit_during_check(root, *scope):
            if not hasattr(self, "_moved"):
                self._moved = True
                (self.source / "result.txt").write_text("landed mid-check\n")
                self.commit(self.source, "mid-check commit")
            return original(root, *scope)

        with patch.object(handoff, "local_changes", side_effect=commit_during_check):
            result = handoff.boundary(handoff.root_for(self.source))
        self.assertEqual(result["status"], "boundary_refused")
        self.assertTrue(any("HEAD moved during the check" in item for item in result["failures"]))
        self.assertIn(f"origin/{self.branch}", result["remote_refs_containing_head"],
                      "containment was checked for the commit read first")

    def test_boundary_counts_unsaved_notes_only_inside_the_notes_root(self):
        vault = self.notes(root=self.source)
        self.git(self.source, "push", "-q", "origin", self.branch)
        (vault / "other-project").mkdir()
        (vault / "other-project" / "loose.md").write_text("another project's draft\n")
        (vault / "proj" / "elsewhere.md").write_text("beside, not inside, the notes root\n")
        code, result = self.boundary_cli()
        self.assertEqual(code, 0, result)
        self.assertEqual(result["notes"]["unsaved_paths"], [])
        (vault / "proj" / "work" / "draft.md").write_text("unsaved sketch\n")
        code, result = self.boundary_cli()
        self.assertEqual(code, 1, result)
        self.assertEqual(result["notes"]["unsaved_paths"], ["proj/work/draft.md"])
        self.assertTrue(any(item.startswith(f"Notes repo {vault.resolve()}: ") and "not clean" in item
                            for item in result["failures"]), result["failures"])

class SectionTests(unittest.TestCase):
    def test_fenced_headings_do_not_start_or_end_sections(self):
        for fence in ("```", "~~~~"):
            text = f"{fence}md\n## Now\nignore\n{fence}\n## Now\nkept\n{fence}\n## Later\n{fence}\n### Child\nalso kept\n## Later\nexcluded\n"
            selected = handoff.named_section(text, "## Now")
            self.assertTrue(selected.startswith("## Now\nkept\n"))
            self.assertIn("### Child\nalso kept", selected)
            self.assertNotIn("excluded", selected)

    def test_missing_duplicate_empty_and_non_atx_selection_fail(self):
        for text, heading in (("## Other\nbody\n", "## Now"),
                              ("## Now\nfirst\n## Now\nsecond\n", "## Now"),
                              ("## Now\n \n## Later\nbody\n", "## Now"),
                              ("Now\n===\nbody\n", "Now")):
            with self.subTest(text=text):
                with self.assertRaises(handoff.HandoffError):
                    handoff.named_section(text, heading)

    def test_section_ends_at_parent_heading_and_preserves_line_endings(self):
        text = "# Top\r\n## Now\r\nexact\r\n### Child\r\nkeep\r\n# Other\r\nnot this\r\n"
        self.assertEqual(handoff.named_section(text, "## Now"),
                         "## Now\r\nexact\r\n### Child\r\nkeep\r\n")

    def test_trailing_spaces_on_a_heading_line_still_match_the_named_heading(self):
        self.assertEqual(handoff.named_section("## Now  \nbody\n", "## Now"), "## Now  \nbody\n")

    def test_last_section_runs_to_eof(self):
        self.assertEqual(handoff.named_section("# Top\n## Now\nlast", "## Now"), "## Now\nlast")


if __name__ == "__main__":
    unittest.main()
