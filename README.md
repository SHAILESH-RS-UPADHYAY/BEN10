<div align="center">

# BEN10 · Shani

**A personal Jarvis that runs on one Windows laptop and answers to one person.**

Talk to Shani from the laptop or from her Android app. Claude Code does the thinking,
Shani does the work, and anything risky waits for your yes.

[![Tests](https://github.com/SHAILESH-RS-UPADHYAY/BEN10/actions/workflows/tests.yml/badge.svg)](https://github.com/SHAILESH-RS-UPADHYAY/BEN10/actions/workflows/tests.yml)
[![Android](https://github.com/SHAILESH-RS-UPADHYAY/BEN10/actions/workflows/android.yml/badge.svg)](https://github.com/SHAILESH-RS-UPADHYAY/BEN10/actions/workflows/android.yml)
![Python](https://img.shields.io/badge/python-3.12%2B-3776AB)
![Cost](https://img.shields.io/badge/running%20cost-%E2%82%B90-2ea44f)

[The plan](docs/SHANI_PLAN.md) · [What's done](docs/TRACKER.md) · [Earlier research](docs/ROADMAP.md)

</div>

---

## What Shani is for

Four things, in this order:

1. **Your laptop, from your phone.** See the screen and give commands when you're nowhere near the desk.
2. **Chores in the background.** Shani keeps the laptop and your day in order without being asked each time.
3. **Interview mail you can trust.** New recruiter and interview mails get checked (sender, SPF/DKIM/DMARC, does it
   match a job you applied to) and announced, with fakes flagged.
4. **No running bill.** Everything is free or open-source and runs on the Claude plan you already pay for.

## What works today

| | |
|---|---|
| Voice HUD | Talk to Shani in the browser at `localhost:8010`; the reply streams in and speech starts after the first sentence. The HUD's own labels and messages are in English, and she answers in the Hinglish you speak to her. A small switch on top picks one of three looks: REACTOR (your own), ORB (a cloud of embers, in seven colours) and SENTINEL (a face drawn in level lines). She keeps the look, your phone follows it, and "orb look lagao" or "look badlo" changes it by voice. Thirty-odd more looks in a gallery. |
| Android app | The same HUD as an APK, built by GitHub Actions, reaching the laptop over Tailscale. |
| Claude Code brain | One live Claude Code session per mode (`shani/brain.py`), so there's no start-up wait per question. `/ask/stream` sends the reply word by word. Trusted channels get the whole laptop, plain Wi-Fi gets only safe tools. |
| Links | RADAR (matches, today's Zero-day queue, NEEDS YOU, C2 Ops stages, move a match to the Vault), Shiori (diary, money, tasks with priority and today's stack), Vettly (job-grounded questions with answers, practice questions, lessons). See [docs/LINKS.md](docs/LINKS.md). |
| Market | NSE/BSE quotes with SMA, RSI and returns; honest backtests (next-day fills, costs, buy-and-hold and drawdown beside them); price alerts on the phone while NSE is open; paper trading with a Shiori journal, where a buy needs a reason and a stop, may risk 1% of the account at most, and is reviewed beside Nifty every evening; optional read-only Zerodha Kite MCP. "Nifty ka haal", "sensex kitna hai", "TCS ka share price" and "paper ka hisaab" are answered at once, without the model. Never a real order. See [docs/TRADING.md](docs/TRADING.md). |
| Open anything | "volume 40%", "Chrome kholo", "WiFi settings", "gaana roko", "brightness 60", "lock karo", "screenshot lo", "youtube pe arijit singh ke gaane chalao", "kitne baje hain" and any installed app by name, spoken in Hindi or typed in Roman: done instantly from the laptop or Tailscale, no tokens spent (`shani/system.py`, `shani/hindi.py`). |
| Reminders | "10 minute baad yaad dilana chai dekhni hai", "kal subah 9 baje yaad dilana interview hai", "20 minute ka timer lagao", "subah 7 baje ka alarm": spoken on the laptop and sent to Telegram, and they survive a restart. An alarm rings until you say stop, 45 seconds at most (`shani/remind.py`). |
| Whole laptop | Claude in Chrome for the web with your sign-ins, and Windows-MCP for clicks, typing and reading the screen once you turn it on. |
| Chores | Scheduled jobs that run by themselves: laptop commands, disk/battery/temp/downloads/git checks, and your own questions for Shani. One catch-up after the laptop sleeps, quiet hours, auto-pause on repeated failure (`shani/chores.py`). |
| Morning brief | Ready at 08:00, with a line on the screen and the whole text on Telegram; "Hey Shani, brief sunao" reads it out. Today's Shiori tasks, new strong RADAR matches, overnight alerts, low disk or battery, unpushed repos, the NSE open, weather, three headlines and unread GitHub notifications. Built from data, so no tokens (`shani/brief.py`). "Mausam kaisa hai" and "aaj ki khabar" get the weather line or the headlines alone, in about a second. |
| Interview mail check | Every 15 minutes new recruiter, interview and offer mails are checked (SPF/DKIM/DMARC, sender domain vs a hiring system or a free mailbox, a company you applied to in RADAR, scam signs) and shown on the screen as "pakka", "shak hai" or "fake lagta hai", with a Telegram ping. Gmail is read over IMAP, read-only. See [docs/MAIL.md](docs/MAIL.md). |
| Personal vault | "yaad rakhna ..." keeps your own facts in a searchable vault on the laptop (FTS5; encrypted with SQLCipher when installed). |
| Your work | She has read your resume, your portfolio and your public GitHub, one fact at a time with its source, and reads them again every Sunday. Phone, mail and city are left out. "Mere profile me jodo ki ..." adds a line at once (`shani/about.py`). |
| Your money | "Aaj 500 kharch kiya khane pe", "Rahul se 5000 udhaar liya", "HDFC ki EMI bhar di", then "is mahine ka hisaab", "kitna karz baaki hai" or "karz kaise chukau, mahine ke 8000 de sakta hu", which puts the dearest debt first and the smallest debt first side by side, with months and interest. It is worked out on the laptop without the model and stays there. Type it or say it after "Hey Shani": the browser's microphone goes through Google (`shani/money.py`). |
| Your day | "Gym gaya", "do ghante coding ki", "Razorpay aur Zoho me apply kiya", "aaj seekha ki RAG kya hota hai", "Rahul se mila" or "diary me likho ..." is written down at once, without the model. "Aaj maine kya kiya", "is hafte kya seekha", "is mahine kitni baar gym gaya" and "Razorpay me kab apply kiya tha" read it back, with your commits of the day, and at 21:45 a line on the screen says that the day is ready to be heard. It lives on the laptop and goes to your own Shiori, on the right page, once you are signed in there (`shani/daylog.py`). |
| The rest of the laptop | "Chrome band karo", "ye window chhoti karo", "chrome saamne lao", "laptop ka haal", "laptop slow kyun hai", "startup apps batao", "neeche scroll karo", "agla tab", "type karo: ...", "dark mode chalu karo", "mera ip": done at once, too. A window is asked to close the way its X button does, so it may ask to save. She asks first, and waits for your yes or no, before she ends a program by force, clears the temp folder or the recycle bin, or shuts down, restarts or sleeps the laptop. "Chrome kholo" brings Chrome forward when it is open already ("naya chrome kholo" for a second window). None of this runs for a locked laptop, for plain Wi-Fi, or for talk in the room without her name (`shani/pc.py`). |
| Claude Code, as any account | "Account 5 se claude code kholo radar me aur bolo: login page ka bug theek karo" opens a window on the laptop, in that project's folder, and hands it your prompt. It runs your own launcher (`~/.claude-launcher/claude-pick.ps1`), so an account starts the way it does when you type `claude 5`. She picks no account: without a number she asks. The prompt goes to that window alone, not to her own Claude and into no log, and the guard lets no model start Claude Code or open an account's folder (`shani/coder.py`). |
| Screen, alerts, routines | "Meri screen pe kya hai" takes a picture of the screen for her Claude to read; what stands on a screen counts as outside text, so the guard gets stricter after it. "Koi alert aaya?" reads what waits in Windows' notification centre, straight from Windows' own file, changing nothing; such lines start with "Alert:", stay out of every log and are never given to a model. "Routine banao coding: vs code kholo, github kholo, volume 30" keeps several of her commands under one name, and "coding mode" runs them; a routine takes only what she does at once and without a question (`shani/alerts.py`, `shani/routines.py`). |
| Your library | Instagram, LinkedIn and your browser each give you a file with what you have saved. She reads that file and opens no site: reels and posts with your collections, saved posts and jobs, bookmarks with their folders, and a list of songs. Each thing goes on a shelf, which is Gym, Interview hacks, Job apply hacks, AI, Coding, Side hustle, Songs or the name of your own collection. "Library me kya hai", "interview hacks list do", "mere songs me se 3 random batao", "library me docker dhoondho" and "ye save karo" with a link are answered on the laptop without the model. "Instagram ki file kaise mangau" opens the page and says what to pick, and a file in Downloads is taken in when you say "library update karo". "Library kholo" or "open the library" shows all of it on one page, `/shelf`, with a block for each shelf, a search box and a menu on every thing to move it to another shelf. Instagram's file has no caption, so a reel is sorted by your collection and by the account's name (`shani/library.py`). |
| Paid work | Once an hour she reads fresh freelance and contract posts from five public sources, scores them against your own work and pings you when one is good, because the first few answers have the best chance. "Koi naya kaam mila?", then "kaam 2 kholo", "kaam 2 ka proposal likho", "kaam 2 bhej diya". "Clients kya maang rahe hain?" counts the tools they name and says which ones your resume doesn't show. She never bids and never writes to a client (`shani/leads.py`). |
| Clients nearby | Once a week she opens the home page of private businesses around you (names from OpenStreetMap) and keeps the ones with a problem a visitor would notice: the domain is gone, an error, a "not secure" warning, not made for phones, gambling links on a hacked page. "Aas paas ke client dhoondho", then "kaam 1 ka proposal likho" or "kaam 1 ka demo banao" for a sample page to show them (`shani/nearby.py`). |
| Your sites | Every 15 minutes she opens the home page of each site named in your public GitHub repos. When one fails two looks in a row she shows a line on the screen and sends it to Telegram, with the reason, such as "error 402 Payment Required" or a name that is gone from DNS, and another line when it is back. Once a day she tells you about a certificate with under 14 days left, and about a paid domain 30 days, a week and a day before it ends. At night all of this waits for the morning brief. "Meri sites ka haal" looks at once, "example.com pe nazar rakho" adds a site and "example ki nigrani band karo" takes one out (`shani/sites.py`). |
| LinkedIn connections | "Founders ko mail likho": she takes LinkedIn's own export of your connections, finds the founders, tech leads and hiring people (Hunter's free plan), reads what they and their company are doing now, and puts a short mail for each into your Gmail Drafts, or a message to copy when there is no address. Each mail starts from a sentence on a public page and from your own work. A program and a second Claude check every draft and send the weak ones back. Five to begin with, then three each weekday once you say they are good. She never opens LinkedIn itself and never sends (`shani/outreach.py`). See [docs/OUTREACH.md](docs/OUTREACH.md). |
| Interview practice | "Interview practice", "RAG pe 3 sawaal pucho" or "mock interview lo": an interviewer's voice asks, you answer out loud in English, up to four minutes, and about five seconds later you hear which points were missing, what was wrong and one line to say next time. Each question comes back days later, sooner when it went badly. Your answers are kept nowhere, only the marks (`shani/practice.py`). See [docs/PRACTICE.md](docs/PRACTICE.md). |
| Claude usage | Each account (several Pro, one company) in its own config folder: 5-hour and weekly limit used, reset times and tokens per day, from Claude Code's status line and local transcripts. A ping when one personal account is nearly full, naming one with room; it never switches accounts. See [docs/USAGE.md](docs/USAGE.md). |
| "Hey Shani" | Hands-free on the laptop from login on, nothing to start: her own wake word, Hinglish speech to text on the graphics card, a spoken answer about two seconds after you stop, and "Hey Shani" cuts her off mid-sentence. All of the listening happens on the laptop (`shani/voice.py`). See [docs/VOICE.md](docs/VOICE.md). |
| Offline fallback | When Claude can't answer (limit hit, no internet), a small model on the laptop answers through Ollama; "offline: ..." asks it on purpose (`shani/local.py`). |
| Savings | How many Claude calls Shani saved (instant commands, data-built briefs, offline answers), with tokens and an API-price estimate (`shani/savings.py`, `/savings`). |
| Agent templates | One line starts a ready-made job: `agent research: ...`, `agent job_hunt`, `agent mail_triage`, `agent market_scan`, `agent daily_review`, `agent laptop_care`. Or in your own words: "ye idea check karo: ...", "LinkedIn ke liye post likho", "is kaam ke liye proposal likho", "mujhe kya seekhna chahiye". Whatever goes out in your name stays a draft. Add your own as TOML (`shani/agents/`). |
| Skills import | `python shani/skills.py add owner/repo/path` brings an outside Claude skill into Shani after an injection and risky-command scan; scripts only on request. |
| Calendar and Drive | Today's events from the calendar's private iCal address (daily and weekly repeats understood) in the brief and on request, and search over the Google Drive folder that Drive for desktop syncs. Read-only, no OAuth app (`shani/sources.py`). |
| Sandbox | Unknown scripts and code from the web run in a throwaway Docker box: no network, read-only system, 1 GB RAM, deleted afterwards (`shani/sandbox.py`). |
| Night suggestions | Each night Shani writes up to five suggestions for tomorrow (late tasks, Radar jobs waiting, unpushed repos, low disk); the brief reads them out and "sujhaav 2 karo" does one, through the guard (`shani/proposals.py`). |
| Phone screen | A live screenshot of the laptop (over Tailscale) and a kill switch. |
| Audit log | Every request and reply, with keys and tokens hidden. |

## What's coming

The full plan, with the tools and cost for each step, is in [docs/SHANI_PLAN.md](docs/SHANI_PLAN.md).

| Phase | |
|---|---|
| 0 | Foundation: lint, tests, secret scan, secrets in Windows Credential Manager ✅ |
| 1 | Safety core: a guard on every tool call, phone approvals with a PIN, a tamper-evident audit log ✅ |
| 2 | One live Claude Code session instead of a new process per question ✅ |
| 3 | The whole laptop: apps, Chrome, terminal, screen (Windows-MCP, Claude in Chrome) ✅ |
| 4 | Phone control: Telegram channel, Claude Remote Control, the Shani app, one token per phone ✅ |
| 5 | Background chores and a morning brief ✅ |
| 6 | Deeper RADAR, Shiori and Vettly links ✅ |
| 7 | Interview mail checks and a private, encrypted personal data vault ✅ |
| 8 | Claude usage per account ✅ (HUD panel comes with the new look) |
| 9 | Wake word and voice on the laptop ✅ (her own "Hey Shani" model since 23 Dec 2026) |
| 10 | Trading: analysis, signals, alerts and paper trades. Never real orders ✅ |
| Extras | openjarvis's seven: offline fallback, savings, spoken brief, agent templates, skills import, Calendar and Drive, sandbox ✅ |

## How it fits together

```mermaid
flowchart LR
  subgraph Phone
    APP[Shani app] --- TG[Telegram] --- RC[Claude app]
  end
  subgraph Laptop["Windows laptop (normal user, not admin)"]
    SRV[server.py · FastAPI :8010] --> CC[Claude Code session]
    CC --> GUARD{{guard hook}}
    GUARD -->|green| TOOLS[links · windows · chrome · vault]
    GUARD -->|yellow / red| ASK[approval on phone · PIN]
    SRV --> LOG[(audit log)]
  end
  Phone -- Tailscale, never the open internet --> SRV
```

The guard hook is live. Telegram and Remote Control arrive in phase 4.

## Run it

```powershell
pip install -r shani/requirements.txt keyring
python shani/start.py --setup
```

The second line makes a token, puts a "Shani" icon on the desktop and in the Start menu, and opens her window, already signed
in. From then on she starts at every login, and again when she has crashed. `python shani/start.py --remove` undoes it.

Click the icon or say "Hey Shani". Ctrl+Alt+S makes her listen without her name. While she talks, "stop", "ruko", "chup" or "bas" makes her quiet within half a second, and so do Ctrl+Alt+X and the Stop button beside the sign. A small sign at the bottom of the screen shows
what she heard and what she answers, also when the laptop is muted, and then it says that the speaker is off. It never takes the
keyboard, and screen sharing leaves it out. She says nothing out loud until you call her, except the reminders and alarms you have set.
If her name is not in the words she wrote down, she does only what she can do herself (apps, volume, reminders) and asks Claude
nothing, so talk in the room doesn't become a question.

"Apni screen kholo" opens her window, and "restart ho jao" starts her again with new code. Another browser asks for the token
once: `python shani/config.py token` copies it without showing it.

She thinks with one Claude account: `~/.claude-acc1`, until you say "account 8 use karo". The company's accounts are refused,
because what you tell her is personal. Without such folders she uses the account that `claude` itself uses. When the account has
hit its limit she says when it comes back and which other account you can name. She doesn't switch by herself.

Her Claude starts with her own prompt, her tools and the guard. Your own Claude Code setup stays out of it: your skills, your
plugins with their hooks, your CLAUDE.md rules for coding agents and Claude Code's memory folder. It runs on Haiku, and she starts
to answer a plain question about three seconds after you stop talking. `setx SHANI_MODEL sonnet` picks another model. A value
set with `setx` counts from her next start: say or type "restart ho jao".

**Check the setup:** `python shani/doctor.py` lists every secret, tool and service Shani needs, says OK or MISSING for
each, and gives the next command for a missing one. It only checks that a secret is there and never prints it. The
same list is at `GET /doctor` from this laptop or Tailscale. Ask her "setup me kya baaki hai" or "agla step" and she names
the one next step that only you can do, such as the Shiori sign-in or the Gmail key, with what to say for it. "Tum kya kya kar sakti ho" lists the sentences
that work without any setup.

**Optional: full screen control with Windows-MCP** (free, MIT). It needs `uv`; install it yourself, then turn it on:

```powershell
winget install astral-sh.uv
setx SHANI_WINDOWS_MCP 1      # then tell her: restart ho jao
```

Claude in Chrome is on by default for laptop/Tailscale requests (`setx SHANI_CHROME 0` turns it off). It needs the
Claude extension in Chrome and Claude Code signed in with `/login`.

Shani loads only her own MCP servers and Chrome, so the first answer comes in about 4 seconds. `setx SHANI_ALL_MCP 1` also loads
the ones from your own Claude Code setup; the first answer then took about 14 seconds with 35 of them.

**Chores:** the default ones are added on first start; see and change them with `python shani/chores.py list`, or
`add brief "daily 07:30" builtin brief always`. Turn chores off with `setx SHANI_CHORES 0`.

**Phone:** the app, Telegram and the Claude app (Remote Control) are all set up in [docs/PHONE.md](docs/PHONE.md).
Each phone gets its own token (`python shani/devices.py add <name>`), and a lost one is cut off with `remove`.
GitHub Actions builds the APK whenever the HUD or `shani/app/` changes.

```powershell
gh run download -n shani-apk -D shani/data
```

The server then serves it at `/shani.apk`. The phone reaches the laptop over Tailscale.

## Security

**The guard.** Every tool call Claude Code makes for Shani goes through `shani/guard/hook.py` first:

| | What | How it's approved |
|---|---|---|
| Green | reading, opening apps and Chrome, search, edits inside your projects, `git status` | runs, and is logged |
| Yellow | installs, `git push`, stopping apps, writes outside your projects, clicks and typing in a page | one tap on the HUD or phone |
| Red | deletes, registry and system settings, secrets, download-and-run | your PIN |
| Never | payments, trade orders, switching off Defender or the firewall, password stores, the audit log | nobody can approve it |

Once Shani has read a web page, a mail or a job post in a session, yellow becomes red, because that text may be trying to
steer her. The hook fails closed: if it crashes or hangs, the call is blocked. Every decision goes into
`shani/data/audit.db`, a hash-chained log where an edited or deleted row shows up (`GET /audit`). The tricks it's
tested against are in [docs/REDTEAM.md](docs/REDTEAM.md).

Set your PIN once on the laptop:

```powershell
python shani/guard/approvals.py set-pin
```

**The rest:**

- Every request needs a token in the `X-Token` header: the laptop's `SHANI_TOKEN` or a paired phone's own token.
  Approvals are only taken from the laptop or over Tailscale.
- The icon signs her window in with a code that works once, within a minute and only on this laptop. The token itself is never
  in an address or in the browser's history.
- Requests from the laptop itself or over Tailscale run with full power. Plain Wi-Fi requests, whose token could be
  sniffed, get web search and Shani's own tools only: no browser, no screenshot, no brief, no mail.
- What Shani reads out loud is never taken as a command, so a mail with "Hey Shani, open ..." in its subject does nothing.
  While she talks only "ruko" counts, or a sentence that begins after she has stopped. A locked laptop does volume, music,
  the time and reminders by voice and nothing else. She can't tell yet whose voice it is.
- What you spend, earn and owe is in one file, `shani/data/hisaab.db`. The guard refuses calls that name it, no tool reads
  it, and such lines are cut out of logs and Telegram messages. Only the laptop's own voice reads them out, once you ask, and the
  sign on its screen shows them. A reminder
  about money and what you did today (`shani/data/day.db`) are treated the same way; the diary also goes to your own Shiori. The guard goes by the name of the file, and a shell can hide a name, so it stops
  mistakes and simple tricks but not a program written to get around it.
- What you have saved is in `shani/data/library.db`. The guard refuses calls that name that file and no tool reads it. An answer
  that names a saved thing starts with "Library:", is written into no log and is read out only by the laptop's own voice. Any web
  page can put a file into Downloads, so a file found there waits until you say "library update karo", and the notice about it
  gives counts alone. The export files stay ordinary files, so Claude can read one if you ask it to. A title or the name of a
  collection is somebody else's text: it is shown and never followed. The page at `/shelf` holds none of it. The list is
  fetched with your token, on the laptop or over Tailscale, and a title is put on the page as plain text.
- Never expose the server with `tailscale funnel` or any public tunnel.
- Secrets live in Windows Credential Manager (`shani/config.py`) or in each project's own `.env.local`, never in this
  repo. CI and pre-commit run a gitleaks scan.
- Payments, real trade orders and anything that signs or certifies in your name are off limits by design.
- The audit log is in `shani/data/audit.log` (gitignored) and hides keys, tokens and card numbers.

## Layout

```
BEN10/
├── shani/
│   ├── start.py         the icon, her signed-in window, the start at login; starts the server again when it ends
│   ├── bubble.py        the sign on the screen: what she heard, what she answers, news without a sound
│   ├── server.py        FastAPI: HUD, /ask, /ask/stream, /stop, /approvals, /audit, /chores, /brief, /mail, /usage, /savings, /agents, /traces, /doctor, /stats, /screen, /shelf
│   ├── brain.py         the live Claude Code session (stream-json), resumed after restarts
│   ├── system.py        fast laptop commands: apps, sites, searches, settings, volume, brightness, media, lock
│   ├── pc.py            the rest of the laptop: close and move windows, how it is doing, clean up, power, keys, typing
│   ├── coder.py         his Claude Code as the account he names, in a project, with his prompt
│   ├── alerts.py        what waits in Windows' notification centre, read from its own file
│   ├── routines.py      several of her commands under one name: "coding mode"
│   ├── hindi.py         spoken Hindi script to the Roman words the fast commands use
│   ├── remind.py        reminders, timers and alarms by voice
│   ├── runtime.py       guard settings, MCP configs and Shani's prompt, shared by every way in
│   ├── devices.py       one token per phone, revocable
│   ├── notify.py        Telegram ping when the guard is waiting on you, and the brief
│   ├── chores.py        background chores: scheduler, checks, CLI and MCP server
│   ├── brief.py         the morning brief
│   ├── mailcheck.py     interview mail check: real, doubtful or fake, from Gmail IMAP (read-only)
│   ├── speak.py         says things out loud: a natural Hindi voice (edge-tts), or Windows' own
│   ├── vault.py         personal facts, searchable, optionally encrypted (MCP server "vault")
│   ├── about.py         resume, portfolio and GitHub read into the vault
│   ├── life.py          sentences about your own life, handled on the laptop without the model
│   ├── money.py         what you spend, earn and owe; laptop only
│   ├── daylog.py        what you did today, on the laptop and in Shiori
│   ├── leads.py         freelance and contract posts, scored against your work
│   ├── library.py       what you have saved: reels, posts, jobs, bookmarks and songs, from the files the platforms give you
│   ├── nearby.py        businesses around you whose website is broken
│   ├── sites.py         your own sites: down, back up, a certificate or a domain that runs out
│   ├── outreach.py      mail drafts for the founders among your LinkedIn connections
│   ├── practice.py      interview questions out loud; practice.md has them and what a good answer contains
│   ├── keys.py          a small window that asks for a key, tries it and keeps it
│   ├── usage.py         Claude limits and tokens per account; also the status line command
│   ├── voice.py         "Hey Shani" on the laptop: wake word, speech to text, streamed spoken replies
│   ├── market.py        indicators, backtests, price alerts and plain price questions (analysis only)
│   ├── local.py         offline fallback through Ollama
│   ├── savings.py       Claude calls, tokens and money saved
│   ├── agents.py        agent templates; the templates themselves are in agents/*.toml
│   ├── skills.py        import outside Claude skills, scanned first
│   ├── sources.py       calendar (iCal) and Drive (synced folder), read-only
│   ├── sandbox.py       throwaway Docker box for risky commands (MCP server "sandbox")
│   ├── world.py         weather, headlines and GitHub notifications for the brief, and the weather or the headlines when you ask (no keys)
│   ├── proposals.py     night suggestions you approve in the morning
│   ├── doctor.py        setup check: what is set up on this laptop, what is missing, and the one next step
│   ├── netsafe.py       rate limit per client, and no fetching addresses inside the home network
│   ├── traces.py        each request: fast, brain or offline, time and cost (/traces)
│   ├── tasks/           claude-as.ps1 (Claude Code as one account)
│   ├── phone/           telegram.ps1 and remote-control.ps1
│   ├── links.py         MCP server: RADAR, Shiori, Vettly, market, paper trading
│   ├── config.py        settings and secret() (Credential Manager, then env)
│   ├── redact.py        hides keys and tokens before anything is logged
│   ├── guard/           the hook, rules, prompt-injection scan, approvals + PIN, hash-chained audit
│   ├── web/             the voice HUD, the page of your library and the looks gallery
│   ├── app/             Capacitor shell for the Android app
│   ├── tests/           offline tests (pytest)
│   └── data/            runtime files, never committed
├── docs/                SHANI_PLAN.md, TRACKER.md, PHONE.md, LINKS.md, MAIL.md, USAGE.md, VOICE.md, TRADING.md, EXTRAS.md, REDTEAM.md, ROADMAP.md
├── extension/           the first BEN10 idea, a Chrome extension stub
└── .github/workflows/   tests + secret scan, Android build
```

## Development

```powershell
pip install -r shani/requirements.txt -r requirements-dev.txt
pre-commit install
ruff check .
pytest
```

Working with Claude Code on this repo? It reads `CLAUDE.md` for the rules and `docs/TRACKER.md` for where things stand.

## Credits

Parts of Shani's safety layer are adapted from [OpenJarvis](https://github.com/open-jarvis/OpenJarvis) (Apache-2.0).
See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
