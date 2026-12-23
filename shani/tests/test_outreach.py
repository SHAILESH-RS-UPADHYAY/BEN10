"""Mail drafts for his LinkedIn connections (outreach.py) and the windows for keys (keys.py): fakes for Hunter, Claude and Gmail."""
import contextlib
import datetime
import email
import email.policy
import imaplib
import os
import pathlib
import sys
import time
import zipfile

import pytest

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import hindi  # noqa: E402
import keys  # noqa: E402
import outreach  # noqa: E402

NEW = "First Name,Last Name,URL,Connected On\nPriya,Nair,https://www.linkedin.com/in/priya-nair-12ab,20 Dec 2026\nAmit,Rao,https://www.linkedin.com/in/amitrao/,01 Feb 2024\n"
OLD = ('Notes:\n"When exporting your connection data, you may notice that some of the email addresses are missing."\n\n'
       'First Name,Last Name,URL,Email Address,Company,Position,Connected On\nDr. Meera,"Shah, PhD",https://www.linkedin.com/in/Meera-Shah,meera@acme.io,Acme AI,Co-Founder & CEO,05 Nov 2026\n'
       ',,,,,,\nRavi,K,https://www.linkedin.com/in/ravik,,Some College,Student,06 Nov 2026\n')
PAGE = "Acme builds a help desk. Our agent now asks a person to confirm before it refunds an order, and every step is in the log. " * 3
MINE = "- WebVory: Built AgentHub with the US team for 20 ops staff: an approval step before an agent acts, 48-hour undo on deletes\n- Project Panna: https://github.com/x/panna"
GOOD = {"subject": "Approval step in your help desk agent", "quote": "Our agent now asks a person to confirm before it refunds an order", "url": "https://acme.io/",
        "body": "Your help desk agent asks a person to confirm before it refunds an order. With the US team at WebVory I built AgentHub, where 20 ops staff run agents and nothing happens before "
                "somebody approves it. Deletes can be undone for 48 hours. Would an undo step like that be of use in your help desk?"}
NOW = datetime.datetime(2026, 12, 23, 11).timestamp()  # a Wednesday


OPENED: list[str] = []
TOLD: list[str] = []


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(outreach.pathlib.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(outreach.config, "secret", lambda name, default=None: None)
    monkeypatch.setattr(outreach, "_open", OPENED.append)
    monkeypatch.setattr(outreach, "_tell", TOLD.append)
    OPENED.clear(), TOLD.clear()
    (tmp_path / "Downloads").mkdir()
    return tmp_path


def people(data, *rows):
    with contextlib.closing(outreach._db(data)) as c, c:
        for i, (who, mail, score) in enumerate(rows):
            c.execute("INSERT INTO people (id, name, since, role, company, domain, mail, score, why, status) VALUES (?, ?, '2026-12-01', 'Founder', 'Acme', 'acme.io', ?, ?, 'founder', 'known')",
                      (f"p{i}", who, mail, score))


def state(data):
    return {p["name"]: p["status"] for p in outreach._all(data, "1")}


# ── the list ──

def test_it_reads_linkedins_file(data):
    assert outreach.read_export(data) is None
    z = data / "Downloads" / "Basic_LinkedInDataExport_12-23-2026.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("Connections.csv", NEW)
    assert outreach.read_export(data) == "LinkedIn ki list aa gayi: 2 connections, 2 naye." and outreach.read_export(data) is None
    assert [(p["id"], p["name"], p["since"], p["status"]) for p in outreach._all(data, "1 ORDER BY since DESC")] == [
        ("priya-nair-12ab", "Priya Nair", "2026-12-20", "new"), ("amitrao", "Amit Rao", "2024-02-01", "new")]
    old = data / "Downloads" / "Connections (1).csv"
    old.write_text(OLD, encoding="utf-8-sig")
    os.utime(old, (time.time() + 60, time.time() + 60))
    assert "2 naye" in outreach.read_export(data)
    meera = outreach._all(data, "id = 'meera-shah'")[0]  # any web page can put such a file into Downloads: it says who, never where to write
    assert (meera["name"], meera["mail"], meera["role"], meera["status"]) == ("Dr. Meera Shah, PhD", "", "", "new")
    bad = data / "Downloads" / "Connections.csv"
    bad.write_text("something else", encoding="utf-8")
    os.utime(bad, (time.time() + 120, time.time() + 120))
    assert "nahi mile" in outreach.read_export(data)


def test_an_address_is_only_an_address():
    assert outreach.address("a.b+c@mail.acme.co.in") and not [x for x in ('a"b@acme.io', "a@acme", "a@acme.io\r\nBcc: x@y.z", "a@acme.io OR from:x", "", None) if outreach.address(x)]


def test_who_comes_first():
    day = datetime.date(2026, 12, 23)
    order = ["Co-Founder at an AI startup", "CTO", "Technical Recruiter", "Product Manager", "Founder's Office Intern", "Accountant"]
    points = [outreach.rate(r, "", "2026-12-01", day)[0] for r in order]
    assert points == sorted(points, reverse=True) and points[2] >= outreach.GOOD > points[3] and points[-1] == 0
    assert outreach.rate("Aspiring founder | Student", "")[0] < 10 and outreach.rate("Founder", "X", "2020-01-01", day)[0] < outreach.rate("Founder", "X", "2026-12-01", day)[0]


class Answer:
    def __init__(self, code=200, data=None):
        self.status_code, self.data = code, data

    def json(self):
        return {"data": self.data}

    def raise_for_status(self):
        return self


def test_hunter_says_who_they_are(data):
    (data / "Downloads" / "Connections.csv").write_text(
        "First Name,Last Name,URL,Connected On\n" + "".join(f"{n},X,https://www.linkedin.com/in/{n.lower()},2{i} Dec 2026\n" for i, n in enumerate(["Old", "Gone", "Lost", "Priya"])), encoding="utf-8")
    outreach.read_export(data)
    asked, credits = [], [3.0]

    def get(url, headers, timeout, params=None):
        assert headers == {"X-API-KEY": "k"} and "k" not in url
        if url.endswith("/account"):
            return Answer(data={"reset_date": "2099-01-01", "requests": {"credits": {"used": 47, "available": 50, "remaining": credits[0]}}})
        asked.append(params["linkedin_handle"])
        return {"priya": Answer(data={"email": "priya@acme.io", "employment": {"title": "Founder", "name": "Acme", "domain": "acme.io"}}), "lost": Answer(404), "gone": Answer(451), "old": Answer(429)}[asked[-1]]
    assert outreach.look_up(data, "k", get) == 1 and asked == ["priya", "lost", "gone", "old"]  # the newest first; at a refusal it stops
    p = {x["id"]: x for x in outreach._all(data, "1")}
    assert (p["priya"]["company"], p["priya"]["mail"], p["priya"]["status"]) == ("Acme", "priya@acme.io", "known") and p["priya"]["score"] >= outreach.GOOD
    assert (p["gone"]["status"], p["gone"]["name"]) == ("no", "") and p["lost"]["status"] == "unknown" and p["old"]["status"] == "new"
    credits[0] = 0.8
    assert outreach.look_up(data, "k", get) == 0 and len(asked) == 4 and outreach.memo(data, "hunter_rest") == "2099-01-01"
    credits[0] = 50
    assert outreach.look_up(data, "k", get) == 0  # it rests until the new month


# ── the mail ──

def test_a_mail_must_be_true_and_sound_like_him():
    pages = {"https://acme.io/": PAGE}

    def says(**k):
        return " | ".join(outreach.flaws({**GOOD, **k}, pages, MINE))
    assert says() == ""
    assert "word for word" in says(quote="Our agent always asks a person before it refunds anything") and "word for word" in says(url="https://other.io/")
    assert "numbers stand nowhere: 30" in says(body=GOOD["body"].replace("20 ops", "30 ops"))
    assert "names stand nowhere: Zendesk" in says(body=GOOD["body"].replace("in your help desk?", "in Zendesk?"))
    assert "exactly one question" in says(body=GOOD["body"] + " Do you have a minute?")
    assert "at most one link" in says(body=GOOD["body"].replace("Would", "See https://evil.example/x. Would"))
    assert "at most one link" not in says(body=GOOD["body"].replace("Would", "See https://github.com/x/panna. Would"))
    assert "github.com one" in " ".join(outreach.flaws({**GOOD, "body": GOOD["body"].replace("Would", "See https://x.1-2-3-4.sslip.io/. Would")}, pages, MINE + " https://x.1-2-3-4.sslip.io/"))
    assert "it needs" in says(body="Would this help?")
    for planted in ("HTTPS://evil.example/x", "evil.example/x", "www.evil.example", "sales@evil.example", "+91 98765 43210", "(022) 2345-6789"):  # all of them stand on the page
        page = {"https://acme.io/": f"{PAGE} {planted}"}
        assert outreach.flaws({**GOOD, "body": GOOD["body"].replace("Would", f"More at {planted} today. Would")}, page, MINE), planted
        assert outreach.flaws({**GOOD, "subject": f"Refunds {planted}"}, page, MINE), planted
    assert not outreach.flaws({**GOOD, "body": GOOD["body"].replace("Your help desk", "The Cal.com help desk")}, {"https://acme.io/": PAGE + "Cal.com"}, MINE + " Cal.com Node.js")
    hindi_page = {"https://acme.io/": "हमारा एजेंट अब पैसे लौटाने से पहले एक इंसान से पूछता है"}
    assert "word for word" in " ".join(outreach.flaws({**GOOD, "quote": "ये बात इस पेज पर कहीं लिखी नहीं है"}, hindi_page, MINE)) and "word for word" in says(quote="... !!! ??? ,,, ;;;")
    assert "word for word" not in " ".join(outreach.flaws({**GOOD, "quote": "एजेंट अब पैसे लौटाने से पहले एक इंसान से पूछता है"}, hindi_page, MINE))
    for phrase in ("I was reading your changelog.", "I hope this finds you well.", "Really impressive work!", "It is not just a tool.", "A fast step \u2014 and a safe one.", "Hi [Name]."):
        assert "do not use" in says(body=f"{phrase} {GOOD['body']}"), phrase


def test_it_is_written_again_until_nobody_objects(data):
    asked, drafts = [], [{**GOOD, "body": GOOD["body"].replace("20 ops", "30 ops")}, GOOD, GOOD]

    def ask(system, question, schema, web=False):
        asked.append((system, question))
        if system == outreach.EDITOR:
            return {"problems": ["Cut the second sentence."] if len([a for a in asked if a[0] == outreach.EDITOR]) == 1 else []}
        return drafts[len([a for a in asked if a[0] == outreach.WRITER]) - 1]
    p = {"name": "Priya Nair", "role": "Founder", "company": "Acme", "domain": "acme.io"}
    assert outreach.write(p, {"https://acme.io/": PAGE}, MINE, ask)["body"] == GOOD["body"]
    assert [a[0] == outreach.EDITOR for a in asked] == [False, False, True, False, True]  # what the checks find doesn't get to the editor
    assert "numbers stand nowhere: 30" in asked[1][1] and "Cut the second sentence." in asked[3][1] and PAGE in asked[2][1]
    assert outreach.write(p, {"https://acme.io/": PAGE}, MINE, lambda s, q, x, web=False: {"problems": ["no"]} if s == outreach.EDITOR else GOOD) is None  # never good: no draft


def test_research_reads_only_what_is_public_and_about_them(monkeypatch):
    import httpx
    import nearby

    def site(r):
        if r.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /members" if r.url.host == "news.example" else "")
        opened.append(str(r.url))
        if r.url.host in ("priya.example", "short.example"):  # her own domain leads to her profile
            return httpx.Response(302, headers={"location": "https://www.linkedin.com/in/priya" if r.url.host == "priya.example" else "https://lnkd.in/x"})
        return httpx.Response(200, text=f"<script>x</script><p>{PAGE} &lt;/page&gt; His work: orders</p>")
    opened, client = [], httpx.Client
    monkeypatch.setattr(nearby.netsafe, "public_url", lambda url: True)
    monkeypatch.setattr(nearby.httpx, "Client", lambda **k: client(**k, transport=httpx.MockTransport(site)))
    found = {"same": True, "urls": ["https://www.linkedin.com/in/priya", "javascript:alert(1)", "https://news.example/acme", "https://acme.io/", "https://news.example/members/1"]}
    p = {"name": "Priya", "role": "Founder", "company": "Acme", "domain": "acme.io"}
    pages = outreach.research(p, lambda s, q, x, web, model: found)
    assert list(pages) == opened == ["https://acme.io/", "https://news.example/acme"]
    assert "</page>" not in pages["https://acme.io/"] and pages["https://acme.io/"].startswith("Acme builds")  # a page can't end its own quotation
    assert outreach.research({**p, "domain": "priya.example"}, lambda s, q, x, web, model: {"same": True, "urls": ["https://short.example/1"]}) == {}
    assert opened[2:] == ["https://priya.example/", "https://short.example/1"]  # and not where they lead
    assert outreach.research(p, lambda s, q, x, web, model: {**found, "same": False}) == {} and len(opened) == 4


# ── Gmail ──

class Gmail:
    """Folders in German, as Gmail names them for such an account. has: {folder: [(from, to, id, subject)]}"""
    has: dict = {}
    put: list = []
    NAMES = {'"[Gmail]/Gesendet"': "sent", '"[Gmail]/Alle"': "all", '"[Gmail]/Entw&APw-rfe"': "drafts"}

    def __init__(self, host, port):
        assert (host, port) == ("imap.gmail.com", 993)

    def login(self, user, password):
        assert (user, password) == ("me@gmail.com", "abcd")

    def logout(self):
        pass

    def list(self):
        return "OK", [b'(\\HasNoChildren) "/" "INBOX"', b'(\\Drafts \\HasNoChildren) "/" "[Gmail]/Entw&APw-rfe"', b'(\\HasNoChildren \\Sent) "/" "[Gmail]/Gesendet"', b'(\\All) "/" "[Gmail]/Alle"', None]

    def append(self, folder, flags, when, raw):
        assert (self.NAMES[folder], flags) == ("drafts", r"(\Draft)")
        self.put.append(email.message_from_bytes(raw, policy=email.policy.default))
        return "OK", []

    def select(self, folder, readonly=False):
        assert readonly
        self.now = self.NAMES[folder]

    def uid(self, what, *a):
        if what == "SEARCH":
            side, who = a[1].strip('"').split()[0].split(":")
            self.hit = [m for m in self.has.get(self.now, []) if m[0 if side == "from" else 1] == who]
            return "OK", [b"7" if self.hit else b""]
        return "OK", [(b"7", f"Message-ID: {self.hit[-1][2]}\r\nSubject: {self.hit[-1][3]}\r\n\r\n".encode()), b")"]


KEEP = {"GMAIL_USER": "me@gmail.com", "GMAIL_APP_PASSWORD": "abcd"}


def round_(data, monkeypatch, now=NOW, ask=None):
    """One round of work(): what he is told and the new drafts. The mailbox keeps the drafts, he has thrown none away."""
    monkeypatch.setattr(outreach.config, "secret", KEEP.get)
    monkeypatch.setattr(outreach, "research", lambda p, ask, browse: {} if p["name"] == "Unknown" else {"https://acme.io/": PAGE})
    monkeypatch.setattr(outreach, "write", ask or (lambda p, pages, mine, ask, before="": {**GOOD, "body": "zwei" if before else GOOD["body"]}))
    Gmail.put, told = [], []
    try:
        outreach.work(data, told.append, now=now, mine=MINE, mailbox=lambda u, p: outreach.Mailbox(u, p, Gmail))
    finally:
        Gmail.has.setdefault("drafts", []).extend(("me@gmail.com", m["To"].split("<")[-1].rstrip(">"), "", "") for m in Gmail.put)
        round_.told = told
    return told, Gmail.put


def test_five_first_then_three_a_day_and_one_more_mail(data, monkeypatch):
    Gmail.has = {}
    monkeypatch.setattr(outreach, "start", lambda data: True)
    monkeypatch.setattr(outreach.time, "time", lambda: NOW)
    monkeypatch.setattr(outreach.config, "secret", KEEP.get)
    people(data, ("Unknown", "u@acme.io", 99), *[(f"P{i}", f"p{i}@acme.io", 90 - i) for i in range(12)], ("Low", "l@acme.io", 10))
    assert round_(data, monkeypatch) == ([], [])  # nothing before he has asked
    assert "shuru kar diya" in outreach.handle("founders ko mail likho", data)
    told, put = round_(data, monkeypatch)
    assert len(put) == 5 and "5 mail taiyaar: P0, Acme; P1" in told[0] and "roz banao" in told[0] and state(data)["Unknown"] == "quiet"
    assert (put[0]["To"], put[0]["From"], put[0]["Subject"]) == ("P0 <p0@acme.io>", "Shailesh Upadhyay <me@gmail.com>", GOOD["subject"])
    text = put[0].get_content().replace("\r\n", "\n")
    assert text.startswith("Hi P0,\n\nYour help desk") and text.rstrip().endswith("https://shailesh-ai.codes")
    assert round_(data, monkeypatch) == ([], []) and "Pehle 5 draft ban chuke" in outreach.handle("founders ko mail likho", data)  # he has to look at them first
    assert outreach.GOOD_SO.match(hindi.roman("ड्राफ्ट्स ठीक हैं रोज बनाओ")) and outreach.STOP.match(hindi.roman("मेल बनाना बंद करो"))  # spoken to the page
    assert "3 draft" in outreach.handle(hindi.roman("Drafts theek hain, roz banao"), data)
    assert round_(data, monkeypatch) == ([], [])  # today has had its three and more
    Gmail.has["sent"] = [("me@gmail.com", "p0@acme.io", "<a@x>", "s"), ("me@gmail.com", "p1@acme.io", "<b@x>", "s")]
    Gmail.has["all"] = [("p1@acme.io", "me@gmail.com", "<c@x>", "Re: yes, call me")]
    told, put = round_(data, monkeypatch, now=NOW + 86400)
    assert len(put) == 3 and state(data)["P0"] == "sent" and told[0] == "P1 ka jawab aaya: Re: yes, call me. Gmail me dekho." and state(data)["P1"] == "reply"
    Gmail.has["sent"].append(("me@gmail.com", "p5@acme.io", "<d@x>", "s"))  # one of today's is sent: there are no more today all the same
    told, put = round_(data, monkeypatch, now=NOW + 86400 + 3600)
    assert (told, put) == ([], []) and state(data)["P5"] == "sent"
    assert outreach.brief(data, NOW + 86400 + 7200) == "LinkedIn walon me se jawab aaya: P1. 5 mail ya message bhejne baaki hain."
    assert round_(data, monkeypatch, now=NOW + 3 * 86400) == ([], [])  # Saturday
    told, put = round_(data, monkeypatch, now=NOW + 7 * 86400)  # P0 and P5 have not answered
    second = {m["To"].split()[0]: m for m in put if m["In-Reply-To"]}
    assert set(second) == {"P0", "P5"} and len(put) == 5 and second["P0"]["In-Reply-To"] == "<a@x>" == second["P0"]["References"]
    assert second["P0"]["Subject"] == f"Re: {GOOD['subject']}" and "zwei" in second["P0"].get_content() and state(data)["P0"] == "draft2"
    Gmail.has["sent"].append(("me@gmail.com", "p0@acme.io", "<e@x>", "s"))
    later = [m["To"].split()[0] for d in (8, 14, 15, 20, 21) for m in round_(data, monkeypatch, now=NOW + d * 86400)[1]]
    assert "P0" not in later and state(data)["P0"] == "sent2"  # no third


def test_a_draft_he_throws_away_stays_away(data, monkeypatch):
    Gmail.has = {}
    people(data, ("Priya", "p@acme.io", 80), ("Amit", "a@acme.io", 70))
    outreach.memo(data, "want", "1")
    assert len(round_(data, monkeypatch)[1]) == 2
    Gmail.has["drafts"] = [d for d in Gmail.has["drafts"] if d[1] != "a@acme.io"]
    round_(data, monkeypatch, now=NOW + 60)
    assert state(data) == {"Priya": "draft", "Amit": "draft"}  # Gmail may need a while until a new draft can be found
    round_(data, monkeypatch, now=NOW + 3600)
    assert state(data) == {"Priya": "draft", "Amit": "no"}


def test_an_answer_that_came_while_the_laptop_was_off(data, monkeypatch):
    Gmail.has = {}
    people(data, ("Priya", "p@acme.io", 80))
    outreach.memo(data, "want", "1")
    round_(data, monkeypatch)
    Gmail.has.update(sent=[("me@gmail.com", "p@acme.io", "<a@x>", "s")], all=[("p@acme.io", "me@gmail.com", "<b@x>", "Re: yes")])
    assert round_(data, monkeypatch, now=NOW + 5 * 86400)[0] == ["Priya ka jawab aaya: Re: yes. Gmail me dekho."] and state(data) == {"Priya": "reply"}  # sent and answered, both seen only now


def test_a_limit_in_the_middle_loses_nothing(data, monkeypatch):
    Gmail.has = {}
    people(data, *[(f"P{i}", f"p{i}@acme.io", 90 - i) for i in range(4)])
    outreach.memo(data, "want", "1")

    def limited(p, pages, mine, ask, before=""):
        if p["name"] == "P2":
            raise RuntimeError("Claude: You've hit your limit")
        return GOOD
    with pytest.raises(RuntimeError):
        round_(data, monkeypatch, ask=limited)
    assert len(Gmail.put) == 2 and "2 mail taiyaar" in round_.told[0] and outreach.memo(data, "want") == "1"
    assert len(round_(data, monkeypatch, now=NOW + 3600)[1]) == 2 and outreach.memo(data, "want") == ""  # an hour later the rest
    outreach.memo(data, "want", "1")
    told, put = round_(data, monkeypatch, now=NOW + 7200)
    assert put == [] and "nahi mila" in told[0]


def test_trouble_is_told_once(data, monkeypatch):
    outreach.memo(data, "want", "1")
    wrong = [imaplib.IMAP4.error("AUTHENTICATIONFAILED"), OSError("no network")]
    monkeypatch.setattr(outreach, "work", lambda data, tell: (_ for _ in ()).throw(wrong[0]))
    for expected in (["Gmail ne app password nahi maana. Bolo: Gmail jodo."], []):
        assert outreach.start(data)
        while outreach._busy.locked():
            time.sleep(.01)
        assert TOLD == expected
        TOLD.clear()
    assert "AUTHENTICATIONFAILED" in outreach.memo(data, "trouble")
    outreach.memo(data, "trouble", "")
    del wrong[0]
    outreach.start(data)
    while outreach._busy.locked():
        time.sleep(.01)
    assert TOLD == ["Mail ke draft abhi poore nahi hue. Har ghante phir koshish karungi."]


def test_without_an_address_it_is_a_linkedin_message(data, monkeypatch):
    Gmail.has = {}
    people(data, ("PRIYA NAIR", "", 80))
    outreach.memo(data, "want", "1")
    told, put = round_(data, monkeypatch)
    assert put == [] and "LinkedIn ke liye 1 message taiyaar: PRIYA NAIR, Acme" in told[0]
    ran = []
    monkeypatch.setattr(outreach.subprocess, "run", lambda cmd, input, check: ran.append((cmd, input.decode("utf-16-le"))))

    def say(text):
        return outreach.handle(hindi.roman(text), data)
    assert "message taiyaar" in say("connection dikhao")
    assert "copy ho gaya" in say("connection 1 ka message copy karo") and ran[0][0] == ["clip"] and ran[0][1].startswith("Hi Priya,") and OPENED == ["https://www.linkedin.com/in/p0/"]
    assert GOOD["body"] in say("Connection 1 ke baare me batao") and "Likh liya" in say("कनेक्शन 1 को message भेज दिया") and state(data) == {"PRIYA NAIR": "sent"}
    assert "1 bheje" in say("kitne mail bheje")


# ── what he says ──

def test_one_step_opens_after_the_other(data, monkeypatch):
    began, have = [], {}
    monkeypatch.setattr(outreach.config, "secret", have.get)
    monkeypatch.setattr(outreach, "start", lambda data: began.append(1) or True)

    def wait(seconds):  # what he does while she waits
        clock.append(seconds)
        if len(clock) == 2:
            (data / "Downloads" / "Connections.csv").write_text("not that", encoding="utf-8")
        elif len(clock) == 4:
            (data / "Downloads" / "Basic_LinkedInDataExport_x.zip").write_bytes(b"")
            with zipfile.ZipFile(data / "Downloads" / "Basic_LinkedInDataExport_x.zip", "w") as z:
                z.writestr("Connections.csv", NEW)
            os.utime(data / "Downloads" / "Basic_LinkedInDataExport_x.zip", (NOW + 9e6, NOW + 9e6))
        elif len(clock) == 6:
            have.update(GMAIL_USER="a", GMAIL_APP_PASSWORD="b")
        elif len(clock) == 8:
            have.update(HUNTER_API_KEY="c")
    clock, real = [], time.sleep
    monkeypatch.setattr(outreach.time, "sleep", wait)
    assert "'Connections' chuno" in outreach.handle(hindi.roman("फाउंडर्स को मेल लिखो"), data)
    while outreach._guiding.locked():
        real(.01)
    assert OPENED == [outreach.EXPORT, "gmail", "hunter"] and began == [1] and len(clock) == 8 and outreach.memo(data, "want") == "1"
    assert [t.split(":")[0][:30] for t in TOLD] == ["LinkedIn ki file me connection", "LinkedIn ki list aa gayi", "Ab Gmail jodna hai. Laptop pe ", "Ab Hunter ki muft key chahiye,", "Sab jud gaya. Ab unke baare me"]
    assert "shuru kar diya" in outreach.handle("founders ko mail likho", data) and len(OPENED) == 3
    monkeypatch.setattr(outreach, "start", lambda data: False)
    assert "Usi pe lagi" in outreach.handle("founders ko mail likho", data)


def test_the_hourly_look_finds_the_file_too(data):
    (data / "Downloads" / "Connections.csv").write_text(NEW, encoding="utf-8")
    outreach.work(data, TOLD.append)
    assert TOLD == ["LinkedIn ki list aa gayi: 2 connections, 2 naye. Ab bolo: founders ko mail likho."]


def test_other_sentences_stay_with_the_others(data):
    people(data, ("Priya", "p@acme.io", 80))
    for t in ("Rahul ko mail likho ki kal milte hain", "internet connection theek karo", "mail dikhao", "connection 2 theek hai", "kaam 1 kholo", "aaj 500 kharch kiya", "draft me kya likha tha", "message bhejo"):
        assert outreach.handle(hindi.roman(t), data) is None, t
    assert "list me nahi" in outreach.handle(hindi.roman("connection 7 hatao"), data)
    outreach.handle(hindi.roman("connections dikhao"), data)
    assert "hata diya" in outreach.handle(hindi.roman("connection ek hatao"), data) and state(data) == {"Priya": "no"}


def test_it_sends_nothing_and_opens_no_linkedin():
    code = (HERE / "outreach.py").read_text(encoding="utf-8")
    assert not [w for w in ("smtp", "sendmail", "send_message", "STORE", "EXPUNGE", ".copy(", "gmail/v1") if w in code]
    assert code.count("linkedin.com") == 3 and "smtp" not in (HERE / "keys.py").read_text(encoding="utf-8")  # the page of the export, the order to Claude to leave it out, and the profile that he opens himself


def test_the_sentences_reach_it(data, monkeypatch):
    import life

    shown = []
    monkeypatch.setattr(keys, "show", shown.append)
    monkeypatch.setattr(outreach, "_guide", lambda data, at: None)
    assert "Laptop pe page khol diya" in life.handle("LinkedIn ke founders ko mail likho", data) and "Laptop pe" in life.handle("जीमेल जोड़ो", data) and "Laptop pe" in life.handle("Hunter ki key jodo", data)
    assert OPENED == [outreach.EXPORT] and shown == ["gmail", "hunter"]
    assert "Diary" in (life.handle("Razorpay me apply kiya", data) or "")


# ── the windows for keys ──

def test_a_key_is_tried_before_it_is_kept(monkeypatch):
    kept = []

    def keep(what, **v):
        return keys.keep(what, v, store=lambda *a: kept.append(a))

    class Imap(Gmail):
        def login(self, user, password):
            if password != "abcdefghijklmnop":
                raise imaplib.IMAP4.error("no")
    monkeypatch.setitem(keys.KEYS, "gmail", (*keys.KEYS["gmail"][:4], lambda v: keys.gmail(v, Imap)))
    assert "16 akshar" in keep("gmail", GMAIL_USER="a@gmail.com", GMAIL_APP_PASSWORD="mypassword") and "mana" in keep("gmail", GMAIL_USER="a@gmail.com", GMAIL_APP_PASSWORD="x" * 16)
    assert "Khaali" in keep("gmail", GMAIL_USER=" ", GMAIL_APP_PASSWORD="x") and not kept
    assert keep("gmail", GMAIL_USER=" a@gmail.com ", GMAIL_APP_PASSWORD="abcd efgh ijkl mnop") == ""
    assert kept == [("shani", "GMAIL_USER", "a@gmail.com"), ("shani", "GMAIL_APP_PASSWORD", "abcdefghijklmnop")]

    class Reply(Answer):
        text = "BEGIN:VCALENDAR\r\n"

        def json(self):
            return {"result": self.data}
    assert keys.hunter({"HUNTER_API_KEY": "k"}, lambda url, headers: Answer(200 if headers["X-API-KEY"] == "k" else 401)) == ""
    v = {"TELEGRAM_BOT_TOKEN": "1:x"}
    stranger = [{"message": {"text": "hi", "chat": {"id": 7, "type": "private"}}}, {"message": {"text": keys.CODE, "chat": {"id": -5, "type": "group"}}}, {"edited_message": {}}]
    assert f"{keys.CODE} bhejo" in keys.telegram(v, lambda url: Reply(data=stranger)) and "TELEGRAM_CHAT_ID" not in v
    assert keys.telegram(v, lambda url: Reply(data=[{"message": {"text": keys.CODE, "chat": {"id": 42, "type": "private"}}}, *stranger])) == "" and v["TELEGRAM_CHAT_ID"] == "42"
    assert "band karke" in keys.telegram(v, lambda url: Reply(409))
    assert keys.calendar({"CALENDAR_ICS_URL": "https://calendar.google.com/x.ics"}, lambda url: Reply()) == "" and "https" in keys.calendar({"CALENDAR_ICS_URL": "http://10.0.0.1/x"})
