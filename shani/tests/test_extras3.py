"""Calendar (iCal) and Drive sources, and the sandbox."""
import datetime as dt
import pathlib
import sys
import zipfile
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import runtime  # noqa: E402
import sandbox  # noqa: E402
import sources  # noqa: E402
from guard import rules  # noqa: E402

IST = ZoneInfo("Asia/Kolkata")
ICS = """BEGIN:VCALENDAR
BEGIN:VEVENT
DTSTART:20261219T043000Z
DTEND:20261219T050000Z
SUMMARY:Interview\\, Acme
LOCATION:Google Meet
END:VEVENT
BEGIN:VEVENT
DTSTART;TZID=Asia/Kolkata:20261201T090000
DTEND;TZID=Asia/Kolkata:20261201T091500
SUMMARY:Standup
RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;UNTIL=20261231T000000Z
EXDATE;TZID=Asia/Kolkata:20261222T090000
END:VEVENT
BEGIN:VEVENT
DTSTART;VALUE=DATE:20261219
SUMMARY:Maa ka birthday
END:VEVENT
BEGIN:VEVENT
DTSTART:20261219T100000Z
SUMMARY:Cancelled call
STATUS:CANCELLED
END:VEVENT
BEGIN:VEVENT
DTSTART:20261201T060000Z
SUMMARY:Gym
RRULE:FREQ=DAILY;INTERVAL=2;COUNT=5
END:VEVENT
END:VCALENDAR
"""


def _day(y, m, d):
    start = dt.datetime(y, m, d, tzinfo=IST)
    return sources.events_between(sources.parse_ics(ICS, IST), start, start + dt.timedelta(days=1))


def test_calendar_day():
    sat = _day(2026, 12, 19)  # Saturday: no standup
    assert [e["title"] for e in sat] == ["Maa ka birthday", "Interview, Acme"]
    assert sat[1]["start"].hour == 10 and sat[1]["where"] == "Google Meet"  # 04:30 UTC = 10:00 IST
    assert "pura din Maa ka birthday" in sources.say_events(sat)


def test_recurring_rules():
    assert [e["title"] for e in _day(2026, 12, 21)] == ["Standup"]  # Monday
    assert _day(2026, 12, 22) == []  # EXDATE
    assert _day(2027, 1, 4) == []  # after UNTIL
    gym = [d for d in range(1, 15) if any(e["title"] == "Gym" for e in _day(2026, 12, d))]
    assert gym == [1, 3, 5, 7, 9]  # every 2 days, 5 times


def test_calendar_needs_the_address(monkeypatch):
    monkeypatch.setattr(sys.modules["config"], "secret", lambda name, default=None: None)
    try:
        sources.calendar()
        raise AssertionError("should ask for the address")
    except RuntimeError as e:
        assert "iCal" in str(e)
    monkeypatch.setattr(sys.modules["config"], "secret", lambda name, default=None: "https://cal.example/x.ics")
    evs = sources.calendar(1, fetch=lambda url: ICS, now=dt.datetime(2026, 12, 19, 8, 0, tzinfo=IST))
    assert len(evs) == 2


def test_drive_search(tmp_path):
    (tmp_path / "Resume").mkdir()
    (tmp_path / "Resume" / "Shailesh_Resume_2026.pdf").write_bytes(b"%PDF")
    (tmp_path / "notes.md").write_text("Offer letter from Acme: joining on 5 Jan", encoding="utf-8")
    with zipfile.ZipFile(tmp_path / "plan.docx", "w") as z:
        z.writestr("word/document.xml", "<w:t>Resume tips and the offer checklist</w:t>")
    (tmp_path / "~$temp.docx").write_text("lock", encoding="utf-8")
    hits = sources.drive_search("resume", root=tmp_path)
    assert hits[0]["path"].endswith("Shailesh_Resume_2026.pdf") and any(h["path"] == "plan.docx" for h in hits)
    offer = sources.drive_search("offer letter", root=tmp_path)
    assert offer[0]["path"] == "notes.md" and "joining on 5 Jan" in offer[0]["snippet"]
    assert sources.drive_search("", root=tmp_path) == []


def test_sandbox_command_is_locked_down(tmp_path):
    cmd = sandbox.command("python x.py", tmp_path, "python:3.13-slim", "box1", 60, network=False)
    joined = " ".join(cmd)
    for flag in ("--network none", "--read-only", "--cap-drop ALL", "no-new-privileges", "--memory 1g", "--rm"):
        assert flag in joined
    assert f"{tmp_path}:/work" in joined and "timeout 60 python x.py" in cmd[-1]


def test_sandbox_run_with_a_fake_docker(tmp_path):
    seen = {}

    class R:
        returncode, stdout, stderr = 0, "4\n", ""

    def runner(cmd, **kw):
        work = pathlib.Path(cmd[cmd.index("-v") + 1].rsplit(":/work", 1)[0])
        seen["files"] = sorted(p.name for p in work.iterdir())
        (work / "out.txt").write_text("made", encoding="utf-8")
        return R()

    r = sandbox.run("python a.py", {"a.py": "print(2+2)"}, runner=runner)
    assert r["ok"] and r["output"].strip() == "4" and r["files_made"] == ["out.txt"] and seen["files"] == ["a.py"]
    assert not sandbox.run("x", {"../escape.py": "x"}, runner=runner)["ok"]
    assert "image" in sandbox.run("x", image="ubuntu:latest", runner=runner)["error"]


def test_guard_and_runtime(tmp_path):
    for t in ("mcp__links__calendar_events", "mcp__links__drive_search", "mcp__sandbox__sandbox_run"):
        assert rules.classify(t, {}).level == rules.GREEN and rules.reads_outside(t)
    import json

    assert "sandbox" in json.loads(runtime.write(tmp_path)["mcp_full"].read_text())["mcpServers"]
