"""Checks the money maths in links.py without the network:  python -m pytest shani/tests"""
import datetime
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))  # shani/, where links.py lives

from links import IST, fill, market_open, rsi, sma, ticker  # noqa: E402


def test_market_maths():
    assert ticker("reliance") == "RELIANCE.NS" and ticker("^NSEI") == "^NSEI" and ticker("tcs.bo") == "TCS.BO"
    assert sma([1, 2, 3, 4], 2) == 3.5 and sma([1], 2) is None
    assert rsi(list(range(1, 30))) == 100.0 and rsi(list(range(30, 1, -1))) == 0.0 and rsi([1, 2]) is None
    assert 40 < rsi([10, 11] * 15) < 60  # equal ups and downs sit near the middle

    book = {"start": 1000, "cash": 1000, "holdings": {}, "trades": []}
    b = fill(book, "X.NS", 2, 100)
    b = fill(b, "X.NS", 2, 200)
    assert b["cash"] == 400 and b["holdings"]["X.NS"] == {"qty": 4, "avg": 150}
    b = fill(b, "X.NS", -4, 175)
    assert b["cash"] == 1100 and b["holdings"] == {} and len(b["trades"]) == 3 and book["cash"] == 1000  # input untouched
    for bad in [(book, 11, 100), (book, -1, 100), (book, 0, 100)]:  # too little cash, selling what isn't held, zero
        try:
            fill(bad[0], "X.NS", bad[1], bad[2])
            raise AssertionError(f"should have refused {bad[1:]}")
        except ValueError:
            pass

    assert market_open(datetime.datetime(2026, 11, 18, 10, 0, tzinfo=IST))      # Wednesday morning
    assert not market_open(datetime.datetime(2026, 11, 18, 16, 0, tzinfo=IST))  # after close
    assert not market_open(datetime.datetime(2026, 11, 21, 10, 0, tzinfo=IST))  # Saturday


if __name__ == "__main__":
    test_market_maths()
    print("market checks ok")
