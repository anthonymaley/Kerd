#!/bin/bash
# Kerd hooks test harness
#
# Exercises the session hooks (session-start.sh, skill-complete.sh, context-reading.sh)
# against the failure classes that have actually bitten us:
#
#   - Path resolution: the hook must degrade SILENTLY (exit 0, no stderr) when
#     CLAUDE_PROJECT_DIR is unset or empty — i.e. when the ${CLAUDE_PLUGIN_ROOT}/
#     env-var wiring did not resolve. This is the v0.29.1 regression class: a
#     hook that crashes instead of staying quiet leaks errors into every session.
#   - Missing-file branches: no .git, no kivna/, no TODO.md, no .active-modes.
#   - Behind-remote branch: local HEAD behind its upstream tracking ref.
#   - SessionStart staleness report: last-session date + interrupted mode output.
#
# Pure bash 3.2 (macOS system bash). No external deps beyond git and coreutils.
# Run:  bash tests/hooks_test.sh
# Exit: 0 if all green, 1 if any test fails.

# Test and helper functions are dispatched indirectly (see the runner at the
# bottom: `declare -F | grep '^test_'`), so shellcheck's static "never invoked"
# check can't see the calls. The directive must precede the first command to
# apply file-wide.
# shellcheck disable=SC2329
set -uo pipefail   # NOT -e: we run every test and tally failures.

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$SCRIPT_DIR/.." && pwd)
HOOKS="$REPO/hooks"

PASS=0
FAIL=0
FAILURES=""   # newline-separated "name: reason"

# Deterministic, config-free git so tests don't depend on the user's ~/.gitconfig.
export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.com
export GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.com
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null

# --- assertion helpers -------------------------------------------------------
# Each test sets TNAME, then calls assertions. A failed assertion records the
# reason and short-circuits the rest of that test via the `return 1` the caller
# propagates with `|| return`.

fail() {  # reason
  FAIL=$((FAIL + 1))
  FAILURES+="  ✗ $TNAME: $1"$'\n'
  printf '  \033[31m✗\033[0m %s\n     %s\n' "$TNAME" "$1"
  return 1
}

pass() {
  PASS=$((PASS + 1))
  printf '  \033[32m✓\033[0m %s\n' "$TNAME"
}

assert_exit() {  # expected actual
  [ "$1" = "$2" ] || fail "expected exit $1, got $2"
}

assert_empty() {  # value label
  [ -z "$1" ] || fail "$2 should be empty, got: $(printf '%q' "$1")"
}

assert_contains() {  # haystack needle
  case "$1" in
    *"$2"*) return 0 ;;
    *) fail "expected to contain «$2», got: $(printf '%q' "$1")" ;;
  esac
}

assert_matches() {  # value extended-regex label
  if printf '%s' "$1" | grep -Eq "$2"; then return 0; fi
  fail "$3: «$1» did not match /$2/"
}

# Run a hook with a given project dir and optional stdin; capture stdout, stderr,
# and exit code into globals OUT / ERR / RC. Pass project dir as $1 ("UNSET" to
# leave CLAUDE_PROJECT_DIR unset), hook filename as $2, optional stdin as $3.
run_hook() {  # projectdir hookfile [stdin]
  local pdir="$1" hook="$2" stdin="${3:-}"
  local errfile; errfile=$(mktemp)
  if [ "$pdir" = "UNSET" ]; then
    OUT=$(printf '%s' "$stdin" | env -u CLAUDE_PROJECT_DIR bash "$HOOKS/$hook" 2>"$errfile")
  else
    OUT=$(printf '%s' "$stdin" | CLAUDE_PROJECT_DIR="$pdir" bash "$HOOKS/$hook" 2>"$errfile")
  fi
  RC=$?
  ERR=$(cat "$errfile")
  rm -f "$errfile"
}

# Make a fresh temp dir that looks like a Kerd repo (git + kivna). Echoes path.
make_kerd_repo() {
  local d; d=$(mktemp -d)
  ( cd "$d" && git init -q && mkdir kivna && git commit -q --allow-empty -m init ) >/dev/null 2>&1
  echo "$d"
}

# --- path-resolution tests (the v0.29.1 regression class) --------------------

test_session_start_unset_projectdir_is_silent() {
  TNAME="session-start: unset CLAUDE_PROJECT_DIR exits silently"
  run_hook UNSET session-start.sh
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  assert_empty "$ERR" stderr || return
  pass
}

test_session_start_empty_projectdir_is_silent() {
  TNAME="session-start: empty CLAUDE_PROJECT_DIR exits silently"
  run_hook "" session-start.sh
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  assert_empty "$ERR" stderr || return
  pass
}

test_skill_complete_unset_projectdir_is_silent() {
  TNAME="skill-complete: unset CLAUDE_PROJECT_DIR exits silently"
  run_hook UNSET skill-complete.sh '{"tool_response":{"success":true}}'
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  assert_empty "$ERR" stderr || return
  pass
}

test_hooks_json_references_existing_executable_scripts() {
  # The plugin's auto-loaded hooks/hooks.json is the standard mechanism: every
  # ${CLAUDE_PLUGIN_ROOT}/hooks/X.sh it names must resolve to a real, runnable
  # script. A wrong path means the hook silently never runs — exactly the class
  # of bug that left hooks dead under the old version-pinned wiring.
  TNAME="hooks.json: every referenced hook script exists and is executable"
  local tmpl="$HOOKS/hooks.json" refs missing=""
  # The literal ${CLAUDE_PLUGIN_ROOT}/ is the prefix we strip — not a var to expand.
  # shellcheck disable=SC2016
  refs=$(grep -oE '\$\{CLAUDE_PLUGIN_ROOT\}/hooks/[A-Za-z0-9._-]+\.sh' "$tmpl" \
           | sed 's#${CLAUDE_PLUGIN_ROOT}/##' | sort -u)
  [ -n "$refs" ] || { fail "no hook script references found in hooks.json"; return; }
  local rel
  while IFS= read -r rel; do
    [ -f "$REPO/$rel" ] || missing+="$rel(absent) "
    [ -x "$REPO/$rel" ] || missing+="$rel(not-exec) "
  done <<EOF
$refs
EOF
  assert_empty "$missing" "missing/non-exec scripts" || return
  pass
}

test_hooks_invokable_by_absolute_path() {
  # The recommended wiring uses an absolute path. A valid-but-non-Kerd dir must
  # still exit 0 silently (structure guards), proving absolute invocation works.
  TNAME="session-start: absolute-path invocation on non-Kerd dir is silent"
  local d; d=$(mktemp -d)
  OUT=$(CLAUDE_PROJECT_DIR="$d" bash "$HOOKS/session-start.sh" 2>/dev/null); RC=$?
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  pass
}

# --- missing-file branches ---------------------------------------------------

test_session_start_non_git_dir_silent() {
  TNAME="session-start: dir without .git exits silently"
  local d; d=$(mktemp -d)
  run_hook "$d" session-start.sh
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  pass
}

test_session_start_no_kivna_silent() {
  TNAME="session-start: git repo without kivna/ exits silently"
  local d; d=$(mktemp -d)
  ( cd "$d" && git init -q ) >/dev/null 2>&1
  run_hook "$d" session-start.sh
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  pass
}

test_session_start_no_todo_no_modes_silent() {
  TNAME="session-start: Kerd repo, no TODO/modes/remote -> silent"
  local d; d=$(make_kerd_repo)
  run_hook "$d" session-start.sh
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  pass
}

test_skill_complete_no_active_modes_silent() {
  TNAME="skill-complete: no .active-modes -> silent"
  local d; d=$(make_kerd_repo)
  run_hook "$d" skill-complete.sh '{"tool_input":{"skill":"kerd:conductor"},"tool_response":{"success":true}}'
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  pass
}

# --- behind-remote branch ----------------------------------------------------

test_session_start_behind_remote_reports() {
  # Offline 3-state setup: real remote at C, local tracking ref at B, local HEAD
  # at A. This is the only state where the hook's behind-detection fires: the
  # dry-run shows '->' (C is fetchable) AND HEAD..@{u} > 0 (HEAD behind B).
  TNAME="session-start: behind upstream -> reports + suggests switch in"
  local base remote up clone
  base=$(mktemp -d); remote="$base/remote.git"; up="$base/up"; clone="$base/clone"
  git init --bare -q "$remote"
  # `git init --bare` points HEAD at refs/heads/master while this fixture works
  # on `main`, so a clone lands on an unborn master with NO upstream — @{u} then
  # fails, behind_count falls back to 0, and the hook correctly says nothing.
  # The test read as an environment problem for that reason; it was the fixture
  # never building the state it describes. symbolic-ref rather than `init -b`,
  # which needs git >= 2.28.
  git -C "$remote" symbolic-ref HEAD refs/heads/main
  git clone -q "$remote" "$up" 2>/dev/null
  ( cd "$up" && git checkout -q -b main && echo A >f && git add f && git commit -qm A && git push -q -u origin main ) >/dev/null 2>&1
  git clone -q "$remote" "$clone" 2>/dev/null
  ( cd "$up" && echo B >f && git commit -qam B && git push -q ) >/dev/null 2>&1
  ( cd "$clone" && git fetch -q ) >/dev/null 2>&1          # tracking ref -> B, HEAD stays A
  ( cd "$up" && echo C >f && git commit -qam C && git push -q ) >/dev/null 2>&1
  mkdir "$clone/kivna"
  run_hook "$clone" session-start.sh
  rm -rf "$base"
  assert_exit 0 "$RC" || return
  assert_matches "$OUT" 'behind remote \([0-9]+ commits\)' "behind message" || return
  assert_contains "$OUT" "Run /kerd:switch in" || return
  pass
}

# --- SessionStart staleness report -------------------------------------------

test_session_start_last_session_date() {
  TNAME="session-start: newest session log -> '📋 Last session: <date>'"
  local d; d=$(make_kerd_repo)
  mkdir -p "$d/kivna/sessions"
  printf '# Session 2026-06-20\n' >"$d/kivna/sessions/2026-06-20.md"
  printf '# Session 2026-06-25\n' >"$d/kivna/sessions/2026-06-25.md"
  run_hook "$d" session-start.sh
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_contains "$OUT" "Last session: 2026-06-25" || return
  # No remote, no mode -> no "switch in" suggestion appended.
  case "$OUT" in *"Run /kerd:switch in"*) fail "unexpected switch-in suggestion: $OUT"; return ;; esac
  pass
}

test_session_start_mode_interrupted() {
  TNAME="session-start: active mode -> 'mode interrupted' + suggestion"
  local d; d=$(make_kerd_repo)
  printf 'mode: greenfield (step 4 of 9)\n' >"$d/kivna/.active-modes"
  run_hook "$d" session-start.sh
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  # First/only message is capitalized by the report builder -> "Mode interrupted".
  assert_contains "$OUT" "Mode interrupted: greenfield (step 4 of 9)" || return
  assert_contains "$OUT" "Run /kerd:switch in" || return
  pass
}

test_session_start_combined_report() {
  TNAME="session-start: date + mode compose into one report line"
  local d; d=$(make_kerd_repo)
  mkdir -p "$d/kivna/sessions"
  printf '# Session 2026-06-25\n' >"$d/kivna/sessions/2026-06-25.md"
  printf 'mode: writing (step 2 of 5)\n' >"$d/kivna/.active-modes"
  run_hook "$d" session-start.sh
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_contains "$OUT" "📋 Last session: 2026-06-25" || return
  assert_contains "$OUT" "mode interrupted: writing (step 2 of 5)" || return
  pass
}

# --- skill-complete progress -------------------------------------------------

# Shared .active-modes fixture: step 2 current, step 3 pending.
write_modes_fixture() {  # dir
  cat >"$1/kivna/.active-modes" <<'EOF'
mode: greenfield (step 2 of 9)
  instruction: focus on pricing
1: /kerd:switch in | load context [done]
2: /kerd:conductor orient | frame the work [current]
3: /kerd:brainstorm | explore options [pending]
EOF
}

test_skill_complete_matching_step_reports_progress() {
  TNAME="skill-complete: completed skill matches current step -> progress"
  local d; d=$(make_kerd_repo)
  write_modes_fixture "$d"
  run_hook "$d" skill-complete.sh \
    '{"tool_input":{"skill":"kerd:conductor","args":"orient"},"tool_response":{"success":true}}'
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_contains "$OUT" "Step complete: /kerd:conductor orient" || return
  assert_contains "$OUT" "Instruction: focus on pricing" || return
  # next_skill keeps its leading slash (unlike current_command, which strips it).
  assert_contains "$OUT" "Next: step 3 — /kerd:brainstorm (explore options)" || return
  pass
}

test_skill_complete_nonmatching_step_silent() {
  TNAME="skill-complete: skill != current step -> silent"
  local d; d=$(make_kerd_repo)
  write_modes_fixture "$d"
  run_hook "$d" skill-complete.sh \
    '{"tool_input":{"skill":"kerd:slainte"},"tool_response":{"success":true}}'
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  pass
}

test_skill_complete_unsuccessful_skill_silent() {
  TNAME="skill-complete: success=false -> silent"
  local d; d=$(make_kerd_repo)
  write_modes_fixture "$d"
  run_hook "$d" skill-complete.sh \
    '{"tool_input":{"skill":"kerd:conductor","args":"orient"},"tool_response":{"success":false}}'
  rm -rf "$d"
  assert_exit 0 "$RC" || return
  assert_empty "$OUT" stdout || return
  pass
}

# --- lint gate ---------------------------------------------------------------

test_shellcheck_clean() {
  TNAME="shellcheck: all hook scripts clean"
  if ! command -v shellcheck >/dev/null 2>&1; then
    printf '  \033[33m-\033[0m %s (shellcheck not installed — skipped)\n' "$TNAME"
    return 0
  fi
  local out
  out=$(shellcheck "$HOOKS/session-start.sh" "$HOOKS/skill-complete.sh" "$HOOKS/context-reading.sh" 2>&1)
  if [ -n "$out" ]; then
    fail "shellcheck reported issues:"$'\n'"$out"
    return
  fi
  pass
}

# --- context reading ----------------------------------------------------------

make_transcript() {  # echoes a transcript path whose last main reply used 120,500 tokens
  local f; f=$(mktemp)
  cat >"$f" <<'JSONL'
{"type":"assistant","message":{"usage":{"input_tokens":5,"cache_read_input_tokens":90000,"cache_creation_input_tokens":500}}}
{"type":"user","message":{"content":"hi"}}
{"type":"assistant","message":{"usage":{"input_tokens":10,"cache_read_input_tokens":120000,"cache_creation_input_tokens":490}}}
{"type":"assistant","isSidechain":true,"message":{"usage":{"input_tokens":1,"cache_read_input_tokens":999999}}}
JSONL
  echo "$f"
}

test_context_reading_prompt_reports_last_main_reply() {
  TNAME="context-reading: prompt prints the last main reply's tokens"
  local t tmp; t=$(make_transcript); tmp=$(mktemp -d)
  OUT=$(printf '{"session_id":"s1","transcript_path":"%s"}' "$t" | TMPDIR="$tmp" bash "$HOOKS/context-reading.sh" prompt 2>/dev/null); RC=$?
  rm -rf "$t" "$tmp"
  assert_exit 0 "$RC" || return
  assert_contains "$OUT" "Context: 120,500 tokens in the last request" || return
  pass
}

test_context_reading_tool_throttles_then_reports() {
  TNAME="context-reading: tool call throttled after a fresh reading, JSON otherwise"
  local t tmp in; t=$(make_transcript); tmp=$(mktemp -d)
  in=$(printf '{"session_id":"s2","transcript_path":"%s"}' "$t")
  OUT=$(printf '%s' "$in" | TMPDIR="$tmp" bash "$HOOKS/context-reading.sh" tool 2>/dev/null)
  assert_contains "$OUT" '"additionalContext": "Context: 120,500 tokens' || { rm -rf "$t" "$tmp"; return; }
  OUT=$(printf '%s' "$in" | TMPDIR="$tmp" bash "$HOOKS/context-reading.sh" tool 2>/dev/null)
  rm -rf "$t" "$tmp"
  assert_empty "$OUT" "second tool reading within five minutes" || return
  pass
}

test_context_reading_records_permission_mode_even_when_throttled() {
  TNAME="context-reading: every tool event records the host's permission mode for the chat roll"
  local t tmp in m1 m2; t=$(make_transcript); tmp=$(mktemp -d)
  in=$(printf '{"session_id":"s9","transcript_path":"%s","permission_mode":"acceptEdits"}' "$t")
  printf '%s' "$in" | TMPDIR="$tmp" bash "$HOOKS/context-reading.sh" tool >/dev/null 2>&1
  m1=$(cat "$tmp/kerd-context/s9.mode" 2>/dev/null)
  in=$(printf '{"session_id":"s9","transcript_path":"%s","permission_mode":"plan"}' "$t")
  printf '%s' "$in" | TMPDIR="$tmp" bash "$HOOKS/context-reading.sh" tool >/dev/null 2>&1
  m2=$(cat "$tmp/kerd-context/s9.mode" 2>/dev/null)
  rm -rf "$t" "$tmp"
  assert_contains "$m1" '"mode": "acceptEdits"' || return
  assert_contains "$m2" '"mode": "plan"' || return
  pass
}

test_context_reading_mode_survives_overlapping_hooks() {
  TNAME="context-reading: overlapping tool hooks leave one whole mode file"
  local t tmp i m; t=$(make_transcript); tmp=$(mktemp -d)
  for i in 1 2 3 4 5 6 7 8; do
    printf '{"session_id":"s10","transcript_path":"%s","permission_mode":"plan"}' "$t" \
      | TMPDIR="$tmp" bash "$HOOKS/context-reading.sh" tool >/dev/null 2>&1 &
  done
  wait
  m=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['mode'])" "$tmp/kerd-context/s10.mode" 2>&1)
  local left; left=$(find "$tmp/kerd-context" -name '.mode-*' | wc -l | tr -d ' ')
  rm -rf "$t" "$tmp"
  assert_contains "$m" "plan" || return
  assert_contains "$left" "0" || return
  pass
}

make_limit_project() { local d; d=$(make_kerd_repo); mkdir -p "$d/kivna/sessions"; echo log >"$d/kivna/sessions/2026-01-01.md"; echo "$d"; }

# The size limit and what to do about it. $1 tokens, $2 mode, $3 extra event fields; uses $LT (TMPDIR) and $LP (project).
limit_event() {
  local t="$LT/transcript.jsonl"
  printf '{"type":"assistant","message":{"model":"claude-opus-5-6","usage":{"input_tokens":%s}}}\n' "$1" >"$t"
  printf '{"session_id":"L1","transcript_path":"%s","cwd":"%s"%s}' "$t" "$LP" "$3" \
    | env -u CLAUDE_PROJECT_DIR -u KERD_CONTEXT_WINDOW TMPDIR="$LT" HOME="$LT" DISABLE_AUTO_COMPACT="${LC-1}" \
      bash "$HOOKS/context-reading.sh" "$2" 2>&1
}
LW=',"model":"claude-opus-5-6","context_window":{"context_window_size":1000000}'

test_context_limit_tells_a_chat_to_move() {
  TNAME="context-limit: silent below half, told past half, told at once past 70%"
  local LT LP a b c d; LT=$(mktemp -d); LP=$(make_limit_project)
  a=$(limit_event 490000 tool "$LW")
  printf '%s' "$(date +%s) 490000 0 0 1000000 claude-opus-5-6" >"$LT/kerd-context/L1"
  b=$(limit_event 501000 tool "$LW")
  c=$(limit_event 600000 prompt "")
  printf '%s' "$(date +%s) 699000 0 0 1000000 claude-opus-5-6" >"$LT/kerd-context/L1"
  d=$(limit_event 701000 tool "$LW")
  rm -rf "$LT" "$LP"
  case "$a" in *MOVE*) fail "told below half: $a"; return ;; esac
  assert_contains "$b" "TIME TO MOVE" || return
  assert_contains "$c" "TIME TO MOVE" || return
  assert_contains "$d" "MOVE NOW" || return
  pass
}

test_context_limit_past_the_last_point_only_saving_goes_through() {
  TNAME="context-limit: past 70% saving, messages and the move go through, other work does not"
  local LT LP out; LT=$(mktemp -d); LP=$(make_limit_project)
  cat >"$LT/try.py" <<'PY'
import json, os, subprocess, sys
hook, project, tmp = sys.argv[1:]
log = os.path.join(tmp, "t.jsonl")
env = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PROJECT_DIR", "KERD_CONTEXT_WINDOW")}
env.update(TMPDIR=tmp, HOME=tmp, DISABLE_AUTO_COMPACT="1")
S = "/x/kerd/skills/switch/scripts/"
through = [("Read", {}), ("Edit", {}), ("Write", {}), ("SendMessage", {}), ("AskUserQuestion", {}), ("TaskStop", {}),
           ("Skill", {"skill": "kerd:switch"})] + [("Bash", {"command": c}) for c in (
    "git -C /p add CONTEXT.md && git -C /p commit -m 'start the run; npm test later'",
    "git commit -m \"$(cat <<'EOF'\nPlace saved: don't run npm test\nEOF\n)\"",
    "cd /p && LANG=C git status | head -5", "git commit -m x -- CONTEXT.md 2>&1 | tail -3",
    "python3 /x/kerd/skills/agent/scripts/agent.py --project /p handoff --alias run --record w.md", "tail -20 /tmp/out.log; date",
    f"python3 {S}tmux_roll.py --project /p out --handoff-record CONTEXT.md --next-action 'run the tests'",
    f"python3 {S}handoff.py --project /p boundary", "python3 /x/kerd/skills/agent/scripts/agent.py --project /p ask --to a")]
refused = [("Agent", {}), ("Task", {}), ("Workflow", {}), ("WebFetch", {}), ("Monitor", {}), ("mcp__mail__search", {}),
           ("Skill", {"skill": "simplify"}), ("Bash", {"command": "git status", "run_in_background": True})] + [
    ("Bash", {"command": c}) for c in ("npm test", "git status && npm test", "ls | xargs rm", "python3 run.py", "swift build",
    "python3 /x/kerd/skills/agent/scripts/agent.py --project /p start --kind worker", "python3 -c 'print(1)'",
    "python3 /x/kerd/skills/conductor/scripts/jobs.py start x", "bash /x/kerd/skills/switch/scripts/roll.py")]
def ask(tool, given, tokens=701000, **more):
    with open(log, "w") as f:
        f.write(json.dumps({"type": "assistant", "message": {"model": "claude-opus-5-6", "usage": {"input_tokens": tokens}}}) + "\n")
    event = {"session_id": "L1", "transcript_path": log, "cwd": project, "model": "claude-opus-5-6", "tool_name": tool,
             "tool_input": given, "context_window": {"context_window_size": 1000000}, **more}
    said = subprocess.run(["bash", hook, "gate"], input=json.dumps(event), capture_output=True, text=True, env=env).stdout
    return bool(said) and json.loads(said)["hookSpecificOutput"]["permissionDecision"] == "deny"
bad = [f"refused {c}" for c in through if ask(*c)] + [f"let through {c}" for c in refused if not ask(*c)]
bad += ["refused below the point"] * ask("Agent", {}, 699000) + ["refused a helper's own call"] * ask("Agent", {}, agent_id="x")
print("\n".join(bad) or "as meant")
PY
  out=$(python3 "$LT/try.py" "$HOOKS/context-reading.sh" "$LP" "$LT" 2>&1)
  rm -rf "$LT" "$LP"
  [ "$out" = "as meant" ] || { fail "$out"; return; }
  pass
}

test_context_limit_fast_growth_and_a_work_file_alone() {
  TNAME="context-limit: growth within a minute is said; a work.md alone makes no Kerd project"
  local LT LP a; LT=$(mktemp -d); LP=$(make_kerd_repo); mkdir -p "$LT/kerd-context" "$LP/docs/work/x"
  echo "# Team log" >"$LP/docs/work/x/work.md"
  a=$(limit_event 720000 gate "$LW,\"tool_name\":\"Agent\"")
  assert_empty "$a" "a project with only a work.md" || return
  mkdir -p "$LP/kivna/sessions"; echo log >"$LP/kivna/sessions/2026-01-01.md"
  printf '%s' "$(($(date +%s) - 6)) 490000 $(($(date +%s) - 6)) 0 1000000 claude-opus-5-6" >"$LT/kerd-context/L1"
  a=$(limit_event 720000 tool "$LW")
  rm -rf "$LT" "$LP"
  assert_contains "$a" "MOVE NOW" || return
  pass
}

test_context_limit_a_smaller_limit_is_said_at_once() {
  TNAME="context-limit: a model with a smaller limit is told at its first tool call"
  local LT LP a; LT=$(mktemp -d); LP=$(make_limit_project); mkdir -p "$LT/kerd-context"
  printf '%s' "$(date +%s) 170000 $(date +%s) 0 1000000 claude-opus-5-6" >"$LT/kerd-context/L1"
  a=$(limit_event 170000 tool ',"model":"claude-opus-5-6","context_window":{"context_window_size":200000}')
  rm -rf "$LT" "$LP"
  assert_contains "$a" "MOVE NOW" || return
  pass
}

test_context_limit_quiet_when_a_fact_is_missing() {
  TNAME="context-limit: no limit reported, another model's limit, or no Kerd records -> nothing told or refused"
  local LT LP a b c d; LT=$(mktemp -d); LP=$(make_limit_project)
  a=$(limit_event 900000 gate ',"tool_name":"Agent"')
  b=$(limit_event 900000 prompt "")
  mkdir -p "$LT/kerd-context"; printf '0 0 0 0 1000000 claude-haiku-5-5' >"$LT/kerd-context/L1"
  c=$(limit_event 900000 prompt "")
  rm -rf "$LP"; LP=$(mktemp -d); echo "not Kerd's" >"$LP/CONTEXT.md"; mkdir -p "$LP/kivna/sessions"
  d=$(limit_event 900000 gate "$LW,\"tool_name\":\"Agent\"")
  rm -rf "$LT" "$LP"
  assert_empty "$a" "answer a" || return
  assert_contains "$b" "Context: 900,000" || return
  case "$b$c" in *MOVE*) fail "told without this model's limit: $b $c"; return ;; esac
  assert_empty "$d" "answer d" || return
  pass
}

test_context_limit_comes_before_compaction() {
  TNAME="context-limit: with auto-compact on at 367k both points come before it"
  local LT LP LC="" a b c; LT=$(mktemp -d); LP=$(make_limit_project)
  a=$(limit_event 300000 prompt ""); limit_event 100000 tool "$LW" >/dev/null
  b=$(limit_event 300000 prompt "")
  c=$(limit_event 335000 gate "$LW,\"tool_name\":\"Agent\"")
  rm -rf "$LT" "$LP"
  case "$a" in *MOVE*) fail "told before a limit is known: $a"; return ;; esac
  assert_contains "$b" "TIME TO MOVE" || return
  assert_contains "$c" '"permissionDecision": "deny"' || return
  pass
}

test_context_reading_silent_on_bad_input() {
  TNAME="context-reading: garbage, missing transcript or subagent -> silent"
  local o1 o2 o3
  o1=$(printf 'garbage' | bash "$HOOKS/context-reading.sh" prompt 2>&1)
  o2=$(printf '{"session_id":"s","transcript_path":"/nonexistent"}' | bash "$HOOKS/context-reading.sh" prompt 2>&1)
  o3=$(printf '{"session_id":"s","agent_id":"a","transcript_path":"/etc/hosts"}' | bash "$HOOKS/context-reading.sh" prompt 2>&1)
  assert_empty "$o1$o2$o3" "output" || return
  pass
}

test_context_reading_unwritable_state_stays_silent() {
  TNAME="context-reading: tool call with no throttle memory -> silent, never repeats"
  local t bad o1 o2; t=$(make_transcript); bad=$(mktemp)   # a file, so the state dir can't be made
  o1=$(printf '{"session_id":"s3","transcript_path":"%s"}' "$t" | TMPDIR="$bad" bash "$HOOKS/context-reading.sh" tool 2>&1)
  o2=$(printf '{"session_id":"s3","transcript_path":"%s"}' "$t" | TMPDIR="$bad" bash "$HOOKS/context-reading.sh" tool 2>&1)
  rm -f "$t" "$bad"
  assert_empty "$o1$o2" "output" || return
  pass
}

test_context_reading_large_event_still_reads() {
  TNAME="context-reading: a 3 MB tool event still produces the reading"
  local t tmp big; t=$(make_transcript); tmp=$(mktemp -d)
  big=$(head -c 3000000 /dev/zero | tr '\0' 'x')
  OUT=$(printf '{"session_id":"s4","transcript_path":"%s","tool_response":"%s"}' "$t" "$big" \
        | TMPDIR="$tmp" bash "$HOOKS/context-reading.sh" prompt 2>/dev/null)
  rm -rf "$t" "$tmp"
  assert_contains "$OUT" "Context: 120,500 tokens" || return
  pass
}

# --- compaction point ---------------------------------------------------------

compaction_run() {  # $1 = sandbox home, $2 = model, $3 = mode; the settings are already in place
  printf '{"type":"assistant","message":{"model":"%s","usage":{"input_tokens":%s}}}\n' "$2" "${6:-120500}" >"$1/t.jsonl"
  printf '{"session_id":"%s","transcript_path":"%s","cwd":"%s/project"}' "${5:-c$RANDOM$RANDOM}" "$1/t.jsonl" "$1" \
    | env -u CLAUDE_CONFIG_DIR -u CLAUDE_PROJECT_DIR -u DISABLE_COMPACT -u DISABLE_AUTO_COMPACT \
        -u CLAUDE_CODE_AUTO_COMPACT_WINDOW -u CLAUDE_AUTOCOMPACT_PCT_OVERRIDE -u CLAUDE_CODE_DISABLE_1M_CONTEXT \
        HOME="$1" TMPDIR="$1/tmp" ${4:+"$4"} bash "$HOOKS/context-reading.sh" "$3" 2>/dev/null
}

compaction_home() {  # $1 = user settings JSON; echoes a sandbox home
  local h; h=$(mktemp -d); mkdir -p "$h/.claude" "$h/tmp" "$h/project/.claude"
  printf '%s' "$1" >"$h/.claude/settings.json"; echo "$h"
}

test_compaction_default_and_saved_sizes() {
  TNAME="context-reading: the fresh start sits below the default and a saved compaction point"
  local h o; h=$(compaction_home '{}')
  o=$(compaction_run "$h" claude-opus-5-6 prompt)
  assert_contains "$o" "compacts this chat at about 367,000: Conductor starts fresh past 293,000." || return
  o=$(compaction_run "$h" 'claude-opus-5-6[1m]' tool)
  assert_contains "$o" "past 293,000." || return
  printf '{"autoCompactWindow":1000000,"modelSettings":{"claude-opus-5-6":{"autoCompactWindow":200000}}}' >"$h/.claude/settings.json"
  o=$(compaction_run "$h" claude-opus-5-6 prompt)
  assert_contains "$o" "about 167,000: Conductor starts fresh past 133,000." || return
  o=$(compaction_run "$h" claude-opus-5-6 prompt CLAUDE_CODE_AUTO_COMPACT_WINDOW=300k)
  assert_contains "$o" "about 267,000" || return
  o=$(compaction_run "$h" claude-opus-5-6 prompt CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50)
  assert_contains "$o" "about 100,000" || return
  printf '{"autoCompactWindow":1000000}' >"$h/.claude/settings.json"
  o=$(compaction_run "$h" claude-opus-5-6 prompt CLAUDE_CODE_DISABLE_1M_CONTEXT=1)
  assert_contains "$o" "about 167,000" || return
  printf '{}' >"$h/.claude/settings.json"
  o=$(compaction_run "$h" claude-opus-5-6 prompt CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50)
  assert_contains "$o" "about 500,000" || return
  rm -rf "$h"; pass
}

test_compaction_no_figure_when_off_large_or_unknown() {
  TNAME="context-reading: no compaction figure when off, at 1M, unreadable or an unknown model"
  local h o s i w; h=$(compaction_home '{}')
  for s in '{"autoCompactEnabled":false}' '{"modelSettings":{"claude-opus-5-6":{"autoCompactWindow":1000000}}}' '{broken'; do
    printf '%s' "$s" >"$h/.claude/settings.json"
    o=$(compaction_run "$h" claude-opus-5-6 prompt)
    assert_contains "$o" "Context: 120,500 tokens" || return
    case "$o" in *compacts*) fail "figure shown for $s: $o"; return;; esac
  done
  printf '{}' >"$h/.claude/settings.json"
  for s in "claude-opus-4-20250514 X=1" "claude-opus-5-6 DISABLE_AUTO_COMPACT=1"; do
    o=$(compaction_run "$h" "${s% *}" prompt "${s#* }")
    assert_contains "$o" "Context: 120,500 tokens" || return
    case "$o" in *compacts*) fail "figure shown for $s: $o"; return;; esac
  done
  for s in fifo huge unreachable dangling above; do    # held up or guessed: neither; the token reading still comes
    rm -rf "$h/project/.claude"; mkdir "$h/project/.claude"
    case "$s" in
      fifo) mkfifo "$h/project/.claude/settings.json" ;;
      huge) { printf '{"x":"'; head -c 1100000 /dev/zero | tr '\0' 'x'; printf '"}'; } >"$h/project/.claude/settings.json" ;;
      dangling) ln -s "$h/gone.json" "$h/project/.claude/settings.json" ;;
      above) rmdir "$h/project/.claude"; ln -s "$h/gone" "$h/project/.claude" ;;
      unreachable) rmdir "$h/project/.claude"; : >"$h/project/.claude" ;;
    esac
    compaction_run "$h" claude-opus-5-6 prompt >"$h/out" & i=$!
    ( sleep 10; kill "$i" 2>/dev/null ) >/dev/null 2>&1 & w=$!
    wait "$i" 2>/dev/null; kill "$w" 2>/dev/null; o=$(cat "$h/out")
    assert_contains "$o" "Context: 120,500 tokens" || return
    case "$o" in *compacts*) fail "figure shown for $s: $o"; return;; esac
  done
  rm -rf "$h/project/.claude"; mkdir "$h/linked"; ln -s "$h/linked" "$h/project/.claude"
  o=$(compaction_run "$h" claude-opus-5-6 prompt)     # a linked folder with no files in it sets nothing
  assert_contains "$o" "starts fresh past 293,000" || return
  ln -s "$h/gone" "$h/away"                           # broken two folders above the file
  o=$(compaction_run "$h" claude-opus-5-6 prompt "CLAUDE_CONFIG_DIR=$h/away/profile/x")
  assert_contains "$o" "Context: 120,500 tokens" || return
  case "$o" in *compacts*) fail "figure shown for a broken link higher up: $o"; return;; esac
  rm "$h/project/.claude"; mkdir "$h/project/.claude"
  printf '{"autoCompactEnabled":false}' >"$h/project/.claude/settings.local.json"
  o=$(compaction_run "$h" claude-opus-5-6 prompt)
  case "$o" in *compacts*) fail "project setting ignored: $o"; return;; esac
  rm -rf "$h"; pass
}

compaction_age() {  # $1 = home, $2 = session: its last look and report were 90 seconds ago, never 5 minutes
  local f="$1/tmp/kerd-context/$2" b d then; read -r _ b _ d <"$f"; then=$(($(date +%s) - 90))
  printf '%s %s %s %s\n' "$then" "$b" "$then" "$d" >"$f"
}

test_compaction_crossing_is_reported_once_at_the_next_look() {
  TNAME="context-reading: passing the fresh-start figure is said at the next look, once"
  local h o i; h=$(compaction_home '{}')
  compaction_run "$h" claude-opus-5-6 tool X=1 cross 290000 >/dev/null; compaction_age "$h" cross
  o=$(compaction_run "$h" claude-opus-5-6 tool X=1 cross 310000)
  assert_contains "$o" "Context: 310,000 tokens" || return
  compaction_age "$h" cross; o=$(compaction_run "$h" claude-opus-5-6 tool X=1 cross 312000)
  assert_empty "$o" "second look past the same figure" || return
  for i in '{broken' '{"autoCompactWindow":"bad"}'; do
    printf '%s' "$i" >"$h/.claude/settings.json"; compaction_age "$h" cross
    compaction_run "$h" claude-opus-5-6 tool X=1 cross 313000 >/dev/null
    printf '{}' >"$h/.claude/settings.json"; compaction_age "$h" cross
    o=$(compaction_run "$h" claude-opus-5-6 tool X=1 cross 314000)
    assert_empty "$o" "the same crossing after an unknown look ($i)" || return
  done
  printf '{broken' >"$h/.claude/settings.json"; compaction_age "$h" cross
  compaction_run "$h" claude-opus-5-6 tool X=1 cross 280000 >/dev/null
  printf '{}' >"$h/.claude/settings.json"; compaction_age "$h" cross
  o=$(compaction_run "$h" claude-opus-5-6 tool X=1 cross 311000)
  assert_contains "$o" "Context: 311,000 tokens" || return
  rm -rf "$h"; pass
}

test_compaction_figure_that_no_longer_holds_is_withdrawn() {
  TNAME="context-reading: a figure already given is replaced or withdrawn at the next look, once"
  local h o s at; h=$(compaction_home '{}')
  for at in 290000 310000; do       # given before the chat reached it, and after
    for s in '{"autoCompactEnabled":false}|' '{"autoCompactWindow":800000}|starts fresh past 613,000'; do
      printf '{}' >"$h/.claude/settings.json"; rm -f "$h/tmp/kerd-context/gone"
      o=$(compaction_run "$h" claude-opus-5-6 tool X=1 gone "$at")
      assert_contains "$o" "starts fresh past 293,000" || return
      printf '%s' "${s%%|*}" >"$h/.claude/settings.json"; compaction_age "$h" gone
      o=$(compaction_run "$h" claude-opus-5-6 tool X=1 gone 311000)
      assert_contains "$o" "Context: 311,000 tokens" || return
      assert_contains "$o" "${s#*|}" || return
      case "$o" in *293,000*) fail "old figure repeated from $at for $s: $o"; return;; esac
      compaction_age "$h" gone; o=$(compaction_run "$h" claude-opus-5-6 tool X=1 gone 312000)
      assert_empty "$o" "second look after the figure went (from $at, $s)" || return
    done
  done
  printf '{}' >"$h/.claude/settings.json"; rm -f "$h/tmp/kerd-context/gone"     # a lower point, reached later
  compaction_run "$h" claude-opus-5-6 tool X=1 gone 190000 >/dev/null
  printf '{"autoCompactWindow":300000}' >"$h/.claude/settings.json"; compaction_age "$h" gone
  o=$(compaction_run "$h" claude-opus-5-6 tool X=1 gone 200000); assert_empty "$o" "below both figures" || return
  compaction_age "$h" gone; o=$(compaction_run "$h" claude-opus-5-6 tool X=1 gone 215000)
  assert_contains "$o" "starts fresh past 213,000" || return
  rm -rf "$h"; pass
}

test_compaction_turned_on_past_the_figure_is_reported() {
  TNAME="context-reading: a chat already past the figure hears it when compaction is turned on"
  local h o; h=$(compaction_home '{"autoCompactEnabled":false}')
  compaction_run "$h" claude-opus-5-6 tool X=1 late 310000 >/dev/null; compaction_age "$h" late
  printf '{}' >"$h/.claude/settings.json"
  o=$(compaction_run "$h" claude-opus-5-6 tool X=1 late 320000)
  assert_contains "$o" "starts fresh past 293,000" || return
  rm -rf "$h"; pass
}

# --- runner ------------------------------------------------------------------

printf '\nKerd hooks test harness\n=======================\n'
for t in $(declare -F | awk '{print $3}' | grep '^test_' | sort); do
  "$t"
done

printf '\n-----------------------\n'
printf 'Passed: %d   Failed: %d\n' "$PASS" "$FAIL"
if [ "$FAIL" -gt 0 ]; then
  printf '\nFailures:\n%s\n' "$FAILURES"
  exit 1
fi
printf 'All green.\n'
exit 0
