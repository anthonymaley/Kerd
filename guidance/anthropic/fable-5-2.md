---
profile:
  provider: anthropic
  family: fable-5-2
  version: 2026-11-30
  applicable_models: [claude-fable-5-2, claude-mythos-5-2]
  official_sources:
    - url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2
      retrieved: 2026-11-30
    - url: https://platform.claude.com/docs/en/build-with-claude/effort
      retrieved: 2026-11-30
    - url: https://platform.claude.com/docs/en/models/overview
      retrieved: 2026-11-30
    - url: https://code.claude.com/docs/en/model-config
      retrieved: 2026-11-30
  last_evaluated: null
  supersedes: null
---

# Claude Fable 5.2 profile

Fable 5.1 keeps its own profile (`fable-5-1.md`). This file records what the
provider's Fable 5.2 guide says differs for a delegated claude-fable-5-2 or
claude-mythos-5-2 job. The models overview lists Fable 5.2 at $8 / $40 per MTok,
with a retirement date of not sooner than 2027-11-09. The guide's refusal section
says Mythos 5.2 offers the same capabilities to verified organizations only.

```yaml
- id: effort-default-high-api-medium-claude-code
  applies_when: briefing any claude-fable-5-2 job
  guidance: The API default effort is high and the guide says to start there, then run the evals at medium and xhigh too. Rerun the effort sweep instead of carrying over a Fable 5.1 or Opus 5.5 setting, because the amount of thinking at a level differs between models. The Claude Code model-config page lists medium as the default effort for Fable 5.2 in Claude Code. State the effort in the brief on either route, and treat the active level as unverified unless it was read from the session.
  basis: provider-guidance
  source: official_sources[0]; official_sources[2]; official_sources[3]
  evaluation: pending
  review_trigger: matched effort sweep or source change
- id: effort-level-roles
  applies_when: choosing an effort level for a claude-fable-5-2 job
  guidance: low suits quick back-and-forth, well-specified tasks and high-volume subagents. medium suits interactive coding, chat and everyday knowledge work. high suits hard coding, research, agentic work and long unattended runs. xhigh is for the hardest long-running coding and agentic work where a gain has been measured. max is for measuring the ceiling or rare tasks where time and tokens do not matter. Most of the capability gain is present at high, and gains above it are uneven. At high and above set a large max_tokens on API routes, because it limits thinking plus reply.
  basis: provider-guidance
  source: official_sources[0]; official_sources[1]
  evaluation: pending
  review_trigger: matched effort sweep or source change
- id: do-not-ask-it-to-think-less
  applies_when: a brief or inherited prompt tells the job to answer directly without deliberating
  guidance: On Fable 5.2 such a line does not stop thinking at medium and above. Remove it and lower the effort level for simple turns instead. At high and above the model thinks before almost every reply, even a greeting. Effort also has little effect on reply length, so ask for length and tone in the brief.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job where a think-less line was used, or source change
- id: finish-whole-task
  applies_when: an unattended multistep fable-5-2 job, especially at low or medium effort
  guidance: The model sometimes ends a turn by listing what remains, offering to continue, or stopping at an ordinary obstacle such as a timeout, and does so more at low and medium. Tell the job not to stop while it still owes requested work, to diagnose errors, timeouts and failing tools and work through them with the access it has, to leave deliberate blockers alone and report them, and to carry on with work that does not depend on an open question. The guide's test of a version of this text at medium roughly halved sessions ending with continuable unfinished work and raised output tokens by about 30 percent. The text removes few endings that list what remains and stop. It does not replace confirmation for risky or destructive actions, and it never widens what the brief authorizes.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that stops early, or source change
- id: specific-approvals
  applies_when: a brief gives approval rules, or a person replies to a paused job
  guidance: Name the exact actions that need approval. A rule listing messages to people outside the conversation made the model hold back about half its routine requests to colleagues in the provider's tests. Write ask-for-approval-before for actions that keep the model responsible rather than never, because the model treats never as absolute. Reply to a pause with the specific decision, not a bare continue.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that holds routine work for approval, or source change
- id: say-who-owns-the-code
  applies_when: a fable-5-2 job edits an existing code base
  guidance: With no ownership statement the model tends to add to the existing structure, even when that duplicates code. Telling it that it is the owner and long-term maintainer made it consolidate duplicated code in about 75 percent of runs against under 10 percent, but output tokens rose by about 70 to 80 percent and it made unrequested changes, including new tests, documentation and sometimes changed behaviour. Leave the sentence out where the user owns the code and wants minimal change; a no-drive-by-refactors rule did not cancel it in the provider's tests. Its closing summary can omit small changes, so review the diff as well as the summary.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 refactor or minimal-change job, or source change
- id: silent-long-turns
  applies_when: a fable-5-2 job runs many tool calls with a person or a lead waiting
  guidance: The model may write little text during long tool chains and may make its first call without saying what it is doing. On the API its between-call updates arrive as thinking blocks that are empty at the default thinking.display of omitted, so a client that shows only text blocks looks silent. Where a person is in the loop, ask for a one-line intent first, brief updates while working and a stand-alone closing recap (this adds about 20 percent output tokens), or ask for a one-line update every few tool calls. For work nobody watches, the guide recommends the model without frequent updates.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first silent fable-5-2 transcript, or source change
- id: subagent-expectations
  applies_when: a fable-5-2 session may delegate to subagents
  guidance: How much it delegates depends on the harness. It delegated readily where prompts invited delegation and rarely with a minimal subagent tool, and at xhigh and max it used subagents to review its own work. Subagents can be a large share of session cost, so check which model they default to. If it delegates more than the task needs, review standing lines that tell it to delegate, and state what a subagent adds to the cost, when delegation pays and how to brief one; the provider's longer description roughly halved subagent counts at high. The guide reports good results with Fable 5.2 as planner and orchestrator for other models.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2-led fan-out, or source change
- id: carried-over-prompts
  applies_when: a brief inherits instruction files, memory or harness text written for Fable 5.1 or Opus 5.5
  guidance: Read them before reuse. Remove notes whose reason has lapsed, since the model follows old cautions such as never retry. Rewrite absolute rules with their scope and reason. Remove a token budget shown in the prompt, which lowered cost with equivalent results at high and xhigh. Drop the treat-that-answer-as-done chat lines unless the job should stop re-examining its earlier answers, since they cut its thinking on follow-ups and made it far less likely to point out its own earlier mistakes. Hard style limits such as one instruction per sentence in 20 words or fewer make its prose choppy.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job with inherited instructions, or source change
- id: append-only-history
  applies_when: API or custom-harness routes that keep earlier turns; it does not change a native Kerd player brief, where Claude Code owns the stored conversation
  guidance: Fable 5.2 uses preserved thinking. Changing the system prompt, the tools or an earlier message between requests invalidates the thinking blocks after the change, and the Messages API rejects the request with a 400 by default. Keep history append-only apart from compaction and context editing, and put changed instructions in the newest turn. Apply prompt changes in new conversations only.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: harness state handling changes or source change
- id: stand-alone-final-report
  applies_when: any delegated job whose final report is what the caller reads
  guidance: Readers of the final report have not seen the tool calls or files. Ask for a self-contained message that puts the key points first, avoids terms the job made up, uses short plain sentences, and keeps bullets for separate items. The guide's text cut report density and semicolons in its tests. Remove hard style limits first.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 report judged hard to follow, or source change
- id: safeguard-refusals
  applies_when: a fable-5-2 job returns stop_reason refusal, or a brief asks the model to write out its reasoning
  guidance: Safety classifiers can decline a request, and benign cybersecurity or life-sciences work can trigger the cyber and bio classes. Remove any instruction asking the model to reproduce its reasoning in the reply, since that is its own refusal category (reasoning_extraction). Read thinking blocks with display set to summarized instead. A refusal on a benign job is a trigger to rephrase or retry on another model, not a finding about the work.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first refusal on a benign Kerd job, or source change
```
