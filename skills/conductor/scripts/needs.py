#!/usr/bin/env python3
"""What waits for the person, for the status line.

    needs.py set   --project P "short label"   write this session's pending question
    needs.py clear --project P                 remove it
    needs.py show  --project P [--line] [--session ID | --status-json FILE]   print the combined labels

Combined = this session's label file (`<git dir>/kerd/needs-you/<session id>`, one line each) plus the open
rows of TODO.md's `### Asks` table under `## Now`. Quiet by design: it never raises,
and a missing file or folder means nothing waits. No network, no git fetch.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

LABEL_MAX = 60
STORED_LABEL_MAX = 200
SHORT_WORDS = 6
SHORT_CHARS = 40


SESSION_ENV = ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID")
_ESC = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]?")
_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def find_git(project, *, strict=False):
    """(toplevel, git dir) found by walking up for `.git`; no git process. (None, None) if none."""
    try:
        here = os.path.abspath(project)
        while True:
            dot = os.path.join(here, ".git")
            if os.path.isdir(dot):
                return here, dot
            if os.path.isfile(dot):
                with open(dot, encoding="utf-8") as f:
                    first = f.readline().strip()
                if first.startswith("gitdir:"):
                    target = first[7:].strip()
                    return here, target if os.path.isabs(target) else os.path.normpath(os.path.join(here, target))
                if strict:
                    raise ValueError("The checkout has an unreadable .git file")
            parent = os.path.dirname(here)
            if parent == here:
                return None, None
            here = parent
    except Exception:
        if strict:
            raise
        return None, None


def raw_session_id():
    for key in SESSION_ENV:
        value = os.environ.get(key, "").strip()
        if value:
            return value
    return ""


def session_file(raw):
    """File name for a session id: the first 32 hex characters of sha256 of the raw id, so
    different ids never share a file."""
    return hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:32]


def needs_base(project):
    _, gitdir = find_git(project)
    return os.path.join(gitdir, "kerd", "needs-you") if gitdir else None


def clean(text, limit=LABEL_MAX):
    text = _ESC.sub("", str(text))
    text = re.sub(r"[\t\n\r\x0b\x0c]", " ", text)
    text = _CTRL.sub("", text)
    text = " ".join(text.split())
    return text[:limit].rstrip()


def shorten(text):
    """A few words, cut at SHORT_WORDS words or SHORT_CHARS characters."""
    words = clean(text, 400).split(" ")
    out = " ".join(words[:SHORT_WORDS])
    if len(out) > SHORT_CHARS:
        out = out[:SHORT_CHARS].rstrip()
    return out


def split_row(line):
    line = line.strip()
    if not line.startswith("|"):
        return None
    cells, cur, esc = [], "", False
    for ch in line[1:]:
        if esc:
            cur += ch if ch == "|" else "\\" + ch
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == "|":
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        cells.append(cur.strip())
    return cells


def ask_rows(todo_text):
    """Yield the question and Asked cells of the contiguous Asks table under Now."""
    in_now, fence, table = False, False, None
    for raw in todo_text.splitlines():
        line = raw.strip()
        if line.startswith("```") or line.startswith("~~~"):
            fence = not fence
            if table is not None:
                break
            continue
        if fence:
            continue
        if table is not None:
            if not line.startswith("|"):
                if not line and not table:
                    continue          # blank lines between heading and table
                break
            table.append(line)
            continue
        if re.match(r"##\s+now\b", line, re.I):
            in_now = True
            continue
        if in_now and re.match(r"#{1,2}(?:\s|$)", line):
            break
        if in_now and re.fullmatch(r"###\s+asks\s*", line, re.I):
            table = []
    if not table:
        return
    header = split_row(table[0]) or []
    asked = next((i for i, cell in enumerate(header) if cell.casefold() == "asked"), None)
    for line in table[2:]:
        cells = split_row(line)
        if not cells or len(cells) < 2:
            continue
        q = re.sub(r"^\[([^\]]*)\]\([^)]*\)$", r"\1", cells[1])
        yield q, cells[asked] if asked is not None and asked < len(cells) else None


def asks_questions(todo_text, *, full=False):
    """Question cells as shown in the status line, or in full for the overview."""
    return [text for q, _ in ask_rows(todo_text) if (text := (clean(q, None) if full else shorten(q)))]


def common_git_dir(gitdir):
    try:
        with open(os.path.join(gitdir, "commondir"), "rb") as file:
            target = os.fsdecode(file.read()).removesuffix("\n")
    except FileNotFoundError:
        return gitdir
    return os.path.realpath(os.path.join(gitdir, target))


def label_git_dirs(gitdir):
    own = os.path.realpath(gitdir)
    yield own
    common = common_git_dir(own)
    if common != own:
        yield common
    # Git registers linked checkouts under the common directory, including those
    # with no currently open session. No Git process is needed on the status line.
    try:
        with os.scandir(os.path.join(common, "worktrees")) as entries:
            linked = sorted(entry.path for entry in entries if entry.is_dir(follow_symlinks=False))
    except OSError:
        return
    for dirname in linked:
        if dirname != own:
            try:
                if common_git_dir(dirname) == common:
                    yield dirname
            except OSError:
                continue


def session_label(project, session, *, full=False):
    """Read this session's label and its timestamp together, preferring its checkout."""
    _, gitdir = find_git(project)
    if gitdir and session:
        filename = session_file(session)
        try:
            for directory in label_git_dirs(gitdir):
                try:
                    with open(os.path.join(directory, "kerd", "needs-you", filename),
                              encoding="utf-8", errors="replace") as file:
                        label = clean(file.readline(), None if full else LABEL_MAX)
                        if label:
                            return label, os.fstat(file.fileno()).st_mtime
                except OSError:
                    continue
        except (OSError, ValueError):
            pass
    return "", None


def forget_label(project, session, keep=None):
    """Remove this session's label wherever `session_label` would find it, so an answered one can't come back
    after the session moved to another checkout of the repository."""
    _, gitdir = find_git(project)
    failed = None
    for directory in label_git_dirs(gitdir):
        path = os.path.join(directory, "kerd", "needs-you", session_file(session))
        try:
            if os.path.isfile(path) and not (keep and os.path.samefile(path, keep)):
                os.remove(path)
        except OSError as error:
            failed = error  # The other checkouts still lose theirs.
    if failed:
        raise failed


def read_labels(project, session="", *, full=False):
    """This session's label only: <git dir>/kerd/needs-you/<file for the id>. No id, no label.
    (An old single `needs-you` file cannot be attributed to a session, so it is ignored.)"""
    label, _ = session_label(project, session, full=full)
    return [label] if label else []


def todo_text(project):
    top, _ = find_git(project)
    here, seen = os.path.abspath(project), []
    while True:                       # the folder itself, then up to the repo top
        seen.append(here)
        parent = os.path.dirname(here)
        if here == top or parent == here or top is None:
            break
        here = parent
    for base in seen:
        try:
            with open(os.path.join(base, "TODO.md"), encoding="utf-8", errors="replace") as f:
                text = f.read()
        except Exception:
            continue
        if re.search(r"^###\s+Asks\s*$", text, re.M):   # the nearest TODO.md that keeps an Asks table
            return text
    return ""


def combined(project, session=""):
    labels = list(read_labels(project, session))
    try:
        labels.extend(q for q in asks_questions(todo_text(project)) if q not in labels)
    except Exception:
        pass
    return labels


def line(labels):
    if not labels:
        return ""
    text = "💬 Needs you: " + " · ".join(labels[:2])
    if len(labels) > 2:
        text += f" +{len(labels) - 2}"
    return text


def from_status(path, project="", session=""):
    """(folder, session id) from Claude Code's status JSON file: workspace.current_dir, else cwd."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return project, session
        ws = data.get("workspace")
        folder = (ws.get("current_dir") if isinstance(ws, dict) else "") or data.get("cwd") or ""
        sid = data.get("session_id") or ""
        return (folder if isinstance(folder, str) and folder else project,
                sid if isinstance(sid, str) and sid else session)
    except Exception:
        return project, session


def main(argv=None):
    p = argparse.ArgumentParser(prog="needs.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("set")
    s.add_argument("--project", required=True)
    s.add_argument("label")
    c = sub.add_parser("clear")
    c.add_argument("--project", required=True)
    h = sub.add_parser("show")
    h.add_argument("--project", default="")
    h.add_argument("--status-json", default="")
    h.add_argument("--line", action="store_true")
    h.add_argument("--session", default="")
    try:
        args = p.parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        if args.cmd in ("set", "clear"):
            raw = raw_session_id()
            if not raw:
                print("needs.py: no session id (CLAUDE_CODE_SESSION_ID or CODEX_THREAD_ID is not set); "
                      "refusing to write a label shared by every session", file=sys.stderr)
                return 2
            base = needs_base(args.project)
            if not base:
                return 1 if args.cmd == "set" else 0
            mine = os.path.join(base, session_file(raw))
            if args.cmd == "set":
                label = clean(args.label, STORED_LABEL_MAX)
                if not label:
                    return 1
                if os.path.isfile(base):          # old single shared file: ignored, replaced
                    os.remove(base)
                os.makedirs(base, exist_ok=True)
                with open(mine, "w", encoding="utf-8") as f:
                    f.write(label + "\n")
            forget_label(args.project, raw, keep=mine if args.cmd == "set" else None)
        else:
            project, session = args.project, args.session
            if args.status_json:
                project, session = from_status(args.status_json, project, session)
            labels = combined(project, session) if project else []
            if args.line:
                out = line(labels)
                if out:
                    print(out)
            else:
                for label in labels:
                    print(label)
    except Exception:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
