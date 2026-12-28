"""Owner-operating layer — the tests Buffett actually runs on retained capital.

His letters shift emphasis over five decades (see Doc §10), but from the 1984
letter onward four operating rules never move:

  1. The one-dollar test  - every rupee kept in the business must earn its keep.
  2. Incremental returns  - growth must earn a return on the *new* capital, not
                            just report a high return on the old, inherited base.
  3. Owner earnings       - cash left after keeping the machine running, judged
                            against the alternative (the risk-free rate).
  4. Per-share thinking   - dilution gives value away; buybacks below intrinsic
                            value create it. Judge the company per share.

`owner_check(deep, metrics)` -> (score 0-100 or None, flags, detail dict)

The one-dollar test uses *earnings* growth as the proxy for value created, since
market value at a past date is not reliably available from the data source. It
is the conservative version of Buffett's market-value test and stated as such.
"""
import config


def _band(value, bands, default=0.0):
    if value is None:
        return default
    for threshold, points in bands:
        if value >= threshold:
            return points
    return 0.0


def _cagr(series):
    if not series or len(series) < 2:
        return None
    ys = sorted(series)
    a, b = series[ys[0]], series[ys[-1]]
    n = len(ys) - 1
    if a is None or b is None or a <= 0:
        return None
    return ((b / a) ** (1.0 / n) - 1.0) * 100.0


def retained_return(ni, div, max_years=5):
    """Buffett's one-dollar test, earnings version.

    Return (%) earned on every 100 rupees retained over the window:
        (net income now - net income then) / sum(net income - dividends paid)
    None when the window is too short, profits are negative, or the company paid
    out more than it earned (no retained capital to judge).
    """
    if not ni:
        return None, None
    ys = sorted(ni)[-max_years:]
    if len(ys) < 3:
        return None, None
    if ni[ys[0]] is None or ni[ys[-1]] is None or ni[ys[0]] <= 0:
        return None, None
    retained = 0.0
    for y in ys[1:]:
        retained += (ni.get(y) or 0.0) - abs((div or {}).get(y) or 0.0)
    if retained <= 0:
        return None, retained
    return 100.0 * (ni[ys[-1]] - ni[ys[0]]) / retained, retained


def incremental_return(ebit, capital, max_years=6):
    """Return on capital *added* between the first and last year of the window."""
    if not ebit or not capital:
        return None
    ys = sorted(set(ebit) & set(capital))[-max_years:]
    if len(ys) < 3:
        return None
    d_e = (ebit.get(ys[-1]) or 0.0) - (ebit.get(ys[0]) or 0.0)
    d_c = (capital.get(ys[-1]) or 0.0) - (capital.get(ys[0]) or 0.0)
    if d_c <= 0:
        return None
    return 100.0 * d_e / d_c


def capex_intensity(cfo, capex):
    """Capex as % of operating cash flow, averaged over years with positive CFO."""
    if not cfo or not capex:
        return None
    ratios = []
    for y in sorted(set(cfo) & set(capex)):
        c, k = cfo.get(y), capex.get(y)
        if c and c > 0 and k is not None:
            ratios.append(100.0 * abs(k) / c)
    if not ratios:
        return None
    return sum(ratios) / len(ratios)


def consistency(roe_hist, cfo):
    """Years in the window with ROE >= 15% AND positive operating cash flow."""
    if not roe_hist:
        return None
    years = sorted(cfo) if cfo else []
    ok = 0
    for i, r in enumerate(roe_hist):
        cash_ok = True
        if years and i < len(years):
            cash_ok = (cfo.get(years[len(years) - 1 - i]) or 0) > 0
        if r is not None and r >= 15.0 and cash_ok:
            ok += 1
    return ok


def owner_check(deep, metrics=None):
    if not deep:
        return None, [], {}
    s = deep.get("series") or {}
    ni = s.get("net_income") or {}
    div = s.get("dividends") or {}
    ebit = s.get("ebit") or {}
    equity = s.get("equity") or {}
    debt = s.get("debt") or {}
    shares = s.get("shares") or {}
    cfo = s.get("cfo") or {}
    capex = s.get("capex") or {}

    capital = {y: (equity.get(y) or 0.0) + (debt.get(y) or 0.0)
               for y in set(equity) & set(debt)}

    rr, retained_capital = retained_return(ni, div)
    inc = incremental_return(ebit, capital)
    ci = capex_intensity(cfo, capex)
    cons = consistency(deep.get("roe_hist"), cfo)
    dil = _cagr(shares)

    detail = {
        "retained_return": None if rr is None else round(rr, 1),
        "retained_capital": retained_capital,
        "incr_roce": None if inc is None else round(inc, 1),
        "capex_intensity": None if ci is None else round(ci, 1),
        "consistency_years": cons,
        "dilution": None if dil is None else round(dil, 2),
    }

    gained, possible = 0.0, 0.0
    flags = []
    parts = []   # per-test points, so the dashboard can explain the score

    # 1. One-dollar retained test (30 pts)
    if rr is not None:
        possible += 30
        pts = _band(rr, [(30, 30), (20, 24), (12, 17), (6, 9), (0, 3)])
        gained += pts
        parts.append({"k": "retained_return", "v": rr, "p": pts, "max": 30})
        if rr < 6:
            flags.append(f"rupee retained earns only {rr:.0f}% (one-dollar test fails)")
    elif retained_capital is not None and retained_capital <= 0:
        possible += 30
        gained += 18  # paid out more than it earned: no retained capital at risk
        parts.append({"k": "retained_return", "v": None, "p": 18, "max": 30})
        flags.append("pays out more than it earns (no retained capital to test)")

    # 2. Incremental return on new capital (25 pts)
    if inc is not None:
        possible += 25
        pts = _band(inc, [(25, 25), (18, 19), (12, 13), (6, 6), (0, 2)])
        gained += pts
        parts.append({"k": "incr_roce", "v": inc, "p": pts, "max": 25})
        if inc < 8:
            flags.append(f"new capital earns only {inc:.0f}%")

    # 3. Capital intensity: asset-light businesses compound without cash calls (20 pts)
    if ci is not None:
        possible += 20
        pts = _band(-ci, [(-35, 20), (-50, 15), (-70, 9), (-100, 4)])
        gained += pts
        parts.append({"k": "capex_intensity", "v": ci, "p": pts, "max": 20})
        if ci > 100:
            flags.append(f"capex {ci:.0f}% of operating cash flow (capital-hungry)")

    # 4. Consistency: high ROE backed by cash, year after year (15 pts)
    if cons is not None:
        possible += 15
        pts = 15.0 * min(cons, 5) / 5.0
        gained += pts
        parts.append({"k": "consistency_years", "v": cons, "p": pts, "max": 15})
        if cons == 0:
            flags.append("no year with ROE >15% and positive cash flow")

    # 5. Per-share discipline: dilution bad, steady buybacks good (10 pts)
    if dil is not None:
        possible += 10
        pts = _band(-dil, [(-0.5, 10), (-1.0, 8), (-2.5, 5), (-5.0, 2)])
        gained += pts
        parts.append({"k": "dilution", "v": dil, "p": pts, "max": 10})
        if dil > 3:
            flags.append(f"share count +{dil:.1f}%/yr (owners diluted)")

    # 6. Opportunity cost: owner-earnings yield vs the risk-free alternative (10 pts)
    fy = (metrics or {}).get("fcf_yield")
    if fy is not None and config.RISK_FREE_RATE:
        possible += 10
        ratio = fy / config.RISK_FREE_RATE
        pts = _band(ratio, [(1.5, 10), (1.0, 8), (0.7, 5), (0.4, 2)])
        gained += pts
        parts.append({"k": "owner_yield", "v": fy, "p": pts, "max": 10})
        detail["owner_yield"] = round(fy, 2)
        if ratio < 0.5:
            flags.append(f"owner-earnings yield {fy:.1f}% far below the "
                         f"{config.RISK_FREE_RATE:.1f}% risk-free alternative")

    detail["parts"] = parts
    detail["possible"] = possible
    if possible <= 0:
        return None, [], detail
    score = max(0.0, min(100.0, 100.0 * gained / possible))
    return round(score, 1), flags, detail
