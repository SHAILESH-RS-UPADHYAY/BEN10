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
| Bolna | Edge neural voice via edge-tts (`SHANI_VOICE`, default `en-IN-NeerjaNeural`; Hindi ke liye `hi-IN-SwaraNeural`) | free, internet chahiye |
| Offline | Windows ki apni voice (`speak.py`) | built-in |

"Hey Shani" ka apna model openWakeWord ke training notebook se banta hai (ek baar, free, Colab); bana ke
`setx SHANI_WAKE_MODEL C:\path\hey_shani.onnx`. Galti se jaagti ho to `setx SHANI_WAKE_THRESHOLD 0.6`.

Sab command laptop ke apne server pe jaate hain (localhost = full mode, guard ke saath). "stop / ruko / bas" akela bolo to kuch nahi bhejti.

Check jo laptop pe karna hai: ek ghante me galti se kitni baar jaagi, aur 20 Hinglish vaakya me kitne sahi sune.
