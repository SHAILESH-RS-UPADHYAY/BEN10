"""Businesses nearby with a broken website: which places count, and what is said about a home page. No network."""
import json
import pathlib
import sys
import threading
import time

import httpx
import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import hindi  # noqa: E402
import leads  # noqa: E402
import nearby  # noqa: E402

WORDS = "<p>" + "Eye care for the whole family, open every day. " * 12 + "</p>"
GOOD = f'<html><head><title>Clinic</title><meta name="viewport" content="width=device-width"></head><body>{WORDS}<a href="tel:+911">call</a> © 2019 - {time.localtime().tm_year}</body></html>'
PAGES = {
    "good.in": GOOD,
    "old.in": f"<html><title>Clinic</title><body>{WORDS} Copyright © 2012 Clinic</body></html>",
    "spam.in": GOOD + "<a href='x'>slot gacor</a>",
    "sale.in": "<title>x</title><p>This domain is for sale</p>",
    "stub.in": "<script>location='/home'</script>",
    "no-robots.in": f"<title>x</title>{WORDS}",
}


def _site(request):
    host = request.url.host
    if host == "expired.in" and request.url.scheme == "https":
        raise httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1032)")
    if host == "chain-missing.in" and request.url.scheme == "https":
        raise httpx.ConnectError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate")
    if request.url.path == "/robots.txt":
        return httpx.Response(200, text="User-agent: *\nDisallow: /") if host == "no-robots.in" else httpx.Response(404)
    if host in ("broken.in", "shut.in"):
        return httpx.Response(500 if host == "broken.in" else 403)
    return httpx.Response(200, text=PAGES.get(host, GOOD))


def _dns(host, port):
    if host.endswith("gone.in"):
        raise OSError("no such host")
    return ["an address"]


def test_what_is_wrong_with_a_home_page():
    with httpx.Client(transport=httpx.MockTransport(_site)) as web:
        said = {h: nearby.look(h, web, _dns) for h in ("good.in", "old.in", "spam.in", "sale.in", "stub.in", "no-robots.in", "expired.in", "chain-missing.in", "broken.in", "shut.in", "gone.in")}
    assert said["good.in"] == []  # a range of years that ends now is not old
    assert [points for points, _ in said["old.in"]] == [30, 10, 8] and "2012" in said["old.in"][1][1]
    assert "satta" in said["spam.in"][0][1] and "bikne" in said["sale.in"][0][1]
    assert [w for _, w in said["expired.in"]] == ["Chrome 'not secure' dikhata hai, certificate expire ho gaya hai"]
    assert "error 500" in said["broken.in"][0][1] and "domain band" in said["gone.in"][0][1]
    # shut to programs, robots.txt says no, drawn by a script, a certificate Chrome can mend: nothing is claimed
    assert [said[h] for h in ("shut.in", "no-robots.in", "stub.in", "chain-missing.in")] == [None] * 4


def test_only_private_businesses_with_their_own_site(tmp_path):
    def place(name, site, **tags):
        return {"tags": {"name": name, "website": site, **tags}}

    (tmp_path / "nearby.json").write_text(json.dumps([
        place("Eye Clinic", "http://www.eye.in/", healthcare="clinic", phone="1", email="a@eye.in"), place("Govt School", "http://gs.in", amenity="school"),
        place("X School", "https://x.gov.in", amenity="school"), place("Cafe", "https://www.facebook.com/cafe", amenity="cafe"), place("Bank", "https://b.in", amenity="bank"),
        place("Pizza", "https://pizza.com", amenity="restaurant", brand="Pizza"), *[place(f"Gym {i}", "https://gym.com/x", leisure="fitness_centre") for i in range(3)]]), encoding="utf-8")
    assert nearby.places(None, tmp_path / "nearby.json") == [{"host": "eye.in", "name": "Eye Clinic", "kind": "clinic", "points": 30, "contact": "1, a@eye.in"}]


def _near(monkeypatch, looks):
    monkeypatch.setattr(nearby, "places", lambda web, file: [{"host": h, "name": h.title(), "kind": "clinic", "points": 30, "contact": ""} for h in looks])
    monkeypatch.setattr(nearby, "look", lambda host, web: looks[host].pop(0) if len(looks[host]) > 1 else looks[host][0])


def test_a_site_that_was_down_for_a_minute_is_left_out(tmp_path, monkeypatch):
    down, small = [(45, "site khulti hi nahi")], [(30, "phone ke liye bani hi nahi")]
    _near(monkeypatch, {"a.in": [down], "b.in": [down, []], "c.in": [small], "d.in": [[(8, "title nahi")]], "e.in": [None]})
    assert [(r["title"], r["score"]) for r in nearby.read(tmp_path)] == [("A.In", 95), ("C.In", 80)]
    _near(monkeypatch, {"a.in": [down], "b.in": [down], "c.in": [[]]})
    with pytest.raises(OSError, match="our own network"):
        nearby.read(tmp_path)


def test_a_site_may_not_send_her_into_the_home_network(monkeypatch):
    monkeypatch.setattr(nearby.netsafe, "public_url", lambda url: "192.168" not in url)
    client = httpx.Client
    monkeypatch.setattr(nearby.httpx, "Client", lambda **k: client(**k, transport=httpx.MockTransport(
        lambda r: httpx.Response(302, headers={"location": "http://192.168.1.1/reboot"}) if r.url.host == "bad.in" else pytest.fail(f"asked {r.url}"))))
    monkeypatch.setattr(nearby, "places", lambda web, file: [{"host": "bad.in", "name": "Bad", "kind": "clinic", "points": 30, "contact": ""}])
    look = nearby.look
    monkeypatch.setattr(nearby, "look", lambda host, web: look(host, web, _dns))
    assert nearby.read(pathlib.Path(".")) == []


def test_in_the_same_list_as_the_posts(tmp_path, monkeypatch):
    def ask(s):
        return leads.handle(hindi.roman(s), tmp_path)

    go = threading.Event()
    monkeypatch.setattr(nearby, "read", lambda data: go.wait(9) and [leads._post("nba.in", "A Clinic", "http://a.in/", time.time(), "x", ["clinic"]) | {"score": 95, "why": "site khulti hi nahi"}])
    assert ask("aas paas ke client").startswith("Dekh rahi hoon")
    go.set()
    with leads._near:  # let go when the look is over
        pass
    assert ask("aas paas ke client dhoondho") == "Inki website me dikkat hai: 1) A Clinic, clinic: site khulti hi nahi. Bolo 'kaam 1 ka proposal likho' ya 'kaam 1 ka demo banao'."
    assert ask("आस पास के क्लाइंट ढूंढो") and ask("local business dikhao") and ask("aas paas ka mausam") is None
    monkeypatch.setattr(leads, "refresh", lambda *a, **k: [])
    assert not leads.look_near(tmp_path) and ask("koi naya kaam mila").startswith("Abhi koi kaam")  # not mixed with the posts, once a week
    assert "A Clinic" in leads.news(tmp_path, near=True) and leads.news(tmp_path, near=True) is None and leads.news(tmp_path) is None
    ask("aas paas ke client")
    assert "yaad dilaungi" in ask("kaam 1 bhej diya") and ask("maine kitne proposal bheje") == "30 din me 1 client ko likha: Aas paas pe 1, 0 jawab. Jawab baaki: 1) A Clinic."
    assert "jawab aa gaya" in ask("kaam 1 ka jawab aaya")
