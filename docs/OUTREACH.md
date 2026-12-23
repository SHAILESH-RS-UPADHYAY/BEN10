# LinkedIn connections ko mail

Shani tumhare LinkedIn connections me se founder, tech lead aur hiring wale dhoondhti hai, internet pe unke kaam ke baare me padhti hai, aur har ek ke
liye mail ka draft tumhare Gmail ke Drafts me rakhti hai. Padhna, badalna aur bhejna tumhara kaam hai. Yahan se koi mail khud nahi jaata
(`shani/outreach.py`).

## Shuru kaise kare

Bolo ya likho: **"founders ko mail likho"**. Jo cheez kam hai uska page ya window khud khulta hai, aur ek step hote hi agla:

1. **LinkedIn ki list.** Page pe sirf "Connections" chuno, phir Request archive. LinkedIn aksar das pandrah minute me mail bhejta hai, kabhi ek do din bhi
   lag jaate hain. Us mail se file download karo. Downloads me aate hi Shani use padh leti hai. Naye connections jodne ho to baad me yahi dobara karo.
2. **Gmail.** App password wali window. Wahi password interview mail check bhi chalata hai.
3. **Hunter.** Muft key, card nahi lagta. Kabhi kabhi SMS wala code maangte hain.

Beech me chhod diya to wahi baat dobara bolo, jo step baaki hai wahi khulega. Pehle 5 draft bante hain, phir wo ruk jaati hai. Unhe padho. Theek lage to bolo
"drafts theek hain, roz banao": tab se Monday se Friday roz 3 naye. Jisne 5 din jawab nahi diya, uske liye usi mail ke neeche ek aur draft banta hai. Teesra nahi banta.

## Kya kya bol sakte ho

| Bolo | Hota kya hai |
|---|---|
| "connection dikhao" | taiyaar draft aur jawab, number ke saath |
| "connection 2 ke baare me batao" | mail ka text, aur wo page jahan se baat li |
| "connection 2 ka message copy karo" | jiska mail address nahi mila: message copy, LinkedIn profile khuli, tum paste karke bhejo |
| "connection 2 ko message bhej diya", "connection 2 hatao" | likh leti hai, ya use kabhi nahi likhti |
| "kitne mail bheje?" | ab tak ka hisaab |
| "mail banana band karo" | naye draft band |

Gmail me draft mita do to wo bhi "nahi chahiye" maana jaata hai. Jawab aate hi screen pe line aati hai, aur subah ke brief me bhi.

## Andar kya hota hai

- LinkedIn pe Shani kabhi nahi jaati. Wahan program se profile padhna mana hai aur account band ho sakta hai. List wahi file hai jo LinkedIn khud deta hai.
  20 Dec 2026 se usme sirf naam, link aur tareekh hoti hai ([LinkedIn ki help](https://www.linkedin.com/help/linkedin/answer/50191)).
- Role, company aur mail address Hunter batata hai, profile ke link se. Muft plan me mahine ke 50 credit hain aur ek insaan 0.2 ka, matlab kareeb 250 log
  ([Hunter API](https://hunter.io/api-documentation/v2)). Naye connections pehle. Jo na mile uska credit nahi kat-ta.
- Unke kaam ke page Claude dhoondhta hai aur Shani padhti hai, agar site ka robots.txt mana na kare. Mail jis baat pe tika hai wo us page pe shabd shabd likhi
  honi chahiye. Pakka na ho ki wahi insaan hai, to draft nahi banta.
- Likhte waqt Claude ke paas wo pages, tumhara resume aur portfolio hote hain, koi tool nahi. Koi page use behka bhi de to wo kuch khol ya bhej nahi sakta, aur us
  page ka link, mail address ya phone number draft me nahi aata.
- Draft pehle ek program jaanchta hai: naya number, naya naam, AI wale shabd, dash, lambai, doosra link. Phir ek alag Claude sakht editor ban ke padhta hai. Kuch
  mile to dobara likha jaata hai, 6 baar tak. Tab bhi saaf na ho to phenk diya jaata hai.
- Gmail me Shani naye draft daalti hai aur dekhti hai ki kya gaya aur kiska jawab aaya. Mitati, badalti ya bhejti kuch nahi.
- List aur draft `shani/data/people.db` me hain, isi laptop pe. Hunter ko profile link ka naam jaata hai, Claude ko naam, role, company aur page. Telegram juda ho to
  naye draft aur jawab ki khabar wahan bhi jaati hai. Jo Shani bolkar sunati hai wo Microsoft ki awaaz se banta hai.
- Kisi ne Hunter se apna data hatwaya ho to uska naam yahan se bhi hat jaata hai.

Har draft tumhare Claude account ki limit me se jaata hai, API ke daam me naapo to kareeb aadhe dollar jitna. Limit aa jaaye to agle ghante wahin se aage badhti hai.
