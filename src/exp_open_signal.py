"""Research test: v3 rule moved to the open. Signal and entry both use the day's open.

Why: the current tip comes after the close, so you can only buy the next
morning. This test asks the stock to trigger at the morning open instead, so
the tip is known at the start of the day and you buy at that same open.

Rule (open version of v3):
  1. Market filter: the Nifty 50 previous close is above its 50-day average
     (known before the open).
  2. Setup: at the open of day d, the stock's open is above the highest high of
     the previous 252 trading days, above its own 50-day average (using closes
     through day d-1), price at least Rs 20, 20-day average turnover at least
     Rs 5 crore. Stocks need 252 bars of history first.
  3. Pick: one call a day, the stock furthest above its prior 52-week high,
     if no call on it is already open.
  4. Entry: the open of day d. Exit: close at or above entry +6%, or close 18%
     below the highest close since entry, or after 18 trading days (counted
     from the buy day). Closes only, before costs.

This script only prints a comparison. It does not touch the live rule, the
call log, state/predict.json or the site.

Run:  .venv/Scripts/python.exe -m src.exp_open_signal --no-fetch
"""
import json
import os
import sys

import numpy as np
import pandas as pd

import config
from . import momentum as mom
from . import predict as pr
from .exp_next_open import fetch_opens, next_open_calls, summarize


def open_signal_calls(cache, bench, opens, start, end, basis="high"):
    """basis: 'high' = open above the prior 252-day highest high (v3 style);
    'close' = open above the prior 252-day highest close."""
    cal = [b[0] for b in bench]
    cal_idx = {d: i for i, d in enumerate(cal)}
    bs = pd.Series({b[0]: float(b[1]) for b in bench}).sort_index().reindex(cal)
    bs = bs[~bs.index.duplicated()]
    ma_n = int(config.PREDICT_CALL_MARKET_MA)
    sma = bs.rolling(ma_n).mean()
    gate_prev = (bs.shift(1) > sma.shift(1)).fillna(False).to_dict()
    frames = []
    close_arr = {}
    for sym, bars in cache.items():
        if len(bars) < 80:
            continue
        own = pd.DataFrame(bars, columns=["date", "close", "high", "low", "volume"])
        own = own.drop_duplicates("date")
        own = own[(own["date"] >= cal[0]) & (own["date"] <= cal[-1])]
        if own.empty:
            continue
        df = own.set_index("date").reindex(cal)
        traded = df["close"].notna().values
        close = df["close"].ffill()
        high = df["high"].ffill().fillna(close)
        ref = high if basis == "high" else close
        hh = ref.rolling(pr.BREAKOUT_LOOKBACK, min_periods=60).max().shift(1)
        ma50 = close.rolling(50).mean().shift(1)
        turn = (close * df["volume"].fillna(0)).rolling(20).mean().shift(1) / config.CRORE
        opm = opens.get(sym) or {}
        op = pd.Series([opm.get(d) for d in cal], index=df.index, dtype=float)
        bar_n = pd.Series(traded).cumsum().values
        c = close.values.astype(float)
        close_arr[sym] = c
        frames.append(pd.DataFrame({
            "date": cal, "symbol": sym, "open": op.values, "hh": hh.values,
            "ma50": ma50.values, "turn": turn.values, "traded": traded,
            "bars": bar_n}))
    big = pd.concat(frames, ignore_index=True)
    big["gate"] = big["date"].map(gate_prev).fillna(False).astype(bool)
    big["dh"] = (big["open"] / big["hh"] - 1.0) * 100.0
    big = big[big["traded"]]
    m = (big["open"].notna() & (big["open"] > 0) & big["hh"].notna()
         & big["ma50"].notna() & big["turn"].notna())
    m &= big["bars"] >= pr.BREAKOUT_LOOKBACK
    big = big[m].copy()
    m = ((big["date"] >= start) & (big["date"] <= end) & big["gate"]
         & (big["open"] > big["hh"]) & (big["open"] > big["ma50"])
         & (big["open"] >= config.PREDICT_MIN_PRICE)
         & (big["turn"] >= config.PREDICT_MIN_TURNOVER_CR))
    sub = big[m].sort_values(["date", "dh"], ascending=[True, False])
    by = {d: g["symbol"].tolist() for d, g in sub.groupby("date", sort=True)}
    op_all = {s: opens.get(s) or {} for s in cache}
    stop = config.PREDICT_CALL_STOP_PCT / 100.0
    tp = config.PREDICT_CALL_TP_PCT / 100.0
    cap = int(config.PREDICT_CALL_MAX_HOLD_DAYS)
    max_day = int(config.PREDICT_CALL_MAX_PER_DAY)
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
            entry = (op_all.get(sym) or {}).get(d)
            if arr is None or entry is None or not (entry > 0):
                continue
            peak = entry
            exitp = days = exit_date = reason = None
            for j in range(i0, len(cal)):
                px = float(arr[j])
                if not (px == px and px > 0):
                    continue
                if px > peak:
                    peak = px
                if px <= peak * (1.0 - stop):
                    exitp, days, exit_date, reason = px, j - i0 + 1, cal[j], "Stop loss"
                    break
                if px >= entry * (1.0 + tp):
                    exitp, days, exit_date = px, j - i0 + 1, cal[j]
                    reason = f"Target +{config.PREDICT_CALL_TP_PCT:g}%"
                    break
                if j - i0 + 1 >= cap:
                    exitp, days, exit_date, reason = px, j - i0 + 1, cal[j], f"{cap}-day cap"
                    break
            if exitp is None:
                continue  # still open at the end of the data
            open_until[sym] = exit_date
            taken += 1
            rows.append({"date": d, "symbol": sym, "entry": round(entry, 2),
                         "exit": round(exitp, 2), "exit_date": exit_date,
                         "days": days, "reason": reason,
                         "ret_pct": round(100.0 * (exitp / entry - 1.0), 2)})
    return rows


def main(argv=None):
    no_fetch = "--no-fetch" in (argv if argv is not None else sys.argv[1:])
    cache, bench = mom.fetch_daily(refresh=False, verbose=True)
    big, cal, close_arr, cal_idx, bs, sma = pr._v3_frame(cache, bench)
    opens = fetch_opens(refresh=not no_fetch)
    start, end = config.PREDICT_VALID_START, config.PREDICT_END_DATE

    rows_close = pr._v3_calls(big, cal, cal_idx, close_arr, start, end)
    rows_no = next_open_calls(big, cal, cal_idx, close_arr, opens, start, end)
    rows_os = open_signal_calls(cache, bench, opens, start, end, basis="high")
    rows_osc = open_signal_calls(cache, bench, opens, start, end, basis="close")

    s_close = summarize(rows_close, "v3 current: close signal, buy at close")
    s_no = summarize(rows_no, "close signal, buy at next open")
    s_os = summarize(rows_os, "OPEN SIGNAL: trigger at the open, buy at that open")
    s_osc = summarize(rows_osc, "OPEN SIGNAL variant: open above prior 252-day highest CLOSE, buy at that open")

    print("\n== difference (open-signal minus close-signal buy-at-close) ==")
    for k in ("calls", "avg_pct", "median_pct", "win_pct", "avg_days", "worst_pct"):
        print(f"  {k}: {s_os[k]} vs {s_close[k]}")
    print("\n== difference (open-signal minus close-signal buy-at-next-open) ==")
    for k in ("calls", "avg_pct", "median_pct", "win_pct", "avg_days", "worst_pct"):
        print(f"  {k}: {s_os[k]} vs {s_no[k]}")

    a = {(r["date"], r["symbol"]) for r in rows_os}
    b = {(r["date"], r["symbol"]) for r in rows_no}
    print(f"\n== same tip day and stock: {len(a & b)} of {len(a)} open-signal calls "
          f"(next-open list: {len(b)}) ==")

    out = {"close": s_close, "next_open": s_no, "open_signal": s_os,
           "open_signal_highclose": s_osc, "summary": s_os}
    with open(os.path.join(config.CACHE_DIR, "open_signal_test.json"), "w",
              encoding="utf-8") as f:
        json.dump({"summary": out, "rows": rows_os}, f, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
