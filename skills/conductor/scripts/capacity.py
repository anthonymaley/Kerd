#!/usr/bin/env python3
"""How much room each provider has left, read fresh, as one input to choosing who does a job.

    capacity.py [--claude-week USED% RESETS] [--claude-short USED% RESETS]
                [--plan NAME=SIZE ...] [--json]

Asks `claude -p "/usage"`, `codex app-server` and `agy usage` for the person's own usage.
Pass `--claude-week` to use supplied Claude figures, with an optional `--claude-short` figure.
It starts no model job and saves nothing. Each tool uses its existing sign-in.

Fit comes first: nothing here says a model suits a job. Among those that do, `now` says whether to
send work there:

    use first   its short window resets within the hour with plenty left, and the week has room
    yes         the week and the short window both have room
    save        the week is being used faster than it passes
    small only  under 25% of the short window left: no large job
    wait        a window is nearly gone, or the provider says the limit is reached
    unknown     something could not be read; never treat it as room

When several apply, the first of these wins: wait, unknown, small only, save, use first, yes.

`ahead` is the percent of the week left minus the percent of the week still to run. It needs no
history, so a reset in mid-week shows at once. `ahead_units` multiplies it by the plan size, to
compare providers; it is empty until that provider's size is set.

Sizes: ~/.config/kerd/capacity.json, {"plans": {"claude": 2, "codex": 1, "gemini": 1}}, or --plan.
"""
from __future__ import annotations

import argparse
import calendar
import datetime as dt
import json
import os
import re
import select
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

PROVIDERS = ("claude", "codex", "gemini")
WEEK, SHORT = dt.timedelta(days=7), dt.timedelta(hours=5)
SLACK = dt.timedelta(minutes=10)   # clocks differ a little between here and the provider
GONE, LOW = 10.0, 25.0             # percent left
SOON = dt.timedelta(hours=1)
TIMEOUT = 15.0
MAX_OUTPUT = 1_000_000
MAX_SIZE = 1000
CONFIG = "~/.config/kerd/capacity.json"
REACHED = "the provider says its limit is reached"
ORDER = ("use first", "yes", "save", "small only", "wait", "unknown")


class Unread(Exception):
    """A figure that could not be read; the message says why in plain words."""


def percent(value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 100:
        raise Unread("a usage figure was not a percentage")
    return float(value)


def moment(text: str) -> dt.datetime:
    """An ISO 8601 date and time with an offset, read the same on every supported Python."""
    found = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d)(?:(:\d\d)(?:\.(\d{1,9}))?)?"
                         r"(Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", text.strip())
    try:
        return dt.datetime.fromisoformat(
            f"{found[1]}{found[2] or ':00'}.{(found[3] or '')[:6]:0<6}"
            + ("+00:00" if found[4] == "Z" else found[4]))
    except (TypeError, ValueError):
        raise Unread("a reset time was not a date and time with an offset") from None


# ------------------------------------------------------------------ the readers

CHILDREN = set()
STOPPING = threading.Event()


def stop(*_) -> None:
    """End every child's group at once, so the waiting readers return and the run can finish."""
    STOPPING.set()
    for child in list(CHILDREN):
        child.kill()
    sys.exit(143)


class Child:
    """A command in its own process group, read under one deadline and one size limit."""

    def __init__(self, command, timeout):
        self.name, self.deadline = os.path.basename(command[0]), time.monotonic() + timeout
        self.buffer, self.taken = b"", 0
        try:
            self.proc = subprocess.Popen(list(command), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as error:
            raise Unread(f"{self.name} could not start: {error.strerror or error}") from None
        CHILDREN.add(self)
        if STOPPING.is_set():  # a stop that arrived while this one was starting
            self.kill()

    def __enter__(self):
        return self

    def kill(self) -> None:
        try:
            os.killpg(self.proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass  # nothing left in the group

    def __exit__(self, *_):
        self.kill()
        CHILDREN.discard(self)  # before the wait below frees the process number for reuse
        for pipe in (self.proc.stdin, self.proc.stdout):
            try:
                pipe.close()
            except OSError:
                pass
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            pass

    def send(self, message) -> None:
        try:
            self.proc.stdin.write((json.dumps(message) + "\n").encode())
            self.proc.stdin.flush()
        except OSError:
            raise Unread(f"{self.name} closed without answering") from None

    def line(self):
        """The next line, or None once the output ends."""
        while True:
            left = self.deadline - time.monotonic()
            if left > 0 and b"\n" in self.buffer:
                break
            if left <= 0 or not select.select([self.proc.stdout], [], [], left)[0]:
                raise Unread(f"{self.name} did not answer in time")
            chunk = os.read(self.proc.stdout.fileno(), 65536)
            self.taken += len(chunk)
            if self.taken > MAX_OUTPUT:
                raise Unread(f"{self.name} sent far more than a usage answer")
            if not chunk:
                last, self.buffer = self.buffer, b""
                return last.decode("utf-8", "replace") if last else None
            self.buffer += chunk
        first, self.buffer = self.buffer.split(b"\n", 1)
        return first.decode("utf-8", "replace")

    def answer(self, wanted: int) -> dict:
        while (line := self.line()) is not None:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            if not isinstance(message, dict) or "method" in message or type(message.get("id")) is not int \
                    or message["id"] != wanted:
                continue
            if message.get("error") is not None or not isinstance(message.get("result"), dict):
                raise Unread(f"{self.name} refused the usage request")
            return message["result"]
        raise Unread(f"{self.name} closed without answering")


def read_codex(command=("codex", "app-server"), timeout=TIMEOUT) -> dict:
    with Child(command, timeout) as child:
        child.send({"id": 1, "method": "initialize",
                    "params": {"clientInfo": {"name": "kerd_capacity", "version": "1"}}})
        child.answer(1)
        child.send({"method": "initialized"})
        child.send({"id": 2, "method": "account/rateLimits/read"})
        return codex_windows(child.answer(2))


def codex_windows(result: dict) -> dict:
    limits = result.get("rateLimits")
    ordinary = isinstance(limits, dict) and limits.get("limitId") in (None, "codex")
    reached = result.get("ordinaryUsageAllowed") is False or ordinary and bool(
        limits.get("rateLimitReachedType") or limits.get("spendControlReached"))
    try:
        if not ordinary:
            raise Unread("codex gave no usage for its ordinary limit")
        found = codex_slots(limits)
    except Unread:
        if not reached:
            raise
        found = {}  # the limit is reached whatever the figures would have said
    return {**found, "reached": reached, "free_resets": free_resets(result.get("rateLimitResetCredits"))}


def codex_slots(limits: dict) -> dict:
    """Windows are told apart by their exact length: either slot can hold the week."""
    found = {}
    for slot in ("primary", "secondary"):
        window = limits.get(slot)
        if window is None:
            continue
        kind = {10080: "week", 300: "short"}.get(window.get("windowDurationMins")) \
            if isinstance(window, dict) and type(window.get("windowDurationMins")) is int else None
        if kind is None or kind in found:
            raise Unread("codex gave a usage window this script doesn't know")
        try:
            resets = dt.datetime.fromtimestamp(int(window.get("resetsAt")), dt.timezone.utc)
        except (TypeError, ValueError, OverflowError, OSError):
            raise Unread("codex gave a window with no usable reset time") from None
        found[kind] = (percent(window.get("usedPercent")), resets)
    if "week" not in found:
        raise Unread("codex gave no weekly figure")
    if "primary" in limits and "secondary" in limits:
        found.setdefault("short", None)  # given as empty: no short window. Left out, it stays unknown.
    return found


def free_resets(credits) -> list:
    """When each unused free reset runs out. Only shown; this script never uses one."""
    ends, listed = [], credits.get("credits") if isinstance(credits, dict) else None
    for credit in listed if isinstance(listed, list) else []:
        try:
            if credit["status"] == "available":
                ends.append(dt.datetime.fromtimestamp(int(credit["expiresAt"]), dt.timezone.utc))
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
    return ends


def read_gemini(command=("agy", "--no-server", "usage"), timeout=TIMEOUT) -> dict:
    # --no-server: otherwise agy may start a server that other sessions share, inside our group.
    with Child(command, timeout) as child:
        lines = []
        while (line := child.line()) is not None:
            lines.append(line)
        try:
            code = child.proc.wait(max(0.1, child.deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            raise Unread(f"{child.name} did not finish in time") from None
        if code:
            raise Unread(f"{child.name} usage failed (exit {code})")
        return gemini_windows("\n".join(lines))


def gemini_windows(text: str) -> dict:
    """agy prints what is left, one tab-separated row per window. Only the Gemini rows count."""
    found = {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.split("\t")] + ["", "", ""]
        kind = {"Weekly Limit Remaining": "week", "Five Hour Limit Remaining": "short"}.get(cells[1])
        if cells[0] != "Gemini Models" or not kind:
            continue
        left = re.fullmatch(r"(\d{1,3}(?:\.\d+)?)%", cells[2])
        if not left or kind in found:
            raise Unread("agy gave a usage row this script doesn't know")
        remaining = float(left[1])
        if 100.0 < remaining <= 110.0:
            remaining = 100.0
        used = 100.0 - percent(remaining)
        if not cells[3] and used:
            raise Unread("agy gave a used window with no reset time")
        found[kind] = (used, moment(cells[3]) if cells[3] else None)
    if set(found) != {"week", "short"}:
        raise Unread("agy gave no complete Gemini usage")
    return found


def read_claude(command=("claude", "-p", "/usage", "--output-format", "json", "--no-session-persistence",
                         "--settings", '{"disableAllHooks":true}'),
                timeout=TIMEOUT) -> dict:
    with Child(command, timeout) as child:
        child.proc.stdin.close()
        lines = []
        while (line := child.line()) is not None:
            lines.append(line)
        try:
            code = child.proc.wait(max(0.1, child.deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            raise Unread(f"{child.name} did not finish in time") from None
        if code:
            raise Unread(f"{child.name} usage failed (exit {code})")
        try:
            reply = json.loads("\n".join(lines))
        except ValueError:
            raise Unread("claude gave no JSON usage answer") from None
        if not isinstance(reply, dict) or reply.get("is_error") is not False or reply.get("subtype") != "success":
            raise Unread("claude refused the usage request")
        turns = reply.get("num_turns")
        if type(turns) is not int or turns != 0:
            raise Unread("claude did not report zero turns for usage")
        result = reply.get("result")
        if not isinstance(result, str):
            raise Unread("claude gave no usage text")
        return claude_windows(result, dt.datetime.now(dt.timezone.utc))


def claude_windows(text: str, now: dt.datetime) -> dict:
    opening = "You are currently using your subscription to power your Claude Code usage"
    heading = "What's contributing to your usage?"
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    start = lines.index(opening) + 1 if opening in lines else 0
    end = next((index for index in range(start, len(lines)) if lines[index] == heading), len(lines))
    complete = start > 0 and end < len(lines)
    found, models = {}, {}
    for line in lines[start:end]:
        weekly = re.match(r"Current week \(([^()]+)\)", line)
        if line.startswith("Current session"):
            label, kind = "Current session", "short"
        elif weekly and weekly[1] == "all models":
            label, kind = weekly[0], "week"
        elif weekly:
            name = weekly[1]
            try:
                if name in models:
                    raise Unread("claude gave a duplicate model week")
                models[name] = claude_window(line, weekly[0], now)
            except Unread:
                complete = False
                models[name] = None
            continue
        else:
            complete = False
            continue
        if kind in found:
            raise Unread(f"claude gave a {label} line this script doesn't know")
        found[kind] = claude_window(line, label, now)
    if "week" not in found:
        raise Unread("claude gave no all-models weekly figure")
    if complete:
        found.setdefault("short", None)
    found["models"] = {name: window for name, window in models.items() if window is not None}
    return found


def claude_window(line: str, label: str, now: dt.datetime) -> tuple:
    match = re.fullmatch(r": (\d{1,3}(?:\.\d+)?)% used(?: · day \d+ of \d+)?(?: · resets (.+))?",
                         line[len(label):])
    if not match:
        raise Unread(f"claude gave a {label} line this script doesn't know")
    used = percent(float(match[1]))
    if not match[2] and used:
        raise Unread("claude gave a used window with no reset time")
    return used, claude_reset(match[2], now) if match[2] else None


def claude_reset(text: str, now: dt.datetime) -> dt.datetime:
    match = re.fullmatch(r"(?:([A-Z][a-z]{2}) ([0-9]{1,2}) at )?"
                         r"(1[0-2]|[1-9])(?::([0-5][0-9]))?(am|pm) \(([^()\s]+)\)", text)
    if not match:
        raise Unread("claude gave a reset time this script doesn't know")
    month, day, hour, minute, half, zone_name = match.groups()
    try:
        zone = ZoneInfo(zone_name)
        today = now.astimezone(zone).date()
        if month:
            # Validate the month and day in a leap year so Feb 29 remains possible.
            date = dt.date(2000, "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split().index(month) + 1, int(day))
            dates = (date.replace(year=year) for year in range(today.year, dt.MAXYEAR + 1)
                     if (date.month, date.day) != (2, 29) or calendar.isleap(year))
        else:
            dates = (today + dt.timedelta(days=offset) for offset in range(3))
        time_of_day = dt.time(int(hour) % 12 + (12 if half == "pm" else 0), int(minute or 0))
        for date in dates:
            local = dt.datetime.combine(date, time_of_day, zone)
            # Test both sides of a repeated hour and skip wall times that never occur.
            for fold in (0, 1):
                reset = local.replace(fold=fold).astimezone(dt.timezone.utc)
                if reset > now and reset.astimezone(zone).replace(tzinfo=None) == local.replace(tzinfo=None):
                    return reset
    except (ValueError, ZoneInfoNotFoundError, OverflowError):
        pass
    raise Unread("claude gave no usable reset time")


def given_window(name, pair) -> tuple:
    try:
        used = float(pair[0].strip().rstrip("%"))
    except ValueError:
        raise Unread(f"{name} was not a percentage") from None
    return percent(used), moment(pair[1])


def given_claude(week, short) -> dict:
    found = {"week": given_window("Claude's weekly figure", week)}
    if short:
        found["short"] = given_window("Claude's short figure", short)
    return found  # without a short figure the key is absent, which reads as unknown


# ------------------------------------------------------------------ what it means

def current(window, length, now) -> tuple:
    """(percent left, time to the reset), refusing a figure from a window that is over or impossible."""
    used, resets = window
    if resets is None:  # not started: all of it is ahead
        return 100.0 - used, length
    if resets <= now:
        raise Unread("a window has reset since the figure was taken")
    if resets - now > length + SLACK:
        raise Unread("a reset time was further away than its window is long")
    return 100.0 - used, resets - now


def assess(provider, windows, size, now) -> dict:
    try:
        left, week_to_go = current(windows["week"], WEEK, now)
    except (KeyError, Unread):
        if not windows.get("reached"):
            raise
        return {"provider": provider, "now": "wait", "why": REACHED, "plan_size": size}
    # Rounded so that exactly level is level, not a hair below it.
    ahead = round(left - min(100.0, 100 * week_to_go / WEEK), 9) + 0.0
    row = {"provider": provider, "now": "yes", "why": "", "plan_size": size,
           "week_left": round(left, 1), "week_resets": stamp(windows["week"][1]),
           "ahead": round(ahead, 1), "ahead_units": None if size is None else round(ahead / 100 * size, 3),
           "short": "unknown", "short_left": None, "short_resets": None,
           "free_reset_until": stamp(min((end for end in windows.get("free_resets", ()) if end > now),
                                         default=None))}
    short_left = short_to_go = None
    if windows.get("short"):
        try:
            short_left, short_to_go = current(windows["short"], SHORT, now)
            row.update(short="read", short_left=round(short_left, 1), short_resets=stamp(windows["short"][1]))
        except Unread as error:
            row["why"] = str(error)
    elif "short" in windows:
        row["short"] = "none"
    if "models" in windows:
        row["models"] = []
        for name, window in windows["models"].items():
            try:
                model_left, _ = current(window, WEEK, now)
            except Unread:
                continue
            row["models"].append({"name": name, "left": model_left, "resets": stamp(window[1])})

    def say(verdict, why):
        row.update(now=verdict, why=why)
        return row

    if windows.get("reached"):
        return say("wait", REACHED)
    if left < GONE:
        return say("wait", "the week is nearly gone")
    if short_left is not None and short_left < GONE:
        return say("wait", "the short window is nearly gone")
    if row["short"] == "unknown":
        return say("unknown", row["why"] or "the short window was not given")
    if short_left is not None and short_left < LOW:
        return say("small only", "the short window is low")
    if ahead < 0:
        return say("save", "the week is being used faster than it passes")
    if short_left is not None and windows["short"][1] and short_to_go <= SOON:
        return say("use first", "the short window resets within the hour")
    return say("yes", "ahead of its week" if ahead > 0 else "level with its week")


def stamp(when):
    return when.isoformat() if when else None


def gather(readers: dict, sizes: dict, clock) -> list:
    """Every provider's row, best room first. One that fails is unknown and stops no other."""
    def read(provider):
        try:
            return readers[provider]()
        except Unread as error:
            return error

    with ThreadPoolExecutor(len(PROVIDERS)) as pool:
        found = dict(zip(PROVIDERS, pool.map(read, PROVIDERS)))
    now, rows = clock(), []  # judged once, after the last answer, so none has gone stale waiting
    for provider in PROVIDERS:
        try:
            if isinstance(found[provider], Unread):
                raise found[provider]
            rows.append(assess(provider, found[provider], sizes[provider], now))
        except Unread as error:
            rows.append({"provider": provider, "now": "unknown", "why": str(error), "plan_size": sizes[provider]})
    sized = all(sizes.values())
    return sorted(rows, key=lambda row: (
        ORDER.index(row["now"]), -(row.get("ahead_units" if sized else "ahead") or 0),
        -(row.get("week_left") or 0) * (row["plan_size"] if sized else 1)))


# ------------------------------------------------------------------ settings and output

def plan_sizes(path: Path, given) -> dict:
    pairs = [item.partition("=")[::2] for item in given or []]
    if {name for name, _ in pairs} < set(PROVIDERS) and path.exists():
        try:
            pairs = [*json.loads(path.read_text(encoding="utf-8")).get("plans", {}).items(), *pairs]
        except (OSError, ValueError, AttributeError):
            raise SystemExit(f"capacity: {path} could not be read; fix it, or give all three sizes "
                             "with --plan") from None
    sizes = dict.fromkeys(PROVIDERS)
    for name, value in pairs:
        try:
            number = 0.0 if isinstance(value, bool) else float(value)
        except (TypeError, ValueError, OverflowError):
            number = 0.0
        if name not in sizes or not 0 < number <= MAX_SIZE:
            raise SystemExit(f"capacity: plan {name}={value} is not a known provider and a size "
                             f"above 0, up to {MAX_SIZE}")
        sizes[name] = number
    return sizes


def table(rows: list) -> str:
    def local(text):
        return dt.datetime.fromisoformat(text).astimezone().strftime("%a %H:%M") if text else "not started"

    lines = ["| Provider | Send work now? | Week left | Against the week | Short window left |", "|---|---|---|---|---|"]
    notes = []
    for row in rows:
        name = row["provider"].capitalize() + (f" ({row['plan_size']:g}x)" if row["plan_size"] else "")
        verdict = row["now"] + (f": {row['why']}" if row["why"] else "")
        if "week_left" not in row:
            lines.append(f"| {name} | {verdict} | | | |")
            continue
        short = f"{row['short_left']:g}%, resets {local(row['short_resets'])}" if row["short"] == "read" \
            else {"none": "none on this plan"}.get(row["short"], "unknown")
        lines.append(f"| {name} | {verdict} | {row['week_left']:g}%, resets {local(row['week_resets'])} "
                     f"| {row['ahead']:+.1f} points | {short} |")
        if row["free_reset_until"]:
            notes.append(f"{row['provider'].capitalize()} has an unused free reset, until "
                         f"{local(row['free_reset_until'])}. Using it is the person's choice.")
        for model in row.get("models", ()):
            if model["left"] < GONE:
                notes.append(f"Claude's {model['name']} week is nearly gone "
                             f"({model['left']:g}% left, resets {local(model['resets'])}).")
    if not all(row["plan_size"] for row in rows):
        notes.append(f"Plan sizes are not all set ({CONFIG}), so providers are compared by percent only.")
    return "\n".join(lines + ([""] + notes if notes else []))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for name in ("--claude-week", "--claude-short"):
        parser.add_argument(name, nargs=2, metavar=("USED", "RESETS"), help="percent used, and an ISO 8601 reset time")
    parser.add_argument("--plan", action="append", metavar="NAME=SIZE")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.claude_short and not args.claude_week:
        parser.error("--claude-short requires --claude-week")
    sizes = plan_sizes(Path(CONFIG).expanduser(), args.plan)
    signal.signal(signal.SIGTERM, stop)
    claude = (lambda: given_claude(args.claude_week, args.claude_short)) if args.claude_week else read_claude
    rows = gather({"claude": claude, "codex": read_codex, "gemini": read_gemini}, sizes,
                  lambda: dt.datetime.now(dt.timezone.utc))
    print(json.dumps(rows, indent=2, allow_nan=False) if args.json else table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
