---
profile:
  provider: openai
  family: gpt-6-3
  version: 2026-12-21
  applicable_models: [gpt-6.3-astra]
  official_sources:
    - url: https://developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/models/gpt-6.3-astra
      retrieved: 2026-12-21
    - url: https://learn.chatgpt.com/docs/models
      retrieved: 2026-12-21
    - url: https://learn.chatgpt.com/docs/long-running-work
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/guides/model-selection
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/guides/reasoning
      retrieved: 2026-12-21
    - url: https://learn.chatgpt.com/docs/whats-new/gpt-63-astra
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/guides/persistent-reasoning
      retrieved: 2026-12-21
    - url: https://developers.openai.com/api/docs/models/gpt-6.2-sol
      retrieved: 2026-12-21
  last_evaluated: null
  supersedes: null
---

# OpenAI GPT-6.3 Astra profile

GPT-6.3 Astra is OpenAI's flagship since 2026-12-11. There is no 6.3 Sol, Terra
or Luna: for GPT-6.2 Sol read the [GPT-6.2 profile](gpt-6-2.md); for GPT-6.1 Terra
and GPT-6 Luna the [GPT-6 profile](gpt-6.md).

OpenAI's guide says to start from the existing prompt and adjust it where a
behavior needs tuning, so this file records only what its 6.3 pages say. They do
not say that the GPT-6 or GPT-6.2 behavior notes still hold. Use a clause from
those profiles on a 6.3 job only when the behavior it describes is seen. One is
kept as a precaution: state Kerd's guardrails and stop conditions as the
operator's direct instructions in the brief, never as background from a skill.
The guide's sample prompts are excerpts from the Codex system prompt, offered as
a starting point, so a Codex job may already have them.

```yaml
- id: when-to-choose-astra
  applies_when: choosing between gpt-6.3-astra and another OpenAI model
  guidance: "OpenAI points Astra at the hardest end-to-end work (complex coding, visual design, research) and GPT-6.2 Sol at everyday work; its model-selection guide starts most API workflows on Sol at medium. Those are the provider's estimates, not Kerd evidence. Give Astra the sources, constraints and checks that define a useful result."
  basis: provider-guidance
  source: official_sources[2]; official_sources[4]
  evaluation: pending
  review_trigger: first matched Astra and Sol comparison on a Kerd job, or source change
- id: effort
  applies_when: setting reasoning effort for a gpt-6.3-astra job
  guidance: "The model page lists low, medium, high, xhigh and max as fixed efforts, not none. The Responses API takes all five; Chat Completions can reject max, and OpenAI says to try xhigh then. The reasoning guide gives medium as the default when effort is omitted, writing about text requests without tools. The migration note says effort can usually stay as it was on GPT-6.2 Astra. For Codex, OpenAI suggests low (shown as Light in the app) for a quick first pass, and max only for the hardest problems. Where the route has an effort control, set it there and record it as requested; an established Codex partner keeps its own setting, and a native default is shown as unset (Kerd's dispatch contract). Don't map it onto a Claude level of the same name."
  basis: provider-guidance
  source: official_sources[1]; official_sources[5]; official_sources[0]; official_sources[2]
  evaluation: pending
  review_trigger: first gpt-6.3-astra effort comparison on a Kerd job, or source change
- id: no-ultra-or-persistent-by-default
  applies_when: a gpt-6.3-astra job could run in Codex's Ultra or Persistent mode
  guidance: "Don't request either for a Kerd job unless the person asks for it. Ultra splits work across Codex's own subagents, which Conductor's staffing grid would not show. Persistent mode keeps iterating without another prompt, can use substantially more tokens and reach usage limits sooner; OpenAI documents turning it on in the ChatGPT desktop app, and in the API it can run up to 24 hours. A Kerd job has a stated stopping point and returns there. That Kerd doesn't use them by default is Kerd's choice; the descriptions are the provider's."
  basis: provider-guidance
  source: official_sources[2]; official_sources[3]; official_sources[0]; official_sources[7]
  evaluation: pending
  review_trigger: the person asks for either mode, or source change
- id: trim-broad-style-instructions
  applies_when: reusing a brief written for an earlier OpenAI model
  guidance: "Try removing broad instructions about formatting, coding style and frontend design, one at a time, comparing on the same task and effort. Keep the project's conventions, design requirements and the output format Kerd relies on, such as a review's verdict line."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first reused brief compared on gpt-6.3-astra, or source change
- id: room-to-disagree
  applies_when: gpt-6.3-astra reviews work, or a finding of its is disputed in a follow-up
  guidance: "Give it room to challenge an assumption the evidence contradicts, the builder's included. When disputing a finding, give the evidence and ask it to judge that on its merits: defend the finding if it holds, look further if unsure, and, if it was wrong, name the specific mistake, withdraw or revise the finding, and update its verdict. Agreement after a pushback is not evidence by itself."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first disputed gpt-6.3-astra review finding, or source change
- id: unattended-completion
  applies_when: a gpt-6.3-astra job runs without anyone watching
  guidance: "Say how to verify the result and leave room to try different approaches within scope. Say that a different result may not be substituted without asking, and that when a blocker affects only part of the job it finishes the rest and reports what it could not complete and why. A Kerd approval boundary is a real stop, not an obstacle to work around, so state it as a rule beside this."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first unattended gpt-6.3-astra job, or source change
- id: progress-updates
  applies_when: someone will read a gpt-6.3-astra job's progress while it runs
  guidance: "Say how often to report and what: the plan up front, then key findings or changes of direction, with no routine update while nothing changes. For a one-shot worker whose result is read only at the end, ask for the final report alone."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first watched gpt-6.3-astra job, or source change
- id: writing-for-others
  applies_when: gpt-6.3-astra writes something for a reader outside the work (a message, a release note, a guide)
  guidance: "Name the audience and purpose, and tell it to separate the context that helps it write from what belongs in the text, leaving out internal deliberation and background the reader doesn't need."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first gpt-6.3-astra text for an outside reader, or source change
- id: context-window-in-codex
  applies_when: a gpt-6.3-astra job in Codex needs a large reading set
  guidance: "Codex gives Astra 272,000 tokens by default, less than GPT-6.2 Sol's 500,000, though the API window is 1,050,000 for both. Codex's model_context_window setting can raise either to 872,000; changing the person's Codex configuration is theirs to approve. Prefer naming the files to read."
  basis: provider-guidance
  source: official_sources[2]; official_sources[1]; official_sources[8]
  evaluation: pending
  review_trigger: first gpt-6.3-astra job that runs out of context, or source change
```

API-only notes, for a Kerd route that calls the API directly (none does today):
$8 / $40 per million input / output tokens, with higher long-context rates for the
whole request above 272,000 input tokens; no Pro or Ultrafast mode; audio input,
and video through the `video_read` tool; persistent reasoning is a beta that
replaces effort rather than adding to it. The guide's section on code-driven
animation is not carried here, because Kerd has no such job.
