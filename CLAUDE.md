# Working on BEN10 (Shani)

Read `docs/TRACKER.md` first: it says which phase is done, the commit for each, and what comes next.
The full plan is `docs/SHANI_PLAN.md`. Older research is in `docs/ROADMAP.md`.

## Rules for every change

- Commits go out as `Shailesh Upadhyay <shaileshrsupadhyay@gmail.com>`. Never add Claude (or any AI) as author or co-author.
- One clean commit per phase, pushed to `main`. Subject: one short, plain line. Body: 2-3 lines.
- Before each phase: research it (web, docs, Context7 for libraries) and list the skills/MCPs to use. The plan names them per phase.
- Check what's already installed (skills, plugins, MCP servers) before adding anything. Ask Shailesh before installing anything on his laptop.
- Run `ruff check .` and `pytest` before committing. A new risky tool or trick gets a rule in `shani/guard/rules.py` and a case in `shani/tests/test_redteam.py`. CI also runs a gitleaks secret scan.
- After each phase, add an entry to `docs/TRACKER.md`.
- Her dashboard is in English (his word of 23 Dec 2026): `shani/web/hud.html`, `shani/web/shelf.html` and any page added later show no Hindi or Hinglish of their own.
  What she answers and says aloud stays the way he talks to her. `test_voice.py::test_her_dashboard_is_in_english` checks the pages.

## Hard limits (from Shailesh, keep them in code too)

- No real trade orders from Shani or from any agent. Analysis, signals, alerts and paper trading only.
  A live order, if ever, lives in Shailesh's own script with his own confirmation in the broker's app.
- No payments, UPI, card or checkout steps.
- No automatic switching between Claude accounts. Track usage per account, let Shailesh pick.
- Company account data stays in its own store, never mixed with personal data.
- Job applications: captcha, consent, self-identification, work authorization and terms boxes are his to tick.
- His money (`shani/money.py`, `shani/data/hisaab.db`) is for him alone: never open that file, never add a tool, log, message or sync that carries it. His day (`shani/daylog.py`, `shani/data/day.db`) is the same, except that it goes to his own SHIORI. What he has saved (`shani/library.py`, `shani/data/library.db`) stays on the laptop the same way: no tool, log or message carries it.
- She says nothing out loud until he calls her ("Hey Shani", his rule of 23 Dec 2026). `chores.aloud()` is only for reminders and alarms he has set; everything else goes through `chores.show()`, a sign without a sound.
- Her Claude account is fixed (`shani/data/account`, he changes it by saying so) and never one of the company's (3 to 7).
- Secrets only in Windows Credential Manager (`shani/config.py: secret()`) or each project's own `.env.local`. Never in the repo.

## Layout

`shani/start.py` (the icon, her signed-in window, the start at login; starts the server again when it ends), `shani/bubble.py` (the sign on the screen), `shani/server.py` (FastAPI, port 8010), `shani/brain.py` (live Claude Code session; `server.py` starts it with her own prompt, tools and guard and nothing of his own Claude Code setup), `shani/system.py` (fast laptop commands, also an MCP server), `shani/pc.py` (the rest of the laptop by one line: close and move windows, how it is doing, clean up, power, keys and typing; for his own words only, no model gets it, and what ends by force, deletes or turns off waits for his yes), `shani/coder.py` (his Claude Code as the account he names, through his own launcher, with his prompt: she picks no account, the prompt is in no log and never reaches her own Claude, and no model may start Claude Code), `shani/alerts.py` (what waits in Windows' notification centre, read from Windows' own file and never changed; every line starts with "Alert:", so no log keeps it and no model gets it), `shani/routines.py` (several of her own fast commands under one name; nothing that asks a question first, and no typing), `shani/links.py` (MCP tools), `shani/config.py`, `shani/redact.py`,
`shani/guard/` (hook, rules, approvals, audit; every tool call passes it, see README > Security),
`shani/runtime.py` (shared configs), `shani/chores.py` (background chores, CLI + MCP), `shani/brief.py` (morning brief), `shani/mailcheck.py` (interview mail check), `shani/speak.py`, `shani/vault.py` (personal facts), `shani/about.py` (resume, portfolio and GitHub into the vault), `shani/life.py` (sentences about his own life, answered without the model), `shani/money.py` (what he spends, earns and owes; laptop only, every line starts with "Hisaab:" and `redact.py` cuts such lines), `shani/daylog.py` (what he did today; laptop and SHIORI, every line starts with "Diary:"), `shani/library.py` (what he has saved, on shelves: Instagram's and LinkedIn's export files, bookmarks, songs; laptop only, opens no site and no link, an answer that names a saved thing is one line that starts with "Library:", and a file in Downloads waits for "library update karo"), `shani/leads.py` (freelance and contract posts; only reads, never bids or writes to a client), `shani/nearby.py` (businesses nearby with a broken website, from OpenStreetMap), `shani/sites.py` (his own sites, from his GitHub repos: one that is down, back again, or has a certificate or a paid domain that runs out; only opens the home page and asks the domain's registry), `shani/outreach.py` (mail drafts for founders among his LinkedIn connections; never reads LinkedIn pages, never sends), `shani/keys.py` (windows for keys and app passwords), `shani/practice.py` (interview questions out loud, marked by Claude; what he says is kept nowhere) + `shani/practice.md` (the questions), `shani/usage.py` (Claude usage per account; never switches accounts), `shani/voice.py` ("Hey Shani": runs in its own `.venv`, started by the server through `Keeper`; `SHANI_LISTEN=0` when you start a second server for a test), `shani/market.py` (backtests, alerts, the rules of the paper account, plain price questions without the model; never orders), `shani/local.py` (Ollama fallback), `shani/savings.py`, `shani/agents.py` + `shani/agents/*.toml` (templates), `shani/skills.py` (skill import, CLI only), `shani/sources.py` (calendar, Drive), `shani/sandbox.py` (Docker box), `shani/world.py` (weather and headlines for the brief, and for a plain question without the model), `shani/proposals.py`, `shani/netsafe.py`, `shani/doctor.py` (setup check), `shani/traces.py`, `shani/devices.py`, `shani/notify.py`, `shani/phone/` (Telegram, Remote Control; see docs/PHONE.md),
`shani/web/` (HUD; `shelf.html` is the page of his library, served at `/shelf`), `shani/app/` (Android shell), `shani/tests/`, `shani/data/` (runtime, gitignored).

## Don't touch

- Shailesh's own designs and templates: `shani/web/templates.html`, the looks in it and the HUD's look. Never delete or restyle them unless he asks.
  His HUD look is REACTOR. The two he asked for on 29 Dec 2026, ORB and SENTINEL, live in the same `hud.html` under `body[data-look=...]`: no rule
  for them may change REACTOR (`test_server.py::test_her_page_has_three_looks_and_his_own_stays_as_it_was`).
