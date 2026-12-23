# openjarvis se aaye extras

Shailesh ne 19 Dec ko openjarvis ke saare 7 extra features maange. Har ek yahan, kaise chalu karna hai uske saath.

## 1. Local model fallback (`shani/local.py`)

Claude ki limit khatam, internet band, ya Claude Code sign-in nahi: laptop ka chhota model (Ollama) jawab deta hai.
Wo sirf baat karta hai, koi kaam (app, file, web) nahi. Jawab "(offline)" se shuru hota hai. Jaan-boojh ke: "offline: ..." ya "local se ...".
Tumne STOP dabaya ho to fallback nahi hota.

```powershell
winget install Ollama.Ollama
ollama pull qwen3:4b          # ~2.5 GB; doosra model: setx SHANI_LOCAL_MODEL llama3.2:3b
```

## 5. Savings dashboard (`shani/savings.py`)

Kitni Claude calls bachi: fast commands ("volume 40%"), data se bana brief, aur offline jawab. Tokens aur API rate pe
andaaza (`SHANI_PRICE_IN/OUT`, default $5/$25 per million). Plan pe asli bachat limit ki hai, paise ki nahi.
`GET /savings`, Shani se "kitna bachaya?" (`savings_summary`), aur har Somvaar subah ke brief me ek line.

## 7. Subah ka brief bolkar

8 baje ka brief ab laptop pe bola bhi jata hai: Edge ki neural voice (`SHANI_VOICE`), offline me Windows ki voice.
Quiet hours me sirf Telegram. Chahiye na ho to: `python shani/chores.py add brief-text ...` ki jagah brief chore ko pause karke
apna chore banao, ya `setx SHANI_QUIET 0-9` jaisa quiet time badhao.

## 2. Agent templates (`shani/agents.py`, `shani/agents/*.toml`)

Ek line me poora kaam, jaise openjarvis ke recipes:

| Bolo | Kya karta hai |
|---|---|
| `agent research: <topic>` | kai web search, achhe sources, chhota jawab + links |
| `agent job_hunt` | aaj Radar me kya ruka hai, 3 best naye match, applications ka haal, ek prep step |
| `agent mail_triage` | kal se aaye job mail, nateeja aur agla kadam |
| `agent market_scan: RELIANCE, ITC` | watchlist ka trend, RSI, range, kaun se alert lagaye (sirf analysis) |
| `agent daily_review` | din me kya hua, kal ke liye kya, kharcha, kya seekha |
| `agent idea_check: <idea>` ya "ye idea check karo: ..." | pehle se bana hai kya, kaun paise dega, weekend me sabse chhota kya ban sakta hai |
| `agent proposal: <post ya link>` ya "kaam 2 ka proposal likho" | freelance post ka jawab, sirf tumhare asli kaam se. Bhejna tumhara kaam |
| `agent demo: <business>` ya "kaam 2 ka demo banao" | aas paas ke business ke liye ek page ka namuna, sirf unki asli jaankari se, phone pe dikhane layak. Kahin publish nahi hota |
| `agent earn` ya "paise kaise kamau" | is hafte ke 3 kadam: kya, kiske liye, kitna maango, pehla message, aur kitni ummeed hai |
| `agent linkedin_post` ya "LinkedIn ke liye post likho" | hafte ke commits me se ek baat, post ka draft. Post ka button tumhara |
| `agent linkedin_feed` ya "LinkedIn feed scroll karo" | 12 tak posts dheere dheere, 4 tak reply ke draft. LinkedIn automation pasand nahi karta, isliye kuch click nahi karti |
| `agent referral: <company>` ya "X me kaun refer kar sakta hai" | team ke log jo khule me likhte ya bolte hain, aur pehla message |
| `agent learn_plan` ya "mujhe kya seekhna chahiye" | Radar ke jobs aur freelance posts me kaun si skill baar baar aati hai jo tumhare paas nahi, 7 din ka plan |
| `agent story` ya "aaj ki story banao" | aaj ke kaam se 3 chhote text aur photo ka idea |
| `agent laptop_care` | disk, temp, purane downloads, startup apps, updates (sirf report; poora laptop, isliye sirf laptop/Tailscale se) |

Apna template: `shani/agents/` me ek `.toml` (name, description, mode, prompt me `{input}`; `say` me wo shabd jinse bina "agent" bole chale). Chore se bhi:
`python shani/chores.py add review "daily 21:00" ask "agent:daily_review"`. `GET /agents` list deta hai.
Templates aur `.claude/skills` me likhna guard ke liye laal hai, taaki koi web page chupke se naya kaam na bo sake.

## 3. Skills import (`shani/skills.py`)

Bahar ki Claude skills seedha Shani me: `python shani/skills.py add anthropics/skills/skills/pdf` (GitHub folder) ya laptop ka folder.
Projects folder ke `.claude/skills/` me jaati hain, jahan Shani ka Claude Code session unhe dhoondhta hai. Pehle jaanch: name/description,
prompt injection, risky commands (curl | sh, rm -rf, iex, base64, Defender band). Kuch mila to rukta hai (`--force` sirf padhne ke baad).
`scripts/` tabhi aate hain jab `--with-scripts` do. Ye sirf tum command line se karte ho, Shani khud nahi.

## 4. Aur data: Calendar aur Drive (`shani/sources.py`)

OAuth app ke bina (jo Testing mode me har 7 din toot jata hai):

- **Calendar:** bolo "Calendar jodo" (ya `python shani/keys.py calendar`). Google Calendar > Settings > apna calendar > "Secret address in iCal format"
  copy karke window me Paste karo.
  Subah ke brief me aaj ke events, aur Shani se "aaj kya hai calendar me?" (`calendar_events`). Daily/weekly repeat samajhta hai. Sirf padhna.
- **Drive:** Google Drive for desktop jo folder sync karta hai (default `G:\My Drive`, warna `setx SHANI_DRIVE_DIR "D:\Drive"`).
  "Drive me resume dhoondo" (`drive_search`): naam se, aur .txt/.md/.csv/.docx ke andar se. Sirf padhna.

Invite ke title aur shared files kisi aur ne likhe hote hain, isliye guard inhe "outside text" maanta hai.

## 6. Sandbox (`shani/sandbox.py`)

Anjaan script, download kiya tool ya web se mila code ek band dibbe me: Docker container, network nahi, system read-only,
1 GB RAM, 1 CPU, time limit, sirf wahi files jo di gayi (copy, asli folder nahi), aur baad me dibba delete. Shani ko bola gaya
hai ki aisa code laptop pe seedha nahi, pehle `sandbox_run` me chalaye.

```powershell
winget install Docker.DockerDesktop     # free personal use; ek baar chalu karo
python shani\sandbox.py "python -c 'print(2+2)'"
```

## Aur openjarvis se (19 Dec, doosra round)

### Duniya ki khabar brief me (`shani/world.py`)

Subah ke brief me mausam (Open-Meteo, bina key; jagah `SHANI_LAT`/`SHANI_LON`, default Kharar), 3 headlines (RSS,
`SHANI_NEWS_FEEDS` me `|` se kai feed; default Google News India) aur GitHub ke unread notifications (agar `gh` login hai).
Headlines kisi aur ke shabd hain: Shani unhe padh ke sunati hai, unka kaha kabhi nahi karti.

Din me bhi pooch sakte ho: "mausam kaisa hai", "bahar kitni thand hai", "aaj ki khabar", "news sunao". Jawab lagbhag ek second me aata hai aur Claude tak nahi jaata. Internet na ho to sawaal Claude ke paas chala jaata hai.

### Raat ke sujhaav, subah tumhari haan (`shani/proposals.py`)

Har raat 22:30 chore `proposals` dekhta hai kya khula hai (Shiori ke date nikle tasks, Radar ki NEEDS YOU jobs, push baaki repos,
kam disk, purane downloads) aur kal ke liye 5 tak sujhaav likhta hai. Raat me kuch karta nahi, tokens bhi nahi. Subah ka brief
inhe number ke saath sunata hai. "sujhaav 2 karo" bolo to Shani wahi kaam ek normal request ki tarah karti hai: sirf laptop ya
Tailscale se, guard ke saath. Na chuna sujhaav agli raat khatam.

### Purani baatcheet apne aap band

Shani ka session 8 ghante idle rahe to agla sawaal nayi baatcheet se shuru hota hai (`SHANI_SESSION_IDLE_H`, 0 = kabhi nahi):
din bhar purana context har sawaal pe tokens khata hai. Yaad rakhne wali cheezein vault me rehti hain.

### Hifazat aur hisaab (`shani/netsafe.py`, `shani/traces.py`)

- Har phone/client 1 minute me 20 sawaal tak (`429` uske baad): leak hua token brain ya PIN pe hathoda nahi chala sakta.
- Calendar ka iCal link aur news feeds tabhi khulte hain jab wo public internet pe hon; laptop, ghar ke network ya Tailscale ke
  andar ka address mana (SSRF), aur iCal pe redirect follow nahi.
- `GET /traces`: aaj kitne sawaal fast, brain (full/limited) ya offline se, median aur p90 time, kharcha aur fail.

## Paisa aur karz (`shani/money.py`)

Bolo ya likho, Shani laptop pe hi jod leti hai, Claude ke bina:

| Kya | Aise bolo |
|---|---|
| Kharcha | "aaj 500 kharch kiya khane pe", "petrol me 800 lage", "chai 20", "kiraya 12000 diya", "Rahul ko 500 bhej diye", "petrol 500, chai 20 aur 100 auto me" |
| Aaya | "salary aayi 45000", "client se 10000 mile" |
| Udhaar liya, wapas kiya | "Rahul se 5000 udhaar liya", "Rahul ko 2000 wapas kiya", "Rahul ka udhaar chuka diya" |
| Udhaar diya, wapas mila | "Amit ko 1000 udhaar diya", "Amit ne 500 wapas kiye" |
| Loan aur EMI | "HDFC ka 80000 ka loan hai 14 percent pe, EMI 4500 har mahine 5 tarikh ko", phir har mahine "HDFC ki EMI bhar di" |
| Tareekh | "kal Rahul ko 500 dene hain", "Amit ka paisa 30 december tak lena hai", "kal subah 10 baje yaad dilana ki kiraya dena hai" |
| Poochho | "aaj kitna kharch hua", "is mahine ka hisaab", "is mahine khane pe kitna kharch hua", "november me kitna kharch hua", "kitna karz baaki hai", "Rahul ka kitna baaki hai" |
| Karz ka plan | "karz kaise chukau, mahine ke 8000 de sakta hu" |
| Galti | "hisaab me se aakhri hatao" (aakhri vaakya me jo likha tha wo sab hatega) |

- Is mahine ka hisaab pichhle mahine ki isi tareekh tak se milata hai, isliye mahine ke beech me bhi kaam ka hai.
- Karz ka plan do raaste saath dikhata hai: zyada byaaj wala pehle, aur chhota karz pehle. Kitne mahine, kitna byaaj, kis order me khatam. Pehle wale me byaaj kam
  lagta hai, doosre me jaldi jaldi karz khatam hote dikhte hain. Kaun sa lena hai wo tum chuno.
- Subah 10 baje dekhti hai ki aaj ya kal kisi ko dena ya kisi se lena hai kya. Screen aur phone pe bas itna aata hai ki tareekh aa gayi. Naam aur rakam laptop tab bolta hai jab tum poochho.
- Tumhara din subah 4 baje badalta hai, Shiori jaisa. Raat 2 baje ka kharcha pichhle din me jaata hai.
- Samajh na aaye to likhti nahi, poochhti hai. Har entry ke baad bolti hai kya likha. "Meri salary 45000 hai" jaisi baat bhi yahin ruk jaati hai, Claude tak nahi jaati.
- Paise wali yaad phone pe bina naam aur rakam ke aati hai, poori baat laptop bolta hai.

Kahan rehta hai: `shani/data/hisaab.db`, sirf is laptop pe. Claude ke paas iska koi tool nahi, guard is file ko kholne nahi deta, request log aur Telegram me ye line kat jaati
hai, aur padhti sirf Windows ki apni awaaz hai. HUD ka mic Chrome ka hai, uski awaaz Google ko jaati hai, isliye paise ki baat likho ya "Hey Shani" ke baad bolo. Laptop kharab hua
to ye file bhi gayi, backup abhi nahi hai. Claude se paise pe salah leni ho to aage laga do "claude se poocho", tab wo vaakya Claude ko jayega.

## Din ki diary (`shani/daylog.py`)

Jo kiya wo bol do ya likh do, Shani usi waqt sahi jagah likh leti hai, Claude ke bina:

| Kya | Aise bolo |
|---|---|
| Ginti wali cheez | "gym gaya", "5 km bhaga", "do ghante coding ki", "DSA ke 3 question kiye", "8 glass paani piya", "weight 71 kilo" |
| Job | "Razorpay aur Zoho me apply kiya", "Razorpay ka interview hua", "Zepto se offer aaya", "Meesho ne reject kiya" |
| Seekha | "aaj seekha ki RAG kya hota hai", "LangGraph ke baare me padha", "Docker ka course kiya" |
| Log, gaane, movie | "Rahul se mila", "Kesariya gaana accha laga", "Inception movie dekhi" |
| Baaki sab | "aaj maine landing page banaya", "diary me likho aaj ka din accha tha", "note karo ki server ka plan badalna hai" |
| Kal ka | "kal gym gaya", "kal Rahul se mila" kal ki tareekh pe jaata hai |
| Poochho | "aaj maine kya kiya", "is hafte kya seekha", "is mahine kitni baar gym gaya", "Razorpay me kab apply kiya tha", "diary me Docker dhoondho" |
| Galti | "diary me se aakhri hatao" |

- Ek vaakya me kai baatein chalti hain: "aaj gym gaya, 5 km bhaga aur Razorpay me apply kiya".
- Raat 21:45 pe screen pe ek line aati hai. "Hey Shani, aaj maine kya kiya" bolo to poora din sunati hai, tumhare projects ke commits ke saath. Us din kuch na likha ho to wahi line yaad dilati hai. Jis ne hafte bhar diary use hi
  nahi ki, use nahi poochhti.
- Shiori me sign-in ho to har baat turant wahan sahi page pe chali jaati hai (gym, coding jaisi cheez us tracker me jo us naam se bana ho, warna note me). Net na ho to yahin rukti
  hai aur agli baar jaati hai.
- Seedhi, chhoti baat hi pakadti hai. "Razorpay me apply karo" ya "Docker kya hota hai" pehle ki tarah dimaag ko jaata hai.

Kahan rehta hai: `shani/data/day.db`, sirf is laptop pe, aur tumhare apne Shiori me. Paise wale niyam yahan bhi hain: guard file kholne nahi deta, log aur Telegram me ye line kat
jaati hai, padhti Windows ki apni awaaz hai. Shiori me jo hai use Claude bhi `shiori_day` se dekh sakta hai, jab tum Shiori ke baare me poochho.

## Apni sites ki nigrani (`shani/sites.py`)

Shani har 15 minute me tumhari har site ka pehla page kholti hai. List khud banti hai: tumhari public GitHub repos me jo website ka address likha hai, wahi. Fork aur archive ki hui repo nahi li jaati.

| Kya | Aise bolo |
|---|---|
| Abhi ka haal | "meri sites ka haal", "meri sites chal rahi hain?", "sites check karo" |
| Ek aur site jodo | "example.com pe nazar rakho" |
| Ek site hatao | "example ki nigrani band karo" (naam ka ek hissa kaafi hai, agar wo ek hi site me ho) |

- Site ek baar na khule to wo kuch nahi kehti. Lagataar do baar na khule to screen pe line aati hai, wajah ke saath: "error 402 Payment Required", naam DNS me nahi mila, certificate galat, ya 10 second me jawab nahi aaya. Wapas chalne pe ek line aur aati hai, aur beech me wo dobara nahi tokti.
- Jis page pe login ya robot wali rok ho (401, 403, 429), use chalta hua maana jaata hai, kyunki browser wala visitor andar ja sakta hai.
- Laptop ka apna net band ho to saari sites ek saath band dikhti hain. Tab wo Google ka ek khaali page dekhti hai, aur wo bhi na khule to chup rehti hai.
- Certificate din me ek baar dekha jaata hai, aur 14 din se kam bache hon to line aati hai. Jo certificate chhote bante hain unke liye hadd unki umar ka paanchwa hissa hai ([Let's Encrypt](https://letsencrypt.org/2025/12/02/from-90-to-45.html) 2028 tak 45 din pe aa raha hai).
- Domain (jaise `example.com`, jiske paise tum bharte ho) ki aakhri tareekh din me ek baar uski registry se aati hai. 30 din, 7 din aur 1 din pehle line aati hai, aur us din laptop band raha ho to agli baar. `x.vercel.app` ya `x.github.io` jaisa naam tumhara nahi hai, isliye use nahi dekha jaata. `name.co.in` jaise teen hisson wale naam bhi abhi nahi.
- Raat me (23 se 7) sab kuch subah ke brief tak rukta hai, aur awaaz kabhi nahi hoti. Telegram juda ho to wahi line wahan bhi jaati hai.
- Jo site free plan pe so jaati hai wo 10 second me na jaage to band dikhegi. `sites.py` me `WAIT` badha do.

Kahan rehta hai: `shani/data/sites.json` (list, jo tumne joda ya hataya, aur domain ki tareekhein). Wo sirf wahi padhti hai jo koi bhi visitor dekhta hai. Ghar ke network ka address (router, `localhost`, Tailscale) na joda ja sakta hai, na koi site use redirect se wahan bhej sakti hai.

## Saved cheezon ki library (`shani/library.py`)

Instagram ki saved reels, LinkedIn ki saved posts aur jobs, browser ke bookmarks aur gaane ek jagah. Shani iske liye koi site nahi kholti aur password nahi maangti. Har platform tumhe ek file deta hai jisme tumhara saved saamaan likha hota hai, aur wo wahi file padhti hai.

| File | Kaise milegi | Usme kya hota hai |
|---|---|---|
| Instagram | "Instagram ki file kaise mangau" bolo. Page khulta hai: Download ya Export your information, sirf Saved, format JSON, date range All time. File banne me kuch minute se kuch ghante lag sakte hain, Instagram mail bhejta hai | link, kis account ki post hai, kab save ki, tumhara collection. Caption nahi hota |
| LinkedIn | "LinkedIn ki file kaise mangau" bolo. Pehla option, bada archive. Mail 24 ghante ke andar aata hai | saved posts ka link aur tareekh, saved jobs ka naam aur company |
| Bookmarks | Chrome me Ctrl+Shift+O, upar ke teen bindu, Export bookmarks | link, naam, folder |
| Gaane | `shani/data/inbox/songs.txt` ya `gaane.txt`, har line me ek gaana ya link | jo tum likho |

File ko Downloads me rehne do aur bolo "library update karo". Usse pehle wo har 15 minute me dekhti hai aur screen pe ek line dikhati hai ki nayi file aayi hai, par use khud nahi leti, kyunki Downloads me koi bhi web page file daal sakta hai. Jo file tum `shani/data/inbox` me rakhte ho wo khud le li jaati hai. ZIP ke andar se wo sirf apne kaam ki file padhti hai aur kuch bahar nahi nikalti.

Shelves saat hain: Gym, Interview hacks, Job apply hacks, AI, Coding, Side hustle, Songs. Pehle tumhara apna collection ya folder dekha jaata hai. Uska naam in saat me se kisi se mile ("Interview prep", "जिम") to cheez us shelf pe jaati hai, warna us collection ke naam ki apni shelf banti hai. Collection na ho to naam aur account ke shabd dekhe jaate hain, aur kuch na mile to cheez "Baaki" me rehti hai. LinkedIn ki saved jobs "Saved jobs" me rehti hain.

| Kya | Aise bolo |
|---|---|
| Kahan kitna hai | "library me kya hai", "meri saved reels dikhao", "mere reels ke folders dikhao" |
| Ek shelf | "gym list do", "interview hacks list do", "coding wali reels dikhao", "saved jobs list do" |
| Koi teen | "mere songs me se 3 random batao" |
| Ek platform ka | "Instagram ki saved reels dikhao", "LinkedIn ki saved posts dikhao", "bookmarks dikhao" |
| Khoj | "library me docker dhoondho" |
| Ek link rakhna | HUD me likho: "ye save karo", link, aur chaho to "gym me" |
| Ek cheez ki shelf badalna | "ise coding me rakho" aur wahi link, ya page pe us cheez ke saamne wala menu. Tumhari rakhi hui cheez agli file aane pe bhi wahin rehti hai |
| Poori list | "library kholo" ya "open the library" |

- "Jobs dikhao" aur "interview ki list do" RADAR aur mail ke sawaal hain. Isliye in do shelves ka poora naam bolna hota hai ("job hacks", "interview hacks"), ya saath me "reels".
- Instagram ki file me caption nahi hota. Jo reel kisi collection me nahi hai aur jiske account ke naam se kuch pata nahi chalta, wo "Baaki" me jaati hai. Use theek karne ke do raaste hain: Instagram me use collection me daalo aur file dobara mangao, ya link ke saath "ise gym me rakho" likho.
- Format HTML chuna ho to sirf link padhe jaate hain, account aur collection nahi. JSON chuno.
- Jawab me paanch sabse nayi cheezein aati hain. Poori list page pe hai.

Page (`/shelf`, file `shani/web/shelf.html`): "library kholo" bolne pe Shani ki apni window me khulta hai, login apne aap. Har shelf ka ek block hai, aur har cheez pe uska naam, account ya folder, save ki tareekh aur link. Upar khoj hai (naam, account ya link se) aur ye chunna ki cheez kahan se aayi. Kisi cheez ke saamne wale menu se uski shelf badal sakte ho. Page ke rang aur font HUD wale hi hain, par file alag hai, HUD ko nahi chheda. Page English me hai, isliye uspe likhe vaakya English me bhi chalte hain: "open the library", "update the library", "how do I get my Instagram file", "save this" aur link, "what is in my library". Jawab wo waise hi deti hai jaise tum usse baat karte ho.

Page khud khaali hai. List tumhare token ke saath aati hai aur sirf laptop pe ya Tailscale se. Reel ya bookmark ka naam page pe sirf text ki tarah rakha jaata hai, to usme likha code nahi chalta, aur link tabhi dabta hai jab wo http ya https ka ho.

Kahan rehta hai: `shani/data/library.db`, sirf laptop pe. Claude ke paas ise padhne ka koi tool nahi hai aur guard is file ka naam lene wali call rok deta hai. Jis jawab me koi saved cheez ho wo "Library:" se shuru hota hai, log me nahi likha jaata, aur use laptop ki apni awaaz padhti hai. Nayi file ki khabar me sirf ginti hoti hai. Reel ya bookmark ka naam kisi aur ka likha hua hai, isliye wo sirf dikhaya jaata hai aur uspe amal nahi hota. Wo koi link nahi kholti.
