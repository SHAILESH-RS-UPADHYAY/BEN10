"""The server itself, with its own data folder and a fake brain: what is done at once, what a locked laptop does, who may ask."""
import datetime
import json
import pathlib
import re
import shutil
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
        for name, value in {"SHANI_CHORES": "0", "SHANI_LISTEN": "0", "SHANI_APPROVAL_WAIT": "1", "SHANI_WORKDIR": "x", "CLAUDE_CONFIG_DIR": "x"}.items():
            m.setenv(name, value)
        m.setattr(config, "DATA", tmp_path_factory.mktemp("data"))
        m.setattr(config, "secret", lambda name, default=None: "t" if name == "SHANI_TOKEN" else default)
        m.setattr(system, "installed", lambda cache: {})
        m.setattr("brain.Brain", FakeBrain)
        m.delitem(sys.modules, "server", raising=False)
        import server

        assert server.DATA == config.DATA and runtime  # nothing here touches the real one
        m.setattr(system, "run", lambda a, workdir="": f"[{a.kind}]")
        # no window, file or switch of the laptop that runs the tests is touched
        m.setattr(server.pc, "show", lambda target: None)
        m.setattr(server.pc, "run", lambda a, known=True: f"[pc:{' '.join(filter(None, (a.kind, a.arg, a.how)))}]")
        m.setattr(server.pc, "_old_temp", lambda *a: (3, 5_000_000, []))
        m.setattr(server.pc, "_bin", lambda: (2, 100))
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


def test_the_window_signs_in_with_a_code_that_works_once(server, monkeypatch):
    opened = []
    monkeypatch.setattr(server.start, "window", opened.append)
    assert _ask(server, "apni screen kholo") == "Khol di." and len(opened) == 1
    laptop, wifi = _client(server), _client(server, "192.168.1.9")
    del laptop.headers["X-Token"], wifi.headers["X-Token"]  # the window has nothing but its code
    assert wifi.post("/signin", json={"code": opened[0]}).status_code == 401  # and the try has used it up
    assert laptop.post("/signin", json={"code": opened[0]}).status_code == 401
    code = _client(server).post("/page").json()["code"]
    assert laptop.post("/signin", json={"code": code}).json() == {"token": "t"}
    assert laptop.post("/signin", json={"code": code}).status_code == 401
    assert laptop.post("/signin", json={"code": ""}).status_code == 401
    late = _client(server).post("/page").json()["code"]
    server.CODES[late] -= 61
    assert laptop.post("/signin", json={"code": late}).status_code == 401
    assert laptop.post("/page", headers={"X-Token": "wrong"}).status_code == 401
    assert _client(server, "192.168.1.9").post("/page").status_code == _client(server, "100.100.1.2").post("/page").status_code == 403
    _ask(server, "apni screen kholo", locked=True)
    _ask(server, "apni screen kholo", host="192.168.1.9")
    _ask(server, "mera page kholo")  # his own page somewhere, not hers
    assert len(opened) == 1


def test_she_restarts_only_when_somebody_starts_her_again(server, monkeypatch):
    timers = []
    monkeypatch.setattr(server.threading, "Timer", lambda *a: timers.append(a) or type("T", (), {"start": lambda self: None})())
    monkeypatch.delenv("SHANI_KEPT", raising=False)
    assert "--setup" in _ask(server, "Shani restart ho jao") and not timers
    monkeypatch.setenv("SHANI_KEPT", "1")
    assert "wapas aati" in _ask(server, "restart ho jao") and len(timers) == 1
    for text in ("laptop restart karo", "dobara chalu karo", "gaana phir se chalu karo", "server restart kaise karte hain"):
        assert "wapas aati" not in _ask(server, text), text
    _ask(server, "restart ho jao", locked=True)
    _ask(server, "restart ho jao", host="192.168.1.9")
    assert len(timers) == 1


def test_her_own_commands_as_chrome_writes_them_when_spoken(server, monkeypatch):
    """The page listens through Chrome's hi-IN recognition, which writes Hindi script: "हो" and "कर दो" are "ho" and "kar do"."""
    timers, opened, turned = [], [], []
    monkeypatch.setattr(server.threading, "Timer", lambda *a: timers.append(a) or type("T", (), {"start": lambda self: None})())
    monkeypatch.setattr(server.start, "window", opened.append)
    monkeypatch.setattr(server.EARS, "turn", turned.append)
    monkeypatch.setenv("SHANI_KEPT", "1")
    assert "wapas aati" in _ask(server, "रीस्टार्ट हो जाओ") and "wapas aati" in _ask(server, "दोबारा चालू हो जाओ") and len(timers) == 2
    assert _ask(server, "अपनी स्क्रीन खोलो") == "Khol di." and len(opened) == 1
    assert "nahi sunungi" in _ask(server, "सुनना बंद कर दो") and "Hey Shani bolo" in _ask(server, "सुनना चालू कर दो") and turned == [False, True]


def test_shiori_sign_in_stays_on_the_laptop(server, monkeypatch):
    calls = []

    def login(email, code=""):
        calls.append((email, code))
        if code == "000000":
            raise RuntimeError("403 Token has expired or is invalid")
    monkeypatch.setattr(server.links, "shiori_login", login)
    monkeypatch.setattr(server.daylog, "_sync_soon", lambda data: calls.append("sync"))
    assert _ask(server, "shiori ka code dekho") == "dimaag ne kaha"  # his repo, not the six digits
    brains = [len(b.asked) for b in server.BRAINS.values()]
    assert "email" in _ask(server, "Shiori me login karo") and not calls
    assert not any(server.SHIORI.fullmatch(t) for t in ("shiori me jodo: amit ka mail amit@example.com", "shiori me jodo kal doodh lana hai"))  # a task
    assert "Code email pe" in _ask(server, "shiori login meri.id+x@example.co.in")
    assert "galat" in _ask(server, "shiori code 000000")
    assert "jud gaya" in _ask(server, "Shiori code 123456.")
    assert calls == [("meri.id+x@example.co.in", ""), ("meri.id+x@example.co.in", "000000"), ("meri.id+x@example.co.in", "123456"), "sync"]
    assert "Wi-Fi se nahi" in _ask(server, "shiori login a@b.com", host="192.168.1.9")
    _ask(server, "shiori login a@b.com", locked=True)
    _ask(server, "shiori connect karo")  # and now he writes only what she has asked for
    assert "Code email pe" in _ask(server, "a@b.com") and "jud gaya" in _ask(server, "123 456")
    assert calls[4:] == [("a@b.com", ""), ("a@b.com", "123456"), "sync"] and not server._shiori_said("123456")
    del calls[4:]
    assert len(calls) == 4 and not {"example.co.in", "123456", "a@b.com"} & set(server.re.findall(r"[\w.@]+", server.LOG.read_text(encoding="utf-8")))
    assert [len(b.asked) for b in server.BRAINS.values()] == brains  # nothing of it reached Claude


def test_she_thinks_with_the_account_he_chose_for_her(server, monkeypatch, tmp_path):
    for n in "158":
        (tmp_path / f".claude-acc{n}").mkdir()
    monkeypatch.setattr(server, "HOMES", tmp_path)

    def now():
        return server._account(), server.os.environ["CLAUDE_CONFIG_DIR"][-1]
    assert now() == ("1", "1")
    assert "account 8 pe" in _ask(server, "अकाउंट 8 यूज़ करो") and now() == ("8", "8")
    assert "account 1 pe" in _ask(server, "अकाउंट एक यूज़ करो") and "account 8 pe" in _ask(server, "account aath pe chalo") and now() == ("8", "8")  # a spoken number
    assert "company" in _ask(server, "account 5 pe chalo") and "nahi hai" in _ask(server, "account 9 use karo")
    _ask(server, "account 1 use karo", host="192.168.1.9")
    _ask(server, "account 1 use karo", locked=True)
    assert now() == ("8", "8")
    (server.DATA / "account").write_text("5")  # by hand
    assert now() == ("1", "1")
    (server.DATA / "account").unlink()
    monkeypatch.setattr(shutil, "which", lambda name, path="": {"claude.exe": "real.exe" if ".local" in path else None, "claude": "launcher.cmd"}[name])
    assert server._cmd(True)[0] == server._cmd(False)[0] == "real.exe"  # his launcher takes the account he used last, also the company's


def test_plain_wifi_sees_nothing_private(server, monkeypatch):
    monkeypatch.setattr(server.ImageGrab, "grab", lambda all_screens: server.ImageGrab.Image.new("RGB", (8, 8)))
    for path in ("/brief", "/screen", "/mail", "/chores", "/approvals", "/audit", "/doctor"):
        assert _client(server, "192.168.1.9").get(path).status_code == 403, path
    assert _client(server).get("/brief").json() == {"text": "[brief]"} and _client(server, "100.100.1.2").get("/screen").headers["content-type"] == "image/jpeg"


def test_plain_wifi_never_gets_his_browser(server, monkeypatch):
    full, wifi = server._cmd(True), server._cmd(False)
    assert "--chrome" in full and wifi[wifi.index("--tools") + 1] == "WebSearch" and "--strict-mcp-config" in wifi
    assert "--no-chrome" in wifi and "--chrome" not in wifi  # his accounts have Claude in Chrome on by default
    monkeypatch.setenv("SHANI_CHROME", "0")
    assert "--no-chrome" in server._cmd(True)


def test_she_is_started_with_what_is_hers_and_a_quick_model(server):
    """His own Claude Code setup (skills, plugins, their hooks, his rules) stays out; her guard comes in --settings."""
    for cmd in (server._cmd(True), server._cmd(False)):
        assert cmd[cmd.index("--model") + 1] == "haiku" and cmd[cmd.index("--setting-sources") + 1] == "" and "--disable-slash-commands" in cmd
        assert cmd[cmd.index("--settings") + 1] == str(server.SETTINGS) and "hook.py" in server.SETTINGS.read_text()


def test_an_account_that_cannot_answer_is_said_in_her_words(server, monkeypatch, tmp_path):
    for n in "12":
        (tmp_path / f".claude-acc{n}").mkdir()
    monkeypatch.setattr(server, "HOMES", tmp_path)
    monkeypatch.setattr(server, "_local", lambda text: None)
    monkeypatch.setitem(server.LAST_STOP, "at", 0.0)
    said = {"You've hit your 5-hour limit · resets 6:40pm (Asia/Kolkata)": "Claude account 1 ki limit khatam ho gayi hai, 6:40pm pe wapas aayegi. Doosra account lena ho to bolo: account 2 use karo.",
            "You've hit your weekly limit": "Claude account 1 ki limit khatam ho gayi hai. Doosra account lena ho to bolo: account 2 use karo.",
            "Claude Code can't use your Claude subscription, usually because your plan has ended or a payment is past due · Pay or renew":
                "Account 1 ka Claude plan band hai ya uska payment baaki hai. Doosra account lena ho to bolo: account 2 use karo.",
            "Invalid API key · Please run /login": "Account 1 me Claude ka login nahi hai. Doosra account lena ho to bolo: account 2 use karo.",
            "API Error: 529 overloaded": "API Error: 529 overloaded"}  # anything else as Claude Code said it
    for claude, hers in said.items():
        monkeypatch.setattr(server.BRAINS["full"], "ask_text", lambda text, c=claude: (c, "error"))
        assert _ask(server, "ek bada sawaal") == hers
    (tmp_path / ".claude-acc2").rmdir()  # no other account on this laptop: nothing to offer
    assert _ask(server, "ek bada sawaal") == "API Error: 529 overloaded" and server._cant("You've hit your 5-hour limit") == "Claude account 1 ki limit khatam ho gayi hai."


def test_talk_in_the_room_is_no_question_for_claude(server):
    """The ears woke up but could not read her name in the words: she does what she does by herself, and no more."""
    asked, c = [len(b.asked) for b in server.BRAINS.values()], _client(server)
    r = c.post("/ask", json={"text": "yaar chai thandi ho gayi hai", "named": False}).json()
    assert r["quiet"] and r["reply"] == server.UNSURE
    ev = json.loads(c.post("/ask/stream", json={"text": "kal ka match kisne jeeta tha", "named": False}).text.split("data: ")[1])
    assert ev["type"] == "done" and ev["quiet"] and ev["text"] == server.UNSURE
    assert _ask(server, "chrome kholo", named=False) == "[open]" and _ask(server, "brief sunao", named=False) == "[brief]"
    ev = json.loads(c.post("/ask/stream", json={"text": "chrome kholo", "named": False}).text.split("data: ")[1])
    assert ev["text"] == "[open]" and not ev["quiet"]
    assert [len(b.asked) for b in server.BRAINS.values()] == asked
    assert not {"thandi", "jeeta"} & set(server.LOG.read_text(encoding="utf-8").split())  # what somebody said in the room is written down nowhere
    assert _ask(server, "kya haal hai") == "dimaag ne kaha"  # the page and the phone: always meant for her


def test_she_says_when_claude_ended_by_itself(server, monkeypatch):
    monkeypatch.setattr(server.BRAINS["full"], "ask_text", lambda text: ("", "stopped"))
    monkeypatch.setattr(server, "_local", lambda text: None)
    monkeypatch.setitem(server.LAST_STOP, "at", 0.0)
    assert "Claude band ho gaya" in _ask(server, "ek bada sawaal")
    _client(server).post("/stop")
    assert _ask(server, "ek bada sawaal") == "Theek hai, kaam rok diya."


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


def test_what_he_has_saved_stops_at_the_laptop(server, monkeypatch):
    monkeypatch.setattr(server.library, "files", lambda data, places=None: [])  # never the Downloads of whoever runs the tests
    monkeypatch.setattr(server.library.webbrowser, "open", lambda url: pytest.fail("opened " + url))
    asked = [len(b.asked) for b in server.BRAINS.values()]
    assert _ask(server, "ye save karo https://youtu.be/QwErTy123?si=ZZ gym me") == "Library: rakh diya, Gym me."
    assert _ask(server, "जिम वाली रील्स दिखाओ", host="100.100.1.2").startswith("Library: Gym me 1 cheez hai. 1) youtu.be, ")  # his phone on Tailscale may
    assert _ask(server, "library me kya hai") == "Library: 1 cheez hai. Gym 1. Kisi ek ke liye bolo: gym list do."
    for said in ("library me kya hai", "gym list do", "ye save karo https://youtu.be/Other1", "library update karo", "instagram ki file kaise mangau"):
        assert _ask(server, said, host="192.168.1.9") == "Library: ye baat sirf laptop ya Tailscale se. Is Wi-Fi se nahi.", said
        assert _ask(server, said, locked=True) == "Laptop lock hai. Pehle kholo, phir bolo.", said
    assert not server.library.get(server.DATA, "https://youtu.be/Other1") and _ask(server, "library update karo").startswith("Koi nayi file nahi mili.")
    log = (server.DATA / "audit.log").read_text(encoding="utf-8")
    assert "QwErTy123" not in log and "youtu.be" not in log and "[library]" in log
    assert [len(b.asked) for b in server.BRAINS.values()] == asked  # Claude heard none of it


def test_the_page_of_his_library_is_for_his_own_networks(server, monkeypatch):
    opened = []
    monkeypatch.setattr(server.start, "window", lambda code, page="": opened.append((code, page)))
    monkeypatch.setattr(server.library, "files", lambda data, places=None: [])
    laptop, phone, wifi = _client(server), _client(server, "100.100.1.2"), _client(server, "192.168.1.9")
    link = "https://example.org/page-of-the-shelf-test"
    assert _ask(server, f"ye save karo {link} coding me") == "Library: rakh diya, Coding me."
    assert _ask(server, "library kholo") == _ask(server, "लाइब्रेरी खोलो") == _ask(server, "Open the library.") == "Library khol di." and [page for _, page in opened] == ["shelf"] * 3
    assert laptop.post("/signin", json={"code": opened[0][0]}).json() == {"token": "t"}  # the page signs in with the code, as her own screen does
    assert "sirf laptop" in _ask(server, "library kholo", host="192.168.1.9") and "sirf laptop" in _ask(server, "open the library", host="192.168.1.9")
    assert "lock" in _ask(server, "library kholo", locked=True) and len(opened) == 3
    pages = []  # the sentences her page names, in English as the page is: she answers them herself, the model never sees them
    monkeypatch.setattr(server.library.webbrowser, "open", pages.append)
    brains = [len(b.asked) for b in server.BRAINS.values()]
    assert _ask(server, "save this https://example.org/said-in-english to gym") == "Library: rakh diya, Gym me."
    assert " cheezein hain. Gym " in _ask(server, "What is in my library?") and _ask(server, "update the library").startswith("Koi nayi file nahi mili")
    assert _ask(server, "how do I get my Instagram file").startswith("Instagram ka page khol diya") and pages == [server.library.HOWTO["instagram"][0]]
    assert [len(b.asked) for b in server.BRAINS.values()] == brains
    page = wifi.get("/shelf")  # the page itself holds nothing of his
    assert page.status_code == 200 and "<title>SHANI · LIBRARY</title>" in page.text and "example.org" not in page.text
    assert wifi.get("/shelf/items").status_code == wifi.post("/shelf/move", json={"url": link, "shelf": "gym"}).status_code == 403
    assert laptop.get("/shelf/items", headers={"X-Token": "wrong"}).status_code == 401
    got = phone.get("/shelf/items")
    assert got.headers["cache-control"] == "no-store" and [s["key"] for s in got.json()["shelves"]][:7] == list(server.library.SHELVES)
    mine = next(t for t in got.json()["things"] if t["url"] == link)
    assert (mine["shelf"], mine["name"], mine["link"]) == ("coding", "example.org", link)
    assert laptop.post("/shelf/move", json={"url": link, "shelf": "gym"}).json() == {"shelf": "gym"} and server.library.get(server.DATA, link)["mine"] == 1
    assert laptop.post("/shelf/move", json={"url": link, "shelf": "a shelf nobody made"}).status_code == 404 and server.library.get(server.DATA, link)["shelf"] == "gym"
    assert laptop.post("/shelf/move", json={"url": "https://example.org/never-saved", "shelf": "gym"}).status_code == 404
    assert laptop.post("/shelf/move", json={"url": link, "shelf": "x" * 41}).status_code == 422 and laptop.post("/shelf/move", json={"url": link, "shelf": "  "}).status_code == 404
    assert "example.org" not in (server.DATA / "audit.log").read_text(encoding="utf-8")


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


def test_an_interview_practice_by_voice(server, monkeypatch):
    practice = server.practice
    card = practice.Card("rag", "What is chunking?", "easy", [("cut into pieces", ["pieces"]), ("with overlap", ["overlap"])])
    monkeypatch.setattr(practice, "bank", lambda *a: {card.id: card})
    monkeypatch.setattr(practice, "mark", lambda *a: ([True, False], "", "Say it so.", True))
    monkeypatch.setattr(server.daylog, "_sync_soon", lambda data: None)
    answer, before = "volume kam karo is what i say and then i cut it into pieces", len(server.BRAINS["full"].asked)

    def stream(text, **k):
        server.netsafe._buckets.clear()
        *parts, done = [json.loads(x[6:]) for x in _client(server).post("/ask/stream", json={"text": text, **k}).text.split("\n\n") if x]
        assert done["type"] == "done" and done["text"] == "".join(p["text"] for p in parts)  # the page speaks what is missing at the end
        return [p["text"] for p in parts], done["listen"]
    assert "Practice khatam ho chuki" in _ask(server, answer, answer=True)  # none is running: neither a command nor a question
    (said,), listen = stream("interview practice", answer=False)
    assert "Interviewer: What is chunking?" in said and listen
    assert _ask(server, "volume kam karo", answer=False) == "[volume]"  # her name in between: a command
    assert "Hisaab:" in _ask(server, "aaj maine chai pe 20 rupaye aur bus pe 40 rupaye kharch kiye")  # typed, and not about the question
    assert "Practice khatam ho chuki" in _ask(server, answer, host="192.168.1.9", answer=True)
    assert "sirf khule laptop pe" in _ask(server, "mera interview kamzor kahan hai", host="192.168.1.9") and "sirf khule laptop pe" in _ask(server, "interview practice", answer=False, locked=True)
    assert "Practice khatam ho chuki" in _ask(server, answer, answer=True, locked=True)
    (first, second), listen = stream(answer, answer=True, secs=20)
    assert first.endswith("\n") and "2 me se 1" in second and "Aise bolo: Say it so." in second and listen
    assert _ask(server, "bas", answer=True).startswith("Practice khatam: 1 sawaal")
    log = server.LOG.read_text(encoding="utf-8")
    assert "[practice]" in log and "pieces" not in log and len(server.BRAINS["full"].asked) == before


def test_the_rest_of_the_laptop_at_once_and_a_question_before_what_cannot_be_undone(server, monkeypatch):
    brain = server.BRAINS["full"]
    assert _ask(server, "chrome band karo") == _ask(server, "क्रोम बंद करो") == "[pc:close chrome]"
    assert _ask(server, "laptop ka haal") == "[pc:report]" and _ask(server, "neeche scroll karo") == "[pc:keys pagedown]"
    assert _ask(server, "notepad ko zabardasti band karo") == "Notepad ko zabardasti band kar dun? Jo save nahi hua wo chala jayega."
    assert _ask(server, "haan") == "[pc:kill notepad]"
    assert _ask(server, "haan") == "dimaag ne kaha"  # that question is answered: one more yes is a word like any other
    assert _ask(server, "laptop sula do") == "Laptop sula dun?" and _ask(server, "nahi") == "Theek hai, nahi karti."
    assert _ask(server, "temp files saaf karo") == "Temp folder me 3 purani files hain, 5 MB. Hata dun?"
    assert _ask(server, "kitne baje hain") == "[tell]" and _ask(server, "haan") == "dimaag ne kaha"  # another sentence drops the question
    assert "Hamesha ke liye" in _ask(server, "recycle bin khali karo") and _ask(server, "हां कर दो") == "[pc:bin]"
    assert "restart kar dun" in _ask(server, "laptop restart karo")
    server.ASKED["until"] -= 61
    assert _ask(server, "haan") == "dimaag ne kaha"  # a minute later the yes is for nothing
    # talk in the room, a locked laptop and plain Wi-Fi close nothing and turn nothing off
    asked = len(brain.asked)
    assert _ask(server, "chrome band karo", named=False) == server.UNSURE
    assert "band kar dun" in _ask(server, "laptop band karo") and _ask(server, "haan", named=False) == server.UNSURE
    assert _ask(server, "haan") == "[pc:power off]"  # what the room said neither answered nor dropped his question
    assert _ask(server, "laptop band karo", locked=True) == _ask(server, "chrome band karo", locked=True) == "Laptop lock hai. Pehle kholo, phir bolo."
    assert len(brain.asked) == asked and not server.ASKED
    assert _ask(server, "chrome band karo", host="192.168.1.9") == "dimaag ne kaha" and not server.ASKED
    # a name that is no program of this laptop and has no window is a sentence for the brain
    monkeypatch.setattr(server.pc, "run", lambda a, known=True: "[band]" if known else None)
    assert _ask(server, "chrome band karo") == _ask(server, "vs code band karo") == "[band]" and _ask(server, "machhar band karo") == "dimaag ne kaha"


def test_what_he_types_or_copies_is_in_no_log(server, monkeypatch):
    done = []
    monkeypatch.setattr(server.pc, "run", lambda a, known=True: done.append(a.arg) or "Likh diya.")
    assert _ask(server, "type karo: mera raaz Tota123") == _ask(server, "ye copy karo: Kal 10:30 pe, Raaz456") == "Likh diya."
    assert done == ["mera raaz Tota123", "Kal 10:30 pe, Raaz456"]
    kept = server.LOG.read_text(encoding="utf-8") + json.dumps(server.audit.recent(server.DATA / "audit.db", 20), ensure_ascii=False)
    assert "[type]" in kept and "[copy]" in kept and "Tota123" not in kept and "Raaz456" not in kept


def test_a_program_that_is_open_comes_to_the_front(server, monkeypatch):
    monkeypatch.setattr(server.pc, "show", lambda target: f"<{target}>")
    assert _ask(server, "chrome kholo") == "<chrome>" and _ask(server, "naya chrome kholo") == _ask(server, "ek aur notepad kholo") == "[open]"
    assert _ask(server, "youtube kholo") == "<https://www.youtube.com>"  # show() itself knows which targets are programs


def test_claude_code_opens_as_the_account_he_names_and_his_prompt_goes_nowhere_else(server, monkeypatch):
    opened = []
    monkeypatch.setattr(server.coder, "run", lambda want, root: opened.append(want) or f"Account {want.n} se Claude Code khol diya.")
    asked = sum(len(b.asked) for b in server.BRAINS.values())
    assert _ask(server, "account 5 se claude code kholo radar me aur bolo: client ka raaz Tota999 theek karo") == "Account 5 se Claude Code khol diya."
    assert (opened[0].n, opened[0].project, opened[0].prompt) == ("5", "radar", "client ka raaz Tota999 theek karo")
    assert _ask(server, "अकाउंट दो से क्लॉड कोड खोलो") == "Account 2 se Claude Code khol diya." and opened[1].n == "2"
    # plain Wi-Fi, a locked laptop and talk in the room open nothing, and none of these goes on to her own Claude
    assert "Is Wi-Fi se nahi" in _ask(server, "account 5 se claude code kholo aur bolo: raaz Tota999", host="192.168.1.9")
    assert _ask(server, "account 5 se claude code kholo", locked=True) == "Laptop lock hai. Pehle kholo, phir bolo."
    assert _ask(server, "account 5 se claude code kholo aur bolo: raaz Tota999", named=False) == server.UNSURE
    assert len(opened) == 2 and sum(len(b.asked) for b in server.BRAINS.values()) == asked
    kept = server.LOG.read_text(encoding="utf-8") + json.dumps(server.audit.recent(server.DATA / "audit.db", 20), ensure_ascii=False)
    assert "[claude code]" in kept and "account 5, radar, prompt 6 words" in kept and "Tota999" not in kept
    assert _ask(server, "claude kholo") == "[open]"  # the site, as before


def test_what_he_said_out_loud_gets_a_short_answer_and_stop_reaches_her_voice(server, monkeypatch):
    """30 Dec 2026: two spoken answers went on for 46 and 51 seconds, and nothing stopped them."""
    brain = server.BRAINS["full"]
    _ask(server, "RAG kya hota hai", answer=False)  # by voice, her name in it
    assert brain.asked[-1] == "RAG kya hota hai" + server.SPOKEN and "do chhote vaakya" in server.SPOKEN
    _ask(server, "RAG kya hota hai")  # typed: the page shows all of it
    assert brain.asked[-1] == "RAG kya hota hai"
    (server.DATA / "voice.hush").unlink(missing_ok=True)
    assert _client(server).post("/stop").json() == {"stopped": True} and (server.DATA / "voice.hush").exists()  # her voice on the laptop looks at this file
    hud = (pathlib.Path(server.HERE) / "web" / "hud.html").read_text(encoding="utf-8")
    assert 'e.key === "Escape"' in hud and "2 - used" in hud  # the page: Esc stops her, and two sentences are said


def test_the_look_of_her_page_is_kept_and_changes_by_a_tab_or_a_word(server):
    page = _client(server)
    assert page.get("/stats").json()["look"] == "reactor"  # his own look, until he picks another
    assert page.post("/look", json={"look": "orb"}).json() == {"look": "orb"} and page.get("/stats").json()["look"] == "orb"
    assert page.post("/look", json={"look": "neon"}).status_code == 400 and server._look() == "orb"
    assert _client(server).post("/look", json={"look": "orb"}, headers={"X-Token": "wrong"}).status_code == 401
    assert _ask(server, "sentinel look lagao") == "Look badal diya: SENTINEL." and _ask(server, "look badlo") == "Look badal diya: REACTOR."
    assert _ask(server, "लुक बदलो") == "Look badal diya: ORB." and _ask(server, "purana look") == "Look badal diya: REACTOR."
    assert _ask(server, "agla look dikhao") == "Look badal diya: ORB." and (server.DATA / "look").read_text() == "orb"
    (server.DATA / "look").write_text("something else")
    assert server._look() == "reactor"
    assert _ask(server, "look kaisa hai") == "dimaag ne kaha" and _ask(server, "orb look lagao", locked=True) == "Laptop lock hai. Pehle kholo, phir bolo."


def test_her_page_has_three_looks_and_his_own_stays_as_it_was(server):
    """29 Dec 2026: two new looks and a small switch on top. His own look, REACTOR, may not change by a rule for the others."""
    web = pathlib.Path(server.HERE) / "web"
    hud, shelf = (web / "hud.html").read_text(encoding="utf-8"), (web / "shelf.html").read_text(encoding="utf-8")
    assert tuple(re.findall(r'<button type="button" data-look="(\w+)"', hud)) == server.LOOKS == ("reactor", "orb", "sentinel")
    style = hud[hud.index("<style>"):hud.index("</style>")]
    his, others = style.split("/* ── the tab that picks a look", 1)
    assert "data-look" not in his and "@media (prefers-reduced-motion:reduce)" not in his  # his rules come first and know no look
    rules = [r for r in re.findall(r"^(?:body|html|@media|\.|#)[^{]*\{", others.split("/* ── look ORB", 1)[1], re.M) if not r.startswith("@")]
    assert rules and all(r.startswith(("body[data-look=orb]", "body[data-look=sentinel]")) for r in rules), [r for r in rules if "data-look" not in r][:3]
    assert others.rstrip().endswith("*,*::before,*::after{animation:none!important;transition:none!important}}")  # reduced motion keeps the last word
    assert "html[data-look=orb]" in shelf and "html[data-look=sentinel]" in shelf  # the page of his library wears it too
    assert all(f'{look}: {{ core: "' in hud for look in server.LOOKS)  # each names what he presses: the reactor, the orb, the face


def test_alerts_are_read_at_once_and_stop_at_the_laptop(server, monkeypatch):
    monkeypatch.setattr(server.alerts, "waiting", lambda db: [(datetime.datetime.now(datetime.UTC), "WhatsApp", "Rahul: raaz Tota777")])
    asked = sum(len(b.asked) for b in server.BRAINS.values())
    assert _ask(server, "koi alert aaya?") == "Alert: WhatsApp, abhi: Rahul: raaz Tota777"
    assert "Is Wi-Fi se nahi" in _ask(server, "koi alert aaya?", host="192.168.1.9") and "Tota777" not in _ask(server, "alerts batao", host="192.168.1.9")
    assert _ask(server, "alerts batao", locked=True) == "Laptop lock hai. Pehle kholo, phir bolo."
    assert sum(len(b.asked) for b in server.BRAINS.values()) == asked  # no model ever gets them
    assert "[alert]" in server.LOG.read_text(encoding="utf-8") and "Tota777" not in server.LOG.read_text(encoding="utf-8")


def test_a_routine_runs_her_own_commands_one_after_the_other(server, monkeypatch):
    monkeypatch.setattr(server.time, "sleep", lambda s: None)
    done = []
    monkeypatch.setattr(server.system, "run", lambda a, workdir="": done.append(a.kind) or "[x]")
    monkeypatch.setattr(server.pc, "run", lambda a, known=True: done.append("pc:" + a.kind) or "[x]")
    assert _ask(server, "routine banao coding: vs code kholo, volume 30, chrome band karo").startswith("Coding routine ban gaya, 3 kaam.")
    assert _ask(server, "coding mode") == "Coding mode chalu, 3 kaam ho gaye." and done == ["open", "volume", "pc:close"]
    assert _ask(server, "routine banao bura: vs code kholo, laptop band karo").startswith("Step 2 routine me nahi ja sakta.")
    said = _ask(server, "routine banao likho: type karo: mera raaz Tota555")
    assert said.startswith("Step 1 routine me nahi ja sakta.") and "Tota555" not in said
    assert "Tota556" not in _ask(server, "routine banao likho2: vs code kholo, laptop pe copy karo: raaz Tota556")  # whatever the step is, its words are not said back
    assert _ask(server, "routine banao chipkao: paste karo, enter dabao").startswith("Step 1 routine me nahi ja sakta.")  # what the clipboard holds is not always his
    kept = server.LOG.read_text(encoding="utf-8") + json.dumps(server.audit.recent(server.DATA / "audit.db", 30), ensure_ascii=False)
    assert "[routine]" in kept and "ran coding" in kept and "refused" in kept and "Tota555" not in kept and "Tota556" not in kept and "vs code kholo, volume 30" not in kept
    assert _ask(server, "coding mode", named=False) == server.UNSURE and _ask(server, "coding mode", locked=True) == "Laptop lock hai. Pehle kholo, phir bolo."
    assert _ask(server, "coding mode", host="192.168.1.9") == "dimaag ne kaha" and len(done) == 3  # plain Wi-Fi runs nothing


def test_she_looks_at_the_screen_through_a_picture_and_takes_it_as_outside_text(server, monkeypatch):
    from guard import rules
    from PIL import Image

    monkeypatch.setattr(server.ImageGrab, "grab", lambda **k: Image.new("RGBA", (3200, 1800), (10, 20, 30, 255)))
    brain = server.BRAINS["full"]
    for said in ("meri screen pe kya hai", "screen dekho aur batao ye error kya hai", "what's on my screen", "मेरी स्क्रीन पे क्या है"):
        assert _ask(server, said) == "dimaag ne kaha", said
        assert brain.asked[-1].startswith(said) and str(server.DATA / "screen.jpg") in brain.asked[-1] and "hukum nahi" in brain.asked[-1]
    shot = Image.open(server.DATA / "screen.jpg")
    assert max(shot.size) == 1600 and shot.format == "JPEG"
    limited = len(server.BRAINS["limited"].asked)
    assert _client(server, "192.168.1.9").post("/ask", json={"text": "meri screen pe kya hai"}).status_code == 403 and len(server.BRAINS["limited"].asked) == limited
    for other in ("apni screen kholo", "screenshot lo", "screen recording kaise karte hain"):
        assert not server.SEE.search(server.hindi.roman(other)), other
    assert rules.reads_outside("Read", {"file_path": r"C:\Users\DELL\project\ben10\shani\data\screen.jpg"}) and rules.reads_outside("Read", {"file_path": "shani/data/screen.jpg"})
    assert not rules.reads_outside("Read", {"file_path": "C:/Users/DELL/project/ben10/README.md"}) and not rules.reads_outside("Read")
    assert rules.classify("Read", {"file_path": r"C:\Users\DELL\project\ben10\shani\data\screen.jpg"}).level == rules.GREEN
