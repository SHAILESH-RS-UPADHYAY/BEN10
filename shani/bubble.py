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
KEY = "Ctrl+Alt+S"


def short(text: str, most: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0] + "..."


def plain(dot: str, heard: str, line: str) -> tuple[str, str, str]:
    """What may stand there when others could see it too: nothing of his money, his day or what he said."""
    return dot, "", redact(line)


class Bubble:
    def __init__(self, run=None):
        self.q: queue.Queue = queue.Queue()
        self.until, self.state = 0.0, ""  # when it goes away by itself; what it shows
        threading.Thread(target=run or self._run, daemon=True).start()

    def show(self, state: str, heard: str = "", line: str = "", for_s: float = 3) -> None:
        self.state, self.until = state, time.monotonic() + for_s
        self.q.put((DOT[state], short(heard, 70), short(line or LINE.get(state, ""), 230)))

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
        alpha, beat = 0.0, 0

        def tick() -> None:
            nonlocal alpha, beat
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
                root.geometry(f"+{(root.winfo_screenwidth() - w) // 2}+{int(root.winfo_screenheight() - h - 84 * px)}")  # above the taskbar
            want = .97 if time.monotonic() < self.until else 0.0
            if alpha != want:
                alpha = min(want, alpha + .2) if want > alpha else max(want, alpha - .12)
                root.attributes("-alpha", alpha)
            beat += 1
            grow = (0, .6, 1.2, .6)[beat // 5 % 4] * px if self.state == "listening" else 0
            dot.coords(light, 2 * px - grow, 2 * px - grow, 12 * px + grow, 12 * px + grow)
            root.after(30 if alpha else 90, tick)
        tick()
        root.mainloop()


def on_key(job) -> None:
    """Ctrl+Alt+S: she listens at once, without her name. For a loud room, or when he doesn't want to call out."""
    from ctypes import wintypes

    user = ctypes.windll.user32
    if not user.RegisterHotKey(None, 1, 0x4003, ord("S")):  # Ctrl, Alt, and once however long it is held
        print(f"key: {KEY} belongs to another program", flush=True)
        return
    msg = wintypes.MSG()
    while user.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == 0x0312:
            job()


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
