"""Trading analysis without the network: indicators, an honest backtest, alert rules, the market chore, the guard."""
import datetime as dt
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import chores  # noqa: E402
import market  # noqa: E402
import runtime  # noqa: E402
from guard import rules  # noqa: E402
from links import rsi as rsi_last  # noqa: E402

DATES = [(dt.date(2025, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(400)]


def test_indicators_match_the_single_value_versions():
    xs = [100 + 10 * math.sin(i / 7) + i * 0.1 for i in range(120)]
    assert market.sma_series(xs, 20)[18] is None and abs(market.sma_series(xs, 20)[-1] - sum(xs[-20:]) / 20) < 1e-9
    assert round(market.rsi_series(xs)[-1], 1) == rsi_last(xs)
    assert market.rsi_series(xs[:10]) == [None] * 10


def test_backtest_is_honest_on_a_steady_rise():
    up = [100 * 1.001 ** i for i in range(300)]
    r = market.backtest(up, DATES[:300], "sma")
    # a steady rise never crosses after the start: at most one trade, and buy-and-hold is shown beside it
    assert r["trades"] <= 1 and r["buy_hold_pct"] > 30 and r["max_drawdown_pct"] == 0
    assert r["total_return_pct"] <= r["buy_hold_pct"] and "guarantee" in r["note"]


def test_backtest_costs_and_next_day_execution():
    wave = [100 + 20 * math.sin(i / 15) for i in range(400)]
    free = market.backtest(wave, DATES, "sma", cost=0)
    paid = market.backtest(wave, DATES, "sma", cost=0.001)
    assert paid["trades"] == free["trades"] > 3 and paid["total_return_pct"] < free["total_return_pct"]
    sig = market.signals(wave, "sma")
    first_buy = sig.index(1)
    assert paid["last_trades"] and (free["last_trades"][0]["buy"] > DATES[first_buy] or len(free["last_trades"]) == 5)
    assert -100 < paid["max_drawdown_pct"] < 0
    rsi = market.backtest(wave, DATES, "rsi")
    assert rsi["strategy"] == "rsi" and rsi["win_rate_pct"] is None or 0 <= rsi["win_rate_pct"] <= 100
    for bad in (([1.0] * 10, DATES[:10], "sma"), (wave, DATES, "macd")):
        try:
            market.backtest(*bad)
            raise AssertionError(bad)
        except ValueError:
            pass


def test_alert_rules():
    a = market.parse("reliance RSI < 30")
    assert a["rule"] == "RELIANCE rsi < 30"
    assert market.evaluate(a, [100 - i for i in range(40)])[0]  # falling every day: RSI near 0
    assert not market.evaluate(market.parse("TCS price > 4000"), [3900.0] * 5)[0]
    assert market.evaluate(market.parse("^NSEI change < -1.5"), [1.0, 2.0], change_pct=-2.0)[0]
    cross = [10.0] * 210 + [9.0] * 5 + [30.0]  # one big jump: price crosses above its 200-day average today
    assert market.evaluate(market.parse("X price cross_above sma200"), cross)[0]
    assert not market.evaluate(market.parse("X price cross_above sma200"), cross[:-1] + [9.5])[0]
    for bad in ("buy RELIANCE", "TCS price < lots", "TCS volume > 10"):
        try:
            market.parse(bad)
            raise AssertionError(bad)
        except ValueError:
            pass


def test_alerts_fire_once_a_day(tmp_path):
    store = market.Alerts(tmp_path / "alerts.json")
    a = store.add("RELIANCE price > 100")
    assert store.add("reliance price > 100")["id"] == a["id"]  # no duplicate
    hist = lambda sym: ([90.0, 120.0], 1.0)  # noqa: E731
    day = dt.date(2026, 12, 18)
    assert store.check(hist, day) == ["Alert: RELIANCE price > 100 (price 120.00)"]
    assert store.check(hist, day) == []
    assert store.check(hist, day + dt.timedelta(days=1))
    assert store.remove(a["id"]) and store.load() == []


def test_market_chore_only_in_market_hours(tmp_path):
    market.Alerts(tmp_path / "alerts.json").add("TCS price > 10")
    hist = lambda sym: ([5.0, 20.0], 0.5)  # noqa: E731
    sat = chores.Ctx(tmp_path, tmp_path, {}, dt.datetime(2026, 12, 19, 11, 0))
    assert chores.check_market(sat, history=hist) == ("Market band hai", False)
    eve = chores.Ctx(tmp_path, tmp_path, {}, dt.datetime(2026, 12, 18, 16, 0))
    assert chores.check_market(eve, history=hist)[1] is False
    open_ = chores.Ctx(tmp_path, tmp_path, {}, dt.datetime(2026, 12, 18, 11, 0))
    text, alert = chores.check_market(open_, history=hist)
    assert alert and "TCS price > 10" in text


def test_guard_and_kite(tmp_path, monkeypatch):
    for t in ("market_backtest", "alert_add", "alert_list"):
        assert rules.classify(f"mcp__links__{t}", {}).level == rules.GREEN
    for t in ("place_order", "modify_order", "cancel_order"):  # even if Kite ever offered them
        assert rules.classify(f"mcp__kite__{t}", {}).level == rules.NEVER
    monkeypatch.setenv("SHANI_KITE", "1")
    import json

    full = json.loads(runtime.write(tmp_path)["mcp_full"].read_text())["mcpServers"]
    assert full["kite"]["url"] == "https://mcp.kite.trade/mcp"
