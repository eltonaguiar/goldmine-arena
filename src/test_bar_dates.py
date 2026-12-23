#!/usr/bin/env python3
"""
Offline tests for engine.bar_dates (daily bar date labels in the exchange timezone).

Background (2026-12-23): Yahoo returns daily bars stamped at exchange-local midnight in
epoch seconds. For FX (exchangeTimezoneName Europe/London) that is 00:00Z in winter but
23:00Z of the PREVIOUS UTC day during British Summer Time. `pd.to_datetime(ts,
unit="s").normalize()` took the naive UTC date, shifted every BST bar one day early,
and produced Sunday-labelled FX rows and missing Fridays. `bar_dates` converts to the
exchange's own timezone first and then takes the calendar date.

Run:  python3 src/test_bar_dates.py      or      python3 -m pytest src/test_bar_dates.py -q
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from engine import bar_dates  # noqa: E402

UTC = "UTC"


def _epochs(dts):
    return [int(pd.Timestamp(d, tz=UTC).timestamp()) for d in dts]


def test_fx_bst_sunday_2300z_is_monday_in_london():
    # Yahoo FX bar: Europe/London local midnight on Monday 2024-04-01 is 2024-03-31 23:00Z.
    ts = _epochs(["2024-03-28 00:00", "2024-03-29 00:00", "2024-03-31 23:00",
                   "2024-04-01 23:00", "2024-04-02 23:00", "2024-04-03 23:00",
                   "2024-04-04 23:00"])
    meta = {"exchangeTimezoneName": "Europe/London"}
    idx = bar_dates(ts, meta)
    assert [d.strftime("%Y-%m-%d") for d in idx] == [
        "2024-03-28", "2024-03-29", "2024-04-01", "2024-04-02",
        "2024-04-03", "2024-04-04", "2024-04-05"]
    assert list(idx.day_of_week) == [3, 4, 0, 1, 2, 3, 4]
    assert (idx.day_of_week == 6).sum() == 0


def test_fx_winter_0000z_keeps_the_same_date():
    ts = _epochs(["2024-01-01 00:00", "2024-01-02 00:00", "2024-01-03 00:00"])
    idx = bar_dates(ts, {"exchangeTimezoneName": "Europe/London"})
    assert [d.strftime("%Y-%m-%d") for d in idx] == ["2024-01-01", "2024-01-02", "2024-01-03"]
    assert list(idx.day_of_week) == [0, 1, 2]


def test_us_equity_midday_utc_stamp_same_date():
    # AAPL/SPY daily bars: 14:30Z (09:30 New York).
    ts = _epochs(["2024-03-29 14:30", "2024-04-01 14:30"])
    idx = bar_dates(ts, {"exchangeTimezoneName": "America/New_York"})
    assert [d.strftime("%Y-%m-%d") for d in idx] == ["2024-03-29", "2024-04-01"]


def test_vix_and_futures_stamps_same_date():
    vix = _epochs(["2024-04-01 08:00", "2024-04-02 08:00"])
    assert [d.strftime("%Y-%m-%d") for d in bar_dates(vix, {"exchangeTimezoneName": "America/Chicago"})] == [
        "2024-04-01", "2024-04-02"]
    fut = _epochs(["2024-04-01 05:00", "2024-04-01 14:00", "2024-04-02 05:00"])
    assert [d.strftime("%Y-%m-%d") for d in bar_dates(fut, {"exchangeTimezoneName": "America/New_York"})] == [
        "2024-04-01", "2024-04-01", "2024-04-02"]


def test_crypto_utc_stamp_same_date():
    ts = _epochs(["2024-04-01 00:00", "2024-04-02 00:00"])
    idx = bar_dates(ts, {"exchangeTimezoneName": "UTC"})
    assert [d.strftime("%Y-%m-%d") for d in idx] == ["2024-04-01", "2024-04-02"]


def test_missing_or_unknown_timezone_falls_back_to_utc_date():
    ts = _epochs(["2024-03-31 23:00", "2024-04-01 00:00"])
    for meta in (None, {}, {"exchangeTimezoneName": ""}, {"exchangeTimezoneName": "Not/AZone"}):
        idx = bar_dates(ts, meta)
        assert [d.strftime("%Y-%m-%d") for d in idx] == ["2024-03-31", "2024-04-01"], meta


def test_dst_transition_has_no_duplicate_dates():
    # London: clocks go forward 2024-03-31 01:00Z. Yahoo stamps 2024-03-29 00:00Z, then 2024-03-31 23:00Z
    # (Monday 2024-04-01), then 2024-04-01 23:00Z (Tuesday 2024-04-02) ...
    ts = _epochs(["2024-03-28 00:00", "2024-03-29 00:00", "2024-03-31 23:00",
                   "2024-04-01 23:00", "2024-04-02 23:00"])
    idx = bar_dates(ts, {"exchangeTimezoneName": "Europe/London"})
    assert idx.is_unique
    assert list(idx.day_of_week) == [3, 4, 0, 1, 2]


def test_live_yahoo_fx_has_no_weekend_rows():
    """Live check (needs network): the 5y Yahoo chart for EURUSD=X, labelled through bar_dates,
    has weekdays only, while the naive UTC date has Sunday rows."""
    try:
        import json
        import urllib.request
        req = urllib.request.Request(
            "https://query1.finance.yahoo.com/v8/finance/chart/EURUSD=X?range=5y&interval=1d",
            headers={"User-Agent": "Mozilla/5.0"})
        j = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())["chart"]["result"][0]
    except Exception as exc:  # offline: skip, never fail
        print("SKIP live yahoo check:", exc)
        return
    ts = j["timestamp"]
    meta = j.get("meta")
    fixed = bar_dates(ts, meta)
    naive = pd.to_datetime(ts, unit="s").normalize()
    assert (fixed.day_of_week >= 5).sum() == 0, "exchange-local dates must have no weekend rows"
    assert (naive.day_of_week >= 5).sum() > 0, "naive UTC dates are expected to show weekend rows"
    assert len(set(fixed)) == len(ts), "no duplicate dates after conversion"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("ALL %d TESTS PASSED" % len(fns))
