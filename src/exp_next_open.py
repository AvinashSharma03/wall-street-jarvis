"""Research test: v3 rule with entry at the next day's open (not the tip-day close).

The tip is still issued on day d at the close (52-week high breakout, Nifty 50
market filter, 1 call a day). The entry price is the open of day d+1. Target,
trailing stop and the 18-day cap are measured from that open. Everything else
is the same as v3.

This script only prints a comparison. It does not touch the live rule, the call
log, state/predict.json or the site.

Run:  .venv/Scripts/python.exe -m src.exp_next_open
      .venv/Scripts/python.exe -m src.exp_next_open --no-fetch
"""
import json
import os
import sys
import time

import numpy as np

import config
from . import momentum as mom
from . import predict as pr
from .universe import exchange_tickers

OPEN_CACHE = os.path.join(config.CACHE_DIR, "prices_open.json")
DAILY_CACHE = os.path.join(config.CACHE_DIR, "prices_daily.json")


# --------------------------------------------------------------------------- #
# open prices: fetch once and cache (cache/prices_open.json is gitignored)
# --------------------------------------------------------------------------- #
def fetch_opens(refresh=False, verbose=True):
    if not refresh and os.path.exists(OPEN_CACHE):
        try:
            with open(OPEN_CACHE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if d.get("data"):
                return d["data"]
        except Exception:  # noqa: BLE001
            pass
    import yfinance as yf

    with open(DAILY_CACHE, "r", encoding="utf-8") as f:
        daily = json.load(f)
    syms = sorted((daily.get("data") or {}).keys())
    out = {}

    def grab(tickers):
        data = None
        for _ in range(3):
            try:
                data = yf.download(tickers, period=mom.HISTORY_PERIOD, interval="1d",
                                   auto_adjust=True, group_by="ticker", threads=True,
                                   progress=False)
            except Exception:  # noqa: BLE001
                data = None
            if data is not None and len(data):
                break
            time.sleep(1.5)
        if data is None or not len(data):
            return {}
        multi = hasattr(data.columns, "levels") and data.columns.nlevels > 1
        got = {}
        for t in tickers:
            try:
                frame = data[t] if multi else data
                if "Open" not in frame.columns:
                    continue
                m = {}
                for stamp, row in frame.iterrows():
                    try:
                        o = float(row.get("Open"))
                    except (TypeError, ValueError):
                        continue
                    if o == o and o > 0:
                        m[stamp.date().isoformat()] = round(o, 2)
                if m:
                    got[t] = m
            except Exception:  # noqa: BLE001
                continue
        return got

    todo = syms
    for i in range(0, len(todo), 40):
        batch = todo[i:i + 40]
        ticks = [exchange_tickers(s)[0] for s in batch]
        got = grab(ticks)
        for s, t in zip(batch, ticks):
            if got.get(t):
                out[s] = got[t]
        if verbose:
            print(f"  opens {min(i + 40, len(todo))}/{len(todo)}", flush=True)
    # symbols with no NSE opens: try BSE
    need = [s for s in syms if not out.get(s)]
    if need and verbose:
        print(f"  {len(need)} symbols without NSE opens; trying BSE", flush=True)
    for i in range(0, len(need), 40):
        batch = need[i:i + 40]
        ticks = [exchange_tickers(s)[1] for s in batch]
        got = grab(ticks)
        for s, t in zip(batch, ticks):
            if got.get(t):
                out[s] = got[t]
    with open(OPEN_CACHE, "w", encoding="utf-8") as f:
        json.dump({"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "data": out},
                  f, separators=(",", ":"))
    return out


# --------------------------------------------------------------------------- #
# next-open backtest
# --------------------------------------------------------------------------- #
def next_open_calls(big, cal, cal_idx, close_arr, opens, start, end,
                    max_gap_pct=None, gap_fill=False):
    """Same signals as v3, but buy at the next day's open and exit on closes.

    max_gap_pct: skip a call when the next open is more than this % above the
    tip-day close. gap_fill=False: the day then has no call. gap_fill=True: try
    the next stock on that day's candidate list instead.
    """
    by = pr._v3_candidates(big, start, end)
    max_day = int(config.PREDICT_CALL_MAX_PER_DAY)
    stop = config.PREDICT_CALL_STOP_PCT / 100.0
    tp = config.PREDICT_CALL_TP_PCT / 100.0
    cap = int(config.PREDICT_CALL_MAX_HOLD_DAYS)
    open_until = {}
    rows = []
    for d in sorted(by):
        i0 = cal_idx.get(d)
        if i0 is None:
            continue
        taken = 0
        for sym in by[d]:
            if taken >= max_day:
                break
            if open_until.get(sym, "") >= d:
                continue
            arr = close_arr.get(sym)
            op = opens.get(sym)
            if arr is None or not op or i0 + 1 >= len(cal):
                continue
            tip_close = float(arr[i0])
            if not (tip_close == tip_close and tip_close > 0):
                continue
            j0 = i0 + 1
            entry = op.get(cal[j0])
            if entry is None or not (entry > 0):
                continue
            gap = 100.0 * (entry / tip_close - 1.0)
            if max_gap_pct is not None and gap > max_gap_pct:
                if not gap_fill:
                    break  # the day's call is skipped
                continue  # try the next candidate for the same day
            peak = entry
            exitp = days = exit_date = reason = None
            for j in range(j0, len(cal)):
                px = float(arr[j])
                if not (px == px and px > 0):
                    continue
                if px > peak:
                    peak = px
                if px <= peak * (1.0 - stop):
                    exitp, days, exit_date, reason = px, j - j0 + 1, cal[j], "Stop loss"
                    break
                if px >= entry * (1.0 + tp):
                    exitp, days, exit_date = px, j - j0 + 1, cal[j]
                    reason = f"Target +{config.PREDICT_CALL_TP_PCT:g}%"
                    break
                if j - j0 + 1 >= cap:
                    exitp, days, exit_date, reason = px, j - j0 + 1, cal[j], f"{cap}-day cap"
                    break
            if exitp is None:
                continue  # still open at the end of the data
            open_until[sym] = exit_date
            taken += 1
            rows.append({"date": d, "symbol": sym, "entry": round(entry, 2),
                         "tip_close": round(tip_close, 2), "gap_pct": round(gap, 2),
                         "exit": round(exitp, 2), "exit_date": exit_date,
                         "days": days, "reason": reason,
                         "ret_pct": round(100.0 * (exitp / entry - 1.0), 2)})
    return rows


def summarize(rows, label):
    rets = [r["ret_pct"] for r in rows]
    days = [r["days"] for r in rows]
    reasons = [r["reason"].lower() for r in rows]
    tgt = sum(1 for r in reasons if r.startswith("target"))
    stp = sum(1 for r in reasons if "stop" in r)
    cap = sum(1 for r in reasons if "cap" in r)
    wins = [x for x in rets if x > 0]
    losses = [x for x in rets if x <= 0]
    months = {}
    for r in rows:
        months.setdefault(r["date"][:7], []).append(r["ret_pct"])
    neg = sum(1 for v in months.values() if float(np.mean(v)) < 0)
    print(f"\n== {label} ==")
    print(f"  calls {len(rows)} | avg {np.mean(rets):+.2f}% | median {np.median(rets):+.2f}% | "
          f"win {100.0 * len(wins) / len(rets):.1f}% | avg win {np.mean(wins) if wins else 0:+.2f}% | "
          f"avg loss {np.mean(losses) if losses else 0:+.2f}%")
    print(f"  worst {min(rets):+.1f}% | best {max(rets):+.1f}% | avg days {np.mean(days):.1f}")
    print(f"  target {tgt} ({100.0 * tgt / len(rows):.1f}%) | stop {stp} ({100.0 * stp / len(rows):.1f}%) | "
          f"cap {cap} ({100.0 * cap / len(rows):.1f}%)")
    print(f"  months {len(months)} | negative months {neg}")
    for y in sorted({r["date"][:4] for r in rows}):
        g = [r["ret_pct"] for r in rows if r["date"][:4] == y]
        print(f"  {y}: {len(g)} calls, avg {np.mean(g):+.2f}%, win "
              f"{100.0 * sum(1 for x in g if x > 0) / len(g):.1f}%")
    cuts = [(1, 5), (6, 10), (11, 15), (16, int(config.PREDICT_CALL_MAX_HOLD_DAYS))]
    for lo, hi in cuts:
        g = [r["ret_pct"] for r in rows if lo <= r["days"] <= hi]
        if g:
            name = f"{lo}-{hi} days" if hi < config.PREDICT_CALL_MAX_HOLD_DAYS else f"{lo}-{hi} days (cap)"
            print(f"  hold {name}: {len(g)} calls, avg {np.mean(g):+.2f}%, win "
                  f"{100.0 * sum(1 for x in g if x > 0) / len(g):.1f}%")
    return {"calls": len(rows), "avg_pct": round(float(np.mean(rets)), 2),
            "median_pct": round(float(np.median(rets)), 2),
            "win_pct": round(100.0 * len(wins) / len(rets), 1),
            "avg_days": round(float(np.mean(days)), 1),
            "target_hits": tgt, "stop_hits": stp, "cap_hits": cap,
            "worst_pct": round(float(min(rets)), 1),
            "months_active": len(months), "months_negative": neg}


def main(argv=None):
    no_fetch = "--no-fetch" in (argv if argv is not None else sys.argv[1:])
    cache, bench = mom.fetch_daily(refresh=False, verbose=True)
    big, cal, close_arr, cal_idx, bs, sma = pr._v3_frame(cache, bench)
    opens = fetch_opens(refresh=not no_fetch)
    print(f"dataset {len(big):,} stock-days, {big['symbol'].nunique()} stocks, "
          f"{cal[0]} to {cal[-1]}; opens for {len(opens)} symbols")
    start, end = config.PREDICT_VALID_START, config.PREDICT_END_DATE

    rows_close = pr._v3_calls(big, cal, cal_idx, close_arr, start, end)
    rows_open = next_open_calls(big, cal, cal_idx, close_arr, opens, start, end)
    rows_filt = next_open_calls(big, cal, cal_idx, close_arr, opens, start, end,
                                max_gap_pct=3.0, gap_fill=False)
    rows_fill = next_open_calls(big, cal, cal_idx, close_arr, opens, start, end,
                                max_gap_pct=3.0, gap_fill=True)

    s_close = summarize(rows_close, "v3 current: entry at tip-day close")
    s_open = summarize(rows_open, "v3 next-open: entry at next day's open")
    s_filt = summarize(rows_filt, "next-open + skip call if gap > +3% (day skipped)")
    s_fill = summarize(rows_fill, "next-open + gap > +3%: try next candidate that day")

    gaps = [r["gap_pct"] for r in rows_open]
    gaps_up = [g for g in gaps if g > 0]
    print("\n== gap at entry (next open vs tip close), taken calls ==")
    print(f"  avg gap {np.mean(gaps):+.2f}% | median {np.median(gaps):+.2f}% | "
          f"gap up {100.0 * len(gaps_up) / len(gaps):.1f}% | "
          f"avg gap up {np.mean(gaps_up) if gaps_up else 0:+.2f}% | "
          f"avg gap down {np.mean([g for g in gaps if g <= 0]) if len(gaps_up) < len(gaps) else 0:+.2f}%")
    print(f"  gap > +3%: {sum(1 for g in gaps if g > 3)} calls | gap < -3%: {sum(1 for g in gaps if g < -3)} calls")

    print("\n== difference (next-open minus close) ==")
    for k in ("avg_pct", "median_pct", "win_pct", "avg_days"):
        print(f"  {k}: {s_open[k]:+.2f} vs {s_close[k]:+.2f} -> "
              f"{s_open[k] - s_close[k]:+.2f}")

    print("\n== gap > +3% filter: difference (filtered minus plain next-open) ==")
    for k in ("calls", "avg_pct", "median_pct", "win_pct", "avg_days", "worst_pct"):
        print(f"  {k}: {s_filt[k]} vs {s_open[k]}")

    skipped = [r for r in rows_open if r["gap_pct"] > 3.0]
    if skipped:
        sr = [r["ret_pct"] for r in skipped]
        print(f"\n== calls skipped by the filter (plain next-open) ==")
        print(f"  {len(skipped)} calls, avg {np.mean(sr):+.2f}%, win "
              f"{100.0 * sum(1 for x in sr if x > 0) / len(sr):.1f}%")

    # ---- gap limit sweep, overall and split 2025 vs 2026 ----
    limits = [None, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0]
    sweep = []
    print("\n== gap-limit sweep (skip call if next open is more than limit % above tip close) ==")
    print("  limit | calls |  avg   | median |  win  | 2025: n, avg, win | 2026: n, avg, win | worst")
    for lim in limits:
        rr = rows_open if lim is None else next_open_calls(
            big, cal, cal_idx, close_arr, opens, start, end,
            max_gap_pct=lim, gap_fill=False)
        rets = [r["ret_pct"] for r in rr]
        def ys(y):
            g = [r["ret_pct"] for r in rr if r["date"][:4] == y]
            return (len(g), float(np.mean(g)) if g else float("nan"),
                    100.0 * sum(1 for x in g if x > 0) / len(g) if g else float("nan"))
        a, b = ys("2025"), ys("2026")
        row = {"limit": lim, "calls": len(rr),
               "avg_pct": round(float(np.mean(rets)), 2),
               "median_pct": round(float(np.median(rets)), 2),
               "win_pct": round(100.0 * sum(1 for x in rets if x > 0) / len(rets), 1),
               "worst_pct": round(float(min(rets)), 1),
               "y2025": {"calls": a[0], "avg_pct": round(a[1], 2), "win_pct": round(a[2], 1)},
               "y2026": {"calls": b[0], "avg_pct": round(b[1], 2), "win_pct": round(b[2], 1)}}
        sweep.append(row)
        lab = "none " if lim is None else f">{lim:g}% "
        print(f"  {lab:>5} | {row['calls']:>5} | {row['avg_pct']:+5.2f}% | {row['median_pct']:+5.2f}% | "
              f"{row['win_pct']:>4.1f}% | {a[0]:>3}, {a[1]:+5.2f}%, {a[2]:>4.1f}% | "
              f"{b[0]:>3}, {b[1]:+5.2f}%, {b[2]:>4.1f}% | {row['worst_pct']:+5.1f}%")

    out = {"close": s_close, "next_open": s_open,
           "next_open_gap3": s_filt, "next_open_gap3_fill": s_fill,
           "gap_sweep": sweep,
           "gap_avg_pct": round(float(np.mean(gaps)), 2),
           "summary": s_filt}
    with open(os.path.join(config.CACHE_DIR, "next_open_test.json"), "w", encoding="utf-8") as f:
        json.dump({"summary": out, "rows": rows_open, "rows_gap3": rows_filt,
                   "rows_gap3_fill": rows_fill}, f, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
