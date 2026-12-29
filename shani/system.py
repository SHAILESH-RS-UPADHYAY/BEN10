"""Open anything on the laptop with one command, fast and without the model.

"volume badhao", "volume 40%", "Chrome kholo", "terminal kholo", "WiFi settings", "Downloads kholo", "gaana roko",
"brightness 60", "laptop lock karo", "youtube pe arijit singh ke gaane chalao", "screenshot lo", "kitne baje hain", in
Roman or in Hindi script (hindi.py). server.py tries this first for requests from the laptop or Tailscale, so these
answer instantly and spend no Claude tokens. A sentence that says more than the command ("Radar me naye jobs dikhao")
goes to Claude Code (and Windows-MCP) as usual.

Uses only Windows itself: `start` with ms-settings: links, app names and URI schemes; the Start menu's own list for any
other installed app; keys through ctypes; brightness through WMI. No package to install. Also runs as an MCP server
("system") so the brain can call it, but without web searches and web addresses: an address can carry data out.
"""
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass
from urllib.parse import quote_plus

import hindi

# what you say -> what Windows opens (ms-settings URIs from Microsoft's "Launch the Windows Settings app" page)
SETTINGS = {
    r"wi[- ]?fi|internet|network": ("ms-settings:network-wifi", "WiFi settings"),
    r"blue ?tooth": ("ms-settings:bluetooth", "Bluetooth settings"),
    r"sound|awaaz settings|audio settings|speaker": ("ms-settings:sound", "Sound settings"),
    r"volume mixer|mixer": ("ms-settings:apps-volume", "Volume mixer"),
    r"display|screen settings": ("ms-settings:display", "Display settings"),
    r"night ?light": ("ms-settings:nightlight", "Night light"),
    r"battery|power": ("ms-settings:batterysaver", "Battery settings"),
    r"update|windows update": ("ms-settings:windowsupdate", "Windows Update"),
    r"storage|disk space": ("ms-settings:storagesense", "Storage"),
    r"notification": ("ms-settings:notifications", "Notifications"),
    r"apps settings|installed apps": ("ms-settings:appsfeatures", "Installed apps"),
    r"startup apps": ("ms-settings:startupapps", "Startup apps"),
    r"mouse|touchpad": ("ms-settings:mousetouchpad", "Mouse and touchpad"),
    r"keyboard": ("ms-settings:keyboard", "Keyboard settings"),
    r"wallpaper|background": ("ms-settings:personalization-background", "Background"),
    r"date|time settings": ("ms-settings:dateandtime", "Date and time"),
    r"hotspot": ("ms-settings:network-mobilehotspot", "Mobile hotspot"),
    r"airplane|flight mode": ("ms-settings:network-airplanemode", "Airplane mode"),
    r"vpn": ("ms-settings:network-vpn", "VPN"),
    r"privacy|camera permission|mic permission": ("ms-settings:privacy", "Privacy"),
}
APPS = {
    r"chrome": ("chrome", "Chrome"),
    r"edge": ("msedge", "Edge"),
    r"terminal|powershell|command prompt|cmd": ("wt", "Terminal"),
    r"note ?pad": ("notepad", "Notepad"),
    r"file explorer|explorer|files|my computer": ("explorer", "File Explorer"),
    r"downloads?": ("explorer shell:Downloads", "Downloads"),
    r"documents?": ("explorer shell:Personal", "Documents"),
    r"desktop folder": ("explorer shell:Desktop", "Desktop folder"),
    r"projects?( folder)?": ("explorer {WORKDIR}", "Projects folder"),
    r"calculator|calc": ("calc", "Calculator"),
    r"task manager": ("taskmgr", "Task Manager"),
    r"v ?s ?code|code editor": ("code", "VS Code"),
    r"spotify": ("spotify:", "Spotify"),
    r"whatsapp": ("whatsapp:", "WhatsApp"),
    r"camera": ("microsoft.windows.camera:", "Camera"),
    r"snipping|screenshot tool": ("ms-screenclip:", "Snipping tool"),
    r"control panel": ("control", "Control Panel"),
    r"settings": ("ms-settings:", "Settings"),
}
SITES = {
    r"you ?tube": "https://www.youtube.com", r"gmail|mail": "https://mail.google.com", r"github": "https://github.com",
    r"linkedin": "https://www.linkedin.com", r"claude": "https://claude.ai", r"(?:google )?calendar": "https://calendar.google.com",
    r"instagram|insta": "https://www.instagram.com", r"google|internet": "https://www.google.com",
    r"chatgpt": "https://chatgpt.com", r"facebook": "https://www.facebook.com", r"twitter": "https://x.com",
    r"netflix": "https://www.netflix.com", r"amazon": "https://www.amazon.in", r"flipkart": "https://www.flipkart.com",
    r"(?:google )?maps?": "https://www.google.com/maps", r"(?:google )?drive": "https://drive.google.com", r"naukri": "https://www.naukri.com",
    r"radar": "https://radar-jobs.tech", r"shiori|diary": "https://shiori-73v.pages.dev", r"portfolio": "https://shailesh-ai.codes",
}
SEARCH = {
    "youtube": "https://www.youtube.com/results?search_query=", "google": "https://www.google.com/search?q=",
    "github": "https://github.com/search?q=", "linkedin": "https://www.linkedin.com/search/results/all/?keywords=",
    "amazon": "https://www.amazon.in/s?k=", "flipkart": "https://www.flipkart.com/search?q=",
    "maps": "https://www.google.com/maps/search/",
}

START = r"\b(?:kholo|khol do|open|chalao|chala do|start|launch)\b"
OPEN = rf"{START}|\b(?:dikhao|jao)\b"
FILL = set("zara please mera ek baar shani app website site page ko ka ke ki pe par na to bhi abhi ab karo kar kardo do hai hey wapas jaldi "
           "ben10 window tab naya nayi aur doosra new another settings folder".split())
PLAY = r"(?P<play>chalao|bajao|lagao|sunao)"
FIND = [re.compile(p) for p in (
    rf"^(?P<site>{'|'.join(SEARCH)}) (?:pe|par|me|mein) (?P<q>.+?) (?:search|dhoondho|dikhao|{PLAY})(?: karo| kar do| do)?$",
    r"^(?P<site>google) (?:karo|kar do) (?P<q>.+)$", r"^(?P<q>.+?) (?P<site>google) (?:karo|kar do)$",
    r"^search (?:karo|kar do) (?P<q>.+)$", r"^(?P<q>.+?) search (?:karo|kar do)$", rf"^(?P<q>.+ gaana) {PLAY}$")]
MINE = r"\bmer[aei]\b"  # "youtube pe mera channel": his own things need the brain, a search would find a stranger's
WEB = r"\b(?:https?://)?((?:[a-z0-9-]+\.)+(?:com|in|org|net|io|ai|dev|app|co|tech|codes|me|edu|gov|xyz))\b"  # not resume.pdf
DAYS = ["Somvaar", "Mangalvaar", "Budhvaar", "Guruvaar", "Shukravaar", "Shanivaar", "Ravivaar"]
VK = {"vol_up": 0xAF, "vol_down": 0xAE, "mute": 0xAD, "next": 0xB0, "prev": 0xB1, "play": 0xB3}


@dataclass
class Action:
    kind: str       # open | play | volume | media | brightness | lock | desktop | shot | tell
    arg: str
    say: str


def clock(now: datetime.datetime) -> str:
    """The time the way it is said: "Raat ke 2 baj ke 5 minute"."""
    part = next(p for h, p in ((4, "Raat"), (12, "Subah"), (16, "Dopahar"), (20, "Shaam"), (24, "Raat")) if now.hour < h)
    return f"{part} ke {now.hour % 12 or 12} " + (f"baj ke {now.minute} minute." if now.minute else "baje hain.")


def _battery() -> str:
    import psutil

    b = psutil.sensors_battery()
    if not b:
        return "Is laptop ki battery ka pata nahi chal raha."
    return f"Battery {b.percent:.0f}% hai, " + ("charger laga hai." if b.power_plugged else "charger nahi laga.")


def first_video(url: str, get=urllib.request.urlopen) -> str:
    """The first video on a YouTube search page, so "gaana chalao" plays something. The search page itself when that fails."""
    page = b""
    try:
        with get(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "en"}), timeout=6) as r:
            while chunk := r.read(65536):
                page += chunk
                if m := re.search(rb'"videoRenderer":\{"videoId":"([\w-]{11})"', page):
                    return f"https://www.youtube.com/watch?v={m[1].decode()}"
    except OSError:
        pass
    return url


def _only(t: str, target: str) -> bool:
    """True when the sentence is just "open this": nothing left once the target, the verb and small words are gone."""
    left = re.sub(OPEN, " ", re.sub(rf"\b(?:{target})\b", " ", t))
    return not set(left.split()) - FILL


def _table(table: dict, t: str):
    return next((v for k, v in table.items() if re.search(rf"\b(?:{k})\b", t) and _only(t, k)), None)


def _app(apps: dict, t: str) -> tuple[str, str] | None:
    """An installed app by its Start menu name: every word he said begins a word of the name, the shortest such name wins."""
    said = [w for w in re.sub(START, " ", t).split() if w not in FILL]
    if not re.search(START, t) or re.search(MINE, t) or len("".join(said)) < 3:
        return None
    hits = [n for n in apps if not n.lower().startswith("uninstall")
            and all(any(part.startswith(w) for part in n.lower().split()) for w in said)]
    return (n := min(hits, key=len), apps[n]) if hits else None


def match(text: str, mine: bool = False, apps: dict | None = None, now: datetime.datetime | None = None) -> Action | None:
    """Turn a short command into an Action, or None if it isn't one of the fast ones. mine=True only for his own words
    (server.py): then web searches, web addresses and installed `apps` work too."""
    t = hindi.roman(text)
    if len(t) > 80:  # long sentences are real questions for the brain
        return None
    t = re.sub(rf"\b({'|'.join(hindi.NUMBERS)}) (?=percent)", lambda m: f"{hindi.NUMBERS[m[1]]} ", t)
    num = re.search(r"(\d{1,3})\s*(%|percent|pe|par)?", t)

    if re.search(r"\b(volume|awaaz|aawaz|sound)\b", t) and not re.search(r"settings|mixer", t):
        if re.search(r"\bun-?mute\b|wapas (chalu|lao)", t):
            return Action("volume", "mute", "Awaaz wapas chalu.")
        if re.search(r"\b(mute|band|chup)\b", t):
            return Action("volume", "mute", "Awaaz band kar di.")
        if num and 0 <= int(num.group(1)) <= 100:
            return Action("volume", f"set:{int(num.group(1))}", f"Volume {int(num.group(1))}% kar diya.")
        if m := re.search(r"\b(?:(full|max)|zero)\b", t):
            return Action("volume", f"set:{100 if m[1] else 0}", f"Volume {'full' if m[1] else 'zero'} kar diya.")
        if re.search(r"badha|\bup\b|tez|increase|zyada", t):
            return Action("volume", "up:10", "Volume badha diya.")
        if re.search(r"\bkam\b|ghata|down|decrease|dheem|low", t):
            return Action("volume", "down:10", "Volume kam kar diya.")
    if m := re.fullmatch(r"(un)?mute( karo| kar do)?", t):
        return Action("volume", "mute", "Awaaz wapas chalu." if m[1] else "Awaaz band kar di.")
    if re.search(r"\bbrightness\b|\bchamak\b", t):
        if num and 0 <= int(num.group(1)) <= 100:
            return Action("brightness", str(int(num.group(1))), f"Brightness {int(num.group(1))}% kar di.")
        if re.search(r"badha|\bup\b|tez|increase|zyada", t):
            return Action("brightness", "+20", "Brightness badha di.")
        if re.search(r"\bkam\b|ghata|down|decrease|dheem", t):
            return Action("brightness", "-20", "Brightness kam kar di.")
    if re.search(r"\b(gaana|song|music|media)\b.*\b(roko|ruko|pause|band)\b|^(pause|play)( (karo|music|song))?$|\bplay karo\b"
                 r"|^(gaana|song|music) (chalao|bajao|chalu karo)$", t):
        return Action("media", "play", "Theek hai.")
    if re.search(r"\b(next|agla) (gaana|song|track)\b|\bnext song\b", t):
        return Action("media", "next", "Agla gaana.")
    if re.search(r"\b(previous|pichhla|pichla) (gaana|song|track)\b", t):
        return Action("media", "prev", "Pichhla gaana.")
    if re.search(r"\block\b.*\b(karo|kar do|screen|laptop|pc)\b|^lock$", t):
        return Action("lock", "", "Laptop lock kar diya.")
    if re.fullmatch(r"(ek )?screen ?shot( (lo|do|le lo|khicho|kheecho|karo))?", t):
        return Action("shot", "", "Screenshot le liya, Pictures ke Screenshots folder me hai.")
    if re.fullmatch(r"(sab (kuch )?(minimize|chhota) karo|minimize( sab)?( karo)?|desktop (dikhao|kholo|pe jao))", t):
        return Action("desktop", "", "Desktop saamne hai.")
    now = now or datetime.datetime.now()
    if re.fullmatch(r"(abhi )?(time|kitne baje|kitne baj)( (kya|kitna|kitne))?( (hua|raha|rahe))?( (hai|hain))?( batao)?", t):
        return Action("tell", "", clock(now))
    if re.fullmatch(r"aaj (kya |kaun ?sa |kaunsi |ki )?(date|tarikh|din|day)( kya)?( hai| hain)?( batao)?", t):
        return Action("tell", "", f"Aaj {DAYS[now.weekday()]} hai, {now.day} {now:%B %Y}.")
    if re.fullmatch(r"(laptop (ki |me )?)?battery( kitn[aei])?( (bacha|bachi|charge))?( (hai|hain))?( batao)?", t):
        return Action("tell", "battery", "")  # read in run(): voice.py matches too, and it has no psutil
    if mine and (m := next((m for p in FIND if (m := p.match(t))), None)) and not re.search(rf"{MINE}|{OPEN}", m["q"]):
        got = m.groupdict()
        site = got.get("site") or ("youtube" if got.get("play") else "google")
        url = SEARCH[site] + quote_plus(hindi.own(text, *m.span("q")))
        if got.get("site") or got.get("play") or not re.search(r"\b(me|mein|pe|par|se|jobs?|mails?)\b", m["q"]):  # "radar me jobs search karo" isn't for Google
            if got.get("play") and site == "youtube":
                return Action("play", url, "Chala rahi hoon.")
            return Action("open", url, f"{site.title()} pe dhoondh diya.")
    if re.search(OPEN, t) or re.search(r"\bsettings\b", t):
        if "settings" in t and (s := _table(SETTINGS, t)):
            return Action("open", s[0], f"{s[1]} khol di.")
        if a := _table(APPS, t):
            return Action("open", a[0], f"{a[1]} khol diya.")
        if site := _table(SITES, t):
            return Action("open", site, "Khol diya.")
        if s := _table(SETTINGS, t):
            return Action("open", s[0], f"{s[1]} khol di.")
        if mine and (m := re.search(WEB, t)) and _only(t, re.escape(m[0])):
            return Action("open", f"https://{m[1]}", f"{m[1]} khol diya.")
        if mine and (a := _app(apps or {}, t)):
            return Action("open", f"explorer shell:AppsFolder\\{a[1]}", f"{a[0]} khol diya.")
    return None


def installed(cache: pathlib.Path, run=subprocess.run) -> dict[str, str]:
    """Start menu name -> app id for everything installed, read from Windows at most once a day. {} when it can't be."""
    try:
        if cache.exists() and time.time() - cache.stat().st_mtime < 86400:
            return json.loads(cache.read_text(encoding="utf-8"))
        r = run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
                 "Get-StartApps | ConvertTo-Json -Compress"], capture_output=True, timeout=60,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        apps = {a["Name"]: a["AppID"] for a in json.loads(r.stdout.decode("utf-8"))}
        cache.write_text(json.dumps(apps, ensure_ascii=False), encoding="utf-8")
        return apps
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return {}


def commands(a: Action, workdir: str = "") -> list[list[str]]:
    """The exact commands an Action runs (kept separate so tests can check them on any OS)."""
    if a.kind == "open":
        target = a.arg.replace("{WORKDIR}", workdir or os.environ.get("SHANI_WORKDIR", ""))
        if target.startswith("explorer "):
            return [["explorer", target.split(" ", 1)[1]]]
        if target.startswith("https://"):  # no shell in between: an address may hold & and %
            return [["rundll32.exe", "url.dll,FileProtocolHandler", target]]
        return [["cmd", "/c", "start", "", target]]
    if a.kind == "lock":
        return [["rundll32.exe", "user32.dll,LockWorkStation"]]
    if a.kind == "desktop":
        return [["powershell", "-NoProfile", "-Command", "(New-Object -ComObject Shell.Application).ToggleDesktop()"]]
    if a.kind == "brightness":
        if a.arg[0] in "+-":
            expr = f"[math]::Max(0,[math]::Min(100,(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness{a.arg}))"
        else:
            expr = a.arg
        ps = f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1,{expr})"
        return [["powershell", "-NoProfile", "-Command", ps]]
    return []  # volume and media are key presses, see _keys; shot is _shot; tell only answers


def _keys(a: Action) -> list[tuple[int, int]]:
    """(virtual key, times). Windows moves volume 2% per key press."""
    if a.kind == "media":
        return [(VK[a.arg], 1)]
    op, _, n = a.arg.partition(":")
    if op == "mute":
        return [(VK["mute"], 1)]
    if op == "up":
        return [(VK["vol_up"], int(n) // 2)]
    if op == "down":
        return [(VK["vol_down"], int(n) // 2)]
    return [(VK["vol_down"], 50), (VK["vol_up"], int(n) // 2)]  # set: all the way down, then up to the level


def _press(vk: int, times: int) -> None:
    import ctypes  # Windows only

    user32 = ctypes.windll.user32
    for _ in range(times):
        user32.keybd_event(vk, 0, 0, 0)
        user32.keybd_event(vk, 0, 2, 0)


def _shot() -> None:
    """The whole screen as a png, where Windows keeps its own screenshots (the folder may live in OneDrive)."""
    import winreg

    from PIL import ImageGrab

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
        folder = pathlib.Path(os.path.expandvars(winreg.QueryValueEx(k, "My Pictures")[0])) / "Screenshots"
    folder.mkdir(parents=True, exist_ok=True)
    ImageGrab.grab(all_screens=True).save(folder / f"Shani {datetime.datetime.now():%Y-%m-%d %H-%M-%S}.png")


def run(a: Action, workdir: str = "") -> str:
    if a.kind == "tell":
        return _battery() if a.arg == "battery" else a.say
    if sys.platform != "win32":
        return "Ye kaam sirf Windows laptop pe hota hai."
    if a.kind == "play":
        a = Action("open", first_video(a.arg), a.say)
    try:
        if a.kind == "shot":
            _shot()
        for vk, times in _keys(a) if a.kind in ("volume", "media") else []:
            _press(vk, times)
        for cmd in commands(a, workdir):
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception as e:  # tell the user plainly instead of failing silently
        return f"Nahi ho paya: {e}"
    return a.say


if __name__ == "__main__":  # MCP server, so the brain can use the same fast actions
    from mcp.server.mcpserver import MCPServer

    mcp = MCPServer("system", instructions="Open apps, folders, settings and sites; set volume, brightness, media; lock the laptop.")

    @mcp.tool()
    def do(command: str) -> str:
        """One short laptop command in Hinglish or English, e.g. 'volume 40%', 'chrome kholo', 'bluetooth settings',
        'downloads kholo', 'gaana roko', 'brightness 60', 'lock karo'. Returns what was done, or that it isn't a fast command."""
        a = match(command)
        return run(a) if a else "Ye fast command nahi hai; Windows-MCP ya PowerShell se karo."

    mcp.run()
