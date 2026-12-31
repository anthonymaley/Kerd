#!/bin/bash
# Kerd context reading (UserPromptSubmit, PostToolUse and PreToolUse)
# Tells the session how many tokens its last request carried, read from its
# own transcript: the last main-conversation reply's input + cache tokens, the
# formula Claude Code's status line uses for context usage. It reports a
# token count, and claims no percentage. When Claude Code's settings say it will compact this
# chat early, the line adds where, and the earlier point at which Conductor
# starts fresh. In a project with Kerd's records the line also says what to do
# past two points of the size limit Claude Code reports: half (finish, save, move
# to a fresh session) and 70% (move now, with what is open written down).
#   $1 = prompt : each prompt once an earlier main-conversation reply has
#                 usage to count, plain-text stdout (added to context);
#                 silent before the first reply of a fresh conversation.
#   $1 = tool   : after tool calls, at most every 5 minutes or 50,000 tokens,
#                 as PostToolUse additionalContext; the transcript is read at
#                 most once every five seconds: a chat reading large files can pass both
#                 points within a minute (trial, 2026-12-31).
#   $1 = gate   : before every tool call: past the second point only saving, messages,
#                 questions and the move are let through, so a chat always keeps room to
#                 save. A safety net, not a lock: a command is judged by the programs it
#                 names. Never refuses a helper's own calls, or anything when a fact is
#                 missing.
# KERD_CONTEXT_WINDOW sets a smaller limit, to try this without filling a chat.
# Read-only on the transcript and on Claude Code's settings. Writes one small file per session under $TMPDIR; if it cannot, it stays silent rather than repeat itself. Also
# records the event's permission mode beside it (<session>.mode) for the chat roll.
# Silent on any failure: a hook must go quiet, never crash.
set -uo pipefail

mode="${1:-prompt}"
command -v python3 >/dev/null 2>&1 || exit 0

# The hook event arrives on stdin and goes straight to Python on stdin: a large
# tool event must never pass through the environment or an argument list.
read -r -d '' KERD_PY <<'PY'
import glob, json, os, re, shlex, stat, sys, time

mode = sys.argv[1]
try:
    hook = json.load(sys.stdin)
except Exception:
    sys.exit(0)
if not isinstance(hook, dict) or hook.get("agent_id"):   # subagents: stay quiet
    sys.exit(0)

# What a chat past its last point may still do. Everything else waits for the fresh session.
SAVING = {"Read", "Edit", "MultiEdit", "Write", "NotebookEdit", "Grep", "Glob", "ToolSearch", "AskUserQuestion",
          "SendMessage", "ListAgents", "ExitPlanMode", "ExitWorktree", "TodoWrite", "KillShell", "BashOutput",
          "CronList", "CronDelete", "PushNotification", "EndConversation"}
PROGRAMS = {"git", "cd", "pwd", "date", "ls", "cat", "head", "tail", "wc", "grep", "rg", "sed", "awk", "stat", "find",
            "diff", "echo", "printf", "test", "[", "true", "mkdir", "cp", "ps", "kill", "sort", "cut", "tr", "uniq", "shasum",
            "mktemp", "rm"}

def verb(words):                       # the subcommand: the first word that is no option or --project's value
    words = iter(words)
    for word in words:
        if word == "--project":
            next(words, None)
        elif not word.startswith("-"):
            return word

def saves(command):
    command = re.sub(r"\d?>&\d|&>", " ", command)     # 2>&1 is no second command
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|")
        lexer.whitespace_split, lexer.commenters = True, ""
        words = list(lexer)
    except ValueError:                  # a form this can't split, such as a here-document: judge its first program
        words = command.split()[:3]
    parts = [[]]
    for word in words:
        if word.strip(";&|"):
            parts[-1].append(word)
        else:
            parts.append([])
    for part in parts:
        while part and re.match(r"[A-Za-z_][A-Za-z0-9_]*=", part[0]):
            part = part[1:]
        if not part or os.path.basename(part[0]) in PROGRAMS:
            continue
        script = part[1] if re.match(r"python[\d.]*$", os.path.basename(part[0])) and len(part) > 1 else ""
        kerds = re.search(r"/skills/(switch|conductor|agent)/scripts/(\w+)\.py$", script)
        if not kerds or (kerds[2] in ("agent", "jobs", "ask", "plan_run") and verb(part[2:]) in ("start", "run")):
            return False                # another program, or Kerd starting a job
    return True

def allowed(tool, given):
    if tool == "Bash":
        return not given.get("run_in_background") and saves(str(given.get("command") or ""))
    if tool == "Skill":
        return str(given.get("skill") or "").startswith("kerd:")
    return tool in SAVING or tool.startswith("Task") and tool != "Task" or tool.startswith("mcp__overtone__")

if mode == "gate":
    given = hook.get("tool_input")
    if allowed(str(hook.get("tool_name") or ""), given if isinstance(given, dict) else {}):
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
window, window_model = 0, "-"
try:
    saved = open(state).read().split()
    if len(saved) > 5:
        window, window_model = int(saved[4]), saved[5]
    fields = [int(x) for x in saved[:4]]
    reported_at, reported_tokens = fields[0], fields[1]
    scanned_at = fields[2] if len(fields) > 2 else fields[0]
    shown = fields[3] if len(fields) > 3 else 0
except Exception:
    pass

def plain(model):
    return re.sub(r"(\[[^\]]*\]|-\d{8})+$", "", model) if isinstance(model, str) else ""

# The size limit, as Claude Code reports it on tool events. Prompts don't carry it, so the last one is
# kept with its model; after a model change it does not count until the new model's first tool call.
told = (hook.get("context_window") or {}).get("context_window_size") if isinstance(hook.get("context_window"), dict) else None
if isinstance(told, int) and not isinstance(told, bool) and told > 0 and plain(hook.get("model")):
    changed = (window, window_model) != (told, plain(hook["model"]))
    if changed:
        reported_tokens = 0             # another limit: say again where the chat stands
    window, window_model = told, plain(hook["model"])
else:
    changed = False
if mode == "tool" and now - scanned_at < 5 and not changed:    # read the transcript at most every five seconds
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
    model = plain(model)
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
# The two points of the chat's own limit; 0 when the limit is not known for this model, or this is not
# a project with Kerd's records. A compaction point below them brings both forward.
project = os.environ.get("CLAUDE_PROJECT_DIR") or hook.get("cwd") or ""
kerd = bool(project) and (glob.glob(os.path.join(glob.escape(project), "kivna", "sessions", "[0-9]*.md"))
                          or os.path.isfile(os.path.join(project, "kivna", "vault.json")))
limit = window if kerd and window_model == plain(model) else 0
trial = os.environ.get("KERD_CONTEXT_WINDOW", "")
if limit and trial.isdigit() and int(trial) > 0:
    limit = min(limit, int(trial))
# At 967k and above half the window always comes first, so there is nothing to add.
fresh = point * 8 // 10 // 1000 * 1000 if point and point < 967_000 else None
first, second = limit // 2, limit * 7 // 10
if limit and fresh:
    first, second = min(first, fresh), min(second, point * 9 // 10)
if mode == "gate":
    if not second or tokens <= second:
        sys.exit(0)
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": (
            f"Kerd: this chat holds {tokens:,} of {limit:,} tokens, so only saving, messages and the move to a fresh "
            "session go through now. This is Kerd's limit, not the person's refusal; don't look for another way to do it. "
            "Write down where the work stands, every running job, unanswered message and open question; commit that file "
            "with git; then move with /kerd:switch roll, as Switch's guide says under \"Told to move\". The fresh session "
            "does this call.")}}))
    sys.exit(0)
# `shown` is the figure in the newest line this session was given, 0 for none. Two things are said at
# the next look instead of waiting: the chat is newly past the figure, or it is past a figure it was
# given that has since changed or gone. An unknown point changes nothing by itself.
reported_tokens = min(reported_tokens, tokens)      # the chat shrank: measure from there
crossed = bool(fresh) and tokens > fresh and (shown != fresh or reported_tokens <= fresh)
crossed = crossed or any(p and reported_tokens <= p < tokens for p in (first, second))
outdated = point is not None and 0 < shown < tokens and shown != fresh
report = crossed or outdated or mode != "tool" or now - reported_at >= 300 or tokens - reported_tokens >= 50_000
if report:
    reported_at, reported_tokens, shown = now, tokens, fresh or 0
try:
    os.makedirs(state_dir, exist_ok=True)
    with open(state, "w") as f:
        f.write(f"{reported_at} {reported_tokens} {now} {shown} {window} {window_model}\n")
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
if second and tokens > second:
    line += (f" MOVE NOW: this chat is past {second:,} tokens, Kerd's last point before its limit. Start nothing new. Write down every running job, "
             "unanswered message and open question, save, and move to a fresh session with /kerd:switch roll. "
             "Don't wait for jobs or answers. Kerd refuses everything else from here.")
elif first and tokens > first:
    line += (f" TIME TO MOVE: this chat is past {first:,} tokens, where Kerd asks for a fresh session. Take on nothing new; finish or park what "
             "is running, save, and move to a fresh session with /kerd:switch roll.")
if mode == "tool":
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse", "additionalContext": line}}))
else:
    print(line)
PY

python3 -c "$KERD_PY" "$mode" 2>/dev/null || true
exit 0
