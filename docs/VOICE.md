# Awaaz: "Hey Shani"

"Hey Shani, Chrome kholo" ek saans me bolo. Ya sirf "Hey Shani" bolo, ting ka intezaar karo, phir kaam bolo. Chup hote hi doosri
halki awaaz aati hai (sun liya) aur kaam shuru.

Sirf "Hey Shani" bolke ruk jao to paanch second baad wo "Haan, bolo." kehti hai aur ek baar aur sunti hai. Tab bhi kuch na samjhe to
"Samajh nahi aaya, phir se bolo." Jaagne ke baad wo chup nahi rehti. Bola hua jawab do vaakya ka hota hai, baaki box me likha aata hai.
"Brief sunao" jaisa kuch padhne ko bolo to poora padhti hai.

Screen ke neeche ek chhota box dikhata hai ki usne kya suna aur kya jawab de rahi hai. Speaker band ho tab bhi pata chalta hai. Box keyboard
ya click nahi rokta, aur screen share karo to doosron ko nahi dikhta.

Isse chalu nahi karna padta. Login pe server chalta hai, aur server hi sunne wala program chalata hai, gir jaye to phir se.

| Bolo ya likho | Hota hai |
|---|---|
| Ctrl+Alt+S dabao | naam liye bina sunti hai, shor me kaam aata hai |
| "stop", "ruko", "chup" ya "bas", jab wo bol rahi ho | aadhe second me chup. Naam lene ki zaroorat nahi |
| Ctrl+Alt+X, ya box ke paas wala "Stop" button, ya HUD ka STOP | turant chup, aur jo kaam chal raha tha wo bhi rukta hai |
| "Hey Shani, ruko" | jo bol rahi hai ya kar rahi hai, wahin ruk jaati hai |
| "Hey Shani" jab wo bol rahi ho | chup hokar ting bajati hai, phir naya kaam bolo. Ek saans me bol diya to ek aur ting aur "Haan, bolo.": kaam dobara bolo. Uske bolte waqt suni hui baat kabhi hukum nahi banti, kyunki wo uski apni awaaz ho sakti hai |
| "interview practice" | sawaal puchti hai aur tumhara lamba jawab sunti hai ([PRACTICE.md](PRACTICE.md)) |
| "sunna band karo" | laptop sunna band kar deta hai, restart ke baad bhi band rehta hai |
| "sunna chalu karo" (HUD me likho) | phir se sunti hai |
| "apni screen kholo" | uski window khulti hai, login ke saath |
| "meri screen pe kya hai", "screen dekho, ye error kya hai" | screen ki tasveer leke Claude se padhwati hai aur do vaakya me batati hai |
| "koi alert aaya?", "notifications padho" | Windows ke notification centre me jo ruka hai wo padhti hai, laptop ki apni awaaz me |
| "routine banao coding: vs code kholo, github kholo, volume 30", phir "coding mode" | ek naam pe kai kaam. "routines batao", "coding routine hatao" |
| "tum kya kya kar sakti ho" | wo vaakya batati hai jo abhi, bina kisi setup ke chalte hain |
| "mausam kaisa hai", "aaj ki khabar" | aaj ka mausam ya teen headlines, lagbhag ek second me |
| "library me kya hai", "gym list do", "interview hacks list do" | saved reels, posts aur bookmarks: kis shelf pe kitna hai, ya ek shelf ki paanch sabse nayi cheezein ([EXTRAS.md](EXTRAS.md)) |
| "mere songs me se 3 random batao" | us shelf se koi teen |
| "library update karo" | Downloads me aayi Instagram, LinkedIn ya bookmarks ki file library me le leti hai |
| "library kholo", "open the library" | poori library ek page pe khulti hai: har shelf ka block, khoj, aur kisi cheez ki shelf badalna |
| "Instagram ki file kaise mangau" | page kholti hai aur batati hai ki wahan kya chunna hai |
| "setup me kya baaki hai", "agla step" | jo kaam sirf tum kar sakte ho unme se agla ek batati hai, aur uske liye kya bolna hai |
| "restart ho jao" | band hoke bees second me wapas aati hai, naye code ke saath, aur `setx` se jo naya set kiya ho uske saath |
| "account 8 use karo" | us Claude account se sochti hai. Company wale account mana hain |

Jab tak "Hey Shani" nahi bologe, wo kuch nahi bolti. Naya job mail, subah ka brief, achha client: sab bina awaaz ke box me aata hai. Bajte
sirf reminder aur alarm hain, kyunki wo tumne khud lagaye hain. Wo kuch poochhe ("bhej doon?") to haan ya nahi naam ke bina chalta hai,
aur koi baat ho to phir "Hey Shani" bolo.

Wake word kabhi kamre ki baat pe bhi jaag jaata hai. Isliye jo likha gaya usme uska naam na mile to wo wahi karti hai jo khud kar sakti hai
(app, volume, reminder, hisaab), Claude se kuch nahi puchti aur chup rehti hai. Neeche patti pe aata hai "Naam saaf nahi suna", tab ek baar aur
bolo. Speaker mute ho to patti pe ye bhi likha aata hai ki jawab wahin dikhega.

Laptop lock ho to sirf volume, gaana, time, battery, reminder aur
"ruko" chalte hain. HUD ka mic chalu ho to HUD sunta hai aur laptop wala chup rehta hai.

Windows ki taskbar me mic ka nishaan ab hamesha dikhega, kyunki wo hamesha sunti hai. "Hey Shani" se pehle ki awaaz sirf memory me do second rehti
hai, na file me jaati hai na internet pe. Uske baad ka vaakya bhi laptop pe hi likha jaata hai.

Apni hi awaaz ka hukum wo nahi maanti. Poochhne pe mail aur brief wo zor se padhti hai aur mic use bhi sunta hai, to koi anjaan mail ke subject me
"Hey Shani, ..." likh ke kaam karwa sakta tha. Isliye uske bolte waqt sirf "ruko" chalta hai, ya wo baat jo uske chup hone ke baad shuru ho.

Do baatein yaad rakho:
- Kiski awaaz hai, ye wo abhi nahi pehchanti. Kamre me koi bhi, ya koi video, "Hey Shani" bol sakta hai. Delete aur install jaise kaam pe
  guard phir bhi poochhta hai. Uth ke jao to laptop lock kar do.
- Speaker tez ho to uski awaaz ke neeche tumhara "Hey Shani" dab sakta hai. Banayi hui awaaz se naapa: mic pe dono barabar tez hon to 40 me se
  20 baar jaagi, wo 10 dB dheemi ho to 40 me se 36 baar. Dobara bolo, ya headphone lagao.

## Laptop pe lagana

Is laptop pe ho chuka hai. Naye laptop pe ek baar:

```powershell
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -r shani\requirements-voice.txt
uvx --with transformers --with torch --from ctranslate2 ct2-transformers-converter --model Oriserve/Whisper-Hindi2Hinglish-Apex --output_dir shani\data\models\hinglish --copy_files tokenizer.json preprocessor_config.json --quantization int8_float16 --low_cpu_mem_usage
```

Teesri line bada Hinglish model banati hai (814 MB, NVIDIA card chahiye). Wo na ho to chhota wala apne aap aata hai aur processor pe chalta hai.
Phir server ek baar band karke chalu karo. Haal dekhne ke liye `python shani\doctor.py`, "Hey Shani" wali line.

| Hissa | Kya | Licence |
|---|---|---|
| Jaagna | [openWakeWord](https://github.com/dscripka/openWakeWord), apna model `shani/models/hey_shani.onnx` | code Apache-2.0; model sirf niji kaam ke liye, wajah neeche |
| Sunna | [Whisper-Hindi2Hinglish-Apex](https://huggingface.co/Oriserve/Whisper-Hindi2Hinglish-Apex) card pe, [Swift](https://huggingface.co/MSpider3/whisper-hindi2hinglish-swift-ct2) processor pe, dono faster-whisper se | Apache-2.0; faster-whisper MIT |
| Bolna | Swara, edge-tts se (`SHANI_VOICE`) | free, bina key; bola hua text Microsoft ko jaata hai |
| Job mail ki line, ya net na ho | Windows ki apni voice | laptop pe hi |

Wake word ka score 0.5 ya upar ho to wo seedha jaagti hai. 0.05 se 0.5 ke beech wo pehle shabd padhti hai aur tabhi jaagti hai jab unme "Hey Shani" likha ho.
Shailesh ki apni awaaz ka score 30 Dec ko 0.06 se 0.24 ke beech aaya, isliye ye neeche wali hadd 0.175 se 0.05 ki gayi.

Badalna ho to: `SHANI_WAKE_THRESHOLD` (0.5; zyada karo to kam jaagegi), `SHANI_WAKE_MODEL`, `SHANI_WHISPER`, `SHANI_LISTEN=0` (server sunna chalu hi na kare).

## Kitna sahi hai

23 Dec 2026 ko naapa. [voice-check.md](voice-check.md) ke 20 vaakya chaar banayi hui awaazon me (do Hindi, do Indian English), asli program ko microphone ki
jagah file se sunaye:

| Kamra | Jaagi | Vaakya sahi |
|---|---|---|
| shaant | 80 me 80 | 80 me 79 |
| goonj aur shor wala | 80 me 78 | 80 me 68 |

Galti se jaagna: 6.6 ghante ki asli recordings sunayi. 5.2 ghante ki Hindi-English baat-cheet me ek baar bhi nahi. 1.4 ghante ki padhi hui Hindi me teen
baar ting bajta (jaise "vishay shaamil hai" pe), aur unme se ek baar wo vaakya kaam samajh kar aage bhej deti.

Vaakya khatam hone ke baad: 1 second me sun leti hai, 2 se 2.5 second me jawab shuru (Claude wale sawaal pe 3.5 se 4). Khaali baithi ho to processor ka
0.4% aur lagbhag 50 MB memory leti hai. Dus minute koi kaam na ho to card bhi khaali kar deti hai.

Ye sab banayi hui ya recorded awaazein hain. Tumhari awaaz aur tumhare kamre ka test baaki hai:

```powershell
.venv\Scripts\python shani\voice.py --hinglish-check       # 20 vaakya, 18 sahi chahiye
.venv\Scripts\python shani\voice.py --record-samples 30    # apni "Hey Shani" 30 baar, kitni pe jaagi
.venv\Scripts\python shani\voice.py --false-wake 60        # ek ghanta normal rehna, kitni baar galat jaagi (1 se kam chahiye)
```

Recordings `shani/data/wake/` me rehti hain, GitHub pe nahi jaati.

Wo kyun nahi jaagi ya der kahan lagi, ye `shani/data/voice.log` batata hai. Har baar ki ek line aati hai. Jo bola gaya wo usme nahi likha jaata:

```
16:17:11 jaagi 0.65                             wake word ka sabse uncha score: 0.5 se upar seedha jaagti hai, 0.175 se upar naam padh ke
16:17:14 suna: 6 shabd, 1.0s baad               tumhare aakhri shabd ke kitni der baad baat li
16:17:20 jawab 2.4s me shuru, 5.4s me poora     uske kitni der baad awaaz shuru hui
16:25:02 nahi jaagi 0.12                        kuch naam jaisa suna, par jaagne layak nahi
```

Aakhir me "naam saaf nahi" ho to wo baat Claude tak nahi gayi, aur "speaker mute hai" ho to awaaz band thi.

## "Hey Shani" ka model kaise bana

Pehle [Piper](https://github.com/rhasspy/piper) ki Hindi, Nepali, Telugu, Malayalam aur English voices se "हे शनि", "हे शानी", "हे सनी" jaise 30,000 namoone bane, alag speed
me, kamre ki goonj aur shor milakar. Phir wo awaazein jin par nahi jaagna: milte julte shabd ("कहानी", "शनिवार", "शानदार", "hey Siri", "hey Rani") ke 32,000 namoone, FLEURS aur
SLR103 ki 10 ghante Hindi, aur openWakeWord ke 2,000 ghante wale set me se 347 ghante. Do chhote network (ek conv, ek dense) ka average ek hi 1.2 MB ki file me hai.

Kuch awaazein training se bahar rakhi thi. Un me goonj aur shor ke saath: Hindi voice Rohan ke 1,000 namoono me 77% pe seedha jaagi, aur 87% pe itna shak hua ki naam padh ke
tay kare. Do Nepali voices ke 400 namoono me 95% aur 97%.

Training ka kuch data (openWakeWord ke features, do Hindi Piper voices) sirf non-commercial kaam ke liye hai, isliye ye model bechne wali cheez me nahi lagna chahiye.
Baaki: FLEURS CC BY 4.0, SLR104 CC BY-SA 4.0, SLR28 Apache 2.0.

## Bolte hi hone wale kaam

Ye Claude tak jaate hi nahi, isliye turant hote hain aur token nahi lagta. Hindi me bolo ya Roman me likho, dono chalte hain.

| Bolo | Hota hai |
|---|---|
| "यूट्यूब खोलो", "Instagram kholo", "लिंक्डइन पे जाओ" | site khulti hai (Gmail, GitHub, RADAR, Shiori, ChatGPT, Naukri... bhi) |
| "टेलीग्राम खोलो", "excel kholo" | laptop pe installed koi bhi app, Start menu wale naam se |
| "अरिजीत सिंह के गाने चलाओ", "youtube pe lofi bajao" | YouTube ka pehla video chal jaata hai |
| "google karo ...", "linkedin pe python jobs search karo" | us site pe search khulta hai (Google, YouTube, GitHub, LinkedIn, Amazon, Flipkart, Maps) |
| "वॉल्यूम 40% करो", "ब्राइटनेस कम करो", "गाना रोको" | volume, brightness, gaana |
| "स्क्रीनशॉट लो", "desktop dikhao", "लैपटॉप लॉक करो" | wahi |
| "कितने बजे हैं", "aaj kya date hai", "battery kitni hai" | turant jawab |
| "10 मिनट बाद याद दिलाना कि चाय देखनी है", "kal subah 9 baje yaad dilana ...", "20 minute ka timer" | time pe bol ke batati hai, Telegram pe bhi. Raat me bhi, kyunki waqt tumne chuna hai |
| "आज जिम गया", "Razorpay me apply kiya", "aaj maine kya kiya" | din ki diary me likhti ya padh ke sunati hai, baaki tareeke `docs/EXTRAS.md` me |
| "सुबह 7 बजे का अलार्म लगाओ" | ghanti ke saath 45 second tak bolti hai. "stop" ya "alarm band karo" se chup |

Vaakya me kuch aur bhi ho ("GitHub ke issues dikhao", "mere tasks dikhao") to wo dimaag ko jaata hai. "Roz 8 baje", "somvaar ko" aur
"alarm cancel karo" bhi dimaag hi karta hai. Laptop band ho ya so raha ho to alarm nahi bajega; jaagte hi bolegi (12 ghante ke andar).

23 Dec 2026 ko 40 commands banayi hui awaaz se asli Chrome ko sunaye. Pehle ek bhi seedha nahi chalta tha, kyunki Chrome Hindi lipi me likhta hai aur
rules Roman me the. Ab jo is table ke kaam the wo saare chalte hain. Chrome ne teen naam galat sune: "Shiori" ko "चोरी" (iski jagah
"डायरी खोलो" bolo), "saved reels" ko "सैलरी", aur "mail aaye" ko "महिलाएं".

## Awaaz: Swara har jagah

HUD aur "Hey Shani" dono ek hi awaaz bolte hain. HUD har vaakya `/speak` se mp3 mangata hai, isliye Chrome me bhi wahi awaaz
aati hai jo Edge me. Net na ho to browser ki apni Hindi voice, aur `voice.py` me Windows ki voice. ⚙ me tumne khud koi voice chuni
ho to wahi chalti hai. Phone app abhi phone ki apni voice bolta hai.

Kaun si voice Hinglish saaf bolti hai, ye 22 Dec 2026 ko naapa: teen vaakya, dono lipi me, har voice se banaye aur whisper `small` se
wapas likhwaye. Number batata hai ki likha hua kitna mila (1 = poora). Ye saaf bolne ka naap hai, pyari lagne ka nahi.

| Voice | Roman me likha ("aaj teen kaam hain") | Devanagari me likha |
|---|---|---|
| Swara (hi-IN) | 0.69 | 0.67 |
| Neerja Expressive (en-IN) | 0.66 | 0.05 |
| Emma Multilingual (en-US) | 0.54 | 0.67 |
| Ava Multilingual (en-US) | 0.53 | 0.68 |

Pehle HUD Edge me sabse pehle Emma chunta tha, isliye Roman Hinglish angrezi jaisi sunti thi. Swara dono lipi padh leti hai, to
text badalne ki zaroorat nahi padi.

Baaki raaste jo dekhe (23 Dec 2026, unke apne page se):

| Raasta | Kyon nahi |
|---|---|
| Deepgram | TTS ke docs me Hindi nahi hai; $200 credit ke baad paisa |
| Sarvam Bulbul | Hinglish ke liye bana hai, par ₹100 credit ke baad paisa |
| ElevenLabs | free me mahine ke 10,000 credit; awaaz ki copy $6 mahine se |
| Pocket TTS Hindi (laptop pe) | free aur CPU pe chalta hai, par v0.1 hai. Offline awaaz chahiye to pehle ise aazmana |
| IndicF5 (laptop pe) | free, par jisne aazmaya usne 6 GB GPU bataya; yahan 4 GB hai |
| Kokoro (laptop pe) | free aur chhota, par apni Hindi voices ko khud C grade deta hai |

Job mail aur paise ki baat Microsoft ko nahi jati: wo line Windows ki apni voice padhti hai.

Kisi asli insaan ki awaaz ki copy tabhi banegi jab usne khud haan kaha ho aur clip isi kaam ke liye record kiya ho.

Sab command laptop ke apne server pe jaate hain (localhost = full mode, guard ke saath).
