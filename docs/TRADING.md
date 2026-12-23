# Trading: sirf analysis, alerts aur paper

Shani kabhi asli order nahi lagati, kisi bhi raste se (Shailesh ka niyam). Guard `place_order`, `modify_order`,
`cancel_order` jaise har tool ko hamesha rokta hai, aur koi broker order ke liye juda hi nahi hai.

| Kya | Kaise |
|---|---|
| Quote + indicators | `market_quote`: price, 52 hafte high/low, SMA 20/50/200, RSI 14, 1m/3m/6m/1y return (Yahoo, thoda der se) |
| Backtest | `market_backtest(symbol, sma|rsi, years)`: agle din ke close pe trade, har side 0.1% kharcha, saath me buy-and-hold aur max drawdown. Purane data pe hai, guarantee nahi |
| Alerts | `alert_add("RELIANCE rsi < 30")`, `"TCS price > 4000"`, `"^NSEI change < -1.5"`, `"INFY sma50 cross_above sma200"`. Chore `market` NSE khula ho to har 15 min dekhta hai, har alert din me ek baar phone pe |
| Paper trading | `paper_trade`, `paper_portfolio`: ₹1,00,000 virtual. Har paper trade Shiori me note ban jata hai (journal) |
| Paper ke niyam | Kharidne se pehle stop aur ek line ki wajah deni hoti hai. Stop lagne pe account ka 1% se zyada nahi ja sakta, warna Shani batati hai ki kitne share ban sakte hain |
| Stop ki khabar | Koi paper holding apne stop pe ya neeche aaye to market ke time screen pe line aati hai, din me ek baar |
| Shaam ka hisaab | Monday se Friday 4 baje, ya "paper ka hisaab batao": account Nifty ke saath, aaj ke trade wajah ke saath, stop ke neeche rakhi holding, aur band trade R me (1R = jitna us trade pe daav pe tha) |
| Seedha sawaal | "Nifty ka haal", "sensex kitna hai", "bank nifty kahan hai", "aaj market kaisa raha", "TCS ka share price", "paper ka hisaab": bina Claude ke, lagbhag ek second me. Share ke liye NSE ka code aur saath me "share" ya "stock" bolo (TCS, HDFC bank). Jo code na mile wo sawaal pehle ki tarah Claude ko jaata hai |
| Kite (optional) | Zerodha ka hosted Kite MCP, read-only (holdings, positions, quotes). `setx SHANI_KITE 1`, server restart, phir Shani se "Kite login" bolo; link khol ke Zerodha me khud login karo |

Kite ka hosted server order wale tools deta hi nahi; fir bhi guard unhe NEVER maanta hai. SEBI ke 2026 niyam ke baad API se
asli order ke liye static IP chahiye, jo is setup me hai hi nahi.

Paper ke niyam isliye hain ki asli paisa lagne se pehle aadat ban jaye. Akele trade karne walon me zyadatar paisa khote hain: SEBI ke hisaab se FY26 me F&O ke 87.7% log
([Business Today](https://www.businesstoday.in/personal-finance/story/87-7-of-fo-traders-lost-money-in-fy26-despite-sebi-curbs-why-retail-investors-keep-losing-567419-2026-11-14)), aur Brazil ke ek study me 300 din tak
day trading karne walon me 97% ([Chague, De-Losso, Giovannetti](https://ideas.repec.org/p/fgv/eesptd/525.html)). Journal likhne se munafa badhta hai, iska koi pakka study nahi mila, sirf journal bechne walon ke apne number.
Isliye hisaab me 10 band trade se pehle ausat nahi dikhta, aur Shani koi tip nahi deti.

Vettly me market lessons/quiz plan me baaki hain (Vettly ke Brain Bento topics me "Market basics" topic bana ke Shani se padhwa sakte ho).
