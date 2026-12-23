"""One step to start her: the icon, the window, and the keeper that brings the server back."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import bubble  # noqa: E402
import start  # noqa: E402


@pytest.fixture(autouse=True)
def quiet(monkeypatch, tmp_path):
    monkeypatch.setattr(start.config, "DATA", tmp_path)
    monkeypatch.setattr(start.config, "secret", lambda name, default=None: "t")


def test_the_keeper_brings_her_back(monkeypatch):
    up, runs, naps = [False, False, True, False], [], []

    class Enough(Exception):
        pass

    def call(path, body=None):
        if not up:
            raise Enough
        return {"on": True} if up.pop(0) else None
    monkeypatch.setattr(start, "call", call)
    monkeypatch.setenv("SHANI_MODEL", "haiku")
    said = iter([{}, {"SHANI_MODEL": "sonnet"}, {"SHANI_MODEL": "sonnet", "SHANI_KITE": "1"}])
    monkeypatch.setattr(start, "_set", lambda: next(said))
    with pytest.raises(Enough):
        start.keep(run=lambda cmd, **k: runs.append((cmd, k)), sleep=naps.append)
    assert len(runs) == 3 and all(cmd[1].endswith("server.py") and k["env"]["SHANI_KEPT"] == "1" for cmd, k in runs)
    assert [(k["env"]["SHANI_MODEL"], k["env"].get("SHANI_KITE")) for _, k in runs] == [("haiku", None), ("sonnet", None), ("sonnet", "1")]  # what he set since counts at each start
    assert naps == [6, 12, 30, 24]  # she ended at once each time, so it waits longer; 30: somebody else had started one


def test_what_he_set_for_her_is_read_from_windows_itself(monkeypatch):
    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

    rows = [("Path", r"C:\x", 2), ("shani_model", "sonnet", 1), ("SHANI_DRIVE_DIR", "%HOME%\\Drive", 2), ("CLAUDE_CONFIG_DIR", "x", 1)]
    fake = type("winreg", (), {"HKEY_CURRENT_USER": 1, "REG_EXPAND_SZ": 2, "OpenKey": lambda root, name: Key(), "QueryInfoKey": lambda key: (0, len(rows), 0),
                               "EnumValue": lambda key, i: rows[i], "ExpandEnvironmentStrings": lambda value: value.replace("%HOME%", "D:")})
    monkeypatch.setitem(sys.modules, "winreg", fake)
    assert start._set() == {"SHANI_MODEL": "sonnet", "SHANI_DRIVE_DIR": "D:\\Drive"}  # only what is hers
    monkeypatch.setattr(fake, "OpenKey", lambda root, name: (_ for _ in ()).throw(OSError("no such key")))
    assert start._set() == {}


def test_the_icon_opens_her_and_starts_her_first(monkeypatch):
    answers, did = {"/voice": [None, None, {}], "/page": [{"code": "abc"}]}, []
    monkeypatch.setattr(start, "call", lambda path, body=None: answers[path].pop(0))
    monkeypatch.setattr(start, "_keep_running", lambda: did.append("keep"))
    monkeypatch.setattr(start, "window", did.append)
    monkeypatch.setattr(start.time, "sleep", lambda s: None)
    assert start.open_window() == "" and did == ["keep", "abc"]
    answers |= {"/voice": [{}], "/page": [None]}  # an old server without /page
    assert "--setup" in start.open_window() and len(did) == 2


def test_the_token_is_in_neither_the_address_nor_the_shortcut(monkeypatch):
    opened, ran = [], []
    monkeypatch.setattr(start, "CHROME", [pathlib.Path(sys.executable)])
    monkeypatch.setattr(start.config, "secret", lambda name, default=None: "geheim")
    monkeypatch.setattr(start.subprocess, "Popen", lambda cmd, **k: opened.append(cmd))
    start.window("abc")
    assert opened[0][1] == f"--app=http://localhost:{start.config.PORT}/#in=abc"
    start.window("abc", "shelf")
    assert opened[1][1] == f"--app=http://localhost:{start.config.PORT}/shelf#in=abc"
    start.links(run=lambda cmd, **k: ran.append((cmd, k["env"])))
    cmd, env = ran[0]
    assert env["SHANI_START"].endswith("start.py") and env["SHANI_ICON"].endswith("shani.ico") and pathlib.Path(env["SHANI_ICON"]).exists()
    assert "geheim" not in str(cmd) + str(opened) + str({k: v for k, v in env.items() if k.startswith("SHANI_") and k != "SHANI_TOKEN"})


def test_she_starts_like_after_a_login(monkeypatch):
    """Started from a terminal inside Claude Code, that session's settings (a company account's, say) must not come along."""
    got = {}
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", "someone else's")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "the company's")
    monkeypatch.setenv("SHANI_CHROME", "0")
    monkeypatch.setattr(start.subprocess, "Popen", lambda cmd, **k: got.update(k["env"], cmd=cmd))
    start._keep_running()
    assert not {"CLAUDE_CONFIG_DIR", "ANTHROPIC_API_KEY"} & set(got) and got["SHANI_CHROME"] == "0" and got["cmd"][-1] == "--keep"


def test_the_sign_keeps_private_lines_when_others_could_see_it():
    assert bubble.plain("dot", "aaj 500 kharch kiya", "Hisaab: likh liya, 500 khane pe.") == ("dot", "", "[hidden:money]")
    assert bubble.plain("dot", "kya chal raha hai", "Interview ka mail: Acme")[2] == "Interview ka mail: Acme"


def test_the_sign_says_what_she_heard():
    b = bubble.Bubble(run=lambda: None)
    b.show("thinking", "Chrome   kholo", for_s=900)
    assert b.q.get() == (bubble.DOT["thinking"], "Chrome kholo", "Soch rahi hoon...")
    b.leave(0)
    assert b.until <= bubble.time.monotonic()
    b.show("listening")
    was = b.until
    b.leave(0)  # the last answer ends while he has called her again
    assert b.until == was
    b.stay(60)
    assert b.until > was
    assert bubble.short("ek do teen chaar", 9) == "ek do..." and bubble.short("ek do", 9) == "ek do"


def test_setup_is_one_step(monkeypatch):
    did = []
    monkeypatch.setattr(start.config, "secret", lambda name, default=None: None)
    monkeypatch.setitem(sys.modules, "keyring", type("Store", (), {"set_password": staticmethod(lambda *a: did.append(a[:2]))}))
    for name in ("links", "stop_all"):
        monkeypatch.setattr(start, name, lambda name=name: did.append(name))
    monkeypatch.setattr(start, "open_window", lambda: did.append("window") or "")
    assert start.main(["--setup"]) == 0 and did == [("shani", "SHANI_TOKEN"), "links", "stop_all", "window"]
