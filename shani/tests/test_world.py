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


def test_weather_and_headlines_are_answered_at_once(tmp_path, monkeypatch):
    import hindi
    import life

    monkeypatch.setattr(world, "weather", lambda: "Mausam: abhi 15°, aaj 9 se 20°, baadal.")
    monkeypatch.setattr(world, "headlines", lambda: ["Sensex rises", "Is the monsoon early?", "Third"])
    for said in ("mausam kaisa hai", "आज का मौसम", "आज मौसम कैसा है", "बाहर कितनी ठंड है", "weather batao", "temperature kitna hai", "aaj garmi kitni hai"):
        assert life.handle(said, tmp_path) == "Mausam: abhi 15°, aaj 9 se 20°, baadal.", said
    for said in ("aaj ki khabar", "न्यूज़ सुनाओ", "आज की खबरें", "headlines batao", "khabar kya hai"):
        assert life.handle(said, tmp_path) == "Khabar: Sensex rises. Is the monsoon early? Third.", said
    for other in ("mausam ke baare me ek kavita likho", "khabar mili kya", "news channel kholo", "aaj garmi hai", "thand lag rahi hai",
                  "aaj baarish hogi kya", "tech news batao", "meri sites ka haal"):
        assert world.handle(hindi.roman(other)) is None, other  # a note for his diary or a question for Claude

    def away():
        raise httpx.ConnectError("no network")

    monkeypatch.setattr(world, "weather", away)
    monkeypatch.setattr(world, "headlines", lambda: [])
    assert world.handle("mausam kaisa hai") is None and world.handle("aaj ki khabar") is None  # then Claude gets the question
