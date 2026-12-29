"""Doctor: every check with fakes. No real secrets, network, Docker, Tailscale or scheduled task."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import doctor  # noqa: E402


class Resp:
    def __init__(self, status=200, body=None):
        self.status_code, self.body = status, body

    def json(self):
        if self.body is None:
            raise ValueError("not json")
        return self.body


def boom(*a, **k):
    raise OSError("down")


def test_keyring_package():
    assert doctor.check_keyring(find=lambda m: object())["status"] == "ok"
    assert doctor.check_keyring(find=lambda m: None)["fix"] == "pip install keyring"


def test_secrets_never_show_values():
    rows = doctor.check_secrets(stored={"SHANI_TOKEN": "keyring", "RADAR_URL": "env"}.get)
    by = {r["name"]: r for r in rows}
    assert set(by) == set(doctor.SECRETS)
    assert by["SHANI_TOKEN"]["status"] == "ok" and by["RADAR_URL"]["status"] == "ok"
    assert by["GMAIL_APP_PASSWORD"]["status"] == "missing"
    assert "getpass.getpass(" in by["RADAR_SHANI_TOKEN"]["fix"] and "docs/LINKS.md" in by["RADAR_SHANI_TOKEN"]["detail"]
    assert by["GMAIL_APP_PASSWORD"]["fix"] == by["GMAIL_USER"]["fix"] == "python shani/keys.py gmail"


def test_only_plain_values_are_typed_in_the_open():
    for name in doctor.SECRETS:
        assert ("input(" in doctor.save_cmd(name)) == (name in doctor.PLAIN), name
    assert not {"SHANI_TOKEN", "RADAR_SHANI_TOKEN", "CALENDAR_ICS_URL", "GMAIL_APP_PASSWORD"} & doctor.PLAIN


def test_stored_reads_env_without_value(monkeypatch):
    monkeypatch.setitem(sys.modules, "keyring", None)  # import fails: no Credential Manager
    monkeypatch.setenv("FAKE_DOCTOR_SECRET", "s3cr3t-value")
    assert doctor.stored("FAKE_DOCTOR_SECRET") == "env"
    monkeypatch.delenv("FAKE_DOCTOR_SECRET")
    assert doctor.stored("FAKE_DOCTOR_SECRET") is None


def test_pin(tmp_path):
    assert doctor.check_pin(tmp_path)["status"] == "missing"
    (tmp_path / "pin.json").write_text("{}")
    assert doctor.check_pin(tmp_path)["status"] == "ok"


def test_connections(tmp_path):
    assert "founders ko mail likho" in doctor.check_connections(tmp_path)["fix"]
    with doctor.outreach.closing(doctor.outreach._db(tmp_path)) as c, c:
        c.execute("INSERT INTO people (id, name) VALUES ('priya', 'Priya')")
    doctor.outreach.memo(tmp_path, "trouble", "Claude: limit")
    assert doctor.check_connections(tmp_path)["status"] == "ok" and "limit" in doctor.check_connections(tmp_path)["detail"]


def test_server():
    seen = []

    def get(code):
        def f(url, headers=None):
            seen.append((url, headers))
            return Resp(code)
        return f

    assert doctor.check_server(get=get(401), port=8010)["status"] == "ok"
    assert seen == [("http://127.0.0.1:8010/doctor", None)]  # no token goes along
    assert "purana code" in doctor.check_server(get=get(404))["detail"]
    assert doctor.check_server(get=boom)["fix"] == "python shani/server.py"


def test_claude():
    assert doctor.check_claude(run=lambda *c: (0, "2.1.0 (Claude Code)"))["detail"] == "2.1.0 (Claude Code)"
    assert doctor.check_claude(run=lambda *c: (127, ""))["status"] == "missing"


def test_ollama(monkeypatch):
    tags = lambda names: (lambda url, headers=None: Resp(body={"models": [{"name": n} for n in names]}))  # noqa: E731
    monkeypatch.setattr(doctor.local, "MODEL", "qwen3:4b")
    assert doctor.check_ollama(get=tags(["qwen3:4b"]))["status"] == "ok"
    for other in (["llama3:8b"], ["qwen3:0.6b"], ["qwen3:4b-q8_0"]):  # another size or build is not the model Shani asks for
        r = doctor.check_ollama(get=tags(other))
        assert r["status"] == "missing" and r["fix"] == "ollama pull qwen3:4b", other
    assert doctor.check_ollama(get=boom, which=lambda n: "x")["fix"] == "ollama serve"
    assert "winget" in doctor.check_ollama(get=boom, which=lambda n: None)["fix"]
    monkeypatch.setattr(doctor.local, "MODEL", "qwen3")  # no tag means :latest
    assert doctor.check_ollama(get=tags(["qwen3:latest"]))["status"] == "ok"


def test_docker():
    assert doctor.check_docker(run=lambda *c: (0, "27.0"))["status"] == "ok"
    assert "winget" in doctor.check_docker(run=lambda *c: (127, ""))["fix"]
    assert "kholo" in doctor.check_docker(run=lambda *c: (1, ""))["fix"]


def test_drive(tmp_path, monkeypatch):
    monkeypatch.setenv("SHANI_DRIVE_DIR", str(tmp_path))
    assert doctor.check_drive()["status"] == "ok"
    monkeypatch.setenv("SHANI_DRIVE_DIR", str(tmp_path / "nope"))
    assert doctor.check_drive()["status"] == "missing"


def test_windows_mcp(monkeypatch):
    monkeypatch.delenv("SHANI_WINDOWS_MCP", raising=False)
    assert doctor.check_windows_mcp()["status"] == "skip"
    monkeypatch.setenv("SHANI_WINDOWS_MCP", "1")
    assert doctor.check_windows_mcp(which=lambda n: "C:/uvx.exe")["status"] == "ok"
    assert doctor.check_windows_mcp(which=lambda n: None)["status"] == "missing"


def test_voice(tmp_path):
    py = tmp_path / "python.exe"
    assert doctor.check_voice(tmp_path, py, tmp_path)["status"] == "missing"
    py.touch()
    assert "server chalu" in doctor.check_voice(tmp_path, py, tmp_path)["detail"]
    (tmp_path / "voice.log").write_text("model load ho raha hai\nsun rahi hai\nsuna: ruko\n", encoding="utf-8")
    r = doctor.check_voice(tmp_path, py, tmp_path / "no model")
    assert r["status"] == "ok" and r["detail"].startswith("chhota model") and r["detail"].endswith("sun rahi hai")
    (tmp_path / "voice.log").write_text("Package nahi hai: av. Setup: docs/VOICE.md\n", encoding="utf-8")
    r = doctor.check_voice(tmp_path, py, tmp_path)
    assert r["status"] == "missing" and r["detail"] == "Package nahi hai: av" and r["fix"].startswith("uv pip install") and "--reinstall" in r["fix"]
    (tmp_path / "voice.off").touch()
    assert "band rakha" in doctor.check_voice(tmp_path, py, tmp_path)["detail"]


def test_autostart(tmp_path):
    assert doctor.check_autostart(tmp_path)["status"] == doctor.check_autostart(tmp_path / "nope")["status"] == "missing"
    (tmp_path / "Shani.lnk").write_text("")
    assert doctor.check_autostart(tmp_path)["status"] == "ok"


def test_precommit(tmp_path):
    assert doctor.check_precommit(which=lambda n: None, repo=tmp_path)["fix"] == "pip install pre-commit"
    assert doctor.check_precommit(which=lambda n: "x", repo=tmp_path)["fix"] == "pre-commit install"
    (tmp_path / ".git" / "hooks").mkdir(parents=True)
    (tmp_path / ".git" / "hooks" / "pre-commit").write_text("")
    assert doctor.check_precommit(which=lambda n: "x", repo=tmp_path)["status"] == "ok"


def test_tailscale():
    assert doctor.check_tailscale(run=lambda *c: (0, ""))["status"] == "ok"
    assert doctor.check_tailscale(run=lambda *c: (1, "Logged out."))["fix"] == "tailscale up"
    assert "winget" in doctor.check_tailscale(run=lambda *c: (127, ""))["fix"]


def test_shiori(tmp_path):
    assert doctor.check_shiori(tmp_path)["status"] == "missing"
    (tmp_path / ".shiori-session.json").write_text("{}")
    assert doctor.check_shiori(tmp_path)["status"] == "ok"


def test_radar():
    have = {"RADAR_URL": "https://radar.example/", "RADAR_SHANI_TOKEN": "fake-token"}.get
    seen = {}

    def get(url, headers=None):
        seen.update(url=url, headers=headers)
        return Resp(200, {"matches": [{"id": "m"}]})

    ok = doctor.check_radar(secret=have, get=get)
    assert ok["status"] == "ok" and "fake-token" not in str(ok)
    assert seen["url"] == "https://radar.example/api/shani?view=matches&min=0&limit=1"
    assert seen["headers"] == {"Authorization": "Bearer fake-token"}
    assert doctor.check_radar(secret=lambda n: None, get=boom)["status"] == "skip"
    for resp in (Resp(401, {"error": "no"}), Resp(200, None), Resp(500, {}), Resp(302, None), Resp(200, {"matches": []})):
        r = doctor.check_radar(secret=have, get=lambda u, h=None, resp=resp: resp)
        assert r["status"] == "missing" and "fake-token" not in str(r)
    assert doctor.check_radar(secret=have, get=boom)["status"] == "missing"


def test_report():
    text = doctor.report([doctor.row("a", "ok"), doctor.row("b", "missing", "nahi hai", "do x"),
                          doctor.row("c", "skip", "band")])
    assert "MISSING  b: nahi hai" in text and "agla kadam: do x" in text and "1 cheez baaki." in text
    assert "Sab set hai." in doctor.report([doctor.row("a", "ok")])


def test_she_names_the_one_next_step_that_only_he_can_do(tmp_path, monkeypatch):
    import hindi
    import life

    have, radar = set(), ["missing"]
    say = lambda: doctor.guide(tmp_path, stored=lambda name: "keyring" if name in have else None, radar=lambda: doctor.row("Radar route", radar[0]))  # noqa: E731
    assert say() == "8 cheezein baaki hain. Sabse pehle: Instagram se apni saved reels ki file maangna, wo aane me kuch ghante le sakti hai. Bolo: Instagram ki file kaise mangau."
    assert doctor.library.handle("instagram ki file kaise mangau", tmp_path, show=lambda page: None).startswith("Instagram ka page khol diya.")
    assert say().startswith("7 cheezein baaki hain. Sabse pehle: Shiori se judna")  # he has asked for it: the file is on its way
    doctor.library.memo(tmp_path, "asked instagram", "1000000000")
    assert say().startswith("8 cheezein baaki hain. Sabse pehle: Instagram se")  # days later and still no file: once more
    doctor.library.add(tmp_path, [{"url": "https://www.instagram.com/reel/x", "source": "instagram"}])
    assert say() == "7 cheezein baaki hain. Sabse pehle: Shiori se judna, taaki diary aur tasks wahan jayen. Likho: shiori login, aur apna Shiori wala email."
    (tmp_path / ".shiori-session.json").write_text("{}")
    assert say().startswith("6 cheezein baaki hain. Sabse pehle: Gmail jodna")
    have.add("GMAIL_USER")
    assert say().startswith("6 cheezein baaki hain. Sabse pehle: Gmail jodna")  # the address without its app password is not enough
    have.add("GMAIL_APP_PASSWORD")
    assert say().startswith("5 cheezein baaki hain. Sabse pehle: RADAR Shani ko tumhari jobs nahi dikha raha.")
    radar[0] = "skip"  # no RADAR on this laptop is no step of his
    assert say() == "4 cheezein baaki hain. Sabse pehle: LinkedIn ki list lana. Bolo: founders ko mail likho."
    with doctor.outreach.closing(doctor.outreach._db(tmp_path)) as c, c:
        c.execute("INSERT INTO people (id, name) VALUES ('priya', 'Priya')")
    have.add("HUNTER_API_KEY")
    assert say() == "2 cheezein baaki hain. Sabse pehle: Guard ka PIN banana. Ek baar chalao: python shani/guard/approvals.py set-pin"
    (tmp_path / "pin.json").write_text("{}")
    assert say() == "Bas ek cheez baaki hai: Telegram jodna, phone pe khabar ke liye. Bolo: Telegram jodo."
    have.add("TELEGRAM_BOT_TOKEN")
    assert say() == "Tumhare karne wala sab ho chuka hai. Poori jaanch ke liye: python shani/doctor.py"
    monkeypatch.setattr(doctor, "check_voice", lambda data: doctor.row("Hey Shani", "missing", "Package nahi hai: sklearn", "uv pip install x"))
    assert say() == "Bas ek cheez baaki hai: Hey Shani abhi sun nahi pa rahi (Package nahi hai: sklearn). BEN10 ke folder me ek baar chalao: uv pip install x"
    monkeypatch.setattr(doctor, "guide", lambda data: "agla kadam")
    for said in ("setup me kya baaki hai", "सेटअप में क्या बाकी है", "kya baaki hai", "अगला कदम बताओ", "agla step", "आगे क्या करना है", "setup ka haal batao"):
        assert life.handle(said, tmp_path) == "agla kadam", said
    for other in ("kaam kya baaki hai", "aaj kya baaki hai", "agla gaana", "aage chalo", "setup karo"):
        assert not life.SETUP.match(hindi.roman(other)), other


def test_she_says_what_works_without_any_setup(tmp_path):
    """Every sentence she names has to be one she answers herself, or the list sends him to something that doesn't work."""
    import datetime
    import re

    import alerts
    import coder

    import daylog
    import hindi
    import leads
    import library
    import life
    import market
    import money
    import pc
    import practice
    import remind
    import sites
    import system
    import world

    for said in ("tum kya kya kar sakti ho", "तुम क्या क्या कर सकती हो", "kya kar sakti ho", "मैं क्या क्या बोल सकता हूं", "help", "tumhe kya kya aata hai"):
        assert life.handle(said, tmp_path) == life.CAN_SAY, said
    for other in ("is file ke saath kya kar sakti ho", "kya tum gaana ga sakti ho", "help me with this code", "docker me kya kya aata hai"):
        assert not life.CAN.match(hindi.roman(other)), other
    now = datetime.datetime(2026, 12, 23, 18, 0)
    named = re.findall(r'"([^"]+)"', life.CAN_SAY)
    assert len(named) == 17
    for said in named:
        r = hindi.roman(said)
        assert (system.match(said, mine=True, apps={}) or pc.match(said) or coder.match(said) or alerts.ASK.match(r) or remind.parse(said, now) or money.handle(said, None) or daylog.handle(said, None) or practice.wants(r)
                or any(rx.match(r) for rx in (market.INDEX, world.WEATHER, world.NEWS, sites.ASK, leads.ASK, library.ASK, life.SETUP))), said
