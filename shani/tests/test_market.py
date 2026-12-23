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
    b = fill(fill(book, "X.NS", 2, 100, 90, "upar ja raha hai"), "X.NS", -1, 125)  # with a plan: the sale counts in R
    assert b["holdings"]["X.NS"]["stop"] == 90 and b["trades"][0]["why"] == "upar ja raha hai" and b["trades"][1]["r"] == 2.5
    assert fill(fill(book, "X.NS", 2, 100, 90, "w"), "X.NS", -2, 85)["trades"][1]["r"] == -1.5 and "day" in b["trades"][0]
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


def test_plain_price_questions_are_answered_at_once(tmp_path, monkeypatch):
    import hindi
    import life
    import links
    import market

    asked = []
    prices = {"^NSEI": 25526.0, "^BSESN": 82965.33, "^NSEBANK": 62990.5, "TCS.NS": 2500.0, "HDFCBANK.NS": 865.05}

    def chart(sym, span):
        asked.append(sym)
        return {"regularMarketPrice": prices[sym], "regularMarketChangePercent": -1.303 if sym == "TCS.NS" else .239, "regularMarketTime": 1000.0}, {}

    monkeypatch.setattr(links, "market_open", lambda: True)
    ask = lambda text, clock=lambda: 1060.0: market.handle(hindi.roman(text), chart, clock)  # noqa: E731
    assert ask("Nifty ka haal") == ask("निफ्टी कितना है") == ask("आज मार्केट कैसा रहा") == ask("शेयर बाज़ार का हाल") == "Nifty abhi 25,526 pe hai, pichhle band se 0.24% upar."
    assert ask("सेंसेक्स कहाँ है") == "Sensex abhi 82,965 pe hai, pichhle band se 0.24% upar."
    assert ask("बैंक निफ्टी का हाल") == "Bank Nifty abhi 62,990 pe hai, pichhle band se 0.24% upar."
    assert ask("TCS ka share price") == "TCS abhi 2,500 pe hai, pichhle band se 1.30% neeche."
    assert ask("hdfc bank ke share ka daam") == "HDFCBANK abhi 865.05 pe hai, pichhle band se 0.24% upar."
    assert ask("infosys ka share price") is None and asked[-1] == "INFOSYS.NS"  # no share has that code: Claude knows it is INFY
    assert ask("Nifty ka haal", lambda: 1000.0 + 3600) == "Market band hai. Nifty ka aakhri bhav 25,526, pichhle band se 0.24% upar."  # a holiday: no trade for an hour
    monkeypatch.setattr(links, "market_open", lambda: False)
    assert ask("Nifty ka haal").startswith("Market band hai. Nifty ka aakhri bhav 25,526")
    del asked[:]
    for other in ("dollar ka bhav", "sone ka bhav", "sites ka haal", "tumhara kya haal hai", "interview ka haal", "market jana hai", "nifty me paisa lagau kya",
                  "paper me 5 TCS kharido", "is mahine ka hisaab"):
        assert ask(other) is None, other
    assert not asked  # and no price was fetched for them
    monkeypatch.setattr(links, "paper_review", lambda: "Paper account me abhi koi trade nahi hai.")
    assert ask("paper ka hisaab batao") == ask("पेपर का हिसाब बताओ") == "Paper account me abhi koi trade nahi hai."
    monkeypatch.setattr(market, "handle", lambda said: "bhav")  # and no sentence handler before it takes them away
    assert life.handle("Nifty ka haal", tmp_path) == life.handle("paper ka hisaab batao", tmp_path) == life.handle("TCS ka share price", tmp_path) == "bhav"
    assert life.handle("is mahine ka hisaab", tmp_path).startswith("Hisaab:")  # his money stays with money.py
