---
profile:
  provider: anthropic
  family: opus-5-6
  version: 2026-12-22
  applicable_models: [claude-opus-5-6]
  official_sources:
    - url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6
      retrieved: 2026-12-21
    - url: https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6
      retrieved: 2026-12-21
    - url: https://platform.claude.com/docs/en/models/opus-5-6/overview
      retrieved: 2026-12-21
    - url: https://code.claude.com/docs/en/model-config
      retrieved: 2026-12-22
    - url: https://code.claude.com/docs/en/sub-agents
      retrieved: 2026-12-22
  last_evaluated: null
  supersedes: opus-5-6@2026-12-21
---

# Claude Opus 5.6 profile

Local interpretation for pilot use. Anthropic's guide says to keep prompts that
work on Opus 5.5 and change them only where a behavior it describes is seen, so
this file records only what differs from the [Opus 5.5 profile](opus-5-5.md);
5.5's clauses still hold for 5.6 unless a clause here replaces one, except its
measured evidence (one code-review effort comparison, a frontend trial, a fan-out budget experiment), which is not
credited to 5.6. The guide's sample prompts are written for applications that
call the API; Claude Code builds its own requests, so on Kerd's native route
(`kerd:opus-<effort>` agents) they are brief wording to try when the behavior
shows, never text pasted into every brief. The 2026-12-22 version corrects the
`alias-and-route` clause only (prior version in `archive/`).

```yaml
- id: effort-recalibrated
  applies_when: briefing any claude-opus-5-6 job
  guidance: "Effort names are the same five as Opus 5.5 and the default is still medium, but a level does not give the same amount of thinking as on 5.5. Start at medium, set it explicitly, and don't carry a 5.5 setting chosen from 5.5's single code-review effort comparison across as proven. Test several levels on a Kerd job type, low included, comparing quality, tokens and cost per task, before adopting one."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first opus-5-6 effort comparison on a Kerd job, or source change
- id: research-reads-more
  applies_when: a claude-opus-5-6 job reads documents, searches or scans records rather than writing code (weekly review readers, real-use scans, source reads for a profile)
  guidance: "5.6 can read more than 5.5 and more than the task needs. When a non-coding job's reads look wider than its question, add the guide's sentence to the brief: keep each tool output small, use narrow search terms, print only the lines or section needed, widen only if the first look misses, and remember the reader sees only the final answer. The provider measured 10-33% lower cost on document and research tasks and slightly lower scores on web research, so check the findings still hold; never add it to coding jobs."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first opus-5-6 reader job whose reads exceed its question, or source change
- id: plan-before-tools
  applies_when: claude-opus-5-6 conducts a session, or a 5.6 job's progress is shown to the person
  guidance: "In agentic coding 5.6 can start calling tools before saying what it plans. Conductor already requires an entry update before substantive work and a short line when work changes direction; a 5.6 conducting session keeps to that, and a 5.6 player brief that reports to the person asks for one or two sentences of plan first. The provider measured about 10% more output tokens for it."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first 5.6 conducting session or player observed acting before its plan line, or source change
- id: caution-and-other-agents-warnings
  applies_when: a claude-opus-5-6 job pauses over a minor side effect, asks permission the brief already gave, or treats another agent's warning or an earlier plan as a rule and leaves the work unfinished
  guidance: "5.6 can be more cautious than needed. When that is seen, tell it that warnings from other agents, notes and its own earlier plans are things to check, not rules, and to finish the asked work, reporting minor side effects instead of stopping. Don't add the guide's wider text by default: in the provider's testing it also made the model follow some system and tool instructions less and disrupt other agents' work slightly more, and Kerd depends on players stopping at approvals and leaving other players' files alone. Kerd's approval boundaries stay stated as rules in the brief, and the controller still enforces them."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first unnecessary check-in or unfinished-from-caution return on opus-5-6, or source change
- id: slow-commands
  applies_when: a claude-opus-5-6 job runs tests, builds or scripts
  guidance: "5.6 can spend a long time running tests, builds and scripts. Kerd's rule already sends CI, deploys and test runs over about a minute to a background worker. For a player that must run them itself, the brief asks it to split independent slow commands and run them together, keep check scripts to about a minute unless a reliable answer needs longer, and still run every check it normally would. The provider's measured gain (about 15%) came from a mid-conversation reminder after each slow command, which Kerd's native route cannot send; text in the brief up front gained about 8%."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first opus-5-6 player whose run time is dominated by its own commands, or source change
- id: concise-writing
  applies_when: a claude-opus-5-6 job writes something a person will rely on as the full record (a paper, a review, a findings list, a sketchbook entry)
  guidance: "5.6 writes more concisely than 5.5 and in rare cases too tersely for detailed work. When a written result must be complete, say in the brief that the reader uses it as the full record and won't re-read the sources, so nothing may be left out, keeping any summary short. Don't add it by default: the provider measured 25-35% longer and 15-25% more expensive replies. Drop any old style rule that tells the model to cut grammar for brevity; the provider found writing easier to follow without such rules."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first opus-5-6 written result found missing material points, or source change
- id: word-limits-overrun
  applies_when: a claude-opus-5-6 brief sets a strict word or character limit (a release note line, a description capped at 1,024 characters, a picker label)
  guidance: "5.6 can go slightly over a stated limit. For a strict one, ask it to aim for about 70% of the limit, or just under it when editing the person's own text, and check the length in code before using the result; release_check.py already refuses an over-long skill description."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first opus-5-6 output over a strict Kerd limit, or source change
- id: work-out-numbers
  applies_when: a claude-opus-5-6 job at low or medium effort gives a number as its answer (days since a review, token counts, a date's due day)
  guidance: "At low or medium effort 5.6 occasionally skips steps and miscalculates a bare number. Ask it to work the calculation out step by step, in thinking or with a tool, even when only the number is wanted; prefer computing Kerd's own date and count arithmetic in a script."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first wrong number from an opus-5-6 job, or source change
- id: blocks-under-bullets
  applies_when: a claude-opus-5-6 job writes Markdown lists that end a bullet with a quote or code block, especially through a tool (records, sketchbooks, PR text)
  guidance: "5.6 can leave such a block unindented and split the list. When seen, tell it to indent a quote or code block under the bullet it belongs to."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first split list in an opus-5-6 written record, or source change
- id: visuals-simple-unless-asked
  applies_when: briefing claude-opus-5-6 for visual work (a diagram, a page, an illustration)
  guidance: "5.6 keeps visual work simple unless asked for more; the provider found even 'Make visuals look better.' in the request improved most visuals, at 15-40% more output tokens and noticeably longer runs. Kerd's diagrams follow the Visuals skill's tools and theme, so add it only when a plain result falls short, and keep the opus-5-5 named-avoid-list practice for frontend briefs (5.6's own defaults are untested here)."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first opus-5-6 visual brief, or source change
- id: time-estimates-assume-the-model
  applies_when: a claude-opus-5-6 job estimates how long work will take (a queue ETA, a plan's timeline)
  guidance: "5.6 estimates its own work's duration with no prompt change, but usually assumes the model does the work and can leave out waiting periods. When the estimate covers the person's steps, a review round, CI or a release, say who does each part and ask for the waits too; an ETA shown to the person stays rough."
  basis: provider-guidance
  source: official_sources[1]
  evaluation: pending
  review_trigger: first opus-5-6 estimate that leaves out human or waiting time, or source change
- id: refusal-categories
  applies_when: writing a claude-opus-5-6 brief that touches biology, LLM development, cryptography or math research, or asks for the model's rationale
  guidance: "5.6 refuses more than 5.5 in biology, in 'frontier_llm' (specific aspects of LLM development such as pretraining research; the provider says agentic coding and ordinary AI/ML work should be unaffected) and in cryptography and math research that might indirectly help break widely used cryptography, including some benign work. Reasoning extraction is refused too, so when the brief is first written, ask for any rationale in the model's own words, never a verbatim reasoning dump. A 5.6 model told about its own refusal may call it mistaken; the provider's note on describing a refusal applies to API routes that continue the conversation."
  basis: provider-guidance
  source: official_sources[1]
  evaluation: pending
  review_trigger: first opus-5-6 refusal on a Kerd job, or source change
- id: decline-goes-to-a-person
  applies_when: a delegated claude-opus-5-6 job declines or refuses the work
  guidance: "Don't reword the same brief to get past the decline, and don't argue with it; report it as the job's result for a person to decide. This is Kerd policy, not provider guidance."
  basis: invariant
  source: Kerd authority rule (a decline is the person's to decide; Conductor's delegated-job rules)
  evaluation: pending
  review_trigger: a Kerd authority-rule change
- id: alias-and-route
  applies_when: dispatching a kerd:opus-<effort> job or reporting which Opus ran
  guidance: "Kerd's opus agents ask for the opus alias. Claude Code resolves it to Opus 5.6 from 2.1.354 on the Anthropic API, Claude Platform on AWS, Bedrock, Google Cloud and Foundry (set by the gateway in Claude apps gateway sessions); Mantle and some Bedrock regions can keep an earlier Opus. Through 2.1.353 it was Opus 5.5: from 2.1.280 on the Anthropic API, Claude Platform on AWS, Bedrock and Google Cloud's Agent Platform, and from 2.1.332 on Foundry. When the main conversation itself runs an Opus, the job normally starts on that same version, so a session conducted on Opus 5.5 gets Opus 5.5 workers; an allowlist or a fallback can still change it. ANTHROPIC_DEFAULT_OPUS_MODEL or a full model ID pins another version, an availableModels allowlist can substitute the newest allowed version, and with fast mode on a session defaulting to 5.6 can start on 5.5. The dispatch contract in model-jobs.md (Prepare work the chosen model can do well) still governs: an allowlist that permits no Opus runs the inherited model, and a forced subagent model makes native dispatch non-compliant. Record the requested alias and the observed model from job_evidence.py separately, never the alias as the model, and read the profile for the model that ran."
  basis: provider-guidance
  source: official_sources[3]; official_sources[4]
  evaluation: pending
  review_trigger: a Claude Code alias change or source change
```

API-only differences, for a Kerd route that calls the Messages API directly
(none does today): 30-day data retention is required unless the organization is
eligible for zero data retention; editing earlier turns that carry thinking
blocks returns a 400 error by default; structured outputs can stop with
`schema_enforcement_failed`, and most nonstandard schema keywords (such as
`nullable`) return a 400 error; thinking summaries arrive after the reasoning
rather than streamed; 5.6's thinking blocks do not carry over to other models or
accounts; compaction summaries are longer (16,000 `max_tokens` at least, 64,000
at xhigh or max); the extended batch output header has no effect. Prices match
Opus 5.5 ($4 / $20 per million input / output tokens; cache reads 5% of input).

Kerd-owned example delta from the opus-5-5 rendering:

```yaml
# native Claude Code dispatch (the Agent call names both keys)
subagent_type: kerd:opus-medium
model: opus          # usually claude-opus-5-6 from Claude Code 2.1.354 (see alias-and-route); record the observed model
```

```yaml
# API route
model: claude-opus-5-6
effort: medium       # same name as 5.5's default, recalibrated: test before adopting
```
