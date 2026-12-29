"""Realistic check of the v3 daily rule: next-day entry and trading costs.

The older tests in `src.predict` assume the fill is the same close that gives
the signal, and they ignore costs. That flatters the result. This script keeps
the exact v3 rule (market filter, 52-week high, 50 DMA, one call a day, rank by
`dh`, +6% target, 18% trailing stop, 18-day cap) and changes only the fill and
the cost:

  - Signal at a close. The buy happens at the NEXT day's close.
  - 0.25% round-trip cost (brokerage, STT, slippage) is taken off each call.
  - Exits use the closing price. A gap below the stop exits at that close, so
    the loss can be larger than 18%.

It also shows the old test (same-close entry, no costs) beside it, and reports
2024 (not used to pick the v3 settings), 2025, 2026 and the full span. The
universe is today's index list, so there is survivorship bias.

Run:  python -m src.replay
Writes: state/replay.json
"""
import json
import os

import config
from . import momentum as mom
from . import predict as pr

OUT_PATH = os.path.join(config.STATE_DIR, "replay.json")
COST_PCT = 0.25
PERIODS = [
    ("2024", "2024-01-01", "2024-12-31"),
    ("2025", "2025-01-01", "2025-12-31"),
    ("2026", "2026-01-01", "2026-12-31"),
    ("2024-2026", "2024-01-01", "2026-12-31"),
]
VARIANTS = [
    ("next_close_costs", "Next-day close entry, 0.25% costs", "next_close", COST_PCT),
    ("same_close_nocost", "Same-day close entry, no costs (old test)", "same_close", 0.0),
]


def _simulate(big, cal, cal_idx, close_arr, start, end, entry_mode, cost_pct):
    sub = big[(big["date"] >= start) & (big["date"] <= end)]
    sub = sub[(sub["mkt50"] > 0) & (sub["close"] >= config.PREDICT_MIN_PRICE)
              & (sub["turnover_cr"] >= config.PREDICT_MIN_TURNOVER_CR)]
    sub = sub[(sub["brk"] >= 1) & (sub["ma50"] > 0)]
    by = {}
    for d, g in sub.sort_values(["date", "dh"], ascending=[True, False]).groupby("date", sort=True):
        by[str(d)] = g["symbol"].tolist()
    open_until = {}
    rows = []
    for d in sorted(by):
        i0 = cal_idx.get(d)
        if i0 is None:
            continue
        taken = 0
        for sym in by[d]:
            if taken >= int(config.PREDICT_CALL_MAX_PER_DAY):
                break
            if open_until.get(sym, "") >= d:
                continue
            arr = close_arr.get(sym)
            if arr is None:
                continue
            if entry_mode == "next_close":
                i1 = i0 + 1
                if i1 >= len(cal):
                    continue
                entry = float(arr[i1])
            else:
                i1 = i0
                entry = float(arr[i0])
            if not (entry == entry and entry > 0):
                continue
            exitp, days, exit_date, reason, _peak = pr._exit_call(arr, i1, cal, entry)
            if exitp is None:
                continue
            open_until[sym] = exit_date
            taken += 1
            gross = (exitp / entry - 1.0) * 100.0
            rows.append({"date": d, "entry_date": cal[i1], "symbol": sym,
                         "entry": round(entry, 2), "exit": round(exitp, 2),
                         "exit_date": exit_date, "days": days, "reason": reason,
                         "ret_pct": round(gross - cost_pct, 2)})
    return rows


def run(verbose=True, save=True):
    cache, bench = mom.fetch_daily(refresh=False, verbose=False)
    big, cal, close_arr, cal_idx, _bs, _sma = pr._v3_frame(cache, bench)
    variants = []
    for vid, label, mode, cost in VARIANTS:
        periods = {}
        for pname, start, end in PERIODS:
            rows = _simulate(big, cal, cal_idx, close_arr, start, end, mode, cost)
            ct = pr._call_test(rows) or {}
            tot = ct.get("total") or {}
            periods[pname] = {
                "calls": tot.get("calls", 0), "avg_pct": tot.get("avg_pct"),
                "median_pct": tot.get("median_pct"), "win_pct": tot.get("win_pct"),
                "avg_days": tot.get("avg_days"), "worst_pct": tot.get("worst_pct"),
                "best_pct": tot.get("best_pct"),
            }
            if verbose:
                print(f"{vid:18s} {pname:10s} calls {periods[pname]['calls']:>3}  "
                      f"avg {periods[pname]['avg_pct']}%  win {periods[pname]['win_pct']}%  "
                      f"worst {periods[pname]['worst_pct']}%")
        variants.append({"id": vid, "label": label, "cost_pct": cost, "periods": periods})
    payload = {
        "as_of": cal[-1],
        "first_date": cal[0],
        "cost_pct": COST_PCT,
        "exit": {"tp_pct": config.PREDICT_CALL_TP_PCT,
                 "stop_pct": config.PREDICT_CALL_STOP_PCT,
                 "max_hold_days": config.PREDICT_CALL_MAX_HOLD_DAYS},
        "periods": [p[0] for p in PERIODS],
        "variants": variants,
        "method": ("Same v3 rule (Nifty 50 above its 50-day average, new 52-week high, "
                   "above the 50-day average, one call a day, strongest breakout (furthest above the old 52-week high), +6% target, "
                   "18% trailing stop from the highest close, 18-day cap). New variant: signal "
                   "at a close, buy at the next day's close, 0.25% round-trip costs. Exits at "
                   "a close. 2024 was not used to pick the v3 settings."),
        "note": ("Universe is today's index membership (survivorship bias). Some calls still "
                 "open at the end are left out. Real fills can be worse than the close."),
    }
    if save:
        tmp = OUT_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=1)
        os.replace(tmp, OUT_PATH)
    return payload


def main():
    data = run()
    print(f"\nAs of {data['as_of']} · saved {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
