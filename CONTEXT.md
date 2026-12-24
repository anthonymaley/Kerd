# Context

## What This Is

Kerd — a Claude Code plugin of eight workflow skills: switch (session handoff and the boundary), conductor (rehearsal, then the concert: a sketchbook that becomes a score, players, a goal check), visuals, agent (Claude and Codex working together), tend, slainte, kivna and skriv. Cut: capturerequirements (v0.73.0), sherpa (v0.74.0), mode and all eleven modes/ files (v0.75.0), trim (v0.87.0), and on 2026-09-19 drive, lorg, interrogate and pair (v0.141.0) and the whole ladder of machine checks with its tiered risk ledger (v0.142.0).

## Where We Are

Older positions, selections and pickup sections: `docs/context-archive/index.md` (moved verbatim 2026-11-26; read the entry when this file lacks something an open item needs).

**Newest (2026-12-24 08:50 to 17:00): Claude, Codex and Gemini build, he can see every project, and an agreed plan runs without him; released 0.212.0.** Conductor reads what each company has left and when it resets, and gives each building job its own copy of the project. A plan he agrees is carried out by a program with no session open. Two live views: one project (`board.py`), all projects (`board.py --all`). The release also stops Claude workers changing files outside their copy, a flaw in 0.211.0 and earlier. One agreed two-hour run went for an hour with nobody stepping in: two of three fixes done, one set aside (finished by the session). The first release attempt failed one test on GitHub's Linux, a real fault (a lost window resize), fixed in `e6dc7a74`; nobody else reviewed that fix. Not seen: a run of several hours, a restart mid-run, real workers on Linux, the second-try fix in a real run. Same day: the records format page was published for Euan (`docs/records-format.md`, f9a4298a). `notes:all-models/work.md`, `notes:records-format/work.md`.

Phase: 0.212.0 shipped (all three companies build, live views, unattended plans); next, a longer evening run on real Kerd work, with the weekly review (due) beside it.

Codex users install with `codex plugin marketplace add anthonymaley/Kerd --ref codex` and `codex plugin add kerd@kerd-core`; update with `codex plugin marketplace upgrade kerd-core && codex plugin add kerd@kerd-core` (a running thread picks it up next turn). The branch is built by `tools/codex_release.py` (`--publish` appends, never force).

**Real use of the newest rules:** last scan 2026-10-12 (`notes:watch-scan-1012/work.md`); per-row verdicts live in TODO.md's Now.

**Release boundary: 0.212.0 shipped (2026-12-24 16:53, on his 14:50 picker yes; main e6dc7a74, `plugin` 7cf561f7, `codex` 0ed2d50f, CI 51673122740; installed here, loads on restart), before it 0.211.0 (2026-12-23; main acfee5d2). Earlier releases: `docs/context-archive/2026-12-24.md` and `CHANGELOG.md`. Releases stay paused apart from the ones he asks for** (ruling below; the releases he lifted it for are in that ruling's case in `docs/decisions.md`). Unreleased on main since 0.175.1: Switch's eval graders read tool output in the trace (`notes:switch-eval-graders/work.md`).

**Parked, on trial or dropped, each with its own condition:** the guard false alarm is parked (2026-10-11 09:55, his "n" to fixing it; apple-music tag pushes go by hand with `!` when it fires; Backlog row); guard work stopped (2026-10-07 20:31; branch `fix/guard-unreadable-working-vault` 3dbcc28 local, unpushed): the next guard change waits for a real slip; rolling by hand at ~200k is on trial, the 200k plan parked (2026-09-27: "i want more data first"): don't build the plan until he asks (he rolls by hand at a break, status line `~/.claude/statusline-command.sh`; Kerd's chat roll stays at 50%; three hand rolls, no loss; `notes:rolling-session/threshold.md`); SAM and Aubel.app work is parked (2026-09-24: "delay any sam and auble work for now"): don't raise it until he does, except the SAM/Intersect records work he lifted it for on 2026-11-29 (records-format spec, then `pack`/`apply`, then his "one brain" talk with Euan; TODO Now) (the team note had his "y" 2026-09-23, not confirmed sent); launch step 2 is dropped (2026-09-25: "i dont. drop this"): don't raise or recommend it unless he does.

**Claude Code mods:** his band is the public `overtone` from Kerd's marketplace (`vault_path` = `~/eolas/vault`; rollback `~/.claude/mods/overtone`; off: `claude plugin disable overtone@kerd-marketplace`; `notes:overtone/work.md`, `notes:overtone-savvy/work.md`). Laptop bells on (backups `*.bak-bell`).

**Tend's stale-hook check worked once** (0.151.1, one headless run; not verified).

**Launch:** accepted plan `docs/design/launch-plan.md`; ready when someone other than Anthony carries real work in their own repo to its agreed result, unaided. Step 1: 3of3 uses Kerd in its own sessions; evidence read from them when he asks (`notes:launch-plan/work.md`). 3of3's own work is never Kerd's open work (2026-09-25: "we are mixing work"). Two teams already use Kerd: SAM and Aubel.app (2026-09-22).

**Site:** the orchestra look, live since 2026-10-12 (https://kerd-six.vercel.app/site/index.html): homepage hall plan, Capabilities, Examples, Docs; no version in the footer; every push deploys through Vercel's GitHub integration (one deploy arrived ~40 min late, 2026-10-14). Sketchbook `notes:homepage-redesign/work.md`.

**Rulings that govern the next work** (one line each; quotes and cases in `docs/decisions.md`, except the 2026-09-23 read-only-reads ruling and the 2026-11-26 no-deletion ruling, which have no case there yet):
- Commits carry only Anthony as author: no `Co-Authored-By: Claude` or other attribution line, in Kerd and its notes; published history is left alone (2026-11-30, his "y" 10:15).
- An ordinary choice (inside agreed work, undoable, free, nothing leaves the project, nothing he has ruled on, not how the product looks or behaves, one clearly best answer) is taken and listed under Decided for you; new work, order, pushes, releases, spend and permission prompts stay his (2026-12-23, his picker yes 14:42; 0.211.0; case in `docs/decisions.md`).
- Every ask is one standalone bubble per waiting item (project, product words, window, Yes = / No =), a picker follows when he is choosing here and nothing is running or due (narrowed 2026-12-23), and an open question is restated as the same full bubble, never one line or "asked at"; no NEEDS YOU blocks (2026-11-29, his "i think we need better question prompts still" and "if there are choices, just show a picker"; 0.207.0; case `notes:question-rework/work.md`). This replaces 0.205.0's one-line restatement and marked endings (old line in `docs/context-archive/2026-11-29.md`).
- Kerd never compacts or deletes context: trimmed material moves verbatim to a reachable archive (2026-11-26 12:07: "we cannot have context compacting though or deletion of context"; 0.204.0).
- `measure` refuses a source outside `--scope` and `retire` refuses a binding under an hour old with an unconfirmed launch; both stay as shipped (2026-11-14, his "y" 11:51; weekly review #5).
- Reviews go to a fresh, record-briefed reviewer from the other provider by default; standing Codex partners only for multi-turn Codex work or when he names one (2026-11-12, his "y" 10:47; built and released 0.193.0 on his 14:46 go; case `notes:review-routing/work.md`).
- Sonnet 5.5 grading or scanning readers run at medium when Conductor checks every finding; high where completeness is the result (2026-10-08; 0.179.0).
- When listed options are chosen among, the bubble asks about the recommendation; a missing fact, pick-several, the arrival question and a chosen work's outcome keep their own (2026-10-06; 0.174.0).
- Every question carries the options in hand, listed above it with one recommendation; bare only when none (2026-10-06; 0.173.0).
- A worker's row shows its task; the command only when it waits on him (2026-10-05; overtone 0.7.1).
- overtone's guard is a safety net for honest mistakes, not a lock against disguised commands; disguised forms go to the Backlog (2026-10-04).
- Releases are paused so he can use Kerd: findings to the Backlog, fixes come back for his release decision, he lifts it (2026-09-28).
- Switch Out previews what Switch In will offer; Switch In offers Conductor with up to four options; a plain yes means the recommendation and approves nothing (2026-10-02; 0.167.0).
- The one-line band is colour, not text; figures in the expanded band (2026-10-03; overtone 0.5.0).
- A mod shows only figures that drive a decision; nothing repeats what is on screen (2026-10-03).
- Nothing is built to show him what he can already see, nothing counted for its own sake; mod UI quiet when fine, loud when he is needed (2026-10-02).
- Mods are Claude Code only for now; Codex separately (2026-10-02).
- Batch the work: under a fan-out grant, several tasks per approval, release on the standing go, back only for his decisions (2026-09-25/26).
- A question never loads its answer: a consequential question follows a decision block and ends "— approve?" or one genuine question (2026-09-25; 0.159.0).
- A public repo's working notes live in the private vault; Kerd sets `work_notes: "vault"`, sketchbooks are `notes:<work>/`, commits staged by name only (2026-09-25; 0.157.0).
- Conductor rolls its own Claude chat in tmux, never the person; nothing typed into Claude, no Stop hook (2026-09-24/25; 0.154.0–1).
- When agreed work is finished with nothing outstanding, Claude runs Switch Out itself; never asks "Run Switch Out now?" (2026-10-03).
- Claude sees its own context token count every session; when to Switch Out is otherwise his call (2026-09-24; 0.153.0, narrowed above).
- Conductor runs on Opus 5.6 at medium by default, untested on Kerd work; Kerd advises session setup, never changes it (2026-12-22; 0.209.0).
- The explanatory and learning output styles are off on this machine (2026-09-24).
- Claude, Codex and Gemini may each build and review: fit first, then room; the reviewer comes from another company than the builder (2026-12-24, replacing the 2026-09-24 rule; released in 0.212.0).
- The "prove Kerd first" hold is lifted; lifting it invites nobody and announces nothing (2026-09-23).
- A review the partner leaves unanswered gets a fresh one-off reviewer on his yes, never a recommended waiver (2026-09-23).
- Dispatch agents are named for the model and the effort (2026-09-23).
- Read-only reads of his own projects need no question; writes, builds, installs, pushes and device actions need their go (2026-09-23).
- Keep moving; never sit idle (2026-09-22).
- A launch plan exists and is accepted; its open decisions are his (2026-09-22).
- Kerd's readers are on desktops and laptops (2026-09-21).
- A page correction ships without a bump when the installed plugin is byte-identical; a change to what installs gets its own version and note (2026-09-21, 2026-09-20).
- Intersect is this machine's diagram default, on white paper for every Kerd user; the Kerd look stays saved as the site's look; after a diagram-design update, reload `intersect.md` (2026-10-15, 2026-10-16; 0.186.0).
- The site is published on Vercel from the repository root (2026-09-21).
- The ladder and the tiered risk ledger are retired (2026-09-19).
- What is published is the product, not how it was made; sketchbooks stay local (2026-09-19).
- The release history stays in the README; `CHANGELOG.md` carries a copy (2026-09-19).
- Every report has one shape; at the end of a build, bring one decision (2026-09-19).
- Claude Code's Agent view stays on: `/exit` detaches, he quits with Ctrl-C there (2026-09-25; 0.160.0).
Still governing from 2026-09-18: rehearsal is organic and the concert executes to a score and a goal; always be delivering; Conductor owns the sketchbook; rolling is per batch.

**Not yet ruled, and it is Anthony's:** where and when to announce.

**Team:** Claude owns build and release. Since 0.193.0 reviews go to fresh reviewers from the other provider through Agent, not to a standing partner; four fresh Codex rounds reviewed 0.193.0 (Hold 4, 4, 2, then Safe). On his yes 2026-11-14 11:55-11:56, all 12 stale bindings (`codex-tui` among them) and the test leftovers `route-test-1112` and `stall-test-1112c` were retired (set aside in `.git/kerd-agent/partners-retired/`, recoverable); only `codex-review-1108` (a one-off review) remains. Fresh reviewers are one-off workers (`review-0198-r1`…`r9`; `cos-design-review-1120`, `-r2`), not bindings. Anthony's chief of staff, Cosplay's Claude session (`cosplay-b1` on 2026-11-20; names change), sends requests and relays his decisions by cross-session message; a relayed approval covers what he said, never a push or release by itself. A relayed "y" is not enough for Codex to install or build; the go must be his, in its window. Routing: no role designation saved; `kerd-b5-review` still carries an unadopted 2026-09-25 handoff.

**Standing:** a peer session cannot authorize a push. `.env` at the repo root holds Anthony's TypeSafe key and is git-ignored; never print or commit it, and never serve the repository root over the network (previews serve `site/` only).

**Urgent or imminent risks:** none recorded in Kerd's active records at this Out.

**Kept out of Git by instruction, exact paths; name each with `--preserve` at every save:**
`kerd-laptop-result.patch` (2026-09-09); `docs/guide/reference-from-readme.md` (2026-09-19);
`docs/work/jev-trial/review_results.json` (2026-09-22). They exist on the Mac Studio only.

**Working notes live in the private vault:** `notes:<work>/work.md` under `~/eolas/vault/kerd/work/` (private repo `anthonymaley/eolas`); history of the move in `docs/decisions.md`.

**His to delete:** the sealed `/private/tmp/e-*` eval folders from 2026-12-22 and 23, and 72 sealed `/private/tmp/e-*` eval folders from 2026-10-07 (`~/.cache/kerd-eval/gitbin` kept).

**Selected continuation (2026-12-24; proposed by Claude, not approved): agree a longer evening run on real Kerd work.** Claude picks three to six small pieces, each with examples of what right looks like and a closed list of changes (first candidates: the "Lighter start" leftovers 1 to 3 in TODO Now), shows him the plan, and stops there; the run starts only on his yes to that plan, and its results stay on its own branch. Pending question: none. Why: long runs without him are the goal he set for this work, and only one hour has been seen.
Beside it (proposed): Kerd's weekly review (due, last 2026-11-13), which shows what real use needs fixed; the website section on the "Needs you" status line and question bubbles (his yes 2026-12-12; draft shown to him before any push).
**His hands:** restart open Claude sessions to load 0.212.0; update Kerd in his Codex (last known 0.188.1); pass the records-format link to Euan; rule on the guard-refusal row and the records-push row in TODO Now.

**Branch:** `main` (0.212.0; `concert/all-models` merged fast-forward and kept, local only). Earlier branches and worktrees: `docs/context-archive/2026-12-24.md`. The public `plugin` branch is generated by `ship`; never commit to it by hand.

## Decided for you

- `TODO.md` was saved with the release's nine files, because the release step refuses unsaved changes. To change: nothing left to undo; say so if records should stay out of releases.
- The Codex package was published with 0.212.0, as the last four releases did. To leave it out next time, say "Claude Code only".
- The number stayed 0.212.0 after the failed first attempt, because it had never been published.

## For Kerd's next pickup (you can ignore this)

**Pickup reading set** (2026-12-24 evening): this file complete; `kivna/sessions/2026-12-24.md` (newest log); `notes:outside-the-repo.md`; `TODO.md` `## Now`. The next step also reads `skills/conductor/references/unattended-plan.md`. Deeper: `notes:all-models/work.md`, `docs/watch.md`, `docs/context-archive/index.md`, `docs/decisions.md`, `docs/backlog-archive.md`.

**Notes commit:** `2f2fc55c865dffe74a07a44bcbf7bc82fd5572fe` (pass as `--notes-commit`; vault repo root `~/eolas`, notes under `vault/`). The notes repo also holds apple-music's unsaved notes (not Kerd's); Kerd's notes were saved by name. Kerd's boundary check covers only `vault/kerd/work`.

**Measured** 2026-12-24 evening: 37,472 bytes, about 9,368 tokens (estimate, before this line), over the 8,000 target: TODO Now holds the SAM and proposal rows, kept whole as open work. Carried findings are all in the set. `read_args`:

```
["--record", "CONTEXT.md", "--file", "kivna/sessions/2026-12-24.md",
 "--file", "notes:outside-the-repo.md", "--section", "TODO.md", "## Now"]
```
