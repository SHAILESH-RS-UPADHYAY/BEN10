# Awaaz: "Hey Jarvis"

Do tareeke, dono free:

1. **HUD (browser/app):** reactor dabao, phir "Shani ..." bolo. Ab jawab `/ask/stream` se shabd-shabd aata hai aur pehla
   poora vaakya bante hi bolna shuru ho jata hai (pehle poore jawab ka intezaar hota tha). Purana server ho to apne aap `/ask`.
2. **Laptop pe bina kuch khole (`shani/voice.py`):** "Hey Jarvis" bolo, beep ke baad command. Jawab vaakya-vaakya bolti hai.

## Laptop voice setup

```powershell
pip install -r shani\requirements-voice.txt
python shani\voice.py --test        # ek command, bina wake word: mic aur awaaz check
python shani\voice.py               # background me sunna
powershell -ExecutionPolicy Bypass -File shani\tasks\autostart.ps1 -Voice   # login pe apne aap
```

| Hissa | Kya | Licence / kharcha |
|---|---|---|
| Wake word | openWakeWord, ready model "hey jarvis" | code Apache-2.0; ready models CC BY-NC-SA (personal use theek) |
| Sunna | faster-whisper `small` CPU int8 (`SHANI_WHISPER=medium` se Hinglish behtar, thoda dheema) | MIT, local |
| Bolna | Microsoft ki Hindi voice Swara, edge-tts se (`SHANI_VOICE`, default `hi-IN-SwaraNeural`) | free, bina key; internet chahiye aur bola hua text Microsoft ko jata hai |
| Offline | Windows ki apni voice (`speak.py`) | built-in |

"Hey Shani" ka apna model openWakeWord ke training notebook se banta hai (ek baar, free, Colab); bana ke
`setx SHANI_WAKE_MODEL C:\path\hey_shani.onnx`. Galti se jaagti ho to `setx SHANI_WAKE_THRESHOLD 0.6`.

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
| "सुबह 7 बजे का अलार्म लगाओ" | ghanti ke saath 45 second tak bolti hai. "stop" ya "alarm band karo" se chup |

Vaakya me kuch aur bhi ho ("GitHub ke issues dikhao", "mere tasks dikhao") to wo dimaag ko jaata hai. "Roz 8 baje", "somvaar ko" aur
"alarm cancel karo" bhi dimaag hi karta hai. Laptop band ho ya so raha ho to alarm nahi bajega; jaagte hi bolegi (12 ghante ke andar).

23 Dec 2026 ko 40 commands banayi hui awaaz se asli Chrome ko sunaye. Pehle ek bhi seedha nahi chalta tha, kyunki Chrome Hindi lipi me likhta hai aur
rules Roman me the. Ab jo is table ke kaam the wo saare chalte hain. Chrome ne teen naam galat sune: "Shiori" ko "चोरी" (iski jagah
"डायरी खोलो" bolo), "saved reels" ko "सैलरी", aur "mail aaye" ko "महिलाएं".

## Awaaz: Swara har jagah

HUD aur `voice.py` dono ab ek hi awaaz bolte hain. HUD har vaakya `/speak` se mp3 mangata hai, isliye Chrome me bhi wahi awaaz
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

Job mail ki baat Microsoft ko nahi jati: wo line Windows ki apni voice padhti hai.

Kisi asli insaan ki awaaz ki copy tabhi banegi jab usne khud haan kaha ho aur clip isi kaam ke liye record kiya ho.

Sab command laptop ke apne server pe jaate hain (localhost = full mode, guard ke saath). "stop / ruko / bas" akela bolo to kuch nahi bhejti.

Check jo laptop pe karna hai: ek ghante me galti se kitni baar jaagi, aur 20 Hinglish vaakya me kitne sahi sune.
