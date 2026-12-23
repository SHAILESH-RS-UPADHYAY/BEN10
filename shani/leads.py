"""Paid work for Shailesh: fresh freelance and contract posts from free public sources, scored, with the reasons.

    python shani/leads.py          look now; print the best ten and what clients ask for most

"Koi naya kaam mila?" reads the best three. Then "kaam 2 kholo", "kaam 2 ka proposal likho", "kaam 2 bhej diya",
"kaam 2 ka jawab aaya", "kaam 2 hatao". "Maine kitne proposal bheje?" counts them and numbers the ones without an answer.
"Clients kya maang rahe hain?" counts the tools the open posts name. "Aas paas ke client dhoondho" is about nearby.py.

She never bids and never writes to a client: every message goes out from his own hand. Read without a key or a login:
Freelancer.com's public project list, Hacker News "Who is hiring", Himalayas, Remotive, We Work Remotely. Not Reddit (its
robots.txt says no) and nothing behind a sign-in (Upwork, Fiverr, LinkedIn).
"""
import collections
import datetime
import email.utils
import html
import json
import pathlib
import re
import sqlite3
import sys
import threading
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import hindi  # noqa: E402
import nearby  # noqa: E402

GOOD = 70  # from here on a new post is worth a ping
WAIT_DAYS = 4  # without an answer for this long: write once more
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; personal-job-reader/1.0)"}
# Freelancer.com's own numbers for the skills to look at: Python, FastAPI, Next.js, Supabase, AI agents, RAG, LLMs, chatbots, voice, automation, MCP
SKILLS = (13, 2688, 2376, 3283, 3028, 3132, 3376, 3100, 3379, 2837, 2966, 3101, 2878, 3029, 3159, 3300, 3619, 2068, 2916, 2917, 3377,
          2936, 3284, 3378, 3112, 3380, 3381, 3508, 2050, 2823, 2833, 3104, 3517)

FIT = [(re.compile(rx, re.I), points, word) for rx, points, word in (  # what clients write, how close it is to his work, how it is said
    (r"\brag\b|retrieval.augmented|knowledge.?base|vector (db|database|search|store)", 16, "RAG"),
    (r"\bai.agents?\b|agentic|multi.?agent|agent orchestration|\bmcp\b", 16, "AI agent"),
    (r"fine.?tun|\bq?lora\b|\bvllm\b|\bollama\b|local llm|self.hosted (llm|model|assistant)", 16, "model fine-tuning"),
    (r"chat.?bot|whatsapp|ai (customer )?(support|assistant)|support (bot|assistant)", 14, "chatbot"),
    (r"(chrome|browser) extension", 14, "Chrome extension"),
    (r"voice.?(agent|bot|ai|assistant)|ai voice agent|speech.to.text|transcri|deepgram|whisper", 12, "voice AI"),
    (r"\bllms?\b|openai|\bgpt|claude|gemini|langchain|prompt engineer", 10, "LLM"),
    (r"automat|workflow|\bn8n\b|zapier|make\.com", 10, "automation"),
    (r"scrap(e|ing|er)|crawl|data extraction", 10, "scraping"),
    (r"\bpython\b|fastapi|django|flask", 10, "Python"),
    (r"\bnlp\b|natural language|named entity|pytorch|machine learning", 10, "NLP"),
    (r"clinic|therap|patient|doctor|hospital|dental|dentist", 8, "clinic"),
    (r"next\.?js|\breact\b(?!.native)|typescript|full.?stack|web app|dashboard|\bsaas\b|\bmvp\b", 8, "web app"),
    (r"supabase|postgres", 5, "Supabase"),
)]
OTHER = re.compile(  # in the title: somebody else's trade
    r"video|graphic|logo|illustrat|thumbnail|animation|voice.?over|voice talent|writer|writing|copy\b|proofread|translat|data entry|listener|pronunciation|"
    r"virtual assistant|\bseo\b|social media manag|marketing|sales|telemarket|cold call|business development|recruiter|accountant|3d |unity|unreal|game|flutter|"
    r"react native|\bios\b|android|wordpress|magento|\bphp\b|\.net\b|java\b|dynamics 365|salesforce|\bsap\b|firmware|pcb|evaluator|annotat|"
    r"language (project|expert)|subject matter|\bsme\b|trainer|tutor|interview|network of|partner", re.I)
NEVER = re.compile(  # not shown at all: gambling, cheating, rented accounts, money first
    r"aviator|betting|casino|gambl|jackpot|lottery|cash.?out|\b(rent|rental|buy|lend)\b.{0,30}\baccount|account (rent|rental)|verified (upwork|freelancer|fiverr) account|"
    r"\b(thesis|dissertation|homework|self.assessment)\b|\b(my|university|college|school) (assignment|coursework)|(fake|buy|post) (positive )?reviews|"
    r"(registration|security|training|onboarding) (fee|deposit)|\bnsfw\b|adult content|applications closed", re.I)
FLAGS = [(re.compile(rx, re.I), points, word) for rx, points, word in (
    (r"commission.(only|based)|only commission", 40, "sirf commission"),
    (r"\bunpaid\b|equity only|no budget|\bvolunteer\b|for free\b", 40, "paisa nahi"),
    (r"\bt\.me/|telegram (id|me|at)|contact .{0,20}\btelegram\b", 15, "site ke bahar bulate hain"),
    (r"\b(senior|staff|principal|founding|head of)\b|\b([5-9]|1\d)\+? ?(\+|or more)? ?years", 12, "senior maangte hain"),
)]
TOOL_NAMES = ("n8n|Zapier|Make.com|WhatsApp|Telegram|Twilio|Vapi|Retell|ElevenLabs|Deepgram|Slack|Shopify|WordPress|HubSpot|GoHighLevel|Salesforce|Zoho|Airtable|Notion|"
              "Google Sheets|Stripe|Razorpay|Supabase|Firebase|LangGraph|LangChain|CrewAI|LlamaIndex|OpenAI|Claude|Gemini|Ollama|Pinecone|Playwright|Selenium|Scrapy|Django|FastAPI|"
              "Next.js|Node.js|TypeScript|React Native|Flutter|Electron|Docker|Kubernetes|Terraform|AWS|Azure|PostgreSQL|MongoDB|MCP|Power BI|OCR").split("|")
TOOLS = re.compile(rf"(?<![\w.])(?:{'|'.join(map(re.escape, TOOL_NAMES))})(?!\w)", re.I)
HERE_OK = re.compile(r"india|asia|apac|world|anywhere|global|any country", re.I)
ELSEWHERE = re.compile(r"\b(us|usa|u\.s\.|united states|uk|eu|emea|europe|canada|americas|latam|australia|germany)\b", re.I)


def _clean(s: str | None, n: int = 4000) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(s or ""))).split())[:n]


# ── sources: each takes an httpx client and gives posts ──

def _post(key: str, title: str, url: str, at: float, text: str, tags=(), lo=0, hi=0, per="", bids=None, where="", who="") -> dict:
    return {"id": key, "title": _clean(title, 120), "who": _clean(who, 60), "url": url, "at": at, "text": _clean(text), "tags": list(tags), "lo": round(lo or 0),
            "hi": round(hi or lo or 0), "per": per, "bids": bids, "where": where}


def freelancer(c) -> list[dict]:
    r = c.get("https://www.freelancer.com/api/projects/0.1/projects/active/", params=[
        ("compact", "true"), ("limit", 100), ("full_description", "true"), ("job_details", "true"), ("languages[]", "en"),
        ("sort_field", "submitdate"), *(("jobs[]", s) for s in SKILLS)]).raise_for_status().json()["result"]["projects"]
    out = []
    for p in r:
        rate, b = p["currency"]["exchange_rate"], p.get("budget") or {}
        out.append(_post(f"fl{p['id']}", p["title"], f"https://www.freelancer.com/projects/{p['seo_url']}", p["submitdate"], p["description"], [j["name"] for j in p["jobs"]],
                         (b.get("minimum") or 0) * rate, (b.get("maximum") or 0) * rate, "hour" if p["type"] == "hourly" else "fix", (p.get("bid_stats") or {}).get("bid_count") or 0))
    return out


def hackernews(c) -> list[dict]:
    """Contract and part-time posts of this month's "Who is hiring" thread."""
    api = "https://hn.algolia.com/api/v1/search_by_date"
    threads = c.get(api, params={"tags": "story,author_whoishiring", "hitsPerPage": 6}).raise_for_status().json()["hits"]
    top = next(int(t["objectID"]) for t in threads if "who is hiring" in t["title"].lower())
    out = []
    for p in c.get(api, params={"tags": f"comment,story_{top}", "hitsPerPage": 1000}).raise_for_status().json()["hits"]:
        text = _clean(p.get("comment_text"))
        head = text[:300].split(" | ")  # Company | Role | REMOTE (US) | Contract | ...
        remote = next((h for h in head[1:] if re.search(r"\bremote\b", h, re.I)), "")
        if p.get("parent_id") == top and remote and re.search(r"\b(contract(or)?|freelance|part.time)\b", text[:300], re.I):
            out.append(_post(f"hn{p['objectID']}", head[1] if head[1] != remote else head[0], f"https://news.ycombinator.com/item?id={p['objectID']}", p["created_at_i"], text,
                             where=remote[:80], who=head[0]))
    return out


def himalayas(c) -> list[dict]:
    out = {}
    for q in ("AI engineer", "python", "full stack"):
        for j in c.get("https://himalayas.app/jobs/api/search", params={"q": q, "employment_type": "Contractor", "country": "India", "sort": "recent"}).raise_for_status().json()["jobs"]:
            dollars = (j.get("currency") or "USD") == "USD"
            hi = j.get("maxSalary") if dollars else 0
            out[j["guid"]] = _post(f"hi{j['guid'][-60:]}", j["title"], j["applicationLink"], j["pubDate"], j.get("description"), j.get("categories") or (),
                                   j.get("minSalary") if dollars else 0, hi, "hour" if (hi or 0) < 500 else "year", who=j["companyName"])
    return list(out.values())


def remotive(c) -> list[dict]:
    return [_post(f"re{j['id']}", j["title"], j["url"], datetime.datetime.fromisoformat(j["publication_date"]).replace(tzinfo=datetime.UTC).timestamp(),
                  f"{j.get('salary') or ''} {j['description']}", j.get("tags") or (), where=j["candidate_required_location"], who=j["company_name"])
            for j in c.get("https://remotive.com/api/remote-jobs").raise_for_status().json()["jobs"] if j["job_type"] in ("contract", "freelance", "part_time")]


def weworkremotely(c) -> list[dict]:
    return [_post(f"ww{i.findtext('guid')[-60:]}", i.findtext("title").split(": ", 1)[-1], i.findtext("link"), email.utils.parsedate_to_datetime(i.findtext("pubDate")).timestamp(),
                  i.findtext("description"), re.split(r", (?:and )?", i.findtext("skills") or ""), where=i.findtext("region") or "", who=i.findtext("title").split(": ")[0])
            for i in ET.fromstring(c.get("https://weworkremotely.com/remote-jobs.rss").raise_for_status().content).iter("item") if i.findtext("type") == "Contract"]


SOURCES: dict[str, tuple[str, float, Callable]] = {  # name -> how it is said, hours between two looks, reader
    "freelancer": ("Freelancer", .9, freelancer), "hackernews": ("Hacker News", 6, hackernews), "himalayas": ("Himalayas", 6, himalayas),
    "remotive": ("Remotive", 6, remotive), "weworkremotely": ("We Work Remotely", 6, weworkremotely)}
NEAR = {"nearby": ("Aas paas", 6 * 24, None)}  # businesses around him with a broken website; takes minutes, so look_near() reads it
SITES = ("https://www.freelancer.com/", "https://news.ycombinator.com/", "https://himalayas.app/", "https://remotive.com/", "https://weworkremotely.com/")


# ── how good is it ──

def score(x: dict, now: float) -> tuple[int, str]:
    """0 to 100 and the reasons in words. 0 means: do not show."""
    head, days = f"{x['title']} {', '.join(x['tags'])}", (now - x["at"]) / 86400
    board = x["bids"] is None  # a job board; Freelancer.com says how many have bid
    if m := NEVER.search(f"{x['title']} {x['text']}"):
        return 0, m[0]
    if days > (30 if board else 7) or not x["url"].startswith(SITES):
        return 0, "purana"
    if x["where"] and not HERE_OK.search(x["where"]) and ELSEWHERE.search(x["where"]):
        return 0, f"sirf {x['where']}"
    hits = [(p if rx.search(head) else p // 2, word) for rx, p, word in FIT if rx.search(head) or rx.search(x["text"])]
    hits.sort(key=lambda h: -h[0])
    total, why = 10 + min(50, sum(p for p, _ in hits)), [", ".join(w for _, w in hits[:3])] if hits else []
    if m := OTHER.search(x["title"]):
        total -= 30
        why.append(f"title me {m[0].strip().lower()} hai")
    total += round(15 * .5 ** (days / (4 if board else .4)))
    if not board:
        total += next(p for most, p in ((5, 15), (15, 12), (30, 6), (60, 0), (100, -8), (200, -18), (9e9, -28)) if x["bids"] <= most)
    steps = {"fix": ((1000, 15), (500, 11), (250, 7), (100, 2)), "hour": ((40, 15), (20, 10), (12, 4), (8, -4)), "year": ((40000, 15), (20000, 10), (10000, 5))}.get(x["per"], ())
    total += next((p for least, p in steps if x["hi"] >= least), -10) if x["hi"] else 3
    for rx, minus, word in FLAGS:
        if rx.search(x["title"] if word.startswith("senior") else f"{x['title']} {x['text']}"):
            total -= minus
            why.append(word)
    return max(1, min(100, total)), ", ".join(why)


# ── kept on the laptop, in data/leads.db ──

def _db(data: pathlib.Path) -> sqlite3.Connection:
    c = sqlite3.connect(data / "leads.db", timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript("""
        CREATE TABLE IF NOT EXISTS leads (id TEXT PRIMARY KEY, source TEXT, title TEXT, who TEXT, url TEXT, at REAL, text TEXT, tags TEXT, lo INTEGER, hi INTEGER,
            per TEXT, bids INTEGER, score INTEGER, why TEXT, status TEXT DEFAULT 'new', moved REAL, n INTEGER, told INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS looked (source TEXT PRIMARY KEY, at REAL);""")
    return c


def refresh(data: pathlib.Path, now: float | None = None, sources: dict | None = None) -> list[str]:
    """Read every source whose turn it is; returns the names that failed. A post that is gone there is gone here too: Freelancer.com
    allows a day's copy, no more. Of those he wrote to, the title and the link stay."""
    import httpx

    now = now or time.time()
    with closing(_db(data)) as c:
        last = {r["source"]: r["at"] for r in c.execute("SELECT * FROM looked")}
        due = {k: v[2] for k, v in (sources or SOURCES).items() if now - last.get(k, 0) > v[1] * 3600}

        def read(fn):
            try:
                return fn(web)
            except Exception as e:  # one site down or changed: the others still count
                return e

        with httpx.Client(timeout=30, headers=AGENT, follow_redirects=True) as web, ThreadPoolExecutor(5) as pool:
            got = dict(zip(due, pool.map(read, due.values()), strict=True))
        for name, posts in got.items():
            if isinstance(posts, Exception):  # not at every question: a dead site costs half a minute
                with c:
                    c.execute("INSERT OR REPLACE INTO looked VALUES (?, ?)", (name, now - .75 * 3600 * (sources or SOURCES)[name][1]))
                continue
            rows = [{**p, "source": name, "tags": json.dumps(p["tags"]), "score": s, "why": why}
                    for p in posts for s, why in [(p["score"], p["why"]) if "score" in p else score(p, now)] if s]
            ids = json.dumps([r["id"] for r in rows])
            with c:
                c.execute("DELETE FROM leads WHERE source = ? AND status IN ('new', 'no') AND id NOT IN (SELECT value FROM json_each(?))", (name, ids))
                c.execute("UPDATE leads SET text = '' WHERE source = ? AND id NOT IN (SELECT value FROM json_each(?))", (name, ids))
                c.executemany("INSERT INTO leads (id, source, title, who, url, at, text, tags, lo, hi, per, bids, score, why) VALUES (:id, :source, :title, :who, :url, :at, :text,"
                              " :tags, :lo, :hi, :per, :bids, :score, :why) ON CONFLICT(id) DO UPDATE SET bids = excluded.bids, score = excluded.score, why = excluded.why,"
                              " text = excluded.text, title = excluded.title", rows)
                c.execute("INSERT OR REPLACE INTO looked VALUES (?, ?)", (name, now))
    return [k for k, v in got.items() if isinstance(v, Exception)]


_near = threading.Lock()


def look_near(data: pathlib.Path) -> bool:
    """Starts a look at the businesses nearby when the last one is a week old, beside everything else. True while one is running."""
    with closing(_db(data)) as c:
        last = c.execute("SELECT at FROM looked WHERE source = 'nearby'").fetchone()
    if last and time.time() - last["at"] < NEAR["nearby"][1] * 3600:
        return _near.locked()
    if _near.acquire(blocking=False):
        def go():
            try:
                refresh(data, sources={"nearby": (*NEAR["nearby"][:2], lambda web: nearby.read(data))})
            finally:
                _near.release()
        threading.Thread(target=go, name="nearby", daemon=True).start()
    return True


def _numbered(c: sqlite3.Connection, rows: list) -> list[dict]:
    """These are kaam 1, 2, 3 from now on."""
    out = [{**dict(r), "n": i} for i, r in enumerate(rows, 1)]
    c.execute("UPDATE leads SET n = NULL")
    c.executemany("UPDATE leads SET n = ? WHERE id = ?", [(r["n"], r["id"]) for r in out])
    return out


def best(data: pathlib.Path, limit: int = 3, least: int = 40, near: bool = False) -> list[dict]:
    """The best open posts, one per company, or the businesses nearby; numbered so that he can say "kaam 2 kholo"."""
    out, seen = [], set()
    with closing(_db(data)) as c, c:
        for r in c.execute("SELECT * FROM leads WHERE status = 'new' AND score >= ? AND (source = 'nearby') = ? ORDER BY score DESC, at DESC", (least, near)):
            if len(out) < limit and (not r["who"] or r["who"] not in seen):
                seen.add(r["who"])
                out.append(r)
        return _numbered(c, out)


def get(data: pathlib.Path, n: int) -> dict | None:
    with closing(_db(data)) as c:
        r = c.execute("SELECT * FROM leads WHERE n = ?", (n,)).fetchone()
    return dict(r) if r else None


MOVES = {"sent": "bhej diya, {days} din me jawab na aaye to yaad dilaungi", "reply": "jawab aa gaya, likh liya", "won": "mil gaya, badhai ho", "no": "hata diya"}


def mark(data: pathlib.Path, n: int, status: str, now: float | None = None) -> str:
    if status not in MOVES:
        raise ValueError(f"status must be one of {', '.join(MOVES)}")
    if not (r := get(data, n)):
        return f"Kaam {n} list me nahi hai."
    with closing(_db(data)) as c, c:
        c.execute("UPDATE leads SET status = ?, moved = ? WHERE id = ?", (status, now or time.time(), r["id"]))
    return f"{r['title']}: {MOVES[status].format(days=WAIT_DAYS)}."


# ── in words ──

def say(r: dict, now: float | None = None) -> str:
    if r["source"] == "nearby":
        return f"{r['n']}) {r['title']}, {json.loads(r['tags'])[0]}: {r['why']}."
    hours = ((now or time.time()) - r["at"]) / 3600
    age = "abhi aaya" if hours < 1 else f"{hours:.0f} ghante purana" if hours < 36 else f"{hours / 24:.0f} din purana"
    pay = f"{r['lo']} se {r['hi']} dollar" if r["hi"] > r["lo"] else f"{r['hi']} dollar" if r["hi"] else ""
    pay += {"hour": " ghanta", "year": " saal"}.get(r["per"], "") if pay else ""
    facts = ", ".join(x for x in (pay, f"{r['bids']} bid" if r["bids"] is not None else "", age) if x)
    return f"{r['n']}) {r['title']}{', ' + r['who'] if r['who'] else ''}: {facts}. {r['why']}."


def listing(data: pathlib.Path, limit: int = 3) -> str:
    refresh(data)
    rows = best(data, limit)
    if not rows:
        return "Abhi koi kaam dekhne layak nahi mila. Main har ghante dekhti rehti hoon."
    return f"{len(rows)} kaam: " + " ".join(say(r) for r in rows) + " Bolo 'kaam 1 kholo' ya 'kaam 1 ka proposal likho'."


def listing_near(data: pathlib.Path) -> str:
    busy, rows = look_near(data), best(data, 3, 1, near=True)
    if not rows:
        return "Dekh rahi hoon, do teen minute lagenge. Phir dobara poochna." if busy else "Aas paas aisi koi site nahi mili jisme badi dikkat ho."
    return "Inki website me dikkat hai: " + " ".join(say(r) for r in rows) + " Bolo 'kaam 1 ka proposal likho' ya 'kaam 1 ka demo banao'."


def news(data: pathlib.Path, near: bool = False) -> str | None:
    """New posts (or businesses nearby) worth a ping, the best two; each is told once. They get the numbers after the last list."""
    with closing(_db(data)) as c, c:
        rows = c.execute("SELECT * FROM leads WHERE status = 'new' AND told = 0 AND score >= ? AND (source = 'nearby') = ? ORDER BY score DESC", (GOOD, near)).fetchall()
        c.executemany("UPDATE leads SET told = 1 WHERE id = ?", [(r["id"],) for r in rows])
        top = c.execute("SELECT max(n) FROM leads").fetchone()[0] or 0
        rows = [{**dict(r), "n": r["n"] or top + i} for i, r in enumerate(rows[:2], 1)]
        c.executemany("UPDATE leads SET n = ? WHERE id = ?", [(r["n"], r["id"]) for r in rows])
    return " ".join(say(r) for r in rows) + f" 'Kaam {rows[0]['n']} kholo' ya 'kaam {rows[0]['n']} ka proposal likho'." if rows else None


def stats(data: pathlib.Path, now: float | None = None) -> str:
    with closing(_db(data)) as c, c:
        rows = c.execute("SELECT source, count(*) AS sent, sum(status IN ('reply', 'won')) AS back, sum(status = 'won') AS won FROM leads "
                         "WHERE status IN ('sent', 'reply', 'won') AND moved > ? GROUP BY source ORDER BY sent DESC", ((now or time.time()) - 30 * 86400,)).fetchall()
        if not rows:
            return "30 din me kisi client ko likha hua mere paas nahi hai. Likh do to bolo: kaam 1 bhej diya."
        open_ = _numbered(c, c.execute("SELECT * FROM leads WHERE status = 'sent' ORDER BY moved DESC LIMIT 5").fetchall())
    return f"30 din me {sum(r['sent'] for r in rows)} client ko likha: " + ", ".join(
        f"{(SOURCES | NEAR)[r['source']][0]} pe {r['sent']}, {r['back']} jawab" + (f", {r['won']} mila" if r["won"] else "") for r in rows) + "." + (
        " Jawab baaki: " + ", ".join(f"{r['n']}) {r['title']}" for r in open_) + "." if open_ else "")


def demand(data: pathlib.Path, limit: int = 6) -> str:
    """Which tools the open posts name: first the ones his resume and portfolio show, then the ones they don't."""
    import vault

    known = " ".join(f["text"] for f in vault.search("", 1000, data / "vault.db")).lower()
    with closing(_db(data)) as c:
        posts = [f"{r['title']} {r['tags']} {r['text']}" for r in c.execute("SELECT * FROM leads WHERE score >= 25 AND source != 'nearby'")]
    count = collections.Counter(t for p in posts for t in {m.lower() for m in TOOLS.findall(p)})
    name = {t.lower(): t for t in TOOL_NAMES}
    has, new = ([f"{name[t]} {n}" for t, n in count.most_common() if (t in known) == h][:limit] for h in (True, False))
    if not has + new:
        return "Abhi koi post padhi nahi hai."
    return f"{len(posts)} khuli posts me. Jo tumhare resume me hai: {', '.join(has) or 'kuch nahi'}. Jo resume me nahi hai: {', '.join(new) or 'kuch nahi'}."


def brief(data: pathlib.Path, now: float | None = None) -> str | None:
    now = now or time.time()
    lines = [say(r, now) for r in best(data, 2, 60)]
    with closing(_db(data)) as c:
        late = [r["title"] for r in c.execute("SELECT title FROM leads WHERE status = 'sent' AND moved < ? ORDER BY moved DESC LIMIT 3", (now - WAIT_DAYS * 86400,))]
    if lines:
        lines[0] = "Freelance kaam: " + lines[0]
    if late:
        lines.append(f"{WAIT_DAYS} din se jawab nahi aaya, ek baar aur likh do: {', '.join(late)}.")
    return " ".join(lines) or None


# ── what he says ──

NTH = {"pehla": 1, "doosra": 2, "teesra": 3, "chautha": 4, "paanchva": 5}
END = r"(?: (?:kya|hai|hain))*$"
ASK = re.compile(rf"^(?:mere liye )?(?:(?:koi |kuch )?(?:naya )?(?:freelance|contract|paid)(?: ka| wala)? (?:kaam|projects?|client)(?: (?:mila|aaye|dikhao|dhoondho|batao))?{END}"
                 rf"|(?:koi |kuch )?(?:naya )?client (?:mila|aaye|dikhao|dhoondho|batao){END}|(?:koi (?:naya )?|naya )kaam (?:mila|aaye|dhoondho){END})")
ASK_NEAR = re.compile(rf"^(?:mere )?(?:aas ?paas|local|nazdeek)(?: ke| ka| me| wale)* (?:client|business|dukaan|kaam)(?: (?:mila|dikhao|dhoondho|batao))?{END}")
PICK = re.compile(rf"^(?:(?P<nth>{'|'.join(NTH)}) kaam|kaam (?:number )?(?P<n>\d+|{'|'.join(hindi.NUMBERS)}))(?: ko)? (?P<do>.+)$")
DOES = [(re.compile(rf"^(?:{rx})$"), what) for rx, what in (
    (r"kholo|open|open karo|dikhao|chrome me kholo", "open"), (r"(?:bhej|apply kar|bid kar|likh|kar)(?:o)? ?diya|apply kiya|bid kiya", "sent"),
    (r"(?:ka |se )?(?:jawab|reply) (?:aaye|mila|aa gaya)", "reply"), (r"mil gaya|mila|jeet gaya", "won"),
    (r"hatao|hata do|nahi chahiye|nahi karna|chhodo|chhod do", "no"), (r"batao|sunao|padho|kya hai|ke baare me batao", "tell"))]
COUNT = re.compile(r"^(?:maine )?kitne (?:proposal|client|bid)\b.*\b(?:bheje|bheja|likha|likhe|kiye|kiya|diye)\b")
DEMAND = re.compile(rf"^client(?: log)? (?:abhi )?(?:sabse zyada )?kya (?:maang|chah)(?:te)?(?: rah[ae])?{END}|^(?:freelance )?market me (?:kya|kis skill ki) (?:maang|demand){END}")


def handle(said: str, data: pathlib.Path) -> str | None:
    """said: his sentence in the Roman words of hindi.py. The answer, or None when it is about something else."""
    if ASK.match(said):
        return listing(data)
    if ASK_NEAR.match(said):
        return listing_near(data)
    if COUNT.match(said):
        return stats(data)
    if DEMAND.match(said):
        refresh(data)
        return demand(data)
    if not (m := PICK.match(said)) or not (what := next((w for rx, w in DOES if rx.match(m["do"])), None)):
        return None
    n = NTH.get(m["nth"]) or int(hindi.NUMBERS.get(m["n"], 0) or m["n"])
    if not (r := get(data, n)):
        return f"Kaam {n} list me nahi hai. Bolo: koi naya kaam mila?"
    if what == "open":
        import system

        return system.run(system.Action("open", r["url"], f"{r['title']} khol diya."))
    if what == "tell":
        return f"{say(r)} {r['text'][:500]}"
    return mark(data, n, what)


if __name__ == "__main__":
    import config

    print("Nahi khula:", ", ".join(refresh(config.DATA)) or "kuch nahi")
    print("\n".join(f"{r['score']:3}  {say(r)}\n     {r['url']}" for r in best(config.DATA, 10)))
    print(demand(config.DATA))
