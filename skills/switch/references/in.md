# In: useful context

Open another guide only where a line here or the script's `OPEN:` line says so.

## In

**A named handoff comes first.** When the person names a handoff, trial or record, check only the repo, branch and record they gave: run the script with `--record <its path>`, `CONTEXT.md` included, and first without `--sync`. Its `Sync` fact names the remote; compare that with any repository the handoff names. Missing or different: stop, open [in-blocked.md](in-blocked.md) and propose no other work. Once found, its authority is the limit; project notes don't widen it. A To handoff with an exact revision follows [To and Roll](to-roll.md).

```sh
python3 "$SKILL_DIR/scripts/handoff.py" --project /abs/project arrive --sync
```

`--sync` only fetches and fast-forwards; use it when the person or the project's Git agreement covers it, not offline. The script uses the `--preserve` and `--scope` the record saved. If it can't run, or the caller gave you complete records, open `in-blocked.md`.

1. **Read every part.** When one ends with a command, run exactly that; it never syncs again. `REFUSED` means start again with the arrival command you first used. Records are printed once: don't reopen them.
2. **Open what `OPEN:` names** before weighing anything.
3. **Use the facts as printed**: the script settles the name, review dates, staleness and first arrival. `unknown: <reason>` goes in ATTENTION as not known, never as none. Unless `Sync` starts with synced (and `Notes sync`, when shown), never call this current with GitHub: ATTENTION says it is this computer's copy, and why. So does a remote the records don't expect, or an expected one not set up. Otherwise “no Git remote set up” is no warning.
4. **Get what governs the work** when the printed sources don't hold it: the active list the start point names, current decisions, limits and risks, failures and running jobs, and each work record called current: its position, then its agreement (a `notes:` one with `handoff.py --project … prepare --record notes:<path>`, plus the facts' `--notes-commit`, `--preserve` and `--scope`). For a missing fact, read that one entry through the archive index. Never sweep the archive or every work record; name a gap you can't close.
5. **Don't re-audit.** Records are dated claims. Say when a saved next step is done or contradicted (an old revision ID alone isn't), and settle any contradiction in the start point against current evidence before work continues. On a concert, a branch other than its sketchbook's is a contradiction for ATTENTION, not a place to continue.

Keep limits, parked choices and what isn't approved in mind, as worded: the short screen doesn't settle the rest. `Chief of staff` is this sitting's signal for Conductor and Out: carry it unmentioned unless its guide says otherwise. With `relay: decisions`, an answer it passes on settles a decision, never a push, release, install or live change.

## Weigh the open work

Candidates: every item on the active list and its child sections, the saved next step (a candidate, not the answer) and the choices saved beside it. Which moves the product or the person's work, and why first? What the person says now leads, then recorded priority, dependency and authority. Proving the project's own mechanics doesn't lead unless it blocks product work or the person asks.

**Watching is not work that can move.** An item that only waits, to be seen in real use or for the person to decide, stays in Open work and is never recommended; a grounded route to settle a saved choice, or a task the person does themselves, can be. When only the person's own can move, recommend their first plainly. When none can, say “nothing on the list can move yet; it holds things to watch and your decisions”, then weigh the saved step; only when it can't move either, or is missing, read the Backlog section (nothing more); a row the records defer, park or hold is not eligible. Still none: `null`, never an invented item. With nothing else to choose between them, the first that can move leads. Say “can move”, never “can be built”.

**Weekly review.** Unless it is none or unknown, its line goes in Open work once, as printed, and always in the picker; picked, Conductor runs it. When `Weekly review leads` is yes it is the recommendation, ahead of everything, and what would have led is the picker's first other option. Otherwise it is never recommended.

**Open work** lists what can move and what is waiting; a question still waiting on the person from an earlier sitting is one of them, in standalone words with what Yes and No do. A question still waiting on the person is never omitted from the screen and always has a picker option, ahead of the other open items, labelled “Answer: <its question>”. Picked, its full bubble comes next turn; the answer is recorded as a fact, not a work choice.

A `You: retire …` line under `Pairings` goes in Open work once, never recommended. Files `Oversized sources` gives a size for get one ATTENTION line: the next Switch Out archives them, not In. One it lists as not read is a gap.

## Welcome back: the screen summary

Copy the keys from here, not the script; `null` or `[]` for nothing.

```json
{"project": "Kerd", "phase": "acceptance",
 "where": "Released. Five steps to launch.",
 "open_work": ["Sign off the rating change.", "You: keep or lift the launch hold."],
 "recommendation": {"text": "Sign off the rating change.", "why": "Later steps wait on it."},
 "last_session": "Released the diagram fix.",
 "team": [{"provider": "codex", "role": "expert review"}],
 "question": {"text": "Start a Conductor session?", "proposed": null},
 "documents": [["Open work", "TODO.md"]],
 "warnings": ["Version not rechecked."],
 "insight": "Its record is missing.",
 "base": ".", "restored": "yes", "restore_note": null, "first_arrival": false}
```

Plain product English for someone who hasn't opened the records: no file names, internal labels, steps or pass criteria, unless needed to avoid a mistake.

- `phase`: the recommended item's stage, else the `Phase` fact.
- `where`: one or two sentences: what the product does now and what its next milestone still needs, not agent activity.
- `last_session`: what changed for the person, from the newest log's last sitting, not a subheading of it.
- `decided`: the lines under `CONTEXT.md`'s `## Decided for you`, as a list; no section, no key. Already taken, not questions; one the person reverses is their decision.
- `open_work`: in recommended order, with what is settled and still open. “You:” marks what the person at the keyboard owns, never their name; name another owner only when the records do.
- `recommendation`: one item; its `why` is one or two sentences a person can check. It is not agreement.
- `team`: `[]` when `Pairings` is none or only a retire line, `null` when unknown, else from [in-team.md](in-team.md).
- `documents`: real pages, open work first, as its HTML status page where one exists.
- `warnings` (ATTENTION): what limits the recommendation or restoring, and risks the records mark urgent or imminent and nothing has resolved, dated as saved; no other risk, and nothing merely owed.
- `insight`: optional, sourced, never a hidden question.
- `first_arrival`: `true` only when that fact is yes, with `restored: "yes"`, even beside a `Note:`, which goes in `note` as printed; it asks “What do you want to work on?”, with no picker. Unknown: `restored: "partial"`, the reason in `restore_note`.

```sh
printf '%s' "$summary" | python3 "$SKILL_DIR/scripts/where_we_are.py" --summary - --markdown
```

Pipe it, never through a temporary file. For an ordinary arrival the person started, the complete stdout is the final message, unchanged (to fix it, render again). The screen is reply text: paste the rendered output into the message itself, before the picker in the same message; output left in a tool result has not been shown, since the host folds it away. If the renderer fails, say so and give the facts and question as plain text.

The screen ends on the single question, as a bold speech-bubble blockquote, which the renderer places. Ordinary In always supplies this question. When a schedule or automatic run started this, not the person, open `in-blocked.md` before rendering: it asks nothing and has no picker.

On an ordinary arrival, where the host offers a native picker and nothing is running, awaited or due, follow the rendered output with up to four options: **“Yes — <the recommended work>”**, naming the work it opens; any “Answer: <question>” option for a question still waiting (above), then up to two other open items from this arrival's weighing, as room allows, each named by the work it opens with a one-line why; and **“Something else”**, which opens Conductor to ask what. The picker's four places go in this order: the recommendation, up to two waiting questions, the weekly review line when shown, then the rest. A third or later waiting question stays on screen in Open work, is answered by typing, and leads the next arrival's picker. Picking any work opens Conductor at Shape for that work and approves none of its operations; each option says so. A plain yes still means the recommendation. Even so, the saved choices stay candidates, and the recommendation stays one item. The picker never replaces or precedes the bubble, and never stands in for the screen: a picker with no screen in the reply above it is a skipped arrival. No picker: nothing follows the bubble.

## Enter Conductor from the answer

- **Chooses work** (“yes”, a picked item, new work): invoke `/kerd:conductor` at Shape for it, approving no operation.
- **Chooses and authorizes** (“design the alert, no deployment”): invoke it at the work's real stage with that approval and its limits: “Start the approved alert design from the restored record. Design only; no deployment. Don't repeat pickup.”
- **Asked to restore and carry on** in one request: that is the answer; show the screen, then invoke it for that work.
- **Asks for guidance** (“Something else”, “not sure”): invoke it to set a direction.
- **Defers or says no**: start nothing. **Reports a fact**: record it within existing authority and say what it changes.
- **Refuses Conductor for named work** (“no, just fix the typo”): ordinary work, with only the approval they stated. They must say no to it; naming work alone chooses it.

Pass on the project, open work, chosen work and its record, authority, unresolved questions and contradictions, chief of staff signal and the whole `Person's preference (<date>): …` line, quoted, a “none; they took back” one included. Carry only the exclusions the person stated. Never add your own (“edit X only”, “nothing committed”): Kerd's own records and the closing save are part of every sitting. Name no Kerd guide for it to read: Conductor opens its own start guide first, and any other only when its stage comes. Don't ask again or swap in other work. If the skill can't be invoked, read Conductor's SKILL.md and its start guide, nothing more, and disclose the fallback.

`restored` is `yes` when position, authority and open work were recovered, even with unsaved files, a pending approval or a missing log; `partial` or `no` only for a real gap in them, named in `restore_note`; a start point that couldn't be read is always one. Never turn a reconstructed claim into verified evidence to make the banner complete.
