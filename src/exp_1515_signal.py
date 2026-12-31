"""Research test: v3 rule checked at 15:15 IST, buy before the close.

Idea: run the build at 15:15, using the price at 15:15 instead of the closing
price. You then buy in the last 15 minutes, close to that 15:15 price.

Rule:
  1. Market filter: Nifty 50 price at 15:15 is above its 50-day average of
     closes through yesterday (all known at 15:15).
  2. Setup at 15:15: the stock's 15:15 price is above the highest high of the
     previous 252 trading days, above its own 50-day average (closes through
     yesterday), at least Rs 20, 20-day average turnover at least Rs 5 crore.
     Stocks need 252 bars of history first.
  3. Pick: one call a day, the stock furthest above its prior 52-week high.
  4. Entry: the 15:15 price (open of the last hourly bar). Exit: close at or
     above entry +6%, or close 18% below the highest close since entry, or
     after 18 trading days (day of entry counts as day 1). Closes only,
     before costs.

Data: Yahoo 60-minute bars for 730 days (from Jan 2024), daily closes from
the normal cache. This script only prints a comparison. It does not touch the
live rule, the call log, state/predict.json or the site.

Run:  .venv/Scripts/python.exe -m src.exp_1515_signal
      .venv/Scripts/python.exe -m src.exp_1515_signal --no-fetch
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

import config
from . import momentum as mom
from . import predict as pr
from .exp_next_open import fetch_opens, next_open_calls, summarize
from .universe import exchange_tickers

HOURLY_CACHE = os.path.join(config.CACHE_DIR, "hourly_1515.json")
DAILY_CACHE = os.path.join(config.CACHE_DIR, "prices_daily.json")


def fetch_1515(refresh=False, verbose=True):
    """{symbol_or_^NSEI: {date: [15:15 bar open, 15:15 bar close]}} from 60-minute bars.

    Bars are downloaded unadjusted (auto_adjust=False). Yahoo's hourly history
    misses some splits and bonuses that the daily cache has adjusted for, so the
    15:15 bar close is kept too and used to rescale the open to the daily series.
    """
    if not refresh and os.path.exists(HOURLY_CACHE):
        try:
            with open(HOURLY_CACHE, "r", encoding="utf-8") as f:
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

    def save():
        tmp = HOURLY_CACHE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                       "data": out}, f, separators=(",", ":"))
        os.replace(tmp, HOURLY_CACHE)

    def grab(tickers):
        data = None
        for _ in range(3):
            try:
                data = yf.download(tickers, period="730d", interval="60m",
                                   auto_adjust=False, group_by="ticker",
                                   threads=True, progress=False)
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
                if "Open" not in frame.columns or "Close" not in frame.columns:
                    continue
                m = {}
                for stamp, row in frame.iterrows():
                    if stamp.hour != 15 or stamp.minute != 15:
                        continue
                    try:
                        p = float(row.get("Open"))
                        q = float(row.get("Close"))
                    except (TypeError, ValueError):
                        continue
                    if p == p and p > 0 and q == q and q > 0:
                        m[stamp.date().isoformat()] = [round(p, 2), round(q, 2)]
                if m:
                    got[t] = m
            except Exception:  # noqa: BLE001
                continue
        return got

    # index first
    got = grab([mom.BENCH_YAHOO])
    if got.get(mom.BENCH_YAHOO):
        out[mom.BENCH_YAHOO] = got[mom.BENCH_YAHOO]
    for i in range(0, len(syms), 40):
        batch = syms[i:i + 40]
        ticks = [exchange_tickers(s)[0] for s in batch]
        got = grab(ticks)
        for s, t in zip(batch, ticks):
            if got.get(t):
                out[s] = got[t]
        save()
        if verbose:
            print(f"  15:15 prices {min(i + 40, len(syms))}/{len(syms)} "
                  f"({len(out)} symbols)", flush=True)
    need = [s for s in syms if not out.get(s)]
    if need and verbose:
        print(f"  {len(need)} symbols without NSE 15:15 prices; trying BSE", flush=True)
    for i in range(0, len(need), 40):
        batch = need[i:i + 40]
        ticks = [exchange_tickers(s)[1] for s in batch]
        got = grab(ticks)
        for s, t in zip(batch, ticks):
            if got.get(t):
                out[s] = got[t]
    save()
    return out


def signal_1515(cache, bench, px15, start, end):
    cal = [b[0] for b in bench]
    cal_idx = {d: i for i, d in enumerate(cal)}
    bs = pd.Series({b[0]: float(b[1]) for b in bench}).sort_index().reindex(cal)
    bs = bs[~bs.index.duplicated()]
    ma_n = int(config.PREDICT_CALL_MARKET_MA)
    sma = bs.rolling(ma_n).mean()
    # Nifty at 15:15 vs its 50-day average of closes through yesterday
    b15 = px15.get(mom.BENCH_YAHOO) or {}
    n15 = pd.Series([(b15.get(d) or [None])[0] for d in cal], index=cal, dtype=float)
    gate = (n15 > sma.shift(1)).fillna(False).to_dict()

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
        hh = high.rolling(pr.BREAKOUT_LOOKBACK, min_periods=60).max().shift(1)
        ma50 = close.rolling(50).mean().shift(1)
        turn = (close * df["volume"].fillna(0)).rolling(20).mean().shift(1) / config.CRORE
        m15 = px15.get(sym) or {}
        px_vals = []
        for d in cal:
            pair = m15.get(d)
            if not pair:
                px_vals.append(np.nan)
                continue
            o, hc = pair[0], pair[1]
            dc = df.at[d, "close"] if d in df.index else np.nan
            if hc and dc == dc and dc > 0 and 0.05 < dc / hc < 20.0:
                px_vals.append(o * (dc / hc))  # same-day split adjustment factor
            else:
                px_vals.append(np.nan)
        p15 = pd.Series(px_vals, index=df.index, dtype=float)
        bar_n = pd.Series(traded).cumsum().values
        c = close.values.astype(float)
        close_arr[sym] = c
        frames.append(pd.DataFrame({
            "date": cal, "symbol": sym, "px": p15.values, "close": c,
            "hh": hh.values, "ma50": ma50.values, "turn": turn.values,
            "traded": traded, "bars": bar_n}))
    big = pd.concat(frames, ignore_index=True)
    big["gate"] = big["date"].map(gate).fillna(False).astype(bool)
    big["dh"] = (big["px"] / big["hh"] - 1.0) * 100.0
    big = big[big["traded"]]
    m = (big["px"].notna() & (big["px"] > 0) & big["hh"].notna()
         & big["ma50"].notna() & big["turn"].notna())
    m &= big["bars"] >= pr.BREAKOUT_LOOKBACK
    big = big[m].copy()
    m = ((big["date"] >= start) & (big["date"] <= end) & big["gate"]
         & (big["px"] > big["hh"]) & (big["px"] > big["ma50"])
         & (big["px"] >= config.PREDICT_MIN_PRICE)
         & (big["turn"] >= config.PREDICT_MIN_TURNOVER_CR))
    sub = big[m].sort_values(["date", "dh"], ascending=[True, False])
    by = {d: g["symbol"].tolist() for d, g in sub.groupby("date", sort=True)}
    big_hh = {(r.symbol, r.date): r.hh for r in big[["symbol", "date", "hh"]].itertuples(index=False)}
    rows = []
    open_until = {}
    stop = config.PREDICT_CALL_STOP_PCT / 100.0
    tp = config.PREDICT_CALL_TP_PCT / 100.0
    cap = int(config.PREDICT_CALL_MAX_HOLD_DAYS)
    max_day = int(config.PREDICT_CALL_MAX_PER_DAY)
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
            pair = (px15.get(sym) or {}).get(d)
            entry = None
            if pair:
                o, hc = pair[0], pair[1]
                dc = float(arr[i0])
                if hc and 0.05 < dc / hc < 20.0:
                    entry = round(o * (dc / hc), 2)
            if arr is None or entry is None or not (entry > 0):
                continue
            close_tip = float(arr[i0])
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
                continue
            open_until[sym] = exit_date
            taken += 1
            hh_val = float(big_hh.get((sym, d), float("nan")))
            rows.append({"date": d, "symbol": sym, "entry": round(entry, 2),
                         "tip_close": round(close_tip, 2), "hh": round(hh_val, 2),
                         "last15_pct": round(100.0 * (close_tip / entry - 1.0), 2),
                         "exit": round(exitp, 2), "exit_date": exit_date,
                         "days": days, "reason": reason,
                         "ret_pct": round(100.0 * (exitp / entry - 1.0), 2)})
    return rows


def _brief(g):
    rets = [r["ret_pct"] for r in g]
    if not rets:
        return "n=0"
    w = 100.0 * sum(1 for x in rets if x > 0) / len(rets)
    def y(yy):
        gy = [r["ret_pct"] for r in g if r["date"][:4] == yy]
        return f"{yy}: {len(gy)}, {np.mean(gy):+.2f}%" if gy else f"{yy}: 0"
    return (f"n={len(rets):>3}, avg {np.mean(rets):+5.2f}%, med {np.median(rets):+5.2f}%, "
            f"win {w:4.1f}%, worst {min(rets):+6.1f}% | {y('2025')} | {y('2026')}")


def last15_report(rows):
    print("\n== how the 15:15 fill behaves by the close (all 15:15 calls) ==")
    l15 = sorted(r["last15_pct"] for r in rows)
    q = lambda p: float(np.percentile(l15, p))
    print(f"  move from 15:15 price to close: min {l15[0]:+.2f}%, p5 {q(5):+.2f}%, "
          f"p25 {q(25):+.2f}%, median {q(50):+.2f}%, p75 {q(75):+.2f}%, "
          f"p95 {q(95):+.2f}%, max {l15[-1]:+.2f}%")
    def share(fn):
        return 100.0 * sum(1 for r in rows if fn(r["last15_pct"])) / len(rows)
    print(f"  close below the 15:15 price: {share(lambda x: x < 0):.1f}% | "
          f"by more than 1%: {share(lambda x: x < -1):.1f}% | "
          f"by more than 2%: {share(lambda x: x < -2):.1f}%")
    print(f"  close above the 15:15 price: {share(lambda x: x > 0):.1f}% | "
          f"by more than 1%: {share(lambda x: x > 1):.1f}% | "
          f"by more than 2%: {share(lambda x: x > 2):.1f}% | "
          f"by more than 3%: {share(lambda x: x > 3):.1f}%")
    lost = [r for r in rows if r["tip_close"] <= r["hh"]]
    held = [r for r in rows if r["tip_close"] > r["hh"]]
    print(f"  breakout lost at the close (close at or below prior 52w high): "
          f"{len(lost)} of {len(rows)} ({100.0 * len(lost) / len(rows):.1f}%)")
    print(f"    broke out and held at close: {_brief(held)}")
    print(f"    breakout lost by the close:  {_brief(lost)}")

    print("\n== returns by the last-15-minute move (15:15 -> close) ==")
    cuts = [(-99, -2), (-2, -1), (-1, 0), (0, 1), (1, 2), (2, 99)]
    for lo, hi in cuts:
        g = [r for r in rows if lo <= r["last15_pct"] < hi]
        lab = f"{lo:+.0f}% to {hi:+.0f}%" if lo > -99 and hi < 99 else (
            f"< {hi:+.0f}%" if lo == -99 else f">= {lo:+.0f}%")
        print(f"  {lab:>12}: {_brief(g)}")

    def sweep(title, key, limits):
        print(f"\n== {title} ==")
        base = rows
        print(f"  none      : {_brief(base)}")
        for lim in limits:
            kept = [r for r in base if not key(r, lim)]
            skipped = [r for r in base if key(r, lim)]
            sr = ([r["ret_pct"] for r in skipped] or [0])
            print(f"  skip {lim:>4}%: {_brief(kept)}  [skipped {len(skipped)}, avg {np.mean(sr):+.2f}%]")

    sweep("filter: skip if the close is MORE than X% above the 15:15 price (price ran up)",
          lambda r, x: r["last15_pct"] > x, [0.0, 0.5, 1.0, 1.5, 2.0, 3.0])
    sweep("filter: skip if the close is MORE than X% below the 15:15 price (price fell)",
          lambda r, x: r["last15_pct"] < -x, [0.0, 0.5, 1.0, 1.5, 2.0, 3.0])
    sweep("filter: skip if the close moved more than X% from the 15:15 price (either way)",
          lambda r, x: abs(r["last15_pct"]) > x, [0.5, 1.0, 1.5, 2.0, 3.0])
    print("\n  NOTE: these filters read the close, which is only known at 15:30,")
    print("  after the 15:15 buy window. They show the size of the effect only.")
    return {"n": len(rows), "lost_breakout": len(lost), "held_breakout": len(held),
            "last15_mean": round(float(np.mean(l15)), 2),
            "last15_median": round(float(np.median(l15)), 2)}


def main(argv=None):
    no_fetch = "--no-fetch" in (argv if argv is not None else sys.argv[1:])
    cache, bench = mom.fetch_daily(refresh=False, verbose=True)
    big, cal, close_arr, cal_idx, bs, sma = pr._v3_frame(cache, bench)
    opens = fetch_opens(refresh=False, verbose=False)
    px15 = fetch_1515(refresh=not no_fetch)
    start, end = config.PREDICT_VALID_START, config.PREDICT_END_DATE

    rows_close = pr._v3_calls(big, cal, cal_idx, close_arr, start, end)
    rows_no = next_open_calls(big, cal, cal_idx, close_arr, opens, start, end)
    rows_15 = signal_1515(cache, bench, px15, start, end)

    s_close = summarize(rows_close, "v3 current: close signal, buy at close")
    s_no = summarize(rows_no, "close signal, buy at next open")
    s_15 = summarize(rows_15, "15:15 SIGNAL: check at 15:15, buy at the 15:15 price")

    print("\n== difference (15:15 signal minus v3 buy-at-close) ==")
    for k in ("calls", "avg_pct", "median_pct", "win_pct", "avg_days", "worst_pct"):
        print(f"  {k}: {s_15[k]} vs {s_close[k]}")
    print("\n== difference (15:15 signal minus close signal, buy next open) ==")
    for k in ("calls", "avg_pct", "median_pct", "win_pct", "avg_days", "worst_pct"):
        print(f"  {k}: {s_15[k]} vs {s_no[k]}")

    l15 = [r["last15_pct"] for r in rows_15]
    a = {(r["date"], r["symbol"]) for r in rows_15}
    b = {(r["date"], r["symbol"]) for r in rows_close}
    print("\n== what happens in the last 15 minutes (taken 15:15 calls) ==")
    print(f"  entry 15:15 -> that day's close: avg {np.mean(l15):+.2f}%, median "
          f"{np.median(l15):+.2f}%, share down {100.0 * sum(1 for x in l15 if x < 0) / len(l15):.1f}%")
    print(f"  same tip day and stock as the close rule: {len(a & b)} of {len(a)}")

    diag = last15_report(rows_15)

    out = {"close": s_close, "next_open": s_no, "signal_1515": s_15,
           "last15_avg_pct": round(float(np.mean(l15)), 2),
           "last15_diag": diag, "summary": s_15}
    with open(os.path.join(config.CACHE_DIR, "signal_1515_test.json"), "w",
              encoding="utf-8") as f:
        json.dump({"summary": out, "rows": rows_15}, f, separators=(",", ":"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
