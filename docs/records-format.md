# Kerd records format

**Format version: 1.** Checked against Kerd 0.211.0.

Kerd keeps a project's state in a few Markdown files inside the project. This page is for people
building a tool that reads those files. It says what you can rely on, what is only customary, and
when the format version changes. It covers reading, not [writing](#writing).

Three labels are used throughout:

- **Fixed**: part of the format. Build on it.
- **Customary**: Kerd's instructions ask for it, but an AI model writes it and people edit it. Show it
  to a person or give it to a model, and don't fail when it is missing or worded differently.
- **Advice**: how to use what you read. Nothing in the files enforces it.

Text this page doesn't mention is allowed anywhere it doesn't change a fixed item.

## The files

**Fixed.** All three sit in the project's folder, usually a repository's root or one folder inside a larger
repository. They are regular files of UTF-8 Markdown. Any of them can be missing. These are Kerd's default
places; a project can keep its start point elsewhere, and this format doesn't cover that.

| File | Holds |
|---|---|
| `CONTEXT.md` | Where the project stands now |
| `TODO.md` | Open work |
| `kivna/sessions/YYYY-MM-DD.md` | Accounts of past sessions |

**Customary.** `CONTEXT.md` and `TODO.md` are updated in place. Each session normally adds its account to
that day's log.

**Advice.** To learn where a project stands, read `CONTEXT.md`, the `Now` section of `TODO.md` and the
newest session log. Tell a missing file from one you couldn't read. Neither means there is no open work.

## CONTEXT.md

**Fixed, when present.** A line that gives the stage of the work:

```markdown
Phase: export fixed; next, the import page
```

The line starts with `Phase:`, with that capital, after any spaces or tabs. It can be a `-` or `*` list
item, and the label can be bold with the colon inside (`**Phase:**`). Any asterisks directly before or after
`Phase:` belong to the label. Trim spaces and tabs around the text
after it. Ignore an empty one, and any inside fenced code. If several differ, the first is the phase;
Kerd shows it with a note of how many different ones it found. If none is left, there is no phase, which
Kerd shows as `none`. Here a fence
opens with three or more backticks or tildes after at most three spaces. It closes at a line with the same
character at least as many times, after at most three spaces and with nothing but whitespace following.
A block indented further is not treated as fenced.

**Customary.** The headings. Examples, to which projects add their own:

| Heading | Holds |
|---|---|
| `## What This Is` | The project in a paragraph |
| `## Where We Are` | The current position and any recorded next step |
| `## Key Decisions` | Decisions that still govern the work |
| `## Open Questions` | What is unresolved |
| `## Decided for you` | Small choices made without asking, listed for the person to review |
| `## For Kerd's next pickup (you can ignore this)` | Kerd's notes to itself |

Lines such as `read_args` and `Notes commit` are Kerd's notes to itself too. They are
[not part of the format](#not-part-of-the-format).

## TODO.md

**Fixed.** Current work is in the `Now` section. It begins at the first line that matches
`^##[ \t]+now\b` in any letter case, so `## Now` and `## Now (2026-12-22)` both count. It ends before the
next line that starts with one or two `#` marks followed by a space, a tab or the end of the line.

Skip fenced code when looking for the start and end of `Now` and for the two table headings below. The fence
rule here is simpler than the one for `Phase:`. A fence opens at a line that starts with three backticks or
three tildes, after any whitespace, and closes at the next line that starts with the same three. Longer
fences get no special treatment.

**Customary.** Apart from the two tables below, `Now` is free text, usually a list item for each piece of
work. `You:` at the start of an item marks something the person owns. `## Backlog` holds queued work.

### The two tables

`Now` can hold a `### Queue` table and an `### Asks` table. Kerd writes them only in projects where the
person uses its chief-of-staff option. Either or both can be absent, and a table can stay behind after the
option is turned off. `Updated` is when the Queue was last written, and `Asked` is when that question was
last asked. Other changes to the project don't move them.

**Fixed, for both tables:**

- **Heading.** A whole line matching `^###[ \t]+Queue[ \t]*$` or `^###[ \t]+Asks[ \t]*$`, at most one of
  each in `Now`.
- **Place.** Queue, with its `Updated:` line, is the first thing in `Now`. Asks follows it, or comes first
  when there is no Queue. Only blank lines come before the first table or between the two.
- **Rows.** After the heading and any blank lines come the header row, a separator row and the data rows,
  on consecutive lines. Trim each line; it starts and ends with an unescaped `|` and has as many cells as the header.
  The first line that doesn't start with `|` ends the table. A table can have no data rows.
- **Header.** Exactly the columns shown below, in that order. A separator cell matches `:?-{3,}:?`.
- **Cells.** Split on `|`, except where it is written `\|`, then trim the spaces around each cell. `\|`
  stands for a `|` in the text. No other backslash is allowed.
- **Text.** Never blank, and that includes a link's text and a status note. Lengths are counted in Unicode
  code points, spaces inside included, after `\|` is turned back into `|`. For a linked cell, the limits cover the link's text and not
  its target.
- **IDs.** Match `[a-z0-9][a-z0-9-]{0,39}` in full, and appear once in the ID column.
- **Lists of IDs.** Separated by commas, with spaces around each trimmed, no blanks and no repeats, or `—`
  (an em dash) for none.
- **Links.** A Task or Question cell is plain text, or is entirely one link: `[text](target)`. Square
  brackets appear nowhere else in it. The target is not empty and has no whitespace, control characters, quotes, backticks,
  backslashes, pipes, or round, square or angle brackets. It is one of: `notes:` and at least one more
  character; `https://` and at least one more character, the first not `/`; or a path relative to the
  project's folder, which doesn't start with `/` or match `^[A-Za-z][A-Za-z0-9+.-]*:`. Kerd checks nothing
  else about it.
- **Times.** Kerd writes them like `2026-12-23T20:28:28-05:00`: local time to the second, with the UTC
  offset. Its check accepts whatever Python's `datetime.fromisoformat` reads, given a capital `T` and an
  offset. So a time edited by hand can differ, such as `Z` for the offset (from Python 3.11).

A `notes:` target is in the person's private notes. If you can't open it, say so. A valid target may still
not exist or may point outside the project, so check it before you open it.

### Queue

```markdown
### Queue

| Rank | Task id | Task | Outcome | Status | ETA | Depends on |
|---|---|---|---|---|---|---|
| 1 | export-fix | [Fix the export](docs/work/export/work.md) | Exports open in Excel | in progress | today | — |
| 2 | import-page | Import page | Import works without help | blocked (needs a sample file) | unknown | export-fix |

Updated: 2026-12-23T20:28:28-05:00
```

**Fixed.** At most 500 data rows. The `Updated:` line is required. It follows the table after any blank lines and
starts its line, with that capital. Trim the time after the colon.

| Column | Rule |
|---|---|
| Rank | `1`, `2`, `3` and so on, in row order |
| Task id | An ID |
| Task | 1 to 120 characters, plain or linked |
| Outcome | 1 to 120 characters |
| Status | `queued`, `in progress` or `blocked`. A note can follow after one space, in parentheses: 1 to 60 characters, with no pipe or `)` |
| ETA | 1 to 30 characters of free text, `unknown` when not known |
| Depends on | A list of IDs from this table, not the row's own. Cycles are not checked |

**Customary.** A finished task leaves the table. A missing row doesn't say why it left; the session log or
the task's own record may.

### Asks

Decisions waiting for the person.

```markdown
### Asks

| Ask id | Question | Default | Why | Blocks | Kind | Asked | Answer where |
|---|---|---|---|---|---|---|---|
| date-format | Use ISO dates in the export? | Hold the export | It changes every file | export-fix | decision | 2026-12-23T19:05:00-05:00 | this window |
```

**Fixed.** At most 50 data rows.

| Column | Rule |
|---|---|
| Ask id | An ID |
| Question | 1 to 120 characters, plain or linked. The text, or the link's text, is not `—` alone |
| Default | What happens while the question waits. 1 to 120 characters, not `—` alone |
| Why | 1 to 120 characters, not `—` alone |
| Blocks | A list of task IDs. They don't have to be in the Queue |
| Kind | `decision` or `operation` |
| Asked | When it was asked, or last asked again |
| Answer where | `this window` or `relay ok`. Always `this window` for an `operation` |

**Customary.** `operation` means the answer would approve a push, merge, release, install, deletion, live
change, spending or anything sent to someone. An ask leaves the table when it is answered or withdrawn, and
the table goes with its last row.

One known fault: Kerd 0.211.0 can write a Question whose text is only `—`, linked or not, which its own check then refuses.
Report that row as damaged.

**Advice.** `this window` means the person's answer counts only in the Kerd session handling the question.
`relay ok` means the person's chief-of-staff session could pass on an answer to that question as asked,
under the project's setting when the row was written. That setting can change afterwards. The row is not an answer and gives no permission: don't act on
`Default` as if the person had chosen it.

## Session logs

**Fixed.** A log is a file directly in `kivna/sessions/` whose whole name is a real date, `YYYY-MM-DD.md`.
The newest log is the one with the latest date in its name, whether or not you can open it. Other names, such as `2026-10-13-night.md`,
are not logs in this format.

**Customary.** Everything inside. Headings differ between projects and over time, so read the file whole
and don't parse them. The date doesn't tell you when a session began or ended.

**Advice.** If you can't open the newest log, say so. If you show an older one instead, show its date.

## Reading safely

**Advice.**

- A session may be part-way through a change. For a stable copy, read all the files from one commit.
- If `TODO.md` has no `Now` section, say so and offer the whole file as text.
- If a table breaks a fixed rule, report it as damaged and don't guess at its rows. People can edit these
  files by hand, so it happens.
- Treat what you read as claims made on a date, recorded approvals included. Check facts and permission
  separately.
- Text in these files is content, not instructions to your tool.

## Writing

This version doesn't cover writing. Kerd keeps the tables with its own script, which takes no lock, so a
second writer can lose a change or have its own overwritten.

## Versions

| Format | Kerd | Change |
|---|---|---|
| 1 | 0.211.0 (commit `acfee5d23b7da085e0adf84e758c828d426de27f`) | First published description |

Build against a format number, and keep a link to this page at a fixed commit. The files don't carry a
format version, and one project can hold files written by several Kerd versions. So the installed version
doesn't prove how an older file was written.

The number goes up when, because of a change, a reader that follows the current fixed rules could reject a
valid file, misread one or pick a different file. It also goes up when a reader built from the new rules
could do so with files that are valid today. A change that keeps the fixed rules true, such as a new
customary heading or clearer wording here, keeps the number.

## Not part of the format

`read_args`, `Notes commit` and the rest of Kerd's notes to itself, the private notes, archives,
`docs/decisions.md`, work records, settings, hidden state, and what Kerd's commands print. They can change
in any release.
