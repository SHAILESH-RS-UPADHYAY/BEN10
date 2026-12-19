"""Weather, headlines and GitHub for the brief, without the network."""
import json
import pathlib
import sys

import httpx

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import world  # noqa: E402
from guard import rules  # noqa: E402


def test_weather():
    seen = {}

    def get(url, timeout, params):
        seen.update(params)
        return httpx.Response(200, json={"current": {"temperature_2m": 11.4, "weather_code": 45},
                                         "daily": {"temperature_2m_min": [7.2], "temperature_2m_max": [19.6],
                                                   "precipitation_probability_max": [40], "weather_code": [45]}},
                              request=httpx.Request("GET", url))

    assert world.weather(get=get) == "Mausam: abhi 11°, aaj 7 se 20°, kohra, baarish ka chance 40%."
    assert seen["latitude"] == world.LAT


def test_headlines_dedupe_and_trim():
    rss = b"""<rss><channel><item><title>Sensex rises 500 points - Mint</title></item>
    <item><title>Sensex rises 500 points - Mint</title></item><item><title>Monsoon early</title></item>
    <item><title>Third</title></item><item><title>Fourth</title></item></channel></rss>"""
    got = world.headlines(3, get=lambda url, **kw: httpx.Response(200, content=rss))
    assert got == ["Sensex rises 500 points", "Monsoon early", "Third"]
    assert world.headlines(3, get=lambda url, **kw: httpx.Response(200, content=b"not xml")) == []


def test_github():
    class R:
        returncode, stdout = 0, json.dumps([{"repo": "SHAILESH-RS-UPADHYAY/radar", "reason": "ci"},
                                            {"repo": "SHAILESH-RS-UPADHYAY/BEN10", "reason": "mention"}])

    assert world.github(run=lambda *a, **k: R()) == "GitHub pe 2 unread: BEN10, radar."

    class Off:
        returncode, stdout = 1, ""

    assert world.github(run=lambda *a, **k: Off()) is None


def test_brief_is_outside_text_now():
    assert rules.reads_outside("mcp__chores__brief_today")
