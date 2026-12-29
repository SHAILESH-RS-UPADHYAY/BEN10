"""The sign at the bottom of the screen: she heard her name, what she understood, what she says. So he sees that she is there also
when the laptop is muted. It never takes the keyboard away, and clicks go through it.

Runs inside the listener (voice.py), with tkinter from the standard library. Only the thread in _run() touches tkinter.
As a program it shows one notice of the server, from stdin, without a sound (chores.show).
"""
import ctypes
import queue
import threading
import time

from redact import redact

BG, TEXT, MUTED = "#02070c", "#c8fbff", "#5c8fa3"  # the colours of her page (web/hud.html)
DOT = {"listening": "#5ff6ff", "thinking": "#ffb547", "speaking": "#5dffa8"}
LINE = {"listening": "Sun rahi hoon...", "thinking": "Soch rahi hoon..."}
KEY, STOP_KEY = "Ctrl+Alt+S", "Ctrl+Alt+X"


def short(text: str, most: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0] + "..."


def plain(dot: str, heard: str, line: str) -> tuple[str, str, str]:
    """What may stand there when others could see it too: nothing of his money, his day or what he said."""
    return dot, "", redact(line)


class Bubble:
    def __init__(self, run=None, stop=None):
        self.stop = stop  # what the Stop button beside the sign does while she talks; None: no button
        self.q: queue.Queue = queue.Queue()
        self.until, self.state = 0.0, ""  # when it goes away by itself; what it shows
        threading.Thread(target=run or self._run, daemon=True).start()

    def show(self, state: str, heard: str = "", line: str = "", for_s: float = 3, most: int = 230) -> None:
        self.state, self.until = state, time.monotonic() + for_s
        self.q.put((DOT[state], short(heard, 70), short(line or LINE.get(state, ""), most)))

    def stay(self, for_s: float = 1.5) -> None:
        """It is still wanted: he is talking."""
        self.until = max(self.until, time.monotonic() + for_s)

    def leave(self, for_s: float = 3) -> None:
        """She has finished. When he has called her again meanwhile, it is about that and stays."""
        if self.state != "listening":
            self.until = time.monotonic() + for_s

    def _run(self) -> None:
        try:
            import tkinter

            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text on a scaled screen
            root = tkinter.Tk()
        except Exception as e:  # she works without it
            print("bubble:", type(e).__name__, e, flush=True)
            return
        px = root.winfo_fpixels("1i") / 96
        root.overrideredirect(True)
        # always there, only invisible: tkinter gives a window that it brings back the keyboard, in the middle of his typing
        root.attributes("-topmost", True, "-alpha", 0.0)
        root.geometry("+0+-2000")
        root.configure(bg=BG, padx=20 * px, pady=13 * px)
        dot = tkinter.Canvas(root, width=14 * px, height=14 * px, bg=BG, highlightthickness=0)
        light = dot.create_oval(2 * px, 2 * px, 12 * px, 12 * px, width=0)
        heard = tkinter.Label(root, bg=BG, fg=MUTED, font=("Segoe UI", 10), anchor="w", justify="left")
        line = tkinter.Label(root, bg=BG, fg=TEXT, font=("Segoe UI", 13), anchor="w", justify="left", wraplength=560 * px)
        dot.grid(row=1, column=0, padx=(0, 13 * px))
        heard.grid(row=0, column=1, sticky="w")
        line.grid(row=1, column=1, sticky="w")
        root.update_idletasks()
        user, hwnd = ctypes.windll.user32, ctypes.windll.user32.GetParent(root.winfo_id())
        user.SetWindowLongW(hwnd, -20, user.GetWindowLongW(hwnd, -20) | 0x08000000 | 0x80000 | 0x80 | 0x20)  # no focus, see-through for clicks, not in the taskbar
        alone = user.SetWindowDisplayAffinity(hwnd, 0x11)  # only on his own screen: it may say something private while he shares it in a call
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(2)), 4)  # Windows 11 rounds the corners
        # the Stop button: a window of its own beside the sign, because the sign lets every click through. It takes a click, never the keyboard
        button = tkinter.Toplevel(root)
        button.overrideredirect(True)
        button.attributes("-topmost", True, "-alpha", 0.0)
        button.geometry("+0+-2000")
        press = tkinter.Label(button, text=f"\u25a0  Stop   {STOP_KEY}", bg="#2a0a10", fg="#ff8a96", font=("Segoe UI", 11, "bold"), padx=int(16 * px), pady=int(11 * px), cursor="hand2")
        press.pack()
        press.bind("<Button-1>", lambda e: self.stop and threading.Thread(target=self.stop, daemon=True).start())
        button.update_idletasks()
        hwnd2 = user.GetParent(button.winfo_id())
        user.SetWindowLongW(hwnd2, -20, user.GetWindowLongW(hwnd2, -20) | 0x08000000 | 0x80000 | 0x80)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd2, 33, ctypes.byref(ctypes.c_int(2)), 4)
        alpha, beat, place, shown = 0.0, 0, (0, -2000), (0, -2000)  # where the button belongs, and where it is

        def tick() -> None:
            nonlocal alpha, beat, place, shown
            new = None
            while not self.q.empty():
                new = self.q.get()
            if new:
                new = new if alone else plain(*new)
                dot.itemconfigure(light, fill=new[0])
                heard.configure(text=new[1])
                heard.grid() if new[1] else heard.grid_remove()
                line.configure(text=new[2])
                root.update_idletasks()
                w, h = root.winfo_reqwidth(), root.winfo_reqheight()
                x, y = (root.winfo_screenwidth() - w) // 2, int(root.winfo_screenheight() - h - 84 * px)
                root.geometry(f"+{x}+{y}")  # above the taskbar
                place = (int(x + w + 10 * px), int(y + (h - button.winfo_reqheight()) / 2))
            want = .97 if time.monotonic() < self.until else 0.0
            if alpha != want:
                alpha = min(want, alpha + .2) if want > alpha else max(want, alpha - .12)
                root.attributes("-alpha", alpha)
            on = bool(self.stop) and self.state == "speaking" and alpha > .5  # only while she talks is there something to stop
            spot = place if on else (0, -2000)
            if spot != shown:  # it follows the sign, which grows with every line
                shown = spot
                button.geometry(f"+{spot[0]}+{spot[1]}")
                button.attributes("-alpha", .97 if on else 0.0)
            beat += 1
            grow = (0, .6, 1.2, .6)[beat // 5 % 4] * px if self.state == "listening" else 0
            dot.coords(light, 2 * px - grow, 2 * px - grow, 12 * px + grow, 12 * px + grow)
            root.after(30 if alpha else 90, tick)
        tick()
        root.mainloop()


def on_keys(jobs: dict) -> None:
    """Ctrl+Alt+S: she listens at once, without her name (a loud room, or he doesn't want to call out). Ctrl+Alt+X: she is quiet
    at once. jobs: {"S": what that key does, "X": ...}."""
    from ctypes import wintypes

    user, mine = ctypes.windll.user32, {}
    for n, (key, job) in enumerate(jobs.items(), 1):
        if user.RegisterHotKey(None, n, 0x4003, ord(key)):  # Ctrl, Alt, and once however long it is held
            mine[n] = job
        else:
            print(f"key: Ctrl+Alt+{key} belongs to another program", flush=True)
    msg = wintypes.MSG()
    while mine and user.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == 0x0312 and msg.wParam in mine:
            mine[msg.wParam]()


if __name__ == "__main__":
    import sys

    import voice

    text, came, k = sys.stdin.buffer.read().decode(), time.monotonic(), ctypes.windll.kernel32
    k.WaitForSingleObject(k.CreateMutexW(None, False, "ShaniNotice"), -1)  # one after the other
    while voice.locked():  # he is away: when he is back
        time.sleep(3)
    if time.monotonic() - came < 7200:
        Bubble().show("speaking", line=text, for_s=15)
        time.sleep(16)
