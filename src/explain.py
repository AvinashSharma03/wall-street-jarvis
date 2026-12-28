"""Explain every score, parameter by parameter, for the website.

`scoring.score_company` already keeps the points each parameter earned
(row["parts"]). This module turns that into one compact payload the dashboard
can render: for each company, the points per parameter, the blend arithmetic,
the gates it passed or failed, and the reason a name is ranked where it is.

The rules text mirrors the bands in src/scoring.py, src/owner.py and
src/forensics.py. If a band changes there, change the matching line here.

Written by the weekly run to reports/<date>/explain.json.
"""
import json
import os

import config

# label, unit, max points, the rule as applied, what the number means
PARAM_META = {
    # ---- quality ----
    "roe": ("Return on equity", "%", 25,
            "25 pts at 20%+, 20 at 15%+, 13 at 12%+, 6 at 6%+, else 0",
            "Profit earned on shareholders' money. Buffett wants a high return on equity with little debt."),
    "opm": ("Operating margin", "%", 15,
            "15 pts at 20%+, 11 at 15%+, 6 at 10%+, 2 above 0",
            "How much of each sale is left before interest and tax. A wide, steady margin is pricing power."),
    "de": ("Debt / equity", "x", 25,
           "25 pts at 0.10x or less, 20 at 0.30x, 14 at 0.50x, 6 at 1.00x, else 0; 12 if unknown",
           "Borrowed money against owners' money. Low debt means the business survives a bad year."),
    "current_ratio": ("Current ratio", "x", 10,
                      "10 pts at 2.0+, 7 at 1.5+, 4 at 1.0+, 1 at 0.7+",
                      "Short-term assets against short-term bills. Under 1 means it cannot pay its near-term dues from its own cash."),
    "fcf": ("Free cash flow", "money", 10,
            "10 pts when free cash flow is positive",
            "Cash left after running and maintaining the business. Accounting profit without cash is not profit."),
    "roa": ("Return on assets", "%", 15,
            "15 pts at 15%+, 10 at 10%+, 5 at 5%+, 1 above 0; 5 if unknown",
            "Profit per rupee of assets, whatever funded them. It catches companies that only look good because of debt."),
    # ---- growth ----
    "rev_g": ("Revenue growth", "%", 45,
              "45 pts at 20%+, 34 at 12%+, 22 at 8%+, 10 above 0",
              "Year-on-year sales growth. Weighted low: growth only helps if the new capital earns a return."),
    "earn_g": ("Earnings growth", "%", 55,
               "55 pts at 20%+, 42 at 15%+, 28 at 10%+, 14 above 0",
               "Year-on-year profit growth, the real test of whether growth reaches the owner."),
    # ---- valuation ----
    "pe": ("Price / earnings", "x", 45,
           "45 pts at 12x or less, 38 at 15x, 26 at 20x, 14 at 25x, 5 at 35x, else 0",
           "What you pay for one rupee of yearly profit. Cheaper is safer, but cheap alone is not enough."),
    "pb": ("Price / book", "x", 25,
           "25 pts at 2.0x or less, 16 at 3.5x, 8 at 5.0x, else 0",
           "What you pay for one rupee of net assets. Useful for banks and asset-heavy businesses."),
    "fcf_yield": ("Free-cash-flow yield", "%", 30,
                  "30 pts at 6%+, 22 at 4%+, 12 at 2%+, 3 above 0",
                  "Free cash flow as a share of market value: the cash return you buy today."),
    # ---- durability ----
    "roce_avg": ("Average ROCE", "%", 30,
                 "30 pts at 20%+, 22 at 15%+, 14 at 12%+, 6 at 8%+",
                 "Return on capital employed, averaged over the years we can see. The clearest sign of a good business."),
    "roe_min": ("Worst-year ROE", "%", 25,
                "25 pts at 15%+, 18 at 12%+, 10 at 8%+, 3 above 0",
                "The weakest year of the record. A high average with a bad floor means the business is not steady."),
    "opm_min": ("Worst-year margin", "%", 15,
                "15 pts at 15%+, 10 at 10%+, 5 at 5%+, 2 above 0",
                "The lowest operating margin in the record. Steady margins mean the moat held."),
    "fcf_years": ("Positive FCF years", "years", 15,
                  "15 pts when free cash flow was positive every year",
                  "How often the business paid for itself. Repeated cash calls are a warning."),
    "rev_cagr": ("Revenue CAGR", "%", 15,
                 "15 pts at 15%+, 10 at 10%+, 5 at 5%+, 1 above 0",
                 "Compounding rate of sales over the multi-year record."),
    # ---- owner tests ----
    "retained_return": ("One-dollar retained test", "%", 30,
                        "30 pts at 30%+, 24 at 20%+, 17 at 12%+, 9 at 6%+, 3 above 0",
                        "Profit added per ₹100 kept in the business. Buffett wants at least one rupee of value per rupee retained."),
    "incr_roce": ("Return on new capital", "%", 25,
                  "25 pts at 25%+, 19 at 18%+, 13 at 12%+, 6 at 6%+, 2 above 0",
                  "Return earned on the capital added, not the inherited base. Falling returns on new money mean a melting moat."),
    "capex_intensity": ("Capital intensity", "% of cash flow", 20,
                        "20 pts at 35% or less, 15 at 50%, 9 at 70%, 4 at 100%",
                        "Capex as a share of operating cash flow. Asset-light businesses grow without asking owners for more money."),
    "consistency_years": ("Consistent years", "years with ROE 15%+ and cash", 15,
                          "15 pts when five such years are on record",
                          "Years with a high return on equity and cash coming in. The record, not the story."),
    "dilution": ("Dilution", "% a year", 10,
                 "10 pts when the share count is flat or falling, dropping to 2 at +5% a year",
                 "Growth in the number of shares. New shares give away part of your claim."),
    "owner_yield": ("Owner-earnings yield", "%", 10,
                    "10 pts at 1.5x the 6.5% G-sec, 8 at 1.0x, 5 at 0.7x, 2 at 0.4x",
                    "Free-cash-flow yield measured against the risk-free bond: is this worth owning over a G-sec?"),
}

SECTIONS = [
    ("quality", "Quality", "Does the business earn high returns without leverage?"),
    ("growth", "Growth", "Are sales and profits rising, and does the growth reach the owner?"),
    ("valuation", "Valuation", "What do you pay for those returns?"),
    ("durability", "Durability", "Does the record hold across years, not one good year?"),
    ("owner", "Owner test", "Does management turn retained cash into value?"),
]


def _r(x):
    """Trim floats: the page only shows one or two decimals, and every saved
    digit is bytes in a file that ships inside the HTML."""
    if isinstance(x, bool) or x is None:
        return x
    if isinstance(x, (int, float)):
        return round(float(x), 2)
    return x


def _gate(label, ok, detail):
    return [label, bool(ok), detail]


def _gates(row):
    q = row.get("quality") or 0
    v = row.get("valuation") or 0
    c = row.get("composite") or 0
    own = row.get("owner")
    cred = row.get("credibility")
    dd = row.get("drawdown")
    mcap = row.get("mcap_cr")
    conf = row.get("confidence") or 0
    ph, pl = row.get("promoter_holding"), row.get("pledged")
    out = [
        _gate("Inside the size band", mcap is not None and config.MIN_MCAP_CR <= mcap <= config.MAX_MCAP_CR,
              f"₹{mcap:,.0f} Cr" if mcap else "market cap unknown"),
        _gate("Quality bar", q >= config.ALERT_MIN_QUALITY,
              f"{q:.1f} vs {config.ALERT_MIN_QUALITY:.0f} needed for an alert"),
        _gate("Valuation bar", v >= config.ALERT_MIN_VALUATION,
              f"{v:.1f} vs {config.ALERT_MIN_VALUATION:.0f}"),
        _gate("Composite bar", c >= config.ALERT_MIN_COMPOSITE,
              f"{c:.1f} vs {config.ALERT_MIN_COMPOSITE:.0f}"),
        _gate("Management credibility", cred is not None and cred >= config.ALERT_MIN_CREDIBILITY,
              "not computed (no deep data)" if cred is None else f"{cred:.0f} vs {config.ALERT_MIN_CREDIBILITY:.0f}"),
        _gate("Owner test", own is not None and own >= config.ALERT_MIN_OWNER,
              "not computed (no deep data)" if own is None else f"{own:.0f} vs {config.ALERT_MIN_OWNER:.0f}"),
        _gate("Data complete enough", conf >= 0.6, f"{conf*100:.0f}% of the key fields"),
    ]
    if ph is not None:
        out.append(_gate("Promoter holding", ph >= config.MIN_PROMOTER_HOLDING,
                         f"{ph:.1f}% vs {config.MIN_PROMOTER_HOLDING:.0f}% minimum"))
    if pl is not None:
        out.append(_gate("Shares pledged", pl <= config.PLEDGE_MAX,
                         f"{pl:.1f}% vs {config.PLEDGE_MAX:.0f}% maximum"))
    out.append(_gate("Trading rule (buy list)", q >= config.BACKTEST_MIN_QUALITY
                     and v >= config.BACKTEST_MIN_VALUATION
                     and c >= config.BACKTEST_MIN_COMPOSITE,
                     f"needs Q{config.BACKTEST_MIN_QUALITY:.0f} / V{config.BACKTEST_MIN_VALUATION:.0f} / "
                     f"C{config.BACKTEST_MIN_COMPOSITE:.0f} plus a rising 13-week price"))
    return out


def _blend(row):
    era = row.get("era") or config.BUFFETT_ERA
    w = config.ERA_PROFILES.get(era, config.ERA_PROFILES["modern"])
    used, num, den = [], 0.0, 0.0
    for key, weight in w.items():
        if weight:
            val = row.get(key)
            used.append([key, weight, val])
            if val is not None:
                num += weight * val
                den += weight
    base = round(num / den, 1) if den else 0.0
    cred = row.get("credibility")
    gov = row.get("governance")
    after_cred = round(0.8 * base + 0.2 * cred, 1) if cred is not None else base
    final = round((1 - config.GOV_WEIGHT) * after_cred + config.GOV_WEIGHT * gov, 1) \
        if gov is not None else after_cred
    return {"era": era, "weights": used, "base": base, "cred": cred,
            "after_cred": after_cred, "gov": gov, "gov_weight": config.GOV_WEIGHT,
            "final": final}


def payload(rows, as_of=None):
    """One entry per company: parts, gates, blend arithmetic."""
    out = {
        "as_of": as_of,
        "era": config.BUFFETT_ERA,
        "meta": PARAM_META,
        "sections": [{"k": k, "title": t, "why": y} for k, t, y in SECTIONS],
        "gates": {"quality": config.ALERT_MIN_QUALITY,
                  "valuation": config.ALERT_MIN_VALUATION,
                  "composite": config.ALERT_MIN_COMPOSITE,
                  "credibility": config.ALERT_MIN_CREDIBILITY,
                  "owner": config.ALERT_MIN_OWNER,
                  "rule_quality": config.BACKTEST_MIN_QUALITY,
                  "rule_valuation": config.BACKTEST_MIN_VALUATION,
                  "rule_composite": config.BACKTEST_MIN_COMPOSITE,
                  "mom_weeks": config.PORTFOLIO_MOM_WEEKS,
                  "stop_pct": config.PORTFOLIO_STOP_PCT},
        "rows": {},
    }
    for row in rows:
        sym = row.get("symbol")
        if not sym:
            continue
        parts = row.get("parts") or {}
        out["rows"][sym] = {
            "parts": {k: [[p["k"], _r(p["v"]), round(p["p"], 1), p["max"]]
                           for p in parts.get(k) or []]
                      for k, _, _ in SECTIONS},
            "scores": {k: row.get(k) for k, _, _ in SECTIONS},
            "blend": _blend(row),
            "gates": _gates(row),
        }
    return out


def write(rows, run_dir, as_of=None):
    data = payload(rows, as_of)
    path = os.path.join(run_dir, "explain.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), default=str)
    return path
