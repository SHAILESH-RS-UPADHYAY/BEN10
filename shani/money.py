"""His money, on this laptop and nowhere else: what came, what went, what he owes and the quickest way out of it.

    "aaj 500 kharch kiya khane pe", "petrol me 800 lage", "50 ki chai pi", "salary aayi 45000"
    "Rahul se 5000 udhaar liya", "Rahul ko 2000 wapas kiya", "Amit ko 1000 udhaar diya", "Amit ne 500 wapas kiye"
    "HDFC ka 80000 ka loan hai 14 percent pe, EMI 4500", "HDFC ki EMI 4500 bhari"
    "aaj kitna kharch hua", "is mahine ka hisaab", "kitna karz baaki hai", "karz kaise chukau, mahine ke 8000 de sakta hu"
    "hisaab me se aakhri hatao"

Nothing here goes to Claude, into the brief, to Telegram or to SHIORI, whose data syncs to a cloud. There is no tool for it and the guard refuses to
open its file. Every line begins with "Hisaab:": only the laptop's own voice reads such a line (speak.PRIVATE), and redact.py takes it out of
logs, phone messages and what Claude's tools return. What he says into the browser's microphone is still heard by Google; after "Hey Shani" it is not.
"""
import datetime
import pathlib
import re
import sqlite3
import unicodedata
from contextlib import closing

import hindi

UNITS = {"sau": 100, "k": 1000, "hazaar": 1000, "lakh": 100_000, "crore": 10_000_000}
HALF = {"dedh": 1.5, "dhai": 2.5}
BIT = {"sadhe": .5, "sava": .25, "paune": -.25}
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
# a number in front of one of these is not rupees
COUNTS = re.compile(r"^(ml|mg|g|l|cm|mm|inch|feet|line|lines|words?|errors?|bugs?|tokens?|credits|requests?|calls?|views?|likes?|followers?|shares?|parcels?|minute|min|second|ghante|din|hafte|mahine|saal|sal|baje|baj|date|tarikh|km|kilo|kg|gram|litre|glass|bottle|cup|plate|piece|packet|baar|log|percent|k?cal|step|"
                    r"steps|page|pages|question|questions|commits?|reps?|sets?|push|x|gb|mb|jobs?|client|mails?|message|messages|file|files|proposals?|videos?|reels?|users?|"
                    rf"(?:{'|'.join(MONTHS)})\w*)$")
# "server se 500 aaya" is an error, "Amit ne 500 diye" is not
TECH = re.compile(r"\b(api|server|backend|frontend|site|website|web|page|nginx|vercel|render|railway|netlify|next|route|endpoint|request|curl|postman|url|function|script|query|db|database|postgres|redis|mongo|"
                  r"supabase|firebase|app|model|claude|gemini|openai|gpt|chatgpt|webhook|cron|docker|proxy|gateway|radar|shiori|vettly|shani|build|tests?|login|upload|response|code|bot|user|job)\b", re.I)
FOREIGN = ("dollar", "dollars", "usd", "euro", "pound")
OTHER, PEOPLE = "aur cheezein", "logon ko"
DAILY = ("khana", "ration", "aana jaana", "bill", "kiraya")  # one word of these and an amount is enough
CATEGORIES = [(word, re.compile(rf"\b(?:{rx})\b")) for word, rx in (  # SHIORI's own, with the Hindi words added
    ("bachat", r"sip|mutual funds?|fd|rd|ppf|invest\w*"),
    ("khana", r"khana|lunch|dinner|breakfast|nashta|chai|tea|coffee|snacks?|swiggy|zomato|biryani|dosa|thali|maggi|pizza|burger|momos?|samosa|juice|paratha|roti|food|cold ?drink|ice ?cream"),
    ("ration", r"blinkit|zepto|instamart|bigbasket|dmart|grocer\w+|ration|sabzi|doodh|milk|fruits?|phal|anda|ande|atta|chawal"),
    ("aana jaana", r"uber|ola|rapido|auto|metro|bus|train|irctc|petrol|diesel|cab|taxi|parking|toll|rickshaw|ticket"),
    ("bill", r"bijli|electricity|wifi|broadband|jio|airtel|bsnl|recharge|gas|cylinder|bill|paani"),
    ("subscription", r"netflix|spotify|prime|hotstar|youtube|chatgpt|claude|cursor|subscription|domain|hosting"),
    ("sehat", r"dawai|medicine|medical|doctor|hospital|gym|protein|chemist"),
    ("padhai", r"course|udemy|coursera|books?|kitaab|exam|fees?|tuition"),
    ("shopping", r"amazon|flipkart|myntra|ajio|meesho|nykaa|croma|shoes|joot[ae]|clothes|shirt|jeans|kapde|shopping|laptop|phone|headphones?|charger"),
    ("kiraya", r"rent|kiraya|pg|hostel"),
    ("ghoomna", r"movie|film|pvr|inox|bookmyshow|concert|game|hotel|oyo|trip|flight|ghoomne"),
    ("khud pe", r"haircut|baal|salon|grooming"), ("tohfa", r"gift|birthday|tohfa"))]

SPENT = r"kiya|liya|liye|diya|bheja|kharida|khaya|piya|bhara|laga|lagao|gaya|dalwaya|dala|karwaya|banwaya|udaya|chukaya|lautaya|kata"  # "lagao" is how लगा comes out
# "de diye", "transfer kar diye", "kat gaya": the first word says what was done
PAIRS = {"de": "diya", **dict.fromkeys(("bhej", "transfer", "upi", "gpay", "phonepe", "paytm", "pay", "send"), "bheja"), "return": "lautaya", "clear": "chukaya", "bhar": "bhara", "kat": "kata", "borrow": "udhaar"}
ASKS = re.compile(r"\b(kya|kaise|kaisa|kyun|kahan|kaun|kaunsa|kaunse|kaunsi|kis|kisko|kise|kab|kitne|batao|dikhao|sunao|dhoondho|search|likho|banao|karo(?! diya)|kar do|bhejo?|chahiye|kharidna|sakta|sakte|(?<!movie )(?<!film )(?<!cinema )(?<!match )dekha|socha|milega|agar|best|accha)\b")
DEBT = r"karz|udhaar|loan"
CARD = re.compile(r"\b(card|bank|bill)\b")
# money that has yet to move: "Rahul ko 5000 dene hain", "5000 wapas karne hain"
PROMISE = re.compile(r"\b(?:dena|dene|(?P<get>lena|lene|mangna)|lautane|chukane|bhejna|bharna|(?:wapas|return|transfer|upi|gpay|pay|clear) (?:karo|karna|karne))(?: hai| hain| tha?e?|$)")
# his own, though no line above understood it: he is told how to say it, and Claude doesn't get it
HIS = re.compile(rf"^salary\b|\b(?:mer[aei]|mujhe|maine)\b.*\b(?:salary|ctc|stipend|savings?|bachat)\b|\b(?:account|bank|wallet) me\b|\b(?:kiraya|rent|bill|credit card|sip|mutual funds?|fd|{DEBT}|emi|kisht|owe|owed|borrowed|lent|paid|spent)\b")
NOTE_IT = re.compile(r"\b(likho|jodo|note karo|add karo)( lo| do)?\b")  # "hisaab me likho 500 petrol"
STOP = set("aaj kal parso abhi maine mujhe mera hamne apne apna aur to ye wo bhi phir is us ek rupaye paisa karz udhaar loan emi kisht ka ki ke ko se ne me pe hai tha wapas kharch hisaab "
           "tak har se subah shaam raat dopahar pehle baad ab likho jodo note add karo lo ho aa pay kar yaad dilana dila reminder remind mujhpe shani hey".split()) | set(SPENT.split("|"))
BYPASS = re.compile(r"^(claude|online) (se|ko|pe) (poochho|puchho|poocho|pucho)\b", re.I)


# ── numbers ──

def _tokens(text: str) -> tuple[list[str], list[str]]:
    """His words, and the same words in the Roman spelling of hindi.py."""
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = re.sub(r"(?:₹|\brs\.?|\binr)\s*(\d[\d.]*)", r"\1 rupaye ", text, flags=re.I)
    text = re.sub(r"(?<=\d)\s*/-", " rupaye ", text).replace("%", " percent ")
    text = re.sub(r"(?<=\d)(?=[a-z])", " ", text, flags=re.I)  # 5k, 500rs
    r = hindi.roman(text).split()
    return hindi.words(text), [PAIRS[w] if w in PAIRS and {"diya", "kiya", "gaya"} & {*r[i + 1:i + 3]} else w for i, w in enumerate(r)]


def _numbers(r: list[str]) -> list[tuple[int, int, float]]:
    """(from, to, value) of "500", "do hazaar paanch sau", "1.5 lakh". A word such as "do" is a number only with a unit or rupaye behind it."""
    def value(w):
        return float(w) if re.fullmatch(r"\d+(\.\d+)?", w) else HALF.get(w, hindi.NUMBERS.get(w) if w != "sau" else None)

    out, i = [], 0
    while i < len(r):
        j, total, cur, sure, bit = i, 0.0, None, False, 0.0
        while j < len(r):
            w = r[j]
            if w in BIT and j + 1 < len(r) and (value(r[j + 1]) is not None or r[j + 1] in UNITS):
                bit = BIT[w]  # "sadhe teen", and "sava lakh" is one and a quarter
                cur = 1 + bit if r[j + 1] in UNITS and r[j + 1] != "sau" else None
            elif cur is None and value(w) is not None:
                cur, bit, sure = value(w) + bit, 0.0, sure or w[0].isdigit()
            elif w in UNITS and (cur is not None or w == "sau" and not total):
                total, cur, sure = total + (1 if cur is None else cur) * UNITS[w], None, True
            else:
                break
            j += 1
        if j > i and (sure or r[j:j + 1] == ["rupaye"]):
            out.append((i, j, total + (cur or 0)))
            i = j
        else:
            i = max(j, i + 1)
    return out


def _amounts(r: list[str]) -> list[tuple[int, int, float]]:
    """The numbers that can be rupees: no minutes, no lines, and in "2 chai 40 ki" only the 40."""
    out = [(i, j, v) for i, j, v in _numbers(r) if not COUNTS.match(r[j] if j < len(r) else "")]
    return len(out) > 1 and [m for m in out if m[2] >= 10 or r[m[1]:m[1] + 1] == ["rupaye"]] or out


def rs(paise: int) -> str:
    """123456700 -> "12,34,567 rupaye"."""
    n = str(round(abs(paise) / 100))
    head, tail = n[:-3], n[-3:]
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
    return ("-" if paise < 0 else "") + (f"{head},{tail}" if head else tail) + " rupaye"


def _date(day: str) -> str:
    return f"{int(day[8:])} {MONTHS[int(day[5:7]) - 1]}"


def _terms(d) -> list[str]:
    """"14 percent byaaj", "EMI 4,500 rupaye", "5 jan tak": what is known of them."""
    return [t for known, t in ((d["rate"] is not None, f"{d['rate'] or 0:g} percent byaaj"), (d["emi"], f"EMI {rs(d['emi'] or 0)}"), (d["due"], d["due"] and f"{_date(d['due'])} tak")) if known]


# ── one sentence ──

def _who(own: list[str], r: list[str], marks: tuple) -> str:
    """The name in front of se, ko, ne, ka or ki: at most three words."""
    for i, w in enumerate(r):
        if w in marks:
            k = i
            while k > 0 and i - k < 3 and r[k - 1] not in STOP and not r[k - 1][0].isdigit() and r[k - 1] not in UNITS and not COUNTS.match(r[k - 1]):
                k -= 1
            if k < i:
                return " ".join(x if x.isupper() else (x if x.isascii() else _latin(x)).capitalize() for x in own[k:i])
    return ""


def _due(r: list[str], today: datetime.date) -> str | None:
    """"15 january tak", "10 tarikh tak" -> a date to come."""
    s = " ".join(r)
    m = re.search(rf"\b(\d{{1,2}}) (?:({'|'.join(MONTHS)})\w*|date|tarikh)\b(?: \w+)? {'(?:tak|ko|pe)' if re.search(r'(emi|kisht|har mahine|yaad)', s) else 'tak'}\b", s)
    if not m:
        return None
    month, year = MONTHS.index(m[2]) + 1 if m[2] else today.month, today.year
    for _ in range(13):
        try:
            if (d := datetime.date(year, month, int(m[1]))) >= today:
                return d.isoformat()
        except ValueError:
            pass
        if m[2]:
            year += 1
        else:
            year, month = year + month // 12, month % 12 + 1
    return None


def read(text: str, today: datetime.date) -> dict | None:
    """What one sentence says about money, or None. {"do": spend | income | debt | pay | terms | which | unclear | foreign, ...}; "more" when it names
    another amount as well. unclear is about his money too, only not understood."""
    x = _read(text, today)
    return None if x and TECH.search(x.get("who") or "") else x


def _read(text: str, today: datetime.date) -> dict | None:
    own, r = _tokens(text)
    s, nums = " ".join(r), _numbers(r)
    rate = next((v for _, j, v in nums if r[j:j + 1] == ["percent"]), None)
    money = _amounts(r)
    emi = next((v for i, _, v in money if re.search(r"\b(emi|kisht)( \w+)?$", " ".join(r[:i]))), None)
    owes = re.search(rf"\b({DEBT}|emi|kisht)\b", s)
    amount = next((v for _, _, v in money if v != emi), None)
    day = today - datetime.timedelta({"kal": 1, "parso": 2}.get(next((w for w in r if w in ("kal", "parso")), ""), 0))
    base = {"day": day.isoformat(), "paise": round((amount or emi or 0) * 100), "more": sum(v != emi for _, _, v in money) > 1}
    due = _due(r, today)
    whole = owes and not base["paise"] and re.search(r"\b(chukaya|lautaya|wapas|bhara|diya)\b", s)  # "Rahul ka karz chuka diya"
    if not base["paise"] and rate is None and not whole and not (due and re.search(rf"\b({DEBT}|paisa)\b", s)) or len(r) > 30:
        return None
    if ASKS.search(PROMISE.sub(" ", NOTE_IT.sub(" ", s) if re.search(rf"\b(hisaab|kharch|rupaye|{DEBT})\b", s) else s)):
        return {"do": "unclear"} if owes and base["paise"] else None
    if any(r[j:j + 1] and r[j] in FOREIGN for _, j, _ in nums) and re.search(rf"\b(?!liye)({SPENT}|aaye|mila|kamaya|kharch)\b", s):  # "liye" is "for" as well
        return {"do": "foreign"}

    i, j, _ = money[0] if money else (0, 0, 0)
    rupee = "rupaye" in r[j:j + 1]
    before, after = r[:i], r[j + rupee:]
    near = " ".join(after[:3])
    if m := PROMISE.search(s):  # "Rahul ka 5000 dena hai", "Amit se 500 lene hain"
        who, coming = _who(own, r, ("ka", "ko", "ke", "se")), bool(m["get"])
        if re.search(rf"\b({SPENT})\b", s[m.end():]) or not who:
            return {"do": "unclear"} if owes or who or re.search(r"\bmujhe\b", s) and base["paise"] >= 10_000 else None
        if coming and re.search(rf"\b({DEBT}|emi) {m['get']}\b", s):
            return {"do": "unclear"}  # "5 lakh ka loan lena hai" is a wish
        if not (re.search(r"\b(paisa|udhaar|karz)\b", s) or re.match(rf"((ka|wapas|upi|transfer) )*({PROMISE.pattern})", near)):
            return {"do": "unclear"} if owes else None  # "Amazon se 500 ka mouse lena hai"
        due = due or ((today + datetime.timedelta(1)).isoformat() if "kal" in r else None)
        return {"do": "debt" if amount else "terms", "side": "lent" if coming else "borrowed", "who": who, "rate": rate, "emi": None, "due": due, **base, "day": today.isoformat()}
    if after[:1] == ["baaki"] and (rupee or base["paise"] >= 10_000):  # "Rahul pe 5000 baaki hai", "credit card ka 8500 baaki hai"
        lent, who = before[-1:] == ["pe"], _who(own, r, ("pe", "ka", "ki", "ke"))
        sure = lent or "mujhpe" in r or CARD.search(who.lower())
        return {"do": "debt" if sure else "which", "side": "lent" if lent else "borrowed", "who": who, "rate": rate, "emi": None, "due": due, **base, "day": today.isoformat()} if who else {"do": "unclear"}
    back = re.search(r"\b(wapas|lautaya|chukaya)\b", s)
    if (owes or rate) and "hai" in r and not back:  # how things stand: a loan he has, its interest, its EMI
        lent = bool(re.search(r"\bse\b.*\b(lene|lena|aane) \b", s))
        return {"do": "debt" if amount else "terms", "side": "lent" if lent else "borrowed", "who": _who(own, r, ("ka", "ki", "ke", "se", "ko", "pe", "loan")), "rate": rate,
                "emi": round(emi * 100) if emi else None, "due": due, **base}
    if back or whole or re.search(r"\b(emi|kisht)\b", s) and re.search(rf"\b({SPENT})\b", s):
        got = re.search(r"\bne\b", s) or re.search(r"\bse\b.*\b(mila|liya|liye|aaye)\b", s)
        return {"do": "pay", "side": "lent" if got else "borrowed", "who": _who(own, r, ("ne", "se") if got else ("ko", "ka", "ki", "ke")),
                "emi": bool(re.search(r"\b(emi|kisht)\b", s)), **base}
    if re.search(rf"\b({DEBT})\b", s) and re.search(r"\b(liya|liye|diya|kiya)\b", s):
        gave = "diya" in r
        return {"do": "debt", "side": "lent" if gave else "borrowed", "who": _who(own, r, ("ko",) if gave else ("se",)), "rate": rate, "emi": round(emi * 100) if emi else None,
                "due": due, **base}
    if owes or not money:
        return {"do": "unclear"} if owes else None

    if "yaad" in r:
        return {"do": "unclear"}  # "rent 12000 yaad dilana": nothing has moved yet
    earned = re.search(r"\b(salary|stipend|freelance|client|credit hu[ae]|refund|cashback|payment|bonus|kamai)\b", s)
    got = re.search(r"\b(aaye|mila|aa gaya|credit hu[ae])\b", s)

    def moved(*verbs) -> bool:  # the amount itself changed hands: "Sonu ko 200 diye", not "Sonu ko 3 file bheji"
        return any(v in r for v in verbs) and (rupee or bool({*before[-1:], *after[:1]} & {*verbs}))

    giver = _who(own, r, ("ne",)) if "ne" in r and moved("diya", "bheja") else _who(own, r, ("se",)) if "se" in r and moved("mila", "aaye") else ""
    if "kamaya" in r or giver or got and (earned or rupee) and "bill" not in r:
        return {"do": "income", "what": _rest(own, r, nums) or "kamai", "category": "kamai", "who": giver, **base}
    if re.search(r"\bse\b", s) and re.search(r"\b(liya|liye)\b", s) and not re.search(r"\b(ka|ki|ke) \w+", " ".join(after)):  # "papa se 2000 liye"
        return {"do": "debt", "side": "borrowed", "who": _who(own, r, ("se",)), "rate": None, "emi": None, "due": due, **base}
    kind = next((c for c, rx in CATEGORIES if rx.search(s) or rx.search(" ".join(own).lower())), None)
    if "ho gaya" in s and "kharch" not in r:
        return None  # "petrol 105 ka ho gaya" is its price
    done = re.search(rf"\b({SPENT}|kharch)\b", " ".join(after))  # the verb comes after the amount; "pay registration fee Rs 999" is somebody else's mail
    priced = after[:1] and after[0] in ("ka", "ki", "ke") and (kind or rupee) and (done or len(r) <= 5)  # "50 ki chai pi", "300 rupaye ka charger"
    put = before[-1:] and before[-1] in ("pe", "me", "liye") and re.match(rf"({SPENT}|kharch)\b(?! do\b)", near) and (rupee or kind or "kharch" in r or "laga" in r and "diya" not in r)
    gone = after[:1] == ["kata"] or kind and base["paise"] >= 1000 and after[:1] and after[0] in ("diya", "bhara", "bheja", "chukaya", "dala", "udaya")  # "kiraya 12000 diya", "Netflix ka 199 kat gaya"
    rest = [w for w in r[:i] + r[j:] if w not in STOP]
    short = rest and base["paise"] >= 1000 and not re.search(r"\b(khaya|piya)\b", s) and all(any(rx.fullmatch(w) for k, rx in CATEGORIES if k in DAILY) for w in rest)  # "chai 20", "500 petrol"
    given = "ko" in r and moved("diya", "bheja")
    if "hai" not in r and ("kharch" in r or priced or put or gone or short or given or rupee and done):
        who = _who(own, r, ("ko",)) if given else _who(own, r, ("ka", "ki", "ke")) if gone else ""
        return {"do": "spend", "what": _rest(own, r, nums) or kind or "kharch", "category": kind or (PEOPLE if given else OTHER), "who": who, **base}
    return {"do": "unclear"} if HIS.search(s) and (rupee or base["paise"] >= 10_000) else None


def read_all(text: str, today: datetime.date) -> list[dict]:
    """Every amount of "petrol 500, chai 20 aur 100 auto". One that can't be read makes the whole sentence unclear: nothing is dropped quietly."""
    x = read(text, today)
    if x and not x.get("more", True):
        return [x]
    parts = [read(p, today) for p in re.split(r"\s+(?:aur|and|phir|और|फिर)\s+|[,;।]+\s+|\s*\n\s*", text) if _amounts(_tokens(p)[1])]
    if len(parts) > 1 and all(p and p.get("paise") and not p["more"] for p in parts):
        return parts
    return [x] if x and "more" not in x else [{"do": "many"}] if x or any(parts) else []


def _rest(own: list[str], r: list[str], nums: list) -> str:
    """What it was for: the sentence without the number and the small words."""
    cut = {k for i, j, _ in nums for k in range(i, j + bool(j < len(r) and COUNTS.match(r[j])))}  # "11 baje" goes as a whole
    small = STOP | {"aaye", "mila", "kamaya", "hua", "total", "kul", "pi"}
    return " ".join(w if w.isascii() else r[k] if r[k].isascii() else _latin(w) for k, w in enumerate(own) if k not in cut and r[k] not in small)[:60]


# ── kept in data/hisaab.db ──

def _db(data: pathlib.Path) -> sqlite3.Connection:
    c = sqlite3.connect(data / "hisaab.db", timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript("""
        CREATE TABLE IF NOT EXISTS flow (id INTEGER PRIMARY KEY, at REAL, day TEXT, paise INTEGER, income INTEGER, category TEXT, what TEXT);
        CREATE TABLE IF NOT EXISTS debts (id INTEGER PRIMARY KEY, at REAL, day TEXT, side TEXT, who TEXT, paise INTEGER, due TEXT, rate REAL, emi INTEGER);
        CREATE TABLE IF NOT EXISTS paid (id INTEGER PRIMARY KEY, at REAL, day TEXT, debt INTEGER, paise INTEGER);""")
    return c


LETTERS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहअआइईउऊएऐओऔ", "ka kha ga gha na cha chha ja jha na ta tha da dha na ta tha da dha na pa pha ba bha ma ya ra la va sha sha sa ha "
                   "a aa i i u u e ai o au".split(), strict=True))
SIGNS = dict(zip("ािीुूृेैोौ्", ["aa", "i", "i", "u", "u", "ri", "e", "ai", "o", "au", ""], strict=True))  # each takes the place of the a in the letter before it


def _latin(w: str) -> str:
    """राहुल -> rahul, समोसा -> samosa: the laptop's own voice reads no Devanagari."""
    t = ""
    for ch in unicodedata.normalize("NFD", w).replace("\u093c", ""):
        t = t[:-1] + SIGNS[ch] if ch in SIGNS else t + ("n" if ch in "ंँ" else LETTERS.get(ch, ch))
    return (t[:-1] if not w.isascii() and re.search(r"[^a]a$", t) else t).replace("aa", "a")


def _name(who: str) -> frozenset:
    """The words of a name in one spelling, so that राहुल, Rahul and Raahul are one person and Amit and Sumit two."""
    return frozenset(hindi._spelt(_latin(w)) for w in who.lower().split())


def _same(a: str, b: str) -> bool:
    x, y = _name(a), _name(b)
    return bool(x and y) and (x <= y or y <= x)  # "HDFC" and "HDFC bank"


def left(debt, paid: list, today: datetime.date) -> int:
    """What is still owed, with interest by the day on what was left each day."""
    total, last = float(debt["paise"]), debt["day"]
    for day, paise in [*sorted((p["day"], p["paise"]) for p in paid if p["debt"] == debt["id"]), (today.isoformat(), 0)]:
        days = max(0, (datetime.date.fromisoformat(day) - datetime.date.fromisoformat(last)).days)
        total += max(0, total) * (debt["rate"] or 0) / 100 * days / 365 - paise
        last = max(day, last)
    return max(0, round(total))


def debts(c: sqlite3.Connection, today: datetime.date, side: str | None = None) -> list[dict]:
    paid = c.execute("SELECT * FROM paid").fetchall()
    rows = [{**dict(d), "left": left(d, paid, today), "due": _next(d, paid)} for d in c.execute("SELECT * FROM debts ORDER BY day, id")]
    return [d for d in rows if d["left"] > 0 and side in (None, d["side"])]


def _month_on(day: datetime.date) -> datetime.date:
    first = (day.replace(day=1) + datetime.timedelta(32)).replace(day=1)
    return first.replace(day=min(day.day, ((first + datetime.timedelta(32)).replace(day=1) - datetime.timedelta(1)).day))


def _next(debt, paid: list) -> str | None:
    """When it is due. An EMI comes every month: each month he paid in moves its date one month on."""
    due = debt["due"]
    if due and debt["emi"]:
        for _ in {p["day"][:7] for p in paid if p["debt"] == debt["id"]}:
            due = _month_on(datetime.date.fromisoformat(due)).isoformat()
    return due


def plan(owed: list[dict], monthly: int, first) -> tuple[int, int, list[str]] | None:
    """(months, interest, order) when `monthly` goes out until nothing is left: every EMI first, the rest to the debt that `first` puts on top.
    None when it never ends."""
    todo, interest, order = [dict(d) for d in owed], 0.0, []
    for month in range(1, 601):
        for d in todo:
            more = d["left"] * (d["rate"] or 0) / 1200
            d["left"], interest = d["left"] + more, interest + more
        money = monthly
        for d in todo:
            pay = min(d["emi"] or 0, d["left"], money)
            d["left"], money = d["left"] - pay, money - pay
        for d in sorted(todo, key=first):
            pay = min(d["left"], money)
            d["left"], money = d["left"] - pay, money - pay
        order += [d["who"] for d in todo if d["left"] < 1]
        todo = [d for d in todo if d["left"] >= 1]
        if not todo:
            return month, round(interest), list(dict.fromkeys(order))
    return None


# ── what he says ──

UNDO = re.compile(r"\b(hisaab|kharch|kharche|entry)\b.*\b(aakhri|last|galat)\b.*\bhatao\b|\b(aakhri|last|galat)\b.*\b(hisaab|kharch|entry)\b.*\bhatao\b")
ASK_DEBT = re.compile(r"\b(emi|kisht)\b.*\bkitne\b|\bkitne\b.*\b(emi|kisht)\b|"
                      rf"\b({DEBT}|paisa)\b.*\bkab (tak )?(dena|dene|lena|lene|lautane|chukane)\b|\b(owe|owes)\b|"
                      r"^(?!.*\b(kaise|chahiye|likho|banao|message|mail)\b).*\bpaisa (wapas|lautaya|chukaya|baaki|dena|dene|lena|lene)\b|"
                      rf"\bkitne\b.*\b({DEBT}|dena|dene|lena|lene) ?(baaki|hai|hain|bacha)?|\b({DEBT})\b.*\b(kitne|baaki|batao|dikhao|list|hisaab)\b|\bkis(ko|ka|ki|se|\w+)? (kis\w* )?.*\b(dena|dene|lene) hain?\b")
ASK_PLAN = re.compile(rf"\b({DEBT}|emi)\b.*\b(kaise|plan|jaldi|khatam)\b|\b(kaise|plan)\b.*\b({DEBT})\b.*\b(khatam|chukau|chukaun|chukane|chukaya|utaru|utarun|do)\b")
ASK_ONE = re.compile(r"\b(ka|ke|ki) (kitne baaki|hisaab)\b|\bbaaki (hai )?(ka|ke|ki)\b")  # only when he has money with that person: "is project ka kitna baaki hai" is not about it
ASK_FLOW = re.compile(r"\bkitne\b.*\b(kharch|kamaya|udaya|bacha|bachaya)\b|\bbachat\b.*\bkitne\b|\bkitne\b.*\bbachat\b|\bmer[aei] salary\b.*\bkitne\b|\bkharch\b.*\b(kitne|batao|dikhao|sunao|hisaab)\b|\bpaisa kahan (gaya|ja|kharch|jata)\b|\b(aaj|kal|hafte|mahine) (ka|ke|ki) (hisaab|kharch)\b|\bkharch\b.*\bkam\b|^(mera )?hisaab( batao| dikhao| sunao| do)?$")


def _period(s: str, today: datetime.date) -> tuple[str, datetime.date, datetime.date]:
    first = today.replace(day=1)
    if re.search(r"\b(pichhla|pichhle|last) mahine\b", s):
        end = first - datetime.timedelta(1)
        return "Pichhle mahine", end.replace(day=1), end
    if m := re.search(rf"\b({'|'.join(MONTHS)})[a-z]* (me|ka|ke)\b", s):
        a = datetime.date(today.year - (MONTHS.index(m[1]) + 1 > today.month), MONTHS.index(m[1]) + 1, 1)
        return a.strftime("%B") + " me", a, min(today, _month_on(a) - datetime.timedelta(1))
    if "hafte" in s:
        return "7 din me", today - datetime.timedelta(6), today
    if re.search(r"\baaj\b", s):
        return "Aaj", today, today
    if re.search(r"\bkal\b", s):
        return "Kal", today - datetime.timedelta(1), today - datetime.timedelta(1)
    return "Is mahine", first, today


def _sums(c, a: datetime.date, b: datetime.date) -> tuple[int, int, list]:
    rows = c.execute("SELECT category, income, sum(paise) AS n FROM flow WHERE day BETWEEN ? AND ? GROUP BY income, category ORDER BY n DESC", (a.isoformat(), b.isoformat())).fetchall()
    return sum(r["n"] for r in rows if not r["income"]), sum(r["n"] for r in rows if r["income"]), [(r["category"], r["n"]) for r in rows if not r["income"]]


def _flow(c, s: str, today: datetime.date) -> str:
    name, a, b = _period(s, today)
    out, came, kinds = _sums(c, a, b)
    if kind := next((k for k, rx in CATEGORIES if rx.search(s)), None):  # "khane pe kitna kharch hua"
        return f"{name} {kind} pe {rs(dict(kinds).get(kind, 0))}, kul {rs(out)} me se."
    if not out and not came:
        return f"{name} kuch likha nahi hai. Bolo: aaj 500 kharch kiya khane pe."
    text = f"{name} {rs(out)} kharch" + (f", {rs(came)} aaye, " + (f"bacha {rs(came - out)}" if came >= out else f"{rs(out - came)} zyada gaya") if came else "") + "."
    if len(kinds) > 1:
        text += " Sabse zyada: " + ", ".join(f"{k} {rs(n)}" for k, n in kinds[:3]) + "."
    if name == "Is mahine":
        end = a - datetime.timedelta(1)
        before, _, was = _sums(c, end.replace(day=1), min(end, end.replace(day=min(end.day, b.day))))
        if before:
            up = max(((n - dict(was).get(k, 0), k) for k, n in kinds), default=(0, ""))
            text += f" Pichhle mahine is tarikh tak {rs(before)} tha." + (f" {up[1]} pe {rs(up[0])} zyada." if up[0] > 0 and out > before else "")
    return text


def _named(rows: list[dict], own: list[str]) -> list[dict]:
    """Only the ones he names, or all."""
    said = _name(" ".join(own))
    return [d for d in rows if _name(d["who"]) <= said] or [d for d in rows if _name(d["who"]) & said] or rows


def _by_name(rows: list[dict]) -> list[dict]:
    """Two loans from one person as one line: the sum, the first date."""
    out: list[dict] = []
    for d in rows:
        if had := next((o for o in out if _name(o["who"]) == _name(d["who"])), None):
            had.update(left=had["left"] + d["left"], due=min(filter(None, (had["due"], d["due"])), default=None), rate=had["rate"] or d["rate"])
        else:
            out.append(dict(d))
    return sorted(out, key=lambda d: (d["due"] or "9", -d["left"]))


def _owing(c, own: list[str], today: datetime.date) -> str:
    parts = []
    for side, head in (("borrowed", "Dena hai"), ("lent", "Lena hai")):
        if rows := _by_name([d for d in debts(c, today, side) if d in _named(debts(c, today), own)]):
            parts.append(f"{head} {rs(sum(d['left'] for d in rows))}: " + ", ".join(
                f"{d['who']} {rs(d['left'])}" + (f" ({', '.join(t)})" if (t := _terms(d)) else "") for d in rows) + ".")
    return " ".join(parts) or "Koi karz likha nahi hai. Bolo: Rahul ko 5000 dene hain, ya Rahul se 5000 udhaar liya."


def due(data: pathlib.Path, now: datetime.datetime) -> str:
    """What has to be paid or is to come back by tomorrow, and once a week what is late. Said only by the laptop's own voice (chores.check_dues)."""
    today = (now - datetime.timedelta(hours=4)).date()
    with closing(_db(data)) as c:
        rows = [d for d in _by_name(debts(c, today)) if d["due"] and ((late := (today - datetime.date.fromisoformat(d["due"])).days) in (-1, 0) or late > 0 and late % 7 == 0)]
    return "Hisaab: " + " ".join(f"{d['who']} {'ko' if d['side'] == 'borrowed' else 'se'} {rs(d['emi'] or d['left'])} {'dene' if d['side'] == 'borrowed' else 'lene'} hain, "
                                 f"{'aaj' if d['due'] == today.isoformat() else 'kal' if d['due'] > today.isoformat() else 'tareekh ' + _date(d['due']) + ' thi'}." for d in rows) if rows else ""


def _way_out(c, own: list[str], r: list[str], today: datetime.date) -> str:
    owed = _named(debts(c, today, "borrowed"), own)
    if not owed:
        return "Koi karz likha nahi hai. Bolo: HDFC ka 80000 ka loan hai 14 percent pe, EMI 4500."
    least = sum(d["emi"] or 0 for d in owed)
    said = _amounts(r)
    monthly = round(said[-1][2] * 100) if said else least
    if not monthly:
        return f"{rs(sum(d['left'] for d in owed))} dena hai. Mahine ke kitne de sakte ho? Bolo: karz kaise chukau, mahine ke 5000."
    if monthly < least:
        return f"EMI hi {rs(least)} ki hai, {rs(monthly)} me nahi chalega."
    ways = {"byaaj": plan(owed, monthly, lambda d: (-(d["rate"] or 0), d["left"])), "chhota": plan(owed, monthly, lambda d: d["left"])}
    if not ways["byaaj"]:
        return f"Mahine ke {rs(monthly)} me ye kabhi khatam nahi hoga, byaaj hi zyada hai. Thoda badhao."
    (m1, i1, o1), (m2, i2, o2) = ways["byaaj"], ways["chhota"] or ways["byaaj"]
    text = f"Mahine ke {rs(monthly)} se {m1} mahine me sab khatam, byaaj {rs(i1)}."
    if len(owed) > 1:
        text = f"Mahine ke {rs(monthly)} se: zyada byaaj wala pehle to {m1} mahine, byaaj {rs(i1)} ({', '.join(o1)}). Chhota karz pehle to {m2} mahine, byaaj {rs(i2)} ({', '.join(o2)})."
        text += " Dono barabar hain, chhota pehle khatam karna aasaan lagta hai." if abs(i2 - i1) < 10_000 else f" Fark {rs(i2 - i1)} ka hai."
    if soon := [f"{d['who']} ko {_date(d['due'])} tak" for d in _by_name(owed) if d["due"] and not d["emi"]]:
        text += f" Tareekh wale pehle: {', '.join(soon)}."
    if none := list(dict.fromkeys(d["who"] for d in owed if d["rate"] is None)):
        text += f" {', '.join(none)} ka byaaj nahi pata, zero maana. Ho to bolo: {none[0]} ke karz pe 12 percent byaaj hai."
    return text


def _keep(c, x: dict, today: datetime.date, now: float) -> str:
    amount = rs(x.get("paise", 0))
    if x["do"] == "spend" and x.get("who") and any(_same(d["who"], x["who"]) for d in debts(c, today, "borrowed")):  # "Rahul ko 500 diye", and he owes Rahul
        x = {**x, "do": "pay", "side": "borrowed"}
    if x["do"] == "income" and x["who"] and any(_same(d["who"], x["who"]) for d in debts(c, today, "lent")):  # "Amit ne 500 diye", and Amit owes him
        x = {**x, "do": "pay", "side": "lent"}
    if x["do"] in ("spend", "income"):
        c.execute("INSERT INTO flow (at, day, paise, income, category, what) VALUES (?, ?, ?, ?, ?, ?)", (now, x["day"], x["paise"], x["do"] == "income", x["category"], x["what"]))
        out, _, _ = _sums(c, today, today)
        return f"{amount} aaye, {x['what']}." if x["do"] == "income" else f"{amount}, {x['what']}" + (f" ({x['category']})" if x["category"] not in (OTHER, x["what"].lower()) else "") + f". Aaj kul {rs(out)}."
    if x["do"] == "many":
        return "likha nahi, isme ek se zyada rakam hai. Aise bolo: 500 ka petrol, 20 ki chai aur 100 ka auto."
    if x["do"] == "which":
        return f"likha nahi, dena hai ya lena? Bolo: {x['who']} ko {rs(x['paise'])[:-7]} dene hain, ya {x['who']} se {rs(x['paise'])[:-7]} lene hain."
    if x["do"] == "foreign":
        return "likha nahi, rupaye me bolo. Aaj ka rate mere paas nahi hai."
    if x["do"] == "unclear":
        return ("likha nahi, samajh nahi aayi. Aise bolo: bijli ka bill 1200 bhara, Rahul ko 5000 dene hain, ya Rahul se 5000 udhaar liya. Paise ki baat main apne aap Claude ko nahi bhejti; "
                "usse poochna ho to aage laga do: claude se poocho.")
    owe = x["side"] == "borrowed"
    if x["do"] == "debt":
        if not x["who"]:
            return "kiska? Naam ke saath bolo: Rahul se 5000 udhaar liya."
        who = next((d["who"] for d in c.execute("SELECT who FROM debts") if _name(d["who"]) == _name(x["who"])), x["who"])  # राहुल and Rahul under one name
        c.execute("INSERT INTO debts (at, day, side, who, paise, due, rate, emi) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (now, x["day"], x["side"], who, x["paise"], x["due"], x["rate"], x["emi"]))
        return (f"{who} {'ko' if owe else 'se'} {amount} {'dene' if owe else 'lene'} hain{''.join(', ' + t for t in _terms(x))}. Kul {'dena' if owe else 'lena'} {rs(sum(d['left'] for d in debts(c, today, x['side'])))}.")
    rows = debts(c, today, x["side"])
    mine = [d for d in rows if not x["who"] or _same(d["who"], x["who"])]
    mine = [d for d in mine if _name(d["who"]) == _name(x["who"])] or mine
    names = list(dict.fromkeys(d["who"] for d in mine))
    if not mine:
        return f"{x['who'] or 'ye'} ka khula karz likha nahi hai" + (f". Jo likha hai: {', '.join(dict.fromkeys(d['who'] for d in rows))}." if rows else ".")
    if len(names) > 1:
        return f"kiska? {' ya '.join(names)}. Naam ke saath dobara bolo."
    if x["do"] == "terms":
        c.execute("UPDATE debts SET rate = coalesce(?, rate), emi = coalesce(?, emi), due = coalesce(?, due) WHERE id = ?", (x["rate"], x["emi"], x["due"], mine[-1]["id"]))
        return f"{names[0]}: {', '.join(_terms(x))}. Likh liya."
    owed = sum(d["left"] for d in mine)
    paise = x["paise"] or (sum(d["emi"] or 0 for d in mine) if x.get("emi") else owed)  # "HDFC ki EMI bhar di", "Rahul ka karz chuka diya"
    if not paise:
        return f"kitni? Bolo: {names[0]} ki EMI 4500 bhari."
    rest = paise
    for d in mine:  # the oldest first; what is over goes to the last one
        part = rest if d is mine[-1] else min(rest, d["left"])
        if part:
            c.execute("INSERT INTO paid (at, day, debt, paise) VALUES (?, ?, ?, ?)", (now, x["day"], d["id"], part))
            rest -= part
    more = f" Dena {rs(owed)} hi tha, {rs(paise - owed)} zyada {'gaya' if owe else 'aaya'}." if paise > owed + 99 else ""
    return f"{names[0]} {'ko' if owe else 'se'} {rs(paise)} {'chukaye' if owe else 'wapas mile'}. " + (f"Baaki {rs(owed - paise)}." if owed - paise > 99 else "Ye khatam, badhiya.") + more


def _undo(c) -> str:
    """Everything the last sentence wrote."""
    at = max((r[0] for t in ("flow", "debts", "paid") for r in c.execute(f"SELECT max(at) FROM {t}") if r[0]), default=None)
    if at is None:
        return "hatane ko kuch nahi hai."
    gone = [f"{rs(r['paise'])}, {r['said']}" for t, said in (("flow", "what"), ("debts", "who || ' ka karz'"), ("paid", "'karz ki wapsi'")) for r in c.execute(f"SELECT paise, {said} AS said FROM {t} WHERE at = ?", (at,))]
    c.execute("DELETE FROM paid WHERE at = ? OR debt IN (SELECT id FROM debts WHERE at = ?)", (at, at))
    c.execute("DELETE FROM flow WHERE at = ?", (at,))
    c.execute("DELETE FROM debts WHERE at = ?", (at,))
    return f"hata diya: {'; '.join(gone)}."


ELSEWHERE = re.compile(r"\b(claude|token|tokens|api|usage|trading|trade|portfolio|share|shares|stock|stocks|nifty)\b")  # usage.py and market.py answer those


def about(text: str) -> bool:
    """For a reminder: does it name his money? In doubt yes, then it is said by the laptop's own voice and the phone gets no words."""
    r = _tokens(text)[1]
    s, said = " ".join(r), _amounts(r)
    return bool(HIS.search(s) or PROMISE.search(s) and said or re.search(r"\b(rupaye|paisa|salary|fees?|kharch|hisaab)\b", s) or any(v >= 100 and v % 50 == 0 for _, _, v in said))


def handle(text: str, data: pathlib.Path, now: datetime.datetime | None = None) -> str | None:
    """The answer, or None when the sentence is not about his money. data=None: only say whether it is."""
    now = now or datetime.datetime.now()
    today = (now - datetime.timedelta(hours=4)).date()  # his day ends at four in the morning, as in SHIORI
    own, r = _tokens(text)
    s = " ".join(r)
    if BYPASS.match(text.strip()) or {"paper", "shiori"} & {*r}:
        return None
    ask = (lambda c: _undo(c)) if UNDO.search(s) else (lambda c: _way_out(c, own, r, today)) if ASK_PLAN.search(s) else None
    said = [] if ask or re.search(r"\b(tokens?|credits)\b", s) else read_all(text, today)
    if len(text) > 400 and (ask or not said or said[0]["do"] in ("many", "unclear", "foreign")):
        return None  # a long paste; a list of what he spent is read, anything else is Claude's
    if not ask and (not said or said[0]["do"] in ("unclear", "foreign", "many")):
        ask = (lambda c: _owing(c, own, today)) if ASK_DEBT.search(s) else (lambda c: _flow(c, s, today)) if ASK_FLOW.search(s) and not ELSEWHERE.search(s) else None
    if not ask and not said and data and ASK_ONE.search(s):
        with closing(_db(data)) as c:
            known = any(_name(d["who"]) <= _name(" ".join(own)) for d in debts(c, today))
        ask = (lambda c: _owing(c, own, today)) if known else None
    if not ask and not said:
        return None
    if data is None:
        return "Hisaab:"
    with closing(_db(data)) as c, c:
        return "Hisaab: " + (ask(c) if ask else " ".join(_keep(c, x, today, now.timestamp()) for x in said))
