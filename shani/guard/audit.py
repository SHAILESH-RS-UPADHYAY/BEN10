"""Append-only audit log in SQLite with a hash chain.

Each row stores the hash of the row before it, so changing or deleting any old row breaks verify().
Idea adapted from OpenJarvis security/audit.py (Copyright the OpenJarvis authors, Apache-2.0); rewritten small for Shani.
"""
import datetime
import hashlib
import json
import pathlib
import sqlite3

import redact

_SCHEMA = """CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    session TEXT,
    kind TEXT NOT NULL,
    tool TEXT,
    level TEXT,
    decision TEXT,
    detail TEXT,
    prev_hash TEXT NOT NULL,
    row_hash TEXT NOT NULL
)"""


def _connect(db: pathlib.Path) -> sqlite3.Connection:
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db, timeout=30)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute(_SCHEMA)
    return con


def _hash(prev: str, row: tuple) -> str:
    return hashlib.sha256((prev + "|" + json.dumps(row, ensure_ascii=False)).encode()).hexdigest()


def log(db: pathlib.Path, kind: str, *, session: str = "", tool: str = "", level: str = "", decision: str = "",
        detail: str = "") -> str:
    """Add one row and return its hash. Secrets in detail are hidden first."""
    at = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    detail = redact.redact(detail)[:4000]
    with _connect(db) as con:
        con.execute("BEGIN IMMEDIATE")
        prev = (con.execute("SELECT row_hash FROM events ORDER BY id DESC LIMIT 1").fetchone() or [""])[0]
        row = (at, session, kind, tool, level, decision, detail)
        h = _hash(prev, row)
        con.execute("INSERT INTO events (at, session, kind, tool, level, decision, detail, prev_hash, row_hash) "
                    "VALUES (?,?,?,?,?,?,?,?,?)", (*row, prev, h))
    return h


def verify(db: pathlib.Path) -> tuple[bool, int | None]:
    """(True, None) if the chain is whole, else (False, id of the first bad row)."""
    if not db.exists():
        return True, None
    prev = ""
    with _connect(db) as con:
        for rid, *row, stored_prev, stored in con.execute(
                "SELECT id, at, session, kind, tool, level, decision, detail, prev_hash, row_hash FROM events ORDER BY id"):
            if stored_prev != prev or _hash(prev, tuple(row)) != stored:
                return False, rid
            prev = stored
    return True, None


def recent(db: pathlib.Path, limit: int = 50) -> list[dict]:
    if not db.exists():
        return []
    with _connect(db) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(
            "SELECT id, at, session, kind, tool, level, decision, detail FROM events ORDER BY id DESC LIMIT ?", (limit,))]
