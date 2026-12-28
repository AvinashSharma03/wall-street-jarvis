"""Short-term momentum (scalping) strategies and this-year backtest.

This is NOT the Buffett screen. The Buffett tabs hold for years and test
quality, valuation, management and owner returns. This tab holds for 3-15
trading days, ranks stocks by price momentum alone, and exits on a trailing
stop. No fundamentals are used.

Six strategy families are tested on the same daily prices and the same costs:

  1. rs3m       3-month relative strength, top 10, hold 5 days
  2. rs6m1m     6-month momentum skipping the last month, top 10, hold 10 days
  3. breakout   52-week-high breakout with 1.5x volume, hold 10 days
  4. emacross   20/50 EMA cross with RSI > 50 and ADX > 20, hold 15 days
  5. template   Minervini-style moving-average stack, top 8, hold 10 days
  6. burst      5-day price burst with 1.5x volume, top 5, hold 3 days
  7. breakout_n50  52-week-high breakout with volume, but only when the Nifty
                   50 is above its 50-day average; top 8, hold 20 days, 12% stop

The backtest uses daily closes from 1 Jan this year to the latest close, pays
0.125% on each buy and sell (0.25% round trip), and starts with a paper
Rs 1,00,000 per strategy. It is in-sample: the best rule was picked by looking
at the same year it is judged on, so live results will usually be worse.
A two-year check (2025 and 2026) of the tuned rules is also stored, built from
the same prices and costs. Research only, not investment advice.

Run:  python -m src.momentum            (uses today's price cache)
      python -m src.momentum --refresh  (re-download daily prices first)
"""
import json
import os
import time
from datetime import date, datetime

import config
from .universe import (_read_nse_csv, exchange_tickers, load_universe,
                       merge_bars, to_yahoo)

DAILY_FILE = os.path.join(config.CACHE_DIR, "prices_daily.json")
STATE_PATH = os.path.join(config.STATE_DIR, "momentum.json")
BENCH_YAHOO = "^NSEI"
BENCH_NAME = "Nifty 50"
HISTORY_PERIOD = "3y"   # enough history to train the daily prediction model too


# --------------------------------------------------------------------------- #
# universe + daily prices
# --------------------------------------------------------------------------- #
def universe_symbols():
    """Nifty 50 + Midcap 150 + Smallcap 250 + Microcap 250, de-duplicated."""
    syms = [u["symbol"] for u in load_universe()]
    for r in _read_nse_csv(os.path.join(config.DATA_DIR, "nifty50.csv")):
        syms.append(r["symbol"])
    return list(dict.fromkeys(syms))


def _name_map():
    names = {}
    for r in _read_nse_csv(os.path.join(config.DATA_DIR, "nifty50.csv")):
        names[r["symbol"]] = r.get("name") or r["symbol"]
    for u in load_universe():
        names.setdefault(u["symbol"], u.get("name") or u["symbol"])
    return names


def _f(x):
    try:
        v = float(x)
        return None if v != v else v
    except (TypeError, ValueError):
        return None


def _dl_bars(yf, tickers, period=HISTORY_PERIOD):
    """Download daily bars for tickers. Returns {yahoo_ticker: [bars]}.

    Bar = [iso_date, close, high, low, volume], oldest first.
    """
    data = None
    for _ in range(3):
        try:
            data = yf.download(tickers, period=period, interval="1d",
                               auto_adjust=True, group_by="ticker",
                               threads=True, progress=False)
        except Exception:  # noqa: BLE001
            data = None
        if data is not None and len(data):
            break
        time.sleep(1.5)
    if data is None or not len(data):
        return {}
    multi = hasattr(data.columns, "levels") and data.columns.nlevels > 1
    out = {}
    for t in tickers:
        try:
            frame = data[t] if multi else data
            if "Close" not in frame.columns:
                continue
            bars = []
            for stamp, row in frame.iterrows():
                c = _f(row.get("Close"))
                if c is None or c <= 0:
                    continue
                h = _f(row.get("High"))
                low = _f(row.get("Low"))
                v = _f(row.get("Volume"))
                bars.append([stamp.date().isoformat(), round(c, 2),
                             round(h if h is not None else c, 2),
                             round(low if low is not None else c, 2),
                             int(v or 0)])
            if bars:
                out[t] = bars
        except Exception:  # noqa: BLE001
            continue
    return out


def _save_daily(data, bench, checked=None):
    payload = {"_fetched_at": datetime.now().isoformat(), "_period": HISTORY_PERIOD,
               "data": data, "bench": bench,
               "_bse_checked": checked or {}}
    tmp = DAILY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    os.replace(tmp, DAILY_FILE)


def _short_history(bars, bench):
    """True when bars are missing or too short for the full price window."""
    if not bars:
        return True
    if not bench:
        return len(bars) < 80
    if bars[0][0] > bench[0][0] or bars[-1][0] < bench[-1][0]:
        return True
    days = sum(1 for b in bench if b[0] >= bars[0][0])
    return days > 0 and len(bars) < 0.9 * days


def exchange_fallback(yf, syms, cache, bench, period=HISTORY_PERIOD,
                      checked=None, verbose=False, label="daily"):
    """Fill missing or short NSE history from the other exchange (BSE).

    For each symbol whose NSE bars are too short, download SYMBOL.BO and
    merge the bars (NSE wins on shared dates). Symbols tried today are kept in
    `checked` so they are not fetched again on the same day. Returns the
    number of symbols that got BSE bars.
    """
    checked = checked if checked is not None else {}
    today = date.today().isoformat()
    need = [s for s in syms
            if checked.get(s) != today and _short_history(cache.get(s), bench)]
    if not need:
        return 0
    if verbose:
        print(f"  {label}: NSE history short for {len(need)} symbols; trying BSE")
    used = 0
    for i in range(0, len(need), 40):
        batch = need[i:i + 40]
        boticks = [exchange_tickers(s)[1] for s in batch]
        got = _dl_bars(yf, boticks, period=period)
        if got:
            for s, b in zip(batch, boticks):
                other = got.get(b) or []
                if other:
                    cache[s] = merge_bars(cache.get(s) or [], other)
                    used += 1
                checked[s] = today
        if verbose:
            print(f"  {label}: BSE fallback {min(i + 40, len(need))}/{len(need)}")
    return used


def fetch_daily(refresh=False, verbose=True):
    """Daily bars for the whole screen universe + the Nifty 50 index, cached.

    NSE (.NS) is the primary source. When a stock's NSE history is missing or
    too short for the 3-year window, BSE (.BO) bars are merged in.
    """
    cache, bench, checked = {}, [], {}
    if not refresh and os.path.exists(DAILY_FILE):
        try:
            with open(DAILY_FILE, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if payload.get("_period") != HISTORY_PERIOD:
                cache, bench, checked = {}, [], {}
            else:
                cache = payload.get("data") or {}
                bench = payload.get("bench") or []
                checked = payload.get("_bse_checked") or {}
            if payload.get("_fetched_at", "")[:10] == date.today().isoformat() and cache and bench:
                return cache, bench
        except Exception:  # noqa: BLE001
            cache, bench, checked = {}, [], {}
    import yfinance as yf

    syms = universe_symbols()
    todo = [s for s in syms if refresh or not cache.get(s)]
    if verbose:
        print(f"Momentum prices: {len(todo)} tickers to fetch ({len(syms) - len(todo)} cached)")
    if refresh or not bench:
        bench = _dl_bars(yf, [BENCH_YAHOO], period=HISTORY_PERIOD).get(BENCH_YAHOO) or bench
    if refresh:
        checked = {}
    for i in range(0, len(todo), 40):
        batch = todo[i:i + 40]
        yticks = [to_yahoo(s) for s in batch]
        got = _dl_bars(yf, yticks, period=HISTORY_PERIOD)
        for s, y in zip(batch, yticks):
            cache[s] = got.get(y) or cache.get(s) or []
        if verbose:
            print(f"  daily prices {min(i + 40, len(todo))}/{len(todo)}")
        _save_daily(cache, bench, checked)
    exchange_fallback(yf, syms, cache, bench, checked=checked, verbose=verbose)
    _save_daily(cache, bench, checked)
    return cache, bench


# --------------------------------------------------------------------------- #
# indicators (plain lists, no numpy dependency)
# --------------------------------------------------------------------------- #
def _sma_series(vals, n):
    out = [None] * len(vals)
    s = 0.0
    for i, v in enumerate(vals):
        s += v
        if i >= n:
            s -= vals[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def _ema_series(vals, n):
    out = [None] * len(vals)
    k = 2.0 / (n + 1)
    prev = None
    for i, v in enumerate(vals):
        if v is None:
            continue
        prev = v if prev is None else (v * k + prev * (1 - k))
        out[i] = prev
    return out


def _rsi_series(closes, n=14):
    out = [None] * len(closes)
    if len(closes) <= n:
        return out
    gains, losses = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0.0))
        losses.append(max(-d, 0.0))
    ag = sum(gains[:n]) / n
    al = sum(losses[:n]) / n
    out[n] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    for i in range(n + 1, len(closes)):
        ag = (ag * (n - 1) + gains[i - 1]) / n
        al = (al * (n - 1) + losses[i - 1]) / n
        out[i] = 100.0 if al == 0 else 100.0 - 100.0 / (1.0 + ag / al)
    return out


def _atr_series(highs, lows, closes, n=14):
    out = [None] * len(closes)
    tr = [None] * len(closes)
    for i in range(len(closes)):
        if i == 0:
            tr[i] = highs[i] - lows[i]
        else:
            tr[i] = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]),
                        abs(lows[i] - closes[i - 1]))
    for i in range(n - 1, len(closes)):
        window = tr[i - n + 1:i + 1]
        if all(x is not None for x in window):
            out[i] = sum(window) / n
    return out


def _adx_series(highs, lows, closes, n=14):
    size = len(closes)
    out = [None] * size
    if size < 2 * n:
        return out
    tr = [0.0] * size
    pdm = [0.0] * size
    ndm = [0.0] * size
    for i in range(1, size):
        up = highs[i] - highs[i - 1]
        dn = lows[i - 1] - lows[i]
        pdm[i] = up if (up > dn and up > 0) else 0.0
        ndm[i] = dn if (dn > up and dn > 0) else 0.0
        tr[i] = max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]),
                    abs(lows[i] - closes[i - 1]))
    atr = sum(tr[1:n + 1])
    sp = sum(pdm[1:n + 1])
    sn = sum(ndm[1:n + 1])

    def dx_value():
        if not atr:
            return 0.0
        pdi = 100.0 * sp / atr
        ndi = 100.0 * sn / atr
        return 100.0 * abs(pdi - ndi) / (pdi + ndi) if (pdi + ndi) else 0.0

    dx = [None] * size
    dx[n] = dx_value()
    for i in range(n + 1, size):
        atr = atr - atr / n + tr[i]
        sp = sp - sp / n + pdm[i]
        sn = sn - sn / n + ndm[i]
        dx[i] = dx_value()
    start = n
    first = dx[start:start + n]
    if any(x is None for x in first):
        return out
    adx = sum(first) / n
    out[start + n - 1] = adx
    for i in range(start + n, size):
        if dx[i] is None:
            continue
        adx = (adx * (n - 1) + dx[i]) / n
        out[i] = adx
    return out


def _panel(cache, calendar, start_idx):
    """Indicator arrays per symbol, aligned to the dates we simulate.

    The first date is one trading day before the backtest window (warm-up for
    the EMA-cross signal). Array index = date index in `dates`.
    """
    w0 = max(0, start_idx - 1)
    dates = calendar[w0:]
    panel = {}
    for sym, bars in cache.items():
        if len(bars) < 80:
            continue
        bdates = [b[0] for b in bars]
        closes = [b[1] for b in bars]
        highs = [b[2] for b in bars]
        lows = [b[3] for b in bars]
        vols = [b[4] for b in bars]
        size = len(bars)
        sma20 = _sma_series(closes, 20)
        sma50 = _sma_series(closes, 50)
        sma150 = _sma_series(closes, 150)
        sma200 = _sma_series(closes, 200)
        sma200_prev = [sma200[i - 20] if i >= 20 else None for i in range(size)]
        ema20 = _ema_series(closes, 20)
        ema50 = _ema_series(closes, 50)
        rsi = _rsi_series(closes, 14)
        atr = _atr_series(highs, lows, closes, 14)
        adx = _adx_series(highs, lows, closes, 14)
        ret1 = [None] * size
        ret5 = [None] * size
        ret21 = [None] * size
        ret63 = [None] * size
        ret126 = [None] * size
        ret6m1 = [None] * size
        vol_ratio = [None] * size
        high252 = [None] * size
        dist_high = [None] * size
        for i in range(size):
            c = closes[i]
            if i >= 1:
                ret1[i] = 100.0 * (c / closes[i - 1] - 1.0)
            if i >= 5:
                ret5[i] = 100.0 * (c / closes[i - 5] - 1.0)
            if i >= 21:
                ret21[i] = 100.0 * (c / closes[i - 21] - 1.0)
            if i >= 63:
                ret63[i] = 100.0 * (c / closes[i - 63] - 1.0)
            if i >= 126:
                ret126[i] = 100.0 * (c / closes[i - 126] - 1.0)
            if i >= 126:
                ret6m1[i] = 100.0 * (closes[i - 21] / closes[i - 126] - 1.0)
            if i >= 20:
                avg = sum(vols[i - 20:i]) / 20.0
                vol_ratio[i] = (vols[i] / avg) if avg > 0 else None
            if i >= 252:
                high252[i] = max(highs[i - 252:i])
            lo = max(0, i - 251)
            hh = max(highs[lo:i + 1])
            dist_high[i] = 100.0 * (hh / c - 1.0) if c else None

        series = {
            "close": closes, "sma20": sma20, "sma50": sma50, "sma150": sma150,
            "sma200": sma200, "sma200_prev": sma200_prev, "ema20": ema20,
            "ema50": ema50, "rsi": rsi, "atr": atr, "adx": adx,
            "ret1": ret1, "ret5": ret5, "ret21": ret21, "ret63": ret63,
            "ret126": ret126, "ret6m1": ret6m1, "vol_ratio": vol_ratio,
            "high252": high252, "dist_high": dist_high,
        }
        keys = list(series.keys())
        arrays = {k: [None] * len(dates) for k in keys}
        traded = [False] * len(dates)
        j, last = 0, None
        for mi, d in enumerate(dates):
            while j < size and bdates[j] <= d:
                last = j
                j += 1
            if last is None:
                continue
            traded[mi] = (bdates[last] == d)
            for k in keys:
                arrays[k][mi] = series[k][last]
        arrays["traded"] = traded
        panel[sym] = arrays
    return dates, panel


# --------------------------------------------------------------------------- #
# strategy selection rules
# --------------------------------------------------------------------------- #
def _sel_rs3m(P, syms, i, want):
    out = []
    for s in syms:
        a = P[s]
        if not a["traded"][i]:
            continue
        c, sm, r = a["close"][i], a["sma50"][i], a["ret63"][i]
        if c is None or sm is None or r is None:
            continue
        if c > sm and r > 0:
            out.append((r, s))
    out.sort(reverse=True)
    return [s for _, s in out[:want]]


def _sel_rs6m1m(P, syms, i, want):
    out = []
    for s in syms:
        a = P[s]
        if not a["traded"][i]:
            continue
        c, sm, m = a["close"][i], a["sma200"][i], a["ret6m1"][i]
        if c is None or sm is None or m is None:
            continue
        if c > sm and m > 0:
            out.append((m, s))
    out.sort(reverse=True)
    return [s for _, s in out[:want]]


def _sel_breakout(P, syms, i, want):
    out = []
    for s in syms:
        a = P[s]
        if not a["traded"][i]:
            continue
        c, h252, vr = a["close"][i], a["high252"][i], a["vol_ratio"][i]
        sm, r = a["sma50"][i], a["ret21"][i]
        if None in (c, h252, vr, sm) or r is None:
            continue
        if c > h252 and vr >= 1.5 and c > sm:
            out.append((r, s))
    out.sort(reverse=True)
    return [s for _, s in out[:want]]


def _sel_emacross(P, syms, i, want):
    out = []
    for s in syms:
        a = P[s]
        if not a["traded"][i]:
            continue
        e20, e50 = a["ema20"][i], a["ema50"][i]
        p20, p50 = a["ema20"][i - 1], a["ema50"][i - 1]
        rsi, adx = a["rsi"][i], a["adx"][i]
        if None in (e20, e50, p20, p50, rsi, adx):
            continue
        if e20 > e50 and p20 <= p50 and rsi > 50 and adx > 20:
            out.append((adx, s))
    out.sort(reverse=True)
    return [s for _, s in out[:want]]


def _exit_emacross(P, s, i):
    a = P[s]
    e20, e50 = a["ema20"][i], a["ema50"][i]
    return e20 is not None and e50 is not None and e20 < e50


def _sel_template(P, syms, i, want):
    out = []
    for s in syms:
        a = P[s]
        if not a["traded"][i]:
            continue
        c = a["close"][i]
        s50, s150, s200 = a["sma50"][i], a["sma150"][i], a["sma200"][i]
        s200p = a["sma200_prev"][i]
        dh, r63 = a["dist_high"][i], a["ret63"][i]
        if None in (c, s50, s150, s200, s200p, dh, r63):
            continue
        if (c >= 50 and c > s50 > s150 > s200 and s200 > s200p
                and dh <= 25 and r63 > 0):
            out.append((r63, s))
    out.sort(reverse=True)
    return [s for _, s in out[:want]]


def _sma50_days(bench_bars):
    """Dates where the Nifty 50 close is above its 50-day average."""
    closes = [b[1] for b in bench_bars]
    dates = [b[0] for b in bench_bars]
    sma = _sma_series(closes, 50)
    return {d for d, c, s in zip(dates, closes, sma) if s is not None and c > s}


def _sel_burst(P, syms, i, want):
    out = []
    for s in syms:
        a = P[s]
        if not a["traded"][i]:
            continue
        c, sm20, r5, vr = a["close"][i], a["sma20"][i], a["ret5"][i], a["vol_ratio"][i]
        if None in (c, sm20, r5, vr):
            continue
        if c >= 20 and c > sm20 and r5 >= 3.0 and vr >= 1.5:
            out.append((r5, s))
    out.sort(reverse=True)
    return [s for _, s in out[:want]]


# --------------------------------------------------------------------------- #
# strategies
# --------------------------------------------------------------------------- #
STRATEGIES = [
    {
        "id": "rs3m", "short": "RS 3M", "icon": "📈",
        "name": "3-month relative strength",
        "tagline": "Buy the 10 strongest stocks of the last 3 months. Hold 5 trading days.",
        "hold_days": 5, "rebalance": 5, "max_pos": 10, "stop_pct": 8.0,
        "sel": _sel_rs3m,
        "rules": [
            "Rank every stock in the Nifty 50, Midcap 150, Smallcap 250 and Microcap 250 by its 63-day (3-month) price return.",
            "Keep only stocks above their 50-day average with a positive 3-month return.",
            "Buy the top 10 in equal weights. Recheck every 5 trading days.",
            "Sell after 5 trading days, or earlier if the price falls 8% from its highest close since the buy.",
        ],
    },
    {
        "id": "rs6m1m", "short": "RS 6M-1M", "icon": "🚀",
        "name": "6-month momentum, skipping the last month",
        "tagline": "Rank on 6-month return but ignore the newest month. Hold 10 trading days.",
        "hold_days": 10, "rebalance": 10, "max_pos": 10, "stop_pct": 12.0,
        "sel": _sel_rs6m1m,
        "rules": [
            "Compute the 6-month return but skip the most recent 21 trading days (a common way to avoid short-term reversal).",
            "Keep only stocks above their 200-day average with a positive score.",
            "Buy the top 10 in equal weights. Recheck every 10 trading days.",
            "Sell after 10 trading days, or earlier if the price falls 12% from its highest close since the buy.",
        ],
    },
    {
        "id": "breakout", "short": "52W breakout", "icon": "💥",
        "name": "52-week high breakout with volume",
        "tagline": "Buy stocks closing above their 52-week high on 1.5x normal volume. Hold 10 days.",
        "hold_days": 10, "rebalance": 1, "max_pos": 10, "stop_pct": 8.0,
        "sel": _sel_breakout,
        "rules": [
            "A stock triggers when its close is above the highest high of the previous 252 trading days.",
            "The trigger day must have volume at least 1.5x the average of the previous 20 days, and the price must be above its 50-day average.",
            "Buy up to 10 names in equal weights; when there are more triggers, take the ones with the strongest 1-month return.",
            "Sell after 10 trading days, or earlier if the price falls 8% from its highest close since the buy.",
        ],
    },
    {
        "id": "emacross", "short": "EMA 20/50", "icon": "🧭",
        "name": "20/50 EMA cross with RSI and ADX filter",
        "tagline": "Buy when the 20-day EMA crosses above the 50-day EMA with RSI above 50 and ADX above 20.",
        "hold_days": 15, "rebalance": 1, "max_pos": 8, "stop_pct": 8.0,
        "sel": _sel_emacross, "exit_fn": _exit_emacross,
        "rules": [
            "Trigger: the 20-day EMA crosses above the 50-day EMA today (it was at or below yesterday).",
            "Confirm with RSI(14) above 50 and ADX(14) above 20. When there are more triggers, take the highest ADX.",
            "Buy up to 8 names in equal weights.",
            "Sell when the 20-day EMA falls back below the 50-day EMA, after 15 trading days, or on an 8% trailing stop.",
        ],
    },
    {
        "id": "template", "short": "Trend template", "icon": "🏗",
        "name": "Trend-template momentum (Minervini-style)",
        "tagline": "Buy strong stocks stacked above rising moving averages, near their 52-week high. Hold 10 days.",
        "hold_days": 10, "rebalance": 5, "max_pos": 8, "stop_pct": 10.0,
        "sel": _sel_template,
        "rules": [
            "Price must be above the 50-day average, which is above the 150-day average, which is above the 200-day average.",
            "The 200-day average must be higher than it was 20 trading days ago.",
            "Price must be within 25% of its 52-week high and above Rs 50, with a positive 3-month return.",
            "Buy the top 8 by 3-month return every 5 trading days. Sell after 10 trading days or on a 10% trailing stop.",
        ],
    },
    {
        "id": "burst", "short": "5-day burst", "icon": "⚡",
        "name": "5-day burst with volume surge",
        "tagline": "The purest scalping rule: buy a 5-day surge on 1.5x volume. Hold 3 trading days.",
        "hold_days": 3, "rebalance": 1, "max_pos": 5, "stop_pct": 5.0,
        "sel": _sel_burst,
        "rules": [
            "Trigger: the stock is up at least 3% over the last 5 trading days and closed above its 20-day average.",
            "Volume on the day must be at least 1.5x the 20-day average. Price must be at least Rs 20.",
            "Buy up to 5 names in equal weights, strongest 5-day gain first.",
            "Sell after 3 trading days, or earlier on a 5% trailing stop. This rule trades the most and pays the most costs.",
        ],
    },
    {
        "id": "breakout_n50", "short": "Breakout + filter", "icon": "🛡",
        "name": "52-week breakout with Nifty 50 trend filter",
        "tagline": "Buy 52-week-high breakouts on strong volume, only when the Nifty 50 is above its 50-day average. Hold 20 trading days.",
        "hold_days": 20, "rebalance": 1, "max_pos": 8, "stop_pct": 12.0,
        "gate": "n50", "sel": _sel_breakout,
        "rules": [
            "Market filter: only buy when the Nifty 50 closes above its 50-day average. When it is below, the rule sits in cash and waits.",
            "Trigger: a stock closes above the highest high of the previous 252 trading days, above its 50-day average, on volume at least 1.5x the 20-day average.",
            "Buy up to 8 names in equal weights; when there are more triggers, take the strongest 1-month return first.",
            "Hold 20 trading days, or sell earlier on a 12% trailing stop from the highest close since the buy.",
        ],
    },
]

# Tuned rules checked on both 2025 and 2026 (built in _two_year).
TWO_YEAR = [
    {"icon": "🛡", "label": "52-week breakout + Nifty above 50-day average",
     "settings": "Top 8 · hold 20 days · 12% stop", "gate": "n50",
     "strat": {"sel": "breakout", "max_pos": 8, "hold_days": 20, "stop_pct": 12.0,
              "rebalance": 1, "exit_fn": None}},
    {"icon": "🛡", "label": "Same breakout rule, top 5 only",
     "settings": "Top 5 · hold 20 days · 12% stop", "gate": "n50",
     "strat": {"sel": "breakout", "max_pos": 5, "hold_days": 20, "stop_pct": 12.0,
              "rebalance": 1, "exit_fn": None}},
    {"icon": "🚀", "label": "6-month momentum skipping the last month, long hold",
     "settings": "Top 12 · hold 20 days · no stop", "gate": "none",
     "strat": {"sel": "rs6m1m", "max_pos": 12, "hold_days": 20, "stop_pct": 0.0,
              "rebalance": 20, "exit_fn": None}},
    {"icon": "📈", "label": "3-month relative strength, long hold",
     "settings": "Top 8 · hold 20 days · no stop", "gate": "none",
     "strat": {"sel": "rs3m", "max_pos": 8, "hold_days": 20, "stop_pct": 0.0,
              "rebalance": 20, "exit_fn": None}},
]
_SEL_BY_ID = {"breakout": _sel_breakout, "rs6m1m": _sel_rs6m1m, "rs3m": _sel_rs3m}


# --------------------------------------------------------------------------- #
# simulation + stats
# --------------------------------------------------------------------------- #
def _max_dd(values):
    peak, worst = None, 0.0
    for v in values:
        if v is None:
            continue
        peak = v if peak is None else max(peak, v)
        if peak:
            worst = min(worst, 100.0 * (v / peak - 1.0))
    return round(worst, 1)


def _simulate(strat, P, syms, dates, capital, cost_side, gate_days=None):
    cash = float(capital)
    positions = {}
    trades = []
    curve = []
    cost_buy = cost_side / 100.0
    stop = strat["stop_pct"] / 100.0
    mx, hold, reb = strat["max_pos"], strat["hold_days"], strat["rebalance"]
    exit_fn = strat.get("exit_fn")
    exposure = []

    def close_positions(i, force=False):
        nonlocal cash
        for s in list(positions):
            p = positions[s]
            c = P[s]["close"][i]
            if c is None:
                continue
            reason = None
            if force:
                reason = "end"
            elif stop > 0 and c <= p["peak"] * (1.0 - stop):
                reason = "stop"
            elif i - p["entry_i"] >= hold:
                reason = "time"
            elif exit_fn and exit_fn(P, s, i):
                reason = "signal"
            if not reason:
                continue
            proceeds = p["qty"] * c * (1.0 - cost_buy)
            cash += proceeds
            trades.append({
                "symbol": s, "entry_date": dates[p["entry_i"]], "exit_date": dates[i],
                "entry": round(p["entry"], 2), "exit": round(c, 2),
                "ret_pct": round(100.0 * (proceeds / p["cost"] - 1.0), 2),
                "days": i - p["entry_i"], "reason": reason,
            })
            del positions[s]

    for i in range(1, len(dates)):
        for s, p in positions.items():
            c = P[s]["close"][i]
            if c is not None and c > p["peak"]:
                p["peak"] = c
        close_positions(i)
        if ((i - 1) % reb == 0 and len(positions) < mx
                and (gate_days is None or dates[i] in gate_days)):
            cands = strat["sel"](P, syms, i, mx + len(positions))
            cands = [s for s in cands if s not in positions and P[s]["close"][i]]
            cands = cands[:mx - len(positions)]
            if cands:
                held = sum(p["qty"] * (P[s]["close"][i] or p["entry"])
                           for s, p in positions.items())
                equity = cash + held
                per = min(cash / len(cands), equity / mx)
                if per >= 100:
                    for s in cands:
                        px = P[s]["close"][i]
                        qty = per * (1.0 - cost_buy) / px
                        positions[s] = {"qty": qty, "entry": px, "entry_i": i,
                                        "peak": px, "cost": per}
                        cash -= per
        held = sum(p["qty"] * (P[s]["close"][i] or p["entry"])
                   for s, p in positions.items())
        equity = cash + held
        exposure.append((held / equity) if equity > 0 else 0.0)
        curve.append([dates[i], round(equity, 1)])

    close_positions(len(dates) - 1, force=True)
    final = curve[-1][1] if curve else float(capital)
    return curve, trades, final, exposure


def _stats(curve, trades, exposure, capital, bench_curve):
    if not curve:
        return {}, {}
    values = [p[1] for p in curve]
    start, end = curve[0][0], curve[-1][0]
    final = values[-1]
    years = (date.fromisoformat(end) - date.fromisoformat(start)).days / 365.25
    rets = [t["ret_pct"] for t in trades]
    wins = [r for r in rets if r > 0]
    stats = {
        "start": start, "end": end, "days": len(curve),
        "capital": round(capital), "final_value": round(final),
        "return_pct": round(100.0 * (final / capital - 1.0), 1),
        "cagr_pct": round(100.0 * ((final / capital) ** (1.0 / years) - 1.0), 1)
        if years > 0.08 and final > 0 else None,
        "max_dd_pct": _max_dd(values),
        "trades": len(trades),
        "win_rate_pct": round(100.0 * len(wins) / len(rets), 0) if rets else None,
        "avg_trade_pct": round(sum(rets) / len(rets), 2) if rets else None,
        "best_trade_pct": round(max(rets), 1) if rets else None,
        "worst_trade_pct": round(min(rets), 1) if rets else None,
        "avg_hold_days": round(sum(t["days"] for t in trades) / len(trades), 1) if trades else None,
        "exposure_pct": round(100.0 * sum(exposure) / len(exposure), 0) if exposure else None,
    }
    bstart = bench_curve[0][1] if bench_curve else None
    bvals = [p[1] for p in bench_curve] if bench_curve else []
    bench = {}
    if bstart:
        bench = {
            "start": bench_curve[0][0], "end": bench_curve[-1][0],
            "return_pct": round(100.0 * (bvals[-1] / bstart - 1.0), 1),
            "max_dd_pct": _max_dd(bvals),
            "curve": bench_curve,
        }
    return stats, bench


def _pick(sym, P, i, strat, names):
    a = P[sym]
    c = a["close"][i]

    def r2(x, n=2):
        return None if x is None else round(x, n)

    def vs(sm):
        v = a[sm][i]
        return round(100.0 * (c / v - 1.0), 1) if (v and c) else None

    return {
        "symbol": sym, "name": names.get(sym, sym), "price": r2(c),
        "ret_1d": r2(a["ret1"][i]), "ret_5d": r2(a["ret5"][i]),
        "ret_21d": r2(a["ret21"][i]), "ret_63d": r2(a["ret63"][i]),
        "ret_6m1m": r2(a["ret6m1"][i]),
        "vs50": vs("sma50"), "vs200": vs("sma200"),
        "dist_high": r2(a["dist_high"][i]),
        "rsi": r2(a["rsi"][i], 1), "adx": r2(a["adx"][i], 1),
        "vol_ratio": r2(a["vol_ratio"][i]),
        "atr": r2(a["atr"][i]),
        "stop": r2(c * (1.0 - strat["stop_pct"] / 100.0)) if c else None,
        "stop_pct": strat["stop_pct"], "hold_days": strat["hold_days"],
    }


def _two_year(cache, bench_bars, calendar):
    """Backtest the tuned rules on 2025 and on this year with the same costs."""
    capital = float(config.MOMENTUM_CAPITAL)
    cost_side = float(config.MOMENTUM_COST_SIDE)
    bmap = {b[0]: b[1] for b in bench_bars}
    n50_days = _sma50_days(bench_bars)
    out = {"windows": {}, "rows": []}
    panels = {}
    for tag, start, end in (("y2025", "2025-01-01", "2025-12-31"),
                            ("y2026", "2026-01-01", calendar[-1])):
        cal_w = [d for d in calendar if d <= end]
        si = next((i for i, d in enumerate(cal_w) if d >= start), None)
        if si is None or si >= len(cal_w) - 10:
            continue
        dates, panel = _panel(cache, cal_w, si)
        syms = list(panel.keys())
        panels[tag] = (dates, panel, syms)
        vals = [bmap[d] for d in dates[1:] if d in bmap]
        out["windows"][tag] = {
            "start": dates[1], "end": dates[-1], "days": len(dates) - 1,
            "bench_return_pct": round(100.0 * (vals[-1] / vals[0] - 1.0), 1) if vals else None,
            "bench_max_dd_pct": _max_dd(vals),
        }
    for r in TWO_YEAR:
        row = {"icon": r["icon"], "label": r["label"], "settings": r["settings"],
               "gate": r.get("gate")}
        for tag, (dates, panel, syms) in panels.items():
            strat = dict(r["strat"])
            strat["sel"] = _SEL_BY_ID[strat["sel"]]
            gate_days = n50_days if r.get("gate") == "n50" else None
            curve, trades, final, exposure = _simulate(
                strat, panel, syms, dates, capital, cost_side, gate_days=gate_days)
            stats, _ = _stats(curve, trades, exposure, capital, [])
            row[tag] = {
                "return_pct": stats.get("return_pct"),
                "max_dd_pct": stats.get("max_dd_pct"),
                "trades": stats.get("trades"),
                "win_rate_pct": stats.get("win_rate_pct"),
                "avg_trade_pct": stats.get("avg_trade_pct"),
            }
        out["rows"].append(row)
    out["note"] = ("Tuned rules on 2025 and 2026 with the same prices, ₹1,00,000 start and "
                   "0.25% round-trip costs. The settings were chosen after testing many combinations "
                   "on these two years, so these results are optimistic. The market filter (Nifty 50 "
                   "above its 50-day average) decides only new buys; open positions still exit on time or stop.")
    return out


def build(refresh=False, verbose=True):
    cache, bench_bars = fetch_daily(refresh=refresh, verbose=verbose)
    if not cache or not bench_bars:
        raise SystemExit("No daily price data returned (Yahoo may be rate-limiting).")
    calendar = [b[0] for b in bench_bars]
    start_idx = next((i for i, d in enumerate(calendar)
                      if d >= config.MOMENTUM_START), None)
    if start_idx is None or start_idx >= len(calendar) - 10:
        raise SystemExit("Not enough daily price history for this year's backtest.")
    dates, panel = _panel(cache, calendar, start_idx)
    syms = list(panel.keys())
    if verbose:
        print(f"Momentum panel: {len(syms)} stocks, {len(dates) - 1} trading days "
              f"from {dates[1]} to {dates[-1]}")
    capital = float(config.MOMENTUM_CAPITAL)
    cost_side = float(config.MOMENTUM_COST_SIDE)
    names = _name_map()
    n50_days = _sma50_days(bench_bars)

    # benchmark: buy and hold the Nifty 50 with the same starting capital
    bmap = {b[0]: b[1] for b in bench_bars}
    bsim = [bmap[d] for d in dates if d in bmap]
    bcurve = []
    if bsim:
        base = bsim[0]
        bi = 0
        for d in dates[1:]:
            if d in bmap:
                bi += 1
            bcurve.append([d, round(capital * (bsim[min(bi, len(bsim) - 1)] / base), 1)])

    out_strategies = []
    for strat in STRATEGIES:
        gated = strat.get("gate") == "n50"
        gate_days = n50_days if gated else None
        curve, trades, final, exposure = _simulate(
            strat, panel, syms, dates, capital, cost_side, gate_days=gate_days)
        stats, bench = _stats(curve, trades, exposure, capital, bcurve)
        last = len(dates) - 1
        gate_open = (not gated) or (dates[last] in n50_days)
        if gated and not gate_open:
            picks = []
        else:
            picks = [_pick(s, panel, last, strat, names)
                     for s in strat["sel"](panel, syms, last, strat["max_pos"])]
        if gated:
            note = ("Nifty 50 is above its 50-day average today, so the market filter is ON. "
                    "These are the names this rule would buy on the latest close."
                    if gate_open else
                    "Market filter is OFF: the Nifty 50 is below its 50-day average today, so "
                    "this rule waits in cash. It will buy again when the Nifty closes back above "
                    "its 50-day average with fresh breakouts.")
        elif strat["rebalance"] > 1 or strat["id"] != "emacross":
            note = "Top names this rule would buy on the latest close."
        else:
            note = "Fresh crosses on the latest close; if empty, wait for the next trigger."
        out_strategies.append({
            "id": strat["id"], "short": strat["short"], "icon": strat["icon"],
            "name": strat["name"], "tagline": strat["tagline"],
            "rules": strat["rules"],
            "hold_days": strat["hold_days"], "rebalance_days": strat["rebalance"],
            "max_positions": strat["max_pos"], "stop_pct": strat["stop_pct"],
            "gate": strat.get("gate"), "gate_open": gate_open if gated else None,
            "gate_label": ("Nifty 50 above its 50-day average" if gated else None),
            "stats": stats, "curve": curve, "picks": picks, "note": note,
        })
        if verbose:
            st = stats
            print(f"  {strat['short']:<13} {st.get('return_pct'):>7}%  "
                  f"Nifty {bench.get('return_pct'):>6}%  maxDD {st.get('max_dd_pct'):>6}%  "
                  f"trades {st.get('trades'):>3}  win {st.get('win_rate_pct')}%  "
                  f"picks {len(picks)}")

    scored = [s for s in out_strategies if (s["stats"].get("trades") or 0) >= 3]
    best = max(scored or out_strategies,
               key=lambda s: s["stats"].get("return_pct") or -999)["id"]
    bench_stats = {}
    if bcurve:
        bvals = [p[1] for p in bcurve]
        bench_stats = {
            "symbol": BENCH_YAHOO, "name": BENCH_NAME,
            "return_pct": round(100.0 * (bvals[-1] / capital - 1.0), 1),
            "max_dd_pct": _max_dd(bvals),
            "curve": bcurve,
        }
    payload = {
        "as_of": dates[-1],
        "start": dates[1],
        "trading_days": len(dates) - 1,
        "capital": round(capital),
        "cost_roundtrip_pct": round(cost_side * 2, 3),
        "benchmark": bench_stats,
        "strategies": out_strategies,
        "best": best,
        "two_year": _two_year(cache, bench_bars, calendar),
        "caveats": [
            "This is short-term momentum trading, not Buffett-style investing. No business quality, valuation, owner or governance test is applied.",
            "The backtest covers this calendar year only. The rule with the best score was picked after seeing that same year, so its edge is flattered.",
            "Fills are assumed at the day's close. Real fills slip, especially in micro caps. Costs are set at 0.125% per side (0.25% round trip).",
            "The universe is today's index membership, so stocks that left the index are missing. Only 1-2 years of daily data are used.",
            "The gated breakout rule and the long-hold rules were tuned by testing many settings on 2025 and 2026. Picking the best of many tests flatters the winner, so live results will usually be lower. The 2025-2026 table on this page is a check, not a guarantee.",
            "Momentum rules trade often and can have losing streaks. Use small position sizes, and treat this as research, not investment advice.",
        ],
    }
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"), default=str)
    os.replace(tmp, STATE_PATH)
    return payload


def refresh(refresh_data=False, verbose=True):
    return build(refresh=refresh_data, verbose=verbose)


def load():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def main(argv=None):
    import argparse

    p = argparse.ArgumentParser(description="Short-term momentum strategies + backtest")
    p.add_argument("--refresh", action="store_true", help="re-download daily prices")
    args = p.parse_args(argv)
    data = build(refresh=args.refresh)
    print(f"Momentum: {len(data['strategies'])} strategies backtested from "
          f"{data['start']} to {data['as_of']}; best = {data['best']} -> {STATE_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
