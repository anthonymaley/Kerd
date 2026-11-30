# Context

## What This Is

Kerd — a Claude Code plugin of eight workflow skills: switch (session handoff and the boundary), conductor (rehearsal, then the concert: a sketchbook that becomes a score, players, a goal check), visuals, agent (Claude and Codex working together), tend, slainte, kivna and skriv. Cut: capturerequirements (v0.73.0), sherpa (v0.74.0), mode and all eleven modes/ files (v0.75.0), trim (v0.87.0), and on 2026-09-19 drive, lorg, interrogate and pair (v0.141.0) and the whole ladder of machine checks with its tiered risk ledger (v0.142.0).

## Where We Are

Older positions, selections and pickup sections: `docs/context-archive/index.md` (moved verbatim 2026-11-26; read the entry when this file lacks something an open item needs).

**Newest (2026-11-29 15:1x): Kerd 0.207.1 is released: Switch In no longer shows a red "Error" when no roll is running.** His "fix 1 now" 12:16 (item 1 of the 11:1x Out box); release on his picker yes 14:34. `roll_status.py` ends the normal no-record case with exit 0 and "No Roll run recorded for this worktree."; unreadable, dangling-symlink or unknown state stays nonzero and is never read as no run; a dangling chat marker reads "could not be checked". Two fresh Codex reviews (Hold 2, Hold 1; all fixed; the last fix not re-reviewed). Ship: main 5d69abaf, CI 46305185927 passed, plugin 739bc42c, codex a1735037 (ls-remote checked; ship's exit code not captured). Sketchbook `notes:roll-check-quiet/work.md`. Same sitting: SAM/Intersect's note (Euan: Kerd as the built-in chief of staff behind Intersect's Conductor; six needs) and SAM's reply, pasted by him; Kerd's view drafted in chat (no fork; records format as the contract; pin a version; `pack`/`apply`; "one brain" needs his talk with Euan); his yes put three rows in TODO Now and lifted the SAM pause for this work only. The draft reply was his to send; nothing sent by Kerd.

**Earlier (2026-11-29 11:0x): Kerd 0.207.0 is released: every question is a clear bubble, with a picker when he is choosing.** His asks relayed by his chief of staff cosplay-3f: 09:32 "i think we need better question prompts still" (a Krutho "▌ STILL NEEDS YOU: Mac credentials owe the automatic delivery receipt…" he had no clue about), 09:45 "the question needs to be clear, if there are choices, just show a picker". Picked at Switch In 09:4x; build go 09:5x; release go 10:58 (all in this window, by picker). Each waiting item ends a turn as one standalone bubble (project, product words, window, Yes = / No =), the native picker follows when he chooses here, restatements are the full bubble, NEEDS YOU / STILL NEEDS YOU blocks gone; quiet scheduled checks carry the bubble with no picker; a question still waiting shows at Switch In with an "Answer:" picker option. Four fresh Codex reviews (Hold 5, 3, 4, 5; all fixed; r4's fixes not re-reviewed, on his release yes). Ship exit 0 (main fd374568, CI 46282014205, plugin e6522cfb, codex 285b945f; verified with ls-remote). His `~/.claude/CLAUDE.md` "Asking me" already says the same (updated 2026-11-29). cosplay-3f told. Sketchbook `notes:question-rework/work.md`, view `notes:question-rework/before-after.png`. The 0.205.0 block moved to `docs/context-archive/2026-11-29.md`.

**Earlier (2026-11-28 08:0x): Kerd 0.206.0 is released: the weekly review comes first when it is due.** Chosen at Switch In 2026-11-27 17:1x ("Yes — weekly reviews"). Finding (read-only, Claude transcripts since 11-08): Bree, Klar and Dinner Tonight had no sitting since the review existed; in Seinn, Leru, Toyota Sensei and Cosplay 34 arrivals showed the line 32 times, offered it in the picker 4 times, recommended it 0 and he picked it 0, because it led only when nothing else could move. His reply to a 14-day proposal: "its not a weekly review if its 14+ days overdue, thats almost monthly"; revised proposal approved "y" 19:23. Rule (Switch in.md "When the review leads"): due every 7 days from the newest review (or, never run, the oldest dated session log); recommended ahead of everything when no session log is dated on or after the latest due day; otherwise an Open work line and always a picker option; dates only, the same-day double recommendation accepted. Three fresh Codex reviews (Hold 4, Hold 1, Safe); check 3/3 (1,733 tests); release on his "y" 2026-11-28 08:01: ship exit 0 (main 8dba619c, CI 46147547350, plugin aceb68bf, codex at 8dba619c; loads on restart). View `notes:start-point-size/weekly-review-before-after.png` (its heading still says "not built"). Sketchbook `notes:start-point-size/work.md` "Side finding".

Phase: 0.207.1 shipped (quiet roll check); next, the design so ordinary decisions do not stall projects (his pick 2026-11-30); then the records-format spec for SAM/Intersect; the portal-links paper waits beside it; then the invited round, whose who and when are his.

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

**Selected continuation (2026-11-30 10:27, chosen by him in the picker: "Yes, design first"): a design paper for ordinary decisions that should not hold a project for hours.** Claude writes it in Conductor, in his paper template, after checking the three code-read reasons cosplay-64 relayed against 0.207.1; it compares the routes, doing nothing included, and starts from 0.207.0 making a picker the rule for every choice. Pushes, releases, installs, live changes, spend, and permission or guard prompts stay his. Stops at the paper for his decision: nothing is built or released. Why: every project that restarts on 0.207.x gets the picker rule. The request is the first TODO Now row.
Beside it: the records-format spec for SAM/Intersect (his 2026-11-29 pick, now second; its scope is in TODO Now and `docs/context-archive/2026-11-30.md`); proposed, the portal-links and paper-template paper. Kerd's weekly review (last 2026-11-13) leads at its next due day, 2026-12-04.

**Branch:** `main` (0.207.1, shipped 2026-11-29; `concert/roll-check-quiet` merged fast-forward and kept, local only). Before it: `main` (0.207.0, shipped 2026-11-29; `concert/question-rework` merged fast-forward and kept, local only). Before it: `main` (0.206.0, shipped 2026-11-28; `concert/weekly-review-first` merged fast-forward and kept, local only). Before it: `main` (0.204.0, shipped 2026-11-26; `concert/start-point-size` merged fast-forward and kept, worktree removed). Before it: `main` (0.199.0, shipped). The public `plugin` branch is generated by `ship`; never commit to it by hand. `concert/round5-fixes` (worktree `~/development/product/Kerd-round5`) is merged into main (fast-forward) and kept. `concert/batch-1114` (worktree `~/development/product/Kerd-batch-1114`) and `concert/overnight-1113` are merged into main (fast-forward) and kept; so are `concert/review-routing`, `concert/route-repair`, `concert/openai-advice`, `concert/readme-guides`, `concert/prepare-scope` and `concert/pickup-recheck`.
Session logs: `kivna/sessions/` (newest `2026-11-30.md`).
Chief of staff: now `cosplay-64` (2026-11-30; was cosplay-3f 2026-11-29, cosplay-fb 2026-11-27, cosplay-32 and cosplay-a8 before).

## For Kerd's next pickup (you can ignore this)

**Pickup reading set** (2026-11-30): this file complete; `TODO.md` `## Now` (the stalled-projects request is its first row); `kivna/sessions/2026-11-30.md` (newest log); `notes:outside-the-repo.md`. The next step's sources: `skills/conductor/references/journey.md` ("Question surface and host adaptation", "Restate, don't repeat"), `skills/conductor/references/work-record.md` (queue and asks tables), `skills/switch/scripts/cos.py`. Deeper: `kivna/sessions/2026-11-29.md`, `notes:question-rework/work.md`, `docs/context-archive/index.md`, `docs/decisions.md`, `docs/backlog-archive.md`.

**Notes commit:** `e93a9a6b1e54bc300e05d7e7ef8585431c54a674` (pass as `--notes-commit`; vault repo root `~/development/home/eolas`, notes under `vault/`). The vault also holds other projects' unsaved notes (not Kerd's; left untouched); Kerd's boundary check covers only `vault/kerd/work`.

**Measured** 2026-11-30: 55,776 bytes, about 13,944 tokens (estimate, before this line), over the 8,000 target; TODO `## Now` is the largest part. `cos.py` stays out of the set (over the per-source cap); read it during the design work. Carried phrases all in the set. `read_args`:

```
["--record", "CONTEXT.md", "--file", "kivna/sessions/2026-11-30.md",
 "--file", "notes:outside-the-repo.md", "--section", "TODO.md", "## Now"]
```
