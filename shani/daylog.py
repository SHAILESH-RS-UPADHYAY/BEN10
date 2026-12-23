"""What he did today, kept with its day on the laptop and put on the right page of SHIORI once he is signed in there.

    "gym gaya", "5 km bhaga", "do ghante coding ki", "DSA ke 3 question kiye"           a number for the day
    "Razorpay aur Zoho me apply kiya", "Razorpay ka interview hua"                      companies, with their stage
    "aaj AI me padha ki RAG kya hota hai", "Rahul se mila", "Inception movie dekhi"
    "aaj maine landing page banaya"                                                     a plain "today I ..." is a note
    "diary me likho aaj ka din accha tha", "note karo ki server ka plan badalna hai"    anything else, when he says so
    "aaj maine kya kiya", "is hafte kya seekha", "is mahine kitni baar gym gaya", "Razorpay me kab apply kiya tha"
    "diary me Docker dhoondho", "diary me se aakhri hatao"

Only short, plain statements are taken; the rest goes on to Claude. Every line begins with "Diary:", so it is read out by the laptop's own voice
only and cut from logs and phone messages, like his money. The one place it is sent to is his own SHIORI account.
"""
import datetime
import json
import pathlib
import re
import sqlite3
import subprocess
import threading
import uuid
from contextlib import closing

import hindi
import money
import remind

_N = rf"(\d+(?:\.\d+)?|{remind._W})"
# not a statement: a question, a request, something that went wrong and wants an answer
ASKS = re.compile(r"\b(kya|kaise|kaisa|kyun|kahan|kaun|kaunsa|kab|kitne|batao|dikhao|sunao|dhoondho|karo(?! diya)|kar do|karna|banao|likho|bhejo?|chahiye|sakta|sakte|nahi|mat|error|problem|"
                  r"dikkat|agar|help|check|theek|jodo|kholo|dilana)\b")
LEAD = set("aaj kal parso abhi maine mujhe mera meri humne hamne subah shaam raat dopahar ko aur to phir ek ki hey shani wo ye jo apne apni me pe".split())
GENERIC = set("job jobs naukri internship kaam company companies startup role position jagah kahin sab form".split())
NOBODY = re.compile(r"^(claude|chatgpt|gemini|shani|kahan|kahin|wahan|yahan|net|internet|google|github|linkedin|naukri|radar|error|server|api|db|database|code|logs?|site|website|app|isse|usse|unse|jis|jisse|sab|\d+)$")

# what is counted, how it is called and the words for it; the verb must follow, unless the sentence is only "gym" or "gym 45"
_DID = "kiya|ki$|gaya|hua|khela|laga|lagao|aaye|solve|maara|nikala"
_GAMES = "gym|yoga|meditation|exercise|swimming|cricket|football|badminton"
TRACKS = [(name, re.compile(rx)) for name, rx in (
    ("neend", rf"\b{_N} ghante (soya|neend|so liya)\b"), ("paani", rf"\b{_N} (glass|litre|bottle) paani\b"), ("weight", rf"\bweight {_N}( kilo)?$"),
    ("running", rf"\b{_N} km (bhaga|run|running)\b|\brunning ({_DID})\b"), ("cycling", rf"\b{_N} km cycling\b|\bcycling ({_DID})\b"),
    ("walk", rf"\b{_N} km (chala|chalao|walk|paidal)\b|\bwalk (pe )?({_DID})\b"),
    ("push up", rf"\b{_N} (push ?ups?|pushup)\b"), ("pull up", rf"\b{_N} pull ?ups?\b"), ("squat", rf"\b{_N} squats?\b"),
    ("dsa", rf"\b(dsa|leetcode)\b.*\b(question|{_DID})\b|\b{_N} (question|problem) solve\b"), ("coding", rf"\bcoding (practice )?({_DID})\b"),
    ("reading", rf"\b{_N} page (\S+ )?padha\b"), ("padhai", rf"\bpadhai ({_DID})\b|\b{_N} (ghante|minute) (\S+ ){{0,3}}padha\b"),
    ("apply", rf"\b{_N} (jobs?|jagah|company|companies) (me |pe )?apply ({_DID})\b"),
    *((w, rf"\b{w} (me |se )?({_DID})\b") for w in _GAMES.split("|")))]
SHORT = re.compile(rf"^({_GAMES}|running|walk|cycling)( {_N}( (minute|min|km|ghante))?)?$")
AMOUNT = re.compile(rf"\b{_N} (ghante|minute|min|km|glass|litre|bottle|kilo|page|question|problem|push ?ups?|pushup|pull ?ups?|squats?|jobs?|jagah|company|companies)\b")
UNITS = {"min": "minute", "problem": "question", **dict.fromkeys(("job", "jobs", "company", "companies"), "jagah")}

_WHO, _DONE = r"(?P<who>(?:\S+ ){0,2}?\S+)", "(?:kiya|hua|ho gaya|karo? diya)"
TELLS = [(kind, re.compile(rx), extra) for kind, rx, extra in (
    ("learned", r"(?:(?P<tag>\S+) me )?(?:ye )?\b(?:seekha|padha|samjha)(?: maine| hai){0,2} ki (?P<text>.+)$", {}),
    ("learned", r"^(?P<text>.+?) (?:ka|ke|ki) (?:ek )?(?:video|tutorial|lecture|course|article|blog|paper|chapter) (?:dekha|padha|kiya|complete|khatam|poora)\b", {}),
    ("learned", r"^(?P<text>.+?) ke baare me (?:padha|seekha|dekha|samjha)\b", {}),
    ("learned", r"^(?:aaj|kal|maine)\b(?P<text>.+?) (?:seekha|padha|samjha)(?: hai| maine)?$", {}),
    ("company", rf"\b{_WHO} (?:me|pe) (?:(?P<role>\S+(?: \S+){{0,3}}?) (?:role |position )?ke liye )?apply {_DONE}\b", {"stage": "Approached"}),
    ("company", rf"\b{_WHO} ke liye apply {_DONE}\b", {"stage": "Approached"}),
    ("company", rf"\b{_WHO} (?:ka|ke|me|ke saath) (?:\S+ )?interview (?:tha|diya|hua|clear|ho gaya|accha gaya|kharab gaya)\b", {"stage": "Interviewing"}),
    ("company", rf"\b{_WHO} (?:se|ka|ne) offer (?:letter )?(?:aaye|mila|diya)\b", {"stage": "Offer"}),
    ("company", rf"\b{_WHO} (?:ne|se|me) reject (?:aaye|mila|{_DONE})\b", {"stage": "Closed"}),
    ("company", rf"\b{_WHO} (?:se|ka|ne) (?:reply|jawab|call|mail) (?:aaye|mila|diya)\b", {"stage": "Responded", "known": True}),
    ("person", r"\b(?P<who>\S+(?: \S+)?) se (?:mila|baat hua|baat kiya|baat ki|milke aaye|mulaqat hua)\b(?P<detail>.*)$", {}),
    ("song", r"^(?P<text>.+?) (?:gaana|song) (?:suna|sunna|sunao|accha laga|pasand aaye|mast laga)(?: hai| tha| aaj| maine){0,2}$", {}),
    ("note", r"^(?P<text>.+? (?:movie|series|anime)) (?:dekha|khatam kiya|complete kiya)\b", {"tags": ["movie"]}),
    ("note", r"^(?:maine |humne )?(?:aaj|kal|parso|subah|dopahar|shaam|raat)\b(?P<text>.+ (?!aaye|rupaye|kiraya|naya)(?:\w{2,}ay[aei]|\w*(?:ाया|ायी|िया)|kiya|diya|liya|piya|mila|likha|dekha|padha|khela|bheja|gaya|utha|"
             r"baitha|sudhara|kharida|bhara|ghuma))(?<!ho gaya)(?: hai| tha| maine){0,2}$", {}))]
WRITE = re.compile(r"^(?:(?:aaj ki |meri )?(?:diary|journal) (?:me |pe )?(?:ye )?(?:likho|jodo|note karo|add karo)|(?P<n>note) (?:karo|kar lo))(?: lo| do| diya)?(?: ki\b)?[ :]*")

UNDO = re.compile(r"\bdiary\b.*\b(aakhri|galat|last)\b.*\bhatao\b|\b(aakhri|last) (note|diary)\b.*\bhatao\b")
_WHEN = r"(?:aaj|kal|parso|is hafte|pichhl[ae] hafte|is mahine|pichhl[ae] mahine|hafte|mahine)"
RECAP = re.compile(rf"^(?:shani )?(?:{_WHEN} |din )?(?:bhar )?(?:me )?(?:maine |humne )?(?:{_WHEN} )?(?:maine )?(?:kya kya|kya) (?P<verb>kiya|seekha|padha)(?: tha| hai| maine)*$"
                   rf"|^(?:mera |meri )?{_WHEN} (?:ka|ki) (?:din (?:sunao|batao|dikhao|kaisa)|recap|diary)\b|^(?:meri )?(?:recap|diary) (?:sunao|dikhao|batao|padho)$")
COUNT = re.compile(r"\bkitne (baar|ghante|km|minute|din|glass|page|question)\b")
LAST = re.compile(rf"\b{_WHO} (?:me|se|ka|ke liye) kab (?:apply|mila|baat|interview)\b")
FIND = re.compile(r"^(?:meri )?diary (?:me|se) (?:se )?(?P<text>.+?) (?:dhoondho|search|kab)\b")
STAGES = {"Approached": "Apply", "Responded": "Jawab aaya", "Interviewing": "Interview", "Offer": "Offer", "Closed": "Mana kiya"}
HEADS = {"person": "Mile", "song": "Gaane", "note": "Note", "journal": "Diary"}


def _day(now: datetime.datetime) -> datetime.date:
    return (now - datetime.timedelta(hours=4)).date()  # his day ends at four in the morning, as in SHIORI


def _db(data: pathlib.Path) -> sqlite3.Connection:
    c = sqlite3.connect(data / "day.db", timeout=10)
    c.row_factory = sqlite3.Row
    # state: 0 not in SHIORI yet, 1 there, 2 to be taken out there
    c.execute("CREATE TABLE IF NOT EXISTS log (id TEXT PRIMARY KEY, day TEXT, at REAL, kind TEXT, text TEXT, extra TEXT, state INTEGER DEFAULT 0)")
    return c


# ── one sentence into entries ──

def _own(text: str, m: re.Match, name: str) -> str:
    """A group in his own words, without "aaj" and "maine" around it."""
    r, own = m[name].split(), hindi.own(text, *m.span(name)).split()
    while r and r[0] in LEAD:
        r, own = r[1:], own[1:]
    while r and r[-1] in LEAD | {"ka", "ke"}:
        r, own = r[:-1], own[:-1]
    return " ".join(own).strip(" :,-")


def _amount(s: str) -> tuple[float, str]:
    if m := AMOUNT.search(s):
        return remind._number(m[1]), re.sub(r"(push|pull|squat).*", "", UNITS.get(m[2], m[2]))
    m = re.search(rf"\b(?:{_GAMES}|weight) {_N}\b", s)
    return (remind._number(m[1]), "kilo" if "weight" in s else "minute") if m else (1, "baar")


def _one(text: str, sure: bool = False) -> dict | None:
    """{"kind", "text", ...} of one plain statement, or None. sure: he said "diary me likho", so a question word is no hindrance."""
    s = hindi.roman(text)
    fact = TELLS[0][1].search(s)  # "seekha ki RAG kya hota hai" may hold a question word
    if not fact and (len(s.split()) > 16 or "?" in text or not sure and ASKS.search(s)):
        return None
    if not fact and (name := next((n for n, rx in TRACKS if rx.search(s)), None) or (m[1] if (m := SHORT.match(s)) else None)):
        value, unit = _amount(s)
        return {"kind": "track", "text": name, "value": value, "unit": unit}
    for kind, rx, extra in TELLS:
        if not (m := rx.search(s)):
            continue
        g, x = m.groupdict(), {"kind": kind, **extra}
        if "who" in g:
            r, who = m["who"].split(), hindi.own(text, *m.span("who")).split()
            at = max((i + 1 for i, w in enumerate(r) if w in LEAD | {"se"}), default=0)  # "aaj LinkedIn pe Razorpay" is Razorpay
            r, who = r[at:], who[at:]
            if not {*r} - GENERIC or NOBODY.match(r[-1]):
                continue
            x["text"] = " ".join(w if not w.islower() else w.capitalize() for w in who).strip(" :,-")
        else:
            x["text"] = _own(text, m, "text")
        if g.get("tag") and g["tag"] not in LEAD:
            x["tags"] = [_own(text, m, "tag").lower()]
        x |= {k: v for k in ("role", "detail") if g.get(k) and (v := _own(text, m, k))}
        if x["text"] and (kind != "note" or " " in x["text"]):  # "aaj ye padha" says nothing yet
            return x
    return None


def read(text: str, sure: bool = False) -> list[dict]:
    """Every entry in a sentence. One part that can't be read makes it one note as a whole, or nothing: no part is dropped quietly."""
    parts = [p for p in re.split(r"\s+(?:aur|and|phir|और|फिर)\s+|[,;।]+\s+", text.strip(" .।")) if p.strip()]
    if len(parts) < 2 or TELLS[0][1].search(hindi.roman(text)):
        return [x] if (x := _one(text, sure)) else []
    first, out = parts[0].split()[0], []
    day = first + " " if hindi.roman(first) in ("aaj", "kal", "parso") else ""
    for p in reversed(parts):  # "Razorpay, Zoho aur Swiggy me apply kiya": a bare name takes what the next one says
        x = _one(p if p is parts[0] else day + p, sure)
        if not x and out and out[-1]["kind"] in ("company", "person", "learned") and not ASKS.search(hindi.roman(p)):
            name = [w for w in p.split() if hindi.roman(w) not in LEAD]
            x = {**out[-1], "text": " ".join(name)} if 0 < len(name) <= 3 else None
        if not x:
            x = _one(text, sure)
            return [x] if x and x["kind"] == "note" else []
        out.append(x)
    return out[::-1]


def add(data: pathlib.Path, x: dict, now: datetime.datetime) -> None:
    """Keep one entry. x: kind, text and what else SHIORI keeps for that kind."""
    extra = {k: v for k, v in x.items() if k not in ("kind", "text", "known") and v is not None}
    with closing(_db(data)) as c, c:
        c.execute("INSERT INTO log (id, day, at, kind, text, extra) VALUES (?, ?, ?, ?, ?, ?)",
                  (str(uuid.uuid4()), _day(now).isoformat(), now.timestamp(), x["kind"], x["text"], json.dumps(extra, ensure_ascii=False)))


def rows(data: pathlib.Path, a: datetime.date, b: datetime.date) -> list[dict]:
    with closing(_db(data)) as c:
        return [{**dict(r), **json.loads(r["extra"])} for r in c.execute("SELECT * FROM log WHERE state < 2 AND day BETWEEN ? AND ? ORDER BY at, rowid", (a.isoformat(), b.isoformat()))]


# ── SHIORI ──

def sync(data: pathlib.Path) -> int:
    """Send SHIORI what it doesn't have. Signed out, offline or its cloud asleep: it stays here and goes with the next call."""
    import links

    if not links.SESSION.exists():
        return 0
    with closing(_db(data)) as c:
        todo, trackers = c.execute("SELECT * FROM log WHERE state != 1 ORDER BY at").fetchall(), None
        for r in todo:
            x = json.loads(r["extra"])
            row = {"id": r["id"], "day": r["day"], "at": int(r["at"] * 1000), "people": [], "tags": [], "kind": r["kind"], "text": r["text"], **x}
            if r["kind"] == "track":
                if trackers is None:
                    trackers = {t["data"]["name"].lower(): t["data"]["id"] for t in links.shiori_rows(params={"select": "data", "tbl": "eq.trackers", "deleted": "eq.false"})}
                del row["unit"]
                if mine := trackers.get(r["text"]):
                    row["tracker"] = mine
                else:  # he has no tracker of that name there: a plain note
                    row.update(kind="note", text=_said(r["text"], x["value"], x["unit"]).capitalize(), tags=[r["text"]])
                    del row["value"]
            links.shiori_put("entries", row, deleted=r["state"] == 2)
            with c:  # by its state, so that one he takes back in the meantime is still taken out there
                c.execute("UPDATE log SET state = 1 WHERE id = ? AND state = 0" if r["state"] == 0 else "DELETE FROM log WHERE id = ?", (r["id"],))
        return len(todo)


def _sync_soon(data: pathlib.Path) -> None:
    def go():
        try:
            sync(data)
        except Exception as e:  # the recap tries again at night
            print("shiori:", type(e).__name__, flush=True)

    threading.Thread(target=go, daemon=True).start()


# ── what it adds up to ──

def _said(name: str, value: float, unit: str) -> str:
    return name if unit == "baar" and value == 1 else f"{value:g} {unit} {name}".replace("  ", " ")


def _total(entries: list[dict], name: str) -> str:
    """"3 baar", "12 km", "5 ghante"; hours and minutes of one thing are added up, a weight is the last one."""
    mine, units = [e for e in entries if e["kind"] == "track" and e["text"] == name], {}
    if name == "weight" and mine:
        return f"{mine[-1]['value']:g} kilo"
    for e in mine:
        u, v = ("ghante", e["value"] / 60) if e["unit"] == "minute" and any(x["unit"] == "ghante" for x in mine) else (e["unit"], e["value"])
        units[u] = units.get(u, 0) + v
    return ", ".join(f"{round(v, 1):g} {u}".strip() for u, v in units.items())


def commits(workdir: pathlib.Path, a: datetime.date, b: datetime.date) -> dict[str, int]:
    """Commits per project between two of his days."""
    out, start, end = {}, datetime.datetime.combine(a, datetime.time(4)), datetime.datetime.combine(b, datetime.time(4)) + datetime.timedelta(1)
    for repo in sorted(workdir.iterdir()) if workdir.is_dir() else []:
        log = repo / ".git" / "logs" / "HEAD"
        if not log.exists() or log.stat().st_mtime < start.timestamp():
            continue  # nothing moved since then: git needn't be asked
        try:
            r = subprocess.run(["git", "-C", str(repo), "rev-list", "--count", f"--since={start.isoformat()}", f"--until={end.isoformat()}", "HEAD"],
                               capture_output=True, text=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired):
            continue
        if r.returncode == 0 and (n := int(r.stdout or 0)):
            out[repo.name] = n
    return out


def recap(data: pathlib.Path, workdir: pathlib.Path | None, a: datetime.date, b: datetime.date, name: str = "Aaj", learned_only: bool = False) -> str:
    """All of it as one paragraph to be read out, "" when there is nothing."""
    entries, parts = rows(data, a, b), []

    def of(kind, stage=None):
        return list(dict.fromkeys(e["text"] for e in entries if e["kind"] == kind and stage in (None, e.get("stage"))))

    if learned := of("learned"):
        parts.append("Seekha: " + "; ".join(learned))
    if not learned_only:
        if tracks := of("track"):
            parts.append(", ".join(t if (n := _total(entries, t)) == "1 baar" else f"{t} {n}" for t in tracks))
        parts += [f"{word}: {', '.join(who)}" for stage, word in STAGES.items() if (who := of("company", stage))]
        parts += [f"{word}: " + "; ".join(what) for kind, word in HEADS.items() if (what := of(kind))]
        if workdir and (n := commits(workdir, a, b)):
            parts.append(f"{sum(n.values())} commit: " + ", ".join(f"{k} {v}" for k, v in sorted(n.items(), key=lambda kv: -kv[1])))
    return f"{name}. " + ". ".join(parts) + "." if parts else ""


def _period(s: str, today: datetime.date) -> tuple[str, datetime.date, datetime.date]:
    if "hafte" in s:
        back = 7 if re.search("pichhl. hafte", s) else 0
        return ("Pichhle hafte" if back else "7 din me"), today - datetime.timedelta(6 + back), today - datetime.timedelta(back)
    if "parso" in s:
        return "Parso", today - datetime.timedelta(2), today - datetime.timedelta(2)
    return money._period(s, today) if re.search(r"\b(kal|mahine)\b", s) else ("Aaj", today, today)


# ── what he asks ──

def _counted(s: str) -> str | None:
    """"gym" in "is mahine kitni baar gym gaya"."""
    if not COUNT.search(s):
        return None
    return next((n for n, rx in TRACKS if re.search(rf"\b{n}\b", s) or rx.search(s)), None) or next(
        (n for w, n in (("bhaga", "running"), ("padha", "padhai"), ("soya", "neend"), ("chala", "walk")) if re.search(rf"\b{w}\b", s)), None)


def _find(data: pathlib.Path, s: str, text: str, today: datetime.date) -> str | None:
    if m := LAST.search(s):
        who = " ".join(_own(text, m, "who").split()[-3:])
        with closing(_db(data)) as c:
            hit = next((r for r in c.execute("SELECT * FROM log WHERE state < 2 AND kind IN ('company', 'person') ORDER BY at DESC") if who and money._same(r["text"], who)), None)
        stage = STAGES.get(json.loads(hit["extra"]).get("stage")) if hit else None
        return f"{hit['text']}, {money._date(hit['day'])}" + (f", {stage.lower()}." if stage else ".") if hit else None
    if m := FIND.search(s):
        word = _own(text, m, "text")
        with closing(_db(data)) as c:
            hits = c.execute("SELECT * FROM log WHERE state < 2 AND (instr(lower(text), ?) OR instr(lower(extra), ?)) ORDER BY at DESC LIMIT 5", (word.lower(),) * 2).fetchall()
        return "; ".join(f"{money._date(r['day'])}: {r['text']}" for r in hits) + "." if hits else f"{word} diary me nahi mila."
    if name := _counted(s):
        period, a, b = _period(s if re.search(rf"\b{_WHEN}\b", s) else "mahine", today)
        return f"{period} {name} {_total(rows(data, a, b), name) or 'ek baar bhi nahi'}."
    return None


def told(text: str) -> bool:
    """Something he did, or "diary me likho ...": "subah 6 baje alarm se utha" in it sets no alarm."""
    m = WRITE.match(hindi.roman(text))
    return bool(m and not m["n"] or read(text))


def handle(text: str, data: pathlib.Path | None, workdir: pathlib.Path | None = None, now: datetime.datetime | None = None) -> str | None:
    """The answer, or None when it is not about his day. data=None: only say whether it is."""
    now = now or datetime.datetime.now()
    today, s = _day(now), hindi.roman(text)
    if data is None:
        return "Diary:" if UNDO.search(s) or RECAP.match(s) or WRITE.match(s) or FIND.search(s) or LAST.search(s) or _counted(s) or read(text) else None
    if UNDO.search(s):
        with closing(_db(data)) as c, c:
            if not (r := c.execute("SELECT * FROM log WHERE state < 2 ORDER BY at DESC, rowid DESC LIMIT 1").fetchone()):
                return "Diary: hatane ko kuch nahi hai."
            c.execute("UPDATE log SET state = 2 WHERE id = ?" if r["state"] else "DELETE FROM log WHERE id = ?", (r["id"],))
        _sync_soon(data)
        return f"Diary: hata diya: {r['text']}."
    if m := RECAP.match(s):
        name, a, b = _period(s, today)
        return "Diary: " + (recap(data, workdir, a, b, name, m["verb"] in ("seekha", "padha")) or f"{name} kuch likha nahi hai. Bolo: gym gaya, ya aaj seekha ki RAG kya hota hai.")
    if found := _find(data, s, text, today):
        return "Diary: " + found

    if m := WRITE.match(s):
        rest = hindi.own(text, m.end(), len(s)).strip(" :,-")
        if not rest:
            return "Diary: kya likhun? Bolo: diary me likho aaj ka din accha tha."
        said = read(rest, sure=True)
        if not said or len(said) == 1 and said[0]["kind"] == "note" and "tags" not in said[0]:  # his own words as they are
            said = [{"kind": "note" if m["n"] else "journal", "text": rest[:90], **({"detail": rest} if len(rest) > 90 else {})}]
    else:
        said = read(text)
        if any(x.get("known") for x in said):  # "Amit ka call aaya": only a company he has applied to
            with closing(_db(data)) as c:
                mine = [r["text"] for r in c.execute("SELECT text FROM log WHERE kind = 'company' AND state < 2")]
            said = said if all(any(money._same(t, x["text"]) for t in mine) for x in said if x.get("known")) else []
    if not said:
        return None
    when = now - datetime.timedelta({"kal": 1, "parso": 2}.get(next((w for w in s.split() if w in ("kal", "parso")), ""), 0))
    for x in said:
        add(data, x, when)
    _sync_soon(data)
    return "Diary: " + _reply(said, rows(data, today - datetime.timedelta(6), today))


def _reply(said: list[dict], week: list[dict]) -> str:
    parts = []
    for x in said:
        if x["kind"] == "track":
            one, total = _said(x["text"], x["value"], x["unit"]), _total(week, x["text"])
            parts.append(one + (f" (7 din me {total})" if x["text"] != "weight" and total not in (one, "1 baar", f"{x['value']:g} {x['unit']}".strip()) else ""))
        elif x["kind"] == "company":
            parts.append(f"{x['text']}, {STAGES[x['stage']].lower()}" + (f" ({x['role']})" if x.get("role") else ""))
        else:
            parts.append({"learned": "seekha: ", "person": "mile: ", "song": "gaana: ", "note": "note: "}.get(x["kind"], "") + x["text"])
    applied = len({e["text"] for e in week if e.get("stage") == "Approached"}) if any(x.get("stage") == "Approached" for x in said) else 0
    return "; ".join(parts) + ". Likh liya" + (f", 7 din me {applied} jagah apply." if applied > 1 else ".")
