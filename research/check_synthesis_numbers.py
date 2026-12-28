#!/usr/bin/env python3
"""Cross-check every number in the synthesis walk-forward table against the source JSONs.

Why: the synthesis had two stale numbers today (slow=60 vs 200, 10-of-17 vs 13-of-17).
This script parses the 9-row table in trading-edge-synthesis-2026-12-21.md and compares
stitched SR, null p95, p, OOS bars, folds, mean IC and the benchmark Sharpe with the
sealed results JSONs. Exit 1 on any mismatch. Paper only; read-only.

Run on the host (needs read access to the synthesis file and the VM home mirror):
    python3 check_synthesis_numbers.py
"""
import json, os, re, sys

SYN = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'trading-edge-synthesis-2026-12-21.md')
G = '/home/cua/workspace/goldmine' if os.path.isdir('/home/cua/workspace/goldmine') else '/home/eaguiar2015/.openmausbot-server/data/vm-homes/ad6df59ce11d95c6/goldmine'

R = lambda p: os.path.join(G, p)
ROWS = [
    ('ETF (6 arena symbols)', R('research/wf_etf/wf_etf_results.json'), 'spy_bh_sharpe_same_span'),
    ('COMMODITY', R('research/wf_fut/wf_fut_results.json'), 'spy_bh_sharpe_same_span'),
    ('ETF wide (22 data_deep ETFs)', R('research/wf_etf22/wf_etf22_results.json'), 'spy_bh_sharpe_same_span'),
    ('CRYPTO (4 arena coins, Binance)', R('research/wf_crypto/wf_crypto_results.json'), 'spy_bh_sharpe_same_span'),
    ('CRYPTO wide (8 Binance coins)', R('research/wf_crypto8/wf_crypto8_results.json'), 'spy_bh_sharpe_same_span'),
    ('EQUITY (6 arena symbols)', R('research/wf_equity_results.json'), 'ew_bh_sharpe_same_span'),
    ('EQUITY wide (197 data_eq_wide stocks)', R('research/wf_equity_wide/wf_equity_wide_results.json'), 'ew_bh_sharpe_same_span'),
    ('FOREX (4 arena pairs, data_proof_fx_local; exchange-local dates)', R('research/wf_forex/wf_forex_local_dates_results.json'), 'spy_bh_sharpe_same_span'),
    ('COMMODITY wide (12 data_proof futures)', R('research/wf_fut12/wf_fut12_results.json'), 'ew_bh_sharpe_same_span'),
]


def num(s):
    return s.replace('\u2212', '-').replace('*', '').strip()


lines = open(SYN, encoding='utf-8').read().split('\n')
start = None
for i, l in enumerate(lines):
    if l.startswith('| Class | Data / folds | Stitched OOS bars'):
        start = i
        break
if start is None:
    print('FAIL: table header not found')
    sys.exit(1)
table = []
for l in lines[start + 2:]:
    if not l.startswith('|'):
        break
    table.append([c.strip() for c in l.strip().strip('|').split('|')])
print('table rows found:', len(table), 'expected:', len(ROWS))
fails = []
if len(table) != len(ROWS):
    fails.append('row count %d != %d' % (len(table), len(ROWS)))
by_label = {r[0]: r for r in table}
for label, path, bench_key in ROWS:
    if label not in by_label:
        fails.append('missing row: ' + label)
        continue
    cols = by_label[label]
    d = json.load(open(path))
    bench = d.get(bench_key)
    bars = int(cols[2].replace(',', ''))
    sr = float(num(cols[3]))
    m = re.match(r'([-0-9.]+)\s*\(p=([-0-9.]+)\)', num(cols[4]))
    p95, p = float(m.group(1)), float(m.group(2))
    bm = re.match(r'(?:SPY|EW)\s*([-0-9.]+)', num(cols[5]))
    bv = float(bm.group(1))
    mic = float(num(cols[6]).split(',')[0])
    verdict = num(cols[7])
    checks = [
        ('bars', bars, d['oos_bars']),
        ('stitched_sharpe', sr, round(d['stitched_sharpe'], 3)),
        ('null_p95', p95, round(d['null_p95'], 3)),
        ('null_p', p, d['null_p']),
        ('benchmark', bv, round(bench, 3)),
        ('mean_ic', mic, round(d['mean_ic'], 3)),
        ('folds', int(re.search(r'(\d+) folds', cols[1]).group(1)), d['folds']),
    ]
    row_fails = []
    for name, got, exp in checks:
        ok = abs(got - exp) < 0.0005 if isinstance(got, float) else got == exp
        if not ok:
            row_fails.append('%s %s: table %s vs json %s' % (label, name, got, exp))
    if not verdict.startswith(d['verdict']):
        row_fails.append('%s verdict: table %r vs json %r' % (label, verdict, d['verdict']))
    fails.extend(row_fails)
    print(('OK  ' if not row_fails else 'FAIL'), label, '| SR %.3f p95 %.3f p %.4f bench %.3f IC %+.3f bars %d folds %d verdict %s'
          % (sr, p95, p, bv, mic, bars, d['folds'], verdict))

if fails:
    print('FAIL: %d mismatches' % len(fails))
    for f in fails:
        print('  -', f)
    sys.exit(1)
print('PASS: all %d synthesis walk-forward rows match the source JSONs' % len(ROWS))

# ---------- paper book row vs live.json ----------
live_path = R('live.json')
if os.path.exists(live_path):
    live = json.load(open(live_path))
    cnt = live.get('counts', {})
    open_books = live.get('positions', [])
    upnl = round(sum(p.get('upnl', 0) for p in open_books), 2)
    book_line = next((l for l in lines if l.startswith('| ') and 'open paper books' in l), None)
    if book_line is None:
        print('FAIL: paper book row not found')
        sys.exit(1)
    m = re.search(r'\| (\d+) open paper books', book_line)
    table_n = int(m.group(1)) if m else -1
    table_upnl = float(re.search(r'\+\$([0-9.]+) unrealized', book_line).group(1)) if 'unrealized' in book_line else float('nan')
    book_fails = []
    if table_n != len(open_books):
        book_fails.append('paper book row says %d open books, live.json has %d' % (table_n, len(open_books)))
    if abs(table_upnl - upnl) > 0.01:
        book_fails.append('paper book row says +$%.2f unrealized, live.json sums to +$%.2f' % (table_upnl, upnl))
    print(('OK  ' if not book_fails else 'FAIL'), 'paper book row:', table_n, 'open, +$%.2f unrealized vs live.json %d open, +$%.2f (generated %s)' % (table_upnl, len(open_books), upnl, live.get('generated_utc')))
    if book_fails:
        print('FAIL: %d mismatches' % len(book_fails))
        for f in book_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: paper book row matches live.json')

# ---------- trial 90 / H75 row vs h75_results.json ----------
h75_path = R('research/h75/h75_results.json')
if os.path.exists(h75_path):
    h75 = json.load(open(h75_path))
    P = h75['pooled']['oos_2025plus']
    row90 = next((l for l in lines if l.startswith('| 90 | H75 ')), None)
    if row90 is None:
        print('FAIL: trial 90 / H75 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row90.strip().strip('|').split('|')]
    t_fails = []
    m = re.search(r'A SR ([-+][0-9.]+) vs B ([-+][0-9.]+) vs EW ([-+][0-9.]+)', cells[2])
    if not m:
        t_fails.append('trial 90 row: arm SR numbers not parsable')
        got = {'A': None, 'B': None, 'C': None}
    else:
        got = {'A': float(m.group(1)), 'B': float(m.group(2)), 'C': float(m.group(3))}
    for arm in ('A', 'B', 'C'):
        if got[arm] is not None and abs(got[arm] - P[arm]['sharpe']) > 0.0005:
            t_fails.append('trial 90 %s SR: table %s vs json %.4f' % (arm, got[arm], P[arm]['sharpe']))
    c2n = cells[2].replace('\u2212', '-')
    md = re.search(r'diff A-B ([-+]?[0-9.]+), 90% CI \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not md:
        t_fails.append('trial 90 row: diff/CI not parsable')
    else:
        for name, gv, ev in (('diff', float(md.group(1)), P['diff_AB']),
                              ('ci_lo', float(md.group(2)), P['ci90_diff_AB'][0]),
                              ('ci_hi', float(md.group(3)), P['ci90_diff_AB'][1])):
            if abs(gv - ev) > 0.00006:
                t_fails.append('trial 90 %s: table %s vs json %.5f' % (name, gv, ev))
    m_expo = re.search(r'expo ([0-9.]+) vs ([0-9.]+)', cells[2])
    if not m_expo or abs(float(m_expo.group(1)) - P['expoA_mean']) > 0.0005 or abs(float(m_expo.group(2)) - P['expoB_mean']) > 0.0005:
        t_fails.append('trial 90 exposure: table %r vs json %.4f / %.4f' % (m_expo.groups() if m_expo else None, P['expoA_mean'], P['expoB_mean']))
    m_vol = re.search(r'vol ([0-9.]+)% vs ([0-9.]+)%', cells[2])
    if not m_vol or abs(float(m_vol.group(1)) - h75['gates']['vol_A'] * 100) > 0.005 or abs(float(m_vol.group(2)) - h75['gates']['vol_B'] * 100) > 0.005:
        t_fails.append('trial 90 vol: table %r vs json %.2f%% / %.2f%%' % (m_vol.groups() if m_vol else None, h75['gates']['vol_A'] * 100, h75['gates']['vol_B'] * 100))
    if not cells[3].startswith(h75['verdict']):
        t_fails.append('trial 90 verdict: table %r vs json %r' % (cells[3], h75['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 90 / H75 row: A %.3f B %.3f EW %.3f diff %+.4f CI [%+.4f, %+.4f] expo %.3f/%.3f vol %.2f%%/%.2f%% verdict %s'
          % (P['A']['sharpe'], P['B']['sharpe'], P['C']['sharpe'], P['diff_AB'], P['ci90_diff_AB'][0], P['ci90_diff_AB'][1],
             P['expoA_mean'], P['expoB_mean'], h75['gates']['vol_A'] * 100, h75['gates']['vol_B'] * 100, h75['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 90 / H75 row matches h75_results.json')

# ---------- trial 91 / H76 row vs h76_results.json ----------
h76_path = R('research/h76/h76_results.json')
if os.path.exists(h76_path):
    h76 = json.load(open(h76_path))
    Q = h76['pooled']
    row91 = next((l for l in lines if l.startswith('| 91 | H76 ')), None)
    if row91 is None:
        print('FAIL: trial 91 / H76 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row91.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'A SR ([-+][0-9.]+) vs B ([-+][0-9.]+)', c2n)
    if not m:
        t_fails.append('trial 91 row: arm SR numbers not parsable')
    else:
        for arm, gv in (('A', float(m.group(1))), ('B', float(m.group(2)))):
            if abs(gv - Q[arm]['sharpe']) > 0.00006:
                t_fails.append('trial 91 %s SR: table %s vs json %.4f' % (arm, gv, Q[arm]['sharpe']))
    md = re.search(r'diff A-B ([-+]?[0-9.]+), 90% CI \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not md:
        t_fails.append('trial 91 row: diff/CI not parsable')
    else:
        for name, gv, ev in (('diff', float(md.group(1)), Q['diff_AB']),
                              ('ci_lo', float(md.group(2)), Q['ci90_diff_AB'][0]),
                              ('ci_hi', float(md.group(3)), Q['ci90_diff_AB'][1])):
            if abs(gv - ev) > 0.00006:
                t_fails.append('trial 91 %s: table %s vs json %.5f' % (name, gv, ev))
    if not cells[3].startswith(h76['verdict']):
        t_fails.append('trial 91 verdict: table %r vs json %r' % (cells[3], h76['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 91 / H76 row: A %.4f B %.4f diff %+.4f CI [%+.4f, %+.4f] verdict %s'
          % (Q['A']['sharpe'], Q['B']['sharpe'], Q['diff_AB'], Q['ci90_diff_AB'][0], Q['ci90_diff_AB'][1], h76['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 91 / H76 row matches h76_results.json')

# ---------- trial 92 / H77 row vs h77_results.json ----------
h77_path = R('research/h77/h77_results.json')
if os.path.exists(h77_path):
    h77 = json.load(open(h77_path))
    BK = h77['book']
    GT = h77['gates']
    row92 = next((l for l in lines if l.startswith('| 92 | H77 ')), None)
    if row92 is None:
        print('FAIL: trial 92 / H77 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row92.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% vs EW B&H ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 92 row: SR/cum numbers not parsable')
    else:
        for name, gv, ev in (('book_sr', float(m.group(1)), BK['sr']),
                              ('book_cum', float(m.group(2)), BK['cum'] * 100),
                              ('ew_sr', float(m.group(3)), h77['ew_bh']['sr']),
                              ('ew_cum', float(m.group(4)), h77['ew_bh']['cum'] * 100)):
            if abs(gv - ev) > 0.005:
                t_fails.append('trial 92 %s: table %s vs json %.4f' % (name, gv, ev))
    mci = re.search(r'CI \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not mci or abs(float(mci.group(1)) - GT['a']['ci90'][0]) > 0.00006 or abs(float(mci.group(2)) - GT['a']['ci90'][1]) > 0.00006:
        t_fails.append('trial 92 gate (a) CI: table %s vs json %s' % (mci.groups() if mci else None, GT['a']['ci90']))
    if not cells[3].startswith(h77['verdict']):
        t_fails.append('trial 92 verdict: table %r vs json %r' % (cells[3], h77['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 92 / H77 row: book SR %.4f cum %+.2f%% vs EW SR %.4f cum %+.2f%% CI [%+.4f, %+.4f] verdict %s'
          % (BK['sr'], BK['cum'] * 100, h77['ew_bh']['sr'], h77['ew_bh']['cum'] * 100, GT['a']['ci90'][0], GT['a']['ci90'][1], h77['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 92 / H77 row matches h77_results.json')

# ---------- trial 93 / H78 row vs h78_results.json ----------
h78_path = R('research/h78/h78_results.json')
if os.path.exists(h78_path):
    h78 = json.load(open(h78_path))
    OB = h78['oos']['book']
    OG = h78['gates']
    row93 = next((l for l in lines if l.startswith('| 93 | H78 ')), None)
    if row93 is None:
        print('FAIL: trial 93 / H78 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row93.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%\) vs market EW ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 93 row: book/market numbers not parsable')
    else:
        for name, gv, ev in (('book_sr', float(m.group(1)), OB['sharpe']),
                              ('book_cum', float(m.group(2)), OB['cum'] * 100),
                              ('gross_sr', float(m.group(3)), h78['oos']['book_gross']['sharpe']),
                              ('gross_cum', float(m.group(4)), h78['oos']['book_gross']['cum'] * 100),
                              ('mkt_sr', float(m.group(5)), h78['oos']['market_equiv']['sharpe']),
                              ('mkt_cum', float(m.group(6)), h78['oos']['market_equiv']['cum'] * 100)):
            if abs(gv - ev) > 0.005:
                t_fails.append('trial 93 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - OG['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - OG['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 93 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, OG['a_beta']))
    if 'null p95 ' in c2n:
        mp = re.search(r'null p95 ([-+]?[0-9.]+)', c2n)
        if not mp or abs(float(mp.group(1)) - OG['d_null']['null_p95']) > 0.005:
            t_fails.append('trial 93 gate (d) null p95: table %s vs json %s' % (mp.group(1) if mp else None, OG['d_null']['null_p95']))
    if not cells[3].startswith(h78['verdict']):
        t_fails.append('trial 93 verdict: table %r vs json %r' % (cells[3], h78['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 93 / H78 row: book SR %.4f cum %+.2f%% vs market SR %.4f cum %+.2f%% verdict %s'
          % (OB['sharpe'], OB['cum'] * 100, h78['oos']['market_equiv']['sharpe'], h78['oos']['market_equiv']['cum'] * 100, h78['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 93 / H78 row matches h78_results.json')

# ---------- trial 94 / H79 row vs h79_results.json ----------
h79_path = R('research/h79/h79_results.json')
if os.path.exists(h79_path):
    h79 = json.load(open(h79_path))
    OB = h79['oos']['book']
    OG = h79['gates']
    row94 = next((l for l in lines if l.startswith('| 94 | H79 ')), None)
    if row94 is None:
        print('FAIL: trial 94 / H79 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row94.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%\) vs market EW ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 94 row: book/market numbers not parsable')
    else:
        for name, gv, ev in (('book_sr', float(m.group(1)), OB['sharpe']),
                              ('book_cum', float(m.group(2)), OB['cum'] * 100),
                              ('gross_sr', float(m.group(3)), h79['oos']['book_gross']['sharpe']),
                              ('gross_cum', float(m.group(4)), h79['oos']['book_gross']['cum'] * 100),
                              ('mkt_sr', float(m.group(5)), h79['oos']['market']['sharpe']),
                              ('mkt_cum', float(m.group(6)), h79['oos']['market']['cum'] * 100)):
            if abs(gv - ev) > 0.005:
                t_fails.append('trial 94 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - OG['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - OG['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 94 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, OG['a_beta']))
    mp = re.search(r'null p95 ([-+]?[0-9.]+)', c2n)
    if not mp or abs(float(mp.group(1)) - OG['d_null']['null_p95']) > 0.005:
        t_fails.append('trial 94 gate (d) null p95: table %s vs json %s' % (mp.group(1) if mp else None, OG['d_null']['null_p95']))
    if not cells[3].startswith(h79['verdict']):
        t_fails.append('trial 94 verdict: table %r vs json %r' % (cells[3], h79['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 94 / H79 row: book SR %+.4f cum %+.2f%% vs market SR %+.4f cum %+.2f%% verdict %s'
          % (OB['sharpe'], OB['cum'] * 100, h79['oos']['market']['sharpe'], h79['oos']['market']['cum'] * 100, h79['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 94 / H79 row matches h79_results.json')

# ---------- trial 95 / H80 row vs h80_results.json ----------
h80_path = R('research/h80/h80_results.json')
if os.path.exists(h80_path):
    h80 = json.load(open(h80_path))
    OB = h80['oos']['book']
    OG = h80['gates']
    row95 = next((l for l in lines if l.startswith('| 95 | H80 ')), None)
    if row95 is None:
        print('FAIL: trial 95 / H80 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row95.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%\) vs market EW ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 95 row: book/market numbers not parsable')
    else:
        for name, gv, ev in (('book_sr', float(m.group(1)), OB['sharpe']),
                              ('book_cum', float(m.group(2)), OB['cum'] * 100),
                              ('gross_sr', float(m.group(3)), h80['oos']['book_gross']['sharpe']),
                              ('gross_cum', float(m.group(4)), h80['oos']['book_gross']['cum'] * 100),
                              ('mkt_sr', float(m.group(5)), h80['oos']['market_equiv']['sharpe']),
                              ('mkt_cum', float(m.group(6)), h80['oos']['market_equiv']['cum'] * 100)):
            if abs(gv - ev) > 0.005:
                t_fails.append('trial 95 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - OG['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - OG['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 95 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, OG['a_beta']))
    mp = re.search(r'null p95 ([-+]?[0-9.]+)', c2n)
    if not mp or abs(float(mp.group(1)) - OG['d_null']['null_p95']) > 0.005:
        t_fails.append('trial 95 gate (d) null p95: table %s vs json %s' % (mp.group(1) if mp else None, OG['d_null']['null_p95']))
    if not cells[3].startswith(h80['verdict']):
        t_fails.append('trial 95 verdict: table %r vs json %r' % (cells[3], h80['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 95 / H80 row: book SR %+.4f cum %+.2f%% vs market SR %+.4f cum %+.2f%% verdict %s'
          % (OB['sharpe'], OB['cum'] * 100, h80['oos']['market_equiv']['sharpe'], h80['oos']['market_equiv']['cum'] * 100, h80['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 95 / H80 row matches h80_results.json')
# ---------- trial 96 / H96 row vs h96_results.json ----------
h96_path = R('research/h96/h96_results.json')
if os.path.exists(h96_path):
    h96 = json.load(open(h96_path))
    OB = h96['oos']['book']
    OG = h96['gates_v4']
    row96 = next((l for l in lines if l.startswith('| 96 | H96 ')), None)
    if row96 is None:
        print('FAIL: trial 96 / H96 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row96.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%\) vs EW B&H net ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% vs market EW ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 96 row: book/market numbers not parsable')
    else:
        for name, gv, ev in (('book_sr', float(m.group(1)), OB['sharpe']),
                              ('book_cum', float(m.group(2)), OB['cum'] * 100),
                              ('gross_sr', float(m.group(3)), h96['oos']['book_gross']['sharpe']),
                              ('gross_cum', float(m.group(4)), h96['oos']['book_gross']['cum'] * 100),
                              ('ew_bh_sr', float(m.group(5)), h96['oos']['ew_bh_net']['sharpe']),
                              ('ew_bh_cum', float(m.group(6)), h96['oos']['ew_bh_net']['cum'] * 100),
                              ('mkt_sr', float(m.group(7)), h96['oos']['market_equiv']['sharpe']),
                              ('mkt_cum', float(m.group(8)), h96['oos']['market_equiv']['cum'] * 100)):
            if abs(gv - ev) > 0.005:
                t_fails.append('trial 96 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - OG['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - OG['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 96 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, OG['a_beta']))
    mp = re.search(r'null p95 ([-+]?[0-9.]+)', c2n)
    if not mp or abs(float(mp.group(1)) - OG['d_null']['null_p95']) > 0.005:
        t_fails.append('trial 96 gate (d) null p95: table %s vs json %s' % (mp.group(1) if mp else None, OG['d_null']['null_p95']))
    if not cells[3].startswith(h96['verdict']):
        t_fails.append('trial 96 verdict: table %r vs json %r' % (cells[3], h96['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 96 / H96 row: book SR %+.4f cum %+.2f%% vs EW B&H SR %+.4f cum %+.2f%% vs market SR %+.4f cum %+.2f%% verdict %s'
          % (OB['sharpe'], OB['cum'] * 100, h96['oos']['ew_bh_net']['sharpe'], h96['oos']['ew_bh_net']['cum'] * 100, h96['oos']['market_equiv']['sharpe'], h96['oos']['market_equiv']['cum'] * 100, h96['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 96 / H96 row matches h96_results.json')

# ---------- trial 97 / H97 row vs h97_results.json ----------
h97_path = R('research/h97/h97_results.json')
if os.path.exists(h97_path):
    h97 = json.load(open(h97_path))
    OB = h97['oos']['book']
    OG = h97['gates']
    row97 = next((l for l in lines if l.startswith('| 97 | H97 ')), None)
    if row97 is None:
        print('FAIL: trial 97 / H97 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row97.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%\) vs SPY B&H ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% and market EW ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 97 row: book/market numbers not parsable')
    else:
        for name, gv, ev in (('book_sr', float(m.group(1)), OB['sharpe']),
                              ('book_cum', float(m.group(2)), OB['cum'] * 100),
                              ('gross_sr', float(m.group(3)), h97['oos']['book_gross']['sharpe']),
                              ('gross_cum', float(m.group(4)), h97['oos']['book_gross']['cum'] * 100),
                              ('spy_bh_sr', float(m.group(5)), h97['oos']['spy_buyhold']['sharpe']),
                              ('spy_bh_cum', float(m.group(6)), h97['oos']['spy_buyhold']['cum'] * 100),
                              ('mkt_sr', float(m.group(7)), h97['oos']['market']['sharpe']),
                              ('mkt_cum', float(m.group(8)), h97['oos']['market']['cum'] * 100)):
            if abs(gv - ev) > 0.005:
                t_fails.append('trial 97 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - OG['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - OG['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 97 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, OG['a_beta']))
    mb = re.search(r'\(b\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not mb or abs(float(mb.group(1)) - OG['b']['lo']) > 0.00006 or abs(float(mb.group(2)) - OG['b']['hi']) > 0.00006:
        t_fails.append('trial 97 gate (b) CI: table %s vs json %s' % (mb.groups() if mb else None, OG['b']))
    mp = re.search(r'null p95 ([-+]?[0-9.]+)', c2n)
    if not mp or abs(float(mp.group(1)) - OG['d_null']['null_p95']) > 0.005:
        t_fails.append('trial 97 gate (d) null p95: table %s vs json %s' % (mp.group(1) if mp else None, OG['d_null']['null_p95']))
    if not cells[3].startswith(h97['verdict']):
        t_fails.append('trial 97 verdict: table %r vs json %r' % (cells[3], h97['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 97 / H97 row: book SR %+.4f cum %+.2f%% vs SPY B&H SR %+.4f cum %+.2f%% vs market SR %+.4f cum %+.2f%% verdict %s'
          % (OB['sharpe'], OB['cum'] * 100, h97['oos']['spy_buyhold']['sharpe'], h97['oos']['spy_buyhold']['cum'] * 100,
             h97['oos']['market']['sharpe'], h97['oos']['market']['cum'] * 100, h97['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 97 / H97 row matches h97_results.json')

# ---------- trial 98 / H98 row vs h98_results.json ----------
h98_path = R('research/h98/h98_results.json')
if os.path.exists(h98_path):
    h98 = json.load(open(h98_path))
    AK = h98['A_corner']
    OG = h98['gates']
    row98 = next((l for l in lines if l.startswith('| 98 | H98 ')), None)
    if row98 is None:
        print('FAIL: trial 98 / H98 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row98.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'A SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%, MDD ([-+]?[0-9.]+)%, corner share ([-+]?[0-9.]+)%, mean gross ([-+]?[0-9.]+)\) vs VolTarget ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% and EW ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 98 row: numbers not parsable')
    else:
        for name, gv, ev in (('A_sr', float(m.group(1)), AK['sharpe']),
                              ('A_cum', float(m.group(2)), AK['cum'] * 100),
                              ('gross_sr', float(m.group(3)), AK['gross']['sharpe']),
                              ('gross_cum', float(m.group(4)), AK['gross']['cum'] * 100),
                              ('mdd', float(m.group(5)), AK['mdd'] * 100),
                              ('corner_share', float(m.group(6)), AK['corner_share_oos'] * 100),
                              ('mean_gross', float(m.group(7)), AK['mean_gross']),
                              ('B_sr', float(m.group(8)), h98['B_voltarget']['sharpe']),
                              ('B_cum', float(m.group(9)), h98['B_voltarget']['cum'] * 100),
                              ('C_sr', float(m.group(10)), h98['C_ew']['sharpe']),
                              ('C_cum', float(m.group(11)), h98['C_ew']['cum'] * 100)):
            if abs(gv - ev) > 0.005:
                t_fails.append('trial 98 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) PASS \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - OG['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - OG['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 98 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, OG['a_beta']))
    me = re.search(r'\(e\) beats VolTarget FAIL diff ([-+]?[0-9.]+) CI \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not me or abs(float(me.group(1)) - OG['e_beats_voltarget']['sr_diff']) > 0.00006 or abs(float(me.group(2)) - OG['e_beats_voltarget']['ci90'][0]) > 0.00006 or abs(float(me.group(3)) - OG['e_beats_voltarget']['ci90'][1]) > 0.00006:
        t_fails.append('trial 98 gate (e): table %s vs json %s' % (me.groups() if me else None, OG['e_beats_voltarget']))
    if not cells[3].startswith(h98['verdict']):
        t_fails.append('trial 98 verdict: table %r vs json %r' % (cells[3], h98['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 98 / H98 row: A SR %+.4f cum %+.2f%% vs VolTarget %+.4f vs EW %+.4f verdict %s'
          % (AK['sharpe'], AK['cum'] * 100, h98['B_voltarget']['sharpe'], h98['C_ew']['sharpe'], h98['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 98 / H98 row matches h98_results.json')

# ---------- trial 99 / H99 row vs h99_results.json ----------
h99_path = R('research/h99/h99_results.json')
if os.path.exists(h99_path):
    h99 = json.load(open(h99_path))
    OA = h99['oos']['A_book']
    OG = h99['oos']['A_gross']
    OB = h99['oos']['B_ew_rebalanced']
    OC = h99['oos']['C_ew_buyhold_net']
    OGt = h99['gates']
    row99 = next((l for l in lines if l.startswith('| 99 | H99 ')), None)
    if row99 is None:
        print('FAIL: trial 99 / H99 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row99.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%, MDD ([-+]?[0-9.]+)%, mean gross ([-+]?[0-9.]+), entries OOS ([0-9]+)\) vs EW rebalanced ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% and EW B&H net ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 99 row: numbers not parsable')
    else:
        for name, gv, ev in (('A_sr', float(m.group(1)), OA['sharpe']),
                              ('A_cum', float(m.group(2)), OA['cum'] * 100),
                              ('gross_sr', float(m.group(3)), OG['sharpe']),
                              ('gross_cum', float(m.group(4)), OG['cum'] * 100),
                              ('mdd', float(m.group(5)), OA['mdd'] * 100),
                              ('mean_gross', float(m.group(6)), h99['oos']['mean_gross_exposure']),
                              ('entries_oos', float(m.group(7)), float(h99['oos']['entries_oos'])),
                              ('B_sr', float(m.group(8)), OB['sharpe']),
                              ('B_cum', float(m.group(9)), OB['cum'] * 100),
                              ('C_sr', float(m.group(10)), OC['sharpe']),
                              ('C_cum', float(m.group(11)), OC['cum'] * 100)):
            if abs(gv - ev) > 0.005:
                t_fails.append('trial 99 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - OGt['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - OGt['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 99 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, OGt['a_beta']))
    mb = re.search(r'\(b\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not mb or abs(float(mb.group(1)) - OGt['b']['lo']) > 0.00006 or abs(float(mb.group(2)) - OGt['b']['hi']) > 0.00006:
        t_fails.append('trial 99 gate (b) CI: table %s vs json %s' % (mb.groups() if mb else None, OGt['b']))
    mp = re.search(r'null p95 ([-+]?[0-9.]+)', c2n)
    if not mp or abs(float(mp.group(1)) - OGt['d_null']['null_p95']) > 0.005:
        t_fails.append('trial 99 gate (d) null p95: table %s vs json %s' % (mp.group(1) if mp else None, OGt['d_null']['null_p95']))
    me = re.search(r'\(e\) beats EW B&H net FAIL diff ([-+]?[0-9.]+) CI \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not me or abs(float(me.group(1)) - OGt['e_beats_ew_buyhold']['sr_diff']) > 0.00006 or abs(float(me.group(2)) - OGt['e_beats_ew_buyhold']['ci90'][0]) > 0.00006 or abs(float(me.group(3)) - OGt['e_beats_ew_buyhold']['ci90'][1]) > 0.00006:
        t_fails.append('trial 99 gate (e): table %s vs json %s' % (me.groups() if me else None, OGt['e_beats_ew_buyhold']))
    if not cells[3].startswith(h99['verdict']):
        t_fails.append('trial 99 verdict: table %r vs json %r' % (cells[3], h99['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 99 / H99 row: A SR %+.4f cum %+.2f%% vs EW rebal %+.4f vs EW B&H net %+.4f verdict %s'
          % (OA['sharpe'], OA['cum'] * 100, OB['sharpe'], OC['sharpe'], h99['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 99 / H99 row matches h99_results.json')

# ---------- trial 100 / H100 row vs h100_results.json ----------
h100_path = R('research/h100/h100_results.json')
if os.path.exists(h100_path):
    h100 = json.load(open(h100_path))
    PA = h100['oos']['A_book']
    PG = h100['oos']['A_gross']
    PB = h100['oos']['B_ew_rebalanced']
    PC = h100['oos']['C_ew_buyhold_net']
    PGt = h100['gates']
    row100 = next((l for l in lines if l.startswith('| 100 | H100 ')), None)
    if row100 is None:
        print('FAIL: trial 100 / H100 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row100.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%, MDD ([-+]?[0-9.]+)%, mean gross ([-+]?[0-9.]+), entries OOS ([0-9]+)\) vs EW rebalanced ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% and EW B&H net ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 100 row: numbers not parsable')
    else:
        for name, gv, ev in (('A_sr', float(m.group(1)), PA['sharpe']),
                              ('A_cum', float(m.group(2)), PA['cum'] * 100),
                              ('gross_sr', float(m.group(3)), PG['sharpe']),
                              ('gross_cum', float(m.group(4)), PG['cum'] * 100),
                              ('mdd', float(m.group(5)), PA['mdd'] * 100),
                              ('mean_gross', float(m.group(6)), h100['oos']['mean_gross_exposure']),
                              ('entries_oos', float(m.group(7)), float(h100['oos']['entries_oos'])),
                              ('B_sr', float(m.group(8)), PB['sharpe']),
                              ('B_cum', float(m.group(9)), PB['cum'] * 100),
                              ('C_sr', float(m.group(10)), PC['sharpe']),
                              ('C_cum', float(m.group(11)), PC['cum'] * 100)):
            if abs(gv - ev) > 0.006:
                t_fails.append('trial 100 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - PGt['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - PGt['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 100 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, PGt['a_beta']))
    mb = re.search(r'\(b\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not mb or abs(float(mb.group(1)) - PGt['b']['lo']) > 0.00006 or abs(float(mb.group(2)) - PGt['b']['hi']) > 0.00006:
        t_fails.append('trial 100 gate (b) CI: table %s vs json %s' % (mb.groups() if mb else None, PGt['b']))
    mp = re.search(r'null p95 ([-+]?[0-9.]+)', c2n)
    if not mp or abs(float(mp.group(1)) - PGt['d_null']['null_p95']) > 0.005:
        t_fails.append('trial 100 gate (d) null p95: table %s vs json %s' % (mp.group(1) if mp else None, PGt['d_null']['null_p95']))
    me = re.search(r'\(e\) beats EW B&H net FAIL diff ([-+]?[0-9.]+) CI \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not me or abs(float(me.group(1)) - PGt['e_beats_ew_buyhold']['diff']) > 0.00006 or abs(float(me.group(2)) - PGt['e_beats_ew_buyhold']['lo']) > 0.00006 or abs(float(me.group(3)) - PGt['e_beats_ew_buyhold']['hi']) > 0.00006:
        t_fails.append('trial 100 gate (e): table %s vs json %s' % (me.groups() if me else None, PGt['e_beats_ew_buyhold']))
    if not cells[3].startswith(h100['verdict']):
        t_fails.append('trial 100 verdict: table %r vs json %r' % (cells[3], h100['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 100 / H100 row: A SR %+.4f cum %+.2f%% vs EW rebal %+.4f vs EW B&H net %+.4f verdict %s'
          % (PA['sharpe'], PA['cum'] * 100, PB['sharpe'], PC['sharpe'], h100['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 100 / H100 row matches h100_results.json')

# ---------- trial 101 / H101 row vs h101_results.json ----------
h101_path = R('research/h101/h101_results.json')
if os.path.exists(h101_path):
    h101 = json.load(open(h101_path))
    PA = h101['oos']['A_book']
    PG = h101['oos']['A_gross']
    PB = h101['oos']['B_ew_rebalanced']
    PC = h101['oos']['C_ew_buyhold_net']
    PGt = h101['gates']
    PE = h101['event_study_1h']['pooled']
    row101 = next((l for l in lines if l.startswith('| 101 | H101 ')), None)
    if row101 is None:
        print('FAIL: trial 101 / H101 row not found in synthesis')
        sys.exit(1)
    cells = [c.strip() for c in row101.strip().strip('|').split('|')]
    t_fails = []
    c2n = cells[2].replace('\u2212', '-')
    m = re.search(r'OOS 2025\+ ([0-9]+) days [0-9.-]+: book SR ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% \(gross ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%, MDD ([-+]?[0-9.]+)%, mean gross ([-+]?[0-9.]+), entries OOS ([0-9]+)\) vs EW rebalanced ([-+]?[0-9.]+) / ([-+]?[0-9.]+)% and EW B&H net ([-+]?[0-9.]+) / ([-+]?[0-9.]+)%', c2n)
    if not m:
        t_fails.append('trial 101 row: numbers not parsable')
    else:
        for name, gv, ev in (('oos_days', float(m.group(1)), float(h101['data']['oos_days'])),
                              ('A_sr', float(m.group(2)), PA['sharpe']),
                              ('A_cum', float(m.group(3)), PA['cum'] * 100),
                              ('gross_sr', float(m.group(4)), PG['sharpe']),
                              ('gross_cum', float(m.group(5)), PG['cum'] * 100),
                              ('mdd', float(m.group(6)), PA['mdd'] * 100),
                              ('mean_gross', float(m.group(7)), h101['oos']['mean_gross_exposure']),
                              ('entries_oos', float(m.group(8)), float(h101['oos']['entries_oos'])),
                              ('B_sr', float(m.group(9)), PB['sharpe']),
                              ('B_cum', float(m.group(10)), PB['cum'] * 100),
                              ('C_sr', float(m.group(11)), PC['sharpe']),
                              ('C_cum', float(m.group(12)), PC['cum'] * 100)):
            if abs(gv - ev) > 0.006:
                t_fails.append('trial 101 %s: table %s vs json %.4f' % (name, gv, ev))
    ma = re.search(r'\(a\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not ma or abs(float(ma.group(1)) - PGt['a_beta']['lo']) > 0.00006 or abs(float(ma.group(2)) - PGt['a_beta']['hi']) > 0.00006:
        t_fails.append('trial 101 gate (a) CI: table %s vs json %s' % (ma.groups() if ma else None, PGt['a_beta']))
    mb = re.search(r'\(b\) FAIL \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not mb or abs(float(mb.group(1)) - PGt['b']['lo']) > 0.00006 or abs(float(mb.group(2)) - PGt['b']['hi']) > 0.00006:
        t_fails.append('trial 101 gate (b) CI: table %s vs json %s' % (mb.groups() if mb else None, PGt['b']))
    mp = re.search(r'null p95 ([-+]?[0-9.]+)', c2n)
    if not mp or abs(float(mp.group(1)) - PGt['d_null']['null_p95']) > 0.005:
        t_fails.append('trial 101 gate (d) null p95: table %s vs json %s' % (mp.group(1) if mp else None, PGt['d_null']['null_p95']))
    me = re.search(r'\(e\) beats EW B&H net FAIL diff ([-+]?[0-9.]+) CI \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not me or abs(float(me.group(1)) - PGt['e_beats_ew_buyhold']['diff']) > 0.00006 or abs(float(me.group(2)) - PGt['e_beats_ew_buyhold']['lo']) > 0.00006 or abs(float(me.group(3)) - PGt['e_beats_ew_buyhold']['hi']) > 0.00006:
        t_fails.append('trial 101 gate (e): table %s vs json %s' % (me.groups() if me else None, PGt['e_beats_ew_buyhold']))
    mev = re.search(r'pooled OOS 1h event-study diff ([-+]?[0-9.]+) bps CI \[([-+]?[0-9.]+), ([-+]?[0-9.]+)\]', c2n)
    if not mev or abs(float(mev.group(1)) - PE['h1_oos']['diff_bps']) > 0.00006 or abs(float(mev.group(2)) - PE['h1_oos']['ci90_lo_bps']) > 0.00006 or abs(float(mev.group(3)) - PE['h1_oos']['ci90_hi_bps']) > 0.00006:
        t_fails.append('trial 101 event study: table %s vs json %s' % (mev.groups() if mev else None, PE['h1_oos']))
    if not cells[3].startswith(h101['verdict']):
        t_fails.append('trial 101 verdict: table %r vs json %r' % (cells[3], h101['verdict']))
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 101 / H101 row: A SR %+.4f cum %+.2f%% vs EW rebal %+.4f vs EW B&H net %+.4f verdict %s'
          % (PA['sharpe'], PA['cum'] * 100, PB['sharpe'], PC['sharpe'], h101['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 101 / H101 row matches h101_results.json')

# ---------- trial 102 / H102 row vs h102_results.json ----------
h102_path = R('research/h102/h102_results.json')
if os.path.exists(h102_path):
    h102 = json.load(open(h102_path))
    row102 = next((l for l in lines if l.startswith('| 102 | H102 ')), None)
    if row102 is None:
        print('FAIL: trial 102 / H102 row not found in synthesis')
        sys.exit(1)
    c2n = row102.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 102 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 102 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o2 = h102['oos']
    g2 = h102['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o2['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o2['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o2['A_gross']['sharpe'])
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o2['A_book']['mdd'] * 100)
    chk_num('exposure', r'exposure ([-+]?[0-9.]+)', o2['exposure'], 0.00005)
    chk_num('round_trips', r'round trips ([0-9]+)', float(o2['round_trips_oos']), 0)
    chk_num('xle_sr', r'XLE B&H net ([-+]?[0-9.]+)', o2['C_xle_buyhold_net']['sharpe'])
    chk_num('xle_cum', r'XLE B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o2['C_xle_buyhold_net']['cum'] * 100)
    chk_num('spy_sr', r'and SPY ([-+]?[0-9.]+)', o2['SPY_buyhold']['sharpe'])
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g2['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g2['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g2['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g2['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g2['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g2['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats XLE B&H FAIL diff ([-+]?[0-9.]+)', g2['e_beats_xle_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats XLE B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g2['e_beats_xle_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats XLE B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g2['e_beats_xle_buyhold']['hi'], 0.00006)
    if not row102.rstrip().endswith('| FAIL (2 of 5 gates) |'):
        t_fails.append('trial 102 verdict: row does not end with FAIL (2 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 102 / H102 row: book SR %+.4f cum %+.2f%% vs XLE %+.4f / %+.2f%% vs SPY %+.4f verdict %s'
          % (o2['A_book']['sharpe'], o2['A_book']['cum'] * 100, o2['C_xle_buyhold_net']['sharpe'],
             o2['C_xle_buyhold_net']['cum'] * 100, o2['SPY_buyhold']['sharpe'], h102['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 102 / H102 row matches h102_results.json')

# ---------- trial 103 / H103 row vs h103_results.json ----------
h103_path = R('research/h103/h103_results.json')
if os.path.exists(h103_path):
    h103 = json.load(open(h103_path))
    row103 = next((l for l in lines if l.startswith('| 103 | H103 ')), None)
    if row103 is None:
        print('FAIL: trial 103 / H103 row not found in synthesis')
        sys.exit(1)
    c2n = row103.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 103 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 103 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o3 = h103['oos']
    g3 = h103['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o3['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o3['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o3['A_gross']['sharpe'])
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o3['A_book']['mdd'] * 100)
    chk_num('exposure', r'exposure ([-+]?[0-9.]+)', o3['exposure'], 0.00005)
    chk_num('round_trips', r'round trips ([0-9]+)', float(o3['round_trips_oos']), 0)
    chk_num('xlb_sr', r'XLB B&H net ([-+]?[0-9.]+)', o3['C_xlb_buyhold_net']['sharpe'])
    chk_num('xlb_cum', r'XLB B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o3['C_xlb_buyhold_net']['cum'] * 100)
    chk_num('spy_sr', r'and SPY ([-+]?[0-9.]+)', o3['SPY_buyhold']['sharpe'])
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g3['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g3['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g3['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g3['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g3['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g3['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats XLB B&H FAIL diff ([-+]?[0-9.]+)', g3['e_beats_xlb_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats XLB B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g3['e_beats_xlb_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats XLB B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g3['e_beats_xlb_buyhold']['hi'], 0.00006)
    if not row103.rstrip().endswith('| FAIL (2 of 5 gates) |'):
        t_fails.append('trial 103 verdict: row does not end with FAIL (2 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 103 / H103 row: book SR %+.4f cum %+.2f%% vs XLB %+.4f / %+.2f%% vs SPY %+.4f verdict %s'
          % (o3['A_book']['sharpe'], o3['A_book']['cum'] * 100, o3['C_xlb_buyhold_net']['sharpe'],
             o3['C_xlb_buyhold_net']['cum'] * 100, o3['SPY_buyhold']['sharpe'], h103['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 103 / H103 row matches h103_results.json')

# ---------- trial 104 / H104 row vs h104_results.json ----------
h104_path = R('research/h104/h104_results.json')
if os.path.exists(h104_path):
    h104 = json.load(open(h104_path))
    row104 = next((l for l in lines if l.startswith('| 104 | H104 ')), None)
    if row104 is None:
        print('FAIL: trial 104 / H104 row not found in synthesis')
        sys.exit(1)
    c2n = row104.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 104 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 104 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o4 = h104['oos']
    g4 = h104['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o4['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o4['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o4['A_gross']['sharpe'])
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o4['A_book']['mdd'] * 100)
    chk_num('exposure', r'exposure ([-+]?[0-9.]+)', o4['exposure'], 0.00005)
    chk_num('round_trips', r'round trips ([0-9]+)', float(o4['round_trips_oos']), 0)
    chk_num('spy_sr', r'SPY B&H net ([-+]?[0-9.]+)', o4['C_spy_buyhold_net']['sharpe'])
    chk_num('spy_cum', r'SPY B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o4['C_spy_buyhold_net']['cum'] * 100)
    chk_num('shy_sr', r'and SHY ([-+]?[0-9.]+)', o4['SHY_buyhold']['sharpe'])
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g4['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g4['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g4['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g4['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g4['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g4['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats SPY B&H FAIL diff ([-+]?[0-9.]+)', g4['e_beats_spy_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g4['e_beats_spy_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g4['e_beats_spy_buyhold']['hi'], 0.00006)
    if not row104.rstrip().endswith('| KILL (0 of 5 gates) |'):
        t_fails.append('trial 104 verdict: row does not end with KILL (0 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 104 / H104 row: book SR %+.4f cum %+.2f%% vs SPY %+.4f / %+.2f%% vs SHY %+.4f verdict %s'
          % (o4['A_book']['sharpe'], o4['A_book']['cum'] * 100, o4['C_spy_buyhold_net']['sharpe'],
             o4['C_spy_buyhold_net']['cum'] * 100, o4['SHY_buyhold']['sharpe'], h104['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 104 / H104 row matches h104_results.json')

# ---------- trial 105 / H105 row vs h105_results.json ----------
h105_path = R('research/h105/h105_results.json')
if os.path.exists(h105_path):
    h105 = json.load(open(h105_path))
    row105 = next((l for l in lines if l.startswith('| 105 | H105 ')), None)
    if row105 is None:
        print('FAIL: trial 105 / H105 row not found in synthesis')
        sys.exit(1)
    c2n = row105.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 105 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 105 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o5 = h105['oos']
    g5 = h105['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o5['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o5['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o5['A_gross']['sharpe'])
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o5['A_book']['mdd'] * 100)
    chk_num('exposure', r'exposure ([-+]?[0-9.]+)', o5['exposure'], 0.00005)
    chk_num('round_trips', r'round trips ([0-9]+)', float(o5['round_trips_oos']), 0)
    chk_num('spy_sr', r'SPY B&H net ([-+]?[0-9.]+)', o5['C_spy_buyhold_net']['sharpe'])
    chk_num('spy_cum', r'SPY B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o5['C_spy_buyhold_net']['cum'] * 100)
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g5['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g5['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g5['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g5['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g5['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g5['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats SPY B&H FAIL diff ([-+]?[0-9.]+)', g5['e_beats_spy_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g5['e_beats_spy_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g5['e_beats_spy_buyhold']['hi'], 0.00006)
    if not row105.rstrip().endswith('| FAIL (1 of 5 gates) |'):
        t_fails.append('trial 105 verdict: row does not end with FAIL (1 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 105 / H105 row: book SR %+.4f cum %+.2f%% vs SPY %+.4f / %+.2f%% verdict %s'
          % (o5['A_book']['sharpe'], o5['A_book']['cum'] * 100, o5['C_spy_buyhold_net']['sharpe'],
             o5['C_spy_buyhold_net']['cum'] * 100, h105['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 105 / H105 row matches h105_results.json')

# ---------- trial 106 / H106 row vs h106_results.json ----------
h106_path = R('research/h106/h106_results.json')
if os.path.exists(h106_path):
    h106 = json.load(open(h106_path))
    row106 = next((l for l in lines if l.startswith('| 106 | H106 ')), None)
    if row106 is None:
        print('FAIL: trial 106 / H106 row not found in synthesis')
        sys.exit(1)
    c2n = row106.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 106 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 106 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o6 = h106['oos']
    g6 = h106['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o6['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o6['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o6['A_gross']['sharpe'])
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o6['A_book']['mdd'] * 100)
    chk_num('exposure', r'XLY share ([-+]?[0-9.]+)', o6['exposure_xly'], 0.00005)
    chk_num('round_trips', r'round trips ([0-9]+)', float(o6['round_trips_oos']), 0)
    chk_num('switches', r'switches ([0-9]+)', float(o6['switches_oos']), 0)
    chk_num('c_sr', r'C 50/50 B&H net ([-+]?[0-9.]+)', o6['C_50_50_buyhold_net']['sharpe'])
    chk_num('c_cum', r'C 50/50 B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o6['C_50_50_buyhold_net']['cum'] * 100)
    chk_num('spy_sr', r'and SPY ([-+]?[0-9.]+)', o6['SPY_buyhold']['sharpe'])
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g6['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g6['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g6['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g6['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g6['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g6['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats 50/50 B&H FAIL diff ([-+]?[0-9.]+)', g6['e_beats_5050_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats 50/50 B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g6['e_beats_5050_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats 50/50 B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g6['e_beats_5050_buyhold']['hi'], 0.00006)
    if not row106.rstrip().endswith('| FAIL (1 of 5 gates) |'):
        t_fails.append('trial 106 verdict: row does not end with FAIL (1 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 106 / H106 row: book SR %+.4f cum %+.2f%% vs 50/50 B&H %+.4f / %+.2f%% vs SPY %+.4f verdict %s'
          % (o6['A_book']['sharpe'], o6['A_book']['cum'] * 100, o6['C_50_50_buyhold_net']['sharpe'],
             o6['C_50_50_buyhold_net']['cum'] * 100, o6['SPY_buyhold']['sharpe'], h106['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 106 / H106 row matches h106_results.json')

# ---------- trial 107 / H107 row vs h107_results.json ----------
h107_path = R('research/h107/h107_results.json')
if os.path.exists(h107_path):
    h107 = json.load(open(h107_path))
    row107 = next((l for l in lines if l.startswith('| 107 | H107 ')), None)
    if row107 is None:
        print('FAIL: trial 107 / H107 row not found in synthesis')
        sys.exit(1)
    c2n = row107.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 107 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 107 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o7 = h107['oos']
    g7 = h107['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o7['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o7['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o7['A_gross']['sharpe'])
    chk_num('gross_cum', r'gross [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o7['A_gross']['cum'] * 100)
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o7['A_book']['mdd'] * 100)
    chk_num('distinct_sectors', r'distinct sectors ([0-9]+)', float(len(o7['distinct_sectors_held'])), 0)
    chk_num('episodes', r'episodes ([0-9]+)', float(o7['episodes_oos']), 0)
    chk_num('switches', r'switches ([0-9]+)', float(o7['switches_oos']), 0)
    chk_num('c_sr', r'C EW 9-sector B&H net ([-+]?[0-9.]+)', o7['C_ew_buyhold_net']['sharpe'])
    chk_num('c_cum', r'C EW 9-sector B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o7['C_ew_buyhold_net']['cum'] * 100)
    chk_num('c_mdd', r'C EW 9-sector B&H net [-+]?[0-9.]+ / [-+]?[0-9.]+% \(MDD ([-+]?[0-9.]+)%\)', o7['C_ew_buyhold_net']['mdd'] * 100)
    chk_num('spy_sr', r'and SPY ([-+]?[0-9.]+)', o7['SPY_buyhold']['sharpe'])
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g7['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g7['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g7['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g7['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g7['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g7['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats EW B&H FAIL diff ([-+]?[0-9.]+)', g7['e_beats_ew_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats EW B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g7['e_beats_ew_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats EW B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g7['e_beats_ew_buyhold']['hi'], 0.00006)
    if not row107.rstrip().endswith('| FAIL (1 of 5 gates) |'):
        t_fails.append('trial 107 verdict: row does not end with FAIL (1 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 107 / H107 row: book SR %+.4f cum %+.2f%% vs EW 9-sector B&H %+.4f / %+.2f%% vs SPY %+.4f verdict %s'
          % (o7['A_book']['sharpe'], o7['A_book']['cum'] * 100, o7['C_ew_buyhold_net']['sharpe'],
             o7['C_ew_buyhold_net']['cum'] * 100, o7['SPY_buyhold']['sharpe'], h107['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 107 / H107 row matches h107_results.json')

# ---------- trial 108 / H108 row vs h108_results.json ----------
h108_path = R('research/h108/h108_results.json')
if os.path.exists(h108_path):
    h108 = json.load(open(h108_path))
    row108 = next((l for l in lines if l.startswith('| 108 | H108 ')), None)
    if row108 is None:
        print('FAIL: trial 108 / H108 row not found in synthesis')
        sys.exit(1)
    c2n = row108.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 108 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 108 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o8 = h108['oos']
    g8 = h108['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o8['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o8['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o8['A_gross']['sharpe'])
    chk_num('gross_cum', r'gross [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o8['A_gross']['cum'] * 100)
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o8['A_book']['mdd'] * 100)
    chk_num('exposure', r'exposure ([-+]?[0-9.]+)', o8['exposure'], 0.00006)
    chk_num('round_trips', r'round trips ([0-9]+)', float(o8['round_trips_oos']), 0)
    chk_num('switches', r'switches ([0-9]+)', float(o8['switches_oos']), 0)
    chk_num('c_sr', r'SPY B&H net ([-+]?[0-9.]+)', o8['C_spy_buyhold_net']['sharpe'])
    chk_num('c_cum', r'SPY B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o8['C_spy_buyhold_net']['cum'] * 100)
    chk_num('c_mdd', r'SPY B&H net [-+]?[0-9.]+ / [-+]?[0-9.]+% \(MDD ([-+]?[0-9.]+)%\)', o8['C_spy_buyhold_net']['mdd'] * 100)
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g8['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g8['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g8['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g8['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g8['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g8['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats SPY B&H FAIL diff ([-+]?[0-9.]+)', g8['e_beats_spy_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g8['e_beats_spy_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g8['e_beats_spy_buyhold']['hi'], 0.00006)
    if not row108.rstrip().endswith('| FAIL (1 of 5 gates) |'):
        t_fails.append('trial 108 verdict: row does not end with FAIL (1 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 108 / H108 row: book SR %+.4f cum %+.2f%% vs SPY B&H %+.4f / %+.2f%% verdict %s'
          % (o8['A_book']['sharpe'], o8['A_book']['cum'] * 100, o8['C_spy_buyhold_net']['sharpe'],
             o8['C_spy_buyhold_net']['cum'] * 100, h108['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 108 / H108 row matches h108_results.json')

# ---------- trial 109 / H109 row vs h109_results.json ----------
h109_path = R('research/h109/h109_results.json')
if os.path.exists(h109_path):
    h109 = json.load(open(h109_path))
    row109 = next((l for l in lines if l.startswith('| 109 | H109 ')), None)
    if row109 is None:
        print('FAIL: trial 109 / H109 row not found in synthesis')
        sys.exit(1)
    c2n = row109.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 109 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 109 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o9 = h109['oos']
    g9 = h109['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o9['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o9['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o9['A_gross']['sharpe'])
    chk_num('gross_cum', r'gross [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o9['A_gross']['cum'] * 100)
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o9['A_book']['mdd'] * 100)
    chk_num('exposure', r'exposure ([-+]?[0-9.]+)', o9['exposure'], 0.00006)
    chk_num('round_trips', r'round trips ([0-9]+)', float(o9['round_trips_oos']), 0)
    chk_num('switches', r'switches ([0-9]+)', float(o9['switches_oos']), 0)
    chk_num('c_sr', r'SPY B&H net ([-+]?[0-9.]+)', o9['C_spy_buyhold_net']['sharpe'])
    chk_num('c_cum', r'SPY B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o9['C_spy_buyhold_net']['cum'] * 100)
    chk_num('c_mdd', r'SPY B&H net [-+]?[0-9.]+ / [-+]?[0-9.]+% \(MDD ([-+]?[0-9.]+)%\)', o9['C_spy_buyhold_net']['mdd'] * 100)
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g9['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g9['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g9['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g9['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g9['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g9['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats SPY B&H FAIL diff ([-+]?[0-9.]+)', g9['e_beats_spy_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g9['e_beats_spy_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g9['e_beats_spy_buyhold']['hi'], 0.00006)
    if not row109.rstrip().endswith('| FAIL (2 of 5 gates) |'):
        t_fails.append('trial 109 verdict: row does not end with FAIL (2 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 109 / H109 row: book SR %+.4f cum %+.2f%% vs SPY B&H %+.4f / %+.2f%% verdict %s'
          % (o9['A_book']['sharpe'], o9['A_book']['cum'] * 100, o9['C_spy_buyhold_net']['sharpe'],
             o9['C_spy_buyhold_net']['cum'] * 100, h109['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 109 / H109 row matches h109_results.json')

# ---------- trial 110 / H110 row vs h110_results.json ----------
h110_path = R('research/h110/h110_results.json')
if os.path.exists(h110_path):
    h110 = json.load(open(h110_path))
    row110 = next((l for l in lines if l.startswith('| 110 | H110 ')), None)
    if row110 is None:
        print('FAIL: trial 110 / H110 row not found in synthesis')
        sys.exit(1)
    c2n = row110.replace('\u2212', '-')
    t_fails = []

    def chk_num(name, pat, exp, tol=0.005):
        mm = re.search(pat, c2n)
        if not mm:
            t_fails.append('trial 110 %s: not parsable' % name)
        elif abs(float(mm.group(1)) - exp) > tol:
            t_fails.append('trial 110 %s: table %s vs json %.4f' % (name, mm.group(1), exp))

    o10 = h110['oos']
    g10 = h110['gates']
    chk_num('book_sr', r'book SR ([-+]?[0-9.]+)', o10['A_book']['sharpe'])
    chk_num('book_cum', r'book SR [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o10['A_book']['cum'] * 100)
    chk_num('gross_sr', r'\(gross ([-+]?[0-9.]+)', o10['A_gross']['sharpe'])
    chk_num('gross_cum', r'gross [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o10['A_gross']['cum'] * 100)
    chk_num('book_mdd', r'MDD ([-+]?[0-9.]+)%', o10['A_book']['mdd'] * 100)
    chk_num('exposure', r'exposure ([-+]?[0-9.]+)', o10['exposure'], 0.00006)
    chk_num('round_trips', r'round trips ([0-9]+)', float(o10['round_trips_oos']), 0)
    chk_num('switches', r'switches ([0-9]+)', float(o10['switches_oos']), 0)
    chk_num('c_sr', r'SPY B&H net ([-+]?[0-9.]+)', o10['C_spy_buyhold_net']['sharpe'])
    chk_num('c_cum', r'SPY B&H net [-+]?[0-9.]+ / ([-+]?[0-9.]+)%', o10['C_spy_buyhold_net']['cum'] * 100)
    chk_num('c_mdd', r'SPY B&H net [-+]?[0-9.]+ / [-+]?[0-9.]+% \(MDD ([-+]?[0-9.]+)%\)', o10['C_spy_buyhold_net']['mdd'] * 100)
    chk_num('gate_a_lo', r'\(a\) FAIL \[([-+]?[0-9.]+)', g10['a_beta']['lo'], 0.00006)
    chk_num('gate_a_hi', r'\(a\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g10['a_beta']['hi'], 0.00006)
    chk_num('gate_b_lo', r'\(b\) FAIL \[([-+]?[0-9.]+)', g10['b']['lo'], 0.00006)
    chk_num('gate_b_hi', r'\(b\) FAIL \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g10['b']['hi'], 0.00006)
    chk_num('gate_c_blocks', r'\(c\) PASS ([0-9]+)/7 negative', float(g10['c2']['negative_blocks']), 0)
    chk_num('gate_d_p95', r'null p95 ([-+]?[0-9.]+)', g10['d_null']['null_p95'], 0.00006)
    chk_num('gate_e_diff', r'\(e\) beats SPY B&H FAIL diff ([-+]?[0-9.]+)', g10['e_beats_spy_buyhold']['diff'], 0.00006)
    chk_num('gate_e_lo', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[([-+]?[0-9.]+)', g10['e_beats_spy_buyhold']['lo'], 0.00006)
    chk_num('gate_e_hi', r'\(e\) beats SPY B&H FAIL diff [-+]?[0-9.]+ CI \[[-+]?[0-9.]+, ([-+]?[0-9.]+)\]', g10['e_beats_spy_buyhold']['hi'], 0.00006)
    if not row110.rstrip().endswith('| FAIL (1 of 5 gates) |'):
        t_fails.append('trial 110 verdict: row does not end with FAIL (1 of 5 gates)')
    print(('OK  ' if not t_fails else 'FAIL'), 'trial 110 / H110 row: book SR %+.4f cum %+.2f%% vs SPY B&H %+.4f / %+.2f%% verdict %s'
          % (o10['A_book']['sharpe'], o10['A_book']['cum'] * 100, o10['C_spy_buyhold_net']['sharpe'],
             o10['C_spy_buyhold_net']['cum'] * 100, h110['verdict']))
    if t_fails:
        print('FAIL: %d mismatches' % len(t_fails))
        for f in t_fails:
            print('  -', f)
        sys.exit(1)
    print('PASS: trial 110 / H110 row matches h110_results.json')


# ---------- generic check for trials 111-124 rows vs their results JSONs ----------
# For each trial: row present, verdict cell starts with the JSON verdict headline,
# the book net SR parsed from the row matches the JSON, and the benchmark (C) SR matches.
def _signed(x):
    return ('%+.4f' % x)


def _parse_field(pattern, text):
    mm = re.search(pattern, text)
    if not mm:
        return None
    return float(mm.group(1).replace('\u2212', '-'))


_FOR_FAIL = []
# Durable bound 2026-12-26 (Koda-Trader): the literal range was bumped by hand by each trial's
# bookkeeping and lagged the newest trial (same class of bug as the record audit's HIDS).
# Follow the livelab counter instead; the bookkeeping only rewrites the literal line above.
_lab = open(R('research/livelab.md'), encoding='utf-8', errors='replace').read()
_cm = re.search(r'Trial counter:\s*\*\*(\d+)\*\*', _lab)
_last = int(_cm.group(1)) if _cm else 205
# Durable H-id map 2026-12-26 (Koda-Trader): H ids no longer always equal the trial number
# (trial 217 = H218, trial 218 = H219 after the H217 renumber), so find each trial's results
# JSON and H id from the JSON's own "trial" / "h" fields instead of assuming id == number.
_trial_map = {}
for _d in sorted(os.listdir(R('research'))):
    _dd = R('research/' + _d)
    if not os.path.isdir(_dd) or not re.match(r'^h\d+$', _d):
        continue
    for _fn in sorted(os.listdir(_dd)):
        if _fn.endswith('_results.json'):
            try:
                _jj = json.load(open(os.path.join(_dd, _fn), encoding='utf-8'))
            except Exception:
                continue
            _tn = _jj.get('trial')
            if isinstance(_tn, int):
                _trial_map.setdefault(_tn, (os.path.join(_dd, _fn), _jj.get('h')))
    # 2026-12-27 (Koda-Trader): some lanes store results under another name
    # (e.g. H321: lab_fx_vol_target_ew4.json). Accept any other *.json whose
    # top-level 'trial' is an int and which carries a verdict and a prereg sha.
    for _fn in sorted(os.listdir(_dd)):
        if _fn.endswith('.json') and not _fn.endswith('_results.json'):
            try:
                _jj = json.load(open(os.path.join(_dd, _fn), encoding='utf-8'))
            except Exception:
                continue
            _tn = _jj.get('trial')
            if isinstance(_tn, int) and isinstance(_jj.get('verdict'), str) and _jj.get('prereg_sha256'):
                _trial_map.setdefault(_tn, (os.path.join(_dd, _fn), _jj.get('h') or _jj.get('hypothesis')))
for _n in range(111, _last + 1):
    _hit = _trial_map.get(_n)
    if _hit is None:
        continue
    _jp, _hid = _hit
    _j = json.load(open(_jp))
    _hid = _hid or ('H%d' % _n)
    _row = next((l for l in lines if l.startswith('| %d | %s ' % (_n, _hid))), None)
    if _row is None:
        print('FAIL: trial %d / %s row not found in synthesis' % (_n, _hid))
        sys.exit(1)
    _cells = [c.strip() for c in _row.strip().strip('|').split('|')]
    _f = []
    _jv = _j.get('verdict') or _j.get('family_verdict')
    if not _jv:
        _arms = _j.get('arms')
        if isinstance(_arms, list) and _arms:
            _jv = _arms[0].get('verdict')
        elif isinstance(_arms, dict) and _arms:
            _jv = list(_arms.values())[0].get('verdict')
    if _jv and not _cells[-1].startswith(str(_jv).split()[0]):
        _f.append('trial %d verdict: table %r vs json %r' % (_n, _cells[-1], _jv))
    # expected book net SR and benchmark SR from the JSON
    _net = None
    _bench = None
    if isinstance(_j.get('oos'), dict):
        _o = _j['oos']
        for _k in ('A_book', 'book_net'):
            if isinstance(_o.get(_k), dict):
                _net = _o[_k].get('sharpe', _o[_k].get('sr'))
        for _k in ('C_ew_buyhold', 'C_spy_buyhold_net', 'C_ew_buyhold_net'):
            if isinstance(_o.get(_k), dict):
                _bench = _o[_k].get('sharpe')
    elif isinstance(_j.get('book_net'), dict):
        _net = _j['book_net'].get('sr')
        if isinstance(_j.get('bench_ew_basket'), dict):
            _bench = _j['bench_ew_basket'].get('sr')
        elif isinstance(_j.get('bench_ew_buyhold'), dict):
            _bench = _j['bench_ew_buyhold'].get('sr')
    elif isinstance(_j.get('book'), dict) and 'net_sr' in _j['book']:
        # 2026-12-27 (Koda-Trader): H321-style schema {book:{net_sr}, benchmark:{net_sr}}
        _net = _j['book'].get('net_sr')
        if isinstance(_j.get('benchmark'), dict):
            _bench = _j['benchmark'].get('net_sr')
    elif isinstance(_j.get('arms'), dict):
        _a0 = list(_j['arms'].values())[0]
        _net = _a0.get('book_net_sr')
        _bench = _a0.get('bench_sr')
    elif isinstance(_j.get('arms'), list) and _j['arms']:
        _a0 = _j['arms'][0]
        _net = _a0.get('A_book', {}).get('sharpe')
        _bench = _a0.get('C_spy_buyhold_net', {}).get('sharpe')
    # ignore any descriptive secondary-window text (it may contain its own 'bench' number)
    _row_main = _row.split('; secondary')[0]
    # parse from the row: \"book net SR -0.8907\" / \"book SR -0.5366\"
    _t_net = _parse_field(r'book net SR\s+\*{0,2}([+\-]?[0-9.]+)', _row_main)
    if _t_net is None:
        _t_net = _parse_field(r'book SR\s+\*{0,2}([+\-]?[0-9.]+)', _row)
    if _t_net is None:
        _t_net = _parse_field(r'net SR\s+\*{0,2}([+\-]?[0-9.]+)', _row)
    if _net is not None and _t_net is not None and abs(_t_net - _net) > 0.00006:
        _f.append('trial %d book net SR: table %s vs json %.6f' % (_n, _t_net, _net))
    if _net is not None and _t_net is None:
        _f.append('trial %d book net SR not parsable from row' % _n)
    # benchmark: first number following 'B&H net', 'B&H', 'bench', 'buy-and-hold net'
    _t_bench = None
    for _pat in (r'B&H net\s+\*{0,2}([+\-]?[0-9.]+)', r'B&H\s+\*{0,2}([+\-]?[0-9.]+)',
                  r'bench\s+\*{0,2}([+\-]?[0-9.]+)', r'buy-and-hold net\s+\*{0,2}([+\-]?[0-9.]+)',
                  r'\bvs EW\s+\*{0,2}([+\-]?[0-9.]+)'):
        _t_bench = _parse_field(_pat, _row_main)
        if _t_bench is not None:
            break
    if _bench is not None and _t_bench is not None and abs(_t_bench - _bench) > 0.00006:
        _f.append('trial %d bench SR: table %s vs json %.6f' % (_n, _t_bench, _bench))
    print(('OK  ' if not _f else 'FAIL'), 'trial %d / %s row: net SR %s json %s | bench SR %s json %s | verdict %s' % (
        _n, _hid, ('%.4f' % _t_net) if _t_net is not None else 'n/a',
        ('%.4f' % _net) if _net is not None else 'n/a',
        ('%.4f' % _t_bench) if _t_bench is not None else 'n/a',
        ('%.4f' % _bench) if _bench is not None else 'n/a', _jv))
    if _f:
        print('FAIL: %d mismatches' % len(_f))
        for _x in _f:
            print('  -', _x)
        sys.exit(1)
    print('PASS: trial %d / %s row matches %s' % (_n, _hid, os.path.basename(_jp)))
