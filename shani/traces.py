"""How Shani is doing: every request with how it was answered (fast, brain, local), how long it took and what it cost,
like openjarvis's traces and telemetry. Stored in data/traces.db on the laptop; GET /traces shows today's numbers."""
import datetime
import pathlib
import sqlite3
import time


def _db(path: pathlib.Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=5)
    c.execute("CREATE TABLE IF NOT EXISTS traces (at REAL, day TEXT, how TEXT, ms INTEGER, cost REAL, ok INTEGER)")
    return c


def record(data: pathlib.Path, how: str, ms: float, cost: float | None = None, ok: bool = True, now: float | None = None) -> None:
    now = now or time.time()
    try:
        with _db(data / "traces.db") as c:
            c.execute("INSERT INTO traces VALUES (?,?,?,?,?,?)",
                      (now, datetime.date.fromtimestamp(now).isoformat(), how, int(ms), cost or 0.0, int(ok)))
    except sqlite3.Error:  # stats must never break a reply
        pass


def summary(data: pathlib.Path, day: datetime.date | None = None) -> dict:
    day = (day or datetime.date.today()).isoformat()
    with _db(data / "traces.db") as c:
        rows = c.execute("SELECT how, ms, cost, ok FROM traces WHERE day = ?", (day,)).fetchall()
    out = {"day": day, "requests": len(rows), "by": {}}
    for how in sorted({r[0] for r in rows}):
        ms = sorted(r[1] for r in rows if r[0] == how)
        out["by"][how] = {"count": len(ms), "median_ms": ms[len(ms) // 2], "p90_ms": ms[min(len(ms) - 1, int(len(ms) * 0.9))],
                          "cost_usd": round(sum(r[2] for r in rows if r[0] == how), 4),
                          "failed": sum(1 for r in rows if r[0] == how and not r[3])}
    return out
