# Trading: sirf analysis, alerts aur paper

Shani kabhi asli order nahi lagati, kisi bhi raste se (Shailesh ka niyam). Guard `place_order`, `modify_order`,
`cancel_order` jaise har tool ko hamesha rokta hai, aur koi broker order ke liye juda hi nahi hai.

| Kya | Kaise |
|---|---|
| Quote + indicators | `market_quote`: price, 52 hafte high/low, SMA 20/50/200, RSI 14, 1m/3m/6m/1y return (Yahoo, thoda der se) |
| Backtest | `market_backtest(symbol, sma|rsi, years)`: agle din ke close pe trade, har side 0.1% kharcha, saath me buy-and-hold aur max drawdown. Purane data pe hai, guarantee nahi |
| Alerts | `alert_add("RELIANCE rsi < 30")`, `"TCS price > 4000"`, `"^NSEI change < -1.5"`, `"INFY sma50 cross_above sma200"`. Chore `market` NSE khula ho to har 15 min dekhta hai, har alert din me ek baar phone pe |
| Paper trading | `paper_trade`, `paper_portfolio`: ₹1,00,000 virtual. Har paper trade Shiori me note ban jata hai (journal) |
| Kite (optional) | Zerodha ka hosted Kite MCP, read-only (holdings, positions, quotes). `setx SHANI_KITE 1`, server restart, phir Shani se "Kite login" bolo; link khol ke Zerodha me khud login karo |

Kite ka hosted server order wale tools deta hi nahi; fir bhi guard unhe NEVER maanta hai. SEBI ke 2026 niyam ke baad API se
asli order ke liye static IP chahiye, jo is setup me hai hi nahi.

Vettly me market lessons/quiz plan me baaki hain (Vettly ke Brain Bento topics me "Market basics" topic bana ke Shani se padhwa sakte ho).
