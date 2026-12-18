"""Per-session memory for the guard: taint and the loop guard.

Taint: once a session has read the web, a mail, a job post or anything else from outside, its yellow calls
need the PIN like red ones, because that outside text may be steering it (prompt injection).
Loop guard (idea from OpenJarvis agents/loop_guard.py): the same call over and over gets stopped.
"""
import hashlib
import json
import pathlib
import re
import time

SAFE_ID = re.compile(r"[^A-Za-z0-9_-]")
LOOP_LIMIT = 6        # the same call this many times in a row is a loop
LOOP_WINDOW = 120     # seconds


def _path(data: pathlib.Path, session: str) -> pathlib.Path:
    d = data / "sessions"
    d.mkdir(parents=True, exist_ok=True)
    return d / (SAFE_ID.sub("_", session or "default")[:80] + ".json")


def load(data: pathlib.Path, session: str) -> dict:
    try:
        return json.loads(_path(data, session).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"tainted": False, "taint_sources": [], "injection": [], "recent": []}


def save(data: pathlib.Path, session: str, st: dict) -> None:
    p = _path(data, session)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(st), encoding="utf-8")
    tmp.replace(p)


def mark_tainted(st: dict, source: str, findings: list[str]) -> dict:
    st["tainted"] = True
    if source not in st["taint_sources"]:
        st["taint_sources"] = (st["taint_sources"] + [source])[-20:]
    st["injection"] = sorted(set(st["injection"]) | set(findings))
    return st


def is_loop(st: dict, tool: str, tool_input: dict, now: float | None = None) -> bool:
    """Record this call and say whether it is the LOOP_LIMIT-th identical call in a row."""
    now = now or time.time()
    key = hashlib.sha256((tool + json.dumps(tool_input, sort_keys=True, default=str)).encode()).hexdigest()[:16]
    recent = [r for r in st.get("recent", []) if now - r[1] < LOOP_WINDOW]
    recent.append([key, now])
    st["recent"] = recent[-LOOP_LIMIT * 2:]
    tail = [r[0] for r in st["recent"][-LOOP_LIMIT:]]
    return len(tail) == LOOP_LIMIT and len(set(tail)) == 1
