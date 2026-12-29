"""The rest of the laptop by one spoken or typed line, at once and without the model. system.py opens things; this closes them,
moves windows, says how the laptop is doing, cleans up and turns it off.

    "chrome band karo", "notepad zabardasti band karo", "ye window band karo"   a window is asked to close and may ask to save
    "chrome saamne lao", "ye window chhoti karo", "window left karo"
    "laptop ka haal", "laptop slow kyun hai", "startup apps batao", "mera ip"
    "temp files saaf karo", "recycle bin khali karo"                             asks first
    "laptop band karo", "restart karo", "laptop sula do", "shutdown cancel karo" asks first
    "neeche scroll karo", "agla tab", "type karo: hello", "ye copy karo: ..."
    "dark mode chalu karo"

server.py asks match() when system.match() has nothing, only for his own words from the laptop or Tailscale, never for a locked
laptop and never for talk in the room. What ends a program by force, deletes or turns the laptop off comes back as a question
(question()) and runs after his yes. Windows only, with ctypes and psutil: no package to install.
"""
import ctypes
import os
import pathlib
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass

import hindi

HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DO = r"(?: karo| kar do| kar lo| kar| do| de)?"
THIS = r"(?:ye|yeh|is|isko|iss|current|abhi wali|saamne wali)"
NAME = r"[a-z0-9][a-z0-9 .+-]{1,30}?"
# words that end a sentence like "awaaz band karo" or "mail banana band karo": none of them is a program
NOT_APP = set("awaaz volume sound brightness gaana song music media sunna mic alarm timer reminder laptop computer pc system screen wifi bluetooth internet net "
              "light lights mode nigrani mail banana sab kuch ye yeh is isko window tab shani khud practice interview brief diary ki ka ke me mein se pe par "
              "aur bhi mat nahi kya kyun kaise kab kahan jo wo mera meri mere tum main hai ho tha thi ko abhi phir sunao batao shutdown restart".split())
# what he calls a program -> how its file or the end of its window title is called
ALIAS = {"vs code": "code", "vscode": "code", "code": "code", "terminal": "windowsterminal", "powershell": "windowsterminal", "cmd": "cmd",
         "edge": "msedge", "file explorer": "explorer", "explorer": "explorer", "files": "explorer", "folder": "explorer", "word": "winword",
         "powerpoint": "powerpnt", "task manager": "taskmgr", "settings": "settings", "calc": "calculator", "whatsapp": "whatsapp"}
STORE = ("Windows.UI.Core.CoreWindow", "ApplicationFrameWindow")  # a store app that Windows keeps ready shows a window that is not there
BROWSERS = {"chrome", "msedge", "firefox", "brave", "opera", "vivaldi"}  # their title is the page: only the program's name counts
KEEP = set("explorer applicationframehost python pythonw claude node svchost csrss wininit winlogon lsass dwm services system smss "
           "shellexperiencehost searchhost startmenuexperiencehost textinputhost sihost ctfmon fontdrvhost registry".split())  # never ended by force
VK = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B, "tab": 0x09, "enter": 0x0D, "esc": 0x1B, "left": 0x25, "right": 0x27, "up": 0x26,
      "down": 0x28, "pageup": 0x21, "pagedown": 0x22, "f5": 0x74, **{c: ord(c.upper()) for c in "acstvwyz"}}

CLOSE = [re.compile(p) for p in (
    rf"^(?P<app>{NAME}) (?:ko )?(?:(?P<force>zabardasti|force) )?(?:band|bandh|close|quit|exit){DO}$",
    rf"^(?P<force>force close|force quit|kill) (?P<app>{NAME})$", rf"^(?:close|quit|exit) (?P<app>{NAME})$",
    rf"^(?P<app>{NAME}) (?:ko )?(?P<force>kill){DO}$")]
FRONT = [re.compile(p) for p in (
    rf"^(?P<app>{NAME}) (?:ko )?(?:saamne|aage) (?:lao|karo|kar do|le aao)$", rf"^(?P<app>{NAME}) (?:pe|par) (?:switch|wapas){DO}$",
    rf"^(?:switch to|go to|focus on) (?P<app>{NAME})$")]
SIZES = {"min": r"minimi[sz]e|chhot[ai]|neeche", "max": r"maximi[sz]e|bad[ai]|full ?screen|poori", "restore": r"restore|wapas|normal",
         "left": r"left|baayein|baaye", "right": r"right|daayein|daaye"}
SIZE = re.compile(rf"^(?:(?:{THIS} )?window|(?P<app>{NAME}))(?: ko)? (?P<how>{'|'.join(SIZES.values())})(?: me| pe| taraf| side)?{DO}$")
KEYS = {r"(?:neeche|down) scroll|scroll (?:down|neeche)|page (?:down|neeche)": "pagedown", r"(?:upar|up) scroll|scroll (?:up|upar)|page (?:up|upar)": "pageup",
        r"(?:agla|next) tab": "ctrl+tab", r"(?:pichhla|pichla|previous) tab": "ctrl+shift+tab", r"(?:naya|new) tab": "ctrl+t",
        rf"(?:{THIS} )?tab (?:band|close)|close (?:this )?tab": "ctrl+w", r"pichhe jao|go back|back jao": "alt+left", r"aage jao|go forward": "alt+right",
        r"refresh|reload|page refresh": "f5", r"enter(?: dabao| maro)?|press enter": "enter", r"escape(?: dabao)?|press escape": "esc",
        r"(?:ye |isko )?copy": "ctrl+c", r"paste": "ctrl+v", r"(?:sab|all) select|select all": "ctrl+a", r"undo": "ctrl+z", r"redo": "ctrl+y",
        r"(?:ye |isko )?save": "ctrl+s"}
KEY = [(re.compile(rf"^(?:{said}){DO}$"), keys) for said, keys in KEYS.items()]
TYPE = re.compile(r"^(?:ye |yeh )?type (?:karo|kar do|kar) (?P<text>.+)$")
TYPED = re.compile(r"^(?:ye |yeh )?type (?P<text>.+)$")  # only with a colon: "type: hello"; without it "type c charger kya hai" is a question
COPY = re.compile(r"^(?:ye |yeh )?(?:laptop (?:pe|par) )?copy(?: karo| kar do| kar lo)? (?P<text>.+)$")  # only with a colon, too
PC = r"(?:mere |is |apne )?(?:laptop|computer|pc|system)"
REPORT = re.compile(rf"^{PC} (?:ka |ki |ke )?(?:poora )?(?:haal|health|status|jaanch|check)(?: batao| kya hai| karo| dikhao| kaisa hai)?$|^system (?:check|status)(?: karo)?$"
                    rf"|^(?:check|analy[sz]e)(?: my)? (?:pc|laptop|computer|system)$|^{PC} (?:ko )?(?:analy[sz]e|check){DO}$"
                    r"|^(?:sabse )?zyada (?:ram|memory|cpu) (?:kaun|kya) (?:le|kha) raha hai$|^(?:kaun|kya) (?:sabse )?zyada (?:ram|memory|cpu) (?:le|kha) raha hai$"
                    r"|^kitn[aei] (?:ram|memory|disk|storage|space) (?:bach[aei]|khali|free) hai$|^(?:disk|storage) (?:kitn[aei] )?(?:khali|bach[aei]|free)(?: hai)?$")
SLOW = re.compile(rf"^{PC} (?:itna |bahut )?(?:slow|dheema|hang|atak)(?: kyun| kyu| kyon)?(?: hai| ho raha hai| chal raha hai| raha hai)?$|^why is my (?:pc|laptop|computer) slow$")
STARTUP = re.compile(r"^startup (?:apps|programs)(?: batao| dikhao| kaun se hain| kya hain)?$|^login pe kya kya (?:chalta|khulta) hai$")
CLEAN = re.compile(rf"^(?:temp|temporary|kachra|junk|faltu)(?: files?)? (?:saaf|clean|delete|hatao|hata){DO}$|^clean (?:temp|up)(?: files)?$|^{PC} (?:ko )?(?:saaf|clean){DO}$")
BIN = re.compile(rf"^recycle bin (?:ko )?(?:khali|empty|saaf){DO}$|^empty (?:the )?recycle bin$")
POWER = {"off": rf"^{PC} (?:ko )?(?:band|shut ?down|off){DO}$|^shut ?down{DO}$", "restart": rf"^{PC} (?:ko )?(?:restart|reboot){DO}$|^(?:restart|reboot)(?: karo| kar do)?$",
         "sleep": rf"^{PC} (?:ko )?(?:sula|sleep|sleep (?:pe|me) daal){DO}$|^sleep(?: mode)?(?: karo| kar do)?$|^so jao$",
         "signout": r"^(?:sign ?out|log ?off|log ?out)(?: karo| kar do)?$", "cancel": r"^(?:shutdown|restart) (?:cancel|rok|roko|mat)(?: karo| kar do| do)?$"}
DARK = re.compile(rf"^(?P<which>dark|kaala|light) (?:mode|theme)(?: (?:(?P<off>band|off|hata|hatao)|chalu|on|lagao))?{DO}$")
IP = re.compile(r"^(?:mera |laptop ka )?ip(?: address)?(?: kya hai| batao)?$")
ASK = {"kill": "{0} ko zabardasti band kar dun? Jo save nahi hua wo chala jayega.", "off": "Laptop band kar dun? Jo save nahi hua wo chala jayega.",
       "restart": "Laptop restart kar dun? Jo save nahi hua wo chala jayega.", "sleep": "Laptop sula dun?", "signout": "Windows se sign out kar dun? Khule saare program band honge."}
YES = re.compile(r"^(?:(?:haan|han|ha|ji|yes|ok|okay|(?:theek|thik|ठीक)(?: hai)?|bilkul|pakka|kar do|kardo|karo|hata do|band kar do|sula do|do it)\W*)+$")
NO = re.compile(r"^(?:(?:nahi|nahin|na|no|mat|mat karo|rehne do|cancel|ruko|chhodo|chhod do)\W*)+$")


@dataclass
class Act:
    kind: str       # close | kill | front | size | keys | type | copy | report | slow | startup | clean | bin | power | dark | ip
    arg: str = ""
    how: str = ""   # for a window: min, max, restore, left, right; for power: off, restart, sleep, signout, cancel
    private: bool = False  # what he types or copies is written into no log


def _app(said: str) -> str:
    """The program he means, "" when the words are no program's name ("awaaz band karo", "mail banana band karo")."""
    said = re.sub(r" (?:ki |ka |wali )?window$", "", said)
    words = said.split()
    return "" if not words or len(words) > 3 or NOT_APP & set(words) else said


def _rest(text: str, said: str, start: int) -> str:
    """His own words from there on, with their commas and capitals: what he wants typed is not to be tidied."""
    n = len(said[:start].split())
    parts = text.split(None, n)
    return parts[n].strip() if len(parts) > n else ""


def match(text: str) -> Act | None:
    """One of these sentences as an Act, else None. Reads no screen and no file, so it is the same on every system."""
    text, colon = re.subn(r":\s", " ", text, count=1)  # "type karo: hello" and "टाइप करो: हेलो"
    t = hindi.roman(text)
    if not t or len(t) > 1200:
        return None
    if (m := TYPE.match(t)) or colon and (m := TYPED.match(t)):
        return Act("type", _rest(text, t, m.start("text")), private=True)
    if colon and (m := COPY.match(t)):
        return Act("copy", _rest(text, t, m.start("text")), private=True)
    if len(t) > 60:  # a long sentence is a question for the brain
        return None
    for kind, rx in (("report", REPORT), ("slow", SLOW), ("startup", STARTUP), ("clean", CLEAN), ("bin", BIN), ("ip", IP)):
        if rx.match(t):
            return Act(kind)
    for how, rx in POWER.items():
        if re.match(rx, t):
            return Act("power", how=how)
    if m := DARK.match(t):
        return Act("dark", "1" if (m["which"] != "light") != bool(m["off"]) else "0")
    for rx, keys in KEY:
        if rx.match(t):
            return Act("keys", keys)
    if re.match(rf"^(?:{THIS} )?window (?:ko )?(?:band|close){DO}$|^close (?:this )?window$", t):
        return Act("close")
    if m := SIZE.match(t):
        how = next(k for k, v in SIZES.items() if re.fullmatch(v, m["how"]))
        if not m["app"] or (app := _app(m["app"])):
            return Act("size", app if m["app"] else "", how)
    for kind, rxs in (("front", FRONT), ("close", CLOSE)):
        for rx in rxs:
            if (m := rx.match(t)) and (app := _app(m["app"])):
                return Act("kill" if m.groupdict().get("force") else kind, app)
    return None


def question(a: Act) -> str | None:
    """What she asks before she does it, None when it needs no yes."""
    if a.kind == "kill":
        return ASK["kill"].format(a.arg.title())
    if a.kind == "power" and a.how != "cancel":
        return ASK[a.how]
    if a.kind == "clean" and (found := _old_temp())[0]:
        return f"Temp folder me {found[0]} purani files hain, {found[1] / 1e6:.0f} MB. Hata dun?"
    if a.kind == "bin" and (n := _bin()[0]):
        return f"Recycle bin me {n} cheezein hain. Hamesha ke liye hata dun?"
    return None


# ── windows ──

def _user():
    from ctypes import wintypes

    u = ctypes.windll.user32
    u.GetForegroundWindow.restype = u.GetWindow.restype = wintypes.HWND
    for f in (u.IsWindowVisible, u.IsIconic, u.GetWindowTextLengthW, u.SetForegroundWindow, u.BringWindowToTop, u.IsWindow):
        f.argtypes = [wintypes.HWND]
    u.GetWindow.argtypes, u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_uint], [wintypes.HWND, ctypes.c_int]
    u.GetWindowTextW.argtypes = u.GetClassNameW.argtypes = [wintypes.HWND, ctypes.c_wchar_p, ctypes.c_int]
    u.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.PostMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
    return u


@dataclass
class Win:
    hwnd: int
    title: str
    prog: str   # "chrome", "code": the file's name without .exe
    pid: int
    away: bool = False  # on another of his desktops: open, but not what "ye window" means

    @property
    def label(self) -> str:
        """What he would call it: the program's own name at the end of the title, or the file's name."""
        return self.prog if self.prog in BROWSERS else self.title.rsplit(" - ", 1)[-1].strip().lower() or self.prog


def windows() -> list[Win]:
    """Every window he sees on the taskbar, the one in front first. Her own page is not among them."""
    import psutil
    from ctypes import wintypes

    u, found = _user(), []

    def each(hwnd, _):
        n = u.GetWindowTextLengthW(hwnd)
        if not (n and u.IsWindowVisible(hwnd)) or u.GetWindow(hwnd, 4) or u.GetWindowLongW(hwnd, -20) & 0x80:  # owned by another, or a tool window
            return True
        hidden = ctypes.c_int()
        ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 14, ctypes.byref(hidden), 4)  # kept ready only (a store app), or on another desktop
        title, cls, pid = ctypes.create_unicode_buffer(n + 1), ctypes.create_unicode_buffer(64), wintypes.DWORD()
        u.GetWindowTextW(hwnd, title, n + 1)
        u.GetClassNameW(hwnd, cls, 64)
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if cls.value in ("Progman", "WorkerW", "Shell_TrayWnd") or title.value.strip() == "SHANI" or hidden.value and cls.value in STORE:
            return True
        try:
            prog = psutil.Process(pid.value).name().lower().removesuffix(".exe")
        except psutil.Error:
            prog = ""
        found.append(Win(hwnd, title.value, prog, pid.value, bool(hidden.value)))
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(each), 0)
    return found


def named(said: str, wins: list[Win]) -> list[Win]:
    """The windows of the program he names. A browser only by its own name: its title is the page it shows."""
    want = ALIAS.get(said, said)
    words = want.split()
    by_file = [w for w in wins if w.prog == want.replace(" ", "") or w.prog.startswith(words[0]) and len(words) == 1 and len(want) > 2]
    return by_file or [w for w in wins if w.prog not in BROWSERS and all(any(part.startswith(x) for part in re.split(r"\W+", w.label)) for x in words)]


def _mine(a: Act, wins: list[Win]) -> list[Win]:
    return named(a.arg, wins) if a.arg else [w for w in wins if not w.away][:1]  # no name: the window in front


WINDOWS = set("svchost memcompression system registry dwm csrss lsass services wininit winlogon smss fontdrvhost".split())  # not his to close
OPENED = {"chrome": "chrome", "msedge": "msedge", "notepad": "notepad", "code": "code", "wt": "windowsterminal", "calc": "calculator",
          "taskmgr": "taskmgr", "spotify:": "spotify", "whatsapp:": "whatsapp"}  # what system.py starts -> the program that then runs


def show(target: str) -> str | None:
    """"Chrome kholo" when Chrome is open already: its window to the front. None when the program has to be started."""
    if sys.platform != "win32" or target not in OPENED:
        return None
    try:
        hits = named(OPENED[target], windows())
        if hits:
            front(hits[0])
        return f"{hits[0].label.title()} pehle se khula hai, saamne kar diya." if hits else None
    except Exception:  # then it is started as before
        return None


def front(w: Win) -> None:
    """Bring it forward. Windows lets a program in the back do that only while it shares the input of the one in front."""
    u, k = _user(), ctypes.windll.kernel32
    if u.IsIconic(w.hwnd):
        u.ShowWindow(w.hwnd, 9)
    there, here = u.GetWindowThreadProcessId(u.GetForegroundWindow(), None), k.GetCurrentThreadId()
    u.AttachThreadInput(here, there, True)
    u.BringWindowToTop(w.hwnd)
    done = u.SetForegroundWindow(w.hwnd)
    u.AttachThreadInput(here, there, False)
    if not done:  # the last way: after a key press of its own every program may
        press("alt")
        u.SetForegroundWindow(w.hwnd)


def press(keys: str) -> None:
    """"ctrl+shift+tab": down in that order, up in the other."""
    u, codes = ctypes.windll.user32, [VK[k] for k in keys.split("+")]
    for c in codes:
        u.keybd_event(c, 0, 0, 0)
    for c in reversed(codes):
        u.keybd_event(c, 0, 2, 0)


def write(text: str) -> None:
    """His words into whatever has the cursor, letter by letter, as the keyboard would send them."""
    from ctypes import wintypes

    class Key(ctypes.Structure):
        _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ctypes.c_void_p)]

    class Input(ctypes.Structure):
        _fields_ = [("type", wintypes.DWORD), ("key", Key), ("pad", ctypes.c_ubyte * 8)]
    raw = text.encode("utf-16-le")
    for i in range(0, len(raw), 2):
        for up in (0, 2):  # 4: the number is a letter and no key
            ctypes.windll.user32.SendInput(1, ctypes.byref(Input(1, Key(0, int.from_bytes(raw[i:i + 2], "little"), 4 | up, 0, None))), ctypes.sizeof(Input))
        time.sleep(.004)


# ── how the laptop is doing ──

def _gb(n: float) -> str:
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


def report(slow: bool = False) -> str:
    """CPU, memory, the programs that take most of it, the disks, the battery, and what is wrong if anything is."""
    import psutil

    procs = list(psutil.process_iter(["name", "memory_info"]))
    for p in procs:
        try:
            p.cpu_percent(None)  # the first call only starts the count
        except psutil.Error:
            pass
    cpu, cores = psutil.cpu_percent(interval=.5), psutil.cpu_count() or 1
    ram, busy, mem = psutil.virtual_memory(), {}, {}
    for p in procs:
        try:
            name = (p.info["name"] or "?").removesuffix(".exe")
            if name not in ("System Idle Process", "Idle"):
                mem[name] = mem.get(name, 0) + (p.info["memory_info"].rss if p.info["memory_info"] else 0)
                busy[name] = busy.get(name, 0) + p.cpu_percent(None) / cores
        except psutil.Error:
            pass
    heavy = sorted((n for n in mem if n.lower() not in WINDOWS), key=mem.get, reverse=True)[:3]  # what he could close
    hot = max(busy, key=busy.get, default="")
    disks = []
    for d in psutil.disk_partitions():
        try:
            if "fixed" in d.opts:
                disks.append((d.device[:1], psutil.disk_usage(d.mountpoint)))
        except OSError:
            pass
    wrong = []
    if cpu > 80 and hot:
        wrong.append(f"CPU pe sabse zyada zor {hot} ka hai, {busy[hot]:.0f}%.")
    if ram.percent > 85 and heavy:
        wrong.append(f"RAM lagbhag bhar gayi hai. {heavy[0]} band karne se {_gb(mem[heavy[0]])} khulega.")
    wrong += [f"{name} drive bharne wali hai, sirf {_gb(u.free)} khali." for name, u in disks if u.free / u.total < .1]
    if slow and not wrong:
        wrong.append(f"Abhi kuch atka nahi dikh raha. Sabse zyada CPU {hot} le raha hai, {busy.get(hot, 0):.0f}%." if hot else "Abhi kuch atka nahi dikh raha.")
    b = psutil.sensors_battery()
    parts = [f"CPU {cpu:.0f}%, RAM {ram.percent:.0f}% bhari ({_gb(ram.total)} me se {_gb(ram.total - ram.available)}).",
             "Sabse zyada RAM: " + ", ".join(f"{n} {_gb(mem[n])}" for n in heavy) + ".",
             " ".join(f"{name} drive me {_gb(u.free)} khali." for name, u in disks),
             f"Battery {b.percent:.0f}%, charger {'laga hai' if b.power_plugged else 'nahi laga'}." if b else "",
             f"Laptop {(time.time() - psutil.boot_time()) / 3600:.0f} ghante se chalu hai."]
    return " ".join([*wrong, *filter(None, parts), "" if wrong or slow else "Sab theek hai."]).strip()


def startup() -> str:
    """What starts with his login: the Run keys and the Startup folder. Names only."""
    import winreg

    names = set()
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
                names.update(winreg.EnumValue(k, i)[0] for i in range(winreg.QueryInfoKey(k)[1]))
        except OSError:
            pass
    folder = pathlib.Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup"
    names.update(f.stem for f in folder.glob("*") if f.suffix.lower() in (".lnk", ".vbs", ".bat", ".cmd"))
    names = {re.sub(r"[_-]?[0-9A-Fa-f]{16,}$", "", n) for n in names}  # Chrome's own entries end in a long number
    if not names:
        return "Login pe koi alag program nahi chalta."
    return f"Login pe {len(names)} program chalte hain: {', '.join(sorted(names, key=str.lower))}. Kisi ko rokna ho to bolo: startup apps settings."


def _temp() -> pathlib.Path:
    """His temp folder, or no folder at all when the name Windows gives is not one: nothing else is ever cleaned."""
    folder = pathlib.Path(os.environ.get("TEMP") or os.environ.get("TMP") or "")
    return folder if re.search("te?mp", folder.name, re.I) else pathlib.Path("")


def _old_temp(root: pathlib.Path | None = None, now: float | None = None) -> tuple[int, int, list[pathlib.Path]]:
    """(how many, bytes, the files): plain files in his temp folder that nothing has written to for a day. No link is followed."""
    root, now, files, size = root or _temp(), now or time.time(), [], 0
    if not root.name or not root.is_dir():
        return 0, 0, []
    for folder, _, names in os.walk(root):
        for name in names:
            f = pathlib.Path(folder, name)
            try:
                st = f.lstat()
            except OSError:
                continue
            if st.st_mode & 0o170000 == 0o100000 and now - st.st_mtime > 86400:  # a plain file, no link
                files.append(f)
                size += st.st_size
    return len(files), size, files


def clean(root: pathlib.Path | None = None, now: float | None = None) -> str:
    gone = freed = 0
    for f in _old_temp(root, now)[2]:
        try:
            size = f.lstat().st_size
            f.unlink()
            gone, freed = gone + 1, freed + size
        except OSError:  # a program still has it open
            pass
    return f"{gone} files hata di, {_gb(freed)} khula." if gone else "Temp folder me hatane layak kuch purana nahi hai."


def _bin() -> tuple[int, int]:
    """(things, bytes) in the recycle bin."""
    class Info(ctypes.Structure):
        _pack_ = 1 if ctypes.sizeof(ctypes.c_void_p) == 4 else 8
        _fields_ = [("size", ctypes.c_ulong), ("bytes", ctypes.c_longlong), ("items", ctypes.c_longlong)]
    info = Info(ctypes.sizeof(Info))
    return (info.items, info.bytes) if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) == 0 else (0, 0)


def ip() -> str:
    import socket

    import psutil

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))  # no packet goes out: it only asks which of his addresses leads outside
            mine = s.getsockname()[0]
        except OSError:
            mine = ""
    tail = next((a.address for name, rows in psutil.net_if_addrs().items() if "tailscale" in name.lower()
                 for a in rows if a.family == socket.AF_INET and a.address.startswith("100.")), "")  # 169.254...: installed, not signed in
    return (f"Laptop ka IP {mine} hai." if mine else "Laptop abhi kisi network pe nahi hai.") + (f" Tailscale pe {tail}." if tail else "")


def dark(on: bool) -> str:
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", 0, winreg.KEY_SET_VALUE) as k:
        for name in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, 0 if on else 1)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "ImmersiveColorSet", 2, 500, None)  # tell every window that the colours changed
    return "Dark mode chalu." if on else "Light mode chalu."


def _later(job, *args, after: float = 3) -> None:
    """After she has said so."""
    threading.Timer(after, job, args).start()


def _power(how: str) -> str:
    if how == "cancel":
        done = subprocess.run(["shutdown", "/a"], capture_output=True, creationflags=HIDDEN).returncode == 0
        return "Rok diya." if done else "Koi shutdown chal nahi raha tha."
    if how == "sleep":
        _later(ctypes.windll.powrprof.SetSuspendState, 0, 1, 0)
        return "Theek hai, sula rahi hoon."
    if how == "signout":
        _later(subprocess.run, ["shutdown", "/l"])
        return "Theek hai, sign out kar rahi hoon."
    subprocess.run(["shutdown", "/r" if how == "restart" else "/s", "/t", "20"], capture_output=True, creationflags=HIDDEN)
    return f"Bees second me laptop {'restart' if how == 'restart' else 'band'} hoga. Rokna ho to bolo: shutdown cancel karo."


def _close(a: Act, wins: list[Win], force: bool = False) -> str | None:
    import psutil

    hits = _mine(a, wins)
    if not hits:
        return None
    name = (a.arg or hits[0].label).title()
    if force:
        if any(w.prog in KEEP for w in hits):
            return f"{name} Windows ka apna hissa hai, use zabardasti band nahi karti."
        for pid in {w.pid for w in hits}:
            try:
                psutil.Process(pid).terminate()
            except psutil.Error:
                pass
        return f"{name} ko zabardasti band kar diya."
    u = _user()
    for w in hits:
        u.PostMessageW(w.hwnd, 0x10, 0, 0)  # WM_CLOSE: what the X button sends, so it may ask to save
    end = time.monotonic() + 2
    while time.monotonic() < end and any(u.IsWindow(w.hwnd) and u.IsWindowVisible(w.hwnd) for w in hits):
        time.sleep(.1)
    left = any(u.IsWindow(w.hwnd) and u.IsWindowVisible(w.hwnd) for w in hits)
    return f"{name} kuch pooch raha hai, shayad save karna hai. Screen dekho." if left else f"{name} band kar diya."


def run(a: Act, known: bool = True) -> str | None:
    """Do it and say so. None when it names a program that isn't open and that she doesn't know (known=False): then it was
    no command of this kind, and the sentence goes on to the brain."""
    if a.kind == "report" or a.kind == "slow":
        return report(a.kind == "slow")
    if sys.platform != "win32":
        return "Ye kaam sirf Windows laptop pe hota hai."
    try:
        if a.kind == "startup":
            return startup()
        if a.kind == "ip":
            return ip()
        if a.kind == "clean":
            return clean()
        if a.kind == "bin":
            if not _bin()[0]:
                return "Recycle bin pehle se khali hai."
            ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7)  # no question of its own, no progress window, no sound
            return "Recycle bin khali kar diya."
        if a.kind == "power":
            return _power(a.how)
        if a.kind == "dark":
            return dark(a.arg == "1")
        if a.kind == "copy":
            subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $env:SHANI_TEXT"], env={**os.environ, "SHANI_TEXT": a.arg},
                           capture_output=True, creationflags=HIDDEN, timeout=20)  # through the environment: his words never become a command
            return "Laptop ke clipboard me rakh diya. Ctrl+V se chipkao."
        wins = windows()
        if a.kind in ("keys", "type"):
            if not (here := [w for w in wins if not w.away]):
                return "Koi window khuli nahi hai."
            front(here[0])  # typed into her own page, the keys would land in it
            time.sleep(.15)
            if a.kind == "keys":
                press(a.arg)
                return "Theek hai."
            write(a.arg[:1000])
            return "Likh diya."
        hits = _mine(a, wins)
        if not hits:
            return f"{a.arg.title()} khula nahi hai." if known and a.arg else None
        if a.kind in ("close", "kill"):
            return _close(a, wins, a.kind == "kill")
        if a.kind == "front":
            front(hits[0])
            return f"{a.arg.title()} saamne hai."
        if a.kind == "size":
            u = _user()
            if a.how in ("left", "right"):
                front(hits[0])
                time.sleep(.15)
                press(f"win+{a.how}")
            else:
                for w in hits:
                    u.ShowWindow(w.hwnd, {"min": 6, "max": 3, "restore": 9}[a.how])
            return {"min": "Chhoti kar di.", "max": "Badi kar di.", "restore": "Wapas kar di.", "left": "Left me laga di.", "right": "Right me laga di."}[a.how]
    except Exception as e:  # he hears why, and not nothing
        return f"Nahi ho paya: {type(e).__name__}"
    return None
