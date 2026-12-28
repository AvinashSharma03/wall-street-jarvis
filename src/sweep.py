"""Parameter sweep: which version of the rule was actually most profitable?

The replay (src/portfolio.py) is fast once the point-in-time metrics are
precomputed, so this module sweeps the gate/entry/exit space and reports a
leaderboard instead of arguing about one hand-picked rule.

It deliberately refuses to hand you the single best number. A sweep over a
2.6-year window will always produce something spectacular; what it will not
produce is evidence. So every candidate is scored on *robustness* first:

    - at least MIN_NAMES different companies ever bought (else it is one bet);
    - at least MIN_BUYS buys (else it barely traded);
    - profitable in BOTH halves of the window, not just the total.

The leaderboard sorts by the weaker half. That is the closest this data can get
to "would it still work next year".

Run:  python -m src.sweep [--random 300] [--no-save]
"""
import json
import os
import random
from datetime import datetime, timedelta

import config
from .portfolio import _bench_curve, _ctx, _replay, _stats
from .scoring import _blend, growth_score, quality_score, valuation_score

MIN_NAMES = 5
MIN_BUYS = 8

GRID = {
    "min_quality": [55.0, 60.0, 65.0, 70.0, 75.0],
    "min_valuation": [40.0, 55.0, 70.0],
    "min_composite": [60.0, 65.0, 70.0],
    "min_growth": [0.0, 50.0],
    "ma_w": [0, 20, 30, 40],
    "mom_w": [0, 13, 26],
    "stop": [0.0, 0.15, 0.25, 0.35],
    "slots": [2, 4, 8],
    "regime_w": [0, 40],
}


def _table(ctx):
    """Per week: [(sym, quality, growth, valuation, composite, price, pe)].

    Only the filters that never change with a variant (market cap, debt, P/E,
    positive EPS) are applied here; everything else is the sweep's business.
    """
    calendar = ctx["calendar"]
    basis = ctx["basis"]
    closes = ctx["closes"]
    weights = config.ERA_PROFILES.get(config.BUFFETT_ERA, config.ERA_PROFILES["modern"])

    table = [[] for _ in calendar]
    px = {}
    for sym, rows in basis.items():
        series = closes.get(sym, {})
        if not series:
            continue
        px[sym] = [series.get(d) for d in calendar]
        j = 0
        for i, d in enumerate(calendar):
            d_obj = datetime.fromisoformat(d).date()
            active = None
            for eff, q, g, base in rows:
                if eff <= d_obj:
                    active = (q, g, base)
                else:
                    break
            if not active:
                continue
            q, g, base = active
            price = px[sym][i]
            if not price or base["eps"] <= 0:
                continue
            pe = price / base["eps"]
            if pe <= 0 or pe > config.PE_MAX:
                continue
            mcap_cr = price * base["shares"] / config.CRORE
            if not (config.MIN_MCAP_CR <= mcap_cr <= config.MAX_MCAP_CR):
                continue
            if base["de"] is not None and base["de"] > config.MAX_DE_HARD:
                continue
            pb = price / base["book_ps"] if base["book_ps"] > 0 else None
            v = valuation_score(dict(base, pe=pe, pb=pb))
            c = _blend({"quality": q, "growth": g, "valuation": v}, weights)
            table[i].append((sym, q, g, v, c, price, pe))
    return table, px, calendar


def _trend_maps(px, calendar, ma_w, mom_w, mom_min=0.0):
    """{sym: [bool per week]} for the entry filters a candidate asks for."""
    out = {}
    for sym, vals in px.items():
        flags = []
        for i, price in enumerate(vals):
            ok = True
            if ma_w:
                window = [x for x in vals[max(0, i - ma_w + 1):i + 1] if x]
                if len(window) < max(4, ma_w // 2) or not price:
                    ok = False
                elif price < sum(window) / len(window):
                    ok = False
            if ok and mom_w and i >= mom_w:
                past = vals[i - mom_w]
                if past and price and (price / past - 1.0) * 100.0 < mom_min:
                    ok = False
            flags.append(ok)
        out[sym] = flags
    return out


def _fast_replay(table, px, calendar, trend, regime_ok, p, weekly=None):
    """The same ledger as _replay, minus the per-name scoring work."""
    weekly = weekly or config.PORTFOLIO_WEEKLY
    minq, ming = p["min_quality"], p["min_growth"]
    minv, minc = p["min_valuation"], p["min_composite"]
    slots, stop = p["slots"], p["stop"]
    cap = weekly * config.PORTFOLIO_DEPLOY_CAP
    rebuy = config.PORTFOLIO_REBUY_WEEKS
    use_regime = bool(p["regime_w"])

    cash, holdings, last_buy = 0.0, {}, {}
    history, contributions, picks, sells = [], [], [], 0

    for i, d in enumerate(calendar):
        cash += weekly
        contributions.append((datetime.fromisoformat(d).date(), weekly))

        if stop:
            for sym in list(holdings):
                price = px[sym][i] if sym in px else None
                h = holdings[sym]
                if not price:
                    continue
                h["peak"] = max(h["peak"], price)
                if price <= h["peak"] * (1.0 - stop):
                    cash += h["qty"] * price
                    sells += 1
                    del holdings[sym]

        cands = []
        if not use_regime or regime_ok[i]:
            for sym, q, g, v, c, price, pe in table[i]:
                if q < minq or g < ming or v < minv or c < minc:
                    continue
                if sym in last_buy and i - last_buy[sym] < rebuy:
                    continue
                if trend is not None and not trend[sym][i]:
                    continue
                cands.append((c, sym, price))

        if cands:
            cands.sort(reverse=True)
            chosen = cands[:slots]
            deploy = min(cash, cap)
            per = deploy / len(chosen)
            if per >= config.PORTFOLIO_MIN_TICKET:
                for c, sym, price in chosen:
                    amount = min(per, cash)
                    if amount < 1:
                        continue
                    qty = amount / price
                    h = holdings.get(sym) or {"qty": 0.0, "cost": 0.0, "peak": 0.0}
                    h["qty"] += qty
                    h["cost"] += amount
                    h["peak"] = max(h["peak"], price)
                    holdings[sym] = h
                    last_buy[sym] = i
                    cash -= amount
                    picks.append({"date": d, "symbol": sym, "amount": round(amount)})

        value = sum(h["qty"] * (px[s][i] or 0.0) for s, h in holdings.items())
        history.append({"date": d, "invested": round(sum(a for _, a in contributions)),
                        "value": round(value + cash), "cash": round(cash),
                        "holdings_value": round(value), "n_holdings": len(holdings)})

    return {"history": history, "picks": picks, "sells": sells,
            "names": len({x["symbol"] for x in picks})}


def _window(history, start, weekly, bench_curve=None):
    cut = [h for h in history if h["date"] >= start]
    if len(cut) < 6:
        return None
    ev = [(datetime.fromisoformat(h["date"]).date(), weekly) for h in cut]
    base = max(0.0, cut[0]["value"] - weekly)
    st = _stats(cut, ev, cut[-1]["value"], base_value=base)
    return st


def run(trials=300, verbose=True, save=True, seed=7, combos=None):
    ctx = _ctx(years=5, verbose=verbose)
    bench_curve = _bench_curve(ctx)
    table, px, calendar = _table(ctx)
    weekly = config.PORTFOLIO_WEEKLY

    last = calendar[-1]
    last_d = datetime.fromisoformat(last).date()
    first = calendar[0]
    starts = {"1y": (last_d - timedelta(days=365)).isoformat(),
              "2y": (last_d - timedelta(days=730)).isoformat()}
    mid = calendar[len(calendar) // 2]

    # index regime flag per week
    bench_vals = [ctx["bench"].get(d) for d in calendar]
    regime_ok = []
    for i in range(len(calendar)):
        w = [x for x in bench_vals[max(0, i - 39):i + 1] if x]
        regime_ok.append(bool(bench_vals[i] and w and bench_vals[i] >= sum(w) / len(w)))

    trend_cache = {}

    def trend_for(ma_w, mom_w):
        key = (ma_w, mom_w)
        if key not in trend_cache:
            trend_cache[key] = (_trend_maps(px, calendar, ma_w, mom_w)
                                if (ma_w or mom_w) else None)
        return trend_cache[key]

    rng = random.Random(seed)
    given = combos
    combos = []
    # the anchors: old rule, current rule, and the obvious extremes
    anchors = [
        {"min_quality": 55.0, "min_valuation": 55.0, "min_composite": 65.0,
         "min_growth": 0.0, "ma_w": 0, "mom_w": 0, "stop": 0.0, "slots": 4,
         "regime_w": 0},
        {"min_quality": 70.0, "min_valuation": 55.0, "min_composite": 65.0,
         "min_growth": 0.0, "ma_w": 0, "mom_w": 0, "stop": 0.25, "slots": 4,
         "regime_w": 0},
        {"min_quality": config.BACKTEST_MIN_QUALITY,
         "min_valuation": config.BACKTEST_MIN_VALUATION,
         "min_composite": config.BACKTEST_MIN_COMPOSITE,
         "min_growth": 0.0, "ma_w": 0, "mom_w": config.BACKTEST_MOM_WEEKS,
         "stop": config.BACKTEST_STOP_PCT / 100.0, "slots": config.BACKTEST_SLOTS,
         "regime_w": 0},
    ]
    for a in anchors:
        combos.append(a)
    seen = {json.dumps(a, sort_keys=True) for a in anchors}
    if given:
        combos = list(given)
    while not given and len(combos) < trials:
        c = {k: rng.choice(vals) for k, vals in GRID.items()}
        key = json.dumps(c, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        combos.append(c)

    rows = []
    for n, p in enumerate(combos, 1):
        trend = trend_for(p["ma_w"], p["mom_w"])
        r = _fast_replay(table, px, calendar, trend, regime_ok, p, weekly)
        full = _window(r["history"], first, weekly)
        if not full:
            continue
        one = _window(r["history"], starts["1y"], weekly)
        two = _window(r["history"], starts["2y"], weekly)
        h1 = _window(r["history"], first, weekly)  # overwritten below with the split
        cut1 = [x for x in r["history"] if x["date"] <= mid]
        cut2 = [x for x in r["history"] if x["date"] >= mid]
        def half(cut):
            if len(cut) < 6:
                return None
            ev = [(datetime.fromisoformat(x["date"]).date(), weekly) for x in cut]
            base = max(0.0, cut[0]["value"] - weekly)
            st = _stats(cut, ev, cut[-1]["value"], base_value=base)
            return st["return_pct"] if st else None
        h1, h2 = half(cut1), half(cut2)
        rows.append({**p, "ret_full": full["return_pct"],
                     "ret_1y": (one or {}).get("return_pct"),
                     "ret_2y": (two or {}).get("return_pct"),
                     "half1": h1, "half2": h2,
                     "xirr": full["xirr"], "max_dd": full["max_dd"],
                     "buys": len(r["picks"]), "names": r["names"],
                     "sells": r["sells"], "value": r["history"][-1]["value"]})
        if verbose and n % 50 == 0:
            print(f"  {n}/{len(combos)} rules tried")

    def robust(r):
        return (r["names"] >= MIN_NAMES and r["buys"] >= MIN_BUYS
                and (r["half1"] or -99) > 0 and (r["half2"] or -99) > 0)

    for r in rows:
        r["robust"] = robust(r)
        r["weak_half"] = min(r["half1"] if r["half1"] is not None else -99,
                             r["half2"] if r["half2"] is not None else -99)

    rows.sort(key=lambda r: (r["robust"], r["weak_half"], r["ret_full"]), reverse=True)
    top = rows[:15]
    usable = [r for r in rows if r["names"] >= MIN_NAMES and r["buys"] >= MIN_BUYS]
    best = usable[0] if usable else (rows[0] if rows else None)

    bench_full = _stats(bench_curve,
                        [(datetime.fromisoformat(p["date"]).date(), weekly)
                         for p in bench_curve], bench_curve[-1]["value"])

    if verbose:
        print(f"\n{len(rows)} rules replayed on {len(table[0]) and len(calendar)} weeks, "
              f"{len(ctx['basis'])} names. Index: {bench_full['return_pct']}%")
        print(f"{'rule':<44}{'full':>8}{'2y':>8}{'h1':>8}{'h2':>8}{'names':>7}{'buys':>6}")
        for r in top:
            tag = ("q%.0f v%.0f c%.0f g%.0f " % (r["min_quality"], r["min_valuation"],
                                                 r["min_composite"], r["min_growth"]))
            tag += "ma%d mom%d stop%.2f sl%d r%d" % (r["ma_w"], r["mom_w"], r["stop"],
                                                     r["slots"], r["regime_w"])
            print(f"{tag:<44}{r['ret_full']:>7.1f}%{str(r['ret_2y']):>8}"
                  f"{(r['half1'] if r['half1'] is not None else -99):>7.1f}"
                  f"{(r['half2'] if r['half2'] is not None else -99):>7.1f}"
                  f"{r['names']:>7}{r['buys']:>6}")

    payload = {"as_of": calendar[-1], "weeks": len(calendar), "universe": len(ctx["basis"]),
               "index_return": bench_full["return_pct"], "index_xirr": bench_full["xirr"],
               "tried": len(rows), "min_names": MIN_NAMES, "min_buys": MIN_BUYS,
               "leaderboard": top, "best": best,
               "qualifying": len([r for r in rows if r["robust"]])}
    if save:
        path = os.path.join(config.STATE_DIR, "sweep.json")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=1, default=str)
        os.replace(tmp, path)
        if verbose:
            print(f"\n{payload['qualifying']} rule(s) passed the robustness filter "
                  f"(>= {MIN_NAMES} names, >= {MIN_BUYS} buys, both halves positive)")
            print(f"wrote {path}")
    return payload


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="Sweep the screening rule's parameters")
    p.add_argument("--random", type=int, default=300)
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--no-save", action="store_true")
    p.add_argument("--seed", type=int, default=7)
    args = p.parse_args(argv)
    run(trials=args.random, verbose=not args.quiet, save=not args.no_save, seed=args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
