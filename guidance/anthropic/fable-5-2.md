---
profile:
  provider: anthropic
  family: fable-5-2
  version: 2026-12-14
  applicable_models: [claude-fable-5-2, claude-mythos-5-2]
  official_sources:
    - url: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5-2
      retrieved: 2026-12-14
    - url: https://platform.claude.com/docs/en/build-with-claude/effort
      retrieved: 2026-12-14
    - url: https://platform.claude.com/docs/en/models/fable-5-2/overview
      retrieved: 2026-12-14
    - url: https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2
      retrieved: 2026-12-14
    - url: https://code.claude.com/docs/en/model-config
      retrieved: 2026-12-14
    - url: https://platform.claude.com/docs/en/models/overview
      retrieved: 2026-12-14
  last_evaluated: null
  supersedes: null
---

# Claude Fable 5.2 profile

Fable 5.2 (`claude-fable-5-2`, released 2026-11-09) is a new family. The Fable 5.1
profile (`fable-5-1.md`) stays for `claude-fable-5-1`, which the models overview
still lists. Anthropic says to rerun the effort sweep rather than carry settings over
from Fable 5.1 or Opus 5.5, and lists behaviour differences from both. This file
records those differences, from the Fable 5.2 prompting guide, the effort page, the
model overview and "What's new" pages, and the Claude Code model-config page, all read
on 2026-12-14. Every clause is pending until a real brief uses it and its result is
assessed. Mythos 5.2 shares these specifications; the overview limits it to
organizations verified through Anthropic's verification programs.

Left out because they only matter to someone building their own API harness, and
Kerd's native route (agents in Claude Code) sets none of them: the prefix check that
returns a 400 when `system`, `tools` or an earlier message changes after a thinking
block (Claude Code, claude.ai, Managed Agents and the Agent SDK build their own
requests, so nothing changes for them), forced `tool_choice` (returns a 400),
`thinking` settings other than adaptive (always on, `disabled` returns a 400),
`computer_20251124`, advisor-tool pairings, `thinking.display` settings, per-message
effort, fast mode, and sampling parameters.

```yaml
- id: fit
  applies_when: deciding whether a job suits claude-fable-5-2
  guidance: The models overview says to start with Opus 5.5 for most workloads, and to use Fable 5.2 for demanding reasoning and long-horizon agentic work, or when evals on Opus 5.5 at higher effort still fall short. List price is $8 per million input tokens and $40 per million output tokens (Opus 5.5 $4 and $20; Fable 5.1 $10 and $50). Context is 1M tokens, max output 128K, thinking is adaptive and always on, and retirement is not sooner than 2027-11-09. Anthropic's Claude Code notes say it is built for long autonomous sessions, that no Fable model is the default on any plan or provider so it must be selected explicitly, and that Fable usage may bill to usage credits.
  basis: provider-guidance
  source: official_sources[5]; official_sources[2]; official_sources[4]
  evaluation: pending
  review_trigger: first matched fable-5-2 versus opus-5-5 comparison on a Kerd job, or source change
- id: effort-start-high
  applies_when: choosing effort for any claude-fable-5-2 job
  guidance: Start at high, the API default, and run the sweep at medium and xhigh too. Most of the capability gain is already present at high. Move to xhigh only for the hardest long-running coding and agentic work where a gain has been measured; Anthropic's internal coding evaluations rose slightly there while using many more tokens. Step down to medium or low where evals hold; at low it scored close to what Fable 5.1 did at higher effort. Reserve max for measuring the ceiling or for the rare task where time and tokens don't matter; it is slower and uses many more tokens than xhigh. Claude Code's default for Fable 5.2 is medium, not the API's high, and a saved Fable 5.1 setting that moves to the `fable` alias starts at medium unless a level is set, so name the level explicitly and report the active level as unverified unless it was read from the session.
  basis: provider-guidance
  source: official_sources[0]; official_sources[1]; official_sources[4]
  evaluation: pending
  review_trigger: first fable-5-2 effort sweep on a Kerd job type, or source change
- id: finish-whole-task
  applies_when: an asynchronous multistep claude-fable-5-2 job runs at low or medium effort, or a job is seen ending a turn with work still owed
  guidance: On long multistep tasks it sometimes ends a turn by listing what is left, offering to continue, or stopping at an ordinary obstacle such as a timeout; this is more frequent at low and medium. Anthropic's fix is a system-prompt paragraph asking it to avoid stopping while work the user asked for is still owed, to diagnose ordinary obstacles (errors, timeouts, locked files, empty results, failing tools) and work through them with the access it has, and to leave deliberate blockers (a file marked not to be touched, withheld access, a safety guardrail) alone, say what it found and look for another safe way to finish. In Anthropic's replay of recorded sessions at medium, a version of this text roughly halved the sessions that ended with continuable work, removed most endings that ask permission or offer to continue but not those that list what remains and stop, and raised output tokens by about 30 percent. Keep Kerd's own confirmation step for risky or irreversible actions; the text does not override it.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job at low or medium that returns unfinished work, or source change
- id: approvals-name-the-action
  applies_when: a claude-fable-5-2 brief says when to ask for approval, or a person replies to a paused job
  guidance: Reply with exactly what is approved ("Yes, run the migration on the staging database") rather than "continue". In approval rules, list the specific actions to double-check; in Anthropic's simulated tasks with nobody to approve, a rule listing "sending messages to people outside this conversation" made the model hold back about half of its routine requests to colleagues and other teams. It treats an instruction containing "never" as absolute, so write "ask for approval before deleting files" if the model should keep responsibility for the action.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that holds routine work for approval, or source change
- id: say-who-owns-the-code
  applies_when: briefing a claude-fable-5-2 job that changes an existing code base
  guidance: It pays close attention to ownership. With no statement, or with the code presented as someone else's, it tended to add to the existing structure even when that duplicated code and to report nearby problems instead of fixing them. Telling it the code is its own ("You are the owner and long-term maintainer of this codebase, and its design is up to you") raised consolidation of duplicated code from under 10 percent of runs to about 75 percent, raised output tokens by about 70 to 80 percent, and brought changes nobody asked for (many new tests and documentation, and in some runs a changed existing behaviour). Its closing PR summary often left out small changes, so check the diff as well as the summary. Leave the ownership sentence out where the user owns the code and wants it changed as little as possible; a rule such as "No drive-by refactors, renames or cleanups" earlier in the prompt did not cancel it, since the model still consolidated in more than half of runs.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 player diff reviewed for scope, or source change
- id: updates-and-silence
  applies_when: a person follows a long claude-fable-5-2 job, or a long run of tool calls shows no user-facing text
  guidance: Long runs of tool calls can pass with little user-facing text, and the first tool call may come without a statement of intent. Where a person is in the loop, one prompt asks it to say in a line what it is about to do, give brief updates while it works, and close with a short recap that stands alone; in Anthropic's coding tasks it wrote a message before its first tool call in every run, at about 20 percent more output tokens per task. If a harness cannot add reminders, this single sentence cut most long silent stretches on workflow-automation tasks, "Every few tool calls, give the user a one-line update on where things stand." Expect several tool calls between updates even so. Anthropic recommends the model for long asynchronous work where nobody needs frequent updates.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first long fable-5-2 job with unusable or missing updates, or source change
- id: subagent-delegation
  applies_when: a claude-fable-5-2 session leads, or its brief or inherited files mention subagents
  guidance: How much it delegates depends on the harness and tasks. With a minimal subagent tool on short tasks it rarely started one; in an agentic coding product whose prompts invite delegation it delegated readily, and at xhigh and max it used subagents to review its own work, which Fable 5.1 did not on the same tasks. Early testers used it as planner and orchestrator for other models. Subagents can be a large part of a session's cost, so check which model each subagent uses by default. If it delegates more than the task needs, first review standing lines that tell it to delegate (system prompts, skills, agent files); then say in the subagent tool's description what a subagent adds to the cost of a session, when delegation is worth it and when it isn't, and how to brief one. At high effort a longer description focused on cost roughly halved the number of subagents compared with a shorter one.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2-led fan-out, or source change
- id: caution-piles-up
  applies_when: a claude-fable-5-2 job inherits memory, notes or instruction files, or several agents work together and one asks for approvals it doesn't need
  guidance: Cautions accumulated from past sessions (a note such as "never retry", a rule such as "stop and review at the first error") are followed closely and can hold routine work. Delete notes whose reason no longer holds, name the routine steps that need no approval instead of telling it to act more freely, narrow stopping conditions that aren't needed, and write exceptions explicitly. Keep a confirmation step for risky or irreversible actions.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 job that asks for unneeded approvals, or source change
- id: think-less-lines-do-nothing
  applies_when: a brief for claude-fable-5-2 was adapted from a Fable 5.1 or Opus 5.5 brief and carries a think-less instruction
  guidance: A line such as "answer directly without deliberating" did not stop it from thinking at medium and above in Anthropic's testing, and at high and above it thinks before almost every reply, including a greeting. Remove such lines and use a lower effort for easy turns. Two sentences from the Opus 5.5 guide that tell the model to treat an earlier answer as done reduced its thinking on follow-up questions at high but made it far less likely to point out mistakes in its earlier answers; leave them out where re-examination is wanted, and test before adopting them elsewhere. A hard style limit such as "one instruction per sentence, in 20 words or fewer" is followed closely and can make prose choppy.
  basis: provider-guidance
  source: official_sources[0]; official_sources[3]
  evaluation: pending
  review_trigger: first fable-5-2 brief carrying an inherited think-less or style-limit line, or source change
- id: reports-stand-alone
  applies_when: a claude-fable-5-2 job writes a final report or handoff that a person reads without having seen its tool calls
  guidance: Early testers rated its writing above Fable 5.1's and similar in clarity to Opus 5.5's, but after long agentic work the reader has not seen the tool calls or files, so the report must make sense alone. Anthropic's text asks it to write for an intelligent but low-context reader, put the key points in the first few sentences, avoid undefined references and terms it made up during the work, use plain words and short active sentences, and keep bullets for lists of separate items. In its testing on agentic tasks this made final reports less dense and reduced semicolons; add length or detail instructions as the readers need.
  basis: provider-guidance
  source: official_sources[0]
  evaluation: pending
  review_trigger: first fable-5-2 final report judged hard to follow, or source change
- id: safeguard-refusal-not-a-bug
  applies_when: a delegated claude-fable-5-2 job's result reports a decline or refusal instead of doing the work
  guidance: A decline can come from a safety classifier rather than a bug. The categories are cyber, cryptanalysis, bio, frontier_llm, reasoning_extraction, general_harms, or none named. Benign cybersecurity and life-sciences work can trigger cyber and bio; a narrow safeguard returns cryptanalysis or cyber for research aimed at breaking widely used cryptography, and the Cyber Verification Program does not lift it. If a brief asks the model to write out its reasoning in the reply, remove that instruction, because reasoning_extraction declines have no fallback model. In Claude Code, requests flagged by Fable's classifiers (most often cybersecurity and biology) can automatically re-run on another model, with biology-flagged ones on Opus 5 and cybersecurity-flagged ones on Opus 4.8, so a job may have run on a different model than planned and its observed model must be reported.
  basis: provider-guidance
  source: official_sources[0]; official_sources[3]; official_sources[4]
  evaluation: pending
  review_trigger: first fable-5-2 job that returns a safeguard refusal or a fallback notice, or source change
- id: decline-goes-to-a-person
  applies_when: a delegated claude-fable-5-2 job declines or refuses the work
  guidance: Don't reword the same brief to get past the decline; surface it for a person to decide. This is Kerd policy, not provider guidance.
  basis: invariant
  source: Kerd authority rule (a decline is the person's to decide; Conductor's delegated-job rules)
  evaluation: pending
  review_trigger: a Kerd authority-rule change
- id: append-only-history
  applies_when: API or custom-harness routes that replay thinking blocks; it does not change a native Kerd player brief, where Claude Code owns the stored conversation
  guidance: Keep `system`, `tools` and earlier messages unchanged within a conversation and only add to `messages`; on Fable 5.2 a request that fails the prefix check returns a 400 error. To change instructions partway through, put them in the newest turn or append a system message where the platform supports it. Only Fable 5.2 and Mythos 5.2 read Fable 5.2 thinking blocks, so moving the conversation to another model, including Opus 5.5 or Fable 5.1, loses that reasoning for the turns that run there.
  basis: provider-guidance
  source: official_sources[3]; official_sources[0]
  evaluation: pending
  review_trigger: harness state handling changes or source change
```

Kerd-owned example delta:

```xml
<execution_mode>Autonomous batch. Complete the authorized task and its stated
checks. Work through ordinary errors and timeouts; stop only for a deliberate
blocker or a decision only the person can make.</execution_mode>
<report>Only your final message reaches the caller. Make it stand alone, for a
reader who has not seen your tool calls: what you found, what you changed, and
what is still open, key points first.</report>
```
