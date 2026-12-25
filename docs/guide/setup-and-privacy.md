# Setup, privacy, updating and removing

- [What you need](#what-you-need)
- [What leaves your computer](#what-leaves-your-computer)
- [Keep working notes private](#keep-working-notes-private)
- [What stays on your computer](#what-stays-on-your-computer)
- [Update](#update)
- [Status line](#status-line)
- [Remove Kerd](#remove-kerd)

## What you need

Kerd runs on macOS or Linux. Windows is not covered.

| Needed | What it is for | Oldest version |
|---|---|---|
| Claude Code | Kerd runs inside it | No oldest version is recorded for Kerd itself. The overtone add-on needs 2.1.288 |
| Git | Saving your place and picking it up. Each building job also gets its own Git copy of the project | The view of all your projects needs 2.36. No oldest version is recorded for the rest |
| Python 3 | Kerd's helper scripts | It depends on the part: see the next table |

| Part of Kerd | Oldest Python |
|---|---|
| Switch In and Out, reviews, single building jobs | 3.9 |
| The live view, and plans that run without you | 3.10 |
| The full list of Codex sessions, and ongoing Codex partners that Kerd starts | 3.11, for an add-on called `websockets` that Kerd asks before installing |

Python 3.10 is the one to aim for. On 3.9 the live view and unattended plans stop with an
error as soon as they start.

Everything else is optional.

| Optional | What it is for | Without it |
|---|---|---|
| tmux | Opens the live view in its own window, and lets a long Conductor chat move itself into a fresh session | Kerd prints the command for you to run |
| `gh`, GitHub's command | Claude uses it when your work needs GitHub, such as a pull request. Overtone uses it to ask whether a repository is private | You do those GitHub steps yourself. Overtone can't confirm that a repository is private, so its guard asks you more often |
| Codex | Reviews of Claude's work, and building jobs | Reviews go to a different Claude model, and Kerd says so |
| Gemini, through its command `agy` | Reviews and building jobs | Kerd uses the others |
| diagram-design or Archify | Drawing diagrams. One is enough | Kerd offers to install one and asks first. With neither, it says the diagram is not drawn |
| Obsidian | Reading the notes Kivna keeps | The notes are ordinary Markdown files, so any editor opens them |

A plan that runs without you needs at least two of Claude, Codex and Gemini, because every
piece is reviewed by a different company from the one that built it.

## What leaves your computer

Kerd has no server. Work leaves your computer through the AI tools you are signed in to,
through Git, and through one download from GitHub. What each AI company then does with it
depends on your account there. Kerd can't see that.

### Anthropic

Kerd runs inside Claude Code, so whatever Claude reads or writes in a session goes to
Anthropic, with or without Kerd. Kerd adds more of it: the agents it starts for a build,
and Claude reviewers.

### OpenAI, through Codex

If Codex is installed and signed in, Kerd may use it without asking you separately. When
Claude has built something, the review goes to Codex by default. Conductor can also give
Codex a building job inside work you have agreed. Kerd says which model is starting and
what it may edit. That is a notice, not a question. When it shows you a plan to approve, the
plan lists who does each part.

The request holds the job and the names of the files to read, and sometimes the changes
themselves. Codex reads the rest from your project.

If you have paired a Codex session with the project, Switch In also sends it a short notice
that you have arrived.

### Google, through Gemini

Kerd starts Gemini only for single jobs. Its instructions tell Claude to ask you before
the first job that would show Gemini private material. Material that is already public
can go without a question.

### Plans that run without you

You agree the plan first, including who builds and who reviews. After that it sends each
piece to those companies with no further question. It refuses to use Gemini unless the
piece says its material is public or approved by you. The program checks that the line is
there. It can't check that it is true.

### What these limits don't do

- Asking before Gemini, and leaving out a company you named, are instructions Claude
  follows. No program enforces them outside an unattended plan. To be sure Kerd can't use
  Codex or Gemini, sign out of that tool or don't install it.
- Kerd limits where a building job may write. It does not limit what Claude or Codex
  workers may read to your project folder.
- Kerd does not remove passwords or keys from what a worker can see.

You can say "don't use Codex on this project" at any time.

Before it hands out work, Conductor also asks each tool how much of your allowance is left.
That request carries no project material.

### GitHub and your Git remote

- **Your saved work.** Switch Out commits `CONTEXT.md`, `TODO.md`, the session log in
  `kivna/sessions/`, the working notes in `docs/work/`, and older material it moves into
  `docs/`. It may run by itself when the
  agreed work is finished. It pushes only where you have allowed pushing, but any later
  push of that branch sends those commits too. **In a public project, a push publishes
  them.** They hold what you asked for, what was decided and why.
- **Checking for newer work.** In a project with a `kivna/` folder, Kerd asks your Git
  remote for changes each time a session starts. Switch In may fetch too.
- **Conductor's model list.** Before a job, Conductor may download a short page of advice
  about the chosen model from Kerd's public repository on GitHub. GitHub sees the name of
  the page and your internet address, as with any download. No project material is sent.
  Kerd keeps the page for seven days before asking again. To stop the download, set
  `KERD_CATALOGUE_OFFLINE=1` in the environment Claude Code runs in. Kerd then uses the
  copy it came with.
- **Overtone.** If you installed it, its guard asks GitHub whether a repository is private,
  through `gh`.

## Keep working notes private

You can move the working notes out of the project and into a folder of your own. You don't
need Obsidian for this.

1. Choose a folder outside the project that has its own Git repository with at least one
   commit. This example uses `~/notes`.
2. Make a folder for the project's notes: `mkdir -p ~/notes/my-project/work`
3. In the project, create `kivna/vault.json`. If you already have one, add only the
   `work_notes` line.

   ```json
   {
     "vault": "~/notes",
     "folder": "my-project",
     "name": "My Project",
     "work_notes": "vault"
   }
   ```

4. Commit `kivna/vault.json`. Kerd won't pick up private notes while that file is unsaved.

New working notes now go to `~/notes/my-project/work/`. Switch Out saves that repository
too, and pushes it under the same rule as the project. If it has a remote, make that remote
private. Kerd doesn't check.

This has limits:

- `CONTEXT.md`, `TODO.md` and the session logs still go in the project. No setting moves
  them. If those must stay private, keep the project's repository private.
- `kivna/vault.json` is committed, so the folder path in it is visible.
- Notes you committed before are not moved, and they stay in the project's Git history.

## What stays on your computer

Kerd keeps these outside your saved work. Git does not send them with a push.

| Where | What it holds |
|---|---|
| `~/.cache/kerd/jobs/` | A full copy of the project for each building job. Kerd does not remove them |
| `~/.cache/kerd/runs/` | A full copy for each unattended plan |
| `~/.cache/kerd/catalogue/`, `~/.cache/kerd/projects.json` | Downloaded model advice, and a list of the projects where you ran jobs |
| `~/.config/kerd/` | Settings you made: `capacity.json` and `chief-of-staff.json` |
| `.git/kerd-jobs/`, `.git/kerd-runs/` | Records of jobs and plans, with each job's changes saved as a patch |
| `.git/kerd-agent/`, `.git/cross-llm/` | Pairings, and the full text of requests and replies |
| `.git/roll/` | The saved place for moving a chat into a fresh session |
| `.git/kerd/`, `.git/kerd-conductor/` | Your open question for the status line, and notes on what had changed when a piece of work began |
| `kerd-context` in your temporary folder | Small files that count a session's size |

In a linked copy of a project, some of these sit under `.git/worktrees/<name>/` instead.

"Local" here means where the record is kept. The work inside it may already have gone to an
AI company, as described above. Claude Code, Codex and Gemini also keep their own histories.

## Update

In a terminal:

```
claude plugin marketplace update kerd-marketplace
claude plugin update kerd@kerd-marketplace
```

The first line fetches the current list of versions. Without it, the second can say you are
up to date when you aren't.

Overtone updates separately, if you installed it:

```
claude plugin update overtone@kerd-marketplace
```

Then close and restart any Claude Code sessions you have open. An open session keeps the
old version. `claude plugin list` shows what is installed.

Codex has [its own update command](codex-distribution.md#update-after-initial-registration).
Updating one does not update the other.

## Status line

Kerd can show the time and "💬 Needs you" in Claude Code's status line: this session's open
question, then the open rows of the project's Asks table. Installing Kerd does not turn it
on. You add it to `~/.claude/settings.json`.

If you have no status line yet:

```json
"statusLine": {
  "type": "command",
  "command": "/Users/you/.claude/plugins/marketplaces/kerd-marketplace/hooks/statusline.sh"
}
```

If you have one, keep it and pass its command in quotes. Kerd shows its own part first,
then yours:

```json
"statusLine": {
  "type": "command",
  "command": "/Users/you/.claude/plugins/marketplaces/kerd-marketplace/hooks/statusline.sh '/Users/you/bin/my-statusline.sh'"
}
```

Change `/Users/you` to your own home folder, and write the path out in full.
`${CLAUDE_PLUGIN_ROOT}` does not work in a settings file. Don't use the path under
`plugins/cache/` either: it has the version number in it, and Claude Code clears old versions
away. The path above stays the same when you update.

The script reads local files only. With no Python it shows just the time and your own
status line.

## Remove Kerd

First finish or stop any running job or plan. If you set up the status line, take that entry
out of `~/.claude/settings.json`, because the script it points to is about to go.

```
claude plugin uninstall kerd@kerd-marketplace
claude plugin uninstall overtone@kerd-marketplace
claude plugin marketplace remove kerd-marketplace
```

Skip the second line if you never installed overtone. Restart any open sessions. Claude Code
marks its downloaded copies as unused and may leave them in
`~/.claude/plugins/cache/kerd-marketplace/` for a while.

Codex is separate:

```sh
codex plugin remove kerd@kerd-core
codex plugin marketplace remove kerd-core
```

### Look before you delete what is left

Your project keeps `CONTEXT.md`, `TODO.md`, `kivna/` and `docs/work/`. They are your files,
and they read fine without Kerd.

The folders under [What stays on your computer](#what-stays-on-your-computer) are left too.
**The copies in `jobs/` and `runs/` may hold work that exists nowhere else**: a failed job's
edits, files Git ignores, or commits nobody merged. Look first.

```
ls ~/.cache/kerd ~/.cache/kerd/jobs ~/.cache/kerd/runs ~/.config/kerd
```

"No such file or directory" means Kerd never made that folder.

Then, in each project where you used Kerd:

```
git worktree list
git branch --list 'kerd-job/*' 'kerd-run/*'
ls "$(git rev-parse --git-common-dir)"
```

`git worktree list` shows each copy and its folder. Check one copy at a time:

```
git -C /path/to/the/copy status --short --ignored
```

Save anything you want to keep. Then remove that one copy, from inside the project:

```
git worktree remove /path/to/the/copy
```

Git refuses if the copy has changed or new files. Don't add `--force` to get past that. It does
not refuse for ignored files, marked `!!` in the check above, so move those out first. To
remove a branch, use `git branch -d` and its name. That refuses when the branch isn't merged.

When no copy is left that you need, move the remaining Kerd folders to the Trash by hand:
`~/.cache/kerd`, `~/.config/kerd`, and inside `.git` only the names in the table above.
Never delete `.git` itself: it holds your project's history. Two of the folders deserve a
second look. `.git/kerd-jobs/` may hold the only patch of a job you never applied, and
removing `.git/kerd-agent/` forgets your Claude and Codex pairings.

If you asked Visuals for the Intersect theme, it also left
`~/.diagram-design/profiles/intersect.md`, and possibly a `.diagram-design` file in the
project.
