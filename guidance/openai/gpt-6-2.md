---
profile:
  provider: openai
  family: gpt-6-2
  version: 2026-12-21
  applicable_models: [gpt-6.2-sol, gpt-6.2-astra]
  official_sources:
    - url: https://developers.openai.com/api/docs/guides/latest-model/gpt-6.2-astra
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/models/gpt-6.2-sol
      retrieved: 2026-12-21
    - url: https://learn.chatgpt.com/docs/models
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/guides/model-selection
      retrieved: 2026-12-21
  last_evaluated: null
  supersedes: null
---

# OpenAI GPT-6.2 profile

GPT-6.2 Sol is OpenAI's current everyday model. GPT-6.2 Astra is the previous
flagship; [GPT-6.3 Astra](gpt-6-3.md) replaced it on 2026-12-11. OpenAI wrote one
prompting guide for both and headed its behavior list “GPT-6.2 Astra behavior”,
so on a Sol job treat a clause here as something to try when the behavior shows.

```yaml
- id: sol-first-for-everyday-work
  applies_when: choosing an OpenAI model for ordinary coding, drafting or multi-source work
  guidance: "OpenAI's model-selection guide starts most API workflows on gpt-6.2-sol at medium, and for higher-quality results on the same work moves up to Sol at a higher effort or to GPT-6.3 Astra. These are provider estimates, not Kerd evidence. In Codex, start with the effort the client selects and adjust to the task. Where the route has an effort control, set it there and record it as requested; an established Codex partner keeps its own setting, and a native default is shown as unset (Kerd's dispatch contract). The API rejects none."
  basis: provider-guidance
  source: official_sources[3]; official_sources[2]; official_sources[1]
  evaluation: pending
  review_trigger: first matched Sol comparison on a Kerd job, or source change
- id: drop-be-concise
  applies_when: reusing a brief written for an earlier OpenAI model on GPT-6.2
  guidance: "6.2 Astra already writes more concisely and directly, so revisit instructions such as 'be concise'. When a report must be complete, say what it has to cover."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6.2 report found too thin, or source change
- id: self-contained-final-answer
  applies_when: a GPT-6.2 job's final report is all the controller or person will read
  guidance: "6.2 can carry shorthand from its reasoning or from other agents into the final answer. Ask for a final report that stands alone: written for someone who saw none of the progress updates, with no working labels or abbreviations carried over."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6.2 report with unexplained shorthand, or source change
- id: proposes-then-waits
  applies_when: a GPT-6.2 job runs unattended or its brief leaves a detail open
  guidance: "When intent is unclear, 6.2 may propose a next step and wait. Say which decisions need the person, and that for the rest it should make a reasonable, reversible assumption, state it and carry on, checking every part of the request before ending. Don't paste the guide's wider sample text, which also invites creating draft PRs: nothing goes outward from a Kerd job without the person's go."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6.2 job returned as a proposal instead of a result, or source change
- id: name-code-conventions
  applies_when: a GPT-6.2 job writes or edits code
  guidance: "Name the project's conventions, the behavior existing callers rely on, what logic to reuse and how narrow the change is. The guide's sample text skips new tests unless they are requested, required by the repo or needed to catch a specific regression, so where the agreed quality bar wants tests, say which."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6.2 code job, or source change
- id: edits-and-outside-readers
  applies_when: a GPT-6.2 job reviews or edits existing text, or drafts for someone outside the work
  guidance: "When editing, ask it to keep the author's content and wording and make only the edits asked for. When drafting for an outside reader, name that reader and give the background they need, since they don't share the person's context."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6.2 edit or outside draft, or source change
- id: final-verification
  applies_when: a complex or long-running GPT-6.2 job must check its own result before returning
  guidance: "Ask it to verify that every part of the request is done. The guide says a higher effort can help it persist through the final checks, so weigh that when choosing effort for the job. Its own check does not replace Kerd's review."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6.2 job returned with an unchecked part, or source change
- id: visual-work-needs-a-reference
  applies_when: a GPT-6.2 job makes a page, interface or other visual work
  guidance: "Specify the imagery and typography, and give a reference where one exists. Where the route can render, ask it to render and refine against that reference. Kerd's diagrams still follow the Visuals skill's tools and theme."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first GPT-6.2 visual job, or source change
```

API-only notes, for a Kerd route that calls the API directly (none does today):
the Responses API appends top-level `instructions` after `input`, so stable
instructions belong in a first `developer` message to be cached; editing earlier
turns drops the model's reasoning items; tool calling needs the Responses API.
GPT-6.2 Sol costs $2 / $10 per million input / output tokens at short context.
