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
| `agent laptop_care` | disk, temp, purane downloads, startup apps, updates (sirf report; poora laptop, isliye sirf laptop/Tailscale se) |

Apna template: `shani/agents/` me ek `.toml` (name, description, mode, prompt me `{input}`). Chore se bhi:
`python shani/chores.py add review "daily 21:00" ask "agent:daily_review"`. `GET /agents` list deta hai.
Templates aur `.claude/skills` me likhna guard ke liye laal hai, taaki koi web page chupke se naya kaam na bo sake.

## 3. Skills import (`shani/skills.py`)

Bahar ki Claude skills seedha Shani me: `python shani/skills.py add anthropics/skills/skills/pdf` (GitHub folder) ya laptop ka folder.
Projects folder ke `.claude/skills/` me jaati hain, jahan Shani ka Claude Code session unhe dhoondhta hai. Pehle jaanch: name/description,
prompt injection, risky commands (curl | sh, rm -rf, iex, base64, Defender band). Kuch mila to rukta hai (`--force` sirf padhne ke baad).
`scripts/` tabhi aate hain jab `--with-scripts` do. Ye sirf tum command line se karte ho, Shani khud nahi.
