# Ben10

Shani is a voice assistant that runs on this laptop. You talk to her from the browser or from her Android app, and Claude Code does the work behind each request.

## Layout

```
ben10/
├── shani/
│   ├── server.py          FastAPI server on port 8010: the HUD, /ask, /stop, /stats, /screen, /shani.apk
│   ├── links.py           MCP server with Shani's tools for Radar, Shiori, Vettly and paper trading
│   ├── requirements.txt   Python packages for both
│   ├── web/               hud.html (the voice HUD) and templates.html (the looks gallery)
│   ├── app/               Capacitor shell that packages hud.html as the Android app
│   ├── tests/             checks that need no network
│   └── data/              runtime files, never committed: audit log, sign-ins, paper portfolio, built APK
├── docs/                  ROADMAP.md: the plan for Shani's next phases
├── extension/             the first BEN10 idea, a Chrome extension stub
└── .github/workflows/     CI that builds the APK and runs the Python checks
```

## Run it

```
pip install -r shani/requirements.txt
python shani/server.py
```

The server reads its token from the `SHANI_TOKEN` environment variable and refuses to start without it. Open http://localhost:8010 and enter the token once in the ⚙ panel. The looks gallery is at http://localhost:8010/templates.

A `Shani.vbs` shortcut in the Windows Startup folder starts the server hidden at login.

## Phone

GitHub Actions builds the APK whenever `shani/web/hud.html` or `shani/app/` changes. To pull the latest build onto the laptop:

```
gh run download -n shani-apk -D shani/data
```

The server then serves it at `/shani.apk`. The phone reaches the laptop over Tailscale.

## Security

Every request needs the token in the `X-Token` header. Requests from this laptop or over Tailscale run Claude Code in auto mode and can work across the laptop. Requests over plain Wi-Fi could have their token sniffed, so they only get web search and Shani's own tools. Never expose the server with `tailscale funnel`. API keys stay in each project's own `.env.local` and are never copied into this repo. Every `/ask` request and its reply are logged in `shani/data/audit.log`.

## Tests

```
python shani/tests/test_market.py
```
