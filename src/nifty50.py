"""Nifty 50 large-cap screen: the same checklist, kept separate from the small-cap run.

Reads `data/nifty50.csv` (NSE index list), scores all 50 names with the project's
own engine (modern lens), and writes `state/nifty50.json`. The dashboard shows
this as its own section with a per-parameter breakdown for every name and a
watchlist of the top names.

It is deliberately NOT mixed into the small-cap universe: it does not touch
alerts, the paper Rs 10,000 ledger, rank moves or the star consistency test.

Run once with `python -m src.nifty50`; `src.main` also refreshes it each week
when `config.NIFTY50_ENABLED` is true.
"""
import json
import os
from datetime import date

import config
from . import explain as explain_mod
from .data import fetch_deep_batch, fetch_snapshot
from .scoring import score_company
from .universe import _read_nse_csv

NIFTY50_CSV = os.path.join(config.DATA_DIR, "nifty50.csv")
STATE_PATH = os.path.join(config.STATE_DIR, "nifty50.json")
WATCHLIST_N = 13

# Banks, NBFCs and insurers: ROCE, debt/equity and free cash flow do not mean
# the same thing for them, so the page says so next to their score.
FINANCIALS = {
    "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "BAJFINANCE",
    "BAJAJFINSV", "SHRIRAMFIN", "HDFCLIFE", "SBILIFE", "JIOFIN",
}

# Fields the dashboard table and company drawer read. `parts` and the raw deep
# statements stay out of the page payload - explain.json carries the parts.
ROW_KEYS = (
    "symbol", "name", "industry", "sector", "composite", "tier",
    "quality", "valuation", "growth", "durability", "owner",
    "credibility", "governance", "pe", "fpe", "pb", "roe", "roa", "opm",
    "pm", "gm", "roce_avg", "de", "mcap_cr", "price", "high52", "drawdown",
    "fcf", "fcf_yield", "rev_g", "earn_g", "div_yield", "promoter_holding",
    "pledged", "retained_return", "incr_roce", "capex_intensity",
    "consistency_years", "dilution", "lens_graham", "lens_franchise",
    "confidence", "missing_fields", "red_flags", "owner_flags", "era",
)


def load_universe():
    """NSE Nifty 50 list: Company Name, Industry, Symbol, Series, ISIN Code."""
    return _read_nse_csv(NIFTY50_CSV)


def _tier(score):
    if score is None:
        return "C"
    if score >= config.CONVICTION_A:
        return "A"
    if score >= config.CONVICTION_B:
        return "B"
    if score >= config.CONVICTION_D:
        return "C"
    return "D"


def _fix_div_yield(info, row):
    """Yahoo's dividendYield is already in percent for these names; the generic
    extractor multiplies values under 1 by 100. Use payout / price instead."""
    rate = info.get("dividendRate")
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    try:
        if rate is not None and price:
            row["div_yield"] = round(100.0 * float(rate) / float(price), 2)
    except (TypeError, ValueError):
        pass
    return row


def _r(x):
    if isinstance(x, bool) or x is None:
        return x
    if isinstance(x, float):
        return round(x, 2)
    return x


def _why(row):
    """One line on why a name is on the watchlist, from its own scores."""
    bits = []
    q, v, o = row.get("quality"), row.get("valuation"), row.get("owner")
    if q is not None:
        bits.append("high-quality business" if q >= 75 else
                    "decent business" if q >= 55 else "average-quality business")
    if v is not None:
        bits.append("cheap on the numbers" if v >= 55 else
                    "priced fairly" if v >= 40 else "not cheap")
    if o is not None:
        bits.append("management compounds retained cash well" if o >= 60 else
                    "management mostly earns its keep" if o >= 45 else
                    "management earns little on the cash it keeps")
    if row.get("credibility") is not None and row["credibility"] >= 60:
        bits.append("delivered on its estimates")
    return ", ".join(bits)


def _watch(row):
    """Things to check before acting on a watchlist name."""
    out = []
    if row.get("financial"):
        out.append("Financial company: ROCE, debt/equity and free cash flow do not "
                   "apply the same way. Read ROE and P/B.")
    pe = row.get("pe")
    if pe is not None and pe > 35:
        out.append(f"P/E {pe:.0f}: the price already assumes high growth.")
    dd = row.get("drawdown")
    if dd is not None and dd >= 20:
        out.append(f"{dd:.0f}% below its 52-week high.")
    if not out:
        o = row.get("owner")
        if o is not None and o < 45:
            out.append(f"Owner score {o:.0f} (bar 45): retained cash earns little.")
        elif row.get("valuation") is not None and row["valuation"] < 40:
            out.append("Valuation score below 40: the price is not cheap today.")
    return out


def payload(rows, as_of=None):
    watch = []
    ranked = sorted(rows, key=lambda r: -(r.get("composite") or 0))
    for r in ranked[:WATCHLIST_N]:
        item = dict(r)
        item["why"] = _why(r)
        item["watch"] = _watch(r)
        watch.append(item)
    return {
        "as_of": as_of or date.today().isoformat(),
        "era": config.BUFFETT_ERA,
        "count": len(rows),
        "financials": sorted(FINANCIALS),
        "watchlist": watch,
        "rows": ranked,
        "explain": explain_mod.payload(rows, as_of),
    }


def build(refresh=False, verbose=True):
    """Score all Nifty 50 names from the (cached or fresh) Yahoo data and save."""
    universe = load_universe()
    symbols = [u["symbol"] for u in universe]
    snaps = fetch_snapshot(symbols, refresh=refresh, verbose=verbose)
    deep_map = fetch_deep_batch(symbols, verbose=verbose)

    rows = []
    raw_rows = []
    for u in universe:
        sym = u["symbol"]
        info = dict(snaps.get(sym) or {})
        if not info:
            continue
        info["symbol"] = sym
        deep = deep_map.get(sym) or None
        raw = score_company(info, deep=deep)
        raw_rows.append(raw)
        row = {k: _r(raw.get(k)) for k in ROW_KEYS}
        row["roce_avg"] = _r((raw.get("deep") or {}).get("roce_avg"))
        row["tier"] = _tier(row.get("composite"))
        row["name"] = row.get("name") or u.get("name") or sym
        row["industry"] = row.get("industry") or u.get("industry") or ""
        row["financial"] = sym in FINANCIALS
        _fix_div_yield(info, row)
        rows.append(row)

    # explain.payload wants the raw scoring rows (with parts and deep).
    explain_payload = explain_mod.payload(raw_rows, date.today().isoformat())

    data = payload(rows, date.today().isoformat())
    data["explain"] = explain_payload
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), default=str)
    os.replace(tmp, STATE_PATH)
    return data


def refresh(refresh_data=False, verbose=True):
    """Rebuild the saved Nifty 50 screen; falls back to the last file on error."""
    return build(refresh=refresh_data, verbose=verbose)


def load():
    """Saved screen, or an empty payload if it has not been built yet."""
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def main():
    data = build()
    print(f"Nifty 50 screen: {data['count']} companies scored, "
          f"{len(data['watchlist'])} on the watchlist -> {STATE_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
