# In: restore the existing team

Open this when the script says `OPEN: references/in-team.md`: a pairing is live or unresolved, this session holds a role, a role is waiting to be handed over, or the pairings couldn't be read. It restores who works with whom. It starts no work, wakes no one to check they are there, and asks no setup question.

**When `Pairings` starts `unknown:`, stop here.** The store couldn't be read, so look for no identities and send no notice. Set `team` to `null` and give the reason in ATTENTION.

## 1. Settle this session's own role

Do this before any notice goes out. The script leaves session IDs out on purpose, so get what this step needs here:

- **The bindings:** `git -C /abs/project rev-parse --path-format=absolute --git-path kerd-agent/partners` names the private folder. Read `<alias>.json` there for each alias in the `Pairings` fact, a stale one with a role waiting included, and nothing else in it: no request archives, no transcripts. `id` is the session it is bound to, and the `--expected-session` value later. `handoff` or `recovery` in the file means a role is waiting, with its retired IDs.
- **This session:** the host's own ID is `CLAUDE_CODE_SESSION_ID` or `CODEX_THREAD_ID`. Confirm it with `agent.py --project /abs/project identity --provider claude` (or `codex`), Agent's script in `../../agent/scripts/`.

When the ID matches a binding, or a file carries `handoff` or `recovery`, read [the succession guide](../../agent/references/session-succession.md) and follow its In part:

- same ID: the role stays;
- an authorized successor adopts it through the prepared handoff, the restart receipt, or the person's explicit choice;
- a retired session reports that the role moved and never takes it back.

Only this private routing update is allowed. If it is refused, routing stays as it was: say the actual refusal in ATTENTION. The restored memory is still complete.

Use only bindings for this project. A malformed or conflicting one is unresolved, never a guess at a peer: say so in ATTENTION when it affects the recommendation, and leave the choice for when a contribution is wanted. A missing role stays undefined. The bindings belong to this Git worktree; Git doesn't carry them to another.

## 2. Greet the partners

Then run Agent's bounded [arrival notice](../../agent/references/session-succession.md#arrival-notice-and-team-display) once, for the partners the restored context names, or with no `--peer` for the helper's unambiguous default. Never pick one by title or by how recent it is.

It skips stale bindings (no reply in 14 days, or a contribution request sent since its last reply and unconfirmed for over a day), even when they are passed explicitly, so no notice goes to a stale partner, and returns them in a top-level `stale` list. A failed or unconfirmed notice is not a blocker, says nothing about who is available, and does not make the arrival incomplete.

## 3. Fill the screen

- **`team`** is the array the notice returned. It shows as `Claude (role) + Codex (role)`: provider and role only. You may shorten a role faithfully; don't invent one, or build the team from project history. IDs and notice status stay off the screen. Use `null` when the pairings couldn't be read.
- **Stale pairings** are one line in Open work, owned by the person: “You: retire N stale pairings (<aliases or count>), set aside, recoverable”. Once the notice has run, its `stale` list replaces the script's line, so a role just adopted isn't offered. The arrival's `stale` list never fills `team`. It is one line for all of them, never repeated and never the recommendation. Retirement runs through Agent (`retire --alias`) only on the person's yes, and moves a binding aside; it never deletes one.
- **A waiting Codex request:** when a team row carries `attention` (Kerd requests waiting undelivered in that partner's queue over ten minutes), put that line in `warnings` as it reads. When its “since” date is before today, Open work also carries “You: look at the Codex <role> window (N Kerd requests waiting, the oldest since <date>); say which still matter before it takes them”. Only the person can reach that window: typing in it can wake a stalled session, and a closed one needs reopening. The queue shows requests waiting, not that the partner stopped, so never call them all stale. The line stays while the attention line does, and is never the recommendation.
- **ATTENTION** also gets any routing problem that affects the recommendation.

Keep each partner's provider, alias, session ID, role and recorded review cadence in mind for later: the cadence is for Conductor's review planning, not the screen. When a contribution is wanted, load [Agent](../../agent/SKILL.md); it checks the partner is there then. Nothing here shows that anyone is available, or resumes a job or a Conductor mode.
