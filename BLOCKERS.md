# Blockers - goldmine paper-trading arena

_2026-12-10 - 4 blockers, 3 nice-to-haves. Paste one block at a time._

Public repo a web AI can crawl: **https://github.com/eltonaguiar/goldmine-arena** (branch `main`).
Arena page: https://eltonaguiar.github.io/goldmine-arena/ - the $500 book: .../simple.html
A copy-and-paste page from the same source: https://eltonaguiar.github.io/goldmine-arena/prompts.html

Where to paste: duck.ai or arena.ai first, then askanymodel.xyz, web.chatplayground.ai,
or openrouter.ai/chat for several free models at once. Each prompt is self-contained:
repo files, the numbers, the questions and the deliverable. If a model answers without
opening the files, tell it to fetch them first.

---

## B1 - Is anything on the 2,450-portfolio leaderboard distinguishable from luck?

**Type:** blocking | **Ask for:** Confirm the estimator, give the exact non-normal correction, say what the page should print instead.

**Why I am stuck:** The page sorts 2,450 configs with 0.6*Sharpe + 0.3*Calmar + 2*tail63 - 1.5*|maxDD| on one 5-year in-sample window. Its top 20 are all MeanReversion (best Sharpe 1.22), while the top 20 by Sharpe are 14 Trend and 3 MomentumRotation - two defensible rankings that disagree completely. My haircut (effective N = 594 from a 0.77 correlation measured on only 40 retained series) puts the luck bar at 1.39; the best row is 1.445 at p = 0.55. I cannot defend that estimator with n = 40.

```text
You are a quantitative research reviewer. I run a public paper-trading arena that backtests 2,450 strategy configurations and ranks them on a web page. Tell me whether any of it is distinguishable from luck, and what the page should print instead.

Read these files first (public repo, branch main):
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/research/filters.md  (my haircut spec, section 3)
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/src/arena.py  (grid, metrics, composite score at the bottom)
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/research/audit.md  (my own audit, findings table)
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/samples/arena_top20.json  (top 20 rows, actual fields)

Setup: 5 asset classes x 490 configs = 2,450, across 8 families. 25 symbols, daily bars 2021-12-13 to 2026-12-10; metrics come from about 1,250 daily returns, while the stored chart series and the haircut use weekly marks (261 points, 260 returns over 5.0 years). Fills at the next bar's open, 5 bps per side. MeanReversion is 1,440 of the 2,450 trials (59%). Best Sharpe 1.445, 75th percentile 0.581, median 0.322. Only 40 rows kept a return series; inside one family x class cell those 40 correlate at 0.77 (measured). The page sorts by 0.6*Sharpe + 0.3*Calmar + 2*tail63 - 1.5*|maxDD|: its top 20 are all MeanReversion (best Sharpe 1.22), while the top 20 by Sharpe are 14 Trend, 3 MomentumRotation, 2 MeanReversion, 1 VolTarget. My own audit says every top-20 row was an RSI(2..5) variant - that was true before the next-open fill fix and is now stale.

My haircut: N_eff = sum over cells of [1 + (n_c-1)(1-rho)] = 594 at rho = 0.77; luck bar SR0 = 1.39 globally, 1.36 at 490 trials per class; p from a normal approximation to the deflated Sharpe ratio; the best row sits at p = 0.55. Four rows clear the bar.

Answer each of these with a source or a formula I can check:
1. With 2,450 correlated trials but only 40 retained series, what is the defensible way to estimate effective N? Compare (a) the correlation haircut above, (b) clustering by parameter distance, (c) a stationary block bootstrap over the 260 weekly returns, (d) White's Reality Check or Hansen's SPA on the 40 series. Say which are valid at n = 40 and why the others are not.
2. Give the exact deflated Sharpe estimator I should implement, including the non-normality terms: on the 40 series I measure skew +3.2 and kurtosis 27. Which standard correction applies, and what does it do to the 1.39 bar?
3. With 260 weekly observations, what Sharpe difference is detectable at 95%? Give the minimum-track-record-length number, and the probability of a false positive from selecting the max of 2,450.
4. Verdict: should the public page stop ranking on Sharpe at all? If yes, name the exact statistic to print, its formula, and what a reader should conclude from it.

Deliverable: a decision table (method | valid with my data | number it produces | effort to implement), then ONE recommendation I can ship this week. Cite papers with links. If the honest answer is "nothing here is separable from noise", say that plainly.
```

---

## B2 - Point-in-time universe: my 25 symbols are all survivors

**Type:** blocking | **Ask for:** A priced source table with delisted coverage, one pick under 50 USD/month, and the free fallback.

**Why I am stuck:** Every equity result is survivor-biased: 6 hand-picked US megacaps, no delisted names, no membership history. The audit measured the size of it (EQUITY best CAGR 19.7% for the top config, 39.4% for the best RSI config, almost all NVDA). I do not know which source gives delisted daily OHLC for 2021-2026 at a price I will actually pay, or whether a free membership-changes reconstruction is publishable.

```text
You are a data-sourcing researcher for a small systematic-trading project. I need a point-in-time universe so my backtests stop being survivorship-biased, on a tiny budget.

Read first:
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/src/engine.py  (UNIVERSE dict at the top, yahoo() at line 18)
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/research/audit.md  (finding "Universe is 25 names hand-picked in 2026")

What I have: 25 symbols fixed today - 6 US equities (AAPL MSFT NVDA AMZN JPM XOM), 6 ETFs (SPY QQQ IWM TLT GLD EEM), 4 crypto (BTC ETH SOL ADA), 4 FX pairs, 5 futures (GC CL NG ZC SI). Daily bars 2021-12-13 to 2026-12-10 from Yahoo's chart API. No delisted names and no membership history, so every equity result is a survivor. My audit measured the effect: EQUITY's best CAGR is 19.7% for the top-ranked config and 39.4% for the best-CAGR config (a 63-day momentum rotation), almost all of it NVDA.

Questions, with current pricing and a link for each claim:
1. Which sources give US-listed daily OHLC with delisted tickers included for 2021-2026? Consider at least: Norgate Data, Sharadar (Nasdaq Data Link), Tiingo, Polygon.io, Alpha Vantage LISTING_STATUS, Stooq, and SEC EDGAR plus a delisting-return proxy. For each: price per month, whether delisted symbols are included, split/dividend adjustment, and practical effort.
2. What is the cheapest correct way to build S&P 500 (or Russell 1000) point-in-time membership for 2021-2026, including names that left the index and later delisted? Is Wikipedia's index-changes table plus a delisting-return assumption acceptable in a published backtest, and what bias remains?
3. ETFs, crypto, FX and futures: what is the equivalent PIT trap in each, and does it matter at this scale (6 ETFs, 4 coins, 4 pairs, 5 contracts)? For futures specifically: how should a continuous front-month series be roll-adjusted so a contract switch is not counted as a return?
4. Deliverable: a decision table (source | cost per month | delisted coverage | daily OHLC | adjustment quality | effort in hours) and ONE recommendation for a budget of 0-50 USD per month, plus the free fallback if nothing fits. State what the fallback cannot fix.
```

---

## B3 - The live book cannot produce evidence at its current rate

**Type:** blocking | **Ask for:** Power arithmetic, target closed-trade count, and a book design that gets there fastest.

**Why I am stuck:** 20 candidate symbols, 8 positions open, 0 closed, 12 on watch because RSI(2)<10 almost never fires in this tape. The backtest ledger has 178 round trips, but the live book has no trade-level statistics, and at this firing rate a defensible sample is months away. I need the sample-size arithmetic and a design that reaches it faster without adding look-ahead.

```text
You are a statistician helping me size a live paper-trading record so that it can actually prove something.

Read first:
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/src/live_book.py  (entry/exit rules; signal() and exit_signal())
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/samples/live.json  (current book: 8 open, 0 closed, 12 watching)
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/research/audit.md  (finding on day-level profit factor vs trade-level stats)

Current state: 20 candidate symbols across 5 classes, one $500 book per position, 5 bps per side, fills at the next bar's open after a closed-bar signal. Rules: RSI(2) < 10 mean reversion (exit RSI > 60 or 5 bars), SMA50 > SMA200 trend (exit on the cross), 20-day breakout (exit on a 10-day low). Today 8 positions are open, 0 are closed, and 12 symbols are on watch because the mean-reversion trigger rarely fires in this tape. The backtest ledger holds 178 round trips across 12 portfolios, but the live book records no trade-level statistics. My audit showed a backtest win rate of 67% on RSI(3)<5 collapsing to about 38% once fills move to the next open.

Questions:
1. How many closed trades do I need to distinguish a per-trade edge of +0.3% from zero when per-trade standard deviation is 2-3%, at 95% confidence and 80% power? Show the arithmetic (t-test and bootstrap), then the answer in trades.
2. At realistic firing rates for those three rules on 20 symbols, how many calendar weeks does that take with 8-10 concurrent positions? If it is too slow, rank the changes that raise the rate most without adding look-ahead: more symbols, more parallel books, shorter holds, looser entry thresholds.
3. Which per-trade fields must be recorded so the page can print a defensible t-stat, win rate, average win/loss and a bootstrap confidence interval? Give the schema.
4. Deliverable: the power arithmetic, a target number of closed trades, a concrete book design (positions, symbols, rules) that reaches it fastest, and one line on what the page must say until then.
```

---

## B4 - One flat 5 bps per side for five asset classes

**Type:** blocking | **Ask for:** A sourced per-class cost vector in bps per side, and which families die at it.

**Why I am stuck:** Equities, ETFs, crypto spot, spot FX and front-month futures all pay the same 5 bps per side in engine.py. Crypto taker fees and futures commissions alone can exceed that, while a large-cap equity spread is well under it. Every cross-class ranking depends on a number I never sourced, so I cannot say which families survive costs.

```text
You are a market-microstructure researcher. My backtest charges one flat cost for every asset class; I need per-class numbers that survive scrutiny.

Read first:
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/src/engine.py  (COST = 0.0005 at line 8; backtest_symbol at line 71)
- https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/research/families.md  (turnover per family, section 1)

Setup: $500 notional per position, retail, no leverage, daily bars, fills at the next session's open. Classes: US large-cap equities (AAPL MSFT NVDA AMZN JPM XOM), US ETFs (SPY QQQ IWM TLT GLD EEM), crypto spot (BTC ETH SOL ADA), spot FX (EUR/USD, GBP/USD, USD/JPY, AUD/USD), front-month futures (GC, CL, NG, ZC, SI). Every fill is charged 5 bps per side today - entry and exit, 10 bps round trip.

Questions, each with a source:
1. What is a realistic all-in round-trip cost in bps for a $500 retail order in each of those five classes in 2026? Break it into commission, quoted spread at that size, slippage for a market order at the open, and any regulatory or financing charge. For crypto state the venue fee tier you assume; for futures, commission plus one tick; for FX, the retail spread you assume.
2. Is 5 bps per side too optimistic, about right, or too pessimistic for each class? Give the ratio to my number.
3. Which family turnovers would die at the corrected cost: a 30-50 trades/year mean-reversion family, a 4-10 trades/year trend family, a 40-90 trades/year gap fade? Show it on annual return, not per trade.
4. Deliverable: a table (class | commission | spread | slippage | other | total bps per side | source link), ONE recommended cost vector to hard-code, and a one-line public note on what the backtest assumes.
```

---

## N1 - The -10.8% gold bar on 2026-01-30

**Type:** nice-to-have | **Ask for:** Fact-check the date, identify the COMEX roll, and give the treatment.

**Why I am stuck:** One front-month gold bar (GC=F) closes -10.8%, the next session is -1.9%, then +6.1%. My audit calls it an implausible print or an unadjusted roll. I cannot tell which, and dropping a real crash would be worse than keeping a bad tick.

```text
You are a market-data fact-checker. One bar in my gold series looks wrong and I need to know whether it is real before I drop it.

The rows, from a continuous front-month COMEX gold series (Yahoo GC=F, daily, unadjusted for rolls):
2026-01-29  open 5415.7  high 5586.2  low 5097.5  close 5318.4
2026-01-30  open 5410.0  high 5480.2  low 4700.4  close 4745.1   -> -10.8% on the close
2026-02-02  open 4816.0  high 4905.6  low 4423.2  close 4652.6
2026-02-03  +6.1%

Repo context if useful: https://github.com/eltonaguiar/goldmine-arena (src/engine.py, yahoo() at line 18).

Questions:
1. What happened to gold on 30 January 2026? Was there a real one-day collapse of that size? Cite dated sources.
2. If the move is not real, is it a contract-roll artifact? Give the COMEX gold roll calendar around that date - which contract was front month, when liquidity switched - and say whether a February-to-April switch could produce this sequence of closes.
3. Is -10.8% inside the plausible intraday range for gold at that price level, or does it imply a bad print?
4. Deliverable: a verdict (real move / roll artifact / bad print / cannot determine) with sources, plus the one-line treatment I should apply in the backtest.
```

---

## N2 - 87 FX bars where the close sits outside the high-low range

**Type:** nice-to-have | **Ask for:** The cause, the correct rule per class, and a build-failing audit check.

**Why I am stuck:** After scaling open/high/low by adjclose/close, 87 of about 5,200 spot-FX bars still violate close >= low by a small margin (USD/JPY 33, EUR/USD 25, GBP/USD 17, AUD/USD 12). Equities and ETFs have zero. Range-based families would read a channel that does not exist.

```text
You are a data-hygiene reviewer. My adjusted daily bars for spot FX sometimes put the close outside the day's high-low range, and I need the correct treatment.

Facts: Yahoo Finance daily bars for EUR/USD, GBP/USD, USD/JPY and AUD/USD, 2021-12-13 to 2026-12-10, columns open/high/low/close/adjclose. I scale open/high/low by adjclose/close so the series is internally consistent (code: https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/src/engine.py, yahoo() at line 18). After that, 87 of about 5,200 FX bars still have close < low by a small margin (25 EUR/USD, 17 GBP/USD, 33 USD/JPY, 12 AUD/USD). Equities and ETFs have zero such bars after the same treatment.

Questions:
1. Spot FX has no dividends, so why does adjclose differ from close in Yahoo's data at all - rounding, snapshot timing, or a data quirk?
2. Which is correct for range-based strategies (Keltner, IBS, pullback, Chandelier) on FX: raw close with raw high/low and no adjustment, or the adjusted series with the 87 minor violations? Explain why.
3. Give me a five-line check for my audit script that fails the build if any bar has close outside [low, high] by more than 1 bp.
4. Deliverable: one-line rule per class (equity/ETF, FX, futures, crypto) for how OHLC must be adjusted, plus the audit snippet.
```

---

## N3 - One annualisation factor for five asset classes

**Type:** nice-to-have | **Ask for:** The correct factor per class and one convention for the public page.

**Why I am stuck:** Everything is annualised with sqrt(252) whatever the class: crypto files hold 1,825 bars over the same 5.0 years that give equities 1,254, and spot FX 1,299. The chart series is weekly, and the multiple-testing haircut converts an annual Sharpe back to weekly by dividing by sqrt(52). Three conventions for one number, so I may be ranking my own arithmetic.

```text
You are a performance-measurement reviewer. I annualise every asset class with the same factor, and the same Sharpe travels through three conventions on its way to the page. Tell me which is right.

Facts: daily portfolio returns are annualised with sqrt(252) in both the engine (https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/src/engine.py, metrics() at line 85) and the arena (https://raw.githubusercontent.com/eltonaguiar/goldmine-arena/main/src/arena.py, metrics() at line 95), for every class. Crypto prints 1,825 daily bars over the same 5.0 years that give equities 1,254 and spot FX 1,299. Separately, the arena stores each portfolio's equity curve as weekly marks (261 points, 260 returns over 5.0 years) for the chart, and the multiple-testing haircut converts an annual Sharpe to a weekly one by dividing by sqrt(52) before applying a T=260 correction.

Questions:
1. For crypto with 365 bars per year, what factor is correct - sqrt(252), sqrt(365), or something else - and by how much does the published Sharpe change?
2. Spot FX prints about 260 sessions a year. Is sqrt(252) wrong there, and by how much?
3. Is dividing an annual Sharpe by sqrt(52) the right way to express it per week when it was estimated from daily returns? Show whether the T=260 correction is then counting 260 real observations or 260 synthetic ones.
4. Deliverable: a factor table (class | bars per year | factor | correction), one convention for the public page, and one line a non-quant reader can follow.
```
