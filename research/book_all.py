#!/usr/bin/env python3
"""Book every lab trial into the record files, idempotently.

After each Live-strategy-lab run the results JSON exists but the record files can
lag: the synthesis table row, the H_TRIAL_REGISTRY row (and its counter), the
CURRENT STATE block and the paper-book row (which quotes live.json). This script
closes those gaps in the safe order and re-runs the checkers at the end.

Nothing is invented: every number comes from the trial's own results JSON and
every step is a no-op when the record is already current.

Usage: python3 research/book_all.py [--dry-run]
Writes: trading-edge-synthesis-2026-12-21.md, synthesis_snapshot.md,
        build_h_trial_registry.py, H_TRIAL_REGISTRY.md, mechanism_catalog.json
Paper research only; no trial is run and no sealed file is modified.
"""
import glob, json, os, re, shutil, subprocess, sys

RES = '/home/cua/workspace/goldmine/research'
DRY = '--dry-run' in sys.argv
PY = sys.executable


def sh(cmd, check=True):
    r = subprocess.run(cmd, cwd='/home/cua/workspace/goldmine', capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit('FAILED: %s\n%s\n%s' % (' '.join(cmd), r.stdout[-2000:], r.stderr[-2000:]))
    return r


def trial_files():
    """trial number -> results path (standard *_results.json first, then lab_*.json)."""
    out = {}
    for p in sorted(glob.glob(RES + '/h*/*.json')):
        base = os.path.basename(p)
        if base.startswith('verify_') or '.bak' in base:
            continue
        try:
            j = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        t = j.get('trial')
        if not isinstance(t, int):
            continue
        if t not in out or (base.endswith('_results.json') and not out[t].endswith('_results.json')):
            out[t] = p
    return out


def counter():
    s = open(RES + '/livelab.md', encoding='utf-8', errors='replace').read()
    return int(re.search(r'Trial counter: \*\*(\d+)\*\*', s).group(1))


def main():
    C = counter()
    TF = trial_files()
    print('counter %d | %d trial JSONs' % (C, len(TF)))
    missing_json = [n for n in range(1, C + 1) if n not in TF]
    if missing_json:
        print('trials with no results JSON (cannot be booked from data): %s' % missing_json[:20])

    # 1. paper-book row quotes live.json, which the arena automation rewrites
    if os.path.exists(RES + '/fx_bar_dates/sync_paper_book_row.py'):
        r = sh([PY, 'research/fx_bar_dates/sync_paper_book_row.py'], check=False)
        print('paper-book row:', (r.stdout or r.stderr).strip()[:200])

    # 2. synthesis rows (the helper is idempotent)
    syn = open(RES + '/trading-edge-synthesis-2026-12-21.md', encoding='utf-8').read()
    missing_syn = []
    for n in sorted(TF):
        if n < 111:
            continue  # trials 1-110 predate the checker's validated range; historical gaps are left alone
        j = json.load(open(TF[n], encoding='utf-8'))
        hid = j.get('h') or j.get('hypothesis') or 'H%d' % n
        if not re.search(r'^\| %d \| %s ' % (n, re.escape(hid)), syn, re.M):
            missing_syn.append(n)
    print('synthesis rows missing: %s' % (missing_syn or 'none'))
    for n in missing_syn:
        # the helper is keyed by the H number (its folder research/h<H>), not the trial number
        _j = json.load(open(TF[n], encoding='utf-8'))
        _hid_n = int(re.sub(r'\D', '', _j.get('h') or _j.get('hypothesis') or str(n)))
        r = sh([PY, 'research/pit_probe/add_synthesis_row.py', str(_hid_n)], check=False)
        print('  row %d: %s' % (n, (r.stdout or r.stderr).strip().splitlines()[-1][:160]))

    # 3. registry rows + counter
    src = open(RES + '/build_h_trial_registry.py', encoding='utf-8').read()
    have = {int(m.group(1)) for m in re.finditer(r'^add\((\d+),', src, re.M)}
    missing_reg = [n for n in sorted(TF) if n not in have]
    print('registry rows missing: %s' % (missing_reg[:20] or 'none'))
    if missing_reg and not DRY:
        bak = RES + '/build_h_trial_registry.py.bak.bookall'
        shutil.copyfile(RES + '/build_h_trial_registry.py', bak)
        try:
            for n in missing_reg:
                src = open(RES + '/build_h_trial_registry.py', encoding='utf-8').read()
                jf = TF[n]
                j = json.load(open(jf, encoding='utf-8'))
                hid = j.get('h') or j.get('hypothesis') or 'H%d' % n
                rel = os.path.relpath(jf, '/home/cua/workspace/goldmine')
                rel_res = os.path.relpath(jf, RES)  # e.g. h330/lab_....json - the folder is named by H id, not trial number
                book = j.get('book_net') or j.get('book') or {}
                bench = j.get('bench_ew_basket') or j.get('benchmark') or {}
                gates = j.get('gates') or {}
                passes = []
                for k in 'abcd':
                    g = gates.get(k) if gates else j.get('gate_' + k)
                    if isinstance(g, dict) and (g.get('pass') if 'pass' in g else g.get('pass_')):
                        passes.append(k)
                bsr = book.get('sr', book.get('net_sr'))
                be_sr = bench.get('sr', bench.get('net_sr'))
                note = ('%s %s: %s - %s, %d of 4 gates (%s). OOS %s bars %s..%s: net SR %s cum %s%% vs EW %s / %s%%. '
                        'Every number is in %s (booked by research/book_all.py; see the JSON for the gate detail).'
                        % (hid, j.get('family') or 'see livelab', j.get('title') or j.get('name') or hid, j.get('verdict'), len(passes),
                           ('only ' + ','.join(passes) + ' PASS') if passes else 'none',
                           j.get('oos_bars'), j.get('oos_start'), j.get('oos_end'),
                           ('%+.4f' % bsr) if bsr is not None else 'n/a', ('%+.2f' % (100 * book['cum'])) if book.get('cum') is not None else 'n/a',
                           ('%+.4f' % be_sr) if be_sr is not None else 'n/a', ('%+.2f' % (100 * bench['cum'])) if bench.get('cum') is not None else 'n/a', rel))
                anchor = "add(%d, " % (n - 1)
                i = src.find(anchor)
                if i < 0:
                    print('  trial %d: no add(%d) anchor - skipped' % (n, n - 1)); continue
                jl = src.find('\n', i)
                block = "\nh%d = json.load(open(f'{P}/%s'))\nadd(%d, '%s', 'DONE', h%d['verdict'] + ' (%d of 4 gates)', %s)" % (
                    n, rel_res, n, hid, n, len(passes), repr(note))
                open(RES + '/build_h_trial_registry.py', 'w', encoding='utf-8').write(src[:jl] + block + src[jl:])
                print('  registry row %d / %s added' % (n, hid))
            cur = open(RES + '/build_h_trial_registry.py', encoding='utf-8').read()
            cur = re.sub(r"out\.append\('\*\*Trial counter: \d+\*\*", "out.append('**Trial counter: %d**" % C, cur, count=1)
            open(RES + '/build_h_trial_registry.py', 'w', encoding='utf-8').write(cur)
            r = sh([PY, 'research/build_h_trial_registry.py'], check=False)
            if r.returncode != 0:
                shutil.copyfile(bak, RES + '/build_h_trial_registry.py')
                raise SystemExit('registry rebuild FAILED - source restored from backup\n' + r.stdout[-1500:] + r.stderr[-1500:])
            print('  registry rebuilt:', (r.stdout or '').strip().splitlines()[-1][:160])
        finally:
            pass

    # 4. CURRENT STATE block (reads every results JSON)
    if not DRY:
        r = sh([PY, 'research/build_current_state.py'], check=False)
        print('CURRENT STATE regenerated:', r.returncode == 0)

    # 5. checkers
    for chk in ('check_synthesis_numbers.py', 'check_results_schema.py', 'check_trial_ids.py'):
        r = sh([PY, 'research/' + chk], check=False)
        last = ((r.stdout or '').strip().splitlines() or [''])[-1]
        print('%s: exit %d | %s' % (chk, r.returncode, last[:200]))


main()
