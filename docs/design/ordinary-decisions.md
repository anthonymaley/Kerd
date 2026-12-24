# Ordinary decisions stop holding projects up

**Decision:** Should Kerd take ordinary decisions itself and list them for you, instead of stopping to ask?
**Recommendation:** Yes: Kerd takes the recommended answer on ordinary choices and lists them; questions only you can answer still wait, without blocking other work.  ·  **Cost:** $0  ·  **Time:** about one sitting to build
**Owner:** Kerd  ·  **Status:** approved 14:42 (option A); **count corrected after approval, see below**  ·  **Updated:** 2026-12-23 14:56

> **Corrected 2026-12-23 14:56, after you approved this; picture updated 17:28.** I first counted 38 of the long waits as ordinary choices. Held to the conditions below, which have not changed, about 13 were (44 hours). The other 25 started new work, picked what to do first, or changed how a product behaves, and would still be asked. The gain from no longer blocking messages is unchanged.

## In short

- In 24 days your sessions asked you 863 times. 146 of those questions waited over an hour; about 13 of the 146 were ordinary choices, and you took the recommended answer on all 13.
- You would be stopped less often, and messages between sessions would stop getting stuck behind an open question. Most long waits would remain: they are pushes, installs, live changes and facts only you have.
- We lose your say before an ordinary choice is made. You see it afterwards and can reverse it.

![Today every question stops the session; proposed, ordinary choices are taken and listed, and only yours wait](ordinary-decisions.png)

## Options

| Option | What it is | Cost | Gain | What we lose |
|---|---|---|---|---|
| **A (recommended)** | Take ordinary choices and list them; ask your questions as text while other work is running or due | $0, about a sitting | About 13 long waits in 24 days, and work no longer stuck behind a question | You see ordinary choices after they are made |
| B | Only the second half: still ask everything, but never block other work | $0, less than a sitting | Messages and results get through | Ordinary choices still wait for you |
| C | Turn on Claude Code's own timeout: a question closes after 60 seconds, 5 or 10 minutes | $0, one setting | Every session frees itself | It covers pushes and installs too, and tells Claude to use its own judgement |
| D | Let your chief of staff answer ordinary questions | $0, more than a sitting | One place to answer | It cannot reach a session with a question open; you turned this off in four projects |
| Do nothing | Every choice opens a question and stops the session | $0 | — | About 13 ordinary waits over an hour every 24 days |

## What happens on yes

1. Kerd's guides change on a separate branch: what counts as ordinary, the "Decided for you" list, and when a question must be text only.
2. I change one line in your global instructions (`~/.claude/CLAUDE.md`, "Asking me"), which today asks for a picker on every choice and would override the new rule. You see the exact line before it changes.
3. Codex reviews it, and test sittings check three things: an ordinary choice is taken and listed, a push still waits, and a message gets through while a question is open.
4. It comes back to you before any merge or release.

## Needs his hands

- Nothing until the release question.

## Detail

### What counts as ordinary

All of these must be true. If one is in doubt, Kerd asks.

- It is inside work you already agreed.
- It can be undone from inside the project, and it costs nothing.
- Nothing leaves the project: no push, merge, release, install, live change, deletion or message to anyone.
- It does not settle what a product looks like or does, or go against something you decided.
- It does not need a fact only you know.
- There is one clear recommendation, with a reason.

Guard and permission prompts are never ordinary.

### How you see and reverse them

- Each one is a line under **Decided for you** in the next report: what was chosen, why, and what to say to reverse it.
- Any you have not seen appear once at the next Switch In, then move to the session log.
- Kerd already does this inside an approved build, for gaps nobody foresaw. This extends it to everyday work.

### When a question is text only

While a job is running, a reply from another session is expected, or approved work has a deadline, the question is written out as usual but no picker opens. The turn ends, so messages can still wake the session. With nothing running or due, you get the picker as now.

Before asking you anything, the session first starts all the other work you already approved.

### What the 146 long waits were

| Kind | Waits over an hour | Hours waited | Took the first option |
|---|---|---|---|
| Push, merge, install, live change, send, spend, delete | 61 | 291 | 53 of 59 |
| Ordinary choice (recounted) | 13 | 44 | 13 of 13 |
| New work, priorities or product behaviour, first counted as ordinary | 25 | 103 | 23 of 25 |
| Something only you know or can do | 18 | 174 | 12 of 16 |
| Switch In's "start a session?" | 12 | 48 | 9 of 10 |
| Saving or backing up a project's own records | 12 | 84 | 11 of 12 |
| Design direction | 5 | 28 | 4 of 4 |

- In 57 of the 146, a message or a finished job arrived and sat unread behind the open question.
- The two of those 38 where you did not take the first option are both in the 25 that stay yours.
- The first-option column leaves out answers the script could not read.

### The cases that started this

- **Confirmed:** on 30 November, 3of3 asked whether to write a document at 17:02. The go-ahead for a run you had just approved arrived four seconds earlier and was not seen until 19:32. The run had to start by 18:10, so its free requests expired.
- **Partly right:** the night of 29 November was reported as three projects stuck on ordinary decisions. Alapah's was. 3of3 was asking whether two TVs were free for an install, and Apple Music was asking to push. Those would still wait for you.

### How sure this is

- Wait times come from your own session logs, 29 November to 23 December, 13 projects. They include nights and time you were away, so they are not hours of lost work.
- I sorted the 146 by reading each question. Nobody has checked the sorting, and some are judgement calls.
- Logs before 28 November are gone, so I cannot show whether the picker rule in 0.207.0 made this worse.
- A text-only question does let messages through. Seen on 23 December in the session that built this: a job that finished behind an open picker waited 52 minutes; with a text-only question open, three arrivals were each picked up at once. It is one session, and does not show that every session will follow the rule.

### How we will know it worked

Run the same count two weeks after release. Aim: under 3 ordinary choices waiting over an hour, no approved run missing its window behind a question, and a count of how many choices you reversed.

### Why not Claude Code's timeout (option C)

Your setting is "never" today. The timeout makes no difference between a push and a wording choice, its clock stops while the window is focused, and it does not run in background sessions or with Remote Control. It could be added later as a backstop, with a rule that a closed question is never a yes.

### Not included

Saving a project's own records to GitHub made up 12 long waits. A standing yes for that would be a separate decision, since pushes are yours today.
