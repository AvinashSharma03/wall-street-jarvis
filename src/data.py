"""Data layer: fetch price/fundamental snapshot + multi-year deep metrics.

Stage 1 (fast): one `.info` call per ticker -> market cap, ROE, D/E, margins,
growth, P/E, P/B, FCF, 52-week range. Cached to disk per day.
Stage 2 (deep): annual statements for the shortlist -> ROCE, ROE history,
margin stability, FCF years. Also cached.
"""
import json
import logging
import os
import statistics
import time
from datetime import date, datetime

import yfinance as yf

import config

logging.getLogger("yfinance").setLevel(logging.CRITICAL)
from .universe import exchange_tickers, to_yahoo


def _today_cache(name):
    return os.path.join(config.CACHE_DIR, f"{name}_{date.today().isoformat()}.json")


def _load_cache(path):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        ts = payload.get("_fetched_at")
        if ts:
            age_h = (datetime.now() - datetime.fromisoformat(ts)).total_seconds() / 3600
            if age_h > config.CACHE_TTL_HOURS:
                return {}
        return payload.get("data", {})
    except Exception:
        return {}


def _save_cache(path, data):
    payload = {"_fetched_at": datetime.now().isoformat(), "data": data}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, default=str)
    os.replace(tmp, path)


def fetch_snapshot(symbols, refresh=False, limit=None, verbose=True):
    """Return {symbol: yahoo_info_dict}. Cached per day."""
    path = _today_cache("snapshots")
    cache = {} if refresh else _load_cache(path)
    todo = [s for s in symbols if s not in cache]
    if limit is not None:
        todo = todo[:limit]

    total = len(todo)
    for i, sym in enumerate(todo, 1):
        info = {}
        for ysym in exchange_tickers(sym):
            try:
                info = yf.Ticker(ysym).info or {}
            except Exception as exc:  # noqa: BLE001
                info = {}
                if verbose:
                    print(f"  [warn] {sym} ({ysym}): {type(exc).__name__}")
            if info.get("marketCap") or info.get("longName"):
                break
        cache[sym] = info if (info.get("marketCap") or info.get("longName")) else {}
        if verbose and i % 25 == 0:
            print(f"  fetched {i}/{total} ...")
            _save_cache(path, cache)
        time.sleep(config.REQUEST_SLEEP)

    _save_cache(path, cache)
    return {s: cache.get(s, {}) for s in symbols}


def _series_row(df, names):
    if df is None or getattr(df, "empty", True):
        return None
    for name in names:
        if name in df.index:
            return df.loc[name]
    return None


def _to_float(x):
    try:
        f = float(x)
        return None if f != f else f
    except Exception:
        return None


def _sdict(series):
    """pandas Series indexed by Timestamp -> {year_str: float} (newest kept)."""
    d = {}
    if series is None:
        return d
    for col in series.index:
        v = _to_float(series.get(col))
        if v is None:
            continue
        y = getattr(col, "year", None)
        if y and str(y) not in d:
            d[str(int(y))] = v
    return d


def _expectation_stats(ticker):
    """Promise-vs-delivery stats from estimate surprises."""
    surprises = []
    try:
        eh = ticker.earnings_history
    except Exception:
        eh = None
    if eh is not None and len(eh) and "surprisePercent" in eh.columns:
        for v in eh["surprisePercent"].tolist():
            f = _to_float(v)
            if f is not None:
                surprises.append(f * 100.0)  # stored as fraction
    if not surprises:
        try:
            ed = ticker.earnings_dates
        except Exception:
            ed = None
        if ed is not None and len(ed):
            col = "Surprise(%)" if "Surprise(%)" in ed.columns else None
            if col:
                for v in ed[col].tolist():
                    f = _to_float(v)
                    if f is not None:
                        surprises.append(f)  # already in percent
    if not surprises:
        return {}
    beat = sum(1 for s in surprises if s > 0) / len(surprises)
    return {
        "n": len(surprises),
        "beat_rate": round(beat, 3),
        "avg_surprise": round(sum(surprises) / len(surprises), 2),
        "worst": round(min(surprises), 2),
        "stdev": round(statistics.pstdev(surprises), 2) if len(surprises) > 1 else 0.0,
    }


def fetch_deep(symbol, verbose=False):
    """Multi-year metrics for one ticker. Returns dict (possibly partial).

    NSE (.NS) is tried first; BSE (.BO) is used when NSE has no statements.
    """
    out = {}
    t = fin = bal = cfs = None
    for ysym in exchange_tickers(symbol):
        try:
            cand = yf.Ticker(ysym)
            cfin = cand.financials      # income statement, annual, newest first
            cbal = cand.balance_sheet
            ccfs = cand.cashflow
        except Exception as exc:  # noqa: BLE001
            if verbose:
                print(f"  [deep warn] {symbol} ({ysym}): {type(exc).__name__}")
            continue
        if any(df is not None and len(df) for df in (cfin, cbal, ccfs)):
            t, fin, bal, cfs = cand, cfin, cbal, ccfs
            break
    if t is None:
        return out

    revenue = _series_row(fin, ["Total Revenue", "Operating Revenue"])
    ebit = _series_row(fin, ["EBIT", "Operating Income"])
    net_income = _series_row(fin, ["Net Income", "Net Income Common Stockholders"])

    if revenue is not None and ebit is not None:
        opm = []
        for col in revenue.index:
            r = _to_float(revenue.get(col))
            e = _to_float(ebit.get(col)) if ebit is not None else None
            if r and e is not None and r != 0:
                opm.append(100.0 * e / r)
        if opm:
            out["opm_hist"] = opm
            out["opm_min"] = min(opm)
            out["opm_avg"] = sum(opm) / len(opm)

    equity = _series_row(bal, ["Stockholders Equity", "Total Equity Gross Minority Interest"])
    total_assets = _series_row(bal, ["Total Assets"])
    cur_liab = _series_row(bal, ["Current Liabilities", "Total Current Liabilities"])
    if net_income is not None and equity is not None:
        roes = []
        for col in net_income.index:
            ni = _to_float(net_income.get(col))
            eq = _to_float(equity.get(col)) if equity is not None and col in equity.index else None
            if ni is not None and eq and eq > 0:
                roes.append(100.0 * ni / eq)
        if roes:
            out["roe_hist"] = roes
            out["roe_min"] = min(roes)
            out["roe_avg"] = sum(roes) / len(roes)

    # ROCE = EBIT / (Total Assets - Current Liabilities), averaged over years
    if ebit is not None and total_assets is not None and cur_liab is not None:
        roces = []
        for col in ebit.index:
            e = _to_float(ebit.get(col))
            ta = _to_float(total_assets.get(col)) if col in total_assets.index else None
            cl = _to_float(cur_liab.get(col)) if col in cur_liab.index else None
            if e is not None and ta and cl is not None:
                ce = ta - cl
                if ce > 0:
                    roces.append(100.0 * e / ce)
        if roces:
            out["roce_hist"] = roces
            out["roce_avg"] = sum(roces) / len(roces)

    # Free cash flow history
    ocf = _series_row(cfs, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
    capex = _series_row(cfs, ["Capital Expenditure", "Capital Expenditures"])
    if ocf is not None and capex is not None:
        fcfs = []
        for col in ocf.index:
            o = _to_float(ocf.get(col))
            c = _to_float(capex.get(col)) if col in capex.index else None
            if o is not None and c is not None:
                fcfs.append(o + c)  # capex is negative in yfinance
        if fcfs:
            out["fcf_hist"] = fcfs
            out["fcf_positive_years"] = sum(1 for x in fcfs if x > 0)
            out["fcf_years"] = len(fcfs)

    # Revenue CAGR across available years
    if revenue is not None:
        vals = [v for v in (_to_float(revenue.get(c)) for c in revenue.index) if v]
        if len(vals) >= 2:
            newest, oldest = vals[0], vals[-1]
            years = len(vals) - 1
            if oldest and oldest > 0:
                out["rev_cagr"] = 100.0 * ((newest / oldest) ** (1.0 / years) - 1.0)

    # --- Credibility layer inputs ---
    recv = _series_row(bal, ["Accounts Receivable", "Gross Accounts Receivable"])
    shares = _series_row(bal, ["Share Issued", "Ordinary Shares Number"])
    debt_s = _series_row(bal, ["Total Debt"])

    # --- Owner-operating layer inputs ---
    # Dividends are reported as a negative financing outflow.
    div_s = _series_row(cfs, ["Cash Dividends Paid", "Common Stock Dividend Paid"])
    out["series"] = {
        "revenue": _sdict(revenue),
        "net_income": _sdict(net_income),
        "cfo": _sdict(ocf),
        "capex": _sdict(capex),
        "total_assets": _sdict(total_assets),
        "receivables": _sdict(recv),
        "shares": _sdict(shares),
        "debt": _sdict(debt_s),
        "equity": _sdict(equity),
        "ebit": _sdict(ebit),
        "dividends": {y: abs(v) for y, v in _sdict(div_s).items()},
    }
    out["expectation"] = _expectation_stats(t)
    return out


def fetch_deep_batch(symbols, verbose=True):
    path = _today_cache("deep_v3")
    cache = _load_cache(path)
    todo = [s for s in symbols if s not in cache]
    for i, sym in enumerate(todo, 1):
        cache[sym] = fetch_deep(sym)
        if verbose and i % 10 == 0:
            print(f"  deep {i}/{len(todo)} ...")
            _save_cache(path, cache)
        time.sleep(config.REQUEST_SLEEP)
    _save_cache(path, cache)
    return {s: cache.get(s, {}) for s in symbols}
