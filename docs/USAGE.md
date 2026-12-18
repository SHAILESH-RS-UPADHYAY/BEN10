# Claude usage, har account ka

Har account ka alag Claude Code config folder (`CLAUDE_CONFIG_DIR`), taaki login, history aur limit kabhi na milein.
Company account alag dikhta hai aur tumhare personal total me kabhi nahi judta. Shani account khud kabhi switch nahi karti
(terms ka risk); sirf batati hai kis account me jagah hai.

## Setup (har account ke liye ek baar)

```powershell
python shani\usage.py add pro1 C:\Users\DELL\.claude-pro1
python shani\usage.py add pro2 C:\Users\DELL\.claude-pro2
python shani\usage.py add work C:\Users\DELL\.claude-work --company
python shani\usage.py install pro1          # us account ki settings.json me Shani ki status line (pehle se ho to nahi chhedti)
powershell -File shani\tasks\claude-as.ps1 pro1   # us account se Claude Code; pehli baar andar /login
```

Jo account abhi `~\.claude` pe hai use bhi jod sakte ho: `python shani\usage.py add main C:\Users\DELL\.claude`.

## Kya milta hai

- Status line me: `pro1 · 5h 23% (reset 14:30) · 7d 41% · ctx 12%` (Claude Code khud har jawab pe ye number deta hai, Pro/Max/Ultra pe).
- `python shani\usage.py show`: saare accounts, 5 ghante aur hafte ki limit, aaj ke tokens.
- `python shani\usage.py days pro1 7`: pichhle 7 din ke tokens (transcripts se, jaise ccusage).
- Chore `usage` har 30 min: koi personal account 85% paar kare to ek ping, saath me kis account me jagah hai.
- Subah ke brief me hafte ka use. HUD/phone ke liye `GET /usage`. Shani se poocho "Claude kitna bacha hai?" (`claude_usage`).

Number tab update hote hain jab us account se Claude Code chalta hai (status line wahi likhti hai). Claude Desktop ya
claude.ai ka use bhi usi limit me ginta hai, par uska number tab dikhega jab agli baar Claude Code chalega.
