"""Night suggestions you approve in the morning (openjarvis's proactive agent, without spending tokens at night).

Every night at 22:30 the "proposals" chore looks at what's open and writes up to five suggestions for tomorrow:
Shiori tasks past their date, Radar jobs waiting on you, repos with commits not pushed, low disk, old downloads.
The morning brief reads them out with numbers. Say "sujhaav 2 karo" (or "proposal 2") and Shani does that one as an
ordinary request: from the laptop or Tailscale only, through the guard, so anything risky still asks you first.
Nothing is done at night, and a suggestion nobody picks expires the next night.
"""
import datetime
import json
import pathlib
import re

import hindi

PICK = re.compile(r"^\s*(sujhaa?v|sujhav|suggestion|proposal)\s*(?:no\.?|number)?\s*(\d|ek|do|teen|char|paanch)\s*(karo|kar do|chalao|do it)?\s*[.!]?\s*$", re.I)


def build(ctx, sources: dict | None = None) -> list[dict]:
    """sources: name -> callable returning data; real ones are used when not given (tests pass fakes)."""
    import chores

    s = sources or {}
    out: list[dict] = []

    def add(text: str, action: str) -> None:
        if len(out) < 5:
            out.append({"n": len(out) + 1, "text": text, "action": action})

    try:
        tasks = s["tasks"]() if "tasks" in s else _shiori_late(ctx.now)
        for t in tasks[:2]:
            add(f"Shiori: '{t['title']}' ki date {t['due']} thi; aaj ke stack me daal du?",
                f"Shiori me task '{t['title']}' ko aaj ke stack me daal do (shiori_task ya app me).")
    except Exception:
        pass
    try:
        parked = s["parked"]() if "parked" in s else __import__("links").radar_needs_you()
        if parked:
            add(f"Radar: {len(parked)} job tumhare liye ruki hain; list aur form ke link bata du?",
                "radar_needs_you se aaj ki NEEDS YOU jobs batao: company, wajah aur form ka link. Kuch submit mat karna.")
    except Exception:
        pass
    for check, text, action in (
        (chores.check_git, "Git: {msg}; push kar du?", "Jin repos me commit push baaki hain unme `git status` dekho aur mujhse poochh ke push karo."),
        (chores.check_disk, "{msg}; Storage settings kholu?", "Storage settings kholo (ms-settings:storagesense) aur batao kya saaf ho sakta hai."),
        (chores.check_downloads, "{msg}", "Downloads ki 30 din purani files ek Downloads\\_old folder me rakhne ka plan batao, phir mujhse poochh ke karo."),
    ):
        try:
            fn = s.get(check.__name__) or check
            msg, alert = fn(chores.Ctx(ctx.data, ctx.workdir, {}, ctx.now))
            if alert:
                add(text.format(msg=msg), action)
        except Exception:
            continue
    day = (ctx.now + datetime.timedelta(days=1)).date().isoformat()
    (ctx.data / "proposals.json").write_text(json.dumps({"for": day, "items": out}, ensure_ascii=False), encoding="utf-8")
    return out


def _shiori_late(now: datetime.datetime) -> list[dict]:
    import links

    rows = links.shiori_rows(params={"select": "data", "tbl": "eq.tasks", "deleted": "eq.false"})
    tomorrow = (now + datetime.timedelta(days=1)).date().isoformat()
    late = [r["data"] for r in rows if not r["data"].get("done") and r["data"].get("due") and r["data"]["due"] < tomorrow
            and not r["data"].get("today")]
    return sorted(late, key=lambda t: t["due"])


def current(data: pathlib.Path, today: datetime.date | None = None) -> list[dict]:
    f = data / "proposals.json"
    if not f.exists():
        return []
    d = json.loads(f.read_text(encoding="utf-8"))
    if d.get("for") != (today or datetime.date.today()).isoformat():
        return []
    return [i for i in d["items"] if not i.get("done")]


def pick(data: pathlib.Path, text: str, today: datetime.date | None = None) -> dict | None:
    """The suggestion a "sujhaav 2 karo" asks for (marked done), or None."""
    m = PICK.match(hindi.roman(text))
    if not m:
        return None
    number = int(hindi.NUMBERS.get(m[2].lower(), 0) or m[2])
    f = data / "proposals.json"
    items = current(data, today)
    hit = next((i for i in items if i["n"] == number), None)
    if hit:
        d = json.loads(f.read_text(encoding="utf-8"))
        for i in d["items"]:
            if i["n"] == hit["n"]:
                i["done"] = True
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return hit


def brief_line(data: pathlib.Path, today: datetime.date | None = None) -> str | None:
    items = current(data, today)
    if not items:
        return None
    return "Kal raat ke sujhaav: " + " ".join(f"{i['n']}) {i['text']}" for i in items) + " Jo chahiye bolo, jaise 'sujhaav 1 karo'."
