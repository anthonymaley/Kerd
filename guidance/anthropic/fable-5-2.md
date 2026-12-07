---
profile:
  provider: anthropic
  family: fable-5-2
  version: 2026-12-07
  applicable_models: [claude-fable-5-2, claude-mythos-5-2]
  official_sources:
    - url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2
      retrieved: 2026-12-07
    - url: https://platform.claude.com/docs/en/build-with-claude/effort
      retrieved: 2026-12-07
    - url: https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2
      retrieved: 2026-12-07
    - url: https://platform.claude.com/docs/en/models/fable-5-2/overview
      retrieved: 2026-12-07
  last_evaluated: null
  supersedes: null
---

# Claude Fable 5.2 profile

Claude Fable 5.2 (`claude-fable-5-2`, released 2026-11-09) and Claude Mythos 5.2
(`claude-mythos-5-2`, verified organizations only) share these specifications. The
Fable 5.1 profile (`anthropic/fable-5-1.md`) is unchanged and stays its own profile;
do not assume a clause here applies to a Fable 5.1 job or the reverse. The provider says
to rerun effort sweeps rather than carry settings over from Fable 5.1 or Opus 5.5.

```yaml
- id: effort-start-high
  applies_when: setting effort for a new fable-5-2 task class
  guidance: Start at high, the API default, and run medium and xhigh in the task eval; step down to medium or low where Kerd's own checks show quality holds. Use xhigh only for the hardest long-running work where a gain was measured, and max only to measure the ceiling or for a task where time and tokens do not matter. Rerun the sweep rather than carrying a setting over from fable-5-1 or opus-5-5.
  basis: provider-guidance
  source: official_sources[1]; official_sources[0]
  evaluation: pending
  review_trigger: matched effort sweep or source change
- id: thinking-always-on
  applies_when: briefing a fable-5-2 job where speed matters or the brief asks for no deliberation
  guidance: Adaptive thinking is always on and cannot be turned off; at high and above the model thinks before almost every reply, and a line asking it to answer directly without deliberating does not stop it at medium and above. Lower the effort for quick turns and drop such lines from the brief.
  basis: provider-guidance
  source: official_sources[0]; official_sources[2]
  evaluation: pending
  review_trigger: first fable-5-2 quick-turn job or source change
- id: finish-whole-task
  applies_when: asynchronous multi-step work at low or medium effort
  guidance: The model sometimes ends a turn by listing what remains, offering to continue, or stopping at an ordinary obstacle such as a timeout, more often at low and medium. Tell the job not to stop while it owes work the brief asked for, to diagnose ordinary obstacles and work through them, to leave deliberate blockers (a file marked not to be touched, withheld access, a safety guardrail) alone and report them, and that this never overrides confirmation for risky or destructive actions. The provider reports about 30 percent more output tokens with such text.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that stops early, or source change
- id: approvals-specific
  applies_when: a brief names actions that need approval, or a job is told to continue
  guidance: Name the specific actions to double-check; a rule listing sending messages to people outside the conversation made the model hold back about half of its routine requests to colleagues in the provider's tests. Treat any instruction containing never as absolute and write ask for approval before deleting files rather than never delete files where the model should keep responsibility. Keep Kerd's own confirmation for risky or irreversible actions.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that holds routine work for approval, or source change
- id: code-ownership-statement
  applies_when: a fable-5-2 job changes existing code
  guidance: With no statement about who owns the code, or with the code presented as someone else's, the model tends to add to the existing structure, even duplicating code. A sentence saying it is the owner and long-term maintainer made it consolidate duplicated code in about 75 percent of small-task runs against under 10 percent without it, raised output tokens by about 70 to 80 percent and led to unrequested changes such as tests and documentation, and a scope-limiting rule did not cancel it. Leave that sentence out where Kerd wants minimal change, and review the diff, not the summary, since its summary often omits small changes.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 player diff, or source change
- id: progress-updates
  applies_when: a person follows a long fable-5-2 turn
  guidance: The model may write little user-facing text across long tool runs and may make its first tool call without saying what it will do. Between tool calls its updates arrive as thinking blocks whose text is empty at the default thinking.display of omitted, so a client that renders only text blocks looks silent. Where a person is in the loop, ask in the brief for a one-line intent first, brief updates while working and a closing recap that stands alone (about 20 percent more output tokens in the provider's tests); for work nobody follows live, the provider recommends the model without such text.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job judged silent, or source change
- id: subagent-cost
  applies_when: a fable-5-2 session may dispatch subagents
  guidance: How much it delegates depends on the harness and brief: it rarely started subagents with a minimal tool, delegated readily where prompts invite it, and at xhigh and max used subagents to review its own work. Subagents can be a large share of session cost, so state when delegation is worth it and check which model subagents default to; standing lines that tell it to delegate should be reviewed first if it delegates too much.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2-led fan-out, or source change
- id: report-stands-alone
  applies_when: any delegated job whose final report or handoff a reader sees without the tool calls
  guidance: Ask the report to be written for a low-context reader who has not seen the tool calls or files, with the key points in the first sentences, plain words, no terms made up during the work and short sentences. Remove hard sentence-length rules first, since the model follows style rules closely and a hard limit such as one instruction per sentence in 20 words or fewer made its prose choppy.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 report judged hard to follow, or source change
- id: no-forced-tool-choice
  applies_when: a fable-5-2 job runs through the API and needs structured output
  guidance: tool_choice of any or tool returns a 400 error, and so do thinking set to enabled with budget_tokens or to disabled. Keep tool_choice auto with strict tool use or JSON outputs for schema-valid results, omit temperature, top_p and top_k, and omit the thinking field or send adaptive. In an organization with customer-managed encryption keys structured outputs are unavailable, so validate tool input in code.
  basis: provider-guidance
  source: official_sources[2]; official_sources[3]
  evaluation: pending
  review_trigger: API error on a fable-5-2 route, or source change
- id: append-only-history
  applies_when: API or custom-harness routes that build their own requests; it does not change a native Kerd player brief, where Claude Code owns the stored conversation
  guidance: A request that changes the system prompt, tools or an earlier message after a thinking block was produced fails the prefix check with a 400 error. Keep history append-only, change instructions in the newest turn, and send each assistant turn back exactly as returned. Do not rely on thinking.block_binding.prefix_mismatch_behavior drop_block (beta) beyond a stopgap, since dropped thinking raises output tokens. Only fable-5-2 and mythos-5-2 read its thinking blocks, so moving a conversation to another model loses that reasoning.
  basis: provider-guidance
  source: official_sources[2]; official_sources[0]
  evaluation: pending
  review_trigger: harness state handling changes or source change
- id: safeguard-refusals
  applies_when: a fable-5-2 request returns stop_reason refusal, or a brief asks the model to write out its reasoning
  guidance: Safety classifiers can decline a request (categories cyber, bio, frontier_llm, reasoning_extraction, general_harms or null), and benign security or life-sciences work can trigger them. Remove instructions that ask the model to reproduce its reasoning in the reply and read thinking blocks with display summarized instead. The permitted fallback targets are claude-opus-4-8 and claude-opus-5, and some categories, such as reasoning_extraction, have no fallback. A refusal on a benign job is a trigger to rephrase, not a finding about the work.
  basis: provider-guidance
  source: official_sources[0]; official_sources[2]
  evaluation: pending
  review_trigger: first refusal on a benign Kerd job, or source change
```

Kerd-owned example delta:

```xml
<execution_mode>Autonomous batch. Complete the authorized task and its stated
checks. Work through ordinary errors and timeouts; stop only at a deliberate
blocker or a risky or destructive action that needs confirmation.</execution_mode>
<report>Only your final message reaches the caller. Write it for a reader who has
not seen your tool calls: key points first, plain words, what you found, what you
changed and what is still open.</report>
```
