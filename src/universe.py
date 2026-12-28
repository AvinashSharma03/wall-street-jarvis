"""Build the investable universe from NSE index CSVs (+ optional extras)."""
import csv
import os

from config import UNIVERSE_FILES, EXTRA_UNIVERSE_FILE


def _read_nse_csv(path):
    """NSE index CSV columns: Company Name, Industry, Symbol, Series, ISIN Code."""
    out = []
    if not os.path.exists(path):
        return out
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            sym = (row.get("Symbol") or "").strip()
            if not sym:
                continue
            out.append({
                "symbol": sym,
                "name": (row.get("Company Name") or "").strip(),
                "industry": (row.get("Industry") or "").strip(),
                "isin": (row.get("ISIN Code") or "").strip(),
            })
    return out


def _read_extra(path):
    """User extras: SYMBOL or SYMBOL,Company Name,Industry (one per line)."""
    out = []
    if not os.path.exists(path):
        return out
    with open(path, newline="", encoding="utf-8-sig") as f:
        for raw in f:
            s = raw.strip()
            if not s or s.startswith("#"):
                continue
            parts = [p.strip() for p in s.split(",")]
            sym = parts[0]
            if sym:
                out.append({
                    "symbol": sym,
                    "name": parts[1] if len(parts) > 1 else "",
                    "industry": parts[2] if len(parts) > 2 else "",
                    "isin": "",
                })
    return out


def load_universe():
    """Return a de-duplicated list of dicts with an NSE-listed symbol."""
    seen = set()
    universe = []
    for path in UNIVERSE_FILES:
        for row in _read_nse_csv(path):
            if row["symbol"] in seen:
                continue
            seen.add(row["symbol"])
            universe.append(row)
    for row in _read_extra(EXTRA_UNIVERSE_FILE):
        if row["symbol"] in seen:
            continue
        seen.add(row["symbol"])
        universe.append(row)
    return universe


def to_yahoo(symbol):
    """NSE symbol -> Yahoo ticker."""
    s = symbol.strip().upper()
    if s.endswith(".NS") or s.endswith(".BO"):
        return s
    return s + ".NS"


def exchange_tickers(symbol):
    """Yahoo tickers for both exchanges, NSE first and then BSE."""
    s = symbol.strip().upper()
    if s.endswith(".BO"):
        return [s[:-3] + ".NS", s]
    if s.endswith(".NS"):
        return [s, s[:-3] + ".BO"]
    return [s + ".NS", s + ".BO"]


def merge_bars(primary, secondary):
    """Merge daily bars from two exchanges, oldest first.

    A bar is [iso_date, close, high, low, volume]. On a shared date the
    primary exchange bar wins. Dates found only on the other exchange are
    added to fill gaps or older history.
    """
    by_date = {}
    for b in secondary or []:
        if b:
            by_date[b[0]] = b
    for b in primary or []:
        if b:
            by_date[b[0]] = b
    return [by_date[d] for d in sorted(by_date)]
