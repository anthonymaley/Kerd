"""roll_retire.py: retires only a finished record, under the owner lock, by moving it: a worker's by
default, a managed Conductor run's only with the managed option."""
from datetime import date
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import roll  # noqa: E402
import roll_retire  # noqa: E402

DAY = date(2026, 9, 24)


class RetireTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.local = self.root / ".git/roll"
        self.local.mkdir()
        (self.root / "place.json").write_text(json.dumps({"pending_jobs": []}))

    def tearDown(self):
        self.tmp.cleanup()

    def record(self, **fields):
        data = {"status": "review", "place": "place.json", **fields}
        (self.local / "run.json").write_text(json.dumps(data))

    def test_finished_record_moves_to_dated_file(self):
        self.record()
        target = roll_retire.retire(self.root, "wording", DAY)
        self.assertEqual(target.name, "retired-2026-09-24-wording-run.json")
        self.assertFalse((self.local / "run.json").exists())
        self.assertEqual(json.loads(target.read_text())["status"], "review")

    def test_second_retirement_same_day_gets_a_suffix(self):
        (self.local / "retired-2026-09-24-worker-run.json").write_text("{}")
        self.record(status="blocked")
        self.assertEqual(roll_retire.retire(self.root, today=DAY).name, "retired-2026-09-24-worker-2-run.json")

    def test_unfinished_records_are_refused_and_untouched(self):
        for status in ("running", "uncertain", "failed", "paused"):
            self.record(status=status)
            with self.assertRaises(roll.RollError):
                roll_retire.retire(self.root, today=DAY)
            self.assertTrue((self.local / "run.json").exists())

    def test_managed_conductor_record_is_refused(self):
        for status in ("review", "blocked", "complete"):
            with self.subTest(status=status):
                self.record(kind="conductor", status=status, pending=None)
                self.refused("--managed")

    def managed(self, **fields):
        self.record(**{"kind": "conductor", "status": "complete", "pending": None, **fields})

    def refused(self, words, **options):
        """Refused with a reason that matches, and the record is byte for byte where it was."""
        ledger = self.local / "run.json"
        before = ledger.read_bytes()
        with self.assertRaisesRegex(roll.RollError, words):
            roll_retire.retire(self.root, today=DAY, **options)
        self.assertEqual(ledger.read_bytes(), before)
        self.assertEqual(list(self.local.glob("retired-*")), [])

    def test_managed_finished_run_moves_unchanged(self):
        for status in ("complete", "blocked"):
            with self.subTest(status=status):
                self.managed(status=status)
                before = (self.local / "run.json").read_bytes()
                target = roll_retire.retire(self.root, today=DAY, managed=True)
                self.assertEqual(target, self.local / "retired-2026-09-24-managed-run.json")
                self.assertEqual(target.read_bytes(), before)
                self.assertFalse((self.local / "run.json").exists())
                target.unlink()

    def test_managed_never_overwrites_an_earlier_retirement(self):
        earlier = self.local / "retired-2026-09-24-managed-run.json"
        earlier.write_text("{}")
        self.managed()
        self.assertEqual(roll_retire.retire(self.root, today=DAY, managed=True).name,
                         "retired-2026-09-24-managed-2-run.json")
        self.assertEqual(earlier.read_text(), "{}")

    def test_managed_unfinished_runs_are_refused(self):
        for status in ("running", "paused", "uncertain", "review", "failed", None, ["complete"]):
            with self.subTest(status=status):
                self.managed(status=status)
                self.refused("only complete or blocked", managed=True)

    def test_managed_pending_job_in_the_record_is_refused(self):
        for pending in ({"request_id": "x"}, {}, [], False, ""):
            with self.subTest(pending=pending):
                self.managed(pending=pending)
                self.refused("pending", managed=True)
        self.record(kind="conductor", status="complete")  # no pending field at all
        self.refused("pending", managed=True)

    def test_managed_saved_place_must_show_no_pending_job(self):
        for place in ({"pending_jobs": [{"id": "x"}]}, {"pending_jobs": None}, {}, []):
            with self.subTest(place=place):
                (self.root / "place.json").write_text(json.dumps(place))
                self.managed()
                self.refused("pending", managed=True)
        self.managed(place=None)
        self.refused("no saved place", managed=True)
        self.managed(place="gone.json")
        self.refused("Missing work file", managed=True)

    def test_managed_option_refuses_every_other_record(self):
        for kind in ({}, {"kind": None}, {"kind": "worker"}):
            for status in ("review", "blocked", "complete"):
                with self.subTest(kind=kind, status=status):
                    self.record(status=status, pending=None, **kind)
                    self.refused("Not a managed Conductor record", managed=True)
        (self.local / "run.json").write_text("[]")
        self.refused("not a JSON object", managed=True)

    def test_managed_held_owner_lock_refuses(self):
        self.managed()
        fd = os.open(self.local / "owner.lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.refused("Owner lock is held", managed=True)
        finally:
            os.close(fd)

    def test_command_line_managed_option(self):
        tool = [sys.executable, "-B", roll_retire.__file__, "--project", str(self.root)]
        self.managed()
        plain = subprocess.run(tool, capture_output=True, text=True)
        self.assertEqual(plain.returncode, 1)
        self.assertIn("--managed", plain.stderr)
        self.assertTrue((self.local / "run.json").exists())
        done = subprocess.run([*tool, "--managed"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        moved = list(self.local.glob("retired-*-managed-run.json"))
        self.assertEqual(len(moved), 1)
        self.assertEqual(done.stdout.strip(), f"Retired: {moved[0]}")

    def test_pending_jobs_block_retirement(self):
        (self.root / "place.json").write_text(json.dumps({"pending_jobs": [{"id": "x"}]}))
        self.record()
        with self.assertRaises(roll.RollError):
            roll_retire.retire(self.root, today=DAY)
        self.assertTrue((self.local / "run.json").exists())

    def test_missing_or_malformed_evidence_refuses(self):
        cases = [({"place": None}, None), ({"place": ""}, None),
                 ({}, {}), ({}, {"pending_jobs": None}), ({}, {"pending_jobs": False}), ({}, [])]
        for fields, place in cases:
            with self.subTest(fields=fields, place=place):
                if place is not None:
                    (self.root / "place.json").write_text(json.dumps(place))
                data = {"status": "review", "place": "place.json", **fields}
                if "place" in fields and fields["place"] is None:
                    del data["place"]
                (self.local / "run.json").write_text(json.dumps(data))
                with self.assertRaises((roll.RollError, ValueError)):
                    roll_retire.retire(self.root, today=DAY)
                self.assertTrue((self.local / "run.json").exists())
                (self.root / "place.json").write_text(json.dumps({"pending_jobs": []}))

    def test_missing_place_file_refuses(self):
        self.record(place="gone.json")
        with self.assertRaises((roll.RollError, OSError)):
            roll_retire.retire(self.root, today=DAY)
        self.assertTrue((self.local / "run.json").exists())

    def test_held_owner_lock_refuses(self):
        self.record()
        fd = os.open(self.local / "owner.lock", os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(roll.RollError):
                roll_retire.retire(self.root, today=DAY)
        finally:
            os.close(fd)
        self.assertTrue((self.local / "run.json").exists())

    def test_a_subfolder_uses_the_saved_place_at_the_top(self):
        sub = self.root / "sub"
        sub.mkdir()
        for fields, options in (({}, {}), ({"kind": "conductor", "pending": None}, {"managed": True})):
            with self.subTest(options=options):
                self.record(status="blocked", **fields)
                (self.root / "place.json").write_text(json.dumps({"pending_jobs": [{"id": "x"}]}))
                (sub / "place.json").write_text(json.dumps({"pending_jobs": []}))
                with self.assertRaisesRegex(roll.RollError, "pending jobs"):
                    roll_retire.retire(sub, today=DAY, **options)
                self.assertTrue((self.local / "run.json").exists())
                (self.root / "place.json").write_text(json.dumps({"pending_jobs": []}))
                (sub / "place.json").write_text(json.dumps({"pending_jobs": [{"id": "x"}]}))
                self.assertEqual(roll_retire.retire(sub, today=DAY, **options).parent, self.local)

    def test_a_folder_outside_git_is_refused_plainly(self):
        with tempfile.TemporaryDirectory() as outside:
            done = subprocess.run([sys.executable, "-B", roll_retire.__file__, "--project", outside],
                                  capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertTrue(done.stderr.startswith("Not retired: "), done.stderr)
        self.assertIn("not inside a Git worktree", done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_a_dangling_link_at_the_retired_name_is_kept(self):
        link = self.local / "retired-2026-09-24-worker-run.json"
        link.symlink_to("gone.json")
        self.record()
        self.assertEqual(roll_retire.retire(self.root, today=DAY).name, "retired-2026-09-24-worker-2-run.json")
        self.assertTrue(link.is_symlink())

    def test_a_worker_record_of_unknown_kind_or_with_a_pending_job_is_refused(self):
        for fields, words in (({"kind": "other"}, "kind"), ({"kind": None}, "kind"),
                              ({"pending": {"request_id": "x"}}, "pending"), ({"pending": False}, "pending")):
            with self.subTest(fields=fields):
                self.record(**fields)
                self.refused(words)
        self.record(pending=None)
        self.assertTrue(roll_retire.retire(self.root, today=DAY).exists())

    def test_a_malformed_worker_status_is_refused(self):
        self.record(status=["review"])
        self.refused("only review or blocked")

    def test_a_folder_name_ending_in_a_space_is_kept(self):
        for name in ("P", "P "):
            folder = self.root / name
            subprocess.run(["git", "init", "-q", str(folder)], check=True)
            (folder / ".git/roll").mkdir()
            (folder / "place.json").write_text(json.dumps({"pending_jobs": []}))
            (folder / ".git/roll/run.json").write_text(json.dumps({"status": "review", "place": "place.json"}))
        target = roll_retire.retire(self.root / "P ", today=DAY)
        self.assertEqual(target.parent, self.root / "P " / ".git/roll")
        self.assertTrue((self.root / "P/.git/roll/run.json").exists())

    def test_every_git_discovery_failure_is_a_plain_refusal(self):
        self.record()
        real = subprocess.run
        for flag in ("--show-toplevel", "--git-path"):
            for failure in ("exit", "missing"):
                def run(command, **kw):
                    if flag not in command:
                        return real(command, **kw)
                    if failure == "missing":
                        raise FileNotFoundError(2, "No such file", "git")
                    return real(["git", "rev-parse", "--no-such-thing", "--verify"], **kw)

                with self.subTest(flag=flag, failure=failure), patch.object(roll_retire.subprocess, "run", run):
                    self.refused("Git")

    def test_the_managed_option_cannot_be_shortened(self):
        self.managed()
        done = subprocess.run([sys.executable, "-B", roll_retire.__file__, "--project", str(self.root), "--m"],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)
        self.assertTrue((self.local / "run.json").exists())

    def test_missing_record_is_refused(self):
        with self.assertRaises(roll.RollError):
            roll_retire.retire(self.root, today=DAY)


if __name__ == "__main__":
    unittest.main()
