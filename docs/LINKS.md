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
| `radar_mark` | match ko Vault, dismissed ya wapas new me. Applied RADAR khud likhta hai jab form jaata hai; kahin aur apply kiya ho to Shani use Shiori me likhti hai |

Apply Shani khud nahi karti. Form Radar extension bharta hai; captcha, consent, self-ID, work authorization/sponsorship,
terms aur age wale box tumhare hain. Video ya login/sign-up maangne wali job skip.

### Service key hatana (personal token)

Pehle `links.py` Radar ke Supabase se `radar/.env.local` ki service-role key se baat karta hai (har query tumhare user id
pe band). Behtar raasta: Radar ka apna `/api/shani` route, jo sirf ek personal token maanta hai. Ye Radar me naya route
(`src/app/api/shani/route.ts` + `src/lib/shani-token.ts` + test) hai.

Route Radar ke main pe hai (commit c0ca6d8, 19 Dec) aur Oracle server pe deploy ho chuka hai (`Deploy to Oracle` workflow khud pull,
build aur `pm2 restart` karta hai). Token set hone tak wo har request ko 401 deta hai. Chalu karne ke 3 step:

1. Laptop (PowerShell) pe token banao; token kisi ko mat dikhao, sha256 server pe jayega:
   ```powershell
   python -c "import secrets,hashlib; t=secrets.token_urlsafe(32); print('token:', t); print('sha256:', hashlib.sha256(t.encode()).hexdigest())"
   ```
2. Oracle server pe (SSH), apna Clerk user id daal ke (Clerk dashboard > Users me `user_...`, ya Supabase `user_profiles.id`):
   ```bash
   cd /home/ubuntu/apps/radar
   printf '\nSHANI_TOKEN_SHA256=<sha256>\nSHANI_USER_ID=<user_...>\n' >> .env.production
   pm2 restart radar --update-env
   ```
3. Laptop pe Credential Manager me:
   ```powershell
   python -c "import keyring; keyring.set_password('shani', 'RADAR_URL', 'https://radar-jobs.tech')"
   python -c "import keyring; keyring.set_password('shani', 'RADAR_SHANI_TOKEN', input('token: '))"
   ```

Check: `python shani/doctor.py` me "Radar route" theek dikhe to ho gaya.

Clerk ki id badli ho (jaise 20 Dec ko dev se production) to token sahi hote hue bhi us account me 0 job milti hain. Shani tab
"0 apply" nahi bolti, saaf batati hai. Theek karne ke liye server pe nayi id daalo:

```bash
cd /home/ubuntu/apps/radar && sed -i 's/^SHANI_USER_ID=.*/SHANI_USER_ID=<user_...>/' .env.production && pm2 restart radar --update-env
```

Iske baad `links.py` khud token wala raasta leta hai; dono secrets na hon to purana service key wala.

## Shiori

`shiori_add` (learned, money, journal, company...), `shiori_task` (priority 1 must / 2 should / 3 could, `today=True` se
aaj ke stack me), `shiori_tasks_today` (aaj ka stack, aaj ki ya nikli date, p1 pehle; subah ka brief bhi yahi niyam),
`shiori_day`.

Sign-in ek baar. Shani ki window me likho `shiori login`, phir apna Shiori wala email. Mail me 6 ank ka code aata hai, use likho:
`shiori code 123456`. Email aur code Claude tak nahi jaate, log me bhi nahi.

"Gym gaya", "Razorpay me apply kiya" jaisi roz ki baatein Shani laptop pe hi likhti hai aur khud Shiori me daal deti hai (`shani/daylog.py`, `docs/EXTRAS.md`). Sign-in se pehle
jo likha wo bhi sign-in ke baad chala jaata hai.

## Vettly

`vettly_prep_for_job` Radar ki job ko Vettly ka target banata hai, phir Vettly se ek technical aur ek behavioral sawaal
jawab ke saath likhwata hai (Vettly ke naye `/prepare/single` route se; purana `/prepare` ab nahi hai). `vettly_question`
practice ke liye ek naya sawaal. `vettly_topics` tumhare Brain Bento lessons. Vettly ka backend band ho to `links.py`
use khud start karta hai.

## Guard

Saare padhne wale tools hare hain. `radar_mark`, `shiori_login`, `vettly_prep_for_job` peele. Radar ke tool scraped job
posts laate hain, isliye unke baad session "tainted" maana jata hai (peela kaam PIN maangta hai).
