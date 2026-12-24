# Agree a plan that runs without the person

For work the person wants done while they are away. `../scripts/plan_run.py` carries out a written plan with
Claude, Codex and Gemini workers: it picks who does each piece from what the job needs and who has room, has
another company review every piece, sleeps until a reset when nobody can work, and starts no work it can't
finish by the agreed time.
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

- **The fields** above are all required; `after` and `context` may be `[]`. `end` has a UTC offset. `step` is
  relative to the plan file; `allow` and `context` to the project, and a context file must be in the `base`
  commit. Use models that have already done a job on this computer. `practice_limits`, such as
  `{"codex": {"jobs": 2, "minutes": 60}}`, pretends a company has little room, for a rehearsal.
- **A piece** is one change a reviewer can judge in one sitting; a patch over 200 KB is parked unreviewed.
  `after` names only pieces it really needs: a needless one makes everything behind it wait. Two pieces that
  edit the same file need it, or are one piece: their order in the list isn't enough.
- **Its step** is the whole brief ([model jobs](model-jobs.md)) and has a heading `## Right looks like`: two to
  five examples the person has agreed, each one something a reviewer can see is so or not. This is where the
  person's judgment goes, since nobody can ask them later. Ask for a closed list of changes:
  “check the rest and correct it” gives each reviewer something new to find until the tries run out.
- **Checks** are commands that fail before the change and pass after it, seen to fail once by you, plus those
  that must keep passing. Prefer the ones near the change; the long ones go in `final_checks`. They run with
  the person's own access, outside any worker's limits, three times or more, up to 15 minutes each: they must
  be safe to repeat, delete nothing of the person's, send nothing out, and leave no files behind.
- **Builders and reviewers**: first and second choice by [the staffing rules](guidance/model-choice.md). Each
  builder needs a reviewer from another company. With two companies, list both on both sides, so either can
  build and the other review; a third is what keeps work moving when one is out. Listing Gemini, even as a
  second choice, needs a line of its own in the step: `Gemini data: public` when everything it could see there
  is public (step, project files, patch, check output), or `Gemini data: approved` once the person has said yes
  for this material. Any Fable worker needs `Fable usage credits: approved`, on their yes to that cost. The
  program checks that the line is there, not that it is true. List no other worker that costs extra without a
  yes, and no partner or native agent.
- **How it picks**: the first builder in the list with room (`use first` and `yes` count alike), then `small
  only` for pieces of 30 minutes or less, then `save` before it would sleep. A build may start when its reviewer
  is free or has a known reset in time. It gives no build to a company below a fifth of its week when that
  company is the only one able to review it; it doesn't know which company your own session needs, so leave that
  one out as a builder when it is short.
- **Room**: read `../scripts/capacity.py` while planning. Count a build and a review for each piece, more for
  retries, and say if the window looks too small. What a job will use can't be known beforehand; say that too.
- **What it may decide alone**: a question a step doesn't answer parks that piece, and the pieces behind it, for
  the person. Settle the likely ones now, in the step.

## Get the go

The go covers exactly the plan shown: the pieces with their examples, the files each may change (deleting
one included, so say so where a piece should), the checks, who does what and the second choices, when it ends,
what it will not do, and what happens when a piece is parked. `end` is when no worker may still be running;
collecting, checks and the report can take it some minutes past. It never pushes, merges, installs, releases, deletes someone's work or
uses a free usage reset: its commits stay on its own branch, `kerd-run/<id>`, and joining them is a later yes.
The first run on a project is a short one. Then:

```sh
python3 /path/to/conductor/scripts/plan_run.py --project /path/to/project start /path/to/plan.json
python3 /path/to/conductor/scripts/board.py --project /path/to/project --window
```

`start` checks the whole plan first and lists every problem. Then look once with `status RUN` that it is under
way: a wrong model name or a provider that isn't signed in shows only when its job starts. The run doesn't need this chat, this window or
this session; it does need the computer on and awake, with each provider signed in. Tell the person both.

## While it runs

- The live view (a new tmux window; outside tmux it prints the command to run) shows the run: what waits for
  what and since when, who is free, parked questions. Below are the jobs, where “done” means one worker's job, not
  the piece. The person can open a finished worker there, talk to it, and send you a note. A note changes nothing
  in the run: a parked piece stays parked until a new plan carries the answer.
- With the same `plan_run.py --project P` in front: `status RUN`; `stop RUN` (after the present job) or `stop RUN
  --now`; `resume RUN` after a crash or a restart, or after the person's own stop when they say so. It has
  stopped when `status` says stopped, not when you asked.
- Leave its branch and folder alone, and start no other job in the files it edits.
- Look when you are asked, when it ends, or at a check you named; don't watch it in a loop.

## When it ends

1. `plan_run.py --project P report RUN`, then `jobs.py --project P notes --unread --mark-read`, which covers all
   jobs of the project, not only this run's: act on each note, and record it as the person's words where it
   settles something. It gives no leave to push, release or delete.
2. Look at the branch yourself: each commit against its step's examples, and the final checks. “Done” in the
   report means built, checked and reviewed by another company's model, not that you have seen it. Read what a
   reviewer listed beside a pass. “Finished” means the run ended: final checks can have failed, and a piece can
   be left unfinished.
3. Report in the usual shape: done, parked with each question word for word, unfinished, not started and why, the
   final checks, then who
   built and reviewed what, and any switch or sleep. Joining the branch is the person's yes.
4. Note in the record what each choice of model gave: accepted first time, tries, minutes. That is what corrects
   the starting choices.
