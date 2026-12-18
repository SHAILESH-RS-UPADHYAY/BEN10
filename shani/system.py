"""Open anything on the laptop with one command, fast and without the model.

"volume badhao", "volume 40%", "Chrome kholo", "terminal kholo", "WiFi settings", "Downloads kholo", "gaana roko",
"brightness 60", "laptop lock karo". server.py tries this first for requests from the laptop or Tailscale, so these
answer instantly and spend no Claude tokens. Anything not here goes to Claude Code (and Windows-MCP) as usual.

Uses only Windows itself: `start` with ms-settings: links, app names and URI schemes; media keys through ctypes;
brightness through WMI. No package to install. Also runs as an MCP server ("system") so the brain can call it.
"""
import os
import re
import subprocess
import sys
from dataclasses import dataclass

# what you say -> what Windows opens (ms-settings URIs from Microsoft's "Launch the Windows Settings app" page)
SETTINGS = {
    r"wi-?fi|wifi|internet|network": ("ms-settings:network-wifi", "WiFi settings"),
    r"bluetooth": ("ms-settings:bluetooth", "Bluetooth settings"),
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
    r"notepad": ("notepad", "Notepad"),
    r"file explorer|explorer|files|my computer": ("explorer", "File Explorer"),
    r"downloads?": ("explorer shell:Downloads", "Downloads"),
    r"documents?": ("explorer shell:Personal", "Documents"),
    r"desktop folder": ("explorer shell:Desktop", "Desktop folder"),
    r"projects?( folder)?": ("explorer {WORKDIR}", "Projects folder"),
    r"calculator|calc": ("calc", "Calculator"),
    r"task manager": ("taskmgr", "Task Manager"),
    r"vs ?code|code editor": ("code", "VS Code"),
    r"spotify": ("spotify:", "Spotify"),
    r"whatsapp": ("whatsapp:", "WhatsApp"),
    r"camera": ("microsoft.windows.camera:", "Camera"),
    r"snipping|screenshot tool": ("ms-screenclip:", "Snipping tool"),
    r"control panel": ("control", "Control Panel"),
    r"settings": ("ms-settings:", "Settings"),
}
SITES = {
    r"youtube": "https://www.youtube.com", r"gmail|mail": "https://mail.google.com", r"github": "https://github.com",
    r"linkedin": "https://www.linkedin.com", r"claude": "https://claude.ai", r"calendar": "https://calendar.google.com",
}

OPEN = r"(kholo|khol do|open|chalao|chala do|start|launch|dikhao)"
VK = {"vol_up": 0xAF, "vol_down": 0xAE, "mute": 0xAD, "next": 0xB0, "prev": 0xB1, "play": 0xB3}


@dataclass
class Action:
    kind: str       # open | volume | media | brightness | lock
    arg: str
    say: str


def _find(table: dict, text: str):
    for pattern, value in table.items():
        if re.search(rf"\b(?:{pattern})\b", text):
            return value
    return None


def match(text: str) -> Action | None:
    """Turn a short command into an Action, or None if it isn't one of the fast ones."""
    t = " ".join(text.lower().replace("?", " ").replace(",", " ").split())
    if len(t) > 80:  # long sentences are real questions for the brain
        return None
    num = re.search(r"(\d{1,3})\s*(%|percent|pe|par)?", t)

    if re.search(r"\b(volume|awaaz|aawaz|sound)\b", t) and not re.search(r"settings|mixer", t):
        if re.search(r"\bun-?mute\b|wapas (chalu|lao)", t):
            return Action("volume", "mute", "Awaaz wapas chalu.")
        if re.search(r"\b(mute|band|chup)\b", t):
            return Action("volume", "mute", "Awaaz band kar di.")
        if num and 0 <= int(num.group(1)) <= 100:
            return Action("volume", f"set:{int(num.group(1))}", f"Volume {int(num.group(1))}% kar diya.")
        if re.search(r"badha|\bup\b|tez|increase|zyada|full", t):
            return Action("volume", "up:10", "Volume badha diya.")
        if re.search(r"\bkam\b|ghata|down|decrease|dheem|low", t):
            return Action("volume", "down:10", "Volume kam kar diya.")
    if re.search(r"\bbrightness\b|\bchamak\b", t):
        if num and 0 <= int(num.group(1)) <= 100:
            return Action("brightness", str(int(num.group(1))), f"Brightness {int(num.group(1))}% kar di.")
        if re.search(r"badha|\bup\b|tez|increase|zyada", t):
            return Action("brightness", "+20", "Brightness badha di.")
        if re.search(r"\bkam\b|ghata|down|decrease|dheem", t):
            return Action("brightness", "-20", "Brightness kam kar di.")
    if re.search(r"\b(gaana|song|music|media)\b.*\b(roko|ruko|pause|band)\b|^(pause|play)( (karo|music|song))?$|\bplay karo\b", t):
        return Action("media", "play", "Theek hai.")
    if re.search(r"\b(next|agla) (gaana|song|track)\b|\bnext song\b", t):
        return Action("media", "next", "Agla gaana.")
    if re.search(r"\b(previous|pichhla|pichla) (gaana|song|track)\b", t):
        return Action("media", "prev", "Pichhla gaana.")
    if re.search(r"\block\b.*\b(karo|kar do|screen|laptop|pc)\b|^lock$", t):
        return Action("lock", "", "Laptop lock kar diya.")
    if re.search(OPEN, t) or re.search(r"\bsettings\b", t):
        if "settings" in t and (s := _find(SETTINGS, t)):
            return Action("open", s[0], f"{s[1]} khol di.")
        if a := _find(APPS, t):
            return Action("open", a[0], f"{a[1]} khol diya.")
        if site := _find(SITES, t):
            return Action("open", site, "Khol diya.")
        if s := _find(SETTINGS, t):
            return Action("open", s[0], f"{s[1]} khol di.")
    return None


def commands(a: Action, workdir: str = "") -> list[list[str]]:
    """The exact commands an Action runs (kept separate so tests can check them on any OS)."""
    if a.kind == "open":
        target = a.arg.replace("{WORKDIR}", workdir or os.environ.get("SHANI_WORKDIR", ""))
        if target.startswith("explorer "):
            return [["explorer", target.split(" ", 1)[1]]]
        return [["cmd", "/c", "start", "", target]]
    if a.kind == "lock":
        return [["rundll32.exe", "user32.dll,LockWorkStation"]]
    if a.kind == "brightness":
        if a.arg[0] in "+-":
            expr = f"[math]::Max(0,[math]::Min(100,(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness{a.arg}))"
        else:
            expr = a.arg
        ps = f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1,{expr})"
        return [["powershell", "-NoProfile", "-Command", ps]]
    return []  # volume and media use key presses, see _keys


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


def run(a: Action, workdir: str = "") -> str:
    if sys.platform != "win32":
        return "Ye kaam sirf Windows laptop pe hota hai."
    try:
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
