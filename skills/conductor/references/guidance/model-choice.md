# Choose the model for the work

Selection guide v2026-12-24. Read when assigning a new kind of job or reconsidering
a choice; reuse a still-applicable choice for the same work. This is Conductor's
input, not a questionnaire for the user or an automatic scoring service.

## What each source can tell us

Keep three different facts separate: **provider-described capability**, **tools
and access on this execution route**, and **results on comparable work**. A model
can be capable but unable to inspect an image or run a test through this route.
Vendor recommendations are useful starting hypotheses, not neutral league tables.
No cross-provider ranking or statistically established winner exists in this pack.

### Working shortlist, not an exhaustive model catalogue

Official descriptions below were checked on 2026-09-23 and again on 2026-09-27
(unchanged); the Sonnet 5.5 row was added on 2026-09-29, and the Fable 5.2 row
replaced Fable 5.1's on 2026-11-12 (Fable 5.1 is now under Older); the Opus 5.6 row was added on 2026-12-21 from its [overview](https://platform.claude.com/docs/en/models/opus-5-6/overview), which calls it the model to start with for most workloads; the OpenAI rows were rechecked on 2026-12-21, when GPT-6.3 Astra and GPT-6.2 Sol replaced GPT-6 Astra and GPT-6.1 Sol; the Sonnet 5.6 row and the Gemini table were added on 2026-12-22. They suggest candidates
to consider, not exclusive jobs or automatic assignments. Availability in an API
catalogue is not proof of access through this user's CLI/account. Other models,
including an explicitly requested older model, can be considered on the same basis.

| Model | Provider-described fit | Local prompt guidance | Evidence qualification |
| --- | --- | --- | --- |
| GPT-6.3 Astra · `gpt-6.3-astra` | OpenAI's flagship, for the hardest end-to-end work: complex coding, visual design and research | [GPT-6.3](openai/gpt-6-3.md) | From OpenAI's docs (retrieved 2026-12-21); no matched Kerd comparison yet; do not credit GPT-6 Astra's results to it |
| GPT-6.2 Sol · `gpt-6.2-sol` | OpenAI's everyday model, from coding to running agents at scale, at a quarter of Astra's token price at short context | [GPT-6.2](openai/gpt-6-2.md) | From OpenAI's docs (retrieved 2026-12-21); no matched Kerd comparison yet; the GPT-5.6 Sol evidence below is not credited to it |
| GPT-6.1 Terra · `gpt-6.1-terra` | Fast and efficient, for visual reasoning, precise computer use and natural writing | [GPT-6](openai/gpt-6.md) | No matched selection comparison recorded here; the GPT-5.6 Terra evidence below is not credited to it |
| GPT-6 Luna · `gpt-6-luna` | Most efficient, for focused, high-volume tasks | [GPT-6](openai/gpt-6.md) | No matched selection comparison recorded here; price is not eligibility |
| Claude Opus 5.6 · `claude-opus-5-6` | Long-running agentic coding and knowledge work; Anthropic's current Opus and the model to start with for most workloads | [Opus 5.6](anthropic/opus-5-6.md) | From Anthropic's docs (retrieved 2026-12-21); no matched Kerd comparison yet; do not credit Opus 5.5's composer trial or effort checks to it |
| Claude Opus 5.5 · `claude-opus-5-5` | The previous Opus, still available by its full ID; `opus` ran it before Claude Code 2.1.354 (exact versions by provider below) | [Opus 5.5](anthropic/opus-5-5.md) | One matched composer trial (2026-09-27, one brief, blind-graded first over Fable 5.1 and Codex; see [task evidence](task-evidence.md#matched-composer-trial-2026-09-27)); the Opus 5 review evidence is not credited to it |
| Claude Fable 5.2 · `claude-fable-5-2` | Demanding reasoning and long-horizon agentic work, when Opus at higher effort still falls short; agent sessions that run for hours, multistep deep research, analysis carried through to a finished document | [Fable 5.2](anthropic/fable-5-2.md) | From Anthropic's docs (retrieved 2026-11-12); no matched Kerd comparison yet; do not credit Fable 5.1 or Fable 5 results to it |
| Claude Sonnet 5.6 · `claude-sonnet-5-6` | Anthropic's best combination of speed and intelligence, for well-scoped coding, agent and enterprise work | [Sonnet 5.6](anthropic/sonnet-5-6.md) | From Anthropic's docs (retrieved 2026-12-22); no matched Kerd comparison yet; do not credit Sonnet 5.5's effort checks to it |
| Claude Sonnet 5.5 · `claude-sonnet-5-5` | The previous Sonnet, still available by its full ID; `sonnet` runs it on the Anthropic API from Claude Code 2.1.284 through 2.1.353 (see below) | [Sonnet 5.5](anthropic/sonnet-5-5.md) | No matched selection comparison recorded here; Kerd's Sonnet readers ran on it from 2026-09-29 (observed); three effort checks on grading readers (2026-10-03, 2026-10-08 x2) found medium caught the same hard failures and core findings as high, a little less complete ([profile](anthropic/sonnet-5-5.md) `grading-reader-at-medium`) |
| Claude Sonnet 5 · `claude-sonnet-5` | An earlier Sonnet; `sonnet` no longer points to it on the Anthropic API | [Sonnet 5](anthropic/sonnet-5.md) | No matched selection comparison recorded here; do not credit Sonnet 5.5 results to it, or its results to 5.5 |
| Claude Haiku 5.5 · `claude-haiku-5-5` | Built for high-volume, latency-sensitive work such as classification, routing, extraction and subagent tasks; adaptive thinking with effort levels; 1M context, 128K output | [Haiku 5.5](anthropic/haiku-5-5.md) | From Anthropic's docs (retrieved 2026-10-09); no matched Kerd comparison yet |
| Claude Haiku 4.5 · `claude-haiku-4-5` | The previous Haiku: fast, near-frontier intelligence; takes no effort setting | No specific profile here | No matched selection comparison recorded here; not a default cheap worker |

**Which Sonnet `sonnet` runs** ([Claude Code model configuration](https://code.claude.com/docs/en/model-config) and [subagents](https://code.claude.com/docs/en/sub-agents), retrieved 2026-12-22): Kerd's `kerd:sonnet-<effort>` agents ask for the `sonnet` alias. From Claude Code 2.1.354 that is Sonnet 5.6 (released 2026-12-21) on the Anthropic API, Claude Platform on AWS, Bedrock, Google Cloud and Foundry; some Bedrock regions and Mantle keep an older version, an allowlist or `ANTHROPIC_DEFAULT_SONNET_MODEL` can select another, and in Claude apps gateway sessions the gateway sets it. On the Anthropic API it was Sonnet 5.5 from 2.1.284 (2026-09-28) through 2.1.353; other providers changed at other versions (Google Cloud's Agent Platform and Foundry moved to 5.5 at 2.1.332). When the main conversation itself runs a Sonnet, a subagent asking for `sonnet` normally starts on that exact model; an allowlist or a fallback can still change it. So report the observed model from `job_evidence.py`, never the alias, and read the profile for the model that actually ran. Sonnet 5.6 defaults to medium on the API and in Claude Code (5.5 defaults to high on the API and medium in Claude Code), and its levels are calibrated differently, so 5.5's effort evidence does not carry over; its [profile](anthropic/sonnet-5-6.md) says how to choose.

Haiku 4.5, the previous Haiku, works differently from the other Claude models: it uses extended (manual, budgeted) thinking rather than adaptive thinking, does not support the effort parameter, and has a 200K-token context window and 64K max output against the others' 1M and 128K ([Anthropic models overview](https://platform.claude.com/docs/en/models/overview), retrieved 2026-09-27). Haiku 5.5 is the first Haiku with effort levels. Which Haiku `haiku` runs depends on the provider ([Claude Code model configuration](https://code.claude.com/docs/en/model-config), retrieved 2026-10-09): on the Anthropic API it is Haiku 5.5 (Claude Code 2.1.293 or later); on Claude Platform on AWS, Bedrock, Google Cloud and Foundry it is still Haiku 4.5, unless `ANTHROPIC_DEFAULT_HAIKU_MODEL` points it elsewhere. Kerd routes Haiku as `kerd:haiku-low`, `kerd:haiku-medium` or `kerd:haiku-high` (Kerd ships no Haiku xhigh or max agent; the provider supports them, but its guide keeps them for cases evals justify); plain `kerd:haiku` (no effort level) stays only for sessions that predate those agents. As with Sonnet, report the observed model, never the alias, and apply the [Haiku 5.5 profile](anthropic/haiku-5-5.md) only when Haiku 5.5 is what ran; on Haiku 4.5 the effort a `kerd:haiku-<effort>` agent names does not apply.

**Which Fable `fable` runs** ([Claude Code model configuration](https://code.claude.com/docs/en/model-config), [Fable 5.2 overview](https://platform.claude.com/docs/en/models/fable-5-2/overview), retrieved 2026-11-12): Kerd's `kerd:fable-<effort>` agents ask for the `fable` alias. The alias follows the Claude Code version: Fable 5.2 from 2.1.321 (Fable 5.2 released 2026-11-09), Fable 5.1 from 2.1.257 to 2.1.320, Fable 5 before that, and Fable 5 in Claude apps gateway sessions throughout, unless `ANTHROPIC_DEFAULT_FABLE_MODEL` points it elsewhere. So without an override a `kerd:fable-*` job runs Fable 5.2 only once Claude Code is 2.1.321 or later, and an `availableModels` allowlist can substitute the newest permitted Fable, or, when it blocks the subagent's model, run the subagent on a fallback model instead; report the observed model from `job_evidence.py`, never the alias, and read the profile for the model that ran. Fable 5.1 stays reachable by its full ID. Fable 5.2 costs $8 / $40 per million input / output tokens (Fable 5.1 $10 / $50, Opus 5.5 $4 / $20), defaults to high effort on the API and medium in Claude Code (rechecked 2026-12-22), and on some plans and seat tiers Fable usage bills to usage credits rather than the plan's included limits, without a consent prompt in non-interactive runs; a Fable dispatch that would bill credits is a cost the person decides, named on its Fit line. On the Anthropic API a classifier-flagged Fable 5.2 request can rerun on Opus 4.8 (cyber), Opus 5 (biology or LLM research) or Fable 5.1 (cryptanalysis, from Claude Code 2.1.345); Bedrock, Google Cloud's Agent Platform and Foundry use the deployment's own model IDs. If that model isn't available to the account, the request can rerun on another model or end in a refusal (Claude Code page, rechecked 2026-12-22). With `switchModelsOnFlag` set to ask, the main session pauses to ask, but a Kerd player (a subagent) fails instead of switching, and a non-interactive run ends with the refusal. A separate fallback chain covers an overloaded or unavailable model, and Claude Code can also switch by itself when the account can't use a model. An observed model other than Fable can come from a fallback, that chain, an allowlist substitution or an alias override, or from a job that ran on Fable before switching, so check the transcript notice, its timing and the settings before naming the cause. Early testers found Fable 5.2 a good planner and orchestrator for other models; that is a provider observation, not a change to the conducting-session advice below.

**Which Opus `opus` runs** ([Claude Code model configuration](https://code.claude.com/docs/en/model-config), [Opus 5.6 overview](https://platform.claude.com/docs/en/models/opus-5-6/overview), retrieved 2026-12-21): Kerd's `kerd:opus-<effort>` agents ask for the `opus` alias. It resolves to Opus 5.6 from Claude Code 2.1.354 (Opus 5.6 released 2026-12-21) on the Anthropic API, Claude Platform on AWS, Bedrock, Google Cloud and Foundry; Mantle and some Bedrock regions can keep an earlier Opus. Through 2.1.353 it was Opus 5.5: from 2.1.280 on the Anthropic API, Claude Platform on AWS, Bedrock and Google Cloud's Agent Platform, and from 2.1.332 on Foundry. In Claude apps gateway sessions the gateway sets it. `ANTHROPIC_DEFAULT_OPUS_MODEL` or a full model ID pins another version, an `availableModels` allowlist can substitute the newest allowed version, and with fast mode on a session that defaults to 5.6 can start on 5.5. The dispatch contract (“Prepare work the chosen model can do well” in Conductor's `references/model-jobs.md`) still governs allowlists that permit no Opus and a forced subagent model. When the main conversation itself runs an Opus, a subagent asking for `opus` normally starts on that exact version (subagents page above, 2026-12-22), so a session conducted on Opus 5.5 gets Opus 5.5 workers; an allowlist or a fallback can still change it. Record the requested alias and the observed model from `job_evidence.py` separately, and read the profile for the model that ran. Opus 5.6 costs the same as 5.5 and keeps medium as its default, but its effort levels are recalibrated, so 5.5's effort evidence does not carry over.

**The conducting session:** Kerd recommends Opus 5.6 for the session that
conducts, at medium effort by default (the person's direction, 2026-12-22,
replacing Opus 5.5, their choice of 2026-09-24). Anthropic calls it the model to start with for
most workloads; it is untested on Kerd work, with no comparison against 5.5 as
conductor. This is advice for the person's own session
setup: Conductor never changes the current session's model or effort itself, and
it reports that session's active effort as unverified unless read from the session.

**Gemini, as a worker.** Kerd runs Gemini through the `agy` command as a fresh worker: it builds or
reviews, and is never a partner or the conductor. Read its [profile](google/gemini.md) before the first
brief: it can't run commands in a Kerd job, so Kerd runs the checks. `agy` offers Carbon, Neon and
Helium. The fits summarise Google's [model guide](https://ai.google.dev/gemini-api/docs/choosing-a-model)
and its [Carbon page](https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-carbon)
(retrieved 2026-12-22). Helium passed Kerd's small entry test (2026-12-24: long-file reading, one exact
edit, reopening, refusals); that shows the route works, not how good its building is.

| Model | Fit, from Google's guidance |
| --- | --- |
| Gemini Carbon · `gemini-4-carbon` | Long unattended work and deep verification; Google's strongest reasoning model |
| Gemini Neon · `gemini-4-neon` | Complex interactive engineering, dense knowledge work and science, faster than Carbon |
| Gemini Helium · `gemini-helium` | High-volume work, parallel helpers and complex everyday tasks |
| Gemini 3.5 Flash-Lite · `gemini-3.5-flash-lite` | Google's fastest, lowest-cost general model, for high-volume tasks; not on Kerd's route |

**Older:** Claude Opus 5 (`claude-opus-5`, [profile](anthropic/opus-5.md)),
which Anthropic now lists as a legacy model, still available. Claude Fable 5.1
(`claude-fable-5-1`, [profile](anthropic/fable-5-1.md)), the previous Fable, still
available by its full ID; do not credit the earlier Fable 5 drafting trial or its
own results to Fable 5.2. **Previous OpenAI
line:** GPT-5.6 Sol, Terra and Luna ([profile](openai/gpt-5-6.md)) are off the API
catalogue's featured list and still in its full list (2026-12-21). In Codex, 5.6 Sol and
Terra left the picker for most users on 2026-12-02, and from 2026-12-23 the next message in
an affected thread moves it to GPT-6.2 Sol or GPT-6.1 Terra; the page notes exceptions. **Earlier GPT-6 models:** GPT-6.2 Astra
(`gpt-6.2-astra`, [profile](openai/gpt-6-2.md)), GPT-6 Astra (`gpt-6-astra`), GPT-6.1 Sol
(`gpt-6.1-sol`) and GPT-6 Sol (`gpt-6-sol`) ([profile](openai/gpt-6.md)) are off the featured
list and still in the full catalogue. Use any of these when a person asks for it
or a run is being reproduced; their evidence below stays theirs.

The four OpenAI descriptions come from the [official model catalogue](https://developers.openai.com/api/docs/models),
the model pages it links and the [Codex models page](https://learn.chatgpt.com/docs/models), retrieved 2026-12-21.
The Codex models page shows which of them a Codex job can ask for; what this
person's Codex offers depends on their plan and client.
The Claude descriptions come from [Anthropic's selection guide](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model),
except Fable 5.2's, which is from its [model page](https://platform.claude.com/docs/en/models/fable-5-2/overview) and the [models overview](https://platform.claude.com/docs/en/models/overview), and Opus 5.6's and Sonnet 5.6's, which are from their model pages ([Opus](https://platform.claude.com/docs/en/models/opus-5-6/overview), [Sonnet](https://platform.claude.com/docs/en/models/sonnet-5-6/overview)).
These descriptions do not establish that one provider is better at writing or
coding than the other. Broad text/image capability does not establish audio,
video, live browsing or native document editing in a particular job route.

Local evidence: [portable task-evidence summary](task-evidence.md), with the
original development-record locations and limits. The installed package does
not need the trial repositories or their private session metadata.
In the latter, historical `model/high` shorthand records the requested pair unless
separate runtime evidence establishes more. None of these is a matched tier or
effort sweep. A passed job is evidence for that job, not certification of a class.

## Who delivers and who reviews

Claude, Codex and Gemini may each build and review (the person's decision, 2026-12-24, replacing the
rule that the host's own workers build). Four rules decide:

1. **Fit first, pass or fail.** Leave out a model that can't do this job on its route: missing tools or
   access (a Gemini worker and a command-line Claude worker can't run commands), too small a context, or a
   poor result on similar work. Leave out a provider the person has ruled out. Before the first Gemini job
   that would see private material (code, notes or a diff), ask the person: how their `agy` plan treats
   content was not checked. Undecided means no Gemini for that material. Don't rank the rest by reputation.
2. **Then room.** Run `python3 <Conductor skill directory>/scripts/capacity.py` before each batch, even when
   the model choice is a repeat, and again after a limit or a reset. Go by what it says of each suitable
   provider, in this order (its table is sorted a little differently); between two with the same
   answer, take the row it lists first:
   - `use first`: good room, and a short limit resets within the hour, so use it now.
   - `yes`: good room.
   - `small only`: little left before a short limit resets. Short jobs only.
   - `save`: its week is being spent faster than it passes. Only when none of the above suits, and only for
     work that can't wait for a reset.
   - `wait` (a limit is nearly or fully reached) and `unknown` (couldn't be read): no new work.

   A model with its own weekly limit, such as Fable, can be out while its provider has room: read the notes.
   If nothing is left to send to, read again at the next reset it names; with none before the agreed end,
   that work pauses. When Claude's own reading fails and the session can see its figures, pass both with
   `--claude-week` and `--claude-short`; never guess one. Using a free usage reset needs the person's own yes.
3. **Hold some back.** Below a fifth of a week left, a provider gets no more builds if it runs this session
   or is the only one that can review what is being built. What a job will use can't be known before it runs,
   so from three tenths down send that provider one build at a time and read again before the next. Both
   figures are starting guesses.
4. **The reviewer comes from another company than the builder**: a fresh, record-briefed reviewer from
   another provider than the builder's, started through Agent (`start --kind worker`, read only): any
   suitable one with room, so usually Codex for Claude's work and Claude for Codex's or Gemini's. When no other provider can start, it goes to a fresh reviewer on a
   different model of the same provider, said as such; in an unattended run that piece waits instead.
   Work by several builders is split so that no company reviews its own part.

In an unattended run every piece is reviewed by another company's model before it counts as done, a named
partner's review included, so before the build starts, check that such a reviewer has room, or gets it back at a
known reset in time. Name the reason in the Fit line: what
the job needs, then room when room decided it. A model with no comparative evidence is a reasonable trial,
not a better model. A standing partner reviews only when the person chooses it; see “Plan independent review
from the pairing” in Conductor's review guide (`references/review.md` in the Conductor skill).

**Starting choices.** Candidates to try first when they have room; an “untried” one gets a small reading or
editing test in a throwaway copy before real work, and never makes its first appearance in an unattended run. Guesses to correct from results, not a
ranking:

| Job | First choice | Second choice |
| --- | --- | --- |
| A helper for unclear work or shaping a design | Opus, medium to high | Codex Astra, high |
| Building something well defined | Codex Sol, medium | Sonnet, medium; Gemini Helium, high |
| Writing tests | Codex Sol, medium | Sonnet, medium; Gemini Helium, medium |
| Code review, from another company than the builder | Codex Sol, high, or Opus, high | Gemini Carbon, high (untried in Kerd) |
| Reading a very large codebase | Gemini Neon, high (untried in Kerd) | Sonnet, medium |
| Interface design | Opus, high, with the person's sign-off | Codex Astra, high |
| Long test runs | No model: a plain command | Haiku, low, to read failures |
| Prose for the person | Opus, medium | |

### Task fit: what each kind of evidence supports

Profiles suggest candidates; results earn preferences. Keep the three kinds apart:

- **A vendor suggestion** (the provider's description, the profiles here) makes a
  model a candidate for a kind of task. It supports no preference.
- **Successful local use** (a recorded job on similar work that met its agreed
  outcome) supports trying that model again for similar work. One success is not
  a preference over models that were never tried on it.
- **Comparative evidence** (the same brief, inputs and checks run on more than one
  model, with the results recorded) is the only kind that supports preferring one
  model over another for that kind of task, and only as far as the comparison went.

Broad labels such as "coding" or "writing" are not task fits and never become fixed
provider assignments. Describe the task by its outcome, the judgment it needs and
the tools it requires, then ask which kind of evidence speaks to that.

## Make the choice

1. **Understand this contribution.** Identify the outcome, kind of judgment,
   consequences of error, required sources/tools, review independence and any
   actual time/resource constraints. Do not assign by a level name alone.
2. **Check what can actually do it.** Respect a requested model, permitted
   providers and data boundaries. Exclude routes missing essential tools/access.
   The bundled Claude worker has file tools, not shell: it cannot own a run-tests
   obligation without a separate authorized test step. Rendering/vision must
   actually be available for visual assessment. A bigger model cannot fix this.
3. **Prefer relevant evidence over reputation.** Consider suitable candidates
   from every available provider ([above](#who-delivers-and-who-reviews)), using the same success bar. Do not
   favor inherited settings, highest price, newest name or a familiar role label. Retain or inherit the current pair only after that
   assessment, with a task-based reason.
   With no comparable evidence, choose a defensible capability-first starting
   point, state the uncertainty and assess its first useful result. Missing
   historical evaluation is not a universal ban on trying a model.
4. **Choose supported effort, then prepare the prompt.** Use task evidence and
   current model/route guidance. Opus 5.5, Opus 5.6 and Sonnet 5.6 default to medium (5.6's levels recalibrated, so a 5.5 setting does not carry over); Fable 5.2 defaults to high on the API and medium in Claude Code,
   with its effort levels re-tuned, so a 5.1 setting does not carry over; the documented default is a starting point, not a proved optimum. For other models, use an evidenced
   supported setting or disclose the native default; never copy effort labels
   between providers as though equal. Apply the level through the route's control
   in the route table (“Prepare work the chosen model can do well” in Conductor's
   `references/model-jobs.md`):
   for a native Claude job that is the matching `kerd:<model>-<effort>`, `kerd:haiku-<low|medium|high>` for Haiku 5.5, or plain `kerd:haiku` only in a session that predates them, then confirm what ran
   with `job_evidence.py`. Load only applicable prompt guidance and
   keep the same outcome, proof and boundaries whatever the model.
5. **Explain briefly, run, learn.** Record the chosen model/route, requested
   effort, profile version, reason, relevant alternative and uncertainty in the
   existing job note. When contributors are dispatched, show the person a short
   useful explanation as the Fit line under the work grid (the startup contract,
   “One visible startup view” in Conductor's `references/orchestration.md`),
   not a selection approval form; one task the session does itself keeps this
   evidence internal and shows only its one plain line. Assess actual artifacts and feed findings into future choices.

Quality remains the agreed bar. Among routes with evidence they meet it, use
elapsed time and total resources per accepted outcome to improve efficiency—not
token price alone. If no suitable route fits a real allowance, propose a smaller
scope or staged delivery and obtain agreement; don't silently lower quality or
change a named model. No stated limit does not grant new purchasing authority.
These are product choices; vendor cost-first strategies do not override them.

For independent review, use a different suitable model where available, with
the original brief, raw artifacts and relevant sources. Different branding is
not proof of independence; avoid priming with the builder's verdict. If only
the same model is suitable, use a fresh session and disclose the limitation; an unattended run waits instead.
Do not add model-to-model conversation rounds without a concrete job to do.

Official basis for task-specific evaluation and quality-first optimization:
[OpenAI model selection](https://developers.openai.com/api/docs/guides/model-selection).
Effort differences and testing advice:
[Claude effort](https://platform.claude.com/docs/en/build-with-claude/effort).

## Examples of decisions, not routing rules

| Job | A defensible decision |
| --- | --- |
| Review a draft guide against supplied notes | Consider appropriate analysis-capable models from any provider. GPT-5.6 Terra has one relevant bounded example here; that supports considering a similar model, not superiority over Sonnet or Opus, and is not GPT-6.1 Terra's result. Use a different suitable reviewer from the builder. |
| Implement a change and run its tests | Choose a route with authorized editing and shell/testing. Claude's file-only bridge can contribute implementation, but cannot claim the test result; name who runs it. |
| Judge a diagram's readability | Require actual rendered-image access. A text-only reply about SVG source cannot establish visual quality, regardless of model tier. |
| Draft a novel executive recommendation | Consider strong reasoning/source-synthesis candidates from any available provider. Novel work may have no close local baseline; disclose that and independently check claims, options and decision consequences. |
| A well-defined build, and Codex has the most room (Conductor in Claude Code) | Send it to Codex Sol and say room decided. The review goes to a Claude or Gemini model. |
| A player has failed twice on the same step, or ran out of allowance | Move that step to another suitable provider with room and tell the person in the next report. A refused permission or a model declining the work is different: that goes to the person. |
| User says “ask Claude” | Use a suitable available Claude route. If unavailable, ask about the alternative; do not silently substitute Codex to keep moving. |

User-facing example: “I'll use an independent source-based review for this draft.
The selected route can read the notes and finished file. We have one similar
trial, but no evidence that it is the best model; the agreed checks still decide.”
In a real job, name the selected model and requested effort rather than hiding them.

## Keep it useful without building a benchmarking bureaucracy

Use local guidance first. Refresh the relevant official source when a new model,
changed CLI, capability conflict, provider change or adverse result makes it
necessary; do not browse the entire catalogue for every job. Check exact limits
when the job depends on them. Record catalogue/profile version and source date
in the choice note so past decisions remain understandable after guidance changes.
Preserve a prior version when changing a claim used in a recorded run.

Judge a result first by whether it met the agreed outcome; then by rework, human
intervention, elapsed time and usage. Record the actual model,
effort and tool access beside it (requested and observed kept separate), with the
task, checks and prompt/profile, so an observation is not credited to the wrong
thing. Unknown readings stay unknown. Keep the observation in the work's own
record and link the useful ones where the next model choice will find them (for
Kerd's own development, [task evidence](task-evidence.md)); no new routing
framework, provider quota, leaderboard or database.

When a comparison is worthwhile and authorized, hold the brief, inputs, authority
and success checks stable; allow each model an appropriate prompt and supported
effort. Record route differences. Include failures and retries, not only winners;
use order-balanced or blinded review where practical. Compare enough representative
work before a broad claim, without inventing a mandatory sample count. A routine
job need not run on several models merely to feed a leaderboard.
