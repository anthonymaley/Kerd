# Agree a plan that runs without the person

For work the person wants done while they are away. `../scripts/plan_run.py` carries out a written plan with
Claude, Codex and Gemini workers: it picks who does each piece from what the job needs and who has room, has
another company review every piece, sleeps until a reset when nobody can work, and stops at the agreed time.
It is plain code: no model decides what happens next, so everything a piece needs has to be in the plan.

Use it when the work splits into pieces that can each be described, checked and reviewed alone. Work that needs
one mind deciding each next step can use [managed Conductor](managed-conductor.md), with that guide's limits.
Anything the pieces can't settle in writing is shaped with the person first.

## Write the plan

Keep the plan and its steps beside the work's record. One JSON file:

```json
{"version": 1, "title": "Three export fixes", "base": "concert/exports", "end": "2027-01-09T07:00:00+00:00",
 "final_checks": ["python3 tools/run_tests.py"],
 "pieces": [{"id": "dates", "title": "Dates export in local time", "step": "dates.md",
   "allow": ["src/export.py", "tests/test_export.py"], "context": ["docs/export.md"],
   "checks": ["python3 tests/test_export.py"], "after": [], "tries": 2, "minutes": 30,
   "builders": [{"provider": "codex", "model": "VERIFIED_MODEL", "effort": "medium"},
                {"provider": "claude", "model": "sonnet", "effort": "medium"}],
   "reviewers": [{"provider": "claude", "model": "opus", "effort": "high"},
                 {"provider": "codex", "model": "VERIFIED_MODEL", "effort": "high"}]}]}
```

- **A piece** is one change a reviewer can judge in one sitting. `after` names only pieces it really needs: a
  needless one makes everything behind it wait. Two pieces that edit the same file go one after the other.
- **Its step** is the whole brief ([model jobs](model-jobs.md)) and has a heading `## Right looks like`: two to
  five examples the person has agreed, each one something a reviewer can see is so or not. This is where the
  person's judgment goes, since nobody can ask them later.
- **Checks** are commands that fail before the change and pass after it, seen to fail once by you, plus those
  that must keep passing. Prefer the ones near the change; the long ones go in `final_checks`.
- **Builders and reviewers**: first and second choice by [the staffing rules](guidance/model-choice.md). Each
  builder needs a reviewer from another company. With two companies, list both on both sides, so either can
  build and the other review; a third is what keeps work moving when one is out. For Gemini, the step carries
  `Gemini data: public`, or `Gemini data: approved` once the person has said yes for this material; for a
  Fable worker that may cost money, `Fable usage credits: approved`, on their yes.
- **Room**: read `../scripts/capacity.py` while planning. Count a build and a review for each piece, more for
  retries, and say if the window looks too small. What a job will use can't be known beforehand; say that too.
- **What it may decide alone**: a question a step doesn't answer parks that piece, and the pieces behind it, for
  the person. Settle the likely ones now, in the step.

## Get the go

Show the pieces with their examples, who does what and the second choices, when it ends, what it will not do,
and what happens when a piece is parked. It never pushes, merges, installs, releases, deletes someone's work or
uses a free usage reset: its commits stay on its own branch, `kerd-run/<id>`, and joining them is a later yes.
The first run on a project is a short one. Then:

```sh
python3 /path/to/conductor/scripts/plan_run.py --project /path/to/project start /path/to/plan.json
python3 /path/to/conductor/scripts/board.py --project /path/to/project --window
```

`start` checks the whole plan first and lists every problem. The run doesn't need this chat, this window or
this session; it does need the computer on and awake, with each provider signed in. Tell the person both.

## While it runs

- The live view shows each job, who has it and why, what waits for what and since when, who is free, and parked
  questions. The person can open a finished worker there, talk to it, and send Conductor a note.
- `status`, `stop` (after the present job), `stop RUN --now`, `resume RUN` after a stop, a crash or a restart.
- Leave its branch and folder alone, and start no other job in the files it edits.
- Look when you are asked, when it ends, or at a check you named; don't watch it in a loop.

## When it ends

1. `plan_run.py report RUN`, then `jobs.py notes --unread --mark-read`: act on each note, and record it as the
   person's words where it settles something.
2. Look at the branch yourself: each commit against its step's examples, and the final checks. “Done” in the
   report means built, checked and reviewed by another company's model, not that you have seen it.
3. Report in the usual shape: finished, parked with each question word for word, not started and why, then who
   built and reviewed what, and any switch or sleep. Joining the branch is the person's yes.
4. Note in the record what each choice of model gave: accepted first time, tries, minutes. That is what corrects
   the starting choices.
