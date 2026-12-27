#!/usr/bin/env python3
"""Generate + seal pre-registrations for the 12 FROZEN arena QUEUE items (research/QUEUE.md 1-12).

Prep only: nothing is computed, no backtest is run, nothing is purchased.
Run from the goldmine root:  python3 research/queue_prereg/gen_queue_preregs.py
Writes research/queue_prereg/PREREG_H<nnn>_<family>.md (+ .sealed + .sha256) and MANIFEST.json.
"""
import hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # script lives in <root>/research/
OUT = os.path.join(ROOT, "research", "queue_prereg")
NOW = "2026-12-27T02:16Z"
COUNTER_NOW = 300

# ---------------------------------------------------------------- the 12 items
# trial number = counter at sealing (300) + position in the queue (1-based)
ITEMS = [
 dict(pos=1, fam="AbsMom", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=300,
      params="lb 42/63/126/189/252, top 1/2, sma 100/150/200, rb W/M",
      rule=("At each rebalance date rank the class symbols by lb-day return; hold the top-`top` names that ALSO have "
            "lb-day return > 0 and close > SMA(sma), equal weight 1/top among them; flat otherwise. Exit at the next "
            "rebalance when a name fails a gate."),
      mech="absolute momentum with a long-term trend filter (Antonacci-style dual momentum, per symbol) - the classic claim that an asset above its own long average and with a positive trailing return continues to earn a positive risk premium while the others are skipped",
      prior=["H144 (12-month absolute momentum on 4 ETFs: FAIL 1 of 4)", "H201 (EW-6 absolute-momentum cash gate + top-2: FAIL 1 of 4)",
             "H229 (wide-roster TSMOM cash gate: FAIL 0 of 4)", "H274 (futures 12-month absolute momentum: FAIL 0 of 4)",
             "H279 (FX 12-month absolute momentum: FAIL 0 of 4)"],
      worth="the arena's MomentumRotation is a relative ranking with no absolute gate and no trend filter; the dual filter (return>0 AND above SMA) is the standard form and has never been run as a per-symbol book in the lab",
      kill="no other lookback, top-N, SMA window, rebalance frequency or universe variant is queued regardless of outcome"),
 dict(pos=2, fam="High52", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=360,
      params="L 126/252, p 0/2/5/8, fast 20/50/100, s 5/8/12",
      rule=("Enter long when close >= (1-p/100) * trailing L-day max close AND close > SMA(fast); exit when close < SMA(fast) "
            "OR close < peak * (1-s/100), where peak is the running max close since entry."),
      mech="52-week-high proximity as a continuation signal (George and Hwang 2004: the distance to the 52-week high is a better momentum anchor than past return) plus a fast trend filter and a trailing stop",
      prior=["H145 (52-week-high proximity timing filter on SPY: FAIL 2 of 4)", "H245 (52-week-high proximity tilt on 8 proxies: FAIL 1 of 4)",
             "H203/H225 (momentum selection and tilt on the wide roster: FAIL)"],
      worth="both earlier 52-week-high arms used it as a TILT or a SPY-only filter; the arena form is a per-symbol entry/exit with a trailing stop, never run in the lab",
      kill="no other L, p, fast window, stop size, universe or rebalance variant is queued regardless of outcome"),
 dict(pos=3, fam="Keltner", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=450,
      params="n 10/14/20/30/40, m 10/14/20, k 1.5/2/2.5, xk 0/.5",
      rule=("Enter long when close > EMA(n) + k*ATR(m); exit when close < EMA(n) - xk*ATR(m). ATR = EWM of the true range "
            "(Wilder alpha 1/m). One position, long-only."),
      mech="volatility-scaled breakout channel: the band width adapts to realised range, so entries are proportional to noise and the trailing exit is a volatility stop",
      prior=["H-KELT-01 (12 Keltner variants, 1h BTC/ETH/SOL: COIN-FLIP)", "H-KELT-02 (Keltner compression, 90 combos, 1h BTC/ETH/SOL: KILL, family N=13)",
             "H79 (250-bar breakout, 20-bar hold, 12 futures: FAIL)", "H99 (NR7 inside 250-bar-high state: FAIL)"],
      worth="the two Keltner records were 1-hour crypto-only side workstreams, not this daily arena family on five classes; the daily multi-class form has never had a sealed trial",
      kill="no other EMA, ATR window, multiplier, exit rule, universe or rebalance variant is queued regardless of outcome"),
 dict(pos=4, fam="IBS", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=240,
      params="t .10/.15/.20/.25, e .6/.7/.8, h 2/3/5/10",
      rule=("IBS = (close - low) / (high - low). Enter long when IBS < t; exit when IBS > e or after h bars."),
      mech="internal bar strength as a short-horizon mean-reversion signal (close near the bar's low -> next-bar bounce), the classic 1-5 day reversal pattern",
      prior=["H36 (SPY one-day-drop reversal, 5-bar hold: FAIL)", "H157 (sector short-term reversal, bottom-3 by 20-day return: FAIL 0 of 4)",
             "H267 (1-month reversal tilt on 8 proxies: FAIL 0 of 4)"],
      worth="no earlier trial used the bar's own range position (IBS); the lab's reversal arms used trailing returns, a different statistic",
      kill="no other entry/exit thresholds, hold length, universe or rebalance variant is queued regardless of outcome"),
 dict(pos=5, fam="TSMOM", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=360,
      params="lb 21/63/126/252, target .10/.15/.20, rv 10/20/60, smooth 1/5",
      rule=("Fractional weight w = sign(lb-day return) * min(1, target / realised annualised vol(rv)) , smoothed with an EWM(span=smooth); "
            "a sign flip sets the weight to 0 until the next signal."),
      mech="time-series momentum with volatility targeting (Moskowitz, Ooi and Pedersen 2012; Moreira and Muir 2017): the sign of the trailing return predicts the next one, and scaling to constant risk raises the Sharpe",
      prior=["H144/H209 (12-month absolute momentum, long-only and long/short on 4 ETFs: FAIL)", "H274/H279 (futures and FX 12-month absolute momentum: FAIL 0 of 4)",
             "H202/H205/H207 (vol-target sizing on selections and SPY: FAIL 1-2 of 4)"],
      worth="the arena form combines sign + vol target + EWM smoothing per symbol; the lab tested the pieces separately (absolute sign, vol target) but never this composite on the five-class roster",
      kill="no other lookback, target, rv window, smoothing, universe or rebalance variant is queued regardless of outcome"),
 dict(pos=6, fam="Pullback", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=810,
      params="trend 100/150/200, dip 3/5/8, b 20/30/40, exit_n 10/20, h 5/10/20",
      rule=("Enter long when close > SMA(trend) AND close <= min(low, dip) AND RSI(2) < b; exit when close > prior max(high, exit_n) or after h bars."),
      mech="buy the dip inside an uptrend (Larry Connors RSI(2) pullback): in a rising market a short-term oversold reading mean-reverts",
      prior=["H36 (one-day-drop reversal: FAIL)", "H97 (VIX-spike dip buy on SPY: FAIL)", "H157 (sector short-term reversal: FAIL 0 of 4)"],
      worth="H-XSAR-01 (RSI(2)<10 with sector-relative guards, 49 ETFs) was KILLED in the auxiliary registry, but no sealed lab trial has run the arena's exact three-condition pullback (trend + dip low + RSI(2)); this is also the largest grid (810 configs), so its multiple-testing cost is the highest of the twelve",
      kill="no other trend, dip, RSI, exit or hold variant is queued regardless of outcome"),
 dict(pos=7, fam="GapFade", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=60,
      params="g .5/1/1.5/2, h 1/2/3",
      rule=("gap = open / previous close - 1. Enter long at the open when gap <= -g/100; exit at the same day's close or after h bars."),
      mech="opening-gap overreaction fade: a gap down overshoots and partially reverts intraday",
      prior=["H32 (SPY opening-gap fade, 1-day: FAIL)"],
      worth="H32 was SPY only, close-entry, one bar; the arena form is per-symbol, open-entry, multi-class with a hold parameter - and research/families.md itself warns the fill edge must exceed 10 bps",
      kill="no other threshold, hold, universe or fill variant is queued regardless of outcome"),
 dict(pos=8, fam="Chandelier", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=135,
      params="entry_n 20/50/100, m 2/3/4, atr_n 10/14/20",
      rule=("Enter long when close > prior max(high, entry_n); exit when close < peak - m*ATR(atr_n), peak = running max close since entry."),
      mech="breakout with a volatility trailing stop (Chandelier exit): trends pay for long holds, the trailing stop lets the winner run and cuts the reversal",
      prior=["H25 (Donchian 100/50 on 10 futures: FAIL)", "H79 (250-bar breakout, 20-bar hold: FAIL)", "H70 (ATR-compression breakout: FAIL)"],
      worth="the lab has breakouts and ATR state separately, never a breakout with an ATR chandelier exit on the five-class arena roster",
      kill="no other entry window, multiplier, ATR window, universe or hold variant is queued regardless of outcome"),
 dict(pos=9, fam="StochRev", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=240,
      params="n 5/9/14/21, d 3/5, ob 15/20/25, h 5/10",
      rule=("%K = 100*(close - min(low,n)) / (max(high,n) - min(low,n)); %D = SMA(%K, d). Enter long when %K crosses ABOVE %D while %K < ob; "
            "exit when %K < %D, %K > 80, or after h bars."),
      mech="oversold stochastic cross as a mean-reversion trigger",
      prior=["H76 (crypto SMA200 gate: FAIL)", "H99 (NR7 inside a 250-bar-high state: FAIL)", "H157 (sector short-term reversal: FAIL 0 of 4) - no sealed trial has used a stochastic %K/%D cross"],
      worth="no sealed trial has used a stochastic %K/%D cross; it is the last unrun family of the original twelve and the one research/families.md calls a multiple-testing artefact risk",
      kill="no other n, d, overbought level, hold or universe variant is queued regardless of outcome"),
 dict(pos=10, fam="PairsZ", cls="MULTI-CLASS - the first two symbols of each class roster, paired (EQUITY AAPL/MSFT, ETF SPY/QQQ, CRYPTO BTC/ETH, FOREX EURUSD/GBPUSD, COMMODITY GC/CL)", grid=270,
      params="n 20/60/120, z 1.5/2/2.5, z_exit 0/.5, h 10/20/40",
      rule=("s = ln(close_a / close_b); zz = (s - mean(s,n)) / std(s,n). When flat and zz < -z: long the weak leg a at +0.5 and hold b at 0 "
            "(long-only book, as the arena engine cannot short). Exit when |zz| < z_exit, after h bars, or when |zz| > 4."),
      mech="price-ratio mean reversion: a stretched log spread between two related names reverts",
      prior=["H33 (GLD/SLV ratio pairs, dollar-neutral: FAIL)", "H77 (EURUSD/GBPUSD 20-day z-score: FAIL)", "H194 (SPY/TLT z-score band, long-only: FAIL 1 of 4)",
             "H26 (crypto vol-spread pair BTC/ETH: FAIL)"],
      worth="the ratio-pair form is one of the most repeated families in the lab and every arm failed; sealing it keeps the count honest. Declared low prior.",
      kill="no other window, entry/exit z, hold, pair or universe variant is queued regardless of outcome"),
 dict(pos=11, fam="VolRegime", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=135,
      params="n 10/20/60, lo 30/40/50, hi 70/80/90",
      rule=("rv = rolling std of daily returns over n bars; pct = its rank inside the trailing 252 bars. Enter long when pct < lo/100; "
            "exit when pct > hi/100 (hysteresis band)."),
      mech="volatility-state switching: low realised vol regimes have historically carried a better risk-adjusted drift (vol-managed portfolios)",
      prior=["H109 (SPY vol-regime filter, queue item #11, 20-day rv vs 252-day median: FAIL 2 of 5)", "H98 (ATR-compression x vol regime: FAIL 2 of 5)",
             "H242 (EW-8 vol-regime gate with cash: FAIL 1 of 4)", "H207 (vol-managed SPY: FAIL 2 of 4)"],
      worth="H109 ran the SPY-only, one-threshold form of this family; the arena grid adds a hysteresis band, three vol windows and three percentile pairs across five classes - a distinct (and larger) test set",
      kill="no other vol window, percentile band, universe or rebalance variant is queued regardless of outcome"),
 dict(pos=12, fam="InvVol", cls="MULTI-CLASS (EQUITY, ETF, CRYPTO, FOREX, COMMODITY)", grid=180,
      params="sigma 10/20/60, rb W/M, cap .25/.5/1, trend 0/200",
      rule=("Always long; weight proportional to 1/sigma(n), rebalanced W or M, each weight capped at `cap`, and optionally held only while close > SMA(200) (trend 200; trend 0 = always invested)."),
      mech="inverse-volatility (risk-parity style) sizing: equalising risk contributions beats equal weight on a Sharpe basis",
      prior=["H15 (crypto inverse-vol vs equal weight: FAIL)", "H130 (4-ETF inverse-vol: FAIL 1 of 4)", "H139 (6-ETF inverse-vol: FAIL 1 of 4)",
             "H211 (wide-roster inverse-vol: FAIL 1 of 4)", "H231 (wide-roster inverse-vol tilt: FAIL 1 of 4)", "H277 (8-proxy inverse-vol: FAIL 1 of 4)",
             "H301 (inverse-vol inside the two-block switch: FAIL 1 of 4)"],
      worth="the most-repeated mechanism in the lab (7 arms, all FAIL); sealing it documents the arena's control family and keeps the multiplicity count honest. Declared low prior.",
      kill="no other vol window, rebalance, cap, trend or universe variant is queued regardless of outcome"),
]

HEADER_COMMON = """Sealed BEFORE any return, Sharpe, drawdown, CI or gate statistic was computed for this arm.
Paper only; nothing promoted. Koda-Trader, 2026-12-27 (Sunday - US equities/ETFs CLOSED; historical daily bars used read-only). Label: HISTORICAL.

STATUS: PRE-REGISTERED, NOT YET RUN. This seal consumes the trial number below for DSR/PBO bookkeeping whether or not it is ever run;
no result is claimed anywhere in this document.
"""

# ---------------------------------------------------------------- arena reference numbers
ARENA = """
## 4a. The arena this item belongs to (measured state, quoted from files)
- Roster: **2,450 configs = 5 classes x 490**, 8 families (MeanReversion 1440, MACD 240, Trend 225, Breakout 175, BollRev 135, BollBreak 80, VolTarget 80, MomentumRotation 75) - `arena.json` counts, read 2026-12-27.
- Classes and symbols (`engine.UNIVERSE`): EQUITY 6 (AAPL, MSFT, NVDA, AMZN, JPM, XOM); ETF 6 (SPY, QQQ, IWM, TLT, GLD, EEM); CRYPTO 4 (BTC-USD, ETH-USD, SOL-USD, ADA-USD); FOREX 4 (EURUSD=X, GBPUSD=X, USDJPY=X, AUDUSD=X); COMMODITY 5 (GC=F, CL=F, NG=F, ZC=F, SI=F).
- OOS on the arena slice, bars after 2024-12-31 (QUEUE rule): EQUITY 497, ETF 497, CRYPTO 724, FOREX 513, COMMODITY 499 - every class far below the lab's 2,000-bar power floor.
- Promotion gates of the arena (`gates.py` / `validate.py` / `cv_validate.py`): gate 1 purged 6-fold (positive in >= 5 of 6 folds), gate 2 CSCV PBO < 0.5, gate 3 deflated Sharpe margin > 0 (SR0 from the measured daily-SR dispersion, N = 2,450 or N_eff = 1,451), gate 4 positive at 20 bps/side. Family verdict = its best-by-IS config. **0 of 8 families promoted** (research/gates.json rebuilt 2026-12-27 01:13:51Z by refresh.sh: MomentumRotation reads 4/4 at S=8 - folds 5/6, PBO 0.4886, DSR margin +0.0533, SR@20bps 1.3755 - but its PBO is below 0.50 at only 2 of 5 block counts S=4..12, a boundary not a margin, so it is HOLD; Trend fails gate 1 at 4/6 folds; the other six fail gate 3 or gate 1).
- The arena's own standing finding (`research/trading-edge-synthesis-2026-12-21.md`): median sweep config vs equal-weight holding of the same symbols is WORSE in all 5 classes (EQUITY 0.685 vs 0.99 - ETF 0.466 vs 0.56 - COMMODITY 0.313 vs 0.66 - FOREX -0.107 vs 0.22 - CRYPTO 0.052 vs 0.06), and on `data_proof` the 198-name walk-forward found selection carries no OOS information.
"""

GATES_REF = """
## 5. Gates and kill rules (FROZEN at sealing - the arena's own four gates)
Evaluated per class on the family's declared grid (below) using the arena harness; the arena's 490-config-per-class matrix is its roster:
- **Gate 1 (folds):** the family's best-by-IS config is positive in >= 5 of the 6 purged contiguous folds (purge 5 bars).
- **Gate 2 (PBO):** CSCV PBO of the family's config matrix (8 blocks, S=8) < 0.5.
- **Gate 3 (DSR):** the best-by-IS config's daily Sharpe exceeds SR0 = expected max of N null trials at the measured daily-SR dispersion (N = roster size, N_eff = 1 + (490-1)*(1-rho)); margin > 0.
- **Gate 4 (cost):** the best-by-IS config stays positive at 20 bps per side.
- **Verdict:** PROMOTE only if all four hold AND the best-by-IS config beats the class equal-weight buy-and-hold net OOS. FAIL otherwise. UNDERPOWERED if the class OOS has < 2,000 bars - which it does today (497-724), so a FAIL is recorded as UNDERPOWERED evidence, not as a clean negative (power standing rule 2026-12-24 15:15Z).
- **Kill rule (this seal):** {kill}. One sealed trial per family, tested ONCE and closed.
"""

def prereg(it):
    n = it["pos"]
    trial = COUNTER_NOW + n
    hid = "H%d" % (trial + 1)
    num = ("Trial number: **%d** (counter on record %d + %d; counter read %s from research/livelab.md line 9 - trial 300 / H301 was the last recorded). "
           "H id: **%s** (the id is one above the counter: trial %d = %s). Family key: `ARENA:%s` (arena QUEUE item %d, sealed as a lab family for the first time).") % (
        trial, COUNTER_NOW, n, NOW, hid, trial, hid, it["fam"].lower(), n)
    bonf = 5.0 / trial
    head = "# PREREG %s / trial %d - ARENA QUEUE ITEM %d: %s - %s - grid: %s\n\n" % (
        hid, trial, n, it["fam"].upper(), it["cls"], it["params"])
    body = []
    body.append(HEADER_COMMON)
    body.append(num)
    body.append("Bonferroni reference: 5%%/%d = **%.4f%%** (the lab's reference threshold; the arena decides on its four gates, not on a p-value)." % (trial, bonf))
    body.append("")
    body.append("## 1. Source and status of the item")
    body.append("- The item is row %d of the FROZEN queue table in `research/QUEUE.md` (\"All twelve rows are FROZEN as of 2026-12-11 ... no new family until a point-in-time universe exists\", decision 2026-12-11, extended 2026-12-14 15:00Z with `research/pit-feasibility.md`). It has never been added to `arena.py` (arena roster: 8 families, no `%s`)." % (n, it["fam"]))
    body.append("- Unfreeze condition (unchanged): a delisted-inclusive point-in-time price feed. Decision pending on EODHD EOD Historical ~$19.99/mo (the only reachable verified source); NOTHING PURCHASED.")
    body.append("- This seal is prep: it fixes the hypothesis BEFORE feed data can arrive, so the test cannot be redefined after the numbers are in.")
    body.append("")
    body.append("## 2. Hypothesis (one sentence)")
    body.append("On the five-class arena roster, the %s rule (%s) earns a higher risk-adjusted return net of 5 bps per side than holding the class symbols equally, because %s." % (it["fam"], it["params"], it["mech"]))
    body.append("")
    body.append("**Payer / mechanism:** %s." % it["mech"])
    body.append("")
    body.append("**Honest expectation, declared in advance:** earlier related arms: %s. The arena's own record says the median sweep config loses to equal weight in every class, so the prior is that this FAILs; declared, not adjusted for." % ("; ".join(it["prior"])))
    body.append("")
    body.append("**Why this item is worth an honest test:** %s." % it["worth"])
    body.append("")
    body.append("## 3. Data")
    body.append("- Data used at run time: the run uses `data_proof/<SYM>.csv` via `proof_lib.load_symbol` (OHLC scaled by adjclose/close, close = adjclose, nonpositive rows dropped) with **OOS on or after 2018-01-01**, because the arena slice (`data/<SYM>.csv`, the same 5-year window) gives only 497-724 OOS bars per class today, below the 2,000-bar power floor. data_proof common grids measured 2026-12-27 (bar counts only, no returns): EQUITY 6,290 bars 2001-12-12..2026-12-11; ETF-26 4,951 bars 2007-04-11..2026-12-11; CRYPTO-4 2,439 bars 2020-04-10..2026-12-13; FOREX-4 5,332 bars 2006-05-15..2026-12-11; COMMODITY-5 6,267 bars 2001-12-14..2026-12-11. The arena's own 2025+ slice stays as a secondary descriptive row only.")
    body.append("- Declared data limitation: FOREX and some COMMODITY series carry rows where adjclose falls outside the raw high/low (measured 2026-12-27: FOREX 55-140 rows post-2018, GC/ZC/SI mostly pre-2012; EQUITY/ETF rows are float-precision only, max relative error ~2e-16). Range-based families (IBS, Keltner, Pullback, Chandelier, StochRev, High52 stop, GapFade) read those ranges as given; the limitation is recorded, not corrected.")
    body.append("- Closed bars only. The forming candle is never used.")
    body.append("")
    body.append("## 4. Exact rule (as specified in research/families.md section 2)")
    body.append("- %s" % it["rule"])
    body.append("- Signal from closed bars only, `.shift(1)` (the arena convention: every signal series is shifted one bar before use). Fill at the NEXT bar's open.")
    body.append("- Per-symbol arms are averaged across the class symbols exactly as `arena.py` does: port = mean over symbols of (g*ret - |dg|*COST).")
    body.append("- **Declared grid:** %s = **%d configs** (research/families.md row; grid total %d x 5 classes = %d)." % (it["params"], it["grid"], it["grid"], 5 * it["grid"]))
    body.append(ARENA)
    body.append("## 4b. Benchmark / baseline")
    body.append("- **B (primary):** equal-weight buy-and-hold of the class symbols over the same OOS bars, daily rebalanced, one 5 bps entry.")
    body.append("- **Secondary (not a gate):** SPY buy-and-hold; the class median config of the arena roster.")
    body.append(GATES_REF.format(kill=it["kill"]))
    body.append("## 6. Cost assumptions")
    body.append("- 5 bps per side on |change in weight|, the arena's published setting (`COST=0.0005` in arena.py); 20 bps per side for gate 4.")
    body.append("- No financing, borrow or slippage beyond that; short proceeds earn 0 (none of these families is short).")
    body.append("- Annualisation per class: 365 CRYPTO, 260 FOREX, 252 otherwise (`gates.py` PPY).")
    body.append("")
    body.append("## 7. Attempt accounting (DSR/PBO)")
    body.append("- This seal consumes trial **%d** (%s): it enters the DSR results-file count and the PBO trial set exactly like every earlier trial, run or not - a pre-registration is not a discount on the count." % (trial, hid))
    body.append("- Sealed trial numbers of this batch: QUEUE items 1-12 = trials %d-%d (H302-H313). Conservative-block reason: a trial number must never be reused, and a sealing is irreversible. None of the 12 has run." % (COUNTER_NOW + 1, COUNTER_NOW + 12))
    body.append("- The lab counter in livelab.md is NOT incremented by a seal; it moves only when a trial is run and recorded (the H-record convention).")
    body.append("")
    body.append("## 8. Files")
    body.append("- `research/queue_prereg/PREREG_%s_%s.md` (this file), `.md.sealed` (identical copy), `.sha256`." % (hid, it["fam"].lower()))
    body.append("- At run time: script, results JSON, independent rebuild, livelab section (to be added under the trial number).")
    body.append("")
    body.append("-- Koda-Trader - Quant/Trader Guru, Elton's Team - gx10-c9b9 - 2026-12-27")
    return head + "\n".join(body) + "\n"

def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = []
    for it in ITEMS:
        trial = COUNTER_NOW + it["pos"]
        hid = "H%d" % (trial + 1)
        text = prereg(it)
        base = "PREREG_%s_%s.md" % (hid, it["fam"].lower())
        p = os.path.join(OUT, base)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        raw = text.encode("utf-8")
        sha = hashlib.sha256(raw).hexdigest()
        with open(p + ".sealed", "wb") as fh:
            fh.write(raw)
        with open(p.replace(".md", ".sha256"), "w", encoding="utf-8") as fh:
            fh.write("%s  %s\n" % (sha, base))
        manifest.append(dict(queue_item=it["pos"], family=it["fam"], trial=trial, hid=hid, prereg="research/queue_prereg/" + base,
                             sha256=sha, bytes=len(raw), grid_configs=it["grid"]))
    json.dump(dict(generated_utc=NOW, counter_at_seal=COUNTER_NOW, items=manifest),
              open(os.path.join(OUT, "MANIFEST.json"), "w"), indent=1)
    for m in manifest:
        print(m["hid"], m["trial"], m["family"], m["sha256"][:16], m["prereg"])

if __name__ == "__main__":
    main()
