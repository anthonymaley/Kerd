"""Switch never recommends or saves a watch item as the next step.
2026-10-07: with TODO.md's Now holding only watch items and Anthony's decisions,
Switch Out saved "keep using Kerd on real work" and Switch In recommended it
(09:58 and 10:44 sittings); Anthony had to ask for options both times. The 11:49
arrival offered a concrete item because the Out before it saved one. This checks
the wording is present, not that a model follows it.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
SWITCH = ROOT / "skills/switch"


def flat(rel):
    return " ".join((SWITCH / rel).read_text(encoding="utf-8").split())


class NothingBuildableWordingTests(unittest.TestCase):
    def test_in_treats_watching_as_not_buildable(self):
        text = flat("references/in.md")
        # First-user round 3 (#4): "can move" in the person's words, not "built".
        self.assertIn("**Watching is not work that can move.**", text)
        self.assertIn("nothing on the list can move yet; it holds things to watch and your decisions", text)
        self.assertIn("then weigh the saved step; only when it can't move either, or is missing, read the Backlog "
                      "section (nothing more);", text)
        # codex-tui 2026-10-07: concrete is not eligible; weigh, never auto-pick.
        self.assertIn("a row the records defer, park or hold is not eligible.", text)
        self.assertIn("the saved next step (a candidate, not the answer)", text)
        self.assertNotIn("Recommend the saved selection when it is a concrete item", text)

    def test_in_keeps_the_grounded_route_for_a_pending_choice(self):
        # codex-tui 2026-10-07: only passive waiting is excluded, not a route that resolves a choice.
        text = flat("references/in.md")
        self.assertIn("stays in Open work and is never recommended; a grounded route to settle a saved choice, "
                      "or a task the person does themselves, can be.", text)
        self.assertIn("Still none: `null`, never an invented item.", text)

    def test_out_never_saves_a_watch_item(self):
        text = flat("references/out.md")
        self.assertIn("So is watching for behaviour in real use, and only waiting for the person to decide", text)
        self.assertIn("select one concrete item from the Backlog or the records that they do not defer, park or hold", text)
        self.assertIn("a grounded route that resolves a pending choice is a concrete item", text)
        self.assertIn("“keep using it and watch” is never the saved next step", text)


if __name__ == "__main__":
    unittest.main()
