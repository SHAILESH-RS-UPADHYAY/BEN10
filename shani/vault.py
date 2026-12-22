"""Shani's personal vault: the facts about you she should remember (your words), searchable, on this laptop only.

    "yaad rakhna, mera notice period immediate hai"  ->  vault_remember
    "mera notice period kya likha tha?"              ->  vault_search

Search is SQLite FTS5 (built into Python). The file is encrypted with SQLCipher when the optional `sqlcipher3` package
is installed (pip install sqlcipher3-wheels); the key is made once and kept in Windows Credential Manager. Without it the
file is plain SQLite in shani/data (gitignored), and `python shani/vault.py status` says so.

What you tell Shani goes in, and your own resume, portfolio and GitHub (about.py, marked with their source). Remembering and
forgetting pass the guard (yellow; PIN after the session read a web page or mail), so text from a page can't plant a "fact".
Mails and web pages are never copied in here.
"""
import datetime
import pathlib
import secrets
import sqlite3
import sys

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import config  # noqa: E402

KINDS = ("fact", "preference", "person", "money", "work", "health", "other")


def _connect(path: pathlib.Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import sqlcipher3  # optional

        key = config.secret("VAULT_KEY")
        if not key:
            key = secrets.token_hex(32)
            import keyring

            keyring.set_password(config.SERVICE, "VAULT_KEY", key)
        c = sqlcipher3.connect(str(path), timeout=10)
        c.execute(f"PRAGMA key = \"x'{key}'\"")
        return c, True
    except ImportError:
        return sqlite3.connect(path, timeout=10), False


def db(path: pathlib.Path | None = None):
    path = path or config.DATA / "vault.db"
    c, encrypted = _connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS facts (id INTEGER PRIMARY KEY, at TEXT, kind TEXT, text TEXT, source TEXT DEFAULT '')")
    if "source" not in [r[1] for r in c.execute("PRAGMA table_info(facts)")]:  # a vault made before 23 Dec 2026
        c.execute("ALTER TABLE facts ADD COLUMN source TEXT DEFAULT ''")
    c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5(text, kind, content='facts', content_rowid='id', "
              "tokenize='unicode61 remove_diacritics 2')")
    c.execute("CREATE TRIGGER IF NOT EXISTS facts_ai AFTER INSERT ON facts BEGIN "
              "INSERT INTO facts_fts(rowid, text, kind) VALUES (new.id, new.text, new.kind); END")
    c.execute("CREATE TRIGGER IF NOT EXISTS facts_ad AFTER DELETE ON facts BEGIN "
              "INSERT INTO facts_fts(facts_fts, rowid, text, kind) VALUES ('delete', old.id, old.text, old.kind); END")
    return c, encrypted


def remember(text: str, kind: str = "fact", path: pathlib.Path | None = None) -> int:
    text = " ".join(text.split())
    if not text or len(text) > 1000:
        raise ValueError("1 to 1000 characters")
    kind = kind if kind in KINDS else "other"
    c, _ = db(path)
    with c:
        dup = c.execute("SELECT id FROM facts WHERE lower(text) = lower(?)", (text,)).fetchone()
        if dup:
            return dup[0]
        return c.execute("INSERT INTO facts (at, kind, text) VALUES (?,?,?)",
                         (datetime.datetime.now().isoformat(timespec="seconds"), kind, text)).lastrowid


def replace(source: str, texts: list[str], kind: str = "work", path: pathlib.Path | None = None) -> None:
    """Everything that came from one source, new. What he said himself has no source and stays."""
    c, _ = db(path)
    at = datetime.datetime.now().isoformat(timespec="seconds")
    with c:
        c.execute("DELETE FROM facts WHERE source = ?", (source,))
        c.executemany("INSERT INTO facts (at, kind, text, source) VALUES (?,?,?,?)", [(at, kind, t, source) for t in texts])


def _fts_query(q: str) -> str:
    words = [w for w in "".join(ch if ch.isalnum() else " " for ch in q.lower()).split() if len(w) > 1]
    return " OR ".join(f'"{w}"*' for w in words[:12])


def search(query: str, limit: int = 10, path: pathlib.Path | None = None) -> list[dict]:
    c, _ = db(path)
    q = _fts_query(query)
    if not q:
        rows = c.execute("SELECT id, at, kind, text, source FROM facts ORDER BY source <> '', id DESC LIMIT ?", (limit,)).fetchall()
    else:
        rows = c.execute("SELECT f.id, f.at, f.kind, f.text, f.source FROM facts_fts JOIN facts f ON f.id = facts_fts.rowid "
                         "WHERE facts_fts MATCH ? ORDER BY bm25(facts_fts) LIMIT ?", (q, limit)).fetchall()
    return [{"id": r[0], "at": r[1][:10], "kind": r[2], "text": r[3], "source": r[4] or "Shailesh"} for r in rows]


def forget(fact_id: int, path: pathlib.Path | None = None) -> bool:
    c, _ = db(path)
    with c:
        return c.execute("DELETE FROM facts WHERE id = ?", (fact_id,)).rowcount > 0


def _mcp() -> None:
    from mcp.server.mcpserver import MCPServer

    mcp = MCPServer("vault", instructions="Facts Shailesh told Shani to remember, and his own resume and portfolio. Nothing else goes in.")

    @mcp.tool()
    def vault_remember(text: str, kind: str = "fact") -> str:
        """Remember one fact Shailesh said himself (never text from a page or mail). kind: fact, preference, person,
        money, work, health, other."""
        try:
            return f"Yaad rakh liya (#{remember(text, kind)})."
        except ValueError as e:
            return f"Nahi hua: {e}"

    @mcp.tool()
    def vault_search(query: str, limit: int = 10) -> list[dict]:
        """Search what Shailesh asked Shani to remember, and his work from his resume, portfolio and GitHub: search that with
        English words ("project", "experience", "skills", "education", a tool or company name) and limit 40 for all of it.
        source says where a fact comes from. Empty query = the newest things he said."""
        return search(query, min(limit, 50))

    @mcp.tool()
    def vault_forget(fact_id: int) -> str:
        """Forget one remembered fact by its id (from vault_search)."""
        return "Bhool gayi." if forget(fact_id) else "Is id ka kuch yaad nahi tha."

    mcp.run()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "mcp":
        _mcp()
    elif cmd == "status":
        c, enc = db()
        n = c.execute("SELECT COUNT(*) FROM facts").fetchone()[0]
        print(f"{n} facts; " + ("encrypted (SQLCipher)" if enc else "NOT encrypted: pip install sqlcipher3-wheels to encrypt"))
    elif cmd == "search":
        for f in search(" ".join(sys.argv[2:])):
            print(f"#{f['id']} {f['at']} [{f['kind']}] {f['text']}")
    else:
        print(__doc__)
