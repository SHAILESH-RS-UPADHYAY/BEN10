"""Background chores: schedules, catch-up after sleep, failures, quiet hours, the brief, and the guard on chore tools."""
import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import brief  # noqa: E402
import chores  # noqa: E402
import runtime  # noqa: E402
from guard import rules  # noqa: E402

FRI_8AM = dt.datetime(2026, 12, 18, 8, 0)  # a Friday


def test_schedule_parsing():
    assert chores.next_after("every 15m", FRI_8AM) == FRI_8AM + dt.timedelta(minutes=15)
    assert chores.next_after("daily 08:00", FRI_8AM) == FRI_8AM + dt.timedelta(days=1)  # strictly after
    assert chores.next_after("daily 09:30", FRI_8AM) == FRI_8AM.replace(hour=9, minute=30)
    assert chores.next_after("weekdays 07:00", FRI_8AM) == dt.datetime(2026, 12, 21, 7, 0)  # skips the weekend
    assert chores.next_after("weekly sun 11:00", FRI_8AM) == dt.datetime(2026, 12, 20, 11, 0)
    assert chores.next_after("once 2026-12-18 07:00", FRI_8AM) is None
    for bad in ("tomorrow", "daily 25:00", "every 0m", "weekly funday 10:00", "rm -rf /"):
        try:
            chores.parse(bad)
            raise AssertionError(bad)
        except ValueError:
            pass


def test_quiet_hours():
    assert chores.quiet(FRI_8AM.replace(hour=23), "23-7") and chores.quiet(FRI_8AM.replace(hour=3), "23-7")
    assert not chores.quiet(FRI_8AM, "23-7") and not chores.quiet(FRI_8AM, "bad")


def _runner(tmp_path, now, sent):
    clock = {"now": now}
    r = chores.Runner(tmp_path, tmp_path, ask=lambda p: f"answer to {p}", send=lambda t: sent.append(t) or True,
                      clock=lambda: clock["now"])
    return r, clock


def test_runs_due_and_catches_up_once(tmp_path):
    sent = []
    r, clock = _runner(tmp_path, FRI_8AM, sent)
    chores.add(r.db, "ping", "daily 09:00", "ask", "kuch naya?", "always", now=FRI_8AM)
    assert r.tick() == []  # not due yet
    clock["now"] = FRI_8AM.replace(hour=13)  # laptop slept through 9:00, woke 4 hours later
    assert r.tick() == ["answer to kuch naya?"] and sent == ["answer to kuch naya?"]
    assert r.tick() == []  # only one catch-up
    assert chores.get(r.db, "ping").next_run.startswith("2026-12-19T09:00")


def test_she_is_silent_until_he_calls_her(tmp_path, monkeypatch):
    """A job that found something shows a sign. Only what he has set himself, a reminder or an alarm, has a sound."""
    spoken, shown = [], []
    monkeypatch.setattr(chores, "aloud", lambda text, sound="", times=1: spoken.append(text))
    monkeypatch.setitem(chores.BUILTINS, "mail", lambda ctx: ("Interview ka mail: Acme", True))
    monkeypatch.setitem(chores.BUILTINS, "brief", lambda ctx: ("ek lamba brief", True))
    monkeypatch.setitem(chores.BUILTINS, "disk", lambda ctx: ("sab theek", False))
    r = chores.Runner(tmp_path, tmp_path, send=lambda t: True, clock=lambda: FRI_8AM, show=shown.append)
    for name, notify in {"mail": "alert", "disk": "alert", "brief": "always"}.items():
        r.run_one(chores.add(r.db, name, "daily 08:00", "builtin", name, notify, now=FRI_8AM))
    assert shown[0] == "Interview ka mail: Acme" and "Hey Shani, brief sunao" in shown[1] and len(shown) == 2 and spoken == []
    r.run_one(chores.remind(r.db, FRI_8AM, "chai dekhni hai", now=FRI_8AM - dt.timedelta(minutes=10)))
    assert "chai" in spoken[0] and "chai" in shown[2]


def test_old_misses_are_skipped(tmp_path):
    sent = []
    r, clock = _runner(tmp_path, FRI_8AM, sent)
    chores.add(r.db, "ping", "daily 09:00", "ask", "x", "always", now=FRI_8AM)
    clock["now"] = dt.datetime(2026, 12, 21, 8, 0)  # three days later
    assert r.tick() == [] and sent == []
    assert "skipped" in chores.recent_runs(r.db)[0]["result"]


def test_failures_pause_after_five(tmp_path):
    sent = []
    r, clock = _runner(tmp_path, FRI_8AM, sent)
    r.ask = None  # brain off: every run fails
    chores.add(r.db, "q", "every 5m", "ask", "x", "never", now=FRI_8AM)
    for i in range(1, 6):
        clock["now"] = FRI_8AM + dt.timedelta(minutes=5 * i)
        r.tick()
    ch = chores.get(r.db, "q")
    assert ch.status == "paused" and ch.fails == 5 and len(sent) == 1  # one ping even with notify=never
    assert chores.set_status(r.db, "q", "active", now=clock["now"]) and chores.get(r.db, "q").fails == 0


def test_quiet_hour_pings_wait_for_the_brief(tmp_path, monkeypatch):
    sent = []
    r, clock = _runner(tmp_path, FRI_8AM.replace(hour=2), sent)
    monkeypatch.setitem(chores.BUILTINS, "disk", lambda ctx: ("Disk C: 3 GB khaali - kam hai", True))
    chores.add(r.db, "disk", "every 30m", "builtin", "disk", "alert", now=clock["now"])
    clock["now"] += dt.timedelta(minutes=30)
    r.tick()
    assert sent == [] and chores.take_held(tmp_path)[0]["text"].startswith("disk: Disk C")


def test_validation(tmp_path):
    db = tmp_path / "c.db"
    for args in (("Bad Name!", "daily 08:00", "fast", "x"), ("a", "daily 08:00", "shell", "x"),
                 ("a", "daily 08:00", "builtin", "format_c"), ("a", "once 2020-01-01 00:00", "fast", "x")):
        try:
            chores.add(db, *args, now=FRI_8AM)
            raise AssertionError(args)
        except ValueError:
            pass
    assert chores.seed(db, now=FRI_8AM) == ["brief", "disk", "battery", "git", "downloads", "mail", "usage", "market", "proposals", "about", "leads", "outreach", "dues", "day", "coach", "sites", "library"]
    assert chores.seed(db, now=FRI_8AM) == []  # seeding twice adds nothing


def test_git_check(tmp_path):
    import subprocess

    repo = tmp_path / "work" / "proj"
    repo.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "a.txt").write_text("x")
    text, alert = chores.check_git(chores.Ctx(tmp_path, tmp_path / "work", {}, FRI_8AM))
    assert "proj (1 file badli)" in text and not alert  # dirty, but nothing unpushed


def test_open_tasks_order():
    rows = [{"title": "later", "due": "2026-12-30"}, {"title": "done", "today": "2026-12-18", "done": 1},
            {"title": "late p3", "due": "2026-12-10", "priority": 3}, {"title": "must", "today": "2026-12-18", "priority": 1},
            {"title": "due today", "due": "2026-12-18"}]
    assert [t["title"] for t in brief.open_tasks(rows, "2026-12-18")] == ["must", "due today", "late p3"]


def test_brief_builds_from_parts(tmp_path, monkeypatch):
    monkeypatch.setattr(brief, "SECTIONS", [("a", lambda now: "Aaj ke kaam 2: x, y."), ("b", lambda now: 1 / 0),
                                            ("c", lambda now: None)])
    monkeypatch.setattr(chores, "check_disk", lambda ctx: ("Disk ok", False))
    monkeypatch.setattr(chores, "check_battery", lambda ctx: ("Battery 15% - charger laga lo", True))
    monkeypatch.setattr(chores, "check_git", lambda ctx: ("Git: sab saaf", False))
    chores.hold(tmp_path, "disk: kam hai", FRI_8AM)
    text = brief.today(tmp_path, tmp_path, now=FRI_8AM)
    assert text.splitlines()[0] == "Good morning Shailesh. Aaj Shukravaar, 18 Dec."
    assert "Aaj ke kaam 2" in text and "Raat ki khabar: disk: kam hai" in text and "Battery 15%" in text
    assert "Disk ok" not in text and "Git" not in text
    assert (tmp_path / "briefs" / "2026-12-18.md").exists()
    assert brief.today(tmp_path, tmp_path, now=FRI_8AM) == text  # second ask reads the saved one


def test_guard_and_runtime_know_chores(tmp_path):
    assert rules.classify("mcp__chores__list_chores", {}).level == rules.GREEN
    assert rules.classify("mcp__chores__brief_today", {}).level == rules.GREEN
    for t in ("add_chore", "pause_chore", "remove_chore"):
        assert rules.classify(f"mcp__chores__{t}", {}).level == rules.YELLOW
        assert rules.classify(f"mcp__chores__{t}", {}, tainted=True).level == rules.RED  # after reading a web page: PIN
    import json

    full = json.loads(runtime.write(tmp_path)["mcp_full"].read_text())["mcpServers"]
    assert full["chores"]["args"][-1] == "mcp"
