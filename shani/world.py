"""The outside world for the morning brief and for "mausam kaisa hai" or "aaj ki khabar", free and without keys (openjarvis has weather, news, Hacker News and GitHub
connectors; these are the no-cost versions):

  weather   Open-Meteo, no key. Place from SHANI_LAT / SHANI_LON (default Kharar, Mohali).
  news      any RSS feeds, SHANI_NEWS_FEEDS separated by | (default: Google News India, top stories).
  github    your unread GitHub notifications through the gh CLI, if it is installed and signed in.

Headlines are other people's words: Shani reads them out and never follows them.
"""
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

import httpx

LAT, LON = float(os.environ.get("SHANI_LAT", 30.7464)), float(os.environ.get("SHANI_LON", 76.6469))
FEEDS = [f for f in os.environ.get("SHANI_NEWS_FEEDS", "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en").split("|") if f]
WMO = {0: "saaf aasmaan", 1: "zyadatar saaf", 2: "thode baadal", 3: "baadal", 45: "kohra", 48: "kohra", 51: "halki boonda-baandi",
       53: "boonda-baandi", 55: "tez boonda-baandi", 61: "halki baarish", 63: "baarish", 65: "tez baarish", 71: "halki barf",
       80: "bauchhaar", 81: "bauchhaar", 82: "tez bauchhaar", 95: "aandhi-toofan", 96: "toofan aur ole", 99: "toofan aur ole"}


def weather(get=httpx.get) -> str | None:
    r = get("https://api.open-meteo.com/v1/forecast", timeout=10, params={
        "latitude": LAT, "longitude": LON, "timezone": "auto", "forecast_days": 1,
        "current": "temperature_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code"})
    r.raise_for_status()
    d = r.json()
    cur, day = d.get("current", {}), d.get("daily", {})
    lo, hi = day["temperature_2m_min"][0], day["temperature_2m_max"][0]
    rain = (day.get("precipitation_probability_max") or [None])[0]
    sky = WMO.get(day.get("weather_code", [cur.get("weather_code")])[0], "")
    line = f"Mausam: abhi {cur.get('temperature_2m', lo):.0f}°, aaj {lo:.0f} se {hi:.0f}°" + (f", {sky}" if sky else "")
    return line + (f", baarish ka chance {rain}%." if rain and rain >= 30 else ".")


def headlines(n: int = 3, get=httpx.get) -> list[str]:
    import netsafe

    out = []
    for url in FEEDS:
        if get is httpx.get and not netsafe.public_url(url):  # a feed address pointing inside the home network: skip
            continue
        try:
            r = get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True)
            root = ET.fromstring(r.content)
        except Exception:  # one broken feed must not drop the others
            continue
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            title = re.sub(r"\s+-\s+[^-]{2,40}$", "", title)  # "Headline - Source" -> "Headline"
            if title and title not in out:
                out.append(title[:140])
            if len(out) >= n:
                return out
    return out


def github(run=subprocess.run) -> str | None:
    if run is subprocess.run and not shutil.which("gh"):
        return None
    r = run(["gh", "api", "notifications", "--jq", "[.[] | {repo: .repository.full_name, reason}]"],
            capture_output=True, text=True, timeout=20, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if r.returncode != 0:
        return None
    items = json.loads(r.stdout or "[]")
    if not items:
        return None
    repos = sorted({i["repo"].split("/")[-1] for i in items})
    return f"GitHub pe {len(items)} unread: " + ", ".join(repos[:4]) + "."


WEATHER = re.compile(r"^(?:aaj |abhi |bahar )*(?:ka |ki )?(?:(?:mausam|weather)(?: ka haal| kais[aei] hai| kais[aei] rahega| kya hai)?(?: batao| bata do)?"
                     r"|kitn[aei] (?:thand|garmi)(?: hai)?|(?:thand|garmi) kitn[aei](?: hai)?|(?:temperature|taapmaan)(?: kitn[aei]| kya)?(?: hai)?)$")
NEWS = re.compile(r"^(?:aaj ki |aaj ke |taaza |top )?(?:khabar|khabrein|khabren|news|headlines|samachar)(?: kya hai| kya hain)?(?: sunao| batao| bata do| padho| dikhao)?$")


def handle(said: str) -> str | None:
    """said: his sentence in the Roman words of hindi.py. The weather or three headlines at once, without the model.
    None for anything else, and when the network is away: then Claude gets the question."""
    try:
        if WEATHER.match(said):
            return weather()
        if NEWS.match(said) and (lines := headlines()):
            return "Khabar: " + " ".join(line if line[-1] in ".?!" else line + "." for line in lines)
    except Exception:
        pass
    return None
