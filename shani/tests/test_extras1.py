"""Local model fallback, the savings ledger and the spoken brief."""
import datetime as dt
import json
import pathlib
import sys

import httpx

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import local  # noqa: E402
import savings  # noqa: E402
from guard import rules  # noqa: E402


def test_wants_local():
    assert local.wants_local("offline: kal ka plan?") == (True, "kal ka plan?")
    assert local.wants_local("Local se batao, 2+2") == (True, "batao, 2+2")
    assert local.wants_local("ऑफलाइन में भारत की राजधानी क्या है") == (True, "भारत की राजधानी क्या है")
    assert local.wants_local("chrome kholo")[0] is False


def test_available_and_ask():
    tags = lambda url, timeout: httpx.Response(200, json={"models": [{"name": local.MODEL}]})  # noqa: E731
    assert local.available(get=tags)
    assert not local.available(get=lambda url, timeout: (_ for _ in ()).throw(httpx.ConnectError("down")))
    seen = {}

    def post(url, timeout, json):
        seen.update(url=url, body=json)
        return httpx.Response(200, json={"message": {"content": "Haan, 4."}, "prompt_eval_count": 50, "eval_count": 7},
                              request=httpx.Request("POST", url))

    reply, used = local.ask("2+2?", post=post)
    assert reply == "(offline) Haan, 4." and used == {"input": 50, "output": 7}
    assert seen["url"].endswith("/api/chat") and seen["body"]["stream"] is False and seen["body"]["messages"][1]["content"] == "2+2?"


def test_savings_ledger(tmp_path):
    day = dt.date(2026, 12, 19)
    savings.record(tmp_path, "fast", day=day)
    savings.record(tmp_path, "fast", day=day)
    savings.record(tmp_path, "local", {"input": 1000, "output": 200}, day=day)
    savings.record(tmp_path, "fast", day=day - dt.timedelta(days=40))  # outside the window
    s = savings.summary(tmp_path, 30, today=day)
    assert s["calls_saved"] == 3 and s["by_kind"]["fast"]["count"] == 2
    assert s["input_tokens"] == 7000 and s["output_tokens"] == 500
    assert s["usd_estimate"] == round(7000 / 1e6 * 5 + 500 / 1e6 * 25, 2)
    assert "3 Claude calls bachayi" in savings.line(s)
    assert savings.line(savings.summary(tmp_path / "none", 7)) is None


def test_brief_is_spoken_outside_quiet_hours(tmp_path, monkeypatch):
    import brief

    monkeypatch.setattr(brief, "build", lambda ctx: "Good morning Shailesh.")
    said = []
    text, alert = chores.check_brief(chores.Ctx(tmp_path, tmp_path, {}, dt.datetime(2026, 12, 19, 8, 0)), speak=said.append)
    assert alert and said == ["Good morning Shailesh."]
    said.clear()
    chores.check_brief(chores.Ctx(tmp_path, tmp_path, {}, dt.datetime(2026, 12, 19, 23, 30)), speak=said.append)
    assert said == []
    assert json.loads((tmp_path / "savings.json").read_text())["2026-12-19"]["brief"]["count"] == 2


def test_guard_knows_savings():
    assert rules.classify("mcp__chores__savings_summary", {}).level == rules.GREEN
