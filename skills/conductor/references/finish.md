# Finish

Read this when the agreed result is in place, or a requested change to delivered work is made, before
the last report.

## Check it against what was agreed

A review planned for the end, or one still out, comes first ([the review guide](review.md)). If nobody has
looked for this project's review partners yet, look now: one may review at the end. The goals and
checks set in rehearsal decide when it is over, not the steps running out. Read the risks
back and say which are still open. Compare the result with each goal and check, and show the person that
comparison: met, not met or can't be assessed, each with its evidence.

- Don't swap passing tests for the benefit they wanted, weaken a check to pass, or call unmeasured benefit
  achieved. Work can finish before a long-term benefit shows when that stopping point and its evidence were
  agreed.
- If they agreed to accept it themselves, show the result and the proof together and ask for that.
- Keep implemented, checked, accepted, committed, pushed, merged and deployed apart. A pushed branch is not
  merged; passing fixtures are not live behaviour; a local draft can be complete without Git. Name what is
  left over instead of saying “nothing outstanding”.

**Then bring one decision for a concert:** merge its branch back into the branch it started from. The merge
and its push need the person's go; never merge because the steps ran out. Leave anything else that needs a go
as its own named decision.

## One clear finish

Use the three lines, then at most five items: what they have now, the evidence, where it lives and any gap that
matters. Leave out how closely you followed your own instructions, and repeated setup notes. Don't add a review
stop when they already authorized the rest.

**A finish names what comes next.** Weigh the open work as Switch In does, say which item comes next and why in
one line, then carry straight on where the authority covers it, or end on the one question that starts it.
Tidying the record of the item just finished is not the next item. “No action needed” is the whole ending only
when the open list is empty. When the next item cannot start yet (it is scheduled for later or waits on someone
else), the ending names it and when it can start. When they have said to keep moving, start it and report from
inside it. Name an unauthorized next step once, with its owner. Give one handoff, not two: a
“thanks” after it adds no work and needs no second invitation.

**A draft for review is done when it is accepted.** When the work is a draft the person will review, the goal
is met when they accept it, not when it is first written: show it, ask for their reaction, and put the work
down after they accept. Items an accepted draft still marks to confirm (TO CONFIRM, a date to check, an
answer someone owes) don't hold the Out back: they become open work, saved as the next step.

**One question per ask.** A fact Conductor can default (the year of a date, a file name) is stated under
Decided for you as the default it took, not bundled into the put-down question.

## Put the work down

**Switch Out at the end is run, not asked.** Remaining authorized work comes first, including a next item the
person's standing authority already covers. Then, when the agreed goal is met and nothing is outstanding (no job,
review or answer pending), a finished revision or requested change to delivered work included, the controlling
session runs Switch Out itself through the host's skill mechanism, saying so. It saves the item the finish named
as the proposed next step. A next item that waits for later (“next week”, someone else's answer) does not hold
the Out back. Where the host can start the skill, it never asks “Shall I switch out now?” or puts the Switch Out
into an approval bubble.

A requested change to delivered work is finished when the change is made and shown; then,
while these conditions hold (nothing else outstanding, remaining authorized work first, a
draft not yet accepted waits for acceptance, a request to keep the session open holds, this
session owns the Out), run `/kerd:switch out` in that same turn after a short Found line,
unasked. A handoff that limits which files the work edits never limits Out, and Out keeps its
own save authority: it still asks before saving the person's own files. Here that Found line is the whole
report, the one exception to the three lines: add Unsure only when it isn't “nothing”, and Decided for you when there is one (Out shows it again above its box), and Out's box says the
rest.

Say it in plain words and name the command, so a newcomer learns how to put work down: “That's done. I'm
putting this down for today with `/kerd:switch out`, so `/kerd:switch in` picks it up next time.” Where the
host gives no way to start the skill, the turn ends on the one question `> 💬 **<Project>: put this down for
today with /kerd:switch out?** Yes = your place is saved for next time · No = the session stays open`.

- The session controlling the agreed work owns this Out; a contributing partner session never starts one, and
  Out's existing-owner check still applies. Out's own saves and pushes keep their existing authority.
- Around 200k tokens never interrupts unfinished work, and a concert keeps its own Roll.
- “Not yet”, or a request to keep the session open, holds. A declined Switch Out is not asked again as filler: it
  comes back only once the next piece of work they chose is finished or about 100k more tokens have been spent
  (where the host shows the count), or sooner only when the context window is close to full; then once, and never
  on the answer to a follow-up question.
