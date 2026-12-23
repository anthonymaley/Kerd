# Lighter start: release Kerd 0.210.0

**Decision:** should the lighter Conductor start and Switch In be merged and released as Kerd 0.210.0?
**Recommendation:** Yes, release it to Claude and Codex users.  ·  **Cost:** no money; weekly usage only  ·  **Time:** none of yours, apart from the Codex update below
**Owner:** Kerd session  ·  **Status:** approved by Anthony 2026-12-23, option A; reviewed by Codex (see "What was checked")  ·  **Updated:** 2026-12-23

## In short

- On a copy of Kerd's own records, a sitting holds about a third less when Switch In asks its question, and about half as much once Conductor has loaded.
- You see the same arrival screen and the same questions. Choosing work still approves nothing, and a push, merge or release still waits for your yes.
- Some smaller rules are gone. The one you may notice is the strip showing all five stages of the work.

| Kerd's own records, one run each | Old | New |
|---|---|---|
| When Switch In asks its question | 86,800 tokens | 59,800 tokens |
| Once Conductor has loaded, before project work | 143,500 tokens | 73,900 tokens |

Your real window also carries your plugins and settings, about 48,000 tokens more. That makes roughly 108,000 and 122,000, against targets of about 100,000 and 115,000. So both targets are probably missed by 7,000 to 8,000. In your last real sitting the figures were 135,000 and 203,000.

## Options

| Option | What it is | Cost | Gain | What we lose |
|---|---|---|---|---|
| **A (recommended)** | Merge, push and release 0.210.0 to Claude and Codex users | $0 | Much lighter sittings for everyone | The dropped rules below |
| B | Merge and release for Claude only; Codex later | $0 | The same for you in Claude | Codex users stay on the old text, and it needs a second release |
| Do nothing | Keep the work on its branch | $0 | More time to try it | Every sitting keeps loading the old amount |

## What happens on yes

1. I save the work on its branch, merge it into `main` and push it.
2. GitHub runs the same checks on exactly that version. If they fail, nothing is released and I tell you.
3. If they pass, 0.210.0 is published for Claude Code and Codex.
4. I update Kerd on this Mac. New sessions use it; open ones keep the old version until restarted.

If it goes wrong in use, the README's "Rolling back" section returns you to 0.209.0.

## Needs his hands

- Update Kerd in your Codex window, which was last known to be on 0.188.1.

## Detail

### Risks still open

- **It is new text that has barely been used.** Test sessions ran it; no person has yet.
- **The real-window figures are estimates.** They come from adding a fixed amount to one test run.
- **After a yes to Switch In, Conductor can read for a few seconds before it says anything.** The old version did this too.
- **Syncing while a hand-over between chats is waiting can make that hand-over fail.** This was there before; it goes on the open-work list.
- **Private notes now need `kivna/vault.json` saved in Git.** Every project in your development folder that has the file already does this.
- **If another project saves to your notes during the few seconds of an arrival,** that arrival is marked incomplete. Running it again clears it.

### What was checked

- Codex read the whole change and found nothing serious. It named five medium points: four are fixed, and the fifth is the hand-over fault above.
- Codex then read those fixes and found one more gap of the same kind, which I fixed with a test. Nobody else has read that last fix.
- The full checks and the behaviour cases are summed up in the reply that links here.

### Rules dropped from Conductor (23)

| Rule | What is lost |
|---|---|
| Draw the five-stage progress strip (Understand → … → Complete) at entry, decisions and stage changes | You no longer see all five stages in a row with the current one marked. |
| Weigh which model suits every task, even one Conductor does itself | A silent check of whether this session's own model suits a small job. |
| Show a "Preparing delegation" heading and short notices ("Checking the applicable model prompt guidance", "3 shareable prompt briefs saved") | You don't hear that guidance was read or briefs saved until the grid appears. |
| An optional "Insight" callout during work | Nothing you would normally see. |
| Lay text out for about 80 columns | A set width for wide tables. |
| Sample reports: the badly shaped one, the one that ends on a merge decision, the SEINN task list, the sample handoff, the sample tone lines | Extra examples for the model to copy. |
| Tell the person when an update could not be delivered, and that text between tool calls reaches them | The promise to say an update could not be shown. |
| Say the document "can be converted later" when it is written as Markdown | That one reassuring clause. |
| Name the topic order, and "priority is not an eleventh question" | Nothing. |
| Don't call the old gate tools; no hashes, seals, approval ladder or second dashboard | A reminder not to rebuild them. |
| The Switch In question is "the one exception" to not asking twice | Nothing. |
| Narrow managed sessions don't show the startup grid | Nothing expected; not tested in a run. |
| Helper jobs may run in the foreground if they aren't part of a go; background work needs a safe way to stop | Explicit leave to run other helpers in the foreground. |
| Hand-typed Codex runs don't appear in Agent's list; a reviewer can read a neighbouring copy of the project by full path (seen once) | That note for whoever briefs a reviewer on another copy. |
| Don't say a score is worse because no composer was available | Nothing you would see. |
| Don't assume Switch In's saved screen or a full terminal replacement from "resume"; don't diagnose caches at pickup | The cache remark. |
| Dated stories, counts and quotes explaining a rule | The evidence, still in the test notes, the git history and the work folder in your notes. |
| No fixed number of tasks when weighing open work, and don't always pick an alternative | Two reminders against overdoing it. |
| Say that nothing on screen can be edited or clicked as a panel | A reminder. |
| Transport details alone are never a reason to keep a finished step | Start asks only for a few words on why a job was kept. |
| Keep the drawing's reading order, qualifications and known position in the working view | The finer layout rules. |
| Hide the internal headings "Can use" and "Save" | Nothing. |
| Refresh the compact task list at every entry | The list at a pickup where nothing changed. |

### Rules dropped from Switch (24)

| Rule | What is lost |
|---|---|
| The arrival's context target (8,000 tokens and 5%), and don't measure the cost inside each pickup | The 5% figure, and two reminders: not to spend a pickup measuring itself, and to say so when a measured cost is uncertain. |
| Hints for a pointer that names an old revision (`overtaken_revisions`, `git show --name-only`) | The hint and the command. |
| Don't write another rules file that repeats the same text | A reminder. |
| The longer coverage check before calling the restore complete, and "never swap a condition for a label such as 'settled privacy decisions'" | The item-by-item check and the example. This one is weaker, not only shorter. (Fetching the material itself was also missing at first; In, step 4, asks for it again.) |
| Recommend one route for an unresolved choice and leave the other routes behind its link | Where the other routes go. |
| "Keep values brief" for every other field on the screen | The general reminder. |
| Say what is settled and open "without grading it or adding a meter" | The ban on a progress meter. |
| Name work by what it changes for the person, not by its slug; don't call "nothing is being built" a position | The two examples. |
| Items left off the screen stay open behind the documents link | The pointer to where they are. |
| The note that the weekly review's dates are an approximation, so a second arrival the same day recommends it again | The explanation. |
| An Insight can't rest on a log as proof, and rebuilding a log doesn't settle conflicting claims | The finer warning. |
| If the rendered screen comes back cut off, fetch the rest rather than rebuild it | The instruction if it ever happens. |
| Renderer facts: colour flags, wrapping, older field names, what a missing field shows, exit 2 on bad JSON, lists restyled by the client | Background. |
| `mktemp` when a tool can't read stdin, and no fixed file names in `/tmp` | What to do on a host that can't pipe; the plain-text screen covers it. |
| In's sample handover asking for model and effort evidence only for helpers' jobs, and for no stage label when the person prefers less technical detail | Switch In's own copy of the rule; Conductor's guide has it. |
| Use this distribution's Conductor, not another cached copy; "a missing Conductor is a stated limitation" | The warning about old copies, and the separate line for Conductor not being there at all. |
| Being free to do a check yourself is not approval for the agent, nor its result | The explicit case. |
| Conductor recommends from what is on this computer before asking for recorded facts | Switch In's own copy of the rule; Conductor's guide has it. |
| Don't use a legacy bridge's names for the team; the sample partner IDs are fictional | Nothing you would see. |
| Don't run the old gate machinery; no CI, custom hooks or plugin install is needed | A reminder. |
| "Existing host permissions and repository boundaries still apply" | The sentence. |
| Show the state as it moves (saving, saved locally, pushed, restoring, continuing), and never show made-up progress percentages | The general list, and the word on percentages. |
| What the helpers can and can't do, listed in the main file | The overview, and "tests don't make this a security boundary" (To/Roll says a similar thing about its own check). |
| Must-hold reminders for Out, To and Roll that repeat those guides line by line | Seeing them twice. A session that skips its guide has less to fall back on: Main keeps only the short list of what each action may never do. |
