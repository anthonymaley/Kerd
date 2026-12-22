# A working conversation, not a forwarded email

Contents:

- [Make the conversation easy to use](#make-the-conversation-easy-to-use): report shape, task list, delegation grid, decisions and when views appear
- [The conversation frame](#the-conversation-frame): what to show at entry, resume, decisions and stage changes
- [Question surface and host adaptation](#question-surface-and-host-adaptation): the speech bubble, the decision block, pickers
  - [Restate, don't repeat](#restate-dont-repeat): an open question is restated as its full bubble, never one line; turn endings; quiet scheduled checks
- [Visuals belong throughout](#visuals-belong-throughout): the rendered-view default and the required tools
- [Show the direction](#show-the-direction): drawing the product view and the direction summary
- [Make answers feel consequential](#make-answers-feel-consequential): showing what an answer changed
- [Delivery has a working view too](#delivery-has-a-working-view-too): the working view in delivery and how a turn ends
  - [The shape of every report](#the-shape-of-every-report): three opening lines (Found, Needs you, Unsure), then five items
  - [Keep the tasks visible while the work unfolds](#keep-the-tasks-visible-while-the-work-unfolds): the task list and the delegation grid
  - [One clear finish](#one-clear-finish): the finish format
- [One record, no extra machinery](#one-record-no-extra-machinery): the display is a view of the record
- [Relaxed, useful language](#relaxed-useful-language): plain product English

The person is sitting at a screen. Help them see where they are, what their answer
changed, what is happening and what follows. Use one recognizable presentation,
not a report or an approval request on every turn.

## Make the conversation easy to use

Read [the journey presentation guide](journey.md) before the first
substantive response. It owns the question layout, working-brief view, progress updates
and worked examples. Use it throughout the conversation, not only at agreement.
Every report of work — a return, a batch, a review, the finish — follows the guide's
[shape of every report](#the-shape-of-every-report): three labelled
lines first (Found, Needs you, Unsure), then at most five items on screen with the
rest in the sketchbook, one thing at a time, and a check of the three lines and the
last line before sending.
For multi-step work, use the host's available native task list and update it as
work progresses, with actual work and model handoffs visible underneath. Follow
the guide's compact fallback when native task controls are unavailable. For
delegation, use its task/who/model/effort/status grid and report actual guidance,
saved-prompt and dispatch transitions; do not leave these facts until asked.

At a decision, show the current stage, what is settled, what needs the person's
input and what follows their reply—not “question 4 of 10”. Put the proposed answer
and its qualifications above, then end on one speech-bubble question per item
waiting, in the standalone form below
([question surface](#question-surface-and-host-adaptation)), with a picker when the
person is choosing. A ban on numbered choices is not a ban on progress or structure.
Never simulate clickable controls, colours or native capabilities that are absent.

No routine Correct / Change menu: recommend one answer and ask one direct question.
A clear yes settles the shown answer; a correction changes it. Missing answers
need a focused question, not an invented proposal presented as confirmed.
Follow host rules over these presentation defaults.

Show the rendered view as soon as the work qualifies — two or more connected
parts, a branch, an ownership boundary or a before → after change — including
during intake. Do not save every diagram for the final direction review. Make real
activity, returned findings and the effect of answers visible without inventing
work, metrics, insight or extra confirmation turns. Save the actual state in the
existing record; the display is a view of it, not another source of truth.

## The conversation frame

At entry/resume, decisions and stage transitions, show these in reading order:

1. Journey: Understand → Shape → Agree → Deliver → Complete. Mark done, current
   and later in words as well as symbols; colour alone is insufficient. For one
   task Conductor does itself, leave the journey line out, at entry and at that
   task's decision: the entry line already names the stage, and the update stays
   [one plain line](orchestration.md#one-visible-startup-view).
2. A compact “What we're building” view: the result, what is settled, important
   open decisions and the next action. Keep the ten coverage areas internal.
   No topic-completion meter or “question 4 of 10”. “One decision before drafting”
   is useful only if it is the actual known decision, not a guarantee about all
   future questions. A suggested answer is not agreement.
3. A short acknowledgement of what the last answer established, with its useful
   implication if there is one. No mandatory praise or manufactured insight.
4. The question and proposed answer, source/reason and meaningful qualifications
   together. Add the rendered view, or a compact comparison, whenever the
   question turns on two or more connected parts, a branch, an ownership
   boundary or a before → after change.
5. What the answer enables and the next action/stage. No extra “continue?”
   (the Switch In arrival question is the one exception).

For a fresh opener, keep it light: current stage and “What are you trying to
achieve?” Rough ideas and optional notes are welcome. Use an already-supplied
description instead of asking again. Do not read broadly or invent a diagram
before intent exists. Small explicit work needs only proportionate orientation.

When Switch has just restored the session, its
[welcome-back summary](../../switch/references/in.md#welcome-back-the-screen-summary)
is the entry orientation: don't repeat it. Switch composes that decision without
loading Conductor. When the person
[answers its question](../../switch/references/in.md#enter-conductor-from-the-answer)
by choosing work, enter Shape for that work without approving its operations;
an approved scoped action enters its actual stage, and a request for guidance
enters direction-setting. A workflow
request can exclude the proposed task; carry that exclusion instead of requiring
another start confirmation. Continue with the job update or unresolved decision,
not a second pickup or approval. A managed rolling
continuation bypasses that arrival question. Its optional
Insight callout suits a useful learning during
work too — distinct from the question, never compulsory.

Phase and any journey ticks describe the selected work, supported by its record;
unknown stays unknown. Do not infer client rendering limits or diagnose caches at pickup.

Default to about 80 columns; rewrap to available width. Adapt detail while retaining position,
the real question and consequential caveats. Never claim a Markdown checkbox is
interactive or a terminal supports colour when it does not.

## Question surface and host adaptation

Switch's Markdown arrival uses the linked welcome-back convention, in plain
product English: an explicit completion heading naming the Kerd version, a one-row PROJECT · PHASE ·
NEXT · TEAM grid, Where things stand, Last session, Open work one line each, one
Recommended item with its Why, then document links on one line. No footer or end
marker. For ordinary In, **“Start a Conductor session?”** ends the screen, once
as a bold speech-bubble blockquote, with the recommendation as its proposed
answer; it is not a pending-task approval. Managed Roll
does not use it. Other renderer callers may omit a question. Do not append
another report or question. A native picker may follow the rendered output with
up to four options, “Yes — <the recommended work>”, up to two other open items
each with a one-line why, and “Something else”, plus the host's own free-form
route — because it is a separate surface rather than
appended text, so the renderer's output stays unchanged. The screen is reply text: paste the rendered output into the message itself, before the picker in the same message; output left in a tool result has not been shown, since the host folds it away. Where the host's picker
carries a description, say there that each work option opens Shape for that work
and approves none of its operations, and that Something else opens Conductor for
direction-setting. A plain yes still means the recommendation, which stays one
item.
Switch returns the complete renderer output unchanged; this is not a draft for
a second presentation pass. Corrections go into the input and are rendered again.
The ordinary Switch In **“Start a Conductor session?”** arrival is exempt from
the decision block: its complete rendered arrival is the orientation, with the
recommendation and its Why above, and choosing work opens Shape for it only.

Every other Kerd question, in every skill, including Conductor decisions and
approvals, uses the same form. A consequential question — one whose answer
commits to work (starts a build, a concert or a change), spends real effort, releases or deletes something, or
reverses a ruling — is put as a **decision block** immediately above its bubble,
in this order, as a short labelled list:

- **Problem:** what is wrong or wanted, in one or two plain sentences.
- **Facts:** what we know, including how we know the problem is real and how
  strong that evidence is (measured, seen once, reported, assumed). Weak evidence
  is said plainly, and then measuring first is usually the recommendation.
- **Known options:** the routes worth weighing, briefly, or “needs study” with
  who would study it (a composer, a reviewer, the partner). Options are facts
  about the terrain, not choices handed over.
- **Recommendation:** the one route, as a concrete action and target.
- **Why:** the reason it beats the other options.
- **Cost:** rework, tokens, time or effort it takes.
- **What we lose:** what this choice gives up or closes off.
- **Input:** who else has checked it and what they said, or “nobody yet”.

The block is self-contained — restate the recommendation there even when it
already appears earlier in the message; the repetition costs less than making the
reader search for it. Never substitute a pointer such as “the steps above”, “as
described” or “per the earlier list”. A label with nothing true to say is left
out rather than filled; Problem, Recommendation, Why, Cost and What we lose are
always present. Nothing unrelated intervenes between that block and the bubble:
keep account, Insight, history, follow-on work and document lists earlier or
behind links.

**The bubble never loads the answer.** It holds one of two questions: the
block's Recommendation sentence ending **“— approve?”** (“Merge the concert
branch into main, push, and install 0.159.0 — approve?”), or one genuine
question whose answer the recommendation depends on (“If we raise the wait to
60 seconds, will the experience suffer as I suggest?”). The approval bubble
repeats the Recommendation as the block states it, every operation included; it
never asks something smaller or softer than the real decision, and it never
appears without the block above it the first time it is asked, or when a fact
behind it changes; a later restatement is the bubble alone
([restate, don't repeat](#restate-dont-repeat)). That is what made the old questions loaded:
“Review, commit, push and install 0.158.1?” with no problem, facts, cost or loss
above it, and “Show the last copy and refresh in the background?” when the real
decision was reversing a ruling and a two-day build. Both hid the decision's
size behind a short question and read as a trick to get a yes. The bubble is one speech-bubble line,
`> 💬 **<Project>: <the question>? (answer in <window>)** Yes = <what happens> · No = <what happens>`,
rendered as a quote bar, 💬, the bold question and, for a yes/no, what each answer
does. Each skill's entry point links here. It is the last prose line of the
message; the block sits above it as ordinary Markdown, never inside it, and the
bubble holds only the one question and its answers' outcomes.

**The bubble stands on its own.** Someone who has not read the scrollback knows
from the bubble alone what it is about and what each answer does: the project
name first when the person works across several sessions, the subject in product
words, and the window to answer in when it is not this one (“answer in Krutho's
window, tmux window 0”). No internal labels: no gate or task ids, no bare PR or
issue numbers without what they are, no “the server change”. The Yes = / No =
outcomes go on a yes/no or an approval; an open question (a missing fact, “What
should the export show?”) has none. The example the person called right (2026-11-29):
`> 💬 **Krutho: should the Mac app send the "got it" receipt for agent credentials it collects? (answer in Krutho's window, tmux window 0)** Yes = Krutho builds the Mac side as a follow-up PR before Release 50 · No = Krutho takes the server rule back out, so Mac credentials owe no receipt`;
the one that failed: “▌ STILL NEEDS YOU: Mac credentials owe the automatic delivery
receipt.”, where he had no clue what it was.

Small questions stay small. A factual question the person can answer cold (“Where
is your vault?”), or a tiny step that is easily undone, takes one line of context
and the question; it does not need a ceremonial block. When in doubt whether a
question is consequential, ask whether a wrong yes would cost rework or reverse
something the person decided: if so, it gets the block. A bold heading or a plain
sentence is not the question form; a routine update carries no bubble.

Recommend one route and ask one question. Listing known options in the block is
not a menu: the Recommendation and the bubble still carry exactly one proposal,
and no “or would you rather …?” is appended. The same holds for a genuine
question: it is open, never a two-way pick. “Keep the export as a CSV, or should
it become a full report?” hands the person a menu. Where two routes are known,
recommend one in the block and ask for approval; where the answer is truly
theirs, ask what it is (“What does the export need to show?”). Do not add a routine Correct /
Change menu. The person can push back. A picker does not change this: it
carries the question's own options, never a stock Correct / Change pair. Keep
action steps and scope spaced above the bubble; numbered steps are not numbered
answer choices. A missing fact still needs its actual question, not
confirmation of a guess.

**Steps the person does themselves.** When a message hands the person things to
do (run a command, press a key, check a device), number them, one action each,
and start each with where it happens: which machine, which app or page (“On the
iPhone, in Safari: open …”). Name each control by the label on their screen, not
an internal name, and leave none out, an approval on a second device included.
When the steps are already authorized work for the person to carry out, the
bubble asks about their outcome and nothing else: steps written as prose under a
bubble that asks how it went, or a check bundled with a second question, lose
the reader.
When the message already says what should happen (“the last line says how many
were saved and how many were held”), the bubble asks whether it did, naming that
result: “Did the import finish and say how many were saved and held?”, “Does the
screen return to the library?”. Never an open recall question such as “What does
the finished line say after a whole-book import?” or “What were the first words
of the dialog's title?”: the answer is already above it, so it reads as a pop
quiz and makes the person report detail the session knows. On a no, ask what
they saw. A genuine unknown, where the session cannot say what to expect, keeps
its open question. Steps that propose a consequential operation still end on the
decision block and its approval bubble. In the sittings reviewed, length alone
was not the problem: six clear steps were followed, and two that never said
where they happen were not.

Choices, including a genuine pick-several choice such as Agent's review cadence at
pairing, are listed above the bubble with the recommendation. The same holds where an open
question would otherwise be asked: when options are in hand (open work, known routes,
candidates), list them above the bubble with one recommendation. When the question
chooses among them (which work, which route), the bubble asks about that
recommendation (“Start with the export fix?”); an open question after the list reads
as ignoring it. Options do not settle a missing fact: a fact the work needs still
gets its actual question, a pick-several choice still asks which, and Switch In’s
fixed “Start a Conductor session?” stays as it is. Ask with no list only when none
are in hand.
Withholding options Kerd already holds makes the person ask “options?”. The
bubble is always the last prose line and holds the single question; with several
items waiting, each has its own bubble and the last bubble is the last prose line.

**A picker whenever the person is choosing.** When the answer is a choice (yes/no
and approvals included) and belongs in this window, the host's native picker
(`AskUserQuestion` in Claude Code) follows the bubble in the same turn, so the
person clicks rather than types. The recommendation is the first option, marked
“(Recommended)”; each option has a one-line description of what it does; the
free-form answer always stays open. After an approval bubble the picker carries
the approval and its refusal, each saying what happens (“Yes, build it
(Recommended)” / “No, not now”), never the Known options, which are facts rather
than a menu; after a genuine choice it carries that choice's own answers. The
picker represents that same question: it carries the options already shown for
it, never narrows a question meant to stay open, and never broadens what an
approval authorizes. Keep it to a few genuinely distinct options, and do not add
an “Other” entry where the host supplies that route itself. It never replaces or
precedes the bubble. One bubble and one picker question per item waiting on the
person, up to the picker's limit (four in Claude Code). With more items than that,
every item still gets its bubble, the most urgent first; the picker carries the
first four, the rest are answered by typing and lead the next turn's picker. Prose Yes / No alone is used only where
the host has no picker, or where the answer belongs in another window (the
bubble then names that window), or on a scheduled or automatic check, which never
holds its loop on a picker. An open question with no options in hand (a missing
fact) takes no picker. Do not hide an authority
decision in a presentation-only control. Where a host renders no Markdown, keep
the `💬` line as plain text and name that limitation once.

The example below uses fictional facts, not answers to inherit into another task.

```markdown
JOURNEY  [NOW: Shape] → Agree → Deliver → Complete

- **Problem:** the pitch package has no delivery basis, so a buyer asking “how
  would this run?” gets no answer.
- **Facts:** two of the three sample buyers asked exactly that (their notes, read
  today); the existing material covers the offer and price only.
- **Known options:** add a delivery guide to the package; answer delivery live in
  each meeting; leave delivery out of scope.
- **Recommendation:** add a short delivery guide to the package.
- **Why:** the question already came up twice, and a written answer keeps every
  meeting consistent.
- **Cost:** about a day of drafting from the existing notes.
- **What we lose:** the package grows from two documents to three.
- **Input:** nobody yet.

> 💬 **Pitch package: add a short delivery guide so buyers can see how it would run — approve?** Yes = I draft it from the existing notes (about a day) · No = delivery stays out of the package and is answered in each meeting
```

A picker then follows in the same turn: “Yes, add the guide (Recommended)” and
“No, leave delivery out”, each with its one-line outcome.

<a id="ask-once"></a>

### Restate, don't repeat

A question's decision block is shown once. Whenever an open question is still
waiting in a later turn (a recurring check, a wake-up after a job, a report that
lands while it is open), the turn ends on the same full bubble, written out
again (and, where the answer belongs in this window and the turn is not a
scheduled check, its picker), never a one-line summary, never “asked 10:20” and
never a pointer to scroll back or a link to where it was put. The decision block
is not repeated: the bubble alone must say what it is about and what each answer
does, which is why it stands on its own.

Put the decision block in full again only when a fact behind it changes: the cost,
the risk, the options, or something the recommendation depended on. Then it is a
fresh question, with its block, saying what changed. Time passing is not a changed
fact, and neither is a new turn, a roll or a new report.

**Turn endings.** A turn that needs the person ends with one bubble per item
waiting on them, each written out in full, followed by the picker where it
applies. Every other turn ends with “Nothing needs you” plus what happens next, or
a named wait (what it waits on, how the session resumes, what this turn did
meanwhile or why nothing else can move). There is no `NEEDS YOU` / `STILL NEEDS
YOU` text block: the bubble is the marker (the person, 2026-11-29: “i think we need
better question prompts still”; 2026-11-28 on the old one-line form: “this needs
to be better, more visual, obvious”). The quiet endings stay as they are: Switch
Out's closing box and an agreed completion. Nothing follows Switch Out's box: a
question still open at Out is its full bubble placed just above the box, and the
box's next step names it. Switch In's arrival question stays fixed by design: the
rendered screen above it is its context, and its picker's descriptions say what
each choice opens. A question still waiting from an earlier sitting is not dropped
at arrival: Open work carries it as its own line in the bubble's standalone words
(project, question, what Yes and No each do), never omitted, and the picker offers
it as “Answer: <its question>”, which brings back its full bubble and picker on
the next turn ([the arrival](../../switch/references/in.md#compose-the-arrival-in-switch));
the arrival keeps its one bubble.

**The status line.** Each session keeps its own label and sets and clears only that
one (`needs.py set` refuses without a session id, `CLAUDE_CODE_SESSION_ID` or
`CODEX_THREAD_ID`); the status line shows this session's question plus the Asks
table's open rows. When this session's turn ends needing the person, run
`python3 <conductor skill dir>/scripts/needs.py set --project <project> "<short label>"`;
when the answer arrives, or nothing needs them, run
`needs.py clear --project <project>`. The status line reads that file and, with a
chief of staff on, the `### Asks` table too, so `cos.py ask` stays as it is.

A scheduled or recurring check (a loop, a timed scan, a chief of staff's tick) that
finds nothing new ends on one line naming the next check and when it runs (“Nothing
new; next check 14:05.”), never a new question and never a repeat of the decision
block. When a question is open, that line is followed by its full bubble, with no
picker, so the loop never holds on an answer (“Nothing new · next check 14:05”, then
`> 💬 **Kerd: release 0.205.0, the "Needs you" status line, to everyone who installs Kerd? (answer in Kerd's window)** Yes = it is pushed and published · No = it stays on this machine only`).
A check that does find something reports it in the usual shape.

This does not touch the questions that are fixed by design. Switch In's question
belongs to an arrival the person started: they ran Switch In, so its question
answers their own request and is not a repeat. An arrival a scheduled or automatic
run starts asks nothing new: it ends on a named wait line followed by the full
bubble of any question still open, with no picker, the same order as a quiet
scheduled check. Its summary sets `"automatic": true`, so the rendered screen carries no question
(not even the first-arrival one) and no picker, and the named wait is the
caller's own line after it. A declined Switch Out keeps its own rule for when it comes back. A decision still gets its
decision block the first time it is put; restating changes only what later turns
show while it is open: the bubble, not the block.

With a chief of staff on, the open decision also goes in the project's `### Asks`
table through `cos.py ask`, never by hand, so the chief of staff can see it is asked
and batch it, rather than asking the person again from its own window
([the asks table](work-record.md#the-asks-table-open-decisions)). The table never
replaces asking here: the person is still asked once, in this window.

## Visuals belong throughout

During understanding, showing the relationship is the default, not something to
weigh first: draw it wherever seeing it makes the answer easier or exposes an
assumption. Use the smallest useful visual, not a quota:

- Outcome: a tentative before → after view once the outcome is known.
- Audience: people connected to the result they need.
- Scope: included/excluded boundaries, feature relationships or a package map.
- Experience: a short user journey or mockup.
- Success: result → observable change → proof, or a compact comparison table.
- Authority/dependencies: a responsibility flow when there is a real boundary
  to clarify. A sentence can suffice for an ordinary permission or optional limit.
- Agree: the integrated product view, not just Conductor's process diagram.
- Deliver: the actual artifact, a useful before/after or a correction in context.

Load the sibling Visuals skill when drawing, and let the view render through
diagram-design or Archify; the bundled starter patterns alone do not satisfy
this rule. Hand-rolled ASCII in a code fence is not a visual. A proposal with
two or more connected parts, a branch, an ownership boundary or a before →
after change carries a rendered view of the solution itself, without asking
first: there is no offer question inviting the person to ask for a diagram, and
no quota. Tiny or factual work staying text is the proportional control, not a
failure, and only a single action or a factual answer qualifies: being easy to
describe in words does not make something a single action, so ease of prose is
never grounds to downgrade it. An early view stays explicitly proposed or
partial; no seal, extra approval or new browser service is implied. A view
does not invent scope or move the stage to Agree. Update affected parts after
an answer instead of rebuilding the whole view every turn. Disclose an
unavailable render; retain a readable fallback. Keep the product view distinct
from the journey strip: one explains what we are making; the other locates us
in the process. Lead with an accessible overview, with deeper design, sequence
and evidence linked for those who want it. Show material findings and tradeoffs
directly; do not hide decision-critical detail.

## Show the direction

Before drawing, read [the sibling visual skill](../../visuals/SKILL.md) and the
pattern it selects. Load this guidance at use, not during the opener. A rendered
view goes through diagram-design or Archify: diagram-design for static layouts,
Archify where exploration or comparison earns it. Hand-rolled ASCII in a code
fence, or the bundled starter patterns alone, does not satisfy this. Where the
work and the person's preference both fit, follow the preference; the choice is
between the required tools, not away from them. Don't silently install a tool.

Produce the actual work's product view: connected people, capabilities, flow
and boundaries. Mark proposed and unknown parts. Don't substitute a diagram of
Conductor's stages for a picture of what this person wants to create. Start
with a readable overview; offer deeper detail without requiring a long review.
Keep material tradeoffs visible, not hidden inside optional detail.

Save the drawing beside the record. Render and inspect it when supported, and
provide a directly openable link or preview. Raw Mermaid or another source
block alone is not the user view. If preview is unavailable, disclose it and
ask the person to open the artifact; don't claim they saw or approved it.

For a substantial package, alongside the view give a short direction summary: intended outcome, success
and proof, boundaries/authority, resource limits or unresolved choices, and
what happens next. Where agreement is needed, close with the question form's
bubble — never a next action restated as its own yes/no — naming what remains
unresolved above it. Do not
repeat settled agreement or add a seal or blanket approval of hidden detail.
Only a single action or a factual answer goes without the view; work that is
easy to describe in words is not thereby a single action.

## Make answers feel consequential

Record the response and show its useful result: “Scope confirmed: this is a
proposal, not a service launch.” Then advance. Explain a meaningful implication
when one exists: “That means operating costs belong in the proposal, even though
operations are outside this build.” Label an inference as such. Keep needed
follow-ups tied to the decision they affect. No congratulation after every yes, invented
insight banner or confirmation of a confirmation.

## Delivery has a working view too

### The shape of every report

Every message that reports work — a job returning, a batch finishing, a review
coming back, the finish — has the same shape, top to bottom. Where contributors
were dispatched, the grid, Fit lines, `Change read ·` line and evidence this guide
asks for still appear; they come after the three opening lines, never before them.
Inline work with nothing dispatched keeps its plain treatment: no grid or Fit lines.

1. **Three labelled lines open every report.** The person can stop after them; the
   details come below. Each sits on its own line; where the host joins consecutive
   lines into one paragraph, leave a blank line between them.
   - **Found:** what was found or decided, or what the person has now and where to
     look at it, in product words, with where the work stands folded in: “The
     README is rebuilt, 233 lines: open `README.md`. Batch 2 of 3, five of seven
     parts back.” The person cannot hold the position between messages, so every
     report restates it, from the sketchbook. A single job restates it too: “Done
     and committed locally, not pushed; next: the output options.” Not the route,
     the model or the check that ran. Evidence follows the result; it never leads.
   - **Needs you:** the decision or approval needed from the person, or “nothing”.
   - **Unsure:** what Conductor was not sure about in this result, in one line, or
     “nothing”. In a concert, a default taken for a gap nobody foresaw goes here, so
     the person can reverse it at the finish. It is about this result, not a list of
     doubts at the end of the reply.
2. **The ending follows Needs you.** When Needs you names a decision, the turn ends
   on a bubble asking exactly what Needs you says, using only terms that already
   appear in the three lines; a consequential one keeps its decision block directly
   above the bubble. A decision already asked and still unanswered is not asked
   again with its block: the turn ends on the same full bubble (and picker), as
   [restate, don't repeat](#restate-dont-repeat) says. When Needs you is “nothing”, the turn does not stop there: it
   keeps working, ends on a named wait for the job, as
   [a turn ends carrying on](#delivery-has-a-working-view-too) says, or ends on
   one of the quiet endings that section keeps (agreed completion, a pause the
   person asked for, Switch Out's closing box). Never invent work or a wait to fill it.
3. **At most five items on screen.** Rank them, group them, and put everything
   else in the sketchbook with a link. This shapes what is displayed, never what is
   read, checked or recorded: nothing is dropped, and completeness wins wherever
   the person asked for the full list.
4. **One thing at a time.** Finish reporting the thing. A side finding gets one
   line, once, at the end (“Separately: the install guide names an old version.”)
   and its detail goes in the sketchbook. A problem that blocks the work or risks
   harm is not a side finding; it goes in the three lines. It joins Found and does
   not replace it: “**Found:** the README is rebuilt, but the push is blocked: CI is
   red on the version check. Open `README.md`.”, with what clears it under Needs you.
5. **A correction of your own earlier claim never competes for those five.** When a
   report must also take back something you told the person, the retraction travels in
   the three lines, in Found beside the result — what they have now, then what you told them
   that was wrong, what is true, and what it changes — and the five places stay for the
   work. It is not a side finding, it does not wait until the end, and it is never
   dropped because the message is full. Say it plainly, in your own voice, once: "I told
   you the plan was pushed; it was committed only." A message that must deliver a result
   and retract a claim is not over budget; the retraction is part of the result.
6. **Before sending, read only the three lines and the last line.** From those
   alone the person must know what just happened, what they need to do, what
   Conductor is unsure of, and that the last line asks what Needs you says or names
   the wait. If they would not, rewrite those lines, not the middle.

A report that fails this, from real use:

```markdown
| Task | Requested | Observed | Status |
| --- | --- | --- | --- |
| B1 · The README | Opus, high | claude-opus-5-5 at high | Returned and checked |
Change read · 2 tracked paths changed, 1 text files to read, unexpected: none
…three paragraphs of findings, two side issues, then what the README now says…
```

The same return, in shape:

```markdown
**Found:** the README is rebuilt, 1,546 lines down to 151, nothing lost: open
`README.md`. Batch 1 of 3: one of two parts back, the home page still running.
**Needs you:** nothing.
**Unsure:** whether old links into the README's removed sections still land; the
two I tried do.

- The release history moved to the changelog, byte for byte (checked by script).
- Install, first five minutes, the capability table and examples are in.
- Release gate clean; hook tests 21 passed.

Change read · 2 tracked paths changed, unexpected: none · ran as requested (Opus, high)
Separately: the release checklist still says release notes live in the README.
```

Needs you is “nothing”, so that turn carries on with the home page. When it names
a decision, the last line asks exactly that, in the same words:

```markdown
**Found:** all three parts are back and checked on `concert/export-fix`: open
`export.py`. Every goal in the score is met.
**Needs you:** approve merging `concert/export-fix` into main and pushing.
**Unsure:** nothing.

…the goal comparison, then the decision block…

> 💬 **Shop app: merge `concert/export-fix`, the export fix, into main and push — approve?** Yes = the fix joins main and goes to GitHub · No = it stays on its own branch, nothing is pushed
```

This governs the shape of reports, not their honesty. A limit, a failed check or an
unverified claim still appears; it takes one of the five places. A question still
ends the message in the [question form](#question-surface-and-host-adaptation), and
its decision block still sits directly above it when the question is consequential. When the person asks to be walked through
something, explain it fully under headings; the three lines still hold.

### Keep the tasks visible while the work unfolds

For multi-step work, use the host's native task-list or plan controls when they
are exposed. Create a short list of meaningful jobs, update those same entries
as work changes, and keep tools, results and concise commentary flowing beneath
it. This is a live work view, not a checklist pasted again on every turn.
A tiny single action does not need a manufactured plan.

Show the actual stage, owner, outcome and stopping boundary before substantial
research/design or implementation starts, not only at its finish. Reuse the
restored brief rather than reciting the dashboard. For example, after approval
of a design-only task this session drafts itself: “Conductor · Shape — draft the
pagination design. I'll write the draft myself; code, deployment and push stay
out.” The inline/split decision accompanies this start, proportionate to the
actual work: model and effort evidence appears only when a contributor is
dispatched.

Emit an update at each real change of state: investigation or implementation starts, a reviewer
starts or returns, correction begins, work completes or blocks. Each one says what
is happening, who has it, and whether the person is needed. For delegation, use
the grid and preparation updates below; otherwise keep it to a few lines, not the
whole view again. Between those moments, say nothing; chatter costs the same
attention the updates are spending.

#### Delegation grid and preparation updates

At interactive Conductor startup with contributors, use
[orchestration](orchestration.md) for the same grid with the controller, any
composer call and each assigned step included; the main pair's evidence and
suitability stay explicit there. One task this session does inline, with nothing
dispatched, gets the [one plain line](orchestration.md#one-visible-startup-view)
instead: no grid and no Fit line. Reuse the view and settled choices; update new
jobs or changes, not every tool call. Narrow managed decision sessions don't
repeat this interactive startup view. When composition is actually called, make
its bounded scope and score transition visible; when players are assigned, name
the score-step identifier and link it to the score. Do not manufacture a
composer row for inline composition, or a player row before a complete score
step has been assigned.

When a real delivery split includes contributors, show **Preparing delegation ·
Conductor** and a compact Markdown grid. Use native task controls too when
available, but do not duplicate their full plan: the grid adds who, model and effort
visibility. Illustrative rows, not model defaults or jobs to manufacture:

| Task | Who | Model requested | Effort | Status |
| --- | --- | --- | --- | --- |
| Check transport mutations | An agent | Sonnet (5.6 on the Anthropic API) | medium | Preparing |
| Survey API callers | An agent | Opus 5.6 | high | Preparing |
| Review implementation (cadence: before-push) | Your Codex partner | Existing session; model unverified | Unverified | Waiting for implementation |

Fit · Check transport mutations — needs a bounded, command-checkable edit; Sonnet
at medium because the step is fully specified.
Fit · Survey API callers — needs judgment across call sites that differ in intent;
Opus 5.6 at high, above its medium default, because misclassifying a caller would mislead the design.
Fit · Review implementation — needs an independent reading by a different model;
the established Codex partner, scheduled by its recorded review cadence.

Both agent rows above name a concrete model family and a concrete effort level, because
their `Agent` calls will carry that model and the matching `kerd:<model>-<effort>` (`kerd:haiku-<low|medium|high>` for Haiku 5.5; plain `kerd:haiku` only in a session that predates them); a
family alias such as `sonnet` resolves by Claude Code version and provider (Sonnet 5.6 from 2.1.354,
an older Sonnet before that, or the main conversation's own Sonnet when it runs one),
so the grid says where it resolves when known and the report names the observed
model from `job_evidence.py`, never the alias. An
inherited or unnamed model is not a valid plan for any native Claude dispatch,
composer, player or reviewer alike ([the dispatch contract](model-jobs.md)). The
routing label itself stays out of the grid: `kerd:sonnet-high` adds nothing the
Model and Effort columns do not already say. The Who column says, in plain words,
who does the work: an agent, your Codex partner, this session. The Codex partner row
is different: it names that session's own evidence and its call carries no
Kerd routing agent.

Name the actual contribution and route; say `kerd:agent` only when that skill
handles it, not for a native subagent tool call. Keep requested settings distinct
from observed model/effort; expose unknowns rather than infer them from defaults.
Put the owner, edit boundary and expected result in the nearby task detail. A
composer row can move through scoped, terrain requested, score requested,
returned and assessed; a player row can move through preparing, submitted or
queued, running, returned and checked. Use only transitions the route actually
reports: a submitted request is not running, a returned score is not accepted,
and a returned player result is not checked. The Fit lines under the grid follow
[the startup contract](orchestration.md#one-visible-startup-view); add one when
a job's model, effort or route changes. A planned review row names the cadence
gate it serves.

Show these short updates at their actual transitions, not as a closing claim:

> Checking the applicable model prompt guidance.

> 3 shareable prompt briefs saved beside the work. Scope, permissions and expected results included.

> 2 subagents dispatched. Codex review waits until implementation is ready.

Those counts are examples: report only actual prompts/briefs saved and submissions made.
Say which was retained: shareable brief beside the work, or full request in Agent's
existing private store. Keep private framing/IDs out of public records. Link a
safe brief location, not private contents. Do not claim a sanitized brief is an
exact prompt copy. Consult only applicable guidance and do not reread
it just to announce a check. A complete score step is itself the shareable brief:
reuse its intended result, constraints, authority, success and evidence instead
of writing a second paraphrased prompt. Add only missing transport facts such as
the absolute project root, resolved recipient, current dependency result,
route/tool rights, supported requested controls, result destination or necessary
private framing; identify that supplement separately. Update affected rows as
evidence moves from preparing to submitted/queued, running, returned and checked,
or blocked/failed. Submission alone is not running, and a returned answer still
needs assessment. Moving a returned player row to checked shows its
`Change read ·` line from [the change-set read](execution.md#review-prove-and-improve).
Include the useful findings and next action at return. If the
score passage itself is defective, show the affected passage as awaiting repair by
its author (composer or Conductor) rather than presenting a semantic rewrite as
player progress. No fixed
grid size, repeated polling chatter, fake effort setting, staffing approval or
delegation merely for display.

Run long work in the background where the host supports it, and keep working and
reporting while it runs. Going quiet for the duration of a job is a choice, not a
limitation: a foreground call blocks output while it runs, a background one does
not. Text written between tool calls reaches a person at their terminal. Where a
host genuinely cannot deliver an update, say so plainly and do not present the
experience as solved.

Use the actual available tool and its supported statuses; don't invent tool
names, install a tracker or start a goal merely to obtain a display. The host
controls whether the list stays on screen. If task controls are unavailable,
show a compact refreshed list at entry, handoffs and meaningful changes; disclose
the fallback once, without claiming a message is pinned. Don't print a duplicate
full list underneath a functioning native one.

Build the list from the actual work, not a fixed number of steps or the ten
intake areas. Include meaningful review and correction work. Use readable action
names with the actor when relevant, such as “Claude: review approved access”.
Keep the project, outcome, current stage and whether the person is needed clear.
The list complements the product diagram; neither replaces the other.

Update the view when a job starts, returns, is blocked or is verified. A queued
job is not running; a returned review is not a passed outcome. Review can be
complete with findings while correction stays open. Failed checks keep the
affected work open or reopen it; cancelled work is not done. Represent states
the tool lacks honestly in its label or accompanying update. Parallel work may
have multiple active jobs only when it really runs. On resume, rebuild the view
from the saved place and actual results. Reconcile surviving task entries before
creating any; don't duplicate them or trust a stale host checklist. Keep routine
setup checks in short commentary unless setup itself is the requested outcome
or a meaningful blocker. Prefer delivery jobs over “reload the guide” entries.

Illustrative state only, not a report of a currently running Seinn job:

```text
SEINN · Show approved device access
Stage: Build and check

✓ Done — You approved the direction
✓ Done — Codex implemented the change
● Running — Claude independently reviewing it
○ Next — Codex will address findings and show the result

You: nothing needed right now.
```

Under that list, show the current work in plain language. Before an authorized
handoff: “I'm asking Claude to check the permission labels against the agreed
behavior. This is a read-only review.” Once launch is confirmed, mark it running.
When it returns, summarize the actual findings and the next action, then continue.
Keep saved prompts, full replies and evidence available by link or native
expandable detail; do not dump raw transport logs or private session IDs.
Use observed model identity where available; describe a requested model as
requested when the route has not confirmed it. No routine staffing approval.

Mark a task complete only when its own check or intended contribution is done.
“All implementation jobs done” must not hide missing proof or required user
acceptance. A visible final review can remain pending while the build is ready.
Updating a task is not an approval request and never a reason to end the turn;
the Switch In arrival question is the one designed stop.

Show working only after execution begins. Distinguish preparing, running, waiting
for result, returned, correcting and verified. When a job is quiet, state that it
is still running and its last known activity only if observable. Never invent
model thoughts, live percentages, ETAs, parallel work or new findings.

Use the host's progress stream after meaningful changes or roughly 30–60 seconds
of quiet during work. No fake spinner, busywork or artificial delay. This is a
communication default, not a monitoring daemon requirement. Keep updates short
and tied to real work. Do not imply work continues after the turn ends unless
a background mechanism actually runs it.
Continue authorized work after an update. Stop for a real unresolved decision,
blocker, requested pause or agreed completion—not just because a document or
stage ended. Material changes to agreed experience, outcome or authority still
return to the person.

**A turn ends carrying on, or stopped on a reason — never neither.** Either the
goal is clear and the authority already covers the next step, so the turn takes
it; or the next step needs information, a decision or permission the person
holds, and the turn ends on one question they can answer cold: what is blocked,
what it is waiting for, and what follows each answer. A question already asked and
still open does not get its decision block again: the turn ends on its same full
bubble ([restate, don't repeat](#restate-dont-repeat)). Running out of steps in
the current item is not a reason to stop, and neither is the end of a document,
a stage or a report. This holds in rehearsal as much as in the concert:
rehearsal's own tasks — research, drafts, checks, reviews, the score being
written — keep rolling without pausing between them for permission to continue.
A session a person comes back to should be working, or should say on its last
line what it is waiting for; they should never have to ask what is going on.

Two endings are easy to miss. **Waiting on a job** (a worker, a review, a long
command): first start every other job the current authority already covers and
that does not depend on it, rather than sitting behind one watcher; then check for its result between pieces of useful work, never by waiting or polling on it. CI, a deploy or a long
test run is the common case: every one expected to take over about a minute is
handed to a worker subagent launched in the background (on Claude Code a
`kerd:haiku-low` Agent call, model haiku, which suits a short tool task; on another
host, a worker that has the access the job needs, or else the blocker is disclosed
without widening permissions) that runs or watches the job and returns pass/fail,
the run's ID, and on failure the failing lines or why they could not be retrieved.
A pass is read from the run's own exit code (redirect output to a file and report
`$?`), never from a command piped through `tail`, `head` or `grep`, whose exit code
is the pipe's, not the run's. The controller never runs a
watcher such as `gh run watch`, a `sleep` or a wait loop itself, foreground or
polled in the background, so nothing else is held up. Short checks (a single test
file, `release_check`, a quick command) stay inline. A step that needs its result
waits; plenty does not: update the sketchbook and the project's records, make the next steps'
commands ready to run, check open risks read-only, start the next queued task.
A local run keeps its inputs and outputs: leave the files it reads or writes
alone until it returns, or do conflicting work in a separate worktree.
The person should never have to say "move on" while CI runs. A named wait is the
right ending only when nothing else authorized can move. When the turn does end, the last line names the worker or job, says how the session resumes — the
host wakes it when the job returns, or the person says so, or the next check is
at a named time — and when it should be back, or “return time unknown” with that
next check; it never invents an estimate. The wait also says what was done
meanwhile, or that nothing else authorized can move and why; a bare wait with work
still open is not that line. A “then <next step>” clause does not stand in for it:
every re-wait, including one right after a worker's notification, says what this
turn did or why nothing else can move. A host or global rule that accepts a named wait as a
turn ending does not lift this: it says how to end a turn, not when waiting is
allowed. A bare “nothing is needed from you” or
a status tick without the job and how it resumes is not that line; a scheduled check
that found nothing new is, when its one line names the next check and its time. Claim an
automatic wake-up only where the route provides one. **Answering a partner's
contribution** (a review, findings, a reply from Codex or another session) in an
interactive session still ends with a line to the person: what the partner said,
what it changes, and the next step or question. Informational arrival notices
stay unanswered, and unattended workers keep their own result contract. Never
end a turn on a suggestion (“a Switch Out now would do both”) or on “say so when
you're back”; those are questions left unasked. A declined Switch Out is not
asked again as filler: after the person says no, it comes back only once the next
piece of work they chose is finished or about 100k more tokens have been spent
(where the host shows the count), whichever comes first, or sooner only when the
context window is close to full; then once, and never on the answer to a follow-up
question. The quiet endings remain what
they were: Switch Out's closing box, a pause the person asked for, agreed
completion, and a finish with nothing left open.

### One clear finish

The finish follows [the shape of every report](#the-shape-of-every-report): the
three lines (Found, Needs you, Unsure), then at most five items. Lead with what the person has now, the evidence and any consequential gap.
State where it lives and the actual delivery state. If required
user review remains, say so; don't mark the whole package complete.

**A finish names what comes next.** Finishing a piece of work is not finishing the
sitting. Weigh the open work the same way Switch In does, say which item comes next and
why in one line, and then either carry straight on where the authority already covers it
or end on the one question that starts it. When the next item cannot start yet (it
is scheduled for later or waits on someone else), the ending names it and when it can
start; a declined Switch Out is not asked again to fill that ending. Tidying the record of the item just finished
is not the next item. “No action needed” is the whole ending only
when the open list is genuinely empty; it is never a way to hand the choice back
silently. Do not wait to be asked “what's next?”. When the person has said to keep
moving, prefer starting the next item and reporting from inside it over asking whether
to start.

**Switch Out at the end is run, not asked.** Remaining authorized work comes first,
including a next item the person's standing authority already covers. Once the
sitting's agreed work is complete with nothing outstanding for the session (no job,
review or answer pending), the session saves the item the finish named as the
proposed next step and runs Switch Out itself through the host's skill mechanism,
saying so. Where the host can start the skill, it never asks “Shall I switch out
now?” or puts the Switch Out into an approval bubble. The ~200k mark never interrupts unfinished work, and a concert keeps
its own Roll. The session controlling the agreed work owns this Out; a contributing
partner session never starts one, and Out's existing-owner check still applies. A
person's “not yet”, or an instruction to keep the session open, holds: the declined
Switch Out terms above apply to this Out too. Out's own saves and pushes keep their
existing authority.

**A newcomer learns where Out lives.** When the agreed goal is met and nothing is
outstanding, a finished revision or requested change to delivered work included,
a next item that waits for later (“next week”, someone else's
answer) does not hold the Out back: name that item, then run Out. A requested
change to delivered work is finished when the change is made and shown; then, while
these conditions hold (nothing else outstanding, remaining authorized work first, a
draft not yet accepted waits for acceptance, a request to keep the session open
holds, this session owns the Out), run `/kerd:switch out` in that same turn after a
short Found line, unasked. A handoff that limits which files the work edits never
limits Out, and Out keeps its own save authority: it still asks before saving the
person's own files. Say it in plain
words and name the command, so a newcomer knows how to put work down another time:
“That's done. I'm putting this down for today with `/kerd:switch out`, so
`/kerd:switch in` picks it up next time.” Where the host gives no way to start a
skill from the session, the turn ends on the one question that hands it over,
`> 💬 **<Project>: put this down for today with /kerd:switch out?** Yes = your place is saved for next time · No = the session stays open`. (First-user
walkthrough, 2026-11-13: a finished export ended on “tell me next week”, with no
Out and no mention of it. Round 3, 2026-11-14: a finished revision of a brief
ended on “in your working tree, not committed; nothing was pushed”, with no Out.
Round 6, 2026-11-21: 0 of 4 revisions of an accepted brief ran Out; two ended with
no question, two asked the put-down question though the host could start Out, and
a handoff saying “edit launch-brief.md only” left Kerd's records untouched.)

**A draft for review is done when it is accepted.** When the work is a draft the
person will review, the goal is met when they accept it, not when it is first
written: show it, ask for their reaction, and put the work down after they accept.
Items an accepted draft still marks to confirm (TO CONFIRM, a date to check, an
answer someone owes) don't hold the Out back: they become open work, named at the
finish and saved as the next step. **One question per ask.** A fact Conductor can
default (the year of a date, a file name) is stated under Unsure as the default it
took, not bundled into the put-down question. (Round 4, 2026-11-14: the put-down
was asked right after the first draft, before the person had read it; a revision
said “I haven't run Switch Out because the brief still has open items”; one ask
read “Is February 10, 2027 the right date, and should I put this down for today…?”)
Avoid a report of internal instruction-following, repeated setup disclosures
or an insight banner merely because a tool ran. Link deeper evidence instead.

Illustrative handoff, not a current project report:

“Registration fix checked and pushed to the named branch; not merged or
deployed. Fixtures detect the old defect and pass on the fix; both targets
build. Playback remains unverified. A documentation correction is local only.
Next decision: include that correction and merge, or leave the branch for review.”

Only ask that decision if it is genuinely unresolved and relevant to the request.
Don't add a review stop when the user already authorized the remaining work.

## One record, no extra machinery

Derive the view from the existing work record and actual job results. Record the
settled understanding, material open issues, pending question, active job, next action and
useful artifact links there. When a score is in use, the same record can also
point to its current passage, assignment and evidence/repair disposition. Correct
stale displays when state changes. No second dashboard database, fixed
percentages, CI, hooks, seals or approval ladder.

## Relaxed, useful language

Sound like a capable collaborator, not an intake form or an excitable mascot.
Prefer “Anything we should leave alone?” with concrete proposed boundaries to
“Define authority and protection.” Don't show internal Can use / Save headings.
Use normal corrections to update the brief without restarting; don't pretend a
chat panel is editable. Offer contextual help deciding when useful and permitted.

**Speak the words the docs teach.** The README, the site and the getting-started
guide teach rehearsal, sketchbook and concert. In the one simulated first-user
walkthrough (2026-11-13), the session said only Shape, Agree and Deliver and never
those words; that a newcomer then cannot map one to the other is an inference
from that run. The first time in a sitting that the work is in
rehearsal, has a sketchbook or goes to a concert, name that word once with its
plain gloss, then let it stand alone:

“This is rehearsal: we work out what you want.”
“I keep our notes, the sketchbook, at <where the record actually lives>.”
“The concert: I build what we agreed apart from your files, and it joins them
when you say.” (To someone who uses git's words: “on its own branch”.)

For a person who asked to keep technical detail out of the way, or is plainly not
technical, the words wait until they matter to something the person does, and the
entry update is [one plain line](entry.md#enter-work-not-another-pickup).

The stage names (Understand, Shape, Agree, Deliver, Complete) stay as they are;
rehearsal is Understand through Agree and the concert is Deliver.

**Saved, not git words.** To a person who has not used git's words in this work,
say what the state means for their files, “saved on this computer”, “not saved
yet”, “there is no copy anywhere else”, never commit, uncommitted, “saved to
git”, push, branch, remote or working tree. Someone who uses those words gets them back. (First-user round 3,
2026-11-14: a finished revision ended on “in your working tree, not committed;
nothing was pushed” to a person who had not used git, and at Out “no remote” made
him ask whether his work was safe.)

**The person sees the in-between lines too.** The short progress lines between
steps (“checking what's changed…”) reach the person as they happen, so the plain
words rule holds there as well: for a person who has not used git's words, keep
them out of progress lines too (“checking what's saved”, not “whether there's a
remote”). Asked what a word means, explain it plainly and answer the worry behind
it; never claim the word wasn't said, since a progress line may have said it.
(First-user round 5, 2026-11-14: a progress line said “whether there's a remote”;
asked what a remote is, Kerd replied “I didn't say that word to you earlier”
while he was asking whether his work was safe.)

“That's enough to draft. I'll mark the missing location for confirmation.”
“Two options fit. I'd choose the simpler one because it meets the stated need.”
“The main flow passes. A second vote is still being counted; I'm fixing that.”

These are tone examples, not fixed scripts or extra progress requirements.
