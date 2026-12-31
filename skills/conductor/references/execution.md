# The concert: deliver agreed work

Read this when the go is given, or when a session picks a concert up again. A helper that edits files
in rehearsal does not start a concert and needs none of this. Staffing is in
[orchestration.md](orchestration.md); checking a return, a review or a change, a step that fails, and
the checks before a commit or push are in [review.md](review.md); ending is in [finish.md](finish.md).

- [Start or pick up](#start-or-pick-up)
- [Play the steps](#play-the-steps)
- [What stops a concert](#what-stops-a-concert)
- [Show the work as it goes](#show-the-work-as-it-goes)
- [Write git commands with the repo's literal path](#write-git-commands-with-the-repos-literal-path)
- [Roll and long builds](#roll-and-long-builds)

## Start or pick up

The sketchbook and the real files say what was agreed, what is done and what is allowed; where an
old status disagrees with the evidence, correct the status and keep the earlier decisions. If
permission is truly missing, ask once. If the work can't be carried out here, name the exact limit and
save an honest handoff.

At the go, start `concert/<work>` from the current tip and record the branch and its start in the
sketchbook, before the first helper is sent. The branch you started from, usually `main`, does not
move while the work is half built. Picking a concert up, check first that the checked-out branch is
the recorded one, what jobs are still running or came back unread, and whether an old review still
covers the current files ([what reopens a gate](review.md#plan-independent-review-from-the-pairing)). Then
start the next batch from the sketchbook under the same agreement.

**The score in overtone.** When overtone's `plan` tool (`mcp__overtone__plan`) is available, report the
score to it. At the go, send the title and the tasks in order. Each task's subject is the exact Agent
`description` that task will be dispatched with. After each accepted task, send it as accepted. At the
end, send `finished: true`. Each player's brief tells it to call overtone's `step` tool
(`mcp__overtone__step`) after each step of its job, with steps done, steps expected and a few words; say
it plainly in the brief, not "if available". The report is never a reason to delay work: pass over a
failed call. Without the tool there is nothing to do.

## Play the steps

Fan out every independent part of the score to its own player, as many as the score allows, each at a
fitted model and effort. When a batch returns, check each player's claim against its part of the score, as
[the review guide](review.md#read-what-came-back) says, and write the results into the sketchbook. Then look
at the room left in this context: carry on with the next batch, or roll.

Settle routine choices of method yourself from the facts and the agreement. Ask only when nothing sound
decides it, or it would change outcome, experience, quality, scope or authority. Never quietly weaken an
agreed check or turn a preference into a requirement.

## What stops a concert

**Needs you** is what costs money (a paid job, a purchase, going past an allowance), what cannot be undone or
goes outward (a push, a merge, a release, an install, a deletion, anything sent to someone), what falls
outside the agreed authority or outcome, and any other choice that isn't ordinary. Ready already filled most
gaps, and routine choices of method are yours, as above.

A gap nobody foresaw takes a default only when it meets every condition of an
[ordinary choice](questions.md#ordinary-choices): inside the agreement, free, undoable, nothing leaving the
project, not the product's look or behaviour, and one answer clearly best. Take it, keep going, and list it under **Decided for you** in
the next report, so the person can reverse it. Any other gap stops that passage only, while the
other passages carry on, and comes back to the person as **Needs you** for that one point, not to the start.

When the person sets a new limit partway, say what had already happened, in order. Suggest undoing it only
if they ask or there is a real safety problem, and settle exactly what would be undone first.

## Show the work as it goes

Use the host's own task list when it has one: a short list of real jobs, updated in place, with tool activity
and short comments beneath it. Without one, show a compact list at the start, at handoffs and at real
changes, and say once that it is the fallback. Don't repeat an unchanged list without a reason
(a handoff is one), invent tool names or start a tracker for show. A single small action needs no plan.

- Name jobs by their action and who has them (“Claude: review approved access”), corrections and reviews
  included. Don't list “reload the guide”.
- Report real changes only: a start, a return, a block, a correction, a finish; what happened, who has it and
  whether the person is needed. In a long quiet stretch, a short true note every 30–60 seconds or so is
  enough. Never invent progress, percentages, times or a spinner, or imply work goes on after the turn
  unless something really runs it.
- Queued is not running, returned is not checked, and a finished review is not a passed result. Mark a task
  done when its own check is. A failed check keeps its work open; cancelled is not done.
- On resume, first match the host's surviving entries to the sketchbook and the real results, and correct
  those; add only what is missing.
- Views in the concert show what has been built and how far it has come. The sketchbook is the record; a list
  or a drawing is only a view of it.
- Run long work in the background where the host can, and keep reporting while it runs. Keep prompts, full
  replies and evidence behind a link; no raw logs or session IDs.

A returned batch, in the shape SKILL.md gives every report:

> **Found:** the README is rebuilt, 1,546 lines down to 151, nothing lost: open `README.md`. Batch 1 of 3: one
> of two parts back, the home page still running.
>
> **Needs you:** nothing.
>
> **Unsure:** whether old links into the README's removed sections still land; the two I tried do.
>
> - The release history moved to the changelog, byte for byte (checked by script).
> - Hook tests: 21 passed.
>
> Change read · 2 tracked paths changed, unexpected: none · ran as requested (Opus, high)
>
> Separately: the release checklist still says release notes live in the README.

The grid, Fit lines, `Change read ·` line and evidence come after the three lines, never before them. Even a
single job says where it stands: “Done and committed locally, not pushed; next: the output options.” When the
person asks to be walked through something, explain it fully under headings; the three lines still hold.

## Write git commands with the repo's literal path

Wherever Conductor runs a git command that changes a repo, in rehearsal or the concert, name the repo by its
literal absolute path (`git -C /abs/path …`), never a repo or command held in a shell variable (`cd $W`, `$G
add`): a git guard such as overtone's cannot read where it points, so it asks, and an ask nobody answers
within 30 s refuses the command. When the guard refuses a command only for its form, rerun the same command
with the literal path under the approval that already covered it; don't ask again. A refusal for anything
else (a different repo, a push, a command outside the approval) is not a form refusal and goes back to the
person.

## Roll and long builds

**This chat, between batches** (a Claude chat only). Past 50% of the declared window or the “starts fresh past” figure in Kerd's
`Context:` line, whichever comes first (Claude Code would compact soon after the second), with nothing outstanding, roll at the batch
boundary yourself with `/kerd:switch roll` ([the chat
roll](../../switch/references/to-roll.md#roll-the-conductor-chat-tmux)): it saves, restarts this tmux pane
and picks up. Outside tmux, show the one line it prints. When that line says “MOVE NOW” (past 70% of the
window), roll at once, pending or not: first write every running job and how to check or restart it, every
unanswered message and every open question, word for word, into the sketchbook. Kerd's hook refuses other
work from there on; never work around it. A roll with no progress since the last (same commit,
same sketchbook) is refused, and a fourth roll in a row stops for the person.

**A build that must run unattended** is written as [a plan that runs without the person](unattended-plan.md)
when it splits into pieces that can each be described, checked and reviewed alone: it changes company when one
runs out, and waits for a reset. Work that needs one mind deciding each next step uses [managed
Conductor](managed-conductor.md), from the start of delivery; it runs one player at a time, with Codex building
and one fixed reviewer, and doesn't follow the staffing rules on room and on the reviewer's company.

**A worker-only roll,** where this chat stays the decision owner of a long local build, follows [Switch's
Roll guide](../../switch/references/to-roll.md). Prepare the agreement and a small saved place; the worker
gets the outcome contract, not the interview. Choose the worker's model and tools like any other job's.
Record what returned contributors found, and what was done about it, before it can be lost, and carry both
into the next worker's saved place. Start the next worker only after the last one has really stopped and the
saved place is verified. Ask for a safe checkpoint with room left to save where context use can be seen;
otherwise say it can't be; fixed-size chunks of work are not a reading of context. A worker roll does not
roll this chat, and `review` hands the work back for independent assessment, not the end of the job.

If that managed Codex run may need To, start it with `--context-aware --control` and keep its live input and
output open through the work and the save. Send the move to that same running command, never a new worker or a
guessed process. On `handed_off`, check the returned destination and exact revision, then start its fresh worker
under the same agreement in this turn. For the person's own session on another device, use the guide's
`on_destination` mode: `awaiting_destination` means the source was released, not that the other side started.
Give one copyable, exact-revision pickup instruction and wait for the real result; never carry on with the
released source. A cancelled or dropped command is not a handoff; if the host can't keep a channel open, say so.
