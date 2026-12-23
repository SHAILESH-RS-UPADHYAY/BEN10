"""Stands in for `claude -p --input-format stream-json ...` in tests: echoes each question back as a streamed answer."""
import json
import sys
import time

args = sys.argv[1:]
sid = args[args.index("--resume") + 1] if "--resume" in args else "sess-new"
if sid == "gone":  # what Claude Code does when it cannot find that conversation
    print(json.dumps({"type": "result", "subtype": "error_during_execution", "is_error": True, "session_id": sid}), flush=True)
    sys.exit(1)
if "--blocked" in args:
    print("BLOCKED: this account may not do that", flush=True)
    sys.exit(1)
print(json.dumps({"type": "system", "subtype": "init", "session_id": sid, "resumed": "--resume" in args}), flush=True)
for line in sys.stdin:
    msg = json.loads(line)
    if msg.get("type") == "control_request":
        continue
    text = msg["message"]["content"][0]["text"]
    if text == "hang":
        time.sleep(30)
    words = f"you said {text}".split(" ")
    for w in words:
        ev = {"type": "content_block_delta", "delta": {"type": "text_delta", "text": w + " "}}
        print(json.dumps({"type": "stream_event", "parent_tool_use_id": None, "event": ev}), flush=True)
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": f"you said {text}",
                      "session_id": sid, "total_cost_usd": 0.0}), flush=True)
