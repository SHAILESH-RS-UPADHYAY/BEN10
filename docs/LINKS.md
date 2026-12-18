# Shani ke links: Radar, Shiori, Vettly

Shani in teeno apps se `shani/links.py` (MCP server "links") ke through baat karti hai. Har app ke secrets usi app ke
`.env.local` me ya Windows Credential Manager me rehte hain, is repo me kabhi nahi.

## Radar

| Tool | Kya karta hai |
|---|---|
| `radar_matches` | match, sabse achha score pehle (new, saved/Vault, applied) |
| `radar_needs_you` | aaj ki Zero-day queue me jo job tumhare liye ruki (NEEDS YOU) ya fail hui, wajah aur form link ke saath |
| `radar_today` | aaj ki Zero-day queue: kitni job, kis haal me, agli kaunsi (sirf token ke saath) |
| `radar_applications` | C2 Ops: tumhari applications aur unka stage |
| `radar_mark` | match ko Vault, applied, dismissed ya wapas new me; applied pe Shiori me company bhi likhti hai |

Apply Shani khud nahi karti. Form Radar extension bharta hai; captcha, consent, self-ID, work authorization/sponsorship,
terms aur age wale box tumhare hain. Video ya login/sign-up maangne wali job skip.

### Service key hatana (personal token)

Abhi `links.py` Radar ke Supabase se `radar/.env.local` ki service-role key se baat karta hai (har query tumhare user id
pe band). Behtar raasta: Radar ka apna `/api/shani` route, jo sirf ek personal token maanta hai. Iske liye Radar me ek
chhota commit chahiye (naya route + `src/lib/shani-token.ts` + test). Wo patch tayyar hai, push abhi nahi hua.

Jab Radar me wo route live ho:

1. Laptop pe token banao:
   `python -c "import secrets,hashlib; t=secrets.token_urlsafe(32); print('token:', t); print('sha256:', hashlib.sha256(t.encode()).hexdigest())"`
2. Radar ke server env me `SHANI_TOKEN_SHA256=<sha256>` aur `SHANI_USER_ID=<tumhara Clerk user id>`, phir restart.
3. Laptop pe Credential Manager me:
   ```powershell
   python -c "import keyring; keyring.set_password('shani', 'RADAR_URL', 'https://radar-jobs.tech')"
   python -c "import keyring; keyring.set_password('shani', 'RADAR_SHANI_TOKEN', input('token: '))"
   ```
4. Bas. `links.py` khud token wala raasta lega; dono secrets na hon to purana raasta.

## Shiori

`shiori_add` (learned, money, journal, company...), `shiori_task` (priority 1 must / 2 should / 3 could, `today=True` se
aaj ke stack me), `shiori_tasks_today` (aaj ka stack, aaj ki ya nikli date, p1 pehle; subah ka brief bhi yahi niyam),
`shiori_day`. Sign-in ek baar `shiori_login` se (email pe code).

## Vettly

`vettly_prep_for_job` Radar ki job ko Vettly ka target banata hai, phir Vettly se ek technical aur ek behavioral sawaal
jawab ke saath likhwata hai (Vettly ke naye `/prepare/single` route se; purana `/prepare` ab nahi hai). `vettly_question`
practice ke liye ek naya sawaal. `vettly_topics` tumhare Brain Bento lessons. Vettly ka backend band ho to `links.py`
use khud start karta hai.

## Guard

Saare padhne wale tools hare hain. `radar_mark`, `shiori_login`, `vettly_prep_for_job` peele. Radar ke tool scraped job
posts laate hain, isliye unke baad session "tainted" maana jata hai (peela kaam PIN maangta hai).
