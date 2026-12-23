"""Fast laptop commands: what Shailesh says -> the exact Windows action, checked on any OS."""
import datetime
import io
import pathlib
import subprocess
import sys
from urllib.parse import quote_plus

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import system  # noqa: E402
from guard import rules  # noqa: E402

CASES = [
    ("volume badhao", "volume", "up:10"),
    ("awaaz kam karo", "volume", "down:10"),
    ("volume 40%", "volume", "set:40"),
    ("Shani volume 40 pe kar do", "volume", "set:40"),
    ("mute karo volume", "volume", "mute"),
    ("Chrome kholo", "open", "chrome"),
    ("terminal open karo", "open", "wt"),
    ("downloads kholo", "open", "explorer shell:Downloads"),
    ("wifi settings kholo", "open", "ms-settings:network-wifi"),
    ("bluetooth settings", "open", "ms-settings:bluetooth"),
    ("volume mixer kholo", "open", "ms-settings:apps-volume"),
    ("youtube kholo", "open", "https://www.youtube.com"),
    ("task manager kholo", "open", "taskmgr"),
    ("gaana roko", "media", "play"),
    ("next song", "media", "next"),
    ("brightness 60", "brightness", "60"),
    ("brightness badhao", "brightness", "+20"),
    ("laptop lock karo", "lock", ""),
    # what Chrome's hi-IN recognition really wrote when the commands were spoken to it
    ("यूट्यूब खोलो", "open", "https://www.youtube.com"),
    ("लिंकडइन खोलो", "open", "https://www.linkedin.com"),
    ("मेरा इंस्टाग्राम ओपन करो", "open", "https://www.instagram.com"),
    ("गिठूब खोलो", "open", "https://github.com"),
    ("हे शनि क्रोम खोलो", "open", "chrome"),
    ("वीएस कोड खोलो", "open", "code"),
    ("वाई-फाई सेटिंग्स खोलो", "open", "ms-settings:network-wifi"),
    ("वॉल्यूम बढ़ाओ", "volume", "up:10"),
    ("वॉल्यूम 40% करो", "volume", "set:40"),
    ("वॉल्यूम चालीस परसेंट करो", "volume", "set:40"),
    ("आवाज बंद करो", "volume", "mute"),
    ("ब्राइटनेस 60% करो", "brightness", "60"),
    ("गाना रोको", "media", "play"),
    ("अगला गाना चलाओ", "media", "next"),
    ("लैपटॉप लॉक करो", "lock", ""),
    ("स्क्रीनशॉट लो", "shot", ""),
    ("स्क्रीनशॉट ले लो", "shot", ""),
    ("वॉल्यूम कम कर दो", "volume", "down:10"),
    ("म्यूट कर दो", "volume", "mute"),
    ("mute kar do", "volume", "mute"),
    ("unmute karo", "volume", "mute"),
    ("सब मिनिमाइज करो", "desktop", ""),
    ("desktop dikhao", "desktop", ""),
    ("desktop kholo", "desktop", ""),
    ("volume full karo", "volume", "set:100"),
    ("google drive kholo", "open", "https://drive.google.com"),
]


@pytest.mark.parametrize("text,kind,arg", CASES)
def test_match(text, kind, arg):
    a = system.match(text)
    assert a is not None, text
    assert (a.kind, a.arg) == (kind, arg)


@pytest.mark.parametrize("text", ["aaj kya karna hai", "SLIC ka last mail padho aur batao kya likha hai",
                                  "Radar me naye jobs dikhao", "explain how RSI works in trading for beginners please",
                                  "github ke issues dikhao", "chrome me youtube kholo aur gaana chalao", "आज मैंने डॉकर वॉल्यूम सीखा",
                                  "इंस्टाग्राम की सैलरी खोलो", "5500 खाने पर खर्च किए", "radar me python jobs search karo", "python jobs search karo",
                                  "youtube pe mera channel dikhao", "मेरे टास्क दिखाओ", "नौकरी दिखाओ", "resume.pdf kholo",
                                  "github pe radar kholo"])
def test_real_questions_go_to_the_brain(text):
    assert system.match(text, mine=True, apps={"Excel": "xl", "Task Manager": "tm"}) is None


def test_search_addresses_and_installed_apps_only_in_his_own_words():
    """The brain can call the same tool, and a page could tell it to put data into an address."""
    apps = {"Telegram Desktop": "tg!App", "Word": "w", "WordPad": "wp", "Uninstall Node.js": "x"}
    songs = "https://www.youtube.com/results?search_query=" + quote_plus("अरिजीत सिंह के गाने")
    cases = {
        "यूट्यूब पर अरिजीत सिंह के गाने चलाओ": songs,
        "अरिजीत सिंह के गाने बजाओ": songs,
        "delhi ka mausam search karo": "https://www.google.com/search?q=delhi+ka+mausam",
        "google karo tea & biscuits 50% off": "https://www.google.com/search?q=tea+%26+biscuits+50%25+off",
        "radar-jobs.tech kholo": "https://radar-jobs.tech",
        "टेलीग्राम खोलो": "explorer shell:AppsFolder\\tg!App",
        "word kholo": "explorer shell:AppsFolder\\w",
    }
    for text, arg in cases.items():
        assert system.match(text, mine=True, apps=apps).arg == arg, text
        assert system.match(text, apps=apps) is None, text
    assert system.match("uninstall node kholo", mine=True, apps=apps) is None
    a = system.match("google karo tea & biscuits", mine=True)
    assert system.commands(a) == [["rundll32.exe", "url.dll,FileProtocolHandler", a.arg]]  # no shell sees the address


def test_a_song_plays_the_first_video():
    class Page(io.BytesIO):
        def __init__(self, body):
            super().__init__(b"x" * 70000 + body)

    a = system.match("arijit singh ke gaane chalao", mine=True)
    assert a.kind == "play"
    found = b'"videoRenderer":{"videoId":"O5gwxm3NxFU","thumb'
    assert system.first_video(a.arg, lambda *_, **__: Page(found)) == "https://www.youtube.com/watch?v=O5gwxm3NxFU"
    assert system.first_video(a.arg, lambda *_, **__: Page(b"nothing")) == a.arg
    assert system.first_video(a.arg, lambda *_, **__: (_ for _ in ()).throw(OSError())) == a.arg


def test_time_and_date():
    now = datetime.datetime(2026, 12, 23, 2, 5)
    assert system.match("कितने बजे हैं", now=now).say == "Raat ke 2 baj ke 5 minute."
    assert system.match("time kya hua", now=now.replace(hour=16, minute=0)).say == "Shaam ke 4 baje hain."
    assert system.run(system.match("aaj kya date hai", now=now)) == "Aaj Budhvaar hai, 23 December 2026."
    assert system.match("aaj kya tareekh hai", now=now).say == system.match("आज क्या तारीख है", now=now).say == "Aaj Budhvaar hai, 23 December 2026."


def test_spoken_hindi_reads_like_the_typed_sentence():
    """Chrome writes what he says in Hindi script. Each word comes out as the Roman word he would type, so one pattern serves both."""
    hindi = system.hindi
    for spoken, typed in {"बंद कर दो": "band kar do", "बंद कर": "band karo", "स्क्रीनशॉट ले लो": "screenshot le lo", "रीस्टार्ट हो जाओ": "restart ho jao",
                          "अपनी स्क्रीन खोलो": "apni screen kholo", "10 तारीख तक": "10 tarikh tak", "इस महीने का हिसाब": "is mahine ka hisaab", "रोज बनाओ": "roz banao"}.items():
        assert hindi.roman(spoken) == typed, spoken
    assert hindi.own("अभी बंद कर दो", 10, 16) == "कर दो"  # still one word in, one word out


def test_installed_apps_are_read_once_a_day(tmp_path):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout='[{"Name":"Word","AppID":"w"}]'.encode())

    assert system.installed(tmp_path / "a.json", run) == system.installed(tmp_path / "a.json", run) == {"Word": "w"}
    assert len(calls) == 1
    assert system.installed(tmp_path / "b.json", lambda *a, **k: (_ for _ in ()).throw(OSError())) == {}


def test_commands():
    assert system.commands(system.match("chrome kholo")) == [["cmd", "/c", "start", "", "chrome"]]
    assert system.commands(system.match("downloads kholo")) == [["explorer", "shell:Downloads"]]
    assert system.commands(system.match("projects folder kholo"), workdir="C:\\p") == [["explorer", "C:\\p"]]
    assert system.commands(system.match("lock karo"))[0][0] == "rundll32.exe"
    assert system._keys(system.match("volume 40%")) == [(0xAE, 50), (0xAF, 20)]


def test_guard_lets_the_fast_tool_through():
    assert rules.classify("mcp__system__do", {"command": "volume 40%"}, workdir="C:\\p").level == rules.GREEN
