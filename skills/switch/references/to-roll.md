# To and Roll: same work, another device or a fresh window

Contents:

- [To: one device releases; the other continues](#to-one-device-releases-the-other-continues): everyday device To
  - [Managed-source save and recovery](#managed-source-save-and-recovery): a live owning controller's To
- [Roll: fresh window, same authorized build](#roll-fresh-window-same-authorized-build)
  - [Rolling Out and rolling In](#rolling-out-and-rolling-in)
  - [Roll the Conductor chat (tmux)](#roll-the-conductor-chat-tmux)
    - [Told to move: any Claude chat](#told-to-move-any-claude-chat)
  - [Run the existing managed loop](#run-the-existing-managed-loop)
- [Observed context routes: Codex and Claude](#observed-context-routes-codex-and-claude)
  - [Recover an inspected failure](#recover-an-inspected-failure)
- [Remaining boundaries](#remaining-boundaries)

Do not run Out's backlog cleanup or replan the task at a mid-work boundary.
Save the agreed outcome and success measures, active step, useful decisions and
findings, current artifacts, pending question with shown answer, exact next action,
failure counts, optional resource limits and unresolved job state. No transcript
transfer, hidden-reasoning preservation or native process migration is claimed.

Everyday device To opens the next section. Read the rest of this guide for
helper-managed builds, not ordinary device pickup. For a
managed To, also follow those [device-handoff rules](#to-one-device-releases-the-other-continues); they own destination
identity, exact revision, source release and the portable pickup instruction.

## To: one device releases; the other continues

Start from the person's intent and the current session, not a guessed mechanism.
Use answers already recorded; ask one focused question only if the route is unclear.

| What the person means | What Switch does |
|---|---|
| Reconnect to the same running SSH/tmux session from another console | Keep that session and work running. Use the known connection; no Git handoff or source exit is needed just to change consoles. |
| Move active work owned by a live local controller to a fresh session | Use that owning controller's [managed To path](#managed-source-save-and-recovery). It saves, verifies and releases its actual source before destination work. |
| Move work from an ordinary interactive session | Save the precise working place under existing Git authority. If host exit is unsupported, show “saved; source exit still needed” and stop short of destination execution. |

A running marker, process ID, tmux environment variable or saved transport record
alone is not a live controller handle. Do not start a new worker and call its exit
the exit of the person's original session. Don't kill a pane, send exit keystrokes
to a guessed target or introduce a background service to bridge this gap. The one
exception is [the Conductor chat roll](#roll-the-conductor-chat-tmux),
which restarts only its own recorded pane after checking it still runs the recorded
Claude, and never types into it.
For the managed route, use the already-owning controller through its available
connection; a separate invocation cannot reconstruct its live Python object.
If no such connection is available, report that specific limitation, not success.

Show a compact journey line and the saved-place link as work proceeds:
`Save → source release → destination pickup → continue`, marking only observed
steps complete. At a stop, name the unfinished step and what can actually resolve
it. Same-session console use instead shows “Same session continues; no handoff”.
Don't add an interview, replan, full Out cleanup or routine “shall I continue?”.

Resolve the source repo/branch and intended destination.
For destination startup, provide one self-contained pickup instruction carrying
the repo, branch, exact saved revision, record path, source-release evidence and
authority—not a trial nickname alone. Keep private session IDs and credentials
out of the portable instruction. The
destination must find that record before using generic project memory. A wrong
checkout or absent record stops the attempt; do not replace it with local readiness
checks. This instruction must travel with the handoff because the destination may
not have this skill installed.
If the person must carry the instruction, put it in one copyable plain-text code
block after the short status summary. Link the saved record for detail rather than
repeating its whole narrative in the user-facing response.

When the helper is available, use `handoff.py prepare` with `--branch`,
`--record`, `--commit FULL_SAVED_COMMIT` and `--sync`, adding only the current sources
needed for the next action. It checks the fetched revision before updating the
checkout. Fetch can update Git metadata even when pickup refuses; working files
and HEAD are not advanced to a mismatched handoff. A newer tip needs reconciliation,
not silent adoption or reset to an older commit. Ordinary latest-state In can omit
`--commit`. This uses the existing Git revision, not a new seal or approval scheme.
Complete command shape for the caller, not parameters the person must invent:

```sh
python3 /path/to/switch/scripts/handoff.py --project /path/to/destination prepare \
  --branch SAVED_BRANCH --record SAVED_RECORD --commit FULL_SAVED_COMMIT --sync
```

Without the helper, carry the same checks explicitly in the destination instruction.
Loading files is not evidence that the source stopped: without release evidence,
restoration may be inspected read-only, but active work must not start there.

Preserve relevant edits and publish the precise handoff through the agreed GitHub
route; use the [verified save helper](out.md#default-verified-save-when-pushing-is-authorized)
by default when its workflow applies, preserving the same checks for a disclosed fallback. Verify the saved remote revision
before relinquishing the source. Failed save: retain control and name recovery.

The user requires the source to end control and exit, not keep writing alongside
the destination. Account for running children: finish safely or resolve their
status under standing authority, never blindly duplicate or kill them. An unknown
job is not a clean handoff. On the destination, safely synchronize the intended
repo revision and restore this precise place—not a generic next-sitting summary.

Source exit requires control of the actual source session. Issuing `exit` in a
child shell does not exit the model host. The current Git helper explicitly reports
that it has NOT exited the source. With no supported host lifecycle route, report
“saved, source exit unproved” and the exact needed transition. Do not count a manual
exit as automatic To support. Arbitrary interactive-host exit is not implemented
by this candidate. Normal SSH/tmux console use needs no migration at all.

Everyday To ends here. The implementation below
requires a live owning controller; it does not attach to arbitrary terminals.

### Managed-source save and recovery

For Conductor's running managed Codex job, the normal connection is the existing
command's input/output stream. Launch the Roll command below with
`--context-aware --control`, using a host execution tool that keeps stdin open
(for example its PTY option). Retain that tool's handle privately. Send one JSON
line through that same handle when the authorized destination is known:

```json
{"action":"to","branch":"work-branch","destination":"/existing/destination/clone","message":"Save current working place","files":["place.json","result.py","test_result.py"]}
```

The caller fills the real branch, destination and complete assigned output list;
the person should not have to compose this command. The destination must already
exist as a separate clean clone on the named branch with the same origin URL.
This first connection handles a local controller and reachable local clone, not
automatic SSH setup or a remote-session launcher.

For pickup in a fresh session on another device, add `"pickup":"on_destination"`
to that same To command. Supply the known absolute project path on that device.
The source does not resolve or probe that foreign path. It saves to the verified
remote and releases its worker, then returns `awaiting_destination` with the exact
revision, origin, agreement and place. This is not `destination_prepared` and
does not launch SSH or a remote model. Give the person one self-contained pickup
instruction carrying those facts and observed release evidence. Their fresh local
destination session performs the exact-revision checks above and continues under
the saved authority. Both released-source states prevent redispatch from the old
controller record; a new source run is not permission to duplicate the work.

`received` means queued, not moved. The adapter requests a safe checkpoint from
the same active native turn. The owner holds the source, commits assigned work,
checks the committed checkpoint and agreement, verifies the remote save, releases
its source, and prepares the exact destination. An explicit move may preserve an
unchanged working place; ordinary automatic looping still needs useful progress.
If the worker reaches review or a blocker first, the caller gets that result and
an explicit `handoff_not_performed`, not a fabricated destination launch.

On a failed save, inspect the reported cause and repair only within authority.
Send `{"action":"retry"}` to retry that same request with that same held source.
`{"action":"status"}` asks for status at a safe boundary; it is not a health probe.
`{"action":"abandon"}` explicitly ends this owned attempt, not successful To.
Closing the channel also abandons it; keep stdin open while expecting recovery.
Do not launch a replacement controller to retry a held source. A prior uncertain
record requires inspected recovery if its owner is lost.

On `handed_off`, Conductor uses the returned pickup and unchanged agreement to
start a fresh destination run immediately within authority. Source release and
destination preparation are observed separately from destination execution.
Cancellation during pickup may leave a synchronized checkout but must not launch
work. This is cooperative lifecycle control, not crash-proof process migration or
a security barrier against another writer changing the checkout concurrently.

For a source the local controller started itself, the Codex adapter supports
`run(..., hold=True)`. A completed turn returns with the same native thread and
process held open. Its transport remains running and its named-session lock stays
owned. The controller, not another model turn, then uses
[`ManagedTo`](../scripts/managed_to.py) with the branch, existing saved-place file,
previous state, explicit output files and protected input bytes.

`save_and_release()` validates the checkpoint, commits/pushes assigned files,
verifies the remote, and only then releases the owned source and verifies cleanup.
If saving fails, the exception returns to the still-running controller; it does
not close the source or start the destination. Diagnose the cause and repair only
what existing authority permits, then retry that method with the same held source.
Failed commits may leave an index needing inspection; don't reset it blindly.
`prepare_destination()` refuses without verified save and release and requires
the exact saved revision in a separate checkout. Conductor then dispatches the
fresh destination with the prepared records and unchanged agreement.

Use `inspect_held()` to check that the same source thread is loaded and idle,
without reading its turns. Unexpected activity or uncertain inspection is latched:
a later idle reading cannot make an old checkpoint trustworthy. Reassess rather
than retrying past that state. Explicit `release_held(abandon=True)` ends an owned
attempt as abandonment, never successful handoff. A cancellation request holds
the handoff for that disposition; it is not permission to start the destination.

The synchronous controller must remain alive and retain its bridge object until
release or explicit abandonment. There is no daemon, crash-survival guarantee,
automatic recovery after controller death, or control over arbitrary open user
sessions. Do not place unconditional source shutdown in a save-error `finally`.
Keep the failure and recovery visible. This managed route does not change ordinary
Roll's automatic shutdown after each completed worker.

## Roll: fresh window, same authorized build

### Rolling Out and rolling In

These are the two halves of the existing managed Roll, not new ordinary
Switch commands or a request for the person to clear a terminal. The controller
must already own the managed run and hold its agreed authority.

- **Rolling Out:** at the context request or safe worker boundary, preserve the
  active work, decisions and limits, actual evidence, failure counts and exact
  next action in the saved place. Carry governing urgent risks as dated saved
  observations, not fresh operational checks. No backlog pruning, replanning,
  release or routine full-session closeout.
- **Transfer:** reconcile contributions before the next worker starts. The
  controller captures returned review/subagent findings and their disposition in
  the existing work record when they arrive, not only when its context is low.
  Include the needed findings or referenced record in the next saved place.
  Keep pending job owner, state and result location explicit; the current runner
  refuses another worker while any job remains unresolved. The controller owns
  retrieving and reconciling it without asking for routine continuation approval.
  Do not clear pending_jobs merely to get past that refusal.
- **Rolling In:** only after the checkpoint is saved/read back and the source's
  release is verified, start the fresh worker from the unchanged agreement and
  saved place. Continue the exact next action without ordinary In's dashboard,
  start/resume question or another interview. Review and genuine blockers return
  to Conductor; a fresh worker cannot declare the whole job accepted.

Keep these boundaries visible as checkpointing, source released and continuing
when those events are actually observed. A saved file alone is not a completed
transfer. Ordinary In on another terminal cannot become this continuation by
reading a Roll ledger: recorded running/held state is not current ownership or
proof the source is gone. Inspect a known managed run read-only and preserve
its owner; do not start a competing controller or worker in that checkout.

This covers **managed worker** succession. The outer Conductor chat rolls
itself only through the tmux route below; outside tmux it saves and asks the
person to start the fresh session.

### Roll the Conductor chat (tmux)

Conductor, never the person, rolls its own chat. This is for a **Claude**
chat only; a Codex chat keeps the managed route. It rolls only at a batch
boundary or after a delivery job returns, and only when this session owns
nothing outstanding: no unreturned agent, background shell, monitor, partner
request or question to the person. Unknown counts as outstanding. The one exception is
[the second point](#told-to-move-any-claude-chat). The trigger is
the context reading passing **50% of the host-declared window** of the running
model, or the “starts fresh past” figure in Kerd's own `Context:` line when it shows one,
whichever comes first. Claude Code's auto-compact can replace the chat with a summary before half the
window; that figure is 80% of the point where it would. The line is added by Kerd's hook from the
settings on this computer, and counts without a declared window; only the newest such line
counts, so one with no figure withdraws an earlier figure and the window rule stands alone. It can't see a size given when Claude Code was launched or sent by an organization's
server, and it is read between batches, so a very long batch can still be compacted first.
A window Claude Code itself reports to this session counts as declared: the
system prompt's, or the `ctx <used>/<window>` figure the overtone mod adds to this
session's own prompts from Claude Code's reading (for example `ctx 118k/1M`). Only
those host-added lines count, never a figure in a partner's or worker's reply, a pasted
report, a quote or an example. A model or session change in this session voids it:
overtone's line can repeat the previous model's window from its cache, so after a
change no figure of overtone's counts until the session restarts; Kerd's own line counts again from the
first one after the new model's first reply. Never guess a window from the
model's name. A figure whose source or currency is unknown does not count. `tmux_roll.py` records the `--threshold-tokens` it is given and checks
neither the window nor the crossing; that judgment is this session's. With neither a declared window nor that figure, it does not roll and says so once, to the person in the
chat (a sketchbook entry alone does not count as saying it).

1. **Rolling Out.** Write the sketchbook's position and exact next action, last,
   and run Agent's `handoff --record <sketchbook>` if a Claude role is bound. Then:

   ```sh
   python3 "$switch_scripts/tmux_roll.py" --project "$project" out \
     --handoff-record docs/work/<work>/work.md --next-action "<exact next action>" \
     --approval "<approval boundary, verbatim from the sketchbook>" \
     --model "<this session's model ID>" --threshold-tokens <number>
   ```

   Under `roll/owner.lock` it refuses when a managed Roll record or another chat
   roll exists, when nothing changed since the last roll (same commit, same
   sketchbook), when three rolls in a row have already happened, or when a restart
   could not reproduce this session: launch options other than `--model`,
   `--effort`, `--permission-mode` and `--dangerously-skip-permissions` (the mode
   is carried either way), so a resumed session (`--resume`, `--continue`), which
   can bring back a custom agent's tool limits, rolls by hand; Claude or Anthropic environment settings
   (such as `CLAUDE_CONFIG_DIR`) Claude was started with that differ in either direction
   from what tmux would give the pane (ones Claude Code adds later for itself don't count); or no permission-mode reading from Kerd's context hook,
   which records the mode the host reports on every tool call (roll by hand then).
   It records this session's ID, effort, and its Claude process by PID and start
   time, writes the note `roll/chat.json` with its own
   roll ID, and reads it back. Pass the model as the pane was launched, with any
   context suffix such as `[1m]`: the restart command reuses it as recorded.
2. **Relaunch.** Inside tmux, the command hands a job to the tmux server, which
   outlives this Claude. Five seconds later, under the lock, it re-checks this
   roll's ID, the commit, branch and sketchbook, and that the recorded pane still
   runs the recorded Claude (same PID and start time) and that tmux would still
   give the pane the same Claude settings, and takes the permission mode from a
   hook reading made after the roll began, so a mode changed mid-turn is the one
   carried; with no such reading it refuses. Then it marks the note
   `respawning`, the point after which a cancel is too late, and restarts that pane
   with `respawn-pane -k` into
   `claude --model <same> --effort <same> --permission-mode <same> -- "/kerd:switch roll in"`.
   Nothing is typed into Claude. A process that cannot be read counts as unknown,
   never as gone.
   Pass no shell variables in the command: Claude's permission check stops
   `$TMUX_PANE` even when tmux is allowed (trial, 2026-09-24).
   Outside tmux it prints that command for the person, who closes the old session, sets what
   the output says to set first, and runs it exactly as printed: when this session was started with `CLAUDE_CONFIG_DIR`,
   `DISABLE_COMPACT` or `DISABLE_AUTO_COMPACT`, the printed command starts with them.
3. **Rolling In.** `/kerd:switch roll in` runs
   `tmux_roll.py --project "$project" in --model "<this session's model ID>"`.
   The bracketed context suffix (`[1m]`) is optional here: `claude-opus-5-5` and
   `claude-opus-5-5[1m]` are the same model, while a different base model refuses.
   It claims the marker for this session, or refuses when the marker is missing,
   claimed, older than 30 minutes, for another branch or commit, the sketchbook
   changed, the model differs, this session has no ID, or the old session is not
   shown to be gone (unknown counts as not gone). While the restart is still in
   progress the note is left alone. A model that differs, or a model argument that is
   malformed (a missing base, empty or nested brackets, whitespace, a trailing
   newline), also leaves the note claimable once every other check has passed, so `roll in` can be run
   again with the right model; any other failed check consumes the note (it is
   renamed `chat-roll-refused-*.json`), including a recorded model in the note
   that cannot be read, since no argument can repair it. A missing session ID refuses before the
   note is touched. A refusal
   stops and says why; it never becomes ordinary In. On a claim, adopt the Claude
   role (not when the record says its handoff was refused: carry on without it and say so), read the
   sketchbook and score, show the `Rolled:` line and continue the
   next action under the unchanged approval, with no arrival screen or question
   (the record `CONTEXT.md` is the exception: [told to move](#told-to-move-any-claude-chat)).

`/kerd:switch roll --cancel` (`tmux_roll.py … cancel`) withdraws an unclaimed
roll before the restart begins, and says “too late” after. Every abandoned roll
(an `out` refusal, a cancel, a relaunch refusal or timeout) revokes the prepared
role designation with Agent's `handoff --cancel` before the old session does any
more work.
While a chat roll waits, worker Roll and managed Conductor refuse to start.

#### Told to move: any Claude chat

In a project with Kerd's records (a dated session log in `kivna/sessions/`, or `kivna/vault.json`; a new
project has one after its first Switch Out), Kerd's own `Context:` line tells every Claude chat, Conductor or not,
when to move, from the size limit Claude Code reports on tool calls (earlier when Claude Code would
compact the chat before that):

- **“TIME TO MOVE”, past half:** take on nothing new. Finish or park what is running, then move at
  the next point with nothing outstanding.
- **“MOVE NOW”, past 70%:** move at once. Outstanding work no longer holds it.

Past the second point Kerd's hook lets through only what saves and moves: reading and editing files, git, Kerd's
Switch scripts and skills, simple reading commands, messages, and questions to the person. That is Kerd's limit,
not the person's decision: do what it says, and never look for another way to run the rest. It is a safety net
that judges a command by the programs it names, so the line still binds where the hook lets something past.

**Moving at “TIME TO MOVE”.** A Conductor chat rolls with its sketchbook, as above. Any other chat runs Switch
Out in full first; the line is the reason to run it unasked.

**Moving at “MOVE NOW”: the short save.** Ask nobody and wait for nothing, no contributor and no undecided file:

1. Into the record (Conductor's sketchbook; any other chat's `CONTEXT.md`) write where the work stands, the exact
   next action and what is approved, word for word. Then, for each running agent, background command or monitor:
   what it was doing, where its output is, and how to check or restart it. Then every unanswered message and its
   sender, every open question word for word, files left unsaved, and what could not be gathered.
2. Commit that one file, on this computer: `git -C <its repo> commit -m "<message>" -- <that file>`. For this save
   that is right in the private notes too, where Out's helper would wait for other unsaved notes; those stay as they
   are. A push follows the project's agreement and can wait. When Agent's role handoff refuses, say so in the record
   and roll without it; the fresh session then carries on without the role and says it needs choosing again.
3. Tell the sessions that wait on this one, once. A contributor that may not write the shared records sends its
   account to their owner instead of steps 1 and 2, then asks the person to close it.
4. Stop this session's own agents and background commands (a late write can spoil the pickup), and say in the
   chat which. Jobs started outside it, such as Kerd's own background workers, carry on: record how to collect them.
5. Roll. The closing work Switch Out would have done is a next action in the record.

**The roll, for a chat without a sketchbook:** `--handoff-record CONTEXT.md`, the saved next step as
`--next-action`, and the approval saved for it, or “nothing approved: ordinary arrival”, as `--approval`. When
`roll in` returns the record `CONTEXT.md`, run [In](in.md) and show the ordinary arrival, its question included;
what `approval_boundary` names is already approved, nothing else is.

Outside tmux, the roll prints a command: give the person that command, with any line it adds about settings to set
first, to run after closing this session. Only
when the roll refuses, stay saved, say why, and ask them to quit Claude, start it again the way they started it,
with the same options and settings, and run `/kerd:switch in`, naming the record if it is not `CONTEXT.md`.
`/clear` keeps the Kerd version already loaded.

### Run the existing managed loop

The command below rolls **workers**, leaving this chat as decision owner. For
the user-requested automatic continuation of Conductor decisions and review too,
start [managed Conductor](../../conductor/references/managed-conductor.md).
It uses the same ownership record and refuses a competing worker loop. Neither
route takes over an arbitrary TUI. Worker Roll has observed-context routes for
Codex and Claude (below); managed Conductor's decision and implementation
sessions remain Codex.

Use the small local helper only for a designated managed build. It owns fresh
CLI runs outside the workers' context windows, through the existing Conductor
model connection. Model/effort are explicit and job-appropriate. Do not change
accounts, buy capacity or bypass permissions. No global hooks or service setup.

Use a host-supported long-running execution handle and monitor its output. On a
Claude controller, use the native background Bash route for a loop that can
outlast the foreground tool limit, then retrieve its result; `roll_status.py`
is a recorded-status aid, not proof the process survived. Preserve the live
stdin handle when `--control` is used; a background route that closes stdin
cannot support it. Child survival after a host tool timeout is unverified here:
inspect the retained run instead of assuming it stopped or launching a duplicate.

The current managed-run interface has an agreed-work Markdown file and a compact
saved-place JSON file. The latter carries `status` (continue/review/blocked),
`next_action`, `memory`, `evidence` (a list of cumulative evidence paths),
`failures` (a map of failure-count name to non-negative integer) and
`pending_jobs` (a list). This narrow executable interface is not a new schema requirement for all projects.
Prepare it from the actual agreed work; never seed it with example approvals.

```sh
python3 /path/to/switch/scripts/roll.py --project /path/to/project \
  --agreement path/to/agreement.md --place path/to/place.json \
  --target codex --model VERIFIED_MODEL --effort SUPPORTED_EFFORT
```

Choose the provider and appropriate model from available evidence. The bridge's
Claude route has file tools, not shell or nested delegation. If a job requires
tools that route lacks, arrange a supported controller step; don't pretend tests
ran. No --max-runs or --timeout is required. Honor supplied optional limits, and
do not reset them or failed-correction counts when the context changes.
A Codex Roll run starts with native approval prompts disabled and web search off,
and is always offline: it refuses a thread whose effective sandbox grants network,
so `[sandbox_workspace_write] network_access = true` in the person's Codex config,
which gives Agent's editing jobs' commands network access, stops a Roll run instead. Say so when
proposing a Codex Roll for work that needs current docs, packages or downloads,
rather than letting the run fail on them.

Each run completes a useful bounded piece, saves and verifies its working place,
and starts a genuinely fresh session—not resume/latest. Existing owner locks,
unfinished provider groups, repeated session identity, changed agreement, missing
evidence and uncertain outcomes stop automatic continuation. Three failed
corrections require Conductor reassessment. Artifact-change checks are not proof
of semantic progress; independent assessment still judges the result.

`review` means ready for independent assessment, not accepted or build complete.
Feed supported findings back through the same agreement and preserved counters.
A `blocked` or uncertain outcome needs actual diagnosis before any retry; don't
delete the helper's private Git metadata to bypass it. One managed Roll currently
owns a repo at a time; do not run competing builds in that same checkout.

A finished worker Roll record — `review` or `blocked`, no pending job, owner
lock free — is retired before a different agreement runs in the same checkout:
inspect it with `roll_status.py`, reconcile its result, then run
`python3 "$switch_scripts/roll_retire.py" --project "$project"`. It holds the
owner lock, re-reads the record and its saved place's `pending_jobs`, and moves
`run.json` to a dated `retired-…json` beside it. Never delete it, never move it
by hand, and never retire a `running`, `uncertain` or `failed` record — those go
through recovery.

## Observed context routes: Codex and Claude

For a managed Codex build, add `--context-aware` to the Roll command above. The
installed CLI must support app-server stdio, context-usage notifications and
turn steering. The helper starts only its own temporary CLI child; it installs
no daemon, opens no listener and does not connect to an existing app session.
It uses the existing CLI authentication and native project permissions.
This route is for file/CLI work: desktop computer control is disabled for its
owned child and thread. Some host versions still prewarm a desktop helper despite
that setting. After graceful EOF and an exit grace period, the adapter may send
TERM only to a still-matching child whose PID and start time it recorded while
owning the parent. It rechecks disappearance before continuation. Unknown or
uninspectable survivors remain a stop; no unrelated group or live app is killed.
No user-global setting changes. Choose another supported route for desktop work.

The helper observes the latest request's context usage and reported model window,
not summed billing tokens. At a conservative 65% threshold it requests a safe
saved place. `--context-fraction` can adjust that reserve; this is a context-safety
setting, not a mandatory user spending limit. A deliberately lower
`--test-roll-at-tokens` threshold is for exercising the mechanism and must be
disclosed as such. It is not evidence of surviving real near-exhaustion.

Missing usage, changed effective model/authority, a foreign turn, compaction,
unanswered host requests or uncertain cleanup prevents automatic continuation.
Reported usage arrives between model requests: a single unexpectedly large tool
result can still cross the reserve before steering. Do not promise universal
compaction prevention. Record what the actual run showed. Current usage includes
host input; it does not alone prove Switch-added input meets the pickup budget.

For a managed Claude build, use `--target claude --context-aware`. This is for
unattended worker Roll only; an interactive Conductor chat rolls through
[the tmux chat roll](#roll-the-conductor-chat-tmux), and any other interactive
session Switches Out when the person decides or Kerd [tells it to move](#told-to-move-any-claude-chat). The helper starts one fresh `claude -p` stream-json process per
run, with the same file tools and permission flags as the Claude CLI route, and
never resumes a session. It sends a fixed bootstrap turn first: the `init` that
follows must show this project, `dontAsk` and exactly the requested tools, and
its result must report the model's context window. Only then does it send the
work, whose own `init` must match before any content. Usage comes from each
main-conversation response (input plus cache tokens, deduplicated by message);
subagent usage is not the worker's context. At the same 65% threshold it sends
one checkpoint request, and only while a tool call is outstanding, because
injection at the next tool boundary is what was observed. A turn that finishes
first is recorded as a race, not steered.

The reply is saved and read back whole as a provisional receipt, with the
process and child identities, before input closes. The stream must then end
with only known hook or command events: a hook that fails or asks to block or
stop, any further model or user event, a second result, a queued turn,
permission denials, compaction, an unknown event or a changed `init` stops
automatic continuation. Cleanup stops the owned process group and still-matching
children and confirms both are gone. `--control` and held sources are refused
for Claude: there is no retainable Claude source, so managed To stays Codex.
Stream-json fields are version-specific and were probed on Claude Code 2.1.272;
one large tool result can still cross the threshold before the request lands.

Conductor remains outside the workers and owns the next job, independent review
and evidence. A completed worker must return review or blocked, not invent extra
work to make a Roll happen.

### Recover an inspected failure

An uncertain run is a stop for Conductor to inspect, not a fresh user interview.
Read the retained error and artifacts, reconcile any jobs and verify source
processes have ended. The connection's `resolve` command can retire an interrupted
request only after its recorded group is gone; it cannot prove the work succeeded.
Both observed-context routes also require verified shutdown of their owned children.
If their identities or state are missing, do not bypass the refusal.

A controller lost after its provisional receipt leaves the ledger `running` and
the request at `checkpoint_saved`. Recovery accepts that only when the owner lock
is free, the recorded controller process is gone, the provider completed, the
process group is gone (or its PID now leads an unrelated group with a different
recorded start time) and the recorded children are gone. The receipt's reply is
never promoted: the inspector still prepares the saved place. Today only the
Claude route records its children before the receipt, so this path is
effectively Claude-only; a Codex receipt without them is refused.

Prepare a corrected saved-place file inside the project, keeping prior evidence
and failure counts. Then use the existing Roll command with
`--recover-state path/to/prepared-place.json --recovery-reason "Inspected cause and disposition"`.
This preserves the prior checkpoint and failure provenance, verifies the prepared
place and retires the old session identity. It does not dispatch work. Conductor
then continues the normal command in the same turn under existing authority.
Completed provider output can still need recovery if saving or validating its
checkpoint failed. A clean provider exit is not acceptance of its answer.

## Remaining boundaries

The first proof used explicit piece boundaries. A later managed Codex proof
completed one actual pressure-triggered fresh-worker transition and independent
artifact review. That does not guarantee no compaction inside a large operation.
Starting a managed loop from an arbitrary already-open interactive session remains
unimplemented; replacing the host is implemented only for a Claude chat in tmux. Do not quietly redefine
the agreed experience to fit this partial mechanism. Keep those measures open.
