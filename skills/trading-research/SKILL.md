---
name: trading-research
description: "Stocks (KR/US), crypto and trading research: prices, technicals, DCF, earnings, risk, portfolio, signal scoring, with sources. Research only, never trades. 주식/코인/트레이딩/시그널 검증."
---

# Trading Research (adapted from TauricResearch/TradingAgents, Apache-2.0)

Research and answer; never place orders or touch exchange/broker accounts. The user decides.

## 1. Pick the method, then read only that file

| Question | Read `references/skills/…` |
|---|---|
| "Analyze X", a view / rating / buy-sell opinion | `full-analysis.md` (pulls in the others) |
| What is this company, quick overview | `company-snapshot.md` |
| Before / after earnings | `earnings-preview.md` / `earnings-review.md` |
| A filing (10-K/Q, 8-K, DART 사업보고서·분기보고서·공시) | `filing-review.md` |
| What is it worth | `dcf-valuation.md`, `relative-valuation.md` |
| Bull/base/bear range | `scenario-analysis.md` |
| Chart, trend, RSI/MACD, support/resistance | `technical-analysis.md` |
| Compare performance of several tickers | `performance-comparison.md` |
| Sector / market today / macro | `sector-review.md`, `market-brief.md`, `macro-outlook.md` |
| Portfolio / position risk / test a thesis | `portfolio-review.md`, `risk-assessment.md`, `thesis-review.md` |
| Did these trading signals work? 시그널 검증·승률·채점 (a channel, a bot, a CSV) | `references/signals.md` (one level up, not in `skills/`) |

Specialist roles (`references/agents/equity|macro|quant|risk.md`): for a full analysis, run them as parallel subagents when the tool allows (each gets: instrument, question, as-of date; returns findings with sources), else work through them in sequence. Skip a role with nothing to read (equity research for an index or a coin) and say why.

## 2. Tool mapping (the reference files name TradingAgents tools)

| TradingAgents tool | Use instead |
|---|---|
| quote, profile, news, article, estimates, comps, ownership, corporate_actions, screen | Web search/fetch (ask for the specific figures), connected data tools, or files the user gives |
| statements, filings, filing_section | US: data.sec.gov (`/submissions/CIK##########.json`, `/api/xbrl/companyfacts/CIK##########.json`; send a User-Agent). KR: dart.fss.or.kr pages, or the OpenDART API (opendart.fss.or.kr) when a key is configured. Quote the period and filing |
| price_history | `python3 <skill-dir>/scripts/prices.py TICKER [--days N]` → CSV. `005930` (6-digit KRX code, Naver), `KRW-BTC` (Upbit), anything else Yahoo (`AAPL`, `005930.KS`, `^KS11`, `^GSPC`, `BTC-USD`). If the host is blocked, ask the user for a CSV |
| technicals, returns_risk, calc | `python3 <skill-dir>/scripts/quant.py prices.csv [--bench index.csv] [--crypto]` → RSI, MACD, SMA50/200, Bollinger, ATR, returns, vol, max drawdown, beta, dated crossings. Other math: a short Python script. Never compute in your head |
| macro_series, markets | Central bank / statistics office releases (FRED, 한국은행 ECOS, 통계청), dated |
| crypto | Exchange / aggregator data via search or the user's files; add funding rate, open interest, on-chain only when sourced |
| update_plan | A short visible plan (todo list) for multi-step work |
| recall_memory, record_decision | Ask for or reuse prior notes in this conversation/project; when giving a rating, state date, price and horizon so it can be checked later |
| tauric_view | Not available; skip |

## 3. Rules that make the answer trustworthy

- Every figure carries its **source, period/date, and currency**. Unsourced number → don't use it. List sources at the end, numbered, and cite inline [1].
- Computed values (growth, ratios, indicators) say "computed" and come from a script, not mental math.
- Separate **evidence** from **inference**; mark inferences ("추정", "inference").
- Name what was missing or stale. Data older than the question's date is flagged.
- Ratings, only when asked: Buy / Overweight / Hold / Underweight / Sell, always with a horizon and the key risk that would change it.
- KR stocks: KRW, fiscal year = calendar year mostly, consolidated (연결) vs separate (별도) stated. Crypto: 24/7 (`--crypto`), no filings; tokenomics/unlocks, liquidity and exchange risk replace the equity section.
- Close with: not investment advice; the user makes the decision.
- Token-saver: never paste raw price tables or whole filings into context; compute with scripts and print results only.
