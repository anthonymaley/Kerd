# Context

## What This Is

Kerd — a Claude Code plugin of eight workflow skills: switch (session handoff and the boundary), conductor (rehearsal, then the concert: a sketchbook that becomes a score, players, a goal check), visuals, agent (Claude and Codex working together), tend, slainte, kivna and skriv. Cut: capturerequirements (v0.73.0), sherpa (v0.74.0), mode and all eleven modes/ files (v0.75.0), trim (v0.87.0), and on 2026-09-19 drive, lorg, interrogate and pair (v0.141.0) and the whole ladder of machine checks with its tiered risk ledger (v0.142.0).

## Where We Are

Older positions, selections and pickup sections: `docs/context-archive/index.md` (moved verbatim 2026-11-26; read the entry when this file lacks something an open item needs).

**Newest (2026-12-04 10:5x): token savings.** His ask at Switch In: "trying to optimize tokens better and wondering what we can do with kerd or caching tools" (weekly usage 91%, landing ~111% at the Sat 17:00 reset). Measured: Kerd instructions ~21k tokens per arrival, Conductor ~11k more on a pick. On his picker yes: the 30 watch rows moved verbatim from TODO Now to `docs/watch.md`; paper `docs/design/switch-in-slim.md`; build of its option 3 approved for after the reset (release his). Saved on this computer, not pushed (he approved no push). Sketchbook `notes:switch-in-slim/work.md`. Positions before this: `docs/context-archive/2026-12-04.md`.

Phase: 0.207.1 shipped; next, the slimmer Switch In build after the Sat 2026-12-05 17:00 reset; the stalled-projects design and the records-format spec wait beside it; the weekly review is due.

Codex users install with `codex plugin marketplace add anthonymaley/Kerd --ref codex` and `codex plugin add kerd@kerd-core`; update with `codex plugin marketplace upgrade kerd-core && codex plugin add kerd@kerd-core` (a running thread picks it up next turn). The branch is built by `tools/codex_release.py` (`--publish` appends, never force).

**Real use of the newest rules:** last scan 2026-10-12 (`notes:watch-scan-1012/work.md`); per-row verdicts live in TODO.md's Now.

**Release boundary: 0.207.1 shipped (2026-11-29 15:1x, on his 14:34 picker yes; main 5d69abaf, `plugin` 739bc42c, `codex` a1735037), 0.207.0 (2026-11-29 11:0x, on his 10:58 picker yes; main fd374568, `plugin` e6522cfb, `codex` 285b945f), 0.206.0 (2026-11-28 08:0x, on his 08:01 "y"; main 8dba619c, `plugin` aceb68bf), 0.205.0 (2026-11-27, main 752d793d, `plugin` 5bf1a91b, `codex` 17a50676) and 0.204.0 (2026-11-26, main d95d1bd4) before it; earlier: 0.203.1 shipped (2026-11-23 22:0x, on his 21:53 "y"; release commit c2d0f978, `plugin` 398e6813, `codex` 3d8aa7ae), before it 0.203.0 (2026-11-21 14:58, on his 14:49 "y"; main 52c6c479, `plugin` 081c7414, `codex` 1fd8388f), before it 0.202.0 (2026-11-21 11:29, on his 11:20 "y"; main 0cc9c445, `plugin` f2f13a1a, `codex` d2390573), before it 0.201.0 (2026-11-20 23:00, on his 22:57 "yy"; main 363b3ea6, `plugin` 420769c5, `codex` bd091403, installed here at 420769c5), before it 0.200.1 (2026-11-20 14:16, on his 14:13 "y"; main 05769806, `plugin` 4713ac2a, `codex` d0ff8a6b, installed here at 4713ac2a), before it 0.200.0 (12:1x, his 12:14 "y"; main cc66024a, `plugin` 0604285b) and 0.199.0 (2026-11-14 17:31, on his 17:06 "y"; main 6224b5ed, `plugin` 04c5dbc8, `codex` d3edb66f, installed here at 04c5dbc8), before it 0.198.0 (14:59, on his 14:58 "y"; main 29fb7aab, `codex` 9c3816fc); releases stay paused apart from the ones he asks for** (ruling below; the releases he lifted it for are in that ruling's case in `docs/decisions.md`). Unreleased on main since 0.175.1: Switch's eval graders read tool output in the trace (`notes:switch-eval-graders/work.md`).

**Parked, on trial or dropped, each with its own condition:** the guard false alarm is parked (2026-10-11 09:55, his "n" to fixing it; apple-music tag pushes go by hand with `!` when it fires; Backlog row); guard work stopped (2026-10-07 20:31; branch `fix/guard-unreadable-working-vault` 3dbcc28 local, unpushed): the next guard change waits for a real slip; rolling by hand at ~200k is on trial, the 200k plan parked (2026-09-27: "i want more data first"): don't build the plan until he asks (he rolls by hand at a break, status line `~/.claude/statusline-command.sh`; Kerd's chat roll stays at 50%; three hand rolls, no loss; `notes:rolling-session/threshold.md`); SAM and Aubel.app work is parked (2026-09-24: "delay any sam and auble work for now"): don't raise it until he does, except the SAM/Intersect records work he lifted it for on 2026-11-29 (records-format spec, then `pack`/`apply`, then his "one brain" talk with Euan; TODO Now) (the team note had his "y" 2026-09-23, not confirmed sent); launch step 2 is dropped (2026-09-25: "i dont. drop this"): don't raise or recommend it unless he does.

**Claude Code mods:** his band is the public `overtone` from Kerd's marketplace (`vault_path` = `~/eolas/vault`; rollback `~/.claude/mods/overtone`; off: `claude plugin disable overtone@kerd-marketplace`; `notes:overtone/work.md`, `notes:overtone-savvy/work.md`). Laptop bells on (backups `*.bak-bell`).

**Tend's stale-hook check worked once** (0.151.1, one headless run; not verified).

**Launch:** accepted plan `docs/design/launch-plan.md`; ready when someone other than Anthony carries real work in their own repo to its agreed result, unaided. Step 1: 3of3 uses Kerd in its own sessions; evidence read from them when he asks (`notes:launch-plan/work.md`). 3of3's own work is never Kerd's open work (2026-09-25: "we are mixing work"). Two teams already use Kerd: SAM and Aubel.app (2026-09-22).

**Site:** the orchestra look, live since 2026-10-12 (https://kerd-six.vercel.app/site/index.html): homepage hall plan, Capabilities, Examples, Docs; no version in the footer; every push deploys through Vercel's GitHub integration (one deploy arrived ~40 min late, 2026-10-14). Sketchbook `notes:homepage-redesign/work.md`.

**Rulings that govern the next work** (one line each; quotes and cases in `docs/decisions.md`, except the 2026-09-23 read-only-reads ruling and the 2026-11-26 no-deletion ruling, which have no case there yet):
- Commits carry only Anthony as author: no `Co-Authored-By: Claude` or other attribution line, in Kerd and its notes; published history is left alone (2026-11-30, his "y" 10:15).
- Every ask is one standalone bubble per waiting item (project, product words, window, Yes = / No =), a picker follows when he is choosing here, and an open question is restated as the same full bubble, never one line or "asked at"; no NEEDS YOU blocks (2026-11-29, his "i think we need better question prompts still" and "if there are choices, just show a picker"; 0.207.0; case `notes:question-rework/work.md`). This replaces 0.205.0's one-line restatement and marked endings (old line in `docs/context-archive/2026-11-29.md`).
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
- Conductor runs on Opus 5.5 at medium by default; Kerd advises session setup, never changes it (2026-09-24; 0.152.0).
- The explanatory and learning output styles are off on this machine (2026-09-24).
- Conductor builds with its own host's workers and the other provider reviews; a cross-provider builder is an approved exception, called a trial (2026-09-24; 0.151.0).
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

**His to delete:** 72 sealed `/private/tmp/e-*` eval folders from 2026-10-07 (`~/.cache/kerd-eval/gitbin` kept).

**Selected continuation (2026-12-04 10:56, his picker "Yes, after Saturday reset"): build the slimmer Switch In, option 3 of `docs/design/switch-in-slim.md`.** Conductor, on `concert/switch-in-slim` from main: Switch SKILL.md keeps shared rules plus a router; in.md splits into a ~3k common path with trigger-opened detail; the weekly-review date arithmetic moves into `prepare`; one fresh Codex review; a measured before-and-after of a real arrival. Start after Sat 2026-12-05 17:00. Stops before release: the release, and any push, are his. Why: the saving repeats on every arrival in every project and every turn after it.
Beside it (proposed): Kerd's weekly review (due since 2026-12-04, last 2026-11-13); the stalled-projects design paper (his 2026-11-30 pick). Also proposed: overtone's cache card becomes a context-weight readout (TODO Now).

**Branch:** `main` (0.207.1, shipped 2026-11-29; `concert/roll-check-quiet` merged fast-forward and kept, local only). Before it: `main` (0.207.0, shipped 2026-11-29; `concert/question-rework` merged fast-forward and kept, local only). Before it: `main` (0.206.0, shipped 2026-11-28; `concert/weekly-review-first` merged fast-forward and kept, local only). Before it: `main` (0.204.0, shipped 2026-11-26; `concert/start-point-size` merged fast-forward and kept, worktree removed). Before it: `main` (0.199.0, shipped). The public `plugin` branch is generated by `ship`; never commit to it by hand. `concert/round5-fixes` (worktree `~/development/product/Kerd-round5`) is merged into main (fast-forward) and kept. `concert/batch-1114` (worktree `~/development/product/Kerd-batch-1114`) and `concert/overnight-1113` are merged into main (fast-forward) and kept; so are `concert/review-routing`, `concert/route-repair`, `concert/openai-advice`, `concert/readme-guides`, `concert/prepare-scope` and `concert/pickup-recheck`.
Session logs: `kivna/sessions/` (newest `2026-12-04.md`).
Chief of staff: now `cosplay-64` (2026-11-30; was cosplay-3f 2026-11-29, cosplay-fb 2026-11-27, cosplay-32 and cosplay-a8 before).

## For Kerd's next pickup (you can ignore this)

**Pickup reading set** (2026-12-04): this file complete; `kivna/sessions/2026-12-04.md` (newest log); `notes:outside-the-repo.md`; `notes:switch-in-slim/work.md` (the next step's sketchbook); `TODO.md` `## Now`. The next step's sources: `docs/design/switch-in-slim.md`, `skills/switch/SKILL.md`, `skills/switch/references/in.md`, `skills/switch/references/in-detail.md`. Deeper: `docs/watch.md` (watch rows), `docs/context-archive/index.md`, `docs/decisions.md`, `docs/backlog-archive.md`.

**Notes commit:** `8c0bef20c57a3d3d77157d26703e4bd542f84b74` (pass as `--notes-commit`; vault repo root `~/development/home/eolas`, notes under `vault/`; saved on this computer, not pushed). Kerd's boundary check covers only `vault/kerd/work`.

**Measured** 2026-12-04: 39,369 bytes, about 9,843 tokens (estimate, before this line), over the 8,000 target (was 55,776 on 2026-11-30; the watch rows moved out). Carried phrases all in the set. `read_args`:

```
["--record", "CONTEXT.md", "--file", "kivna/sessions/2026-12-04.md",
 "--file", "notes:outside-the-repo.md", "--file", "notes:switch-in-slim/work.md",
 "--section", "TODO.md", "## Now"]
```
