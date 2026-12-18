"""The approval queue between the guard hook and your phone/HUD, and the PIN for red calls.

The hook adds a request and waits. server.py lists pending requests and records your answer.
The model never sees this queue and can't answer it: only the HUD/phone (over a trusted network) can.

PIN: set it once on the laptop with  python shani/guard/approvals.py set-pin
Only a salted scrypt hash is stored (shani/data/pin.json, gitignored). Five wrong tries lock red approvals for 15 minutes.
"""
import datetime
import getpass
import hashlib
import hmac
import json
import pathlib
import secrets
import sqlite3
import sys
import time

MAX_TRIES, LOCK_SECONDS = 5, 15 * 60

_SCHEMA = """CREATE TABLE IF NOT EXISTS requests (
    id TEXT PRIMARY KEY,
    at TEXT NOT NULL,
    session TEXT,
    tool TEXT NOT NULL,
    level TEXT NOT NULL,
    reason TEXT,
    detail TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    decided_at TEXT,
    decided_by TEXT
)"""


def _con(db: pathlib.Path) -> sqlite3.Connection:
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db, timeout=30)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute(_SCHEMA)
    con.row_factory = sqlite3.Row
    return con


def _now() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def request(db: pathlib.Path, *, session: str, tool: str, level: str, reason: str, detail: str) -> str:
    rid = secrets.token_hex(6)
    with _con(db) as con:
        con.execute("INSERT INTO requests (id, at, session, tool, level, reason, detail) VALUES (?,?,?,?,?,?,?)",
                    (rid, _now(), session, tool, level, reason, detail[:4000]))
    return rid


def status(db: pathlib.Path, rid: str) -> str:
    with _con(db) as con:
        row = con.execute("SELECT status FROM requests WHERE id=?", (rid,)).fetchone()
    return row["status"] if row else "missing"


def wait(db: pathlib.Path, rid: str, timeout: float, poll: float = 0.5) -> str:
    """Block until approved/denied or timeout. A timeout counts as denied and is recorded as expired."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        s = status(db, rid)
        if s != "pending":
            return s
        time.sleep(poll)
    with _con(db) as con:
        con.execute("UPDATE requests SET status='expired', decided_at=? WHERE id=? AND status='pending'", (_now(), rid))
    return status(db, rid)


def pending(db: pathlib.Path) -> list[dict]:
    if not db.exists():
        return []
    with _con(db) as con:
        return [dict(r) for r in con.execute("SELECT id, at, tool, level, reason, detail FROM requests "
                                             "WHERE status='pending' ORDER BY at")]


def decide(db: pathlib.Path, data: pathlib.Path, rid: str, approve: bool, pin: str = "", by: str = "") -> tuple[bool, str]:
    """Record an answer. Red requests need the right PIN to approve; denying never needs one."""
    with _con(db) as con:
        row = con.execute("SELECT level, status FROM requests WHERE id=?", (rid,)).fetchone()
        if not row:
            return False, "request not found"
        if row["status"] != "pending":
            return False, f"already {row['status']}"
        if approve and row["level"] == "red":
            ok, msg = check_pin(data, pin)
            if not ok:
                return False, msg
        new = "approved" if approve else "denied"
        con.execute("UPDATE requests SET status=?, decided_at=?, decided_by=? WHERE id=? AND status='pending'",
                    (new, _now(), by, rid))
    return True, new


# ── PIN ──

def _pin_file(data: pathlib.Path) -> pathlib.Path:
    return data / "pin.json"


def _derive(pin: str, salt: bytes) -> str:
    return hashlib.scrypt(pin.encode(), salt=salt, n=2 ** 14, r=8, p=1).hex()


def set_pin(data: pathlib.Path, pin: str) -> None:
    if not (pin.isdigit() and 6 <= len(pin) <= 12):
        raise ValueError("PIN should be 6 to 12 digits")
    salt = secrets.token_bytes(16)
    data.mkdir(parents=True, exist_ok=True)
    _pin_file(data).write_text(json.dumps({"salt": salt.hex(), "hash": _derive(pin, salt), "fails": 0, "locked_until": 0}))


def check_pin(data: pathlib.Path, pin: str) -> tuple[bool, str]:
    f = _pin_file(data)
    if not f.exists():
        return False, "no PIN set yet: run  python shani/guard/approvals.py set-pin  on the laptop"
    st = json.loads(f.read_text())
    if time.time() < st.get("locked_until", 0):
        return False, "too many wrong PINs, red approvals are locked for a while"
    if hmac.compare_digest(_derive(pin or "", bytes.fromhex(st["salt"])), st["hash"]):
        st["fails"] = 0
        f.write_text(json.dumps(st))
        return True, "ok"
    st["fails"] = st.get("fails", 0) + 1
    if st["fails"] >= MAX_TRIES:
        st["fails"], st["locked_until"] = 0, time.time() + LOCK_SECONDS
    f.write_text(json.dumps(st))
    return False, "wrong PIN"


if __name__ == "__main__" and sys.argv[1:] == ["set-pin"]:
    here = pathlib.Path(__file__).resolve().parents[1] / "data"
    first = getpass.getpass("New PIN (6-12 digits): ")
    if first != getpass.getpass("Again: "):
        sys.exit("PINs didn't match")
    set_pin(here, first)
    print("PIN saved (only its hash is stored)")
