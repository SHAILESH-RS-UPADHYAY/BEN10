"""Claude usage per account: how much of each plan's 5-hour and weekly limit is used, and tokens per day.

You use more than one Claude account (several Pro accounts and a company one). Each account gets its own Claude Code
config folder (CLAUDE_CONFIG_DIR), so their logins, histories and limits never mix:

    python shani/usage.py add pro1 C:/Users/DELL/.claude-pro1
    python shani/usage.py add work C:/Users/DELL/.claude-work --company
    python shani/usage.py install pro1      # adds Shani's status line to that account's settings.json
    powershell -File shani/tasks/claude-as.ps1 pro1   # start Claude Code as that account (/login once inside)

Two sources, both local and free:
  * the status line: Claude Code hands it rate_limits.five_hour / seven_day (used %, reset time) on every reply for
    Pro, Max and Ultra plans. `usage.py statusline --account pro1` saves that snapshot and prints a short line.
  * the transcripts in <config dir>/projects/**/*.jsonl: tokens per day (input, output, cache), like ccusage does.

Shani only tells you which account has room; she never switches accounts or moves work between them by herself.
The company account is shown on its own and is never added into your personal totals.
"""
import datetime
import json
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data" / "usage"


def _accounts_file(data: pathlib.Path = DATA) -> pathlib.Path:
    return data / "accounts.json"


def accounts(data: pathlib.Path = DATA) -> dict:
    f = _accounts_file(data)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def add(name: str, config_dir: str, company: bool = False, data: pathlib.Path = DATA) -> dict:
    name = name.strip().lower()
    if not name.isidentifier() or len(name) > 20:
        raise ValueError("name: letters, digits and _, up to 20")
    data.mkdir(parents=True, exist_ok=True)
    acc = accounts(data)
    acc[name] = {"config_dir": str(pathlib.Path(config_dir).expanduser()), "company": company}
    _accounts_file(data).write_text(json.dumps(acc, indent=2), encoding="utf-8")
    return acc[name]


# ── status line snapshot ──

def _window(rl: dict, key: str) -> dict | None:
    w = (rl or {}).get(key)
    if not isinstance(w, dict) or w.get("used_percentage") is None:
        return None
    return {"pct": round(float(w["used_percentage"]), 1), "resets_at": w.get("resets_at")}


def snapshot(payload: dict, account: str, data: pathlib.Path = DATA, now: float | None = None) -> dict:
    rl = payload.get("rate_limits") or {}
    snap = {"at": now or time.time(), "account": account,
            "five_hour": _window(rl, "five_hour"), "seven_day": _window(rl, "seven_day"),
            "model": (payload.get("model") or {}).get("display_name"),
            "context_pct": (payload.get("context_window") or {}).get("used_percentage"),
            "session_cost_usd": (payload.get("cost") or {}).get("total_cost_usd")}
    data.mkdir(parents=True, exist_ok=True)
    f = data / f"{account}.json"
    old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    for key in ("five_hour", "seven_day"):  # a reply without the window (early in a session) keeps the last one
        if snap[key] is None and old.get(key):
            snap[key] = old[key]
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(snap), encoding="utf-8")
    os.replace(tmp, f)
    return snap


def _clock(epoch) -> str:
    if not epoch:
        return "?"
    t = datetime.datetime.fromtimestamp(float(epoch))
    return f"{t:%H:%M}" if t.date() == datetime.date.today() else f"{t:%a %H:%M}"


def line(snap: dict) -> str:
    parts = [snap["account"]]
    if w := snap.get("five_hour"):
        parts.append(f"5h {w['pct']:.0f}% (reset {_clock(w['resets_at'])})")
    if w := snap.get("seven_day"):
        parts.append(f"7d {w['pct']:.0f}%")
    if snap.get("context_pct") is not None:
        parts.append(f"ctx {snap['context_pct']:.0f}%")
    return " · ".join(parts)


# ── transcripts: tokens per day ──

TOKEN_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")


def tokens_by_day(config_dir: str | pathlib.Path, days: int = 7, today: datetime.date | None = None) -> dict:
    """{YYYY-MM-DD: {input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens, messages}}.
    One reply can be written more than once; it is counted once (by message id + request id)."""
    today = today or datetime.date.today()
    first = today - datetime.timedelta(days=days - 1)
    root = pathlib.Path(config_dir) / "projects"
    out, seen = {}, set()
    if not root.is_dir():
        return out
    cutoff = time.mktime(first.timetuple()) - 86400
    for f in root.rglob("*.jsonl"):
        try:
            if f.stat().st_mtime < cutoff:
                continue
            lines = f.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        for raw in lines:
            if '"usage"' not in raw:
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            msg = row.get("message") or {}
            use = msg.get("usage")
            ts = row.get("timestamp") or ""
            if not isinstance(use, dict) or not ts:
                continue
            key = (msg.get("id"), row.get("requestId"))
            if key != (None, None):
                if key in seen:
                    continue
                seen.add(key)
            try:
                day = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().date()
            except ValueError:
                continue
            if not first <= day <= today:
                continue
            d = out.setdefault(day.isoformat(), {**dict.fromkeys(TOKEN_KEYS, 0), "messages": 0})
            for k in TOKEN_KEYS:
                d[k] += int(use.get(k) or 0)
            d["messages"] += 1
    return dict(sorted(out.items()))


# ── summary for the HUD, the brief and alerts ──

def summary(data: pathlib.Path = DATA, now: float | None = None, days: int = 1) -> list[dict]:
    now = now or time.time()
    out = []
    for name, a in accounts(data).items():
        f = data / f"{name}.json"
        snap = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        for key in ("five_hour", "seven_day"):  # a window whose reset time has passed is empty again
            w = snap.get(key)
            if w and w.get("resets_at") and float(w["resets_at"]) < now:
                snap[key] = {"pct": 0.0, "resets_at": None}
        today = tokens_by_day(a["config_dir"], days=days)
        out.append({"account": name, "company": a.get("company", False),
                    "seen_min_ago": round((now - snap["at"]) / 60) if snap.get("at") else None,
                    "five_hour": snap.get("five_hour"), "seven_day": snap.get("seven_day"),
                    "tokens": {k: sum(d[k] for d in today.values()) for k in (*TOKEN_KEYS, "messages")}})
    return out


def advice(rows: list[dict], high: float = 85) -> str | None:
    """When a personal account is near its 5-hour or weekly limit, which other personal account has room. Never switches."""
    personal = [r for r in rows if not r["company"]]
    full = [r for r in personal if (r["five_hour"] or {}).get("pct", 0) >= high or (r["seven_day"] or {}).get("pct", 0) >= high]
    if not full:
        return None
    room = sorted((r for r in personal if r not in full),
                  key=lambda r: ((r["seven_day"] or {}).get("pct", 0), (r["five_hour"] or {}).get("pct", 0)))
    msgs = []
    for r in full:
        w = r["five_hour"] if (r["five_hour"] or {}).get("pct", 0) >= high else r["seven_day"]
        label = "5 ghante" if w is r["five_hour"] else "hafte"
        msgs.append(f"{r['account']} ki {label} limit {w['pct']:.0f}% ho gayi (reset {_clock(w.get('resets_at'))})")
    tip = f"; {room[0]['account']} me jagah hai ({(room[0]['seven_day'] or {}).get('pct', 0):.0f}% hafte ka)" if room else ""
    return "Claude: " + ", ".join(msgs) + tip + "."


def brief_line(rows: list[dict]) -> str | None:
    personal = [r for r in rows if not r["company"] and r["seven_day"]]
    if not personal:
        return None
    return "Claude ka hafte ka use: " + ", ".join(f"{r['account']} {r['seven_day']['pct']:.0f}%" for r in personal) + "."


def install(name: str, data: pathlib.Path = DATA) -> str:
    """Put Shani's status line into that account's settings.json. An existing status line is left alone."""
    a = accounts(data).get(name)
    if not a:
        raise ValueError(f"no account {name}; add it first")
    settings = pathlib.Path(a["config_dir"]) / "settings.json"
    cfg = json.loads(settings.read_text(encoding="utf-8")) if settings.exists() else {}
    cmd = {"type": "command", "command": f'"{sys.executable}" "{HERE / "usage.py"}" statusline --account {name}',
           "refreshInterval": 60}
    if cfg.get("statusLine"):
        return ("This account already has a status line; it was not changed. To add Shani's, set statusLine.command to:\n"
                + cmd["command"])
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps({**cfg, "statusLine": cmd}, indent=2), encoding="utf-8")
    return f"Status line added to {settings}"


def _cli(argv: list[str]) -> int:
    if argv[:1] == ["statusline"]:  # must be quick and never crash: Claude Code shows whatever this prints
        name = argv[argv.index("--account") + 1] if "--account" in argv else os.environ.get("SHANI_ACCOUNT", "claude")
        try:
            print(line(snapshot(json.load(sys.stdin), name)))
        except Exception:
            print(name)
        return 0
    cmd, *rest = argv or ["show"]
    if cmd == "add" and len(rest) >= 2:
        print(add(rest[0], rest[1], company="--company" in rest))
    elif cmd == "install" and rest:
        print(install(rest[0]))
    elif cmd == "show":
        rows = summary()
        for r in rows:
            five, week = r["five_hour"] or {}, r["seven_day"] or {}
            print(f"{r['account']:<8}{' (company)' if r['company'] else '':<10} 5h {five.get('pct', '-')}%  7d {week.get('pct', '-')}%  "
                  f"today {r['tokens']['output_tokens']:,} out / {r['tokens']['messages']} replies")
        if tip := advice(rows):
            print(tip)
    elif cmd == "days" and rest:
        a = accounts().get(rest[0])
        for day, d in tokens_by_day(a["config_dir"], int(rest[1]) if len(rest) > 1 else 7).items():
            print(day, d)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli(sys.argv[1:]))
