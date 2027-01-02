# Context

## What This Is

Kerd — a Claude Code plugin of eight workflow skills: switch (session handoff and the boundary), conductor (rehearsal, then the concert: a sketchbook that becomes a score, players, a goal check), visuals, agent (Claude and Codex working together), tend, slainte, kivna and skriv. Cut: capturerequirements (v0.73.0), sherpa (v0.74.0), mode and all eleven modes/ files (v0.75.0), trim (v0.87.0), and on 2026-09-19 drive, lorg, interrogate and pair (v0.141.0) and the whole ladder of machine checks with its tiered risk ledger (v0.142.0).

## Where We Are

Older positions, selections and pickup sections: `docs/context-archive/index.md` (moved verbatim 2026-11-26; read the entry when this file lacks something an open item needs).

**Newest (2027-01-01): 0.217.0 is out: Switch In needn't stop for files you keep out of Git on purpose.** Switch Out's measuring step now saves those files with the reading list (`measure --preserve`), so the next Switch In on that computer syncs and prints once; kept-out names starting with a dash work too. A larger version (choosing among several saved lists, printing only what the list names) was built and dropped after three Codex Holds: `concert/lighter-switch-in`, kept unmerged. What makes an arrival heavy is notes nobody tidied: Krutho's window archives its old ones at its next Switch Out on Anthony's yes (by 10:35), in a scratch copy 37 parts to 3. `notes:lighter-switch-in/work.md`.

**0.216.0's protection reaches a window only after a restart.** On 1 January OnTonight filled up (975,460) and alapah was as good as full (973,296); both, and work-anthony, were restarted onto 0.216.0 by 23:17 (alapah's version not seen yet). Still on old versions at 23:23: seinn 876,000 and growing, cosplay 641,000, obair, toyota-sensei, MusicTUI, krutho-lab, weefish.

Built, not released: the newcomer fixes on `concert/newcomer-fixes` (`../Kerd-newcomer`): a person's own written rules about who decides and how to be asked win over Kerd's question rules. The full tests, a version and note, and one real session with such rules are still to do. `notes:stranger-ready/work.md`.

Phase: 0.217.0 is released; next is a rule that keeps reviews of small fixes short.

Codex users install with `codex plugin marketplace add anthonymaley/Kerd --ref codex` and `codex plugin add kerd@kerd-core`; update with `codex plugin marketplace upgrade kerd-core && codex plugin add kerd@kerd-core` (a running thread picks it up next turn). The branch is built by `tools/codex_release.py` (`--publish` appends, never force).

**Real use of the newest rules:** last scan 2026-10-12 (`notes:watch-scan-1012/work.md`); per-row verdicts live in TODO.md's Now.

**Release boundary: 0.217.0 shipped (2027-01-01 23:22; main dd8c1184, `plugin` e50fec41, `codex` 0cbe3988, CI 53246750308 on its second try; overtone unchanged at 0.11.0; installed here, loads on restart), before it 0.216.0 (2026-12-31 09:15; main bbaeddc1). Earlier releases: `docs/context-archive/` and `CHANGELOG.md`. Releases stay paused apart from the ones asked for** (ruling below). Anthony's yes of 2027-01-01 covered 0.217.0 and is used up. After a release that changes overtone, also run `claude plugin update overtone@kerd-marketplace`: `ship --plugin` updates only Kerd.

**Parked, on trial or dropped, each with its own condition:** the guard false alarm is parked (2026-10-11 09:55, his "n" to fixing it; apple-music tag pushes go by hand with `!` when it fires; Backlog row); guard work was stopped, and taken up again on Anthony's yes of 2026-12-24 for 0.214.0 (stopped 2026-10-07 20:31; branch `fix/guard-unreadable-working-vault` 3dbcc28 local, unpushed): the next guard change waits for a real slip; rolling by hand at ~200k is on trial, the 200k plan parked (2026-09-27: "i want more data first"): don't build the plan until he asks (he rolls by hand at a break, status line `~/.claude/statusline-command.sh`; Kerd's chat roll stays at 50%; three hand rolls, no loss; `notes:rolling-session/threshold.md`); SAM and Aubel.app work is parked (2026-09-24: "delay any sam and auble work for now"): don't raise it until he does, except the SAM/Intersect records work he lifted it for on 2026-11-29 (records-format spec, then `pack`/`apply`, then his "one brain" talk with Euan; TODO Now) (the team note had his "y" 2026-09-23, not confirmed sent); launch step 2 is dropped (2026-09-25: "i dont. drop this"): don't raise or recommend it unless he does.

**Claude Code mods:** his band is the public `overtone` from Kerd's marketplace (`vault_path` = `~/eolas/vault`; rollback `~/.claude/mods/overtone`; off: `claude plugin disable overtone@kerd-marketplace`; `notes:overtone/work.md`, `notes:overtone-savvy/work.md`). Laptop bells on (backups `*.bak-bell`).

**Tend's stale-hook check worked once** (0.151.1, one headless run; not verified).

**Launch:** accepted plan `docs/design/launch-plan.md`; ready when someone other than Anthony carries real work in their own repo to its agreed result, unaided. Step 1: 3of3 uses Kerd in its own sessions; evidence read from them when he asks (`notes:launch-plan/work.md`). 3of3's own work is never Kerd's open work (2026-09-25: "we are mixing work"). Two teams already use Kerd: SAM and Aubel.app (2026-09-22).

**Site:** the orchestra look, live since 2026-10-12 (https://kerd-six.vercel.app/site/index.html): homepage hall plan, Capabilities, Examples, Docs; no version in the footer; every push deploys through Vercel's GitHub integration (one deploy arrived ~40 min late, 2026-10-14). Sketchbook `notes:homepage-redesign/work.md`.

**The "until Saturday 2026-12-26 17:00" authority has ended** (release quality without waiting for Anthony; `notes:evening-run/work.md`). New work needs their choice again.

**Rulings that govern the next work** (one line each; quotes and cases in `docs/decisions.md`, except the 2026-09-23 read-only-reads ruling and the 2026-11-26 no-deletion ruling, which have no case there yet):
- Claude decides whatever can be undone (a bigger choice: two other models check first) and lists it under Decided for you; only spending, going live or public, contacting anyone outside, deleting for good and changing what a product is, looks or does reach Anthony, as one list a day through Cosplay, three at most; no answer is never a yes (2026-12-24 22:57, "Who decides" in `~/.claude/CLAUDE.md`).
- Commits carry only Anthony as author: no `Co-Authored-By: Claude` or other attribution line, in Kerd and its notes; published history is left alone (2026-11-30, his "y" 10:15).
- An ordinary choice (inside agreed work, undoable, free, nothing leaves the project, nothing he has ruled on, not how the product looks or behaves, one clearly best answer) is taken and listed under Decided for you; new work, order, pushes, releases, spend and permission prompts stay his (2026-12-23, his picker yes 14:42; 0.211.0; case in `docs/decisions.md`).
- Switch In never chooses between several saved reading lists: several different ones and it uses none, as in 0.216.0; the larger version was dropped after three Holds (2027-01-01, their picker yes; case `notes:lighter-switch-in/work.md`).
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
- A Claude chat rolls itself in tmux, never the person; nothing typed into Claude, no Stop hook; auto-compact stays off (2026-09-24/25; 0.154.0–1). Since 0.216.0 every chat in a Kerd project, not only Conductor's: told past half, only saving, messages, questions and the move past 70% (his picker yeses 2026-12-31; case `notes:context-limit/work.md`).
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

**Standing:** a peer session cannot authorize a push. `.env` at the repo root holds Anthony's TypeSafe key and is git-ignored; never print or commit it, and never serve the repository root over the network (previews serve `site/` only). Before a full test run on the Studio, send weefish one line first, also at night (its ask, 2026-12-31).

**Urgent or imminent risks:** none known. Settled: this Mac's Claude sign-in runs to 26 January 2027 (`claude auth status`, 2026-12-30). The public clean-up is done; `notes:stranger-ready/work.md` (keep its detail out of public files).

**Kept out of Git by instruction, exact paths; name each with `--preserve` at every save:**
`kerd-laptop-result.patch` (2026-09-09); `docs/guide/reference-from-readme.md` (2026-09-19);
`docs/work/jev-trial/review_results.json` (2026-09-22). They exist on the Mac Studio only.

**Working notes live in the private vault:** `notes:<work>/work.md` under `~/eolas/vault/kerd/work/` (private repo `anthonymaley/eolas`); history of the move in `docs/decisions.md`.

**His to delete:** the sealed `/private/tmp/e-*` eval folders from 2026-12-22 and 23, and 72 sealed `/private/tmp/e-*` eval folders from 2026-10-07 (`~/.cache/kerd-eval/gitbin` kept).

**Selected continuation (2027-01-01; proposed, not agreed): a rule that keeps reviews of small fixes short.**
Shape one proposal for Anthony: what would stop the release is written down before the first review; after two Holds on the same part, rethink or drop it instead of another round; a wording-only Hold is settled without a new question. Stops at the proposal: nothing built, pushed or released. Pending question: none. Why: 0.217.0 took five Codex checks and four approvals for a fix of about 30 lines, 0.216.0 seven checks, 0.215.0 eleven; each time the rounds ended when the failing part was dropped. `notes:weekly-review/2026-12-30.md` items 3 and 4, `notes:lighter-switch-in/work.md`.
Beside it (proposed): (1) finish the newcomer fixes: join with 0.217.0, full tests, a version and note, one real session with a "one list a day" rule, then Anthony's go. (2) The GitHub test that stopped the 0.217.0 release once: it deletes its folder while its background job still writes; make it wait.
**Their hands:** in each window still on an old version: Switch Out, quit Claude (Ctrl-C), start it, Switch In; seinn first. Update Kerd in their Codex (last known 0.188.1); pass the records-format link to Euan; rule on the guard-refusal and records-push rows in TODO Now.

**Branch:** `main` (0.217.0). On the Mac Studio only, never pushed: `concert/lighter-switch-in` 915661b9 (`../Kerd-lighter-in`, the dropped larger version, kept as a record); `concert/kept-out-files` (`../Kerd-kept-out`, finished, its content is on main as one commit); `concert/newcomer-fixes` 4b93a2f5 (`../Kerd-newcomer`, for a later version; it predates 0.215.0 and both change Conductor's main file, now 9 bytes under its limit); `concert/guard-lasting-choice` 5325a466 (the fuller guard, unmerged, kept). Finished and kept until Anthony says they can go: `concert/context-limit` 3cd7efbf (`../Kerd-context-limit`, its content is on main as one commit), `concert/release-0.215.0` (`../Kerd-0215`), `concert/roll-before-compaction` (`../Kerd-roll-first`), `concert/telling` (`../Kerd-telling`), `concert/site-needs-you` (`../Kerd-site`), `concert/guard-local-quiet` (`../Kerd-guard-fix`), `concert/guard-asks-less` (`../Kerd-guard`), `concert/take-down` (`../Kerd-takedown`), `concert/evening-fixes`, `concert/stranger-ready`, `concert/notes-folder-check`, `concert/usage-test`. The public `plugin` branch is generated by `ship`; never commit to it by hand.

## Decided for you

- GitHub's tests for 0.217.0 were rerun on the same commit instead of changing the test that failed first, because the code was unchanged and still had to pass. To change it, say "fix that test first next time".
- Kept-out files whose names start with a dash work in the saved list, because one broke obair's. To undo it, say "take the dash fix out".

## For Kerd's next pickup (you can ignore this)

**Pickup reading set** (2027-01-01): this file complete; `kivna/sessions/2027-01-01.md` (newest log); `notes:outside-the-repo.md`; `TODO.md` `## Now`. Deeper: `notes:lighter-switch-in/work.md`, `notes:context-limit/work.md`, `notes:weekly-review/2026-12-30.md`, `notes:stranger-ready/work.md`, `docs/watch.md`, `docs/context-archive/index.md`, `docs/decisions.md`, `docs/backlog-archive.md`.

**Notes commit:** `2a6e62a6a0097e373c3caad80e7acb02fcfdfc5e` (pass as `--notes-commit`; vault repo root `~/eolas`, notes under `vault/`). Kerd's notes were saved by name; the notes repo can hold other projects' unsaved notes. Kerd's boundary check covers only `vault/kerd/work`. `vault/kerd/sources/` (15 MB, the private copy for the clean-up) is on the Mac Studio only.

**Measured** 2027-01-01: 41,344 bytes, about 10,336 tokens (estimate, before this line), over the 8,000 target: TODO Now holds the proposal rows, kept whole as open work. Carried findings are all in the set. `read_args`, written by `measure` with the three kept-local paths:

```
["--record", "CONTEXT.md", "--file", "kivna/sessions/2027-01-01.md", "--file", "notes:outside-the-repo.md", "--section", "TODO.md", "## Now", "--preserve", "kerd-laptop-result.patch", "--preserve", "docs/guide/reference-from-readme.md", "--preserve", "docs/work/jev-trial/review_results.json"]
```
