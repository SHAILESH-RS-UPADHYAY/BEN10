"""Shani's links to Radar, Shiori and Vettly: one MCP server (stdio).

server.py hands it to every Shani request. To use it from any Claude Code session too:
    claude mcp add links -- python C:/Users/DELL/project/ben10/shani/links.py
Secrets stay in each project's own .env.local and are read at call time, never copied here.
"""
import datetime, json, os, pathlib, subprocess, sys, time, uuid
from typing import Literal

import httpx
from mcp.server.mcpserver import MCPServer

PROJECTS = pathlib.Path(os.environ.get("SHANI_WORKDIR", r"C:\Users\DELL\project"))
DATA = pathlib.Path(__file__).with_name("data")  # runtime files (gitignored)
DATA.mkdir(exist_ok=True)
SESSION = DATA / ".shiori-session.json"  # Shiori sign-in
VETTLY = "http://127.0.0.1:8766"
JOB = "title,employer,location,apply_url,companies(name)"

mcp = MCPServer("links", instructions=(
    "Radar = jobs matched to Shailesh's resume. Shiori = his daily diary (learned, money, people, companies, tasks). "
    "Vettly = interview prep; its built-in lessons are in vettly/web/bento-fields.js. "
    "Share market: market_quote for analysis, paper_* for virtual-money trading (no real broker is connected)."))


def env(project):
    out = {}
    for line in (PROJECTS / project / ".env.local").read_text(encoding="utf-8").splitlines():
        k, sep, v = line.partition("=")
        if sep and not k.strip().startswith("#"):
            out[k.strip()] = v.strip().strip("'\"")
    return out


def ok(r):
    if r.is_error:
        raise RuntimeError(f"{r.status_code}: {r.text[:300]}")
    return r.json() if r.content else None


def now():
    return datetime.datetime.now(datetime.UTC).isoformat()


def company(job):
    return job.get("employer") or (job.get("companies") or {}).get("name") or "?"


# ── Radar (its Supabase, with the service key from radar/.env.local, always scoped to one user) ──

def radar():
    e = env("radar")
    key = e["SUPABASE_SERVICE_ROLE_KEY"]
    return httpx.Client(base_url=e["NEXT_PUBLIC_SUPABASE_URL"] + "/rest/v1", timeout=30,
                        headers={"apikey": key, "Authorization": f"Bearer {key}"})


def radar_user(c):
    if uid := os.environ.get("RADAR_USER_ID"):
        return uid
    rows = ok(c.get("/user_profiles", params={"select": "id", "limit": 2}))
    if len(rows) != 1:  # Radar is multi-user: never guess whose data to touch
        raise RuntimeError("Radar has several users; set the RADAR_USER_ID env var to yours")
    return rows[0]["id"]


def radar_job(c, job_id, extra=""):
    rows = ok(c.get("/jobs", params={"select": JOB + extra, "id": f"eq.{job_id}"}))
    if not rows:
        raise RuntimeError("Radar me ye job nahi mili")
    return rows[0]


@mcp.tool()
def radar_matches(min_score: int = 70, status: str = "", limit: int = 10) -> list[dict]:
    """Radar's job matches for Shailesh, best score first. status: new | saved (the Vault) | applied | dismissed;
    empty = everything except dismissed."""
    with radar() as c:
        rows = ok(c.get("/match_scores", params={
            "select": f"job_id,score,status,reasoning,missing_skills,jobs!inner({JOB})",
            "user_id": f"eq.{radar_user(c)}", "score": f"gte.{min_score}", "jobs.is_active": "eq.true",
            "status": f"eq.{status}" if status else "neq.dismissed", "order": "score.desc", "limit": min(limit, 50)}))
    return [{"job_id": r["job_id"], "score": r["score"], "status": r["status"], "title": r["jobs"]["title"],
             "company": company(r["jobs"]), "location": r["jobs"]["location"], "url": r["jobs"]["apply_url"],
             "why": r["reasoning"], "missing_skills": r["missing_skills"]} for r in rows]


@mcp.tool()
def radar_mark(job_id: str, status: Literal["saved", "applied", "dismissed", "new"]) -> str:
    """Move a Radar match to saved (the Vault), applied, dismissed or back to new.
    'applied' also writes the company into today's Shiori page (stage Approached)."""
    t = now()
    base = {"status": status, "status_changed_at": t, **({} if status == "saved" else {"auto_saved": False})}
    applied = status == "applied"
    ops = {"stage": "applied", "stage_changed_at": t, "applied_at": t} if applied else \
          {"stage": None, "stage_changed_at": None, "applied_at": None}
    version = {} if applied else {"resume_version_id": None}
    with radar() as c:
        params = {"user_id": f"eq.{radar_user(c)}", "job_id": f"eq.{job_id}"}
        if applied:  # same rule as radar/src/lib/vault.ts: never reset an application that moved on
            params["status"] = "neq.applied"
        # newest schema first, like radar/src/lib/vault.ts, so it works on a database without 005/006
        for body in ({**base, **ops, **version}, {**base, **ops}, base):
            r = c.patch("/match_scores", params=params, json=body, headers={"Prefer": "return=representation"})
            if not (r.status_code == 400 and ("PGRST204" in r.text or "42703" in r.text)):
                break
        if not ok(r):
            return "Radar me ye match nahi mila (ya pehle se applied hai)."
        job = radar_job(c, job_id)
    msg = f"Radar: {job['title']} @ {company(job)} ab '{status}' hai."
    if applied:
        try:
            shiori_put("entries", entry(kind="company", text=company(job), role=job["title"], channel="Radar",
                                        stage="Approached", url=job["apply_url"]))
            msg += " Shiori me bhi likh diya."
        except Exception as e:
            msg += f" Shiori me nahi likh paya: {e}"
    return msg


# ── Shiori (its Supabase as Shailesh himself: row-level security still applies) ──

def shiori(path, **kw):
    e = env("shiori")
    headers = {"apikey": e["VITE_SUPABASE_PUBLISHABLE_KEY"], **kw.pop("headers", {})}
    return ok(httpx.request(kw.pop("method", "POST"), e["VITE_SUPABASE_URL"] + path, headers=headers, timeout=30, **kw))


def shiori_token():
    if not SESSION.exists():
        raise RuntimeError("Shiori me login nahi hai; pehle shiori_login(email) chalao")
    s = json.loads(SESSION.read_text())
    if s.get("expires_at", 0) < time.time() + 60:  # refresh tokens rotate, so save the new one each time
        s = shiori("/auth/v1/token?grant_type=refresh_token", json={"refresh_token": s["refresh_token"]})
        SESSION.write_text(json.dumps(s))
    return s["access_token"]


def shiori_rows(method="GET", **kw):
    return shiori("/rest/v1/records", method=method, headers={"Authorization": f"Bearer {shiori_token()}"}, **kw)


def entry(**fields):  # the same shape Shiori's own capture bar saves (src/app/extras.tsx)
    return {"id": str(uuid.uuid4()), "day": datetime.date.today().isoformat(), "at": int(time.time() * 1000),
            "people": [], "tags": [], **{k: v for k, v in fields.items() if v not in ("", None)}}


def shiori_put(tbl, data):
    shiori_rows("POST", json={"tbl": tbl, "id": data["id"], "data": data, "deleted": False})


@mcp.tool()
def shiori_login(email: str, code: str = "") -> str:
    """One-time Shiori sign-in. Without code it emails Shailesh a 6-digit code; call again with that code."""
    if not code:
        shiori("/auth/v1/otp", json={"email": email, "create_user": False})
        return "Shiori ka code email pe bhej diya. Code batao."
    SESSION.write_text(json.dumps(shiori("/auth/v1/verify", json={"email": email, "token": code, "type": "email"})))
    return "Shiori se jud gaya."


@mcp.tool()
def shiori_add(kind: Literal["learned", "journal", "note", "money", "song", "person", "company", "tool", "link"],
               text: str, amount_rupees: float | None = None, income: bool = False, category: str = "",
               detail: str = "", role: str = "", stage: str = "", artist: str = "", url: str = "") -> str:
    """Write one line on today's Shiori page. text: the thing itself (what was learned, the song, the company name...).
    money: amount_rupees, income=True for money in, category. person: detail = why. company: role, stage
    (Approached | Responded | Interviewing | Offer | Closed). song: artist."""
    paise = round(amount_rupees * 100) if amount_rupees is not None else None
    shiori_put("entries", entry(kind=kind, text=text, amountMinor=paise, income=income or None, category=category,
                                detail=detail, role=role, stage=stage, artist=artist, url=url))
    return f"Shiori me likh diya: {kind} - {text}"


@mcp.tool()
def shiori_task(title: str, due: str = "") -> str:
    """Add a to-do in Shiori. due: YYYY-MM-DD (optional)."""
    task = {"id": str(uuid.uuid4()), "title": title, "created": int(time.time() * 1000), **({"due": due} if due else {})}
    shiori_put("tasks", task)
    return f"Task add ho gaya: {title}"


@mcp.tool()
def shiori_day(day: str = "") -> list[dict]:
    """Everything on one Shiori day page (YYYY-MM-DD, default today), as synced to the cloud."""
    rows = shiori_rows(params={"select": "data", "tbl": "eq.entries", "deleted": "eq.false",
                               "data->>day": f"eq.{day or datetime.date.today().isoformat()}"})
    return [{k: v for k, v in r["data"].items() if k not in ("id", "people", "tags")} for r in rows]


# ── Vettly (its local backend on :8766; started here if it is not running) ──

def vettly(method, path, **kw):
    try:
        return httpx.request(method, VETTLY + path, timeout=60, **kw)
    except httpx.ConnectError:
        subprocess.Popen([sys.executable, "main.py"], cwd=PROJECTS / "vettly" / "backend",
                         env={**os.environ, "AUTO_OPEN_BROWSER": "0", "RELOAD": "0"},
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(40):
            time.sleep(1)
            try:
                return httpx.request(method, VETTLY + path, timeout=60, **kw)
            except httpx.ConnectError:
                pass
        raise RuntimeError("Vettly backend start nahi hua") from None


@mcp.tool()
def vettly_prep_for_job(job_id: str) -> str:
    """Radar -> Vettly: make a Radar job Vettly's target job (its description grounds every answer) and start
    Vettly's interview prep for it."""
    with radar() as c:
        job = radar_job(c, job_id, ",description")
    co = company(job)
    ok(vettly("POST", "/context/job-description",
              data={"title": job["title"], "company": co, "description": (job["description"] or job["title"])[:12000]}))
    r = vettly("POST", "/prepare", data={"job_role": job["title"], "company": co})
    started = "prep shuru ho gaya" if r.is_success else f"prep shuru nahi hua: {r.text[:200]}"
    return f"Vettly ka target ab {job['title']} @ {co} hai; {started}."


@mcp.tool()
def vettly_topics() -> list[dict]:
    """Shailesh's own Brain Bento topics in Vettly with their lessons (title, hook, body, q, a): read them aloud to teach."""
    return ok(vettly("GET", "/api/bento/topics"))["topics"]


# ── Share market: real NSE/BSE prices (Yahoo), PAPER trading only. No broker is connected: no real order can exist. ──

PAPER = DATA / "paper.json"  # the virtual portfolio
START_CASH = 100_000
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def ticker(s):
    s = s.strip().upper()
    return s if s.startswith("^") or "." in s else s + ".NS"


def chart(sym):
    r = ok(httpx.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"range": "1y", "interval": "1d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=20))
    res = r["chart"]["result"][0]
    return res["meta"], res["indicators"]["quote"][0]


def sma(xs, n):
    return round(sum(xs[-n:]) / n, 2) if len(xs) >= n else None


def rsi(xs, n=14):  # Wilder's smoothing, like every charting site
    if len(xs) <= n:
        return None
    d = [b - a for a, b in zip(xs, xs[1:], strict=False)]
    up, dn = sum(max(x, 0) for x in d[:n]) / n, sum(max(-x, 0) for x in d[:n]) / n
    for x in d[n:]:
        up, dn = (up * (n - 1) + max(x, 0)) / n, (dn * (n - 1) + max(-x, 0)) / n
    return 100.0 if dn == 0 else round(100 - 100 / (1 + up / dn), 1)


def ret(xs, days):
    return round((xs[-1] / xs[-1 - days] - 1) * 100, 1) if len(xs) > days else None


def market_open(t=None):  # ponytail: NSE hours only, exchange holidays not known
    t = t or datetime.datetime.now(IST)
    return t.weekday() < 5 and datetime.time(9, 15) <= t.time() <= datetime.time(15, 30)


@mcp.tool()
def market_quote(symbols: list[str]) -> list[dict]:
    """NSE/BSE prices with simple indicators, for analysis. symbols: NSE codes like RELIANCE, TCS, HDFCBANK
    (add .BO for BSE) or indices ^NSEI (Nifty 50), ^NSEBANK (Bank Nifty), ^BSESN (Sensex). Up to 20; may be delayed."""
    out = []
    for sym in map(ticker, symbols[:20]):
        try:
            m, q = chart(sym)
        except Exception as e:
            out.append({"symbol": sym, "error": str(e)[:150]})
            continue
        c = [x for x in q["close"] if x is not None]
        out.append({"symbol": sym, "price": m["regularMarketPrice"],
                    "day_change_pct": round(m.get("regularMarketChangePercent") or 0, 2),
                    "high_52w": round(max(x for x in q["high"] if x), 2), "low_52w": round(min(x for x in q["low"] if x), 2),
                    "sma20": sma(c, 20), "sma50": sma(c, 50), "sma200": sma(c, 200), "rsi14": rsi(c),
                    "return_pct": {"1m": ret(c, 21), "3m": ret(c, 63), "6m": ret(c, 126), "1y": ret(c, len(c) - 1)}})
    return out


def paper():
    return json.loads(PAPER.read_text()) if PAPER.exists() else \
        {"start": START_CASH, "cash": START_CASH, "holdings": {}, "trades": []}


def fill(book, sym, qty, px):
    """One paper trade at px (qty > 0 buys, < 0 sells). Pure: returns the new book, or raises if it can't happen."""
    # ponytail: no brokerage/STT/slippage; take ~0.1% a side off if paper P&L must match real trading
    h = dict(book["holdings"].get(sym, {"qty": 0, "avg": 0.0}))
    if qty == 0:
        raise ValueError("qty 0 hai")
    if qty > 0 and qty * px > book["cash"]:
        raise ValueError(f"Itna paisa nahi: sirf ₹{book['cash']:,.0f} bacha hai")
    if qty < 0 and -qty > h["qty"]:
        raise ValueError(f"Sirf {h['qty']} share hain {sym} ke")
    if qty > 0:
        h["avg"] = (h["qty"] * h["avg"] + qty * px) / (h["qty"] + qty)
    h["qty"] += qty
    holdings = {**book["holdings"], sym: h}
    if not h["qty"]:
        del holdings[sym]
    return {**book, "cash": book["cash"] - qty * px, "holdings": holdings,
            "trades": [*book["trades"], {"at": now(), "symbol": sym, "qty": qty, "price": px}]}


@mcp.tool()
def paper_trade(symbol: str, qty: int) -> str:
    """PAPER trade with virtual money: no real broker is connected, so no real order is ever placed.
    qty > 0 buys, qty < 0 sells, at the current market price."""
    sym = ticker(symbol)
    px = chart(sym)[0]["regularMarketPrice"]
    book = fill(paper(), sym, qty, px)
    PAPER.write_text(json.dumps(book, indent=1))
    closed = "" if market_open() else " (market band hai, last price pe)"
    return f"Paper {'buy' if qty > 0 else 'sell'}: {abs(qty)} {sym} @ ₹{px:,.2f}{closed}. Cash bacha ₹{book['cash']:,.0f}."


@mcp.tool()
def paper_portfolio() -> dict:
    """The paper portfolio at current prices: each holding's P&L, cash, and total P&L since the start."""
    book, rows, value = paper(), [], 0.0
    for sym, h in book["holdings"].items():
        px = chart(sym)[0]["regularMarketPrice"]
        value += px * h["qty"]
        rows.append({"symbol": sym, "qty": h["qty"], "avg": round(h["avg"], 2), "price": px,
                     "pnl": round((px - h["avg"]) * h["qty"], 2), "pnl_pct": round((px / h["avg"] - 1) * 100, 2)})
    total = book["cash"] + value
    return {"holdings": rows, "cash": round(book["cash"], 2), "total_value": round(total, 2),
            "total_pnl": round(total - book["start"], 2), "trades": len(book["trades"])}


if __name__ == "__main__":
    mcp.run()
