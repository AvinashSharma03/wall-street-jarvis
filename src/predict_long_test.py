"""Long-history check of the v4 breadth filter.

Downloads about 10 years of daily prices to a separate cache, then tests v3 and
v4 with/without the breadth filter on 2018-2023, 2024 and 2025-2026.

The universe is today's index membership, so old years have survivorship bias.
This is a research test only. It does not touch the live price cache or the
daily prediction table.

Run:  python -m src.predict_long_test
"""
import json
import os
import time
from datetime import date, datetime

import config
from . import momentum as mom
from . import predict as pr
from . import predict_rule_test as t

LONG_FILE = os.path.join(config.CACHE_DIR, "prices_daily_long.json")
OUT_PATH = os.path.join(config.STATE_DIR, "predict_long_test.json")
PERIOD = "10y"

RULES = [
    ("v3_52w_high", "v3: new 52-week high, above 50DMA",
     "ma50 > 0 and brk == 1", "dh"),
    ("v4_base", "v4 old: 100-day high, 3-month strength, above 50DMA",
     "ma50 > 0 and ret63 > 0 and brk100 == 1", "ret63"),
    ("v4_breadth50", "v4 + breadth at least 50%",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 50", "ret63"),
    ("v4_breadth55", "v4 + breadth at least 55%",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 55", "ret63"),
    ("v4_breadth60", "v4 + breadth at least 60% (current v4)",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 60", "ret63"),
    ("v4_breadth65", "v4 + breadth at least 65%",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 65", "ret63"),
]

PERIODS = [
    ("2018-2023", "2018-01-01", "2023-12-31"),
    ("2024", "2024-01-01", "2024-12-31"),
    ("2025-2026", "2025-01-01", "2026-12-24"),
    ("2018-2026", "2018-01-01", "2026-12-24"),
]


def _save_long(data, bench):
    payload = {"_fetched_at": datetime.now().isoformat(), "_period": PERIOD,
               "data": data, "bench": bench}
    tmp = LONG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    os.replace(tmp, LONG_FILE)


def fetch_long(verbose=True):
    """Load the 10-year cache, or download missing symbols into it."""
    data, bench = {}, []
    if os.path.exists(LONG_FILE):
        try:
            with open(LONG_FILE, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if payload.get("_period") == PERIOD:
                data = payload.get("data") or {}
                bench = payload.get("bench") or []
                if (payload.get("_fetched_at", "")[:10] == date.today().isoformat()
                        and len(data) >= 600 and bench):
                    if verbose:
                        print(f"Long cache: {len(data)} symbols, {len(bench)} index days")
                    return data, bench
        except Exception:  # noqa: BLE001
            data, bench = {}, []
    import yfinance as yf

    syms = mom.universe_symbols()
    todo = [s for s in syms if not data.get(s)]
    if verbose:
        print(f"Long prices: {len(todo)} tickers to fetch ({len(syms) - len(todo)} cached)")
    if not bench:
        bench = mom._dl_bars(yf, [mom.BENCH_YAHOO], period=PERIOD).get(mom.BENCH_YAHOO) or []
        _save_long(data, bench)
    for i in range(0, len(todo), 40):
        batch = todo[i:i + 40]
        yticks = [mom.to_yahoo(s) for s in batch]
        got = mom._dl_bars(yf, yticks, period=PERIOD)
        for s, y in zip(batch, yticks):
            data[s] = got.get(y) or data.get(s) or []
        _save_long(data, bench)
        if verbose:
            print(f"  long prices {min(i + 40, len(todo))}/{len(todo)}")
        time.sleep(1.0)
    mom.exchange_fallback(yf, syms, data, bench, period=PERIOD, verbose=verbose,
                          label="long")
    _save_long(data, bench)
    return data, bench


def run_long(verbose=True, save=True):
    cache, bench = fetch_long(verbose=verbose)
    big, cal, close_arr, cal_idx, _bs, _sma = pr._v3_frame(cache, bench, allow_late=True)
    if verbose:
        print(f"Long dataset: {len(big):,} stock-days, {big['symbol'].nunique()} stocks, "
              f"{big['date'].min()} to {big['date'].max()}")
    big = t._add_quant(bench, big)
    results = {}
    for rid, label, cond, rank in RULES:
        results[rid] = {"label": label, "periods": {}}
        for pname, start, end in PERIODS:
            rows = t._simulate(big, cal, cal_idx, close_arr, cond, rank, start=start, end=end)
            ct = pr._call_test(rows) or {}
            tot = ct.get("total") or {}
            ms = ct.get("month_summary") or {}
            years = {y["year"]: {"avg_pct": y["avg_pct"], "win_pct": y["win_pct"],
                                 "median_pct": y["median_pct"], "calls": y["calls"]}
                     for y in ct.get("years", [])}
            results[rid]["periods"][pname] = {
                "calls": tot.get("calls", 0), "avg_pct": tot.get("avg_pct"),
                "median_pct": tot.get("median_pct"), "win_pct": tot.get("win_pct"),
                "worst_pct": tot.get("worst_pct"), "avg_days": tot.get("avg_days"),
                "active_months": ms.get("active"), "negative_months": ms.get("negative"),
                "unique_symbols": len({r["symbol"] for r in rows}),
                "years": years,
            }
            if verbose:
                print(f"{pname:10s} {rid:13s} calls {results[rid]['periods'][pname]['calls']:>4}  "
                      f"avg {results[rid]['periods'][pname]['avg_pct']:>6.2f}%  "
                      f"median {results[rid]['periods'][pname]['median_pct']:>6.2f}%  "
                      f"win {results[rid]['periods'][pname]['win_pct']:>5.1f}%  "
                      f"neg {results[rid]['periods'][pname]['negative_months']:>2}/"
                      f"{results[rid]['periods'][pname]['active_months']:<2}  "
                      f"worst {results[rid]['periods'][pname]['worst_pct']:>6.1f}%")
    payload = {
        "as_of": cal[-1],
        "first_date": big["date"].min(),
        "period": PERIOD,
        "symbols_in_cache": len(cache),
        "symbols_used": int(big["symbol"].nunique()),
        "exit": {"tp_pct": config.PREDICT_CALL_TP_PCT,
                  "stop_pct": config.PREDICT_CALL_STOP_PCT,
                  "max_hold_days": config.PREDICT_CALL_MAX_HOLD_DAYS},
        "rule": "Same universe, Nifty market filter, one call a day, entry at close, before costs.",
        "note": "Universe is today's index membership, so old years have survivorship bias.",
        "results": results,
    }
    if save:
        tmp = OUT_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=1)
        os.replace(tmp, OUT_PATH)
    return payload


def main():
    data = run_long()
    print(f"\nAs of {data['as_of']} · {data['first_date']} to {data['as_of']} · "
          f"{data['symbols_used']} stocks")
    print(f"Saved {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
