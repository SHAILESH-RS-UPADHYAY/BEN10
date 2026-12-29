"""What Windows has told him and he has not looked at yet: the notifications that wait in its notification centre.

    "koi alert aaya?", "notifications padho", "kya naya aaya"

Windows keeps them in a file of its own (wpndatabase.db, SQLite). It is only read here: nothing is marked as seen, nothing is
removed, and no package is needed. What a notification says is somebody else's words. So every line of the answer starts with
"Alert:": no log keeps it, no voice of the internet reads it (speak.PRIVATE), and server.py gives it only to the laptop and to
Tailscale, and never to a model.
"""
import datetime
import os
import pathlib
import re
import sqlite3
import xml.etree.ElementTree as ET

DB = pathlib.Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Notifications" / "wpndatabase.db"
ASK = re.compile(r"^(?:koi |kya koi |mere |mera )?(?:naya |new )?(?:alerts?|notifications?|suchna)(?: aaya| aaye| hai| hain)?(?: kya| hai kya)?$"
                 r"|^(?:alerts?|notifications?) (?:batao|padho|sunao|dikhao)$|^(?:any|read)(?: my| new)? (?:alerts|notifications)$|^kya naya aay[ae](?: hai)?$")


def said(payload) -> str:
    """The words of one notification: its first lines of text."""
    raw = payload if isinstance(payload, str) else bytes(payload or b"").decode("utf-8", "replace")
    if not raw or len(raw) > 65536:
        return ""
    try:
        texts = [" ".join((t.text or "").split()) for t in ET.fromstring(raw).iter("text")]
    except ET.ParseError:
        return ""
    return ": ".join(t for t in texts[:3] if t)[:300]


def app(handler: str) -> str:
    """The program's name out of what Windows calls it: "Microsoft.WindowsTerminal_8wekyb3d8bbwe!App" -> "WindowsTerminal"."""
    name = handler.split("!")[0].split("_")[0]
    name = pathlib.PureWindowsPath(name).stem if "\\" in name else name.split(".")[-1]
    return name or "Windows"


def waiting(db: pathlib.Path = DB, limit: int = 5) -> list[tuple[datetime.datetime, str, str]]:
    """(when it came, from which program, what it says), the newest first. [] when there is none or the file can't be read."""
    try:
        con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=2)
    except sqlite3.Error:
        return []
    try:
        rows = con.execute("SELECT n.ArrivalTime, h.PrimaryId, n.Payload FROM Notification n LEFT JOIN NotificationHandler h ON h.RecordId = n.HandlerId "
                           "WHERE n.Type = 'toast' ORDER BY n.ArrivalTime DESC LIMIT ?", (limit * 3,)).fetchall()
    except sqlite3.Error:
        return []
    finally:
        con.close()
    start = datetime.datetime(1601, 1, 1, tzinfo=datetime.UTC)  # Windows counts time in tenths of a microsecond from here
    got = [(start + datetime.timedelta(microseconds=(at or 0) / 10), app(handler or ""), said(payload)) for at, handler, payload in rows]
    return [row for row in got if row[2]][:limit]


def _ago(then: datetime.datetime, now: datetime.datetime) -> str:
    minutes = max(0, int((now - then).total_seconds() // 60))
    return "abhi" if minutes < 1 else f"{minutes} minute pehle" if minutes < 60 else f"{minutes // 60} ghante pehle" if minutes < 1440 else f"{minutes // 1440} din pehle"


def handle(said_roman: str, db: pathlib.Path = DB, now: datetime.datetime | None = None) -> str | None:
    """The answer to "koi alert aaya?", else None."""
    if not ASK.match(said_roman):
        return None
    rows, now = waiting(db), now or datetime.datetime.now(datetime.UTC)
    if not rows:
        return "Windows me koi alert ruka hua nahi hai."
    return "\n".join(f"Alert: {name}, {_ago(then, now)}: {text}" for then, name, text in rows)
