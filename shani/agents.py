"""Agent templates: ready-made jobs started with one line, like openjarvis's recipes.

    "agent research: best free vector database for 2026"
    "agent job_hunt"          "agent mail_triage"          "agent market_scan: RELIANCE, ITC"
    "agent daily_review"      "agent laptop_care"      "LinkedIn ke liye post likho"

Each template is a TOML file in shani/agents/ (name, description, mode, prompt with {input}). Add your own by dropping
a file there. mode "limited" runs with Shani's own tools; "full" (the whole laptop) only from the laptop or Tailscale.
say (optional) is a pattern for how he asks for it without the word "agent", in the Roman words of hindi.py.
A chore can run one too: python shani/chores.py add review "daily 21:00" ask "agent:daily_review"
"""
import pathlib
import re
import tomllib

import hindi

FOLDER = pathlib.Path(__file__).resolve().parent / "agents"
START = {"chalao", "karo", "start karo", "chalu karo"}  # "agent job hunt chalao" gives it no input


def load(folder: pathlib.Path = FOLDER) -> dict[str, dict]:
    out = {}
    for f in sorted(folder.glob("*.toml")):
        try:
            t = tomllib.loads(f.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if {"name", "description", "prompt"} <= set(t) and t.get("mode", "limited") in ("limited", "full"):
            out[t["name"]] = {"name": t["name"], "description": t["description"], "mode": t.get("mode", "limited"),
                              "prompt": t["prompt"], "say": t.get("say", "")}
    return out


def match(text: str, folder: pathlib.Path = FOLDER) -> tuple[dict, str] | None:
    """(template, input) when the text starts with "agent <name>" (or "agent:<name>") or asks for one in his own words, which are
    then the input, else None. Spoken too: "एजेंट जॉब हंट"."""
    said = hindi.roman(text)
    if not said.startswith("agent"):
        w = said.split()  # the wish stands at the start or the end; between them may be a whole post he pasted
        ends = [" ".join(w[:12]), " ".join(w[-12:])]
        return next(((t, text) for t in load(folder).values() if t["say"] and any(re.search(t["say"], e) for e in ends)), None)
    for name, t in load(folder).items():
        call = re.compile(rf"^\s*agent[\s:]+{name.replace('_', '[_ ]')}\b[\s:,-]*(.*)$", re.I | re.S)
        if m := call.match(text):
            given = m[1].strip()
        elif m := call.match(said):
            given = hindi.own(text, *m.span(1))
        else:
            continue
        return t, "" if hindi.roman(given) in START else given
    return None


def expand(t: dict, user_input: str) -> str:
    return t["prompt"].replace("{input}", user_input.strip() or "(kuch nahi)")
