"""Sentences about his own life that Shani handles on the laptop, at once and without the model.

    "aaj 500 kharch kiya khane pe", "kitna karz baaki hai"       his money, see money.py: first, because it may go nowhere else
    "mere profile me jodo ki maine Docker ka course kiya"       kept in the vault
    "koi naya kaam mila?", "kaam 2 kholo", "kaam 2 bhej diya"    paid work, see leads.py
    "founders ko mail likho", "connection 2 ke baare me batao"  his LinkedIn connections, see outreach.py
    "Gmail jodo", "Hunter jodo"                                 a window for the key, see keys.py
    "meri sites ka haal", "example.com pe nazar rakho"          his own sites, see sites.py
    "Nifty ka haal", "TCS ka share price", "paper ka hisaab"    prices and his paper account, see market.py
    "setup me kya baaki hai", "agla step"                       the one next step only he can do, see doctor.guide
    "tum kya kya kar sakti ho"                                  what works right now without any setup
    "library me kya hai", "gym list do", "ye save karo <link>"  his saved reels, posts, bookmarks and songs, see library.py
    "mausam kaisa hai", "aaj ki khabar"                         weather and headlines, see world.py
    "gym gaya", "Razorpay me apply kiya", "aaj maine kya kiya"   his day, see daylog.py: last, it takes the widest range of sentences

server.py asks handle() before anything goes to Claude. Only from the laptop or Tailscale, and not while the laptop is locked.
"""
import pathlib
import re

import daylog
import hindi
import keys
import leads
import library
import market
import money
import outreach
import sites

SETUP = re.compile(r"^(?:(?:shani )?(?:ke )?setup (?:me |mein )?)?(?:aur |abhi )?kya(?: kya)? (?:baaki|bacha|rehta) hai$"
                   r"|^(?:setup ka )?agla (?:step|kadam)(?: kya hai| batao)?$|^(?:ab )?aage kya kar(?:na|o) hai$|^setup ka haal(?: batao)?$")
CAN = re.compile(r"^(?:tum |aap )?(?:mere liye )?kya(?: kya)? kar (?:sakt[ei]|let[ei]) ho$|^(?:tumhe |tumko )?kya(?: kya)? aata hai$|^(?:main |mai )?(?:tumse )?kya(?: kya)? (?:bol|pooch|puch|karwa) sakta (?:hoon|hun|hu)$"
                 r"|^(?:help|madad)(?: karo| chahiye)?$")
CAN_SAY = ("Ye sab abhi chalta hai, bina kisi setup ke. Bolo ya likho: \"Nifty ka haal\", \"mausam kaisa hai\", \"aaj ki khabar\", \"meri sites ka haal\", "
           "\"chrome kholo\", \"chrome band karo\", \"laptop ka haal\", \"koi alert aaya\", \"account 2 se claude code kholo\", \"volume kam karo\", \"kal subah 9 baje yaad dilana doctor ko call\", \"gym gaya\" diary ke liye, "
           "\"aaj 200 kharch kiya chai pe\" hisaab ke liye, \"interview practice\", \"freelance kaam dikhao\", \"library me kya hai\". "
           "Jo setup baaki hai uske liye bolo: \"agla step\".")
PROFILE = re.compile(r"^(?:mer[aei] )?profile (?:me|mein|par|pe) (?:ye |yeh )?(?:jodo|jod do|add karo|add kar do|daal ?do|dalo|likho|likh do)\b(?: ki\b)?")


told = daylog.told


def private(text: str) -> str | None:
    """"Hisaab:" or "Diary:" when the sentence is about his money or his day, which may not leave the laptop. Nothing is kept."""
    return money.handle(text, None) or daylog.handle(text, None)


def _world(said: str) -> str | None:
    import world  # httpx and the feeds only when he asks

    return world.handle(said)


def handle(text: str, data: pathlib.Path, workdir: pathlib.Path | None = None) -> str | None:
    """The answer when the sentence is one of these, else None."""
    said = hindi.roman(text)
    if not PROFILE.match(said) and (reply := money.handle(text, data)):
        return reply
    if m := PROFILE.match(said):
        import vault

        fact = hindi.own(text, m.end(), len(said)).strip(" :,-.")
        if not fact:
            return "Kya jodun? Bolo: mere profile me jodo ki maine Docker ka course kiya."
        vault.remember(fact, "work", data / "vault.db")
        return f"Profile me jod diya: {fact}"
    if SETUP.match(said):
        import doctor

        return doctor.guide(data)
    if CAN.match(said):
        return CAN_SAY
    return keys.handle(said) or leads.handle(said, data) or outreach.handle(said, data) or sites.handle(said, data) or market.handle(said) or _world(said) or library.handle(said, data, text) or daylog.handle(text, data, workdir)
