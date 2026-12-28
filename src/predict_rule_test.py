"""Test daily prediction rules that do not require a 52-week high.

Every rule uses the same universe, market filter (Nifty 50 above its 50-day
average), one new call a day, entry at the day's close, and the same exit:
+6% target, 18% trailing stop, 18-day cap. The only difference is how a stock
qualifies and ranks on the day.

Run:  python -m src.predict_rule_test
"""
import json
import os

import pandas as pd

import config
from . import momentum as mom
from . import predict as pr

OUT_PATH = os.path.join(config.STATE_DIR, "predict_rule_test.json")

RULES = [
    ("v3_52w_high", "v3: new 52-week high, above 50DMA (current rule)",
     "ma50 > 0 and brk == 1", "dh"),
    ("mom_1m_leader", "strongest 1-month return, above 50DMA",
     "ma50 > 0 and ret21 > 0", "ret21"),
    ("mom_3m_leader", "strongest 3-month return, above 50DMA",
     "ma50 > 0 and ret63 > 0", "ret63"),
    ("mom_3m_leader_200", "strongest 3-month return, above 50DMA and 200DMA",
     "ma50 > 0 and ma200 > 0 and ret63 > 0", "ret63"),
    ("mom_1m_new20", "1-month high breakout, strong 1-month return, above 50DMA",
     "ma50 > 0 and ret21 > 0 and brk20 == 1", "ret21"),
    ("mom_3m_new20", "1-month high breakout, strong 3-month return, above 50DMA",
     "ma50 > 0 and ret63 > 0 and brk20 == 1", "ret63"),
    ("mom_3m_new50", "10-week high breakout, strong 3-month return, above 50DMA",
     "ma50 > 0 and ret63 > 0 and brk50 == 1", "ret63"),
    ("mom_3m_new30", "30-day high breakout, strong 3-month return, above 50DMA",
     "ma50 > 0 and ret63 > 0 and brk30 == 1", "ret63"),
    ("mom_3m_new100", "v4 baseline: 100-day high, 3-month strength, above 50DMA",
     "ma50 > 0 and ret63 > 0 and brk100 == 1", "ret63"),
    ("v4_ram", "v4 + rank by 3-month return divided by 20-day volatility",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and vol20 > 0", "ram"),
    ("v4_rs63", "v4 + 3-month return above the Nifty 50",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and rs63 > 0", "ret63"),
    ("v4_r6m1", "v4 + positive 6-month return skipping the last month",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and r6m1 > 0", "ret63"),
    ("v4_r6m1_rank", "v4 + rank by 6-month return skipping the last month",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and r6m1 > 0", "r6m1"),
    ("v4_ret21_pos", "v4 + positive 1-month return",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and ret21 > 0", "ret63"),
    ("v4_rsi75", "v4 + RSI at most 75",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and rsi <= 75", "ret63"),
    ("v4_rsi70", "v4 + RSI at most 70",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and rsi <= 70", "ret63"),
    ("v4_ma200", "v4 + above 200-day average",
     "ma50 > 0 and ma200 > 0 and ret63 > 0 and brk100 == 1", "ret63"),
    ("v4_vol13", "v4 + volume at least 1.3x the 20-day average",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and vol_ratio >= 1.3", "ret63"),
    ("v4_not_hot", "v4 + at most 25% above 50-day average",
     "ma50 > 0 and ma50 <= 25 and ret63 > 0 and brk100 == 1", "ret63"),
    ("v4_breadth40", "v4 + at least 40% of the universe above 50-day average",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 40", "ret63"),
    ("v4_breadth45", "v4 + at least 45% of the universe above 50-day average",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 45", "ret63"),
    ("v4_breadth50", "v4 + at least 50% of the universe above 50-day average",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 50", "ret63"),
    ("v4_breadth55", "v4 + at least 55% of the universe above 50-day average",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 55", "ret63"),
    ("v4_breadth60", "v4 + at least 60% of the universe above 50-day average",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 60", "ret63"),
    ("v4_breadth65", "v4 + at least 65% of the universe above 50-day average",
     "ma50 > 0 and ret63 > 0 and brk100 == 1 and breadth >= 65", "ret63"),
    ("mom_3m_new50_s5", "10-week high breakout, 3-month return at least 5%",
     "ma50 > 0 and ret63 >= 5 and brk50 == 1", "ret63"),
    ("mom_1m_new50", "10-week high breakout, strong 1-month return, above 50DMA",
     "ma50 > 0 and ret21 > 0 and brk50 == 1", "ret21"),
    ("mom_3m_new50_200", "10-week high breakout, 3-month strength, above 50/200DMA",
     "ma50 > 0 and ma200 > 0 and ret63 > 0 and brk50 == 1", "ret63"),
    ("mom_3m_new20_vol", "1-month high breakout, 3-month strength, volume 1.3x",
     "ma50 > 0 and ret63 > 0 and brk20 == 1 and vol_ratio >= 1.3", "ret63"),
    ("mom_5d_burst", "5-day burst of 5% with volume 1.5x, above 50DMA",
     "ma50 > 0 and ret5 >= 5 and vol_ratio >= 1.5 and ret21 > 0", "ret5"),
    ("uptrend_dip", "dip in an uptrend: 3-month strength, 5-day fall, RSI 40-65",
     "ma50 > 0 and ma200 > 0 and ret63 > 0 and ret5 < 0 and rsi >= 40 and rsi <= 65", "ret63"),
]


def _add_breakouts(cache, bench, big):
    """Add 10/20/50-day high breakout flags to the v3 feature frame."""
    cal = [b[0] for b in bench]
    dates = {d: i for i, d in enumerate(cal)}
    vals = {}
    for sym, bars in cache.items():
        if sym not in set(big["symbol"]):
            continue
        df = pd.DataFrame(bars, columns=["date", "close", "high", "low", "volume"])
        df = df.drop_duplicates("date").set_index("date").reindex(cal)
        close = df["close"].ffill()
        high = df["high"].ffill().fillna(close)
        if close.isna().any():
            continue
        flags = {}
        for n in (10, 20, 30, 50, 100):
            hh = high.rolling(n, min_periods=max(3, n // 2)).max().shift(1)
            flags[n] = (close > hh).fillna(False).values
        c = close.values
        for i, d in enumerate(cal):
            if c[i] == c[i]:
                vals[(sym, d)] = tuple(float(flags[n][i]) for n in (10, 20, 30, 50, 100))
    cols = {n: [] for n in (10, 20, 30, 50, 100)}
    for sym, d in zip(big["symbol"], big["date"]):
        v = vals.get((sym, d), (0.0,) * 5)
        for j, n in enumerate((10, 20, 30, 50, 100)):
            cols[n].append(v[j])
    for n in (10, 20, 30, 50, 100):
        big[f"brk{n}"] = cols[n]
    return big


def _add_quant(bench, big):
    """Quant filters computed from existing data: market relative strength,
    volatility-adjusted momentum, and universe breadth."""
    cal = [b[0] for b in bench]
    bs = pd.Series({b[0]: float(b[1]) for b in bench}).reindex(cal)
    n_ret63 = ((bs / bs.shift(63) - 1.0) * 100.0).to_dict()
    breadth = big.groupby("date")["ma50"].apply(
        lambda x: float((x > 0).mean() * 100.0)).to_dict()
    big["mkt_ret63"] = big["date"].map(n_ret63)
    big["rs63"] = big["ret63"] - big["mkt_ret63"]
    big["breadth"] = big["date"].map(breadth)
    big["ram"] = (big["ret63"] / big["vol20"]).where(big["vol20"] > 0)
    return big


def _simulate(big, cal, cal_idx, close_arr, cond, rank, start=None, end=None):
    start = start or config.PREDICT_VALID_START
    end = end or config.PREDICT_END_DATE
    sub = big[(big["date"] >= start) & (big["date"] <= end)]
    sub = sub[(sub["mkt50"] > 0) &
              (sub["close"] >= config.PREDICT_MIN_PRICE) &
              (sub["turnover_cr"] >= config.PREDICT_MIN_TURNOVER_CR)]
    sub = sub.query(cond, engine="python")
    by = {}
    for d, g in sub.sort_values(["date", rank], ascending=[True, False]).groupby("date", sort=True):
        by[str(d)] = g["symbol"].tolist()
    open_until = {}
    rows = []
    for d in sorted(by):
        i0 = cal_idx.get(d)
        if i0 is None:
            continue
        taken = 0
        for sym in by[d]:
            if taken >= int(config.PREDICT_CALL_MAX_PER_DAY):
                break
            if open_until.get(sym, "") >= d:
                continue
            arr = close_arr.get(sym)
            if arr is None:
                continue
            entry = float(arr[i0])
            if not (entry == entry and entry > 0):
                continue
            exitp, days, exit_date, reason, _peak = pr._exit_call(arr, i0, cal, entry)
            if exitp is None:
                continue
            open_until[sym] = exit_date
            taken += 1
            rows.append({"date": d, "symbol": sym, "entry": round(entry, 2),
                         "exit": round(exitp, 2), "exit_date": exit_date,
                         "days": days, "reason": reason,
                         "ret_pct": round(100.0 * (exitp / entry - 1.0), 2)})
    return rows


def run(verbose=True, save=True):
    cache, bench = mom.fetch_daily(refresh=False, verbose=False)
    big, cal, close_arr, cal_idx, _bs, _sma = pr._v3_frame(cache, bench)
    big = _add_breakouts(cache, bench, big)
    big = _add_quant(bench, big)
    results = []
    for rid, label, cond, rank in RULES:
        rows = _simulate(big, cal, cal_idx, close_arr, cond, rank)
        ct = pr._call_test(rows) or {}
        t = ct.get("total") or {}
        years = {y["year"]: {"avg_pct": y["avg_pct"], "win_pct": y["win_pct"],
                             "median_pct": y["median_pct"], "calls": y["calls"]}
                 for y in ct.get("years", [])}
        ms = ct.get("month_summary") or {}
        results.append({
            "id": rid, "label": label, "cond": cond, "rank": rank,
            "calls": t.get("calls", 0), "avg_pct": t.get("avg_pct"),
            "median_pct": t.get("median_pct"), "win_pct": t.get("win_pct"),
            "worst_pct": t.get("worst_pct"), "best_pct": t.get("best_pct"),
            "avg_days": t.get("avg_days"),
            "active_months": ms.get("active"), "negative_months": ms.get("negative"),
            "years": years,
            "unique_symbols": len({r["symbol"] for r in rows}),
        })
        if verbose:
            print(f"{rid:20s} calls {results[-1]['calls']:>3}  avg {results[-1]['avg_pct']:>6.2f}%  "
                  f"median {results[-1]['median_pct']:>6.2f}%  win {results[-1]['win_pct']:>5.1f}%  "
                  f"neg months {results[-1]['negative_months']:>2}/{results[-1]['active_months']:<2}  "
                  f"worst {results[-1]['worst_pct']:>6.1f}%  "
                  f"2025 {years.get('2025', {}).get('avg_pct')}% 2026 {years.get('2026', {}).get('avg_pct')}%")
    payload = {
        "as_of": cal[-1],
        "start": config.PREDICT_VALID_START,
        "end": min(config.PREDICT_END_DATE, cal[-1]),
        "exit": {"tp_pct": config.PREDICT_CALL_TP_PCT,
                  "stop_pct": config.PREDICT_CALL_STOP_PCT,
                  "max_hold_days": config.PREDICT_CALL_MAX_HOLD_DAYS},
        "rule": "Same universe, Nifty market filter, one call a day, entry at close, before costs. Only the trigger and rank differ.",
        "results": results,
    }
    if save:
        tmp = OUT_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=1)
        os.replace(tmp, OUT_PATH)
    return payload


def main():
    data = run()
    print(f"\nAs of {data['as_of']} · exit +{data['exit']['tp_pct']:g}% / -{data['exit']['stop_pct']:g}% trailing stop / {data['exit']['max_hold_days']} days")
    print(f"Saved {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
