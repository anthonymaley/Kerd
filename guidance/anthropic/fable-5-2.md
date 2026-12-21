---
profile:
  provider: anthropic
  family: fable-5-2
  version: 2026-12-21
  applicable_models: [claude-fable-5-2, claude-mythos-5-2]
  official_sources:
    - url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2
      retrieved: 2026-12-21
    - url: https://platform.claude.com/docs/en/build-with-claude/effort
      retrieved: 2026-12-21
    - url: https://platform.claude.com/docs/en/models/fable-5-2/overview
      retrieved: 2026-12-21
    - url: https://code.claude.com/docs/en/model-config
      retrieved: 2026-12-21
    - url: https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2
      retrieved: 2026-12-21
  last_evaluated: null
  supersedes: null
---

# Claude Fable 5.2 profile

New profile. Claude Fable 5.2 (`claude-fable-5-2`, released 2026-11-09) is the
current Fable; Fable 5.1 keeps its own profile (`fable-5-1.md`) and is listed by
Anthropic as a legacy model that is still active. Claude Mythos 5.2 shares Fable
5.2's specifications and is open only to organizations verified through
Anthropic's verification programs. Clauses record only what changes how Kerd
briefs a delegated Fable 5.2 job; they do not restate Fable 5.1 clauses.

```yaml
- id: effort-start-high-on-api
  applies_when: briefing any claude-fable-5-2 job, or choosing its effort
  guidance: The API default is high, and the provider says to start there because most of the capability gain is already present at high. Move to xhigh only for the hardest long-running coding and agentic work where a gain has been measured, and to medium or low where evals show quality holds; keep max for measuring the ceiling or the rare task where time and tokens don't matter. Effort levels rank the same way across models but the amount of thinking at each level differs, so rerun the effort sweep rather than carrying over a Fable 5.1 or Opus 5.5 setting. In Claude Code the model's default effort is medium (not the API's high), so name the level explicitly and report the active level as unverified unless it was read from the session. Claude Code needs v2.1.321 or later for Fable 5.2.
  basis: provider-guidance
  source: official_sources[0]; official_sources[1]; official_sources[3]
  evaluation: pending
  review_trigger: first fable-5-2 effort sweep or source change
- id: low-medium-fit
  applies_when: choosing effort for a well-specified, interactive or high-volume fable-5-2 job
  guidance: The provider says low suits quick back-and-forth, well-specified tasks and high-volume work such as fast subagents, and medium suits interactive coding, chat and everyday knowledge work; high suits hard coding, research, agentic work and long unattended runs, with turns that take noticeably longer than at medium. On coding evaluations Anthropic reports Fable 5.2 at low scoring close to Fable 5.1 at higher effort. Adopt a lower level for a Kerd job type only from Kerd's own comparison.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 low or medium versus high comparison on a Kerd job, or source change
- id: thinking-always-on-no-think-less
  applies_when: a brief or harness instruction for claude-fable-5-2 carries inherited "answer directly" or "skip reasoning" wording
  guidance: Adaptive thinking is always on and cannot be turned off; thinking disabled, or enabled with a budget, returns a 400 error. From medium up the model thinks before almost every reply, and a line such as "answer directly without deliberating" did not stop that in Anthropic's testing (Fable 5.1 usually followed it). Remove such lines and lower the effort for simple turns instead. Effort has little effect on reply length, so ask for length and tone in the brief.
  basis: provider-guidance
  source: official_sources[0]; official_sources[4]
  evaluation: pending
  review_trigger: first fable-5-2 brief carrying an inherited think-less line, or source change
- id: no-forced-tool-use
  applies_when: a claude-fable-5-2 API route needs a tool call or schema-valid JSON
  guidance: API routes only. Forced tool use (tool_choice any or tool) returns a 400 error; keep tool_choice auto and set strict tool use or use JSON outputs for schema-valid results. Kerd's native Claude Code route sets neither, so this clause does not apply there.
  basis: provider-guidance
  source: official_sources[4]
  evaluation: pending
  review_trigger: first fable-5-2 API route or source change
- id: finish-whole-task-at-low-medium
  applies_when: a long, multistep claude-fable-5-2 job runs at low or medium effort without a person in the loop
  guidance: The model sometimes ends a turn before the work is done, by listing what remains, offering to continue, or stopping at an ordinary obstacle such as a timeout; this happens more often at low and medium. The provider's remedy is a system-prompt passage telling it not to stop while it still owes work, to diagnose and work through errors, timeouts and failing tools, and to leave alone a blocker someone clearly set (a file marked not to be touched, withheld access, a safety guardrail) while saying so plainly. In Anthropic's replay it halved sessions ending with continuable unfinished work, removed most permission-asking endings but not endings that list what remains, and raised output tokens by about 30 percent. Keep Kerd's own confirmation step for risky or irreversible actions; the passage does not override it. Read back a text-only end of turn against the job's own checklist before recording it done.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that ends early at low or medium, or source change
- id: name-the-approved-step
  applies_when: a claude-fable-5-2 brief carries approval rules, or Conductor replies to a job that paused for approval
  guidance: Say exactly what is approved ("Yes, run the migration on the staging database") rather than "continue". List the specific actions that need a check; in Anthropic's testing a rule naming "sending messages to people outside this conversation" made the model hold back about half its routine requests to colleagues. Write "ask for approval before deleting files" rather than "never delete files" when responsibility should stay with the model, since it treats "never" as absolute. List routine steps that need no approval instead of telling it to "act more freely".
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that holds routine work for approval, or source change
- id: say-who-owns-the-code
  applies_when: a claude-fable-5-2 job changes code and the brief says nothing about who owns it, or presents it as someone else's
  guidance: Without a statement of ownership the model tends to add to the existing structure, even when that duplicates code, and to report nearby problems rather than fix them. A sentence that the model is the owner and long-term maintainer made it consolidate duplicated code in about 75 percent of small-task runs against under 10 percent without it, raised output tokens by about 70 to 80 percent, and brought changes nobody asked for (many new tests and documentation) and sometimes changed existing behaviour. A rule such as "no drive-by refactors" did not cancel it. Kerd players own only what the brief names, so leave the ownership sentence out unless the brief wants the structure improved, and review the diff itself, not only the closing summary, which often left out small changes.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 player diff that duplicates or restructures code unasked, or source change
- id: silent-long-turns
  applies_when: a claude-fable-5-2 job runs long chains of tool calls and a person or Conductor wants to see progress
  guidance: The model may write little user-facing text across long tool chains and may make its first tool call without saying what it is about to do. Its between-tool updates arrive as progress-update thinking blocks whose text is empty at the default thinking display of omitted, so a client that renders only text blocks looks silent on API routes. Where a person is in the loop, the provider's prompt line asks for one line on what it will do first, brief updates, and a closing recap that stands on its own; it raised output tokens per task by about 20 percent. Where no person needs updates, don't add it, since the provider recommends the model for long asynchronous work where nobody needs frequent updates. Either way, Kerd reads only the final report, so state what it must contain.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job judged silent by its reader, or source change
- id: subagent-cost-awareness
  applies_when: a claude-fable-5-2 session leads, plans or orchestrates, or a brief or inherited file tells it to delegate
  guidance: How much it delegates depends on the harness: it rarely started a subagent with a minimal subagent tool and delegated readily where prompts invite delegation. At xhigh and max it used subagents to review its own work, which Fable 5.1 did not. Subagents can account for a large share of a session's cost, so name the model and effort each subagent uses, and read standing "delegate" lines in briefs, skills and agent files before keeping them. If it delegates more than the task needs, state in the brief what a subagent adds to cost and when delegation is worth it. Early testers had good results using it as planner and orchestrator for other models.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 fan-out or source change
- id: caution-pileup
  applies_when: a claude-fable-5-2 job inherits memory files, notes or instruction files with cautions from earlier sessions
  guidance: The model follows such instructions closely and may ask for approvals it does not need, mostly seen when several agents worked together. Before a brief carries notes forward, delete cautions whose reason no longer holds, rewrite absolute rules with their scope and reason, and narrow stopping conditions such as "stop and review at the first error" to the ones the job needs.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that stalls on an inherited rule, or source change
- id: review-earlier-model-lines
  applies_when: reusing a brief, skill or harness text written for Fable 5.1 or Opus 5.5
  guidance: The provider found some lines raised cost, caused side effects or no longer worked. Review: standing delegate lines; a token budget shown to the model in the prompt (removing a large one lowered cost with equivalent performance at high and xhigh, though that finding does not cover the API's task budgets); the Opus 5.5 chat lines that tell the model to treat an earlier answer as done (they cut its thinking on follow-ups and made it far less likely to point out mistakes in its earlier answers); and hard style limits such as "one instruction per sentence, in 20 words or fewer", which make prose choppy. Test each before carrying it over.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 brief reusing an earlier-model line, or source change
- id: stand-alone-report
  applies_when: the final message of a delegated claude-fable-5-2 job is what the caller reads
  guidance: A reader of a final report usually has not seen the tool calls or files behind it, so the report must make sense alone. The provider's prompt text asks for a low-context reader, key points in the first sentences, plain words, no terms made up during the work, and mostly short sentences with one idea each. In Anthropic's testing it made reports less dense and used fewer semicolons. Add length or required details to match what Kerd needs.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 report judged hard to follow, or source change
- id: safeguard-refusal-not-a-bug
  applies_when: a delegated claude-fable-5-2 job's result reports a decline or refusal instead of doing the work
  guidance: A decline can come from a safety classifier rather than a bug. The categories are cyber, cryptanalysis (research aimed at breaking widely used cryptography deployed in real-world systems, including legacy or deprecated schemes; the Cyber Verification Program does not lift it), bio, frontier_llm, reasoning_extraction and general_harms, and benign cybersecurity or life-sciences work can trigger cyber and bio. Remove any instruction that asks the model to write out its reasoning in the reply; ask for conclusions and evidence instead. For reasoning_extraction the refusal stands, with no recommended fallback model, so the job may need a person to reword it. Where a retry on another model happens, the job ran on a different model than planned, and its observed model must be reported.
  basis: provider-guidance
  source: official_sources[0]; official_sources[4]
  evaluation: pending
  review_trigger: first fable-5-2 job that returns a safeguard refusal, or source change
- id: decline-goes-to-a-person
  applies_when: a delegated claude-fable-5-2 job declines or refuses the work
  guidance: Don't reword the same brief to get past the decline; surface it for a person to decide. This is Kerd policy, not provider guidance.
  basis: invariant
  source: Kerd authority rule (a decline is the person's to decide; Conductor's delegated-job rules)
  evaluation: pending
  review_trigger: a Kerd authority-rule change
- id: alias-resolution
  applies_when: reporting which model a `fable` alias job ran on
  guidance: In Claude Code the `fable` alias resolves to Fable 5.2 everywhere except Claude apps gateway sessions, where it resolves to Fable 5, unless ANTHROPIC_DEFAULT_FABLE_MODEL sets it. Report the observed model from the job's evidence, never the alias.
  basis: provider-guidance
  source: official_sources[3]
  evaluation: pending
  review_trigger: first fable alias job or source change
```

Kerd-owned example delta from the Fable 5.1 rendering:

```yaml
model: claude-fable-5-2
effort: high   # name it explicitly; Claude Code's own default is medium
```
