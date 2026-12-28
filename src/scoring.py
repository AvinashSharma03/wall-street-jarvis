"""Buffett-style scoring engine.

Turns a raw yfinance `.info` snapshot (+ optional multi-year deep metrics) into:
  - quality sub-score   (0-100)  : profitability, balance sheet, cash
  - growth sub-score    (0-100)  : revenue + earnings trend
  - valuation sub-score (0-100)  : P/E, P/B, free-cash-flow yield
  - durability sub-score (0-100) : multi-year ROCE, ROE floor, margin stability
  - composite           (0-100)  : quality-dominant blend, Buffett style
"""
import config
from .forensics import credibility as credibility_check
from .owner import owner_check


def _f(x):
    try:
        if x is None:
            return None
        v = float(x)
        if v != v:  # NaN
            return None
        return v
    except Exception:
        return None


def _band(value, bands, default=0.0):
    """bands = [(min_value_inclusive, points), ...] descending. Returns points."""
    if value is None:
        return default
    for threshold, points in bands:
        if value >= threshold:
            return points
    return 0.0


def extract_metrics(info):
    """Normalise the raw Yahoo info dict into Buffett-friendly metrics."""
    m = {}
    m["symbol"] = info.get("symbol")
    m["name"] = info.get("longName") or info.get("shortName") or ""
    m["sector"] = info.get("sector") or ""
    m["industry"] = info.get("industry") or ""

    mcap = _f(info.get("marketCap"))
    m["mcap_cr"] = mcap / config.CRORE if mcap else None

    price = _f(info.get("currentPrice")) or _f(info.get("regularMarketPrice"))
    m["price"] = price
    high = _f(info.get("fiftyTwoWeekHigh"))
    m["high52"] = high
    m["drawdown"] = (100.0 * (high - price) / high) if (high and price and high > 0) else None

    m["roe"] = _f(info.get("returnOnEquity"))
    m["roe"] = m["roe"] * 100 if m["roe"] is not None else None
    m["roa"] = _f(info.get("returnOnAssets"))
    m["roa"] = m["roa"] * 100 if m["roa"] is not None else None

    de = _f(info.get("debtToEquity"))
    # Yahoo reports debtToEquity in percent; normalise to ratio
    m["de"] = de / 100.0 if de is not None else None

    m["opm"] = _f(info.get("operatingMargins"))
    m["opm"] = m["opm"] * 100 if m["opm"] is not None else None
    m["pm"] = _f(info.get("profitMargins"))
    m["pm"] = m["pm"] * 100 if m["pm"] is not None else None
    m["gm"] = _f(info.get("grossMargins"))
    m["gm"] = m["gm"] * 100 if m["gm"] is not None else None

    m["current_ratio"] = _f(info.get("currentRatio"))

    m["rev_g"] = _f(info.get("revenueGrowth"))
    m["rev_g"] = m["rev_g"] * 100 if m["rev_g"] is not None else None
    m["earn_g"] = _f(info.get("earningsGrowth"))
    m["earn_g"] = m["earn_g"] * 100 if m["earn_g"] is not None else None
    eg = _f(info.get("earningsQuarterlyGrowth"))
    m["earn_q_g"] = eg * 100 if eg is not None else None

    m["pe"] = _f(info.get("trailingPE"))
    m["fpe"] = _f(info.get("forwardPE"))
    m["pb"] = _f(info.get("priceToBook"))

    fcf = _f(info.get("freeCashflow"))
    m["fcf"] = fcf
    m["fcf_yield"] = (100.0 * fcf / mcap) if (fcf is not None and mcap) else None

    m["div_yield"] = _f(info.get("dividendYield"))
    m["div_yield"] = m["div_yield"] * 100 if (m["div_yield"] is not None and m["div_yield"] < 1) else m["div_yield"]
    return m


# Every parameter keeps its own points (0..max) so the dashboard can show a
# reader exactly where each sub-score came from. The score functions below only
# add those points up, so the table and the score can never disagree.
def _part(key, value, bands, max_points, empty_points=0.0, scored=None):
    v = value if scored is None else scored
    pts = empty_points if v is None else _band(v, bands)
    return {"k": key, "v": value, "p": pts, "max": max_points}


def quality_parts(m):
    """Profitability + balance sheet + cash, parameter by parameter."""
    return [
        _part("roe", m["roe"], [(config.ROE_EXCELLENT, 25), (config.ROE_GOOD, 20),
                                 (config.ROE_OK, 13), (6, 6)], 25),
        _part("opm", m["opm"], [(config.OPM_EXCELLENT, 15), (config.OPM_GOOD, 11),
                                 (config.OPM_OK, 6), (0, 2)], 15),
        _part("de", m["de"], [(-config.DE_EXCELLENT, 25), (-config.DE_GOOD, 20),
                               (-config.DE_OK, 14), (-config.DE_MAX, 6)], 25,
              empty_points=12, scored=None if m["de"] is None else -m["de"]),
        _part("current_ratio", m["current_ratio"],
              [(2.0, 10), (1.5, 7), (1.0, 4), (0.7, 1)], 10),
        {"k": "fcf", "v": m["fcf"], "max": 10,
         "p": 10.0 if (m["fcf"] is not None and m["fcf"] > 0) else 0.0},
        _part("roa", m["roa"], [(15, 15), (10, 10), (5, 5), (0, 1)], 15,
              empty_points=5),
    ]


def quality_score(m):
    """Profitability + balance sheet + cash. 0-100."""
    return round(min(100.0, sum(p["p"] for p in quality_parts(m))), 1)


def growth_parts(m):
    """Revenue + earnings trend, parameter by parameter."""
    return [
        _part("rev_g", m["rev_g"], [(config.REV_GROWTH_STRONG, 45),
                                     (config.REV_GROWTH_GOOD, 34),
                                     (config.REV_GROWTH_OK, 22), (0, 10)], 45),
        _part("earn_g", m["earn_g"], [(config.EARN_GROWTH_STRONG, 55),
                                       (config.EARN_GROWTH_GOOD, 42),
                                       (config.EARN_GROWTH_OK, 28), (0, 14)], 55),
    ]


def growth_score(m):
    """Revenue + earnings trend. 0-100."""
    return round(min(100.0, sum(p["p"] for p in growth_parts(m))), 1)


def valuation_parts(m):
    """P/E, P/B, FCF yield. Lower multiples = more points."""
    pe, pb, fy = m["pe"], m["pb"], m["fcf_yield"]
    return [
        _part("pe", pe if (pe is not None and pe > 0) else None,
              [(-config.PE_CHEAP, 45), (-config.PE_FAIR, 38), (-config.PE_OK, 26),
               (-config.PE_ELEVATED, 14), (-config.PE_MAX, 5)], 45,
              scored=(None if not (pe is not None and pe > 0) else -pe)),
        _part("pb", pb if (pb is not None and pb > 0) else None,
              [(-config.PB_CHEAP, 25), (-config.PB_OK, 16), (-config.PB_HIGH, 8)], 25,
              scored=(None if not (pb is not None and pb > 0) else -pb)),
        _part("fcf_yield", fy, [(config.FCF_YIELD_STRONG, 30),
                                (config.FCF_YIELD_OK, 22),
                                (config.FCF_YIELD_MIN, 12), (0, 3)], 30),
    ]


def valuation_score(m):
    """P/E, P/B, FCF yield. 0-100. Lower multiples = higher score."""
    return round(min(100.0, sum(p["p"] for p in valuation_parts(m))), 1)


def durability_parts(deep):
    """Multi-year record, parameter by parameter (empty when there is no deep data)."""
    if not deep:
        return []
    out = []
    roce = deep.get("roce_avg")
    if roce is not None:
        out.append(_part("roce_avg", roce, [(config.ROCE_EXCELLENT, 30),
                                            (config.ROCE_GOOD, 22),
                                            (config.ROCE_OK, 14), (8, 6)], 30))
    roe_min = deep.get("roe_min")
    if roe_min is not None:
        out.append(_part("roe_min", roe_min, [(15, 25), (12, 18), (8, 10), (0, 3)], 25))
    opm_min = deep.get("opm_min")
    if opm_min is not None:
        out.append(_part("opm_min", opm_min, [(15, 15), (10, 10), (5, 5), (0, 2)], 15))
    fy, fyrs = deep.get("fcf_positive_years"), deep.get("fcf_years")
    if fy is not None and fyrs:
        out.append({"k": "fcf_years", "v": fy, "p": 15 * (fy / fyrs), "max": 15,
                    "of": fyrs})
    cagr = deep.get("rev_cagr")
    if cagr is not None:
        out.append(_part("rev_cagr", cagr, [(15, 15), (10, 10), (5, 5), (0, 1)], 15))
    return out


def durability_score(deep):
    """Multi-year quality: ROCE level, ROE floor, margin floor, FCF years, CAGR."""
    parts = durability_parts(deep)
    if not parts:
        return None
    return round(min(100.0, sum(p["p"] for p in parts)), 1)


KEY_FIELDS = ["mcap_cr", "roe", "de", "opm", "pe", "rev_g", "earn_g"]
KEY_FIELD_LABELS = {
    "mcap_cr": "Market cap", "roe": "ROE", "de": "Debt/equity",
    "opm": "Operating margin", "pe": "P/E", "rev_g": "Sales growth",
    "earn_g": "Profit growth",
}


def _blend(parts, weights):
    """Weighted average over the sub-scores that are actually present.

    Re-normalising means a missing deep-stage score never silently counts as
    zero - it just removes that lens from the blend.
    """
    num = den = 0.0
    for key, w in weights.items():
        v = parts.get(key)
        if v is not None and w:
            num += w * v
            den += w
    return num / den if den else 0.0


def score_company(info, deep=None, gov=None, era=None):
    m = extract_metrics(info)
    q = quality_score(m)
    g = growth_score(m)
    v = valuation_score(m)
    d = durability_score(deep)

    cred, flags = credibility_check(deep) if deep else (None, [])
    owner, owner_flags, owner_detail = (owner_check(deep, m)
                                       if (deep and config.ENABLE_OWNER) else (None, [], {}))
    gov_score = gov.get("governance") if gov else None

    parts = {"quality": q, "growth": g, "valuation": v,
             "durability": d, "owner": owner}
    era = (era or config.BUFFETT_ERA)
    weights = config.ERA_PROFILES.get(era, config.ERA_PROFILES["modern"])

    composite = _blend(parts, weights)
    if cred is not None:
        # Management honesty is a tail-risk factor: weight it meaningfully.
        composite = 0.80 * composite + 0.20 * cred
    if gov_score is not None:
        composite = (1 - config.GOV_WEIGHT) * composite + config.GOV_WEIGHT * gov_score

    # The same business under his early (Graham) and middle (franchise) lens.
    # Governance/credibility are excluded so the lenses isolate the business case.
    lens_graham = _blend(parts, config.ERA_PROFILES["graham"])
    lens_franchise = _blend(parts, config.ERA_PROFILES["franchise"])

    present = sum(1 for k in KEY_FIELDS if m.get(k) is not None)
    confidence = present / len(KEY_FIELDS)

    row = dict(m)
    row.update({
        "quality": q,
        "growth": g,
        "valuation": v,
        "durability": d,
        "owner": owner,
        "owner_flags": owner_flags,
        "retained_return": owner_detail.get("retained_return"),
        "incr_roce": owner_detail.get("incr_roce"),
        "capex_intensity": owner_detail.get("capex_intensity"),
        "consistency_years": owner_detail.get("consistency_years"),
        "dilution": owner_detail.get("dilution"),
        "credibility": cred,
        "red_flags": flags,
        "promoter_holding": (gov or {}).get("promoter_holding"),
        "pledged": (gov or {}).get("pledged"),
        "governance": gov_score,
        "lens_graham": round(lens_graham, 1),
        "lens_franchise": round(lens_franchise, 1),
        "era": era,
        "parts": {
            "quality": quality_parts(m),
            "growth": growth_parts(m),
            "valuation": valuation_parts(m),
            "durability": durability_parts(deep),
            "owner": owner_detail.get("parts") or [],
        },
        "composite": round(composite, 1),
        "confidence": round(confidence, 2),
        "missing_fields": [KEY_FIELD_LABELS.get(k, k) for k in KEY_FIELDS
                           if m.get(k) is None],
        "deep": deep or {},
    })
    return row


def passes_hard_filters(m):
    """Basic sanity gates before a name can be alerted."""
    if m.get("mcap_cr") is None:
        return False
    if m["mcap_cr"] < config.MIN_MCAP_CR or m["mcap_cr"] > config.MAX_MCAP_CR:
        return False
    if m.get("de") is not None and m["de"] > config.MAX_DE_HARD:
        return False
    return True
