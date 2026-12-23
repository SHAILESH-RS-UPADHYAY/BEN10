# Interview mail check

Har 15 minute Shani tumhare Gmail me naye job mail (interview, assessment, offer, recruiter) dekhti hai, har ek ki
jaanch karti hai, laptop ki screen pe dikhati hai aur phone pe Telegram ping bhejti hai. Raat (quiet hours) me sirf
jaanch hoti hai, khabar subah ke brief me.

## Jaanch kya hoti hai (`shani/mailcheck.py`)

1. **Gmail ki apni jaanch:** `Authentication-Results` header me SPF, DKIM, DMARC, aur DKIM ka domain From wale domain se milta hai ya nahi.
2. **Bhejne wala:** company ka apna domain, jaana-maana hiring system (Greenhouse, Lever, Ashby, Workday, Naukri, LinkedIn...),
   ya free mailbox (gmail.com, outlook.com) jo company hone ka daawa kare. Reply-To kisi aur domain pe ho to chetavni.
3. **Apply kiya tha?** Radar ke C2 Ops ki companies se milan.
4. **Scam ke nishaan:** fee/deposit maangna, WhatsApp/Telegram pe "HR", gift card/crypto, bina interview ke offer,
   Aadhaar/PAN/bank details, chhote (short) links.

Nateeja: **pakka** (sab nishaan sahi), **shak hai** (khud dekho), **fake lagta hai** (mat kholo), wajah ke saath.
Ye sirf nishaan milata hai, 100% saboot nahi. Phone call ki jaanch yahan nahi hoti.

## Setup (ek baar, free)

Bolo ya likho **"Gmail jodo"** (ya `python shani/keys.py gmail`). Google ka page khulta hai aur saath me ek chhoti window, jisme likha hai kya karna hai:
"Shani" naam se ek App password banao (16 akshar), window me Paste karo, Jodo dabao. Window pehle Gmail pe try karti hai, phir Windows Credential Manager me
rakhti hai. Password kisi chat, log ya file me nahi jaata. Page na khule to Google account me 2-Step Verification on karna hoga.

Restart ki zaroorat nahi. Pehli baar Shani sirf purane mail dekh ke yaad rakhti hai, kuch dikhati nahi. Uske baad naya mail aate hi screen pe aayega.

Mail check INBOX ko sirf read-only kholta hai: koi mail read mark, move ya delete nahi hota. Isi password se LinkedIn walon ke draft Gmail me bante hain
([OUTREACH.md](OUTREACH.md)). App password kabhi bhi Google ke usi page se hata sakte ho.
Gmail API ki jagah IMAP isliye, kyunki API ka "Testing" app har 7 din me link tod deta hai; app password nahi.

## Kahan dikhta hai

- Laptop ki screen pe chhota box, bina awaaz ke. Sunna ho to bolo "Hey Shani, koi interview mail aaya?"
- Telegram ping (Phase 4 wala bot).
- Subah ka brief: kal se kitne job mail, kis nateeje ke saath.
- HUD/phone se `GET /mail` (sirf laptop ya Tailscale), aur Shani se poocho "koi interview mail aaya?" (`mail_recent`).
- `python shani/chores.py run mail` turant ek baar.

## Personal vault (`shani/vault.py`)

"yaad rakhna ..." bologe to Shani wo baat vault me rakhti hai (FTS5 search). `pip install sqlcipher3-wheels` ho to file
SQLCipher se encrypted, key Credential Manager me. `python shani/vault.py status` batata hai encrypted hai ya nahi.
Sirf tumhare apne shabd jaate hain; mail ya web page ka text kabhi nahi. Yaad rakhna aur bhoolna guard se guzarta hai.
