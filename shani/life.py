"""Sentences about his own life that Shani handles on the laptop, at once and without the model.

    "mere profile me jodo ki maine Docker ka course kiya"       kept in the vault

server.py asks handle() before anything goes to Claude. Only from the laptop or Tailscale, and not while the laptop is locked.
"""
import pathlib
import re

import hindi

PROFILE = re.compile(r"^(?:mer[aei] )?profile (?:me|mein|par|pe) (?:ye |yeh )?(?:jodo|jod do|add karo|add kar do|daal ?do|dalo|likho|likh do)\b(?: ki\b)?")


def handle(text: str, data: pathlib.Path) -> str | None:
    """The answer when the sentence is one of these, else None."""
    said = hindi.roman(text)
    if m := PROFILE.match(said):
        import vault

        fact = hindi.own(text, m.end(), len(said)).strip(" :,-.")
        if not fact:
            return "Kya jodun? Bolo: mere profile me jodo ki maine Docker ka course kiya."
        vault.remember(fact, "work", data / "vault.db")
        return f"Profile me jod diya: {fact}"
    return None
