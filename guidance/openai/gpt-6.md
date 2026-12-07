---
profile:
  provider: openai
  family: gpt-6
  version: 2026-12-07
  applicable_models: [gpt-6.2-astra, gpt-6.2-sol, gpt-6-astra, gpt-6-sol, gpt-6.1-sol, gpt-6.1-terra, gpt-6-luna]
  official_sources:
    - url: https://developers.openai.com/api/docs/guides/latest-model
      retrieved: 2026-12-07
    - url: https://developers.openai.com/api/docs/models
      retrieved: 2026-12-07
    - url: https://learn.chatgpt.com/docs/models
      retrieved: 2026-12-07
    - url: https://developers.openai.com/api/docs/guides/model-selection
      retrieved: 2026-12-07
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

The 2026-12-07 revision rewrites `tier-roles`, `effort-levels-by-tier`, `astra-asks-before-assuming`,
`skip-tests-for-reversible-low-impact-changes` and `name-the-report-shape` for gpt-6.2-astra and
gpt-6.2-sol; the prior version is preserved in `archive/gpt-6-2026-11-03.md`.

The 2026-11-03 revision rewrote `tier-roles` and `effort-levels-by-tier` for
`gpt-6.1-sol` and `gpt-6.1-terra`, which the models page and the API guide now list. The
prior version is preserved in `archive/gpt-6-2026-09.md`. No other clause changed.

Clauses already covered by `openai/gpt-5-6.md` or `openai/shared.md` and not
contradicted by what the fetched pages say — model suitability over cost,
using native tool/schema mechanisms instead of prompt-prose schemas, and
cache-prefix shaping — are not repeated here. This file holds only what
changes for a GPT-6 job versus a GPT-5.6 one.

```yaml
- id: tier-roles
  applies_when: choosing among gpt-6.2-astra, gpt-6.2-sol, gpt-6.1-terra and gpt-6-luna for a GPT-6 family job
  guidance: As of 2026-12-07 the models page lists four flagship models: gpt-6.2-astra for the most demanding tasks, gpt-6.2-sol for complex work at lower cost, gpt-6.1-terra and gpt-6-luna. The model-selection guide says to start most API workflows with gpt-6.2-sol at medium reasoning effort, use gpt-6.2-astra for demanding engineering or analysis, gpt-6-luna for small repeatable tasks and gpt-6.1-terra to interpret charts and screenshots, and ranks them Astra, Sol, Terra, Luna in strength across work types. The latest-model guide covers only gpt-6.2-astra and gpt-6.2-sol and does not mention gpt-6-astra, gpt-6.1-sol or gpt-6-sol; the Codex models page still lists gpt-6-astra and gpt-6.1-sol as selectable models. Confirm the exact model ID on the models page at dispatch, and compare candidates on the same inputs and effort.
  basis: provider-guidance
  source: official_sources[1]; official_sources[0]; official_sources[2]; official_sources[3]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: effort-levels-by-tier
  applies_when: setting reasoning effort for a gpt-6.2-astra or gpt-6.2-sol model through the API
  guidance: The latest-model guide says to start a new integration at medium, and to use low where a job used none or minimal; it sets the level with reasoning.effort (Responses API) or reasoning_effort (Chat Completions). Compare results rather than assuming minimal maps onto low. The guide does not list which levels each model supports, so check the models page at dispatch for gpt-6.1-terra, gpt-6-luna and any other GPT-6 model, and do not assume the supports-none rule of earlier GPT-6 models carries to the 6.2 models.
  basis: provider-guidance
  source: official_sources[0]; official_sources[1]
  evaluation: pending
  review_trigger: effort sweep or source change
- id: codex-effort-naming-is-separate
  applies_when: briefing a Codex CLI job (a kerd:agent Codex partner) rather than a direct API call
  guidance: Codex's own reasoning-effort names (Low, Medium, High, Extra High, Max, and Ultra for automatic subagent delegation) come from a different product surface than the API's none/low/medium/high scale, and are not the same scale. State which surface (API or Codex) a brief's effort setting refers to, and do not map Codex effort names onto the API's effort names or onto Claude's effort levels — they are not equivalent.
  basis: provider-guidance
  source: official_sources[2]
  evaluation: pending
  review_trigger: Codex model/effort naming change or source change
- id: instructions-outrank-skill-framing
  applies_when: a GPT-6 brief carries Kerd guardrails, authority, or stop conditions
  guidance: The guide's recommended prompt text tells GPT-6 that the user's instructions take precedence over guidance provided in a skill. Present Kerd's guardrails and stop conditions as the operator's direct instructions in the brief text itself, not as advisory background attributed to an embedded skill, so GPT-6 does not rank them below the task instructions.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: astra-asks-before-assuming
  applies_when: briefing a gpt-6.2-astra job, especially an unattended one
  guidance: The latest-model guide says that when intent is unclear Astra may propose a next step and wait for confirmation, and recommends prompting it to make reasonable, reversible assumptions, state them and keep working. For unattended work, put the facts it would otherwise ask about into the brief, and state which gaps it may resolve itself and which must come back. Provider guidance that asks it to act without pausing never expands Kerd's authority; keep stop conditions and approval boundaries literal.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: skip-tests-for-reversible-low-impact-changes
  applies_when: briefing a gpt-6.2-astra coding job
  guidance: The latest-model guide's coding prompt says to skip new tests unless requested, required by the repo, or needed to catch a specific regression existing tests would miss. Do not copy that line into a Kerd brief whose agreed quality bar wants tests; where tests are wanted, say which ones.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: name-the-report-shape
  applies_when: the deliverable is prose or a report, not code, on a gpt-6.2-astra job
  guidance: The latest-model guide says Astra is more concise and direct by default than earlier models and suggests revisiting instructions such as be concise when migrating. State the report shape Kerd wants, including length and whether formatting is welcome, as an explicit instruction in the brief rather than relying on its default, and drop inherited brevity lines unless they still match the wanted shape.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
```

The pilot must test these as hypotheses against real GPT-6 runs before any
clause is promoted past `pending`; none of them is evaluated yet.
