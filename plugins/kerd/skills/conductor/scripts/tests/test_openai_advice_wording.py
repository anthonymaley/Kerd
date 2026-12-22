"""Guards Conductor's OpenAI advice (0.193.2, 2026-11-12). The model-choice page said "GPT-6
has no Terra tier" while the catalogue's 2026-11-03 GPT-6 profile lists GPT-6.1 Sol and
GPT-6.1 Terra; main's shipped profile was still the September one. The page is also read
from the catalogue copy (guidance/ at that branch's root, cached outside the skill), where
links that leave the guidance folder lead nowhere. Since 2026-12-21 the featured models are
GPT-6.3 Astra, GPT-6.2 Sol, GPT-6.1 Terra and GPT-6 Luna, each with a profile. Wording only."""
from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parents[4]
GUIDANCE = REPO_ROOT / "skills/conductor/references/guidance"


def read(path):
    return " ".join(path.read_text(encoding="utf-8").split())


class OpenAIAdviceTests(unittest.TestCase):
    def setUp(self):
        self.page = read(GUIDANCE / "model-choice.md")

    def test_no_terra_claim_is_gone(self):
        self.assertNotIn("no Terra", self.page)
        for name in ("gpt-6", "gpt-6-2", "gpt-6-3"):
            self.assertNotIn("no GPT-6 Terra", read(GUIDANCE / f"openai/{name}.md"))

    def test_rows_match_the_profile_tiers(self):
        lines = (GUIDANCE / "model-choice.md").read_text(encoding="utf-8").splitlines()
        for model, name in (("gpt-6.3-astra", "gpt-6-3"), ("gpt-6.2-sol", "gpt-6-2"),
                            ("gpt-6.1-terra", "gpt-6"), ("gpt-6-luna", "gpt-6")):
            with self.subTest(model=model):
                rows = [line for line in lines if f"`{model}` |" in line]
                self.assertEqual(len(rows), 1)
                self.assertIn(f"(openai/{name}.md)", rows[0])
        for model in ("gpt-6.2-astra", "gpt-6-astra", "gpt-6.1-sol", "gpt-6-sol"):
            with self.subTest(earlier=model):
                self.assertNotIn(f"`{model}` |", self.page)
                self.assertIn(f"(`{model}`", self.page)

    def test_each_profile_owns_its_models_and_clauses(self):
        expected = {
            "gpt-6-3": ({"gpt-6.3-astra"}, "null",
                        {"when-to-choose-astra", "effort", "no-ultra-or-persistent-by-default",
                         "room-to-disagree", "unattended-completion"}),
            "gpt-6-2": ({"gpt-6.2-sol", "gpt-6.2-astra"}, "null",
                        {"sol-first-for-everyday-work", "self-contained-final-answer",
                         "proposes-then-waits", "name-code-conventions", "edits-and-outside-readers",
                         "final-verification", "visual-work-needs-a-reference"}),
            "gpt-6": ({"gpt-6-astra", "gpt-6-sol", "gpt-6.1-sol", "gpt-6.1-terra", "gpt-6-luna"},
                      "gpt-6@2026-11-03",
                      {"tier-roles", "effort-levels-by-tier", "codex-effort-naming-is-separate",
                       "instructions-outrank-skill-framing"}),
        }
        for name, (models, supersedes, clauses) in expected.items():
            with self.subTest(profile=name):
                _, header, body = (GUIDANCE / f"openai/{name}.md").read_text(encoding="utf-8").split("---\n", 2)
                listed = re.search(r"applicable_models: \[(.*)\]", header).group(1).split(", ")
                self.assertEqual(sorted(listed), sorted(models))
                self.assertIn("version: 2026-12-21\n", header)
                self.assertIn(f"supersedes: {supersedes}\n", header)
                self.assertLessEqual(clauses, set(re.findall(r"^- id: (\S+)$", body, re.M)))
                sources = header.count("- url: ")
                for index in re.findall(r"official_sources\[(\d+)\]", body):
                    self.assertLess(int(index), sources)

    def test_consequential_clauses_keep_their_substance_and_source(self):
        """Pins the points the 2026-12-21 reviews corrected; a wording guard, not proof of truth."""
        cases = (
            ("gpt-6-3", "effort", ("Chat Completions can reject max", "Kerd's dispatch contract"), "docs/guides/reasoning"),
            ("gpt-6-3", "unattended-completion", ("approval boundary is a real stop, not an obstacle",), "latest-model/gpt-6.3-astra"),
            ("gpt-6-3", "room-to-disagree", ("withdraw or revise the finding",), "latest-model/gpt-6.3-astra"),
            ("gpt-6-2", "sol-first-for-everyday-work", ("Kerd's dispatch contract",), "docs/guides/model-selection"),
            ("gpt-6-2", "proposes-then-waits", ("nothing goes outward from a Kerd job without the person's go",), "latest-model/gpt-6.2-astra"),
            ("gpt-6-2", "final-verification", ("higher effort can help", "does not replace Kerd's review"), "latest-model/gpt-6.2-astra"),
            ("gpt-6", "codex-effort-naming-is-separate", ("starting Luna at high", "none through max"), "docs/guides/reasoning"),
        )
        for name, clause, fragments, source in cases:
            with self.subTest(profile=name, clause=clause):
                text = (GUIDANCE / f"openai/{name}.md").read_text(encoding="utf-8")
                block = re.search(rf"^- id: {clause}$(.*?)(?=^- id: |^```)", text, re.M | re.S).group(1)
                for fragment in fragments:
                    self.assertIn(fragment, block)
                urls = re.findall(r"- url: (\S+)", text)
                cited = [urls[int(n)] for n in re.findall(r"official_sources\[(\d+)\]", block)]
                self.assertTrue(any(url.endswith(source) for url in cited), cited)

    def test_profile_keeps_its_prior_versions(self):
        self.assertIn("version: 2026-11-03", read(GUIDANCE / "openai/archive/gpt-6-2026-11-03.md"))
        self.assertIn("there is no GPT-6 Terra", read(GUIDANCE / "openai/archive/gpt-6-2026-09.md"))

    def test_links_stay_inside_the_guidance_folder(self):
        raw = (GUIDANCE / "model-choice.md").read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)#]+)", raw):
            if target.startswith("http"):
                continue
            with self.subTest(target=target):
                self.assertFalse(target.startswith("../"), target)
                self.assertTrue((GUIDANCE / target).exists(), target)

    def test_conductor_guides_named_in_words(self):
        for fragment in ("“Plan independent review from the pairing” in Conductor's orchestration guide",
                         "“Prepare work the chosen model can do well” in Conductor's `references/model-jobs.md`",
                         "“One visible startup view” in Conductor's `references/orchestration.md`"):
            self.assertIn(fragment, self.page)
        for heading in ("### Plan independent review from the pairing", "## One visible startup view"):
            self.assertIn(heading, (REPO_ROOT / "skills/conductor/references/orchestration.md").read_text(encoding="utf-8"))
        self.assertIn("## Prepare work the chosen model can do well",
                      (REPO_ROOT / "skills/conductor/references/model-jobs.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
