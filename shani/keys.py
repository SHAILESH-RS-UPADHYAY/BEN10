"""A small window for a key or an app password. It opens the page where he gets it, tries it out, and keeps it in Windows Credential Manager.

    python shani/keys.py gmail | hunter | telegram | calendar        or say "Gmail jodo"

What he pastes goes to the service it belongs to and into Credential Manager. It is in no log, no chat and not in this repo.
"""
import imaplib
import pathlib
import re
import secrets
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import config  # noqa: E402


def _get(url: str, **k):
    import httpx

    return httpx.get(url, timeout=20, **k)


# ── each takes what he has filled in and returns what is wrong with it, or "" ──

def gmail(v: dict, imap=config.imap) -> str:
    v["GMAIL_APP_PASSWORD"] = "".join(v["GMAIL_APP_PASSWORD"].split())  # Google shows it in groups of four
    if len(v["GMAIL_APP_PASSWORD"]) != 16:
        return "App password 16 akshar ka hota hai. Ye tumhara Gmail wala password nahi hai."
    try:
        m = imap("imap.gmail.com", 993)
        m.login(v["GMAIL_USER"], v["GMAIL_APP_PASSWORD"])
        m.logout()
    except imaplib.IMAP4.error:
        return "Gmail ne mana kar diya. Email aur 16 akshar phir se dekho."
    return ""


def hunter(v: dict, get=_get) -> str:
    return "" if get("https://api.hunter.io/v2/account", headers={"X-API-KEY": v["HUNTER_API_KEY"]}).status_code == 200 else "Hunter ne key nahi maani. Page se poori key copy karo."


CODE = str(secrets.randbelow(900_000) + 100_000)  # a new one for each window


def telegram(v: dict, get=_get) -> str:
    """The chat id is that of whoever has sent the bot the code from the window: strangers write to new bots too."""
    r = get(f"https://api.telegram.org/bot{v['TELEGRAM_BOT_TOKEN']}/getUpdates")
    if r.status_code == 409:
        return "Shani ka Telegram wala session chal raha hai. Use band karke phir Jodo dabao."
    if r.status_code != 200:
        return "Telegram ne token nahi maana. BotFather ka poora token copy karo."
    chats = [m["chat"]["id"] for u in r.json()["result"] if (m := u.get("message")) and m["chat"]["type"] == "private" and m.get("text", "").strip() == CODE]
    if not chats:
        return f"Token sahi hai. Ab Telegram me apne bot ko {CODE} bhejo, phir Jodo dabao."
    v["TELEGRAM_CHAT_ID"] = str(chats[-1])
    return ""


def calendar(v: dict, get=_get) -> str:
    link = v["CALENDAR_ICS_URL"]
    if not link.startswith("https://"):
        return "Link https:// se shuru hona chahiye."
    return "" if get(link).text.startswith("BEGIN:VCALENDAR") else "Is link pe calendar nahi mila. 'Secret address in iCal format' wala link copy karo."


KEYS = {  # what he says -> title, page, what to do there, fields (name in Credential Manager, label, hidden), check
    "gmail": ("Gmail jodo", "https://myaccount.google.com/apppasswords",
              "1. Jo page khula hai usme naam likho: Shani. Phir Create dabao.\n2. Jo 16 akshar dikhe, unhe copy karke yahan Paste karo.\n"
              "Page bole ki setting available nahi hai, to pehle Google account me 2-Step Verification on karo.",
              (("GMAIL_USER", "Tumhara Gmail", False), ("GMAIL_APP_PASSWORD", "16 akshar wala app password", True)), gmail),
    "hunter": ("Hunter jodo", "https://hunter.io/api-keys",
               "1. Google se login karo, muft hai aur card nahi lagta. Kabhi kabhi SMS wala code maangte hain.\n2. API key copy karke yahan Paste karo.", (("HUNTER_API_KEY", "Hunter ki API key", True),), hunter),
    "telegram": ("Telegram jodo", "https://t.me/BotFather",
                 "1. BotFather ko /newbot bhejo aur bot ka naam rakho.\n2. Jo token mile use yahan Paste karo.\n" f"3. Apne naye bot ko {CODE} bhejo.", (("TELEGRAM_BOT_TOKEN", "Bot ka token", True),), telegram),
    "calendar": ("Calendar jodo", "https://calendar.google.com/calendar/r/settings",
                 "1. Baayi taraf apne calendar pe click karo.\n2. Neeche 'Secret address in iCal format' copy karke yahan Paste karo.", (("CALENDAR_ICS_URL", "Calendar ka secret link", True),), calendar),
}


def keep(what: str, v: dict, store=None) -> str:
    """Try it, then keep it. What went wrong, or ""."""
    v = {k: x.strip() for k, x in v.items()}
    if not all(v.values()):
        return "Khaali jagah bharo."
    try:
        if wrong := KEYS[what][4](v):
            return wrong
    except Exception as e:  # no network
        return f"Internet se jaanch nahi ho payi ({type(e).__name__}). Ek baar phir dabao."
    if store is None:
        import keyring

        store = keyring.set_password
    for name, value in v.items():
        store(config.SERVICE, name, value)
    return ""


def show(what: str) -> None:
    """The window, in a program of its own."""
    subprocess.Popen([sys.executable, str(HERE / "keys.py"), what], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


SAID = re.compile(rf"^(?P<what>{'|'.join(KEYS)})(?: ko| ki key)? (?:jodo|jod do|connect karo|connect kar do)$")


def handle(said: str) -> str | None:
    """"Gmail jodo", in the Roman words of hindi.py."""
    if not (m := SAID.match(said)):
        return None
    show(m["what"])
    return "Laptop pe chhoti window khol di. Usme likha hai kya karna hai."


def window(what: str) -> None:
    import ctypes
    import threading
    import tkinter as tk
    import webbrowser

    from bubble import BG, MUTED, TEXT

    title, page, how, fields, _ = KEYS[what]
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
    root = tk.Tk()
    px = root.winfo_fpixels("1i") / 96
    root.title(f"Shani: {title}")
    root.iconbitmap(HERE / "web" / "shani.ico")
    root.configure(bg=BG, padx=26 * px, pady=20 * px)
    look = {"bg": BG, "font": ("Segoe UI", 11), "justify": "left", "anchor": "w", "wraplength": 460 * px}
    tk.Label(root, text=how, fg=TEXT, **look).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10 * px))
    button = {"bg": "#0d2b3a", "fg": TEXT, "activebackground": "#154357", "activeforeground": TEXT, "relief": "flat", "font": ("Segoe UI", 10), "padx": 12, "pady": 4, "cursor": "hand2"}
    boxes = {}
    for i, (name, label, hidden) in enumerate(fields):
        tk.Label(root, text=label, fg=MUTED, **look).grid(row=1 + 2 * i, column=0, sticky="w")
        box = boxes[name] = tk.Entry(root, width=44, show="•" if hidden else "", bg="#0a1a24", fg=TEXT, insertbackground=TEXT, relief="flat", font=("Segoe UI", 12))
        box.grid(row=2 + 2 * i, column=0, sticky="we", ipady=5 * px, pady=(2 * px, 10 * px))
        box.insert(0, "" if hidden else config.secret(name) or "")

        def paste(box=box):
            try:
                text = root.clipboard_get()
            except tk.TclError:  # empty, or a picture
                return
            box.delete(0, "end")
            box.insert(0, text.strip())
        tk.Button(root, text="Paste", command=paste, **button).grid(row=2 + 2 * i, column=1, padx=(8 * px, 0), pady=(2 * px, 10 * px))
    said = tk.Label(root, text="", fg="#ffb547", **look)
    said.grid(row=20, column=0, columnspan=2, sticky="w")
    done: list[str] = []

    def go(_=None):
        said.configure(text="Jaanch rahi hoon...", fg=MUTED)
        values = {k: b.get() for k, b in boxes.items()}
        threading.Thread(target=lambda: done.append(keep(what, values)), daemon=True).start()
        root.after(200, wait)

    def wait():
        if not done:
            root.after(200, wait)
        elif wrong := done.pop():
            said.configure(text=wrong, fg="#ffb547")
        else:
            said.configure(text="Jud gaya. Ye window ab khud band hogi.", fg="#5dffa8")
            root.after(4000, root.destroy)
    tk.Button(root, text="Jodo", command=go, **button).grid(row=21, column=0, sticky="w", pady=(10 * px, 0))
    root.bind("<Return>", go)
    webbrowser.open(page)
    root.after(1500, lambda: (root.lift(), root.attributes("-topmost", True)))  # above the page that has just opened
    next(iter(boxes.values())).focus_set()
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in KEYS:
        raise SystemExit(__doc__)
    window(sys.argv[1])
