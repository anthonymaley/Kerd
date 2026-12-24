# Questions in detail

The short form is in each skill's SKILL.md, and that is enough for most questions. This file
adds what the decision block holds, what the bubble may ask, pickers, steps the person does
themselves, restating, the status line and scheduled checks.

- [Ordinary choices](#ordinary-choices): which ones you take yourself, and how the person sees and reverses them
- [Question surface and host adaptation](#question-surface-and-host-adaptation)
- [Restate, don't repeat](#restate-dont-repeat): an open question is restated as its full bubble, never one line; turn endings; quiet scheduled checks

## Ordinary choices

A question stops the session until it is answered, so ask only what is really the person's. Take the
recommended answer yourself, and carry on, when **all** of these are true:

- It is inside work they already agreed or chose.
- It can be undone from inside the project, and it costs nothing.
- Nothing leaves the project: no push, merge, release, install, live change, deletion, or message to anyone.
- It needs no fact only they have (what they want it for, whether a device is free).
- It goes against nothing they decided, and they haven't said they want to decide it.
- It does not settle what a product looks like, does or reports, or the direction of the work.
- One answer is clearly best, for a reason you can say in a few words.

If one is in doubt, ask. Never ordinary: a guard or permission prompt; approval of a brief, a plan or a
go; a question a Kerd guide says to ask (which files Switch Out may save, what Tend may change);
anything the project's own rules keep for the person. Taking a choice never widens what was agreed.

Ordinary: “reuse the loader in `store.py`, or write a second one?” when both give the same result and the
project already uses the first. Not ordinary: “which of these two layouts?”, “do weekly totals start on
Sunday?” (it changes the numbers), “are the TVs free for the install?”, “push the branch?”.

**They see every one, and can reverse it.** Write it in the sketchbook's `## Decisions` as you take it,
marked “taken for them, not yet shown” (small work with no sketchbook: the next report is enough). The
next report lists it under **Decided for you**: “Reused the loader in `store.py`, because the list view
does. Say “separate loader” to change it.” Then mark it “shown <date>”. A Roll carries the marks with the
sketchbook. No question follows it, no approval is asked, and their silence is not approval: it stays
marked as yours. When they reverse one, change it, say what that undid, and record theirs as the decision.
Switch Out keeps any they may not have seen, and the next Switch In shows those.

**Before you ask what is theirs,** start every other piece of approved work that doesn't depend on the
answer, and do what can be done now. Never hold the question back for a job that is still running: ask it as text.

## Question surface and host adaptation

**The decision block.** A consequential question, one whose answer commits to work, spends
real effort, releases or deletes something, or reverses a ruling, is put as a **decision
block** immediately above its bubble, in this order, as a short labelled list:

- **Problem:** what is wrong or wanted, in one or two plain sentences.
- **Facts:** what we know, including how we know the problem is real and how
  strong that evidence is (measured, seen once, reported, assumed). Say weak evidence
  plainly; measuring first is then usually the recommendation.
- **Known options:** the routes worth weighing, briefly, or “needs study” with
  who would study it. Options are facts about the terrain, not choices handed over.
- **Recommendation:** the one route, as a concrete action and target.
- **Why:** the reason it beats the other options.
- **Cost:** rework, tokens, time or effort it takes.
- **What we lose:** what this choice gives up or closes off.
- **Input:** who else has checked it and what they said, or “nobody yet”.

The block stands alone: restate the recommendation in it even when it appears earlier, never
“the steps above”. Leave out a label with nothing true to say; Problem, Recommendation, Why, Cost
and What we lose are always present. Nothing unrelated intervenes between that block and the bubble:
accounts, history, follow-on work and document lists go earlier or behind links.

When in doubt whether a question is consequential, ask whether a wrong yes would cost rework or
reverse something the person decided. A factual question they can answer cold (“Where is your
vault?”), or a tiny step that is easily undone, takes one line of context and the question; it does
not need a ceremonial block. A heading or a plain sentence is not the question form, and a routine
update carries no bubble.

**The bubble never loads the answer.** It holds one of two questions: the
block's Recommendation sentence ending **“— approve?”** (“Merge the concert
branch into main, push, and install 0.159.0 — approve?”), or one genuine
question whose answer the recommendation depends on (“If we raise the wait to
60 seconds, will the experience suffer as I suggest?”). The approval bubble repeats the
Recommendation with every operation included; it never asks something smaller or softer than the real
decision, and it never appears without the block above it the first time it is asked, or when a
fact behind it changes; a later restatement is the bubble alone. Hiding the size of a decision
behind a short question reads as a trick to get a yes. Its form is one line,
`> 💬 **<Project>: <the question>? (answer in <window>)** Yes = <what happens> · No = <what happens>`,
the last prose line of the message, with the block above it as ordinary Markdown.

**The bubble stands on its own.** Someone who has not read the scrollback knows
from it alone what it is about and what each answer does: the project name first when they work
across several sessions, the subject in product words, and the window to answer in when it is not
this one. No internal labels: no gate or task ids, no bare PR or issue numbers, no “the server
change”. The Yes = / No = outcomes go on a yes/no or an approval; an open question (a missing fact,
“What should the export show?”) has none. A good one:
`> 💬 **Krutho: should the Mac app send the "got it" receipt for agent credentials it collects? (answer in Krutho's window, tmux window 0)** Yes = Krutho builds the Mac side as a follow-up PR before Release 50 · No = Krutho takes the server rule back out, so Mac credentials owe no receipt`

**One proposal, one question.** Listing known options in the block is not a menu: the
Recommendation and the bubble still carry exactly one proposal, with no “or would you rather …?”.
The same holds for a genuine question: it is open, never a two-way pick. Where two routes are known,
recommend one in the block and ask for approval; where the answer is truly theirs, ask what it is
(“What does the export need to show?”). No routine Correct / Change menu; they can push back. A
missing fact still needs its actual question, not confirmation of a guess.

**Options in hand are always listed**, above the bubble, with one recommendation; withholding them
makes the person ask “options?”. When the question chooses among them (which work, which route), the
bubble asks about that recommendation (“Start with the export fix?”); an open question after the
list reads as ignoring it. Options do not settle a missing fact: a fact the work needs still gets
its actual question, a pick-several choice still asks which, and Switch In’s fixed “Start a
Conductor session?” stays as it is. Ask with no list only when none are in hand.

**Steps the person does themselves.** When a message hands the person things to do (run a command,
press a key, check a device), number them, one action each, and start each with where it happens:
which machine, which app or page (“On the iPhone, in Safari: open …”). Name each control by the
label on their screen, and leave none out, an approval on a second device included. When the steps
are already authorized work for the person to carry out, the bubble asks about their outcome and
nothing else. When the message already says what should happen, the bubble asks whether it did,
naming that result: “Did the import finish and say how many were saved and held?”. Never an open
recall question such as “What does the finished line say?”: it reads as a pop quiz and makes the
person report detail the session knows. On a no, ask what they saw. A genuine unknown, where the
session cannot say what to expect, keeps its open question. Steps that propose a consequential
operation still end on the decision block and its approval bubble.

**A picker whenever the person is choosing.** When the answer is a choice (yes/no
and approvals included) and belongs in this window, the host's native picker
(`AskUserQuestion` in Claude Code) follows the bubble in the same turn. The recommendation is the
first option, marked “(Recommended)”; each option has a one-line description of what it does; the
free-form answer always stays open, with no “Other” entry where the host supplies that route. After
an approval bubble the picker carries the approval and its refusal, each saying what happens (“Yes,
build it (Recommended)” / “No, not now”), never the Known options, which are facts rather than a
menu; after a genuine choice it carries that choice's own answers, few and distinct. It never
narrows a question meant to stay open, never broadens what an approval authorizes, and never
replaces or precedes the bubble. An open question with no options in hand (a missing fact) takes no
picker.

**No picker while something is running, awaited or due.** An open picker holds the session: a finished
job, another session's message or a go with a deadline sits unread behind it until the person answers.
While a job is out, a reply is awaited or approved work has a time to start, end the turn on the full
bubble alone; they answer by typing, and what arrives can still wake the session. Handle what arrives,
then restate the bubble, on every turn until it is answered; its picker comes back on the first turn
with nothing outstanding. This limits every picker Kerd's guides name: restated questions, Switch In's,
Switch Out's file list, Agent's partner setup and the weekly review.

One bubble and one picker question per item waiting on the person, up to the picker's limit (four in
Claude Code). With more, every item still gets its bubble, the most urgent first; the picker carries
the first four, the rest are answered by typing and lead the next turn's picker. Prose Yes / No alone
is used only where the host has no picker, where the answer belongs in another window (the bubble
then names it), on a scheduled or automatic check, which never holds its loop on a picker, or while something is running, awaited or due. Never
hide an authority decision in a presentation-only control, or simulate controls or colours the host
lacks. Where a host renders no Markdown, keep the `💬` line as plain text and say so once.

**Switch In's arrival is exempt from the decision block:** its complete rendered arrival is the
context, and choosing work opens Shape for it only. Its screen and picker are Switch's own
([the arrival](../../switch/references/in.md#welcome-back-the-screen-summary)).

An example with fictional facts:

```markdown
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

A question's decision block is shown once. Whenever an open question is still waiting in a later turn
(a recurring check, a wake-up after a job, a report that lands while it is open), the turn ends on
the same full bubble, written out again (and, where the answer belongs in this window and the turn is
not a scheduled check, its picker), never a one-line summary, never “asked 10:20” and never a pointer
to scroll back.

Put the decision block in full again only when a fact behind it changes: the cost, the risk, the
options, or something the recommendation depended on. Then it is a fresh question, with its block,
saying what changed. Time passing is not a changed fact, and neither is a new turn, a roll or a new
report.

**Turn endings.** A turn that needs the person ends with one bubble per item waiting on them, each
written out in full, followed by the picker where it applies. Every other turn ends with “Nothing
needs you” plus what happens next, or a named wait. There is no `NEEDS YOU` / `STILL NEEDS YOU` text
block: the bubble is the marker. The quiet endings stay as they are: Switch Out's closing box and an
agreed completion. Nothing follows Switch Out's box: a question still open at Out is its full bubble
placed just above the box, and the box's next step names it. Never end on a suggestion (“a Switch Out
now would do both”) or on “say so when you're back”: those are questions left unasked.

Switch In's question belongs to an arrival the person started: they ran Switch In, so its question
answers their own request and is not a repeat. A question still waiting from an earlier sitting is
not dropped at arrival: Open work carries it, and the picker offers it as “Answer: <its question>”,
which brings back its full bubble and picker on the next turn. An arrival a scheduled or automatic
run starts asks nothing new: it ends on a named wait line followed by the full bubble of any question
still open, with no picker, the same order as a quiet scheduled check.

**A scheduled or recurring check** (a loop, a timed scan, a chief of staff's tick) that finds nothing
new ends on one line naming the next check and when it runs (“Nothing new; next check 14:05.”), never
a new question and never a repeat of the decision block. When a question is open, that line is
followed by its full bubble, with no picker, so the loop never holds on an answer. A check that does
find something reports it in the usual shape.

**The status line.** Each session keeps its own label and sets and clears only that one (`needs.py
set` refuses without a session id, `CLAUDE_CODE_SESSION_ID` or `CODEX_THREAD_ID`); the status line
shows this session's question plus the Asks table's open rows. When this session's turn ends needing
the person, run `python3 <conductor skill dir>/scripts/needs.py set --project <project> "<short label>"`;
when the answer arrives, or nothing needs them, run `needs.py clear --project <project>`.

With a chief of staff on, the open decision also goes in the project's `### Asks` table through
`cos.py ask`, never by hand ([the asks table](work-record.md#the-asks-table-open-decisions)). The
table never replaces asking here: the person is still asked once, in this window.
