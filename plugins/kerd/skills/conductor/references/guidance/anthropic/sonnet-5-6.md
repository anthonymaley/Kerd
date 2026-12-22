---
profile:
  provider: anthropic
  family: sonnet-5-6
  version: 2026-12-22
  applicable_models: [claude-sonnet-5-6]
  official_sources:
    - url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-sonnet-5-6
      retrieved: 2026-12-22
    - url: https://platform.claude.com/docs/en/models/sonnet-5-6/whats-new-sonnet-5-6
      retrieved: 2026-12-22
    - url: https://platform.claude.com/docs/en/models/sonnet-5-6/overview
      retrieved: 2026-12-22
    - url: https://platform.claude.com/docs/en/build-with-claude/effort
      retrieved: 2026-12-22
    - url: https://code.claude.com/docs/en/model-config
      retrieved: 2026-12-22
    - url: https://code.claude.com/docs/en/sub-agents
      retrieved: 2026-12-22
  last_evaluated: null
  supersedes: null
---

# Claude Sonnet 5.6 profile

Local interpretation for pilot use, from full reads of Anthropic's prompting guide and
what's new page, and the Sonnet 5.6 parts of the other pages cited. The guide says to
run existing prompts first and add its text only where the behavior it describes is seen,
so this file records what differs from the [Sonnet 5.5 profile](sonnet-5-5.md). As a
starting point Kerd reuses the brief wording of 5.5's other clauses; that is Kerd's choice,
not Anthropic's statement about each one. Read the 5.5 file for that wording only: what it
says about 5.5's own behavior, defaults, aliases and measurements stays about 5.5. A clause
here replaces its 5.5 counterpart where it says so. Not carried over at all:
`grading-reader-at-medium` (Kerd's checks ran on 5.5) and the claim in
`no-hold-findings-wording` that the model writes notes between tool calls by itself.

The guide's sample prompts are written for applications that call the API. On Kerd's
native route (`kerd:sonnet-<effort>` agents) they are brief wording to try when the
behavior shows, never text pasted into every brief.

```yaml
- id: when-to-choose-sonnet
  applies_when: choosing between claude-sonnet-5-6 and another Claude model for a delegated job
  guidance: "Anthropic positions it for well-scoped work: bug fixes, targeted code, data analysis, content, visual understanding and tool use. That makes it a candidate for a player or reader whose step is already well specified. Pick by the task, using the method in model-choice.md; no Kerd comparison supports a preference yet."
  basis: provider-guidance
  source: official_sources[1]; official_sources[2]
  evaluation: pending
  review_trigger: first matched Kerd comparison including Sonnet 5.6, or source change
- id: effort-recalibrated
  applies_when: choosing effort for any claude-sonnet-5-6 job
  guidance: "Replaces 5.5's effort-recalibrated. Start at medium, the default on the API and in Claude Code, and name it through kerd:sonnet-<effort>. Levels are calibrated differently from 5.5, so a 5.5 setting is not proven here, including Kerd's grading readers at medium. Low uses fewer tokens and checks its work less, though Anthropic says it often still beats 5.5; Kerd suggests low only where Conductor can check the whole result cheaply. Claude Code's guide suggests high where verification or edge cases matter, such as fixing bugs in existing code. If medium isn't enough elsewhere, try high, then xhigh, and max last, which can use many more tokens for no gain. In Anthropic's testing 5.6 cost about 10% more than 5.5 at default levels in Claude Code."
  basis: provider-guidance
  source: official_sources[0]; official_sources[3]; official_sources[4]
  evaluation: pending
  review_trigger: first Sonnet 5.6 effort comparison on a Kerd job type, or source change
- id: reduce-thinking-by-effort
  applies_when: a claude-sonnet-5-6 job is slower or thinks more than its task needs
  guidance: "Replaces 5.5's thinking-on-by-default. Thinking can't be turned off, so lower the effort first. Anthropic also offers a prompt for minimal thinking; it cut thinking tokens by more than half in its tests, at some cost to thoroughness, long logic and strict formats. Kerd suggests leaving that prompt out of jobs that build, review or grade."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first Sonnet 5.6 job too slow at low effort, or source change
- id: settle-ambiguity-before-dispatch
  applies_when: writing a claude-sonnet-5-6 brief, or a job came back with a question instead of finished work
  guidance: "Replaces 5.5's carry-work-through. 5.6 can stop to ask more often than wanted. Settle unclear details before dispatch, and write into the brief the defaults the job may choose for itself and must report. Kerd's sonnet agents still stop and report anything ambiguous the brief does not cover. Don't add Anthropic's general finish-without-asking prompt: it reduced stops, but also made the model guess when it should have asked and make unrequested edits, and it contradicts that stop rule."
  basis: provider-guidance
  source: official_sources[0]; Kerd stop rule in the kerd:sonnet-<effort> agent definitions
  evaluation: pending
  review_trigger: first Sonnet 5.6 return that is a question instead of finished work, or source change
- id: smallest-change-that-does-it
  applies_when: a claude-sonnet-5-6 job can edit files or send messages
  guidance: "It sometimes makes changes or sends messages nobody asked for. Kerd's sonnet agents already stop once the asked work is done and checked; keep the brief's list of owned files explicit too. If extra changes still appear, ask for only the edits the task needs, no edits at all when the brief is a question, and any further idea as a suggestion in the report. In Anthropic's tests, together with its finish-without-asking prompt, this helped less on coding than on office tasks and sometimes made the model skip small fixes the user wanted."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first Sonnet 5.6 player that touches something outside its brief, or source change
- id: complete-final-report
  applies_when: Conductor relies on a claude-sonnet-5-6 job's final report
  guidance: "It sometimes leaves important details out of its report. Ask for every change made, anything important that failed, was assumed, or was not read or tested, and only facts its tool results show. Conductor needs this beside its own checks, because an omission or assumption is hard to spot from the changes alone. Anthropic suggests adding it when the gap is seen and measured reports 20 to 25% longer on office tasks; using it from the first job is Kerd's choice."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first Sonnet 5.6 report found missing a failure or change, or source change
- id: progress-only-when-watched
  applies_when: a person watches a claude-sonnet-5-6 session directly
  guidance: "Replaces 5.5's no-forced-progress-updates. 5.6 can make many tool calls before saying anything. For a session a person watches, ask for a short plan first and an update when it starts a major part, changes the plan or launches something slow (about 8% more output tokens in Anthropic's test). Kerd leaves this out of a delegated player's brief, which reports at the end."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first watched Sonnet 5.6 session with a long silence, or source change
- id: bound-the-research
  applies_when: a claude-sonnet-5-6 job searches the web or fetches many pages
  guidance: "It can make many searches for one question and, mostly at max, search until its context overflows; when an answer is hard to find it can also stop too early. Ask for a few searches at a time and an answer once each part has a good source, without re-checking facts it has. In Anthropic's test this cut web calls and input tokens by 30% or more. For hard-to-find answers raise the effort instead, and leave out a time limit, which can also make it stop early."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first Sonnet 5.6 research job, or source change
- id: long-job-ends-without-a-report
  applies_when: a claude-sonnet-5-6 job is long, or came back empty or cut off
  guidance: "Two different causes. On very long tasks it can keep calling tools until the context window fills and stop with no final message. Separately, thinking counts toward the reply's token limit, so at max, and occasionally at high or xhigh on long coding work, it can use the limit up and leave no answer. Check which happened, treat the job as unfinished, and inspect what it changed before trying again with a smaller step or a lower effort. Anthropic's fix for a full window is compaction; Kerd splits the work instead (see kerd-rules-still-apply)."
  basis: provider-guidance
  source: official_sources[0]; official_sources[3]
  evaluation: pending
  review_trigger: first Sonnet 5.6 job that ends without a report, or source change
- id: resume-without-repeating
  applies_when: a claude-sonnet-5-6 job continues work that was interrupted or handed over
  guidance: "It can repeat actions it already took. Put what is already done, with the exact results and IDs, in the resuming brief and say not to repeat those actions. Where the job keeps its own notes, ask it to record each change and its result before the next tool call; Anthropic found its notes were then more often out of date, so check state before acting on them."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first resumed Sonnet 5.6 job, or source change
- id: formatting-followed-closely
  applies_when: a brief for claude-sonnet-5-6 sets formatting rules
  guidance: "It follows formatting instructions very closely, so a rule written for an earlier model can do more than intended: a 'minimise Markdown' prompt almost removed lists. State the format wanted and check that a carried-over rule still gives it. A rule such as 'no tags, footnotes or markup' can also suppress API citations."
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first Sonnet 5.6 reply in the wrong shape, or source change
- id: say-who-does-the-work-in-a-plan
  applies_when: a claude-sonnet-5-6 job writes a plan, estimate or timeline
  guidance: "The API tells the model its own approximate writing speed. Its estimates then usually assume it does the work, and its plans can leave out timelines and waiting periods. If the plan needs dates, ask for them and say who will do the work."
  basis: provider-guidance
  source: official_sources[1]
  evaluation: pending
  review_trigger: first Sonnet 5.6 plan with an estimate, or source change
- id: safeguard-refusal-not-a-bug
  applies_when: a delegated claude-sonnet-5-6 job reports a decline, or its observed model is not Sonnet 5.6
  guidance: "Replaces 5.5's clause of the same name. 5.6 runs classifiers 5.5 doesn't, and can decline more biology work and research related to breaking deployed cryptography, including some benign cryptography, math and theory work. In Claude Code on the Anthropic API the fallback is Sonnet 5 for cybersecurity or LLM research and Sonnet 5.5 for biology or cryptanalysis (cryptanalysis needs Claude Code 2.1.345 or later). A delegated job never pauses to ask: it re-runs on the fallback when switching is automatic, and fails when switchModelsOnFlag is set to ask each time or no fallback model is available. A separate chain covers an overloaded or unavailable model, so a different observed model does not by itself show a safeguard flag: check the notice before naming the cause. What to do about a decline is in kerd-rules-still-apply."
  basis: provider-guidance
  source: official_sources[1]; official_sources[4]
  evaluation: pending
  review_trigger: first Sonnet 5.6 decline or fallback notice, or source change
- id: kerd-rules-still-apply
  applies_when: briefing or reading back any claude-sonnet-5-6 job
  guidance: "Kerd policy, not provider guidance. A decline is for a person to decide: report it as the job's result and don't reword the brief to get past it. A job stops and reports when its brief is ambiguous. Long work is split into jobs that each return a result; Kerd never plans on compaction. Conductor checks what a job changed against its brief as well as reading its report."
  basis: invariant
  source: Kerd authority, stop, continuity and return-check rules (Conductor's SKILL.md and execution.md; the kerd agent definitions)
  evaluation: pending
  review_trigger: a change to one of those Kerd rules
- id: alias-and-route
  applies_when: dispatching a kerd:sonnet-<effort> job or reporting which Sonnet ran
  guidance: "Kerd's sonnet agents ask for the sonnet alias, which Claude Code resolves to Sonnet 5.6 from 2.1.354 on every listed provider, except where a region, Mantle, an allowlist or ANTHROPIC_DEFAULT_SONNET_MODEL keeps another version, and in Claude apps gateway sessions, where the gateway sets it. When the main conversation itself runs a Sonnet, the job normally starts on that same version; an allowlist or a fallback can still change it. Record the requested alias and the observed model from job_evidence.py separately, and read the profile for the model that ran."
  basis: provider-guidance
  source: official_sources[4]; official_sources[5]
  evaluation: pending
  review_trigger: a Claude Code alias change or source change
```

Left out on purpose: the guide's "publish first, then check" text for webpage edits, which
conflicts with Kerd checking before it reports; its compaction prompts; and its patterns for
computer use, memory-tool chat, removed tools and fixed personas, which no Kerd job uses today.

API-only differences, for a Kerd route that calls the Messages API directly (none does
today): turning thinking off (`between_tools` or `disabled`) returns a 400 error, and thinking
counts toward `max_tokens`; editing earlier turns that carry thinking blocks returns a 400
error by default; structured outputs can stop with `schema_enforcement_failed`, and most
nonstandard schema keywords return a 400 error; thinking summaries arrive after the reasoning
instead of streaming; 5.6's thinking blocks carry over only to Opus 5.6; the extended batch
output header has no effect. It costs $2 / $10 per million input / output tokens, with a 1M
context window and 128K maximum output.
