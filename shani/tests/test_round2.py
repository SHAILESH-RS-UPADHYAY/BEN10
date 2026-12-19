"""Round 2 from openjarvis: night suggestions approved in the morning, and the idle session reset."""
import datetime as dt
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import proposals  # noqa: E402
from brain import Brain  # noqa: E402

NIGHT = dt.datetime(2026, 12, 19, 22, 30)
TOMORROW = dt.date(2026, 12, 20)
FAKE = [sys.executable, str(pathlib.Path(__file__).resolve().parent / "fakes" / "fake_claude.py")]


def _build(tmp_path, **over):
    src = {"tasks": lambda: [{"title": "Resume update", "due": "2026-12-17"}], "parked": lambda: [{}, {}],
           "check_git": lambda ctx: ("Git: Push baaki: radar (1 commit push baaki)", True),
           "check_disk": lambda ctx: ("Disk ok", False), "check_downloads": lambda ctx: ("Downloads ok", False), **over}
    return proposals.build(chores.Ctx(tmp_path, tmp_path, {}, NIGHT), sources=src)


def test_build_and_brief_line(tmp_path):
    items = _build(tmp_path)
    assert [i["n"] for i in items] == [1, 2, 3]
    assert "Resume update" in items[0]["text"] and "2 job" in items[1]["text"] and "radar" in items[2]["text"]
    line = proposals.brief_line(tmp_path, TOMORROW)
    assert line.startswith("Kal raat ke sujhaav: 1) Shiori") and "sujhaav 1 karo" in line
    assert proposals.brief_line(tmp_path, TOMORROW + dt.timedelta(days=1)) is None  # expires


def test_pick_marks_done(tmp_path):
    _build(tmp_path)
    assert proposals.pick(tmp_path, "Sujhaav 2 karo", TOMORROW)["action"].startswith("radar_needs_you")
    assert proposals.pick(tmp_path, "sujhaav 2 karo", TOMORROW) is None  # already done
    assert [i["n"] for i in proposals.current(tmp_path, TOMORROW)] == [1, 3]
    assert proposals.pick(tmp_path, "proposal 9", TOMORROW) is None
    assert proposals.pick(tmp_path, "chrome kholo", TOMORROW) is None


def test_a_broken_source_is_skipped(tmp_path):
    items = _build(tmp_path, tasks=lambda: 1 / 0, parked=lambda: [])
    assert len(items) == 1 and "radar" in items[0]["text"]


def test_idle_session_resets(tmp_path):
    state = tmp_path / "s.json"
    b = Brain(FAKE, str(tmp_path), state, idle_reset_h=8)
    b.ask_text("hi")
    assert json.loads(state.read_text())["session_id"] == "sess-new" and not b.expired()
    st = json.loads(state.read_text())
    st["used"] = time.time() - 9 * 3600
    state.write_text(json.dumps(st))
    assert b.expired()
    b.ask_text("subah")  # starts fresh: no --resume of the old session
    assert "--resume" not in b.proc.args
    b.close()
    assert not Brain(FAKE, str(tmp_path), state, idle_reset_h=0).expired()
