"""`handoff.py arrive`: every fact an arrival needs, once, as plain text in parts.

Plan, then move, then read. The plan is read-only and settles everything that
could refuse the arrival; `--sync` moves a checkout only when the plan has no
problem at all; what was fetched is planned again before it is used. The sources
are read twice and shown only when both readings agree. Nothing is sent and the
recommendation is never chosen here. Each fact is a value, `none`, or
`unknown: <reason>`: a read that failed is never reported as nothing there.
`handoff.py` passes itself in as `h`, so its checks are reused, not copied.
"""

import contextlib
import datetime
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys
import time
from types import SimpleNamespace


PART_BYTES = 24000  # Claude Code shows only a preview of a command's output past about 30,000 characters
ROLL_STATUS = Path(__file__).resolve().with_name("roll_status.py")
AGENT_SCRIPT = Path(__file__).resolve().parents[2] / "agent" / "scripts" / "agent.py"
NO_RUN_LINE = "No Roll run recorded for this worktree."
MARKER_PREFIX = "Chat roll marker: "
REVIEW_LINE = "Kerd's look back at recent sessions (weekly review): "
PLACEHOLDER_NAMES = {"project", "app", "work"}
FAILURES = (Exception,)  # one fact failing must never hide the others

# The arguments `prepare` knows that a saved `read_args` may carry, with how many values each takes.
# --project and --sync are not here: a saved record never decides them.
SAVED_FLAGS = {"--record": 1, "--file": 1, "--section": 2, "--commit": 1, "--notes-commit": 1,
               "--scope": 1, "--preserve": 1, "--record-cap": 1, "--branch": 1}
ONCE = ("--record", "--commit", "--notes-commit", "--record-cap", "--branch")
OUTCOME = ("sync", "notes", "problem", "head", "notes_head")  # what a sync did, and the commits it left
LOCAL = "this computer's copy"
NO_GIT = ("This folder isn't tracked by Git yet, and Kerd saves its place with Git; the getting-started guide has the "
          "steps: https://github.com/anthonymaley/Kerd/blob/main/docs/guide/getting-started.md"
          "#if-your-work-isnt-in-git-yet")
NO_COMMITS = "Nothing is committed in Git here yet, so this is a new project."
NO_REMOTE = "this folder has no Git remote set up"
ONLY_HERE = f"not synced: {NO_REMOTE}, so Kerd used the copy on this computer"
NO_NOTES = 'no notes root is set ("work_notes": "vault" in kivna/vault.json)'


def one_line(value):
    return " ".join(str(value).split()) or type(value).__name__


def unknown(reason):
    return "unknown: " + one_line(reason)


def shown(path):
    """A path as printed: quoted when a line break, comma or quote in it could be read as something else."""
    plain = path.isprintable() and path == path.strip() and not set(path) & set(',"\\')
    return path if plain else json.dumps(path)


def without_credentials(text):
    """An address, or a Git message naming one, less any user, password or query in it."""
    text = re.sub(r"(://)[^/\s'\"]*@", r"\1", str(text))
    return one_line(re.sub(r"(://[^\s?#'\"]*)[?#][^\s'\"]*", r"\1", text))


def plural(count, word):
    return f"{count} {word}" + ("" if count == 1 else "s")


def unique(values):
    return list(dict.fromkeys(values))


def present(path):
    """True or False from a successful look; raises when the path cannot be inspected."""
    try:
        os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        for parent in Path(path).parents:
            if os.path.lexists(parent):
                if os.path.islink(parent) and not os.path.exists(parent):
                    raise OSError(f"{parent} is a link that leads nowhere")
                break
        return False
    return True


def listing(folder):
    """A folder's names; a folder that does not exist has none. Anything else raises."""
    try:
        return os.listdir(folder)
    except FileNotFoundError:
        if present(folder):
            raise
        return []


def dated(folder):
    """The dates of the `<YYYY-MM-DD>.md` names in one folder, oldest first."""
    found = []
    for name in listing(folder):
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", name):
            with contextlib.suppress(ValueError):
                found.append(datetime.date.fromisoformat(name[:-3]))
    return sorted(found)


def unfenced(content):
    """The lines outside fenced code."""
    fence = None
    for line in content.splitlines():
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence:
            if opening and opening[1].startswith(fence) and not line[opening.end():].strip():
                fence = None
            continue
        if opening:
            fence = opening[1]
            continue
        yield line


# --------------------------------------------------------------------- the record

def saved_array(h, content):
    """The one `read_args` array the record holds, inline or fenced; None when it has none."""
    found, broken = [], False
    pattern = r'read_args[`*]*(?:[^\n\[]{0,80}?:)?[`*]*\s*(?:```[\w-]*\s*|`)?(?=\[\s*")'
    for match in re.finditer(pattern, content):
        try:
            value, _ = json.JSONDecoder().raw_decode(content, match.end())
        except ValueError:
            broken = True
            continue
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            broken = True
        elif value not in found:
            found.append(value)
    if broken:
        raise h.HandoffError("the record holds a read_args that is not a readable JSON array of text")
    if len(found) > 1:
        raise h.HandoffError(f"the record holds {len(found)} different read_args arrays")
    if not found and re.search(r"read_args[`*]*[ \t]*:", content):
        raise h.HandoffError("the record has a read_args entry with no readable array after it")
    return found[0] if found else None


def saved_options(h, ctx, values, folders, pin):
    """(options by flag, the folders they leave readable). Every value is checked here; one bad one raises."""
    options, refused, index = {}, [], 0
    while index < len(values):
        token = values[index]
        name, equals, inline = token.partition("=") if token.startswith("--") else (token, "", "")
        need = SAVED_FLAGS.get(name)
        given = [inline] if equals and need == 1 else values[index + 1:index + 1 + (need or 0)]
        # A value joined with = is one value even when it starts with dashes, such as a file named --help.
        if need and len(given) == need and ((equals and need == 1) or not any(item.startswith("--") for item in given)):
            index += 1 if equals else 1 + need
            options.setdefault(name, []).append(given[0] if need == 1 else tuple(given))
            continue
        end = index + 1
        while end < len(values) and not values[end].startswith("--"):
            end += 1
        refused.append("not run: " + one_line(" ".join(values[index:end])))
        index = end
    refused += [f"{name} is given {len(options[name])} times" for name in ONCE if len(options.get(name, [])) > 1]
    if refused:
        raise h.HandoffError("; ".join(refused))
    once = {name: options[name][0] for name in ONCE if name in options}
    if not re.fullmatch(r"[1-9][0-9]{0,11}", once.get("--record-cap", "1")):
        raise h.HandoffError("--record-cap is not a number of bytes")
    h.full_commit(once.get("--commit"), "saved revision")
    h.full_commit(once.get("--notes-commit"), "saved notes commit")
    if pin and once.get("--notes-commit", pin) != pin:
        raise h.HandoffError("the record names more than one notes commit")
    # A file one computer keeps out of Git may not be on this one: then there is nothing here to preserve.
    options["--preserve"] = h.acknowledged(ctx.root, [path for path in options.get("--preserve", [])
                                                      if present(ctx.root / path)])
    saved = folders_of(h, ctx.root, options.get("--scope", []))
    if ctx.scope or not saved:
        return options, folders
    if folders and not all(within(h, folder, folders) for folder in saved):
        raise h.HandoffError("the saved --scope reaches outside the folder this arrival is for")
    if not ctx.record.startswith(h.NOTES_PREFIX) and not within(h, ctx.record, saved):
        raise h.HandoffError("the saved --scope does not contain the record itself")
    return options, saved


def phase_of(content):
    found = []
    for line in unfenced(content):
        match = re.match(r"^[ \t]*(?:[-*][ \t]+)?\**Phase:\**[ \t]*(.*?)[ \t]*$", line)
        if match and match[1]:
            found.append(match[1])
    found = unique(found)
    if not found:
        return "none"
    return found[0] + (f" (the record has {len(found)} Phase lines; this is the first)" if len(found) > 1 else "")


def notes_commit_of(content):
    """(commit or None, problem or None) from the record's `Notes commit:` line."""
    lines = list(unfenced(content))
    named = [match[1] for match in (re.match(
        r"(?i)^[ \t]*(?:[-*][ \t]+)?\**notes commit(?:\**:|:\**)\**[ \t]*`?([^\s`.,;)]*)", line) for line in lines)
        if match]
    found = [value for value in unique(named) if value.lower() != "none"]
    if len(found) > 1:
        return None, "the record names more than one notes commit"
    if found:
        if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", found[0]):
            return found[0], f"the record's notes commit is not a full commit ID: {found[0] or 'empty'}"
        return found[0], None
    if not named and any(re.search(r"(?i)^[ \t]*(?:[-*][ \t]+)?\**notes commit\b|notes commit\**:", line)
                         for line in lines):
        return None, "the record mentions a notes commit in a form this command does not read"
    return None, None


def tidy(h, path):
    """One spelling per file; a path that climbs or is absolute is left as it is, to be refused."""
    prefix = h.NOTES_PREFIX if path.startswith(h.NOTES_PREFIX) else ""
    bare = path[len(prefix):]
    return path if os.path.isabs(bare) or ".." in Path(bare).parts else prefix + os.path.normpath(bare)


def within(h, path, folders):
    return h.in_scope(path, [":(literal)" + folder for folder in folders])


def guard(h, ctx, path, folders, kept, location):
    """(folder, relative path) of a source that may be read; anything `prepare` would refuse raises.

    A project source must be inside the scope, inside the project and tracked, or
    named with --preserve on the command line. A file that is not there raises
    FileNotFoundError, after its path and scope have passed.
    """
    if path.startswith(h.NOTES_PREFIX):
        if location is None:
            raise h.HandoffError(NO_NOTES)
        base, relative, where = location[0], path[len(h.NOTES_PREFIX):], f"the notes repo {location[1]}"
    else:
        base, relative, where = ctx.root, path, "the project"
        if not within(h, relative, folders):
            raise h.HandoffError("it is outside the scope " + ", ".join(map(shown, folders)))
    if os.path.isabs(relative) or ".." in Path(relative).parts:
        raise h.HandoffError("a source is named by its path inside the project or the notes")
    if not present(base / relative):
        raise FileNotFoundError("it does not exist here")
    h.relative_file(base, relative)
    # A folder with no Git at all has no saved state to check its own record against.
    if (base != ctx.root or path not in kept) and not (ctx.no_git and path == ctx.record):
        h.require_tracked(base, relative, where)
    return base, relative


def unread(problem):
    """A record that gives nothing: no content, no phase, no arguments and no notes commit."""
    return SimpleNamespace(state="failed", content=None, problem=problem, phase=None, args="none", options={},
                           args_problem=None, pin=None, pin_problem=None, folders=[], names_notes=False)


def look(h, ctx, folders, kept):
    """The record as it is here, and what it saves for this arrival.

    state is "read", "missing" (confirmed not there) or "failed". `args_problem`
    sets every saved argument aside; `pin_problem` means no note may be shown.
    """
    seen = unread(None)
    seen.folders = folders
    try:
        location = None
        if ctx.record.startswith(h.NOTES_PREFIX):
            h.config_saved(ctx.root)  # an unsaved setting never decides which notes are opened
            location = h.notes_location(ctx.root)
        if location and h.notes_unsaved(location):
            raise h.HandoffError(f"Unsaved changes inside the notes root {location[0]}")
        base, relative = guard(h, ctx, ctx.record, folders, kept, location)
        content = h.source_text(base / relative)
        if not content.strip():
            raise h.HandoffError("Saved handoff record is empty")
    except FileNotFoundError:
        seen.state = "missing"
        return seen
    except FAILURES as exc:
        seen.problem = f"{shown(ctx.record)} was not read: {one_line(exc)}"
        return seen
    seen.state, seen.content, seen.phase = "read", content, phase_of(content)
    seen.pin, seen.pin_problem = notes_commit_of(content)
    seen.names_notes = bool(seen.pin or seen.pin_problem or re.search(r'["=]notes:', content)
                            or '"--notes-commit' in content)
    try:
        values = saved_array(h, content)
        if values is not None:
            seen.options, seen.folders = saved_options(h, ctx, values, folders, seen.pin)
            seen.pin = seen.options.get("--notes-commit", [seen.pin])[0]
            seen.args = "the record's saved selection"
    except FAILURES as exc:
        # Saved arguments that are not one clear instruction are not used at all, never in part.
        seen.args_problem, seen.pin = f"the saved arguments are set aside: {one_line(exc)}", None
        seen.args, seen.pin_problem = unknown(seen.args_problem), "the saved arguments are set aside"
    return seen


@contextlib.contextmanager
def trouble(report):
    """Run one check; a failure is reported in plain words and hides no other check."""
    try:
        yield
    except FAILURES as exc:
        report(without_credentials(exc))


# --------------------------------------------------------------- plan, move, read

def folders_of(h, root, values):
    return [spec[len(":(literal)"):] for spec in h.scoped(root, values)]


def kind(h, path):
    return "notes" if path.startswith(h.NOTES_PREFIX) else "project"


def wanted_sources(h, root, base, record, options):
    """(path, heading) selections, each once: the record, the saved ones, the active list, the newest log.

    Also the active list's own selection when nothing saved chose it: `read_once`
    shows the whole file when it has no `## Now`. No file is opened here.
    """
    saved = [(record, None), *((value, None) for flag in ("--record", "--file") for value in options.get(flag, [])),
             *options.get("--section", [])]
    picks = [(tidy(h, path), heading and heading.rstrip()) for path, heading in saved]
    active, problems = None, []
    folder = base.relative_to(root).as_posix()
    prefix = "" if folder == "." else folder + "/"
    try:
        if present(base / "TODO.md") and (prefix + "TODO.md", "## Now") not in picks:
            active = (prefix + "TODO.md", "## Now")
            picks.append(active)
    except FAILURES as exc:
        problems.append(f"{shown(prefix + 'TODO.md')} could not be read: {one_line(exc)}")
    try:
        logs = dated(base / "kivna" / "sessions")
        if logs:
            picks.append((f"{prefix}kivna/sessions/{logs[-1].isoformat()}.md", None))
    except FAILURES as exc:
        problems.append(f"The session logs could not be listed: {one_line(exc)}")
    whole = {path for path, heading in picks if heading is None}
    return [pick for pick in unique(picks) if pick[1] is None or pick[0] not in whole], active, problems


def origin(h, repo):
    """The address `origin` fetches from, without credentials, or None when there is no `origin`."""
    if "origin" not in h.git(repo, "remote").splitlines():
        return None
    return without_credentials(h.git(repo, "remote", "get-url", "origin"))


def unexplained_commit(root, explained):
    """Whether Git still holds a commit not in `explained`. Asked only where no branch has one.

    Stops at the first; a pack lists its commits first, so a big repository answers at once.
    """
    with subprocess.Popen(["git", "-C", str(root), "cat-file", "--batch-all-objects", "--unordered",
                           "--batch-check=%(objecttype) %(objectname)"], text=True, stdout=subprocess.PIPE,
                          stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as listing:
        for line in listing.stdout:
            what, _, name = line.strip().partition(" ")
            if what == "commit" and name not in explained:
                listing.kill()
                return True
    if listing.returncode:
        raise OSError("Git could not list what it holds")
    return False


def commit_here(h, root):
    """The commit checked out, or None where Git says there is none yet; a read that fails raises."""
    found = h.git(root, "--no-optional-locks", "status", "--porcelain=v2", "--branch", "--untracked-files=no").split()
    if found[2] != "(initial)":
        return found[2]
    # Git calls a branch whose commit was lost or damaged "initial" too: any sign of earlier work rules a new one out.
    refs = subprocess.run(["git", "-C", str(root), "for-each-ref", "--count=1"], text=True, capture_output=True)
    log = root / h.git(root, "rev-parse", "--git-path", "logs/HEAD")
    entries = [line.split(" ")[:2] for line in log.read_text(encoding="utf-8", errors="replace").splitlines()
               ] if present(log) else []
    lost = entries and entries[-1][1].strip("0")
    if refs.returncode or refs.stdout or refs.stderr or lost:
        raise h.HandoffError("this branch has no commits, but Git holds earlier work here or a damaged branch")
    # All zeros last: the branch was emptied on purpose. Only a first commit, with nothing before it, is no history.
    undone = False
    with contextlib.suppress(h.HandoffError):  # the undone commit is already cleaned away
        undone = entries and len(h.git(root, "rev-list", "--max-count=2", entries[-1][0]).split()) == 1
    if unexplained_commit(root, {name for entry in entries for name in entry} if undone else ()):
        raise h.HandoffError("whether this is a new project is not known: Git holds commits here that no branch has")
    return None


def notes_trust(h, ctx, seen, wanted, pin):
    """(location, notes commit, why no note may be shown). With no notes root and none named, all three are None."""
    location = None
    try:
        if not ctx.no_git or h.config_bytes(ctx.root) is not None:  # no Git and no setting: nothing to check
            h.config_saved(ctx.root)
        location = h.notes_location(ctx.root)
        if location is None and not wanted:
            return None, None, None
        if location is None or seen.pin_problem:
            raise h.HandoffError(seen.pin_problem or NO_NOTES)
        return location, h.ready_notes(location, False, pin), None
    except FAILURES as exc:
        return location, None, one_line(exc)


def make_plan(h, ctx, pending=()):
    """Settle everything that could refuse this arrival, reading only. `problems` empty: it may move.

    `pending` names the repositories a sync may still move, "project" and "notes".
    What that sync could bring (a missing source, a recorded commit) is not yet a
    problem; what would stop it half way (no remote, a detached HEAD) already is.
    """
    root, problems = ctx.root, list(ctx.problems)
    # The command line first: it has authority over anything the record saved.
    kept, folders, seen, usable = [], [], unread("The record was not read: the scope could not be used"), False
    for value in ctx.preserve:
        with trouble(problems.append):
            kept += h.acknowledged(root, [value])
    with trouble(problems.append):
        folders = folders_of(h, root, ctx.scope or ctx.own)
        seen, usable = look(h, ctx, folders, kept), True
        folders = seen.folders  # a saved scope can only have narrowed them
    options = seen.options
    if seen.args_problem:
        problems.append(seen.args_problem[0].upper() + seen.args_problem[1:])
    # A saved --preserve never reaches `guard`: only the command line can excuse the record itself.
    keep = unique(kept + options.get("--preserve", []))
    expected = options.get("--commit", [None])[0]
    head = branch = changed = unsaved_note = None
    mismatch = False  # whether the record is for another branch or revision
    placed = ctx.no_git  # whether where the project stands is known: at `head`, or confirmed at no commit
    if not ctx.not_repo:
        with trouble(lambda why: problems.append(f"The commit checked out could not be read: {why}")):
            head, placed = commit_here(h, root), True
        with trouble(problems.append):
            branch = h.current_branch(root)
        if expected and expected != head and "project" not in pending:
            mismatch = True
            problems.append(f"The record is for revision {expected}; this checkout is at {head}")
        if options.get("--branch") and options["--branch"][0] != branch:
            mismatch = True
            problems.append(f"The record is for branch {one_line(options['--branch'][0])}; "
                            f"this checkout is on {branch or 'no branch'}")
        with trouble(lambda why: problems.append(f"Unsaved changes could not be checked: {why}")):
            changed = h.unsaved(root, keep, h.scoped(root, folders))
            if changed:
                more = f" and {len(changed) - 8} more" if len(changed) > 8 else ""
                unsaved_note = f"Unsaved changes in the project: {', '.join(map(shown, changed[:8]))}{more}."
                problems.append(unsaved_note)

    wants_notes = seen.names_notes or ctx.record.startswith(h.NOTES_PREFIX)
    location, notes_head, why = notes_trust(h, ctx, seen, wants_notes, None if pending else seen.pin)
    if ctx.record.startswith(h.NOTES_PREFIX) and seen.state == "read" and why:
        # Nothing from untrusted notes is used or shown.
        seen.state, seen.problem = "failed", f"{shown(ctx.record)} is left out: {why}"
        seen.content, seen.phase, seen.options = None, None, {}
    # The project's own folder: the one named, else the scope folder that holds the record.
    holders = [folder for folder in folders if within(h, ctx.record, [folder])]
    base = root / [*ctx.own, *holders, *folders, "."][0]
    # A named handoff that doesn't match stops there: this checkout's other records may be another project's work.
    alone = not usable or (ctx.named and (mismatch or seen.state != "read"))
    picks, active, listing_problems = (([(ctx.record, None)], None, []) if alone else
                                       wanted_sources(h, root, base, ctx.record, seen.options))
    problems += listing_problems
    if seen.state == "missing" and ctx.named:
        seen.problem = (f"The named record does not exist here: {shown(ctx.record)}. This is not a fresh start; "
                        "the record may be in a newer revision that is not on this computer")
    # A record in a subfolder may be one of several projects here: without its scope, the root's lists may not be its.
    unplaced = bool(seen.args_problem and base == root and os.path.dirname(ctx.record))
    good, left = [], []
    for path, heading in picks:
        if path == ctx.record and heading is None:
            if seen.state == "read":
                good.append((path, heading))
            elif seen.problem:
                problems.append(seen.problem)
                left.append((path, heading, seen.problem))
            continue  # no start point, and none was named: a fact, not a failure
        try:
            if unplaced:
                raise h.HandoffError("the saved arguments that say which folder this project is were set aside")
            if kind(h, path) == "notes" and why:
                raise h.HandoffError(why)
            guard(h, ctx, path, folders, kept, location)
            good.append((path, heading))
        except FileNotFoundError as exc:
            if kind(h, path) not in pending:
                left.append((path, heading, one_line(exc)))
        except FAILURES as exc:
            left.append((path, heading, one_line(exc)))
    if wants_notes and why and not any(kind(h, path) == "notes" for path, _, _ in left):
        problems.append(f"The notes cannot be used: {why}")
    stops, remotes, address = [], None, None  # None: not looked up, or the look failed
    for name in pending:
        repo = root if name == "project" else location[1] if wants_notes and location else None
        if ctx.untracked:
            break  # nothing to sync, and the one reason is already given
        with trouble(lambda reason, name=name: stops.append(f"The {name} cannot be synced: {reason}")):
            if repo:
                found = h.git(repo, "remote")
                at = origin(h, repo)
                if name == "project":
                    remotes, address = found, at
                h.default_branch(repo)
                if name == "notes" or not placed or head:  # no commit yet is a new project, not a fault
                    h.git(repo, "rev-parse", "--verify", "HEAD")
                if at is None and found:
                    raise h.HandoffError("no remote named origin is set up")
    plan = SimpleNamespace(
        seen=seen, folders=folders, base=base, keep=keep, head=head, placed=placed, branch=branch, expected=expected,
        cap=int(options.get("--record-cap", [h.RECORD_CAP_BYTES])[0]), active=active,
        location=location, notes_head=notes_head, notes_why=why, wants_notes=wants_notes, picks=good, left=[],
        usable=usable, remotes=remotes, address=address, sound=ctx.untracked or (placed and not ctx.not_repo),
        problems=problems + stops, stops="; ".join(stops), unsaved_note=unsaved_note, sources=[])
    leave_out(plan, [entry for entry in left if entry[2] != seen.problem], left)
    return plan


def leave_out(plan, reported, left):
    """Name every source not shown, grouped by reason."""
    plan.left += left
    grouped = {}
    for path, _, why in reported:
        grouped.setdefault(why, []).append(shown(path))
    plan.problems += [f"Not read: {', '.join(unique(paths))}: {why}" for why, paths in grouped.items()]


class Held(Exception):
    """A chat roll or a run holds the sync; `fetched` says whether that repository was already fetched."""

    def __init__(self, why, fetched):
        super().__init__(why)
        self.fetched = fetched


def run_hold(roll):
    """Why the recorded run keeps its checkout, or None."""
    return ("the Roll state is unknown" if roll.startswith("unknown:") else
            "a Roll run is recorded" if roll != "none" else None)


def refresh(ctx):
    """Read the run record and the chat marker again."""
    ctx.roll, ctx.chat = roll_state(ctx.root)
    ctx.held = run_hold(ctx.roll)


def sync_hold(h, ctx, now):
    """Why nothing may move, from the Roll and chat states last read, or None."""
    if ctx.held or ctx.chat == "none":
        return ctx.held
    if ctx.chat.startswith("unknown:"):
        return "the chat roll marker could not be checked"
    return "a chat roll is waiting" if chat_roll_holds(h, ctx.root, now) else None


def move(h, ctx, now=None):
    """Fetch and fast-forward, only from a plan with no problem. What happened, as facts and problems."""
    root = ctx.root

    def outcome(*said):
        # Short, and with no plain quote, because the command for the next part repeats it.
        said = (value.strip()[:600].replace("'", "\u2019") for value in (*said, "", "", "", ""))
        return dict(zip(OUTCOME, said))

    def look_again(step):
        # A chat or run saved between this look and the git command after it is still missed. Holding
        # owner.lock would close that gap, but would make another session's save fail.
        refresh(ctx)
        why = sync_hold(h, ctx, now)
        if why:
            raise Held(why, step == "move")

    held = sync_hold(h, ctx, now)
    plan = make_plan(h, ctx, ("project", "notes"))
    if ctx.untracked:
        return outcome(f"not synced: this folder has no Git; {LOCAL}")
    if not held and plan.sound and plan.remotes is not None and (plan.head is None or not plan.remotes):
        why = "nothing is committed here yet" if plan.remotes else NO_REMOTE
        remote = f"origin ({plan.address})" if plan.address else "its remote"
        return outcome(f"not synced: {why}, so {remote} was not checked; {LOCAL}" if plan.remotes else ONLY_HERE,
                       f"not synced: {why}, so the notes were not fetched; {LOCAL}" if plan.wants_notes else "",
                       plan.stops)
    if held or plan.problems:
        why = held or "see STATUS"
        return outcome(f"not synced: {why}, so nothing was fetched or moved; {LOCAL}", "", plan.stops)
    source, start = f"origin/{plan.branch} ({plan.address})", plan.head
    try:
        h.fast_forward(root, plan.branch, plan.keep, plan.expected, before=look_again)
    except Held as exc:
        what = "the project was fetched but not moved, and nothing else was fetched" if exc.fetched else (
            "nothing was fetched or moved")
        return outcome(f"not synced: {exc}, so {what}; {LOCAL}")
    except FAILURES as exc:
        return outcome(f"not synced: the sync from {source} failed; {LOCAL}", "",
                       f"Sync failed: {without_credentials(exc)}. What follows is {LOCAL}.")
    head = h.git(root, "rev-parse", "HEAD")
    done = f"{source} at {head[:12]}"
    was = "was already current" if head == start else "was updated"
    came = f"{was} {'with' if head == start else 'from'} {done}"
    plan = read_once(h, ctx, ("notes",))  # the newer record may name other sources, or other notes
    if plan.problems:
        return outcome(f"incomplete: the project {came}, but its saved place has a problem, so "
                       "nothing after that was fetched", "",
                       f"The project {was}, but its saved place has a problem, so the part of it "
                       "named here is not used. " + plan.stops, head)
    if not plan.wants_notes:
        return outcome(f"synced with {done}", "", "", head)
    address = origin(h, plan.location[1])
    if address is None:
        return outcome(f"synced with {done}", f"none: the notes have no remote, so {LOCAL} is the only one", "", head)
    try:
        after = h.ready_notes(plan.location, True, plan.seen.pin, before=look_again)
    except Held as exc:
        what = "fetched but not moved" if exc.fetched else "not fetched or moved"
        return outcome(f"incomplete: the project {came}, but {exc}, so the notes were {what}",
                       f"held: {what}; {LOCAL}",
                       f"Notes sync held: {exc}. The project {was}; the notes were {what}.", head)
    except FAILURES as exc:
        return outcome(f"incomplete: the project {came}, but the notes sync failed",
                       f"failed; {LOCAL}", f"Notes sync failed: {without_credentials(exc)}", head)
    return outcome(f"synced with {done}", f"synced with origin ({address}) at {after[:12]}", "", head, after)


def read_once(h, ctx, pending=()):
    """A plan of the checkout as it is now, with the sources it allows."""
    plan = make_plan(h, ctx, pending)
    found, failed = [], []
    for path, heading in plan.picks:
        try:
            if path == ctx.record and heading is None:
                source = {"file": path, "selection": "complete file", "content": plan.seen.content}
            else:
                where, relative, _ = h.source_base(ctx.root, plan.location, path)
                try:
                    source = h.selected_source(where, relative, heading, label=path)
                except h.HandoffError:
                    if (path, heading) != plan.active:
                        raise
                    heading = None  # an active list with no one `## Now`: all of it
                    source = h.selected_source(where, relative, None, label=path)
            found.append((path, heading, source))
        except FAILURES as exc:
            if kind(h, path) not in pending:
                failed.append((path, heading, one_line(exc)))
    leave_out(plan, failed, failed)
    plan.sources = [(path, heading, source) for path, heading, source in found if heading is None or not any(
        other == path and source is not outer and source["content"] in outer["content"] for other, _, outer in found)]
    return plan


def read_steady(h, ctx):
    """One consistent version: two readings that agree. After one change it starts again; after another it stops."""
    plan = read_once(h, ctx)
    for _ in range(2):
        again = read_once(h, ctx)
        if again == plan:
            return plan
        plan = again
    why = "The project changed again while it was being read, so no sources are shown"
    plan.seen = unread(why)
    plan.problems, plan.sources, plan.unsaved_note = [why], [], None
    plan.left = [(path, heading, "it changed while it was being read") for path, heading in plan.picks]
    return plan


# -------------------------------------------------------------------------- facts

def plain_heading(text):
    text = re.sub(r"!\[[^\]]*\](\([^)]*\)|\[[^\]]*\])", "", text)
    text = re.sub(r"\[([^\]]*)\](\([^)]*\)|\[[^\]]*\])", r"\1", text)
    text = re.sub(r"<[^>]*>", "", text).replace("`", "")
    text = re.sub(r"(?<!\w)(\*\*|__|\*|_)(.+?)\1(?!\w)", r"\2", text)
    return " ".join(text.split())


def first_heading(content):
    # Front matter is not a heading.
    content = re.sub(r"\A\ufeff?---[ \t]*\r?\n.*?^(?:---|\.\.\.)[ \t]*\r?$", "", content, flags=re.S | re.M)
    lines = list(unfenced(content))
    for index, line in enumerate(lines):
        atx = re.match(r"^ {0,3}#{1,6}[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$", line)
        html = re.search(r"<h([1-6])\b[^>]*>(.*?)</h\1>", line, re.I)
        following = lines[index + 1] if index + 1 < len(lines) else ""
        if atx:
            found = atx[1]
        elif html:
            found = html[2]
        elif (re.match(r"^ {0,3}[^\s>*+|#-]", line) and re.match(r"^ {0,3}(=+|-+)[ \t]*$", following)):
            found = line
        else:
            continue
        if plain_heading(found):
            return plain_heading(found)
    return None


def display_name(h, base):
    names, found = os.listdir(base), None
    candidates = [name for name in names if name == "README.md"]
    for name in candidates + sorted(name for name in names if name.lower() == "notes.md"):
        try:
            found = found or first_heading(h.source_text(base / h.relative_file(base, name)))
        except h.HandoffError:
            continue  # a link or a folder: as for any source, not followed
        except FAILURES as exc:
            return unknown(f"{name} could not be read ({one_line(exc)}); the folder is called {base.name}")
    found = found or base.name
    return "Your project" if found.strip().lower() in PLACEHOLDER_NAMES else found


def roll_state(root):
    """(Roll, Chat roll) from roll_status.py; a nonzero exit is unknown, never no run."""
    try:
        done = subprocess.run([sys.executable, "-B", str(ROLL_STATUS), "--project", str(root)],
                              text=True, capture_output=True, timeout=60)
    except FAILURES as exc:
        return unknown(exc), unknown(exc)
    lines = done.stdout.splitlines()
    markers = [line[len(MARKER_PREFIX):] for line in lines if line.startswith(MARKER_PREFIX)]
    rest = [line for line in lines if not line.startswith(MARKER_PREFIX)]
    marker = markers[0] if markers else None
    if marker and "could not be checked" in marker:
        marker = unknown(marker)
    if done.returncode:
        reason = (done.stderr.strip().splitlines() or [f"roll_status.py exited {done.returncode}"])[-1]
        return unknown(reason), marker or unknown("roll_status.py failed, so no marker was confirmed absent")
    if not rest:
        failed = unknown("roll_status.py printed no status")
        return failed, marker or failed
    return ("none" if rest == [NO_RUN_LINE] else "\n".join(rest)), marker or "none"


def chat_roll_max_age():
    """Load the pickup limit from the sibling script without writing bytecode."""
    search_path, writes = sys.path[:], sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("kerd_arrive_tmux_roll",
                                                      Path(__file__).resolve().with_name("tmux_roll.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.MAX_AGE
    finally:
        sys.path[:] = search_path  # tmux_roll adds its script directory for its imports
        sys.dont_write_bytecode = writes


def chat_roll_holds(h, root, now):
    """A marker seen by roll_status holds sync unless it can be ruled out by age."""
    try:
        path = root / h.git(root, "rev-parse", "--git-path", "roll/chat.json")
        if not stat.S_ISREG(path.stat().st_mode):
            return True
        marker = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(marker, dict):
            return True
        if "created_at" not in marker:
            return False
        created_at = marker["created_at"]
        if type(created_at) not in (int, float) or not math.isfinite(created_at):
            return True
        return (time.time() if now is None else now) - created_at <= chat_roll_max_age()
    except FAILURES:
        return True  # the marker was seen, but its age could not be checked


def weekly_review(h, root, base, today, plan):
    """(line, leads), by the dates of the session logs and of the review records."""
    no_line = "no (no line)"
    try:
        logs = dated(base / "kivna" / "sessions")
        if len(logs) < 3:
            return f"none (fewer than 3 session logs: {len(logs)})", no_line
        first = logs[0]
        if (today - first).days < 7 and (plan.head or not plan.sound):  # with no commit there is no history to ask
            context = (base / "CONTEXT.md").relative_to(root).as_posix()
            added = h.git(root, "log", "--diff-filter=A", "--format=%as", "--", context).split()
            if added:
                first = min(first, datetime.date.fromisoformat(added[-1]))
        if (today - first).days < 7:
            return f"none (the first Kerd record is under 7 days old: {first.isoformat()})", no_line
        if plan.notes_why:  # notes that may not be shown may not say when the last review was, either
            raise h.HandoffError(plan.notes_why)
        if plan.location:
            reviews = dated(plan.location[0] / "weekly-review")
        else:
            reviews = dated(base / "docs" / "work" / "weekly-review")
    except FAILURES as exc:
        return unknown(exc), unknown(exc)
    if reviews:
        age = (today - reviews[-1]).days
        if age < 7:
            return f"none (not due: last one {plural(age, 'day')} ago)", no_line
        line = f"“{REVIEW_LINE}last one {plural(age, 'day')} ago”"
    else:
        line = f"“{REVIEW_LINE}never run”"
    anchor = reviews[-1] if reviews else logs[0]
    weeks = (today - anchor).days // 7
    if weeks < 1:
        return line, f"no (it first falls due {(anchor + datetime.timedelta(days=7)).isoformat()})"
    due = anchor + datetime.timedelta(days=7 * weeks)
    if logs[-1] < due:
        return line, f"yes (it fell due {due.isoformat()} and no session log is dated since)"
    return line, f"no (it fell due {due.isoformat()}; a session log is dated {logs[-1].isoformat()})"


def load_agent():
    writes = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("kerd_arrive_agent", AGENT_SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.dont_write_bytecode = writes


def pairings(root, now):
    """(fact, why in-team.md opens). Private binding metadata only: no discovery, no notice, no write.

    The staleness is Agent's own, and so are its two extra rules from `arrival`:
    the session running this is never offered for retirement, and with any
    request record unreadable nothing is called stale or live.
    """
    try:
        agent = load_agent()
        app = agent.Agent(str(root))
        entries = app.partner_entries(now)
        mine = [(provider, os.environ[name]) for provider, name in
                (("claude", "CLAUDE_CODE_SESSION_ID"), ("codex", "CODEX_THREAD_ID")) if os.environ.get(name)]
        lines, stale, why, incomplete = [], [], [], False
        for row, sid in entries:
            if row.get("error") == "Binding is not a partner":
                continue
            raw = {}
            if row["valid"]:  # a binding that cannot be read twice raises: the pairings are then unknown
                raw = agent.read_json(app.state / "partners" / (row["alias"] + ".json"))
            else:
                with contextlib.suppress(*FAILURES):
                    raw = agent.read_json(app.state / "partners" / (row["alias"] + ".json"))
            raw = raw if isinstance(raw, dict) else {}
            designated = [word for key, word in (("handoff", "a handoff is designated"),
                                                 ("recovery", "a restart receipt exists")) if key in raw]
            if designated:
                why.append("a role to hand over (" + row["alias"] + ")")
            is_mine = (raw.get("provider"), raw.get("id")) in mine
            if is_mine:
                why.append("this session holds a role (" + row["alias"] + ")")
                designated.append("this session")
            if not row["valid"]:
                if (row.get("error") == "Binding has no confirmed session yet"
                        and app.unconfirmed_launch(row["alias"], now)):
                    stale.append(row["alias"])
                    continue
                lines.append(f"{row['alias']}: unresolved ({one_line(row.get('error'))})")
                why.append("a pairing is unresolved (" + row["alias"] + ")")
                continue
            incomplete = incomplete or bool(row.get("stale_incomplete"))
            if row["stale"] and not is_mine and not row.get("stale_incomplete"):
                stale.append(row["alias"])
                if designated:  # its role is waiting, so it is named even when the stale ones are only counted
                    lines.append(f"{row['alias']}: stale, {', '.join(designated)}")
                continue
            text = f"{row['provider']}, {one_line(row['role'] or 'role not defined')} ({row['alias']})"
            if row["review_cadence"]:
                text += "; reviews: " + ", ".join(row["review_cadence"])
            if designated:
                text += " [" + ", ".join(designated) + "]"
            lines.append(text)
            why.append("a pairing that is not stale (" + row["alias"] + ")")
        if incomplete:
            lines.append("staleness unknown: some request records are unreadable or malformed, "
                         "so no pairing above is confirmed live or stale")
        if stale:
            named = ", ".join(stale) if len(stale) <= 4 else str(len(stale))
            lines.append(f"You: retire {plural(len(stale), 'stale pairing')} ({named}), set aside, recoverable")
        return ("\n".join(lines) or "none"), "; ".join(unique(why))
    except FAILURES as exc:
        return unknown(exc), "the pairings could not be read"


def chief_of_staff(h, root, base, scope):
    """(fact, why in-chief-of-staff.md opens)."""
    try:
        config = os.path.expanduser(h.COS_CONFIG)
        if not present(config):
            return "none", ""
        os.stat(config)
    except FAILURES as exc:
        return unknown(exc), "the config could not be checked"
    try:
        signal = h.chief_of_staff_signal(root, list(scope))
        if signal is None:
            return unknown("the chief of staff helper gave no answer"), "the signal could not be read"
        why = []
        if signal.get("config_error"):
            why.append("a config error")
        if not signal["on"]:
            value = f"off ({one_line(signal.get('why'))})"
            if signal.get("config_error"):
                value += f"; config error: {one_line(signal['config_error'])}"
            return value, "; ".join(why)
        value = f"on; relay: {signal.get('relay')}"
        if signal.get("is_cos_repo"):
            value += "; this is the chief of staff's own project"
            why.append("this is its own project")
        if signal.get("relay_warning"):
            value += f"; relay warning: {one_line(signal['relay_warning'])}"
            why.append("a relay warning")
        try:
            if present(base / h.QUEUE_MD):
                os.stat(base / h.QUEUE_MD)
                value += f"; two queue lists ({h.QUEUE_MD.as_posix()} is also kept by hand)"
                why.append("two queue lists")
        except OSError as exc:
            value += f"; whether {h.QUEUE_MD.as_posix()} exists is {unknown(exc)}"
            why.append("a second queue list could not be ruled out")
        return value, "; ".join(why)
    except FAILURES as exc:
        return unknown(exc), "the signal could not be read"


def has_markdown(folder):
    def refuse(error):
        raise error
    return present(folder) and any(name.endswith(".md") for _, _, names in os.walk(folder, onerror=refuse)
                                   for name in names)


def first_arrival(h, root, base, named, plan):
    """"yes" only when successful reads confirm there is no Kerd record at all."""
    if named:
        return f"no (a record was named: {shown(named)})"
    found, doubts = [], [] if plan.sound else ["the Git repository could not be read"]
    paths = [(base / label).relative_to(root).as_posix() for label in ("CONTEXT.md", "TODO.md", "kivna/sessions")]
    for path in paths:
        with trouble(lambda why, path=path: doubts.append(f"{path}: {why}")):
            if present(root / path):
                found.append(f"{shown(path)} exists")
    paths.append((base / "docs/work").relative_to(root).as_posix())
    with trouble(lambda why: doubts.append(f"docs/work: {why}")):
        if has_markdown(root / paths[-1]):
            found.append("docs/work/ holds work records")
    with trouble(doubts.append):  # a record deleted here is saved work, not a fresh start
        names = plan.head and h.git(root, "--literal-pathspecs", "ls-tree", "-rz", "--name-only", plan.head, "--",
                                    *paths)
        found += [f"{shown(name)} is saved in Git" for name in (names or "").split("\0") if name.endswith(".md")]
    with trouble(doubts.append):
        if base == root and plan.notes_why:  # the repository's notes, not a folder's; one may be deleted there
            raise h.HandoffError(plan.notes_why)
        if base == root and plan.location and has_markdown(plan.location[0]):
            found.append("the notes root holds work records")
    if found or doubts:
        return f"no ({found[0]})" if found else unknown("; ".join(doubts))
    return "yes (no CONTEXT.md, TODO.md, kivna/sessions/ or work record)"


# --------------------------------------------------------------------- assembling

def confirmed_untracked(root):
    """Whether Git itself says no repository holds this folder; Git missing, or a look that failed, is not that."""
    try:
        if any(present(folder / ".git") for folder in (root, *root.parents)):
            return False
        said = subprocess.run(["git", "-C", str(root), "rev-parse", "--git-dir"], text=True, capture_output=True,
                              env={**os.environ, "LC_ALL": "C"})
    except FAILURES:
        return False
    return said.returncode != 0 and "not a git repository (or any" in said.stderr


def context(h, project, record, scope, preserve):
    """What the command line decided. A --project inside a larger repository is that folder, not the repository."""
    problems, own, not_repo, no_git, untracked = [], [], None, False, False
    try:
        root = h.root_for(project)
        inside = h.git(project, "rev-parse", "--show-prefix").rstrip("/")
        own = [inside] if inside else []
    except FAILURES as exc:
        if not Path(project).is_dir():
            raise h.HandoffError(one_line(exc))
        root, not_repo = Path(project).resolve(), one_line(exc)
        no_git = not any(os.path.lexists(folder / ".git") for folder in (root, *root.parents))
        untracked = no_git and confirmed_untracked(root)
        problems.append(NO_GIT if untracked else f"This folder could not be read as a Git repository: {not_repo}")
    home = own[0] if own else os.path.normpath(scope[0]) if len(scope) == 1 else "."
    named = record  # naming the usual file still names it
    record = tidy(h, record or os.path.join(home, "CONTEXT.md"))
    # Before anything moves: a recorded run keeps its checkout, and a state not read is never taken as no run.
    # Runs and pairings are kept inside the Git folder: a folder confirmed to have none has neither.
    roll, chat = (("none", "none") if untracked else (unknown(not_repo), unknown(not_repo)) if not_repo else
                  roll_state(root))
    return SimpleNamespace(root=root, own=own, not_repo=not_repo, no_git=no_git, untracked=untracked,
                           problems=problems, record=record,
                           named=named, scope=unique(scope), preserve=list(preserve), roll=roll, chat=chat,
                           held=run_hold(roll))


def assemble(h, project, record=None, sync=False, scope=(), preserve=(), today=None, now=None, moved=None):
    """The whole arrival as one text, with its status, reasons, facts and guides to open.

    `moved` is what part 1's sync did, handed to a later part so it repeats
    part 1's words without repeating the sync.
    """
    before = os.environ.get("GIT_TERMINAL_PROMPT")
    os.environ["GIT_TERMINAL_PROMPT"] = "0"  # a sync must fail, not wait at a prompt
    try:
        ctx = context(h, project, record, scope, preserve)
        if sync and moved is None:
            moved = move(h, ctx, now)
            if not ctx.not_repo:
                refresh(ctx)  # a run or chat that appeared during the sync is shown, whatever the sync did
        plan = read_steady(h, ctx)
        result = compose(h, ctx, plan, moved, today or datetime.date.today(), time.time() if now is None else now)
        # Where both checkouts stood for that reading; None when it could not be read, which is not "no commit".
        return {**result, "moved": moved, "at": f"{plan.head} {plan.notes_head}" if plan.placed else None}
    finally:
        if before is None:
            os.environ.pop("GIT_TERMINAL_PROMPT", None)
        else:
            os.environ["GIT_TERMINAL_PROMPT"] = before


def compose(h, ctx, plan, moved, today, now):
    root, seen, base = ctx.root, plan.seen, plan.base
    reasons = unique(([moved["problem"]] if moved and moved["problem"] else []) + plan.problems)
    if moved and any(moved[name] and moved[name] != getattr(plan, name) for name in ("head", "notes_head")):
        reasons.append("What was read is not at the commit the sync reported: the checkout moved, or could not be read")
    facts, opens = {}, {}

    def fact(name, work):
        try:
            facts[name] = work()
        except FAILURES as exc:
            facts[name] = unknown(without_credentials(exc))

    def open_guide(name, why):
        if why:
            opens[f"references/{name}"] = one_line(why)

    fact("Project", lambda: display_name(h, base))
    fact("Branch", lambda: "none (no Git here)" if ctx.untracked else unknown(ctx.not_repo) if ctx.not_repo else
         h.current_branch(root) or "detached HEAD")
    if moved:
        facts["Sync"] = moved["sync"]
        if moved["notes"]:
            facts["Notes sync"] = moved["notes"]
    else:
        fact("Sync", lambda: f"not requested; {LOCAL}" + (
            "" if ctx.not_repo else f" (remote: {origin(h, root) or 'none named origin'})"))
    gap = seen.problem if seen.state != "read" and seen.problem else None
    facts["Record"] = (unknown(gap) if gap and seen.state == "failed" else shown(ctx.record)
                       if seen.state == "read" else f"none ({shown(ctx.record)} does not exist)")
    facts["Read args"] = unknown(gap) if gap else seen.args
    if gap or seen.pin_problem:
        facts["Notes commit"] = unknown(gap or seen.pin_problem)
    elif seen.pin:
        facts["Notes commit"] = seen.pin + (" (the notes here contain it)" if plan.notes_head else
                                            f" (not confirmed: {plan.notes_why or NO_NOTES})")
    else:
        facts["Notes commit"] = "none"
    facts["Phase"] = unknown(gap) if gap else seen.phase or "none"

    facts["Roll"], facts["Chat roll"] = ctx.roll, ctx.chat
    roll_why = [ctx.held] if ctx.held else []
    if ctx.chat != "none":
        roll_why.append("the chat roll marker is unknown" if ctx.chat.startswith("unknown:") else
                        "an unclaimed chat roll is waiting")
    open_guide("in-roll.md", "; ".join(roll_why))
    facts["Weekly review"], facts["Weekly review leads"] = weekly_review(h, root, base, today, plan)
    facts["Pairings"], team_why = (("none", "") if ctx.untracked else
                                   (unknown(ctx.not_repo), "the pairings could not be read") if ctx.not_repo else
                                   pairings(root, now))
    open_guide("in-team.md", team_why)
    facts["Chief of staff"], cos_why = (chief_of_staff(h, root, base, plan.folders) if plan.usable else
                                        (unknown("the scope could not be used"), "the signal could not be read"))
    open_guide("in-chief-of-staff.md", cos_why)

    over = h.mark_over_cap([source for _, _, source in plan.sources],
                           [(shown(path), heading) for path, heading, _ in plan.sources],
                           [len(source["content"].encode()) for _, _, source in plan.sources], plan.cap)
    value = [", ".join(over) + f" (over {plan.cap} bytes; the next Switch Out archives)"] if over else []
    if plan.left:
        value.append(unknown("not read: " + ", ".join(unique(shown(path) for path, _, _ in plan.left))))
    facts["Oversized sources"] = "; ".join(value) or "none"
    facts["First arrival"] = first_arrival(h, root, base, ctx.named, plan)
    if not plan.usable:  # the folder above is another project: none of its facts are this one's
        for name in ("Project", "Weekly review", "Weekly review leads", "First arrival"):
            facts[name] = unknown("the scope could not be used")
    if plan.keep:
        facts["Kept local only"] = ", ".join(map(shown, plan.keep))
    if plan.folders:
        facts["Scope"] = ", ".join(map(shown, plan.folders))

    note = None
    if facts["First arrival"].startswith("yes") and plan.unsaved_note and reasons == [plan.unsaved_note]:
        reasons, note = [], plan.unsaved_note  # nothing saved here to restore, so this arrival is complete
        facts["Sync"] = facts["Sync"].replace("see STATUS", "the project has unsaved files")
    if facts["First arrival"].startswith("yes") and not reasons and plan.head is None:
        note = " ".join(filter(None, (NO_COMMITS, note)))
    if reasons:
        open_guide("in-blocked.md", "the arrival is partial")

    status = "partial" if reasons else "ok"
    out = [f"STATUS: {status}"]
    out += [f"- {reason}" for reason in reasons]
    out += [f"Note: {note}"] if note else []
    out += ["", "FACTS"]
    out += [f"{name}: " + value.replace("\n", "\n  ") for name, value in facts.items()]
    out.append("")
    out += [f"OPEN: {name} because {why}" for name, why in opens.items()] or ["OPEN: none"]
    out += ["", "SOURCES: saved records, not fresh verification. No session is resumed and nothing is approved."]
    local = " [LOCAL copy, not verified]" if reasons or (moved and not moved["sync"].startswith("synced")) else ""
    text = "\n".join(out) + "\n"
    for number, (path, _, source) in enumerate(plan.sources, 1):
        content = source["content"]
        text += (f"\n===== SOURCE {number}: {shown(path)}, {source['selection']}{local} =====\n"
                 + content + ("" if content.endswith("\n") else "\n")
                 + f"===== END SOURCE {number} =====\n")
    for path, heading, why in plan.left:
        label = shown(path) + ("" if heading is None else f" \u00a7 {one_line(heading)}")
        text += f"\n===== LEFT OUT: {label}: {why} =====\n"
    return {"status": status, "reasons": reasons, "note": note, "facts": facts, "opens": opens, "text": text}


# -------------------------------------------------------------------------- parts

def chunks(text, budget):
    """Cut at line ends; a single line longer than a part is cut between characters."""
    found, current, size = [], "", 0
    for line in text.splitlines(keepends=True):
        length = len(line.encode("utf-8"))
        if size + length > budget and current:
            found.append(current)
            current, size = "", 0
        while length > budget:
            head = line.encode("utf-8")[:budget].decode("utf-8", "ignore")
            found.append(head)
            line = line[len(head):]
            length = len(line.encode("utf-8"))
        current += line
        size += length
    if current:
        found.append(current)
    return found


def paginate(h, text, at, command):
    """(digest of the whole and where it was read, parts of at most PART_BYTES with their header and footer)."""
    digest = hashlib.sha256(f"{at}\n{text}".encode("utf-8")).hexdigest()[:16]

    def header(number, total):
        return f"KERD ARRIVAL PART {number} of {total} (digest {digest})\n"

    def footer(number, total, body):
        cut = "" if body.endswith("\n") else " (the last line continues in the next part)"
        if number < total:
            return (f"\nEND OF PART {number} of {total}{cut}. Read the next part before going on. Run exactly:\n"
                    f"{command(number + 1, digest)}\n")
        return f"\nEND OF ARRIVAL: part {number} of {total} was the last.\n"

    whole = header(1, 1) + text + footer(1, 1, text)
    if len(whole.encode("utf-8")) <= PART_BYTES:
        return digest, [whole]
    budget = PART_BYTES - len((header(999, 999) + footer(998, 999, "")).encode("utf-8"))
    if budget < 1000:
        raise h.HandoffError("The arguments are too long to repeat in the command for the next part")
    bodies = chunks(text, budget)
    total = len(bodies)
    return digest, [header(n, total) + body + footer(n, total, body) for n, body in enumerate(bodies, 1)]


def run(h, args, today=None, now=None):
    """The command: print one part, or refuse a later part that no longer matches part 1.

    A later part never syncs: part 1 puts what its sync did in the next command,
    and the digest covers those words and where the checkouts stand. A refusal
    prints no command: it cannot know what the first one was allowed to do.
    """
    def refuse(why):
        print(f"REFUSED: {why} Nothing from this part is shown; "
              "start again with the arrival command you first used.")
        return 2

    later, moved = args.part != 1, None
    with contextlib.suppress(ValueError):
        moved = json.loads(args.after_sync or "null")
    told = args.after_sync is None or (isinstance(moved, dict) and tuple(moved) == OUTCOME
                                       and all(isinstance(value, str) for value in moved.values()))
    if args.part < 1 or not told or (args.sync or not args.digest if later else args.digest or moved):
        return refuse("A later part needs the exact command printed at the end of the part before it.")
    result = assemble(h, args.project, args.record, args.sync, args.scope, args.preserve, today, now, moved)
    at, moved = result["at"], result["moved"]
    if later and at is None:
        return refuse("Where the checkout stands could not be read, so this may not be what part 1 printed.")

    def command(part, digest):
        given = [("--record", args.record), *(("--scope", folder) for folder in args.scope),
                 *(("--preserve", path) for path in args.preserve), ("--part", str(part)), ("--digest", digest),
                 ("--after-sync", moved and json.dumps(moved, ensure_ascii=False))]
        return shlex.join(["python3", str(Path(h.__file__).resolve()), "--project", str(Path(args.project).resolve()),
                           "arrive", *(word for flag, value in given if value for word in (
                               [f"{flag}={value}"] if value.startswith("-") else [flag, value]))])

    digest, parts = paginate(h, result["text"], at, command)
    if later and args.digest != digest:
        return refuse("The files, the facts or the checkout changed since part 1 was printed (the digest differs).")
    if args.part > len(parts):
        return refuse(f"There is no part {args.part}; there are {len(parts)}.")
    sys.stdout.write(parts[args.part - 1])
    return 0
