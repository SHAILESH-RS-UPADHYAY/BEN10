"""His own sites: which ones she watches, when one counts as down, the certificate, and his sentences. No network."""
import datetime
import pathlib
import sys

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import about  # noqa: E402
import chores  # noqa: E402
import hindi  # noqa: E402
import life  # noqa: E402
import nearby  # noqa: E402
import sites  # noqa: E402

NOW = datetime.datetime(2026, 12, 23, 10, 0)
A, B, IP = "https://a.example", "https://b.example/shop", "https://93.184.216.34"
REPOS = [{"fork": False, "archived": False, "homepage": "https://a.example/"}, {"fork": False, "archived": False, "homepage": "b.example/shop"},
         {"fork": True, "archived": False, "homepage": "https://somebody-else.example"}, {"fork": False, "archived": True, "homepage": "https://old.example"},
         {"fork": False, "archived": False, "homepage": ""}, {"fork": False, "archived": False, "homepage": None},
         {"fork": False, "archived": False, "homepage": "javascript:alert(1)"}, {"fork": False, "archived": False, "homepage": "https://me:secret@c.example"}]
UP = lambda urls: dict.fromkeys(urls, "")  # noqa: E731
NO_CERTS = lambda urls: {}  # noqa: E731
CLIENT, LOOK = httpx.Client, sites.look


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(about, "_repos", lambda: REPOS)
    assert sites.listed(tmp_path, NOW) == [A, B]  # his own, with an address, not put away, and nothing that is no web address
    assert [sites.clean(t) for t in (" https://A.example/ ", "a.example:8443/x", "a.example:http", "localhost", "a b.example", "")] == \
        ["https://A.example", "https://a.example:8443/x", "", "", "", ""]
    return tmp_path


def test_the_list_is_read_once_a_day_and_kept_when_github_is_away(data, monkeypatch):
    monkeypatch.setattr(about, "_repos", lambda: pytest.fail("asked again the same day"))
    assert sites.listed(data, NOW.replace(hour=23)) == [A, B]
    monkeypatch.setattr(about, "_repos", lambda: (_ for _ in ()).throw(OSError("no network")))
    assert sites.listed(data, NOW + datetime.timedelta(days=1)) == [A, B]
    assert sites.listed(data / "empty", NOW) == [] and sites.report(data / "empty", NOW) == sites.NONE


def test_what_counts_as_down():
    codes = {"ok.example": 200, "wall.example": 403, "busy.example": 429, "paused.example": 402, "broken.example": 502, "odd.example": 599}

    def site(r):
        if r.url.host == "slow.example":
            raise httpx.ReadTimeout("slow")
        if r.url.host == "old.example":
            raise httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired")
        if r.url.host in ("gone.example", "shut.example"):
            raise httpx.ConnectError("no")
        if r.url.host == "odd-name.example":
            raise httpx.InvalidURL("no")
        if r.url.host == "moved.example":
            return httpx.Response(301, headers={"location": "https://ok.example/home"})
        return httpx.Response(codes[r.url.host], text="x" * 100)

    def dns(host, port):
        if host == "gone.example":
            raise OSError("no such name")

    want = {"ok": "", "moved": "", "wall": "", "busy": "", "paused": "error 402 Payment Required", "broken": "error 502 Bad Gateway", "odd": "error 599",
            "slow": sites.WHY["slow"], "old": sites.WHY["cert"], "gone": sites.WHY["dns"], "shut": sites.WHY["shut"], "odd-name": sites.WHY["shut"]}
    with httpx.Client(transport=httpx.MockTransport(site), follow_redirects=True) as web:
        assert {k: sites.look(f"https://{k}.example", web, dns) for k in want} == want


def _web(monkeypatch, site):
    monkeypatch.setattr(nearby.httpx, "Client", lambda **k: CLIENT(**k, transport=httpx.MockTransport(site)))
    monkeypatch.setattr(nearby.netsafe, "public_url", lambda url: "192.168" not in url)
    monkeypatch.setattr(sites, "look", lambda url, web, look=LOOK: look(url, web, lambda host, port: None))  # no name is asked of a real DNS


def test_when_nothing_outside_answers_it_is_her_own_network(data, monkeypatch):
    asked = []

    def site(r):
        asked.append(r.url.host)
        if r.url.host == "www.gstatic.com" and online:
            return httpx.Response(204)
        raise httpx.ConnectError("no")

    _web(monkeypatch, site)
    online = False
    assert sites.see([A, B]) is None and sorted(asked) == ["a.example", "b.example", "www.gstatic.com"]
    state = {"fails": {B: 1}}
    assert sites.watch(data, state, NOW) == ("Laptop ka net nahi chal raha, sites nahi dekh payi", False) and state == {"fails": {B: 1}}
    assert sites.report(data, NOW, certs=NO_CERTS) == "Abhi laptop ka net nahi chal raha, isliye dekh nahi payi."
    online = True
    assert set(sites.see([A, B])) == {A, B} and all(sites.see([A, B]).values())  # the laptop is online: they are really down
    del asked[:]
    _web(monkeypatch, lambda r: httpx.Response(200) if r.url.host != "www.gstatic.com" else pytest.fail("asked outside though a site answered"))
    assert sites.see([A, B]) == {A: "", B: ""}


def test_down_is_said_after_two_looks_in_a_row_and_back_once(data):
    bad = "error 502 Bad Gateway"
    looks = iter([{A: "", B: bad}, {A: "", B: bad}, {A: "", B: bad}, {A: "", B: ""}, {A: sites.WHY["slow"], B: ""}, {A: "", B: ""}, {A: bad, B: bad}, {A: bad, B: bad}])
    state = {"certs": f"{NOW:%Y-%m-%d}"}
    go = lambda: sites.watch(data, state, NOW, see=lambda urls: next(looks), certs=NO_CERTS, domains=pytest.fail)  # noqa: E731
    assert go() == (f"2 sites me se 1 chal rahi hain. Nahi khuli, {bad}: b.example/shop", False)  # one look is no alarm
    assert go() == (f"Tumhari site nahi khul rahi, {bad}: b.example/shop.", True)
    assert go()[1] is False  # said once
    assert go() == ("Wapas chal rahi hai: b.example/shop.", True)
    assert go()[1] is False and go() == ("2 sites me se 2 chal rahi hain", False)  # one slow minute was never said, so neither is its end
    assert go()[1] is False and go() == (f"Tumhari 2 sites nahi khul rahi, {bad}: a.example, b.example/shop.", True)  # one trouble, one line
    assert sites.watch(data, state, NOW, see=lambda urls: {A: ""}, certs=NO_CERTS, domains=pytest.fail) and state["fails"] == {}  # what he took out is forgotten


def test_a_certificate_that_runs_out_soon_is_said_once_a_day(data):
    assert sites.short(13.9, 90) and not sites.short(14.1, 90)
    assert sites.short(8.9, 45) and not sites.short(10, 45)  # the 45 day ones are renewed with 15 days left
    assert sites.short(1, 6.7) and not sites.short(2, 6.7)  # a six day one is always under 14
    days, state = {"a.example": (9.4, 90.0), "b.example": (40.0, 90.0)}, {}
    go = lambda now, see=UP: sites.watch(data, state, now, see, lambda urls: {h: d for h, d in days.items() if any(h in u for u in urls)}, lambda urls: {})  # noqa: E731
    assert go(NOW) == ("a.example ka certificate 9 din me khatam hoga.", True)
    assert go(NOW + datetime.timedelta(minutes=15)) == ("2 sites me se 2 chal rahi hain", False)
    days["a.example"] = (.4, 90.0)
    assert go(NOW + datetime.timedelta(days=1)) == ("a.example ka certificate aaj khatam hoga.", True)
    assert go(NOW + datetime.timedelta(days=2), lambda urls: {A: "error 500 Internal Server Error", B: ""})[1] is False  # a site that is down has that said, not its certificate


def test_certificates_are_read_once_for_each_https_host_and_never_inside_the_home_network():
    seen = []

    def cert(host):
        seen.append(host)
        if host == "b.example":
            raise OSError("no handshake")
        return 30.0, 90.0

    assert sites.certs([A, B, "https://a.example/blog", "http://plain.example"], cert) == {"a.example": (30.0, 90.0)} and sorted(seen) == ["a.example", "b.example"]
    for home in ("192.168.1.1", "127.0.0.1", "10.0.0.7"):
        with pytest.raises(OSError, match="not a place for her"):
            sites.cert(home)


def test_a_paid_name_is_said_before_it_ends(data):
    says = {"https://rdap.example/v1/domain/a.example": httpx.Response(200, json={"events": [
        {"eventAction": "registration", "eventDate": "2026-01-10T00:00:00Z"}, {"eventAction": "expiration", "eventDate": "2027-01-10T10:10:37.688Z"}]}),
        "https://rdap.example/v1/domain/b.example": httpx.Response(404), "https://rdap.example/v1/domain/c.example": httpx.Response(200, json={"events": [{"eventAction": "expiration", "eventDate": "soon"}]}),
        sites.RDAP: httpx.Response(200, json={"services": [[["example", "test"], ["https://rdap.example/v1/"]], [["org"], ["https://rdap.org.example/"]]]})}
    web = CLIENT(transport=httpx.MockTransport(lambda r: says.get(str(r.url)) or pytest.fail(f"asked {r.url}")))  # only names that are his to pay for
    assert sites.domains([A, B, "https://www.a.example/x", "https://c.example", "https://shop.b.example", "https://his.noregistry", "https://93.184.216.34"], web) == {"a.example": "2027-01-10"}
    ends, told, day = {"a.example": "2027-01-10"}, {}, datetime.date.fromisoformat
    line = lambda words: [f"a.example ka domain {words}, renew dekh lo"]  # noqa: E731
    assert sites.paying(ends, day("2026-12-01"), told) == [] and told == {}
    assert sites.paying(ends, day("2026-12-16"), told) == line("25 din me khatam hoga")  # the laptop was off on the thirtieth day before
    assert sites.paying(ends, day("2026-12-17"), told) == []
    assert sites.paying(ends, day("2027-01-03"), told) == line("7 din me khatam hoga") and sites.paying(ends, day("2027-01-04"), told) == []
    assert sites.paying(ends, day("2027-01-09"), told) == line("1 din me khatam hoga")
    assert sites.paying(ends, day("2027-01-10"), told) == line("aaj khatam hota hai") and sites.paying(ends, day("2027-01-12"), told) == line("khatam ho chuka hai")
    assert sites.paying({"a.example": "2028-01-10"}, day("2027-01-13"), told) == [] and told == {}  # he renewed it
    state = {}
    assert sites.watch(data, state, NOW, UP, NO_CERTS, lambda urls: ends) == ("a.example ka domain 18 din me khatam hoga, renew dekh lo.", True)
    assert sites.watch(data, state, NOW + datetime.timedelta(days=1), UP, NO_CERTS, lambda urls: ends)[1] is False
    assert sites.report(data, NOW, UP, NO_CERTS) == "Saari 2 sites chal rahi hain. Domain me sabse pehle a.example khatam hoga, 10 Jan 2027 ko."
    assert sites.watch(data, state, NOW + datetime.timedelta(days=2), UP, NO_CERTS, lambda urls: (_ for _ in ()).throw(OSError("IANA is away"))) == ("2 sites me se 2 chal rahi hain", False)


def test_the_answer_when_he_asks(data):
    days = lambda urls: {"a.example": (30.2, 90.0), "b.example": (61.0, 90.0)}  # noqa: E731
    assert sites.report(data, NOW, UP, days) == "Saari 2 sites chal rahi hain. Certificate sab theek hain, sabse pehle a.example ka khatam hoga, 30 din me."
    assert sites.report(data, NOW, lambda urls: {A: "error 402 Payment Required", B: ""}, days) == \
        "2 sites me se 1 chal rahi hain. Nahi khuli, error 402 Payment Required: a.example. Certificate sab theek hain, sabse pehle b.example ka khatam hoga, 61 din me."
    assert sites.report(data, NOW, UP, lambda urls: {"a.example": (30.2, 90.0), "b.example": (3.0, 90.0)}) == "Saari 2 sites chal rahi hain. b.example ka certificate 3 din me khatam hoga."
    assert sites.report(data, NOW, UP, NO_CERTS) == "Saari 2 sites chal rahi hain."


def test_his_sentences(data, monkeypatch):
    monkeypatch.setattr(sites, "report", lambda data: "haal")
    for said in ("sites ka haal", "Meri sites chal rahi hain?", "meri websites ka haal batao", "मेरी साइट्स का हाल बताओ", "साइट चल रही है क्या", "sites check karo", "kya meri site chal rahi hai"):
        assert life.handle(said, data) == "haal", said
    for said in ("site kholo", "meri site banao", "sites ki list banao", "bachche pe nazar rakho", "radar ka haal batao"):
        assert sites.handle(hindi.roman(said), data) is None, said
    assert life.handle("93.184.216.34 पर नज़र रखो", data) == "Theek hai, 93.184.216.34 pe nazar rakhungi." and sites.listed(data) == [A, B, IP]
    assert life.handle("example ki nigrani band karo", data) == "Is naam ki 2 sites hain: a.example, b.example/shop. Poora naam bolo."
    assert life.handle("kuchaur ki nigrani band karo", data) == "Is naam ki koi site meri list me nahi hai."
    assert life.handle("b.example ki nigrani band karo", data) == "Theek hai, b.example/shop ko ab nahi dekhungi." and sites.listed(data) == [A, IP]
    assert life.handle("https://93.184.216.34/ pe nazar mat rakho", data) == "Theek hai, 93.184.216.34 ko ab nahi dekhungi." and sites.listed(data) == [A]
    assert life.handle("93.184.216.34 ki nigrani karo", data) and sites.listed(data) == [A, IP]  # what he took out comes back when he says so
    assert sites.listed(data, NOW + datetime.timedelta(days=1)) == [A, IP]  # and a new day's list from GitHub leaves his own choices alone


def test_the_chore_looks_every_quarter_of_an_hour_and_shows_a_sign(data, monkeypatch):
    assert ("sites", "every 15m", "builtin", "sites", "alert") in chores.DEFAULTS
    monkeypatch.setattr(sites, "watch", lambda data, state, now: (state.setdefault("n", 0) or "pehli baar", True))
    assert chores.BUILTINS["sites"](chores.Ctx(data, data, {}, NOW)) == ("pehli baar", True)
