"""Rule experiments: what actually fixes the screen's smallcap losses?

The backtest in src/portfolio.py replays one rule. This module replays a family
of them on exactly the same point-in-time fundamentals and weekly closes, so a
change earns its place by measurement rather than taste.

Each variant is the same Rs 10,000-a-week ledger: money goes in every week,
buys happen only when a name clears that variant's gates, and the only exit is
that variant's trailing stop. Results are compared with the same money going
into the index.

Run:  python -m src.experiments [--years 5] [--no-save]
"""
import json
import os
from datetime import datetime, timedelta

import config
from .portfolio import _bench_curve, _ctx, _replay, _stats

VARIANTS = [
    ("old rule (quality 55, no momentum)", {"min_quality": 55.0,
                                            "min_valuation": 55.0,
                                            "min_composite": 65.0,
                                            "mom_w": 0, "ma_w": 0, "stop": 0.0}),
    ("quality 70 only", {"min_quality": 70.0, "ma_w": 0, "stop": 0.0}),
    ("quality 70 + stop", {"min_quality": 70.0, "ma_w": 0, "stop": 0.25}),
    ("above 30w average only", {"min_quality": 55.0, "ma_w": 30, "stop": 0.0}),
    ("uptrend + stop", {"min_quality": 55.0, "ma_w": 30, "stop": 0.25}),
    ("new rule (q70 + trend + stop)", {}),
    ("new rule, no stop", {"stop": 0.0}),
    ("new rule, 8 slots", {"slots": 8}),
    ("new rule + index regime", {"regime_w": 40}),
    ("new rule + growth 60", {"min_growth": 60.0}),
    ("new rule, 15% stop", {"stop": 0.15}),
    ("new rule, 35% stop", {"stop": 0.35}),
    ("quality 75 + trend", {"min_quality": 75.0, "ma_w": 30, "stop": 0.25}),
]


def _bench_windows(bench_curve):
    events = [(datetime.fromisoformat(p["date"]).date(), config.PORTFOLIO_WEEKLY)
              for p in bench_curve]
    out = {"full": _stats(bench_curve, events, bench_curve[-1]["value"])}
    last_d = datetime.fromisoformat(bench_curve[-1]["date"]).date()
    for label, days in (("1y", 365), ("2y", 730)):
        start = last_d - timedelta(days=days)
        cut = [p for p in bench_curve
               if datetime.fromisoformat(p["date"]).date() >= start]
        if len(cut) < 8:
            continue
        ev = [(datetime.fromisoformat(p["date"]).date(), config.PORTFOLIO_WEEKLY)
              for p in cut]
        base_value = max(0.0, cut[0]["value"] - config.PORTFOLIO_WEEKLY)
        out[label] = _stats(cut, ev, cut[-1]["value"], base_value=base_value)
    return out


def run(variants=None, years=5, verbose=True, save=True):
    from .portfolio import _default_params

    ctx = _ctx(years=years, verbose=verbose)
    bench_curve = _bench_curve(ctx)

    rows = []
    for name, over in (variants or VARIANTS):
        params = _default_params(**(over or {}))
        r = _replay(ctx, params, bench_curve)
        row = {"name": name, "params": over,
               "invested": r["invested"], "value": r["value"],
               "picks": len(r["picks_log"]),
               "names": len({p["symbol"] for p in r["picks_log"]}),
               "weeks_with_buys": len({p["date"] for p in r["picks_log"]}),
               "sells": len(r["sells"]),
               "windows": {k: {"start": v["start"], "end": v["end"],
                               "invested": v["invested"], "value": v["value"],
                               "return_pct": v["return_pct"], "xirr": v["xirr"],
                               "max_dd": v["max_dd"], "bench_return": v["bench_return"]}
                           for k, v in r["windows"].items()},
               "book": r["book"][:8]}
        rows.append(row)
        if verbose:
            f, t = r["windows"]["full"], r["windows"].get("2y") or {}
            print(f"{name:<32} full {f['return_pct']:>7.1f}%  "
                  f"2y {str(t.get('return_pct', '-')):>6}%  "
                  f"buys {len(r['picks_log']):>3}  names "
                  f"{len({p['symbol'] for p in r['picks_log']}):>2}  "
                  f"sells {len(r['sells']):>2}  "
                  f"Rs{r['value']:,}")

    payload = {"as_of": ctx["calendar"][-1], "benchmark": ctx["bench_sym"],
               "universe": len(ctx["basis"]), "weeks": len(ctx["calendar"]),
               "bench": {k: {"return_pct": v["return_pct"], "xirr": v["xirr"],
                             "value": v["value"], "invested": v["invested"]}
                         for k, v in _bench_windows(bench_curve).items()},
               "variants": rows}
    if save:
        path = os.path.join(config.STATE_DIR, "experiments.json")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=1, default=str)
        os.replace(tmp, path)
        if verbose:
            print(f"wrote {path}")
    return payload


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description="Rule experiments behind the weekly screener")
    p.add_argument("--years", type=int, default=5)
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--no-save", action="store_true")
    args = p.parse_args(argv)
    run(years=args.years, verbose=not args.quiet, save=not args.no_save)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
