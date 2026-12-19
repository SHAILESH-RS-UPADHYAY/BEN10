"""Agent templates: ready-made jobs started with one line, like openjarvis's recipes.

    "agent research: best free vector database for 2026"
    "agent job_hunt"          "agent mail_triage"          "agent market_scan: RELIANCE, ITC"
    "agent daily_review"      "agent laptop_care"

Each template is a TOML file in shani/agents/ (name, description, mode, prompt with {input}). Add your own by dropping
a file there. mode "limited" runs with Shani's own tools; "full" (the whole laptop) only from the laptop or Tailscale.
A chore can run one too: python shani/chores.py add review "daily 21:00" ask "agent:daily_review"
"""
import pathlib
import re
import tomllib

FOLDER = pathlib.Path(__file__).resolve().parent / "agents"
CALL = re.compile(r"^\s*agent[\s:]+([a-z_]+)\b[\s:,-]*(.*)$", re.I | re.S)


def load(folder: pathlib.Path = FOLDER) -> dict[str, dict]:
    out = {}
    for f in sorted(folder.glob("*.toml")):
        try:
            t = tomllib.loads(f.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if {"name", "description", "prompt"} <= set(t) and t.get("mode", "limited") in ("limited", "full"):
            out[t["name"]] = {"name": t["name"], "description": t["description"], "mode": t.get("mode", "limited"),
                              "prompt": t["prompt"]}
    return out


def match(text: str, folder: pathlib.Path = FOLDER) -> tuple[dict, str] | None:
    """(template, input) when the text starts with "agent <name>" (or "agent:<name>"), else None."""
    m = CALL.match(text)
    if not m:
        return None
    t = load(folder).get(m[1].lower())
    return (t, m[2].strip()) if t else None


def expand(t: dict, user_input: str) -> str:
    return t["prompt"].replace("{input}", user_input.strip() or "(kuch nahi)")
