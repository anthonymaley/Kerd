---
profile:
  provider: openai
  family: gpt-6
  version: 2026-11-30
  applicable_models: [gpt-6-astra, gpt-6-sol, gpt-6.1-sol, gpt-6.1-terra, gpt-6-luna, gpt-6.2-astra, gpt-6.2-sol]
  official_sources:
    - url: https://developers.openai.com/api/docs/guides/latest-model
      retrieved: 2026-11-30
    - url: https://developers.openai.com/api/docs/models
      retrieved: 2026-11-30
    - url: https://learn.chatgpt.com/docs/models
      retrieved: 2026-11-30
    - url: https://developers.openai.com/api/docs/guides/model-selection
      retrieved: 2026-11-30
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

The 2026-11-03 revision rewrites `tier-roles` and `effort-levels-by-tier` for
`gpt-6.1-sol` and `gpt-6.1-terra`, which the models page and the API guide now list. The
prior version is preserved in `archive/gpt-6-2026-09.md`. No other clause changed.

The 2026-11-30 revision adds `gpt-6.2-astra` and `gpt-6.2-sol` and rewrites `tier-roles`
and `effort-levels-by-tier` to match the models page, the API guide, the model-selection
guide and the Codex models page as read that day. The prior version is preserved in
`archive/gpt-6-2026-11-03.md`. No other clause changed. The pages do not mention
`gpt-6-astra`, `gpt-6-sol` or `gpt-6.1-sol` as superseded; they are kept in
`applicable_models` for jobs that name them.

Clauses already covered by `openai/gpt-5-6.md` or `openai/shared.md` and not
contradicted by what the fetched pages say — model suitability over cost,
using native tool/schema mechanisms instead of prompt-prose schemas, and
cache-prefix shaping — are not repeated here. This file holds only what
changes for a GPT-6 job versus a GPT-5.6 one.

```yaml
- id: tier-roles
  applies_when: choosing among gpt-6.2-astra, gpt-6.2-sol, gpt-6.1-terra and gpt-6-luna for a GPT-6 family job
  guidance: As of 2026-11-30 the models page lists four flagship models, and the API guide names gpt-6.2-astra and gpt-6.2-sol as the latest. gpt-6.2-astra is for the most demanding tasks. gpt-6.2-sol is for complex work at lower cost, and the model-selection guide says to start most API workflows with it at medium reasoning effort. gpt-6.1-terra is for interpreting visuals such as charts and screenshots. gpt-6-luna is for small, repeatable tasks. For software engineering, data analysis, deliverable creation, computer use and research decisions, the model-selection guide ranks the four in the order Astra, Sol, Terra, Luna. It says to run the same inputs through different models and settings and to choose the lightest setting that meets the quality bar. The Codex models page recommends the same four roles (gpt-6.2-sol for everyday coding). It also lists gpt-6-astra and gpt-6.1-sol as Codex IDs. The API models page and the model-selection guide do not list gpt-6-astra, gpt-6-sol or gpt-6.1-sol.
  basis: provider-guidance
  source: official_sources[1]; official_sources[0]; official_sources[3]; official_sources[2]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: effort-levels-by-tier
  applies_when: setting reasoning effort for a GPT-6 family model through the API
  guidance: The models page lists low, medium, high, xhigh and max for gpt-6.2-astra and gpt-6.2-sol, and none, low, medium, high, xhigh and max for gpt-6.1-terra and gpt-6-luna. The API guide says to start new integrations at medium and to switch a request that used none or minimal to low. The model-selection guide gives these starting points - gpt-6-luna at low for small edits and field extraction with a clear expected result, and at extra high for problems with clear constraints; gpt-6.1-terra at medium for operating desktop apps and focused fixes that can be checked; gpt-6.2-sol at medium for bug fixes and features in existing code, and at extra high for multistep work that needs testing and revision; gpt-6.2-astra at low for turning a clear brief into finished work, at medium for complex projects where the approach changes, and at extra high for open-ended problems with trade-offs. Compare settings rather than assuming minimal maps onto low. The pages give no level list for gpt-6-astra, gpt-6-sol or gpt-6.1-sol, so check the models page at dispatch for those.
  basis: provider-guidance
  source: official_sources[1]; official_sources[0]; official_sources[3]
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
  applies_when: briefing a gpt-6-astra job, especially an unattended one
  guidance: Astra is more likely than earlier models to stop and ask for clarification where they would have assumed. Autonomous continuation is something a prompt can ask for, not its default. For unattended work, put the facts it would otherwise ask about into the brief, and state which gaps it may resolve itself and which must come back. Provider guidance that asks it to act without pausing never expands Kerd's authority; keep stop conditions and approval boundaries literal.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: skip-tests-for-reversible-low-impact-changes
  applies_when: the brief covers a reversible, low-impact change
  guidance: The guide's recommended prompt text tells GPT-6 not to write tests for reversible, low-impact changes that mirror the implementation. Do not copy that line into a Kerd brief whose agreed quality bar wants tests; where tests are wanted, say which ones.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
- id: name-the-report-shape
  applies_when: the deliverable is prose or a report, not code
  guidance: Astra tends toward detailed, formatted answers (lists, tables, Markdown) and can repeat phrases across sessions. State the report shape Kerd wants, including length and whether formatting is welcome, as an explicit instruction in the brief rather than relying on its default.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6 pilot or source change
```

The pilot must test these as hypotheses against real GPT-6 runs before any
clause is promoted past `pending`; none of them is evaluated yet.
