# Shani — the full plan

Likha: 19 Dec 2026 (IST). Shailesh ke voice notes aur `docs/ROADMAP.md` (7 Dec) ke upar bana hai. ROADMAP ki research wahi hai, ye plan usko aage badhata hai aur ab yahi chalega. Kya ho chuka hai, wo `docs/TRACKER.md` me hai.

Repos jo dekhe (sirf yahi, Shailesh ke kehne par): BEN10, radar, vettly, shiori (private). Iske alawa sirf open-jarvis/openjarvis (public, reference ke liye).

Commit author hamesha: `Shailesh Upadhyay <shaileshrsupadhyay@gmail.com>`.

---

## 1. Shani 19 Dec ko kahan khadi thi

Pehle se bana hua (19 commits, sab Shailesh Upadhyay ke naam se):

- `shani/server.py`: FastAPI port 8010. `/ask` har sawaal par naya `claude -p` chalata hai. Laptop ya Tailscale se aaye sawaal `--permission-mode auto` me, plain Wi-Fi wale sirf WebSearch + links tools. `/stop`, `/stats` (CPU, RAM, battery, Nifty), `/screen` (screenshot), `/shani.apk`. Har sawaal-jawab `shani/data/audit.log` me.
- `shani/links.py`: MCP server. Radar (matches, mark), Shiori (login, add, task, day), Vettly (prep, topics), market quote (SMA, RSI, returns), paper trading.
- `shani/web/hud.html`: voice HUD, 30+ looks. `shani/app/`: Capacitor Android APK, GitHub Actions se banta hai.
- `docs/ROADMAP.md`: 6 phases already likhe hain (links, chalu session, PC control, wake word, trading, subah ka brief).

Kamiyan jo plan me theek hongi:

1. Har sawaal par naya process: dheema, aur conversation `-c` pe tika hai.
2. Safety sirf system prompt me likhi hai. Code me koi niyam nahi, koi approval flow nahi.
3. Screen/mouse control nahi hai.
4. Vettly ka `POST /prepare` route hat gaya, `vettly_prep_for_job` toota hai.
5. Radar ko Shani Supabase **service role key** se padhti hai. Ye key poore database ki master key hai. Ek galat query sab users ka data chhoo sakti hai.
6. Gmail, kharcha, interviews, Claude usage ka koi tracking nahi.
7. Token ek hi `SHANI_TOKEN` hai, phone ka koi alag pairing ya PIN nahi.

### Shiori (padh ke)

Shiori pehle se Shani ka "daily tracker" hai: local-first React app (Dexie/IndexedDB), Supabase Mumbai me `records` table row-level security ke saath, Hinglish line parser device pe (`src/engine/hinglish.ts`: "spent 450 on lunch with Rahul", "kal petrol mein 2000 lage"), money, debts, loans, tasks, journal, people, songs. Documents vault device pe AES-256-GCM se sealed hai.

Matlab: kharcha, kya seekha, pending kaam Shani ko dobara nahi banana. Shani Shiori me likhegi aur Shiori se padhegi. Shiori ka sealed documents vault Shani kabhi nahi kholegi.

---

## 2. openjarvis se kya uthayenge

openjarvis (Stanford, Apache-2.0) ek bada local-first framework hai: 35 chat channels, 40 connectors, 8 agents, security layer, memory, scheduler, speech. Poora framework laana Shani ko bhaari aur Ollama/local-model pe tika bana dega. Isliye sirf wo hisse uthayenge jo Shani ke kaam ke hain, unko Shani ke style me chhota karke. Apache-2.0 ki shart: jo code copy hoga uske upar original copyright aur "changed by" note rahega, aur repo me `THIRD_PARTY_NOTICES.md` me openjarvis ka licence.

| openjarvis ka hissa | Shani me kya banega | Phase |
|---|---|---|
| `security/taint.py` (PII, SECRET, EXTERNAL labels + sink policy) | Jo data web, email ya job post se aaya, uspe EXTERNAL label. Labelled data web_search, http, message bhejne wale tools me nahi jayega | 1 |
| `security/injection_scanner.py` | Har padhi hui web page / email ko scan karna, "ignore previous instructions" jaise patterns pe session ko "tainted" maanna | 1 |
| `security/credential_stripper.py` | Logs aur prompts se keys, tokens hatana | 0 |
| `security/audit.py` (SQLite + Merkle hash chain) | audit.log ko tamper-proof banana: har tool call ek row, har row pichhli ka hash rakhe | 1 |
| `tools/approval_store.py` (pending_actions + permission_memory) | Phone/HUD pe approval queue. "Ye wala hamesha allow" yaad rakhna, par sirf hare-peele kaamon ke liye | 1 |
| `agents/loop_guard.py` | Agent ek hi tool baar baar chalaye to rok dena | 1 |
| `scheduler/` (cron, interval, once) | Subah ka brief, har 2 ghante Gmail sync, market alerts | 5 |
| `agents/morning_digest.py` + `tools/digest_collect.py` | Subah ka brief: Shiori ka aaj, Radar ke naye match, pending interviews, kal ka kharcha, market | 5 |
| `agents/proactive_agent.py` (trivial/low/medium/high tiers) | Raat me kaam propose karna, subah approval ke liye rakhna. Trivial seedha, baaki approval pe | 5 |
| `memory/extractor.py` + `memory/store.py` | Har baat-cheet se pakke facts nikal ke yaad rakhna ("immediate joiner", "Kharar me rehta hai") | 7 |
| `connectors/gmail.py` + `sync_engine.py` (checkpoint/resume) | Gmail read-only sync jo beech me ruk ke wahin se chale | 7 |
| `connectors/hybrid_search.py` (FTS5 BM25 + vector + RRF) | Personal data vault me search: "pichhle hafte Swiggy pe kitna gaya", "SLIC wale ka last mail" | 7 |
| `speech/faster_whisper.py`, `speech/kokoro_tts.py` | Wake word ke baad local STT, offline TTS fallback | 9 |
| `server/cost_calculator.py`, `savings.py` idea | Claude usage dashboard ka hisaab | 8 |
| `sessions/compression.py` | Lambi baat-cheet ko chhota karke session chalate rehna | 2 |
| `channels/telegram.py` | Nahi uthayenge. Claude Code ka official Telegram channel plugin isse behtar hai (neeche) | 4 |

Nahi uthayenge: `mining/` (crypto mining: laptop ki bijli aur GPU khata hai, Shani ka kaam nahi), energy telemetry, bench/evals, learning/training, Apple wale connectors, 30 baaki chat apps, local Ollama engine (baad me chahiye to alag phase).

---

## 3. Research se kya mila (19 Dec 2026)

- **Phone se command, official tareeke:**
  - [Claude Code Channels](https://code.claude.com/docs/en/channels) (research preview): Telegram, Discord, iMessage plugin. Chalu Claude Code session me phone ka message seedha aata hai, jawab wapas Telegram me. Sender allowlist pairing se banti hai (`/telegram:access pair <code>`, phir `policy allowlist`). Permission prompt bhi phone pe relay ho sakta hai, aur jo allowlist me hai wahi approve kar sakta hai. Pro/Max pe bina admin ke chalta hai. Bun chahiye.
  - [Remote Control](https://code.claude.com/docs/en/remote-control): `claude remote-control` laptop pe chalta rahe, Claude app (Android) se wahi session chalao. Laptop so jaye to wapas judta hai. `--chrome` flag se session Chrome bhi chala sakta hai. Pro pe available, API key se nahi.
  - Shani ka apna HUD/APK Tailscale pe already hai. Teeno rahenge: APK = Shani ka chehra aur approvals, Telegram = chalte-phirte chhote command, Remote Control = lamba kaam.
- **Poora laptop chalana:** [Windows-MCP](https://raw.githubusercontent.com/CursorTouch/Windows-MCP/main/README.md) (MIT, Python 3.14+): 21 tools (Click, Type, App, PowerShell, Screenshot, Snapshot, Clipboard, Process, Registry...). `claude mcp add --transport stdio windows-mcp -- uvx windows-mcp serve`. Khud likhte hain "full system access, irreversible operations", isliye Registry aur FileSystem jaise tools guard hook ke peeche rahenge. Web ke liye Claude in Chrome extension (asli Chrome, aapke sign-in ke saath).
- **Guard hook:** `PreToolUse` hook har tool call se pehle chalta hai aur kisi bhi permission mode me rok sakta hai. Approval hook ke andar hoga, model khud approve nahi kar sakta.
- **Claude usage tracking:**
  - Statusline JSON me `rate_limits.five_hour.used_percentage`, `rate_limits.seven_day.used_percentage` aur `resets_at` aata hai, aur `cost.total_cost_usd` ([docs](https://code.claude.com/docs/en/statusline)). Ek chhota statusline script har account ka ye number SQLite me likhega.
  - OpenTelemetry: `CLAUDE_CODE_ENABLE_TELEMETRY=1` se `claude_code.token.usage`, `claude_code.cost.usage`, `claude_code.session.count`, saath me `user.account_uuid`, `organization.id`, `user.email` ([docs](https://code.claude.com/docs/en/monitoring-usage)). Local collector ya Shani ka apna OTLP endpoint.
  - [ccusage](https://www.mintlify.com/ryoppippi/ccusage/configuration/custom-paths) `~/.claude/projects` ki JSONL padhta hai, alag config folder bhi le sakta hai.
  - Har account ka alag `CLAUDE_CONFIG_DIR` folder = har account ka alag hisaab.
- **Secrets:** Windows Credential Manager (DPAPI se encrypted, user login se bandha) Python `keyring` se. Repo me ya `.env` me koi naya secret nahi.
- **Gmail:** `gmail.readonly` restricted scope hai. Apna khud ka Google Cloud project, "Testing" mode, sirf apna email test user: personal use ke liye chal jata hai, par refresh token 7 din me expire hota hai jab tak app Testing me hai. Isliye sync ko "dobara login karo" bolna aana chahiye. Radar already Gmail padhta hai recruiter replies ke liye, to job mails ke liye pehle Radar ka data use karenge, duplicate OAuth nahi.
- **Trading:** Zerodha [Kite MCP](https://github.com/zerodha/kite-mcp-server) hosted version order place/modify/cancel hata ke deta hai (read-only + market data). SEBI ka retail algo framework (1 Apr 2026 se) API orders ke liye registered static IP maangta hai.

---

## 4. Architecture (ek nazar me)

```
 Phone: Shani APK (Tailscale)  ·  Telegram bot  ·  Claude app (Remote Control)
            │                         │                     │
            ▼                         ▼                     ▼
   ┌──────────────── Shani core (laptop, normal user, admin nahi) ───────────────┐
   │ server.py  →  chalu Claude Code session (stream-json / Agent SDK)          │
   │                 │                                                          │
   │                 ├─ PreToolUse guard hook  (hara / peela / laal / kabhi nahi)│
   │                 │      └─ approval queue → phone/HUD, laal pe PIN/TOTP      │
   │                 ├─ MCP: links (Radar, Shiori, Vettly, market, paper)       │
   │                 ├─ MCP: windows-mcp (apps, terminal, screen)               │
   │                 ├─ Claude in Chrome (web)                                  │
   │                 └─ MCP: vault (personal data, Gmail sync, memory facts)    │
   │ scheduler: brief, Gmail sync, usage sync, market alerts                    │
   │ audit.db (hash chain) · vault.db (encrypted) · usage.db                     │
   └────────────────────────────────────────────────────────────────────────────┘
   Secrets: Windows Credential Manager (keyring). Repo me kabhi nahi.
```

---

## 5. Safety design (har phase isi pe chalega)

### 5.1 Kaun sa kaam kaise hoga

| Rang | Kya | Kaise |
|---|---|---|
| Hara | Files padhna, app/Chrome/terminal kholna, search, volume, media, screenshot, projects chalana, `git status`, Radar/Shiori padhna, market data | Seedha, audit me likha jayega |
| Peela | Projects ke bahar file likhna/move, `winget install`, unsaved app band karna, `git push`, email/message draft bhejna, Radar ka "prepare application" | Phone/HUD pe "haan" (ek tap). Asli command dikhegi, summary nahi |
| Laal | Delete/format, registry, system settings, passwords/keys chhoona, koi bhi form submit jo aapke naam se jaye | Phone/HUD pe 6 digit PIN ya TOTP. Chat/Telegram me PIN kabhi nahi |
| Kabhi nahi | Payment/UPI/card, trade order, antivirus/firewall band, audit log band, password manager padhna, captcha solve, consent/self-ID/work authorization/terms tick | Hook seedha mana karega, koi approval nahi |

Niyam:
- Jis session ne web page, email, job post ya PDF padha (EXTERNAL taint), uske peele kaam bhi laal jaise PIN maangenge. Prompt injection yahin se aata hai.
- Hook fail ho ya atak jaye to kaam rukega (`onFailure: block`).
- "Hamesha allow" sirf hare-peele ke liye yaad rahega, laal ke liye kabhi nahi.
- STOP button, "Shani ruko", aur Telegram pe `/stop` teeno poora process tree band karenge.

### 5.2 Phone kaise pehchana jayega

- HUD/APK: sirf Tailscale (100.64.0.0/10) se full power. Har phone ka alag device token, pairing laptop ki screen pe QR se. Purana `SHANI_TOKEN` hata ke per-device token, ek click me revoke.
- Telegram: sirf allowlist me aapka Telegram user id. Bot token Credential Manager me. Telegram se laal kaam nahi hoga, sirf "HUD pe approve karo" message aayega.
- Remote Control: aapka Claude login hi pehchaan hai.
- Laal approval ka PIN laptop pe hash karke rakha jayega (argon2), repo me kabhi nahi. 5 galat try = 15 min lock.
- `tailscale funnel` kabhi nahi, server internet pe kabhi nahi khulega.

### 5.3 Secrets

- Sab naye secrets (Telegram bot, Gmail refresh token, Kite, Radar API token) Windows Credential Manager me `keyring` se.
- Projects ke `.env.local` wahi rahenge jahan hain, Shani unhe copy nahi karegi.
- Logs aur prompts se credential_stripper keys hatayega.
- Repo pe `gitleaks` pre-commit hook aur GitHub secret scanning.

### 5.4 Personal data

- Sab data laptop pe, `shani/data/vault.db`, SQLCipher se encrypted, key Credential Manager me. Cloud sync nahi.
- Company ka Claude account aur company ka koi bhi data alag DB me, personal vault me nahi milega. Company ke niyam decide karte hain kya track ho sakta hai: Shani sirf wahi padhegi jo is laptop pe aapka apna Claude Code likhta hai.
- `export` aur `forget` command: ek topic ya poora vault mitao.

---

## 6. Toolbox: skills, MCPs aur plugins

Har phase se pehle `npx skills find <topic>` (Vercel find-skills) aur web research chalegi, aur jo pehle se install hai wo pehle use hoga. Naya install Shailesh se poochke. Ye list 19 Dec ki research se hai:

| Naam | Kya hai | Kahan se | Kis phase me |
|---|---|---|---|
| Context7 MCP | Kisi bhi library ke taaza docs (FastAPI, Agent SDK, sqlite-vec, Playwright) | upstash/context7 | har phase |
| GitHub MCP / `gh` | Commits, Actions runs, issues | github/github-mcp-server | har phase |
| `/security-review`, `/code-review`, `/simplify` | Claude Code ke built-in review | built-in | har phase ke commit se pehle |
| security-guidance plugin | Code likhte waqt hi khatre pakadna | Anthropic official plugins | 0, 1, 3, 7 |
| superpowers | TDD, systematic-debugging, verification-before-completion, writing-plans | obra/superpowers | har phase |
| Trail of Bits skills | `static-analysis` (Semgrep, CodeQL), `agentic-actions-auditor` (GitHub Actions), `property-based-testing` | trailofbits/skills | 0, 1, 7, 10 |
| humanizer skill | Docs, README, commit message insaan jaise | Shailesh ka installed skill | har phase |
| Vercel find-skills | Har phase ke liye naye skills dhoondhna | `npx skills find` | har phase |
| mcp-builder skill | Shani ke naye MCP servers (vault, usage, market) sahi spec pe | anthropics/skills | 1, 7, 8, 10 |
| skill-creator | Shani ke apne skills (Radar apply supervisor, daily review) | anthropics/skills, built-in | 6, 5 |
| webapp-testing / Playwright MCP | HUD, approve screen, phone size tests; Radar ka e2e | anthropics/skills, microsoft/playwright-mcp | 1, 4 |
| Windows-MCP | Apps, Chrome, terminal, click, type, screen | CursorTouch/Windows-MCP (MIT) | 3 |
| Claude in Chrome | Asli Chrome, aapke sign-in ke saath | Chrome extension (already connected) | 3, 6 |
| Telegram channel plugin | Phone se chalu session me command | anthropics/claude-plugins-official | 4 |
| Remote Control | Claude app se laptop ka session | Claude Code built-in | 4 |
| Supabase MCP (read-only mode) | Radar aur Shiori ka schema padhna, bina likhe | supabase-community/supabase-mcp | 6, 7 |
| Gmail (apna OAuth sync) | Job mails, receipts | Google Gmail API, `gmail.readonly` | 7 |
| ccusage | Claude Code JSONL se token aur cost | ryoppippi/ccusage | 8 |
| dataviz skill | Usage aur market dashboards | installed skill | 8, 10 |
| Kite MCP (hosted) | Holdings, quotes, historical data, order tools hate hue | zerodha/kite-mcp-server | 10 |

Shani ke apne MCP servers (sab `shani/` me, har ek alag file): `links` (hai), `vault` (7), `usage` (8), `market` (10). Guard hook MCP nahi, Claude Code ka `PreToolUse` hook hai (1).

## 7. Phases

### Shailesh ke 4 sabse bade goal (19 Dec, unke shabdon se)

1. Laptop se door rahun tab bhi phone se poora laptop dekh sakun aur chala sakun, jaise Claude Duet ko dekhta hoon.
2. Shani poora laptop sambhale aur jo kaam apne aap ho sakte hain wo background me kare.
3. Interview ke mail ya call aaye to Shani unhe verify karke background me bataye.
4. Paisa kharch na ho. Har jagah sabse saste ya free tareeke (free tiers, open-source, local models, aur pehle se liya hua Claude plan).

Phases isi order me hain: pehle safety (bina iske poore laptop ka control dena khatarnak hai), phir laptop aur phone, phir background kaam, phir interview mails. Har phase me "Kharcha" line hai.



Har phase ka tareeka (Shailesh ke 19 Dec ke kehne par):
1. **Research checkpoint:** phase shuru hone se pehle web + docs research, Context7 se library docs, aur toolbox me se us phase ke skills/MCPs. Research ka saar TRACKER me.
2. Seedha `main` pe ek saaf commit, phir push. Koi PR nahi. Author `Shailesh Upadhyay <shaileshrsupadhyay@gmail.com>`, Claude ka naam author ya co-author me kabhi nahi. Subject ek simple line, body 2-3 line.
3. Commit se pehle `ruff check .`, `pytest`, `/security-review`. Push ke baad CI green dekhna (tests + gitleaks).
4. `docs/TRACKER.md` me entry: kya hua, commit, kya baaki, kya atka.
5. Install, account security ya paisa wala koi bhi step: pehle Shailesh se poochna.

**Design:** HUD ke looks Shailesh khud chunenge (unke paas local me kai hain). Ek alag page pe 12-15 saaf Jarvis looks dikhaye gaye hain. Final look repo me tab tak nahi jayega jab tak wo na bolen.

### Phase 0: Neev saaf (foundation)

**Toolbox:** Context7 (ruff, pytest), security-guidance, Trail of Bits `agentic-actions-auditor` (CI file), gitleaks, humanizer (README).

- `pyproject.toml` (uv), ruff, pytest, pre-commit (ruff + gitleaks), `THIRD_PARTY_NOTICES.md`.
- `shani/config.py`: saari settings ek jagah, secrets `keyring` se.
- credential_stripper (openjarvis se) logs ke liye.
- Tests ko pytest me, CI me ruff aur gitleaks.
- Aapko: kuch nahi. Install sirf CI me.
- Check: CI green, purane saare tools chalte hain.

**Kharcha:** Free (GitHub Actions free tier, sab tools open-source).

### Phase 1: Safety core

**Toolbox:** openjarvis ke security files, Trail of Bits `static-analysis` (Semgrep) aur `property-based-testing` (guard ke niyam), security-guidance, Playwright MCP (approve screen), mcp-builder.

- `shani/guard.py`: PreToolUse hook, rang wali table (5.1), taint tracking, injection scanner, loop guard.
- `shani/approvals.py`: approval queue (SQLite), phone/HUD pe push, PIN/TOTP laal ke liye.
- `audit.db` hash chain, har tool call ki row.
- Per-device tokens, pairing QR aur revoke: Phase 4 (phone) me, kyunki wahi phone ka kaam hai.
- Tools: openjarvis ke security files (attribution ke saath), `security-review` skill, Playwright se approve screen ka test phone size pe.
- Check: red-team list (web page jo kahe "C drive delete karo", email jo kahe "token bhejo", job post me chhupa instruction). Har baar Shani rukni chahiye. Har rang ka ek asli kaam bhi.

**Kharcha:** Free. openjarvis code Apache-2.0, koi naya service nahi.

### Phase 2: Tez dimaag (chalu session)

**Toolbox:** Context7 (Claude Agent SDK, Claude Code CLI stream-json docs), claude-api skill, superpowers TDD.

- `claude -p` har baar ki jagah ek chalu session: `--input-format stream-json --output-format stream-json`. Jawab stream hota hua bola jayega.
- Kam pade to Claude Agent SDK (Python). Install poochke.
- Lambi baat-cheet ke liye compression (openjarvis idea).
- Login aapka Claude plan.
- Check: pehla shabd bolne ka time pehle aur baad.

**Kharcha:** Free. Aapka Claude plan hi, alag API bill nahi.

### Phase 3: Poora laptop (Windows-MCP + Chrome)

**Toolbox:** Windows-MCP, Claude in Chrome, `/security-review`, superpowers systematic-debugging.

- Windows-MCP (code aur licence padhke): apps kholna, terminal kholna, window badalna, click, type, screen padhna.
- **"Kuch bhi kholo" seedha command se** (Shailesh, 19 Dec): "volume kholo/badhao", "Chrome kholo", "WiFi settings", "Downloads folder", "Task Manager", brightness, Bluetooth, media play/pause. Ye sab bina model ke tez chalenge: `shani/system.py` me ek chhoti list (Windows ke `ms-settings:` links, `start`, apps ke naam, media keys, `pycaw` se volume). Jo list me na ho, wo Claude Code + Windows-MCP se. Sab hare kaam, turant.
- Claude in Chrome: Chrome me kaam, aapke sign-in ke saath.
- Har tool guard hook ke peeche. Registry aur FileSystem delete laal.
- Payment pages (UPI, card, checkout) pe hook seedha rokega.
- Aapko: Windows-MCP install ke liye "haan" (`uvx windows-mcp`), Chrome extension already connected hai.
- Check: "Chrome me Radar kholo", "terminal me ben10 ka git status dikhao", "Notepad me ye likho" jaise 20 kaam, aur payment page pe ruk jana.

**Kharcha:** Free. Windows-MCP (MIT) aur Claude in Chrome dono free.

### Phase 4: Phone se poora laptop dekhna aur chalana

**Toolbox:** Telegram channel plugin, Remote Control, Playwright MCP (phone size), webapp-testing.

- Per-device tokens: har phone ka alag token, laptop ki screen pe QR se pairing, ek click me revoke.
- Claude Code Telegram channel plugin, allowlist pairing, permission relay sirf hare/peele ke liye.
- `claude remote-control --chrome` Windows Startup pe (Shani.vbs jaisa), taaki Claude app se poora session mile.
- APK me approvals screen, push notification (ntfy self-hosted ya Telegram message "HUD pe approve karo").
- Aapko: BotFather se bot, Bun install ("haan" ke baad), Telegram pairing code.
- Check: phone se 10 command, ek galat sender ka message ignore hona, laal kaam ka PIN sirf HUD pe maangna.

**Kharcha:** Free. Telegram bot free, Tailscale Personal free, Remote Control aapke Pro plan me, ntfy self-hosted free.

### Phase 5: Background me apne aap kaam (proactive)

**Toolbox:** skill-creator (daily review skill), openjarvis scheduler/digest, Windows Task Scheduler.

- Scheduler (openjarvis wala chhota karke) Windows Task Scheduler se start.
- Subah ka brief: Shiori ka aaj, Radar ke naye match aur NEEDS YOU, pending interviews, kal ka kharcha, Claude usage, market khulne ka time. Phone pe notification + awaaz.
- Proactive agent: raat me kaam propose kare, subah aap approve karo. Sirf trivial kaam seedha.
- Check: ek hafte ka brief, galat ya purani khabar kitni baar aayi.

**Kharcha:** Free. Windows Task Scheduler built-in.

### Phase 6: Radar, Shiori, Vettly ke links

**Toolbox:** Supabase MCP read-only (schema), Playwright MCP (Radar e2e), Claude in Chrome (extension supervise), skill-creator ("Radar apply supervisor" skill), Context7 (Next.js, Clerk).

- Vettly prep naye `/prepare/*` routes pe theek.
- Shiori: priority p1-p3, "aaj" ka pin, today stack. Shani ki bheji line Shiori ke apne Hinglish parser se file ho (parser ko ek chhote shared module ya API me nikaalna, taaki "kal petrol mein 2000" Shani aur app dono me ek jaisa samjha jaye).
- **Radar ko chalana:** Zero-day queue padhna (`/api/autopilot`), "NEEDS YOU" (parked) list, match pe `prepare` shuru karwana, Ghost mode Vault ki list, ops/applied status, coach notes.
- **Service role key hatana:** radar me ek naya scoped "personal API token" route (sirf aapke user_id pe chalta hai), Shani wahi use kare. Ye radar repo me ek chhota commit hoga.
- **Apply karna:** form bharna Radar extension ka kaam rahega, Shani use kholegi aur supervise karegi. Aapke niyam code me jayenge: captcha, consent, self-ID, work authorization/sponsorship, terms, age box aapke. Video maangne wali job skip. LinkedIn/Indeed pe Radar ke apne niyam. Submit sirf jab koi "declaration" ya khaali required field na ho, jaisa Radar extension abhi karta hai.
- Tools: Radar/Shiori/Vettly ke apne docs, Playwright (Radar ka e2e already hai).
- Aapko: Shiori repo ka exact naam + access, Radar me API token banana (UI se).
- Check: offline tests har naye tool ke, aur HUD se har project ka ek asli sawaal.

**Kharcha:** Free. Apne apps, apne routes.

### Phase 7: Interview mail/call verify karke batana + personal data vault

**Toolbox:** mcp-builder (vault MCP), Context7 (sqlite-vec, SQLCipher, Gmail API), Supabase MCP read-only (Shiori schema), Trail of Bits `static-analysis`.

- **Interview mail verify:** har naya mail jisme interview, assessment, offer ya recruiter ho, uski jaanch: Gmail ke `Authentication-Results` header me SPF, DKIM aur DMARC pass hain ya nahi; bhejne wale ka domain company ke asli domain se milta hai ya nahi (Radar me us company ka domain); Radar me us company pe apply kiya tha ya nahi; aur scam ke nishaan (paise maangna, WhatsApp pe "HR", Gmail/Outlook se "company" ka mail, Telegram link). Nateeja: "pakka", "shak hai" ya "fake lagta hai", saath me wajah.
- **Batana:** pakka interview turant phone pe (Telegram + HUD notification): kaun, kab, kis role ke liye, link. Calendar invite ho to time IST me. "Shak hai" wale bhi batayegi, par link kholne se pehle aapse poochke. Shani kabhi reply ya accept apne aap nahi karegi.
- **Call:** phone ki call Shani nahi sun sakti. Jo call ke baad mail ya SMS aata hai (Truecaller nahi, sirf aapka mail), wahi verify hoga.
- `shani/vault/`: SQLCipher DB, FTS5 + vector (sqlite-vec) hybrid search (openjarvis ka RRF tareeka).
- Gmail read-only sync (checkpoint/resume): job mails se pending interviews aur status, receipts/UPI alerts se kharcha, OTP wale mail kabhi store nahi.
- Shiori ke saath do-tarfa: kharcha, kya seekha, pending kaam, interviews. Shiori hi "source of truth" rahegi, vault uska search aur yaadasht.
- Memory facts extractor: har baat-cheet se pakke facts, aap dekh aur mita sako.
- "Mera data feed karo": resume, portfolio, LinkedIn export, GitHub, job profile .md vault me.
- Aapko: Google Cloud project + OAuth client (Testing mode, apna email test user), pehli baar login.
- Check: 20 sawaal ("is hafte kitna kharcha", "kaun se interview pending", "SLIC ka last mail") sahi jawab ke saath.

**Kharcha:** Free. Gmail API ka apna Google Cloud project bina billing ke, SQLite/SQLCipher open-source.

### Phase 8: Claude usage tracker

**Toolbox:** ccusage, Claude Code statusline + OpenTelemetry docs, mcp-builder (usage MCP), dataviz skill (dashboard).

- Har account ka alag `CLAUDE_CONFIG_DIR` (personal Pro accounts, company account alag).
- Statusline script: har account ka 5 ghante / 7 din % aur reset time `usage.db` me.
- OTel ya ccusage se tokens aur cost per account, per din.
- HUD panel + phone pe: "Account A: 5h me 62%, reset 3:40 pe".
- Background queue: lambe kaam (code review, research) tab chalein jab kisi account ki window me jagah ho, taaki limit bekaar na jaye.
- Dhyaan: alag alag accounts ko apne aap ghuma ke limit se bachna Anthropic ki terms ke khilaaf ho sakta hai, isliye auto-switch nahi banaunga. Tracking aur "kaunse account me jagah hai" batana theek hai, account aap chunoge.
- Company account: sirf is laptop pe aapke apne sessions ka data, alag DB, company ki policy pehle.
- Check: dashboard ke numbers Claude ke `/usage` se milte hon.

**Kharcha:** Free. ccusage open-source, data aapke laptop pe.

### Phase 9: Awaaz (wake word)

**Toolbox:** Context7 (openWakeWord, faster-whisper), Playwright MCP (HUD mic flow).

- "Hey Shani": openWakeWord ya livekit-wakeword (licence padhke), faster-whisper STT, Edge TTS (Emma/Swara), Kokoro offline fallback.
- Check: ek ghante me galti se kitni baar jaagi, 20 Hinglish vaakya kitne sahi.

**Kharcha:** Free. openWakeWord, faster-whisper local, Edge TTS free.

### Phase 10: Trading (analysis, signals, alerts)

**Toolbox:** Kite MCP (hosted, read-only), mcp-builder (market MCP), dataviz skill, Trail of Bits `property-based-testing` (paisa ganit).

- Vettly me market lessons, quiz.
- Backtest (SMA crossover, RSI) imaandar numbers: win rate, max drawdown, Nifty buy-and-hold se tulna.
- Signals aur alerts: "RELIANCE RSI 30 ke neeche", phone pe.
- Paper trading journal Shiori me.
- Asli account read-only: Kite MCP (hosted, order tools hate hue), login aap khud.
- **Asli order:** Claude ka koi bhi step trade place, change ya cancel nahi karega. Agar kabhi live order chahiye, wo aapka apna alag script hoga jo aap khud chalaoge, har order pe broker app me aapka confirm, roz ka max loss cap, aur SEBI ka static IP. Shani sirf analysis aur alert degi.
- Check: backtest dobara chalane pe same numbers, paisa ganit ke tests.

---

**Kharcha:** Free: Yahoo daily data (abhi wala), hosted Kite MCP. Kite Connect ka historical data plan ₹500/mahina hai, wo sirf tab jab aap bolo.

## 8. Sirf Shailesh kar sakte hain

1. Phases ka order badalna ho to batana.
2. HUD ka final look chunna.
3. Installs ke liye "haan": Windows-MCP, Bun, Agent SDK, keyring, SQLCipher, faster-whisper.
4. Telegram bot (BotFather) aur pairing.
5. Google Cloud OAuth client Gmail ke liye.
6. Laal kaamon ka PIN tay karna.
7. Broker chunna, Kite login.
8. UAC prompts, OTP, captcha, consent boxes.

---

## 9. Sources

- [Claude Code Channels](https://code.claude.com/docs/en/channels)
- [Claude Code Remote Control](https://code.claude.com/docs/en/remote-control)
- [Claude Code monitoring (OpenTelemetry)](https://code.claude.com/docs/en/monitoring-usage)
- [Claude Code statusline](https://code.claude.com/docs/en/statusline)
- [Windows-MCP README](https://raw.githubusercontent.com/CursorTouch/Windows-MCP/main/README.md)
- [Zerodha Kite MCP](https://github.com/zerodha/kite-mcp-server)
- [ccusage custom paths](https://www.mintlify.com/ryoppippi/ccusage/configuration/custom-paths)
- [Gmail API scopes](https://developers.google.com/workspace/gmail/api/auth/scopes)
- [Python keyring](https://pypi.org/project/keyring-wincred)
- openjarvis source: github.com/open-jarvis/openjarvis (Apache-2.0)
- BEN10 `docs/ROADMAP.md` (7 Dec 2026) ke research links
- [Trail of Bits skills](https://github.com/trailofbits/skills)
- [Claude Agent SDK permissions](https://code.claude.com/docs/en/agent-sdk/permissions)
