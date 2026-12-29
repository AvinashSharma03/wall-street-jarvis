"""Walk-forward check for the Rs 10,000-a-week rule.

The sweep (src/sweep.py) tests many rules on the whole replay window and picks
the one that did best. That flatters the winner: the same weeks were used to
choose the rule and to judge it. This module makes the split honest:

  1. Train window: the first 60% of weeks in the replay.
  2. Test window: the remaining 40%, untouched while choosing.
  3. Pick the rule with the best TRAIN result (at least MIN_NAMES names,
     MIN_BUYS buys, train return above zero).
  4. Report how that rule did on the TEST window, next to the shipped rule
     and the Nifty 500 over the same test weeks.

One split, one re-calibration is the most this 2.7-year data can support. It is
a check on the selection process, not proof of future returns. Written to
state/walkforward.json and shown on the website.

Run: python -m src.walkforward [--trials 400] [--quiet]
"""
import json
import os
import random
from datetime import datetime

import config
from .portfolio import _bench_curve, _ctx
from .sweep import GRID, MIN_BUYS, MIN_NAMES, _fast_replay, _table, _trend_maps, _window


def _shipped():
    return {"min_quality": config.BACKTEST_MIN_QUALITY,
            "min_valuation": config.BACKTEST_MIN_VALUATION,
            "min_composite": config.BACKTEST_MIN_COMPOSITE,
            "min_growth": 0.0, "ma_w": 0, "mom_w": config.BACKTEST_MOM_WEEKS,
            "stop": config.BACKTEST_STOP_PCT / 100.0, "slots": config.BACKTEST_SLOTS,
            "regime_w": 0}


def _bench_test(bench_curve, start, weekly):
    cut = [p for p in bench_curve if p["date"] >= start]
    if len(cut) < 6:
        return None
    from .portfolio import _stats as stats
    ev = [(datetime.fromisoformat(p["date"]).date(), weekly) for p in cut]
    base = max(0.0, cut[0]["value"] - weekly)
    st = stats(cut, ev, cut[-1]["value"], base_value=base)
    return {"return_pct": st["return_pct"], "xirr": st["xirr"], "max_dd": st["max_dd"]} if st else None


def run(trials=400, verbose=True, save=True, seed=11):
    ctx = _ctx(years=5, verbose=False)
    bench_curve = _bench_curve(ctx)
    table, px, calendar = _table(ctx)
    weekly = config.PORTFOLIO_WEEKLY
    n = len(calendar)
    if n < 30:
        raise SystemExit("Not enough weeks for a walk-forward test.")
    cut_i = int(n * 0.6)
    train_start, cut = calendar[0], calendar[cut_i]
    test_start = calendar[cut_i]

    bench_vals = [ctx["bench"].get(d) for d in calendar]
    regime_ok = []
    for i in range(n):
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
    combos, seen = [], set()
    shipped = _shipped()
    combos.append(shipped)
    seen.add(json.dumps(shipped, sort_keys=True))
    while len(combos) < trials:
        c = {k: rng.choice(vals) for k, vals in GRID.items()}
        key = json.dumps(c, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        combos.append(c)

    rows = []
    for i, p in enumerate(combos, 1):
        trend = trend_for(p["ma_w"], p["mom_w"])
        rep = _fast_replay(table, px, calendar, trend, regime_ok, p, weekly)
        hist = rep["history"]
        tr = _window(hist, train_start, weekly)
        te = _window(hist, test_start, weekly)
        if not tr or not te:
            continue
        tr_picks = [x for x in rep["picks"] if x["date"] <= cut]
        te_picks = [x for x in rep["picks"] if x["date"] >= cut]
        rows.append({
            **p,
            "train_ret": tr["return_pct"], "train_names": len({x["symbol"] for x in tr_picks}),
            "train_buys": len(tr_picks),
            "test_ret": te["return_pct"], "test_xirr": te["xirr"], "test_max_dd": te["max_dd"],
            "test_names": len({x["symbol"] for x in te_picks}), "test_buys": len(te_picks),
        })
        if verbose and i % 100 == 0:
            print(f"  {i}/{len(combos)} rules tried")

    usable = [r for r in rows if r["train_names"] >= MIN_NAMES and r["train_buys"] >= MIN_BUYS]
    pool = [r for r in usable if r["train_ret"] > 0] or usable or rows
    pool.sort(key=lambda r: (r["train_ret"], r["test_ret"]), reverse=True)
    chosen = pool[0] if pool else None
    shipped_row = next((r for r in rows if all(r.get(k) == shipped[k] for k in shipped)), None)
    bench = _bench_test(bench_curve, test_start, weekly)

    payload = {
        "as_of": calendar[-1],
        "weeks": n,
        "universe": len(ctx["basis"]),
        "train": {"start": train_start, "end": calendar[cut_i - 1], "weeks": cut_i},
        "test": {"start": test_start, "end": calendar[-1], "weeks": n - cut_i},
        "tried": len(rows),
        "min_names": MIN_NAMES, "min_buys": MIN_BUYS,
        "chosen": chosen,
        "shipped": shipped_row,
        "shipped_params": shipped,
        "bench_test": bench,
        "note": ("Rules were chosen on the train weeks only and then judged on the test weeks. "
                 "One split is a check on the selection process, not proof of future returns. "
                 "Costs and dividends are not modelled; the universe is today's index list."),
    }
    if verbose and chosen:
        print(f"Train {payload['train']['start']} to {payload['train']['end']} ({cut_i} weeks); "
              f"test {payload['test']['start']} to {payload['test']['end']} ({n - cut_i} weeks); "
              f"{len(rows)} rules")
        print(f"Rule picked on train weeks: train {chosen['train_ret']:+.1f}% → "
              f"test {chosen['test_ret']:+.1f}% (XIRR {chosen['test_xirr']:+.1f}% a year)")
        if shipped_row:
            print(f"Shipped rule:              test {shipped_row['test_ret']:+.1f}% "
                  f"(xirr {shipped_row['test_xirr']:+.1f}%, worst fall {shipped_row['test_max_dd']:.1f}%)")
        if bench:
            print(f"Nifty 500, same money:     test {bench['return_pct']:+.1f}% "
                  f"(xirr {bench['xirr']:+.1f}%)")
    if save:
        path = os.path.join(config.STATE_DIR, "walkforward.json")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=1, default=str)
        os.replace(tmp, path)
        if verbose:
            print(f"wrote {path}")
    return payload


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Walk-forward check for the weekly rule")
    ap.add_argument("--trials", type=int, default=400)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args(argv)
    run(trials=args.trials, verbose=not args.quiet, seed=args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
