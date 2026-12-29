# Do repos ke features aur do naye look (29 Dec 2026)

Shailesh ne do repos diye: [OpenUltron](https://github.com/codeWithNitish01/OpenUltron) aur [Ultron](https://github.com/AbuZar-Ansarii/Ultron). Dono poore padhe gaye, kuch chalaya nahi gaya. Ye file batati hai ki unme se kya Shani me aayega, kis phase me, kis tool se, aur kaise jaancha jayega. Kaam ka haal `docs/TRACKER.md` me likha jaata hai.

## Kya maanga gaya

| # | Unke shabd | Phase |
|---|---|---|
| 1 | "ye repo me jo jo features hai vahi aa jaye ben10 me" (OpenUltron) | 2, 3, 5, 6 |
| 2 | "ek doosra look iske basis pr bane" | 4 |
| 3 | "abhi sahi se kaam nhi krta hai ben10 sahi se response bhi nhi deta" | 1 |
| 4 | "poora computer ko mere phone se ya aise bhi kch kehne pr sb kch analyze kre aur open krna band krna" | 2, 6 |
| 5 | "claude code jis account se bolu open krne ko open krke prompt bhi de de" | 3 |
| 6 | "iske bhi features sare chahe" (Ultron) | 2, 5 |
| 7 | "ek look iske liye bhi" | 4 |
| 8 | "upar tab rhe change krne ko chtoa sa look change krne ko" | 4 |
| 9 | "add all the features which would be very best ... and let me know" | neeche ki teen list |
| 10 | "make a proper plan ... mention in phases which one to use when" | ye file |
| 11 | "never stops untill u make sure test every thing even teh look as well" | har phase ki jaanch |

## Dono repos me kya hai

OpenUltron OpenJarvis ka fork hai (Apache-2.0). Shani me OpenJarvis ki cheezein 19 Dec se hain. Is fork ne jo joda wo ye hai: turant chalne wale hukum, PC ke tools, Pilot (mouse aur keyboard khud chalana), screen padhna, camera, awaaz ki pehchaan, phone ko QR se jodna, aur lal orb wala HUD.

Ultron (AbuZar) me 54 "actions" hain. README MIT kehta hai par LICENSE file nahi hai, aur code kisi aur ke project se bana hai. Isliye uska code copy nahi hoga, sirf idea liye jayenge. Uska chehra Marvel ki film ki tasveer hai, wo bhi nahi li jayegi. Kai actions sirf dikhawa hain: meeting ka saar pehle se likha hua hai, flight ke daam banaye hue hain, "self evolution" model ka likha code seedha chala deta hai.

### Jo Shani me pehle se hai

Awaaz se sawaal aur jawab, wake word, reminder aur alarm, subah ka brief, mausam, khabar, web search, yaad rakhna, app aur site kholna, volume, brightness, media, lock, screenshot, calendar, Gmail padhna aur draft, Telegram, Ollama ka fallback, phone ka app, risky kaam pe poochna, sites ki nigrani.

### Jo is baar aayega

| Feature | Kahan se | Phase |
|---|---|---|
| App band karna, zabardasti band karna (poochke) | dono | 2 |
| Window saamne lana, chhoti, badi, left, right | Ultron | 2 |
| Laptop ka poora haal: CPU, RAM, sabse bhaari apps, disk, battery, startup apps | dono | 2 |
| Temp files aur recycle bin saaf karna (poochke) | dono | 2 |
| Shutdown, restart, sleep (poochke) | dono | 2 |
| Scroll, tab, back, type karna, keys | OpenUltron | 2 |
| Dark mode, clipboard padhna, IP | Ultron | 2 |
| Haan ya nahi wala ek sawaal har risky kaam se pehle | OpenUltron | 2 |
| Claude Code kisi bhi account se kholna, prompt ke saath | naya | 3 |
| Look badalne ka chhota tab, upar | naya | 4 |
| Look ORB: dhool ke kano ka orb, 7 rang | OpenUltron | 4 |
| Look SENTINEL: rekhaon se bana chehra, crimson aur cyan | Ultron | 4 |
| "Meri screen pe kya hai" | dono | 5 |
| Routine: ek naam pe kai kaam ("coding mode") | dono | 5 |
| Phone ko 6 ank ke code se jodna | dono | 6 |
| Pilot: Shani khud click aur type kare | dono | 6 |

### Jo baad me

Awaaz ki pehchaan (25 MB ka model download hoga, pehle poochna hai). Camera se dikhake poochna. Kis app me kitna time gaya. Telegram pe voice note. Phone aur laptop ka clipboard ek. WhatsApp ka message taiyaar karke kholna.

### Jo kabhi nahi

| Kya | Kyon |
|---|---|
| self_evolution, desktop "task" | model ka likha code seedha chalta hai |
| send_message | bina dekhe kisi ko bhi message chala jaata hai aur "bhej diya" bolta hai |
| network_scanner ka port scan, airspace_sentinel | doosron ke device aur network pe nazar |
| android_bridge ka fastboot | phone kharab ho sakta hai |
| purge_protocol jaisa bina pooche delete | wapas nahi aata |
| firewall aur network profile khud badalna | security ghatati hai |
| biometric_sentinel, gesture se lock | photo se khul jaata hai, galti se lock hota hai |
| Metallic awaaz | Swara naap ke chuni gayi thi |
| Crypto mining, supporter key, donation ke pop-up | kaam ke nahi |

## Tools

Naya kuch install nahi hua. Jo laga hai wahi kaafi hai.

| Tool | Kis kaam me |
|---|---|
| Context7 (MCP) | Windows-MCP, FastAPI, Claude Code CLI ke taaze docs |
| find-skills | skill dhoondhna. `windows-ui-automation` (1.4K install) mila, liya nahi: kaam ctypes se ho jaata hai |
| systematic-debugging | Phase 1 |
| fastapi | naye routes |
| security-review, security-auditor | Phase 3 aur 6: account kholna, pairing, Pilot |
| frontend-design, impeccable, better-motion, better-colors, threejs-shaders | Phase 4 ke look |
| ui-visual-validator, wcag-audit-patterns, web-design-guidelines, 21st check | Phase 4 ki jaanch |
| chhupa hua Chrome (Playwright, script se) | har page 1366 aur 390 pe. Playwright MCP nahi, wo dikhne wali window kholta hai |
| tailscale | Phase 6 |
| code-review, verification-before-completion | har commit se pehle |
| humanizer | har commit message aur tracker ki entry |
| ponytail | sabse chhota code jo kaam kare |

Chhoda: `threejs` MCP aur WebGL ke skill packs (orb seedha WebGL2 me likha jayega, page ek hi file rehna chahiye kyunki phone ka app usi ko leta hai), Stitch aur 21st ke bane banaye component (look uske apne honge), Windows ke liye koi naya Python package.

## Naya lakshya (30 Dec 2026)

Laptop kamre me akela rahega, shayad doosre sheher me, aur sab kuch phone se chalega, bolke ya likhke. Jo Shailesh laptop pe baith ke kar sakta hai wo Shani kar sake: app kholna aur band karna, Chrome, alerts padhna, Claude Code ko prompt dena, Claude se poochna, Claude Duet (claude.ai/messages) ko kaam dena.

Phase 1, 2, 3 ho chuke (`de78974`, `d284120`, `f416344`). Awaaz ke do bug `f02a025` aur `5efff10` me hain, uski apni awaaz pe abhi band nahi maane gaye.

## GitHub pe kya mila (30 Dec 2026)

| Repo | Licence | Kya hai | Faisla |
|---|---|---|---|
| [CursorTouch/Windows-MCP](https://github.com/CursorTouch/Windows-MCP) (13K stars) | MIT | click, type, snapshot, app, notification. User mouse hilaye to AI ka control ruk jaata hai. Telemetry default me chalu hai | Phase 6. `ANONYMIZED_TELEMETRY=false` ke saath. Padhne ke liye `github_skills/external_repos/Windows-MCP` me clone |
| [codeWithNitish01/OpenUltron](https://github.com/codeWithNitish01/OpenUltron) | Apache-2.0 | Pilot, orb, phone ka QR | idea aur tareeke liye, credit ke saath |
| [AbuZar-Ansarii/Ultron](https://github.com/AbuZar-Ansarii/Ultron) | LICENSE file nahi | 54 actions, crimson HUD | sirf idea, code nahi |
| [open-jarvis/OpenJarvis](https://github.com/open-jarvis/OpenJarvis) | Apache-2.0 | framework | 19 Dec ko le chuke |
| [microsoft/UFO](https://github.com/microsoft/UFO), [simular-ai/Agent-S](https://github.com/simular-ai/Agent-S), [NVIDIA/NOCA](https://github.com/NVIDIA/NOCA) | MIT, Apache-2.0 | poore computer-use framework | nahi. Bahut bade hain, Windows-MCP aur Shani ka guard kaafi hai |
| [microsoft/OmniParser](https://github.com/microsoft/OmniParser) | CC-BY-4.0 | screen ko tukdon me todne wala model | nahi. Screenshot Claude khud padh leta hai |
| [pipecat-ai/smart-turn](https://github.com/pipecat-ai/smart-turn) | BSD-2 | baat khatam hui ya nahi | baad me, 8 MB ka download poochke |
| [tailscale/tailscale-skill](https://github.com/tailscale/tailscale-skill) | BSD-3 | Tailscale ka skill | laga hua hai, Phase 6 aur 8 me |

Windows ke notification padhne ke liye koi achha tool nahi mila. Windows unhe ek SQLite file me rakhta hai, wahi bina kuch install kiye padhi jayegi.

## Tools, phase ke hisaab se

| Phase | Skills aur MCP |
|---|---|
| har phase | Context7, ponytail, code-review aur verification-before-completion (commit se pehle), humanizer (commit aur tracker) |
| 4 | frontend-design, impeccable, better-colors, better-motion, threejs-shaders, phir ui-visual-validator aur wcag-audit-patterns, chhupe Chrome me 1366, 390 aur 320 pixel pe |
| 5 | security-review (screen aur notification bahar ka text hain), fastapi |
| 6 aur 8 | Windows-MCP, tailscale, security-auditor, systematic-debugging |
| 7 | Claude Code ke docs, Claude in Chrome, security-review |

## Phases

Har phase ke baad: `ruff check .`, `pytest` (local aur `TZ=UTC0`), laptop pe ek asli jaanch, ek signed commit, push, tracker me entry.

### 4. Tab aur do naye look

- Kya: HUD ke upar chhota switcher: REACTOR (aaj wala, chheda nahi jayega), ORB, SENTINEL. Dono Ultron UI ka ehsaas, par tasveer apni. Marvel ka chehra nahi.
- Jaanch: teeno look 1366, 390 aur 320 pe, har haal me. Console saaf, page side me na khiske, reduced motion, English wala test.

### 5. Screen, alerts aur routine

- Kya: "meri screen pe kya hai" (Shani ka Claude screenshot padhta hai). Windows ke notification phone pe padh ke sunana ("koi alert aaya?"). Routine: "routine banao coding: vs code kholo, github kholo, volume 30", phir sirf "coding mode".
- Hifazat: screen aur notification bahar ka text hain. Unhe padhne ke baad guard sakht ho jaata hai, aur ye sirf Tailscale ya laptop se milte hain.

### 6. Phone jodna aur Pilot

- Kya: "phone jodo" pe 6 ank ka code, do minute ke liye. Pilot: Windows-MCP se click aur type, 5 minute chup rehne pe khud band.
- Shailesh ki haan chahiye: Windows-MCP chalu karna (`setx SHANI_WINDOWS_MCP 1`, pehli baar `uvx` ek package utaarta hai).
- Uska kaam: `tailscale up` (browser me sign-in), guard ka PIN.

### 7. Claude se poochna, aur Claude Duet

- Kya: "Claude se poocho ..." ka jawab phone pe. "Ye Claude Duet ko do: ..." pe signed-in Chrome me claude.ai/messages khulta hai, uske shabd jaise ke taise likhe jaate hain, uske haan pe bheja jaata hai, aur jawab wapas padha jaata hai.
- Hifazat: bhejne se pehle haan. Password, captcha aur consent wale box uske hi hain.

### 8. Laptop kamre me akela

- Kya: charger pe laptop soye nahi (power setting badalne se pehle poochna hai). Restart ke baad Shani, Tailscale aur `claude remote-control` khud wapas aayen. Shani, internet ya charger gaya to phone pe khabar. Doctor me "chhodne ke liye taiyaar?" wali jaanch.
- Saaf batana hai ki kis kaam ke liye phir bhi koi laptop ke paas chahiye (bijli jaane ke baad login, Windows update ka restart, sign-in jo khatam ho jaye).
- Windows ka password band nahi hoga.

## Ek baar me poochne wali list

Program install ya setting badalne se pehle ye sab ek saath poocha jayega:

1. Windows-MCP chalu karna (Phase 6).
2. Charger pe sleep band karna (Phase 8).
3. Login pe `claude remote-control` chalana (Phase 8).
4. `tailscale up` aur guard ka PIN, jo sirf wo kar sakta hai.
