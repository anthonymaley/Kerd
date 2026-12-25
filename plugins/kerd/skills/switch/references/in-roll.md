# In: a recorded Roll run, or a waiting chat roll

Open this when the script says `OPEN: references/in-roll.md`. Where it differs from [In](in.md) or [in-blocked.md](in-blocked.md), this guide wins: a recorded or unknown run holds every later sync too, by hand included. Do the part that matches the `Roll` and `Chat roll` facts; both can apply.

## A run is recorded

Someone else's controller may own this checkout. What the record says is not a live check, and not permission to stop anything.

- **Keep restoring read-only.** Don't adopt the run, change its checkout, fetch, fast-forward, resume or start a worker, or build the same thing another way. Agent's identity, role and arrival steps may still go ahead; they never move ownership of the run.
- **Show it as a limit.** One ATTENTION line: what the run is building, its recorded state in plain words, and that it was not checked live.
- **Recommend looking at that run**: who owns it, and where it got to. This comes ahead of the weekly review and every other item, and what would have led becomes the picker's first other option. Never offer the same build, or work that would compete with the run in this checkout; other items stay in Open work with their status.
- **`Sync` was held** because of the run. Give that as the reason in ATTENTION. Ignore any hint beside it to pick up with `--sync`: running it again changes nothing until the run is settled.

What the recorded state means for the next step:

| State | What comes next |
| --- | --- |
| Recorded running, held | Find out whether its controller is alive and who owns it. Stopping work is not proof it finished. |
| Paused, continue | It resumes through its own managed Roll once ownership is settled, never as ordinary work from the task list. |
| Review | An independent assessment, after its saved place is reconciled. Not accepted, and not leave to build it again. |
| Blocked, uncertain, failed | A diagnosis before any retry. |
| Handed off, awaiting destination | The source let go. The work belongs to the destination; don't restart it here. |
| Complete | A reported result. Check its evidence before relying on it. |

**A finished run nobody retired** still holds the sync, so say how it is cleared. Nothing is retired during In. When the person picks it:

- a worker run in review or blocked, with no pending job: reconcile the result, then retire it as [Run the existing managed loop](to-roll.md#run-the-existing-managed-loop) says, with `roll_retire.py`;
- a run headed “Managed Conductor status”: inspect it and reconcile its evidence first, then, if it is complete or blocked with no pending job, retire its record as [Observe, stop, close](../../conductor/references/managed-conductor.md#observe-stop-close) says. The command is `roll_retire.py` with `--managed`; it is never run automatically, so say the sync stays held until that is done. A paused one continues through `conductor_roll.py`, never `roll.py`;
- a worker run that is running, uncertain or failed: [Recover an inspected failure](to-roll.md#recover-an-inspected-failure);
- a managed run that is running or uncertain: there is no recovery command. Inspect it as Observe, stop, close says, leave its record where it is, and say the sync stays held.

Never delete or move a run record by hand. Once it is reconciled and retired, it needs no warning.

To look again without changing anything:

```sh
python3 "$SKILL_DIR/scripts/roll_status.py" --project /abs/project
```

## The Roll state is unknown

Unknown is never no run. Everything under “A run is recorded” holds, except that you can't say what is being built: ATTENTION says that whether a managed build is running here is not known, with the script's reason, and the recommendation is to find out. Only a folder with no Git repository at all is different: a run is kept inside Git, so none can be recorded there. Say that instead, and weigh the work as usual.

## A chat roll is waiting

An earlier Conductor chat saved its place for a fresh session and no one has picked it up. Show it in ATTENTION. It can be picked up for 30 minutes after `created_at` in `roll/chat.json` (inside the Git folder; reading it changes nothing). Within that time, give the way to pick it up: `/kerd:switch roll in`. Once it is older, say it has expired and can no longer be picked up, and don't recommend picking it up; it no longer holds a sync, but still blocks the next chat roll and any managed or worker run until cleared (below). It is never acted on by ordinary In; only `/kerd:switch roll in` claims it. Don't claim, cancel or delete it, and don't offer its work as an ordinary item. When the marker couldn't be checked, ATTENTION says that whether a chat roll is waiting is not known.

In holds both the project and notes sync for the 30-minute pickup window or whenever the marker can't be checked or read. A marker or run that appears while In is syncing stops the sync there; `Sync` and `Notes sync` say what had already moved. Pickup requires the project to stay at the commit where the chat saved its place.

**Clearing an expired one**, only when the person asks and after a look at its `relaunch` and `next_action`: `/kerd:switch roll --cancel` sets it aside as a renamed file. If that says “too late”, `/kerd:switch roll in` refuses it for its age and sets it aside the same way. One stuck at `respawning`, or that can't be read, has no supported way to clear it: say so.
