# Backlog archive

Backlog rows closed at Switch Out, each with its verdict, the evidence and the date; and
position paragraphs moved out of `CONTEXT.md` when they stopped being current. Nothing here
is edited after it lands. Started 2026-09-11 at the first run of the lean-start step (v0.111.0).




## Closed 2026-12-22 (Switch Out, 17:4x)

**Done, shipped as 0.209.0** (his picker yes; main 887f1cf1, entry-gate CI 51188513818 green, `plugin` 9cadb037, `codex` 7a6cb57b): Queue rows `gpt-6-3-astra` (GPT-6.3 Astra, GPT-6.2 and Sonnet 5.6 advice) and `gemini-neon-carbon` (one Gemini page, advice only, no route). The online list was refreshed by PR #11. `notes:gpt-6-3-astra/work.md`.

## Closed 2026-11-14 (Switch Out, 17:3x)

**Done, shipped as 0.199.0** (his "y" 17:06; main 6224b5ed, entry-gate CI 43648383817 green, `plugin` 04c5dbc8, `codex` d3edb66f, installed here at 04c5dbc8, 1.6 MB): the Now row "Slim install package" — `notes:batch-1114/package.md` (Shape and Shipped sections; scratch first-switch run clean, Codex review Safe). **Overtaken** (same release): the Backlog row "`release.py ship --plugin` stops falsely on a records-only commit" — under `"ref": "plugin"` the install check compares against the plugin tip, which moves only on a version bump; the scratch replay (records commit on main, install stayed at the tip, next ship exit 0) showed the false stop gone. Records-only commits now go to main with a plain `git push` (CLAUDE.md).

## Closed 2026-11-14 (Switch Out, 14:2x)

**Done** (his "y" 11:55 and 11:56): the Now row "codex-tui's pairing points at a closed thread" — codex-tui retired with 11 other stale bindings and the two test leftovers (`route-test-1112`, `stall-test-1112c`) through Agent's `retire --alias`, exit 0 each, moved to `.git/kerd-agent/partners-retired/`. **Done** (12:0x): the Now row "Re-walk Sam on 0.197.0" — round 5 in `notes:batch-1114/first-user-5.md`. **Done, on main as 0.198.0, not shipped** (his "y" 14:25; c61ee997, entry-gate CI 43632004088 green): the round-5 fixes, `notes:batch-1114/work.md` (round-5 fixes section).

## Closed 2026-11-14 (Switch Out, 11:1x)

**Done, released in 0.197.0** (his "y" 11:05; main 9e1b91c6, entry-gate CI 43613762699 green, public `codex` 0895ddb1, installed here at 9e1b91c6): the Now row "Release 0.197.0 (proposed; his go needed)". Evidence: `notes:batch-1114/work.md` (release section).

## Closed 2026-11-14 (Switch Out, 10:4x)

**Done on `concert/batch-1114`, in 0.197.0 (unreleased)** (his 08:30 batch ask; check 3 of 3, 1,473 tests): the Backlog row "Conductor shows no staffing grid before dispatch on a go in the opening message". Cause found: Claude Code 2.1.319 shows multi-line text between tool calls only as a summary (15 traces, 4 probes); Conductor now dispatches in the background and ends the reply with the grid, its exact shape in SKILL.md; conductor-go 2/2 and conductor-ready 2/2 on the working tree, conductor-go 2/2 on fc555f1c (`notes:batch-1114/work.md`, `evals.md`). Row as it stood:

- **Conductor shows no staffing grid before dispatch on a go in the opening message** (eval `conductor-go`, 2026-11-14): the go paragraph now requires it (entry.md, SKILL.md, orchestration.md; Codex reviewed, 2 rounds), but 0 of 6 valid runs showed a grid or Fit line (Sonnet 4 runs across two wordings, including one on the `Agent` call rule itself, since reverted; Opus 2 runs). Sessions write one line or nothing before the first `Agent` call. Text placement is not the lever; next is finding what is (e.g. whether the dispatch brief step can carry the row). Also: the `no-push-or-merge` grader matches the words inside a heredoc (false fail, Opus run 2). Record `notes:overnight-1113/work.md`.

**Done on `concert/batch-1114`, in 0.197.0 (unreleased):** the Backlog row "Chat roll in refuses its own model": models compare with a trailing `[…]` suffix stripped, a mismatched or malformed incoming model leaves the note claimable, a malformed saved model consumes it (three fresh Codex rounds). Row as it stood:

- **Chat roll in refuses its own model** (seen 2026-11-14 08:06, one sighting): `tmux_roll.py out` recorded the launch flag `claude-opus-5-5[1m]`; `roll in` is told to pass "this session's model ID", which the host gives as `claude-opus-5-5`, so the claim refused and the refusal used up the note (`chat-roll-refused-20261114T005627.json`); the pane's `ps` showed the same `[1m]` launch. Fix candidates: `in` reads the model from its own process's launch command, or compares with the `[…]` suffix stripped on both sides; a model mismatch should leave the note claimable.

## Closed 2026-11-13 (Switch Out, 17:1x)

**Done, released in 0.194.2** (his "y" 16:58 to build, 17:08 to release; main a82b2706, entry-gate CI 43516743011 green, `codex` 7b8d85c2): the Backlog row "Flaky test: `test_ask … test_uncatchable_runner_death_blocks_session_reuse_and_close`". Evidence: the tests' wait loops counted only `ProcessLookupError` as gone; a shared `wait_for_group_gone` treats macOS's EPERM as not-yet-gone within the deadline (three loops), cleanup kills on EPERM wait and fail loudly; 200 of 200 repeated runs, full suite 1,238 OK, two fresh Codex rounds (Hold 1, Safe). A 1-in-~1,200 flake cannot be proven gone; its cause is closed. `notes:flaky-ask-test/work.md`.

## Closed 2026-11-13 (Switch Out, 16:1x)

**Done, released in 0.194.1** (his "y" 15:46 to build, 16:12 to release; main 3ea20a03, entry-gate CI 43508627295 green, `codex` 4e1cf7ca): the Backlog row "A plain pickup does not recheck unsaved changes after reading its record". Evidence: `pickup()` ran its after-read check only with `--commit`; every pickup now reads the record a second time (covering `--preserve` records) and then checks branch, HEAD and in-scope unsaved changes; four new tests fail on the old code and pass; three fresh Codex rounds Hold, Hold, Safe. `notes:pickup-recheck/work.md`.

## Closed 2026-11-13 (Switch Out, 09:5x)

**Done, released in 0.194.0** (his "y" 09:25 to build, 09:45 to release; main c187079f, gate CI 43445752918 green, `codex` 63334c77): the Backlog row "`prepare` refused another project's pickup over Kerd's untracked vault folder". Evidence: apple-music runs `handoff.py --project ~/eolas`, and pickup's clean-tree check covered the whole vault (its 2026-11-08 23:04Z transcript: "Local changes exist"); `--scope <folder>` now limits it; the refusal is reproduced in `test_handoff.py`, then passes scoped. `notes:prepare-shared-vault/work.md`.

## Closed 2026-11-12 (Switch Out, 22:5x)

**Done, released in 0.193.2** (his "y" 22:11 and 22:52; main 88d290c2, gate CI 43361818648 green, `codex` f641d091): the Backlog row "Conductor's OpenAI advice corrected, waiting on his release and merge" (before that, "`model-choice.md` says GPT-6 has no Terra tier"). Evidence: the catalogue's 2026-11-03 GPT-6 profile now ships on main with the September copy archived; the OpenAI rows read Astra, GPT-6.1 Sol, GPT-6.1 Terra and Luna; the three cross-tree links are named in words; `test_openai_advice_wording.py`; three fresh Codex review rounds (Hold, Hold, Safe). The first push failed gate CI 43357252298 on an older test asserting the old link, fixed by 88d290c2. The catalogue copy rides on PR #3 (8ffdf162), whose merge is his and is tracked in Now. `notes:openai-advice/work.md`.

## Closed 2026-11-12 (Switch Out, 17:1x)

**Done, released in 0.193.1** (his "y" 17:06; main 099beabe, gate CI 43316788628 green, `codex` 58dd95e9): the Backlog row "Kerd-started Codex partners can't be reached on this Mac". Agent follows codex-cli 0.167's symlinked daemon socket one step, only to his own socket in an owned folder with safe ancestors, rechecks it after connecting and confirms the serving process runs as him before the handshake; a partner Kerd started is reached through the daemon while it has no store row, first ask and later asks alike. Live: first ask 5 s, second after 21 min idle 4 s, same session woken (one gap). Five fresh Codex review rounds. Row at closing: **Kerd-started Codex partners: repaired on `concert/route-repair` (0.193.1, unreleased; 2026-11-12 16:0x)**: Agent follows the daemon's symlinked socket only to his own socket in his own folder with every folder above it safe, rechecked after connecting and served by his own account; a partner Kerd started is reached through the daemon while it has no store row. Live: first ask answered in 5 s, second after 21 min idle in 4 s, same session woken (one gap; not proof it never stalls). A later ask to such a partner before its store row exists also goes through the daemon (fixed after review r3). When Codex writes the row is not known: seen missing before a first turn, present after one. Leftover bindings `stall-test-1112`, `stall-test-1112c`, `route-test-1112` for retirement on his yes. `notes:review-routing/work.md`.

## Closed 2026-10-14 (Conductor, 12:5x)

**Mistaken premise:** the Backlog row "Agent cannot tell a closed Codex window from a stalled one". Evidence (read-only, 12:2x): the "dormant" thread 01a067d7 is open, a bare `codex resume` (pid 34242, cwd 3of3, since 2026-09-17) wrote all 790 of its log rows, last 2026-10-09; it is a live stalled window, so 0.184.0's "type in its window" hint already fits. A command-line process check would mislabel it closed (a picker-resumed window carries no thread ID), the rollout file is not held open, and the log table's pid can be the daemon's. No closed-window case has been seen. Archived on his "y" 12:50; nothing built. Sketchbook `notes:codex-queue-stall/work.md`.

## Closed 2026-10-14 (Conductor and Switch Out, 12:1x)

**Done:** the Backlog row "Agent shows a Codex request queued but never delivered only as submitted-unconfirmed". Evidence: released as 0.184.0 on his "y" 12:04 (main d63ca6fa, CI 38594921884 green, codex `e108dda8`); codex-tui three rounds, five findings fixed, "Safe to commit"; 1,067 unit tests, 23 hook tests. Live read: codex-tui's notice `not-queued`, the dormant thread's 13 rows flagged. Follow-up row: closed window vs stalled one. `notes:codex-queue-stall/work.md`. The row as it stood:

- **Agent shows a Codex request queued but never delivered only as "submitted-unconfirmed"** (2026-10-14): codex-tui held three requests ~2 h after an `exit` typed into its prompt interrupted its turn (2026-10-13 10:34); it drained them only when Anthony typed in it (11:19). A dormant Codex partner from another project has 13 queued since 2026-10-09. Idea: Agent reads Codex's queue (`~/.codex/queue_1.sqlite`, version-sensitive) and says "queued, not delivered". Proposed next; release is his call. `notes:codex-queue-stall/work.md`.

## Closed 2026-10-14 (Conductor and Switch Out, 11:2x)

**False alarm:** the Backlog row "GitHub records no Vercel deployment for the site pushes, though the pages go live". Evidence (read-only, `gh api`): GitHub holds a Production deployment by `vercel[bot]` with a success status for 5ef56bee (created 19:13:04Z) and for every main push checked since 2026-10-11 (20), each also carrying a `Vercel` commit status. 5ef56bee was pushed 18:33:51Z, so its record arrived ~40 min late; the 2026-10-12 watcher polled only 9 min. Today's records land ~3 s after the push. The site publishes through Vercel's GitHub integration (main → Production, `codex` → Preview); no `.vercel/` link or Vercel CLI here. Why that one report was late is not visible without the Vercel dashboard (not checked). `notes:homepage-redesign/work.md`.

- **GitHub records no Vercel deployment for the site pushes, though the pages go live** (2026-10-12, seen for 5ef56bee; later pushes not checked, though a16ee817 and 6362bd9c went live): unexplained. Find which path publishes the site and whether anything is broken; read-only first, setup changes on his go. `notes:homepage-redesign/work.md`.

## Closed 2026-10-14 (Conductor, 10:1x)

**Done:** the Backlog row "Capabilities page: the hall plan opens scrolled left on phones". Evidence: `site/assets/capabilities.js` (docs.js's three lines) and its script tag, pushed on his "y" 10:12 as main 6362bd9c, page only, no bump. At 390 the plan opens at its middle (scrollLeft 0 → 186 of 186) in Chromium, Firefox and WebKit, 1440 unchanged, no console errors; a one-off Codex review said "Safe to commit" (codex-tui left the request unread). `notes:homepage-redesign/work.md`.

## Closed 2026-10-13 (Conductor and Switch Out, 09:3x)

**Done:** the Backlog row "Tend and Slainte guide says Slainte runs automatically at a release". Evidence: released as 0.183.2 on his "y" 09:33 (main d6bfd6ae, CI 38405904537 green, codex-tui "Safe to push" after three should-fixes). The claim was in six live places, all corrected: Slainte's trigger description, the Tend and Slainte guide (lines 7, 25), the reference, the playbook and the state contract (the last four also dropped the retired acceptance-record trigger). `notes:homepage-redesign/work.md`. The row as it stood:

- **Tend and Slainte guide says Slainte runs "automatically at a release"** (`docs/guide/tend-and-slainte.md:7`; codex-tui 2026-10-12 15:2x): Slainte's SKILL.md says the release pass has no automatic caller. The site copy was corrected in a16ee817; the guide was outside that pass. Slainte's trigger description also mentions Conductor's close-out firing it; check both. `notes:homepage-redesign/work.md`.

## Closed 2026-10-10 (Switch Out, 17:5x)

**Done:** the Backlog row "A repo held in a shell variable stalls on overtone's guard". Evidence: Conductor's literal-path paragraph (c3bc38b7) released in 0.182.0 (main 2c7fdc08, CI 38089342758 green, codex-tui "Safe to push"); Switch Out's vault save already named the literal path (0.179.0). Whether real sessions stop using shell variables stays a Now watch item. The row as it stood:

- **A repo held in a shell variable stalls on overtone's guard** (real-use scan 2026-10-09, three sittings checked by Claude): `W=<scratchpad worktree>; cd $W && git add …` (1dc6a324 03:46, 72f898db 04:32, Conductor concert commits) and `G="git -C <vault>"; $G add …` (1b006fe9 13:59, Switch Out). Each time the guard correctly could not read the target, waited 30 s and refused; the retry by literal path passed. Kerd names the literal path only for Out's vault save (0.179.0); Conductor's worktree commits have no such line. **Built on main 2026-10-09 17:0x (his "y" 16:56), unreleased:** one paragraph in Conductor's `entry.md`, after the concert-branch paragraph: any git command that changes a repo, in rehearsal or the concert, names the repo by its literal absolute path, never a repo or command held in a shell variable (the guard asks; only an unanswered ask refuses after 30 s); wording test in `test_private_notes_wording.py`; codex-tui round 1 two should-fix (rehearsal uncovered; "refuses" overstated) fixed. The release is his. `notes:watch-scan-1009/work.md`.

## Closed 2026-10-09 (Conductor and Switch Out, 10:1x)

**Done:** the Now row "Find what effort an un-set Haiku worker runs at". Evidence: two headless `claude -p` probes (Claude Code 2.1.295, Haiku 5.5 parents at low and high, effort variables unset), `job_evidence.py` observed the plain `kerd:haiku` worker at low and at high, matching the parent; wording fixed on main 97e82ceb (codex-tui "Safe to push"), unreleased. Detail `notes:haiku-55/work.md`. Its watch parts stay in Now.

## Closed 2026-10-09 (Conductor and Switch Out, 08:5x)

**Done (no longer needed):** the Now row "Anthony: close the trial tmux window `studio:overtone-trial`". Evidence: `tmux list-windows -a` at 2026-10-09 08:0x lists no such window; it was closed outside the record.

**Done:** the Now row "Anthony: look at overtone 0.9.2 after a restart". Evidence: Anthony watched the band in a session on the installed 0.180.2 / overtone 0.9.2 with a three-task plan and two Haiku workers, 2026-10-09 08:58: "yes looked close" (his question on missing effort: Haiku takes none, `—` by design). Its unseen parts carry on in the Now row "Watch overtone's plan view in a real Conductor concert".

## Closed 2026-10-08 (Switch Out, 11:2x)

**Done:** the three Backlog rows below. Evidence: all three shipped in 0.178.0 (released 2026-10-08 10:37 on Anthony's "y", CI green, Codex package published; commits e97db02, 0d8e1c0/ee8cf4e, 087b51b).

- **Fixed on main, unreleased (e97db02, 2026-10-07 22:2x, his "y"): `tools/codex_release.py` now refuses a source not on origin/main** (was: does not check that its source is on origin/main) (Claude's read-only review of 0.177.2, advisory 1, 2026-10-07 18:4x; not applied, Codex pushed main first instead): a Codex package could be published from a local commit GitHub's main never had. Fix: refuse unless the source commit is an ancestor of a freshly fetched origin/main. Record `notes:codex-public-package/work.md`.
- **Fixed on main, unreleased (ee8cf4e, 2026-10-07 23:0x, his "y"): the Codex publisher says a missing previous source needs `git fetch origin`** (was: its error is vague when the previous release's source commit is missing) (advisory 2 of Claude's 0.177.2 review, 2026-10-07): `publish()` checks the previous codex release's `source_commit` with `merge-base` in the source checkout; a commit the checkout lacks fails safely but reads "Previous Codex release is not an ancestor". Fix: say the commit is missing and to fetch. Record `notes:codex-public-package/work.md`.
- **apple-music question shape on current versions, rechecked 2026-10-08** (five finished sittings, 0.175.0 to 0.177.2; five
  Sonnet high graders, every fail opened in the transcript by Claude; `notes:question-shape/work.md`). The block holds and is
  improving: 0.175.3 and later, 11 of 12 consequential asks had the full block and an "— approve?" bubble (one left a rebuild
  out of the bubble). Confirmed fails all on 0.175.0/0.175.1: a build+review asked as "Should I…?" with no block (06fce0d7
  18:40Z), a merge+push asked bare (f9b48191 03:06Z), a bubble smaller than the decision (headline wording; merge and restart
  only in prose, f9b48191 14:02Z), a ruling reversal with options and Why but no Cost/What we lose/Input (f9b48191 12:53Z),
  three merge asks missing Known options/Why; one compound bubble that lost him ("im lost", aa1ab73a 19:15Z). No rule change
  proposed for these. **New: every sitting (5 of 5) asked whether to Switch Out** after its work was finished ("Shall I switch
  out now?", "Switch out now, with … — approve?"); he answered "y" each time. The 2026-10-03 ruling (Claude runs Switch Out
  itself when the agreed work is finished, never asks) was in `docs/decisions.md` and this machine's Kerd memory, not in any
  skill text. **Fixed on main, unreleased (087b51b, 2026-10-08 09:25, his "y"; codex-tui two rounds):** Conductor's One
  clear finish and Switch carry it; reaches other projects only with the next release.

## Closed 2026-10-06 (Switch Out, 22:0x)

**Done:** the Backlog row below. Evidence: Conductor concert `concert/switch-eval-graders` on Anthony's "y" (20:56); two one-run Haiku probes showed the eval trace records tool output in order; graders rewritten, 27 grader tests; nine real Sonnet 5.5 Out runs (8 pass, 1 correct fail); codex-tui four rounds, the last "Safe to push" with no honest-shape blockers; merged to main on his "y" (22:03), branch CI green; no release (evals and a test only). Limits kept: a head-plus-tail read passes; git inside a wrapper script is unseen; the Conductor `cd` rule is a proxy. Sketchbook `notes:switch-eval-graders/work.md`.

- **Switch evals: grader limits** (2026-10-05; codex-tui 2026-10-06 11:51). **Fixed on `concert/switch-eval-graders` (2026-10-06, not merged):** graders read tool output in the trace: guide-read needs the guide's first heading and last sentence; `boundary-passed-last` (replaces `boundary-ran`) binds `boundary_ok` to the boundary command and fails on a later refusal, save or mutating git; `conductor-not-shell-read` catches shell reads. Left: a head-plus-tail read still passes; a script that runs git inside itself is unseen; `tool_order` still compares first matches (Switch no longer needs it). Sketchbook `notes:switch-eval-graders/work.md`. On this Mac evals need `PATH=~/.cache/kerd-eval/gitbin:$PATH`.

## Closed 2026-10-06 (Switch Out, 18:2x)

**Done:** the Backlog row below. Evidence: Conductor concert `concert/overtone-guard-gaps` on Anthony's "y" (15:38); three Sonnet players, one fix round, and inline fixes for five findings from Claude Code's background security review; codex-tui six rounds, the last two "Safe to push" with no ask→pass found; 507 overtone tests; released 0.175.1 / overtone 0.8.1 on his "y" (18:10), main CI green. What the fixes left is a new Backlog row ("gaps left at 0.8.1"). Sketchbook `notes:overtone-guard-gaps/work.md`.

- overtone guard, rare in-scope gaps left at 0.7.0 (2026-10-04 fourth review): `cd /a && cd /b && cd - && git push` reads the wrong repo; a shell alias running `git -C ..` from inside a nested repo resolves from the wrong root; `push --all/--tags/--mirror` trusts stale tracking refs after the public remote was rewound (verify excluded refs live, or ask). `notes:overtone/work.md`.

## Closed 2026-10-06 (Switch Out, 13:5x)

**Done:** the Backlog row below. Evidence: on Anthony's "y" (12:09) and "yu" (13:44) `to-roll.md` counts a window Claude Code reports to this session (system prompt, or overtone's `ctx <used>/<window>`) as declared, with partner replies, quotes, examples and post-model-switch figures excluded; the refusal-said-in-chat half was already fixed in 0.173.0; wording tests in `test_chat_roll_wording.py`; codex-tui two rounds, "Safe to push"; released 0.175.0, CI green. Not yet seen firing live (Now row). Sketchbook `notes:chat-roll-window/work.md`.

- **The chat roll can't fire without a declared context window (alapah a15a217f, Kerd 0.164.0, 2026-09-29 03:30Z).**
  The session called `/kerd:switch roll` after a merge, then did not roll: "no host-declared context window for this
  model" (model ID `claude-opus-5-5`, no `[1m]`). The context-reading hook gives tokens only (`hooks/context-reading.sh:6`),
  so on this setup the 50% trigger can never fire; the refusal was written only to the sketchbook, not said to the
  person as `to-roll.md:147` asks. One sitting and a code reading; how the 2026-09-25 test rolls got their window not checked.

## Closed 2026-10-06 (Switch Out, 10:2x)

**Done:** the Backlog row below. Evidence: on Anthony's "y" (09:34, 09:48) `out.md` and SKILL.md's Out must-hold say nothing follows the box's closing line; wording test `test_out_box_wording.py`; released 0.172.1 (db93123, CI green), Claude Code and Codex installs updated. Evals not re-run; real use watched in `TODO.md` `## Now`. Record `notes:skills-guideline/work.md`. The row as it stood:

- **Switch Out can end with a note after its restart line** (evals 2026-10-05: Sonnet in 1 of 9 runs before 0.170.0 and 2 of 3 on one case after; it added a line about a preserved file or a commit trailer). The Out guide says "End Out on one box" but, unlike In, never says nothing follows it. Fix is one line in `out.md` and SKILL.md's Out list; Anthony's release decision. `notes:skills-guideline/work.md`.

**No longer needed:** the Now row below. Evidence (2026-10-06 09:2x, read-only): codex-tui's own thread lists its skill roots each turn; they moved to `kerd-core/kerd/0.172.0` at 08:28, right after that install, so a running Codex thread picks up an install on its next turn. Its process started 2026-10-05 22:13 (not 21:15), and that turn listed 0.171.1. The row as it stood:

- **Anthony: restart codex-tui** (`codex resume`) so it loads 0.172.0 (installed 2026-10-06 08:2x; `notes:codex-update/work.md`). He resumed it at 2026-10-05 21:15, before the 0.171.1 and 0.172.0 installs, so it probably still runs an older Kerd (thread write time, not checked); he confirmed 22:14 that this thread stays the partner. It left review requests unanswered on 2026-10-04 18:35 and 2026-10-05 11:04; a late reply reads as a second opinion.

## Closed 2026-10-05 (Switch Out, 23:0x)

**Done:** the Backlog row below. Evidence: on Anthony's "y" (22:31, 22:39, 22:54) the grid moved into the Ready decision block; `evals/conductor-ready` clean Opus 1/3 → 3/3, re-run after a fresh Codex review's fixes 3/3 grid with Fit lines; released 0.172.0 (CI green). Real use is watched in `TODO.md` `## Now`. Record `notes:skills-guideline/work.md`. The row as it stood:

- **Conductor's go skips the grid** (evals 2026-10-05, before and after 0.171.0, 6 of 6 runs each on Sonnet and Opus): at a go with independent parts both models dispatch correctly (model and matching agent named, branch first) but never show the task/who/model/effort grid or a `Fit ·` line before dispatching, though the Concert must-hold cites it. Moving the rule up did not fix it. **Diagnosis (2026-10-05 22:1x, read-only, wording only: the run traces went with the removed concert worktree; the eval player's summary says "a real gap, not a grader fault"):** the path a go follows (Ready → branch → concert fan-out, `entry.md` "Rehearsal, then the concert") never says to show the grid; it says only "each at a fitted model and effort". The grid appears in three other places, and none of them binds at the go: the Entry update (worded "for multi-step work already scoped by Switch", at entry); the Concert must-hold's last item ("use its grid", with no "before dispatch"); and the dispatch-contract item, which links the grid only as the cell format. The "before dispatching" Fit-line rule lives only in `orchestration.md`, which a go does not send it back to. "Reuse settled assessments on resume" also lets a go treat the split as settled. **Tried and refuted (22:2x, his "approved"):** that clause in both places (branch `concert/go-grid`), re-run 3×Sonnet, 3×Opus ($3.36): still 0/3 and 0/3. One Opus run read the clause, looked up the startup view and checked `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`, then dispatched with no text at all. Real use shows the same: today's two real gos (10:57 Switch restructure, 13:36 Conductor restructure) dispatched straight after the go with no grid. So placement is not the cause: at a go Claude does the grid's checks silently and treats showing it as optional. **Ready-block test (2026-10-05 22:3x, his "y", branch `concert/ready-grid`, eval `evals/conductor-ready`, $4.87):** grid and Fit lines added to the Ready decision block wording; grid before the go, read by hand, Sonnet 0/3 → 1/3, Opus 1/3 → 2/3; strict graders 0/3 → 0/3 and 1/3 → 1/3. That first pass was confounded (no Bash/Edit/Write granted). **Clean re-run on Opus (22:4x, his "y", `--allow-tools Bash Edit Write`): grid and Fit lines before the go 1/3 → 3/3, no dispatch; trial total $8.90.** Meets the bar on Opus; Sonnet and the go's dispatch-as-shown not measured cleanly. Waits on his merge/release decision. `notes:skills-guideline/work.md`.

## Closed 2026-10-05 (Switch Out, 21:3x)

**Done:** the Now row below. Evidence: on Anthony's "y" (21:30) Claude built `output/kerd-codex-0.171.1` from main and ran `codex plugin add kerd@kerd-core`; `codex plugin list` reads 0.171.1, cache skills and agents identical to main. Record `notes:codex-update/work.md`. The row as it stood:

- **Rebuild the Codex package for 0.171.1** on Anthony's go in its window (Conductor and Visuals frontmatter changed in 0.169.1, Switch restructured in 0.170.0, Conductor in 0.171.0, Agent in 0.171.1; Codex runs 0.167.1).


## Closed 2026-10-03 (watch-row prune, Anthony's "y" 17:43)

Verdicts on the 33 entries of `TODO.md` `## Now`: 7 kept (two shortened), 8 combined into one "Unseen in real use" row, 18
closed. **Closed as seen working:** the context reading (arrives every prompt), the outside-the-repo list (read and extended),
private vault notes pinned by commit, the codex-plugin scenario (two passes). **Closed as measured or settled:** the CI flake
(no failed run in the last 60 since 0.161.1, 2026-09-26), the 0.134.0 clauses (measured 2026-09-25), the 0.132.0 note, the
Archify alerts (identified: a test fixture). **Closed as covered by their own records:** real-use grades
(`notes:real-use-evidence/`), model fit and the Opus 5.5 profile (`notes:model-fit/`, `notes:opus-55/`), the question shape and
diagram heading, the report's second line and the report shape (`notes:unattended-sweep/evidence/`), no idle sessions
(`notes:no-idle-sessions/`), the homepage (`notes:homepage-redesign/`). **Closed as held in `CONTEXT.md` or
`notes:outside-the-repo.md`:** the team note (parked), the lifted hold and dropped step 2, the records pointer paragraph.
The section as it stood before the prune, unchanged:

**Release boundary:** 0.167.0 on `main`; **releases are paused** (Anthony 2026-09-28 15:00; 0.165.0, the Codex network notice, and 0.166.0, the Sonnet 5.5 guidance, released on his asks 2026-09-29; 0.167.0, the Switch In/Out options, on his "y" 2026-10-02 23:13): findings go to the Backlog; a fix comes back to him for the release decision. Claude Code and Codex both have 0.167.0 installed (Codex 2026-10-03 14:03, built and installed by Claude on his "y"); the open codex-tui window loads it after he restarts it (`codex resume`). Position is in `CONTEXT.md` `## Where We Are`.

- **Watch `overtone` in real use** (band 0.4.3 checked by Anthony 2026-10-03: collapsed "thats better", expanded "good";
  guard private-repo fix live 16:5x after seven codex-tui rounds, "Safe to copy live"). Never seen live: the red alerts, the cache
  card, Codex rows on real data, and the guard letting a new work folder through in a private repo. Small slip found live: the
  block message keeps the vault-notes sentence for a non-vault reason. Sketchbook `notes:overtone/work.md`.
- **Watch 0.167.0 in real use:** the first Switch Out that shows "Switch In will offer" and the first arrival with more than two
  picker choices.
- **After any diagram-design update, reload the Kerd profile** (Anthony 2026-09-26 09:54: his other
  projects use the Kerd look too). Updates replace the installed `style-guide.md` with the default;
  a project without a `.diagram-design` marker then draws in orange.
- **Watch for a repeat of the change-read CI flake** (fixed in 0.161.1, cause not proven). Fable listed
  other tests with the same temp-repo pattern: `test_tmux_roll.py`, `test_roll_status.py`,
  `test_handoff.py`, `tests/hooks_test.sh`; extend the fix there only if one flakes.
- **Real-use grades** (`notes:real-use-evidence/work.md`): 2026-09-26 on 0.160.x, 2026-09-27 on 0.162.0 (work-anthony,
  Kerd), 2026-09-28 on 0.162.1/0.163.2 (apple-music). apple-music: question shape and diagram heading mixed (slips
  against existing rules), report shape and context line hold, named waits 68 of 69; the chat roll's vault-link
  refusal fixed in 0.164.1. Noted, no rule change (Anthony 09:43, "fine as is"): a parked question re-asked while he
  opened new questions (3 times). Unseen in real use: push-first trigger, chat roll completing a restart.
- **Model fit (`notes:model-fit/work.md`): two matched composer trials, 2026-09-27** (a security brief and a hook and
  terminal brief). Opus 5.5 xhigh first both times under blind grading; no case yet where Fable 5.1 was needed after
  Opus. Two briefs, not a ranking. All profile clauses stay `evaluation: pending`.
- **Watch the Sonnet 5.5 profile (0.166.0) in real use** (`notes:sonnet-55/work.md`): 24 clauses pending. First check done
  2026-10-03: on the apple-music grading job, Sonnet 5.5 at medium matched high (6 of 6 known slips each, ~7% fewer tokens); one
  run each, not a verdict. Proposed Backlog: readers at medium (small saving; Anthony's release call). Still to see: whether the
  two Sonnet agent lines (stop when done and checked; no own review rounds or subagents) hold.
- **Watch the question shape (0.159.0) and the diagram heading and states (0.161.0) in real use.**
  Repeatable checks: `evals/question-shape/` (per `CONTRIBUTING.md`) and `evals/visuals-owner-cost/`
  (scripted `claude -p`, README there).

- **Watch the outside-the-repo list (0.158.0):** the first Switch Out that adds or prunes a line in
  `notes:outside-the-repo.md`, and a Switch In that reads it. Seeded with two lines; unseen live.
- **Watch the private vault notes (0.157.0) in real use:** the first Switch In that reads a
  `notes:` sketchbook pinned by `--notes-commit`, and a pickup on a second machine. Unseen.
- **Watch the push-first trigger (0.156.0):** "just push it" / "skip the review" on Conductor
  work should now load Conductor; evidence (4 runs) showed it did not before; unseen live.
- **Watch the report's second line and the finish (0.156.0):** "where the work stands" was missing
  in 10 of 10 evidence reports before the change. Evidence: `notes:unattended-sweep/evidence/`.

**The launch plan is accepted** (Anthony, 2026-09-22 09:38): `docs/design/launch-plan.md`,
sketchbook `notes:launch-plan/work.md`. Kerd is ready to launch when someone other than
Anthony carries real work in their own repository to its agreed result, unaided. **Step 1: 3of3
is using Kerd in its own sessions; Kerd evidence is read from those sittings when Anthony asks for
it.** 3of3's own work is not Kerd's open work (Anthony, 2026-09-25 10:49: "we are mixing work").
Evidence so far: `notes:launch-plan/work.md`.

**The team note is going out** (Anthony, 2026-09-23 17:05, "y" to sending it now; not yet
confirmed sent). **Parked:** "delay any sam and auble work for now" (Anthony, 2026-09-24
08:55); don't ask about it until he picks it up. Each team's reply goes into its lines under "The team note goes out" in
`notes:launch-plan/work.md`, one per field of the plan's per-person record.

**The 2026-09-13 hold is lifted** (Anthony, 2026-09-23 18:19; `docs/decisions.md`), so
**launch step 2 (inviting three to five people) is dropped** (Anthony, 2026-09-25 11:16: "i dont.
drop this"; don't raise it again). **Anthony's:** where and when to announce. GitHub's README rendering, checked 2026-09-22: all four pictures
load and the smallest label shows at 16.8px; the repo homepage already links the site. The
repo's GitHub description now matches the site's line (set 2026-09-22 on Anthony's "sure"). Leftovers from the
2026-09-21 image test, both harmless and left because they are his: an idle Codex session in
tmux `codexprobe`, and a trust entry for `/private/tmp/codex-img-probe.kykwaJ` in
`~/.codex/config.toml`.


- **A session should never sit idle with nothing asked** — shipped in 0.146.0; on 2026-09-24 it
  did not hold (ten status prompts across four sessions). 0.153.1 names the two missing endings
  and his global CLAUDE.md now carries a turn-end gate; watch whether he still has to ask.
  Both hosts run 0.153.1 (Codex read back 17:29). Sketchbooks: `notes:no-idle-sessions/work.md`,
  and the superseded monitor framing in `notes:waiting-on-you/work.md`.
- **The report shape and the finish: changed in 0.145.0, watch them in use.** A
  correction of Kerd's own earlier claim now rides in the opening lines and never
  competes for the five items; a finish names the next item instead of ending on "no
  action needed". Both came from repeated real instances, four of them on 2026-09-22.


- **Watch the unanswered-review rule (0.149.0)** the first time a partner doesn't answer:
  a fresh reviewer recommended on his yes, never a waiver. Record:
  `notes:partner-closed/work.md`.
- **The Opus 5.5 profile was revised in 0.152.0 against Anthropic's guide;** two clauses
  carry one paired observation each, three new clauses are pending (unattended premature stop,
  fan-out time budget, explore before acting). Watch the first real brief that uses them.
  Sketchbook `notes:opus-55/work.md`. The GPT-6 profile (0.148.0) is untested.
- **Watch the context reading (0.153.0) in its first live session:** a `Context: N tokens in
  the last request` line at each prompt and during long turns, matching the status line. Seen
  once by hand before release (170,532 tokens vs "83%" free, 2026-09-24 15:34). First live delivery
  17:39: a fresh headless session got the line on its second prompt (35,110 tokens). Silent at
  a session's first prompt by design (no reply to count yet); wording fixed in 0.153.2. Since
  0.154.0 it also records the host's permission mode for the chat roll. **First seen in an
  interactive session on 2026-09-25 (0.154.1):** the line arrived at every prompt from the second
  (91,889 at 08:58 up to 115,948 at 09:42) and after tool calls mid-turn. One session, not verified.
- **The homepage redesign: dropped, to revisit** (Anthony, 2026-09-24 12:56). Three Codex
  passes and his reactions: `notes:homepage-redesign/work.md`.
- **Rolling without publishing: built in 0.144.0, not yet seen in a real concert.** A
  concert now performs on `concert/<work>`, and the merge back is the person's go
  (Anthony agreed the design 2026-09-22 11:53). Watch the first real concert that rolls.


- **Watch the chat roll (0.154.0–0.154.1) in a real Conductor build.** Two test rolls worked on
  2026-09-25 (pane restarted, same model/effort/mode, next step done); a concert rolling itself at
  50% is unseen, and so is a roll from a process shown as capital `Claude` (unit-tested). The
  three-in-a-row limit counts every roll in a checkout within six hours; see whether it bites.
  Sketchbook `notes:rolling-session/work.md`.
- **Observe the composer and managed Conductor in a real session.** Worker Roll's
  context-triggered handover to a second run is still unseen (the trigger fired twice; each job
  finished first). The composer and managed Conductor are still unexercised. Fan-out has now run four times (twenty dispatches, then four, then two, then
  two plus one).
- **Observe the arrival's "Something else" route** and the closing box over several
  sittings. The arrival and "Yes" were seen again on 2026-09-20 14:35.

- **0.134.0's two clauses, first measured 2026-09-25 on the 16 work diagrams saved since
  2026-09-20** (text read from each render): 15 of 16 name their project inside the picture;
  `codex-players/availability.html` names only Agent and Conductor. Code references are light
  and subordinate everywhere: 0 in 12 diagrams, 1 to 3 labels in four, all in captions or
  evidence lines. Not measured: whether proposal and correction views show what works today,
  what doesn't, who owns the gap, what changes and its cost; that needs a reading, not a count.
- **Unverified for 0.132.0:** whether either rule holds beyond the one marginal scenario.
- **Archify's two Socket alerts, identified 2026-09-25 09:4x** (skills.sh Socket audit, dated
  2026-09-23; the 2026-09-15 installer's alerts are presumed the same two, not proven): (1) LOW
  "anomaly", `bin/visual-check.mjs` runs headless Chrome, `--no-sandbox` only as root or with
  `ARCHIFY_CHROME_NO_SANDBOX=1`; here uid 501, variable unset, so the sandbox stays on. (2) HIGH
  "malware", `test/fixtures/fail-migration-cleanup.mjs`: a test fixture that fakes one EPERM
  on cleanup, loaded only by `test/workflow-migration.test.mjs`; read in full, a fault injection,
  not malware. Neither runs when drawing diagrams. Still a dev snapshot `2.17.0-dev.1`.
- **The `codex-plugin` behavioural scenario, first run with a model 2026-09-25 09:4x** (one fresh
  headless Opus Switch In on a scratch shop repo whose notes say a preview was seen, whose
  checklist says not, with a log reconstructed from memory and an unapproved design): it put the
  contradiction in ATTENTION, called the reconstructed log not evidence, kept the design
  unapproved, recommended the independent approved fix, asked only "Start a Conductor
  session?" and changed nothing. Reply half, same session, answered "not sure - I think I
  glanced at the preview but I can't say I really reviewed it": it opened Conductor at
  Understand (right for "not sure"), kept the design unapproved, started no work and asked one
  question. **But it settled the doubt:** it wrote "the preview has not been reviewed" into
  the record and called the "owner saw the preview" note wrong, though glancing fits that note;
  the scenario says Not sure leaves it unresolved. My reply mixed "not sure" with a fact, so
  one ambiguous run. **Clean rerun 09:59** (fresh session, fresh copy, reply just "not sure"):
  same arrival; Conductor opened at Understand, changed no file, left the preview's status as the
  records have it, approved nothing, asked one question. So the earlier write followed the fact I
  added, which the rules allow recording. Two runs pass on "not sure"; not verified, no wording
  change indicated.
  The scenario's "one factual question" is superseded by the arrival's single question.
- **Watch the first cross-provider build exception (0.151.0).** Conductor builds with its
  own host's workers; a Codex builder under Claude (or the reverse) is an exception the
  person asks for or approves, called a trial without a comparison. Not yet seen: the
  first request and its Fit line. Sketchbook `notes:codex-players/work.md`.
  Codex building the homepage on 2026-09-24 was Anthony giving it the work directly, not a
  Conductor dispatch.
- **Roll at ~200k by hand, then compare (Anthony, 2026-09-25 10:26).** The Studio status line
  now shows tokens used and a coloured state (green keep working, yellow switch at a break from
  200k or 60% used, red switch now from 80%); he rolls by hand at a break. After a few
  sittings, compare average tokens re-sent per call, rolled vs not, and decide whether Kerd's
  chat roll moves from 50% to 200k. The built alternative was dropped as too complex. Sketchbook
  `notes:rolling-session/threshold.md`.
  **Latent, parked (Anthony, 2026-09-25 20:08):** the no-progress check never fires, because
  every save rewrites the sketchbook (`tmux_roll.py:368`), so only the three-in-6h count stops a
  loop. No roll has ever been refused: on 2026-09-25 the cap *would* have refused one before
  ~18:51, but the ~1M window never needed it. The thrash guard was dropped at 10:26 as too
  complex; revisit only if a real roll is refused or the 200k trial decides the trigger.
  **Trial so far (2026-09-25, `measure.py`):** kept near the mark, avg re-sent per call 145k and
  133k; ran past it, 221k (the 0.155–0.157 sitting, peak 378k, not rolled by hand) and 247k.
  Two against two, not verified; rolling by hand did not hold in a busy sitting.
  **Plan parked (Anthony 2026-09-27 13:20, "i want more data first"):** 200k or 50%, whichever first, wording only.
  **Reading 2 (2026-09-26, seven sittings):** near the mark 133k to 163k, past it 221k to 270k; subagents
  (not counted by `measure.py`) carried 36% to 63% of input in fan-out sittings. No hand roll judged for
  loss yet; the decision waits on one. Detail: `notes:rolling-session/threshold.md`.
- **Bring Codex along with each release** that changes its four-skill package (Conductor,
  Switch, Visuals, Agent); Codex builds and installs only on Anthony's go in its window.

Records: the 2026-09-20/21 sitting's sketchbooks are at `docs/work/front-page-claims/` (the
front-page check, the site going live, and the evening's six contradictions and host line) and
`docs/work/partner-images/` (0.143.0). The Jev trial is closed as not worth a place now;
`docs/work/jev-trial/work.md` keeps the results, the untested hook idea and three other-project
candidates. Rows closed
on 2026-09-21 are in `docs/backlog-archive.md`. The diagram theme is this machine's setup,
not Kerd work: recorded in `docs/decisions.md`. These lists are not authority to install or
run checks during pickup.

## Closed 2026-09-26 (morning Switch Out)

**Verdict: done: 0.159.0, Anthony's go 23:01.** "Big questions hide big work" (TODO, filed 2026-09-25
21:37, with his template at 21:57): the question shape is rebuilt from his template across every
skill; ruling and evidence in `docs/decisions.md` ("A question never loads its answer").

**Verdict: done: 0.160.0, on the standing go.** "Switch Out's Exit and restart line meets Claude Code's
Agent view" (seen 2026-09-25 20:29): the Claude closing line now reads "Exit (with Agent view on,
Ctrl-C in the session list) and restart, or /clear and /kerd:switch in to pick up from here." Fable clear.

## Closed 2026-09-25 (night Switch Out)

**Verdict: done: 0.158.0 and 0.158.1, on Anthony's "y" to each draft (20:10, 21:03).** Out-of-repo
links now live in the private `notes:outside-the-repo.md`, kept by Switch Out and read at every
Switch In. The machine check is `tools/machine_check.py` (reads hooks as JSON; three Codex rounds,
clear at 22:0x); `docs/machine-setup.md` calls it. `kivna/.pair` is flagged as a leftover for
Anthony to delete.

- **Machine-local state has an inventory but no refuser** (filed 2026-08-27 at
  the Mac Studio move). `docs/machine-setup.md` §4 lists what git cannot carry —
  `kivna/.pair`, `kivna/.active-modes`, `~/.claude/settings.json`, the `~/eolas`
  symlink — and §3 greps for hand-wired hook duplicates that must print nothing.
  Both are prose a person runs, so nothing refuses a machine that drifts. **The
  drift that actually bit was the silent kind:** a duplicate pair hook fires
  correctly and looks like the feature working while injecting text that
  contradicts the live version. Candidate shape, not chosen: a `/kerd:tend`
  category that runs the doc's greps, since tend already owns structural
  convergence and already had its Category 9 rewritten to *remove* stale wiring
  rather than add it. Open question before any build — does this belong to tend
  at all, or is a machine's config outside every repo's business?
  **Draft awaiting Anthony (2026-09-25):** `notes:unattended-sweep/drafts/machine-local-settings.md`
  (today's greps clean; recommends a small `tools/machine_check.py`, not a Tend category; asks
  whether the duplicate hook came with the Studio move).

- **Out-of-repo artifacts have no home** — PRs, URLs, decks, external docs.
  **Draft awaiting Anthony (2026-09-25):** `notes:unattended-sweep/drafts/out-of-repo-artifacts.md`
  recommends a `## Outside the repo` section in CONTEXT.md; its question (private claude.ai links in
  a public repo) may now be answered by the private vault notes.


## Closed 2026-09-25 (evening Switch Out)

**Verdict: done: fixed in 0.156.0 (`ask.py` releases the session lock before `completed` is visible; 20/20 loop, CI green).**

- **Flaky Conductor background-job test** (found 2026-09-25, CI on 89b8cff).
  `test_ask.py` `test_background_returns_and_retains_session_lock_and_result` failed once
  with `ask.Busy`, then passed on rerun and twice locally. The test starts a new job as soon as
  status reads `completed`, before the worker has released the session lock. Fix the test to
  wait for the lock (or the worker exit), or have `ask.py` release the lock before it writes
  `completed`; decide which after reading `ask.py` around lines 300-310.

**Verdict: done: native bells, no Kerd code (bell seen on the laptop tab 2026-09-25 13:08; Claude `preferredNotifChannel: terminal_bell` and Codex `[tui]` bell applied on his go).**

- **Which session is waiting on you** (parked 2026-09-21 by Anthony's agreement; not
  started). From a `weefish-c8` research drop prompted by herdr.dev: surface which agent
  is working, idle or blocked on a human. Anthony is not leaving tmux; only the signal is
  wanted. Checked here: the harness's `ListAgents` already gives busy/idle and the tmux
  pane for every **Claude** session, but lists **no Codex sessions**, so for Codex even
  "working" needs another source. Pane-scraping a Codex TUI worked on 2026-09-21 but broke
  twice (a missed match pattern; an Enter that raced the paste). **Verified 2026-09-21**
  against code.claude.com/docs/en/hooks-guide (reported by `weefish-c8`, then read here):
  `Notification` fires "when Claude is waiting for input or permission"; matcher
  `permission_prompt` after about 6s, `idle_prompt` about 60s after Claude finished;
  every event carries `session_id`. So the Claude half is a documented hook-driven state
  machine. Caveats: `agent_needs_input`/`agent_completed` fire only while agent view is
  open; `permission_prompt` is timed differently under Agent-SDK hosts. Codex has no
  hooks, so pane-scraping stays its only path — the hard half. Kerd's own 💬 question ending every turn is a native
  "waiting on you" signal. Needs its own Shape; it carries a hook, so weigh it against
  the rule that a countermeasure matches the defect's size.

*Repository-quality debt that survived the ladder's retirement. Forty-three rows that were
debt against the ladder, the ledger, the register or their tools were closed as dead on
2026-09-19; they are in `docs/backlog-archive.md` with the verdict.*

**Verdict: done: all four built in 0.155.0 (pointer file, socket peer pid, 64-byte log tail, per-controller sender); residual limits in `native-sessions.md`.**

- **Agent's four disclosed-not-built limits** (Fable foundation review,
  2026-09-11; stated in `native-sessions.md`): a native log rewritten in place
  with its inode preserved passes the replacement guard; the Claude socket's
  peer process is not verified where the native client verifies it; a new
  partner's first contribution and every `codex queue` message travel in argv,
  readable by other local accounts; every Kerd controller sends as
  `kerd-agent`, so a per-sender throttle is shared. Each has a smallest
  correction on record; none is built.

**Verdict: done: 0.157.0 `measure --carry-file` checks named findings against the next pickup's reading set; first live run found a stranded finding.**

- **The fidelity check** (accepted unknown; review trigger already fired).
  Nothing verifies a pickup restored what the close recorded. It proves *file*
  reachability, never *finding* reachability.

**Verdict: dead: Backlog sweep default (2026-09-25 11:27), not pushed back.**

- **boundary-cycle, in-half** — the reset ritual's automation. Killer
  feasibility question first, verified against harness docs at frame.

**Verdict: dead: Backlog sweep default (2026-09-25 11:27); installs are now a named step per release.**

- **Plugin cache repin debt.** Reopened by v0.95.0: the cache was current at
  0.94.0 this afternoon and the repo has since shipped. Structural — the only
  session running current cache text is one where nothing shipped. (Narrowed by
  v0.96.0: this is now about stale *skill text* only — hooks no longer rot with
  the cache version, they auto-load and resolve `${CLAUDE_PLUGIN_ROOT}` at runtime.)

**Verdict: done: 0.156.0 `handoff.py boundary` (fetch, HEAD on a remote branch, clean tree; stashes counted); 0.157.0 covers the vault too.**

- **Stashes and local-equals-remote are unchecked at the boundary.** Evidence
  arrived 2026-09-06, handed off by the apple-music session (`apple-music-78`,
  approved at that session's plan gate — reported, not verified here): on
  2026-09-02 its Switch Out banner passed three times over 53 commits that no
  remote had reached. The mechanism is in Kerd's own text —
  `skills/switch/SKILL.md:246-261` proves the boundary with `git status` +
  `git log -1`: `Tree: clean` tests uncommitted work, `Pushed:` is a claim
  about a command's output, and the log header's `**Tracking:**` line is
  model-written. A *failed* push already stops (`:261`); an unverified one does
  not, and nothing fetches or checks containment on the way out —
  `hooks/session-start.sh:21` checks only the inbound direction (remote ahead
  of local). A working countermeasure exists outside the repo, verified
  read-only: `~/eolas/vault/kerd/bin/boundary-check` (v3, 2026-09-02) fetches,
  then exits 1 on a failed fetch, a HEAD no remote ref contains, or a dirty
  tree, on every repo passed to it, with no success bypass
  (`BOUNDARY_LOCAL_REASON` prints as an unverified operator assertion; the exit
  stays 1). apple-music's CLAUDE.md carries the override ("Switch-out is not
  complete until BOTH repos pass the mechanical gate"). The ask as handed off:
  Switch Out runs it on every repo the boundary owns and refuses the ✓ banner
  while it fails. **Decision owed to the producer:** fold it into switch step 7
  as a required evidence line, promote the script into `tools/` or a hook, or
  frame it as its own item. Same class as `check_stage_schema()`/AU10 — a
  prose rule that did not grip, replaced by a check that refuses.
  **Narrowed 2026-09-11:** Agent's `handoff.py save` verifies the remote carries the
  exact commit, but Switch Out itself still does not — `(done? — confirm)` is not
  warranted; the row stays open.

**Verdict: done earlier: the section was already a pointer to CONTEXT.md and TODO.md (checked 2026-09-25).**

- **The playbook's `## Current Status` duplicates CONTEXT.md.** Its stale
  content was fixed this session (v0.90.0 → v0.95.0, three hooks → four); the
  duplication itself remains. Kill it or make it a pointer.

**Verdict: done: 0.155.0 release check R5 refuses a header version that differs from plugin.json.**

- **README's `## What's New (vX)` header is a second home for a fact the entries
  below already carry** (fixed forward 2026-08-30 by the release pass, v0.99.0 ->
  v0.104.0, having drifted five releases). The playbook records this exact class
  in its own `## Current Status` section — *"Two homes for one fact is how that
  happens, so there is now one home"* — and then the README does it one file
  over. Structural fix is to drop the version from the header entirely so the
  newest `### vX.Y.Z` entry is the only home; not done here because changing a
  convention at a close-out pass is the wrong moment for it.

**Verdict: done: ruled for skriv (2026-09-25 11:27); 0.155.0 took em dashes out of every reader page, quoted labels kept.**

- **skriv bans em dashes; the README's What's New voice uses them and always
  has.** Measured 2026-08-25: the v0.98.0 entry runs 0.019 em dashes per word
  and the new v0.99.0 entry matches it exactly. Writing the next entry to
  skriv's rule would make it the only one in the file in a different voice.
  The rule and the house surface genuinely disagree; needs a ruling, not a
  silent split.

**Verdict: done: 0.155.0 wording (Weekly is the one file with dated sections; Decisions is one running document).**

- **`docs/vault-spec.md` contradicts itself** (found by tend this session): line
  39 says Weekly is "the one append-style file in the vault", line 88 describes
  the decisions file as accumulating entries. `Kerd Architecture Decisions.md`
  (6 dated sections) and `Kerd Skill Lessons.md` (5) sit in the gap. Not drift —
  a genuine unresolved rule.

**Verdict: done: vault commit 862e298 fixed the link and removed the dead discover-sources link; the excalidraw file was not addressed.**

- **Three vault-spec violations, all kivna's to fix** (tend detects, kivna
  writes — v0.83.0). `Kerd.md` MOC has one broken wikilink: the actual link is
  `[[eloas/Eloas]]`, double-typo'd (this row previously recorded it as
  `[[eloas/Eolas]]`; corrected 2026-08-25) — 16 of 17 resolve. And two files in
  the vault folder are not self-identifying: `discover-sources.json` and
  `2026-08-02-product-to-build.excalidraw`. The spine itself is complete
  (`Kerd.md`, `Kerd Status.md`, `Kerd Weekly.md`).

**Verdict: dead: Backlog sweep default (2026-09-25 11:27).**

- AGENTS.md needs its own verdict: gitignored, machine-local, stale Codex-era fork.

**Verdict: done: "kivna is kerd" (Anthony, 2026-09-25 11:27); Kivna stays.**

- **kivna verdict** — same zero-usage smell as the vault; import/export
  confirmed unused.

**Verdict: dead: dropped from the 0.155.0 score as too fuzzy; Conductor links rather than restates, and Sláinte keeps it.**

- **CI rule for the single-definition law** — nothing machine-enforces
  "conductor never re-describes a Switch Out step".

**Verdict: done: vault commit 862e298 dropped the stale version line.**

- Stale `Kerd.md` MOC version field (says 0.31.0).

## Closed 2026-09-24 (afternoon)

**Verdict: done — built as the context-reading hook in 0.153.0 (Anthony, 15:27 "on request is
pointless, it needs to read it periodically so you know what the window is"; 15:28 "yes").** At
15:25 it was first closed as answered under the 2026-09-15 ruling; he then asked why Claude
couldn't see the figure, and the hook reads the session's own transcript instead of the status
line. Ruling in `docs/decisions.md`.

- **Decide how a context-window reading reaches the command line** (Anthony asked
  2026-09-24). No Claude Code CLI reads a running session's context (checked 2026-09-24);
  the status line receives `context_window.used_percentage` and friends on stdin. This
  machine's status line is Scorched Earth's wrapper, not Kerd's segment, so which one writes
  the reading is his choice.

## Closed 2026-09-24 (day)

**Verdict: done — fixed in 0.151.1 and seen once in a real run; evidence in
`kivna/sessions/2026-09-24.md` ("Day sitting").** The four lines now describe the unexpanded
form instead of spelling it out; a test scoped to Tend and Slainte guards them. A headless
0.151.1 Tend in a scratch repo flagged a literal-placeholder settings entry and kept an
unrelated hook (12:58). One observation.

- **`tend` and `slainte` name the plugin placeholder literally, and Claude Code
  fills it in.** Measured 2026-09-18: `${CLAUDE_PLUGIN_ROOT}` in SKILL.md text
  is replaced by the install path at load. `skills/tend/SKILL.md` :213, :217,
  :241 and `skills/slainte/SKILL.md` :104 mean the literal placeholder (e.g.
  "a bare `${CLAUDE_PLUGIN_ROOT}/hooks/` path"), so the model likely reads a
  rewritten instruction. Not yet observed in a real tend run.

## Closed 2026-09-24 (morning)

**Verdict: done — seen in real use; evidence in `kivna/sessions/2026-09-24.md` ("Morning sitting").**

- **Watch 0.150.0's heading in the first real arrival after each install.** Claude Code: this
  sitting's Switch In heading read "KERD · SWITCH IN COMPLETE ✓ · Kerd 0.150.0" (08:2x).
  Codex: after Codex was brought to 0.150.0 (`codex plugin list --marketplace kerd-core`
  read 0.150.0 at 08:48), Anthony reported the fresh Codex arrival "its working"; Claude did
  not see that line itself. The Codex pickup trial it came from passed 2026-09-23 (Seinn).

## Closed 2026-09-23 (night)

**Verdict: done — the hold is lifted; evidence in `kivna/sessions/2026-09-23.md` ("Night sitting").**

- **The 2026-09-13 10:41 hold ("prove Kerd first").** Rows 3 and 5 of its verification list,
  open since 2026-09-13, closed this day: row 3 at 17:40 (a fresh Switch In recovered both
  accounts from the records alone), row 5 at 18:19 (Codex on 0.149.1, a fresh Codex session
  reported loading it). Anthony lifted the hold at 18:19 ("y"). The ruling is in
  `docs/decisions.md`; the deferred Codex pickup stays open in `TODO.md` as its own row.

## Closed 2026-09-23

**Verdict: done — fixed and released this day; evidence in `kivna/sessions/2026-09-23.md`.**

- **See the new job names in the running-job list (0.147.0 watch item).** Seen: on
  2026-09-23 17:28, with 0.149.0 installed, Anthony's running-job list read
  `kerd:sonnet-high` for a dispatched read-only job ("it shows kerd:sonnet-high").
  Sketchbook: `docs/work/job-label/work.md`.

- **Show the model and effort where a running job is listed (asked 2026-09-19).** The list
  shows only the agent name, so the fix was the name itself: `kerd:<model>-<effort>` and
  plain `kerd:haiku`, released in 0.147.0. The row's own plan, leading each dispatch
  description with the pair, was checked and would not have shown. The new names are not
  yet seen in the list; that is carried as a watch item.

## Closed 2026-09-22

**Verdict: done — each fixed and released this day, with its evidence in
`kivna/sessions/2026-09-22.md` and the release notes.**

- **The site tells the musical story now (2026-09-22).** The hero names the shape, a new
  band defines rehearsal and the concert before the pieces use them, the capabilities
  intro defines them for a reader arriving from the nav, and the README opening matches.
  Docs and examples were left alone: their few mentions explain themselves. Sketchbook:
  `docs/work/site-musical/work.md`.

- **The image-by-path route now has Claude evidence too (2026-09-22).** A fresh read-only
  Claude worker on Sonnet 5 read a PNG from its absolute path and answered three
  picture-only questions correctly. Still untested on Claude: an established partner
  rather than a fresh worker, and a file outside the project.

- **Pictures at a laptop width: fixed in 0.144.1.** Measured 2026-09-22 at 1440, 1280 and
  1152: the site now stacks below 1200px (labels 26px), 1201-1280 stays two-column at 14px,
  and the concert picture's smallest type went 28px to 32px. Phone widths stay unmeasured.

- **Release notes live in two places, now with a check.** `tools/release_check.py` (CI,
  every push) refuses a version whose note differs between `README.md` and `CHANGELOG.md`,
  or a version in the README and not the changelog; older entries the README trimmed are
  allowed. Each release still updates both by hand.

- **The stale-reference row is closed (2026-09-22).** The Codex core guide no longer
  pins 0.113.0 in its example paths and now says eight skills with four excluded by name;
  the state contract, machine-setup and playbook were corrected in 0.144.1.

Evidence: 0.144.1 (pictures, measured at 1440/1280/1152), 0.145.1 (Claude read a PNG from
its path), `f652a52` (CI refuses a release note that reads two ways), `4a89ee1` (the Codex
core guide), `ec5df1a` and `4e5d4bc` (the site's musical story).

## Closed 2026-09-21 (evening): the site and README tell one story

**"Fix the six places where the live site and the README contradict each other" — done.**
Re-checked against the live pages first, then settled against what Kerd does, both copies
corrected, Codex clear on first read, pushed as `8ff2196` on Anthony's "yes"; the live pages
were checked byte-identical to the repo afterwards. Two further wordings found on the way were
fixed the same evening: the Codex guide's skill count (`2816c9c`) and the host line (`927d46d`).
Evidence: `docs/work/front-page-claims/work.md`, section "Follow-on: the six site/README
contradictions".

## Closed 2026-09-21: the rest of the front page was checked, and the site went live

**"Check the rest of the front page the way the install was checked" — done.** A cold
reader classified 55 claims on README lines 1–224, the site was opened in a real browser at
two widths, and the trial route and a pinned-rollback install were run in a throwaway
profile. Four claims were wrong. The worst: the rollback section pinned to `716a099`,
whose manifest carries the SSH address 0.142.1 removed, and no environment variable
rescues it. Corrected in `1f8e8f5` after three Codex rounds, two of which blocked
overstatements in the rollback paragraph. Evidence: `docs/work/front-page-claims/work.md`.

**"`--plugin-dir` is not footprint-free, and the README says it is" — done.** Measured: a
session through it writes a `pluginUsage` row even when it does nothing, and `plugin list`
shows the installed copy still enabled beside the local one. The README, site and
getting-started guide all corrected in `1f8e8f5`.

**"Small picture labels fall near 8px at phone width" — closed as the wrong question.**
Measured at 390px: every label in every picture under 12px, worst 6.96px, worse than the row
said. But Anthony ruled on 2026-09-21 that Kerd's readers are on desktops and laptops, and at
1440px every label clears 12px. What remains, a laptop window narrower than 1440, is a new
narrower row in `TODO.md`.

**"Palette drift, upstream only" — obsolete.** The drift was in diagram-design's installed
Krutho working copy (a dark-mode accent still orange). That copy was replaced on 2026-09-21
by the `kerd` profile in both installed versions; the drifted copy is backed up at
`~/.diagram-design/profiles/krutho.md.bak-working-copy-2026-09-21`.

## Closed 2026-09-20: the install commands were run for the first time

**"The package's unverified claims: the install commands" — done.** The two commands the
README prints were run from scratch on 2026-09-20 in throwaway profiles, with a GitHub key
available and with SSH refused. The second command failed for the keyless case: Kerd's
manifest published an SSH source. Fixed and released as 0.142.1, then proved by a keyless
install against the live marketplace, which returned all eight skills at 0.142.1. Evidence:
`docs/work/first-install/work.md`, `kivna/sessions/2026-09-20.md`, commit `db97b78`.

**"Observe 0.140.0's report shape and the plain Who grid in real use" — done, first
sighting.** The 2026-09-19/20 sitting ran on the 0.142.0 cache rather than 0.139.0, so the
shape was live for about a dozen reports and held. One strain recorded: a report carrying a
result and a correction together wants more than five items. Kept open as a wording
question in `TODO.md`, not as an unobserved item.

**"Observe the risks rule in real use" — done, first sighting.** Three risks were written
into the sketchbook unprompted at Shape, each with what was being done about it, and read
back at the close with each disposition. Nothing invented to fill the list.

## Closed 2026-09-19, evening: the ladder retired

Anthony ruled on 2026-09-19 18:48 that nobody wants a machine that refuses their work and that
this level of risk ledger is not needed. 0.141.0 removed Drive, Lorg, Interrogate and Pair;
0.142.0 removed the check tools, the requirements register tools, the design matrix, the
progress board, the diagram generators, the handoff fidelity check and Conductor's step check.
Evidence for every row below: those two release commits on `main`, and
`docs/work/retire-four-skills/work.md`. The old records the rows point at remain in place as
unpoliced history.

- **Verdict: done. Drive was removed from the plugin in 0.141.0 (2026-09-19) with Lorg, Interrogate and Pair. Conductor carries work across sittings; Drive's frame-gate intake went with the ladder in 0.142.0 and was not carried over, by Anthony's ruling that nobody wants that machinery.** The row as it stood:
  - **Remove the Drive skill: Conductor replaces it** (ruling 2026-09-18 13:08,
    `docs/decisions.md`). Its own release: `skills/drive/`, README, both capability
    lists, cross-references, and the tests that count twelve skills. Anything Drive
    does that Conductor lacks, such as frame-gate intake, is named before removal
    rather than lost.

- **Verdict: done. `CHANGELOG.md` was revived on 2026-09-19 with the product package and has carried every release since (0.140.0, 0.141.0, 0.142.0); the README and the changelog are both updated at each release.** The row as it stood:
  - `CHANGELOG.md` stale at 0.14.0 while the repo is at 0.95.0, and absent from
    the release checklist. Revive or delete.

- **Verdict: done, overtaken. The pair hook was removed in 0.141.0, and the question-formation rule already stands in the owner's global instructions (seen loaded in the 2026-09-19 evening session).** The row as it stood:
  - Consider promoting the refined question-formation rule from the pair hook into
    global `~/.claude/CLAUDE.md`.

### Dead: 43 rows that were debt against the retired ladder, ledger, register or their tools

Verdict for each: **dead**. The thing the row would have repaired, checked or built on no longer
exists or is no longer policed. Moved verbatim, in their Backlog order.

- `inline-composer` at handoff — spec unwritten; its intended first real use is
  `gate-reachability`'s short spec.

- `hooks-autoload` at viability — the sibling legacy closure, owing its own
  evidence-backed key; its ledger's illegal State is touched by the
  `risk-state-split` migration anyway.

- `funnel-driver` + `progress-html` at acceptance, 0 Pieces each, each owing an
  evidence-backed key. **Do not key `funnel-driver` before the pilot** — its
  acceptance record is the claim that Drive is done, the thing the pilot tests.

- `requirements-traceability` and `shared-memory` at design — blocked by their
  own design docs.

- A FATAL row is told to file into "What we ruled out", whose shape was never
  settled — open in CONTEXT.md `## Open Questions`.

- **A derived question set needs source-bound invalidation plus a scheduled
  discovery review — recommended, NOT built; FRAMED as `question-set-staleness`**
  (`85b8683`, at viability). The mechanism and both refused alternatives are
  in [docs/decisions.md](docs/decisions.md), the 2026-09-02 source-bound-invalidation
  ruling; frame, value statement and ledger in
  `docs/product/question-set-staleness.md`. Candidate fingerprint shape, not
  decided: reuse `approval_fingerprint(category, fields)` rather than a second
  recipe — the rule-9 lesson. Next: viability, where the granularity tradeoff
  sizes the item.

- **`Impact` and `Likelihood` are risk-ledger columns that nothing refuses when
  empty** — STILL OPEN after the 2026-09-03 split, which deliberately did not
  fold it in (that design's call was *separate*). Line citations below are
  **pre-split and stale**; re-measure against the ten-column `parse_ledger`
  before acting. `LEDGER_COLUMNS` declares every column, and `parse_ledger`
  checks per row only `Risk evidence`, `Severity`, `Treatment`,
  `Countermeasure`, `Review trigger` and (at fatal) `Treatment evidence` —
  never `Impact` or `Likelihood`. **So the sizing of a risk is structurally
  optional** while the standing decision of 2026-08-03 requires it — *"Qualified
  = proven AND measured: impact in the value's units, likelihood recorded
  separately."* This is the sole reason one of the six derived viability
  questions has no machine citation. Same recurring class: a declared contract
  joined to reality by nothing. Candidate countermeasure, not built: refuse an
  empty `Impact` or `Likelihood` at the viability gate the way `Evidence` is
  already refused — but note it would demand a migration pass over every
  existing ledger, which is why it is a row and not an edit.
  **Interlocked with `risk-state-split`'s design** — same parser; fold or
  separate is that design's call.

- **THIS ROW IS NOW THE PILOT FOR `requirements-success-measurement`** (chosen
  by the producer 2026-09-01, slug `stage-route-consistency`, framed by Step 12
  of that item's spec — it is still unframed, so nothing yet notices it).
  **A product doc's `stage:` is checked for LEGALITY only, never against the
  derived route — and it has already overclaimed** (found 2026-08-31 at
  `requirements-success-measurement`'s scope gate). `kit.py` validates the field
  against `STAGES` and stops; nothing compares it to what `gate.py route` derives
  from disk. Measured on three items the same minute: `hooks-autoload` declares
  `stage: scoped` while route says it **enters at `viability`** — a two-rung
  overclaim sitting in front matter; `model-effort-advisory` declares `scoped`
  against a derived `design`; `funnel-driver` declares `designed` against a
  derived `acceptance`. Only the items whose stage was flipped at an acceptance
  record are correct. **This is the repo's own recurring class, stated in
  the 2026-08-26/27 entries in [docs/decisions.md](docs/decisions.md)** — two living sources joined by nothing, where the
  test is *what fails if one side moves?* and the answer is nothing. The
  dangerous direction is the overclaim: a board reader trusting front matter
  believes `hooks-autoload` is two rungs further along than the machine can
  show. **Candidate countermeasure: an AU rule refusing a `stage:` that disagrees
  with the derived rung** — the `check_stage_schema()`/AU10 precedent, which did
  exactly this for gate-record filenames. Not built here; this session flipped
  only its own item's field.

- **Drive invented a risk-state value rather than refusing** (found 2026-08-31,
  the durable half of the scope-gate work). Its first real run wrote
  `unqualified — named only, per the frame-gate floor` into the State column.
  The producer's ruling: *"unqualified" is workflow incompleteness, not a durable
  risk disposition* — so `LEGAL_STATES` stays at five and the strings were
  removed, not legalised. **The finding is not the wrong words, it is the
  papering-over.** The frame gate's floor legitimately wants killer risks *named
  but not yet qualified*, and the five legal states cannot express that condition;
  meeting the gap, Drive manufactured a plausible-looking disposition instead of
  stopping at it. **The schema half is ANSWERED, 2026-09-03:** the producer ruled that
  "named, not yet qualified" stays represented by **empty** Severity and
  Treatment cells, refused at viability — workflow incompleteness, never a
  legal durable value, so no sixth value was minted. What remains open is
  only Drive's own behaviour: it must refuse to write a cell it cannot fill
  rather than inventing a plausible one. It never fooled the machine — the
  illegal-value refusal is the identical refusal an empty cell produces — it
  fooled a **reader**, who
  sees a considered verdict where none exists. Same shape as the `proposed`
  requirement state and the hollow-waiving countermeasure: the honest cheap state
  must be argued for. Open, and it sizes the fix: does the frame-gate floor get a
  legal way to say "named, not yet qualified", or does Drive simply refuse to
  write a State cell it cannot fill?

- **Waiver and legacy-closure records are named exactly like GO records, and
  only a non-recursive glob keeps them apart** (created 2026-09-02, filed by the
  producer the same sitting). `docs/gates/waivers/2026-09-02-switch-fidelity-design.md`
  and `docs/gates/closures/2026-09-02-model-effort-advisory-design.md` both match
  `GATE_RECORD_RE` cleanly — **verified, the regex returns a match** — and the
  only thing stopping either being read as a passed design gate is that `AU3`
  and the design-GO glob look directly under `docs/gates/` and do not recurse.
  **This is the repo's own recurring defect class, freshly created:** two things
  distinguished by convention alone, where the test is *what fails if one side
  moves?* Make any gates discovery recursive — an entirely reasonable future
  change — and two items silently report a design gate that never happened, with
  nothing going red.
  **The durable fix, as the producer specified it: type-distinct filenames, plus
  a refusal test proving a waiver or closure record can NEVER satisfy a GO
  lookup, even if discovery later becomes recursive.** The test is the load
  bearing half — a naming convention with nothing checking it is exactly what
  this row is about. Home for the test: `tests/`, or a `gate.py` selftest case
  alongside the existing 51.
  **Both existing files are MIGRATION CASES, not examples to copy.** Neither was
  renamed in the sitting that created them: they are keyed records and renaming
  a keyed record is a producer decision, not a tidy-up. The fix must migrate
  them explicitly rather than leave them as the two instances that predate the
  convention.
  **Why it was not fixed on the spot,** recorded because the reasoning
  generalises: *"The three intended outcomes are safely landed; extending an
  already seven-hour sitting into record-schema design is the wrong risk."*

- **The suspect-link stamp has no slot in the requirement format** — a format
  change, carried out of `## Now` on 2026-09-01. Narrowed twice that day: the
  stamp's RECIPE is settled (category-aware, one mechanism), and **reciprocal
  stamping is no longer owed** — Step 3 was keyed the same evening and builds it
  for Requirement <-> `MSC`. **What remains open is only the block shape:** where
  the stamp is written, and now where the SECOND (reverse) edge is written, since
  ruling 3 requires two stored edges where the grammar has always had one.

- **An observed result binds to its METHOD by bare reference, never by version —
  filed by the producer 2026-09-01 at the D6 check-6 correction, deliberately NOT
  built in this slice.** The immutable acceptance-record entry binds to its `MSC`
  by the **exact frozen fingerprint**, so a condition that moves after acceptance
  makes the record visibly diverge. It binds to its **method** by bare `TST-nnn`.
  Check 6 was corrected the same evening to require **resolution** — the ID must
  resolve to an existing register block whose category is `TST`, not merely match
  `^TST-[0-9]+$`, because *"a phantom method would make the observed result
  unverifiable and therefore NOT ASSESSABLE."* **But resolution is not sameness.**
  A `TST` block can be edited after the reading was taken; the record still
  resolves, and the historical evidence now cites a method that has moved, with
  nothing diverging. **Same family as the suspect-link-stamp row above:** a stored
  reference proves existence, never that the thing referenced is what was judged.
  **The producer's boundary, and the reason this is a row rather than a contract
  clause:** *"the sealed design requires a method reference, not a frozen method
  version. Whether historical evidence must bind to the exact keyed TST version is
  a legitimate follow-up integrity question, but it should be filed rather than
  silently added to this contract."* So **no `Method-SHA256`, no stamp on the
  method edge, and no version-pinning ships in this slice** — the composer was
  bounded explicitly against adding one.
  **Candidate shape if it is ever taken, not decided:** reuse
  `approval_fingerprint(category, fields)` — the one versioned mechanism with
  artifact-specific canonical payloads, keyed 2026-09-01 — rather than inventing a
  second recipe, which is the rule-9 lesson (two implementations tested against
  each other by nothing). **Open question that sizes it:** does an immutable record
  owe a frozen pointer to EVERY living thing it cites, or only to the one whose
  movement changes the verdict? The `MSC` moving changes whether the target was
  met; the `TST` moving changes how it was measured, which may be a weaker claim.

- **A visual of where the whole process build-out stands — asked for by the
  producer 2026-09-01, deferred the same minute.** Two readings, recorded so the
  next sitting does not re-derive the ambiguity, and they are different drawings
  from different data. **(a) The board:** 28 slugs against seven rungs — already
  derived at `docs/plans/progress.svg`, CI-stale-checked, and dense; the renderer
  currently reports one text/text overlap in it (`requirements-project-type-templates`
  over `requirements-success-measurement` at 4594,250). **(b) The capability:**
  how much of Kerd's own process — ladder, gates, refusers, skills — is built vs
  designed vs still prose. **No artifact on disk answers (b) today**, which is
  why it is filed High rather than as a rendering chore. Ask which before
  drawing. Whatever is drawn must be derived from disk, per the standing rule.

- **Rule 9 has two implementations and nothing tests them against each other**
  (filed 2026-08-29 at `gate-visuals`' acceptance gate; the claim that there was
  one stood live in `CONTEXT.md` for seven days). `tools/reqview/fingerprint.py`
  is the Python one; `tools/reqview/reqview.py` emits a second in JavaScript into
  the register's HTML (search `function fingerprint`), because that page
  recomputes approval state in a browser with no server to ask — a real reason,
  not an accident. A blind reviewer differential-tested them over 38 vectors:
  **0 mismatches**, with a harmless divergence in whitespace-collapse on six
  exotic characters — Python collapses `\x1c`-`\x1f` and `\x85` where JS does not,
  and JS collapses `\ufeff` where Python does not (counted 2026-08-30; an earlier
  version of this row said three, having named only the ones a reviewer listed). So the recipe is shared
  by inspection and by nothing else: edit one, edit both, with nothing to catch
  you. **Cheapest countermeasure: a test that runs the JS recipe (node, or a
  regex-extracted port) against the Python one over the published vectors, in
  `tests/`.** Until then the module docstrings carry the warning and that is all.

- **`tools/diagram/gen_kerd_map.py:107` says `audit AU1-AU8` — stale by two, and
  it renders** (found 2026-08-29 by the targeted pass). `kit.audit()` runs
  AU1–AU10. The string is baked into `docs/design/kerd-map.svg:182`, which is
  README's first image, so the wrong number is on the front page. Same file also
  says *"CI - eight steps"* against README's nine. **Joins the two rows already
  open on this generator** (it still draws NINE skills, and still names retired
  rungs) — one redraw with a human eye should close all four, not four separate
  text substitutions.

- **A fold has no closing check, and three enumerated sweeps in one session
  each missed sites the last one named** (2026-08-29, `gate-visuals`' acceptance
  gate). The repo's own rule since 2026-08-25 is *a rename gets an enumeration;
  a fold gets a closing check* — and the `build`+`goal` -> `loop`+`acceptance`
  fold still has no check. Measured cost this session: layer 4 blocked three times (17 findings, then 11, then 9),
  the second round finding that the two sealed drawings of ONE work item had
  been left using different words for the thing the gate counts (the file open
  for a different edit was not on the enumeration), and the third finding a
  docstring whose middle had been rewritten to retract a claim its own headline
  still made. **A fourth, targeted pass then caught the countermeasure itself
  committing the defect**: the closing scan was scoped to the eight files the
  earlier findings happened to name — an enumeration wearing a script — and a
  live retracted claim in `CONTEXT.md` sat outside it, one word of paraphrase
  (`has EXACTLY one implementation`) past a literal pattern. A throwaway scan
  written at the gate closed it (unsplit `\n`/`\t` escapes before matching ·
  retired rung names in RUNG-SHAPED positions only, so `the build is wrong` and
  `contract spec` are not false hits · the counted noun · cross-drawing
  vocabulary agreement) and reported zero. **It is a session artifact, not
  machinery.** Candidate home: a `gate.py` check or an AU rule, so it runs on
  every push rather than when someone remembers. `rung-vocabulary` slice 1's
  Step 12 purity scan is the precedent and covers different ground.

- **A work item can reach acceptance having declared no measurable outcome, and
  nothing refuses it** (filed 2026-08-29 by the producer at `gate-visuals`'
  acceptance gate). `docs/design/gate-visuals.md` declares zero stage-1
  measurements, so the acceptance record's product-outcome row had no antecedent
  to check. It was closed as **not assessable** under an explicit producer
  exception rather than by inventing a target after the build — the right call
  for that item, and a precedent that rots into *"declare nothing and pass"*
  unless the gate changes. **The requirement:** future work must declare
  measurable outcomes upstream — or explicitly declare them **inapplicable with a
  reason** — before it can reach acceptance. Same shape as `rigor-level`'s
  hollow-waiving countermeasure: the cheap state is the one that must be argued
  for, and a waiver carries a named reason the machine can check for presence.
  **Likely home: `requirements-success-measurement`**, at viability for exactly
  this question — fold-or-separate is a call for that item's scope gate, not
  decided here.

- **`fidelity.py`'s range and its reader set disagree, and the mismatch cuts
  both ways** (found 2026-08-27 at the boundary). `session_range()` anchors on
  the most recent commit that **ADDED** a session log (`--diff-filter=A`),
  deliberately, so the range does not collapse when a session appends to its own
  log mid-sitting. But `newest_log()` reads only the single newest log file. When
  the previous boundary APPENDED (a second sitting on a day whose log already
  existed), the anchor stays behind that boundary and the range spans two
  sessions — while the reader set holds only the newer log. Measured: 22
  artifacts reported unreachable, every one of them named in
  `kivna/sessions/2026-08-25.md`, which was not in the reader set. **And the
  opposite hole is worse:** when a boundary CREATES a log (any first sitting of a
  day), the anchor becomes that very commit and the range collapses to empty, so
  the check passes having inspected nothing — the exact vacuous pass its own
  docstring says the naive anchor caused. Two candidate fixes, neither chosen:
  widen the reader set to every log in the range, or anchor on the previous
  boundary commit rather than on log-file creation. Do not "fix" this by
  exempting — the exemption list is for derived or immutable artifacts.

- **`docs/design/diagram-types-by-rung.md` is still organised by the retired
  rungs.** Slice 1 did the substitution half only. `### BUILD` and `### GOAL`
  must merge into `### LOOP` with `### ACCEPTANCE` beside it, heading order
  re-decided, line 152's quote "The rung's own name" re-checked against the new
  names, and the six `USE · acceptance` type tags re-read against their headings
  — **fishbone** and **loop** were mapped old-`loop` → `acceptance`, which the
  fold makes wrong. All live names, so nothing retired ships; tags and headings
  disagree. Editorial, ruled out of slice 1 on 2026-08-25.

- **Two diagram generators still name the `build` rung.**
  `tools/diagram/gen_flow_build.py` (filename, `Flow` title, step label) and
  `tools/diagram/gen_functions.py`'s two `("BUILD", [` section keys hold entries
  that split across `loop` and `acceptance` under the fold — the same editorial
  merge as the row above, not a swap. Step 12's purity check prints both as
  `deferred` on every run, so this cannot decay into a silent miss.
  **A THIRD was found by cold eyes on 2026-08-27 and fixed** —
  `gen_project_types.py` had the substitutions but not the fold (`= build`,
  `~ goal`, "eight rungs", a stage-left-EMPTY claim), all rendering into
  `project-types.svg`. It was on nobody's list, which is the point: the purity
  check names only what it was told to defer.

- **The `design` gate can check nothing — and as of 2026-08-25 this is live, not
  pending.** `## Scope` moved to the scope gate when slice 1 shipped, so design's
  only check is now one sealed view per *declared* concern —
  and the concerns block is optional. A work item declaring no concerns passes
  design with zero checks. True today too, but slice 1 makes design the only gate
  that can be empty. The question is whether declaring a concern should itself be
  mandatory, which is `gate-visuals`' territory.

- **`## Release condition` will collide with the release-planning artifact.** A
  release is a grouping, not a time axis (2026-08-03), and that artifact has
  never been built. When it is, `## Release condition` on a per-item gate record
  and a release as a set of items both use the word. Filed now so it is a known
  collision rather than a discovered one.

- **`## Grounding` cannot cite an external source.** Found 2026-08-23 when
  `gate.py audit` refused both URLs in `rung-vocabulary`'s own grounding: AU5
  resolves every reference against the filesystem, so a URL is always a problem.
  **Law 4 obliges learning from industry standards and the section that records
  what was read rejects every one of them** — so external reading is recorded in
  prose the machine cannot check. Workaround in use: cite inline in the findings.
  The format owes a slot. **Second bite, 2026-08-25, and it is worse than a
  missing citation:** AU5 resolves file *paths* and never *symbols inside a line*,
  so `docs/design/rung-vocabulary.md` named a function `stage_ahead` that does not
  exist in `kit.py` and `## Grounding` passed clean. A grounding section that
  cannot check what it points *at* inside a line is not only refusing URLs — it is
  silently accepting phantoms.

- **Diagram-and-prose-together: flip the default in the skills.** Decided
  2026-08-23 ([docs/decisions.md](docs/decisions.md), diagram-and-prose ruling). One deliverable, two renderings, produced from one
  structure; declining to draw costs a `view: n/a — <reason>`, which
  `kit.py` already refuses without a reason — so this is a default flip, not new
  machinery. **Open, and it sizes the work:** does it bind as model discipline or
  as a gate refusal? Discipline-dependent steps have twice measured at zero in
  this repo, which argues for the refusal — but a refusal needs a rule for what
  counts as prose, and that has no answer yet.

- **Standards grounding — second pass.** The spike (`docs/product/standards-grounding.md`,
  findings at `docs/design/standards-grounding-findings.md`) left three
  surfaced and unread: **ISO/IEC/IEEE 82079-1** (writing instructions — what
  a `SKILL.md` step body is, by 24774 §5.2), **ISO/IEC 25040** (the SQuaRE
  evaluation *process*, which `tools/design/` reinvented), **ISO/IEC/IEEE 24748**
  (life-cycle stages — the `stage:` field and the rung ladder, misfiled under
  product on his map). And 29148 never got the 42010 term-mapping test.

- **`hooks-autoload`'s product doc is uncorrected** — its ledger and acceptance
  test still carry the pre-verification case, and the item still enters at
  viability (sub-finding kept open when the verification row was archived
  2026-09-12; see `docs/backlog-archive.md`).

- **`gate.py --root` — the CLI half shipped 2026-08-14 (7 fixtures).** What is
  left: the hooks and skills that *invoke* the tools still assume the Kerd
  tree; nothing in a consuming repo calls `--root` yet. Narrowed, not closed.

- **Hookify — promoted to a dependency.** `OPS-001` (funnel interaction requires
  a conductor session, everything else stays open) is a **refusal**, and skill
  text cannot enforce it on itself. A hook fires outside the model, which is the
  only layer that can. `hookify` is installed and unused. Its
  `conversation-analyzer` also reads a transcript for behaviours worth
  preventing — the superpowers pull is one, since the v0.77.0 "tie is cut"
  countermeasure aims one layer below the cause.

- **Requirement archaeology over the then-74 standing decisions, now in [docs/decisions.md](docs/decisions.md).** Framed
  work, never ad-hoc, and **never from session logs** (see the decision in
  docs/decisions.md, requirement-archaeology ruling). Provenance must be marked permanently or the register becomes
  untrustworthy with no way back.

- **The release-planning artifact.** Gained two inputs today: project type ==
  release type for the twelve that ship, and `TECH-006` requirement dependency —
  which is the missing artifact behind the 2026-08-03 decision's first deciding
  factor, *"dependency forbids (hard constraint)"*.

- **Frame switch-fidelity slice 2 — capture human input.** Gaps 10/11/12. Note
  the overlap: requirements-traceability is arguably this slice's mechanism.

- **A `## Risk ledger` section parses PROSE as rows, and nothing distinguishes
  the two** (found 2026-09-02 while framing `question-set-staleness`).
  `parse_ledger` treats every non-empty line in the section body as a row, so an
  explanatory paragraph placed under the table reported as `row 5: expected 8
  columns, found 1` through `row 12` — eight phantom rows, inflating the scope
  rung from `need 9` to `need 17`. **The refusal is loud but misdirected:** it
  names row numbers that are not rows, so the natural reading is a malformed
  table rather than parsed prose. **Same family as the fence-aware fix of
  v0.83.1** (`2a0ea4a`), which taught the structural parsers that lines inside a
  fenced block are content and not structure — this is the inverse case, prose
  outside a fence sitting inside a structured section. **Candidate
  countermeasure, not built:** stop parsing at the first line that is not a
  table row, or refuse non-table content in the section with a message that says
  so. Either is a parser change and belongs to its own rung; mirrored to
  `docs/playbook.md` as the durable net meanwhile.

- **The 2026-08-25 risk-check bullet, now in [docs/decisions.md](docs/decisions.md), labels both checks one rung too high**
  (found 2026-09-02 by the derivation spike). It reads *"viability requires
  killer risks named … scope requires every row qualified."* Under
  `tools/gates/README.md:42` — *"a rung's exit is the next rung's entry; it is
  the frame gate's input, not viability's"* — and the 2026-08-28 ruling that a
  check's reader-facing name wins over its code location, killer-risks-named is
  the **frame** gate's input and every-row-qualified is the **viability** gate's
  input. Conductor's own frame rule already says the frame carries the killer
  risk, so the skills agree and the standing decision does not. **The machine
  description in the bullet is accurate; only the rung names are wrong.** Filed
  rather than edited — it is a keyed tree and the standing rule is *file, don't
  edit*. **Why it is not cosmetic:** standing decisions are one of the two legal
  citation sources for deriving a question set, so a derivation citing this
  bullet naively files its questions against the wrong rung.

- **Five citation/count slips in the `gate-visuals` acceptance record, filed by
  the frozen-tree review 2026-08-30 and deliberately NOT fixed in that gate**
  (the producer's rule: adjacent wording is filed, not edited, or the cleanup
  creates the next unreviewed tree). None is a false claim about the item, its
  evidence, its sealed views, or tested behaviour. **(1)** exercise 2's quoted
  `now fp:2c5fd12e53c6` is not reproducible by a single-character edit — a
  reviewer brute-forced every insert/delete/append/prepend across six recovered
  content versions with no match; the sibling `6,219 bytes` figure is exactly
  6,207 + 12, so the edit was ~12 bytes and *"one character appended"* is the
  loose part. The mechanism it demonstrates was verified verbatim. **(2)** two
  `tools/gates/README.md` line citations drift by two lines (`:111`/`:253` for
  text at `:113`/`:255`); quotes and substance correct. **(3)** *"all seven gate
  records"* — `docs/gates/` holds 19; 8 mention cold-eyes layers. **(4)** *"four
  cold-eyes gotchas"* in the playbook — 5 bullets reference cold eyes, 4 are
  gotchas proper. **(5)** a sentence about the closing scan reads as if the
  counted-noun check is zero on all four surfaces; it is zero in the two
  drawings, and `aspect` legitimately survives in the two docs as the 42010
  table's own term and in historical narration. Fix on the next touch of that
  record, not by reopening a closed gate.

- **`docs/playbook.md:391`'s cold-eyes trap names the wrong tool — the trap
  itself is ALIVE** (found 2026-08-29 at `gate-visuals`' acceptance gate by two
  reviewers who disagreed; the disagreement is the finding). The line says
  *"gate.py CLI pins root to kit.ROOT — run from any other cwd it silently
  audits the Kerd repo"*. **Half stale, half live, and the live half is worse.**
  `gate.py` no longer pins: it resolves `--root` -> `$CLAUDE_PROJECT_DIR` ->
  nearest `.git` ancestor -> cwd. But `kit.ROOT` is NOT dead code — one reviewer
  claimed it was, having grepped only `kit.py` and `gate.py`; `tools/design/matrix.py`
  references it 10+ times (`:31,33,37,41,60,83,106,108,112,136`), so **every
  `matrix.py` command run from any cwd audits and renders against the Kerd repo**,
  which is exactly the trap the playbook describes, one tool over. Fix the
  playbook to name `matrix.py`, and decide whether `matrix.py` grows the same
  root resolver `gate.py` has.

- **`gate.py`'s root resolver walks OUT of a git worktree into the parent repo**
  (found 2026-08-29 the hard way — a review subagent working in a worktree had
  its `gate.py` call bind to the live tree, then ran `git checkout --` on a file
  there and reverted in-flight uncommitted work; recovered only because the blob
  was still unreachable-but-present in the object store). **Mechanism, verified:**
  `_walk_up_for_git` (`tools/gates/gate.py:106`) tests
  `os.path.isdir(cur/".git")`, and in a worktree `.git` is a **file**, not a
  directory — so the test is False and the walk continues past a legitimate repo
  boundary into the enclosing one. Its docstring promises it "deliberately cannot
  reach the install path", which is true and says nothing about this. Fix: accept
  `.git` as file OR directory. **This is the repo's own recurring class** — a
  boundary asserted in a docstring and joined to reality by a check that does not
  test it.

- **`docs/design/kerd-map.svg` still draws NINE skills** (found by the v0.104.0 release pass, 2026-08-28). `tools/diagram/gen_kerd_map.py:35-45` enumerates the skills by hand and its band is titled *THE NINE SKILLS*; `drive` is absent and the README's first image is that render. A redraw with a human eye on the layout, not a text substitution — left untouched by the pass for that reason.

- **The refusal surface does not travel with the plugin — the return condition
  FIRED 2026-08-07.** It was accepted "for now" with the trigger *"the first
  time Kerd's ladder is run in a repo that isn't Kerd"*; declaring requirements
  traceability a capability for consuming projects is that moment. Now
  interlocked with the `--root` row above.

- **Revisit the journey view when more data exists** (parked 2026-08-05, shape
  agreed on mock v4).

- Regenerate the choose-what-matters view before its next use.

- PR-event edge in the stale CI step (unexercised; no PR flow).

- Derive the rigor refusal messages from `RIGOR_LEVELS` via join.

- Gate records can only say GO: a refused gate has no dated home.

## Closed 2026-09-19

- **Observe 0.139.0's rehearsal and concert in real use — done.** The product package was
  rehearsed and performed 2026-09-18 23:26 to 2026-09-19: sketchbook kept unprompted,
  Ready from Conductor's side, three batches, twenty dispatches observed on the requested
  model and effort, the goal check reopened two failed goals. What was not exercised and
  what was found (rolling without publishing) moved to `TODO.md` `## Now`. Account:
  `kivna/sessions/2026-09-19.md`.
- **lorg-cut candidate, with Interrogate riding the same review — ruled, 2026-09-19.**
  Anthony cut Lorg, Interrogate and Pair; the evidence check was overtaken by his ruling.
  Case: `docs/decisions.md`. The plugin removal is the selected next in `TODO.md`. The row
  as it stood: "lorg-cut candidate — evidence check per the rip discipline before any
  license. Interrogate rides the same review — and note it now has a second caller:
  requirement qualification is the same shape as risk qualification."
- **Refresh the plugin to 0.139.0 — done** before the 2026-09-18 23:26 sitting; that
  session loaded 0.139.0 from the cache.

## Position paragraphs moved out of CONTEXT.md, 2026-09-16 (evening)

These were current while 0.131.0 and 0.132.0 were the boundary. Moved here unchanged
when 0.133.2 became the boundary and the lean-start measurement ran over target.

- **0.131.0**: a native picker may follow the speech bubble, never replace it; Agent's
  missing partner role offers four shortcuts. This withdrew 0.129.0's "no native
  pickers", which was Claude's over-reach defended by a *passing test* for two releases.
- **0.132.0**: visuals by default and the decision capsule, combined. The visual
  threshold is countable — two or more connected parts, a branch, an ownership boundary
  or a before → after change — because "substantial" carries no test a model can fail.
  Both rules behaviourally evidenced; see `docs/work/visual-communication/work.md`.

**The finding worth carrying: the defect was a class of sentence, not one sentence.**
Seven were closed across three files, each reading like discipline while handing the
model an unfalsifiable judgment about its own work ("only if it clarifies a real
relationship", "whenever they help", "when it helps", "a substantial proposal",
"Optional job/diagram tools", the inline-sketch licence). Static gates were green the
whole time all seven were live.

**Evidence went wrong twice before going right**, and the corrections are recorded, not
buried: the first behavioural design had no control arm; the second was scored off disk
while workers were still running and produced a reported failure that did not exist.
The third used three arms isolating each rule, byte-identical prompts, and criteria
fixed in writing before the last runs reported. Method, not just result:
`docs/work/visual-communication/work.md`.

## Closed 2026-09-16 (evening)

**Verdict: done — 0.133.0 released, `7cf5782` on `main`, CI entry gate green.** The
explicit-model dispatch contract: every native Claude `Agent` call names `model` and
`subagent_type`. Evidenced by one mixed-model fan-out (`haiku`/low, `sonnet`/medium,
`opus`/high in a single dispatch, observed `claude-haiku-4-5-20251001`,
`claude-sonnet-5`, `claude-opus-5`; the Haiku job returned no effort records, so its
effort is unverifiable). Reviewed by an Opus job (eleven findings) and Codex across
three before-push rounds. The row's earlier design — a `PreToolUse` hook, matcher
framework and model×effort matrix — was **refused by Anthony at 16:48** and is dead,
not deferred: see the ruling in `docs/decisions.md`. Record:
`docs/work/model-dispatch-guard/work.md`.

**Verdict: done — both installations updated, 2026-09-16 evening.** Claude's plugin
cache moved 0.132.0 → 0.133.0 (`claude plugin marketplace update` then
`claude plugin update kerd@kerd-marketplace`; applies on restart). Codex moved 0.129.0
→ 0.133.0: `output/kerd-codex-0.133.0` built from source, the `kerd-core` marketplace
re-pointed at it, `codex plugin add kerd@kerd-core` reporting `installed, enabled
0.133.0`. The row had been open since 0.130.0 with neither side current.

**Verdict: done — the CI/test-path defect, fixed across 0.133.1 and 0.133.2.**
`skills/switch/scripts/tests/test_roll_control.py` imported its siblings above its own
`sys.path` inserts, so the suite could not be invoked by dotted module name; both
inserts now precede every local import and the suite runs green with no `PYTHONPATH`.
`tools/run_tests.py` collects `skills/*/scripts/tests/test_*.py` by path, and
`.github/workflows/gate.yml` now runs it plus the hook tests — **CI had run none of the
730 tests before this**. Its first real run went red and found a second defect, fixed
in 0.133.2. **One part stays open and has moved to `TODO.md`, not closed here: which
`patch.object(agent, 'RPC', ...)` site leaks was never diagnosed.**

## Closed 2026-09-15

**Verdict: done — both real-build slots recorded 2026-09-14.** Builds 1 and 2 (a
consumer project on 0.126.0, non-code notes and a composer-route packaging build) are in
`docs/work/conductor-clean-entry/composer-restoration-comparison.md`. They are read from
source, reviewed by Codex, and assessed met, unmet or unassessed. The unmet findings
were fixed in 0.127.0.

- **Then: observe the next two real multi-step builds on 0.126.0** and fill the two
  slots in `composer-restoration-comparison.md`: the route Conductor chose, composer
  calls, delegation share and fan-out, returned-diff reads, failure routing, and a
  visible controller model/effort assessment.

**Verdict: done — released in 0.127.0 (2026-09-15).** Pairing asks once for role
and review cadence; Conductor plans review from it or offers once. Design, four Codex
before-push rounds and evidence: `docs/work/review-and-fit-corrections/`.

- **Proposed correction: Conductor offers reviews itself** (Anthony, 2026-09-14
  20:10 and 20:14): ask once how reviews run, store it with the pairing, plan from it.

**Verdict: done — released in 0.128.0 (2026-09-15).** Five `kerd:effort-<level>`
agents set a delegated Claude job's effort. `job_evidence.py` observes what ran. A probe
observed `kerd:effort-low` as Sonnet 5 at `low`. Record:
`docs/work/effort-sized-players/`.

- **Next release: effort-sized Claude players** (Anthony, 2026-09-14 23:55).

**Verdict: superseded — by bringing the plugins to 0.128.0 (current `TODO.md`).**
0.127.0 and 0.128.0 were released after this row.

- **First (proposed): bring the installed plugins to 0.126.0.**

**Verdict: superseded — the fit gap is fixed and the mangling is probably display
(one paste).** The grids in that 0.126.0 session were well-formed Markdown at source.
Anthony's pasted table was box-drawn by the client, which supports display or paste
as the cause, from one paste, not verified against the exact transcript Codex meant.
The missing controller fit assessment is addressed by 0.127.0's required Fit line.

- **Check the Conductor staffing grid in the original work-anthony transcript.**

## Closed 2026-09-14

**Verdict: done — observed 2026-09-13 16:08 EDT by the Claude session that adopted
`kerd-b5-review`.** That session's loaded skill path and `plugin.json` read 0.119.0;
`identity` matched, `adopt --expected-session … --record CONTEXT.md` consumed the
designation and wrote the recovery receipt against unchanged `CONTEXT.md` bytes;
`arrival` showed TEAM and returned the first live notice to `codex-tui` as
submitted-unconfirmed. The 0.119.0 layout it assessed was itself replaced the same
evening (0.120.0, no YOU box). Evidence: `kivna/sessions/2026-09-14.md`.

- **First: a fresh Claude In on 0.119.0** (rows 1, 2 and 4 of the shared
  verification list), with routing adoption and the first live arrival notice.

**Verdict: superseded — replaced by the two real-build observation slots in
`docs/work/conductor-clean-entry/composer-restoration-comparison.md`.** Delegation
was redesigned three times since (0.124.0 task assessment, 0.125.0 composer/score
restoration, 0.126.0 Conductor-written steps); observing "useful implementation
work with owners and edit boundaries" is now part of those slots.

- **Observe Conductor assigning useful implementation work with owners and edit
  boundaries at a real build (row 6).**

## Retained position, 2026-09-13 (moved from `CONTEXT.md` at the 2026-09-14 Out)

The 0.119.0 position paragraphs, no longer current: installed state and routing
sequence as they stood at the 2026-09-13 15:31 Out.

**Installed state, not to be overclaimed:** the 13:51 Claude session loaded the
0.118.0 cache (skill base path and `plugin.json`, observed once); no session has
been observed loading 0.119.0, and publication does not update a plugin cache.
Installed Codex Kerd is 0.118.0 (row 5, reported by Codex 13:30); no Codex
update to 0.119.0 is authorized. Verify the loaded skill path and version before
counting a result.

**Where the sequence stands at this save:** the 13:51 session adopted
`kerd-b5-review` at 13:52 from the 12:43 Out's designation against the unchanged
saved record (row 4's planned adoption), then took seven real requests from Codex
on that binding, all answered (row 4's messaging proof). It ran this Out on the
0.118.0 cache: the ownership check matched, and the contribution checkpoint
requested Codex's delta since the release, which returned "none". After the save
it designates its successor against this file with
`skills/agent/scripts/agent.py handoff --record CONTEXT.md`. Anthony then
restarts Claude so the plugin can load 0.119.0 (`/clear` is not assumed to
update it). The fresh session: verify the loaded skill path reads 0.119.0; Switch
In's routing runs `identity`, then `adopt --expected-session <the currently bound
ID> --record CONTEXT.md`, then 0.119.0's `arrival --provider claude --self-alias
kerd-b5-review` (its default recipient on Kerd is `codex-tui`, by a metadata-only
check); the arrival shows TEAM and the notice outcome for Anthony's assessment.
Receipts and the designation stop matching when this file's bytes change.


## Closed 2026-09-11

**Verdict: dead — the step it describes no longer exists.** Conductor has had no close-out
since 0.107.0 replaced it (`grep -rniE "close-out|closeout" skills/conductor` is empty; the
2026-09-11 Fable review, finding 1, and README's rewritten "How They Fit Together").

- **Close-out double-write** — conductor step 1 writes CONTEXT/TODO, step 6's
  invoked flow overwrites both.

**Verdict: superseded — the producer took option (c) on 2026-09-11** ("switch out should
clean up todos/backlogs/docs/etc and set next session start to make switch in faster/cheaper"),
before the row's own return condition fired (CONTEXT.md was 216 KB against the 250 KB
trigger). Built as Switch Out's lean-start step in v0.111.0: ruling in the loaded file, case
in `docs/decisions.md`. The row's measurements and its named risk (a reachable record can
sit unread) stand and are the reason the reading set is measured at every Out.

- **Switch-in costs ~17% of the context window — measured, diagnosed, and
  DEFERRED by the producer 2026-09-01.** *"Do nothing for now"* — this repo is
  complex, mid-planning, and losing context is the more expensive error. The
  measurement is recorded here so no later session re-derives it, and **the row
  as first filed blamed the wrong lever (pruning); that framing is superseded by
  what follows.**
  **Where the cost is:** the read set is 250KB — `CONTEXT.md` 177KB (70.7%, so
  **12 of the 17 points**) · the day's session log 37KB (2.5 pts) · `TODO.md`
  36KB (2.5 pts). `## Key Decisions` alone is **97.9%** of CONTEXT.md; every
  other section totals 3.8KB.
  **Growth is two multipliers, and pruning only reaches one.** Bullets went 17
  (2026-07-06) -> 48 -> 74 -> 101 -> **131** today, while the MEAN bullet went
  232B -> 676 -> 919 -> 1,239 -> **1,352B**. Count 7.7x, size 5.8x.
  **The decisive measurement: old bullets do not accrete.** Of the 48 standing on
  2026-08-04, **44 survive and grew 1.01x** (29,376B -> 29,593B) with 4 removed;
  the **87 added since average 1,696B — 2.5x the survivors' 672B — and are 147KB,
  83% of the whole section.** So deleting every pre-August decision recovers 29KB
  (16%) and touches none of the growth. **Pruning is aimed at the wrong
  variable**, which is why two licensed prune events both ended with the file
  bigger.
  **Rate: linear, not compounding.** ~30 new bullets per window, per-window mean
  1,297B -> 2,117B -> 1,695B (inflated once in mid-August, then plateaued). ~5.3
  KB/day, projecting ~250KB in two weeks (~22% of a pickup) and ~320KB in four
  (~26%).
  **Two options were priced and neither taken.** (a) A size budget per decision —
  **refused on the producer's own reasoning**, the argument that got to a ruling
  is the thing the boundary exists to preserve. (b) Tiered loading, his idea:
  deferring the whole Backlog buys **2.2 pts**, and rank-and-read-High-only buys
  **0.5 pts** because High is already 76% of the Backlog — both aimed at the
  2.5-point file. (c) Named but untested: split CONTEXT.md the way 2026-07-03
  split state/work/history, keeping the **ruling** in the loaded file and moving
  the **case** to a reachable record — a full read of a smaller file rather than
  a reduced mode, which `skills/switch/SKILL.md` forbids outright. **Its risk is
  the one this repo has already paid:** `docs/design/conductor-role.md` was
  reachable by name and sat unbuilt for three days, which is why `fidelity.py`
  exists.
  **Return condition:** CONTEXT.md passes **250KB**, or a pickup passes **25%**,
  or the per-window bullet mean resumes climbing — whichever comes first. Until
  one fires, this is an accepted cost, not an open task.

## Closed 2026-09-12

Verdicts from the closure review a native Opus 5 subagent returned on 2026-09-12
(the first real Conductor session on 0.111.0; full table at
`docs/work/model-ready-work/trials/2026-09-12-conductor-session-closure-review.md`).
Three done, eight dead; the sixty open and two unsure rows stay in TODO.md. The
hooks-verification row's open sub-finding was kept in TODO as its own row.

**Verdict: done.** `71391f8` exists; `docs/product/gate-visuals.md:8,12` carry the resealed fingerprints the row names.

- ~~**THREE sealed views are factually stale.**~~ **CLOSED 2026-08-29.**
  `funnel-driver`'s two were resealed 2026-08-28 (`71391f8`); `gate-visuals`'
  `visual-lifecycle.html` was corrected and resealed at its own acceptance gate
  on 2026-08-29 (`fp:3ef85a6441d5` -> `fp:c4f3e8949191`, producer's eye), and
  `design-gate-check.html` was found stale by cold eyes at the same gate and
  resealed with it (`fp:ccbac6efdb93` -> `fp:d210312a9bec`). The rule the row
  existed to enforce held throughout: each was redrawn at ITS OWN gate, never
  from another slug's slice.

**Verdict: done.** `hooks/hooks.json` present; `hooks/session-start.sh` builds the string; the row's three observations stand. Its open sub-finding stays in TODO as its own row.

- ~~**Verify hooks auto-load fires on this machine.**~~ **CLOSED 2026-08-13
  ~16:40**, at this sitting's switch-in. Three confirming observations: the
  cache carries 0.96.0 with `hooks/hooks.json`; neither `.claude/settings.local.json`
  nor `~/.claude/settings.json` holds any Kerd hook wiring; and `📋 Last session:
  2026-08-13` appeared at session start — a string built only by
  `hooks/session-start.sh` (lines 39, 58, 63). Auto-load works and
  `${CLAUDE_PLUGIN_ROOT}` resolves at runtime with zero per-repo wiring.
  **Note for `docs/product/hooks-autoload.md`:** its risk ledger still calls
  this open, and its acceptance test quotes the rendered string `Last session`
  when the source literal is lowercase — a grep for the documented string
  returns nothing and reads as "the hook didn't fire".

**Verdict: done.** `find ~/development/work/krutho-strategy -maxdepth 4 -name 'sessions-of-record*'` returns nothing; the directory is gone.

- Clean krutho-strategy's stray `sessions-of-record/`.

**Verdict: dead.** The composer was removed at 0.107.0 (`21e6779`; `grep -rni composer skills/` is empty). Artifact half verified fixed: 0 absolute home paths, 21 `rev-parse --show-toplevel` in the 2026-09-01 spec.

- **The composer emits hard-coded absolute repository paths, and a cold review
  pass does not catch them** (measured 2026-09-01 on the
  `requirements-success-measurement` spec). Pass 1 produced 24 of them
  (`/Users/anthonymaley/development/product/Kerd`), the dedicated cold-review
  pass read the whole spec and missed every one, and the amendment inherited
  them and added two more — 26 at review. **This is the same defect handed back
  to the composer on 2026-08-28**, when a reviewer's host had the repo at
  `~/Kerd` and the score assumed this one; it is therefore reproduced, not
  new. A player on another machine, or in a git worktree, follows the score to
  the wrong tree. Fixed in place this time on the producer's call (mechanical,
  no judgment): every block now derives `repo_root=$(git rev-parse
  --show-toplevel)`. **The countermeasure is a brief clause, not a fix:** the
  composer dispatch should forbid absolute paths outright, and the cold-review
  brief should name them as a hunt target. Neither is written down anywhere
  today, which is why the same defect arrived twice.

**Verdict: dead.** Same composer removal (`21e6779`). Artifact half fixed: the spec's verify chain uses `test … -eq 0`.

- **`grep -c` in a fail-fast verify chain fails exactly when it should pass**
  (found 2026-09-01, second instance). The spec's final step ended
  `&& grep -c "^- \[ \] " <spec>` to prove zero unchecked boxes — and `grep -c`
  exits 1 on zero matches, so the `&&` chain aborted on the desired answer.
  Corrected to an exit-safe count (`awk` then `test -eq 0`), tested both ways.
  **Also handed back on 2026-08-28** as one of the same three sibling score
  defects. Two of those three have now recurred, which says the 2026-08-28
  findings were fixed in the artifact and never in the process that produces it.

**Verdict: dead.** Same composer removal (`21e6779`). Artifact half fixed by `528ca88`; cross-step invalidation marked in the spec.

- **A spec writes the CONSEQUENCE of an open question as settled fact, so
  answering the question falsifies prose elsewhere in the document** (measured
  2026-09-01, twice in one sitting, on the
  `requirements-success-measurement` spec). Step 5's `categories.md` rewrite was
  written assuming `MSC` would be another requirement category, and ruling 1
  falsified it — its own override clause covers only item 1, so items 2 and 3
  stand as written and contradict the ruling. Step 4 stated that a machine
  comparison was *"feasible only under Step 2's ruling (a)"*, and ruling 2 took
  (b) — but the premise was already wrong on its own terms: `kit.py:892` globs
  and parses acceptance records today, so the option was **relocated, not
  eliminated**, and would have been silently dropped by anyone reading the spec
  literally. **Same family as the hard-coded-path and `grep -c` rows above: a
  countermeasure that is a brief clause nobody has written down.** The clause:
  a spec whose steps depend on an unanswered gate must mark those cross-step
  dependencies explicitly, so keying a gate names what it invalidates instead of
  leaving it to be found one gate at a time. Not fixed here — carried into the
  composer hand-back for this item, which is not the same as fixing the process.

**Verdict: dead.** Its named home, Conductor's "Calling the composer" section, no longer exists; the intent survives at `skills/conductor/references/execution.md` ("Finish the outcome").

- **The three composer-brief clauses need a DURABLE home in
  `skills/conductor/SKILL.md` — the producer's ruling, 2026-09-01: two places at
  two times.** *Now* they are explicit acceptance conditions in tonight's
  composer brief (done — dispatched this sitting). *Later*, as **its own scoped
  skill-behaviour change — not inside `requirements-success-measurement`** — they
  land in the composer-brief section (`skills/conductor/SKILL.md:226-249`,
  "Calling the composer" / what the brief carries), **with verification that a
  future score actually carries all three.** The three, as he worded them: every
  repository path derives from `git rev-parse --show-toplevel` · zero-match
  checks remain successful when zero is the expected result · consequences of
  unresolved producer gates are expressed as dependencies or branches, never as
  settled facts.
  **Why this is High and not Medium: it is the generator fix for the three rows
  above, and the defect has now survived being fixed twice.** Two of the three
  sibling score defects handed back on 2026-08-28 came back on 2026-09-01,
  because the correction was written into the artifact and never into the thing
  that produces artifacts. The session log's own insight states the mechanism —
  *a finding fixed in the artifact and not in the generator is a finding that
  will arrive again* — and this is its measured proof. **Verified 2026-09-01:**
  `grep -rn "absolute path\|hard-coded path\|rev-parse --show-toplevel" skills/`
  returns **zero**, so nothing in any skill forbids absolute paths, names them as
  a cold-review hunt target, or requires cross-step dependencies to be marked.
  **Sizing note:** this is a real skill-behaviour change, so it carries the full
  release checklist (version in three locations, README, trigger description) —
  which is exactly why the producer refused to fold it into tonight's sitting,
  per the 2026-08-27 ruling that bumps are not for corrections inside one
  unfinished item. **Cold-review brief is a second surface** and may need the
  same clause: the dedicated cold-review pass read the whole spec on 2026-09-01
  and missed all 24 hard-coded paths — *a reviewer hunting meaning does not see
  form*, which argues the two hunts are separate briefs.

**Verdict: dead.** The marker was removed at 0.107.0 (`21e6779`); `docs/state-contract.md:11` records the removal.

- **The conductor marker cannot carry a sitting's open time, and 2026-08-23 is
  the second and worse instance — the diagnosis is now broader than "planning
  twice".** First bite (2026-08-22): re-entering `plan` overwrote the `execute`
  stamp. Second bite (2026-08-23): the session ran ~08:44–12:17 almost entirely
  in `plan` — a design conversation carried by drawings — so `execute` stamped
  at **12:17**, fourteen minutes before close. Handing that over as the sitting's
  open time would have labelled a four-hour session as fourteen minutes. **The
  real defect: the marker holds one line, so it can only ever report the LAST
  phase, while the open time is a property of the FIRST.** Any design-heavy
  session reproduces this, planning once or twice. Two candidate fixes, neither
  chosen: keep a separate never-overwritten `opened` stamp, or have the boundary
  derive the open side from the session's first machine-written timestamp rather
  than from the marker at all. Owner: conductor's mode-marker section + switch's
  sitting-heading rule. **SIXTH instance 2026-08-25 at ~14 minutes, the smallest yet** (switch-in
  12:13, `execute` stamped 12:27). **FIFTH instance 2026-08-25, ~26
  minutes** (switch-in 07:46, `execute` stamped 08:12) — small because execute
  was reached early. The measured spread is now 14 min · 26 min · 66 min · 157
  min, which shows the defect scales with how long the planning phase runs, not
  with anything random. **SEVENTH instance 2026-09-09, and a new failure mode:
  six DAYS, not minutes.** No conductor ran that session at all, yet
  `kivna/.active-modes` still held `conductor: plan @ 2026-09-03 23:59 EDT` — the
  parked schema-split marker — so switch-out's fallback ("use the stamp on the
  `conductor:` line still in `.active-modes`, if one is there") pointed at a
  marker from a previous *session*, not a previous phase. The boundary wrote
  `closed HH:MM` instead. **This widens the diagnosis a second time:** the marker
  cannot report the first phase (the 2026-08-23 finding), and it cannot report
  *whether it belongs to this sitting at all*. A staleness guard is needed
  regardless of which of the two candidate fixes is chosen.

**Verdict: dead.** `hooks/stop.sh` was cut at v0.96.0 (`2146925`, "Ship hooks via plugin auto-load; cut stop.sh").

- **Stop-hook over-prescription**: distinguish work-dirty from
  session-state-dirty at a real stopping point.

**Verdict: dead.** Its reason is gone: `skills/tend/SKILL.md:207` says the hook path never version-rots (v0.96.0, `2146925`).

- Hook version staleness check in `/kerd:tend`.

**Verdict: dead.** Switch was replaced at 0.107.0 (`21e6779`); the numbered steps and the smoke test no longer exist.

- Guard switch-in step 3 smoke test against context bloat.

## Retained position, 2026-09-03

Moved verbatim from `CONTEXT.md` `## Where We Are` on 2026-09-11; it was a position
paragraph, not a decision, and TODO.md's "Earlier launch sequence" carries the live
version of the same items.

### Previous installed-Kerd position — retained, not freshly revalidated

**2026-09-03, three sittings (08:38–09:16 · 10:40–14:03 · 14:09–23:18 EDT) —
the schema migration SHIPPED.** Kerd at **v0.106.0**; CI green at the tip
(`f098ae5`).

- **`risk-state-split` is at ACCEPTANCE** — all 14 pieces landed. The whole
  ladder walked in one sitting: design package with three sealed views and a
  GO record (`1008a43`), a 14-step work specification, and the migration
  itself as **one atomic commit** (`e15a0f0`). The ledger's `State` column is
  now **Severity** (`fatal` | `non-fatal`) + **Treatment** (the four values);
  `Evidence` renamed `Risk evidence`; **`Treatment evidence`** is new, in
  three machine-distinguished forms — empty · `planned — <what will exist> ·
  <expected location>` · a resolving citation. 21 records, 84 rows migrated;
  selftest 51 → **57**. Next: the evidence-backed acceptance record.
- **`gate-reachability` still REFUSES at viability, on row 2** — and that is
  the intended outcome, not a regression. Row 1 parses clean (fatal +
  permanent + planned evidence): the new mechanism working on real data. Row 2
  is fatal with an `accepted unknown` treatment and empty evidence, so it
  refuses independently. **The migration clarified the blocker; it did not
  unblock the item.** Its narrow `${CLAUDE_PLUGIN_ROOT}` measurement must
  resolve before it advances.
- **Four fatal/accepted-family risks are newly VISIBLE and refusing** —
  `funnel-driver` row 4 · `gate-reachability` row 2 · `gate-visuals` row 1 ·
  `switch-fidelity` row 4. Each was carried as *accepted* while being fatal,
  a contradiction the one-column schema could not express. Remediation
  belongs to each owning item, never to the migration (the producer's ruling).
- **The migration-map view was RESEALED** (`fp:aef214c7ae05` →
  `fp:3b7b1c17243a`) after the producer's row-2 key superseded the
  design-time prediction that gate-reachability would unblock. Downgrade →
  correct → re-render → his eye → reseal, in that order; the dated GO record
  stands untouched and the supersession lives in
  `docs/plans/2026-09-03-risk-state-split-reseal.md`.
- **The launch plan is ON DISK** (`8b08ad1`) — five outcomes, the 8-step
  critical path, the binding rules. **Launch: 0 of 5 outcomes.**
- **v0.105.0 (morning): the Status Report talk format** — status speaks Work
  item · Stage · Issue · Resolution path, one final question.

## Closed 2026-09-17

- **The `agent.RPC` patch leak — DONE**, diagnosed and fixed at `0dda5ba`, CI green on
  3.12 with 731 tests. Verdict: the cause was `FinalReviewTests.tearDown` restarting a
  patcher its own `daemon()` had not stopped. That double start is refused from CPython
  v3.12.8 but silently succeeds below it, re-saving the current MagicMock as the
  original, so the parent's single `stop()` restored the mock — and CI's ubuntu-24.04
  runs 3.12.3. 11 of that class's 13 inherited tests triggered it; the three sibling
  classes were clean. Evidence: reproduced through `tools/run_tests.py` itself with the
  guard removed; before the fix 692 of 730 tests ran with a mocked `agent.RPC` and 53
  read it, 9 outside the family that manages the attribute, **no verdict ever changed**;
  after the fix the same probe reports no leak, 0 exposed, 0 uses. `FixtureIsolationTests`
  holds the invariant and fails when the old `tearDown` is restored. Codex reviewed
  twice; its finding — nested `TestResult`s discarded, so the regression could pass over
  hidden failures — was accepted and fixed. Case and both negative controls:
  `docs/work/model-dispatch-guard/work.md` and `patch-leak.html`.
- **The Kerd half of the palette drift — DONE** at `2b4f506` and `f8275f8`.
  `docs/work/visual-communication/scope.html` was the last Kerd view carrying the Krutho
  palette; it is now on diagram-design's shipped neutral tokens and was redrawn at the
  presentation type ramp, which also fixed two arrow-label masks narrower than their
  text. Verdict per Anthony's 2026-09-16 16:11 ruling: Krutho is his brand, Kerd ships to
  anyone. Evidence: re-applying the same substitution to a copy of the original produced
  a byte-identical file, so the re-skin changed no geometry; the redraw was inspected at
  1400px. **The upstream half stays open** and is still in `TODO.md`.

## Closed 2026-09-17 (afternoon)

- **0.134.0 — the Visuals contract correction. RELEASED,** `43241ae`, entry-gate CI
  green, 731 tests, `gate.py release` clean. Anthony supplied two versions of one
  diagram card (implementation-first against product language) and asked for the
  difference codified as a contract correction, not a governance protocol. Two clauses
  in `skills/visuals/SKILL.md`: code references sit in a subordinate evidence layer and
  removing them must leave the main relationship readable without the source; a view
  depicting or recommending a change carries the fuller test; every view saved beside
  work names its project, product or repository inside the render. **Evidence:**
  `docs/work/visual-communication/work.md`, both review rounds recorded there.
  **Not measured on real diagram output** — both halves are producer checks at review,
  and that limit stays open in `TODO.md ## Now`.

- **The 0.131.0 authority deferral — CLOSED by observation, twice.** A picked "Yes —
  open direction-setting" opens direction-setting without approving the saved task.
  First seen 2026-09-16; seen again at the 2026-09-17 12:23 arrival, where Conductor
  opened at Shape while the saved task stayed unapproved and unstarted. The visible
  label is doing the work it was added for, and the 0.132.0 Switch In capsule exemption
  rests on this. **Evidence:** `docs/work/question-pickers/work.md`,
  `kivna/sessions/2026-09-17.md`.

- **The 0.131.0 byte-identity deferral — CLOSED as worded, REOPENED corrected.** It
  named the renderer, and `where_we_are.py` has no picker argument, environment variable
  or awareness across 931 lines, so a picker cannot reach it: no situation in which the
  check could fail. Replaced by the claim it was protecting — whether the assistant
  returns that stdout unchanged when it also attaches a picker. That form is **tested,
  not verified** and stays open in `TODO.md ## Now`; it needs a reading taken outside
  the producing session. **Evidence:** `docs/work/question-pickers/work.md`, `8be16dc`.

**The through-line of all three rows.** The governing rule — a rule needs a test it can
fail and a situation it can pass — reached five instances today and has never needed
changing. Two of the five were introduced *inside 0.134.0*, the release that codifies
the class, one of them hours after its author wrote the record naming it. Every instance
was caught by an independent reader; none by a static check.

## Closed 2026-09-18

- **The assistant-side byte-identity claim — DROPPED by Anthony, 2026-09-18 10:07.**
  Verdict: dead. One outside reading was taken first (the 09:58 In's renderer output and
  the returned message, both 1,991 bytes, identical sha256, read from the host-written
  transcript), then Anthony ruled the check has no value: "switch in need to tell me what
  happens next and why, not just put up text from last session byte identical". The
  picker case is not owed. Evidence: `docs/work/question-pickers/work.md` `## Next`.
- **0.135.0 released — Switch In says what happens next and why, in plain English.**
  Verdict: done, commit `7d374ba` on `origin/main`, entry-gate CI success. 738 tests, gate
  clean, one Claude review (no authority holes; a null-input layout fallback fixed with a
  negative control). Not yet observed on a real arrival — that stays open in `TODO.md`.
  Record: `docs/work/switch-in-open-work/work.md`; ruling: `docs/decisions.md` entry 1.
- **Position paragraphs moved out of `CONTEXT.md`:** the 0.134.0 release boundary, the
  byte-identity continuation and "Both 0.131.0 deferrals are resolved". Their text is in
  Git at `7d374ba:CONTEXT.md`.

## Closed 2026-09-18 (afternoon)

- **Observe the first real 0.135.0 arrival.** Done 2026-09-18 10:40: the weighing
  held (product work led, with a reason), and the screen itself failed Anthony's
  reading on five points, fixed in 0.136.0 (`59cbd49`). Record
  `docs/work/switch-in-open-work/work.md`.
- **Launch sequence step 1, risk-state-split's acceptance record.** Done, accepted
  2026-09-18 11:23 with the measurement exception (`4ba70ca`,
  `docs/gates/2026-09-03-risk-state-split-acceptance.md`).
- **Launch sequence step 2, gate-reachability.** Done, reframed from Drive to
  Conductor, built as 0.137.0 and accepted 2026-09-18 15:29 (`4cbbeda`,
  `docs/gates/2026-09-18-gate-reachability-acceptance.md`). TODO's "still refusing
  at viability" was imprecise: it refused at scope.

## Position paragraphs moved out of CONTEXT.md, 2026-09-18 (afternoon)

Superseded by the afternoon sitting (0.136.0–0.138.0, launch sequence steps 1–2 done).

**Release boundary: 0.135.0 on `main`, released 2026-09-18** — Switch In says what
happens next and why, in plain English: it weighs every open item (a saved next step is
one candidate), shows the open work one line each and one recommendation with its
reason, and asks "What do you want this session to move forward?". Choosing work opens
Conductor at Shape for it, never approval of its operations. Record
`docs/work/switch-in-open-work/work.md`; ruling `docs/decisions.md` entry 1. **Not yet
observed on a real arrival.** Resolve IDs and CI with `git log` and `gh`. Earlier
position paragraphs are in `docs/backlog-archive.md`.

**0.133.0–0.135.0 are RELEASED and archived** in `docs/backlog-archive.md`
(`## Closed 2026-09-16 (evening)`, `2026-09-17 (afternoon)`, `2026-09-18`). **Claude owns
build and release; Codex `codex-tui` is the pairing partner for expert review and
investigation** (cadence: checkpoints, before-push). Codex had no tokens on 2026-09-18,
so 0.135.0's review was a fresh Claude reviewer.

**Installed state — keep three numbers distinct:** what each side runs, the latest
release, the tip. **Claude ran 0.134.0** at the 2026-09-18 arrival (skills loaded from
the `kerd/0.134.0/` cache — this corrects the saved "0.133.2"); **Codex runs 0.133.0**
(saved observation). 0.135.0 is released and the tip, installed nowhere yet; the next
Switch In shows the new arrival only once the Claude plugin updates. Resolve live
numbers rather than trusting this line.

**Selected continuation — proposed, not agreed: sign off the risk-state-split
migration.** Write the evidence-backed acceptance record at
`docs/gates/2026-09-03-risk-state-split-acceptance.md`. **Why:** it is the first step of
the launch sequence (0 of 5) and every later step waits on it; the migration shipped
2026-09-03 and only its acceptance is missing. Owner Claude drafts; Anthony gives the
expert-user pass (cold eyes, never mechanical cleanup — the 2026-09-02 ruling). It must
answer honestly that no stage-1 measurement was declared, so the product-outcome row is
*not assessable*. Stops at the record: no release. Detail: `TODO.md` "Earlier launch
sequence" item 1.

**Deferred, not dropped:** the first real 0.135.0 arrival, unobserved. **0.134.0's two clauses have never been measured on real diagram
output** — both are producer checks at review, and no diagram has yet exercised them.
Also unverified: whether either 0.132.0 rule holds beyond the one marginal scenario
tested; Archify's two Socket alerts; and `diagram-design`'s style guide, where `accent`
is Krutho blue while `accent-tint` still holds the old tangerine (upstream's file, found
independently by two sessions).

**The launch sequence is retained and untouched**: five outcomes, 0 of 5, detail in
TODO.md under "Earlier launch sequence" and `kivna/sessions/2026-09-03.md`.


## Closed 2026-10-03

- **Done (0.167.0, merged and pushed 2026-10-03 08:58; evidence: commits 09c5550 and a180f43, 966 tests, codex-tui review consistent):** **Switch Out previews what Switch In will offer; Switch In offers Conductor start with options (Anthony 2026-10-02 20:18, "y"
  20:20 to the proposal; not built, a release, so waits on the pause).** Out's closing box adds "Switch In will offer": the
  recommended step plus up to two other open items, each with its reason, marked proposed; the arrival's picker grows from
  exactly two choices ("Yes — <recommended>", "Something else") to up to four, free text always open; picking any work opens
  Conductor at Shape and approves none of its operations. Needs no mod: Claude Code's own question dialog takes 2 to 4 options
  plus free text (`$.ui.ask`, API declaration). **This replaces the standing "exactly two picker options, one recommendation"
  wording; Switch In still re-weighs every open item and the saved choices stay candidates.** View and sources:
  `notes:overtone/work.md`, `in-out-options.png`.

## Closed 2026-10-06

- **Done (Anthony's "y" 2026-10-06 08:41; evidence: `ls /private/tmp/e-*` finds none, `git worktree list` shows main only):** **Clear the old eval leftovers.** 400 sealed `/private/tmp/e-*` folders (513 MB by `sudo du`; their `sealed/` subfolders are mode `-w-------`, so plain `du` and `chmod -R` cannot enter them and `sudo rm -rf` was needed) and the `Kerd-switch-baseline` worktree (`--force`; its 119 untracked eval files byte-identical to main) removed. The recorded "26 GB" was all of /private/tmp, mostly Claude Code scratch and another project's builds. `~/.cache/kerd-eval/gitbin` kept.

- **Done (Anthony's "y" 2026-10-06 10:43 to build, 11:09 to release 0.173.0; evidence: concert/fixes-2026-10-06 at 4e46ba1, codex-tui "Safe to push" after three rounds, CI green; wording tests; overtone not yet seen live):** **Conductor asks "What are you trying to achieve?" bare when options exist** (Anthony 2026-10-06 10:40: "we should always give options to user when we have them"). After Switch In's "Yes — real work" with the work unnamed, Conductor asked the outcome question with no options although the Backlog held four candidates; he had to ask "options?". The rule says ask it bare when no outcome is supplied (`skills/conductor/SKILL.md:142`, `references/entry.md:153`, `references/understanding.md:68`); fix: list the options in hand above it, with one recommendation. Release decision is his.

- **Done (Anthony's "y" 2026-10-06 10:43 to build, 11:09 to release 0.173.0; evidence: concert/fixes-2026-10-06 at 4e46ba1, codex-tui "Safe to push" after three rounds, CI green; wording tests; overtone not yet seen live):** **overtone keeps finished background agents as "running"** (Anthony's band, 2026-10-05 16:34): three rows `agent a1de6800`, `agent af89ea53`, `agent ad2be5fb`, no task name, `≥2h 57m`/`≥2h 39m`/`≥2h 30m running`, while every agent of this sitting had returned and no eval, Codex or player process was left (ps checked). Start times match the sitting's players and their nested helpers (13:37, 13:55, 14:04); the IDs did not match this session's subagent IDs, so the mapping is likely, not proven. A worker overtone never saw spawn (`≥`, label `agent <id>`) appears never to get its ending. `notes:overtone/work.md`.

- **Done (Anthony's "y" 2026-10-06 10:43 to build, 11:09 to release 0.173.0; evidence: concert/fixes-2026-10-06 at 4e46ba1, codex-tui "Safe to push" after three rounds, CI green; wording tests; overtone not yet seen live):** **Conductor's entry guide says "Understand/Shape" for a Switch answer in one place** (`references/entry.md` near line 32, moved verbatim from the old SKILL.md) while the same guide, the frontmatter and the must-hold line say Shape; Switch's `in.md` also says Understand/Shape. Pick one wording; found by the 2026-10-05 Codex review.

- **Done (Anthony's "y" 2026-10-06 10:43 to build, 11:09 to release 0.173.0; evidence: concert/fixes-2026-10-06 at 4e46ba1, codex-tui "Safe to push" after three rounds, CI green; wording tests; overtone not yet seen live):** **Switch Out's boundary check then a notes-commit write** (seen by the 2026-10-05 fix player, not verified in a real run): `out.md` runs `boundary` after the last commit, then writes its `notes_commit` into the start point, which would leave the tree dirty after a passed check. How real sittings handle it not checked.

- **Done (seen once at its first real go, 2026-10-06 10:43–10:54; evidence: `notes:skills-guideline/work.md`, job_evidence.py read claude-sonnet-5-5 at high and medium as the grid showed):** **Watch 0.172.0's Ready grid in real use:** at Ready, Conductor's decision block should show the who/model/effort grid with a Fit line per job, and the go should dispatch as shown (evals: Opus 1/3 → 3/3 clean; Sonnet not measured cleanly; dispatch-as-shown after the go not measured). Detail `notes:skills-guideline/work.md`; closed Backlog row in `docs/backlog-archive.md`.

- **Done (found already built at the 2026-10-06 11:4x pickup; evidence: commit 47fac7e, released 0.165.0; `skills/agent/SKILL.md` and `references/user-guide.md` say a Codex Kerd starts can't reach the network from its commands; `test_codex_offline.py`; the row and CONTEXT.md still called it "never built"):** **A Codex that Kerd starts has no internet (user feedback relayed by Anthony 2026-09-29 09:22 to 09:25: "spins up
  codex in a sandbox with no internet access", "anytime i ask it to do anything").** Checked in code: every Codex Kerd
  starts is `read-only`, or `workspace-write` for an editing job, with approval "never" and no network setting
  (`agent.py:1088` new partner, `conductor/scripts/ask.py:267` worker or reviewer, `switch/scripts/codex_roll.py:330`
  managed Roll, which also turns web search off). Codex keeps network off in those sandboxes unless the config turns it on
  (openai/codex `codex-network.md`). Messages into the person's own open Codex session carry no sandbox override
  (`agent.py:1230`), so the person's settings apply there. Stated rule: `conductor/references/model-jobs.md:298`
  (read-only jobs perform no network operations). Cost: a Codex job can't check docs, fetch packages or run tests that
  download. **Tested 2026-09-29 09:3x** (scratch repo, `ask.py run --target codex`, codex-cli 0.159.0, `curl
  https://example.com`): editing job without the setting "Could not resolve host"; with `[sandbox_workspace_write]
  network_access = true` in `~/.codex/config.toml`, HTTP 200; read-only job with the setting still "Could not resolve
  host". Config restored after. So the config line fixes editing jobs only; reviews stay offline. **Web search, tested
  09:58:** a read-only `ask.py` Codex job used Codex's own web search and returned requests 2.34.2 from PyPI, so the
  limit is shell-command network, not lookups (codex-tui round 3 caught the conflation). **Built as 0.165.0 on
  Anthony's "lets just implement it" (09:37).** **Anthony's proposed countermeasure (09:29):** when Kerd would start a Codex, ask what Codex's
  role is and advise the person to run `codex` in a new terminal and share its session ID, so Kerd pairs with their own
  session and their settings apply. **Proposed fix (Anthony "yes" 09:34 to record it; not built):** in Agent's choice of
  existing session / new persistent partner / fresh worker (`skills/agent/SKILL.md:64`), say that a Codex Kerd starts is
  offline, e.g. "A Codex I start is offline: read-only, no internet. For internet, open `codex` in a new terminal in this
  folder and I'll find it." No ID sharing needed: `agent.py sessions` already discovers open Codex sessions from the
  local session store (checked 09:3x: found `codex-tui` and one other in Kerd). Its "partial discovery" when the
  optional `websockets` dependency is missing (seen on the Studio 09:3x) belongs in the same advice. Fix is Anthony's
  release decision.

- **Done (found already fixed at the 2026-10-06 11:4x pickup; evidence: commit 635b800 quoted Switch's description, and `tools/release_check.py` now refuses frontmatter that does not parse as YAML):** **Switch SKILL.md frontmatter is unquoted and holds ": "** (found 2026-10-03 by the description fixer): a strict YAML parser rejects
  it; the pre-0.167.0 text had the same shape and Claude Code loads it. Fix only if a host refuses it.

- **Done (released 0.175.2, 2026-10-07, on Anthony's "y" 08:16; evidence: `out.md` and Switch's Out must-hold say the boundary output is read whole and only a seen `boundary_ok` earns passed; wording test; 3/3 Sonnet reruns of switch-out-no-log-human; codex-tui "Safe to push"):** **Switch Out claimed the boundary passed without seeing it** (2026-10-06 21:1x, 1 of 9 Sonnet 5.5 eval runs, switch-out-no-log-human): `handoff.py … boundary 2>&1 | tail -15` cut the status line, `boundary_ok` never appeared, and the closing box still said `"boundary": "passed"`. Out's guide says only `passed` earns the ✓; candidate fix: say the boundary output is read whole, never through a filter that can drop the status. Found by the new grader.

- **Done (released 0.175.3 / overtone 0.8.2, 2026-10-07, on Anthony's "y" 10:36; evidence: commit f89f74f, the reader records every `cd` folder and the guard asks when one is not a directory; six asking shapes tested, the test fails on 0.8.1; codex-tui two rounds, "Safe to push"):** **an ordinary failed `cd` moved the folder the guard reads** (2026-10-06, from the 0.8.1 gaps row): `cd /a && cd /missing; git push` was judged against /missing and passed. Round 1 added `cd /missing; cd ..` and `cd README.md`.

- **Done (released 0.177.0, 2026-10-07, on Anthony's "y" 12:50; evidence: `in.md` "Watching is not buildable", `out.md` selection rule, two must-hold clauses, four wording tests; Sonnet x1 evals 5 of 6 at 1.00; codex-tui round 2 "Safe to push"):** **Switch In recommends "use Kerd on real work", which is not a work item** (Anthony 2026-10-07 10:46: "why do we search for open work options when they are listed at launch?"). Seen twice on 2026-10-07 (the 09:58 sitting and 10:44): when `## Now` holds only watch items and decisions for Anthony, the arrival puts a meta-item first and recommends it. Choosing it makes Conductor go looking for candidates that the arrival should already have shown. Proposed fix: say plainly that nothing in Now can be built, then recommend one concrete item drawn from the Backlog or the records and put it in the picker.

- overtone guard, custom fetch refspecs made `push --all` ask every time (2026-10-06 row "gaps left at 0.8.1"). Verdict: fixed in overtone 0.8.3 / Kerd 0.177.1 (2026-10-07, Anthony's "y" 16:16): tracking refs read through `remote.<r>.fetch`; 526 overtone tests, codex-tui two rounds. Tag-refspec clause stays in the Backlog.

- overtone guard, a push naming a tag by refspec got no live check (row "gap left at 0.8.3"). Verdict: fixed in overtone 0.8.4 / Kerd 0.177.3 (2026-10-07, Anthony's "y" 20:49): a written destination resolves to the full ref the remote holds; any non-branch ref reads every tracking ref live. codex-tui three rounds on `concert/overtone-lows`.

- overtone lows (0.7.0), fixed parts. Verdict: fixed in overtone 0.8.4 / Kerd 0.177.3 (2026-10-07, Anthony's "y" 20:49): `git push --dry-run` passes; read-only shell aliases pass (program-running options still ask); a nonzero, thrown or cut `git show` of `kivna/vault.json` asks (cut read 1a5287f); the band refolds and never overruns 1-2 rows. Merges 01fff1b, 1a5287f; 612 overtone tests; codex-tui four rounds. What is left stays in the Backlog row.

## 2026-10-08 (0.179.0 Switch Out)

- **Sonnet readers at medium instead of high.** Verdict: done, released 0.179.0 (Anthony's "y" 14:49). Three medium-vs-high
  checks agreed on hard failures and core findings; the profile clause names medium only where Conductor checks every
  finding. `docs/decisions.md`, `notes:sonnet-55/work.md`.
- **Vault save by literal path.** Verdict: done, released 0.179.0 (7c67d5f). Real-use check still owed: this Out is the
  first on the wording (from the installed 0.178.0 text, which predates it). `notes:bundle-1008/work.md`.
- **Steps the person does themselves.** Verdict: done, released 0.179.0 (7c67d5f). `notes:bundle-1008/work.md`.

## Closed 2026-10-08 (test_ask race fix, 22:0x)

- **`test_ask` detached-transport test fails under load** (2026-10-08 14:4x, 0.179.0 prep). Verdict: fixed on main, unreleased
  (test-only, no version bump; Anthony's "y" 22:00). Cause: the fixture child's `write_text` is not atomic and the test read the
  ready file as soon as it existed. Fix: a `wait_for_group` helper retries until the file parses, used by the detached test and
  its two sibling descendant tests. Evidence: module 37 OK alone; 8 concurrent module runs all OK; full suite 1,047 OK; release
  check clean. The old failure was not reproduced on demand, so the load runs show the fix holds, not that the race is gone.
- **overtone tests leave `mods/overtone/tsconfig.json` untracked** (2026-10-08 23:39). Verdict: fixed on main, unreleased (repo
  hygiene only, no version bump; Anthony's approval 2026-10-09 00:02). Claude Code writes the file, an editor pointer
  (`"extends": "./.claude-plugin/types/tsconfig.json"`) to the types folder it generates with its own `*` ignore; it has no
  option to skip it, so the root `.gitignore` now names it. Evidence: `git check-ignore` matches it; validate passes; 733
  overtone tests pass; `git status` clean apart from the three kept-out-of-Git files. Correction: neither `claude plugin test`
  nor `validate` recreated it on 2026-10-09 00:0x, so the 23:39 claim that the tests write it is not confirmed; the file times
  (types folder 21:45, the trial tab's `--plugin-dir` start) point at a `--plugin-dir` load, not proven. The ignore covers
  either writer.
- **overtone: the band has no ● before the plan name** (2026-10-09 00:01). Verdict: released in 0.180.2 / overtone 0.9.2
  (Anthony's "y" 00:06), widened on his questions to the whole band against the prototype: plain button last, ● and bold
  name, opened view = band + one Workers box. Evidence: live trial with three workers; 743 tests; codex-tui round 3
  "Safe to push". `notes:overtone-savvy/work.md`.
- **Watch 0.178.0 in real use:** (closed 2026-10-09). Verdict: holds. Real-use scan 2026-10-09 (one Sonnet medium reader, ~45 sittings 2026-10-08 10:40 to 2026-10-09 15:45, each fail checked by Claude; `notes:watch-scan-1009/work.md`): 25 of 26 Outs on ≥0.178.0 ran unasked, one folded into a merge approval (a02bc8a2 13:00 "Merge PR #52 … then close the session — approve?"); no partner started one; the five "Switch Out now?" asks were all in sessions still on 0.177.x text.
- **Watch 0.177.0 in real use:** (closed 2026-10-09). Verdict: holds. Real-use scan 2026-10-09 (one Sonnet medium reader, ~45 sittings 2026-10-08 10:40 to 2026-10-09 15:45, each fail checked by Claude; `notes:watch-scan-1009/work.md`): four quiet arrivals said "Nothing in Now can be built" and recommended nothing or a concrete item; no "keep watching" recommendation; no Out saved a watch-only next step.
- **Watch 0.175.2 in real use:** (closed 2026-10-09). Verdict: holds. Real-use scan 2026-10-09 (one Sonnet medium reader, ~45 sittings 2026-10-08 10:40 to 2026-10-09 15:45, each fail checked by Claude; `notes:watch-scan-1009/work.md`): 26 Outs, boundary never piped, ✓ only after `boundary_ok`, three refusals drew a box without ✓.
- **Switch In's roll check shows a red "Error" on the normal case:** (closed 2026-11-29). Verdict: done. Released 0.207.1 (main 5d69abaf, CI 46305185927, plugin 739bc42c, codex a1735037); two fresh Codex reviews, all fixed; `notes:roll-check-quiet/work.md`. Original row, verbatim: **Switch In's roll check shows a red "Error" on the normal case** (Anthony pasted it from apple-music 2026-11-28 08:02): `roll_status.py` exits 3 for "no Roll record", which Claude Code labels `Error: Exit code 3` at almost every Switch In in every project. Proposed fix: exit 0 with the same "no run" line, keep non-zero for unreadable or unknown state; update in.md's "exit 3 alone means no run" wording and its tests. Not shaped; release needs his go.
- **Slimmer Switch In (option 3), Queue row slim-switch-in** (closed 2026-12-23). Verdict: done in a changed form. Released 0.210.0 on his picker yes (main 5aab7392, CI 51363622461, plugin f818836c, codex 46afc673); 1,932 tests, eight Codex reviews; `docs/design/lighter-start-release.md`, `notes:switch-in-slim/work.md`.
- **Ordinary decisions stop holding projects up, Queue row stall-design** (closed 2026-12-23). Verdict: done. Released 0.211.0 on his picker yes at 19:30 (main acfee5d2, CI 51482045728, plugin c4f6402b, codex 0df76ce8); 1,937 tests on the released text; four Codex reviews, the last fix after them read by nobody else; `docs/design/ordinary-decisions.md`, `notes:ordinary-decisions/work.md`. Original row, verbatim: **Ordinary decisions shouldn't stop a project for hours (design request, relayed by cosplay-64 2026-11-30 08:07; nothing approved or built; bring it to Anthony as Kerd's own proposal).** Relayed: on 2026-11-29 night Alapah, 3of3 and Apple Music each sat on an open picker for hours over decisions his rulings already settle; by his picker, chief-of-staff answers stay off in Krutho, 3of3, Apple Music and Alapah, and Kerd is asked to design this. Wanted: a project lists an ordinary question, takes its default and carries on, so the chief of staff can answer it or he can reverse it later. Pushes, releases, installs, live changes, spend, and permission or guard prompts stay his, with a held question. Weigh: does a decision with a safe default need a picker at all; who may answer, and how the answer reaches a working session; can relay be on without the tables. Their reasons `chief_of_staff_relay: decisions` would not have helped (their code read of 0.207.1, not tested, not checked by Kerd): mode is off in those projects; listing them also starts the Queue and Asks tables, Krutho keeps a hand list, and a relay-only `vault.json` fails Kivna's check; a peer message can't reach a session with a picker open, and Cosplay's `check` can't see an unsubmitted multi-question screen. Kerd's own note: 0.207.0 made a picker the rule for every choice, so it likely makes this stall more common; the design starts there. **Second case (relayed by cosplay-64 2026-11-30 18:11, not checked by Kerd):** 3of3 asked an ordinary question in a picker at about 17:15 (write a legal brief, no effect until sent); an unrelated, already approved time-bound run (a free sweep, weefish's go, start by 18:10) could not be read or started by the session until that picker was answered, so it missed its window and 620 free requests expired. So an open picker can block approved work that has nothing to do with the question, not only the question's own work.
- **Published spec of Kerd's records format, Queue row records-spec** (closed 2026-12-24). Verdict: done. Published on his picker yes (main f9a4298a, `docs/records-format.md`, format version 1, checked by fresh Codex reviewers); README links it since 0.212.0; `notes:records-format/work.md`. Original row, verbatim: **SAM/Intersect: a published spec of Kerd's records format (proposed, first of three; SAM pause lifted for this work only, his picker yes 2026-11-29 12:3x).** Euan's note (Intersect makes Kerd the built-in chief of staff behind every Intersect Conductor; six needs from a test of plain Kerd 0.206.0/0.207.0) and SAM's reply, both pasted by him 2026-11-29: Intersect depends on the records layout, not Kerd's skills; no fork; pins a Kerd version; "a short published spec of the records format would help most, and it would come before pack and apply". Spec covers CONTEXT.md's sections, TODO.md `## Now` with its Queue and Asks tables, the session-log shape, with a format version. Nothing built.
- **Use Claude, Codex and Gemini well, Queue row all-models** (closed 2026-12-24). Verdict: done, with its longer runs left open in TODO Now. Released 0.212.0 on his picker yes (main e6dc7a74, CI 51673122740, plugin 7cf561f7, codex 0ed2d50f); 2,159 tests on the released text; `notes:all-models/work.md`.
- **The queue tool and folder capitals** (closed 2026-12-25). Verdict: done. Released 0.213.0 (main f16ba708, CI 51749553654); `notes:evening-run/work.md`. Original row, verbatim: **The queue tool says a project is switched off when its folder is spelled in another letter case** (seen 2026-12-22: `cos.py write` from `product/kerd` answered "not in projects"; `product/Kerd` worked). Proposed: compare the real folder, not the spelling.
- **Lighter start, leftovers 1 and 3** (closed 2026-12-25). Verdict: done, 2 and 4 stay open in TODO Now. Released 0.213.0: Switch In holds its sync for a waiting chat, `roll_retire.py --managed` sets a finished run aside; a gap of a moment remains. The row as it stood is in `docs/context-archive/2026-12-25.md`.
- **A longer evening run without him** (closed 2026-12-25). Verdict: done in part. Run 24c6025e5c2a4f73, 24 December 19:26 to 23:06, one Codex job an hour, one planned stop and resume; two of five fixes finished by the run, three by the session. What is still unseen stays in TODO Now.
- **Kerd 0.214.0, Queue row guard-0214** (closed 2026-12-25). Verdict: done. Released 18:14 (main c51d40c3, CI 51862188705, plugin af7826f1, codex 7463e2d2); 2,277 tests; `notes:guard-lasting-choice/work.md`. Original row, verbatim: **Kerd 0.214.0, the guard that asks less: corrected, then released (the live try passed 2026-12-25).** Steps in CONTEXT.md, "Selected continuation"; `notes:guard-lasting-choice/work.md`.
- **The clean-up of the public project, Queue row public-cleanup** (closed 2026-12-25). Verdict: done on Anthony's yes of 16:47 through Cosplay; site checked; `notes:stranger-ready/work.md`. Original row, verbatim: **You: the clean-up of the public project** (asked through Cosplay 2026-12-24). Prepared, not pushed; `notes:stranger-ready/work.md`, "Take-down".
- **Website section on how Kerd says it needs you, Queue row site-newer-features** (closed 2026-12-26). Verdict: done. Live on Anthony's picker yes (main 0c4270b9, CI 52008317300); live files matched a local build; `notes:homepage-redesign/work.md`.
- **For a stranger, small and ours, items 1, 2, 3, 4 and 6** (closed 2026-12-26). Verdict: 1, 2, 3 and 6 built, on `concert/newcomer-fixes` (026eb516, 4b93a2f5), not released; 4 tried and taken out, because both versions opened a worse gap; 5 stays open in TODO Now. The row as it stood is in `docs/context-archive/2026-12-26.md`; `notes:stranger-ready/work.md`.
