"""Interview mail check: is this recruiter / interview / offer mail real? Then Shani says it out loud and pings the phone.

For each new job mail it looks at:
  1. What Gmail itself checked: the Authentication-Results header (SPF, DKIM, DMARC), and whether the signing
     domain is the From domain (aligned).
  2. Who sent it: the company's own domain, a known hiring system (Greenhouse, Lever, Workday...), or a free
     mailbox (gmail.com, outlook.com) pretending to be a company. A different Reply-To is a warning.
  3. Did you apply there: the companies in Radar's C2 Ops.
  4. Scam signs: asks for money or a "refundable" fee, WhatsApp/Telegram as the way to talk, gift cards or crypto,
     an offer with no interview, short links, bank or Aadhaar/PAN details asked up front.

Result: "pakka" (looks real), "shak hai" (check yourself), or "fake lagta hai" (leave it), with the reasons.
It can't prove a mail is real, only that the usual signs line up; a phone call is not checked here.

Mail comes over Gmail IMAP, read-only (it never marks, moves or deletes anything). Setup once, see docs/MAIL.md:
    python -c "import keyring; keyring.set_password('shani', 'GMAIL_USER', input('gmail: '))"
    python -c "import keyring; keyring.set_password('shani', 'GMAIL_APP_PASSWORD', input('app password: '))"
"""
import datetime
import email
import email.policy
import email.utils
import imaplib
import json
import pathlib
import re
import sqlite3
from dataclasses import asdict, dataclass, field

FREE_MAIL = {"gmail.com", "googlemail.com", "yahoo.com", "yahoo.in", "yahoo.co.in", "outlook.com", "hotmail.com", "live.com",
             "rediffmail.com", "icloud.com", "proton.me", "protonmail.com", "aol.com", "zoho.com", "yandex.com", "gmx.com", "mail.com"}
ATS = {"greenhouse.io", "greenhouse-mail.io", "lever.co", "hire.lever.co", "ashbyhq.com", "myworkday.com", "workday.com",
       "smartrecruiters.com", "icims.com", "workable.com", "workablemail.com", "jobvite.com", "bamboohr.com", "recruitee.com",
       "teamtailor.com", "breezy.hr", "successfactors.com", "taleo.net", "oraclecloud.com", "freshteam.com", "keka.com",
       "darwinbox.in", "zohorecruit.com", "naukri.com", "linkedin.com", "indeed.com", "instahyre.com", "wellfound.com",
       "hackerrank.com", "hackerearth.com", "codility.com", "testgorilla.com", "mettl.com", "calendly.com", "goodtime.io"}
TWO_PART = {"co.in", "co.uk", "com.au", "co.jp", "com.sg", "org.in", "net.in", "ac.in", "gov.in", "com.br"}

JOB_WORDS = re.compile(r"\b(interview|assessment|coding (test|round)|technical round|hr round|next round|shortlist(ed)?|"
                       r"offer letter|job offer|offer of employment|recruiter|hiring manager|application (status|update)|"
                       r"take[- ]home|assignment|schedule (a|your) (call|chat)|onboarding)\b", re.I)
SCAM = [
    (re.compile(r"\b(registration|security|processing|training|refundable|laptop|visa) (fee|deposit|charges?)\b|"
                r"\bpay (rs\.?|inr|₹|\$)\s?\d|\b(deposit|transfer) (rs\.?|inr|₹|\$)", re.I), "paise maang raha hai"),
    (re.compile(r"\b(whats ?app|telegram)\b.{0,60}\b(hr|recruiter|interview|contact|message|join|chat)\b|"
                r"\b(hr|recruiter|interview|contact)\b.{0,60}\b(whats ?app|telegram)\b|t\.me/|wa\.me/", re.I | re.S),
     "WhatsApp/Telegram pe baat karne ko keh raha hai"),
    (re.compile(r"\b(gift ?card|bitcoin|usdt|crypto wallet|western union)\b", re.I), "gift card ya crypto"),
    (re.compile(r"\b(selected|hired) without (an )?interview\b|\bno interview (needed|required)\b|"
                r"\bcongratulations[^.]{0,80}\b(selected|offer)\b", re.I), "bina interview ke selection/offer"),
    (re.compile(r"\b(aadhaar|aadhar|pan card|bank account (number|details)|ifsc|otp)\b", re.I), "Aadhaar/PAN/bank details maang raha hai"),
    (re.compile(r"https?://(bit\.ly|tinyurl\.com|t\.co|goo\.gl|cutt\.ly|rb\.gy|is\.gd|shorturl\.at)/", re.I), "chhota (short) link"),
]


def base_domain(addr_or_host: str) -> str:
    host = addr_or_host.rsplit("@", 1)[-1].strip().strip(">").lower().rstrip(".")
    parts = host.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in TWO_PART:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def auth_results(msg) -> dict:
    """spf/dkim/dmarc from the Authentication-Results header Gmail adds (the first one is Gmail's own)."""
    out = {"spf": "none", "dkim": "none", "dmarc": "none", "dkim_domains": []}
    headers = msg.get_all("Authentication-Results") or []
    if not headers:
        return out
    h = " ".join(str(headers[0]).split())
    for key in ("spf", "dmarc"):
        if m := re.search(rf"\b{key}=(\w+)", h, re.I):
            out[key] = m[1].lower()
    dk = re.findall(r"\bdkim=(\w+)[^;]*?header\.(?:i|d)=@?([\w.-]+)", h, re.I)
    if dk:
        out["dkim"] = "pass" if any(r.lower() == "pass" for r, _ in dk) else dk[0][0].lower()
        out["dkim_domains"] = [base_domain(d) for r, d in dk if r.lower() == "pass"]
    elif m := re.search(r"\bdkim=(\w+)", h, re.I):
        out["dkim"] = m[1].lower()
    return out


def body_text(msg, limit: int = 20000) -> str:
    try:
        part = msg.get_body(preferencelist=("plain", "html"))
        text = part.get_content() if part else ""
    except Exception:  # odd encodings: fall back to the raw payload
        text = str(msg.get_payload(decode=False))[:limit]
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(text.split())[:limit]


@dataclass
class Check:
    verdict: str  # pakka | shak hai | fake lagta hai
    reasons: list[str] = field(default_factory=list)
    sender: str = ""
    domain: str = ""
    subject: str = ""
    company: str = ""  # the applied company it matched, if any
    is_job: bool = True


def _names(company: str) -> list[str]:
    words = re.sub(r"\b(inc|ltd|llc|pvt|private|limited|technologies|technology|labs|solutions|software|corp|co)\b\.?", " ",
                   company.lower())
    return [w for w in re.findall(r"[a-z0-9]+", words) if len(w) >= 3]


def match_company(applied: list[str], *texts: str) -> str:
    hay = " ".join(texts).lower()
    squashed = re.sub(r"[^a-z0-9]", "", hay)
    for c in applied:
        names = _names(c)
        if names and ("".join(names) in squashed or all(n in hay for n in names)):
            return c
    return ""


def check(msg, applied: list[str] | None = None) -> Check:
    """msg: an email.message.EmailMessage. applied: company names from Radar's C2 Ops."""
    applied = applied or []
    name, addr = email.utils.parseaddr(str(msg.get("From", "")))
    dom = base_domain(addr) if "@" in addr else ""
    subject = " ".join(str(msg.get("Subject", "")).split())
    text = body_text(msg)
    c = Check("shak hai", sender=f"{name} <{addr}>".strip(), domain=dom, subject=subject[:200])
    c.is_job = bool(JOB_WORDS.search(subject) or JOB_WORDS.search(text[:3000]))

    a = auth_results(msg)
    aligned = dom in a["dkim_domains"]
    bad_auth = a["dmarc"] == "fail" or (a["spf"] in ("fail", "softfail") and a["dkim"] != "pass")
    good_auth = a["dmarc"] == "pass" or (a["dkim"] == "pass" and aligned)
    if bad_auth:
        c.reasons.append(f"Gmail ki jaanch fail (SPF {a['spf']}, DKIM {a['dkim']}, DMARC {a['dmarc']})")
    elif good_auth:
        c.reasons.append(f"Gmail ki jaanch pass (DMARC {a['dmarc']}, DKIM {a['dkim']})")
    else:
        c.reasons.append(f"Gmail ki jaanch adhoori (SPF {a['spf']}, DKIM {a['dkim']}, DMARC {a['dmarc']})")

    _, reply = email.utils.parseaddr(str(msg.get("Reply-To", "")))
    if reply and "@" in reply and base_domain(reply) != dom:
        c.reasons.append(f"Reply-To alag domain pe jaata hai ({base_domain(reply)})")

    ats = dom in ATS
    free = dom in FREE_MAIL
    c.company = match_company(applied, name, dom, subject, text[:3000] if ats else "")
    if free:
        c.reasons.append(f"company ka mail nahi, free mailbox ({dom}) se aaya")
    elif ats:
        c.reasons.append(f"hiring system se aaya ({dom})")

    if c.company:
        c.reasons.append(f"Radar me {c.company} pe apply kiya tha")
    elif applied:
        c.reasons.append("Radar ki applications me ye company nahi mili")

    scams = [why for rx, why in SCAM if rx.search(subject + " " + text)]
    c.reasons += scams
    strong = [s for s in scams if s != "chhota (short) link"]

    if bad_auth or (strong and (free or not good_auth)) or len(strong) >= 2:
        c.verdict = "fake lagta hai"
    elif good_auth and not free and not strong and (c.company or (ats and not applied)) and not (reply and base_domain(reply) != dom and not ats):
        c.verdict = "pakka"
    return c


def say_line(c: Check) -> str:
    who = c.company or c.sender.split("<")[0].strip() or c.domain
    if c.verdict == "fake lagta hai":
        return f"Dhyaan do, {who} ka job mail fake lagta hai: {c.reasons[-1] if c.reasons else ''}. Use mat kholna."
    top = next((r for r in c.reasons if "Radar" in r), c.reasons[0] if c.reasons else "")
    return f"Naya interview mail, {who}: {c.subject[:90]}. Jaanch: {c.verdict}, {top}."


# ── Gmail over IMAP (read-only) ──

QUERY = ('newer_than:3d (interview OR assessment OR "coding test" OR "next round" OR shortlisted OR "offer letter" OR '
         'recruiter OR "application status" OR "take home" OR assignment)')


def fetch(user: str, password: str, since_uid: int = 0, imap_cls=imaplib.IMAP4_SSL, max_bytes: int = 2_000_000):
    """New job-looking mails after since_uid: [(uid, EmailMessage)]. Opens INBOX read-only; nothing is marked as read."""
    m = imap_cls("imap.gmail.com", 993)
    try:
        m.login(user, password)
        m.select("INBOX", readonly=True)
        typ, data = m.uid("SEARCH", "X-GM-RAW", f'"{QUERY.replace(chr(34), chr(92) + chr(34))}"')
        uids = [int(u) for u in (data[0] or b"").split() if int(u) > since_uid] if typ == "OK" else []
        out = []
        for uid in uids[-30:]:
            typ, size = m.uid("FETCH", str(uid), "(RFC822.SIZE)")
            n = int(re.search(rb"RFC822\.SIZE (\d+)", size[0] or b"0 RFC822.SIZE 0")[1]) if typ == "OK" else 0
            part = "BODY.PEEK[]" if n <= max_bytes else "BODY.PEEK[HEADER]"
            typ, data = m.uid("FETCH", str(uid), f"({part})")
            raw = next((d[1] for d in data if isinstance(d, tuple)), b"") if typ == "OK" else b""
            if raw:
                out.append((uid, email.message_from_bytes(raw, policy=email.policy.default)))
        return out
    finally:
        try:
            m.logout()
        except Exception:
            pass


# ── storage ──

def _db(path: pathlib.Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(path, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS mails (msgid TEXT PRIMARY KEY, uid INTEGER, at TEXT, sender TEXT, domain TEXT,
                 subject TEXT, company TEXT, verdict TEXT, reasons TEXT)""")
    return c


def save(db: pathlib.Path, uid: int, msg, c: Check) -> bool:
    """True when it is new (not seen before)."""
    msgid = str(msg.get("Message-ID") or f"uid-{uid}")
    with _db(db) as con:
        cur = con.execute("INSERT OR IGNORE INTO mails VALUES (?,?,?,?,?,?,?,?,?)",
                          (msgid, uid, datetime.datetime.now().isoformat(timespec="seconds"), c.sender, c.domain,
                           c.subject, c.company, c.verdict, json.dumps(c.reasons, ensure_ascii=False)))
        return cur.rowcount > 0


def last_uid(db: pathlib.Path) -> int:
    with _db(db) as con:
        return con.execute("SELECT COALESCE(MAX(uid), 0) FROM mails").fetchone()[0]


def recent(db: pathlib.Path, hours: int = 24) -> list[dict]:
    since = (datetime.datetime.now() - datetime.timedelta(hours=hours)).isoformat()
    with _db(db) as con:
        rows = con.execute("SELECT * FROM mails WHERE at >= ? ORDER BY at DESC", (since,)).fetchall()
    return [{**dict(r), "reasons": json.loads(r["reasons"])} for r in rows]


def as_dict(c: Check) -> dict:
    return asdict(c)
