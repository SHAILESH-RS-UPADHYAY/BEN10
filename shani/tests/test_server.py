"""The server itself, with its own data folder and a fake brain: what is done at once, what a locked laptop does, who may ask."""
import datetime
import json
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import config  # noqa: E402
import runtime  # noqa: E402
import system  # noqa: E402


class FakeBrain:
    busy = False

    def __init__(self, *a, **k):
        self.asked, self.warmed = [], 0

    def ask_text(self, text):
        self.asked.append(text)
        return "dimaag ne kaha", None

    def warm(self):
        self.warmed += 1

    def stop(self):
        pass

    close = stop


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    with pytest.MonkeyPatch.context() as m:
        for name, value in {"SHANI_CHORES": "0", "SHANI_LISTEN": "0", "SHANI_APPROVAL_WAIT": "1", "SHANI_WORKDIR": "x"}.items():
            m.setenv(name, value)
        m.setattr(config, "DATA", tmp_path_factory.mktemp("data"))
        m.setattr(config, "secret", lambda name, default=None: "t" if name == "SHANI_TOKEN" else default)
        m.setattr(system, "installed", lambda cache: {})
        m.setattr("brain.Brain", FakeBrain)
        m.delitem(sys.modules, "server", raising=False)
        import server

        assert server.DATA == config.DATA and runtime  # nothing here touches the real one
        m.setattr(system, "run", lambda a, workdir="": f"[{a.kind}]")
        m.setattr(server.brief, "today", lambda *a: "[brief]")
        m.setattr(server.links, "chart", lambda *a: [{"regularMarketPrice": 1.0}])  # no network
        m.setattr(server.voice, "locked", lambda: False)  # the laptop that runs the tests may be locked
        yield server
    sys.modules.pop("server", None)


def _client(server, host="127.0.0.1"):
    from fastapi.testclient import TestClient

    return TestClient(server.app, client=(host, 5000), headers={"X-Token": "t"})


def _ask(server, text, host="127.0.0.1", **k):
    server.netsafe._buckets.clear()  # 20 a minute is not what these tests are about
    return _client(server, host).post("/ask", json={"text": text, **k}).json()["reply"]


def test_a_suggestion_goes_to_the_brain_as_it_is(server):
    """A task called "LinkedIn feed" is moved, it does not start the agent of that name."""
    do = "Shiori me task 'LinkedIn feed' ko aaj ke stack me daal do."
    (server.DATA / "proposals.json").write_text(json.dumps({"for": datetime.date.today().isoformat(), "items": [{"n": 1, "text": "x", "action": do}]}), encoding="utf-8")
    assert _ask(server, "sujhaav 1 karo") == "dimaag ne kaha" and server.BRAINS["full"].asked[-1] == do
    assert _ask(server, "LinkedIn feed scroll karo") == "dimaag ne kaha" and server.BRAINS["full"].asked[-1].startswith("Agent: linkedin_feed")
    assert "sirf laptop" in _client(server, "192.168.1.9").post("/ask", json={"text": "LinkedIn feed scroll karo"}).json()["detail"]


def test_a_locked_laptop_does_only_harmless_things(server):
    said = {"volume kam karo": "[volume]", "gaana roko": "[media]", "kitne baje hain": "[tell]", "chrome kholo": None, "screenshot lo": None,
            "mail padho": None, "koi naya kaam mila": None, "kaam 1 bhej diya": None, "brief sunao": None, "sunna band karo": None, "sujhaav 1 karo": None, "offline: kya haal hai": None,
            # a harmless part doesn't carry the rest in with it
            "brief sunao volume full": "[volume]", "aaj ka brief sunao awaaz badhao": "[volume]"}
    full = server.BRAINS["full"].asked
    before = len(full)
    assert {t: _ask(server, t, locked=True) for t in said} == {t: r or "Laptop lock hai. Pehle kholo, phir bolo." for t, r in said.items()}
    assert "yaad dila dungi" in _ask(server, "ek minute baad yaad dilana aaj ka brief", locked=True)
    assert len(full) == before and server.EARS.on()
    assert "list me nahi hai" in _ask(server, "kaam 1 bhej diya")
    assert _ask(server, "brief sunao") == "[brief]" and _ask(server, "chrome kholo") == "[open]" and _ask(server, "kya haal hai") == "dimaag ne kaha"


def test_ears_and_voices(server, monkeypatch):
    c, wifi = _client(server), _client(server, "192.168.1.9")
    monkeypatch.setattr(chores, "_last", [float("-inf")])  # another test may have let her talk
    v = c.get("/voice").json()
    assert v["on"] and not v["hud"] and v["spoke"] == v["page"] == 999
    assert wifi.get("/voice", headers={"X-Token": "x"}).status_code == 401
    wifi.get("/stats?mic=1"), wifi.get("/voice?talk=1&wake=1")  # another device can't say what this laptop's microphone and speaker do
    v = c.get("/voice").json()
    assert not v["hud"] and v["page"] == 999 and not server.BRAINS["full"].warmed
    c.get("/voice?talk=1")
    assert c.get("/voice").json()["page"] == 0
    c.get("/voice?talk=0")
    assert 0 <= c.get("/voice").json()["page"] < 5
    monkeypatch.setattr(chores, "_last", [chores.time.monotonic() - 7])
    assert 7 <= c.get("/voice").json()["spoke"] < 9
    chores._ringing.set()  # she reads something out
    chores._hush.clear()
    try:
        assert wifi.get("/voice?hush=1").json()["spoke"] == 0 and not chores._hush.is_set()
        assert c.get("/voice?hush=1").json()["spoke"] == 0 and chores._hush.is_set()
    finally:
        chores._ringing.clear()


def test_the_page_behind_a_lock_screen_tells_nothing(server, monkeypatch):
    monkeypatch.setattr(server.voice, "locked", lambda: True)
    assert "lock" in _ask(server, "kitna karz baaki hai") and "lock" not in _ask(server, "kitna karz baaki hai", host="100.100.1.1")  # his phone still may


def test_his_day_stops_at_the_laptop(server, monkeypatch):
    monkeypatch.setattr(server.life.daylog, "_sync_soon", lambda data: None)
    asked = [len(b.asked) for b in server.BRAINS.values()]
    assert _ask(server, "Zepto me apply kiya") == "Diary: Zepto, apply. Likh liya." and "Apply: Zepto" in _ask(server, "aaj maine kya kiya")
    before = len(chores.all_chores(server.CHORES.db))
    assert _ask(server, "diary me likho subah 6 baje alarm se utha").startswith("Diary: ") and len(chores.all_chores(server.CHORES.db)) == before
    assert "sirf laptop" in _ask(server, "Zepto me kab apply kiya tha", host="192.168.1.9")
    assert "sirf laptop" in _ask(server, "Zepto me apply kiya", host="192.168.1.9") and "lock" in _ask(server, "aaj maine kya kiya", locked=True)
    log = (server.DATA / "audit.log").read_text(encoding="utf-8")
    assert "Zepto" not in log and "[diary]" in log and [len(b.asked) for b in server.BRAINS.values()] == asked


def test_his_money_stops_at_the_laptop(server):
    asked = [len(b.asked) for b in server.BRAINS.values()]
    assert "Rahul ko 5,000 rupaye dene hain" in _ask(server, "Rahul se 5000 udhaar liya")
    assert _ask(server, "20 minute baad yaad dilana ki Rahul ko 500 dene hain").startswith("Hisaab: Theek hai")
    assert "sirf laptop" in _ask(server, "aaj 500 kharch kiya", host="192.168.1.9") and "sirf laptop" in _ask(server, "Amit ne 500 diye", host="192.168.1.9")
    assert _client(server, "192.168.1.9").get("/chores").status_code == 403 and _client(server).get("/chores").status_code == 200
    assert "lock" in _ask(server, "kitna karz baaki hai", locked=True)
    log = (server.DATA / "audit.log").read_text(encoding="utf-8")
    assert "Rahul" not in log and "5000" not in log and "[hisaab]" in log
    assert [len(b.asked) for b in server.BRAINS.values()] == asked  # Claude heard none of it
    [kept] = [c for c in chores.all_chores(server.CHORES.db) if c.kind == "say" and "Rahul" in c.target]
    assert kept.target.startswith("Hisaab: ")
    chores.remove(server.CHORES.db, kept.name)
