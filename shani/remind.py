"""Reminders, timers and alarms by voice, without the model:

    "10 minute baad yaad dilana ki chai dekhni hai"      "20 minute ka timer lagao"
    "kal subah 9 baje yaad dilana interview hai"         "subah 7 baje ka alarm lagao"

parse() finds the time and what is left of the sentence. chores.py keeps it as a one-off "say" chore, so it survives a
restart, is spoken on the laptop and sent to the phone, also in quiet hours: he picked that time himself. An alarm rings
for about 45 seconds; "stop" ends it. A sleeping laptop stays silent and speaks when it wakes.
"""
import datetime
import re

import hindi

_W = rf"{'|'.join(hindi.NUMBERS)}|dedh|dhai"
ASK = re.compile(r"\b(?:yaad (?:dilana|dila (?:do|dena|dijiye)|karana|karwana|rakhwana)|remind(?:er)?(?: me)?|alarm|timer)\b")
IN = re.compile(rf"\b(\d+(?:\.\d+)?|{_W}) (second|minute|min|ghante|ghanta|hour)s?(?: (?:ke )?(?:baad|me|mein|ka|ki|ke liye))?\b")
_PART = "subah|dopahar|shaam|raat"
AT = re.compile(rf"\b(?:(aaj|kal|parso) )?(?:ko )?(?:({_PART}) )?(?:ko |ke |me )?(?:(sadhe|sava|paune) )?(\d{{1,2}}|{_W})(?:[:.]([0-5]\d))?"
                rf"(?: baje|(?<=:\d\d))(?: ({_PART})\b)?(?: (?:ka|ki|ke liye|pe|ko)\b)?")
# left to the brain, which has the chores tools: taking one off, asking about one, and days parse() doesn't know
OTHER = re.compile(r"^kya\b|\b(?:alarm|timer|remind\w*)\b.*\b(?:band|cancel|hatao|delete|off|kya|kab|kitn[aei])\b|\b(?:cancel|hatao|delete)\b.*\b(?:alarm|timer|remind)"
                   r"|\b(?:har|roz|daily|weekly|monthly|hafte|mahine|weekend|(?:mon|tues|wednes|thurs|fri|satur|sun)day|\w+va+r"
                   r"|\d+ (?:tarikh|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*)\b"
                   r"|हर|रोज|वार\b|मंडे|ट्यूसडे|वेडनेसडे|थर्सडे|फ्राइडे|सैटरडे|संडे|हफ्ते|महीने|\d+ (?:जन|फर|मार्च|अप्र|मई|जून|जुल|अग|सित|अक्|नव|दिस)")
SMALL = set("ki ka ke ko mujhe ek lagao laga do set karo kar de dena please zara bhi aur baad me to na shani hey ye in at pe".split())


def _number(w: str) -> float:
    return {**hindi.NUMBERS, "dedh": 1.5, "dhai": 2.5}.get(w) or float(w)


def _clock(m: re.Match, now: datetime.datetime, alarm: bool) -> datetime.datetime | None:
    day, before, shift, h, mm, after = m.groups()
    part, said = before or after, _number(h)
    hour, minute = int(said), int(mm or 0) + round(said % 1 * 60) + {"sadhe": 30, "sava": 15, "paune": -15}.get(shift, 0)
    if hour > 23:
        return None
    days = {"kal": 1, "parso": 2}.get(day, 0)
    if day == "kal" and now.hour < 4 and part != "raat":
        days = 0  # said after midnight, before sleeping: the morning that comes next
    if hour <= 12:
        hour %= 12
        if part in ("dopahar", "shaam") or (part == "raat" and hour >= 6) or (not part and days and 0 <= hour < 7 and not alarm):
            hour += 12  # "kal 5 baje" is the afternoon, or the morning for an alarm; "raat 2 baje" is after midnight
        elif part == "raat" and day == "kal" and hour < 6:
            days += 1
    t = now.replace(hour=hour, minute=0, second=0, microsecond=0) + datetime.timedelta(days=days, minutes=minute)
    if not day:  # the next time the clock shows it
        while t <= now:
            t += datetime.timedelta(hours=24 if part or said >= 13 else 12)
    return t if t > now else None


def parse(text: str, now: datetime.datetime) -> tuple[datetime.datetime, str] | None:
    """(when, what to say) for a sentence that asks for a reminder, a timer or an alarm at a time, else None."""
    t = hindi.roman(text)
    ask = ASK.search(t)
    if not ask or len(t) > 200 or OTHER.search(t):
        return None
    times = [*AT.finditer(t), *IN.finditer(t)]
    if len(times) > 1:  # "9 baje yaad dilana ki 5 baje meeting hai" rings at 9; any other pair is for the brain
        times = [m for m in times if m.end() <= ask.start()] if t[ask.end():].startswith(" ki ") else []
    if len(times) != 1:
        return None
    m = times[0]
    if m.re is AT:
        when = _clock(m, now, "alarm" in t)
    else:
        seconds = _number(m[1]) * {"s": 1, "m": 60}.get(m[2][0], 3600)
        when = now + datetime.timedelta(seconds=seconds) if 5 <= seconds <= 366 * 86400 else None
    if when is None:
        return None
    # his own words, without the time, the asking and the small words at both ends
    used = {i for x in (ask, m) for i in range(len(t[:x.start()].split()), len(t[:x.end()].split()))}
    left = [(w, own) for i, (w, own) in enumerate(zip(t.split(), hindi.words(text), strict=True)) if i not in used]
    while left and left[0][0] in SMALL:
        left.pop(0)
    while left and left[-1][0] in SMALL:
        left.pop()
    what = " ".join(own for _, own in left)
    return when, what or ("Alarm." if "alarm" in t else "Time ho gaya.")


def when_said(when: datetime.datetime, now: datetime.datetime) -> str:
    gap = (when - now).total_seconds()
    if gap < 90:
        return f"{round(gap)} second me"
    if gap < 3600:
        return f"{round(gap / 60)} minute me"
    day = {0: "aaj", 1: "kal", 2: "parso"}.get((when.date() - now.date()).days, f"{when:%d %b}")
    return f"{day} {when:%I:%M %p}".replace(" 0", " ")
