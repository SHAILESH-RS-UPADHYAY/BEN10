"""Fast laptop commands: what Shailesh says -> the exact Windows action, checked on any OS."""
import pathlib
import sys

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
]


@pytest.mark.parametrize("text,kind,arg", CASES)
def test_match(text, kind, arg):
    a = system.match(text)
    assert a is not None, text
    assert (a.kind, a.arg) == (kind, arg)


@pytest.mark.parametrize("text", ["aaj kya karna hai", "SLIC ka last mail padho aur batao kya likha hai",
                                  "Radar me naye jobs dikhao", "explain how RSI works in trading for beginners please"])
def test_real_questions_go_to_the_brain(text):
    assert system.match(text) is None


def test_commands():
    assert system.commands(system.match("chrome kholo")) == [["cmd", "/c", "start", "", "chrome"]]
    assert system.commands(system.match("downloads kholo")) == [["explorer", "shell:Downloads"]]
    assert system.commands(system.match("projects folder kholo"), workdir="C:\\p") == [["explorer", "C:\\p"]]
    assert system.commands(system.match("lock karo"))[0][0] == "rundll32.exe"
    assert system._keys(system.match("volume 40%")) == [(0xAE, 50), (0xAF, 20)]


def test_guard_lets_the_fast_tool_through():
    assert rules.classify("mcp__system__do", {"command": "volume 40%"}, workdir="C:\\p").level == rules.GREEN
