"""Single-factor scorecard for the prediction model inputs.

For every stock-level input this module measures two things, year by year:

  1. IC: the average daily rank correlation between the input and the next
     10-day return minus the Nifty 50 return (same target as model v2).
     Positive IC means high values did better; negative means low values did.
  2. A one-factor book: top 10 stocks by the input, equal weight, rebalanced
     every 20 trading days, no stop, 0.25% round-trip costs. The side (high or
     low) is fixed from the 2025 IC sign and then kept unchanged for 2026.

The four Nifty features in the old 22 (mkt5, mkt21, mkt50, mktv20) are the
same for every stock on a day, so they cannot rank stocks. They are tested in
the market-timing table: hold the Nifty 50 when the signal is on, else cash.

Run:  python -m src.factors          # prints the tables (uses cached prices)
"""
import os
import time

import numpy as np
import pandas as pd

import config
from . import momentum as mom
from . import predict as pr

STOCK_FACTORS = [
    "r1", "r5", "r21", "r63", "r126", "r6m1", "ma20", "ma50", "ma200", "ma50200",
    "rsi", "adx", "volr", "vol5_21", "vol20", "dh", "brk", "logturn",
    "ind_r5", "ind_r21", "ind_r63", "rel_ind_5", "rel_ind_21", "rel_ind_63",
]
MARKET_ONLY = ["mkt5", "mkt21", "mkt50", "mktv20"]
Y2025 = ("2025-01-01", "2025-12-31")
Y2026 = ("2026-01-01", "2026-12-31")
CAPITAL = 100000.0
TOP_N = 10
HOLD = 20


# --------------------------------------------------------------------------- #
# rank IC
# --------------------------------------------------------------------------- #
def _ic_by_year(d, factor, target="y_exc"):
    x = d[["date", factor, target]].dropna()
    if x.empty or x[factor].nunique() < 2:
        return {"y2025": None, "y2026": None, "all": None, "pos_share": None}
    g = x.groupby("date")
    rf = g[factor].rank()
    rt = g[target].rank()
    df_ = rf - rf.groupby(x["date"]).transform("mean")
    dt_ = rt - rt.groupby(x["date"]).transform("mean")
    dd = x["date"]
    cov = (df_ * dt_).groupby(dd).mean()
    sf = (df_ ** 2).groupby(dd).mean().pow(0.5)
    st = (dt_ ** 2).groupby(dd).mean().pow(0.5)
    corr = (cov / (sf * st + 1e-12)).dropna()
    out = {}
    for tag, (lo, hi) in (("y2025", Y2025), ("y2026", Y2026)):
        c = corr[(corr.index >= lo) & (corr.index <= hi)]
        out[tag] = round(float(c.mean()), 4) if len(c) else None
    out["all"] = round(float(corr.mean()), 4) if len(corr) else None
    out["pos_share"] = round(100.0 * float((corr > 0).mean()), 1) if len(corr) else None
    return out


# --------------------------------------------------------------------------- #
# one-factor book
# --------------------------------------------------------------------------- #
def _book(d, factor, direction, window, cal, close_arr, cal_idx, bser):
    start, end = window
    s = d[(d["date"] >= start) & (d["date"] <= end)].copy()
    if s.empty:
        return {}
    s["sc"] = direction * s[factor]
    picks = {}
    for dt, grp in s.groupby("date"):
        picks[dt] = list(grp.sort_values("sc", ascending=False)["symbol"].head(TOP_N * 2))
    first_i = cal_idx[min(picks)]
    last_i = cal_idx[end] if end in cal_idx else len(cal) - 1
    dates = cal[first_i:last_i + 1]

    def close_of(sym, day):
        a = close_arr.get(sym)
        if a is None:
            return None
        v = a[cal_idx[day]]
        return float(v) if v == v and v > 0 else None

    curve, trades, final = pr._portfolio(
        dates, close_of, picks, TOP_N, HOLD, 0.0,
        config.PREDICT_COST_SIDE, CAPITAL)
    vals = [p[1] for p in curve]
    peak, dd = None, 0.0
    for v in vals:
        peak = v if peak is None else max(peak, v)
        dd = min(dd, 100.0 * (v / peak - 1.0))
    rets = [t["ret_pct"] for t in trades]
    b0 = bser.get(dates[0])
    bret = 100.0 * (bser.get(dates[-1]) / b0 - 1.0) if (b0 and dates[-1] in bser.index) else None
    return {"ret": round(100.0 * (vals[-1] / CAPITAL - 1.0), 1),
            "dd": round(dd, 1), "trades": len(trades),
            "win": round(100.0 * sum(1 for r in rets if r > 0) / len(rets), 0) if rets else None,
            "bench": round(bret, 1) if bret is not None else None}


# --------------------------------------------------------------------------- #
# market-timing signals
# --------------------------------------------------------------------------- #
def _timing_curve(bser, signal, cal, window, switch_cost=0.05):
    start, end = window
    dates = [d for d in cal if start <= d <= end and d in bser.index]
    equity = 1.0
    invested = False
    curve = []
    days_in = 0
    cost = switch_cost / 100.0
    for i in range(1, len(dates)):
        d_prev, d = dates[i - 1], dates[i]
        on = bool(signal.get(d_prev, False))
        r = float(bser[d] / bser[d_prev] - 1.0)
        if on != invested:
            equity *= (1.0 - cost)
            invested = on
        if on:
            equity *= (1.0 + r)
            days_in += 1
        curve.append([d, equity])
    if len(curve) < 2:
        return {}
    vals = [p[1] for p in curve]
    peak, dd = None, 0.0
    for v in vals:
        peak = v if peak is None else max(peak, v)
        dd = min(dd, 100.0 * (v / peak - 1.0))
    return {"ret": round(100.0 * (vals[-1] - 1.0), 1), "dd": round(dd, 1),
            "days_in": round(100.0 * days_in / max(1, len(curve) - 1), 0)}


def _market_tests(d, cal, bench):
    bmap = {b[0]: float(b[1]) for b in bench}
    bser = pd.Series(bmap)
    sma50 = bser.rolling(50).mean()
    sma200 = bser.rolling(200).mean()
    mf = pr._macro_frame(cal, refresh=False)
    vix = np.exp(mf["vix_log"])
    vix_med = vix.rolling(252, min_periods=60).median()
    br = d.groupby("date")["ma200"].apply(lambda s: float((s > 0).mean()))
    signals = [
        ("n50", "Nifty 50 above its 50-day average", bser > sma50),
        ("n200", "Nifty 50 above its 200-day average", bser > sma200),
        ("golden", "Nifty 50-day average above its 200-day average", sma50 > sma200),
        ("vix_low", "India VIX below its 1-year median", vix < vix_med),
        ("vix_fall", "India VIX fell over the last 5 days", mf["vix_chg5"] < 0),
        ("inr_up", "Rupee stronger over 1 month (USD/INR fell)", mf["inr_21"] < 0),
        ("crude_down", "Crude oil fell over 1 month", mf["crude_21"] < 0),
        ("gold_down", "Gold fell over 1 month", mf["gold_21"] < 0),
        ("yield_down", "US 10-year yield fell over 1 month", mf["tnx_21"] < 0),
        ("spx_up", "S&P 500 rose over 1 month", mf["spx_21"] > 0),
        ("breadth", "More than half of stocks above 200-day average", br > 0.5),
    ]
    rows = []
    for sid, label, sig in signals:
        r25 = _timing_curve(bser, sig, cal, Y2025)
        r26 = _timing_curve(bser, sig, cal, Y2026)
        if not r25 or not r26:
            continue
        rows.append({"id": sid, "label": label,
                     "ret2025": r25["ret"], "dd2025": r25["dd"], "in2025": r25["days_in"],
                     "ret2026": r26["ret"], "dd2026": r26["dd"], "in2026": r26["days_in"]})
    rows.sort(key=lambda r: -(min(r["ret2025"], r["ret2026"])))
    return rows


# --------------------------------------------------------------------------- #
# study
# --------------------------------------------------------------------------- #
def study(df, cal, close_arr, cal_idx, bench):
    """Build the factor scorecard (stock factors + market-timing signals)."""
    d = df[(df["close"] >= config.PREDICT_MIN_PRICE) &
           (df["turnover_cr"] >= config.PREDICT_MIN_TURNOVER_CR)].copy()
    bser = pd.Series({b[0]: float(b[1]) for b in bench})
    rows = []
    for f in STOCK_FACTORS:
        ic = _ic_by_year(d, f)
        direction = 1 if (ic["y2025"] or 0) >= 0 else -1
        r25 = _book(d, f, direction, Y2025, cal, close_arr, cal_idx, bser)
        r26 = _book(d, f, direction, Y2026, cal, close_arr, cal_idx, bser)
        same_sign = (ic["y2025"] is not None and ic["y2026"] is not None
                     and ic["y2025"] * ic["y2026"] > 0)
        both_pos = (r25.get("ret", -99) > 0) and (r26.get("ret", -99) > 0)
        if same_sign and both_pos:
            verdict = "consistent"
        elif both_pos and (ic["y2025"] is None or ic["y2026"] is None):
            verdict = "positive both"
        elif both_pos:
            verdict = "positive both, sign flipped"
        elif r25.get("ret", -99) > 0 or r26.get("ret", -99) > 0:
            verdict = "mixed"
        else:
            verdict = "failed"
        rows.append({
            "f": f, "label": pr.FEATURE_LABELS.get(f, f),
            "side": "high" if direction > 0 else "low",
            "ic2025": ic["y2025"], "ic2026": ic["y2026"], "pos_share": ic["pos_share"],
            "ret2025": r25.get("ret"), "dd2025": r25.get("dd"), "trades2025": r25.get("trades"),
            "ret2026": r26.get("ret"), "dd2026": r26.get("dd"), "trades2026": r26.get("trades"),
            "verdict": verdict,
        })
    rows.sort(key=lambda r: -(min(r["ret2025"] or -99, r["ret2026"] or -99)))
    market = _market_tests(d, cal, bench)
    return {
        "stocks": rows,
        "market": market,
        "market_only": MARKET_ONLY,
        "years": {"y2025": {"start": Y2025[0], "end": Y2025[1], "bench": 10.1},
                  "y2026": {"start": Y2026[0], "end": Y2026[1], "bench": -3.3}},
        "rule": ("One-factor book: top 10 stocks by the input, equal weight, rebalanced every 20 trading days, "
                 "no trailing stop, 0.25% round-trip costs. The side (high or low) is fixed from the 2025 IC sign "
                 "and kept for 2026. IC = average daily rank correlation between the input and the next 10-day "
                 "return minus Nifty 50. |IC| under 0.03 is weak."),
        "timing_rule": ("Timing rule: hold the Nifty 50 on days after the signal was on at the previous close, "
                        "else cash. 0.05% cost per switch. Nifty 50 buy-and-hold: +10.1% in 2025, -3.3% in 2026."),
        "note": ("Single-factor results are noisy: each book holds only 10 names and makes about 12 bets a year. "
                 "A factor that worked in both years is a hint, not a promise. The full model blends 53 inputs "
                 "because no single input was strong enough alone. The four Nifty features in the old 22 (mkt5, "
                 "mkt21, mkt50, mktv20) move together for every stock, so they are tested above as timing signals, "
                 "not as stock ranks."),
    }


def _run(verbose=True):
    t0 = time.time()
    cache, bench = mom.fetch_daily(refresh=False, verbose=False)
    df, cal, close_arr, cal_idx = pr._dataset(cache, bench, config.PREDICT_HORIZON)
    out = study(df, cal, close_arr, cal_idx, bench)
    def f3(v):
        return f"{v:+.3f}" if v is not None else "   — "

    def p1(v):
        return f"{v:+.1f}%" if v is not None else "    —"

    if verbose:
        print(f"{'factor':12s} {'side':5s} {'IC25':>8s} {'IC26':>8s} {'2025':>8s} {'2026':>8s}  verdict")
        for r in out["stocks"]:
            print(f"{r['f']:12s} {r['side']:5s} {f3(r['ic2025']):>8s} {f3(r['ic2026']):>8s} "
                  f"{p1(r['ret2025']):>8s} {p1(r['ret2026']):>8s}  {r['verdict']}")
        print()
        print(f"{'signal':12s} {'2025':>8s} {'dd25':>7s} {'2026':>8s} {'dd26':>7s}")
        for r in out["market"]:
            print(f"{r['id']:12s} {p1(r['ret2025']):>8s} {r['dd2025']:>6.1f}% {p1(r['ret2026']):>8s} {r['dd2026']:>6.1f}%")
        print(f"done in {round(time.time() - t0, 1)}s")
    return out


if __name__ == "__main__":
    _run()
