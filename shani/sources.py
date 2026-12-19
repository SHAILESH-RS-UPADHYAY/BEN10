"""More of your data for Shani, without OAuth apps that expire every 7 days:

  Calendar  your calendar's private iCal address (Google Calendar: Settings > your calendar > "Secret address in iCal
            format"; Outlook: Publish calendar > ICS). Read-only. Save it once:
            python -c "import keyring; keyring.set_password('shani', 'CALENDAR_ICS_URL', input('ics url: '))"
  Drive     the folder Google Drive for desktop keeps in sync (default G:/My Drive, or SHANI_DRIVE_DIR). Search is by
            file name, and inside .txt / .md / .csv / .docx files. Read-only.

Repeating events: daily and weekly rules (with INTERVAL, BYDAY, UNTIL, COUNT and EXDATE) are expanded; anything rarer
shows on its first date only.
"""
import datetime
import os
import pathlib
import re
import zipfile
from zoneinfo import ZoneInfo

DAYS = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}


# ── Calendar (iCal) ──

def _unfold(text: str) -> list[str]:
    out = []
    for line in text.replace("\r\n", "\n").split("\n"):
        if line[:1] in (" ", "\t") and out:
            out[-1] += line[1:]
        else:
            out.append(line)
    return out


def _when(value: str, params: str, local) -> tuple[datetime.datetime, bool]:
    """(local datetime, all_day)."""
    if "VALUE=DATE" in params or re.fullmatch(r"\d{8}", value):
        d = datetime.datetime.strptime(value[:8], "%Y%m%d")
        return d.replace(tzinfo=local), True
    dt = datetime.datetime.strptime(value.rstrip("Z")[:15], "%Y%m%dT%H%M%S")
    if value.endswith("Z"):
        dt = dt.replace(tzinfo=datetime.UTC)
    elif m := re.search(r"TZID=([^;:]+)", params):
        try:
            dt = dt.replace(tzinfo=ZoneInfo(m[1]))
        except Exception:  # Windows-style zone names: treat as local time
            dt = dt.replace(tzinfo=local)
    else:
        dt = dt.replace(tzinfo=local)
    return dt.astimezone(local), False


def parse_ics(text: str, local=None) -> list[dict]:
    local = local or datetime.datetime.now().astimezone().tzinfo
    events, cur = [], None
    for line in _unfold(text):
        if line == "BEGIN:VEVENT":
            cur = {"exdate": []}
        elif line == "END:VEVENT" and cur is not None:
            if "start" in cur:
                events.append(cur)
            cur = None
        elif cur is not None and ":" in line:
            head, value = line.split(":", 1)
            name, _, params = head.partition(";")
            if name == "DTSTART":
                cur["start"], cur["all_day"] = _when(value, params, local)
            elif name == "DTEND":
                cur["end"], _ = _when(value, params, local)
            elif name in ("SUMMARY", "LOCATION"):
                cur[name.lower()] = value.replace("\\,", ",").replace("\\n", " ").replace("\\;", ";").strip()
            elif name == "RRULE":
                cur["rrule"] = dict(p.split("=", 1) for p in value.split(";") if "=" in p)
            elif name == "EXDATE":
                cur["exdate"] += [_when(v, params, local)[0] for v in value.split(",")]
            elif name == "STATUS":
                cur["status"] = value
    return events


def _occurrences(ev: dict, start: datetime.datetime, end: datetime.datetime):
    first, rule = ev["start"], ev.get("rrule")
    length = (ev.get("end") or first) - first
    if not rule or rule.get("FREQ") not in ("DAILY", "WEEKLY"):
        if start <= first < end or (first < start < first + length):
            yield first
        return
    step = max(1, int(rule.get("INTERVAL", 1)))
    count = int(rule["COUNT"]) if "COUNT" in rule else None
    until = _when(rule["UNTIL"], "", first.tzinfo)[0] if "UNTIL" in rule else None
    days = [DAYS[d[-2:]] for d in rule.get("BYDAY", "").split(",") if d[-2:] in DAYS] or [first.weekday()]
    n, day = 0, first
    while day < end and (until is None or day <= until) and n < 5000:
        week_ok = rule["FREQ"] == "DAILY" or ((day.date() - first.date()).days // 7) % step == 0
        day_ok = (rule["FREQ"] == "DAILY" and ((day.date() - first.date()).days % step == 0)) or \
                 (rule["FREQ"] == "WEEKLY" and day.weekday() in days)
        if day_ok and week_ok and day >= first:
            n += 1
            if count is not None and n > count:
                return
            if day >= start and day not in ev["exdate"]:
                yield day
        day += datetime.timedelta(days=1)


def events_between(events: list[dict], start: datetime.datetime, end: datetime.datetime) -> list[dict]:
    out = []
    for ev in events:
        if ev.get("status") == "CANCELLED":
            continue
        for when in _occurrences(ev, start, end):
            out.append({"start": when, "all_day": ev.get("all_day", False), "title": ev.get("summary", "(no title)"),
                        "where": ev.get("location", "")})
    return sorted(out, key=lambda e: e["start"])


def calendar(days: int = 1, fetch=None, now: datetime.datetime | None = None) -> list[dict]:
    """Events from now for `days` days, from the saved iCal address."""
    import config
    import httpx

    url = config.secret("CALENDAR_ICS_URL")
    if not url:
        raise RuntimeError("calendar ka iCal address set nahi (docs/EXTRAS.md)")
    if fetch is None:
        import netsafe

        if not netsafe.public_url(url):
            raise RuntimeError("calendar ka address laptop/ghar ke network ke andar ka hai; public https iCal link do")
    text = fetch(url) if fetch else httpx.get(url, timeout=20, follow_redirects=False).text
    now = now or datetime.datetime.now().astimezone()
    day0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return events_between(parse_ics(text, now.tzinfo), day0, day0 + datetime.timedelta(days=days))


def say_events(events: list[dict]) -> str | None:
    if not events:
        return None
    parts = [("pura din" if e["all_day"] else f"{e['start']:%H:%M}") + f" {e['title']}" for e in events[:5]]
    more = f" aur {len(events) - 5} aur" if len(events) > 5 else ""
    return f"Aaj calendar me {len(events)}: " + ", ".join(parts) + more + "."


# ── Drive (the synced folder) ──

TEXT = {".txt", ".md", ".csv", ".json"}


def drive_dir() -> pathlib.Path:
    return pathlib.Path(os.environ.get("SHANI_DRIVE_DIR", "G:/My Drive"))


def _docx_text(p: pathlib.Path) -> str:
    try:
        with zipfile.ZipFile(p) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="ignore")
        return re.sub(r"<[^>]+>", " ", xml)
    except (zipfile.BadZipFile, KeyError, OSError):
        return ""


def drive_search(query: str, root: pathlib.Path | None = None, limit: int = 10, max_files: int = 20000) -> list[dict]:
    root = root or drive_dir()
    if not root.is_dir():
        raise RuntimeError(f"Drive folder nahi mila: {root} (Google Drive for desktop chalu hai? SHANI_DRIVE_DIR)")
    words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 1]
    if not words:
        return []
    hits, seen = [], 0
    for p in root.rglob("*"):
        if not p.is_file() or p.name.startswith((".", "~$")):
            continue
        seen += 1
        if seen > max_files:
            break
        name = p.name.lower()
        score = sum(3 for w in words if w in name)
        snippet = ""
        if p.suffix.lower() in TEXT | {".docx"} and p.stat().st_size < 5_000_000:
            body = _docx_text(p) if p.suffix.lower() == ".docx" else p.read_text(encoding="utf-8", errors="ignore")
            low = body.lower()
            found = [w for w in words if w in low]
            score += len(found)
            if found:
                i = low.find(found[0])
                snippet = " ".join(body[max(0, i - 80): i + 160].split())
        if score:
            hits.append({"path": str(p.relative_to(root)), "score": score, "snippet": snippet,
                         "modified": datetime.date.fromtimestamp(p.stat().st_mtime).isoformat()})
    return sorted(hits, key=lambda h: (-h["score"], h["path"]))[:limit]
