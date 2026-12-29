"""His Claude Code, opened as the account he names, in the project he names, with the prompt he says.

    "account 5 se claude code kholo"
    "claude 2 kholo shiori me"
    "account 3 se claude code kholo radar me aur bolo: login page ka bug theek karo"
    "open claude code with account 1 in ben10 and tell it to run the tests"

A window of its own opens on the laptop and runs his launcher (~/.claude-launcher/claude-pick.ps1) with the number, so whatever
that launcher does for an account, the company ones (3 to 7) too, happens as when he types `claude 5` himself. She picks no
account: without a number she asks. The prompt goes to that window and nowhere else: not to her own Claude, which may be another
account, and into no log. server.py runs this only for his own words from the laptop or Tailscale, and the guard lets no model
start Claude Code or read an account's folder (rules.py).
"""
import os
import pathlib
import re
import shutil
import subprocess
from dataclasses import dataclass

import hindi

PICK = pathlib.Path(os.environ.get("SHANI_CLAUDE_PICK") or pathlib.Path.home() / ".claude-launcher" / "claude-pick.ps1")
NUM = {**{str(i): str(i) for i in range(1, 10)}, "ek": "1", "do": "2", "teen": "3", "char": "4", "chaar": "4", "paanch": "5", "panch": "5", "chhe": "6",
       "saat": "7", "aath": "8", "nau": "9", "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9"}
CC = r"\bclaude(?: code)?\b"
GO = r"\b(?:kholo|khol|open|chalao|chala|start|chalu|launch|shuru)\b"
ACCOUNT = re.compile(rf"(?:\baccount (?:number |no )?|{CC} (?:account )?)(?P<n>{'|'.join(NUM)})\b")
SAY = re.compile(r"(?:^| )(?:aur |phir |fir |and |then )?(?:(?:usse |use |usko |isse |isko )?(?:bolo|bol do|kaho|keh do|kehna|poochho|pucho)|(?:ye |yeh )?prompt(?: do| de do| dena| hai)?"
                 r"|tell it(?: to)?|ask it(?: to)?|say|with (?:the )?prompt) (?P<prompt>.+)$")
FILL = set("se pe par wala wale ko me mein in with on the my mera mere project projects folder repo ke ka ki andar aur phir please zara shani hey ek naya nayi new "
           "terminal window session karo kar do de account number no using from for code claude ab abhi jaldi and".split())


@dataclass
class Open:
    n: str        # "5", or "" when he named no account
    project: str  # what he called the folder, "" for the projects folder itself
    prompt: str   # in his own words


def _rest(text: str, said: str, start: int) -> str:
    n = len(said[:start].split())
    parts = text.split(None, n)
    return parts[n].strip() if len(parts) > n else ""


def match(text: str) -> Open | None:
    """The wish to open Claude Code, else None. A sentence that only talks about Claude Code is none."""
    text = re.sub(r":\s", " ", text, count=1)  # "... aur bolo: ..." and "और बोलो: ..."
    t = hindi.roman(text)
    if not re.search(CC, t):
        return None
    said = SAY.search(t)
    head = t[:said.start()] if said else t
    account = ACCOUNT.search(head)
    if not re.search(CC, head) or not (re.search(GO, head) or said and account) or len(head.split()) > 12:
        return None
    if not account and "claude code" not in head:  # "claude kholo" is the site claude.ai (system.py)
        return None
    rest = head[:account.start()] + " " + head[account.end():] if account else head
    left = [w for w in re.sub(GO, " ", rest).split() if w not in FILL]
    if len(left) > 3:  # more than a folder's name: he is asking something
        return None
    return Open(NUM[account["n"]] if account else "", " ".join(left), _rest(text, t, said.start("prompt")).lstrip("-–— ") if said else "")


def folder(said: str, root: pathlib.Path) -> pathlib.Path | None:
    """The project he means: its name as he says it, or the words its name begins with. None when no folder fits."""
    if not said:
        return root
    key, dirs = re.sub(r"[\W_]+", "", said), [d for d in root.iterdir() if d.is_dir() and not d.name.startswith(".")]
    same = [d for d in dirs if re.sub(r"[\W_]+", "", d.name.lower()) == key]
    near = [d for d in dirs if all(any(part.startswith(w) for part in re.split(r"[\W_]+", d.name.lower())) for w in said.split())]
    return same[0] if same else min(near, key=lambda d: len(d.name)) if near else None


def command(n: str, prompt: str, pick: pathlib.Path = PICK, which=shutil.which) -> list[str]:
    """What runs in the new window. Every part is one argument of its own, with no shell in between: his prompt may hold
    quotes, & and %, and none of it is ever read as a command."""
    shell = which("pwsh") or which("powershell") or "powershell"
    if "pwsh" not in pathlib.Path(shell).name.lower():  # the old PowerShell loses a " on the way to a program
        prompt = prompt.replace('"', "'")
    return [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(pick), n, *([prompt] if prompt else [])]


def run(want: Open, root: pathlib.Path, home: pathlib.Path | None = None, pick: pathlib.Path = PICK, popen=subprocess.Popen) -> str:
    home = home or pathlib.Path.home()
    if not want.n:
        return "Kis account se? Aise bolo: account 2 se claude code kholo."
    if not (home / f".claude-acc{want.n}").is_dir():
        return f"Account {want.n} is laptop pe nahi hai."
    if not pick.is_file():
        return "Tumhara Claude launcher nahi mila, isliye khol nahi payi."
    if not (where := folder(want.project, root)):
        return f"Projects me {want.project} naam ka folder nahi mila."
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}  # the window starts as his own terminal would
    try:
        popen(command(want.n, want.prompt, pick), cwd=where, env=env, creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    except OSError as e:
        return f"Claude Code nahi khula: {type(e).__name__}"
    return f"Account {want.n} se Claude Code khol diya" + (f", {where.name} me." if want.project else ".") + (" Prompt de diya." if want.prompt else "")
