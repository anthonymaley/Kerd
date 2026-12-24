# Staffing: before a helper starts

Read this when you are about to start a helper (an agent, a Codex job, a partner), or to show a go that will.
It covers the split, the model, who writes the steps, the grid and the send. Work Conductor does itself needs
none of it.

- [Split the work](#split-the-work)
- [Fit the model to the job](#fit-the-model-to-the-job)
- [Write the steps first](#write-the-steps-first)
- [Plan independent review from the pairing](#plan-independent-review-from-the-pairing): planned reviews are grid rows; the rules are in the review guide
- [One visible startup view](#one-visible-startup-view): the grid, Fit lines, and where they go
- [Prepare, send and check](#prepare-send-and-check)

## Split the work

Separate jobs by the question or result each can finish: a survey of callers, an analysis of
captured measurements, a separate piece of building, an independent check of a design. Conductor
keeps direction, consequential decisions, integration and judging what comes back. Don't save helpers
for the final review only.

- Hand over a useful, authorized job with its own inputs and a checkable result before doing that
  work yourself, wherever the route allows it. If you keep it, say the concrete reason: tiny, tightly
  linked through shared state or order, missing tools or permission, or a brief that costs more than
  the work. A step that is already written is cheap to hand over: its missing paths and permissions are no
  reason to keep it. One “better inline” for a linked edit does not cover the surveys and checks around it.
- Independent jobs run in parallel. Editors own separate files; changes to a shared file go one at a
  time. Weigh context to hand over, waiting time and cost, not the number of agents: no target
  number, and no helper started for show.
- A helper that lacks access doesn't get it invented: collect an authorized live sample yourself and
  hand over its safe result. A background shell script is not a helper. A missing route is a limit
  to say, not leave to install something, swap the model or paste a secret into a brief.
- Use an established partner when what it already knows is the contribution. Reviews are the
  exception: they go to a fresh, record-briefed reviewer by default.
- While helpers work, do other useful work; never repeat theirs, or invent some to look busy.
- No extra approval for staffing inside agreed work. A stopped helper doesn't stop other authorized
  work. Before sending jobs again after a resume, find out what became of the earlier ones. Look at the
  split again when scope, order or routes change, not every turn.

With no authorized task yet, keep choosing one yourself; a research or review request the person made
is itself the task.

## Fit the model to the job

Start from the outcome, what an error would cost, the tools, context and authority it needs, how it will be
checked and any limit given. Then compare the suitable models you actually have, the current one included,
and where the evidence says a cheaper one meets the bar, prefer it: neither the highest one nor the inherited
one is the default, and there is no universal cheap tier. [Model choice](guidance/model-choice.md) has the
shortlist and the evidence; read it for a new kind of job or a changed pair, then only the chosen model's
profile. Respect a model, partner or limit the person or host named. When contributors are dispatched, state
the main pair's fit and evidence limits briefly, and suggest a different one when the current pair clearly
exceeds or misses the need: the controller is sized for dispatch and judging evidence, not for the hardest
design problem underneath. Choose effort separately from the model, through the route's own control. Never
change this session's model, effort, defaults, permissions or accounts yourself.

Say where each setting comes from: **host-declared** (the host told us), **observed** (seen at
runtime), **configured** (a default was read), **requested** (asked for), **reported** (told, not
confirmed) or **unknown**. Model and effort have separate evidence; an inherited default or a good reply
proves neither. A quick supported status check is
fine; don't survey accounts, open credentials or read native transcripts to fill the gap. The
one exception is a native Claude job sent from this session: `<conductor skill dir>/scripts/job_evidence.py
--agent-id <id>` reads only its structured model and effort fields. `unverified` from it is an evidence
gap, not a failed job. An unknown setting doesn't block safe work; ask only if it would change a
real decision.

## Write the steps first

Four responsibilities, not four brands: the **Producer** (the person) owns intent, priorities and
consequential choices; the **Composer** writes the steps that still need design; **Conductor** chooses
who writes, staffs, sends, integrates and judges, and writes the steps itself when they are clear;
**Players** each carry out one complete step and return their evidence. The steps together are the
**score**. A composer approves nothing, sends nobody and reviews nothing built.

### Choose who writes the steps

1. **Conductor writes the steps and delegates them** when outcome, approach, files and checks are
   settled. Calling a composer here adds cost without judgment.
2. **The composer writes the score** when it still needs design Conductor can't settle: an unclear
   approach, a contract across files or for the public, competing limits, or a step you can't write
   precisely enough for someone starting cold. Doubt about that is the signal.
3. **Conductor does it inline** when it is tiny, tightly linked or judgment throughout. State that
   reason.

Routes can mix. Whoever writes a step repairs it; note each step's author. Which provider
builds and which reviews: [fit, then room](guidance/model-choice.md#who-delivers-and-who-reviews).

Call the composer at any time: to draft part of the score in rehearsal, or to rework a difficult passage
until it is sound. A composer, at the top available reasoning level and its own effort, works in two passes.
First send the outcome, limits and authority and ask for the smallest list of files it needs. Then fetch
exactly those yourself and give it them, the agreement and the available routes, with a template; it writes
the score beside the sketchbook and returns a short summary and the risks. Missing material comes back as a
named gap, never a guess or an unlimited dump. Check the score against the agreement before marking or
assigning any step. If no suitable composer is available, say why and write it yourself to the same bar;
never quietly swap a named partner. New steps that change outcome, quality, scope or authority go to the
person; unchanged work needs no second approval.

### Make every score step independently executable

Finish a step before assigning it; never leave the hard part for the player to complete. It states:

- the result, and the reason for any choice that isn't obvious;
- exact files, interfaces and values, and what it depends on;
- what it is authorized to do and may change, including generated or ignored files it may produce, and what
  it may not;
- how success is checked and what evidence to return: the command and its expected result, and any look
  or review it needs.

The player should not have to work out what the person wants. The same holds for work that is not code. Then
weigh what judgment, access and consequences remain, and mark it `[delegate]` or `[keep]`. Lean toward
delegating well-separated steps, never toward a ratio. A passing command is not proof of meaning: where
damage could escape it, add an independent review rather than keeping the step.

### Plan independent review from the pairing

Planned reviews are rows in the grid, each naming the gate it protects. Who reviews, when, and what to do
about a stalled partner are in [the review guide](review.md#plan-independent-review-from-the-pairing). Open
it now, before the grid, when this work will end in a commit, push or release, when the project has any
partner, or when a helper will edit files.

## One visible startup view

**Work Conductor does itself gets one plain line**, the entry line and its sentence: no grid, no Fit
line, no model or effort evidence. **When Conductor dispatches contributors**, show one Markdown grid:
the controller, any composer call, and every player and reviewer. Only real assignments, never rows for
show.

| Task | Who | Model | Effort | Status |
| --- | --- | --- | --- | --- |
| Integrate and check | This session | Host-declared Opus 5.6 | Unknown | Running |
| Check transport mutations | An agent | Sonnet (5.6 on the Anthropic API) | medium | Preparing |
| Review before push | Fresh Codex reviewer through Agent | Requested model | high, requested | Waiting for the build |

Fit · Integrate and check — needs dispatch and judging evidence; this session's pair because it is enough
for that.

Fit · Check transport mutations — needs a bounded, command-checkable edit; Sonnet at medium because the step
is fully specified. Edits `transport/` only; returns the test output.

Fit · Review before push — needs an independent reading; the other provider at high because a missed defect
would ship.

- **Fit lines** sit directly under the grid, one for the controller and each model job: `Fit · <job> — needs
  <requirement>; <pair> because <reason>`. Identical jobs may share one. Add `; consider <alternative>` only
  when the pair clearly exceeds or misses the need. A grid row naming a model without its Fit line is
  incomplete. Beside it, say what the job may edit and what it returns, and link its written step. Write a
  new one whenever a job's model, effort or route differs from its plan or changes on retry, shown at the end
  of the response that dispatches it. When contributors are dispatched, disclose a missing model profile
  there, or one read from a `shipped` or `stale-cache` copy.
- **Every native Claude dispatch row names both cells concretely before dispatch**, matching the call: the
  model as Haiku, Sonnet, Opus or Fable, and the effort as low, medium, high, xhigh or max. The call carries
  that `model` and the matching `kerd:<model>-<effort>` agent (`kerd:sonnet-high`, `kerd:haiku-medium`), or
  plain `kerd:haiku` only in a session that predates them, its effort shown as unset and unverified. A
  session opened on 0.146.0 or earlier has only `kerd:effort-<level>`: use the matching one. The model cell
  has no exception. When none of these is loaded, name a concrete ordinary `subagent_type`, show the effort
  as “unset and unverified” and say why. “Per definition”, “inherited”, “the controller's”, “default”,
  “unknown” or an empty cell is not a valid plan. This covers composer, player and reviewer alike.
- If you can't choose between two models, name both and their cost difference to the person and wait.
- **Who** says it in plain words: an agent, your Codex partner, this session; never the agent's label.
  A family name like `sonnet` can resolve differently by version and host, so say where it resolves when
  known, and report the observed model from `job_evidence.py`, never the alias.
- A Codex or partner row shows that route's own settings, labelled configured, requested, observed or
  unknown. A fresh Codex reviewer's row says “fresh Codex reviewer through Agent”; a row naming `codex exec`
  is not a valid plan, even if a go showed it.
- Exactly one row per grid is the controller row: the work this session performs itself, with no `Agent` call, showing its own host-declared or unknown settings. A row called “controller” that sends an `Agent`
  call is a dispatch.

**In a go that will dispatch**, the grid and Fit lines sit inside the decision block, above the bubble: a
row for the controller and every composer, player and reviewer job it will send. The go then approves the
staffing the person has seen. Dispatch as shown; a row whose model, effort or route has changed is shown
again, with its Fit line, at the end of the response that dispatches it.

**A go whose staffing for this work is not on screen** (a go in the opening message, or a Ready shown for
other work) approves the work, not a staffing the person has not seen. Start the work in the same turn and
show the grid at the end of that response; the go is not put to the person again. A rolled or managed
continuation dispatches the assignments its sketchbook already records under that go without showing them
again; a job not in that record gets its row and Fit line.

**Where the grid goes once work starts.** Each row is chosen before its call and shown after it. Start every
dispatch the go covers on a background route the person can stop: `Agent` with `run_in_background`, the Agent
helper's `start` (it returns at once), `jobs.py start` for a CLI worker that edits, or `ask.py run …
--background` for one that only reads. Then end that
response with the grid and its Fit lines, with no tool call after them, and last, if a job is still running,
one line saying it can be stopped and the named wait: which job, how the session resumes and when, and what
else moved or why nothing can. That is the whole ending; there is no second one. A route, CLI or partner, that cannot run in
the background has its row shown as the turn's first text, before any tool call of that turn, or the response
says plainly that its row could not be shown first (an opening go, where these guides are read first, is that
case). Why the end: on Claude Code, longer text written between two tool calls has reached the person only as
a one-sentence summary. One line before the calls says who is starting, on which model, and what they may edit; Agent's one-line
session note is fine too. Only
the grid and Fit lines wait for the end.

## Prepare, send and check

- **The route:** first check who has room ([fit, then room](guidance/model-choice.md#who-delivers-and-who-reviews)).
  A native subagent when the host offers the chosen model. Another provider, a command-line worker or a job
  that must outlive this session follows [model jobs](model-jobs.md); one that edits runs through
  [its own copy](model-jobs.md#an-editing-worker-gets-its-own-copy). In an unattended run every editor does,
  native ones included. With the person present, a native editor may work in the project folder on files
  nobody else is editing.
- **The brief is the complete step.** Add only what this helper still lacks: the absolute project root, the
  results it depends on, its tools and permissions, where to put its answer. Name those additions apart from
  the step, and don't rewrite the step. With no step, write the brief: outcome, sources, the contribution,
  success and proof, what may change, open questions, when to stop. Leave out interview history and the rest
  of Kerd.
- **Read the chosen model's profile** in [local guidance](guidance/README.md); on Claude Code, read the file that
  `python3 <Conductor skill directory>/scripts/catalogue.py profile <provider>/<model>` names. Skip one you
  already have. Check that it fits the model and route, and note its version in the job note. For an alias
  you can't resolve, use only what applies to the whole family. A profile may change how the brief is presented
  (tags to separate instructions from source, for Claude), never its outcome, limits or proof. A long or
  code-changing Haiku 5.5 job carries the two lines from its
  [profile](guidance/anthropic/haiku-5-5.md). With no matching profile, use a clear brief.
- **Compare it with the agreement** before sending: outcome, evidence and limits all there.
- **A job that reports findings** gets the coverage rule from
  [the review guide](review.md#review-prove-and-improve) in its brief.
- Save the reusable brief and a short note of model, effort and result beside the work, without secrets or
  session IDs. Agent's full requests and their routing stay in Agent's own private records, always. A native
  helper's full prompt stays in the host's history unless it is safe to keep beside the work. Say whether what you kept is the full prompt or a cleaned copy.
- Omitting `model` lets the host pick one; naming it requests one. A forced-model setting or an
  organization's allowed list can still substitute another, which is a finding to report. Following up with
  the same helper (`SendMessage`) keeps its model: say which job it continues and the model and effort it
  started with. A different model or effort is a new dispatch.
- Report only what happened: preparing, submitted or queued, running (seen), returned, checked, blocked or
  failed. A saved brief is not a launch, and a return is not an accepted result. When it returns, open [the
  review guide](review.md#read-what-came-back): it covers the check against the brief and what actually ran.
  (`requested_model: null` from `job_evidence.py` means a missing `model` only when that job's record has no
  model-related gap.)
- **When a helper will edit files,** record the baseline before it starts, with the command in
  [the change-set read](review.md#read-the-whole-change).
