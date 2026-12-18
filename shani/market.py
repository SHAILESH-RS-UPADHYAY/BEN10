"""Market maths for Shani: backtests and price alerts. Analysis only.

No broker is connected and nothing here can place an order: Shani never trades real money (Shailesh's rule). The
numbers are meant to be honest, so the backtest
  * acts on the next day's close after a signal (no peeking at the day it decides on),
  * takes a cost off every buy and sell (default 0.1% a side for brokerage, STT and slippage),
  * always shows buy-and-hold of the same stock beside it, and the worst fall from a peak (max drawdown).
Past results don't promise anything; say so when you report them.

Alerts are plain rules, checked every 15 minutes while NSE is open (the "market" chore) and sent to the phone once a day:
    RELIANCE rsi < 30            TCS price > 4000            ^NSEI change < -1.5
    INFY sma50 cross_above sma200                            HDFCBANK price cross_below sma200
"""
import datetime
import json
import pathlib
import re

COST = 0.001  # one side: brokerage + STT + slippage, roughly
METRICS = ("price", "rsi", "change", "sma20", "sma50", "sma200")
OPS = ("<", ">", "cross_above", "cross_below")


def sma_series(xs: list[float], n: int) -> list[float | None]:
    out, run = [], 0.0
    for i, x in enumerate(xs):
        run += x
        if i >= n:
            run -= xs[i - n]
        out.append(run / n if i >= n - 1 else None)
    return out


def rsi_series(xs: list[float], n: int = 14) -> list[float | None]:
    """Wilder's RSI for every day (None until there are n changes), the same numbers charting sites show."""
    out: list[float | None] = [None] * len(xs)
    if len(xs) <= n:
        return out
    d = [b - a for a, b in zip(xs, xs[1:], strict=False)]
    up, dn = sum(max(x, 0) for x in d[:n]) / n, sum(max(-x, 0) for x in d[:n]) / n
    out[n] = 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)
    for i, x in enumerate(d[n:], start=n + 1):
        up, dn = (up * (n - 1) + max(x, 0)) / n, (dn * (n - 1) + max(-x, 0)) / n
        out[i] = 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)
    return out


def signals(closes: list[float], strategy: str, fast: int = 20, slow: int = 50, low: float = 30, high: float = 70) -> list[int]:
    """+1 buy, -1 sell, 0 nothing, decided on each day's close."""
    sig = [0] * len(closes)
    if strategy == "sma":
        f, s = sma_series(closes, fast), sma_series(closes, slow)
        for i in range(1, len(closes)):
            if None in (f[i - 1], s[i - 1], f[i], s[i]):
                continue
            if f[i - 1] <= s[i - 1] and f[i] > s[i]:
                sig[i] = 1
            elif f[i - 1] >= s[i - 1] and f[i] < s[i]:
                sig[i] = -1
    elif strategy == "rsi":
        r = rsi_series(closes)
        for i in range(1, len(closes)):
            if r[i - 1] is None or r[i] is None:
                continue
            if r[i - 1] >= low > r[i]:
                sig[i] = 1
            elif r[i - 1] <= high < r[i]:
                sig[i] = -1
    else:
        raise ValueError("strategy: sma | rsi")
    return sig


def backtest(closes: list[float], dates: list[str], strategy: str = "sma", cost: float = COST, **kw) -> dict:
    """Long only, all in or all out. A signal on day i is acted on at day i+1's close."""
    if len(closes) < 60 or len(closes) != len(dates):
        raise ValueError("kam se kam 60 din ka data chahiye")
    sig = signals(closes, strategy, **kw)
    cash, qty, entry, trades, curve = 1.0, 0.0, None, [], []
    for i in range(len(closes)):
        px = closes[i]
        act = sig[i - 1] if i else 0
        if act == 1 and qty == 0:
            qty, cash, entry = cash * (1 - cost) / px, 0.0, (dates[i], px)
        elif act == -1 and qty > 0:
            cash, qty = qty * px * (1 - cost), 0.0
            trades.append({"buy": entry[0], "at": round(entry[1], 2), "sell": dates[i], "out": round(px, 2),
                           "pct": round((px * (1 - cost) ** 2 / entry[1] - 1) * 100, 2)})
            entry = None
        curve.append(cash + qty * px)
    if entry:  # still holding at the end: count it at the last close
        trades.append({"buy": entry[0], "at": round(entry[1], 2), "sell": "open", "out": round(closes[-1], 2),
                       "pct": round((closes[-1] * (1 - cost) ** 2 / entry[1] - 1) * 100, 2)})
    peak, worst = curve[0], 0.0
    for v in curve:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    wins = [t for t in trades if t["pct"] > 0]
    return {"strategy": strategy, "from": dates[0], "to": dates[-1], "days": len(closes),
            "total_return_pct": round((curve[-1] - 1) * 100, 2),
            "buy_hold_pct": round((closes[-1] * (1 - cost) ** 2 / closes[0] - 1) * 100, 2),
            "max_drawdown_pct": round(worst * 100, 2), "trades": len(trades),
            "win_rate_pct": round(100 * len(wins) / len(trades), 1) if trades else None,
            "last_trades": trades[-5:], "cost_per_side_pct": cost * 100,
            "note": "Purane data pe; aage aisa hi hoga, iski koi guarantee nahi."}


# ── alerts ──

RULE = re.compile(r"^\s*(\^?[A-Za-z0-9&._-]+)\s+(price|rsi|change|sma20|sma50|sma200)\s+(<|>|cross_above|cross_below)\s+"
                  r"(-?\d+(?:\.\d+)?|price|sma20|sma50|sma200)\s*$", re.I)


def parse(rule: str) -> dict:
    m = RULE.match(rule)
    if not m:
        raise ValueError("rule aise likho: 'RELIANCE rsi < 30', 'TCS price > 4000', 'INFY sma50 cross_above sma200'")
    sym, metric, op, value = m[1].upper(), m[2].lower(), m[3].lower(), m[4].lower()
    if not op.startswith("cross") and not re.fullmatch(r"-?\d+(\.\d+)?", value):
        raise ValueError("< aur > ke saath ek number do; do lines ke liye cross_above / cross_below")
    return {"symbol": sym, "metric": metric, "op": op, "value": value, "rule": f"{sym} {metric} {op} {value}"}


def _series(name: str, closes: list[float], change_pct: float | None) -> list[float | None]:
    if name == "price":
        return list(closes)
    if name == "rsi":
        return rsi_series(closes)
    if name == "change":
        return [None] * (len(closes) - 1) + [change_pct]
    if name.startswith("sma"):
        return sma_series(closes, int(name[3:]))
    return [float(name)] * len(closes)  # a fixed number


def evaluate(a: dict, closes: list[float], change_pct: float | None = None) -> tuple[bool, str]:
    """(triggered, what it saw). closes: daily closes, the last one being today's price."""
    left = _series(a["metric"], closes, change_pct)
    right = _series(a["value"], closes, change_pct)
    now_l, now_r = left[-1], right[-1]
    if now_l is None or now_r is None:
        return False, "data kam hai"
    seen = f"{a['metric']} {now_l:,.2f}" + ("" if a["value"].lstrip("-").replace(".", "").isdigit() else f", {a['value']} {now_r:,.2f}")
    if a["op"] == "<":
        return now_l < now_r, seen
    if a["op"] == ">":
        return now_l > now_r, seen
    prev_l, prev_r = (left[-2], right[-2]) if len(closes) > 1 else (None, None)
    if prev_l is None or prev_r is None:
        return False, seen
    if a["op"] == "cross_above":
        return prev_l <= prev_r and now_l > now_r, seen
    return prev_l >= prev_r and now_l < now_r, seen


class Alerts:
    def __init__(self, path: pathlib.Path):
        self.path = path

    def load(self) -> list[dict]:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else []

    def save(self, items: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(items, indent=1), encoding="utf-8")

    def add(self, rule: str) -> dict:
        a = parse(rule)
        items = self.load()
        if any(x["rule"] == a["rule"] for x in items):
            return next(x for x in items if x["rule"] == a["rule"])
        if len(items) >= 50:
            raise ValueError("50 alerts se zyada nahi")
        a["id"] = max([x["id"] for x in items], default=0) + 1
        a["fired"] = ""
        self.save([*items, a])
        return a

    def remove(self, alert_id: int) -> bool:
        items = self.load()
        keep = [x for x in items if x["id"] != alert_id]
        self.save(keep)
        return len(keep) < len(items)

    def check(self, history, today: datetime.date) -> list[str]:
        """history(symbol) -> (closes, change_pct). Each alert fires at most once a day."""
        items, hits, cache = self.load(), [], {}
        for a in items:
            if a.get("fired") == today.isoformat():
                continue
            try:
                if a["symbol"] not in cache:
                    cache[a["symbol"]] = history(a["symbol"])
                ok, seen = evaluate(a, *cache[a["symbol"]])
            except Exception:  # one symbol's data failing must not stop the rest
                continue
            if ok:
                a["fired"] = today.isoformat()
                hits.append(f"Alert: {a['rule']} ({seen})")
        if hits:
            self.save(items)
        return hits
