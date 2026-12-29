"""Research helpers for the website: intrinsic value range, valuation reasons,
good-business label, data reliability, sector scorecard and backtest metrics.

All of it is plain arithmetic on data the weekly run already saved in
reports/<date>/ (report.csv, explain.json, tech.json). Nothing here changes a
score, an alert or the v3/v4 rules. It only explains them.

Built by src.site and shipped inside the page payload.
"""
import statistics

import config

# Fair P/E used for the simple intrinsic value range: 7 + expected earnings
# growth (in %), kept between 10x and 30x. The bands are the base multiple
# -25% (conservative) and +25% (optimistic).
FAIR_PE_BASE = 7.0
FAIR_PE_MIN = 10.0
FAIR_PE_MAX = 30.0
BAND = 0.25
GROWTH_CAP = 25.0
MOS_GOOD = 25.0

METHOD = {
    "fair_pe": "7 + expected earnings growth (%), kept between 10x and 30x",
    "bands": "conservative = base value -25%, optimistic = base value +25%",
    "eps": "EPS = price / P/E from the latest run. It is a trailing figure from the data source.",
    "caveat": "A simple model, not a full valuation. It uses one growth number and one multiple.",
    "label_quality": 65.0,
    "label_cheap": 55.0,
    "label_exp": 40.0,
    "mos_good": MOS_GOOD,
    "cost_side": getattr(config, "BACKTEST_COST_SIDE", 0.25),
}


def _r(v, nd=2):
    if v is None:
        return None
    try:
        return round(float(v), nd)
    except (TypeError, ValueError):
        return None


def _median(vals):
    vals = [float(v) for v in vals if v is not None]
    return statistics.median(vals) if vals else None


# ---------------------------------------------------------------------------
# Intrinsic value range
# ---------------------------------------------------------------------------
def intrinsic(row):
    price, pe, pb = row.get("price"), row.get("pe"), row.get("pb")
    g = row.get("earn_g")
    if g is None:
        g = row.get("rev_g")
    if not price or not pe or pe <= 0 or price <= 0:
        return {"ok": False, "why": "No P/E (loss-making) or no price, so earnings value cannot be estimated."}
    if g is None:
        return {"ok": False, "why": "No growth figure in the data, so no fair multiple can be set."}
    eps = price / pe
    g_used = max(0.0, min(GROWTH_CAP, float(g)))
    fair_pe = max(FAIR_PE_MIN, min(FAIR_PE_MAX, FAIR_PE_BASE + g_used))
    base = eps * fair_pe
    lo, hi = base * (1 - BAND), base * (1 + BAND)
    mos = 100.0 * (base - price) / base if base else None
    if mos is None:
        status, key = "No value estimate", "none"
    elif price <= lo:
        status, key = "Below conservative value", "cheap"
    elif price <= base:
        status, key = "Below base value", "good"
    elif price <= hi:
        status, key = "Fairly valued", "fair"
    elif price <= hi * 1.25:
        status, key = "Above base value", "stretched"
    else:
        status, key = "Well above optimistic value", "high"
    return {
        "ok": True, "eps": _r(eps), "bvps": _r(price / pb) if pb and pb > 0 else None,
        "g": _r(g_used, 1), "fair_pe": _r(fair_pe, 1),
        "cons": _r(lo), "base": _r(base), "opt": _r(hi),
        "price": _r(price), "mos": _r(mos, 1), "status": status, "status_k": key,
    }


# ---------------------------------------------------------------------------
# Good business vs good investment
# ---------------------------------------------------------------------------
LABELS = {
    "opportunity": ("Potential opportunity", "Good business at a cheap price."),
    "fair": ("Good business, fair price", "Good business at a fair price. Watchlist."),
    "watchlist": ("Watchlist - quality, pricey", "Good business, but the price is high."),
    "investigate": ("Needs investigation", "Quality business, but the record is getting weaker."),
    "trap": ("Potential value trap", "Cheap for a reason: the business is weak."),
    "decent": ("Decent business, cheap price", "Decent business at a cheap price. Look closer."),
    "weak": ("Weak business", "Weak business and a weak record."),
    "average": ("Average business", "Ordinary business. Not a standout on this screen."),
    "unknown": ("Not enough data", "Quality or valuation data is missing."),
}


def label(row):
    q, v = row.get("quality"), row.get("valuation")
    if q is None or v is None:
        return None
    eg, dg, rg = row.get("earn_g"), row.get("durability"), row.get("rev_g")
    weaker = ((eg is not None and eg < 0) or (rg is not None and rg < 0)
              or (dg is not None and dg < 40))
    q_good = config_research("label_quality", 65.0)
    v_cheap = config_research("label_cheap", 55.0)
    v_high = config_research("label_exp", 40.0)
    if q >= q_good:
        if weaker:
            key = "investigate"
        elif v >= v_cheap:
            key = "opportunity"
        elif v >= v_high:
            key = "fair"
        else:
            key = "watchlist"
    elif q < 50:
        if v >= v_cheap:
            key = "trap"
        elif weaker:
            key = "weak"
        else:
            key = "average"
    else:
        if v >= v_cheap:
            key = "decent"
        else:
            key = "average"
    name, why = LABELS[key]
    return {"k": key, "t": name, "why": why}


def config_research(key, default):
    return float(METHOD.get(key, default))


# ---------------------------------------------------------------------------
# Valuation reasons: why is it cheap or expensive?
# ---------------------------------------------------------------------------
def reasons(row, tech, peer_pe):
    out = []
    pe = row.get("pe")
    rf = config.RISK_FREE_RATE
    if pe is not None and pe > 0:
        if peer_pe:
            diff = 100.0 * (pe - peer_pe) / peer_pe
            word = "cheaper" if diff < 0 else "more expensive"
            out.append(["P/E vs industry", "%.1fx vs %.1fx" % (pe, peer_pe),
                        "%.0f%% %s than the median of its industry in this run." % (abs(diff), word)])
        else:
            out.append(["P/E vs industry", "%.1fx" % pe,
                        "Too few industry peers in this run for a median."])
        pct = (tech or {}).get("pe_pct")
        if pct is not None:
            out.append(["P/E vs own history", "%d of 100" % int(pct),
                        "0 = cheapest P/E in its monthly record, 100 = dearest."])

        ey = 100.0 / pe
        out.append(["Earnings yield vs G-sec", "%.1f%% vs %.1f%%" % (ey, rf),
                    "%.2fx the %.1f%% government bond yield." % (ey / rf, rf) if rf else ""])
    else:
        out.append(["P/E", "not available", "Loss-making or no P/E in the data."])
    fy = row.get("fcf_yield")
    if fy is not None:
        out.append(["Free-cash-flow yield", "%.1f%%" % fy,
                    "%.2fx the %.1f%% G-sec." % (fy / rf, rf) if rf else ""])
    else:
        out.append(["Free-cash-flow yield", "not available", "No usable free cash flow figure."])
    return out


# ---------------------------------------------------------------------------
# Data reliability
# ---------------------------------------------------------------------------
def reliability(row, tech, as_of, price_as_of):
    conf = row.get("confidence")
    conf = float(conf) if conf is not None else 0.0
    deep = row.get("roce_avg") is not None and row.get("durability") is not None
    cred = row.get("credibility") is not None
    gov = row.get("promoter_holding") is not None or row.get("pledged") is not None
    missing = list(row.get("missing_fields") or [])
    score = 100.0 * conf * 0.70 + (15 if deep else 0) + (10 if cred else 0) + (5 if gov else 0)
    if conf >= 0.9 and deep and cred:
        level = "High"
    elif conf >= 0.75 or (conf >= 0.6 and deep):
        level = "Medium"
    else:
        level = "Low"
    return {
        "level": level,
        "score": round(score),
        "missing": missing,
        "n_missing": len(missing),
        "key_fields_found": round(conf * 100),
        "deep": bool(deep),
        "has_credibility": bool(cred),
        "has_governance": bool(gov),
        "run_date": as_of,
        "price_date": (tech or {}).get("as_of") or price_as_of or as_of,
        "sources": [
            ["Prices", "Yahoo Finance daily history (NSE, BSE fallback)"],
            ["Ratios and growth", "Yahoo Finance fundamentals snapshot, cached per day"],
            ["Multi-year record", "Yahoo Finance annual statements" if deep else "not available for this name"],
            ["Promoter holding and pledge", "screener.in public page" if gov else "not found"],
        ],
    }


# ---------------------------------------------------------------------------
# Backtest metrics with costs and a split-half check
# ---------------------------------------------------------------------------
def _series_metrics(points, rf, cost_side):
    """Weekly return series that removes the effect of new money paid in."""
    rets = []
    for i in range(1, len(points)):
        prev, cur = points[i - 1], points[i]
        contrib = (cur.get("invested") or 0) - (prev.get("invested") or 0)
        pv = prev.get("value")
        cv = cur.get("value")
        if not pv or cv is None:
            continue
        rets.append((cv - contrib) / pv - 1.0)
    if len(rets) < 4:
        return {"weeks": len(rets)}
    mean = sum(rets) / len(rets)
    sd = statistics.pstdev(rets)
    rfw = rf / 100.0 / 52.0
    sharpe = round((mean - rfw) / sd * (52 ** 0.5), 2) if sd > 0 else None
    ann_vol = round(100.0 * sd * (52 ** 0.5), 1)
    up = round(100.0 * sum(1 for r in rets if r > 0) / len(rets))
    # drawdown from the unit growth curve
    unit, top, worst = 1.0, 1.0, 0.0
    for r in rets:
        unit *= (1 + r)
        top = max(top, unit)
        worst = min(worst, unit / top - 1.0)
    return {"weeks": len(rets), "sharpe": sharpe, "vol": ann_vol, "up_weeks": up,
            "max_dd": round(100.0 * worst, 1), "mean_week": round(100.0 * mean, 2)}


def backtest_metrics(bt):
    if not isinstance(bt, dict) or not bt.get("curve") or not bt.get("windows"):
        return {}
    B = bt
    curve, bench = B.get("curve") or [], B.get("benchmark_curve") or []
    rf = config.RISK_FREE_RATE
    cost_side = getattr(config, "BACKTEST_COST_SIDE", 0.25)
    total_weeks = B.get("weeks") or max(1, len(curve))
    buys_total, sells_total = B.get("buys") or 0, B.get("sells") or 0
    book = B.get("book") or []
    open_n = len(book)
    open_profit = (round(100.0 * sum(1 for x in book if (x.get("pnl_pct") or 0) > 0) / open_n)
                   if open_n else None)
    out = {"cost_side": cost_side, "windows": {}, "split": [],
           "win_rate": B.get("hit_rate"), "open_in_profit": open_profit, "open_n": open_n,
           "sells": sells_total, "buys": buys_total}
    for key, w in (B.get("windows") or {}).items():
        if not isinstance(w, dict) or w.get("value") is None:
            continue
        s = w.get("start")
        cp = [p for p in curve if p and p.get("value") is not None and p.get("date", "") >= s]
        bp = [p for p in bench if p and p.get("value") is not None and p.get("date", "") >= s]
        m = _series_metrics(cp, rf, cost_side)
        bm = _series_metrics(bp, rf, cost_side)
        frac = min(1.0, (w.get("weeks") or 0) / float(total_weeks))
        buys_w = buys_total * frac
        sells_w = sells_total * frac
        # estimated cost drag as a share of the average account value
        avg_acct = ((w.get("invested") or 0) + (w.get("value") or 0)) / 2.0
        trades = buys_w + sells_w
        drag = 0.0
        if avg_acct > 0 and buys_w > 0:
            avg_ticket = (w.get("invested") or 0) / buys_w
            drag = cost_side / 100.0 * trades * avg_ticket / avg_acct * 100.0
        years = w.get("years") or 1.0
        xirr = w.get("xirr")
        net_xirr = round(xirr - drag / max(0.5, years), 1) if xirr is not None else None
        turnover = round(sells_w / max(1.0, w.get("weeks") or 1), 2)
        out["windows"][key] = {
            "xirr": xirr, "bench_xirr": w.get("bench_xirr"),
            "max_dd": m.get("max_dd"), "bench_max_dd": bm.get("max_dd"),
            "account_dd": w.get("max_dd"),
            "sharpe": m.get("sharpe"), "bench_sharpe": bm.get("sharpe"),
            "vol": m.get("vol"), "up_weeks": m.get("up_weeks"),
            "buys": round(buys_w), "sells": round(sells_w),
            "stops_a_week": turnover, "cost_drag": round(drag, 2), "net_xirr": net_xirr,
        }
    # split-half check: same rule in the first and second half of the replay
    if len(curve) >= 8:
        mid = len(curve) // 2
        for name, seg, bseg in (("First half", curve[:mid + 1], bench[:mid + 1]),
                                ("Second half", curve[mid:], bench[mid:])):
            if len(seg) < 3:
                continue
            span = seg[0]["date"] + " to " + seg[-1]["date"]
            inv = seg[-1].get("invested", 0) - seg[0].get("invested", 0)
            start_val = seg[0].get("value", 0)
            end_val = seg[-1].get("value", 0)
            gain = 100.0 * (end_val - start_val - inv) / max(1.0, start_val + inv / 2.0)
            b_inv = bseg[-1].get("invested", 0) - bseg[0].get("invested", 0)
            b_gain = 100.0 * (bseg[-1].get("value", 0) - bseg[0].get("value", 0) - b_inv) / \
                max(1.0, bseg[0].get("value", 0) + b_inv / 2.0)
            out["split"].append({"name": name, "span": span, "rule": round(gain, 1),
                                 "bench": round(b_gain, 1)})
    return out


# ---------------------------------------------------------------------------
# Sector scorecard
# ---------------------------------------------------------------------------
def sector_scorecard(rows, limit=14):
    groups = {}
    for row in rows:
        ind = (row.get("industry") or "").strip()
        if not ind or row.get("composite") is None:
            continue
        groups.setdefault(ind, []).append(row)
    cards = []
    for ind, rs in groups.items():
        if len(rs) < 3:
            continue
        best = max(rs, key=lambda r: r.get("composite") or 0)
        cheap = sum(1 for r in rs if (r.get("valuation") or 0) >= 55)
        cards.append({
            "industry": ind, "n": len(rs),
            "score": _r(_median([r.get("composite") for r in rs]), 1),
            "quality": _r(_median([r.get("quality") for r in rs]), 1),
            "valuation": _r(_median([r.get("valuation") for r in rs]), 1),
            "avg_mcap": _r(_median([r.get("mcap_cr") for r in rs]), 0),
            "cheap_share": round(100.0 * cheap / len(rs)),
            "best": [best.get("symbol"), _r(best.get("composite"), 1)],
        })
    cards.sort(key=lambda c: -(c.get("score") or 0))
    return cards[:limit]


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def build(rows, tech, history, as_of, price_as_of=None, backtest=None, nifty_rows=None):
    tech = tech or {}
    pe_by_ind = {}
    for row in rows:
        ind = (row.get("industry") or "").strip()
        pe = row.get("pe")
        if ind and pe and pe > 0:
            pe_by_ind.setdefault(ind, []).append(pe)
    peer_pe = {ind: _median(vals) for ind, vals in pe_by_ind.items() if len(vals) >= 2}
    out = {}
    for row in rows:
        sym = row.get("symbol")
        if not sym:
            continue
        ind = (row.get("industry") or "").strip()
        t = tech.get(sym) or {}
        ppe = peer_pe.get(ind)
        out[sym] = {
            "intrinsic": intrinsic(row),
            "label": label(row),
            "reasons": reasons(row, t, ppe),
            "peer_pe": _r(ppe),
            "peer_n": len(pe_by_ind.get(ind) or []) if ind else 0,
            "reliability": reliability(row, t, as_of, price_as_of),
        }
    return {
        "method": METHOD,
        "risk_free": config.RISK_FREE_RATE,
        "rows": out,
        "sector": sector_scorecard(rows),
        "backtest": backtest_metrics(backtest),
    }
