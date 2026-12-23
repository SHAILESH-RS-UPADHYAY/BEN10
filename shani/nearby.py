"""Businesses nearby whose website has a problem that anybody can see: a reason to write to them first.

    python shani/nearby.py        look now (two minutes); print the best ten

"Aas paas ke client dhoondho" reads the best three. They get the same numbers as the posts of leads.py, so "kaam 2 kholo",
"kaam 2 ka proposal likho", "kaam 2 ka demo banao" and "kaam 2 bhej diya" work on them too.

Names and websites come from OpenStreetMap (© OpenStreetMap contributors, ODbL), around the place of the weather (SHANI_LAT,
SHANI_LON), asked at most once a month. A home page is opened once a week, under an honest name, and not at all when its
robots.txt says no. Shani writes to nobody. In India an ad by call or SMS from an ordinary number is not allowed (TRAI), so the
first word goes by mail, by the form on their page or in person.
"""
import collections
import html
import itertools
import json
import pathlib
import re
import socket
import sys
import time
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor

import httpx

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import netsafe  # noqa: E402

AGENT = "nearby-site-check/1.0"
MAPS = ("https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass.kumi.systems/api/interpreter")
KINDS = [(re.compile(rx), word, points) for rx, word, points in (  # OpenStreetMap's tag, how it is said, how good a client it would be
    (r"clinic|hospital|doctor|dentist|physio|psycho|laborator|veterinary|optometrist", "clinic", 30),
    (r"hotel|guest_house|hostel|restaurant|cafe|fast_food|bakery", "hotel ya restaurant", 20),
    (r"training|prep_school|language_school|driving_school|music_school|fitness|sports_centre", "coaching ya gym", 20),
    (r"lawyer|estate_agent|accountant|insurance|travel_agen|architect|studio|car_|shop=", "dukaan ya office", 15),
    (r"school|kindergarten|college", "school", 10))]
PUBLIC = re.compile(r"^(govt?\b|government|kendriya|air ?force|army|navodaya|post ?graduate inst)|\.gov\.in|\.nic\.in", re.I)  # they buy by tender
NOT_OWN = re.compile(r"(facebook|instagram|google|goo\.gl|justdial|linkedin|youtube|business\.site|wa\.me|zomato|swiggy|practo|snapchat|linktr|bit\.ly|t\.me)\b", re.I)
LOST = re.compile(r"domain (name )?(is |may be )?(for sale|parked)|buy this domain|hugedomains|sedoparking", re.I)
SPAM = re.compile(r"slot gacor|situs (judi|slot|toto)|\btogel\b|judi online|bandar (slot|togel)", re.I)
DOWN = {404, 410, 500, 502, 504, 521, 522, 523, 525, 526, 530}  # 401, 403, 429 and 503 can be a door that is shut to programs only
CERT = {"certificate has expired": "certificate expire ho gaya hai", "Hostname mismatch": "certificate kisi aur site ka hai", "self-signed certificate (": "certificate kisi ne maana nahi hai"}


def places(web, file: pathlib.Path) -> list[dict]:
    """Private businesses with a website of their own. The map is asked once a month; the answer is kept in between."""
    import world

    if not file.exists() or time.time() - file.stat().st_mtime > 30 * 86400:
        box = f"{world.LAT - .15},{world.LON - .15},{world.LAT + .15},{world.LON + .3}"
        ask = f'[out:json][timeout:60];(nwr["website"]["name"]({box});nwr["contact:website"]["name"]({box}););out tags 3000;'
        for server in MAPS:
            try:
                got = web.post(server, data={"data": ask}, timeout=75).raise_for_status().json()["elements"]
                file.write_text(json.dumps(got), encoding="utf-8")
                break
            except (httpx.HTTPError, ValueError, KeyError):  # busy, or an error page: the next one
                continue
    out, hosts = {}, collections.Counter()
    for e in json.loads(file.read_text(encoding="utf-8")) if file.exists() else []:
        t = e["tags"]
        kind = next((f"{k}={t[k]}" for k in ("healthcare", "amenity", "shop", "tourism", "leisure", "office") if k in t), "")
        url = (t.get("website") or t["contact:website"]).split(";")[0].strip()
        url = url if re.match(r"https?://", url) else f"https://{url}"
        try:
            host = httpx.URL(url).host.removeprefix("www.")
        except httpx.InvalidURL:
            continue
        hosts[host] += 1
        fit = next(((word, points) for rx, word, points in KINDS if rx.search(kind)), None)
        if fit and "." in host and "brand" not in t and not PUBLIC.search(f"{t['name']} {host}") and not PUBLIC.search(host) and not NOT_OWN.search(host):
            out[host] = {"host": host, "name": t["name"], "kind": fit[0], "points": fit[1], "contact": ", ".join(
                dict.fromkeys(t[k] for k in ("phone", "contact:phone", "contact:mobile", "email", "contact:email") if t.get(k)))}
    return [p for p in out.values() if hosts[p["host"]] < 3]  # the same site on three places is a chain


def _get(web, url: str) -> tuple[int, str]:
    with web.stream("GET", url) as r:
        body = b"".join(itertools.islice(r.iter_bytes(65536), 16))  # a megabyte is plenty for a home page
        return r.status_code, body.decode(r.encoding or "utf-8", "replace")


def words(page: str) -> str:
    """The text of a page. Decoded first, so that what becomes a tag by it is taken out as well."""
    return " ".join(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style|noscript|svg)\b.*?</\1>", " ", html.unescape(page), flags=re.S | re.I)).split())


def welcome(web, url: str) -> bool:
    """Whether robots.txt lets a program read this page. When there is none it does."""
    robots = urllib.robotparser.RobotFileParser()
    try:
        code, text = _get(web, str(httpx.URL(url).join("/robots.txt")))
    except httpx.HTTPError:
        return True  # the page itself tells more
    robots.parse(text.splitlines() if code == 200 else [])
    return robots.can_fetch(AGENT, url)


def look(host: str, web, resolve=socket.getaddrinfo) -> list[tuple[int, str]] | None:
    """What a visitor would notice, with points. [] = nothing wrong, None = can't say (shut to programs, too slow, half a page)."""
    def there(h):
        try:
            return resolve(h, 443) and h
        except OSError:
            return None
    if not (host := there(host) or there(f"www.{host}")):
        return [(45, "site khulti hi nahi, domain band hai")]
    found, base = [], f"https://{host}"
    if not welcome(web, f"{base}/"):
        return None
    try:
        code, page = _get(web, f"{base}/")
    except httpx.HTTPError as e:
        if not (why := next((w for k, w in CERT.items() if k in str(e)), None)):
            return None
        found.append((40, f"Chrome 'not secure' dikhata hai, {why}"))
        try:
            code, page = _get(web, f"http://{host}/")
        except httpx.HTTPError:
            return found
    if code in DOWN:
        return [(45, f"site khulne pe error {code} aata hai")]
    if code != 200:
        return found or None
    text = words(page)
    if SPAM.search(page):
        return [(50, "site pe satta wala maal dikh raha hai, hack hui hai ya domain kisi aur ka ho gaya")]
    if LOST.search(text[:3000]):
        return [(45, "domain haath se nikal gaya, bikne ka page aata hai")]
    if len(text) < 400 or re.search(r"<frameset", page, re.I):
        return found or None  # a stub, or drawn by a script: nothing more to say from here
    if not re.search(r"<meta[^>]+viewport", page, re.I):
        found.append((30, "phone ke liye bani hi nahi, sab kuch chhota dikhta hai"))
    years = [int(y) for y in re.findall(r"(?:©|copyright)\D{0,40}(20[0-2]\d)(?:\s?[-–]\s?(?:20)?\d\d)?", text, re.I)]
    last = [int(y) for y in re.findall(r"(?:©|copyright).{0,60}?(20[0-2]\d)\b(?!\s?[-–])", text, re.I)]
    if years and (year := max(years + last)) <= time.localtime().tm_year - 3:
        found.append((10, f"neeche ab bhi {year} likha hai"))
    if not re.search(r"href=[\"']?(tel:|https?://(wa\.me|api\.whatsapp))", page, re.I):
        found.append((8, "number dabane se call nahi lagti"))
    if not re.search(r"<title[^>]*>\s*\S", page, re.I):
        found.append((8, "Google ke liye title nahi hai"))
    return found


def browse() -> httpx.Client:
    """For the pages of strangers, under an honest name."""
    def outside(request):  # a site may send us on, but not into the home network, nor to LinkedIn, which forbids programs
        if not netsafe.public_url(str(request.url)) or re.search(r"(^|\.)(linkedin\.com|lnkd\.in)$", request.url.host):
            raise httpx.ConnectError("not a place for her")
    return httpx.Client(headers={"User-Agent": f"Mozilla/5.0 (compatible; {AGENT}; a few pages for one person)"}, timeout=15, follow_redirects=True, event_hooks={"request": [outside]})


def read(data: pathlib.Path) -> list[dict]:
    """The posts for leads.refresh: one per business with a problem that costs it customers."""
    with browse() as web, ThreadPoolExecutor(8) as pool:
        todo = places(web, data / "nearby.json")
        seen = list(pool.map(lambda p: look(p["host"], web), todo))
        again = [i for i, f in enumerate(seen) if f and f[0][0] >= 45]  # down: was it only that minute?
        if len(again) > len(todo) / 2:
            raise OSError("half of all sites down: it is our own network")
        for i, f in zip(again, pool.map(lambda i: look(todo[i]["host"], web), again), strict=True):
            seen[i] = f
    out = []
    for p, found in zip(todo, seen, strict=True):
        if found and max(points for points, _ in found) >= 30:
            found.sort(reverse=True)
            out.append({"id": f"nb{p['host']}", "title": p["name"][:120], "who": "", "url": f"http://{p['host']}/", "at": time.time(), "tags": [p["kind"]], "lo": 0, "hi": 0, "per": "",
                        "bids": None, "where": "", "text": f"{p['kind']}. Contact on OpenStreetMap: {p['contact'] or 'none'}. Seen on the home page: {'; '.join(w for _, w in found)}.",
                        "score": min(100, 20 + p["points"] + sum(points for points, _ in found)), "why": ", ".join(w for _, w in found[:3])})
    return out


if __name__ == "__main__":
    import config

    for r in sorted(read(config.DATA), key=lambda r: -r["score"])[:10]:
        print(f"{r['score']:3}  {r['title']}, {r['tags'][0]}: {r['why']}\n     {r['url']}")
