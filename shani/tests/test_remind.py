"""Reminders by voice: the time and the words are found without the model, kept as a chore, spoken when due."""
import datetime
import pathlib
import sys
import threading
import time

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import remind  # noqa: E402

NOW = datetime.datetime(2026, 12, 23, 14, 10, 20)


@pytest.mark.parametrize("text,when,what", [
    ("दस मिनट बाद याद दिलाना कि चाय देखनी है", "2026-12-23 14:20:20", "चाय देखनी है"),
    ("मुझे 2 घंटे बाद याद दिलाना कि राहुल को कॉल करना है", "2026-12-23 16:10:20", "राहुल को कॉल करना है"),
    ("डेढ़ घंटे बाद याद दिलाना खाना", "2026-12-23 15:40:20", "खाना"),
    ("20 minute ka timer lagao", "2026-12-23 14:30:20", "Time ho gaya."),
    ("सुबह 7 बजे का अलार्म लगाओ", "2026-12-24 07:00:00", "Alarm."),
    ("kal 5 baje ka alarm lagao", "2026-12-24 05:00:00", "Alarm."),
    ("kal subah 9 baje yaad dilana interview hai", "2026-12-24 09:00:00", "interview hai"),
    ("kal 5 baje yaad dilana ki resume bhejna hai", "2026-12-24 17:00:00", "resume bhejna hai"),
    ("साढ़े 5 बजे याद दिला देना मीटिंग है", "2026-12-23 17:30:00", "मीटिंग है"),
    ("raat 2 baje yaad dilana server dekhna hai", "2026-12-24 02:00:00", "server dekhna hai"),
    ("raat ko 10:30 baje yaad dilana dawai", "2026-12-23 22:30:00", "dawai"),
    ("ढाई बजे याद दिलाना कि बैंक जाना है", "2026-12-23 14:30:00", "बैंक जाना है"),
    ("kal 9:30 pe yaad dilana standup", "2026-12-24 09:30:00", "standup"),
    ("kal 9.30 baje subah yaad dilana standup", "2026-12-24 09:30:00", "standup"),
    ("10 minute baad yaad dilana ki gas band karni hai", "2026-12-23 14:20:20", "gas band karni hai"),
    ("10 minute baad yaad dilana ki 5 baje meeting hai", "2026-12-23 14:20:20", "5 baje meeting hai"),
    ("शाम 4 बजे याद दिलाना कि 2 घंटे पढ़ना है", "2026-12-23 16:00:00", "2 घंटे पढ़ना है"),
])
def test_parse(text, when, what):
    assert remind.parse(text, NOW) == (datetime.datetime.fromisoformat(when), what)


@pytest.mark.parametrize("text", ["yaad rakhna mujhe chai pasand hai", "alarm kaise kaam karta hai", "10 minute baad niklenge",
                                  "timer 0 minute", "25 baje ka alarm", "7 baje ka alarm band karo", "9 baje ka alarm laga hai kya",
                                  "सोमवार को 9 बजे याद दिलाना", "roz subah 8 baje yaad dilana dawai", "25 दिसंबर को 9 बजे याद दिलाना",
                                  "har 2 ghante baad yaad dilana paani", "9 baje yaad dilana aur 10 baje bhi",
                                  "2 ghante 30 minute baad yaad dilana", "kya yaad dilana tha 5 baje"])
def test_not_a_reminder_or_one_for_the_brain(text):
    assert remind.parse(text, NOW) is None


def test_tomorrow_said_after_midnight_is_the_coming_morning():
    late = NOW.replace(hour=1)
    assert remind.parse("kal subah 9 baje yaad dilana standup", late)[0] == NOW.replace(hour=9, minute=0, second=0)
    assert remind.when_said(NOW.replace(hour=9, minute=0, second=0), late) == "aaj 9:00 AM"


def test_reminder_rings_once_even_in_quiet_hours(tmp_path, monkeypatch):
    spoken, sent = [], []
    monkeypatch.setattr(chores, "aloud", lambda text, sound="", times=1: spoken.append(text))
    clock = [NOW.replace(hour=23, minute=30)]
    r = chores.Runner(tmp_path, tmp_path, send=lambda t: sent.append(t) or True, clock=lambda: clock[0])
    when, what = remind.parse("10 minute baad yaad dilana dawai", clock[0])
    chores.remind(r.db, when, what, clock[0])
    chores.remind(r.db, when, "Time ho gaya.", clock[0])  # two at the same second
    assert r.tick() == []
    clock[0] = when + datetime.timedelta(seconds=5)
    r.tick()
    assert sorted(spoken) == sorted(sent) == ["Time ho gaya.", "Yaad dila rahi hoon: dawai"]
    assert r.tick() == [] and chores.all_chores(r.db) == [] and len(chores.recent_runs(r.db)) == 2


def test_alarm_says_the_time_and_an_hourly_one_sleeps_at_night(tmp_path, monkeypatch):
    spoken, sent = [], []
    monkeypatch.setattr(chores, "aloud", lambda text, sound="", times=1: spoken.append((text, times)))
    clock = [NOW.replace(hour=23, minute=0, second=0)]
    r = chores.Runner(tmp_path, tmp_path, send=lambda t: sent.append(t) or True, clock=lambda: clock[0])
    chores.remind(r.db, *remind.parse("subah 7 baje ka alarm", clock[0]), clock[0])
    chores.add(r.db, "paani", "every 1h", "say", "paani pi lo", "always", clock[0])
    clock[0] = NOW.replace(hour=2) + datetime.timedelta(days=1)
    r.tick()
    assert spoken == sent == [] and chores.take_held(tmp_path) == []
    clock[0] = NOW.replace(hour=7, minute=0, second=5) + datetime.timedelta(days=1)
    r.tick()
    assert ("Alarm. Subah ke 7 baje hain.", 5) in spoken


def test_stop_ends_a_ringing_alarm(monkeypatch):
    import voice

    said, started = [], threading.Event()

    def sound(name):
        started.set()
        return chores._hush.wait(5)

    monkeypatch.setattr(voice, "say", said.append)
    monkeypatch.setattr(chores, "_sound", sound)
    assert not chores.hush()
    chores.aloud("Alarm. Subah ke 7 baje hain.", "Alarm01.wav", 5)
    assert started.wait(5) and chores.hush()
    time.sleep(.1)
    assert said == [] and not chores.hush()


def test_when_said():
    said = [remind.when_said(NOW + datetime.timedelta(seconds=s), NOW) for s in (30, 600, 3 * 3600, 86400, 2 * 86400)]
    assert said == ["30 second me", "10 minute me", "aaj 5:10 PM", "kal 2:10 PM", "parso 2:10 PM"]


def test_a_reminder_from_yesterday_is_still_said_and_an_old_alarm_is_not(tmp_path, monkeypatch):
    spoken = []
    monkeypatch.setattr(chores, "aloud", lambda text, sound="", times=1: spoken.append(text))
    clock = [NOW.replace(hour=21, minute=0, second=0)]
    r = chores.Runner(tmp_path, tmp_path, send=lambda t: True, clock=lambda: clock[0])
    chores.remind(r.db, NOW.replace(hour=22, minute=0, second=0), "form bharna hai", clock[0])
    chores.remind(r.db, NOW.replace(hour=22, minute=0, second=0), "Alarm.", clock[0])
    clock[0] += datetime.timedelta(hours=16)
    r.tick()
    assert spoken == ["Laptop band tha, ye 23 Dec 22:00 pe yaad dilana tha: form bharna hai"]


def test_two_at_once_are_spoken_one_after_the_other(monkeypatch):
    import voice

    log = []

    def slow(text, stop):
        log.append(f"start {text}")
        time.sleep(.05)
        log.append(f"end {text}")

    monkeypatch.setattr(voice, "say", slow)
    before = threading.active_count()
    chores.aloud("ek")
    chores.aloud("do")
    while threading.active_count() > before:
        time.sleep(.01)
    assert [x.split()[0] for x in log] == ["start", "end", "start", "end"]
