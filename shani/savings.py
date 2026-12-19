"""What Shani saved you: Claude calls that never happened because the answer came another way.

  fast     "volume 40%", "Chrome kholo", "brief sunao": done by system.py / brief.py with no model at all
  brief    the morning brief and checks, built from data instead of asking Claude
  local    answers from the laptop's own model (local.py) when Claude couldn't answer

Each one is counted with the tokens a Claude call would have used (Ollama's own counts for local answers; for fast
commands and the brief an average of ~3,000 tokens in and 150 out, since Shani's prompt and tools go with every call).
Money is an estimate at list price (SHANI_PRICE_IN / SHANI_PRICE_OUT, US$ per million tokens, default 5 / 25) and only
means "what this would cost on the API"; on a Claude plan the real saving is limit, not cash. openjarvis's savings
dashboard does the same comparison.
"""
import datetime
import json
import os
import pathlib
import threading

AVG = {"input": 3000, "output": 150}
_lock = threading.Lock()


def _price() -> tuple[float, float]:
    return float(os.environ.get("SHANI_PRICE_IN", 5)), float(os.environ.get("SHANI_PRICE_OUT", 25))


def record(data: pathlib.Path, kind: str, tokens: dict | None = None, day: datetime.date | None = None) -> None:
    tokens = tokens or AVG
    f = data / "savings.json"
    with _lock:
        book = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        d = book.setdefault((day or datetime.date.today()).isoformat(), {})
        k = d.setdefault(kind, {"count": 0, "input": 0, "output": 0})
        k["count"] += 1
        k["input"] += int(tokens.get("input", 0))
        k["output"] += int(tokens.get("output", 0))
        data.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(book), encoding="utf-8")


def summary(data: pathlib.Path, days: int = 30, today: datetime.date | None = None) -> dict:
    f = data / "savings.json"
    book = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    today = today or datetime.date.today()
    first = (today - datetime.timedelta(days=days - 1)).isoformat()
    pin, pout = _price()
    total = {"calls_saved": 0, "input_tokens": 0, "output_tokens": 0, "by_kind": {}}
    for day, kinds in book.items():
        if day < first or day > today.isoformat():
            continue
        for kind, k in kinds.items():
            b = total["by_kind"].setdefault(kind, {"count": 0, "input": 0, "output": 0})
            for key in b:
                b[key] += k[key]
            total["calls_saved"] += k["count"]
            total["input_tokens"] += k["input"]
            total["output_tokens"] += k["output"]
    total["usd_estimate"] = round(total["input_tokens"] / 1e6 * pin + total["output_tokens"] / 1e6 * pout, 2)
    total["days"] = days
    return total


def line(s: dict) -> str | None:
    if not s["calls_saved"]:
        return None
    return (f"Pichhle {s['days']} din me Shani ne {s['calls_saved']} Claude calls bachayi "
            f"(~{(s['input_tokens'] + s['output_tokens']) / 1000:,.0f}k tokens, API rate pe ~${s['usd_estimate']}).")
