# Signal verification (시그널 검증)

Goal: say honestly how a set of trade signals (a Telegram channel, the user's own bot, a spreadsheet) would have performed, with numbers a script computed.

## 1. Get the signals into a CSV
Columns: `time,symbol,side,entry,stop,tp1,tp2,tp3,leverage` (header required, tp2+ and leverage optional).
- From pasted text or screenshots: extract each signal yourself, one row each. Keep the time **when the signal was posted** (KST unless the source says otherwise). Never invent a stop or target: if a signal has none, list it as "unscorable" and leave it out.
- Entry: a number, a range `100-102` (midpoint, limit order) or `market` / empty (fills at the next candle open).
- Symbols: `BTC`, `BTCUSDT`, `BTC/USDT`, `BTC_USDT` → Gate.io USDT perpetual; `KRW-BTC` → Upbit spot.
- From the user's bot: read its log or DB export and map the fields; don't change the bot.
- Show the user the parsed table (or its first rows and a count) before scoring when the extraction needed judgement.

## 2. Score
```
python3 <skill-dir>/scripts/signals.py signals.csv --interval 1h [--be-after-tp1] [--expiry-h 24] [--max-h 168] [--fee 0.05] --out scored.csv
```
- Interval: `15m` or `1h` for scalps/intraday, `4h`/`1d` for swing signals. Finer = more accurate, more requests.
- Match the channel's own rules when it states them (moves stop to entry after TP1 → `--be-after-tp1`; "valid 12h" → `--expiry-h 12`).
- Gate.io needs host `api.gateio.ws`; if blocked, ask for it once, or use `--candles DIR` with CSVs (`ts|time,open,high,low,close`) the user provides.

## 3. Report (Korean, short)
- If the source already records its own results (a bot's trade log), compare per trade and explain every mismatch (exits the scorer doesn't model, fills it assumed) before trusting either.
- Headline: closed trades, win rate, total R, avg R, profit factor, max drawdown in R, TP1 hit rate, not-filled count. State the rules line the script prints.
- Best/worst symbols (BY SYMBOL), and the 3 worst trades.
- What the numbers do and don't show: sample size (< 30 closed trades = weak evidence), period covered, survivorship (deleted signals the channel no longer shows), stop-first assumption on ambiguous candles, fees/slippage, leverage only scales %.
- Never call a channel "profitable" from < 30 trades or from win rate alone; expectancy (avg R) and drawdown decide.
- Research only: don't place, copy or automate trades from the result.
