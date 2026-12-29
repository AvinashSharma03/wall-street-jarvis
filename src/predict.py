"""Daily prediction model v3: 52-week-high breakout with a Nifty 50 market filter.

The current tipper, call log and call backtest still use v3. The momentum
watchlist table on the page shows the v4 test rule (100-day high with 3-month
momentum); that rule is tested but does not issue calls yet.

The v3 rule:

  1. Market filter: new calls are issued only when the Nifty 50 closes above its
     50-day average. When it is below, the model waits in cash.
  2. Setup: a stock closes at a new 52-week high (above the highest high of the
     previous 252 trading days) and above its own 50-day average. Price must be
     at least Rs 20 and average daily turnover at least Rs 5 crore.
  3. Pick: of the stocks that trigger on a day, the one closest to its 52-week
     high becomes the call, if no call on that stock is open. At most 1 new
     call a day.
  4. Exit: take profit when the close is at least 6% above entry, or sell when
     the close falls 18% below the highest close since entry (trailing stop),
     or after 18 trading days at the latest. Exits happen at the day's close.

Tested on 2025 and 2026 daily prices, before costs: 246 calls, average exit
+2.84%, median +6.37%, win rate 68.3%, worst call -21.9%, 2 negative months out
of 20 active. The settings were chosen by testing many variants on the same
years, so live results will be lower.
A weak tip is worse than no tip. Research only, not investment advice.

Run:  python -m src.predict            # fresh prices, rebuild calls, rebuild site
      python -m src.predict --no-refresh --no-site
"""
import json
import os
from datetime import date, datetime

import numpy as np
import pandas as pd

import config
from . import momentum as mom

STATE_PATH = os.path.join(config.STATE_DIR, "predict.json")
CALLS_PATH = os.path.join(config.STATE_DIR, "predict_calls.json")

BREAKOUT_LOOKBACK = 252        # old v3 filter, kept for reference
NEW_BREAKOUT_LOOKBACK = 100    # v4: 100-day high
NEW_BREADTH_MIN = 60.0         # v4: % of universe above 50-day average


# --------------------------------------------------------------------------- #
# data: one row per stock and day with the inputs v3 needs
# --------------------------------------------------------------------------- #
def _rsi_master(close, n=14):
    s = pd.Series(close)
    delta = s.diff()
    up = delta.clip(lower=0).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    dn = (-delta.clip(upper=0)).ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    rs = up / dn.replace(0, np.nan)
    return (100.0 - 100.0 / (1.0 + rs)).values


def _stock_features(df):
    """v3 inputs from one stock's bar table (oldest first, index = trading days)."""
    close = df["close"].ffill()
    c = close.values.astype(float)
    high = df["high"].ffill().fillna(close).values.astype(float)
    vol = df["volume"].fillna(0).values.astype(float)
    s = pd.Series(c)
    v = pd.Series(vol)
    h = pd.Series(high)
    hh = h.rolling(BREAKOUT_LOOKBACK, min_periods=60).max().shift(1)
    hh100 = h.rolling(NEW_BREAKOUT_LOOKBACK, min_periods=50).max().shift(1)
    turn = (s * v).rolling(20).mean()
    feat = {
        "close": s,
        "brk": (s > hh).astype(float),
        "dh": (s / hh - 1.0) * 100.0,
        "brk100": (s > hh100).astype(float),
        "dh100": (s / hh100 - 1.0) * 100.0,
        "ma50": (s / s.rolling(50).mean() - 1.0) * 100.0,
        "ma200": (s / s.rolling(200).mean() - 1.0) * 100.0,
        "ret5": s.pct_change(5) * 100.0,
        "ret21": s.pct_change(21) * 100.0,
        "ret63": s.pct_change(63) * 100.0,
        "r6m1": (s.shift(21) / s.shift(126) - 1.0) * 100.0,
        "rsi": _rsi_master(c),
        "vol_ratio": (v / v.rolling(20).mean().shift(1)).replace([np.inf, -np.inf], np.nan),
        "vol20": s.pct_change().rolling(20).std().values * 100.0,
        "turnover_cr": turn.values / config.CRORE,
    }
    return pd.DataFrame(feat), c


def _v3_frame(cache, bench, allow_late=True):
    """Stock-day table for v3: breakout, distance from high, trend, volume, Nifty gate.

    Stocks that listed after the first calendar day are kept once they have
    BREAKOUT_LOOKBACK (252) trading days of prices, enough for a real 52-week
    high. Set allow_late=False to drop them entirely.
    """
    cal = [b[0] for b in bench]
    cal_idx = {d: i for i, d in enumerate(cal)}
    bs = pd.Series({b[0]: float(b[1]) for b in bench}).sort_index().reindex(cal)
    bs = bs[~bs.index.duplicated()]
    ma_n = int(config.PREDICT_CALL_MARKET_MA)
    sma = bs.rolling(ma_n).mean()
    mkt_map = ((bs / sma - 1.0) * 100.0).to_dict()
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
        late = bool(close.isna().any())
        if not allow_late and late:
            continue
        f, c = _stock_features(df)
        if late:
            # Listed inside the window: wait for a full year of prices, so
            # the 52-week high and the 100-day high use real history.
            bars = pd.Series(traded).cumsum().values
            f.loc[bars < BREAKOUT_LOOKBACK, "dh"] = np.nan
            f.loc[bars < NEW_BREAKOUT_LOOKBACK, ["brk100", "dh100"]] = [0.0, np.nan]
        close_arr[sym] = c
        f["date"] = cal
        f["symbol"] = sym
        f["traded"] = traded
        frames.append(f)
    big = pd.concat(frames, ignore_index=True)
    big["mkt50"] = big["date"].map(mkt_map)
    big = big[big["traded"]].copy()
    need = ["close", "dh", "ma50", "ret21", "ret5", "ret63", "rsi",
            "vol_ratio", "vol20", "turnover_cr", "mkt50"]
    big = big.dropna(subset=need)
    big["brk"] = big["brk"].fillna(0.0)
    big["brk100"] = big["brk100"].fillna(0.0)
    breadth = big.groupby("date")["ma50"].apply(
        lambda x: float((x > 0).mean() * 100.0))
    big["breadth"] = big["date"].map(breadth)
    return big, cal, close_arr, cal_idx, bs, sma


# --------------------------------------------------------------------------- #
# v3 calls: backtest and live logic (same rules)
# --------------------------------------------------------------------------- #
def _exit_call(arr, i0, cal, entry):
    """Walk forward from entry: stop first, then target, then time cap."""
    stop = config.PREDICT_CALL_STOP_PCT / 100.0
    tp = config.PREDICT_CALL_TP_PCT / 100.0
    cap = int(config.PREDICT_CALL_MAX_HOLD_DAYS)
    peak = entry
    for j in range(i0 + 1, len(cal)):
        px = float(arr[j])
        if not (px == px and px > 0):
            continue
        if px > peak:
            peak = px
        if px <= peak * (1.0 - stop):
            return px, j - i0, cal[j], "Stop loss", peak
        if px >= entry * (1.0 + tp):
            return px, j - i0, cal[j], f"Target +{config.PREDICT_CALL_TP_PCT:g}%", peak
        if j - i0 >= cap:
            return px, j - i0, cal[j], f"{cap}-day cap", peak
    return None, None, None, None, peak


def _v3_candidates(big, start, end):
    m = (big["date"] >= start) & (big["date"] <= end)
    m &= big["mkt50"] > 0
    m &= big["brk"] >= 1
    m &= big["ma50"] > 0
    m &= big["close"] >= config.PREDICT_MIN_PRICE
    m &= big["turnover_cr"] >= config.PREDICT_MIN_TURNOVER_CR
    sub = big[m].sort_values(["date", "dh"], ascending=[True, False])
    by = {}
    for d, g in sub.groupby("date", sort=True):
        by[d] = g["symbol"].tolist()
    return by


def _v3_calls(big, cal, cal_idx, close_arr, start, end):
    """Every call the v3 rule would have issued between start and end."""
    by = _v3_candidates(big, start, end)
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
            if arr is None:
                continue
            entry = float(arr[i0])
            if not (entry == entry and entry > 0):
                continue
            exitp, days, exit_date, reason, _peak = _exit_call(arr, i0, cal, entry)
            if exitp is None:
                continue  # still open at the end of the data
            open_until[sym] = exit_date
            taken += 1
            rows.append({"date": d, "symbol": sym, "entry": round(entry, 2),
                         "exit": round(exitp, 2), "exit_date": exit_date,
                         "days": days, "reason": reason,
                         "ret_pct": round(100.0 * (exitp / entry - 1.0), 2)})
    return rows


def _v3_today(big, cal, names):
    """Watchlist for the latest close: stocks above the 50-day average, sorted by how far
    they closed above the prior 52-week high (largest first)."""
    last = cal[-1]
    frame = big[big["date"] == last]
    if len(frame) < 20:
        for d in reversed(cal):
            frame = big[big["date"] == d]
            if len(frame) >= 20:
                last = d
                break
    frame = frame[(frame["close"] >= config.PREDICT_MIN_PRICE) &
                  (frame["turnover_cr"] >= config.PREDICT_MIN_TURNOVER_CR) &
                  (frame["ma50"] > 0)].copy()
    frame = frame.sort_values("dh", ascending=False).head(config.PREDICT_PICKS_SHOWN)
    picks = []
    for _, r in frame.iterrows():
        px = float(r["close"])
        picks.append({
            "symbol": r["symbol"], "name": names.get(r["symbol"], r["symbol"]),
            "price": round(px, 2),
            "dh": round(float(r["dh"]), 1),
            "is_breakout": bool(float(r["brk"]) >= 1),
            "ret_5d": round(float(r["ret5"]), 1), "ret_21d": round(float(r["ret21"]), 1),
            "ret_63d": round(float(r["ret63"]), 1),
            "r6m1": round(float(r["r6m1"]), 1) if r["r6m1"] == r["r6m1"] else None,
            "vs50": round(float(r["ma50"]), 1),
            "vs200": round(float(r["ma200"]), 1) if r["ma200"] == r["ma200"] else None,
            "rsi": round(float(r["rsi"]), 1),
            "vol_ratio": round(float(r["vol_ratio"]), 2),
            "turnover_cr": round(float(r["turnover_cr"]), 1),
            "vol20": round(float(r["vol20"]), 2),
            "stop": round(px * (1.0 - config.PREDICT_CALL_STOP_PCT / 100.0), 2),
            "target": round(px * (1.0 + config.PREDICT_CALL_TP_PCT / 100.0), 2),
            "call_today": False,
        })
    return last, picks


def _v4_candidates(big, start, end):
    """v4: new 100-day high, above 50DMA, positive 3-month return, breadth >= 60%."""
    m = (big["date"] >= start) & (big["date"] <= end)
    m &= big["mkt50"] > 0
    m &= big["brk100"] >= 1
    m &= big["ma50"] > 0
    m &= big["ret63"] > 0
    m &= big["breadth"] >= NEW_BREADTH_MIN
    m &= big["close"] >= config.PREDICT_MIN_PRICE
    m &= big["turnover_cr"] >= config.PREDICT_MIN_TURNOVER_CR
    sub = big[m].sort_values(["date", "ret63"], ascending=[True, False])
    by = {}
    for d, g in sub.groupby("date", sort=True):
        by[d] = g["symbol"].tolist()
    return by


def _v4_calls(big, cal, cal_idx, close_arr, start, end):
    """Every call the v4 rule would have issued between start and end."""
    by = _v4_candidates(big, start, end)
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
            if arr is None:
                continue
            entry = float(arr[i0])
            if not (entry == entry and entry > 0):
                continue
            exitp, days, exit_date, reason, _peak = _exit_call(arr, i0, cal, entry)
            if exitp is None:
                continue  # still open at the end of the data
            open_until[sym] = exit_date
            taken += 1
            rows.append({"date": d, "symbol": sym, "entry": round(entry, 2),
                         "exit": round(exitp, 2), "exit_date": exit_date,
                         "days": days, "reason": reason,
                         "ret_pct": round(100.0 * (exitp / entry - 1.0), 2)})
    return rows


def _v4_today(big, cal, names):
    """Momentum watchlist for the latest close: top 3-month returns above 50DMA.

    Top 10 by 3-month return plus the top 5 new-100-day-high names, so the next
    call candidate is always in the list. The call itself is chosen only from
    the new-100-day-high names, ranked by 3-month return.
    """
    last = cal[-1]
    frame = big[big["date"] == last]
    if len(frame) < 20:
        for d in reversed(cal):
            frame = big[big["date"] == d]
            if len(frame) >= 20:
                last = d
                break
    frame = frame[(frame["close"] >= config.PREDICT_MIN_PRICE) &
                  (frame["turnover_cr"] >= config.PREDICT_MIN_TURNOVER_CR) &
                  (frame["ma50"] > 0) &
                  (frame["ret63"] > 0) &
                  (frame["breadth"] >= NEW_BREADTH_MIN)].copy()
    if frame.empty:
        return last, []
    watch = frame.sort_values("ret63", ascending=False).head(config.PREDICT_PICKS_SHOWN)
    brk = frame[frame["brk100"] >= 1].sort_values("ret63", ascending=False).head(5)
    frame = pd.concat([watch, brk]).drop_duplicates(subset=["symbol"])
    frame = frame.sort_values("ret63", ascending=False)
    picks = []
    for _, r in frame.iterrows():
        px = float(r["close"])
        dh100 = float(r["dh100"]) if r["dh100"] == r["dh100"] else None
        picks.append({
            "symbol": r["symbol"], "name": names.get(r["symbol"], r["symbol"]),
            "price": round(px, 2),
            "dh": round(dh100, 1) if dh100 is not None else None,
            "is_breakout": bool(float(r["brk100"]) >= 1),
            "ret_5d": round(float(r["ret5"]), 1), "ret_21d": round(float(r["ret21"]), 1),
            "ret_63d": round(float(r["ret63"]), 1),
            "r6m1": round(float(r["r6m1"]), 1) if r["r6m1"] == r["r6m1"] else None,
            "vs50": round(float(r["ma50"]), 1),
            "vs200": round(float(r["ma200"]), 1) if r["ma200"] == r["ma200"] else None,
            "rsi": round(float(r["rsi"]), 1),
            "vol_ratio": round(float(r["vol_ratio"]), 2),
            "turnover_cr": round(float(r["turnover_cr"]), 1),
            "vol20": round(float(r["vol20"]), 2),
            "stop": round(px * (1.0 - config.PREDICT_CALL_STOP_PCT / 100.0), 2),
            "target": round(px * (1.0 + config.PREDICT_CALL_TP_PCT / 100.0), 2),
            "call_today": False,
        })
    return last, picks


# --------------------------------------------------------------------------- #
# estimates and backtest summary
# --------------------------------------------------------------------------- #
def _pct(a, n, lo, hi):
    return {"n": n, "lo": lo, "hi": hi}


def _v3_estimates(rows):
    """Typical hold and average exit from past calls (rough guide only)."""
    if not rows:
        return None
    days = np.array([r["days"] for r in rows], dtype=float)
    rets = np.array([r["ret_pct"] for r in rows], dtype=float)
    return {
        "n": len(rows),
        "hold_med": int(round(float(np.median(days)))),
        "hold_lo": int(round(float(np.percentile(days, 25)))),
        "hold_hi": int(round(float(np.percentile(days, 75)))),
        "avg_ret": round(float(np.mean(rets)), 2),
        "med_ret": round(float(np.median(rets)), 2),
        "win_pct": round(100.0 * float(np.mean(rets > 0)), 1),
    }


def _add_estimates(picks, est):
    for p in picks:
        if not est:
            p["est_days"] = p["est_lo"] = p["est_hi"] = None
            p["est_exit"] = p["est_ret"] = p["est_win"] = p["est_n"] = None
            continue
        p["est_days"] = est["hold_med"]
        p["est_lo"] = est["hold_lo"]
        p["est_hi"] = est["hold_hi"]
        p["est_ret"] = est["avg_ret"]
        p["est_win"] = est["win_pct"]
        p["est_n"] = est["n"]
        p["est_exit"] = round(float(p["price"]) * (1.0 + est["avg_ret"] / 100.0), 2)
    return picks


def _call_test(rows):
    if not rows:
        return None

    def stats(g):
        rets = [r["ret_pct"] for r in g]
        ds = [r["days"] for r in g]
        wins = [x for x in rets if x > 0]
        losses = [x for x in rets if x <= 0]
        return {
            "calls": len(g),
            "avg_pct": round(float(np.mean(rets)), 2),
            "median_pct": round(float(np.median(rets)), 2),
            "win_pct": round(100.0 * len(wins) / len(rets), 1),
            "avg_win_pct": round(float(np.mean(wins)), 2) if wins else None,
            "avg_loss_pct": round(float(np.mean(losses)), 2) if losses else None,
            "avg_days": round(float(np.mean(ds)), 1),
            "best_pct": round(float(max(rets)), 1),
            "worst_pct": round(float(min(rets)), 1),
        }

    years = []
    for y in sorted({r["date"][:4] for r in rows}):
        g = [r for r in rows if r["date"][:4] == y]
        d = stats(g)
        d["year"] = y
        years.append(d)
    buckets = []
    cap = int(config.PREDICT_CALL_MAX_HOLD_DAYS)
    cuts = [(1, 5), (6, 10), (11, 15), (16, cap)]
    for lo, hi in cuts:
        g = [r for r in rows if lo <= r["days"] <= hi]
        if not g:
            continue
        rets = [r["ret_pct"] for r in g]
        buckets.append({
            "name": f"{lo}–{hi} days" if hi < cap else f"{lo}–{hi} days (cap)",
            "calls": len(g),
            "avg_pct": round(float(np.mean(rets)), 2),
            "win_pct": round(100.0 * sum(1 for x in rets if x > 0) / len(rets), 1),
        })
    # month by month, grouped by tip month
    months = []
    for mo in sorted({r["date"][:7] for r in rows}):
        g = [r for r in rows if r["date"][:7] == mo]
        rets = [r["ret_pct"] for r in g]
        avg = round(float(np.mean(rets)), 2)
        months.append({"month": mo, "calls": len(g), "avg_pct": avg,
                       "win_pct": round(100.0 * sum(1 for x in rets if x > 0) / len(rets), 1),
                       "negative": avg < 0})
    neg = sum(1 for m in months if m["negative"])
    return {
        "total": stats(rows),
        "years": years,
        "buckets": buckets,
        "months": months,
        "month_summary": {"active": len(months), "negative": neg},
    }


# --------------------------------------------------------------------------- #
# call log: keep every call, track open and closed calls from price history
# --------------------------------------------------------------------------- #
def _update_calls(picks, as_of, cal, cal_idx, close_arr, gate_open):
    """Add today's call (if any) and re-check every call from the price history.

    Old calls are kept forever. Each call stores its own exit settings, so a
    change in config never rewrites the rules of an old call.
    """
    try:
        with open(CALLS_PATH, "r", encoding="utf-8") as f:
            state = json.load(f)
    except Exception:  # noqa: BLE001
        state = {}
    calls = state.get("calls") or []
    seen = {(c.get("tip_date"), c.get("symbol")) for c in calls}
    open_now = {c.get("symbol") for c in calls if c.get("status", "open") == "open"}
    max_day = int(config.PREDICT_CALL_MAX_PER_DAY)
    added = 0
    today_syms = {c.get("symbol") for c in calls if c.get("tip_date") == as_of}
    existing_today = len(today_syms)
    for p in picks:
        p["call_today"] = p["symbol"] in today_syms
    if gate_open:
        for p in picks:
            if added + existing_today >= max_day:
                break
            if not p.get("is_breakout") or (as_of, p["symbol"]) in seen:
                continue
            if not p.get("price") or p["symbol"] in open_now:
                continue
            p["call_today"] = True
            added += 1
            open_now.add(p["symbol"])
            entry = round(float(p["price"]), 2)
            calls.append({
                "tip_date": as_of, "entry_date": as_of, "symbol": p["symbol"],
                "name": p.get("name") or p["symbol"], "entry_price": entry,
                "stop_pct": config.PREDICT_CALL_STOP_PCT,
                "tp_pct": config.PREDICT_CALL_TP_PCT,
                "max_hold_days": config.PREDICT_CALL_MAX_HOLD_DAYS,
                "target_price": round(entry * (1.0 + config.PREDICT_CALL_TP_PCT / 100.0), 2),
                "dh": p.get("dh"), "est_days": p.get("est_days"),
                "est_lo": p.get("est_lo"), "est_hi": p.get("est_hi"),
                "est_exit": p.get("est_exit"), "est_ret": p.get("est_ret"),
                "est_win": p.get("est_win"), "status": "open",
            })
            seen.add((as_of, p["symbol"]))
    last_i = len(cal) - 1
    for c in calls:
        entry = float(c["entry_price"])
        stop = float(c.get("stop_pct", config.PREDICT_CALL_STOP_PCT)) / 100.0
        tp_raw = c.get("tp_pct")
        tp = float(tp_raw) / 100.0 if tp_raw is not None else None
        cap = int(c.get("max_hold_days", config.PREDICT_CALL_MAX_HOLD_DAYS))
        c["stop_pct"] = float(c.get("stop_pct", config.PREDICT_CALL_STOP_PCT))
        c["max_hold_days"] = cap
        c["tp_pct"] = tp_raw
        c["name"] = c.get("name") or c.get("symbol")
        c["initial_sl"] = round(entry * (1.0 - stop), 2)
        if c.get("target_price") is None:
            c["target_price"] = (round(entry * (1.0 + tp), 2) if tp is not None else None)
        i0 = cal_idx.get(c.get("entry_date") or c.get("tip_date"))
        arr = close_arr.get(c.get("symbol"))
        if i0 is None or arr is None:
            c["status"] = "open"
            c["days"] = 0
            c["ret_pct"] = 0.0
            c["last_price"] = round(entry, 2)
            c["last_date"] = c.get("entry_date") or c.get("tip_date")
            c["peak"] = round(entry, 2)
            c["peak_date"] = c["last_date"]
            c["stop_now"] = c["initial_sl"]
            c["exit_price"] = c["exit_date"] = c["exit_reason"] = None
            c["history"] = []
            continue
        peak = entry
        peak_date = cal[i0]
        last_price = entry
        last_date = cal[i0]
        exit_price = exit_date = exit_reason = None
        days = 0
        history = []
        for j in range(i0, last_i + 1):
            px = float(arr[j])
            if not (px == px and px > 0):
                continue
            history.append([cal[j], round(px, 2),
                            round(100.0 * (px / entry - 1.0), 2)])
            if j > i0:
                if px > peak:
                    peak, peak_date = px, cal[j]
                if px <= peak * (1.0 - stop):
                    exit_price, exit_date, exit_reason, days = px, cal[j], "Stop loss", j - i0
                    break
                if tp is not None and px >= entry * (1.0 + tp):
                    exit_price, exit_date = px, cal[j]
                    exit_reason = f"Target +{float(tp_raw):g}%"
                    days = j - i0
                    break
                if j - i0 >= cap:
                    exit_price, exit_date, exit_reason, days = px, cal[j], f"{cap}-day cap", j - i0
                    break
            last_price, last_date = px, cal[j]
        c["peak"] = round(peak, 2)
        c["peak_date"] = peak_date
        c["history"] = history
        if exit_price is not None:
            c["status"] = "closed"
            c["exit_price"] = round(exit_price, 2)
            c["exit_date"] = exit_date
            c["exit_reason"] = exit_reason
            c["last_price"] = c["exit_price"]
            c["last_date"] = exit_date
            c["days"] = days
            c["ret_pct"] = round(100.0 * (exit_price / entry - 1.0), 2)
            c["stop_now"] = None
        else:
            c["status"] = "open"
            c["exit_price"] = c["exit_date"] = c["exit_reason"] = None
            c["last_price"] = round(last_price, 2)
            c["last_date"] = last_date
            c["days"] = max(0, last_i - i0)
            c["ret_pct"] = round(100.0 * (last_price / entry - 1.0), 2)
            c["stop_now"] = round(peak * (1.0 - stop), 2)
    state["calls"] = calls
    state["updated"] = as_of
    tmp = CALLS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, separators=(",", ":"), default=str)
    os.replace(tmp, CALLS_PATH)
    closed = [c for c in calls if c.get("status") == "closed"]
    opened = [c for c in calls if c.get("status") == "open"]
    rets = [float(c.get("ret_pct") or 0.0) for c in closed]
    all_rets = [float(c.get("ret_pct") or 0.0) for c in calls]
    reasons = [(c.get("exit_reason") or "").lower() for c in closed]
    target_hits = sum(1 for r in reasons if r.startswith("target"))
    stop_hits = sum(1 for r in reasons if "stop" in r)
    cap_hits = sum(1 for r in reasons if "cap" in r)
    summary = {
        "total": len(calls), "open": len(opened), "closed": len(closed),
        "target_hits": target_hits, "stop_hits": stop_hits, "cap_hits": cap_hits,
        "closed_win_pct": round(100.0 * sum(1 for r in rets if r > 0) / len(rets), 1) if rets else None,
        "closed_avg_pct": round(sum(rets) / len(rets), 2) if rets else None,
        "open_avg_pct": round(sum(float(c.get("ret_pct") or 0.0) for c in opened) / len(opened), 2) if opened else None,
        "all_avg_pct": round(sum(all_rets) / len(all_rets), 2) if all_rets else None,
        "best_pct": round(max(rets), 1) if rets else None,
        "worst_pct": round(min(rets), 1) if rets else None,
        "first_tip_date": min((c.get("tip_date") or "" for c in calls), default=None),
    }
    ordered = sorted(calls, key=lambda c: (c.get("tip_date") or "", c.get("symbol") or ""), reverse=True)
    return {"summary": summary, "list": ordered}


# --------------------------------------------------------------------------- #
# per-stock snapshot for the company report
# --------------------------------------------------------------------------- #
def _num(v, nd=2):
    try:
        f = float(v)
    except Exception:  # noqa: BLE001
        return None
    if f != f:
        return None
    return round(f, nd)


def _v3_snapshot(cache, as_of, live_syms, names=None):
    """v3 numbers at the latest close for every stock with a bar on that day.

    Unlike the live v3 table, this keeps stocks that listed during the price
    window. It adds 'listed' (first bar date), 'bars' (number of trading days)
    and 'live' (in the live v3 universe), so the report can say that a recent
    listing has short history.
    """
    out = {}
    for sym, bars in cache.items():
        own = pd.DataFrame(bars, columns=["date", "close", "high", "low", "volume"])
        own = own.drop_duplicates("date")
        own = own[own["date"] <= as_of].sort_values("date").reset_index(drop=True)
        if own.empty or own["date"].iloc[-1] != as_of:
            continue
        f, _ = _stock_features(own)
        r = f.iloc[-1]
        out[str(sym)] = {
            "name": (names or {}).get(str(sym), str(sym)),
            "price": _num(r["close"]),
            "dh": _num(r["dh"]),
            "brk": bool(float(r["brk"]) >= 1),
            "brk100": bool(float(r["brk100"]) >= 1),
            "dh100": _num(r["dh100"]),
            "vs50": _num(r["ma50"]),
            "vs200": _num(r["ma200"]),
            "rsi": _num(r["rsi"], 1),
            "r5": _num(r["ret5"]),
            "r21": _num(r["ret21"]),
            "r63": _num(r["ret63"]),
            "r6m1": _num(r["r6m1"]),
            "vr": _num(r["vol_ratio"]),
            "to": _num(r["turnover_cr"]),
            "v20": _num(r["vol20"]),
            "listed": str(own["date"].iloc[0]),
            "bars": int(len(own)),
            "live": str(sym) in live_syms,
        }
    return out


# --------------------------------------------------------------------------- #
# build
# --------------------------------------------------------------------------- #
def build(refresh=True, verbose=True, rebuild_site=False):
    cache, bench = mom.fetch_daily(refresh=refresh, verbose=verbose)
    if not cache or not bench:
        raise SystemExit("No daily price data returned (Yahoo may be rate-limiting).")
    big, cal, close_arr, cal_idx, bs, sma = _v3_frame(cache, bench)
    if verbose:
        print(f"v3 dataset: {len(big):,} stock-days, {big['symbol'].nunique()} stocks, "
              f"{big['date'].min()} to {big['date'].max()}")
    names = mom._name_map()
    as_of, picks = _v3_today(big, cal, names)
    _, momentum_watchlist = _v4_today(big, cal, names)
    rows = _v3_calls(big, cal, cal_idx, close_arr,
                     config.PREDICT_VALID_START, config.PREDICT_END_DATE)
    call_test = _call_test(rows)
    est = _v3_estimates(rows)
    _add_estimates(picks, est)
    # market filter state at the latest close
    nifty_close = float(bs.get(as_of)) if bs.get(as_of) is not None else None
    nifty_sma = float(sma.get(as_of)) if sma.get(as_of) is not None else None
    gate_open = bool(nifty_close and nifty_sma and nifty_close > nifty_sma)
    b_row = big.loc[big["date"] == as_of, "breadth"]
    breadth_pct = round(float(b_row.iloc[0]), 1) if len(b_row) else None
    breadth_open = bool(breadth_pct is not None and breadth_pct >= NEW_BREADTH_MIN)
    calls = _update_calls(picks, as_of, cal, cal_idx, close_arr, gate_open)
    # Per-stock v3 snapshot for the company report on the site: the same
    # numbers the v3 rule reads at the latest close, for every stock.
    def _n(v, nd=2):
        try:
            f = float(v)
        except Exception:  # noqa: BLE001
            return None
        if f != f:
            return None
        return round(f, nd)

    v3_symbols = _v3_snapshot(cache, as_of, set(big.loc[big["date"] == as_of, "symbol"]), names)
    if verbose and call_test:
        t = call_test["total"]
        yrs = [y["year"] for y in call_test.get("years", [])]
        yr_txt = f"{yrs[0]}-{yrs[-1]}" if yrs else "test"
        print(f"  v3 calls {yr_txt}: {t['calls']} calls, avg {t['avg_pct']}%, "
              f"win {t['win_pct']}%, median {t['median_pct']}%, "
              f"negative months {call_test['month_summary']['negative']}/{call_test['month_summary']['active']}")
    payload = {
        "version": "v3",
        "as_of": as_of,
        "picked_at": date.today().isoformat(),
        "rule": {
            "market_filter": f"Nifty 50 above its {int(config.PREDICT_CALL_MARKET_MA)}-day average",
            "ma_days": int(config.PREDICT_CALL_MARKET_MA),
            "breakout_days": BREAKOUT_LOOKBACK,
            "max_per_day": int(config.PREDICT_CALL_MAX_PER_DAY),
            "tp_pct": config.PREDICT_CALL_TP_PCT,
            "stop_pct": config.PREDICT_CALL_STOP_PCT,
            "max_hold_days": int(config.PREDICT_CALL_MAX_HOLD_DAYS),
            "min_price": config.PREDICT_MIN_PRICE,
            "min_turnover_cr": config.PREDICT_MIN_TURNOVER_CR,
            "picks_shown": config.PREDICT_PICKS_SHOWN,
        },
        "watchlist_rule": {
            "name": "v4 test rule",
            "breakout_days": NEW_BREAKOUT_LOOKBACK,
            "rank": "3-month price return",
            "ret63_min": 0.0,
            "breadth_min": NEW_BREADTH_MIN,
            "min_price": config.PREDICT_MIN_PRICE,
            "min_turnover_cr": config.PREDICT_MIN_TURNOVER_CR,
        },
        "watchlist_today": {
            "breadth_pct": breadth_pct,
            "breadth_open": breadth_open,
        },
        "market_today": {
            "gate_open": gate_open,
            "nifty_close": round(nifty_close, 1) if nifty_close else None,
            "nifty_sma": round(nifty_sma, 1) if nifty_sma else None,
            "nifty_vs_ma_pct": round((nifty_close / nifty_sma - 1.0) * 100.0, 2)
            if (nifty_close and nifty_sma) else None,
        },
        "picks": picks,
        "momentum_watchlist": momentum_watchlist,
        "v3_symbols": v3_symbols,
        "calls": calls,
        "call_test": call_test,
        "estimates": est,
        "caveats": [
            "v3 reads only daily prices, volume and the Nifty 50. It does not know news, results, orders, defaults or promoter actions.",
            "The rule was chosen after testing many combinations on the same 2024-2026 prices. Picking the best of many tests flatters the winner, so live results will likely be lower. The 2024 check is shorter: the 52-week high window covers less than a full year for early 2024.",
            f"Fills are assumed at the day's close, before costs. A gap through the stop can lose more than {config.PREDICT_CALL_STOP_PCT:g}% (the worst call in the test lost about 22%). 0.25% round-trip costs would lower each call by about 0.25%.",
            f"The +{config.PREDICT_CALL_TP_PCT:g}% target is fixed for every call. Per-stock targets (from stock volatility or a learned model) were tested and did not beat it, so every trade books profit at the same level. Many days have no call: a weak tip is worse than no tip.",
            "The momentum watchlist table is a research test of the v4 rule: 100-day high, 3-month momentum, and a breadth filter (at least 60% of the universe above its 50-day average). It does not issue calls yet. Buy calls, the call log and the call backtest still use v3 (52-week high). Research only, not investment advice.",
        ],
    }
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"), default=str)
    os.replace(tmp, STATE_PATH)
    if verbose:
        print(f"  live v3 watchlist for {as_of}: " + ", ".join(
            f"{p['symbol']} ({p['dh']:+.1f}% to high)" for p in picks[:5]))
        print(f"  v4 watchlist for {as_of}: {len(momentum_watchlist)} names, "
              f"breadth {breadth_pct}% (min {NEW_BREADTH_MIN:g}%)")
        print(f"  market filter today: {'ON' if gate_open else 'OFF'} "
              f"(Nifty {nifty_close} vs {nifty_sma} average)")
    if rebuild_site:
        from . import site
        site.build()
        if verbose:
            print("  site rebuilt: site/index.html")
    return payload


def refresh(refresh_data=True, verbose=True):
    return build(refresh=refresh_data, verbose=verbose)


def load():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def main(argv=None):
    import argparse

    p = argparse.ArgumentParser(description="Daily prediction model v3 (52-week breakout + market filter)")
    p.add_argument("--no-refresh", action="store_true", help="use cached daily prices")
    p.add_argument("--no-site", action="store_true", help="do not rebuild site/index.html")
    args = p.parse_args(argv)
    data = build(refresh=not args.no_refresh, rebuild_site=not args.no_site)
    ct = data.get("call_test") or {}
    t = ct.get("total") or {}
    print(f"Prediction v3: {len(data['picks'])} watchlist names for {data['as_of']}; "
          f"backtest {t.get('calls')} calls, avg {t.get('avg_pct')}%, win {t.get('win_pct')}% "
          f"-> {STATE_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
