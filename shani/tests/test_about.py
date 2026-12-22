"""What she knows about his work: read from the resume, the portfolio and GitHub, each replaced as a whole."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import about  # noqa: E402
import life  # noqa: E402
import vault  # noqa: E402

RESUME = """Asha Rao
AI Engineer | RAG
asha@example.com | +91 98765 43210 | Pune, India

SUMMARY
I build search for shops.

TECHNICAL SKILLS
Languages: Python, SQL
Cloud: Docker

EXPERIENCE
AI Engineer | Jun 2026 \u2013 Present
Shopco (US) | agents for shops
- Built a bot for 20 people.
- Cut p95 from 1.2s to 660ms.

PROJECTS
Finder | Job search | https://finder.example
Next.js, Postgres
- Reads 30 sources.

EDUCATION
B.E. Computer Science | Some University
""".replace("\n", "\r\n")


def test_resume():
    got = about.resume(RESUME)
    assert got == ["Summary: I build search for shops.", "Technical skills: Languages: Python, SQL", "Technical skills: Cloud: Docker",
                   "Experience: AI Engineer, Jun 2026 \u2013 Present; Shopco (US), agents for shops", "Shopco (US): Built a bot for 20 people.",
                   "Shopco (US): Cut p95 from 1.2s to 660ms.", "Projects: Finder, Job search, https://finder.example; Next.js, Postgres",
                   "Finder: Reads 30 sources.", "Education: B.E. Computer Science, Some University"]
    assert not any("@" in x or "98765" in x or "Pune" in x for x in got)


def test_portfolio_and_github():
    d = {"profile": {"phone": "+91 98765 43210"}, "experience": [{"org": "Shopco", "lines": ["\u2192 Tuned a model", "  on our own server", "\u2192 Wrote tests", "# 251"]}],
         "products": [{"name": "Finder", "kind": "Job search", "status": "Live", "text": "Finds jobs.", "stack": ["Python"], "links": [{"href": "https://f.example"}]}]}
    assert about.portfolio(d) == ["Shopco: Tuned a model; on our own server", "Shopco: Wrote tests",
                                  "Project Finder (Job search, Live): Finds jobs. Stack: Python. https://f.example"]
    assert about.github([{"name": "a", "language": None, "description": None, "fork": False}, {"name": "b", "language": "C", "description": "x", "fork": True}]) == [
        "GitHub repo a (no code): no description"]


def test_each_source_is_replaced_and_his_own_words_stay(tmp_path):
    db = tmp_path / "vault.db"
    vault.remember("Docker ka course kiya", "work", db)
    assert about.refresh(db, {"resume": lambda: ["Knows Docker", "Knows SQL"], "github": lambda: ["Repo finder"]}) == "Tumhare baare me padha: resume 2, github 1."
    said = about.refresh(db, {"resume": lambda: ["Knows Docker"], "github": lambda: 1 / 0, "portfolio": lambda: []})
    assert said == "Tumhare baare me padha: resume 1, github nahi mila (ZeroDivisionError), portfolio 0."
    assert {(f["text"], f["source"]) for f in vault.search("", 50, db)} == {("Docker ka course kiya", "Shailesh"), ("Knows Docker", "resume"), ("Repo finder", "github")}
    assert vault.search("", 1, db)[0]["source"] == "Shailesh"  # what he said comes first


def test_an_older_vault_gets_the_source_column(tmp_path):
    import sqlite3

    with sqlite3.connect(tmp_path / "vault.db") as c:
        c.execute("CREATE TABLE facts (id INTEGER PRIMARY KEY, at TEXT, kind TEXT, text TEXT)")
        c.execute("INSERT INTO facts VALUES (1, '2026-12-01', 'fact', 'purani baat')")
    assert vault.search("", path=tmp_path / "vault.db") == [{"id": 1, "at": "2026-12-01", "kind": "fact", "text": "purani baat", "source": "Shailesh"}]


def test_add_to_my_profile(tmp_path):
    for said, kept in {"Mere profile me jodo ki maine Docker ka course kiya": "maine Docker ka course kiya",
                       "\u092e\u0947\u0930\u0940 \u092a\u094d\u0930\u094b\u092b\u093e\u0907\u0932 \u092e\u0947\u0902 \u091c\u094b\u0921\u093c\u094b \u0915\u093f AWS seekha": "AWS seekha",
                       "profile me add karo: Kubernetes ka project banaya": "Kubernetes ka project banaya"}.items():
        assert life.handle(said, tmp_path) == f"Profile me jod diya: {kept}"
        assert vault.search(kept, 1, tmp_path / "vault.db")[0]["text"] == kept
    assert "Kya jodun" in life.handle("mere profile me jodo", tmp_path)
    assert life.handle("mera LinkedIn profile kholo", tmp_path) is None and life.handle("profile kaisi hai", tmp_path) is None
