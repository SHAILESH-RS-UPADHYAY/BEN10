"""Shani in one step: the "Shani" icon on the desktop.

    python shani/start.py --setup     once: puts that icon there and in the Start menu, and keeps her running from every login on
    python shani/start.py             what the icon does: her window, already signed in; starts her first when she isn't running
    python shani/start.py --keep      what runs at login: the server, started again whenever it ends
    python shani/start.py --remove    takes the icons and the start at login away again

The window is signed in by a code that works once, within a minute, and only on this laptop (server.py: /signin). So nobody has to
paste the token, and it never gets into the browser's history.
"""
import json
import os
import pathlib
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

import config

HERE = pathlib.Path(__file__).resolve().parent
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CHROME = [pathlib.Path(os.environ[v]) / "Google/Chrome/Application/chrome.exe" for v in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData") if v in os.environ]
# the paths go in through the environment, never into the script's text
LINKS = """$w = New-Object -ComObject WScript.Shell
foreach ($x in @(@('Desktop', ''), @('Programs', ''), @('Startup', ' --keep'))) {
  $f = Join-Path $w.SpecialFolders.Item($x[0]) 'Shani.lnk'
  if ($env:SHANI_REMOVE) { Remove-Item $f -ErrorAction SilentlyContinue; continue }
  $s = $w.CreateShortcut($f); $s.TargetPath = $env:SHANI_PY; $s.Arguments = '"' + $env:SHANI_START + '"' + $x[1]
  $s.WorkingDirectory = $env:SHANI_HOME; $s.IconLocation = $env:SHANI_ICON; $s.Description = 'Shani'; $s.Save()
}
$old = Join-Path $w.SpecialFolders.Item('Startup') 'Shani.vbs'
if ((Test-Path $old) -and (Get-Content $old -Raw) -match 'shani\\\\server\\.py') { Remove-Item $old }"""  # the launcher from before


def call(path: str, body: dict | None = None):
    """What the running server answers, None when there is no answer."""
    r = urllib.request.Request(f"http://127.0.0.1:{config.PORT}{path}", None if body is None else json.dumps(body).encode(),
                               {"X-Token": config.require("SHANI_TOKEN"), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=5) as f:
            return json.load(f)
    except (urllib.error.URLError, OSError, ValueError):
        return None


def window(code: str, page: str = "") -> None:
    """Her page in a window of its own, or another page of hers ("shelf"). Chrome, because the page listens through Chrome's own speech recognition."""
    url = f"http://localhost:{config.PORT}/{page}#in={code}"
    chrome = next((c for c in CHROME if c.exists()), None)
    subprocess.Popen([str(chrome), f"--app={url}"]) if chrome else webbrowser.open(url)


def _python(name: str) -> str:
    """pythonw.exe has no console window. The server needs python.exe: the programs it starts share its hidden console, else each opens one."""
    exe = pathlib.Path(sys.executable).with_name(name)
    return str(exe if exe.exists() else sys.executable)


def _keep_running() -> None:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}  # as after a login, also when a Claude session ran this
    subprocess.Popen([_python("pythonw.exe"), str(HERE / "start.py"), "--keep"], cwd=HERE.parent, env=env, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=HIDDEN, close_fds=True)


def open_window() -> str:
    """"" when her window is open, else what went wrong."""
    if call("/voice") is None:
        _keep_running()
        end = time.monotonic() + 60
        while call("/voice") is None:
            if time.monotonic() > end:
                return f"Shani chalu nahi hui. Wajah is file ke aakhir me hai: {config.DATA / 'server.log'}"
            time.sleep(1)
    if not (got := call("/page", {})):
        return "Shani purane code pe chal rahi hai. Ek baar chalao: python shani/start.py --setup"
    window(got["code"])
    return ""


def _set() -> dict[str, str]:
    """What he has set for her with setx (SHANI_...), read now: Windows itself hands a new value only to what starts after the next login."""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            rows = [winreg.EnumValue(key, i) for i in range(winreg.QueryInfoKey(key)[1])]
        return {name.upper(): winreg.ExpandEnvironmentStrings(value) if kind == winreg.REG_EXPAND_SZ else str(value)
                for name, value, kind in rows if name.upper().startswith("SHANI_")}
    except (ImportError, OSError):  # not Windows, or nothing set
        return {}


def keep(run=subprocess.run, sleep=time.sleep) -> None:
    """The server for as long as he is logged in. After a crash it is back in seconds; one that keeps crashing is tried less and less often."""
    wait = 3
    while True:
        if call("/voice") is not None:  # somebody else started one
            sleep(30)
            continue
        began = time.monotonic()
        config.DATA.mkdir(exist_ok=True)
        file = config.DATA / "server.log"  # kept over a restart: the reason for the last crash is in it
        with file.open("w" if file.exists() and file.stat().st_size > 1_000_000 else "a", encoding="utf-8") as log:
            run([_python("python.exe"), str(HERE / "server.py")], cwd=HERE.parent, env={**os.environ, **_set(), "SHANI_KEPT": "1"}, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=log, creationflags=HIDDEN)
        wait = 3 if time.monotonic() - began > 600 else min(300, wait * 2)
        sleep(wait)


def stop_all() -> None:
    """The keeper, then the server on her port. Claude and the listener end with it; a Chrome or an editor she opened for him must not."""
    import psutil

    def line(p) -> str:
        try:
            return " ".join(p.cmdline()).replace("\\", "/").lower()
        except psutil.Error:
            return ""
    me = str(HERE / "start.py").replace("\\", "/").lower()
    keepers = [p for p in psutil.process_iter() if p.pid != os.getpid() and me in line(p) and "--keep" in line(p)]
    on_port = {c.pid for c in psutil.net_connections("tcp") if c.status == psutil.CONN_LISTEN and c.laddr.port == config.PORT and c.pid}
    servers = [p for p in map(psutil.Process, on_port) if "server.py" in line(p)]
    for p in keepers + servers:
        try:
            p.kill()
        except psutil.Error:  # gone already
            pass
    psutil.wait_procs(keepers + servers, timeout=10)


def links(remove: bool = False, run=subprocess.run) -> None:
    """The icons and the start at login: three shortcuts called Shani."""
    env = {**os.environ, "SHANI_PY": _python("pythonw.exe"), "SHANI_START": str(HERE / "start.py"), "SHANI_HOME": str(HERE.parent),
           "SHANI_ICON": str(HERE / "web" / "shani.ico"), "SHANI_REMOVE": "1" if remove else ""}
    run(["powershell", "-NoProfile", "-NonInteractive", "-Command", LINKS], env=env, check=True, creationflags=HIDDEN)


def main(argv: list[str]) -> int:
    if "--keep" in argv:
        keep()
    if "--remove" in argv:
        links(remove=True)
        print("Icon hata diya, aur login pe Shani ab khud nahi chalegi.")
        return 0
    if "--setup" in argv:
        if not config.secret("SHANI_TOKEN"):
            import keyring

            keyring.set_password(config.SERVICE, "SHANI_TOKEN", secrets.token_urlsafe(32))
        links()
        stop_all()  # the new code, and the keeper instead of whatever started her before
    wrong = open_window()
    if wrong and not sys.stdout:  # from the icon there is no console to print to
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, wrong, "Shani", 0x30)
    elif wrong or "--setup" in argv:
        print(wrong or 'Ho gaya. Desktop pe "Shani" ka icon hai, aur ab wo har login pe khud chalegi. Bolo: Hey Shani.')
    return 1 if wrong else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
