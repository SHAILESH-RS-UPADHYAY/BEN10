# Shani from your phone

Three ways in. All three go through the same guard, so a risky step still waits for your tap or PIN.

| | Best for | Cost |
|---|---|---|
| Shani app (APK) over Tailscale | voice, the HUD, approvals, a look at the screen | free (Tailscale Personal) |
| Telegram bot | quick commands while you're out | free |
| Claude app (Remote Control) | long work you want to watch and steer | in your Claude Pro plan |

Never open Shani to the internet (no `tailscale funnel`, no port forwarding, no public tunnel). Tailscale keeps it private
to your own devices.

## 1. Shani app over Tailscale

1. Install Tailscale on the laptop and the phone and sign in to the same account.
2. Pair the phone on the laptop: `python shani/devices.py add Pixel`. It prints a token once.
3. Get the APK: `gh run download -n shani-apk -D shani/data`, then open `http://<laptop's Tailscale name>:8010/shani.apk` on the phone.
4. In the app's ⚙ panel, enter the laptop's Tailscale address and that token.

Lost the phone? `python shani/devices.py remove Pixel`. Other phones keep working. `python shani/devices.py list` shows
each phone and the last day it was used.

Approvals pop up in the app. Yellow is one tap, red needs your PIN (`python shani/guard/approvals.py set-pin`).
They're only taken from the laptop or over Tailscale.

## 2. Telegram

Uses Claude Code's official Telegram channel (research preview). Needs Bun.

1. In Telegram, open @BotFather, send `/newbot`, copy the token.
2. In Claude Code: `/plugin install telegram@claude-plugins-official` (user scope), then `/telegram:configure <token>`.
3. Start Shani's Telegram session and leave the window open: `powershell -File shani\phone\telegram.ps1`
4. Message your bot. It replies with a pairing code. In that window: `/telegram:access pair <code>`, then
   `/telegram:access policy allowlist` so only you can talk to it.

The session has Shani's rules, tools and guard. When something needs approval, it waits for the app or HUD, not Telegram.

**Pings on Telegram (optional).** Reminders, job mails, and a message whenever the guard is waiting on you. Say "Telegram jodo" (or run
`python shani/keys.py telegram`), paste the bot token, send your bot the six digits from the window and press Jodo: it finds your chat by itself. Set `SHANI_URL` to the
laptop's Tailscale address to get a link in the ping. A ping about an approval says what kind of step it is, never the full command.

## 3. Claude app (Remote Control)

1. `powershell -File shani\phone\remote-control.ps1` on the laptop and leave it running. Press space for a QR code.
2. Open it in the Claude app on the phone. You see the session live and can type into it.

It carries the guard (`--settings`) and Chrome. Remote Control needs a claude.ai sign-in (`/login`), not an API key.

## Starting everything at login (optional)

The HUD server already starts at login (`python shani/start.py --setup`). To start the Telegram or Remote Control
session at login too, add a shortcut to the matching script there. That changes what runs on your laptop at login, so
it's left for you to do.
