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
