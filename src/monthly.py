"""One-month view of the screen: small/micro caps plus Nifty Midcap 150.

Same algorithm as the weekly run (Buffett score + the swept rule: quality >=
BACKTEST_MIN_QUALITY, valuation >= BACKTEST_MIN_VALUATION, composite >=
BACKTEST_MIN_COMPOSITE), but it ranks what passes by the last 4 weeks of price
change, so you see what is strong *now* rather than what was cheap last quarter.

Usage:  python -m src.monthly            # after a run has filled today's cache
"""
import csv
import json
import os
from datetime import date

import yfinance as yf

import config
from .data import _load_cache, _today_cache
from .scoring import score_company
from .universe import _read_nse_csv, exchange_tickers, load_universe, to_yahoo

MIDCAP_FILE = os.path.join(config.DATA_DIR, "nifty_midcap150.csv")
OUT = os.path.join(config.STATE_DIR, "monthly.json")
TOP_N = 12          # per bucket


def _passes_rule(row):
    if row.get("composite") is None:
        return False
    mcap = row.get("mcap_cr")
    if not mcap or not (config.MIN_MCAP_CR <= mcap <= config.MAX_MCAP_CR):
        return False
    return (row["quality"] >= config.BACKTEST_MIN_QUALITY
            and row["valuation"] >= config.BACKTEST_MIN_VALUATION
            and row["composite"] >= config.BACKTEST_MIN_COMPOSITE)


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _rows_from_report():
    """Today's full report has the final score (credibility + governance blended
    in). Prefer it over a quick re-score, which would miss those two layers."""
    folder = os.path.join(config.REPORTS_DIR, date.today().isoformat())
    path = os.path.join(folder, "report.csv")
    if not os.path.exists(path):
        return None
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            out.append({
                "symbol": row.get("Symbol"),
                "bucket_name": row.get("Name") or row.get("Symbol"),
                "industry": row.get("Industry"),
                "composite": _num(row.get("Score")),
                "quality": _num(row.get("Quality")),
                "valuation": _num(row.get("Valuation")),
                "owner": _num(row.get("Owner score")),
                "mcap_cr": _num(row.get("Mcap Cr")),
                "pe": _num(row.get("PE")),
                "roe": _num(row.get("ROE %")),
                "de": _num(row.get("D/E")),
            })
    return out or None


def _return_from_frame(df, key, single, min_bars=6):
    try:
        close = (df["Close"] if single else df[key]["Close"]).dropna()
    except Exception:  # noqa: BLE001
        return None
    if len(close) < min_bars:
        return None
    base = close.iloc[-22] if len(close) >= 22 else close.iloc[0]
    if base and base > 0:
        return round(100.0 * (close.iloc[-1] / base - 1.0), 1)
    return None


def _month_returns(symbols):
    """4-week (21 trading day) price change per symbol, in percent.

    NSE (.NS) first; symbols with no NSE history fall back to BSE (.BO).
    """
    if not symbols:
        return {}
    tickers = [to_yahoo(s) for s in symbols]
    df = yf.download(tickers, period="3mo", interval="1d", group_by="ticker",
                     threads=True, progress=False, auto_adjust=True)
    out = {}
    single = len(tickers) == 1
    for sym, t in zip(symbols, tickers):
        # Need the full 4-week window from NSE; otherwise try BSE below.
        v = _return_from_frame(df, t, single, min_bars=22)
        if v is not None:
            out[sym] = v
    missing = [s for s in symbols if s not in out]
    if not missing:
        return out
    bticks = [exchange_tickers(s)[1] for s in missing]
    try:
        df2 = yf.download(bticks, period="3mo", interval="1d", group_by="ticker",
                          threads=True, progress=False, auto_adjust=True)
    except Exception:  # noqa: BLE001
        return out
    single2 = len(bticks) == 1
    for sym, t in zip(missing, bticks):
        v = _return_from_frame(df2, t, single2)
        if v is not None:
            out[sym] = v
    return out


def run():
    buckets = {}
    for path, key in ((os.path.join(config.DATA_DIR, "nifty_midcap150.csv"), "midcap"),
                      (os.path.join(config.DATA_DIR, "nifty_smallcap250.csv"), "smallcap"),
                      (os.path.join(config.DATA_DIR, "nifty_microcap250.csv"), "microcap")):
        for row in _read_nse_csv(path):
            buckets[row["symbol"]] = key

    universe = {u["symbol"]: u for u in load_universe()}
    candidates = _rows_from_report()
    if candidates is None:
        # No run today yet: score from today's snapshot cache (quicker, but the
        # composite then has no credibility/governance blend).
        snaps = _load_cache(_today_cache("snapshots"))
        if not snaps:
            raise SystemExit("No report or snapshot cache for today. "
                             "Run `python -m src.main --dry-run` first.")
        candidates = []
        for sym, info in snaps.items():
            if not info or sym not in universe:
                continue
            info = dict(info)
            info["symbol"] = sym
            r = score_company(info)
            r["bucket_name"] = universe[sym].get("name") or sym
            candidates.append(r)

    rows = []
    for r in candidates:
        sym = r.get("symbol")
        if not sym or sym not in universe or not _passes_rule(r):
            continue
        r["bucket"] = buckets.get(sym, "smallcap")
        rows.append(r)

    print(f"{date.today().isoformat()}: {len(rows)} names pass the rule "
          f"(Q>={config.BACKTEST_MIN_QUALITY:.0f} V>={config.BACKTEST_MIN_VALUATION:.0f} "
          f"C>={config.BACKTEST_MIN_COMPOSITE:.0f})")
    rets = _month_returns([r["symbol"] for r in rows])
    for r in rows:
        r["ret_1m"] = rets.get(r["symbol"])

    payload = {"as_of": date.today().isoformat(), "gates": {
        "min_quality": config.BACKTEST_MIN_QUALITY,
        "min_valuation": config.BACKTEST_MIN_VALUATION,
        "min_composite": config.BACKTEST_MIN_COMPOSITE,
        "min_mcap_cr": config.MIN_MCAP_CR, "max_mcap_cr": config.MAX_MCAP_CR},
        "buckets": {}}

    for bucket in ("smallcap", "midcap"):
        group = [r for r in rows if r["bucket"] == bucket and r.get("ret_1m") is not None]
        group = sorted(group, key=lambda r: r["ret_1m"], reverse=True)
        up = [r for r in group if r["ret_1m"] > 0]
        pick = (up or group)[:TOP_N]
        label = "MIDCAP (Nifty Midcap 150)" if bucket == "midcap" else "SMALLCAP / MICROCAP"
        print(f"\n--- {label}: top {len(pick)} by last-1-month move "
              f"({len(up)} of {len(group)} up) ---")
        print(f"{'#':>2} {'SYMBOL':<13}{'SCORE':>7}{'Q':>6}{'V':>6}{'1M%':>8}"
              f"{'MCAP CR':>10}{'PE':>8}  NAME")
        for i, r in enumerate(pick, 1):
            print(f"{i:>2} {r['symbol']:<13}{r['composite']:>7.1f}{r['quality']:>6.0f}"
                  f"{r['valuation']:>6.0f}{r['ret_1m']:>8.1f}{(r.get('mcap_cr') or 0):>10.0f}"
                  f"{(r.get('pe') or 0):>8.1f}  {r['bucket_name'][:40]}")
        payload["buckets"][bucket] = [
            {k: r.get(k) for k in ("symbol", "bucket_name", "industry", "composite",
                                   "quality", "valuation", "owner", "ret_1m",
                                   "mcap_cr", "pe", "roe", "de")}
            for r in pick
        ]

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"\nSaved {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
