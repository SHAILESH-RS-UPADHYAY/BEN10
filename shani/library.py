"""His saved things in one place: reels and posts from Instagram, posts and jobs from LinkedIn, browser bookmarks, songs.

She opens no site for this and none of the links. Each platform hands him a file with what he has saved, and she reads that file.
What he puts into shani/data/inbox is taken in by the chore. A file in Downloads may come from any web page, so the chore only
says that it is there, and "library update karo" takes it in:

  Instagram   the ZIP of "Download your information" with Saved in JSON, or saved_posts.json and saved_collections.json alone:
              the link, whose post it is, when he saved it and his collection. Instagram writes no caption into it.
  LinkedIn    the ZIP of the larger archive: Saved_Items.csv (a link and a date) and Saved Jobs.csv (the job and the company)
  Browser     bookmarks*.html as Chrome, Edge and Firefox write it: link, title, folder
  Songs       songs.txt or gaane.txt in the inbox, a song or a link on each line

Of a ZIP in Downloads she reads the list of names once, and then only the files called like these. Nothing is unpacked.

Every thing stands on a shelf: gym, interview, jobs, ai, coding, hustle, songs, or one with the name of his own collection or
folder. His collection decides first, then the words of the title and of the account. A thing he put somewhere himself stays there.

A title, a name and a folder are somebody else's words. They are kept and shown and never followed: Claude has no tool that reads
this file (guard/rules.py), and what he has saved stays on the laptop. An answer that names a saved thing is one line that starts
with "Library:", so the server writes it into no log and only a voice that lives on the laptop reads it (speak.PRIVATE).

  "library me kya hai"                    how much stands on which shelf
  "interview hacks list do"               the newest five of a shelf, with their links
  "gym wali reels dikhao"                 the same
  "mere songs me se 3 random batao"       three of a shelf, by chance
  "instagram ki saved reels dikhao"       the newest five from one platform
  "library me docker dhoondho"            search in titles, names and links
  "ye save karo <link>"                   one link; "... gym me" names its shelf, and moves a thing that is there already
  "library update karo"                   read the files now
  "instagram ki file kaise mangau"        opens the page where he asks for the file, and says what to pick (also linkedin, bookmarks)
  "library kholo"                         all of it on one page, /shelf (web/shelf.html), where he can also move a thing to another shelf
The page is in English, as her whole dashboard is, so the sentences it names work in English too: "open the library",
"update the library", "how do I get my Instagram file", "save this <link> to gym", "what is in my library".
"""
import csv
import datetime
import html
import html.parser
import io
import json
import pathlib
import random
import re
import sqlite3
import time
import urllib.parse
import webbrowser
import zipfile
from contextlib import closing

import hindi

BIG = 50_000_000  # no list of saved links is this large
OTHER, JOBS, MARK = "baaki", "Saved jobs", "Library: "
SHELVES = {  # shelf: its name, what he calls it, the words in a collection's name, a title or an account that put a thing there
    "gym": ("Gym", r"gym|workout|fitness", r"gym|workouts?|fitness|exercises?|protein|diet|muscles?|abs|yoga|bodybuilding|calisthenics|kasrat"),
    "interview": ("Interview hacks", r"interview (?:hacks?|tips?|reels)", r"interviews?|dsa|leetcode|system design|hr round|aptitude"),
    "jobs": ("Job apply hacks", r"(?:jobs?|naukri)(?: apply)? (?:hacks?|tips?|reels)|job apply", r"jobs?|resume|cv|referrals?|hiring|naukri|career|cover letter|recruiters?|off ?campus|internships?|placements?"),
    "ai": ("AI", r"ai", r"ai|llms?|gpt|chatgpt|claude|gemini|prompts?|machine learning|ml|rag|openai|anthropic|genai"),
    "coding": ("Coding", r"coding|code", r"cod(?:e|ing)|python|javascript|js|react|next\.?js|typescript|github|programming|developers?|backend|frontend|apis?|sql|docker|linux|git"),
    "hustle": ("Side hustle", r"side hustle|hustle|kamai", r"side hustles?|hustle|freelanc(?:e|ing|er)|earn(?:ing)?|income|business|startups?|clients?|money|paisa|kamai|saas|upwork|fiverr"),
    "songs": ("Songs", r"songs?|gaana|gaane|music", r"songs?|music|gaana|gaane|playlists?|lyrics|spotify|remix|lofi"),
}
PLAIN = {"bookmarks bar", "bookmarks toolbar", "bookmarks menu", "other bookmarks", "mobile bookmarks", "favorites bar", "favourites bar", "other favorites", "bookmarks", "imported"}
TRACK = re.compile(r"utm_\w+|igshid|igsh|si|fbclid|gclid|trk|trackingid|refid|lipi", re.I)  # who shared a link, not where it goes
URL = re.compile(r"https?://[^\s\"'<>]+")
FROM = {"instagram": "Instagram", "linkedin": "LinkedIn", "bookmarks": "Bookmarks", "songs": "Gaane"}
HOWTO = {  # the page to open and what to pick there. Meta renames its menus, so both names are said
    "instagram": ("https://accountscenter.instagram.com/info_and_permissions/",
                  "Instagram ka page khol diya. Wahan Download ya Export your information kholo, sirf Saved chuno, format JSON aur date range All time rakho, phir Create. "
                  "File aane me kuch minute se kuch ghante lagte hain, Instagram mail bhejta hai. Use download karke Downloads me rehne do aur bolo: library update karo."),
    "linkedin": ("https://www.linkedin.com/mypreferences/d/download-my-data",
                 "LinkedIn ka page khol diya. Pehla option chuno, bada wala archive, aur Request archive dabao. Mail 24 ghante ke andar aata hai. "
                 "ZIP ko Downloads me rehne do aur bolo: library update karo. Usme saved posts aur saved jobs hain, aur connections ki list bhi."),
    "bookmarks": ("", "Chrome me Ctrl+Shift+O dabao, upar ke teen bindu, phir Export bookmarks, aur file Downloads me save karo. Phir bolo: library update karo."),
}


def _db(data: pathlib.Path) -> sqlite3.Connection:
    c = sqlite3.connect(data / "library.db", timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript("""
        CREATE TABLE IF NOT EXISTS things (url TEXT PRIMARY KEY, title TEXT DEFAULT '', who TEXT DEFAULT '', folder TEXT DEFAULT '', shelf TEXT DEFAULT '',
            mine INTEGER DEFAULT 0, saved REAL DEFAULT 0, source TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS memo (key TEXT PRIMARY KEY, value TEXT);""")
    return c


def memo(data: pathlib.Path, key: str, value: str | None = None) -> str:
    with closing(_db(data)) as c, c:
        if value is not None:
            c.execute("INSERT OR REPLACE INTO memo VALUES (?, ?)", (key, value))
            return value
        r = c.execute("SELECT value FROM memo WHERE key = ?", (key,)).fetchone()
    return r["value"] if r else ""


def asked(data: pathlib.Path, site: str = "instagram", days: int = 3) -> bool:
    """He has asked that platform for his file in the last days, so it is on its way."""
    return time.time() - float(memo(data, "asked " + site) or 0) < days * 86400


def clean(url: str) -> str:
    """A link as one key: http or https, a real host, no tracking tail and no "#...". "" for what is no link."""
    url = url.strip()
    try:
        p = urllib.parse.urlsplit(url)
        host, port = (p.hostname or "").lower(), p.port
    except ValueError:
        return ""
    if p.scheme not in ("http", "https") or "." not in host or p.username or len(url) > 600 or re.search(r"\s", url):
        return ""
    query = urllib.parse.urlencode([(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True) if not TRACK.fullmatch(k)])
    return urllib.parse.urlunsplit((p.scheme, host + (f":{port}" if port else ""), p.path.rstrip("/"), query, ""))


def own(folder: str) -> str:
    """The first name in a folder path that is his: "Bookmarks bar / Dev / React" is "Dev"."""
    return next((p for p in (x.strip() for x in folder.split(" / ")) if p and p.lower() not in PLAIN), "")


def shelf_for(folder: str, title: str = "", url: str = "", who: str = "") -> str:
    """His collection first: by its words one of the seven, else a shelf with its own name. Without one, the words of the title, of the
    account's name and of the site."""
    def known(text: str) -> str:
        text = f"{text.lower()} {hindi.roman(text)}"  # "जिम" is gym
        return next((k for k, (_, _, words) in SHELVES.items() if re.search(rf"(?<![a-z0-9])(?:{words})(?![a-z0-9])", text)), "")

    return known(folder) or own(folder)[:40] or known(f"{title} {who} {urllib.parse.urlsplit(url).hostname or ''}") or OTHER


def name(shelf: str) -> str:
    return SHELVES[shelf][0] if shelf in SHELVES else "Baaki" if shelf == OTHER else shelf


# ── the files ──

def _when(said) -> float:
    """Seconds since 1970 from what an export writes for a time. 0 when it is none, or a day that has not come yet."""
    text, t = str(said if said is not None and not isinstance(said, bool) else "").replace(" UTC", "").strip(), 0.0
    if re.fullmatch(r"\d{9,17}(\.\d+)?", text, re.ASCII):
        t = float(text)
        t /= 1e6 if t > 1e14 else 1e3 if t > 1e11 else 1  # some write micro- or milliseconds
    for form in ("%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%m/%d/%y, %I:%M %p", "%d %b %Y", "%b %d, %Y", "%Y-%m-%d") if not t else ():
        try:
            t = datetime.datetime.strptime(text, form).timestamp()
            break
        except (ValueError, OverflowError, OSError):
            continue
    return t if 1e9 < t < time.time() + 86400 else 0


def _fix(text) -> str:
    """Meta writes its JSON as UTF-8 read as Latin-1: "à¤œà¤¿à¤®" is "जिम"."""
    if not isinstance(text, str):
        return ""
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def instagram(raw: bytes) -> list[dict]:
    """saved_posts.json or saved_collections.json, in each shape Instagram has written so far: fields by name ("Saved on"), in a list, or as
    labels with values. In the collections file the head of a collection stands before its things."""
    try:
        doc = json.loads(raw.decode("utf-8", "replace"))
    except (ValueError, RecursionError):
        return []
    rows = doc if isinstance(doc, list) else [x for v in doc.values() if isinstance(v, list) for x in v] if isinstance(doc, dict) else []
    out, folder = [], ""
    for x in rows:
        if not isinstance(x, dict):
            continue
        named = x.get("string_map_data") if isinstance(x.get("string_map_data"), dict) else {}
        cells = [c for c in (*named.values(), *(c for key in ("string_list_data", "label_values") if isinstance(x.get(key), list) for c in x[key])) if isinstance(c, dict)]
        if "Creation Time" in named:
            folder = _fix(named["Name"].get("value") if isinstance(named.get("Name"), dict) else "")[:80]
            continue
        said = [v for c in cells for v in (c.get("href"), c.get("value")) if isinstance(v, str)]
        if url := next((u for v in said if (u := clean(v))), ""):
            names = [(str(c.get("label", "")).lower() not in ("title", "name", "username", "owner", "author"), c["value"]) for c in cells
                     if isinstance(c.get("value"), str) and not c["value"].startswith("http") and len(c["value"]) < 60 and not _when(c["value"])]
            who = x["title"] if isinstance(x.get("title"), str) and x["title"] else min(names, key=lambda n: n[0], default=(0, ""))[1]
            when = next((t for c in cells if (t := _when(c.get("timestamp")))), 0) or _when(x.get("timestamp"))
            out.append({"url": url, "who": _fix(who)[:60], "folder": folder, "saved": when, "source": "instagram"})
    return out


def instagram_html(raw: bytes) -> list[dict]:
    """The same two files when he asked Instagram for HTML: only the links can be read for sure."""
    links = re.findall(r'href="(https://www\.instagram\.com/(?:p|reels?|tv)/[^"]+)"', raw.decode("utf-8", "replace"))
    return [{"url": u, "source": "instagram"} for u in dict.fromkeys(clean(html.unescape(x)) for x in links) if u]


def linkedin(raw: bytes, jobs: bool = False) -> list[dict]:
    """Saved_Items.csv is a link and a date, and LinkedIn has renamed its columns before: so the link is the cell that is one.
    Saved Jobs.csv names the job and the company too; those stand on a shelf of their own."""
    head, out = {}, []
    try:
        for row in csv.reader(io.StringIO(raw.decode("utf-8-sig", "replace"))):
            url = next((u for cell in row if (u := clean(cell))), "")
            if not url:
                head = {cell.strip().lower(): i for i, cell in enumerate(row)} if len(row) > 1 else head
                continue
            named = {key: row[i].strip() for key, i in head.items() if i < len(row)}
            title = ", ".join(t for t in (named.get("job title"), named.get("company name")) if t)
            out.append({"url": url, "title": title[:140], "shelf": JOBS if jobs else "", "saved": next((t for cell in row if (t := _when(cell))), 0), "source": "linkedin"})
    except csv.Error:  # a line no CSV has: what stood before it counts
        pass
    return out


class _Marks(html.parser.HTMLParser):
    """The bookmark file every browser writes: <H3> names a folder, and the <DL> after it holds what is in it."""

    def __init__(self):
        super().__init__()
        self.path, self.rows, self.tag, self.said, self.head = [], [], None, "", ""

    def handle_starttag(self, tag, attrs):
        if tag in ("h3", "a"):
            self.tag, self.said = (tag, dict(attrs)), ""
        elif tag == "dl":
            self.path.append(self.head)
            self.head = ""

    def handle_data(self, data):
        if self.tag:
            self.said += data

    def handle_endtag(self, tag):
        if self.tag and tag == self.tag[0]:
            text = " ".join(self.said.split())
            if tag == "h3":
                self.head = text
            else:
                self.rows.append((self.tag[1].get("href") or "", text, self.tag[1].get("add_date") or "", " / ".join(p for p in self.path if p and p.lower() not in PLAIN)))
            self.tag = None
        elif tag == "dl" and self.path:
            self.path.pop()


def bookmarks(raw: bytes) -> list[dict]:
    text = raw.decode("utf-8", "replace")
    if "NETSCAPE-Bookmark-file" not in text[:400]:  # some other page that is called bookmarks.html
        return []
    marks = _Marks()
    marks.feed(text)
    return [{"url": u, "title": title[:140], "folder": folder[:120], "saved": _when(when), "source": "bookmarks"} for href, title, when, folder in marks.rows if (u := clean(href))]


def songs(raw: bytes) -> list[dict]:
    out = []
    for line in raw.decode("utf-8-sig", "replace").splitlines():
        line = " ".join(line.split())[:200]
        found = URL.search(line)
        title, url = (line.replace(found[0], "") if found else line).strip(" -:|"), clean(found[0]) if found else ""
        if not line.startswith("#") and (url or title):
            out.append({"url": url or "song:" + title.casefold(), "title": title[:140], "shelf": "songs", "source": "songs"})
    return out


def _reader(called: str):
    """What reads a file, by what the file is called. None for every other file."""
    n, tail = called.lower(), r"[\w .()-]*\."
    kinds = ((rf"saved_(posts|collections){tail}json", instagram), (rf"saved_(posts|collections){tail}html", instagram_html), (rf"saved[_ ]items{tail}csv", linkedin),
             (rf"saved[_ ]jobs{tail}csv", lambda raw: linkedin(raw, jobs=True)), (rf"(bookmarks|favou?rites){tail}html?", bookmarks), (rf"(songs|gaane){tail}txt", songs))
    return next((reader for pattern, reader in kinds if re.fullmatch(pattern, n)), None)


def read(path: pathlib.Path) -> list[dict]:
    """Everything saved that stands in one file. A ZIP is read in memory: only its files with these names, none over 50 MB and no more than
    eight of them, since an export has each one once. Nothing is unpacked."""
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            hits = [(i, reader) for i in z.infolist() if i.file_size < BIG and (reader := _reader(i.filename.rsplit("/")[-1]))]
            return [row for i, reader in hits[:8] for row in reader(z.read(i))]
    reader = _reader(path.name)
    return reader(path.read_bytes()) if reader and path.stat().st_size < BIG else []


def files(data: pathlib.Path, places: tuple[pathlib.Path, pathlib.Path] | None = None) -> list[pathlib.Path]:
    """What may be one of his exports, the oldest first: every ZIP, and the single files by the names the platforms give them.
    Songs and a single LinkedIn or HTML file only from the inbox, where he put them himself."""
    down, inbox = places or (pathlib.Path.home() / "Downloads", data / "inbox")
    theirs = ("*.zip", "bookmarks*.html", "favorites*.html", "saved_posts*.json", "saved_collections*.json")
    found = {f for n in theirs for f in down.glob(n)} | {f for n in (*theirs, "saved_*.html", "Saved*.csv", "songs*.txt", "gaane*.txt") for f in inbox.glob(n)}
    return sorted((f for f in found if f.is_file()), key=lambda f: (f.stat().st_mtime, f.name))


def get(data: pathlib.Path, url: str) -> dict | None:
    with closing(_db(data)) as c:
        r = c.execute("SELECT * FROM things WHERE url = ?", (url,)).fetchone()
    return dict(r) if r else None


def add(data: pathlib.Path, rows: list[dict], mine: bool = False) -> dict[str, int]:
    """Puts things on their shelves and says how many were new, by where they came from. One that is there already gets the collection
    it has now, and keeps the shelf he gave it. mine: he said so himself, so the shelf he names is his."""
    new = {}
    with closing(_db(data)) as c, c:
        for r in rows:
            r = {"title": "", "who": "", "folder": "", "saved": 0, "source": "", "shelf": "", **r}
            r.update({key: " ".join(r[key].split()) for key in ("title", "who", "folder", "shelf")})  # one line each: an answer has to stay one line
            old, his = c.execute("SELECT * FROM things WHERE url = ?", (r["url"],)).fetchone(), mine and bool(r["shelf"])
            if not old:
                c.execute("INSERT INTO things (url, title, who, folder, shelf, mine, saved, source) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                          (r["url"], r["title"], r["who"], r["folder"], r["shelf"] or shelf_for(r["folder"], r["title"], r["url"], r["who"]), int(his), r["saved"], r["source"]))
                new[r["source"]] = new.get(r["source"], 0) + 1
                continue
            title, who, folder = (r[key] or old[key] for key in ("title", "who", "folder"))
            shelf = r["shelf"] if his else old["shelf"] if old["mine"] or mine else r["shelf"] or shelf_for(folder, title, r["url"], who)
            c.execute("UPDATE things SET title = ?, who = ?, folder = ?, shelf = ?, mine = ?, saved = ? WHERE url = ?",
                      (title, who, folder, shelf, int(old["mine"] or his), min((t for t in (old["saved"], r["saved"]) if t), default=0), r["url"]))
    return new


def sweep(data: pathlib.Path, places: tuple[pathlib.Path, pathlib.Path] | None = None, downloads: bool = True) -> str:
    """Takes in every file that is new or has changed. The line about it, "" when nothing new stood in them: how many and from where,
    never what. downloads=False is the chore, which nobody asked: any web page can put a file into Downloads, so of those it only says
    once that they wait for his word."""
    places = places or (pathlib.Path.home() / "Downloads", data / "inbox")
    seen, now, new, waits = json.loads(memo(data, "files") or "{}"), {}, {}, {}
    for f in files(data, places):
        try:
            mark = f"{f.stat().st_mtime:.0f} {f.stat().st_size}"
            waiting = seen.get(str(f)) == "wait " + mark
            rows = [] if seen.get(str(f)) == mark or waiting and not downloads else [{**r, "saved": r.get("saved") or f.stat().st_mtime} for r in read(f)]
        except OSError:  # still being written: next time
            continue
        except Exception:  # with a password, or not what its name says: not again until it changes
            rows = []
        if not downloads and places[1] not in f.parents and (rows or waiting):
            now[str(f)] = "wait " + mark
            for r in rows:
                waits.setdefault(r["source"], set()).add(r["url"])
            continue
        now[str(f)] = mark
        for source, n in add(data, rows).items():
            new[source] = new.get(source, 0) + n
    memo(data, "files", json.dumps(now))
    total, count = sum(new.values()), lambda n: ", ".join(f"{FROM[s]} {n[s]}" for s in FROM if s in n)  # noqa: E731
    came = f"Library me {'1 nayi cheez aayi' if total == 1 else f'{total} nayi cheezein aayi'}: {count(new)}. Bolo: library me kya hai." if total else ""
    there = f"Downloads me saved cheezon ki nayi file hai: {count({s: len(urls) for s, urls in waits.items()})}. Library me lene ke liye bolo: library update karo." if waits else ""
    return " ".join(x for x in (came, there) if x)


# ── what stands where ──

def shelves(data: pathlib.Path) -> list[tuple[str, int]]:
    """Each shelf with how much stands on it: the seven first, then his own, the rest last."""
    with closing(_db(data)) as c:
        n = {r[0]: r[1] for r in c.execute("SELECT shelf, count(*) FROM things GROUP BY shelf")}
    mine = sorted((k for k in n if k not in SHELVES and k != OTHER), key=str.casefold)
    return [(k, n[k]) for k in (*SHELVES, *mine, OTHER) if k in n]


def things(data: pathlib.Path, shelf: str | None = None, find: str = "", source: str = "", limit: int = -1) -> list[dict]:
    """The newest first."""
    where, args = ["1"], []
    for column, value in (("shelf", shelf), ("source", source or None)):
        if value is not None:
            where.append(f"{column} = ?")
            args.append(value)
    if find:
        where.append("(title LIKE ? OR who LIKE ? OR folder LIKE ? OR url LIKE ?)")
        args += [f"%{find}%"] * 4
    with closing(_db(data)) as c:
        return [dict(r) for r in c.execute(f"SELECT * FROM things WHERE {' AND '.join(where)} ORDER BY saved DESC, url LIMIT ?", (*args, limit))]


def page(data: pathlib.Path) -> dict:
    """Everything for /shelf: each shelf with its name, the seven also when empty since he may move a thing there, and every thing."""
    n = dict(shelves(data))
    keys = [*SHELVES, *(k for k in n if k not in SHELVES and k != OTHER), OTHER]
    return {"shelves": [{"key": k, "name": "Other" if k == OTHER else name(k), "n": n.get(k, 0)} for k in keys],
            "things": [{"url": t["url"], "link": link(t), "name": called(t, page=True), "who": t["who"], "folder": t["folder"], "shelf": t["shelf"], "saved": t["saved"], "source": t["source"]}
                       for t in things(data)]}


def move(data: pathlib.Path, url: str, shelf: str) -> str | None:
    """Puts a thing onto the shelf he picked on the page, and there it stays. None when the library has no such thing or no such shelf:
    a new shelf comes from his own words ("ye save karo <link> travel me"), not from a call."""
    if shelf not in {*SHELVES, OTHER, *dict(shelves(data))} or not get(data, url):
        return None
    add(data, [{"url": url, "shelf": shelf}], mine=True)
    return shelf


def called(t: dict, page: bool = False) -> str:
    """What a thing is called: its title, or whose reel it is, or the site. On the page in English, as everything there."""
    if t["title"]:
        return t["title"]
    host, kind = (urllib.parse.urlsplit(t["url"]).hostname or "").removeprefix("www."), "reel" if "/reel" in t["url"] else "post"
    if t["who"]:
        return f"{kind.capitalize()} by {t['who']}" if page else f"{t['who']} ki {kind}"
    return ("LinkedIn post" if page else "LinkedIn ki post") if "linkedin.com/feed" in t["url"] else host or t["url"]


def link(t: dict) -> str:
    return "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(t["title"]) if t["url"].startswith("song:") else t["url"]


def told(head: str, rows: list[dict], today: datetime.date | None = None) -> str:
    """One line for the HUD and the voice: what it is about, then each thing with its day and its link."""
    today, line = today or datetime.date.today(), MARK + head
    for i, t in enumerate(rows, 1):
        day = datetime.date.fromtimestamp(t["saved"]) if t["saved"] else None
        when = f", {day.day} {day:%b}" + (f" {day.year}" if day.year != today.year else "") if day else ""
        line += f" {i}) {called(t)}{when}: {link(t)}"
    return line


# ── his sentences, in the Roman words of hindi.py ──

_LIB, _NOUN, _SHOW = r"(?:library|shelf)", r"(?:reels?|links?|videos?|posts?|cheezein)", r"(?:dikhao|batao|sunao|do|de do)"
_N = "|".join(k for k, v in hindi.NUMBERS.items() if v in (1, 2, 3, 4, 5))
ASK = re.compile(rf"^(?:mer[aei] )?{_LIB} (?:me |mein )?(?:kya(?: kya)? hai|kitn[aei] cheezein (?:hai|hain)|ka haal|dikhao|batao)$"
                 rf"|^(?:mer[aei] )?(?:(?:saved )?{_NOUN} (?:k[aei] )?(?:folders?|collections?)|(?:saved )?collections?) (?:dikhao|batao)$"
                 rf"|^(?:mer[aei] )?saved {_NOUN} (?:dikhao|batao|ka haal)$|^what is in (?:the |my ){_LIB}$")
BY = re.compile(rf"^(?:mer[aei] )?(?:(?P<a>instagram|linkedin)(?: k[aei]| wal[aei]| se)? saved(?: {_NOUN}| jobs?)?|(?:saved )?(?P<b>bookmarks?))(?: ki list)? {_SHOW}$")
LIST = re.compile(rf"^(?:mer[aei] |mujhe )?(?P<a>.+?)(?: k[aei]| wal[aei])?(?P<n1> {_NOUN})?(?: ki)? list(?: {_SHOW})?$"
                  rf"|^(?:mer[aei] |mujhe )?(?P<b>.+?)(?: k[aei]| wal[aei])?(?P<n2> {_NOUN})(?: {_SHOW})?$")
SOME = re.compile(rf"^(?:mer[aei] )?(?P<shelf>.+?)(?: k[aei]| wal[aei])?(?P<n1> {_NOUN})? me se (?:koi )?(?P<n>[1-5]|{_N})(?: random)?(?: {_NOUN})?(?: {_SHOW})?$")
FIND = re.compile(rf"^(?:mer[aei] )?{_LIB} (?:me|mein) (?P<q>.+?) (?:dhoondho|dhundho|dhundo|dhoondo|khojo|search karo)$")
UPDATE = re.compile(rf"^(?:mer[aei] )?{_LIB}(?: ko)? (?:update|refresh|taaza) (?:karo|kar do)$|^(?:update|refresh) (?:the |my ){_LIB}$")
OPEN = re.compile(rf"^(?:mer[aei] )?{_LIB}(?: ka page| ki screen)? (?:kholo|khol do|open karo)$|^open (?:the |my ){_LIB}$")  # the server opens the page
HOW = re.compile(r"^(?P<site>instagram|linkedin|bookmarks?)(?: k[aei]| se| wal[aei])?(?: saved)?(?: file| data| export| reels?| posts?| list)?(?: ki file)? (?:kais[aei] )?"
                 r"(?:mangau|mangwao|lau|lao|milegi|milega|nikalu|nikalo|export karu|export karo)$"
                 r"|^how (?:do i|can i|to) (?:get|request|download|export) (?:my |the )?(?P<site2>instagram|linkedin|bookmarks?)(?: saved)?(?: file| data| export| reels?| posts?)?$")
SAVE = re.compile(r"^(?:ye |yeh |ये |यह |ise |इसे |isko |is link ko |ye link |link )?(?:(?P<a>.+?) (?:me|mein) )?(?:(?P<save>save)(?: karo| kar do| kar lo)?|rakho|rakh do|rakh lo|dalo|daal do|jodo|jod do)"
                  r"(?: (?P<b>.+?) (?:me|mein|ke liye))?$"
                  r"|^(?P<en>save) (?:this|it|this link|the link)(?: (?:to|in|on|under) (?:the |my )?(?P<c>.+?))?$")


def _many(n: int) -> str:
    return "1 cheez hai" if n == 1 else f"{n} cheezein hain"


def shelf_said(phrase: str, data: pathlib.Path | None) -> str | None:
    """The shelf he means: one of the seven by what he calls it, or one of his own by its name. "jobs" and "interview" alone are none:
    "jobs ki list do" is a question for RADAR. Without data only the seven."""
    if key := next((k for k, (_, said, _) in SHELVES.items() if re.fullmatch(said, phrase)), None):
        return key
    return OTHER if phrase in (OTHER, "other") else next((k for k, _ in shelves(data) if k not in SHELVES and hindi.roman(k) == phrase), None) if data else None


def _shelf(m: re.Match, data: pathlib.Path | None) -> str | None:
    """The shelf of a LIST or SOME sentence. With "reels" or "videos" in it the short name is enough: "interview wali reels"."""
    d = m.groupdict()
    phrase, noun = (d.get("shelf") or d.get("a") or d.get("b") or "").strip(), d.get("n1") or d.get("n2") or ""
    return (shelf_said(phrase + " reels", data) if re.search("reel|video", noun) else None) or shelf_said(phrase, data)


def summary(data: pathlib.Path) -> str:
    rows = shelves(data)
    if not rows:
        return ("Library abhi khaali hai. Instagram ki saved reels lane ke liye bolo: Instagram ki file kaise mangau. "
                "Koi link abhi rakhna ho to likho: ye save karo, aur link.")
    return (f"{MARK}{_many(sum(n for _, n in rows))}. {', '.join(f'{name(k)} {n}' for k, n in rows)}. "
            f"Kisi ek ke liye bolo: {hindi.roman(name(rows[0][0]))} list do.")


def _saving(text: str, data: pathlib.Path | None) -> tuple[str, str] | None:
    """The link of "ye save karo <link>" as he wrote it, its capitals belong to it, and the shelf he named, "" for none. "rakho", "daalo"
    and "jodo" count only with the library or a shelf that exists, so "ise radar me daalo" stays what it is."""
    if not (found := URL.search(text)) or not (m := SAVE.match(hindi.roman(text.replace(found[0], " ")))):
        return None
    place = (m["a"] or m["b"] or m["c"] or "").strip()
    whole = not place or bool(re.fullmatch(_LIB, place))
    known = None if whole else shelf_said(place, data)
    return (found[0].rstrip(".,)"), known or ("" if whole else place[:40])) if m["save"] or m["en"] or known or (place and whole) else None


def _save(text: str, data: pathlib.Path) -> str | None:
    if not (hit := _saving(text, data)):
        return None
    if not (url := clean(hit[0])):
        return MARK + "ye link theek nahi laga. Poora address do, https se shuru."
    was = get(data, url)
    add(data, [{"url": url, "shelf": hit[1], "saved": time.time(), "source": "said"}], mine=True)
    now = name(get(data, url)["shelf"])
    return MARK + (f"rakh diya, {now} me." if not was else f"ye pehle se hai, {now} me." if name(was["shelf"]) == now else f"ise {now} me rakh diya.")


def wants(text: str) -> bool:
    """A sentence for the library, by its words alone: on a network that is not his it gets no answer, and does not go on to Claude."""
    said = hindi.roman(text)
    if ASK.match(said) or BY.match(said) or FIND.match(said) or UPDATE.match(said) or OPEN.match(said) or HOW.match(said) or _saving(text, None):
        return True
    return bool((m := SOME.match(said) or LIST.match(said)) and _shelf(m, None))


def handle(said: str, data: pathlib.Path, text: str = "", show=None) -> str | None:
    """said: his sentence in the Roman words of hindi.py; text: as he wrote it. The answer, or None when the sentence is not about the library."""
    if reply := _save(text, data):
        return reply
    if ASK.match(said):
        return summary(data)
    if UPDATE.match(said):
        return sweep(data) or "Koi nayi file nahi mili. Instagram ya LinkedIn ki ZIP, ya bookmarks ki HTML file, Downloads me rakho."
    if m := HOW.match(said):
        site = s if (s := m["site"] or m["site2"]) in HOWTO else "bookmarks"
        page, how = HOWTO[site]
        if page:
            (show or webbrowser.open)(page)
            memo(data, "asked " + site, str(time.time()))
        return how
    if m := FIND.match(said):
        if not (rows := things(data, find=m["q"])):
            return f"{MARK}\"{m['q']}\" nahi mila."
        return told(f"\"{m['q']}\" wali {'1 cheez mili' if len(rows) == 1 else f'{len(rows)} cheezein mili'}." + (" Nayi 5:" if len(rows) > 5 else ""), rows[:5])
    if m := BY.match(said):
        source = m["a"] or "bookmarks"
        if not (rows := things(data, source=source)):
            return f"{FROM[source]} se abhi kuch nahi aaya. Bolo: {source} ki file kaise mangau."
        return told(f"{FROM[source]} se {_many(len(rows))}." + (" Nayi 5:" if len(rows) > 5 else ""), rows[:5])
    if not (m := SOME.match(said) or LIST.match(said)) or (shelf := _shelf(m, data)) is None:
        return None
    if not (rows := things(data, shelf)):
        return f"{MARK}{name(shelf)} me abhi kuch nahi hai." if shelves(data) else summary(data)
    if "n" in m.groupdict():
        n = min(int(hindi.NUMBERS.get(m["n"], m["n"])), len(rows))
        return told(f"{name(shelf)} me se {n}.", random.sample(rows, n))
    return told(f"{name(shelf)} me {_many(len(rows))}." + (" Nayi 5:" if len(rows) > 5 else ""), rows[:5])
