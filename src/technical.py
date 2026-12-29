"""Technical read + historical-scenario study for one company.

Answers two questions the fundamentals cannot:

  1. What is the price doing right now - trend, momentum, volatility, drawdown?
  2. The last times this company was priced like it is today (same P/E band),
     what happened over the following 6 / 12 / 24 months?

Inputs are 10 years of daily closes plus the annual earnings and share-count
series the deep layer already caches, so the P/E history is this company's own
trailing P/E at each past date - not a vendor field and not a guess.

This is entry-timing context. It never moves the Buffett score and never
decides an alert: the screen buys businesses, this says whether today is a
reasonable day to start reading.
"""
import json
import logging
import os
import statistics
import time
from datetime import date, timedelta

import yfinance as yf

import config
from .data import _load_cache, _save_cache, _today_cache
from .universe import exchange_tickers

logging.getLogger("yfinance").setLevel(logging.CRITICAL)

HORIZONS = (("6m", 126), ("12m", 252), ("24m", 504))


# ---------------------------------------------------------------------------
# small maths helpers
# ---------------------------------------------------------------------------
def _rolling_mean(vals, n):
    out = [None] * len(vals)
    running = 0.0
    for i, v in enumerate(vals):
        running += v
        if i >= n:
            running -= vals[i - n]
        if i >= n - 1:
            out[i] = running / n
    return out


def _rsi(closes, n=14):
    """Wilder's RSI over the last n periods."""
    if len(closes) <= n:
        return None
    gains = losses = 0.0
    for i in range(1, n + 1):
        d = closes[i] - closes[i - 1]
        gains += max(d, 0.0)
        losses += max(-d, 0.0)
    ag, al = gains / n, losses / n
    for i in range(n + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        ag = (ag * (n - 1) + max(d, 0.0)) / n
        al = (al * (n - 1) + max(-d, 0.0)) / n
    if al == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + ag / al)


def _return(closes, bars):
    if len(closes) <= bars:
        return None
    base = closes[-1 - bars]
    if not base:
        return None
    return 100.0 * (closes[-1] / base - 1.0)


def _cagr(closes, bars):
    if len(closes) <= bars:
        return None
    base = closes[-1 - bars]
    if not base or base <= 0:
        return None
    years = bars / 252.0
    return 100.0 * ((closes[-1] / base) ** (1.0 / years) - 1.0)


def _forward(closes, i, bars):
    j = i + bars
    if j >= len(closes) or not closes[i]:
        return None
    return 100.0 * (closes[j] / closes[i] - 1.0)


def _median(vals):
    vals = [v for v in vals if v is not None]
    return round(statistics.median(vals), 1) if vals else None


def _pct(vals):
    """Percentile rank (0-100) of the last value inside vals."""
    vals = [v for v in vals if v is not None]
    if len(vals) < 5:
        return None
    last = vals[-1]
    below = sum(1 for v in vals if v < last)
    return round(100.0 * below / len(vals), 0)


# ---------------------------------------------------------------------------
# P/E history from the company's own earnings
# ---------------------------------------------------------------------------
def _eps_history(deep):
    """[(effective_date, eps)] from annual net income and share count.

    Yahoo labels an annual column by the fiscal period end, so a column
    labelled 2024 is the year ended 31-Mar-2024. Companies have up to 60 days
    to file, so it applies to prices from 1 June 2024 onwards (trailing P/E).
    """
    series = (deep or {}).get("series") or {}
    ni = series.get("net_income") or {}
    shares = series.get("shares") or {}
    out = []
    for year, profit in ni.items():
        try:
            y = int(year)
            q = shares.get(str(y)) or shares.get(y)
            if not q or profit is None:
                continue
            eps = float(profit) / float(q)
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        if eps > 0:
            out.append((date(y, 4, 1) + timedelta(days=config.FILING_LAG_DAYS), eps))
    return sorted(out)


def _pe_series(dates, closes, eps):
    """Trailing P/E at each price date, or None where no EPS is available yet."""
    if not eps:
        return [None] * len(dates)
    out = []
    k = 0
    cur = None
    for d, c in zip(dates, closes):
        while k < len(eps) and eps[k][0] <= d:
            cur = eps[k][1]
            k += 1
        out.append(round(c / cur, 2) if (cur and c) else None)
    return out


# ---------------------------------------------------------------------------
# Historical scenarios: "last time it was this expensive, what happened?"
# ---------------------------------------------------------------------------
def _scenarios(dates, closes, pe_hist, now_pe, band):
    """Monthly P/E-matched episodes and what followed, at 6/12/24 months."""
    if now_pe is None or now_pe <= 0:
        return {"n": 0, "band": band, "cases": [], "fwd": {}}

    lo, hi = now_pe * (1 - band), now_pe * (1 + band)
    step = 21                      # sample roughly monthly, not every day
    candidates = []
    for i in range(0, len(dates) - 126, step):
        pe = pe_hist[i]
        if pe is None or not (lo <= pe <= hi):
            continue
        # one episode per quarter, so a long cheap stretch is not counted 30x
        if candidates and (i - candidates[-1]) < 63:
            continue
        candidates.append(i)

    fwd = {}
    for label, bars in HORIZONS:
        rets = [r for r in (_forward(closes, i, bars) for i in candidates) if r is not None]
        if rets:
            fwd[label] = {
                "n": len(rets),
                "median": _median(rets),
                "hit": round(sum(1 for r in rets if r > 0) / len(rets), 2),
                "worst": round(min(rets), 1),
                "best": round(max(rets), 1),
            }

    cases = []
    for i in candidates[-8:]:
        cases.append({
            "date": dates[i].isoformat(),
            "pe": pe_hist[i],
            "price": round(closes[i], 2),
            "ret12": (round(_forward(closes, i, 252), 1)
                      if _forward(closes, i, 252) is not None else None),
            "ret24": (round(_forward(closes, i, 504), 1)
                      if _forward(closes, i, 504) is not None else None),
            "dd12": _worst_drawdown(closes, i, 252),
        })
    return {"n": len(candidates), "band": band, "lo": round(lo, 1),
            "hi": round(hi, 1), "cases": cases, "fwd": fwd}


def _worst_drawdown(closes, i, bars):
    window = closes[i:i + bars + 1]
    if len(window) < 5:
        return None
    peak = window[0]
    worst = 0.0
    for c in window:
        if c > peak:
            peak = c
        if peak:
            worst = min(worst, 100.0 * (c / peak - 1.0))
    return round(worst, 1)


# ---------------------------------------------------------------------------
# Timing score (display only)
# ---------------------------------------------------------------------------
def _timing(vs200, ma50, ma200, rsi, dd_high, analog):
    if vs200 is None:
        return None
    s = 0.0
    # Price near to slightly above its long average is the healthy entry zone;
    # far below is a falling knife, far above is paying up.
    if -10 <= vs200 <= 15:
        s += 25
    elif -25 <= vs200 < -10:
        s += 20
    elif vs200 < -25:
        s += 10
    else:
        s += 12
    if ma50 and ma200:
        s += 20 if ma50 > ma200 else 6
    if rsi is not None:
        if 45 <= rsi <= 65:
            s += 20
        elif 35 <= rsi < 45:
            s += 16
        elif 65 < rsi <= 75:
            s += 8
        elif rsi > 75:
            s += 2
        else:
            s += 10
    if dd_high is not None:
        if 10 <= dd_high <= 40:
            s += 20
        elif dd_high < 10:
            s += 12
        else:
            s += 8
    med = ((analog or {}).get("fwd") or {}).get("12m", {}).get("median")
    if med is not None:
        s += 15 if med >= 0 else 4
    return round(min(100.0, s), 1)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def analyze(symbol, row=None, deep=None):
    """Technical read + past-scenario study for one symbol. {} if no history."""
    period = getattr(config, "TECH_HISTORY_PERIOD", "10y")
    hist = None
    for ysym in exchange_tickers(symbol):
        try:
            h = yf.Ticker(ysym).history(
                period=period, interval="1d", auto_adjust=True)
        except Exception:  # noqa: BLE001
            h = None
        if h is not None and len(h) >= 260 and "Close" in h:
            if hist is None or len(h) > len(hist):
                hist = h
    if hist is None:
        return {}

    dates, closes = [], []
    for stamp, value in zip(hist.index, hist["Close"].tolist()):
        try:
            c = float(value)
        except (TypeError, ValueError):
            continue
        if c != c or c <= 0:
            continue
        dates.append(stamp.date())
        closes.append(c)
    if len(closes) < 260:
        return {}

    last = closes[-1]
    ma50_arr = _rolling_mean(closes, 50)
    ma200_arr = _rolling_mean(closes, 200)
    ma50, ma200 = ma50_arr[-1], ma200_arr[-1]
    vs200 = round(100.0 * (last / ma200 - 1.0), 1) if ma200 else None
    rsi = _rsi(closes[-250:] if len(closes) > 250 else closes)
    high = max(closes)
    dd_high = round(100.0 * (high - last) / high, 1) if high else None

    # worst peak-to-trough over the whole price history
    peak, max_dd = closes[0], 0.0
    for c in closes:
        peak = max(peak, c)
        max_dd = min(max_dd, 100.0 * (c / peak - 1.0))

    rets = [closes[i] / closes[i - 1] - 1.0 for i in range(1, len(closes))][-252:]
    vol = round(100.0 * statistics.pstdev(rets) * (252 ** 0.5), 1) if len(rets) > 20 else None

    above = [(closes[i] > ma200_arr[i]) for i in range(max(0, len(closes) - 120), len(closes))
             if ma200_arr[i]]
    days_above = sum(1 for a in above if a)

    if ma50 and ma200 and ma50 > ma200 and vs200 is not None and vs200 > 0:
        trend = "uptrend (above a rising 200-day average)"
    elif vs200 is not None and vs200 < -5:
        trend = "downtrend (below its 200-day average)"
    elif ma50 and ma200 and ma50 > ma200:
        trend = "recovering (short average above long average, price still below)"
    else:
        trend = "sideways"

    now_pe = (row or {}).get("pe")
    pe_hist = _pe_series(dates, closes, _eps_history(deep))
    band = getattr(config, "TECH_PE_BAND", 0.15)
    analog = _scenarios(dates, closes, pe_hist, now_pe, band)
    if analog.get("n", 0) < 3 and now_pe:      # too few episodes: widen the band once
        analog = _scenarios(dates, closes, pe_hist, now_pe, band * 2)

    pe_known = [p for p in pe_hist if p]
    pe_pct = _pct(pe_known)

    med12 = (analog.get("fwd") or {}).get("12m", {}).get("median")
    timing = _timing(vs200, ma50, ma200, rsi, dd_high, analog)

    # weekly downsampled closes for the drawer chart (~5 years)
    spark = [[dates[i].isoformat(), round(closes[i], 2)]
             for i in range(max(0, len(closes) - 1260), len(closes), 5)]

    return {
        "symbol": symbol,
        "as_of": dates[-1].isoformat(),
        "price": round(last, 2),
        "ma50": round(ma50, 2) if ma50 else None,
        "ma200": round(ma200, 2) if ma200 else None,
        "vs200": vs200,
        "rsi": round(rsi, 1) if rsi is not None else None,
        "trend": trend,
        "ret_3m": round(_return(closes, 63), 1) if _return(closes, 63) is not None else None,
        "ret_1y": round(_return(closes, 252), 1) if _return(closes, 252) is not None else None,
        "ret_3y": round(_return(closes, 756), 1) if _return(closes, 756) is not None else None,
        "ret_5y": round(_return(closes, 1260), 1) if _return(closes, 1260) is not None else None,
        "cagr_5y": round(_cagr(closes, 1260), 1) if _cagr(closes, 1260) is not None else None,
        "vol_1y": vol,
        "max_dd": round(max_dd, 1),
        "dd_high": dd_high,
        "days_above_200": days_above,
        "pe_now": now_pe,
        "pe_pct": pe_pct,
        "analog": analog,
        "analog12": med12,
        "analog_hit": (analog.get("fwd") or {}).get("12m", {}).get("hit"),
        "timing": timing,
        "spark": spark,
    }


def build_map(items, refresh=False, verbose=True):
    """items = [(symbol, row, deep)]. Cached per day in cache/technicals_<date>.json."""
    path = _today_cache("technicals")
    cache = {} if refresh else _load_cache(path)
    todo = [it for it in items if it[0] not in cache]
    for i, (sym, row, deep) in enumerate(todo, 1):
        cache[sym] = analyze(sym, row, deep)
        if verbose and i % 10 == 0:
            print(f"  technicals {i}/{len(todo)} ...")
            _save_cache(path, cache)
        time.sleep(config.REQUEST_SLEEP)
    if todo:
        _save_cache(path, cache)
    out = {}
    for sym, _, _ in items:
        t = cache.get(sym)
        if t:
            out[sym] = t
    return out


# ---------------------------------------------------------------------------
# Backfill: rebuild tech.json for the latest run, then rebuild the dashboard
# ---------------------------------------------------------------------------
def _load_deep_any():
    """Newest deep cache file, even if it is from an earlier day."""
    best, best_mtime = {}, -1
    try:
        names = [n for n in os.listdir(config.CACHE_DIR) if n.startswith("deep_v3_")]
    except OSError:
        return {}
    for name in names:
        path = os.path.join(config.CACHE_DIR, name)
        try:
            mtime = os.path.getmtime(path)
            if mtime <= best_mtime:
                continue
            with open(path, "r", encoding="utf-8") as f:
                best = json.load(f).get("data", {})
            best_mtime = mtime
        except Exception:  # noqa: BLE001
            continue
    return best


def main():
    from . import site as site_mod
    from .technical import build_map as _build

    runs = site_mod.load_runs()
    if not runs:
        raise SystemExit("No reports found in reports/ - run `python -m src.main` first.")
    run = runs[-1]
    deep_all = _load_deep_any()
    rows = {r["symbol"]: r for r in run["rows"]}
    watch = [a.get("symbol") for a in run["alerts"]]
    watch += [s for s, _ in sorted(((r["symbol"], r.get("composite") or 0)
                                    for r in run["rows"]),
                                   key=lambda x: x[1], reverse=True)]
    watch = list(dict.fromkeys([s for s in watch if s]))[:getattr(config, "TECH_SYMBOLS", 25)]
    items = [(s, rows.get(s) or {}, deep_all.get(s) or {}) for s in watch]
    print(f"Technicals for {len(items)} names from {run['date']} ...")
    tech = _build(items)
    path = os.path.join(run["dir"], "tech.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(tech, f, indent=1, default=str)
    print(f"wrote {path} ({len(tech)} names)")
    print(f"Dashboard: {site_mod.build()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
