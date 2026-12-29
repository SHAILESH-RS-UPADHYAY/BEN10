"""Shani's Claude Code hook. server.py wires it in with --settings for every request.

PreToolUse   sort the call (rules.py); never = refuse, green = let Claude Code's own checks decide,
             yellow/red = ask on the phone/HUD and wait for the answer (red needs the PIN).
PostToolUse  if the tool read outside text, mark the session tainted and scan it for prompt injection.

Fails closed: the settings use "onFailure": "block", so if this script crashes or hangs the tool call is blocked.
"""
import json
import os
import pathlib
import sys

SHANI = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SHANI))

from guard import approvals, audit, injection, rules, state  # noqa: E402

DATA = pathlib.Path(os.environ.get("SHANI_DATA", SHANI / "data"))
AUDIT_DB, APPROVAL_DB = DATA / "audit.db", DATA / "approvals.db"
WAIT = float(os.environ.get("SHANI_APPROVAL_WAIT", 240))


def _out(decision: str, reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))


def _summary(tool: str, ti: dict) -> str:
    for k in ("command", "url", "file_path", "path", "text", "query"):
        if ti.get(k):
            return f"{tool}: {str(ti[k])[:600]}"
    return f"{tool}: {json.dumps(ti, ensure_ascii=False, default=str)[:600]}"


def pre(ev: dict) -> int:
    session, tool, ti = ev.get("session_id", ""), ev.get("tool_name", ""), ev.get("tool_input") or {}
    st = state.load(DATA, session)
    if state.is_loop(st, tool, ti):
        state.save(DATA, session, st)
        audit.log(AUDIT_DB, "pre", session=session, tool=tool, level="loop", decision="deny", detail=_summary(tool, ti))
        print("Same call repeated too many times in a row. Stop and try something else, or ask Shailesh.", file=sys.stderr)
        return 2
    state.save(DATA, session, st)
    v = rules.classify(tool, ti, workdir=os.environ.get("SHANI_WORKDIR", ""), tainted=st["tainted"])
    detail = _summary(tool, ti)
    if v.level == rules.NEVER:
        audit.log(AUDIT_DB, "pre", session=session, tool=tool, level=v.level, decision="deny", detail=detail)
        print(f"Shani never does this ({v.reason}). Tell Shailesh it is his to do himself.", file=sys.stderr)
        return 2
    if v.level == rules.GREEN:
        audit.log(AUDIT_DB, "pre", session=session, tool=tool, level=v.level, decision="pass", detail=detail)
        return 0
    rid = approvals.request(APPROVAL_DB, session=session, tool=tool, level=v.level, reason=v.reason, detail=detail)
    audit.log(AUDIT_DB, "ask", session=session, tool=tool, level=v.level, decision=f"asked {rid}", detail=detail)
    import notify  # only now: keeps green calls fast

    notify.approval(v.level, tool, v.reason)  # Telegram ping if set up; approving still happens on the HUD/app
    answer = approvals.wait(APPROVAL_DB, rid, WAIT)
    audit.log(AUDIT_DB, "answer", session=session, tool=tool, level=v.level, decision=answer, detail=rid)
    if answer == "approved":
        _out("allow", f"Shailesh approved this on his phone/HUD ({v.level})")
    else:
        _out("deny", f"Not approved ({answer}). Don't retry it; tell Shailesh what you wanted to do and why.")
    return 0


def post(ev: dict) -> int:
    session, tool = ev.get("session_id", ""), ev.get("tool_name", "")
    if rules.reads_outside(tool, ev.get("tool_input")):
        text = json.dumps(ev.get("tool_response", ""), ensure_ascii=False, default=str)
        found = injection.scan(text)
        st = state.mark_tainted(state.load(DATA, session), tool, found)
        state.save(DATA, session, st)
        audit.log(AUDIT_DB, "taint", session=session, tool=tool, level="tainted",
                  decision=",".join(found) or "clean", detail=f"read outside text via {tool}")
    return 0


def main() -> int:
    ev = json.loads(sys.stdin.read() or "{}")
    kind = ev.get("hook_event_name")
    if kind == "PreToolUse":
        return pre(ev)
    if kind == "PostToolUse":
        return post(ev)
    return 0


if __name__ == "__main__":
    sys.exit(main())
