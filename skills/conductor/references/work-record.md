# The sketchbook in full, and the chief of staff's tables

Read this when a chief of staff is on, or when written steps need tracking in the sketchbook. The
sketchbook itself, where it lives and how it is kept, is in [the start guide](start.md#the-sketchbook).

- [Track written steps in the sketchbook](#track-written-steps-in-the-sketchbook)
- [Keep the chief of staff's queue table](#keep-the-chief-of-staffs-queue-table): only when Switch In reported a chief of staff on; the five moments, `cos.py write` and its exit codes
  - [The asks table: open decisions](#the-asks-table-open-decisions): `cos.py ask`, its default, `--again`, `--answered` and where a relayed answer counts

## Track written steps in the sketchbook

Add these lines when there is a score. They are a writing aid, not a required form or a second tracker; leave out
what this work doesn't need, and update a record the project already has instead of starting another.

```markdown
Analysis so far: <key findings, evidence, recommendation and what is still uncertain>

## Score and delivery
Score: <relative link to the current score, or none>
Current passage: <step identifier or link, or none>
Assignment: <who wrote the step (Conductor or composer); who performs it; the route; what became of it>
Fit: <the Fit line for each model job, and any change of model, effort or route>
Settings: <requested model and effort per job, and the observed ones from `job_evidence.py` or the route,
or "unverified" with its reason>
Review plan: <reviewer, cadence and the gates it protects; reviews done; whether a later change reopened a
gate; or none planned and why>
Change read: <per return, the `Change read ·` line against the recorded baseline>
Evidence: <what was returned, checked, failed or remains unproved>
Repair/attempt state: <affected passage, open repair and the running count of attempts, or none>

## Results and evidence
<What was actually checked, what remains unproved, and what is local, committed, pushed, merged or deployed.>
```

- Link the score, with links that resolve from the record; don't copy a step into it as a second prompt.
  Point to private requests by where they are and who can read them. A link to restricted material beats
  exposing it.
- A submitted request is not running, a returned result is not checked, and a failed check is not repaired
  because a new request went out. A renamed request does not reset the count of attempts. For a faulty step,
  record the passage, what is wrong, the evidence and the repair.
- Keep changed authority in time order: what was approved and done, and what is allowed next.
- Say which success criteria the person agreed and which are proposed; a list of tests is not their definition of
  success. The record must not claim the work is built because its direction is agreed.
- Take finished backlog entries out within scope, keeping any part that is still open and its evidence
  links. The host's task list is a
  display, never the only home of a pending decision.
- A session save or pickup is [Switch](../../switch/SKILL.md)'s: it carries a pointer to the work, not
  another copy of the plan. A local save does not move the models' own sessions to another device.

## Keep the chief of staff's queue table

This section exists only when this sitting's Switch In reported `chief_of_staff`
on: the arrival's `Chief of staff` fact said on, or `prepare` or `pickup` output carried
`"on": true`. With the signal off or
absent, none of this exists and nothing is said about it: a cold start (Conductor
with no Switch In this sitting) and a hand pickup (Switch In done by hand, or from
records the caller supplied) carry no signal, so the chief of staff is off for that
sitting. Conductor then never calls `cos.py`, never touches a `### Queue` block and
never mentions a chief of staff. A config added mid-sitting takes effect at the next
helper-run Switch In.

When it is on, the project's `TODO.md` `## Now` opens with a ranked `### Queue`
table that the chief of staff reads on its own scans. Conductor keeps it at five
moments: when it **adds** a task, **starts** one, **finishes** one, when one
**slips or blocks**, and when it **reorders** tasks. At each, it writes the whole
table, never a single row, by calling

    python3 <switch skill dir>/scripts/cos.py write --project P [--scope S]

with the full rows as JSON on stdin. `<switch skill dir>` is the Switch skill
beside this one (`../../switch` from this guide); `P` is the project's absolute
path, and `--scope S` is passed when the project is a scoped folder, as Switch
passes it. Rank is the array order, so a reorder is just the new order:

```json
[{"id": "cos-support", "task": "Chief-of-staff support", "link": "notes:chief-of-staff/design.md", "outcome": "Optional table and role, trialled in Kerd", "status": "in progress", "qualifier": "review", "eta": "~1 sitting", "depends": []}]
```

- `id` is a short slug written once and never changed or reused in the project:
  lowercase letters, digits and hyphens, at most 40 characters, no names of people
  or secrets. `status` is `queued`, `in progress` or `blocked`, with an optional
  short `qualifier`. `eta` is a plain estimate or empty for `unknown`; no invented
  precision. `depends` lists ids in the same table. No field may hold a backslash
  or a line break (`cos.py` refuses them); a `|` is fine, it is escaped.
- There is no `done` status. Finishing a task means writing the table without its
  row. Before writing a table without a finished row, record the completion in that
  task's own record (its work record, or the record its Task cell links): what
  finished, the evidence and the date. The session log stays Switch Out's. This
  step is model-followed; nothing checks it.
- Never edit the `### Queue` block by hand: it is written only through `cos.py
  write`, which validates the rows, stamps `Updated:` from the clock and touches
  nothing else in `TODO.md`. Other Now lines are edited as today.
- Exit 0: written. Exit 2: the rows are invalid; fix what it names and write again.
  Exit 3: the chief of staff was switched off (config removed, project skipped or
  opted out): say so once, in one plain line, and stop updating the table for the
  rest of the sitting, with no further `cos.py` calls. Exit 4: `TODO.md` is
  missing or has no `## Now`; say so once and leave the table to Switch Out. Exit
  5: `TODO.md` changed underneath; re-read `TODO.md` and retry once, and if it
  fails again, say so and leave the table to Switch Out.
- `cos.py write` is a compare-and-swap at the last moment, not a lock: its config
  re-check and its comparison of `TODO.md` with what it read are its last steps
  before it replaces the file. A write by another program in the microseconds
  between the final check and the replace can still be lost. Editors and edit
  tools take no lock, so none is taken here.
- `docs/work/queue.md` is not Kerd's: Conductor never writes it and never reads its
  contents. A project that keeps one by hand keeps it; choosing between the two
  lists is that project's own decision, never Kerd's.

### The asks table: open decisions

Under the same signal, every decision Needs you names for the person also goes in
an `### Asks` table directly under `### Queue` (or first in `## Now` while there is
no queue yet; `check` accepts either), so the chief of staff can see what
is already asked, and where the answer counts, without asking the person again from
its own window. It is written only through

    python3 <switch skill dir>/scripts/cos.py ask --project P [--scope S]

with one decision as JSON on stdin, at the moment it is first asked here:

```json
{"id": "merge-go", "question": "Merge concert/cos-ask-once into main and push?", "default": "Hold until the Codex review is back", "why": "The review is due at 15:00", "blocks": ["cos-support"], "link": "notes:cos-mode/work.md", "operation": true}
```

- `default` is required: what happens while it waits, the safe choice, normally
  holding the affected work. Silence approves nothing, and an ordinary choice never
  goes here: it is already taken. `question`, `default` and `why` are one line each, at most 120
  characters, with no backslash or line break; `blocks` lists the Queue's task ids it
  holds up (empty for none); `link` points at the record with the decision block.
  The helper stamps `Asked` from the clock and fills `Answer where`; never send
  either.
- `operation` is required, `true` or `false`: `true` when the answer would approve
  a push, merge, release, install, deletion, live change or anything sent to
  someone, or would spend money, `false` for a decision. An ask that leaves it out is refused (exit 2), so
  nothing unclassified is ever relayed. The row's `Kind` reads `operation` or
  `decision`; an operation row always reads `this window`, and `check` refuses one
  that says `relay ok`. Otherwise `Answer where` follows the project's relay rule:
  `kivna/vault.json` `"chief_of_staff_relay": "decisions"` gives `relay ok`, and
  `"none"`, unset or any other value gives `this window` (fail closed; an invalid
  value also carries `relay_warning` in the signal). The signal Switch In carried
  reports it as `relay`; `cos.py status` prints it fresh.
- Whether a relayed answer counts: only when the row says `relay ok`, only for that
  decision as asked, and never for an operation. A relayed answer to a `this window`
  row is a report of what the person said elsewhere, not their answer here: ask
  them once, in this window, and name the relay in the question.
- Ask once. An id already open is refused (exit 2, naming when it was asked): the
  decision is still open; its bubble is restated here, with no second row. When a fact behind it changes,
  send the restated decision with `--again`, which replaces the row with a fresh
  time, and ask the person again in full.
- When the decision is answered, record the answer in its task's own record first
  (what was decided, by whom, where and when), then take the row out with
  `cos.py ask --answered ID --project P [--scope S]` (no stdin). The last row
  leaving removes the block. A decision withdrawn because the work changed leaves the
  same way, with the reason recorded.
- Never edit the `### Asks` block by hand. Exit codes are `write`'s: 0 written, 2
  invalid (fix what it names; a damaged table is refused rather than rewritten: say
  so once, in one plain line), 3 switched off (stop, as for the queue), 4 no
  `TODO.md` or `## Now`, 5 changed underneath (re-read and retry once; a relay rule
  changed underneath is the same). It is the same compare-and-swap at the last
  moment, not a lock, as `write`.
