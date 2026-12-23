"""Private working notes (work_notes): a public project's repo can stay public
while Conductor's sketchbooks move to a private vault repo. This pins the
conductor-side half of that fixed contract: the sketchbook paragraph and the
default record location both carry the `work_notes` conditional, without
losing the docs/work/ default they replace only when the key is set. This
checks presence of the wording, not that a model follows it.
"""
from pathlib import Path
import unittest

REPO = Path(__file__).resolve().parents[4]
# One copy of the location rule, in the start guide's sketchbook section.
START = REPO / "skills" / "conductor" / "references" / "start.md"
EXECUTION = REPO / "skills" / "conductor" / "references" / "execution.md"
STAFFING = REPO / "skills" / "conductor" / "references" / "orchestration.md"


def flat(text):
    return " ".join(text.split())


class PrivateNotesWordingTests(unittest.TestCase):
    def setUp(self):
        self.start = START.read_text(encoding="utf-8")
        self.prose = flat(self.start)

    def test_sketchbook_section_carries_the_conditional(self):
        self.assertLess(self.start.index("### The sketchbook"), self.start.index("`kivna/vault.json` carries"))
        self.assertIn(
            "`docs/work/<work>/work.md`, or `<notes root>/<work>/work.md`, pointed to as "
            "`notes:<work>/work.md`, when `kivna/vault.json` carries `\"work_notes\": \"vault\"`; "
            "use a suitable record the project already has.", self.prose)
        # The drawings and evidence go where the sketchbook goes, private repo included.
        self.assertIn(
            "Drawings, drafts, evidence and every other working paper go in that same place, so "
            "private notes stay in the private repo; without the vault setting they are committed "
            "with the project.", self.prose)
        self.assertIn("never a whole prompt or conversation", self.prose)
        self.assertIn(
            "Agent's full requests and their routing stay in Agent's own private records, always. A "
            "native helper's full prompt stays in the host's history unless it is safe to keep beside "
            "the work.", flat(STAFFING.read_text(encoding="utf-8")))

    def test_git_commands_name_the_repo_by_literal_path(self):
        # Rehearsal and concert alike; the guard asks rather than refusing outright.
        # The full rule is in the concert guide; the start guide keeps the short form.
        self.assertIn("Name a repo by its literal path in any git command that changes it", self.prose)
        self.assertIn(
            "Wherever Conductor runs a git command that changes a repo, in rehearsal or "
            "the concert, name the repo by its literal absolute path (`git -C /abs/path …`), "
            "never a repo or command held in a shell variable (`cd $W`, `$G add`): a git "
            "guard such as overtone's cannot read where it points, so it asks, and an ask "
            "nobody answers within 30 s refuses the command.",
            flat(EXECUTION.read_text(encoding="utf-8")),
        )


if __name__ == "__main__":
    unittest.main()
