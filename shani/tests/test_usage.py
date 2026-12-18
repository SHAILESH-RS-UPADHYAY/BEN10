"""Claude usage per account: status line snapshots, transcript tokens, advice that never switches, the usage chore."""
import datetime as dt
import io
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import usage  # noqa: E402
from guard import rules  # noqa: E402

NOW = time.time()


def payload(five, week, five_reset=NOW + 3600, week_reset=NOW + 86400 * 3):
    return {"model": {"display_name": "Opus"}, "context_window": {"used_percentage": 12},
            "cost": {"total_cost_usd": 0.4},
            "rate_limits": {"five_hour": {"used_percentage": five, "resets_at": five_reset},
                            "seven_day": {"used_percentage": week, "resets_at": week_reset}}}


def test_snapshot_and_line(tmp_path):
    snap = usage.snapshot(payload(23.5, 41.2), "pro1", tmp_path)
    assert snap["five_hour"]["pct"] == 23.5 and snap["seven_day"]["pct"] == 41.2
    text = usage.line(snap)
    assert text.startswith("pro1 · 5h 24% (reset ") and "7d 41%" in text and "ctx 12%" in text
    again = usage.snapshot({"model": {"display_name": "Opus"}}, "pro1", tmp_path)  # early reply without rate_limits
    assert again["five_hour"]["pct"] == 23.5


def test_statusline_cli_never_crashes(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(usage, "DATA", tmp_path)
    monkeypatch.setattr(usage, "snapshot", lambda p, name: 1 / 0)
    monkeypatch.setattr(sys, "stdin", io.StringIO("not json"))
    assert usage._cli(["statusline", "--account", "pro2"]) == 0
    assert capsys.readouterr().out.strip() == "pro2"


def _transcript(folder, rows):
    f = folder / "projects" / "proj" / "s.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")


def test_tokens_by_day_counts_each_reply_once(tmp_path):
    ts = dt.datetime.now().astimezone().isoformat()
    reply = {"timestamp": ts, "requestId": "r1", "message": {"id": "m1", "usage": {
        "input_tokens": 10, "output_tokens": 100, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 1000}}}
    other = {"timestamp": ts, "requestId": "r2", "message": {"id": "m2", "usage": {"input_tokens": 1, "output_tokens": 2}}}
    _transcript(tmp_path, [reply, reply, other, {"type": "user", "message": {"content": "hi"}}, {"broken": True}])
    days = usage.tokens_by_day(tmp_path, 7)
    [d] = days.values()
    assert d["output_tokens"] == 102 and d["cache_read_input_tokens"] == 1000 and d["messages"] == 2


def test_summary_and_advice(tmp_path):
    for name, cfg, company in (("pro1", tmp_path / "c1", False), ("pro2", tmp_path / "c2", False), ("work", tmp_path / "cw", True)):
        usage.add(name, str(cfg), company=company, data=tmp_path)
    usage.snapshot(payload(92, 60), "pro1", tmp_path)
    usage.snapshot(payload(10, 20), "pro2", tmp_path)
    usage.snapshot(payload(5, 5), "work", tmp_path)
    rows = usage.summary(tmp_path)
    assert [r["account"] for r in rows] == ["pro1", "pro2", "work"] and rows[2]["company"]
    tip = usage.advice(rows)
    assert tip.startswith("Claude: pro1 ki 5 ghante limit 92%") and "pro2 me jagah hai" in tip and "work" not in tip
    assert usage.brief_line(rows) == "Claude ka hafte ka use: pro1 60%, pro2 20%."
    usage.snapshot(payload(99, 99, five_reset=NOW - 10, week_reset=NOW - 10), "pro2", tmp_path)  # windows already reset
    rows = usage.summary(tmp_path)
    assert rows[1]["five_hour"]["pct"] == 0.0


def test_install_keeps_an_existing_status_line(tmp_path):
    usage.add("pro1", str(tmp_path / "c1"), data=tmp_path)
    assert "added" in usage.install("pro1", tmp_path)
    cfg = json.loads((tmp_path / "c1" / "settings.json").read_text())
    assert "statusline --account pro1" in cfg["statusLine"]["command"]
    (tmp_path / "c1" / "settings.json").write_text(json.dumps({"statusLine": {"type": "command", "command": "mine"}}))
    assert "not changed" in usage.install("pro1", tmp_path)
    assert json.loads((tmp_path / "c1" / "settings.json").read_text())["statusLine"]["command"] == "mine"


def test_usage_chore_pings_once(tmp_path):
    data = tmp_path
    usage.add("pro1", str(tmp_path / "c1"), data=data / "usage")
    usage.add("pro2", str(tmp_path / "c2"), data=data / "usage")
    usage.snapshot(payload(90, 30), "pro1", data / "usage")
    usage.snapshot(payload(5, 10), "pro2", data / "usage")
    ctx = chores.Ctx(data, tmp_path, {}, dt.datetime.now())
    text, alert = chores.check_usage(ctx)
    assert alert and "pro2 me jagah" in text
    assert chores.check_usage(ctx)[1] is False  # same news, no second ping


def test_guard_knows_usage():
    assert rules.classify("mcp__chores__claude_usage", {}).level == rules.GREEN
