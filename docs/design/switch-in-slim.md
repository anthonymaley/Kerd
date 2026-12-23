# Slimmer Switch In

**Decision for Anthony:** should Switch In load only what an ordinary arrival needs, with the rare cases moved behind links?
**Status:** built in a changed form and approved for release as 0.210.0 on 2026-12-23. See `docs/design/lighter-start-release.md`.

## What changed since this was proposed

On 2026-12-22 you approved building two things in place of option 3, after Claude, Codex and Gemini each advised against building it as written:

1. **Conductor's start first.** Picking work loaded about 173 KB of Conductor's guides, far more than Switch In itself. A yes now loads two files, and each other guide opens at the moment it is needed. Rules that protect your approval stay in the file that always loads.
2. **Switch In around a script.** One command, `handoff.py arrive`, gathers the arrival's facts and notes. It checks everything, then updates, then reads. The guides keep only what needs judgment, with four short guides for rare cases.

The old and new versions were compared on the same project; the results are in `docs/design/lighter-start-release.md`. The proposal below is kept as it was written.

## In short

An ordinary Switch In loads about 21k tokens of Kerd's own instructions before reading any project notes. Then every later turn in that session carries them again. Most of that text covers cases an ordinary arrival never hits: Out, To and Roll rules, named handoffs, managed runs, first arrivals. The proposal cuts the ordinary arrival to roughly 6–8k by moving those cases behind links and opening them only when they apply. The rules stay the same; only where they live changes.

## Options

1. **Do nothing.** Every arrival in every project keeps paying about 21k, plus another 11k when you pick work and Conductor loads.
2. **Trim the main guide only.** Switch's main instructions (32 KB) load the rules for In, Out, To and Roll on every call. Keep the shared rules and a one-line router to each action, and move each action's rules into its own guide. Saves about 5–6k per Switch call. Small and low-risk.
3. **Option 2, plus a short common arrival path. (Recommended)** Split the arrival guide (40 KB) into a common path of about 3k tokens and detail sections that open only when their trigger shows up: a named handoff, a recorded roll, a team to restore, a first arrival. Move the weekly-review date arithmetic into the script that already prepares the notes, so it hands back one finished line. Saves about 12–15k per arrival.
4. **Option 3, plus the same for Conductor.** Conductor's main instructions are 44 KB, about 11k tokens, and load whenever you pick work. The same split would roughly halve that. Bigger, and best done as its own step after option 3 is proven.

## What happens on yes

- A concert on its own branch: the split, the script change, and test updates so the existing rule tests still find each rule.
- One fresh Codex review.
- A measured before and after: the context size at the arrival question, same project, same notes.
- The release comes back to you for its own go.

## Needs your hands

- The go to build it, then a separate go to release.
- `/context` in a Kerd window once, so the fixed setup cost (connectors, skills list) is a real number, not my estimate.

## Detail

These figures come from file sizes measured 2026-12-04, at about 4 bytes per token:

- Switch main guide 31.8 KB, arrival guide 40.2 KB, arrival detail 11.0 KB, Conductor main guide 43.6 KB.
- This morning's arrival reached about 146k tokens of context by the picker. Kerd's own share was about 21k at arrival and about 11k more after the pick; the rest was mostly fixed setup and project notes.
- The same day, the open-work list's 30 "watch in real use" rows moved verbatim to `docs/watch.md`. That's about 4k fewer tokens per Kerd arrival.

- His `/context` at 11:00, after the arrival, the shaping and Switch Out, showed 228.4k in total: messages 161.8k; fixed setup about 66k (system tools 36.1k, skills 9.9k, memory files 6.4k, custom agents 6k, MCP server instructions 4.2k, system prompt 3.1k). Deferred connector tools (383.6k, Vercel alone 234.6k) are not loaded, so turning connectors off saves only their names and instructions. About 20 of Kerd's agent definitions are older duplicates (`kerd:effort-*`, plain `kerd:haiku`), roughly 3k. The Switch main guide loaded twice in one sitting (In, then Out), about 8k each time, which this split also cuts.

Risk: rules that sit behind a link can be skipped. The split must keep each detail section's trigger explicit in the common path, and the evals should cover one rare case, such as a named handoff.
