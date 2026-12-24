"""Deterministic subprocess fixture. Never calls a model."""
import json
import subprocess
import sys
import time
import uuid

provider = sys.argv[1]
args = sys.argv[2:]
prompt = sys.stdin.read()
if provider == "gemini":
    for flag in ("--sandbox", "--no-server", "--print="):
        assert flag in args
    for flag, expected in (("--input-format", "stream-json"), ("--output-format", "stream-json"),
                           ("--settings", '{"permissions":{"allow":[]},"allowNonWorkspaceAccess":false}')):
        assert args[args.index(flag) + 1] == expected
    assert args[args.index("--mode") + 1] in ("plan", "accept-edits")
    assert "-p" not in args and prompt.count("\n") == 1 and prompt.endswith("\n")
    event = json.loads(prompt)
    assert event["event"] == "user" and event["message"]["role"] == "user"
    prompt = event["message"]["content"]
    assert not any(prompt in arg for arg in args)
if "DETACHED" in prompt:
    child = subprocess.Popen([sys.executable, "-c", "import os,time,json,pathlib; pathlib.Path('fixture-detached.json').write_text(json.dumps({'group':os.getpgrp()})); print('detached-ready',flush=True); time.sleep(30)"], start_new_session=True)
    time.sleep(30)
if "DESCENDANT" in prompt:
    child = subprocess.Popen([sys.executable, "-c", "import os,signal,time,json,pathlib; signal.signal(signal.SIGTERM, signal.SIG_IGN); print('child-ready', flush=True); pathlib.Path('fixture-child.json').write_text(json.dumps({'group':os.getpgrp()})); time.sleep(30)"])
    time.sleep(30)
sid = str(uuid.uuid4())
if provider == "codex" and "resume" in args:
    sid = args[args.index("resume") + 1]
if provider == "claude" and "--resume" in args:
    sid = args[args.index("--resume") + 1]
if provider == "gemini" and "--conversation" in args:
    sid = args[args.index("--conversation") + 1]
if "MISMATCH" in prompt:
    sid = str(uuid.uuid4())
if "SLEEP" in prompt and provider != "gemini":
    time.sleep(2)
if "BROKEN" in prompt:
    print("not JSON")
    sys.exit(0)
if provider == "codex":
    print(json.dumps({"type": "thread.started", "thread_id": sid}))
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": prompt}}))
    print(json.dumps({"type": "turn.failed", "error": {"message": "fixture failure"}} if "FAIL" in prompt
                     else {"type": "turn.completed", "usage": {"output_tokens": 4}}))
elif provider == "gemini":
    model = args[args.index("--model") + 1] if "--model" in args else "fixture"
    print(json.dumps({"event": "init", "conversation_id": sid, "init": {"model": model}}), flush=True)
    if "STDERR_CRASH" in prompt:
        print("old warning\nfixture crash reason\n ", file=sys.stderr)
        sys.exit(1)
    if "SLEEP" in prompt:
        time.sleep(30)
    print(json.dumps({"event": "message", "conversation_id": "ignored", "response": "interim"}))
    if "NO_RESULT" not in prompt:
        result = {"conversation_id": str(uuid.uuid4()) if "CONFLICT" in prompt else sid,
                  "status": "FAILURE" if "FAIL" in prompt else "SUCCESS",
                  "response": prompt, "usage": {"output_tokens": 4}}
        if "DENIED" in prompt or "RESULT_ERROR" in prompt:
            result["denied_actions"] = [{"action": "write_file", "display_name": "Edit"}]
        if "DENIED_EMPTY" in prompt:
            result["response"] = ""
        elif "EMPTY" in prompt:
            result["response"] = " \n"
        if "RESULT_ERROR" in prompt:
            result.update(status="ERROR", response="", error="fixture result error", finished_reason="error")
            print("ignore this stderr warning", file=sys.stderr)
        if "EARLY_FINISH" in prompt:
            result["finished_reason"] = "interrupted"
        for line in prompt.splitlines():
            if line.startswith("TOOL "):
                _, tool, path = line.split(maxsplit=2)
                print(json.dumps({"event": "step_update", "step_update": {
                    "conversation_id": sid, "step_index": 2, "state": "DONE", "step_type": "tool",
                    "tool_name": tool, "tool_info": {"name": tool, "parameters": {"Path": path}},
                }}))
        print(json.dumps({"event": "result", "result": result}))
else:
    print(json.dumps({"type": "system", "subtype": "init", "session_id": sid, "model": "fixture"}))
    if "CONFLICT" in prompt:
        sid = str(uuid.uuid4())
    print(json.dumps({"type": "result", "session_id": sid, "result": prompt,
                      "subtype": "error_fixture" if "FAIL" in prompt else "success",
                      "is_error": "FAIL" in prompt, "usage": {"output_tokens": 4}}))
