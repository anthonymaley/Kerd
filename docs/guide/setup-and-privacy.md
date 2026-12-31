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
| Codex | Reviews of Claude's work, and building jobs | Reviews go to Gemini if you use it, or to a different Claude model, and Kerd says so |
| Gemini, through its command `agy` | Reviews and building jobs | Kerd uses the others |
| diagram-design or Archify | Drawing diagrams. One is enough | Kerd offers to install one and asks first. With neither, it says the diagram is not drawn |
| Obsidian | Reading the notes Kivna keeps | The notes are ordinary Markdown files, so any editor opens them |

A plan that runs without you needs at least two of Claude, Codex and Gemini, because every
piece is reviewed by a different company from the one that built it.

## What leaves your computer

Kerd has no server. Work leaves your computer through the AI tools you are signed in to,
through Git, and through one download from GitHub. Four things to do:

- **Keep passwords, keys and private data out of the project, its test output and the check
  commands.** Kerd does not remove them.
- **If the project is public, decide where your notes go before you start.** A push publishes
  them. See [keep working notes private](#keep-working-notes-private).
- **Say which companies you don't want.** "Don't use Codex on this project" is enough, but it is
  an instruction Claude follows, not a lock. To be sure, sign out of that company's tool.
- **Read the checks in a plan before you agree to it.** They run on your computer with your own
  access, so they can use the network and change files anywhere you can.

What each AI company does with your work depends on your account there. Kerd can't see that.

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

The request holds the job, the names of the files to read, and sometimes the changes
themselves. Codex reads the rest from your project.

If you have paired another session with the project, Switch In sends it a short notice that you
have arrived. The notice names the project's folder on your computer, your session's ID and
role, and its previous ID if there was one. A paired Codex session passes that to OpenAI.

### Google, through Gemini

Kerd starts Gemini only for single jobs. Its instructions tell Claude to ask you before
the first job that would show Gemini private material. Material that is already public
can go without a question.

### Plans that run without you

You agree the plan first, including who builds and who reviews. After that it sends each piece
to those companies with no further question. A reviewer gets the changes, the check commands and
the last lines those checks printed. A builder trying again gets what went wrong before, which
can include the same output.

The program refuses to use Gemini unless the piece says its material is public or approved by
you. It checks that the line is there, not that it is true.

### What a worker can read

Kerd limits where a building job may write. It does not limit Claude or Codex workers to reading
only your project folder.

Before it hands out work, Conductor asks each tool how much of your allowance is left. That
request carries no project material.

### GitHub and your Git remote

- **Your saved work.** Switch Out commits `CONTEXT.md`, `TODO.md`, the session log in
  `kivna/sessions/`, the working notes in `docs/work/`, and older material it moves into
  `docs/`. They hold what you asked for, what was decided and why. **In a public project, a push
  publishes them.** Out runs by itself when agreed work is finished. To stop that, say "keep this
  session open". It pushes only where you have allowed pushing, but your own next push of that
  branch sends those commits too.
- **Work on Kerd's own branches.** Building jobs and unattended plans use branches whose names
  start with `kerd-job/` and `kerd-run/`. A plan commits its finished pieces there. Kerd does not
  push them, but `git push --all` does, and so does merging one and pushing. In a public project,
  push one branch at a time, by name.
- **Checking for newer work.** When a session starts in a project's main folder, Kerd asks your
  Git remote whether there is newer work, if the project has a `kivna/` folder. Switch In may
  fetch too.
- **Conductor's model list.** Before a job, Conductor may download a short page of advice
  about the chosen model from Kerd's public repository on GitHub. GitHub sees the name of
  the page and your internet address, as with any download. No project material is sent.
  Kerd asks again after seven days, and keeps the old page if that fails. To stop the download, set
  `KERD_CATALOGUE_OFFLINE=1` in the environment Claude Code runs in. Kerd then uses the
  copy it came with.
- **Overtone.** If you installed it, its guard asks GitHub whether a repository is private,
  through `gh`.
- **Drawings.** One in the Intersect theme may load its fonts from Google each time you open it.
  Kerd's ordinary drawings use the fonts on your computer.

## Keep working notes private

You can move the working notes out of the project and into a folder of your own. You don't
need Obsidian for this.

1. Choose a folder outside the project with a Git repository of its own and at least one commit.
   It must not be a second checkout or clone of the same project: that shares the project's
   branches or its public remote. Kerd compares the two repositories' settings before it reads
   the notes or commits them. It refuses a folder it finds is a copy, or can't tell about, and says
   why. Claude may already have written a note there by then, but it is not committed or pushed.
   This example uses `~/notes`.
2. Make a folder for the project's notes: `mkdir -p ~/notes/my-project/work`
3. In the project, create `kivna/vault.json`. If you already have one, add only the
   `work_notes` line, and check that its `vault` is a separate repository.

   ```json
   {
     "vault": "~/notes",
     "folder": "my-project",
     "name": "My Project",
     "work_notes": "vault"
   }
   ```

4. Commit `kivna/vault.json`. Kerd won't pick up private notes while that file is unsaved.

5. If work is already under way, ask Kerd to move its notes to the new folder and correct the
   links. Until then Kerd keeps adding to the old ones in `docs/work/`.

New work now keeps its notes in `~/notes/my-project/work/`. Switch Out saves that repository too,
and pushes it under the same rule as the project. If it has a remote, make that remote private.
Kerd doesn't check.

**This does not make a public project private.** `CONTEXT.md`, `TODO.md` and the session logs
still go in the project, and Kerd copies findings, decisions and links into them. If that must
stay private, keep the project's repository private. The path in `kivna/vault.json` is visible
too, and notes you committed before stay in the Git history.

## What stays on your computer

Kerd keeps these files outside your saved work, and a push does not send them. Commits on
Kerd's own branches are different: [a push can send those](#github-and-your-git-remote).

| Where | What it holds |
|---|---|
| `~/.cache/kerd/jobs/` | A full copy of the project for each building job. Kerd does not remove them |
| `~/.cache/kerd/runs/` | A full copy for each unattended plan |
| `~/.cache/kerd/catalogue/`, `~/.cache/kerd/projects.json` | Downloaded model advice, and a list of the projects where you ran jobs |
| `~/.config/kerd/` | Settings you made: `capacity.json` and `chief-of-staff.json` |
| `.git/kerd-jobs/`, `.git/kerd-runs/` | Records of jobs and plans. A job that finished, kept to its limits and was collected also has its changes here as a patch. Any other job may have them only in its copy |
| `.git/kerd-agent/`, `.git/cross-llm/` | Pairings, and the full text of requests and replies |
| `.git/roll/` | The saved place of a chat moving into a fresh session, and the records of long runs |
| `.git/kerd/`, `.git/kerd-conductor/` | Your open question for the status line, and notes on what had changed when a piece of work began |
| `kerd-context` in your temporary folder | Small files with a session's size, its size limit and model, its permission mode and the time |

Each linked copy of a project also has a Git folder of its own, with its own `cross-llm`,
`kerd-agent` and `roll`.

These records are local, but the work in them may already have gone to an AI company, as
described above. Claude Code, Codex and Gemini also keep their own histories.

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

First ask Kerd what is still running or waiting, and finish or stop it. Asking for a stop is not
enough: check that it has stopped. If you set up the status line, take that entry out of
`~/.claude/settings.json`, because the script it points to is about to go. Then:

```
claude plugin uninstall kerd@kerd-marketplace
claude plugin uninstall overtone@kerd-marketplace
claude plugin marketplace remove kerd-marketplace
```

Skip the second line if you never installed overtone. Restart any open sessions. Claude Code may
leave its downloaded copies in `~/.claude/plugins/cache/kerd-marketplace/` for a while.

Codex is separate:

```sh
codex plugin remove kerd@kerd-core
codex plugin marketplace remove kerd-core
```

### What is left behind

**You can stop here. Leaving everything in place does no harm.** It only takes up space. Your
project keeps `CONTEXT.md`, `TODO.md`, `kivna/` and `docs/work/`, and they read fine without Kerd.

The copies in `~/.cache/kerd/jobs/` and `~/.cache/kerd/runs/` take the most space. **Any of them
may hold the only copy of some work.** To clear them, go one copy at a time.

1. **List them.** Kerd's copies are only the ones under `~/.cache/kerd/`. The first line is your
   project itself. In each project where you used Kerd:

   ```
   git worktree list
   ```

2. **Look in the copy.** This shows changed files, new files, and ignored ones marked `!!`:

   ```
   git -C /path/to/the/copy status --short --ignored
   ```

3. **Look in its own Git folder.** `cross-llm`, `kerd-agent` and `roll` there hold requests,
   replies and run records:

   ```
   ls "$(git -C /path/to/the/copy rev-parse --absolute-git-dir)"
   ```

4. **Look for commits you have nowhere else.** Put your own branch's name in place of `main`. If
   this prints nothing, `main` has them all:

   ```
   git -C /path/to/the/copy log --oneline main..HEAD
   ```

5. **Save what you want.** Copy files and records to a folder of your own. To keep commits, give
   them a branch in your project:

   ```
   git -C /path/to/the/copy branch keep-this-work
   ```

   Some changes may exist only in Git's staging area. If the first line below prints anything,
   the second saves it. Use a new file name for each copy:

   ```
   git -C /path/to/the/copy diff --cached --stat
   git -C /path/to/the/copy diff --cached --binary > ~/keep-staged-1.patch
   ```

6. **Move that one copy to the Trash.** Don't delete it. Git clears that copy's own Git folder
   later, usually after three months, so step 5 still matters.

Leave the rest where it is unless you have a reason to remove it. If you do, look inside first
and use the Trash again: `~/.cache/kerd`, `~/.config/kerd`, and inside `.git` only the names in
[the table above](#what-stays-on-your-computer). `.git/kerd-jobs/` may hold the only patch of a
job you never applied, `.git/roll/` may hold a run nobody finished, and without
`.git/kerd-agent/` your pairings are forgotten. Never remove `.git` itself: it holds your
project's history. Leave the `kerd-job/` and `kerd-run/` branches too, unless step 4 with the
branch's name in place of `HEAD` prints nothing.

If you chose the Intersect theme for a project or for this computer, ask Kerd to switch it back
before you uninstall. It puts back the look you had, if that was saved.
