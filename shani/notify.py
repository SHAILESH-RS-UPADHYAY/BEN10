"""Ping Shailesh's phone through his own Telegram bot (free). Used when the guard needs an approval.

Setup once: make a bot with @BotFather, send it any message, then save two secrets in Credential Manager:
    python -c "import keyring; keyring.set_password('shani', 'TELEGRAM_BOT_TOKEN', input('bot token: '))"
    python -c "import keyring; keyring.set_password('shani', 'TELEGRAM_CHAT_ID', input('your chat id: '))"
(environment variables with the same names work too). SHANI_URL, if set, is added as the link to open the HUD,
for example http://my-laptop.tail1234.ts.net:8010 (your Tailscale name; never a public URL).

The message never carries the full command, only what kind of call it is, because notifications show on the lock screen.
Approving still happens on the HUD/app, never in Telegram.
"""
import os

import httpx

import config
import redact


def send(text: str, post=httpx.post) -> bool:
    token, chat = config.secret("TELEGRAM_BOT_TOKEN"), config.secret("TELEGRAM_CHAT_ID")
    if not (token and chat):
        return False
    try:
        r = post(f"https://api.telegram.org/bot{token}/sendMessage",
                 json={"chat_id": chat, "text": redact.redact(text)[:1000], "disable_web_page_preview": True}, timeout=5)
        return r.status_code == 200
    except Exception:  # a ping that fails must never break the guard
        return False


def approval(level: str, tool: str, reason: str, post=httpx.post) -> bool:
    colour = {"red": "Laal (PIN chahiye)", "yellow": "Peela (ek tap)"}.get(level, level)
    short = tool.split("__")[-1] if tool.startswith("mcp__") else tool
    link = os.environ.get("SHANI_URL", "")
    text = f"Shani ko approval chahiye: {colour}\n{short}: {reason}\nHUD ya app kholo{': ' + link if link else ''}"
    return send(text, post)
