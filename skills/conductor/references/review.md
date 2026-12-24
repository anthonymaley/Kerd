# Before you rely on it

Read this when a plan needs its reviews, when you are about to make a protected change yourself (listed
under [Read the whole change](#read-the-whole-change)) or just did, when a result or a review has come back
or was waived, when a job or a step failed, or when staging, a commit, push, merge or release is next. It
holds in rehearsal and in the concert, with helpers or without. Where the work has no sketchbook, a small fix
for example, the brief carries the agreement itself, and verdicts, waivers and evidence go in the report to
the person and, when there is a commit, its message.

- [Plan independent review from the pairing](#plan-independent-review-from-the-pairing): fresh reviewers by default, partners' review cadence and what reopens a gate
- [A partner who has not answered](#a-partner-who-has-not-answered): the ten-minute rule, waivers and stalled partners
- [Read what came back](#read-what-came-back)
- [Read the whole change](#read-the-whole-change): the baseline, the comparison and departures
- [Review, prove and improve](#review-prove-and-improve): what a review brief asks for
- [When a step fails](#when-a-step-fails)
- [Before a commit, push, merge or release](#before-a-commit-push-merge-or-release)

## Plan independent review from the pairing

Read this project's partners with Agent's read-only `agent.py --project /PROJECT partners`, never its
private files. It gives each one's role, `review_cadence`, validity and whether it is `stale`, and
contacts nobody. An invalid row is a gap to show, not a partner. Do this once for each piece of work,
before its first gate: work Conductor does itself has the same gates.

**Reviews go to a fresh reviewer by default.** A checkpoint, before-push or pull
request review goes to a fresh, record-briefed reviewer from another provider than
the builder's, started through Agent (`start --kind worker`, read only): any
suitable one with room, so usually Codex for Claude's work and Claude for Codex's or
Gemini's. Check that one can start before the build does. When no other provider can
start, it goes to a fresh reviewer on a different model of the same provider, said as
such; in an unattended run that piece waits instead. A reviewer that can't run
commands gets the exact diff as a file. A native subagent is that reviewer only when
its provider didn't build the work. Its brief names the records to read
rather than retelling them: the sketchbook, the governing decisions, the diff and
the rules that apply, and the problems
[review, prove and improve](#review-prove-and-improve) asks for by
name. Its verdict, and the route it took, are written to the sketchbook. Starting one is a dispatch: open
the staffing guide ([orchestration.md](orchestration.md)) first.

**A review reaches the controller on its own.** A reviewer on this host's own models is a native
subagent; a Codex, Gemini or other command-line one starts through Agent and is fetched with the returned
runner's `wait`, never a hand-typed `codex exec`. A review job does only the review: never bundle it
with a CI watch or another wait. Read every review a gate asked for before acting on that gate.

**Standing partners.** A standing Codex partner is for multi-turn Codex work, where Codex builds or
investigates across several turns; it takes a review only when the person asks for one. That work uses a
Kerd-started Codex partner where Agent can start one and its first ask is delivered; when start or
delivery fails, it uses a fresh Codex worker per turn, briefed from the records, and says so. That route
is not proven on every machine. The person's own `codex` window takes work only while they are at
it, once it is paired through Agent. A stale or stalled partner is never planned as reviewer by default. The person's
explicit choice stands: a review they send to a named partner goes to that partner. Asked for a standing
reviewer, choose by recorded role and fit; if several fit, show that choice once. Never choose by recency
or schedule them all.

**When reviews happen.** A partner's recorded cadence still says when reviews happen; the route stays
fresh unless the person chose that partner as reviewer. Each planned review names the gate it protects:

- `checkpoints`: at the risk points this plan names;
- `before-push`: the full change set before commit, push or release;
- `end`: once when the work completes;
- `on-request`: no automatic review, though Conductor still assesses the work itself.

With a partner and no cadence, propose one from this task's risk, ask once and record it through Agent
(`pair` with `--review-cadence`); the person can change it later from any session. With no partner, plan
from the risk. A cadence grants no work, contact, commit, push or release, and a review never approves an
action. Inside a managed run, its own review after every implementation comes first.

**What reopens a gate.** One accepted review covers gates that coincide only while the reviewed files and
the evidence stay the same. Any change after it, a requested correction included, reopens every gate it
covered: review again before the protected step, unless another gate that must run first will review the
current files and evidence. A session that picks work up checks this before acting on an old verdict.

## A partner who has not answered

**When the partner does not answer a review in time.** This applies when the person chose a standing
partner as reviewer. Ten minutes after a checkpoint or before-push request with no reply, say so and how
long it has waited; a queued request is not a reply. Recommend one route: a fresh one-off reviewer through
Agent, read only, on the same provider as the partner, or, when that provider cannot start, a fresh one from any
other provider that didn't build the work. Start it only on the person's yes, and hold the gate's protected effect (the
push, the release) until it clears. The partner's queued request stays open and its later findings still
count; the fresh reviewer does not take over the partner's role or binding.

**Waivers.** Never recommend waiving the review, however small the change looks: that is the person's own
choice. "Just push it" or "skip the review" while that review is outstanding is not a silent push. "Just
push it" is a go for the push, but recommend the fresh reviewer once before pushing; if the person still
wants the push, record the waiver in the sketchbook, then push. "Skip the review" waives the review and
nothing else: record the waiver, and push only on a go that covers the push.

**A stalled partner is a gap said at Ready, never a silent reroute.** When the arrival shows a partner's Kerd
requests undelivered since an earlier day, Ready lists its name and role, the count and oldest date as the
arrival gave them, that the kind of request is not known, and that looking at its window is the person's.
When the person named that partner, or has chosen it as reviewer, Ready lists the gap and recommends the
fresh reviewer for this work's reviews. A go given on that Ready is their consent for this work's reviews;
without it, the review goes to the partner they named and the unanswered-review rule applies. Never
substitute silently. The same holds for a `stale` partner. Name any other standing job it holds as possibly
not being done.

## Read what came back

Check a return against its brief or its step: the result, each check it was asked for, and the limits it
was given. A return is never taken on trust and is not yet an accepted result; Conductor is not the
independent reviewer. Say what is useful and what it changes, write the result in the sketchbook, and carry on.

**What actually ran.** For a native Claude job, read `<conductor skill dir>/scripts/job_evidence.py
--agent-id <id>` and report the observed model and effort beside the requested ones. Every mismatch is a
finding. If another model ran, think again about whether it fitted the job; keep both facts, and never send
the job again automatically. `unverified` is a gap in the evidence, not a failed job.
`requested_model: null` means the call left out `model` only when that job's record parsed without a
model-related gap; count those calls apart from the unverified ones.

**Departures.** A helper's report counts as evidence too. When it says it departed from its step (skipped a
named check, built before the tests the step required, widened scope, changed an interface), answer that
before accepting the return. Departing from a required order, boundary, authority or proof goes back to be
done as written, or to the step's author or the person; later passing checks don't satisfy a step that
required tests first. Only advice may be departed from, with a recorded reason.

## Read the whole change

For every returned edit, and for your own bulk deletions, renames, pattern-driven edits, new files, binaries,
symlinks and ignored-path changes, read the actual change set against what the work was allowed to touch,
before relying on its checks. A plain `git diff` misses staged changes and new files, and can't tell a
helper's edit from a file that was already changed.

1. **Before the edit starts**, record a baseline of its own paths: `python3
   <conductor skill dir>/scripts/change_read.py --project ROOT baseline --name <step> --path <owned>
   [--generated <glob>]`. It covers ignored files and staged and unstaged changes, and lives in private Git
   metadata: never copy it into the work or a record. If you changed files yourself
   without one, read every path you touched in full, new and ignored files included, and say what can no
   longer be told: what was there before, and whether anything else changed.
2. **After it**, run `python3 <conductor skill dir>/scripts/change_read.py --project ROOT compare --name <step>`. Read every changed hunk and
   every new or changed text file in full; check binaries and symlinks by type, target, size or hash and their
   own check; include deletions and renames; check generated output with its named command. An undeclared
   change under an ignored path is a finding.
3. Once you have read what it lists, show the helper's `summary` line with the return and record it in the
   sketchbook. Anything `unexpected`, `outside` or `committed`, and any HEAD change, is a finding until
   explained. Once the return is accepted, run `python3 <conductor skill dir>/scripts/change_read.py --project ROOT discard --name <step>`. The
   script finds the change set; it does not read it for you.

## Review, prove and improve

Check the real result against the agreed success. Give an independent reviewer the agreement, the
deliverables and the evidence, with a bounded question, not a request to approve the builder's account.
Prefer a different suitable model. If the independent review could not run, or ran only in part, say which
part is missing; never award it yourself.

Ask any job that reports findings (a review, sweep, audit or evidence reading) for coverage: every issue it
finds, with its confidence and severity, including uncertain and minor ones; Conductor filters afterwards.
“Only report serious issues” makes a reviewer drop real ones. If one pass must filter itself, name the
concrete bar (“anything that could cause wrong behaviour, a failing test or a misleading result”).

**Name the problems that hide past one round.** A review brief names these beside the coverage rule. For a
wording change: search every file the change touches, and any file that repeats the changed claim, for the
old claim, not only the diff; flag any absolute (“always”, “only”, “never”, a rule drawn from one sighting)
the source does not support. For code: of every check, ask whether it fails closed when it cannot read, and
whether it runs after the read it guards (check-then-act). After two Holds that find the same kind of
problem, Conductor widens the next brief to that kind across the files the change touches, and says so in
the brief, before another round.

Fix supported findings, run the affected checks again and judge the whole. For every defect, say how it was
caught (reading the change, a command, a review), your own included. A passing check or review never
replaces reading the change.

## When a step fails

Find the cause before changing the work or the step.

- **The step is sound, the work isn't:** send the same step again with the useful failure evidence. The
  player, model, effort or route may change: state each change's reason in a Fit line at the end of the
  response that re-dispatches it, and record it with the step. Never rewrite the step to make a failing
  check pass.
- **The step is wrong** (a contradiction, a missing decision, an impossible premise): back at once to its
  author, the Composer or Conductor, with the exact passage and the evidence. Only that passage is repaired,
  earlier requirements kept, and any consequential change explained. A step you wrote that needs design you
  can't settle goes to the Composer. A new outcome, quality, scope or authority choice goes to the person.
- **Three failed attempts at the same step and check** end the attempts. Hand it back to the step's author,
  or to the person when the outcome is in doubt, with what failed and your view of why. That is not proof the
  step is wrong. The count carries across new names, routes and repairs: a repaired passage that fails again
  gets a new look at the cause, not three more tries. Never loop on the same attempt, and keep any stricter
  stop the route or a managed run sets.

Conductor owns that judgment; it doesn't take over a delegated step by doing it again.

## Before a commit, push, merge or release

Staging alone counts too: do step 3.

1. **Authority.** Each of these needs its own go, or one already given that covers it. An agreed brief, an
   accepted review or a waiver is not that go.
2. **Reviews.** Check the gates planned above: every review asked for is read, its findings are settled, and
   nothing changed since it was accepted. A review the person waived, with the waiver recorded, is settled for
   that gate.
3. **The change.** Before staging, look at the intended diff and the named destination. Keep unrelated work
   out, including unrelated hunks in shared documents. Don't quietly pick another destination: use the
   project's convention within authority, and ask when the doubt would matter.
4. **Published work.** Prefer a follow-up commit for a correction. Amend, rewrite history or delete a branch
   only when the person asked for exactly that.
