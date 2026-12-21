---
profile:
  provider: openai
  family: gpt-6
  version: 2026-12-21
  applicable_models: [gpt-6.3-astra, gpt-6.2-sol, gpt-6.1-terra, gpt-6-luna, gpt-6.2-astra, gpt-6-astra, gpt-6.1-sol]
  official_sources:
    - url: https://developers.openai.com/api/docs/guides/latest-model
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/models
      retrieved: 2026-12-21
    - url: https://learn.chatgpt.com/docs/models
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/guides/model-selection
      retrieved: 2026-12-21
  last_evaluated: null
  supersedes: gpt-6@2026-11-03
---

# OpenAI GPT-6 family profile

GPT-5.6 stays as its own profile (`openai/gpt-5-6.md`); this file does not
supersede it. GPT-6 is a separate current family — brief the two differently
when a job names one specifically, and do not assume a clause here applies to
a GPT-5.6 job or vice versa.

The third source above, `https://learn.chatgpt.com/docs/models`, is where
`https://developers.openai.com/codex/models` redirected (308 Permanent
Redirect) on 2026-09-23. It is the Codex CLI's own model/effort reference and
is distinct from the API guide at `official_sources[0]`.

The 2026-12-21 revision follows the pages' move to gpt-6.3-astra, gpt-6.2-sol,
gpt-6.1-terra and gpt-6-luna as the current models. The earlier ids gpt-6.2-astra,
gpt-6-astra and gpt-6.1-sol are listed only because the Codex models page still
shows them as earlier models; the clauses below describe the current four. It rewrites
`tier-roles`, `effort-levels-by-tier` and `codex-effort-naming-is-separate`, and replaces
`instructions-outrank-skill-framing`, `astra-asks-before-assuming`,
`skip-tests-for-reversible-low-impact-changes` and `name-the-report-shape`, whose
cited text is no longer on the API guide, with clauses that rest on what that guide
now says. The prior version is preserved in `archive/gpt-6-2026-11-03.md`.

Clauses already covered by `openai/gpt-5-6.md` or `openai/shared.md` and not
contradicted by what the fetched pages say — model suitability over cost,
using native tool/schema mechanisms instead of prompt-prose schemas, and
cache-prefix shaping — are not repeated here. This file holds only what
changes for a GPT-6 job versus a GPT-5.6 one.

```yaml
- id: tier-roles
  applies_when: choosing among gpt-6.3-astra, gpt-6.2-sol, gpt-6.1-terra and gpt-6-luna for a GPT-6 job
  guidance: As of 2026-12-21 the models page lists four flagship models. gpt-6.3-astra is the flagship for complex reasoning and coding, and the Codex page positions it for the hardest end-to-end work. gpt-6.2-sol balances intelligence and cost, and the model-selection guide says to start most API workflows with it at medium reasoning effort. gpt-6.1-terra is a fast, efficient model for visual reasoning, precise computer use and clear, natural writing, and the guide points to it for interpreting charts and screenshots. gpt-6-luna is the most efficient, for focused, high-volume tasks, and the guide points to it for small, repeatable work. The Codex page still lists gpt-6.2-astra, gpt-6-astra and gpt-6.1-sol as earlier models; treat a job that names one of them as a reproduction, not a new choice. The guide gives these as starting points from benchmarks and task reviews, so test a choice on the job type before relying on it, and keep the lightest setting that meets the quality bar.
  basis: provider-guidance
  source: official_sources[1]; official_sources[2]; official_sources[3]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: effort-levels-by-tier
  applies_when: setting reasoning effort for a GPT-6 model through the API
  guidance: The models page lists these reasoning levels. gpt-6.3-astra and gpt-6.2-sol - low, medium, high, xhigh and max (no none). gpt-6.1-terra and gpt-6-luna - none, low, medium, high, xhigh and max. The model-selection guide's named starting points are Luna at low for well-scoped bug fixes, Sol at medium for updating existing software and for data analysis, Sol at high for slides and spreadsheets, Astra at xhigh for migrations or high-quality builds and for comparing conflicting studies, Astra at high for complex deliverables, and Terra at low to medium for finding controls or updating records (Sol at high when quality matters most). Moving from gpt-6.2-astra to gpt-6.3-astra, the guide says most other API settings, tools and reasoning effort can stay the same, but gpt-6.3-astra does not support Pro mode (remove mode from the reasoning object) or Ultrafast mode (use service_tier fast, or omit it). Compare any change on the same tasks at the same effort.
  basis: provider-guidance
  source: official_sources[1]; official_sources[3]; official_sources[0]
  evaluation: pending
  review_trigger: effort sweep or source change
- id: codex-effort-naming-is-separate
  applies_when: briefing a Codex CLI job (a kerd:agent Codex partner) rather than a direct API call
  guidance: The Codex page names its levels Light (low in configuration, Low in the CLI), Medium, High and Extra High, with Max and Ultra on some models; Ultra uses subagents for work that can be split into parts, and most tasks need neither Max nor Ultra. It says gpt-6-luna supports up to Max but not Ultra, and suggests Light as a quick first pass for Astra, starting from the client's selected effort for Sol, and High as the Luna starting point. State which surface (API or Codex) a brief's effort setting refers to, and do not map Codex effort names onto the API's level names or onto Claude's effort levels; the pages do not say they are equivalent.
  basis: provider-guidance
  source: official_sources[2]; official_sources[1]
  evaluation: pending
  review_trigger: Codex model/effort naming change or source change
- id: task-completion-verify-and-continue
  applies_when: briefing an unattended or autonomous GPT-6 job, especially gpt-6.3-astra
  guidance: The API guide says to define how the result is verified and give the model room to try different approaches. If its chosen approach hits an obstacle, it should change approach within the task scope and continue, unless the user's instructions, an applicable policy or a genuine technical dependency requires stopping. It should check with the user before substituting a different result, and if a blocker affects only part of the task, finish the rest and explain what it could not complete and why. Provider wording about continuing never expands Kerd's authority; keep Kerd's stop conditions and approval boundaries literal in the brief so they count as the applicable instructions or policy.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: trim-inherited-style-instructions
  applies_when: a GPT-6 brief is built from an earlier-model brief or template carrying broad formatting, coding-style or frontend-design instructions
  guidance: The API guide says to start from the existing prompt and try removing broad instructions about formatting, coding style and frontend design one at a time, keeping the conventions, design requirements and output formats the work relies on, and to compare each change on the same tasks at the production reasoning settings. Where Kerd needs a particular report shape, length or format, state it explicitly rather than relying on a default.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: state-audience-and-purpose
  applies_when: a GPT-6 job turns internal notes or findings into a message, report or handoff for someone else
  guidance: Give the audience and purpose with the request. The API guide says the model should separate context that helps it write from information that belongs in the communication, and leave out background, internal deliberation and anything the reader would not reasonably be meant to see.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: independent-judgment-on-pushback
  applies_when: a person or reviewer challenges a GPT-6 job's result and the follow-up brief carries that challenge
  guidance: The API guide's prompt text asks the model to evaluate a challenge on its merits, defend its reasoning if it still holds, investigate further if unsure, and acknowledge the specific mistake if it was wrong. Say in the brief what new information the challenge adds rather than only asserting that the result is wrong.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
```

The pilot must test these as hypotheses against real GPT-6 runs before any
clause is promoted past `pending`; none of them is evaluated yet.
