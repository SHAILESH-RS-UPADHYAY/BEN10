"""The morning brief: what's on today, in a few lines Shani can speak and send to your phone.

Built from data, not written by the model, so it costs no tokens and can't make things up. Each part is tried on its
own; a part that fails or has nothing to say is left out:

  Calendar   today's events (private iCal address, see docs/EXTRAS.md)
  Shiori     tasks in today's stack, due today or overdue (must-do first)
  Radar      new strong matches (75+) and the best three, and today's Zero-day jobs waiting on you
  Overnight  pings held back during quiet hours
  Laptop     disk and battery, only when something is low
  Git        repos with commits not pushed yet
  Market     NSE open time on weekdays and Nifty's last close (analysis only)

  Mail       job mails from the last day with their verdict (pakka / shak hai / fake lagta hai)
  Interview  how many practice questions come back today (see practice.py)
  Work       the two best open freelance posts, and clients who have not answered for four days (see leads.py)
  World      weather (Open-Meteo), three headlines (RSS) and unread GitHub notifications (see world.py)
  Ideas      last night's suggestions, numbered; "sujhaav 2 karo" does one (see proposals.py)
  Claude     each personal account's weekly use, or which one has room when one is nearly full

Saved to data/briefs/YYYY-MM-DD.md. Say "brief sunao" on the HUD to hear it.
"""
import datetime
import pathlib
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

DAYS = ["Somvaar", "Mangalvaar", "Budhvaar", "Guruvaar", "Shukravaar", "Shanivaar", "Ravivaar"]


def _links():
    import links  # imported late: it reads each project's .env.local and needs the network

    return links


def open_tasks(rows: list[dict], day: str) -> list[dict]:
    """Shiori tasks still to do that matter today: in today's stack, due today or overdue. Must (p1) first."""
    tasks = [r for r in rows if not r.get("done") and r.get("title")]
    hot = [t for t in tasks if t.get("today") or (t.get("due") and t["due"] <= day)]
    return sorted(hot, key=lambda t: (t.get("priority") or 2, t.get("due") or "9999"))


def suggestions(now: datetime.datetime) -> str | None:
    import config
    import proposals

    return proposals.brief_line(config.DATA, now.date())


def world(now: datetime.datetime) -> str | None:
    import world as w

    parts = []
    for fn in (w.weather, lambda: ("Khabar: " + " | ".join(h) + ".") if (h := w.headlines()) else None, w.github):
        try:
            if line := fn():
                parts.append(line)
        except Exception:  # no network or a site down: skip that part
            continue
    return " ".join(parts) or None


def calendar(now: datetime.datetime) -> str | None:
    import sources

    return sources.say_events(sources.calendar(1, now=now.astimezone()))


def shiori(now: datetime.datetime) -> str | None:
    rows = _links().shiori_rows(params={"select": "data", "tbl": "eq.tasks", "deleted": "eq.false"})
    day = now.date().isoformat()
    tasks = open_tasks([r["data"] for r in rows], day)
    if not tasks:
        return None
    late = sum(1 for t in tasks if t.get("due") and t["due"] < day)
    more = f" aur {len(tasks) - 3} aur" if len(tasks) > 3 else ""
    tail = f" ({late} ki date nikal chuki)" if late else ""
    return f"Aaj ke kaam {len(tasks)}{tail}: " + ", ".join(t["title"] for t in tasks[:3]) + more + "."


def radar(now: datetime.datetime) -> str | None:
    jobs = _links().radar_matches(min_score=75, status="new", limit=10)
    if not jobs:
        return None
    top = ", ".join(f"{j.get('title')} ({j.get('company') or j.get('employer') or '?'})" for j in jobs[:3])
    return f"Radar me {len(jobs)} naye achhe match: {top}."


def needs_you(now: datetime.datetime) -> str | None:
    parked = _links().radar_needs_you()
    if not parked:
        return None
    return f"Radar ki Zero-day me {len(parked)} job tumhare liye ruki hain (NEEDS YOU): " + \
        ", ".join(f"{p['title']} ({p['company']})" for p in parked[:3]) + "."


def mails(now: datetime.datetime) -> str | None:
    import mailcheck
    import config

    rows = mailcheck.recent(config.DATA / "mail.db", 24)
    if not rows:
        return None
    by = {}
    for r in rows:
        by.setdefault(r["verdict"], []).append(r["company"] or r["sender"].split("<")[0].strip() or r["domain"])
    parts = [f"{v}: {', '.join(names[:3])}" for v, names in by.items()]
    return f"Kal se {len(rows)} job mail aaye. " + "; ".join(parts) + "."


def rehearse(now: datetime.datetime) -> str | None:
    import config
    import practice

    return f"Interview ke {n} sawaal aaj dohrane hain. Bolo: interview practice." if (n := practice.due(config.DATA, now)) else None


def freelance(now: datetime.datetime) -> str | None:
    import config
    import leads

    return leads.brief(config.DATA, now.timestamp())


def founders(now: datetime.datetime) -> str | None:
    import config
    import outreach

    return outreach.brief(config.DATA, now.timestamp())


def claude(now: datetime.datetime) -> str | None:
    import config
    import usage

    rows = usage.summary(config.DATA / "usage")
    return usage.advice(rows) or usage.brief_line(rows)


def saved(now: datetime.datetime) -> str | None:
    if now.weekday() != 0:  # once a week, on Monday
        return None
    import config
    import savings

    return savings.line(savings.summary(config.DATA, 7))


def market(now: datetime.datetime) -> str | None:
    if now.weekday() >= 5:
        return None
    m = _links().chart("^NSEI")[0]
    close, pct = m.get("chartPreviousClose") or m.get("regularMarketPrice"), m.get("regularMarketChangePercent")
    tail = f", pichhla din {pct:+.1f}%" if isinstance(pct, (int, float)) else ""
    return f"Market 9:15 pe khulega. Nifty {close:,.0f}{tail}." if close else "Market 9:15 pe khulega."


SECTIONS: list[tuple[str, Callable]] = [("calendar", calendar), ("shiori", shiori), ("radar", radar), ("needs_you", needs_you), ("mails", mails), ("rehearse", rehearse), ("freelance", freelance), ("founders", founders), ("claude", claude), ("saved", saved), ("market", market), ("world", world), ("suggestions", suggestions)]


def build(ctx) -> str:
    """ctx: chores.Ctx (data, workdir, state, now)."""
    import chores

    now = ctx.now
    lines = [f"Good morning Shailesh. Aaj {DAYS[now.weekday()]}, {now:%d %b}."]
    if now.hour >= 12:
        lines[0] = f"Aaj ka brief der se (laptop band tha). {DAYS[now.weekday()]}, {now:%d %b}."
    def part(section):
        try:
            return section[1](now)
        except Exception:  # Shiori signed out, Radar down, no network: skip that part
            return None
    with ThreadPoolExecutor(len(SECTIONS)) as pool:  # most of them wait for the network
        lines += filter(None, pool.map(part, SECTIONS))
    if held := chores.take_held(ctx.data):
        lines.append("Raat ki khabar: " + " | ".join(h["text"][:120] for h in held[-5:]))
    for check in (chores.check_disk, chores.check_battery):
        try:
            text, alert = check(chores.Ctx(ctx.data, ctx.workdir, {}, now))
            if alert or "kam hai" in text:
                lines.append(text)
        except Exception:
            continue
    try:
        text, alert = chores.check_git(chores.Ctx(ctx.data, ctx.workdir, {}, now))
        if alert:
            lines.append(text)
    except Exception:
        pass
    if len(lines) == 1:
        lines.append("Aaj koi naya kaam ya khabar nahi hai.")
    text = "\n".join(lines)
    out = ctx.data / "briefs"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{now:%Y-%m-%d}.md").write_text(text + "\n", encoding="utf-8")
    return text


def today(data: pathlib.Path, workdir: pathlib.Path, now: datetime.datetime | None = None) -> str:
    """Today's brief from disk, or a fresh one if it hasn't been made yet."""
    import chores

    now = now or datetime.datetime.now()
    f = data / "briefs" / f"{now:%Y-%m-%d}.md"
    if f.exists():
        return f.read_text(encoding="utf-8").strip()
    return build(chores.Ctx(data, workdir, {}, now))
