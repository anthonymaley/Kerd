# In: when the arrival can't be ordinary

Open this for `STATUS: partial`, a named handoff that is missing or different, an arrival a schedule or automatic run started, or when the script can't run. Where it differs from [In](in.md), this guide wins; [in-roll.md](in-roll.md) wins over both, so a recorded or unknown Roll run, or a waiting or unreadable saved chat, holds every sync named here.

- [The status is partial](#the-status-is-partial)
- [A named handoff is missing or different](#a-named-handoff-is-missing-or-different)
- [An arrival nobody asked for](#an-arrival-nobody-asked-for)
- [Restore by hand](#restore-by-hand)

## The status is partial

The script lists every reason under `STATUS`. It still printed what it could; a source marked `LOCAL copy, not verified` is a saved claim from this computer, not a checked one, and one marked `LEFT OUT` was not read. Each reason is a line in ATTENTION, in plain words. Finish the arrival with what is there.

`restored` stays `yes` when position, authority and open work were still recovered. It is `partial`, with the gap in `restore_note`, when a reason hides any of those. The screen then says SWITCH IN INCOMPLETE. Never set `first_arrival` on a partial arrival.

**Unsaved changes.** Nothing is stashed, reset or merged over them, and you don't do that either. Say what is unsaved, and from `Sync` whether anything had already moved. Run the script again with `--preserve <exact path>` only for a path the project's own records already say is kept out of Git on purpose; anything else still stops the sync. When the incoming revision carries a preserved path, the sync stops untouched: that collision is a real decision for the person. A record Git doesn't hold is left out the same way.

**The sync failed.** Show the failure. Never call this computer's copy current with GitHub, and don't get past it with a stash, a forced reset or a guessed conflict resolution. An arrival that can only be local goes ahead as local, and says so. `Sync` starting `incomplete` means the project was updated or already current, as it says, but something else was not: the notes, or a newer saved place with a problem. `Notes sync` gives the notes' own result. Say both.

**The notes were left out or not confirmed.** The private notes have unsaved changes, or don't contain the commit the last sitting saved. Nothing from them is shown, so don't open them another way: an unconfirmed sketchbook may be old or half written. Name the gap. When only the saved commit is missing here, running the script with `--sync` under the usual Git agreement can fetch it. When `Sync` says a Roll run or saved chat holds it, ignore a hint in the reason to pick up with `--sync`; the held reason comes first.

**A record or source was not read.** Name it. A source outside the scope, not saved in Git, or reached through a link stays unread; don't open it another way.

**The saved arguments were set aside.** One was unknown, repeated, contradictory or badly written, so the script used none of them. Say so. Read each file or section they plainly name with `handoff.py --project /abs/project prepare --record <the record>` and one `--file` or `--section`, never `--sync`. Pass on the full `--notes-commit` the record gives and every `--preserve` and `--scope` this arrival was run with, so the same checks apply; without a `--scope` of your own, use the one they name, never one wider than the folder this arrival is for. When `--project` is a folder inside a larger repository, always add `--scope <that folder>`: `prepare` doesn't work it out. What it refuses is a gap. A notes commit that is missing, contradictory or not a full ID leaves the notes out.

**The record is for another branch or revision.** Say which. For a handoff the person named, that is a mismatch: use the next section.

**The project changed while it was being read.** Someone is working in it. Run the script once more; if it says so again, say so and stop there.

**This folder isn't tracked by Git yet.** Give the `STATUS` sentence as printed. Only when the person started this arrival and named no handoff, show no arrival screen and ask “Set up Git in <project>?”, Yes = Kerd runs `git -C <project> init`, and nothing leaves this computer · No = nothing changes, and Kerd can't save your place here. Run `git -C <project> init` only on that yes, then arrive again. Otherwise don't offer it: a named handoff stops as below, and an automatic arrival asks nothing.

**This folder isn't a readable Git repository.** Say so. Branch, sync, Roll and pairings are not known, not absent.

## A named handoff is missing or different

Stop. This is not a fresh start, so show no ordinary arrival, no recommendation and no readiness check.

1. Say which part doesn't match: the repo, the branch, the revision or the record. A record that isn't here may be in a newer revision: nothing was fetched, and fetching it is the person's choice.
2. Don't fall back to the project's usual start point or its checklist. A machine that answers, or can build, doesn't prove the handoff was restored.
3. With only a trial's name and no record to be found, ask where the record is; don't work out the task from the name.
4. End on that one question.

For a To handoff, the destination only reads until the source's release is proved: see [To and Roll](to-roll.md#to-one-device-releases-the-other-continues).

## An arrival nobody asked for

The question belongs to an arrival the person started. An arrival a scheduled or automatic run starts asks nothing new: set `"automatic": true` in the summary, which leaves every arrival question off the screen, the first-arrival one included, and no picker follows. After the unchanged screen, in the caller's own lines, end on a named wait line followed by the full bubble of any question still open, with no picker. `"automatic": true` appears only when a scheduled or automatic run, not the person, started the arrival; leave it out of every arrival the person started.

## Restore by hand

Use this when the script can't run (no Python, a refused command is **not** this case: see [Switch](../SKILL.md)), or when the caller already gave you complete, current records and a checked Git identity. With supplied records, use them as they are; keep their file and section labels, and don't find and read them again. Say on the screen that the arrival was done by hand.

1. **Roll first**, before any fetch or proposal: `python3 "$SKILL_DIR/scripts/roll_status.py" --project /abs/project`, read whole. Exit 0 with only “No Roll run recorded for this worktree.” means no run. Exit 0 with anything else is a recorded run or a waiting chat roll, and any other exit is unknown, never no run, as it is when the script can't run at all: open [in-roll.md](in-roll.md).
2. **Sync only when agreed, and never with a recorded or unknown run:** then no step below syncs either. A waiting or unreadable saved chat stops it too; repeat step 1 right before syncing. Look at local changes, staged work and the remote's address first. Fast-forward only when it is safe; otherwise stay local and say so.
3. **Read the saved set.** The start point (by convention `CONTEXT.md`) names it. Pass its saved `read_args` to `handoff.py --project /abs/project prepare`, less any `--sync` or `--project` saved in them and any saved `--preserve` path confirmed absent on this computer, each remaining path named once, adding `--notes-commit <full sha>` when it records one, the `--preserve` and `--scope` the caller gave (never a wider scope), `--scope <that folder>` when `--project` is a folder inside a larger repository, and `--sync` only when step 2 allowed it. A `notes:<path>` entry is read from the notes root (`work_notes` in `kivna/vault.json`), never skipped because it lives outside the repo; `prepare` will refuse unsaved notes, or a vault missing the recorded commit. If the helper can't run at all, read each named file and complete section yourself, but only files Git tracks (`git ls-files --error-unmatch -- <path>`) inside the project and its scope, never through a link. The notes can't be checked then: don't read them; name each `notes:` entry as not restored.
4. **Then the rest of the active work:** the whole active list with its child sections (`TODO.md`'s `## Now`), the newest session log, and each work record the start point or list calls current, its position first. Also cover the current decisions, constraints and risks that govern them, failures and running jobs. Never sweep every work record or the archive.
5. **The project's name** is the first heading of its `README.md`; with none, the first heading of a `notes.md` at its root in any case; else the folder's name. When that is a placeholder (`project`, `app`, `work`), use “Your project”. Never take it from another `.md` file.
6. **First arrival** only when successful looks show no `CONTEXT.md`, no `TODO.md`, no `kivna/sessions/` and no work record. A place you couldn't look in is not empty: `restored: "partial"`. Git's last commit must hold none either: one deleted here is saved work, not a fresh start.
7. **Weekly review:** no line with fewer than 3 dated logs in `kivna/sessions/`, or less than 7 days since the first Kerd record (the oldest log, or the first commit of `CONTEXT.md` when older). Otherwise look at the newest dated name in `notes:weekly-review/` when `work_notes` is set, else `docs/work/weekly-review/`. None, or 7 days old or more, gives one line: “Kerd's look back at recent sessions (weekly review): last one N days ago”, or “never run”. It leads only when no session log is dated on or after its latest due day, counted every 7 days from the newest review, or from the oldest log when there is none. A look that failed is unknown, so no line. A review is unknown too when step 3 couldn't confirm the notes, or the record names notes and no setting finds them.
8. **Team:** when `git -C /abs/project rev-parse --path-format=absolute --git-path kerd-agent/partners` names a folder that exists, open [in-team.md](in-team.md). With none, there is no team and no setup question.
9. **Chief of staff:** off for this sitting, and nothing is said about it.
10. **Oversized records:** any source past the size Out allows gets the ATTENTION line; archive nothing.

Then carry on at [Weigh the open work](in.md#weigh-the-open-work).
