"""One name for several things: "routine banao coding: vs code kholo, github kholo, volume 30", and from then on "coding mode".

    "routine banao coding: vs code kholo, github kholo, volume 30"     also "... coding jisme vs code kholo phir github kholo"
    "coding mode", "coding routine chalao"
    "routines batao", "coding routine hatao"

A step is one of the commands she does at once and by herself (system.py, pc.py), in his own words. What asks a question first
(a force close, a cleanup, shutting down) can't be a step, and neither can typing, pasting or Enter. server.py checks every step
again when it runs them, only for his own words from the laptop or Tailscale. No model can make or change a routine: there is no
tool for it, and the guard lets no tool name routines.json (rules.HIS_FILE), because what stands in it runs later as if he said it.
"""
import json
import pathlib
import re
from dataclasses import dataclass

import hindi

NAME = r"[a-z0-9]+(?: [a-z0-9]+){0,2}"
MAKE = re.compile(rf"^routine (?:banao|bana do|bana|jodo|save karo) (?P<name>{NAME})$")
RUN = re.compile(rf"^(?P<name>{NAME}) (?:mode|routine)(?: chalao| chala do| chalu karo| lagao| karo| on| shuru karo)?$")
LIST = re.compile(r"^(?:mere )?routines?(?: batao| dikhao| kya hain| kaun se hain)$|^kaun se routines? hain$")
DROP = re.compile(rf"^(?P<name>{NAME}) routine (?:hatao|hata do|delete karo|mita do)$")
STEPS = re.compile(r"\s*(?:,|;| phir | aur phir | uske baad | then )\s*")
MOST, LONGEST = 20, 10  # routines, and steps in one


@dataclass
class Run:
    name: str
    steps: list[str]


def _all(data: pathlib.Path) -> dict[str, list[str]]:
    try:
        return json.loads((data / "routines.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _keep(data: pathlib.Path, routines: dict) -> None:
    (data / "routines.json").write_text(json.dumps(routines, ensure_ascii=False, indent=1), encoding="utf-8")


def handle(text: str, data: pathlib.Path, step_ok) -> str | Run | None:
    """What she says, or the routine to run, or None when the sentence is not about routines. step_ok(step): she can do that
    step at once and without a question."""
    said, routines = hindi.roman(text), _all(data)
    head, colon, rest = text.partition(":")
    if not colon and (cut := re.search(r"\bjisme\b|\bजिसमें\b|\bजिसमे\b", text)):
        head, rest = text[:cut.start()], text[cut.end():]
    if rest.strip() and (m := MAKE.match(hindi.roman(head))):
        name, steps = m["name"], [s.strip(" .") for s in STEPS.split(rest.strip()) if s.strip(" .")]
        bad = [s for s in steps if not step_ok(s)]
        if bad:  # what he wanted typed or copied is not said back: it may be a password
            shown = "likhne ya copy karne wala step" if re.match(r"(?:ye |yeh )?(?:type|copy)\b", hindi.roman(bad[0])) else bad[0][:60]
            return f"Ye step routine me nahi ja sakta: {shown}. Routine me sirf wo kaam jaate hain jo main turant aur bina pooche karti hoon."
        if not steps or len(steps) > LONGEST:
            return f"Ek routine me 1 se {LONGEST} kaam ho sakte hain."
        if step_ok(f"{name} mode") or name not in routines and len(routines) >= MOST:
            return f"{name} naam nahi chalega, koi aur naam do." if step_ok(f"{name} mode") else f"{MOST} routines ho chuke hain, pehle ek hatao."
        routines[name] = steps
        _keep(data, routines)
        return f"{name.title()} routine ban gaya, {len(steps)} kaam. Chalane ke liye bolo: {name} mode."
    if LIST.match(said):
        if not routines:
            return "Abhi koi routine nahi hai. Banane ke liye bolo: routine banao coding: vs code kholo, github kholo."
        return "Routines: " + "; ".join(f"{name} ({len(steps)} kaam)" for name, steps in routines.items()) + "."
    if (m := DROP.match(said)) and m["name"] in routines:
        del routines[m["name"]]
        _keep(data, routines)
        return f"{m['name'].title()} routine hata diya."
    if (m := RUN.match(said)) and m["name"] in routines:
        return Run(m["name"], routines[m["name"]])
    return None
