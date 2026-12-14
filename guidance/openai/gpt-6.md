---
profile:
  provider: openai
  family: gpt-6
  version: 2026-12-14
  applicable_models: [gpt-6.3-astra, gpt-6.2-astra, gpt-6.2-sol, gpt-6.1-sol, gpt-6.1-terra, gpt-6-astra, gpt-6-luna]
  official_sources:
    - url: https://developers.openai.com/api/docs/guides/latest-model
      retrieved: 2026-12-14
    - url: https://developers.openai.com/api/docs/models
      retrieved: 2026-12-14
    - url: https://learn.chatgpt.com/docs/models
      retrieved: 2026-12-14
    - url: https://developers.openai.com/api/docs/guides/model-selection
      retrieved: 2026-12-14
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

The 2026-12-14 revision follows the models page and API guide moving to
`gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.1-terra` and `gpt-6-luna`. It rewrites
`tier-roles` and `effort-levels-by-tier`. The API guide at `official_sources[0]`
now covers only `gpt-6.3-astra` and no longer carries the text behind four earlier
clauses (`instructions-outrank-skill-framing`, `astra-asks-before-assuming`,
`skip-tests-for-reversible-low-impact-changes`, `name-the-report-shape`); those
four are replaced by five clauses taken from the page as it now reads
(`keep-existing-prompt`, `task-completion`, `judgment-on-pushback`,
`progress-updates`, `writing-for-others`). The prior version is preserved in
`archive/gpt-6-2026-11-03.md`. `codex-effort-naming-is-separate` is unchanged.

Clauses already covered by `openai/gpt-5-6.md` or `openai/shared.md` and not
contradicted by what the fetched pages say — model suitability over cost,
using native tool/schema mechanisms instead of prompt-prose schemas, and
cache-prefix shaping — are not repeated here. This file holds only what
changes for a GPT-6 job versus a GPT-5.6 one.

```yaml
- id: tier-roles
  applies_when: choosing among gpt-6.3-astra, gpt-6.2-sol, gpt-6.1-terra and gpt-6-luna for a GPT-6 job
  guidance: As of 2026-12-14 the models page lists four flagship models, gpt-6.3-astra, gpt-6.2-sol, gpt-6.1-terra and gpt-6-luna, and the model-selection guide describes them. gpt-6.3-astra is the strongest tier, for complex coding, design and research. gpt-6.2-sol is the general-purpose tier for everyday work such as writing and testing code, drafting documents and multistep workflows. gpt-6.1-terra is the tier for visual reasoning and computer use. gpt-6-luna is the lightest tier, for frequent, bounded tasks such as small file edits, field extraction and routine triage. For most API workflows the guide suggests starting with gpt-6.2-sol at medium reasoning effort, moving up to gpt-6.3-astra for harder, higher-stakes work and down to gpt-6-luna for simple, repetitive tasks, and testing the same inputs across models and reasoning levels. The Codex models page also lists gpt-6.2-astra, gpt-6.1-sol and gpt-6-astra as earlier models. The models page and API guide do not list gpt-6-astra or gpt-6.1-sol, and the API guide names gpt-6.2-astra only as the model to migrate from. gpt-6-sol appears on none of the pages read. Check the models page at dispatch.
  basis: provider-guidance
  source: official_sources[1]; official_sources[3]; official_sources[2]; official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: effort-levels-by-tier
  applies_when: setting reasoning effort for a GPT-6 model, through the API or in Codex
  guidance: The pages read on 2026-12-14 do not list which API reasoning-effort values each GPT-6 model supports, or their defaults. The gpt-6.3-astra guide names only max, in persistent reasoning, which lets Astra work on one task for up to 24 hours, and says that when moving from gpt-6.2-astra the reasoning effort can stay the same. For tasks that need many rounds of testing the model-selection guide suggests persistent reasoning in the Responses API instead of a fixed effort level. gpt-6.3-astra does not support Pro mode or Ultrafast mode. Do not carry the earlier per-model lists (which levels Astra, Sol and Terra accept and their defaults) forward as current; check the models page and the reasoning-effort guide for the chosen model at dispatch. In Codex, the models page suggests starting gpt-6.3-astra and gpt-6-astra at Light, gpt-6.2-sol at the effort the client selects, and gpt-6-luna at High; gpt-6-luna supports efforts up to Max but not Ultra.
  basis: provider-guidance
  source: official_sources[0]; official_sources[3]; official_sources[2]
  evaluation: pending
  review_trigger: effort sweep or source change
- id: codex-effort-naming-is-separate
  applies_when: briefing a Codex CLI job (a kerd:agent Codex partner) rather than a direct API call
  guidance: Codex's own reasoning-effort names (Low, Medium, High, Extra High, Max, and Ultra for automatic subagent delegation) come from a different product surface than the API's none/low/medium/high scale, and are not the same scale. State which surface (API or Codex) a brief's effort setting refers to, and do not map Codex effort names onto the API's effort names or onto Claude's effort levels — they are not equivalent.
  basis: provider-guidance
  source: official_sources[2]
  evaluation: pending
  review_trigger: Codex model/effort naming change or source change
- id: keep-existing-prompt
  applies_when: moving a brief or prompt to gpt-6.3-astra from gpt-6.2-astra or another model
  guidance: Start with the existing prompt. Remove broad formatting, coding-style or frontend-design instructions one at a time, keeping any the application depends on, and compare each change on the same tasks with the production reasoning settings. Keep the conventions, design requirements and output formats the application relies on.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first gpt-6.3-astra pilot or source change
- id: task-completion
  applies_when: briefing a gpt-6.3-astra job that may meet an obstacle
  guidance: Define how the result is verified. If an obstacle arises, it should change approach within scope and continue unless a real constraint requires stopping. Ask it to check with the user before substituting a different result. If only part of the work is blocked, it should finish the rest and explain the gap.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first gpt-6.3-astra pilot or source change
- id: judgment-on-pushback
  applies_when: a gpt-6.3-astra job may be challenged by the user or a reviewer
  guidance: Ask it to evaluate pushback on its merits, which means defending sound reasoning, investigate when unsure, and acknowledge specific mistakes.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first gpt-6.3-astra pilot or source change
- id: progress-updates
  applies_when: a gpt-6.3-astra job runs long enough that a person wants updates
  guidance: The guide's example asks for a brief update about every 60 seconds at a natural pause, and for no routine update when nothing has changed.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first long gpt-6.3-astra job or source change
- id: writing-for-others
  applies_when: a gpt-6.3-astra job writes something another person will read
  guidance: State the audience and the purpose in the brief. Ask it to leave out internal deliberation and background the reader does not need.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first gpt-6.3-astra prose deliverable or source change
```

The pilot must test these as hypotheses against real GPT-6 runs before any
clause is promoted past `pending`; none of them is evaluated yet.
