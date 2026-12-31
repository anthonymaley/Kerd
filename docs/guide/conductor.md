# Conductor

Conductor holds the conversation that works out what you are actually making,
keeps a record of what gets settled as you settle it, and then performs the work
with a team of agents instead of one long chat. It compares the result with the
goals you agreed before it calls the work done.

## When you would reach for it

For a substantial build, design or piece of workflow work, new or already
underway. For work you are not sure how to describe yet, where the useful thing
is being asked good questions. And whenever you answered Switch In's arrival
question with a piece of work, because that answer opens Conductor at Shape for
it. A small standalone fix does not need it, and neither does a status question.
Those stay direct.

## How it goes

There are two ways of working, and Conductor moves between them.

**Rehearsal** is the ordinary one. You and the AI play the work through turn by
turn, in whatever order the conversation takes, shipping as you go. There are no
gates, no ladder and no required sequence. Conductor guides, interviews and
prompts so that between you, you come to hold what a performance would need: the
idea and why it matters, whether it can work and is worth doing, the goals, the
constraints and the design. The AI does the work and you react.

**The sketchbook** is where what gets settled goes. Conductor keeps one per piece
of work, its work record, and writes to it as things are decided. You never fill
in a form. Ask "where are we?" at any point and the answer comes from the
sketchbook in a line or two of plain English: what is settled, what is still open.
Switch Out adds anything a sitting settled that the sketchbook is missing, but the
sketchbook stays Conductor's.

**The score** is written as you go, not in one sitting at the end. Where the
steps are already clear, Conductor writes them itself. Where a passage needs
design or reasoning it cannot settle confidently, it calls a composer to write
that passage and hand it back. The composer writes; it never dispatches anyone.

**Ready** can be called from either side. Conductor says "I think we're ready"
when the sketchbook and score would let players perform without stopping to ask
you, listing every gap still open at once, each with the default it will use, so
you read them once; a gap only you can answer means it is not ready yet: we need
the constraints on X before this is ready. If you call it ready, Conductor tells you honestly what
is still open, and going ahead anyway is your call, recorded in the sketchbook.
Ready is a judgment spoken in conversation, never a checklist handed to you. At
Ready you get a rendered view of what will be built with a short plain summary,
and the go is asked for where you have not already given it.

**The concert** is the performance. Every independent part of the score fans out
to its own player, as many at once as the score allows, each at a model and
effort fitted to its part. When a batch of players returns, Conductor checks each
one's claim against its part of the score. It is not the independent reviewer,
but it never takes a return on trust.

**Its own branch.** A concert performs on a branch of its own, `concert/<work>`,
started at your go. Every save and roll lands there, so `main` does not hold
half-built work while the concert runs. Rehearsal and small work stay where they are.

**Batches and rolling.** Results go into the sketchbook, then Conductor looks at
how much room is left in the context window. It either carries on with the next
batch or rolls at the batch boundary: Switch Out, a fresh session, Switch In, and
the next batch starts from the sketchbook and the score under the same agreement,
which is not re-made. A chat that gets too full moves without waiting for the batch to
end: see [no chat should fill up](switch.md#how-it-goes).

**The goal check** ends it. The goals and checks you set during rehearsal, written
into the score, decide when the work is over. Before the loop closes, Conductor
compares the result with them and shows you that comparison, then asks you one
thing: merge the concert branch back. Nothing reaches `main` without your go. Work is
not done because the steps ran out.

**Asked once, then left to work.** At Ready, Conductor lists every gap still open
at once, each with the default it will use; you change any you disagree with, and
one go covers the rest. During the concert the run stops only for something that costs money,
cannot be undone, goes outward (a push, a merge, a release, an install, anything
sent to someone), falls outside what you agreed, or is otherwise yours to choose (how
the product looks or behaves). A gap nobody foresaw takes a default only when it is an
ordinary choice, with one clearly best answer; it is listed for you
under **Decided for you**, to reverse if you disagree. Any other gap stops that passage alone and comes back to you.

To start, or to resume saved work:

```
/kerd:conductor
```

Every report Conductor gives you opens with three lines, **Found**, **Needs you**
and **Unsure**, so you can stop reading there if they look right; the detail follows,
at most five items, with the rest kept in the sketchbook. When Needs you names a
decision, the closing question asks exactly that; when it says nothing, Conductor
keeps working.

Choices that are ordinary (inside what you agreed, undoable, free, nothing leaving the
project, one clearly best answer) are taken for you and listed under **Decided for
you**, each with why and what to say to change it. How your product looks or behaves,
anything you ruled on and anything that leaves the project still comes to you.

Say "make this a skill" after doing a job twice and Conductor builds one in your
own project with Anthropic's skill-creator, with how to run it and what to check.
Paste notes that hold decisions and they come back as one list to settle or drop.
Once a week, when Switch In offers it (only once the project has at least 3 session
logs and 7 or more days of history, and the last review is over 7 days old or none
exists), a **weekly review** reads the week's
sessions for your corrections, jobs repeated, questions that missed, defaults
nobody looked at and decisions that never reached a record, and changes nothing
without your go.

The protocol underneath: Conductor guides Understand, Shape, Agree, Deliver and
Complete. Rehearsal is Understand through Agree; the concert is Deliver. Before
substantial work it shows a short entry line naming the stage, the owner, the
intended result and where it stops. For delegated work it shows a grid of task,
who does it, model, effort and status, with a Fit line giving the reason for each
selection, and it reports the model and effort each job was observed to run with,
because naming a model in a call is a request rather than a guarantee. After each
returned edit it reads the actual change set against a baseline taken before
dispatch.

Checkpoint, before-push and pull-request reviews go by default to a fresh
reviewer from another provider, started through Agent: usually Codex when Claude
builds, and Claude when Codex or Gemini builds. When no other provider can start,
it uses a different model of the same provider, as a native
subagent rather than through Agent, and says so. The reviewer is briefed with the records to read (the work's notes, the
decisions, the diff) and asked by name for the problems that tend to hide past one
round (an old claim left elsewhere, unsupported absolutes, checks that fail open
or run before the read they guard), and its verdict is written back to the notes. A standing
Codex partner is for multi-turn Codex work, or when you ask for one. Where you
have an established partner, the review cadence recorded with the pairing still
sets when reviews happen. A stalled partner is named as a gap at Ready rather
than quietly routed around. A staffing row that names a hand-typed `codex exec`
is not a valid plan: reviewers started through Agent can be listed from either
side, hand-typed runs cannot. See [Agent](agent.md).

## Seeing the work, and talking to a worker

Claude, Codex and Gemini can all build as well as review, as long as you are signed in to
their command-line tools here. Conductor looks at how much of each allowance is left and
when it resets, then gives a job to a model that suits it and has room. Another company's
model reviews what one of them built. Each building job works in its own copy of the
project, and nothing comes back if it changed a file it wasn't given.

Two live screens, both opened by asking Conductor for them ("open the live view"):

- **One project:** every job, who has it and why, what is waiting for what, and how much
  room each company has left. Press Enter on a finished job to open that worker and talk
  to it yourself, or `n` to leave Conductor a note.
- **All your projects:** which ones need an answer from you, longest wait first, which are
  working and which sit idle. It names any project it couldn't read. It can't show Codex
  sessions you opened yourself.

They need a terminal on the computer where the work runs; with tmux, each opens in its own
window.

## Leaving work to run without you

Ask for it: "make a plan that can run this evening without me". Conductor writes the work
as small pieces, each with examples of what right looks like, the files it may change, the
checks, who builds and who reviews, and when it must end. It runs only on your yes to that
plan.

Then a program carries it out, with no session open. It picks whoever has room, has
another company's model review every piece, switches or sleeps until a reset when someone
runs out, and saves each accepted piece on a branch of its own. A question it can't answer
sets that piece aside, and the rest carries on. It never pushes, merges, installs, deletes
your work or uses one of your usage resets. After a crash or a restart, tell Conductor to resume it.

The computer has to stay on. When it ends you get a report: what is done, what was set
aside and why. "Finished" means the run ended, not that every piece succeeded.

## A short exchange

Conductor's questions all take one form. A consequential one comes after a decision block:
Problem, Facts (with how strong the evidence is), Known options, Recommendation, Why, Cost, What
we lose and Input. The question is the last line, in a speech bubble: the Recommendation ending
"— approve?", or one genuine question the recommendation depends on. A factual question or a
small, easily undone step stays one line. This is the worked example from Conductor's own
presentation guide. Its facts are fictional, chosen to show the layout.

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

> 💬 **Pitch package: add a short delivery guide so buyers can see how it would run — approve?** Yes = I draft it from the existing notes (about a day) · No = delivery stays out of the package
```

One question, one recommended answer, no menu of alternatives. A clear yes settles
the shown answer. A correction changes it.

## What it will not do

Choosing work in answer to Switch's arrival question selects the work and approves
none of its operations. Opening Conductor is not approval either. Builds,
installs, pushes, live-system queries and anything that costs money each need
their own yes for that actual task. Discussion is not authorization.

Conductor does not review its own players independently. It checks every return
against the score, which is a different job from an independent read, and that
second read comes from a fresh reviewer, or from the partner you name for it. A
returned review is not a passed outcome.

It will not drag a small change through an intake, and it will not stop at a
document when implementation is authorized and possible. Work that has to run
while you are away needs its own plan and your yes to it: see
[Leaving work to run without you](#leaving-work-to-run-without-you).

Said honestly: rehearsal and the concert are new in 0.139.0, and the package you
are reading is their first real use. The whole journey has not yet been through a
recorded real-user sitting. Conductor says so if you ask.

## For the curious

Conductor works with four responsibilities when a score is worth writing. The
producer, you, holds intent, priorities and consequential agreement. The composer
writes only the passages it is asked for and returns them. Conductor chooses who
writes each step, writes the clear ones itself, staffs, dispatches, integrates and
judges evidence. Players perform complete steps and return their evidence. These
are responsibilities rather than fixed providers.

Delegation is the default whenever a job can be briefed, checked, and is worth the
cost of handing it over. Only tiny, tightly coupled or judgment-bound work stays
inline, with a stated reason. Every complete step names its intended result, the
exact terrain, its dependencies, the boundary it owns, its authority and what
counts as evidence. That step is the brief; sending it adds only transport facts.

If a player's evidence fails a sound step, Conductor can re-dispatch the same step
with that evidence attached. A defect in the step itself goes back to whoever
wrote it, Conductor or the composer, and is repaired rather than quietly reworded
until a check passes. Changes to outcome, quality, scope or authority come back to
you. The sketchbook lives at `docs/work/<slug>/work.md` by convention, or wherever
the project already keeps its work records.

Every command in one line each: [reference](reference.md).

![Conductor: rehearsal with a sketchbook, then the concert performed to a score](../pictures/guide-conductor.svg)
