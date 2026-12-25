"""Private working notes (work_notes): a public project's repo can stay public
while its sketchbooks (docs/work/) move into the work/ folder of the vault's
existing private git repo (shared with the rest of the vault, not a repo of
its own). This pins the switch-side half of that fixed contract: Out saves and
pushes the vault repo alongside the project under the same boundary check,
names the few findings that must survive as `--carry-file` phrases (never a
bare argv argument) on the measure call it already runs, measure warns rather
than refuses an untracked source, and In reads a `notes:<path>` reading-set
entry from the notes root, fetching the vault and refusing unsaved notes or a
missing commit. This checks presence of the wording, not that a model follows
it.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]


def read(rel):
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


class PrivateNotesWordingTests(unittest.TestCase):
    def test_vault_save_uses_literal_git_c_path(self):
        out = read("skills/switch/references/out.md")
        self.assertIn("as `git -C <the notes repo's literal absolute path> …`", out)
        self.assertIn("Save it only with the helper, `handoff.py --project <notes repo> save … "
                      "--notes-for <project>`", out)
        self.assertIn("A refusal ends the notes' save: never commit or push them another way (no plain "
                      "add, commit, push), tell the person the helper's sentence", out)
        self.assertIn("Never put the repo behind a shell variable or a `cd $VAR`", out)

    def test_each_file_carries_its_fragment(self):
        for rel, fragment in (
            # In: prepare by default; by hand otherwise, notes: entries never skipped (0.162.1).
            ("skills/switch/references/in-blocked.md",
             "A `notes:<path>` entry is read from the notes root (`work_notes` in "
             "`kivna/vault.json`), never skipped because it lives outside the repo;"),
            # In, by hand with no helper: nothing checks the notes, so they are named, not read.
            ("skills/switch/references/in-blocked.md",
             "The notes can't be checked then: don't read them; name each `notes:` entry as not restored."),
            # In: a notes: entry is read from the notes root, not the repo.
            ("skills/switch/references/in.md",
             "(a `notes:` one with `handoff.py --project … prepare --record notes:<path>`, plus the "
             "facts' `--notes-commit`, `--preserve` and `--scope`)"),
            # In: reading one fetches the vault and refuses unsaved/missing notes.
            ("skills/switch/references/in-blocked.md",
             "refuse unsaved notes, or a vault missing the recorded commit."),
            ("skills/switch/references/in-blocked.md",
             "When only the saved commit is missing here, running the script with `--sync` under the "
             "usual Git agreement can fetch it."),
            ("skills/switch/references/in-blocked.md",
             "Nothing from them is shown, so don't open them another way: an unconfirmed "
             "sketchbook may be old or half written."),
            # Out: measure warns rather than refuses an untracked source; prepare refuses one,
            # a notes: source must be tracked, and only a --preserve'd project record is
            # still readable by pickup (the 2026-09-09 ruling).
            ("skills/switch/references/out.md",
             "`measure` now warns when a source is not tracked: `prepare` refuses an "
             "untracked source and a `notes:` source must be tracked in the vault, while "
             "pickup can still read a project record the project deliberately keeps out "
             "of Git, named with `--preserve`."),
            # Out: --carry-file phrases, never a bare argument (argv is visible locally).
            ("skills/switch/references/out.md",
             "Name the few findings that must survive this sitting, three to five, one "
             "line each, and pass them on the same call as `--carry-file <path>`, a file "
             "with one phrase per line that only its owner can read, or `--carry-file -` "
             "to pipe them on stdin. Never pass a phrase as a bare argument: argv is "
             "visible to other local accounts on the machine."),
            ("skills/switch/references/out.md",
             "A phrase `measure` reports "
             "as not in the reading set is fixed by writing it into CONTEXT.md or TODO.md, "
             "or by adding its source to the set, then measuring again. This never blocks "
             "the save and asks the person nothing."),
            # Out: same named-file save reaches the vault repo too.
            ("skills/switch/references/out.md",
             "When `kivna/vault.json` sets `work_notes`, "
             "save and push the vault repo the same way, by the same named-file save, "
             "alongside the project; the sketchbook it holds is part of this sitting's saved "
             "place, not a separate closeout."),
            # Out: the boundary check now proves both repos.
            ("skills/switch/references/out.md",
             "With `work_notes` set, this includes the vault repo, under the same rules: the "
             "boundary check covers both, and the box shows both as saved only when neither is "
             "refused."),
            # Sketchbook location moves with the key when the Out owner starts a fresh record.
            ("skills/switch/references/out.md",
             "When `kivna/vault.json` sets `work_notes`, start it instead at "
             "`<notes root>/<slug>/work.md` in the private vault repo and point to it as "
             "`notes:<slug>/work.md`."),
            # kivna: recognizes the key, does not own the folder, correct topology.
            ("skills/kivna/SKILL.md",
             "the notes root is `<vault>/<folder>/work`, the `work/` folder inside the "
             "vault's existing private git repo (shared with the rest of the vault's "
             "content, not a repo of its own, and separate from this project's repo), and "
             "Conductor writes each piece of work's sketchbook there instead of "
             "`docs/work/`. Kivna does not create or maintain this folder; it only "
             "recognizes the key."),
            ("skills/kivna/SKILL.md",
             "Conductor writes it; Switch Out saves and "
             "pushes it, alongside the project, at the session boundary."),
            # vault-spec: the fixed contract, in the human-facing spec, correct topology.
            ("docs/vault-spec.md",
             "A project whose repo is public can still keep its working notes private. When "
             "`kivna/vault.json` sets `\"work_notes\": \"vault\"`, the notes root moves to "
             "`<vault>/<folder>/work` (for example, `~/notes/vault/my-project/work`) — the `work/` "
             "folder inside the vault's existing private git repo, sharing its history with "
             "the rest of the vault's content, not a repo of its own."),
            ("docs/vault-spec.md",
             "Switch Out saves and "
             "pushes the vault repo alongside the project at the session boundary."),
            # state-contract: ownership entry, correct topology, and both table updates.
            ("docs/state-contract.md",
             "**Owner:** conductor (writes the sketchbook, its diagrams, evidence and drafts)"),
            ("docs/state-contract.md",
             "**Committed:** yes, but in the vault's own git repo (shared with other vault "
             "content), not the project's"),
            ("docs/state-contract.md",
             "Notes root: `<vault>/<folder>/work`, the `work/` folder inside the vault's "
             "existing private git repo — shared with the rest of the vault's content, not "
             "a separate repo of its own."),
            ("docs/state-contract.md",
             "Switch Out saves and pushes the vault repo the same way it saves the "
             "project, at the same session boundary; the `boundary` check covers both "
             "repos. This is not a second closeout"),
            ("docs/state-contract.md",
             "| vault work/ | W/R | W/R | - | - | - | - | - |"),
            ("docs/state-contract.md",
             "| Vault `work/` writes | **conductor** (`<work>/work.md`, the sketchbook, opt-in via `work_notes`); "
             "**switch** (out) for `outside-the-repo.md` "
             "| Kivna does not write it; it only recognizes the key |"),
            ("docs/state-contract.md",
             "| Vault `work/` save + push | **the Switch Out flow**, alongside the project "
             "| No other skill commits or pushes the vault repo |"),
            # README/CHANGELOG 0.157.0 note: correct topology and the renamed flag, kept
            # identical between the two files by the release checklist's own rule.
            ("README.md",
             "the `work/` folder inside your vault's existing private "
             "git repo) instead of `docs/work/`."),
            ("README.md",
             "passes them to `measure --carry-file` (a file, never a bare "
             "argument)"),
            ("README.md",
             "`measure` now warns when a source is not "
             "tracked: `prepare` refuses one and a `notes:` source must be tracked in the "
             "vault, while pickup can still read a project record deliberately kept out of "
             "Git with `--preserve`."),
            ("CHANGELOG.md",
             "the `work/` folder inside your vault's existing private "
             "git repo) instead of `docs/work/`."),
            ("CHANGELOG.md",
             "passes them to `measure --carry-file` (a file, never a bare "
             "argument)"),
            ("CHANGELOG.md",
             "`measure` now warns when a source is not "
             "tracked: `prepare` refuses one and a `notes:` source must be tracked in the "
             "vault, while pickup can still read a project record deliberately kept out of "
             "Git with `--preserve`."),
        ):
            with self.subTest(rel=rel, fragment=fragment[:50]):
                self.assertIn(" ".join(fragment.split()), read(rel))


if __name__ == "__main__":
    unittest.main()
