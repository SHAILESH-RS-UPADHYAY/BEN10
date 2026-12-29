"""What is set up on this laptop and what is still missing, one line each.

    python shani/doctor.py          (exit code 1 if something is missing)
    GET /doctor                     (this laptop or Tailscale only)

Like `brew doctor` or `flutter doctor`: every check answers ok, missing or skip, and a missing one names the
single next command or doc section. It only reads; it installs and changes nothing. A secret is only checked
for being there, its value never reaches the output.
"""
import importlib.util
import os
import pathlib
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))

import config  # noqa: E402
import keys  # noqa: E402
import library  # noqa: E402
import local  # noqa: E402
import outreach  # noqa: E402
import sources  # noqa: E402
import voice  # noqa: E402

REPO = config.HERE.parent
SECRETS = {  # name -> (what it is for, where the steps are)
    "SHANI_TOKEN": ("HUD aur phone ka token", ""),
    "RADAR_URL": ("Radar ka address", "docs/LINKS.md > Radar"),
    "RADAR_SHANI_TOKEN": ("Radar ka personal token", "docs/LINKS.md > Radar"),
    "CALENDAR_ICS_URL": ("calendar ka private iCal address", "docs/EXTRAS.md > Calendar"),
    "GMAIL_USER": ("mail check aur draft ka Gmail address", "docs/MAIL.md"),
    "GMAIL_APP_PASSWORD": ("mail check aur draft ka app password", "docs/MAIL.md"),
    "HUNTER_API_KEY": ("kaunsa LinkedIn connection founder hai, aur uska mail", "docs/OUTREACH.md"),
}
PLAIN = {"RADAR_URL"}  # not secret: typed with input(), so a typo shows on screen


def save_cmd(name: str) -> str:
    """The one command that stores a value: a window of keys.py, or a prompt. Secrets are not shown on screen and don't get into the shell history."""
    if window := next((w for w, k in keys.KEYS.items() if name in [field[0] for field in k[3]]), None):
        return f"python shani/keys.py {window}"
    ask = f"input('{name}: ')" if name in PLAIN else f"getpass.getpass('{name}: ')"
    return f"python -c \"import keyring, getpass; keyring.set_password('shani', '{name}', {ask})\""


def stored(name: str) -> str | None:
    """Where a secret lives: 'keyring', 'env' or None. Never returns the value."""
    try:
        import keyring

        if keyring.get_password(config.SERVICE, name):
            return "keyring"
    except Exception:  # no keyring package or no backend: check_keyring() reports that
        pass
    return "env" if os.environ.get(name) else None


def run(*cmd: str) -> tuple[int, str]:
    """Return code and first output line; 127 when the program isn't installed."""
    exe = shutil.which(cmd[0])
    if not exe:
        return 127, ""
    try:
        p = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return p.returncode, ((p.stdout or p.stderr).strip().splitlines() or [""])[0]


def http_get(url: str, headers: dict | None = None):
    import httpx

    return httpx.get(url, headers=headers or {}, timeout=15)  # redirects are not followed: a token never travels on


def row(name: str, status: str, detail: str = "", fix: str = "") -> dict:
    return {"name": name, "status": status, "detail": detail, "fix": fix}


def check_keyring(find=importlib.util.find_spec) -> dict:
    if find("keyring"):
        return row("keyring", "ok")
    return row("keyring", "missing", "iske bina secret Credential Manager me nahi ja sakte", "pip install keyring")


def check_secrets(stored=stored) -> list[dict]:
    out = []
    for name, (what, doc) in SECRETS.items():
        where = stored(name)
        if where == "keyring":
            out.append(row(name, "ok", "Credential Manager me hai"))
        elif where == "env":
            out.append(row(name, "ok", "abhi env variable me hai; Credential Manager behtar", save_cmd(name)))
        else:
            out.append(row(name, "missing", what + (f" ({doc})" if doc else ""), save_cmd(name)))
    return out


def check_pin(data: pathlib.Path) -> dict:
    if (data / "pin.json").exists():
        return row("guard PIN", "ok")
    return row("guard PIN", "missing", "laal kaam approve nahi honge", "python shani/guard/approvals.py set-pin")


def check_server(get=http_get, port: int = config.PORT) -> dict:
    try:
        code = get(f"http://127.0.0.1:{port}/doctor").status_code  # no token sent: 401 means the route is there
    except Exception:
        return row("Shani server", "missing", "chal nahi raha", "python shani/server.py")
    if code == 404:
        return row("Shani server", "missing", "purana code chal raha hai (/doctor nahi mila)", "server band karke dobara chalao")
    return row("Shani server", "ok", f"port {port}")


def check_claude(run=run) -> dict:
    code, line = run("claude", "--version")
    if code == 0:
        return row("Claude Code", "ok", line)
    return row("Claude Code", "missing", "claude command nahi mila", "npm install -g @anthropic-ai/claude-code")


def check_ollama(get=http_get, which=shutil.which) -> dict:
    name = f"Ollama ({local.MODEL})"
    try:
        models = [m.get("name", "") for m in get(local.HOST + "/api/tags").json().get("models", [])]
    except Exception:
        if not which("ollama"):
            return row(name, "missing", "install nahi hai", "winget install Ollama.Ollama")
        return row(name, "missing", "Ollama chal nahi raha", "ollama serve")
    if (local.MODEL if ":" in local.MODEL else local.MODEL + ":latest") in models:
        return row(name, "ok")
    return row(name, "missing", "model pull nahi hua", f"ollama pull {local.MODEL}")


def check_docker(run=run) -> dict:
    code, _ = run("docker", "info", "--format", "{{.ServerVersion}}")
    if code == 0:
        return row("Docker (sandbox)", "ok")
    if code == 127:
        return row("Docker (sandbox)", "missing", "install nahi hai", "winget install Docker.DockerDesktop")
    return row("Docker (sandbox)", "missing", "install hai par chal nahi raha", "Docker Desktop kholo")


def check_drive() -> dict:
    d = sources.drive_dir()
    if d.is_dir():
        return row("Drive folder", "ok", str(d))
    return row("Drive folder", "missing", f"{d} nahi mila (ya SHANI_DRIVE_DIR set karo)", "winget install Google.GoogleDrive")


def check_windows_mcp(which=shutil.which) -> dict:
    if os.environ.get("SHANI_WINDOWS_MCP") != "1":
        return row("Windows-MCP", "skip", "SHANI_WINDOWS_MCP=1 nahi hai")
    if which("uvx"):
        return row("Windows-MCP", "ok", "uvx hai; windows-mcp pehli baar chalne pe khud aata hai")
    return row("Windows-MCP", "missing", "uv nahi mila", "winget install astral-sh.uv")


def check_voice(data: pathlib.Path, python: pathlib.Path = voice.PYTHON, big: pathlib.Path = voice.BIG) -> dict:
    """"Hey Shani": its own .venv, the Hinglish model, and what the running listener last said."""
    if not python.exists():
        return row("Hey Shani", "missing", "voice ka .venv nahi bana", "docs/VOICE.md > Laptop pe lagana")
    if (data / "voice.off").exists():
        return row("Hey Shani", "ok", "band rakha hai; HUD me likho: sunna chalu karo")
    model = "bada Hinglish model" if big.is_dir() else "chhota model (bada: docs/VOICE.md)"
    log = data / "voice.log"
    said = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
    if why := voice.why_ended(said):  # a package of hers is gone or broken: the same ones go in again
        return row("Hey Shani", "missing", why, voice.REPAIR)
    return row("Hey Shani", "ok", f"{model}; {voice.last_state(said) or 'server chalu hote hi sunna shuru karegi'}")


def startup_dir() -> pathlib.Path:
    return pathlib.Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def check_autostart(startup: pathlib.Path | None = None) -> dict:
    if any((startup or startup_dir()).glob("Shani*")):
        return row("autostart", "ok", "Startup folder se")
    return row("autostart", "missing", "login pe Shani khud nahi chalegi", "python shani/start.py --setup")


def check_precommit(which=shutil.which, repo: pathlib.Path = REPO) -> dict:
    if not which("pre-commit"):
        return row("pre-commit", "missing", "install nahi hai", "pip install pre-commit")
    if not (repo / ".git" / "hooks" / "pre-commit").exists():
        return row("pre-commit", "missing", "hook nahi laga", "pre-commit install")
    return row("pre-commit", "ok")


def check_tailscale(run=run) -> dict:
    code, _ = run("tailscale", "status")
    if code == 0:
        return row("Tailscale", "ok")
    if code == 127:
        return row("Tailscale", "missing", "install nahi hai (phone ke liye, docs/PHONE.md)", "winget install Tailscale.Tailscale")
    return row("Tailscale", "missing", "sign-in nahi hua ya band hai (docs/PHONE.md)", "tailscale up")


def check_shiori(data: pathlib.Path) -> dict:
    if (data / ".shiori-session.json").exists():
        return row("Shiori sign-in", "ok")
    return row("Shiori sign-in", "missing", "Shani Shiori me likh ya padh nahi sakti",
               "Shani se bolo: shiori login <tumhara email> (docs/LINKS.md > Shiori)")


def check_connections(data: pathlib.Path) -> dict:
    if outreach._all(data, "1 LIMIT 1"):
        return row("LinkedIn connections", "ok", outreach.memo(data, "trouble"))
    return row("LinkedIn connections", "missing", "list abhi nahi aayi (docs/OUTREACH.md)", "Shani se bolo: founders ko mail likho")


def check_radar(secret=config.secret, get=http_get) -> dict:
    url, tok = secret("RADAR_URL"), secret("RADAR_SHANI_TOKEN")
    if not (url and tok):
        return row("Radar route", "skip", "RADAR_URL aur RADAR_SHANI_TOKEN pehle")
    try:
        r = get(url.rstrip("/") + "/api/shani?view=matches&min=0&limit=1", {"Authorization": f"Bearer {tok}"})
    except Exception as e:
        return row("Radar route", "missing", f"jawab nahi aaya ({type(e).__name__})", "docs/LINKS.md > Radar")
    if r.status_code == 401:
        return row("Radar route", "missing", "401: laptop ka token server ke SHANI_TOKEN_SHA256 se nahi milta",
                   "docs/LINKS.md > Radar ke 3 step")
    try:
        rows = r.json().get("matches") if r.status_code == 200 else None
    except ValueError:
        rows = None
    if rows is None:
        return row("Radar route", "missing", f"HTTP {r.status_code}, jobs ki list nahi", "docs/LINKS.md > Radar")
    if not rows:  # the token is right but SHANI_USER_ID on the server is an old or wrong account
        return row("Radar route", "missing", "token sahi hai, par us account me ek bhi job nahi",
                   "docs/LINKS.md > Radar: server pe SHANI_USER_ID me abhi wali Clerk id")
    return row("Radar route", "ok", "token chal raha hai")


def checks(data: pathlib.Path = config.DATA) -> list[dict]:
    return [check_keyring(), *check_secrets(), check_pin(data), check_server(), check_claude(), check_ollama(),
            check_docker(), check_drive(), check_windows_mcp(), check_voice(data), check_autostart(), check_precommit(),
            check_tailscale(), check_shiori(data), check_connections(data), check_radar()]


def steps(data: pathlib.Path, stored=stored, radar=check_radar) -> list[str]:
    """What only he can do, the most useful first, each with the one thing to say, type or run."""
    todo = []
    if (ears := check_voice(data))["detail"].startswith("Package nahi hai"):  # before all else: she hears nothing he says
        todo.append(f"Hey Shani abhi sun nahi pa rahi ({ears['detail']}). BEN10 ke folder me ek baar chalao: {ears['fix']}")
    if not library.things(data, source="instagram", limit=1) and not library.asked(data):  # first, because Instagram takes its time
        todo.append("Instagram se apni saved reels ki file maangna, wo aane me kuch ghante le sakti hai. Bolo: Instagram ki file kaise mangau.")
    if check_shiori(data)["status"] == "missing":
        todo.append("Shiori se judna, taaki diary aur tasks wahan jayen. Likho: shiori login, aur apna Shiori wala email.")
    if not (stored("GMAIL_USER") and stored("GMAIL_APP_PASSWORD")):
        todo.append("Gmail jodna, interview ke mail aur drafts ke liye. Bolo: Gmail jodo.")
    if radar()["status"] == "missing":
        todo.append("RADAR Shani ko tumhari jobs nahi dikha raha. Uska hal docs/LINKS.md ke Radar wale hisse me hai.")
    if check_connections(data)["status"] == "missing":
        todo.append("LinkedIn ki list lana. Bolo: founders ko mail likho.")
    if not stored("HUNTER_API_KEY"):
        todo.append("Hunter ki key, founders ke mail address ke liye. Bolo: Hunter jodo.")
    if check_pin(data)["status"] == "missing":
        todo.append("Guard ka PIN banana. Ek baar chalao: python shani/guard/approvals.py set-pin")
    if not stored("TELEGRAM_BOT_TOKEN"):
        todo.append("Telegram jodna, phone pe khabar ke liye. Bolo: Telegram jodo.")
    return todo


def guide(data: pathlib.Path, **how) -> str:
    """The answer to "setup me kya baaki hai": how many steps are left and the first of them. One at a time, his rule."""
    todo = steps(data, **how)
    if not todo:
        return "Tumhare karne wala sab ho chuka hai. Poori jaanch ke liye: python shani/doctor.py"
    return (f"{len(todo)} cheezein baaki hain. Sabse pehle: " if len(todo) > 1 else "Bas ek cheez baaki hai: ") + todo[0]


def report(rows: list[dict]) -> str:
    label = {"ok": "OK     ", "missing": "MISSING", "skip": "skip   "}
    lines = []
    for r in rows:
        lines.append(f"{label[r['status']]}  {r['name']}" + (f": {r['detail']}" if r["detail"] else ""))
        if r["fix"] and r["status"] == "missing":
            lines.append(f"         agla kadam: {r['fix']}")
    n = sum(r["status"] == "missing" for r in rows)
    lines.append(f"\n{n} cheez baaki." if n else "\nSab set hai.")
    return "\n".join(lines)


if __name__ == "__main__":
    rows = checks()
    print(report(rows))
    sys.exit(1 if any(r["status"] == "missing" for r in rows) else 0)
