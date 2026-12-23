"""Market maths for Shani: backtests and price alerts. Analysis only.

No broker is connected and nothing here can place an order: Shani never trades real money (Shailesh's rule). The
numbers are meant to be honest, so the backtest
  * acts on the next day's close after a signal (no peeking at the day it decides on),
  * takes a cost off every buy and sell (default 0.1% a side for brokerage, STT and slippage),
  * always shows buy-and-hold of the same stock beside it, and the worst fall from a peak (max drawdown).
Past results don't promise anything; say so when you report them.

The paper coach (plan, size, stops, review) is about keeping his own rules, with virtual money: a buy needs a reason and a stop,
and a fall to that stop may cost 1% of the account at most.

Alerts are plain rules, checked every 15 minutes while NSE is open (the "market" chore) and sent to the phone once a day:
    RELIANCE rsi < 30            TCS price > 4000            ^NSEI change < -1.5
    INFY sma50 cross_above sma200                            HDFCBANK price cross_below sma200

"Nifty ka haal", "sensex kitna hai", "TCS ka share price" and "paper ka hisaab" are answered at once, without the model (handle).
"""
import datetime
import json
import pathlib
import re
import time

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


# ── the paper coach: a plan before every buy, and what became of it ──

RISK = 0.01  # of the whole paper account, gone when the stop is hit


def size(total: float, px: float, stop: float, risk: float = RISK) -> int:
    """The most shares to buy so that a fall to the stop costs no more than `risk` of the account."""
    return int(total * risk / (px - stop)) if 0 < stop < px else 0


def plan(total: float, px: float, qty: int, stop: float, reason: str) -> str | None:
    """What a paper buy still lacks, or None when it may go ahead."""
    if not 0 < stop < px:
        return f"Pehle stop batao: kis daam pe maanoge ki galat the? Wo ₹{px:,.2f} se neeche hoga."
    if len(reason.split()) < 3:
        return "Pehle wajah batao, ek line me: kyun le rahe ho?"
    if qty > (most := size(total, px, stop)):
        loss = qty * (px - stop)
        return (f"Stop lagne pe ₹{loss:,.0f} jayenge, account ka {loss / total:.1%}. Apna niyam 1% ka hai: is stop ke saath zyada se zyada {most} share."
                if most else "Stop itna door hai ki ek share bhi 1% se zyada le jayega. Stop paas lao, ya ye trade chhodo.")
    return None


def stops(book: dict, price, today: str, warned: dict) -> list[str]:
    """Holdings at or under their own stop. price(symbol) -> now. Each is named once a day (warned remembers)."""
    out = []
    for sym, h in book["holdings"].items():
        if h.get("stop") and warned.get(sym) != today and (px := price(sym)) <= h["stop"]:
            warned[sym] = today
            out.append(f"Paper: {sym} ₹{px:,.2f} pe hai, tumhara stop ₹{h['stop']:,.2f} tha. Plan ke hisaab se ab nikalna hai.")
    return out


def review(book: dict, prices: dict[str, float], nifty: float | None, today: str) -> str:
    """The evening's lines about the paper account: beside Nifty, what he did today, and where he left his own plan."""
    held = book["holdings"]
    value = book["cash"] + sum(prices.get(s, h["avg"]) * h["qty"] for s, h in held.items())
    lines = [f"Paper account ₹{value:,.0f}, shuru se {(value / book['start'] - 1) * 100:+.1f}%."
             + (f" Nifty usi din se {(nifty / book['nifty'] - 1) * 100:+.1f}%." if nifty and book.get("nifty") else "")]
    for t in book["trades"]:
        if t.get("day") == today:
            lines.append(f"{'Liya' if t['qty'] > 0 else 'Becha'}: {abs(t['qty'])} {t['symbol']} @ ₹{t['price']:,.2f}"
                         + (f", stop ₹{t['stop']:,.2f}. Wajah: {t['why']}" if t.get("stop") else f", {t['r']:+.1f}R" if "r" in t else ""))
    for sym, h in held.items():
        if not h.get("stop"):
            lines.append(f"{sym} ka koi stop nahi hai.")
        elif prices.get(sym, h["stop"] + 1) <= h["stop"]:
            lines.append(f"{sym} apne stop ₹{h['stop']:,.2f} ke neeche hai aur abhi bhi rakha hai.")
    if closed := [t["r"] for t in book["trades"] if "r" in t]:
        mean = sum(closed) / len(closed)
        lines.append(f"{len(closed)} band trade: {sum(r > 0 for r in closed)} jeete, ausat {mean:+.2f}R." + (" Ausat minus me hai: tareeka dekho, size mat badhao." if mean < 0 else "")
                     if len(closed) >= 10 else f"{len(closed)} band trade. 10 se pehle ausat kuch nahi batata.")
    return "\n".join(lines)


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


# ── his plain questions, said at once ──

_HOW = (r"(?:ka |ki |ke )?(?:kya )?(?:haal|bhav|daam|price|rate|level)(?: kya)?(?: hai)?|kitn[ae] (?:pe |par )?(?:hai|chal raha hai)"
        r"|kahan (?:hai|chal raha hai|pahuncha)|kais[aei] (?:hai|chal raha hai|rah[aei])|kya chal raha hai")
INDEX = re.compile(rf"^(?:aaj |abhi )?(?:(?P<bank>bank ?nifty|nifty bank)|(?P<sensex>sensex)|nifty(?: 50| fifty)?|(?:share |stock )?(?:market|bazaar))"
                   rf"(?: aaj| abhi)? (?:{_HOW})(?: batao| bata do| dikhao)?$")
SHARE = re.compile(r"^(?P<name>[a-z][a-z0-9& ]{1,28}?) (?:ka |ke |ki )?(?:(?:share|stock)(?: ka| ke| ki)? (?:bhav|daam|price|rate)|(?:share|stock) price)"
                   r"(?: kya hai| kitn[ae] hai| batao| bata do)?$")  # "dollar ka bhav" is no share, though DOLLAR is one: he has to say share
PAPER = re.compile(r"^(?:mer[aei] )?paper(?: account| trading| portfolio)?(?: ka| ki| ke)? (?:hisaab|haal|portfolio|review)(?: kya hai| batao| bata do| dikhao| sunao)?$")


def handle(said: str, chart=None, clock=time.time) -> str | None:
    """said: his sentence in the Roman words of hindi.py. An index or a share's price, or the paper account as review() words it.
    None when it is something else, or when the price can't be had: then Claude gets the question, as before."""
    if not (PAPER.match(said) or INDEX.match(said) or SHARE.match(said)):
        return None
    import links

    try:
        if PAPER.match(said):
            return links.paper_review()
        if m := INDEX.match(said):
            sym, name = ("^NSEBANK", "Bank Nifty") if m["bank"] else ("^BSESN", "Sensex") if m["sensex"] else ("^NSEI", "Nifty")
        else:
            name = SHARE.match(said)["name"].replace(" ", "").upper()
            sym = name + ".NS"
        meta = (chart or links.chart)(sym, "1d")[0]
        px, pct = float(meta["regularMarketPrice"]), meta.get("regularMarketChangePercent")
        live = links.market_open() and clock() - float(meta["regularMarketTime"]) < 1800  # a holiday has no trade in the last half hour
    except Exception:  # no share of that name, or the price site is away
        return None
    price = f"{px:,.0f}" if sym.startswith("^") else f"{px:,.2f}".removesuffix(".00")
    move = f", pichhle band se {abs(pct):.2f}% {'upar' if pct >= 0 else 'neeche'}" if isinstance(pct, (int, float)) else ""
    return f"{name} abhi {price} pe hai{move}." if live else f"Market band hai. {name} ka aakhri bhav {price}{move}."
