"""Interview mail check (real vs fake), the mail chore, and the personal vault."""
import datetime as dt
import email
import email.policy
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import mailcheck  # noqa: E402
import speak  # noqa: E402
import vault  # noqa: E402
from guard import rules  # noqa: E402

APPLIED = ["Acme Technologies", "Zeta Labs Pvt Ltd"]


def mail(frm, subject, body, auth="spf=pass smtp.mailfrom=acme.com; dkim=pass header.i=@acme.com; dmarc=pass header.from=acme.com",
         reply_to=None):
    raw = f"From: {frm}\nTo: me@example.com\nSubject: {subject}\nMessage-ID: <{abs(hash(subject + frm))}@x>\n"
    if auth:
        raw += f"Authentication-Results: mx.google.com; {auth}\n"
    if reply_to:
        raw += f"Reply-To: {reply_to}\n"
    raw += "Content-Type: text/plain; charset=utf-8\n\n" + body
    return email.message_from_string(raw, policy=email.policy.default)


def test_real_interview_from_company_domain():
    c = mailcheck.check(mail("Priya <priya@careers.acme.com>", "Interview schedule for AI Engineer",
                             "Hi, we'd like to schedule your technical round on Monday."), APPLIED)
    assert c.verdict == "pakka" and c.company == "Acme Technologies" and c.is_job


def test_real_from_hiring_system():
    c = mailcheck.check(mail("Zeta Labs <no-reply@greenhouse.io>", "Next round: Zeta Labs", "Zeta Labs invites you to the next round.",
                             auth="spf=pass; dkim=pass header.i=@greenhouse.io; dmarc=pass header.from=greenhouse.io"), APPLIED)
    assert c.verdict == "pakka" and c.company == "Zeta Labs Pvt Ltd"


def test_fake_free_mail_asking_money():
    c = mailcheck.check(mail("Acme HR <acme.hr.desk@gmail.com>", "Offer letter - Acme",
                             "Congratulations, you are selected. Pay a refundable security deposit of Rs 2500 and message HR on WhatsApp.",
                             auth="spf=pass; dkim=pass header.i=@gmail.com; dmarc=pass header.from=gmail.com"), APPLIED)
    assert c.verdict == "fake lagta hai"
    assert any("paise" in r for r in c.reasons) and any("free mailbox" in r for r in c.reasons)


def test_failed_authentication_is_fake():
    c = mailcheck.check(mail("HR <hr@acme.com>", "Interview invite", "Please join the interview.",
                             auth="spf=fail; dkim=fail header.i=@acme.com; dmarc=fail header.from=acme.com"), APPLIED)
    assert c.verdict == "fake lagta hai"


def test_unknown_company_is_doubtful():
    c = mailcheck.check(mail("Talent <talent@omega.io>", "Interview opportunity", "Are you open to an interview?",
                             auth="spf=pass; dkim=pass header.i=@omega.io; dmarc=pass header.from=omega.io"), APPLIED)
    assert c.verdict == "shak hai" and any("nahi mili" in r for r in c.reasons)


def test_reply_to_elsewhere_is_not_pakka():
    c = mailcheck.check(mail("Priya <priya@acme.com>", "Interview for AI Engineer", "Reply to confirm.",
                             reply_to="acme.jobs@outlook.com"), APPLIED)
    assert c.verdict == "shak hai" and any("Reply-To" in r for r in c.reasons)


def test_helpers():
    assert mailcheck.base_domain("a@mail.hr.acme.co.in") == "acme.co.in" and mailcheck.base_domain("x@acme.com") == "acme.com"
    assert not mailcheck.check(mail("a@b.com", "Lunch?", "see you"), APPLIED).is_job
    line = mailcheck.say_line(mailcheck.check(mail("Priya <priya@acme.com>", "Interview for AI Engineer", "hi"), APPLIED))
    assert line.startswith("Naya interview mail, Acme Technologies") and "pakka" in line


class FakeIMAP:
    def __init__(self, *a):
        self.calls = []

    def login(self, u, p):
        self.calls.append("login")

    def select(self, box, readonly=False):
        assert readonly is True  # never marks anything read
        return "OK", [b"3"]

    def uid(self, cmd, *args):
        if cmd == "SEARCH":
            return "OK", [b"5 7"]
        if "RFC822.SIZE" in args[-1]:
            return "OK", [b"1 (UID 5 RFC822.SIZE 400)"]
        raw = mail("Priya <priya@acme.com>", f"Interview {args[0]}", "hi").as_bytes()
        return "OK", [(b"1 (UID x BODY[] {400}", raw), b")"]

    def logout(self):
        pass


def test_fetch_is_read_only_and_skips_seen():
    got = mailcheck.fetch("u", "p", since_uid=5, imap_cls=FakeIMAP)
    assert [u for u, _ in got] == [7] and got[0][1]["Subject"] == "Interview 7"


def test_mail_chore(tmp_path, monkeypatch):
    monkeypatch.setattr(chores, "_applied", lambda ctx: APPLIED)
    monkeypatch.setattr(sys.modules["config"], "secret", lambda name, default=None: "x")
    said = []
    first = [(1, mail("Priya <priya@acme.com>", "Interview for AI Engineer", "hi"))]
    ctx = chores.Ctx(tmp_path, tmp_path, {}, dt.datetime(2026, 12, 18, 10, 0))
    text, alert = chores.check_mail(ctx, fetch=lambda u, p, since: first, speak=said.append)
    assert "juda gaya" in text and not alert and said == []  # first run learns, doesn't announce
    new = [(2, mail("Scam <acme.hr@gmail.com>", "Offer letter", "selected without interview, pay registration fee Rs 999",
                    auth="spf=pass; dkim=pass header.i=@gmail.com; dmarc=pass header.from=gmail.com"))]
    text, alert = chores.check_mail(ctx, fetch=lambda u, p, since: new if since == 1 else [], speak=said.append)
    assert alert and "fake lagta hai" in text and said and "mat kholna" in said[0]
    assert [r["verdict"] for r in mailcheck.recent(tmp_path / "mail.db")] in (["fake lagta hai", "pakka"], ["pakka", "fake lagta hai"])
    ctx.now = dt.datetime(2026, 12, 18, 23, 30)  # quiet hours: still checked, not spoken
    said.clear()
    late = [(3, mail("Priya <priya@acme.com>", "Interview round 2", "hi"))]
    chores.check_mail(ctx, fetch=lambda u, p, since: late if since == 2 else [], speak=said.append)
    assert said == []


def test_speak_passes_text_by_env():
    seen = {}
    ok = speak.say("hello; Remove-Item C:\\ -Recurse", run=lambda cmd, **kw: seen.update(cmd=cmd, env=kw["env"]))
    if sys.platform == "win32":
        assert ok and "Remove-Item" not in " ".join(seen["cmd"]) and seen["env"]["SHANI_SAY"].startswith("hello")
    else:
        assert ok is False


def test_vault(tmp_path):
    db = tmp_path / "vault.db"
    a = vault.remember("Mera notice period immediate hai", "work", path=db)
    assert vault.remember("mera notice period immediate hai", path=db) == a  # no duplicates
    vault.remember("Maa ka birthday 3 March", "person", path=db)
    hits = vault.search("notice", path=db)
    assert [h["id"] for h in hits] == [a] and hits[0]["kind"] == "work"
    assert len(vault.search("", path=db)) == 2
    assert vault.forget(a, path=db) and vault.search("notice", path=db) == []
    for bad in ("", "x" * 1001):
        try:
            vault.remember(bad, path=db)
            raise AssertionError(bad)
        except ValueError:
            pass


def test_guard_on_mail_and_vault():
    assert rules.classify("mcp__vault__vault_search", {}).level == rules.GREEN
    assert rules.classify("mcp__vault__vault_remember", {}).level == rules.YELLOW
    assert rules.classify("mcp__vault__vault_remember", {}, tainted=True).level == rules.RED
    assert rules.classify("mcp__chores__mail_recent", {}).level == rules.GREEN
    assert rules.reads_outside("mcp__chores__mail_recent")  # mail text can carry instructions
