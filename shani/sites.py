"""His own sites: is each one up, and does its certificate run out soon?

    python shani/sites.py                 look now and print what she found
    "meri sites ka haal"                  the same, said to her
    "example.com pe nazar rakho"          watch one more
    "example ki nigrani band karo"        stop watching one

She watches the homepage of each of his own public GitHub repos (read once a day) and what he adds himself. chores.py looks
every 15 minutes. A site is called down when two looks in a row failed, so one slow minute is no alarm, and he hears once
more when it is back. When nothing outside answers either, it is the laptop's own network and she says nothing. A certificate
that runs out soon is told once a day, and so is a paid name (example.com) 30 days, a week and a day before it ends: its
registry says the day. All of it is a sign on the screen, never a sound.
"""
import datetime
import http
import json
import os
import pathlib
import re
import socket
import ssl
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

import netsafe

OUTSIDE = "https://www.gstatic.com/generate_204"  # answers whenever the laptop is online
WALL = {401, 403, 429}  # a door shut to programs: a visitor with a browser still gets in
WAIT = 10  # seconds for a site to answer; a site that sleeps when nobody visits needs more
SOON = 14  # days left on a certificate
RDAP = "https://data.iana.org/rdap/dns.json"  # IANA's list: which registry answers for which ending
DAYS = (30, 7, 1)  # days before a paid name ends from which she says so; with auto-renew on, the registry moves the day only at the end
NONE = "Dekhne ko koi site nahi hai. GitHub repo me website ka address likho, ya bolo: example.com pe nazar rakho."
WHY = {"dns": "naam nahi mila, domain ya DNS dekho", "slow": f"{WAIT} second me jawab nahi aaya", "cert": "certificate galat ya khatam",
       "shut": "connection nahi bana"}

ASK = re.compile(r"^(?:kya )?(?:mer[aei] |apn[aei] )?(?:sab |saar[ei] )?(?:sites?|websites?) (?:ka haal|check karo|chal rah[aei] (?:hai|hain)"
                 r"|theek (?:hai|hain)|band to nahi(?: hai| hain)?)(?: kya| batao| bata do| dikhao)?$")
ADD = re.compile(r"^(?P<url>\S+\.\S+) (?:pe|par|pr|ki) (?:bhi )?(?:nazar|nigrani) (?:rakho|rakhna|karo)$")
DROP = re.compile(r"^(?P<name>\S+) (?:ki nigrani (?:band karo|mat karo|hatao|hata do)|(?:pe|par|pr) nazar mat rakho)$")

_lock = threading.Lock()


def name(url: str) -> str:
    return re.sub(r"^https?://", "", url)


def clean(text: str) -> str:
    """An address the way she keeps it, "" when it is none."""
    url = text.strip().rstrip("/")
    url = url if re.match(r"https?://", url) else "https://" + url
    try:
        p = urlparse(url)
        _ = p.port  # raises when it is no number
    except ValueError:
        return ""
    return url if p.hostname and "." in p.hostname and not p.username and not re.search(r"\s", url) else ""


def edit(data: pathlib.Path, change=None) -> dict:
    """What is in sites.json, after change() has altered it: one at a time, the chores and his sentences share the file."""
    file = data / "sites.json"
    with _lock:
        try:
            d = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = {}
        if change:
            change(d)
            data.mkdir(parents=True, exist_ok=True)
            file.with_suffix(".new").write_text(json.dumps(d, indent=1), encoding="utf-8")
            os.replace(file.with_suffix(".new"), file)
        return d


def listed(data: pathlib.Path, now: datetime.datetime | None = None, repos=None) -> list[str]:
    """What she watches: the homepages of his own repos, read once a day, and what he added, without what he took out."""
    d, day = edit(data), f"{now or datetime.datetime.now():%Y-%m-%d}"
    if d.get("day") != day:
        try:
            if repos is None:
                import about

                repos = about._repos
            own = sorted({u for r in repos() if not r["fork"] and not r.get("archived") and (u := clean(r.get("homepage") or ""))})
            d = edit(data, lambda d: d.update(repos=own, day=day))
        except Exception:  # GitHub not reachable: yesterday's list, and another try at the next look
            pass
    return [u for u in dict.fromkeys(d.get("repos", []) + d.get("add", [])) if u not in d.get("drop", [])]


def look(url: str, web, resolve=socket.getaddrinfo) -> str:
    """"" when a visitor gets a page there, else what is wrong."""
    import httpx

    try:
        with web.stream("GET", url, timeout=WAIT) as r:
            code = r.status_code
    except httpx.TimeoutException:
        return WHY["slow"]
    except (httpx.HTTPError, httpx.InvalidURL) as e:
        if "CERTIFICATE" in str(e):
            return WHY["cert"]
        try:
            resolve(urlparse(url).hostname, 443)
        except OSError:
            return WHY["dns"]
        return WHY["shut"]
    if code < 400 or code in WALL:
        return ""
    try:
        return f"error {code} {http.HTTPStatus(code).phrase}"  # the words of the standard, not the site's own
    except ValueError:
        return f"error {code}"


def see(urls: list[str], web=None) -> dict[str, str] | None:
    """For each address what look() says. None when nothing outside answers either: then it is the laptop's own network."""
    import nearby

    with (web or nearby.browse()) as web, ThreadPoolExecutor(max(1, min(16, len(urls)))) as pool:  # no redirect leads her into the home network
        found = dict(zip(urls, pool.map(lambda u: look(u, web), urls), strict=True))
        return None if urls and all(found.values()) and look(OUTSIDE, web) else found


def cert(host: str, now: float | None = None) -> tuple[float, float]:
    """Days left on the certificate a visitor gets from this host, and the days it was made for."""
    if not netsafe.public_url(f"https://{host}"):
        raise OSError("not a place for her")
    with socket.create_connection((host, 443), timeout=WAIT) as sock, ssl.create_default_context().wrap_socket(sock, server_hostname=host) as tls:
        c = tls.getpeercert()
    start, end = (ssl.cert_time_to_seconds(c[k]) for k in ("notBefore", "notAfter"))
    return (end - (now or time.time())) / 86400, (end - start) / 86400


def short(left: float, life: float) -> bool:
    """Renewal has plainly failed: under 14 days left, or under a fifth of its life for the shorter ones that are coming."""
    return left < min(SOON, life / 5)


def certs(urls: list[str], cert=cert) -> dict[str, tuple[float, float]]:
    """cert() for each https host. One that can't be read is left out: the look at the page says what is wrong there."""
    def one(host):
        try:
            return cert(host)
        except (OSError, ValueError, KeyError):
            return None
    hosts = list(dict.fromkeys(urlparse(u).hostname for u in urls if u.startswith("https://")))
    with ThreadPoolExecutor(max(1, min(16, len(hosts)))) as pool:
        return {h: c for h, c in zip(hosts, pool.map(one, hosts), strict=True) if c}


def told(bad: dict[str, str]) -> str:
    """The sites that failed, the trouble first and those that share it together, so a line that gets cut still says what is wrong."""
    by: dict[str, list[str]] = {}
    for url, why in bad.items():
        by.setdefault(why, []).append(name(url))
    return "; ".join(f"{why}: {', '.join(names)}" for why, names in by.items())


def ending(days: dict[str, tuple[float, float]]) -> list[str]:
    return [f"{h} ka certificate {f'{int(left)} din me' if left >= 1 else 'aaj'} khatam hoga" for h, (left, life) in days.items() if short(left, life)]


def domains(urls: list[str], web=None) -> dict[str, str]:
    """The day each of his paid names ends, as its registry says it (RDAP). x.vercel.app is under somebody else's name, not his to pay for."""
    import httpx
    import nearby

    names = sorted({h for u in urls if (h := (urlparse(u).hostname or "").removeprefix("www.")).count(".") == 1})
    if not names:
        return {}
    with (web or nearby.browse()) as web:
        servers = {end: where[0] for ends, where in web.get(RDAP, timeout=WAIT).raise_for_status().json()["services"] for end in ends}
        found = {}
        for n in names:
            try:
                events = web.get(f"{servers[n.rsplit('.', 1)[1]].rstrip('/')}/domain/{n}", timeout=WAIT).raise_for_status().json()["events"]
                found[n] = datetime.date.fromisoformat(next(e["eventDate"] for e in events if e["eventAction"] == "expiration")[:10]).isoformat()
            except (KeyError, StopIteration, ValueError, TypeError, httpx.HTTPError):  # a registry without RDAP, or one that doesn't say
                continue
        return found


def paying(ends: dict[str, str], today: datetime.date, told: dict) -> list[str]:
    """A line for each paid name that came under 30 days, a week or a day since she last said so, and every day once it has ended.
    told is kept from one look to the next: the laptop may have been off on the day itself."""
    news = []
    for n, day in ends.items():
        left = (datetime.date.fromisoformat(day) - today).days
        if (due := min((d for d in DAYS if left <= d), default=None)) is None:
            told.pop(n, None)  # far away, or renewed
        elif told.get(n) != due or left <= 0:
            told[n] = due
            news.append(f"{n} ka domain {f'{left} din me khatam hoga' if left > 0 else 'aaj khatam hota hai' if left == 0 else 'khatam ho chuka hai'}, renew dekh lo")
    return news


def watch(data: pathlib.Path, state: dict, now: datetime.datetime, see=see, certs=certs, domains=domains) -> tuple[str, bool]:
    """For chores.py: what to tell him, and whether there is news. state is kept from one look to the next."""
    if not (urls := listed(data, now)):
        return NONE, False
    if (found := see(urls)) is None:
        return "Laptop ka net nahi chal raha, sites nahi dekh payi", False
    fails, down, back = state.setdefault("fails", {}), {}, []
    for url in [u for u in fails if u not in found]:
        del fails[url]  # he took it out
    for url, why in found.items():
        if why:
            fails[url] = fails.get(url, 0) + 1
            if fails[url] == 2:  # the second look in a row, and nothing more until it is back
                down[url] = why
        elif fails.pop(url, 0) >= 2:
            back.append(name(url))
    news = [f"Tumhari {'site' if len(down) == 1 else f'{len(down)} sites'} nahi khul rahi, {told(down)}"] if down else []
    news += [f"Wapas chal rahi hai: {', '.join(back)}"] if back else []
    if state.get("certs") != (day := f"{now:%Y-%m-%d}"):
        state["certs"] = day
        news += ending(certs([u for u, why in found.items() if not why]))
        try:
            ends = domains(urls)
            edit(data, lambda d: d.update(domains=ends))
            news += paying(ends, now.date(), state.setdefault("paid", {}))
        except Exception:  # IANA's list didn't come: tomorrow
            pass
    bad = {u: why for u, why in found.items() if why}
    return ". ".join(news) + "." if news else f"{len(urls)} sites me se {len(urls) - len(bad)} chal rahi hain" + (f". Nahi khuli, {told(bad)}" if bad else ""), bool(news)


def report(data: pathlib.Path, now: datetime.datetime | None = None, see=see, certs=certs) -> str:
    """The answer to "meri sites ka haal": a fresh look at each one."""
    if not (urls := listed(data, now)):
        return NONE
    with ThreadPoolExecutor(2) as pool:
        pages, days = pool.submit(see, urls), pool.submit(certs, urls)
        found, days = pages.result(), days.result()
    if found is None:
        return "Abhi laptop ka net nahi chal raha, isliye dekh nahi payi."
    bad = {u: why for u, why in found.items() if why}
    days = {h: c for h, c in days.items() if not any(urlparse(u).hostname == h for u in bad)}
    text = [f"{len(urls)} sites me se {len(urls) - len(bad)} chal rahi hain. Nahi khuli, {told(bad)}." if bad
            else f"Saari {len(urls)} sites chal rahi hain." if len(urls) > 1 else f"{name(urls[0])} chal rahi hai."]
    if soon := ending(days):
        text.append(". ".join(soon) + ".")
    elif days:
        host, (left, _) = min(days.items(), key=lambda x: x[1][0])
        text.append(f"Certificate sab theek hain, sabse pehle {host} ka khatam hoga, {int(left)} din me.")
    if ends := {n: day for n, day in edit(data).get("domains", {}).items() if any(n in u for u in urls)}:  # from the day's look, no registry is asked now
        n, day = min(ends.items(), key=lambda x: x[1])
        text.append(f"Domain me sabse pehle {n} khatam hoga, {datetime.date.fromisoformat(day):%d %b %Y} ko.")
    return " ".join(text)


def handle(said: str, data: pathlib.Path) -> str | None:
    """said: his sentence in the Roman words of hindi.py. The answer, or None when it is about something else."""
    if ASK.match(said):
        return report(data)
    if m := ADD.match(said):
        if not (url := clean(m["url"])) or not netsafe.public_url(url):
            return "Ye address internet pe nahi mila. Poora naam likho, jaise: example.com pe nazar rakho."
        edit(data, lambda d: d.update(add=sorted({*d.get("add", []), url}), drop=[u for u in d.get("drop", []) if u != url]))
        return f"Theek hai, {name(url)} pe nazar rakhungi."
    if m := DROP.match(said):
        part, urls = name(m["name"]).rstrip("/"), listed(data)
        hits = [u for u in urls if name(u).lower() == part] or [u for u in urls if part in name(u).lower()]
        if len(hits) != 1:
            return f"Is naam ki {len(hits)} sites hain: {', '.join(map(name, hits))}. Poora naam bolo." if hits else "Is naam ki koi site meri list me nahi hai."
        edit(data, lambda d: d.update(add=[u for u in d.get("add", []) if u != hits[0]], drop=sorted({*d.get("drop", []), hits[0]})))
        return f"Theek hai, {name(hits[0])} ko ab nahi dekhungi."
    return None


if __name__ == "__main__":
    import config

    print(report(config.DATA))
