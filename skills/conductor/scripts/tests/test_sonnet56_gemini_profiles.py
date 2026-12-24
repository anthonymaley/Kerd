"""Guards the Sonnet 5.6 and Gemini profiles (0.209.0, 2026-12-22): exact model ownership and
sources, the rows that lead to them, evidence not carried over from Sonnet 5.5, Kerd's stop and
decline rules, which Opus and Sonnet run where, and the Gemini worker route with its limits
(2026-12-24). Each check reads the named row, paragraph or clause. Wording only."""
from pathlib import Path
import re
import unittest

REPO_ROOT = Path(__file__).resolve().parents[4]
GUIDANCE = REPO_ROOT / "skills/conductor/references/guidance"
PROMPTING = "https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/"
GOOGLE = "https://ai.google.dev/gemini-api/docs/"


def raw(name):
    return (GUIDANCE / name).read_text(encoding="utf-8")


def clauses(text):
    body = re.search(r"```yaml\n(- id: .*?)\n```", text, re.S).group(1)
    return {part.split("\n", 1)[0]: part for part in re.split(r"(?m)^- id: ", body)[1:]}


def sources(text):
    return re.findall(r"^    - url: (\S+)$", text.split("---")[1], re.M)


def cited(text, name):
    line = re.search(r"^  source: (.*)$", clauses(text)[name], re.M).group(1)
    urls = sources(text)
    return [urls[int(n)] for n in re.findall(r"official_sources\[(\d+)\]", line)]


class NewProfileTests(unittest.TestCase):
    def setUp(self):
        self.sonnet = raw("anthropic/sonnet-5-6.md")
        self.gemini = raw("google/gemini.md")
        self.page = raw("model-choice.md")

    def row(self, model):
        rows = [line for line in self.page.splitlines() if f"`{model}` |" in line]
        self.assertEqual(len(rows), 1, model)
        return rows[0]

    def paragraph(self, start):
        found = [" ".join(p.split()) for p in self.page.split("\n\n") if p.startswith(start)]
        self.assertEqual(len(found), 1, start)
        return found[0]

    def test_each_profile_owns_its_exact_models(self):
        self.assertIn("applicable_models: [claude-sonnet-5-6]\n", self.sonnet)
        self.assertIn("applicable_models: [gemini-4-carbon, gemini-4-neon, gemini-helium, "
                      "gemini-3.5-flash-lite]\n", self.gemini)
        self.assertIn("provider: google\n", self.gemini)
        self.assertIn("provider: anthropic | openai | google\n", raw("README.md"))

    def test_clauses_are_whole_and_sources_used(self):
        fields = ("applies_when", "guidance", "basis", "source", "evaluation", "review_trigger")
        for name, text in (("sonnet", self.sonnet), ("gemini", self.gemini)):
            used = set()
            for cid, block in clauses(text).items():
                with self.subTest(profile=name, clause=cid):
                    for field in fields:
                        self.assertEqual(len(re.findall(rf"^  {field}: ", block, re.M)), 1, field)
                    self.assertIn("\n  evaluation: pending", block)
                    used.update(cited(text, cid))
            self.assertEqual(used, set(sources(text)))

    def test_consequential_clauses_cite_the_right_page(self):
        self.assertIn(PROMPTING + "prompting-claude-sonnet-5-6", cited(self.sonnet, "effort-recalibrated"))
        self.assertIn("https://code.claude.com/docs/en/model-config", cited(self.sonnet, "safeguard-refusal-not-a-bug"))
        self.assertEqual(cited(self.sonnet, "alias-and-route"),
                         ["https://code.claude.com/docs/en/model-config", "https://code.claude.com/docs/en/sub-agents"])
        self.assertEqual(cited(self.gemini, "choose-the-gemini-model"), [GOOGLE + "choosing-a-model"])
        self.assertIn(GOOGLE + "choosing-a-model", cited(self.gemini, "thinking-level"))
        self.assertEqual(cited(self.gemini, "free-tier-data-use"),
                         [GOOGLE + "whats-new-gemini-" + m for m in ("4-carbon", "4-neon", "helium", "3.6")])

    def test_sonnet_56_does_not_borrow_55_evidence(self):
        self.assertIn("so a 5.5 setting is not proven here, including Kerd's grading readers at medium",
                      clauses(self.sonnet)["effort-recalibrated"])
        self.assertNotIn("basis: kerd-eval", self.sonnet)
        self.assertIn("Not carried over at all:\n`grading-reader-at-medium`", self.sonnet)
        self.assertIn("do not credit Sonnet 5.5's effort checks to it", self.row("claude-sonnet-5-6"))

    def test_kerd_rules_outrank_the_guides_wording(self):
        ask = clauses(self.sonnet)["settle-ambiguity-before-dispatch"]
        self.assertIn("still stop and report anything ambiguous the brief does not cover", ask)
        self.assertIn("Don't add Anthropic's general finish-without-asking prompt", ask)
        for effort in ("low", "medium", "high", "xhigh", "max"):
            agent = " ".join((REPO_ROOT / f"agents/sonnet-{effort}.md").read_text(encoding="utf-8").split())
            self.assertIn("If the brief is ambiguous or cannot be followed as written, stop and report", agent)
        rules = clauses(self.sonnet)["kerd-rules-still-apply"]
        self.assertIn("basis: invariant", rules)
        self.assertIn("don't reword the brief to get past it", rules)
        for name in ("fable-5-1", "fable-5-2", "opus-5-5", "opus-5-6", "sonnet-5-5"):
            with self.subTest(profile=name):
                text = raw(f"anthropic/{name}.md")
                self.assertNotIn("to rephrase", text)
                decline = clauses(text)["decline-goes-to-a-person"]
                self.assertIn("basis: invariant", decline)
                self.assertRegex(decline, "Don't reword the (same )?brief to get past the decline")

    def test_a_flagged_subagent_can_fail(self):
        block = clauses(self.sonnet)["safeguard-refusal-not-a-bug"]
        self.assertIn("Sonnet 5 for cybersecurity or LLM research and Sonnet 5.5 for biology or cryptanalysis", block)
        self.assertIn("fails when switchModelsOnFlag is set to ask each time or no fallback model is available", block)
        self.assertIn("cryptanalysis needs Claude Code 2.1.345 or later", block)
        fable = clauses(raw("anthropic/fable-5-2.md"))["classifier-refusals-and-fallback"]
        self.assertIn("cyber on Opus 4.8, biology or LLM research on Opus 5, cryptanalysis on Fable 5.1", fable)
        self.assertIn("a cyber- or LLM-research-flagged Sonnet 5.5 request can re-run on Sonnet 5",
                      clauses(raw("anthropic/sonnet-5-5.md"))["safeguard-refusal-not-a-bug"])

    def test_sonnet_row_and_alias(self):
        self.assertIn("[Sonnet 5.6](anthropic/sonnet-5-6.md)", self.row("claude-sonnet-5-6"))
        text = self.paragraph("**Which Sonnet `sonnet` runs**")
        self.assertIn("From Claude Code 2.1.354 that is Sonnet 5.6", text)
        self.assertIn("Sonnet 5.5 from 2.1.284 (2026-09-28) through 2.1.353", text)
        self.assertIn("Google Cloud's Agent Platform and Foundry moved to 5.5 at 2.1.332", text)
        self.assertIn("5.5 defaults to high on the API and medium in Claude Code", text)

    def test_opus_alias_by_provider(self):
        for text in (self.paragraph("**Which Opus `opus` runs**"),
                     clauses(raw("anthropic/opus-5-6.md"))["alias-and-route"]):
            self.assertIn("from 2.1.280 on the Anthropic API, Claude Platform on AWS, Bedrock and Google "
                          "Cloud's Agent Platform, and from 2.1.332 on Foundry", text)
            self.assertIn("an allowlist or a fallback can still change it", text)
            self.assertIn("Mantle and some Bedrock regions can keep an earlier Opus", text)
            self.assertIn("a session conducted on Opus 5.5 gets Opus 5.5 workers", text)

    def test_gemini_is_a_worker_with_named_limits(self):
        text = self.paragraph("**Gemini, as a worker.**")
        self.assertIn("never a partner or the conductor", text)
        self.assertIn("it can't run commands in a Kerd job, so Kerd runs the checks", text)
        self.assertIn("(google/gemini.md)", text)
        for model in ("gemini-4-carbon", "gemini-4-neon", "gemini-helium", "gemini-3.5-flash-lite"):
            self.row(model)
        block = clauses(self.gemini)["kerd-route"]
        self.assertIn("every shell command tried was refused, ls included, and a refusal ended the turn", block)
        self.assertIn("web search isn't blocked", block)
        self.assertIn("A plan, design or handoff that someone will use is a deliverable",
                      clauses(self.gemini)["no-reasoning-scaffolding"])
        self.assertIn("never start a Kerd job with an agy command of your own", block)

    def test_any_provider_builds_and_another_reviews(self):
        text = " ".join(raw("model-choice.md").split("## Who delivers and who reviews")[1].split("### Task fit")[0].split())
        self.assertIn("Claude, Codex and Gemini may each build and review", text)
        for rule in ("**Fit first, pass or fail.**", "**Then room.**", "**Hold some back.**",
                     "Undecided means no Gemini for that material.",
                     "In an unattended run every piece is reviewed by another company's model before it counts as done",
                     "**The reviewer comes from another company than the builder**"):
            self.assertIn(rule, text)
        self.assertIn("`unknown` (couldn't be read): no new work", text)
        self.assertIn("Below a fifth of a week left, a provider gets no more builds", text)

    def test_gemini_levels_and_data_use(self):
        levels = clauses(self.gemini)["thinking-level"]
        for text in ("Carbon: low, medium (default), high.", "Neon: low, medium, high (default), xhigh.",
                     "Helium: minimal, low, medium, high (default), xhigh.",
                     "Flash-Lite: minimal (default), low, medium, high."):
            self.assertIn(text, levels)
        facts = " ".join(self.gemini.rsplit("```", 1)[1].split())
        self.assertIn("capped at 32,768 without streaming and 65,536 with it", facts)
        self.assertIn("Carbon $4 / $20, Neon $3 / $15, Helium $1.50 / $7.50, Flash-Lite $0.30 / $2.50", facts)
        data = clauses(self.gemini)["free-tier-data-use"]
        self.assertIn("which covers Helium and Flash-Lite, Google's pricing tables say content is used", data)
        self.assertIn("on the standard paid tier they say it is not", data)
        self.assertIn("Contributor tier, listed for Carbon and Neon, does use it", data)

    def test_replaced_versions_are_archived(self):
        for name, old in (("opus-5-6", "2026-12-21"), ("fable-5-2", "2026-11-12"),
                          ("fable-5-1", "2026-09-27"), ("sonnet-5-5", "2026-10-08")):
            self.assertIn(f"  supersedes: {name}@{old}\n", raw(f"anthropic/{name}.md"))
            self.assertIn(f"  version: {old}\n", raw(f"anthropic/archive/{name}-{old}.md"))
        self.assertIn("  version: 2026-09\n", raw("anthropic/archive/shared-2026-09.md"))
        self.assertIn("  supersedes: gemini-current@2026-12-22\n", self.gemini)
        self.assertIn("  version: 2026-12-22\n", raw("google/archive/gemini-current-2026-12-22.md"))


if __name__ == "__main__":
    unittest.main()
