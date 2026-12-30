#!/bin/bash
# Kerd context reading (UserPromptSubmit and PostToolUse)
# Tells the session how many tokens its last request carried, read from its
# own transcript: the last main-conversation reply's input + cache tokens, the
# formula Claude Code's status line uses for context usage. It reports a
# token count: these hook inputs carry no window size, so no capacity or
# percentage is claimed. When Claude Code's settings say it will compact this
# chat early, the line adds where, and the earlier point at which Conductor
# starts fresh.
#   $1 = prompt : each prompt once an earlier main-conversation reply has
#                 usage to count, plain-text stdout (added to context);
#                 silent before the first reply of a fresh conversation.
#   $1 = tool   : after tool calls, at most every 5 minutes or 50,000 tokens,
#                 as PostToolUse additionalContext; the transcript is read at
#                 most once a minute.
# Read-only on the transcript and on Claude Code's settings. Writes one small throttle file per session under $TMPDIR; if it cannot, it stays silent rather than repeat itself. Also
# records the event's permission mode beside it (<session>.mode) for the chat roll.
# Silent on any failure: a hook must go quiet, never crash.
set -uo pipefail

mode="${1:-prompt}"
command -v python3 >/dev/null 2>&1 || exit 0

# The hook event arrives on stdin and goes straight to Python on stdin: a large
# tool event must never pass through the environment or an argument list.
read -r -d '' KERD_PY <<'PY'
import json, os, re, stat, sys, time

mode = sys.argv[1]
try:
    hook = json.load(sys.stdin)
except Exception:
    sys.exit(0)
if not isinstance(hook, dict) or hook.get("agent_id"):   # subagents: stay quiet
    sys.exit(0)
path, sid = hook.get("transcript_path"), hook.get("session_id")
if not path or not sid or not os.path.isfile(path):
    sys.exit(0)

state_dir = os.path.join(os.environ.get("TMPDIR") or "/tmp", "kerd-context")
state = os.path.join(state_dir, "".join(c for c in sid if c.isalnum() or c == "-"))
now = int(time.time())
# The current permission mode, as the host reports it on this event, for Switch's chat roll:
# it restarts the session with the mode in force when it rolled. Written on every event,
# unthrottled; a failure only means the roll refuses.
if hook.get("permission_mode"):
    try:
        import tempfile
        os.makedirs(state_dir, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=state_dir, prefix=".mode-")   # one per hook: they can run at once
        with os.fdopen(fd, "w") as f:
            json.dump({"mode": hook["permission_mode"], "at": time.time()}, f)
        os.replace(tmp, state + ".mode")
    except Exception:
        pass
reported_at, reported_tokens, scanned_at, shown = 0, 0, 0, 0
try:
    fields = [int(x) for x in open(state).read().split()[:4]]
    reported_at, reported_tokens = fields[0], fields[1]
    scanned_at = fields[2] if len(fields) > 2 else fields[0]
    shown = fields[3] if len(fields) > 3 else 0
except Exception:
    pass
if mode == "tool" and now - scanned_at < 60:    # read the transcript at most once a minute
    sys.exit(0)

def last_reading(path):
    # The last reply sits near the end; widen the tail only if one huge
    # trailing record hides it.
    with open(path, "rb") as f:
        f.seek(0, 2)
        size = f.tell()
        for span in (4_000_000, 32_000_000):
            f.seek(max(0, size - span))
            for raw in reversed(f.read().splitlines()):
                try:
                    entry = json.loads(raw)
                except Exception:
                    continue
                if entry.get("type") != "assistant" or entry.get("isSidechain"):
                    continue
                usage = (entry.get("message") or {}).get("usage")
                if usage:
                    return sum(int(usage.get(k) or 0) for k in
                               ("input_tokens", "cache_read_input_tokens",
                                "cache_creation_input_tokens")), entry["message"].get("model")
            if span >= size:
                break
    return None, None

def settings(path):
    # A missing file sets nothing. One that can't be reached, read or parsed raises: unknown, never "off".
    # The opened file itself is checked, without waiting: a pipe or a huge file must not hold up a prompt.
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except FileNotFoundError:
        while path != os.path.dirname(path):
            if os.path.islink(path) and not os.path.exists(path):
                raise                   # a link, here or above, whose target is gone: unknown
            path = os.path.dirname(path)
        return {}
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(path)
        raw = f.read(1_000_001)
    data = json.loads(raw) if len(raw) <= 1_000_000 else None
    if not isinstance(data, dict):
        raise ValueError(path)
    return data

def on(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")

def compaction_point(model, files):
    # Where Claude Code compacts, in tokens; 0 when auto-compact is off; None when not known.
    # From code.claude.com/docs/en/model-config (2026-12-30): a window of 400k compacts at about
    # 367k and 1M at about 967k, so about 33k below it; unset means 400k on current 1M models.
    # Not visible here: --autocompact, and settings an organization sends from its server.
    for data in files:
        if isinstance(data.get("autoCompactEnabled"), bool):
            if not data["autoCompactEnabled"]:
                return 0
            break
    size = None
    raw = os.environ.get("CLAUDE_CODE_AUTO_COMPACT_WINDOW", "").strip().lower()
    unit = re.fullmatch(r"(\d+)([km]?)", raw)
    if unit:
        size = max(100_000, int(unit[1]) * {"": 1, "k": 1_000, "m": 1_000_000}[unit[2]])
    for data in files if size is None else ():
        own = (data.get("modelSettings") or {}).get(model) or {}
        size = own.get("autoCompactWindow", data.get("autoCompactWindow"))
        if size is not None:
            break
    percent = os.environ.get("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", "").strip()
    percent = int(percent) if percent.isdigit() and 1 <= int(percent) <= 100 else None
    if size is None or size == "auto":
        known = re.match(r"claude-(?:(?:opus|sonnet|haiku|fable)-(?:[5-9]|\d\d)(?!\d)|opus-4-[78](?!\d))", model)
        if not known:
            return None
        size = 200_000 if on("CLAUDE_CODE_DISABLE_1M_CONTEXT") else 1_000_000 if percent else 400_000
    if not isinstance(size, int) or isinstance(size, bool) or size < 100_000:
        return None
    if on("CLAUDE_CODE_DISABLE_1M_CONTEXT"):
        size = min(size, 200_000)
    return min(size - 33_000, size * percent // 100 if percent else size)

def compaction(model):
    # This chat's point, from the settings files in Claude Code's own order.
    if not isinstance(model, str) or not model.startswith("claude-"):
        return None
    if on("DISABLE_COMPACT") or on("DISABLE_AUTO_COMPACT"):
        return 0                        # no file can change that, so none is read
    model = re.sub(r"(\[[^\]]*\]|-\d{8})+$", "", model)
    config = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    project = os.environ.get("CLAUDE_PROJECT_DIR") or hook.get("cwd")
    paths = ["/Library/Application Support/ClaudeCode/managed-settings.json",
             "/etc/claude-code/managed-settings.json"]
    if project:
        paths += [os.path.join(project, ".claude", name) for name in ("settings.local.json", "settings.json")]
    return compaction_point(model, [settings(p) for p in paths + [os.path.join(config, "settings.json")]])

tokens, model = last_reading(path)
if not tokens:
    sys.exit(0)

try:
    point = compaction(model)
except Exception:                       # unreadable settings: the reading alone, no claim
    point = None
# At 967k and above half the window always comes first, so there is nothing to add.
fresh = point * 8 // 10 // 1000 * 1000 if point and point < 967_000 else None
# `shown` is the figure in the newest line this session was given, 0 for none. Two things are said at
# the next look instead of waiting: the chat is newly past the figure, or it is past a figure it was
# given that has since changed or gone. An unknown point changes nothing by itself.
reported_tokens = min(reported_tokens, tokens)      # the chat shrank: measure from there
crossed = bool(fresh) and tokens > fresh and (shown != fresh or reported_tokens <= fresh)
outdated = point is not None and 0 < shown < tokens and shown != fresh
report = crossed or outdated or mode != "tool" or now - reported_at >= 300 or tokens - reported_tokens >= 50_000
if report:
    reported_at, reported_tokens, shown = now, tokens, fresh or 0
try:
    os.makedirs(state_dir, exist_ok=True)
    with open(state, "w") as f:
        f.write(f"{reported_at} {reported_tokens} {now} {shown}\n")
except Exception:
    if mode == "tool":      # no throttle memory: stay silent rather than repeat
        sys.exit(0)
if not report:
    sys.exit(0)

line = (f"Context: {tokens:,} tokens in the last request "
        f"(Kerd reading, {time.strftime('%H:%M')}).")
if fresh:
    line += (f" By the settings on this computer, Claude Code compacts this chat at about {point:,}: "
             f"Conductor starts fresh past {fresh:,}.")
if mode == "tool":
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse", "additionalContext": line}}))
else:
    print(line)
PY

python3 -c "$KERD_PY" "$mode" 2>/dev/null || true
exit 0
