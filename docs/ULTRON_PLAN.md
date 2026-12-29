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

## Phases

Har phase ke baad: `ruff check .`, `pytest` (local aur `TZ=UTC0`), ek commit, push, tracker me entry.

### 1. Shani jawab kyon nahi deti

- Kya: "Hey Shani" ka listener 25 Dec se band tha, uske packages ka ek hissa delete ho gaya tha. Wo wapas daalna. Aage aisa ho to Shani screen pe khud bataye, "chalu ho rahi hai" na dikhaye.
- Tools: systematic-debugging.
- Jaanch: `voice.log` me "sun rahi hai", doctor me "Hey Shani" OK, Claude account ka ek chhota sawaal.

### 2. Poora laptop, bina Claude ke

- Kya: nayi file `shani/pc.py`. Upar ki table ke Phase 2 wale saare kaam, Roman aur Hindi lipi dono me. Risky kaam se pehle ek sawaal, jawab sirf haan ya nahi.
- Tools: ponytail, fastapi.
- Jaanch: har vaakye ka test, lock laptop aur plain Wi-Fi ke test, red-team ke case. Asli laptop pe sirf wo app jo test ne khud khola.

### 3. Claude Code, jis account se bolo

- Kya: "account 5 se claude code kholo radar me aur bolo: login ka bug theek karo". Uska apna launcher (`claude-pick.ps1`) chalta hai, to company accounts ke uske niyam wahi rehte hain. Prompt Shani ke Claude tak nahi jaata aur log me nahi likha jaata.
- Tools: Context7 (Claude Code CLI), security-review.
- Jaanch: prompt me quotes, `&`, `%` aur nayi line ho tab bhi wahi pahunche. Guard me rule: Shani ka apna Claude ye launcher kabhi na chala sake.

### 4. Tab aur do naye look

- Kya: HUD ke upar teen chhote tab: REACTOR (abhi wala, bilkul nahi chheda jayega), ORB, SENTINEL. Chuna hua look yaad rehta hai, phone pe bhi. Settings, approval aur library ka page bhi usi look me.
- Tools: frontend-design, impeccable, better-colors, better-motion, threejs-shaders, phir ui-visual-validator, wcag-audit-patterns, 21st check.
- Jaanch: chhupe Chrome me teeno look 1366, 390 aur 320 pe, har haal me (idle, listening, thinking, speaking). Console saaf, page side me na khiske, button 44 pixel, reduced motion, English wala test.

### 5. Screen aur routine

- Kya: "meri screen pe kya hai" Shani ka Claude screenshot padh ke batata hai. Routine: "routine banao coding: vs code kholo, github kholo, volume 30", phir sirf "coding".
- Tools: ponytail, security-review (screen bahar ka text hai).
- Jaanch: test, aur ek asli sawaal account 2 pe.

### 6. Phone aur Pilot

- Kya: "phone jodo" pe 6 ank ka code, do minute ke liye. Pilot ke liye Windows-MCP, aur guard me "pilot mode" jo 5 minute chup rehne pe khud band ho.
- Tools: tailscale, Context7 (Windows-MCP), security-review.
- Jaanch: code galat, purana, dobara. Pilot sirf Calculator pe.
- Shailesh ka kaam: `tailscale up` (browser me sign-in), aur guard ka PIN.
