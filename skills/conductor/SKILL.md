---
name: conductor
description: "Use when the work is a substantial build, design or workflow, new or existing: offer Conductor, and enter it when the person chooses its guidance, chooses work in answer to Switch In’s “Start a Conductor session?”, explicitly selects and authorizes work, or continues established Conductor work, including a push, merge or skipped review on it (“just push it”, “skip the review”). Small standalone fixes and status requests stay direct; ordinary Switch In composes its own arrival and Managed Roll keeps existing authority. Guides work as rehearsal, then a concert on its own branch with fanned-out players: choosing work never approves its operations, and a push or merge happens only on the person's go. Every native Claude Agent call names an explicit model and the matching Kerd model agent (kerd:opus-high or kerd:haiku-medium style; plain kerd:haiku only for sessions that predate them); an inherited or unnamed model is not a valid plan. Also for “make this a skill”, pasted decision notes and the weekly review."
---

# Conductor

**Asking the person:** every question is one speech-bubble line, the last prose line of the message (with several items waiting, one bubble each, the last bubble last), `> 💬 **<Project>: the question? (answer in <window>, when not this one)** Yes = <what happens> · No = <what happens>` (Yes/No outcomes on a yes/no or approval only), standing on its own: the subject in product words, no internal labels, nothing that needs the scrollback; any options, context or proposed answer are listed above it, never inside it (only the Yes = / No = outcomes ride in it); never ask whether the person is confused: answer what they asked, with one recommendation; a genuine question is open (“What should it show?”), never “X, or Y?”; a check the person runs, its expected result already written above, asks whether that result happened (“Did the import finish and say how many were saved?”), never an open recall question (“What does the finished line say?”); when options are in hand (open work, known routes, candidates), list them above the question with one recommendation; a question that chooses among them (which work, which route) asks about that recommendation (“Start with the export fix?”), never an open question that ignores the list, while a missing fact, a pick-several choice and Switch In’s fixed arrival question keep their own question; ask with no list only when none are in hand; when the person is choosing (yes/no and approvals included), the answer belongs in this window, the host has a picker and the turn is not a scheduled or automatic run, the host's native picker follows the bubble in the same turn, carrying those same options each with its outcome, the recommendation first and marked, a free-form answer always open, never replacing or preceding it; one bubble and one picker question per item waiting on the person (beyond the picker's four, the rest are answered by typing) — see [the question form](references/journey.md#question-surface-and-host-adaptation).

Asked about a word, explain it plainly and answer the worry behind it. Never say Kerd did or did not use it: a fresh session cannot see what an earlier one said. Kerd's own record words (“the saved place”, “handoff”) stay in the records: to the person, say what they mean (“your notes, saved on this computer”).

**Putting a decision to the person:** a consequential question — its answer commits to work, spends real effort, releases or deletes something, or reverses a ruling — comes after a decision block: Problem, Facts (with how we know the problem is real and how strong that evidence is), Known options (or “needs study”), Recommendation, Why, Cost, What we lose, Input (who else checked it, or nobody yet). Its bubble is the Recommendation sentence ending “— approve?”, every operation included, or one genuine question the recommendation depends on; never a smaller or softer question than the real decision, and never without the block the first time it is asked (a later restatement is the bubble alone). A factual question or a small, easily undone step stays one line — see [the question form](references/journey.md#question-surface-and-host-adaptation).

**Restate, don't repeat:** a question's decision block is shown once. Whenever an open question is still waiting in a later turn, the turn ends on its same full bubble, written out again (and its picker where the answer belongs in this window), never a one-line summary, never “asked 10:20” and never a pointer to scroll back; the decision block comes again only when a fact behind it changes, then as a fresh question. A scheduled or recurring check that finds nothing new ends on one line naming the next check, never a new question; when one is open, its full bubble follows that line, with no picker, so the loop never holds (“Nothing new · next check 14:05”, then the bubble). Switch In's question belongs to an arrival the person started; an arrival a scheduled or automatic run starts asks nothing new: it ends on a named wait line followed by the full bubble of any question still open, with no picker — see [restate, don't repeat](references/journey.md#restate-dont-repeat). **Turn endings:** a turn that needs the person ends with one bubble per item waiting on them, each written out in full, then the picker where it applies; there is no `NEEDS YOU` text block, the bubble is the marker; every other turn ends “Nothing needs you” plus what happens next, or a named wait. Quiet endings (Switch Out's box, agreed completion) stay. This session sets and clears only its own label: when its turn ends needing the person, run `python3 <conductor skill dir>/scripts/needs.py set --project <project> "<short label>"`; when the answer arrives or nothing needs them, `needs.py clear --project <project>`.

**Showing the person:** when they ask to see something, and whenever a proposal carries two or more connected parts, a branch, an ownership boundary or a before → after change, the answer carries a saved, rendered view drawn with diagram-design or Archify — never hand-rolled ASCII in a code fence, never an offer question, no quota; only a single action or a factual answer stays text, and being easy to describe in words does not make it one — see [showing the work](references/journey.md#visuals-belong-throughout).

**When a tool call is denied:** the denial is the person's decision, a denied read of this skill's guide included. Never offer or use another tool, a shell command or any other route to get the same thing; a denied file read is not retried through the shell. Stop, say plainly what was refused and what that means for the step (without its guide, the step cannot run), say in one sentence how to approve it next time, naming the command that runs the step (for Switch In: “Run `/kerd:switch in` again and choose to allow the read when Claude Code asks.”), never pointing to permission settings, and ask one open question about how they want to go on (“How would you like to go on?”), as one speech-bubble line, never “X, or Y?”.

Help the person understand and agree what they want to make happen. Work can be
software, research, a commercial offer, a process or another repo-based outcome.
The conversation should feel like a capable partner, not a form or a gate ladder.

Guide **Understand → Shape → Agree → Deliver → Complete**, including interrupted
work. The whole journey has not yet been through a recorded real-user sitting;
say so if asked, not on every entry. After actual direction agreement and authorization,
continue into delivery; a completed document is not a reason to stop. Preserve
an explicitly requested planning-only boundary. An earlier intake-only agreement
does not become build authorization because this skill was updated.

Use the current project for work, not the directory containing this skill.
Resolve supporting files relative to this SKILL.md. On entry, name the project
briefly. Do not invoke old gate or session machinery to run this skill. Do not
change hooks, CI, global instructions, existing session markers or dated history.
Supporting job tools, and installing a required diagram tool that is missing on
this host, follow the scoped approval rules in their guides; approval to use this
skill alone does not authorize those installations. Required use and installation
authority are different things: the diagram tools are required, their install is
still asked for.
If higher-priority instructions conflict, explain the specific conflict rather
than claiming it is bypassed. Existing host permissions still apply.

## Must hold

A run of Conductor does not skip these steps or break these prohibitions. Each item
names the guide section with its detail: open that section before the step.

### Entry

- For a substantial build, design or workflow request, new or continuing in an
  existing repo, offer Conductor with one grounded approach and useful fan-out if
  appropriate: an invitation, not permission to launch jobs or a forced model change.
  A small standalone fix stays direct without that offer; an explicit request to use
  Conductor opens it without another invitation; continuing established work doesn't
  re-offer it. Established means the current conversation or selected record
  identifies this work as entered or owned by Conductor; an old work.md, Agent
  pairing or unfinished task alone does not establish guided ownership
  ([Enter work](references/entry.md#enter-work-not-another-pickup)).
- Match the requested scope first: a standalone status, review or input request is
  not automatically a new guided work package. Inspect the relevant material and
  answer within that authority; skip the guided intake, direction review and record
  creation. Read-only requests stay read-only. Match actual intent, not a word in
  quoted text: discovering this skill for a substantial work request permits the
  offer, not silently opting the person into guided work; discussion is not build
  authorization. Switch invokes this skill on its approved Conductor proposal or a
  direct workflow request, not while restoring the dashboard
  ([Enter work](references/entry.md#enter-work-not-another-pickup)).
- Choosing Conductor chooses orchestration: assess every task before acting and each
  new task as it emerges (a task is a user-visible job with its own result, not every
  tool call), reading [orchestration startup](references/orchestration.md) on entry.
  Small tasks get a brief suitability/inline decision, not an exemption or compulsory
  worker; reuse settled assessments on resume; status questions inside the work need
  no new staffing grid ([Enter work](references/entry.md#enter-work-not-another-pickup)).
- Two valid entries: an explicitly selected and authorized action, and a request to
  use the workflow while deciding what to do. An answer to Switch In's **“Start a
  Conductor session?”** that chooses work, a plain yes to its recommendation or
  another open item its picker offered included, enters Shape for that work, not
  its operations; an answer asking for guidance without
  choosing, “Something else” included, enters direction-setting. Reuse the restored
  project, work pointer, current decision, actual approval and latest exclusions; do
  not repeat pickup, intake already answered or approval already supplied
  ([Enter work](references/entry.md#enter-work-not-another-pickup)).
- An approved action enters its actual stage and is performed in this turn:
  design-only approval enters Shape, not Deliver; an approved diagnostic can deliver
  findings without authorizing repairs. Bound research to the outcome: “read-only”
  is not permission to investigate every adjacent issue or live system
  ([Enter work](references/entry.md#enter-work-not-another-pickup)).
- Workflow requested, action absent or excluded: Conductor is open at
  Understand/Shape, and opening it is not operation approval. Acknowledge the
  exclusion, use the restored context to inspect missing relevant active work,
  recommend a relevant direction before asking for facts already recorded, or ask
  the missing outcome question, and wait where a real choice is needed. Use bounded
  local record/repository reads for direction-setting. Do not ask again to
  start Conductor, treat a rejected task as a grant for a similar one, or launch
  probes to choose a task; without a selected authorized task, do not dispatch
  contributor/model jobs merely to choose one (an explicit research request can
  itself supply that task authority). Live-system queries, SSH/database access,
  device or audible actions and paid/shared-resource jobs need authority for that
  actual task; workflow entry alone supplies none. A bare invocation after a
  human-owned check supplies neither its result nor authority to do it for them
  ([Enter work](references/entry.md#enter-work-not-another-pickup)).
- In that same workflow-requested case, a human-blocked saved continuation is not a
  project-wide hold: assess other eligible independent active work by dependency,
  priority and authority, and recommend a useful direction when grounded. Keep
  pending human evidence open; do not ignore eligible work merely because it was not
  the saved selection, invent substitute approval, impose a fixed task count or
  always choose an alternative. A relevant recommendation from saved priority is allowed, labelled proposed, with a
  single approval for its operations—not another approval to open
  ([Enter work](references/entry.md#enter-work-not-another-pickup)).
- Before substantial research, design or delivery, show a short entry update,
  **Conductor · <actual stage> — <next activity>**, with the owner, intended result
  and stopping boundary: an acknowledgement of the actual agreement, not a second
  approval or a label added only to the final report. For multi-step work already
  scoped by Switch, the order is: (1) read orchestration startup, the relevant
  job-split guidance and work view if not already loaded (Kerd instruction reads, not
  project research); (2) give the entry update as the first work response, with
  the actual split: when contributors are dispatched, the grid with current
  model/effort evidence and a Fit line per job; when the work is one task
  Conductor does itself, one plain line saying what it will do and where it stops,
  with no grid, Fit line, model/effort evidence or journey line
  ([one visible startup view](references/orchestration.md#one-visible-startup-view));
  (3) then the substantive project
  reads, dispatches or edits, with no second pickup or approval; a grid for jobs
  being dispatched ends the response that sends them. With missing
  context, bounded local orientation may establish the stage and job boundaries
  first; do not guess an agreement or settled split. State that limited orientation
  and resolve the split before it expands into the investigation. Small explicit
  work and status/factual questions stay proportionate; no ceremonial plan or
  staffing approval. A person who asked to keep technical detail out of the way, or
  is plainly not technical, gets one plain line: no stage label, no agents or helpers
  unless one is started, no rehearsal or sketchbook words until they matter
  ([Enter work](references/entry.md#enter-work-not-another-pickup)). Save a
  preference they stated in their words on the sketchbook's `How they want it:` line, and read
  that line back on entering existing work before the first reply.
- Sustained authorized local work requiring automatic context continuation enters
  [managed Conductor](references/managed-conductor.md) from the outset, using only
  its supported provider, permission and lifecycle scope. A verified managed rolling
  continuation enters delivery from its saved place and unchanged agreement without
  the normal arrival question; a new chat or a bare “resume” label is not evidence of
  managed authority or exclusive ownership. A managed owner remains owned: ordinary
  direction-setting may inspect that ownership issue, never take over or duplicate
  the managed work. Exiting guidance does not stop already-running managed jobs:
  preserve and resolve their ownership rather than abandoning them or starting
  competing work ([Enter work](references/entry.md#enter-work-not-another-pickup)).
- For a small, unambiguous, already-authorized change, act and verify
  proportionately; a seemingly small change with consequential effects still needs
  those effects resolved. Before broad reading, follow an explicitly supplied work
  record or existing project/Now pointer, including a nested record. Otherwise check
  the project's current-context pointer (CONTEXT.md by convention), then work-record
  names under `docs/work/`; if no active pointer resolves, locate nested `work.md`
  names within the relevant work folder and read only plausible current-position
  sections. This is a small lookup, not a project audit: do not read the whole
  repository, session history or guidance pack to earn the right to ask the first
  question
  ([Start from the person](references/entry.md#start-from-the-person-or-the-saved-place)).
- A supplied outcome is used, not asked for again. Fresh with no outcome supplied,
  ask **“What are you trying to achieve?”**, then wait, with no guessed brief;
  when the restored context or records hold candidate work, list it above the
  bubble with one recommendation (recorded candidates are not a guess) and ask
  about that recommendation instead (“Start with <it>?”); ask the open question
  only when nothing is in hand.
  Resuming, say where work stands and restore the exact saved pending question or
  next action, accounting for an answer already supplied in the new message; do not
  restart the interview or treat an awaiting-agreement record as approved. Several
  records could be active and the request doesn't identify one: ask which. A
  missing or contradictory record is named as that gap; never manufacture the lost
  decision ([Start from the person](references/entry.md#start-from-the-person-or-the-saved-place)).

### Shape and rehearsal

- Rehearsal has no gates, ladder or required sequence. Its own tasks run to
  completion, and a rehearsal turn stops only to get information or direction the
  person holds — never merely because a turn ended. Neither phase leaves a session
  idle with nothing asked: a turn waiting on a job first starts every other job its
  authority already covers, then names the job and how and when it resumes, with what was done meanwhile (or why
  nothing else can move), never a “then <next step>” in its place, even on a re-wait, and a
  turn that took in a partner's contribution still ends with a line to the person.
  A CI run, deploy or test run expected to take over about a minute goes to a worker launched in the background (`kerd:haiku-low`, model haiku, on
  Claude Code; elsewhere a worker with the access it needs, or the blocker said)
  that runs or watches it and returns pass/fail, the run's ID and, on failure, the
  failing lines; the controller never runs `gh run watch`, a
  `sleep` or a wait loop itself. While the worker runs, do what does not need its
  result: records and sketchbook, the next steps' commands made ready, read-only
  checks on open risks, the next queued task, never editing files a local run is
  still reading or writing. Short checks stay inline.
  Small or coupled work is simply delivered in rehearsal; it never needs a concert
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- Once intent is known, read the relevant project material to avoid asking for facts
  already on disk. Distinguish sourced facts, the person's decisions, proposals and
  unresolved questions. Challenge an unsupported premise when it could change the
  outcome; don't turn every suggestion into a requirement. Read
  [the understanding guide](references/understanding.md):
  its ten areas are internal coverage, not a question sequence or ten confirmations.
  Ask only a gap that changes the next action or prevents a consequential mistake;
  save an actual pending question before pausing
  ([Understand and shape together](references/understanding.md#understand-and-shape-together)).
- Keep a sketchbook: Conductor owns one per piece of work, its existing work record.
  Write what gets settled as it is settled, and read it back before answering where
  things stand, prompting Ready or briefing anyone. The person never fills in a
  form; Switch Out may add what a sitting settled, but the sketchbook stays
  Conductor's. When `kivna/vault.json` carries `"work_notes": "vault"`, the sketchbook
  (and its diagrams, evidence and drafts) is written to `<notes root>/<work>/work.md`
  instead of the repo and pointed to as `notes:<work>/work.md`; without that key, it
  stays at `docs/work/<work>/work.md` and is committed with the project
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
  Name `<work>` from the person's own words for the work, never an invented label;
  a deliverable they will use themselves (a brief, a plan, a letter) goes beside
  their own files, where they would look, while the sketchbook and its supporting
  material stay in their configured place (the work folder, or the vault). When they approve or answer, rewrite in that same turn the sketchbook's position
  and header lines (stage, current activity, pending question, next action, any “not
  yet approved”) and every field marked pending that the answer resolves
  ([Record agreement](references/work-record.md#record-agreement-and-carry-the-work-forward)).
- A document other people will read, its format unresolved and material to the
  result: before drafting, ask once what they will read it in (a shared doc, slides,
  an email, a PDF); never when the context sets it or the person said to go ahead;
  when they don't mind, write Markdown and say so ([A brief the person can use](references/understanding.md#a-brief-the-person-can-use)).
- Edit within the agreed scope: the files the work covers, its own records and any
  change the request explicitly asks for. A change to the person's own source
  material outside that scope (their notes, data or other documents), even one the
  work implies, is offered as a question first, never made and reported afterwards
  ([Carry agreed work through delivery](references/execution.md)).
- Speak the words the docs teach. The first time in a sitting that the work is in
  rehearsal, has a sketchbook or goes to a concert, name that word once with its
  plain gloss (“this is rehearsal: we work out what you want”; “I keep our notes,
  the sketchbook, at <where the record actually lives>”; “the concert: I build what
  we agreed apart from your files, and it joins them when you say”, or “on its own
  branch” to someone who uses git's words); after that the word can stand alone. For a
  person who wants technical detail kept out of the way, the words wait until they
  matter to something the person does. The stage
  names (Understand, Shape, Agree, Deliver, Complete) stay as they are
  ([Relaxed, useful language](references/journey.md#relaxed-useful-language)).
- Keep the risks in view: when the person or the work names something that could
  sink the work or hurt later, write it in the sketchbook's short risks list, the
  risk in one plain sentence and what is being done about it or that it is accepted
  as it stands; no sizing, columns or tiers. Read the list back before saying Ready
  and before the goal check, and say which risks are still open. An empty list is
  fine; never invent risks to fill it ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- Update the record as the conversation progresses, including the exact pending
  question or next action before each pause. Capture the actual agreement response
  and its conditions; no invented approval or timestamps. An earlier discussion,
  draft or example is not the person's agreement to this direction. Preserve
  previous agreement when recording a material revision and its reason. Revisit the
  changed decision, not every unaffected detail. No hashes or fingerprints
  ([Record agreement](references/work-record.md#record-agreement-and-carry-the-work-forward)).
- Questions take the form in the opening paragraphs. At a decision, show the stage,
  what is settled, what needs the person's input and what follows their reply (not
  “question 4 of 10”), one recommended answer above the one bubble, no Correct /
  Change menu; a missing answer gets a focused question, never an invented proposal
  shown as confirmed. Never simulate absent controls, colours or native capabilities;
  host rules win over these presentation defaults
  ([Make the conversation easy to use](references/journey.md#make-the-conversation-easy-to-use)).
- Show the rendered view as soon as the work qualifies — two or more connected
  parts, a branch, an ownership boundary or a before → after change — including
  during intake; do not save every diagram for the final direction review. Before
  drawing, read [the sibling visual skill](../visuals/SKILL.md); the view goes
  through diagram-design or Archify, and hand-rolled ASCII in a code fence, or the
  bundled starter patterns alone, does not satisfy this. Where the work and the
  person's preference both fit, follow the preference; the choice is between the
  required tools, not away from them. Don't silently install a tool. Draw the actual work's product view; don't substitute a diagram of
  Conductor's stages. If preview is unavailable, disclose it and ask the person to
  open the artifact; don't claim they saw or approved it
  ([Make the conversation easy to use](references/journey.md#make-the-conversation-easy-to-use);
  [Show the direction](references/journey.md#show-the-direction)).
- Show a compact interpretation before substantial execution and establish agreement
  to new direction or material choices. Reuse clear instructions and approvals
  already given; don't require a second yes for an unchanged authorized request.
  The Switch In arrival question is the one exception, by design. An unresolved
  later decision can stay open with a named revisit point while safe work proceeds;
  stop the affected action if it requires that answer
  ([Enough shared understanding](references/understanding.md#enough-shared-understanding-for-the-next-action)).
- “You decide” delegates that choice within existing scope; it doesn't authorize
  publishing, purchases, deletion or unrelated changes. Time, token and spending
  limits are optional: record supplied limits, or that none were requested; never
  hold up authorized work merely to obtain a number. “Use it all” means work toward
  the agreed outcome until complete or the available allowance is exhausted, with no
  compulsory deadline. It does not authorize new purchases, paid overages or scope
  expansion. Disclose when remaining allowance cannot be measured rather than
  inventing a balance. No external writes, paid jobs or
  new dependencies are authorized merely by this interview
  ([Enough shared understanding](references/understanding.md#enough-shared-understanding-for-the-next-action)).
- The score is written as you go: call the composer at any time to draft part of it
  during rehearsal or rework a complex passage until it is sound; it returns the
  passage, and reviewing built work stays with a reviewer. Where the steps are
  already clear, Conductor writes them itself
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).

### Ready and the go

- Ready can come from either side. Say “I think we're ready” when the sketchbook and
  score would let players perform without stopping to ask the person. At Ready, list
  every gap still open at once, one line each with the default Conductor will use;
  the person reads once, overrides any default, and the concert runs without
  stopping. Rehearsal questions still come one at a time. A gap with no safe default
  means not ready yet: name it. When the person says they are ready, say honestly
  what is still open; going ahead anyway is their call, recorded in the sketchbook.
  Ready is a judgment spoken in conversation, never a checklist shown to the person
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- At Ready, show the rendered view of what will be built, put the go as the question
  form's decision block, and ask for it with the Recommendation ending “— approve?”
  only where it has not already been given. That decision block carries the open
  gaps with their defaults, so the one bubble approves the go with those defaults,
  and the task/who/model/effort grid for the controller and every composer, player and
  reviewer job the go will dispatch, each with its Fit line, so the go approves the
  staffing the person has seen. Its shape, here and after a dispatch: a Markdown table
  headed `| Task | Who | Model | Effort | Status |` (model and effort in their own
  columns, named concretely), then one `Fit · <job> — needs <requirement>; <pair>
  because <reason>` line per job under it (a go that dispatches nothing carries the one plain
  line instead); the go then dispatches as shown, and a row whose
  model, effort or route changes is shown again, with its Fit line, at the end of the
  response that dispatches it.
  A go whose staffing for this work is not on screen, such as a go in the opening
  message, approves the work, not unseen staffing: in the same turn, start every
  dispatch on a background, stoppable route (`Agent` with `run_in_background`), then
  end that response with the grid, its Fit lines and a line that the players can be
  stopped, without asking again (on Claude Code 2.1.319, multi-line text between tool
  calls reached the person only as a summary: 15 traces, 4 probes); a rolled or managed continuation reuses the
  assignments its sketchbook records
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- A concert performs on its own branch. At the go, start `concert/<work>` from the
  current tip, as part of that same go and not a second question, and record the
  branch and where it started in the sketchbook. Every commit, save and roll in the
  concert lands there. Rehearsal and small work stay on the current branch
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- After agreement, perform the next authorized action in this turn. Don't end with
  “next is implementation” or “ready for implementation” when implementation is
  authorized and possible. Interpret a brief “okay” or “go” against the live
  decision, not an older suggestion or arbitrary backlog item. If execution is
  genuinely unavailable or outside the agreed scope, state the exact boundary and
  save an honest handoff
  ([Record agreement](references/work-record.md#record-agreement-and-carry-the-work-forward)).

### Concert

- Fan out every independent part of the score to its own player, as many as the
  score allows, each at a fitted model and effort
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- Every `Agent` call names both keys concretely: `model` is required in every case,
  and `subagent_type` names the matching Kerd agent whenever those definitions are
  loaded, with the same model as `model`: `kerd:<model>-<effort>` for a model that
  supports effort (Haiku 5.5 takes effort: `kerd:haiku-<low|medium|high>`), and plain
  `kerd:haiku` only for a session that predates those agents
  (a session opened on 0.146.0 or earlier uses the matching older
  `kerd:effort-<level>` agent; when neither is loaded, a concrete ordinary
  `subagent_type`, with effort shown as unset and unverified and the reason
  disclosed). “Per definition”, “inherited”, “the controller's” and “default” are
  not valid choices; while `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is `1`, a native Claude
  dispatch is not a compliant Kerd route. Choose each row before its call; send the
  calls in the background and end that response with their grid rows and Fit lines,
  no tool call after them (a route that cannot run in the background shows its row
  first)
  ([the dispatch contract](references/model-jobs.md#prepare-work-the-chosen-model-can-do-well);
  [grid rows](references/orchestration.md#one-visible-startup-view)).
- When a batch returns, check each player's claim against its part of the score:
  Conductor is not the independent reviewer, but it never takes a return on trust.
  Write the results into the sketchbook
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- Then look at the room left in this context: carry on with the next batch, or, past
  50% of the declared window with nothing outstanding, roll at the batch boundary
  yourself with `/kerd:switch roll` (the
  [chat roll](../switch/references/to-roll.md#roll-the-conductor-chat-tmux)) and
  start the next batch from the sketchbook and score under the same agreement.
  Never ask the person to roll; outside tmux, show the one line the roll prints. A
  roll with no progress since the last (same commit, same sketchbook) is refused,
  and a fourth roll in a row stops for the person. A build that must run unattended
  can use managed Conductor instead, which currently runs one player at a time
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- Before each save or roll, and when a fresh session picks the concert up, check
  that the checked-out branch is the recorded concert branch; if it is not, stop
  before committing and say so
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- In a concert, Needs you is only what costs money (a paid job, a purchase, going
  past an allowance), cannot be undone or goes outward (a push, merge, release,
  install, deletion, anything sent to someone), or falls outside the agreed
  authority or outcome; Ready already filled the rest. An
  unforeseen gap takes a default only when it stays within the agreed authority,
  keeps the agreed outcome, costs nothing, can be undone and stays inside the work
  (nothing pushed, released, installed, deleted or sent); it keeps going and is
  listed under Unsure in the next report, so the person can reverse it at the
  finish. Any other gap stops that passage only, other passages carrying on, and
  comes back as Needs you for that one point, not to the start
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- Every report of work — a return, a batch, a review, the finish — follows the
  guide's [shape of every report](references/journey.md#the-shape-of-every-report):
  three labelled lines first — **Found:** (what was found or decided, what the
  person has now and where to look, where the work stands), **Needs you:** (the
  decision or approval needed, or “nothing”) and **Unsure:** (one line on this
  result, or “nothing”) — then details, at most five items on screen with the rest in
  the sketchbook, one thing at a time, and a check of the three lines and the last
  line before sending. When Needs you names a decision, the turn ends on a bubble
  asking exactly that, in the three lines' own terms, its decision block once: one
  already asked and unanswered ends the turn on the same full bubble again; when it is
  “nothing”, the turn keeps working, ends on a named wait, or ends on one of the quiet
  endings (agreed completion, a pause the person asked for, Switch Out's closing box).
- For multi-step work, use the host's available native task list and update it as
  work progresses, following the guide's compact fallback when native task controls
  are unavailable. For delegation, use its task/who/model/effort/status grid and
  report actual guidance, saved-prompt and dispatch transitions; do not leave these
  facts until asked
  ([Make the conversation easy to use](references/journey.md#make-the-conversation-easy-to-use)).
- Only when this sitting's Switch In reported a chief of staff on (never on a cold
  start or a hand pickup), keep its `### Queue` table at five moments (adds, starts,
  finishes, slips or blocks, reorders a task) through `cos.py write` alone, never by
  hand, the completion recorded in the task's own record before its row leaves, and
  put each decision Needs you names in its `### Asks` table through `cos.py ask` alone,
  never by hand, with a default, still asking it once here. A relayed answer counts
  only where the signal's `relay` is `decisions`, never for a push, release, install
  or live change. Exit 3 means it was switched off: say so once and stop. Off or
  absent, none of it exists ([the queue table](references/work-record.md#keep-the-chief-of-staffs-queue-table)).

### Finish

- The goals and checks set in rehearsal and written into the score decide when it
  is over: before leaving the loop, read the risks list back and say which are still
  open, compare the result with those goals and checks, and show the person that
  comparison. Work is not done because the steps ran out
  ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- Then bring one decision: merge the concert branch back into the branch it started
  from. The merge and its push need the person's go; never merge because the steps
  ran out ([Rehearsal, then the concert](references/entry.md#rehearsal-then-the-concert)).
- When the agreed goal is met and nothing is outstanding, a finished revision or
  requested change to delivered work included, the controlling session
  runs Switch Out itself, unasked, and says so in plain words naming
  `/kerd:switch out`, so a newcomer learns how to put work down; a next item that
  waits for later is named, and does not hold the Out back. A requested change to
  delivered work is finished when the change is made and shown; then, while these
  conditions hold (nothing else outstanding, remaining authorized work first, a
  draft not yet accepted waits for acceptance, a request to keep the session open
  holds, this session owns the Out), run `/kerd:switch out` in that same turn after
  a short Found line, unasked. A handoff that limits which files the work edits
  never limits Out, and Out keeps its own save authority: it still asks before
  saving the person's own files.
  Where the host gives no way to start the skill, the turn ends on the one question
  `> 💬 **<Project>: put this down for today with /kerd:switch out?** Yes = your place is saved for next time · No = the session stays open`
  ([One clear finish](references/journey.md#one-clear-finish)). To a person who has
  not used git's words in this work, say what it means for their files (“saved on
  this computer”, “not saved yet”), never commit, uncommitted, push, branch, remote or
  working tree ([Relaxed, useful language](references/journey.md#relaxed-useful-language)).
  A draft for the person's review is met when they accept it, not when first written;
  its to-confirm items then become open work, never a reason to hold the Out. One
  question per ask: a fact Conductor can default (a date's year) is stated under
  Unsure as the default, never bundled into the put-down question.
- Delivery can finish before a long-term benefit is measurable when that stopping
  point and its available evidence are agreed; never relabel unmeasured benefit as
  achieved
  ([Enough shared understanding](references/understanding.md#enough-shared-understanding-for-the-next-action)).
- For status requests, give the stage, current activity, open issue and next action
  from the record and actual artifacts, distinguishing reported work from verified
  results. No commit, board render or CI result is required to save or resume. Do
  not commit, push or publish just to finish a status request. An explicitly
  requested session save or pickup uses [Switch](../switch/SKILL.md), which carries
  a work pointer and session history, not another copy of the plan; do not assume a
  local save transferred native model sessions elsewhere
  ([Record agreement](references/work-record.md#record-agreement-and-carry-the-work-forward)).

### Skills, notes and the weekly review

- “Make this a skill”, said in the moment, is ordinary Conductor work. Build it in
  the person's own project with Anthropic's skill-creator on its light path (no full
  eval or benchmark loop unless the person wants one), and add a two-line note: how
  to run it, and what to check after each run. On a host without skill-creator, say
  so and follow Anthropic's published skill guidance
  ([weekly review](references/weekly-review.md)).
- Pasted notes the person says hold decisions become one grouped list, asked once:
  each decision is settled, as a before → after edit into the record it belongs in
  (the person may add detail, links or files), or dropped and never raised again
  ([weekly review](references/weekly-review.md)).
- The weekly review is a Conductor route Switch In offers when the project's last
  review is 7 days old or more, or none has run, once the project has history: at
  least 3 session logs and 7+ days of history as [Switch In's lookup](../switch/references/in.md#in) reads
  it (the oldest dated session log, or CONTEXT.md's first commit when older), and
  recommends first at the first sitting after it falls due each week. It reads that project's session logs and chat history
  for the window through five lenses (corrections, repeated jobs, questions, unsure
  items, missed decisions) and writes nothing without the person's go
  ([weekly review](references/weekly-review.md)).

## Open this guide when

- [Entry](references/entry.md): entering or resuming work, an answer to Switch In's
  question, managed or rolled entry, where to start, and the whole rehearsal and
  concert: sketchbook, risks, score, Ready, the concert branch, fan-out, rolls and
  the finish.
- [Orchestration](references/orchestration.md): on entry, for model/effort
  suitability, the score, who writes the steps, review planning and the startup
  view.
- [Understanding](references/understanding.md): once intent is known; the brief,
  checks, limits and how much to ask.
- [Journey](references/journey.md): before the first substantive response; the
  question form, rendered views, the shape of every report, the task view and the
  finish.
- [Delivery](references/execution.md): entering or resuming Deliver, splitting jobs,
  resolving a reply, writing git commands, Roll, review and finishing the outcome.
- [Model jobs](references/model-jobs.md): the dispatch contract, and asking another
  model or an established partner to contribute.
- [Work record](references/work-record.md): when first saving work, recording
  agreement and carrying the work forward, and a chief of staff's queue table.
- [Weekly review](references/weekly-review.md): “make this a skill”, pasted notes
  that hold decisions, and the weekly review Switch In offers.
- [Managed Conductor](references/managed-conductor.md): sustained authorized work
  that must continue context automatically or run unattended.
- [Model guidance](references/guidance/README.md): model profiles and model choice.
