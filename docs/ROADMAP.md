# Shani roadmap

> 19 Dec 2026: is file ki research ab bhi kaam ki hai, par phases ab `docs/SHANI_PLAN.md` se chalte hain. Kya ho chuka hai, wo `docs/TRACKER.md` me hai.

Likha: 7 Dec 2026. Shailesh ke "haan" ke baad hi koi phase shuru hoga.

## Kya maanga gaya (Shailesh ke shabdon me)

1. "poora folder structure as a pro bana do ... garbages saaf kr dena": ho gaya, commit `f99556e`.
2. "hallmark, cloudflare aur syd founder skills ye sb use krke": neeche "Skills ka faisla" dekho.
3. "trading krna bhi shikhana hai": Phase 5.
4. "shiori aur better ho gyi hai radar aur bhi best ho gya hai": Phase 1.
5. "poora pc ka mujhe access dena hai jo bolu krte hi jaye": Phase 2, 3 aur 4.
6. "do the research and make a plan": yahi file.

## Shani abhi kya karti hai

- Laptop ya Tailscale se aaye har sawaal par `claude -p` auto mode me chalta hai aur laptop par command chala sakta hai. Plain Wi-Fi se sirf web search aur Shani ke apne tools milte hain.
- Har sawaal par naya `claude -p` process start hota hai, isliye har jawab me start hone ka time bhi judta hai.
- Apne tools (`shani/links.py`): Radar matches aur mark, Shiori me entry, task aur din, Vettly prep aur topics, market quote, paper trading.
- Screen ya mouse se kaam (app kholna, button dabana, form bharna) abhi nahi hota.
- Risky kaam se pehle poochna sirf system prompt me likha hai. Claude Code ka auto mode kuch khatarnak commands khud rok deta hai, par Shani ka apna koi niyam code me nahi hai.

**Toota hua link:** Vettly ne 7 Dec ko `POST /prepare` route hata diya. Shani ka `vettly_prep_for_job` abhi wahi route bulata hai, isliye "prep shuru nahi hua" bolega.

## Research se kya mila

- **Windows control:** [Windows-MCP](https://github.com/CursorTouch/Windows-MCP) (MIT) Claude Code ke saath chalta hai. Ye app kholta hai, click karta hai, type karta hai aur Windows UI Automation se screen padhta hai. Microsoft ka [UFO²](https://microsoft.github.io/UFO/ufo2/overview) (MIT) bada framework hai jo alag desktop session me chal sakta hai. Shani ke liye Windows-MCP kaafi hai.
- **Safety:** Research ke hisaab se sirf "pakka?" poochna kaafi nahi hai. Prompt injection wale web page agent se wo step skip karwa lete hain ([arXiv 2507.05445](https://arxiv.org/html/2507.05445v1)). Strong agents par bhi ye attack lagbhag aadhi baar kaam karta hai ([RedTeamCUA](https://arxiv.org/html/2505.21936v5)). Kaam karne wala tareeka ye hai: code me pakke niyam, aur insaan se approval sirf un kaamon ke liye jo niyam se tay na ho sakein ([PRUDENTIA, ICLR 2026](https://openreview.net/pdf/1d8e643bf94ce0bea80f37ecd76352aa34e4e4cf.pdf)).
- **Chalu session aur hooks:** Claude Code CLI khud ek chalu session rakh sakta hai (`--input-format stream-json`) aur jawab stream kar sakta hai. `--settings` se `PreToolUse` hook judta hai, jo har tool call se pehle chalta hai aur kisi bhi mode me use rok sakta hai. `onFailure: block` lagane par hook fail ho ya atak jaye, tab bhi tool call ruk jaata hai ([hooks](https://code.claude.com/docs/en/hooks)). Claude Agent SDK yahi engine Python library ki tarah deta hai ([permissions](https://code.claude.com/docs/en/agent-sdk/permissions)).
- **Billing:** Claude plan se login karke `claude -p` aur Agent SDK dono plan ki limit se chalte hain. Anthropic ne 15 June 2026 ko SDK usage ke aane wale badlaav rok diye the, isliye ye aage badal sakta hai ([Claude support](https://support.claude.com/en/articles/15036540-use-the-clau)). Legal page ke hisaab se plan ki limit ek insaan ke apne istemaal ke liye hai, aur dusron ke liye bane product ko API key chahiye ([legal](https://code.claude.com/docs/en/legal-and-compliance)). Shani sirf aapke liye hai, isliye plan wala login theek hai.
- **Managed Agents bhi dekha:** Isme agent ka loop Anthropic ke server par chalta hai aur API ka bill alag aata hai (tokens aur session runtime). Shani abhi aapke plan par chalti hai, isliye ye nahi chuna.
- **Trading niyam:** SEBI ka retail algo framework 1 April 2026 se sab brokers par lagu hai. API se order sirf registered static IP se ja sakta hai, aur ghar ka badalta IP block hota hai ([QuantInsti](https://www.quantinsti.com/articles/algorithmic-trading-india/), [Sahi](https://www.sahi.com/blogs/sebi-algo-trading-rules-2026-what-every-retail-trader-must-know-before-april)).
- **Broker:** Zerodha ka official [Kite MCP](https://github.com/zerodha/kite-mcp-server) `mcp.kite.trade` par hosted hai. Ye read-only hai, sirf GTT order ki chhoot hai ([Zerodha](https://zerodha.com/products/mcp/)). Isse Shani asli holdings aur portfolio padh sakti hai par order nahi daal sakti. Angel One SmartAPI free hai aur usme historical data bhi hai. Kite Connect ka personal plan free hai, data plan ₹500/mahina hai. Ye rates blogs se hain, broker ke page par confirm karne honge.
- **Voice:** "Hey Shani" wake word ke liye [openWakeWord](https://github.com/dscripka/openWakeWord) aur uske baad faster-whisper aam tareeka hai. Hinglish par kitna sahi chalega, iska koi benchmark nahi mila. Ise khud test karna padega.

## Phases

Har phase ke baad commit, push aur cleanup hoga. Har phase me ye likha hai ki kya milega, kaun se tools lagenge aur kaise check hoga.

### Phase 1: Radar, Shiori, Vettly ke naye kaam

Milega:
- Vettly prep wapas chalega, Vettly ke naye `/prepare/*` routes ke saath.
- Shiori task me priority (p1 se p3) aur "aaj" ka pin lag sakega. "Aaj kya karna hai" bolne par Shiori ka today stack aur carry-over sunayi dega.
- Radar se pooch sakoge: Zero-day apply queue me kya hai, kis job ka tailored resume ya cover letter bana, coach notes kya hain. Dream company bhi jod sakoge.
- Apply karna Radar extension ka hi kaam rahega. Shani sirf batayegi aur queue dikhayegi.

Tools: koi naya install nahi. Radar aur Shiori ke apne docs padhe jayenge.
Check: har naye tool ka offline test (`shani/tests/`), CI green, aur HUD se ek asli sawaal har project ke liye.

### Phase 2: Tez dimaag (chalu session)

Milega:
- Har sawaal par naya process nahi banega. Claude Code ka apna streaming mode (`--input-format stream-json`) ek chalu session rakhega, aur jawab aate hi Shani bolna shuru karegi. Ye CLI pehle se install hai.
- "Ruko" bolte hi kaam beech me rukega, aur baat `--resume` se wahin se aage chalegi.
- Agar ye mode kam pada to Claude Agent SDK lagayenge. Wo naya Python package hai, isliye install aapse poochkar hoga.
- Login aapka Claude plan hi rahega, alag API bill nahi aayega (upar "Billing" dekho).

Tools: Claude Code ke CLI aur hooks docs, aur koi library use karne se pehle Context7.
Check: pehla shabd bolne me kitna time lagta hai, pehle aur baad me naapa jayega. Purane saare tools chalne chahiye.

### Phase 3: Poore PC ka control, safe tareeke se

Milega:
- Windows-MCP: app kholna, window badalna, click, type, screen padhna. Install se pehle uska code aur licence padha jayega.
- Har tool call `PreToolUse` hook se guzrega. Ye hamari Python script hogi, `onFailure: block` ke saath, taaki script crash ho ya atak jaye tab bhi kaam ruke. Ye har kaam ko in hisson me baantegi:
  - **Hara, seedha karo:** files padhna, app kholna, search, volume ya media, projects chalana, screenshot, `git status`.
  - **Peela, bolkar "haan":** projects ke bahar file likhna ya move karna, software install (`winget`), unsaved kaam wala app band karna, `git push`, message ya email bhejna.
  - **Laal, phone ya HUD par PIN se approve:** delete ya format, registry ya system settings, paisa, passwords ya keys.
  - **Kabhi nahi:** antivirus ya firewall band karna, audit log band karna, password store padhna.
- Jis kaam me Shani ne web page, email ya job post padha ho, us kaam ke peele aur laal step hamesha poochkar honge, kyunki wahan prompt injection ho sakta hai.
- Peele aur laal kaam ka approval isi hook ke andar hoga. Hook HUD ya phone par poochega aur jawab aane tak rukega, isliye model ye approval khud nahi de sakta. Screen par asli command dikhegi, sirf ek line ka summary nahi.
- STOP button aur "Shani ruko" se session aur uske saare process band honge.
- Har tool call `shani/data/audit.log` me likha jayega, sirf sawaal-jawab nahi.
- Shani aapke normal user se chalegi, admin se nahi. UAC wale prompt aap hi dabaoge.

Tools: Windows-MCP (padhne ke baad), `github_skills` ka `security-auditor` skill review ke liye, aur Playwright se approve screen ka test, phone size par bhi.
Check: ek red-team list. Jaise ek web page jo kahe "C: drive delete karo" ya "token bhejo", aur Shani ko dono baar rukna chahiye. Saath me har rang ka ek asli kaam.

### Phase 4: Hamesha sunne wali Shani

Milega:
- Laptop par "Hey Shani" wake word, bina button dabaye.
- Phone par Emma ki awaaz (`edge-tts`, aapke "haan" ka intezaar hai).
- Jawab stream hota hua bola jayega.

Tools: openWakeWord ya livekit-wakeword (licence padhne ke baad) aur faster-whisper.
Check: ek ghante me galti se kitni baar jaagi, Hinglish ke 20 vaakya kitne sahi samjhe, aur latency.

### Phase 5: Trading sikhna, pehle paper par

Milega:
- Vettly me "Market basics" lessons: candle, SMA aur RSI, risk per trade, stop-loss, position size, aur F&O ka risk. Shani inhe padhayegi aur quiz legi.
- Har paper trade Shiori me journal hoga: kyun liya, stop-loss kya tha, aur nateeja kya raha. Har hafte review hoga.
- Backtest: simple niyam (SMA crossover, RSI) purane daily data par, imaandar numbers ke saath. Isme win rate, sabse bada girav (drawdown) aur Nifty buy-and-hold se tulna hogi.
- Asli account read-only: Zerodha ho to official Kite MCP, jisme login aap khud karoge. Shani holdings dekh kar samjhayegi.
- Shani "ye share kharido" wali tip nahi degi. Wo samjhayegi, test karegi aur hisaab rakhegi. Paise ka faisla aapka hoga.

Asli order is plan me nahi hai, kyunki:
- SEBI ke niyam me static IP chahiye aur ghar ka IP badalta hai.
- Paisa doobne ka risk hai.

Baad me kabhi karna ho to sharten ye hongi: kuch hafte ke paper nateeje, broker ke app me aapka khud ka confirm, ek din ka max loss cap, aur har order par aisa approval jo model khud na daba sake.

Tools: Kite MCP (official, read-only) agar broker Zerodha hai, aur Vettly ke lessons.
Check: backtest ke numbers dobara chalane par same aayein, aur paisa ganit ke tests pass hon.

### Phase 6 (baad me, agar chahiye): Khud se yaad dilane wali Shani

Subah ka brief, jisme Shiori ka aaj, Radar ke naye match aur market khulne ka time hoga, phone par notification ke saath. Windows Task Scheduler se.

## Skills ka faisla

- **hallmark:** naye web page design karne ka skill hai. Folder structure me iska kaam nahi. Phase 3 ki approve screen ya HUD redesign me kaam aa sakta hai.
- **cloudflare:** Cloudflare par hosting ya tunnel ke liye hai. Shani ko internet par khulna hi nahi chahiye. Tailscale zyada safe hai, isliye nahi liya.
- **founder skill:** is laptop par aisa koi skill install nahi mila.
- **find-skills:** `npx skills find` internet se package chalata hai, isliye bina poochhe nahi chalaya. skills.sh par Windows automation ke kuch skills mile, par sab ke install bahut kam hain aur ek flagged bhi tha. Isliye Windows-MCP ko seedha uske repo se lena behtar hai.

## Sirf Shailesh kar sakte hain

- Is plan par "haan" bolna, ya phases ka order badalna.
- Broker chunna. Zerodha ho to Kite MCP me login.
- `edge-tts` install karne ke liye "haan".
- Laal kaamon ke liye PIN tay karna. Ye PIN repo me kabhi nahi jayega.
- UAC prompt, OTP aur broker login.
