# In: the chief of staff signal

Open this when the script says `OPEN: references/in-chief-of-staff.md`. It covers what an arrival shows; the queue itself is Conductor's and Out's.

## Carry the chief of staff signal

The script's `Chief of staff` fact is this sitting's signal. Carry it; Conductor and Out read it from there and look nothing up again. It means the same as `chief_of_staff` in `prepare` or `pickup` output.

- `none`: this machine has no chief of staff. No role, no warning, no mention.
- `on`: Conductor keeps the project's `### Queue` table and its `### Asks` table of open decisions this sitting, and Out tidies them. `off (<why>)`: neither does. The why is for the session, not the screen.
- `relay`, given only when on, is the project's `chief_of_staff_relay` rule. `decisions`: an answer the chief of staff passes on counts for a decision, never for a push, release, install or live change. `none`, also the reading when unset: the person answers in this window.
- `unknown: <reason>`: treat it as off for this sitting, and say in one `warnings` line that it is not known.

Then do each of these that the fact names:

- **“this is the chief of staff's own project”:** put `"role": "chief of staff"` in the summary JSON; the renderer shows a ROLE cell. Nothing else changes, and the arrival never resumes the chief of staff's checks or scans. Leave `role` out everywhere else, and when the signal is off.
- **“config error”:** the config could not be used, so the chief of staff is off for every project. Put one line in `warnings` naming which problem it is (unreadable, invalid JSON, or the bad key), never more than one.
- **“relay warning”:** the value in `kivna/vault.json` is neither `decisions` nor `none`, so it reads as `none`; put one line in `warnings` saying so.
- **“two queue lists”:** the project also keeps `docs/work/queue.md` by hand. Put one line in `warnings` saying the project keeps two lists and should choose one. Choosing, and any move, is that project's own decision on its own yes, never Kerd's. In knows only that the file exists; it never reads its contents.
- **“whether docs/work/queue.md exists is unknown”:** put one line in `warnings` saying that whether there is a second list is not known.

A hand pickup (Switch In done by hand) or an arrival from records the caller supplied runs no helper, so it has no signal: the chief of staff is off for that sitting, and nothing is said about it. The next arrival the script runs restores it.
