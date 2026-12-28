"""Append the H338 section to research/livelab.md and bump the counter 336 -> 337."""
import json, re, datetime as dt
J = json.load(open('research/h338/lab_crypto_xs_amihud_mom_combo_16.json'))
B, E = J['book_net'], J['bench_ew_basket']
A, G, C, D, d, S25 = J['gate_a'], J['gate_b'], J['gate_c'], J['gate_d'], J['diagnostics'], J['secondary_2025']
f = lambda v: '%+.4f' % v
p = lambda v: '%+.2f%%' % (100 * v)
bp = lambda v: '%+.2f' % (1e4 * v)
NOW = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%MZ')
passed = [n for n, g in zip('abcd', (A, G, C, D)) if g['pass_']]
gate_txt = '%d of 4 gates (%s PASS)' % (len(passed), ', '.join(passed)) if passed else '0 of 4 gates'
parts = [
    'CRYPTO CROSS-SECTIONAL AMIHUD-MOMENTUM COMBO TILT ON A 16-COIN GRID, FULLY INVESTED: 2 coins with the lowest (Amihud rank + 20-bar momentum rank) at 2/16, 2 highest at 0, rest 1/16, weekly, long-only, gross 1.0, zero parameters - FAIL, %s. ' % gate_txt,
    'New family CRYPTO:xs-amihud-mom-combo-16 - the H334 rule unchanged on 16 coins (8 original plus BNB, LINK, ETC, XLM, TRX, EOS, DASH, ZEC fetched 2026-12-28 23:34Z into data_proof_x16). Rule: data_proof_x16 16 coins, adjclose-scaled plus raw volume; common grid %d bars %s..%s; amihud_s(i)=mean over 60 bars ending i of |r|/(volume*close/1e6); sc_s(i)=close_s(D[i])/close_s(D[i-20])-1; at the last common date of each ISO week rank_amihud by amihud DESC and rank_sc by sc DESC (ties by ticker), comb=rank_amihud+rank_sc; rank ASC by comb (ties by ticker); 2 lowest -> 2/16, 2 highest -> 0, rest 1/16 (fully invested); next-open execution, weekly hold; 5 bps/side; 365 ann; OOS >= 2018-01-01; benchmark EW-16 daily rebalanced one 5 bps entry. ' % (J['panel_rows'], J['panel_start'], J['panel_end']),
    'OOS %d bars %s..%s (%d rebalances, %d holding periods): net SR ' % (J['oos_bars'], J['oos_start'], J['oos_end'], J['oos_rebalances'], J['holding_periods']), f(B['sr']), ' cum ', p(B['cum']), ' MDD ', p(B['mdd']), ' vol %.2f%% (gross SR ' % B['vol_ann'], f(J['book_gross']['sr']), ', cost %.2f%%) vs EW-16 ' % B['cost_pct'], f(E['sr']), ' / ', p(E['cum']), '. ',
    'Gates: (a) PASS [', f(A['ci90'][0]), ', ', f(A['ci90'][1]), '] p %.5f; (b) FAIL diff ' % A['p_sr_le_0'], f(G['sr_diff']), ' [', f(G['ci90'][0]), ', ', f(G['ci90'][1]), '] p %.5f; (c) PASS ' % G['p_le_0'], bp(C['mean_hi_minus_lo']), ' bp [', bp(C['ci90'][0]), ', ', bp(C['ci90'][1]), '] p %.5f (combo-top legs ' % C['p_le_0'], '%+.4f%% vs combo-bottom ' % (100 * d['periods_mean_hi']), '%+.4f%%); (d) PASS ' % (100 * d['periods_mean_lo']), '%.1fth pct vs p95 ' % D['observed_pct'], f(D['placebo_p95']), ' p %.4f. no-look-ahead 200 re-checks 0 mismatches. ' % D['p_one_sided'],
    'Finding: the separation leg holds on 16 coins (', bp(C['mean_hi_minus_lo']), ' bp/wk, CI excludes 0; and ', f(E['sr']), ' for EW-16), but the book does not beat the basket: ', f(G['sr_diff']), ' SR CI [', f(G['ci90'][0]), ', ', f(G['ci90'][1]), '] spans 0 (p %.5f), and the 2025+ window is negative (' % G['p_le_0'], f(S25['book_net_sr']), ' vs bench ', f(S25['bench_sr']), '). H334 stays the only PASS; this widened read does not replicate its Sharpe beat.',
    ' Pre-reg research/h338/PREREG_H338.md sha256 ', J['prereg_sha256'], '; independent rebuild pending.',
]
note = ''.join(parts)
sec = '\n### Trial 337 (H338) - crypto 16-coin Amihud-momentum combo tilt - FAIL 1 of 4\n\n%s\n' % note
txt = open('research/livelab.md').read()
assert '### Trial 337 (H338)' not in txt
pref = 'Trial counter: **336** (updated '
assert txt.startswith(pref), txt[:60]
i = len(pref)
j = txt.index(' after trial 336 / H337 ', i)
old_rest = txt[i + len(pref):j]
new = 'Trial counter: **337** (updated ' + NOW + ' after trial 337 / H338 ' + note + '; previously 336, updated ' + old_rest + ' after trial 336 / H337 '
txt = new + txt[j + len(' after trial 336 / H337 '):]
txt += sec
open('research/livelab.md', 'w').write(txt)
print('counter:', re.search(r'Trial counter: \*\*(\d+)\*\*', txt).group(1))
print('H338 sections:', txt.count('### Trial 337 (H338)'))
