"""Virtual portfolio: Rs 10,000 every week, plus a point-in-time backtest.

Two things live here.

1. The live paper ledger (`state/portfolio.json`). Each weekly run adds
   PORTFOLIO_WEEKLY to cash and buys that week's alerts, highest tier and score
   first, in equal slices. A week with no alert keeps the cash for the next
   signal. Nothing is ever sold: this measures stock selection, not trading.

2. The backtest (`state/backtest.json`). It replays the same rule week by week
   over the past years using only what was knowable at the time:

     - fundamentals from the company's own annual statements, where the fiscal
       year ending March Y is applied from 1 April Y (the same convention the
       technical layer uses for trailing P/E);
     - that week's closing price.

   No current snapshot is used, so the replay is not polluted by today's
   market cap or today's growth numbers. It is still not a perfect test:
   the universe is today's index membership (survivorship) and Yahoo holds
   only ~4 annual columns per company, so the window starts in 2023.
"""
import glob
import json
import os
import statistics
from datetime import date, datetime, timedelta

import config
from .data import _load_cache, _save_cache, _today_cache
from .scoring import growth_score, quality_score, valuation_score, _blend
from .universe import exchange_tickers, merge_bars, to_yahoo

STATE_FILE = os.path.join(config.STATE_DIR, "portfolio.json")
BACKTEST_FILE = os.path.join(config.STATE_DIR, "backtest.json")
PIT_FILE = os.path.join(config.CACHE_DIR, "pit_fundamentals.json")
PRICE_FILE = os.path.join(config.CACHE_DIR, "prices_weekly.json")


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def _round(x, n=2):
    return None if x is None else round(float(x), n)


def _chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def _years_between(a, b):
    return (b - a).days / 365.25


def _xirr(flows):
    """Annualised money-weighted return for [(date, amount)] (outflows negative)."""
    flows = [(d, float(a)) for d, a in flows if a]
    if len(flows) < 2:
        return None
    start = min(d for d, _ in flows)
    if not any(a > 0 for _, a in flows) or not any(a < 0 for _, a in flows):
        return None

    def npv(rate):
        return sum(a / ((1.0 + rate) ** _years_between(start, d)) for d, a in flows)

    lo, hi = -0.95, 10.0
    f_lo, f_hi = npv(lo), npv(hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2.0
        f_mid = npv(mid)
        if abs(f_mid) < 1e-6:
            return 100.0 * mid
        if f_lo * f_mid <= 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return 100.0 * (lo + hi) / 2.0


def _max_drawdown(values):
    peak, worst = None, 0.0
    for v in values:
        if v is None:
            continue
        peak = v if peak is None else max(peak, v)
        if peak:
            worst = min(worst, 100.0 * (v / peak - 1.0))
    return _round(worst, 1)


def _stats(history, contributions, final_value, bench_history=None, base_value=0.0):
    """Performance block for one slice of an equity curve.

    base_value is the book's worth just before the first contribution of the
    slice, so a 1-year window is not credited with the two years before it.
    """
    if not history:
        return {}
    start = datetime.fromisoformat(history[0]["date"]).date()
    end = datetime.fromisoformat(history[-1]["date"]).date()
    invested = sum(a for d, a in contributions if d >= start)
    final = final_value - base_value
    flows = [(d, -a) for d, a in contributions if d >= start]
    flows.append((end, final))
    years = max(_years_between(start, end), 1e-9)
    total = 100.0 * (final / invested - 1.0) if invested else None
    out = {
        "start": start.isoformat(), "end": end.isoformat(),
        "weeks": len(history),
        "invested": round(invested),
        "value": round(final),
        "gain": round(final - invested),
        "return_pct": _round(total, 1),
        # An annualised rate over a few weeks is noise, not information.
        "xirr": _round(_xirr(flows), 1) if years >= 0.2 else None,
        "max_dd": _max_drawdown([h["value"] for h in history]),
        "years": _round(years, 2),
    }
    if bench_history:
        b_slice = [h for h in bench_history if h["date"] >= start.isoformat()]
        if len(b_slice) > 1:
            weekly = config.PORTFOLIO_WEEKLY
            b_base = base_value if base_value == 0 else max(0.0, b_slice[0]["value"] - weekly)
            b_inv = sum(a for d, a in contributions if d >= start)
            b_val = b_slice[-1]["value"] - b_base
            b_flows = [(d, -a) for d, a in contributions if d >= start]
            b_flows.append((datetime.fromisoformat(b_slice[-1]["date"]).date(), b_val))
            out["bench_value"] = round(b_val)
            out["bench_xirr"] = _round(_xirr(b_flows), 1)
            out["bench_return"] = _round(100.0 * (b_val / b_inv - 1.0), 1) if b_inv else None
    return out


# --------------------------------------------------------------------------- #
# prices
# --------------------------------------------------------------------------- #
def _last_close(hist):
    if hist is None or len(hist) == 0:
        return None
    try:
        col = hist["Close"]
        if hasattr(col, "columns"):
            col = col.iloc[:, 0]
        vals = [float(v) for v in col.tolist() if v == v]
    except Exception:  # noqa: BLE001
        return None
    return vals[-1] if vals else None


def last_prices(symbols, sleep=None):
    """Latest close per symbol, one quote each (holdings + this week's picks)."""
    import time

    import yfinance as yf

    sleep = config.REQUEST_SLEEP if sleep is None else sleep
    out = {}
    for sym in dict.fromkeys(s for s in symbols if s):
        val = None
        for ysym in exchange_tickers(sym):
            try:
                val = _last_close(yf.Ticker(ysym).history(
                    period="5d", interval="1d", auto_adjust=True))
            except Exception:  # noqa: BLE001
                val = None
            if val is not None:
                break
        out[sym] = val
        time.sleep(sleep)
    return {k: v for k, v in out.items() if v}


def _weekly_from_download(data, ysym):
    """Pull one ticker's weekly closes out of a yf.download frame."""
    try:
        if data is None or len(data) == 0:
            return []
        frame = data
        if hasattr(data.columns, "levels"):
            top = set(data.columns.get_level_values(0))
            if ysym in top:
                frame = data[ysym]
            else:
                return []
        if "Close" not in frame:
            return []
        out = []
        for stamp, close in zip(frame.index, frame["Close"].tolist()):
            try:
                c = float(close)
            except (TypeError, ValueError):
                continue
            if c != c or c <= 0:
                continue
            out.append([stamp.date().isoformat(), round(c, 2)])
        return out
    except Exception:  # noqa: BLE001
        return []


def weekly_prices(symbols, years=6, refresh=False, verbose=True):
    """{symbol: [[iso_date, close], ...]} weekly bars, cached (no TTL)."""
    import yfinance as yf

    cache = {}
    if not refresh and os.path.exists(PRICE_FILE):
        try:
            with open(PRICE_FILE, "r", encoding="utf-8") as f:
                cache = json.load(f).get("data", {})
        except Exception:  # noqa: BLE001
            cache = {}
    todo = [s for s in symbols if s not in cache]
    for i, batch in enumerate(_chunks(todo, 40), 1):
        ysyms = [to_yahoo(s) for s in batch]
        try:
            data = yf.download(ysyms, period=f"{years}y", interval="1wk",
                               auto_adjust=True, group_by="ticker",
                               threads=True, progress=False)
        except Exception:  # noqa: BLE001
            data = None
        for sym, ysym in zip(batch, ysyms):
            cache[sym] = _weekly_from_download(data, ysym)
        if verbose:
            print(f"  prices {min(i * 40, len(todo))}/{len(todo)} ...")
        payload = {"_fetched_at": datetime.now().isoformat(), "data": cache}
        tmp = PRICE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f)
        os.replace(tmp, PRICE_FILE)
    # Fallback: merge BSE weekly prices when NSE history is missing or too
    # short for the requested window (e.g. a recent NSE listing).
    cutoff = (date.today() - timedelta(days=int(years * 365.25))
              + timedelta(days=180)).isoformat()
    missing = [s for s in symbols
               if not cache.get(s) or cache[s][0][0] > cutoff]
    for batch in _chunks(missing, 40):
        ysyms = [exchange_tickers(s)[1] for s in batch]
        try:
            data = yf.download(ysyms, period=f"{years}y", interval="1wk",
                               auto_adjust=True, group_by="ticker",
                               threads=True, progress=False)
        except Exception:  # noqa: BLE001
            data = None
        for sym, ysym in zip(batch, ysyms):
            bars = _weekly_from_download(data, ysym)
            if bars:
                cache[sym] = merge_bars(cache.get(sym) or [], bars)
        payload = {"_fetched_at": datetime.now().isoformat(), "data": cache}
        tmp = PRICE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f)
        os.replace(tmp, PRICE_FILE)
    return cache


# --------------------------------------------------------------------------- #
# point-in-time fundamentals
# --------------------------------------------------------------------------- #
def _f(x):
    try:
        v = float(x)
        return None if v != v else v
    except (TypeError, ValueError):
        return None


def pit_basis(deep):
    """[(effective_date, quality, growth, base_metrics)] from annual statements.

    Fiscal year Y is applied from 1 April Y plus FILING_LAG_DAYS (1 June):
    companies may file the accounts for the year ended March Y up to 60 days
    after the year end, so June is the first safe date to use them.
    """
    series = (deep or {}).get("series") or {}
    ni = series.get("net_income") or {}
    rev = series.get("revenue") or {}
    ebit = series.get("ebit") or {}
    shares = series.get("shares") or {}
    equity = series.get("equity") or {}
    debt = series.get("debt") or {}

    years = sorted(int(y) for y in ni if str(y).isdigit())
    out = []
    for i, y in enumerate(years):
        profit = _f(ni.get(str(y)))
        qty = _f(shares.get(str(y)))
        book = _f(equity.get(str(y)))
        if not profit or profit <= 0 or not qty or qty <= 0 or not book or book <= 0:
            continue
        revenue = _f(rev.get(str(y)))
        operating = _f(ebit.get(str(y)))
        base = {
            "pe": None, "pb": None,
            "roe": 100.0 * profit / book,
            "opm": (100.0 * operating / revenue) if (revenue and operating is not None) else None,
            "de": (debt.get(str(y)) / book) if _f(debt.get(str(y))) is not None else None,
            "current_ratio": None, "fcf": None, "roa": None, "fcf_yield": None,
            "eps": profit / qty,
            "book_ps": book / qty,
            "shares": qty,
            "rev_g": None, "earn_g": None,
        }
        prev = years[i - 1] if i > 0 else None
        if prev is not None:
            pr, pn = _f(rev.get(str(prev))), _f(ni.get(str(prev)))
            if revenue and pr and pr > 0:
                base["rev_g"] = 100.0 * (revenue / pr - 1.0)
            if profit and pn and pn > 0:
                base["earn_g"] = 100.0 * (profit / pn - 1.0)
        eff = date(y, 4, 1) + timedelta(days=config.FILING_LAG_DAYS)
        out.append((eff, quality_score(base), growth_score(base), base))
    return out


def load_pit():
    if not os.path.exists(PIT_FILE):
        return {}
    try:
        with open(PIT_FILE, "r", encoding="utf-8") as f:
            return json.load(f).get("data", {})
    except Exception:  # noqa: BLE001
        return {}


def fetch_pit_fundamentals(symbols=None, verbose=True):
    """Deep-fetch annual statements once per company for the replay universe."""
    from .data import fetch_deep
    from .universe import load_universe

    pit = load_pit()
    if symbols is None:
        symbols = [u["symbol"] for u in load_universe()]
    todo = [s for s in symbols if s not in pit]
    if verbose:
        print(f"Backtest fundamentals: {len(todo)} companies to fetch "
              f"({len(pit)} already cached)")
    for i, sym in enumerate(todo, 1):
        try:
            pit[sym] = fetch_deep(sym)
        except Exception:  # noqa: BLE001
            pit[sym] = {}
        if i % 10 == 0:
            payload = {"_fetched_at": datetime.now().isoformat(), "data": pit}
            tmp = PIT_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(payload, f, default=str)
            os.replace(tmp, PIT_FILE)
            if verbose:
                print(f"  fundamentals {i}/{len(todo)} ...")
    payload = {"_fetched_at": datetime.now().isoformat(), "data": pit}
    tmp = PIT_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, default=str)
    os.replace(tmp, PIT_FILE)
    return pit


# --------------------------------------------------------------------------- #
# live ledger
# --------------------------------------------------------------------------- #
def _empty_state():
    return {"start": None, "weekly": config.PORTFOLIO_WEEKLY, "weeks": [],
            "holdings": {}, "cash": 0.0, "history": [], "last_update": None}


def load_state():
    if not os.path.exists(STATE_FILE):
        return _empty_state()
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)
    except Exception:  # noqa: BLE001
        return _empty_state()
    base = _empty_state()
    base.update(state or {})
    return base


def save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1, default=str)
    os.replace(tmp, STATE_FILE)
    return state


def _tier_of(a):
    tier = a.get("tier")
    if tier:
        return tier
    score = a.get("composite") or 0
    if score >= config.CONVICTION_A:
        return "A"
    if score >= config.CONVICTION_B:
        return "B"
    if score >= config.CONVICTION_D:
        return "C"
    return "D"


def _pick_names(alerts, ranked=None):
    """This week's buy list: alerts first, best tier then best score."""
    order = {"A": 0, "B": 1, "C": 2, "D": 3}
    picks = sorted(alerts or [],
                   key=lambda a: (order[_tier_of(a)], -(a.get("composite") or 0)))
    return picks[:config.PORTFOLIO_SLOTS]


def momentum_ok(symbols, weeks=None):
    """Which of these are above their price N weeks ago (the swept entry filter).

    The sweep in src/sweep.py found this single filter was worth more than any
    valuation threshold: buying names that were still falling cost far more than
    paying a little more for ones already turning up.
    """
    weeks = weeks or config.PORTFOLIO_MOM_WEEKS
    if not weeks or not symbols:
        return set(symbols or [])
    import yfinance as yf

    ok = set()
    for sym in symbols:
        if not sym:
            continue
        closes = []
        for ysym in exchange_tickers(sym):
            try:
                hist = yf.Ticker(ysym).history(period="1y", interval="1wk",
                                               auto_adjust=True)
            except Exception:  # noqa: BLE001
                continue
            if hist is None or not len(hist):
                continue
            try:
                vals = [float(c) for c in hist["Close"].tolist() if c == c]
            except Exception:  # noqa: BLE001
                continue
            if len(vals) > len(closes):
                closes = vals
            if len(closes) >= weeks + 2:
                break
        if len(closes) < weeks + 2:
            continue
        if closes[-1] > closes[-1 - weeks]:
            ok.add(sym)
    return ok


def update_week(alerts, ranked=None, run_date=None, prices=None, verbose=True):
    """Add this week's contribution, buy the week's picks, mark to market."""
    state = load_state()
    run_date = run_date or date.today().isoformat()
    if any(w.get("date") == run_date for w in state["weeks"]):
        return _revalue(state, prices, run_date, verbose)

    picks = _pick_names(alerts, ranked)
    note = ""
    if not alerts:
        note = "No research alert this week, so the new cash stays for the next signal."
    elif not picks:
        note = "No alert qualified for the paper buy list this week."
    if picks and config.PORTFOLIO_MOM_WEEKS:
        keep = momentum_ok([p.get("symbol") for p in picks])
        dropped = [p.get("symbol") for p in picks if p.get("symbol") not in keep]
        if dropped and verbose:
            print(f"Portfolio: no {config.PORTFOLIO_MOM_WEEKS}-week momentum in "
                  f"{', '.join(dropped)}; skipped")
        picks = [p for p in picks if p.get("symbol") in keep]
        if dropped and not picks:
            note = ("The paper buy rule skipped " + ", ".join(dropped) +
                    ": the price is not above its level " +
                    f"{config.PORTFOLIO_MOM_WEEKS} weeks ago.")
    needed = [p.get("symbol") for p in picks] + list(state["holdings"].keys())
    qty_map = prices if prices is not None else last_prices(needed)
    if verbose:
        print(f"Portfolio: +Rs{config.PORTFOLIO_WEEKLY} and {len(picks)} pick(s)")

    state["cash"] = float(state.get("cash") or 0.0) + config.PORTFOLIO_WEEKLY
    if state.get("start") is None:
        state["start"] = run_date

    deploy = min(state["cash"],
                 config.PORTFOLIO_WEEKLY * config.PORTFOLIO_DEPLOY_CAP)
    affordable = [p for p in picks if (qty_map.get(p.get("symbol")) or 0) > 0]
    if picks and not affordable:
        note = ("No fresh price was found for " +
                ", ".join(str(p.get("symbol")) for p in picks) + ", so no buy.")
    buys = []
    if affordable:
        per = deploy / len(affordable)
        if per < config.PORTFOLIO_MIN_TICKET:
            per = min(per, state["cash"])
        for p in affordable:
            sym = p.get("symbol")
            price = qty_map.get(sym)
            amount = min(per, state["cash"])
            if not sym or not price or amount < 1:
                continue
            qty = amount / price
            hold = state["holdings"].get(sym) or {
                "symbol": sym, "name": p.get("name") or sym,
                "qty": 0.0, "cost": 0.0, "first_buy": run_date}
            hold["qty"] = float(hold["qty"]) + qty
            hold["cost"] = float(hold["cost"]) + amount
            hold["last_price"] = price
            hold["last_price_date"] = run_date
            hold["last_buy"] = run_date
            hold["name"] = hold.get("name") or p.get("name") or sym
            state["holdings"][sym] = hold
            state["cash"] -= amount
            buys.append({"symbol": sym, "name": hold["name"], "price": _round(price),
                         "amount": round(amount), "qty": _round(qty, 3),
                         "score": _round(p.get("composite"), 1),
                         "tier": _tier_of(p)})

    state["weeks"].append({"date": run_date, "contribution": config.PORTFOLIO_WEEKLY,
                           "buys": buys, "spent": round(sum(b["amount"] for b in buys)),
                           "note": note})
    return _revalue(state, qty_map, run_date, verbose)


def _apply_stops(state, prices, run_date, verbose=True):
    """Sell any holding that has fallen PORTFOLIO_STOP_PCT below its peak close.

    Measured in state/experiments.json: without this the book kept every
    -70% position to the end.
    """
    stop = (config.PORTFOLIO_STOP_PCT or 0) / 100.0
    if not stop:
        return []
    sold = []
    for sym in list(state["holdings"]):
        h = state["holdings"][sym]
        price = prices.get(sym) or h.get("last_price")
        if not price:
            continue
        qty = float(h.get("qty") or 0)
        cost = float(h.get("cost") or 0)
        peak = max(float(h.get("peak") or 0.0), float(price),
                   cost / qty if qty else 0.0)
        h["peak"] = peak
        if peak > 0 and float(price) <= peak * (1.0 - stop):
            proceeds = qty * float(price)
            state["cash"] = float(state.get("cash") or 0.0) + proceeds
            rec = {"date": run_date, "symbol": sym, "price": _round(price),
                   "amount": round(proceeds),
                   "pnl_pct": _round(100.0 * (proceeds / cost - 1.0), 1) if cost else None}
            state.setdefault("sells", []).append(rec)
            sold.append(rec)
            del state["holdings"][sym]
    if sold and verbose:
        print("Portfolio: stop hit on " + ", ".join(s["symbol"] for s in sold))
    return sold


def _revalue(state, prices=None, run_date=None, verbose=True):
    """Mark holdings to the freshest close we have and append a curve point."""
    run_date = run_date or date.today().isoformat()
    prices = prices or {}
    _apply_stops(state, prices, run_date, verbose)
    value = 0.0
    for sym, hold in state["holdings"].items():
        price = prices.get(sym) or hold.get("last_price")
        if price:
            hold["last_price"] = price
            hold["last_price_date"] = run_date
        value += float(hold["qty"]) * float(price or 0)
    invested = sum(w["contribution"] for w in state["weeks"])
    point = {"date": run_date, "invested": round(invested),
             "value": round(value + float(state["cash"] or 0)),
             "cash": round(float(state["cash"] or 0)),
             "holdings_value": round(value),
             "n_holdings": len(state["holdings"])}
    history = [h for h in state["history"] if h["date"] != run_date]
    history.append(point)
    history.sort(key=lambda h: h["date"])
    state["history"] = history
    state["last_update"] = run_date
    save_state(state)
    if verbose:
        print(f"Portfolio: value Rs{point['value']:,} on Rs{point['invested']:,} invested")
    return state


def summary(state=None):
    """Live ledger numbers for the dashboard."""
    state = state or load_state()
    if not state.get("history"):
        return {"started": False, "weekly": config.PORTFOLIO_WEEKLY,
                "slots": config.PORTFOLIO_SLOTS}
    contributions = [(datetime.fromisoformat(w["date"]).date(), w["contribution"])
                     for w in state["weeks"]]
    last = state["history"][-1]
    holdings = []
    for sym, h in state["holdings"].items():
        last_price = float(h.get("last_price") or 0)
        cost = float(h.get("cost") or 0)
        val = float(h["qty"]) * last_price
        holdings.append({"symbol": sym, "name": h.get("name") or sym,
                         "qty": _round(h["qty"], 3), "cost": round(cost),
                         "price": _round(last_price), "value": round(val),
                         "pnl": round(val - cost),
                         "pnl_pct": _round(100.0 * (val / cost - 1.0), 1) if cost else None,
                         "first_buy": h.get("first_buy")})
    holdings.sort(key=lambda x: x["value"], reverse=True)
    stats = _stats(state["history"], contributions, last["value"])
    return {
        "started": True,
        "weekly": state.get("weekly") or config.PORTFOLIO_WEEKLY,
        "slots": config.PORTFOLIO_SLOTS,
        "start": state.get("start"),
        "weeks": len(state["weeks"]),
        "invested": last["invested"],
        "value": last["value"],
        "cash": last["cash"],
        "gain": last["value"] - last["invested"],
        "return_pct": _round(100.0 * (last["value"] / last["invested"] - 1.0), 1)
                      if last["invested"] else None,
        "xirr": stats.get("xirr"),
        "max_dd": stats.get("max_dd"),
        "holdings": holdings,
        "this_week": state["weeks"][-1] if state["weeks"] else {},
        "sells": (state.get("sells") or [])[-12:],
        "stop_pct": config.PORTFOLIO_STOP_PCT,
        "history": state["history"][-260:],
    }


# --------------------------------------------------------------------------- #
# backtest
# --------------------------------------------------------------------------- #
def _curves(prices, calendar):
    """{symbol: {iso_date: close}} forward-filled onto the calendar."""
    out = {}
    for sym, bars in prices.items():
        series = {}
        if not bars:
            out[sym] = series
            continue
        last = None
        j = 0
        for d in calendar:
            while j < len(bars) and bars[j][0] <= d:
                last = bars[j][1]
                j += 1
            if last is not None:
                series[d] = last
        out[sym] = series
    return out


def _bench_series(symbols, calendar):
    import yfinance as yf

    for sym in symbols:
        try:
            hist = yf.Ticker(sym).history(period="6y", interval="1wk", auto_adjust=True)
        except Exception:  # noqa: BLE001
            continue
        if hist is None or len(hist) < 20:
            continue
        bars = []
        for stamp, close in zip(hist.index, hist["Close"].tolist()):
            try:
                c = float(close)
            except (TypeError, ValueError):
                continue
            if c == c and c > 0:
                bars.append([stamp.date().isoformat(), c])
        if not bars:
            continue
        series = {}
        last = None
        j = 0
        for d in calendar:
            while j < len(bars) and bars[j][0] <= d:
                last = bars[j][1]
                j += 1
            if last is not None:
                series[d] = last
        if series:
            return sym, series
    return None, {}


def _run_backtest_v1(years=5, verbose=True, save=True):
    """Superseded by run_backtest() below; kept so the old numbers stay reproducible."""
    """Replay Rs 10,000/week over the point-in-time screen. Returns a report."""
    pit = load_pit()
    if not pit:
        raise SystemExit("No point-in-time fundamentals yet: "
                         "run `python -m src.portfolio --fetch` first.")
    priced = weekly_prices(sorted(pit), years=max(years, 6), verbose=verbose)
    symbols = [s for s in pit if priced.get(s)]
    calendar = sorted({bar[0] for s in symbols for bar in priced[s]})
    if not calendar:
        raise SystemExit("No price history returned for the backtest universe.")
    calendar = [d for d in calendar if d >= config.BACKTEST_START]
    if len(calendar) < 8:
        raise SystemExit("Price history is shorter than the fundamentals window.")

    closes = _curves({s: priced[s] for s in symbols}, calendar)
    basis = {}
    for sym in symbols:
        b = pit_basis(pit.get(sym))
        if b:
            basis[sym] = b
    if verbose:
        print(f"Backtest universe: {len(basis)} names with statements, "
              f"{len(calendar)} weeks from {calendar[0]} to {calendar[-1]}")

    bench_sym, bench = _bench_series([config.BACKTEST_BENCHMARK, "^NSEI"], calendar)

    weekly = config.PORTFOLIO_WEEKLY
    slots = config.BACKTEST_SLOTS
    cap = weekly * config.PORTFOLIO_DEPLOY_CAP
    cooldown = timedelta(weeks=config.PORTFOLIO_REBUY_WEEKS)
    weights = config.ERA_PROFILES.get(config.BUFFETT_ERA, config.ERA_PROFILES["modern"])

    cash = 0.0
    holdings = {}
    last_buy = {}
    history, bench_history, contributions, picks_log = [], [], [], []

    for d in calendar:
        d_obj = datetime.fromisoformat(d).date()
        cash += weekly
        contributions.append((d_obj, weekly))

        candidates = []
        for sym, rows in basis.items():
            price = closes.get(sym, {}).get(d)
            if not price:
                continue
            active = None
            for eff, q, g, base in rows:
                if eff <= d_obj:
                    active = (q, g, base)
                else:
                    break
            if not active:
                continue
            q, g, base = active
            pe = price / base["eps"] if base["eps"] > 0 else None
            pb = price / base["book_ps"] if base["book_ps"] > 0 else None
            mcap_cr = price * base["shares"] / config.CRORE
            if not (config.MIN_MCAP_CR <= mcap_cr <= config.MAX_MCAP_CR):
                continue
            if base["de"] is not None and base["de"] > config.MAX_DE_HARD:
                continue
            if pe is None or pe <= 0 or pe > config.PE_MAX:
                continue
            metrics = dict(base, pe=pe, pb=pb)
            v = valuation_score(metrics)
            if q < config.ALERT_MIN_QUALITY or v < config.ALERT_MIN_VALUATION:
                continue
            composite = _blend({"quality": q, "growth": g, "valuation": v}, weights)
            # The replay has no credibility/owner/governance/durability scores
            # (Yahoo archives no history for them), so it uses the same quality
            # and valuation gates with a slightly lower composite bar (65 vs 70).
            if composite < config.BACKTEST_MIN_COMPOSITE:
                continue
            if sym in last_buy and d_obj - last_buy[sym] < cooldown:
                continue
            candidates.append((composite, q, sym, price, pe, v))

        candidates.sort(reverse=True)
        picks = candidates[:slots]
        deploy = min(cash, cap)
        if picks:
            per = deploy / len(picks)
            if per >= config.PORTFOLIO_MIN_TICKET:
                for composite, q, sym, price, pe, v in picks:
                    amount = min(per, cash)
                    if amount < 1:
                        continue
                    qty = amount / price
                    hold = holdings.get(sym) or {"qty": 0.0, "cost": 0.0, "first": d,
                                                 "name": sym}
                    hold["qty"] += qty
                    hold["cost"] += amount
                    hold["last"] = price
                    holdings[sym] = hold
                    last_buy[sym] = d_obj
                    cash -= amount
                    picks_log.append({"date": d, "symbol": sym, "amount": round(amount),
                                      "price": round(price, 2), "pe": round(pe, 1),
                                      "score": round(composite, 1)})

        value = sum(h["qty"] * (closes.get(sym, {}).get(d) or h["last"])
                    for sym, h in holdings.items())
        history.append({"date": d, "invested": round(sum(a for _, a in contributions)),
                        "value": round(value + cash), "cash": round(cash),
                        "holdings_value": round(value), "n_holdings": len(holdings)})
        if bench:
            bench_history.append({"date": d, "value": round(bench.get(d, 0) or 0)})

    # benchmark: same weekly contributions, always fully invested in the index
    bench_curve = []
    if bench:
        units, invested = 0.0, 0
        for d in calendar:
            price = bench.get(d)
            invested += weekly
            if price:
                units += weekly / price
            bench_curve.append({"date": d, "invested": invested,
                                "value": round(units * (price or 0))})
        # replace the placeholder value curve with the real contributed one
        bench_history = [{"date": p["date"], "value": p["value"]} for p in bench_curve]

    full = _stats(history, contributions, history[-1]["value"], bench_history)

    def window(days):
        start = (datetime.fromisoformat(history[-1]["date"]).date()
                 - timedelta(days=days))
        cut = [h for h in history if datetime.fromisoformat(h["date"]).date() >= start]
        if len(cut) < 8:
            return None
        base = max(0.0, cut[0]["value"] - weekly)
        return _stats(cut, contributions, cut[-1]["value"], bench_history,
                      base_value=base)

    windows = {"full": full}
    for label, days in (("1y", 365), ("2y", 2 * 365), ("3y", 3 * 365), ("5y", 5 * 365)):
        blk = window(days)
        # Only show a window the statements can actually support; otherwise it
        # would just repeat the full replay under a misleading label.
        if blk and blk["start"] > full["start"]:
            windows[label] = blk

    # current book and the name-level winners / losers
    book = []
    for sym, h in holdings.items():
        last_price = closes.get(sym, {}).get(calendar[-1]) or h["last"]
        val = h["qty"] * last_price
        book.append({"symbol": sym, "qty": _round(h["qty"], 3),
                     "cost": round(h["cost"]), "price": _round(last_price),
                     "value": round(val),
                     "pnl_pct": _round(100.0 * (val / h["cost"] - 1.0), 1) if h["cost"] else None,
                     "first_buy": h["first"], "score": None})
    book.sort(key=lambda x: x["value"], reverse=True)

    yearly = {}
    for h in history:
        yearly[h["date"][:4]] = h
    year_rows = [{"year": y, "invested": p["invested"], "value": p["value"],
                  "return_pct": _round(100.0 * (p["value"] / p["invested"] - 1.0), 1)
                  if p["invested"] else None}
                 for y, p in sorted(yearly.items())]

    # how often the screen found anything at all
    weeks_with_buys = len({p["date"] for p in picks_log})
    report = {
        "as_of": history[-1]["date"],
        "universe": len(basis),
        "benchmark": bench_sym,
        "benchmark_curve": bench_curve[-260:],
        "windows": windows,
        "yearly": year_rows,
        "book": book[:12],
        "holdings": len(holdings),
        "buys": len(picks_log),
        "weeks": len(history),
        "weeks_with_buys": weeks_with_buys,
        "hit_rate": _round(100.0 * sum(1 for b in book if (b["pnl_pct"] or 0) > 0)
                           / len(book), 1) if book else None,
        "curve": history[-260:],
        "recent_picks": picks_log[-16:],
        "rules": {
            "weekly": weekly, "slots": slots,
            "deploy_cap": config.PORTFOLIO_DEPLOY_CAP,
            "rebuy_weeks": config.PORTFOLIO_REBUY_WEEKS,
            "min_quality": config.ALERT_MIN_QUALITY,
            "min_valuation": config.ALERT_MIN_VALUATION,
            "min_composite": config.BACKTEST_MIN_COMPOSITE,
        },
    }
    if save:
        tmp = BACKTEST_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=1, default=str)
        os.replace(tmp, BACKTEST_FILE)
        if verbose:
            print(f"wrote {BACKTEST_FILE}")
    return report


# --------------------------------------------------------------------------- #
# replay engine (shared with src/experiments.py)
# --------------------------------------------------------------------------- #
def _ctx(years=5, verbose=True, only=None):
    """Price curves, statement basis and benchmark, fetched and shaped once.

    `only` restricts the universe to a set of symbols (e.g. only small+micro or
    only Nifty 50 + Midcap 150) so each website tab gets its own track record.
    """
    pit = load_pit()
    if only is not None:
        keep = set(only)
        pit = {k: v for k, v in pit.items() if k in keep}
    if not pit:
        raise SystemExit("No point-in-time fundamentals yet: "
                         "run `python -m src.portfolio --fetch` first.")
    priced = weekly_prices(sorted(pit), years=max(years, 6), verbose=verbose)
    symbols = [s for s in pit if priced.get(s)]
    calendar = sorted({bar[0] for s in symbols for bar in priced[s]})
    calendar = [d for d in calendar if d >= config.BACKTEST_START]
    if len(calendar) < 8:
        raise SystemExit("No price history for the backtest.")
    closes = _curves({s: priced[s] for s in symbols}, calendar)
    basis = {}
    for sym in symbols:
        b = pit_basis(pit.get(sym))
        if b:
            basis[sym] = b
    bench_sym, bench = _bench_series([config.BACKTEST_BENCHMARK, "^NSEI"], calendar)
    if verbose:
        print(f"Backtest universe: {len(basis)} names with statements, "
              f"{len(calendar)} weeks from {calendar[0]} to {calendar[-1]}")
    return {"calendar": calendar, "closes": closes, "basis": basis,
            "bench": bench, "bench_sym": bench_sym}


def _bench_curve(ctx, weekly=None):
    """The index bought with the same Rs X a week, fully invested."""
    weekly = weekly or config.PORTFOLIO_WEEKLY
    units, invested, out = 0.0, 0, []
    for d in ctx["calendar"]:
        price = ctx["bench"].get(d)
        invested += weekly
        if price:
            units += weekly / price
        out.append({"date": d, "invested": invested,
                    "value": round(units * (price or 0))})
    return out


def _aligned(closes, calendar):
    return {sym: [closes.get(sym, {}).get(d) for d in calendar] for sym in closes}


def _default_params(**over):
    """The rule as it runs today: quality bar, trend entry, trailing stop."""
    p = {"slots": config.BACKTEST_SLOTS,
         "min_quality": config.BACKTEST_MIN_QUALITY,
         "min_valuation": config.BACKTEST_MIN_VALUATION,
         "min_composite": config.BACKTEST_MIN_COMPOSITE,
         "min_growth": 0.0, "min_earn_g": None,
         "ma_w": config.BACKTEST_TREND_WEEKS,
         "mom_w": config.BACKTEST_MOM_WEEKS, "mom_min": 0.0,
         "stop": (config.BACKTEST_STOP_PCT or 0) / 100.0,
         "regime_w": 0,
         "rebuy_weeks": config.PORTFOLIO_REBUY_WEEKS,
         "deploy_cap": config.PORTFOLIO_DEPLOY_CAP}
    p.update(over)
    return p


def _replay(ctx, params, bench_curve):
    """Run one rule set over the cached point-in-time data."""
    calendar = ctx["calendar"]
    basis = ctx["basis"]
    closes = ctx["closes"]
    bench = ctx["bench"]
    weekly = config.PORTFOLIO_WEEKLY

    slots = params.get("slots", config.BACKTEST_SLOTS)
    max_mcap = params.get("max_mcap_cr", config.MAX_MCAP_CR)
    min_q = params.get("min_quality", config.ALERT_MIN_QUALITY)
    min_v = params.get("min_valuation", config.ALERT_MIN_VALUATION)
    min_c = params.get("min_composite", config.BACKTEST_MIN_COMPOSITE)
    min_g = params.get("min_growth", 0.0) or 0.0
    min_earn_g = params.get("min_earn_g")
    ma_w = params.get("ma_w") or 0
    mom_w = params.get("mom_w") or 0
    mom_min = params.get("mom_min", 0.0)
    stop = params.get("stop") or 0.0
    regime_w = params.get("regime_w") or 0
    cap = weekly * params.get("deploy_cap", config.PORTFOLIO_DEPLOY_CAP)
    cooldown = timedelta(weeks=params.get("rebuy_weeks", config.PORTFOLIO_REBUY_WEEKS))
    weights = config.ERA_PROFILES.get(config.BUFFETT_ERA, config.ERA_PROFILES["modern"])

    aligned = _aligned(closes, calendar) if (ma_w or mom_w) else {}
    idx = {d: i for i, d in enumerate(calendar)}

    regime_ok = {}
    if regime_w:
        bvals = [bench.get(d) for d in calendar]
        for i, d in enumerate(calendar):
            w = [x for x in bvals[max(0, i - regime_w + 1):i + 1] if x]
            regime_ok[d] = bool(bvals[i] and w and bvals[i] >= sum(w) / len(w))

    def trend_ok(sym, d):
        i = idx[d]
        vals = aligned.get(sym)
        if not vals:
            return True
        if ma_w:
            w = [x for x in vals[max(0, i - ma_w + 1):i + 1] if x]
            if len(w) < max(4, ma_w // 2) or not vals[i]:
                return False
            if vals[i] < sum(w) / len(w):
                return False
        if mom_w and i >= mom_w:
            past = vals[i - mom_w]
            if past and vals[i] and (vals[i] / past - 1.0) * 100.0 < mom_min:
                return False
        return True

    cash = 0.0
    holdings = {}
    last_buy = {}
    history, contributions, picks_log, sells = [], [], [], []

    for d in calendar:
        d_obj = datetime.fromisoformat(d).date()
        cash += weekly
        contributions.append((d_obj, weekly))

        if stop:
            for sym in list(holdings):
                price = closes.get(sym, {}).get(d)
                h = holdings[sym]
                if not price:
                    continue
                h["peak"] = max(h.get("peak") or 0.0, price)
                if price <= h["peak"] * (1.0 - stop):
                    proceeds = h["qty"] * price
                    cash += proceeds
                    sells.append({"date": d, "symbol": sym, "price": round(price, 2),
                                  "pnl_pct": round(100.0 * (proceeds / h["cost"] - 1.0), 1)})
                    del holdings[sym]

        candidates = []
        if not regime_w or regime_ok.get(d):
            for sym, rows in basis.items():
                price = closes.get(sym, {}).get(d)
                if not price:
                    continue
                active = None
                for eff, q, g, base in rows:
                    if eff <= d_obj:
                        active = (q, g, base)
                    else:
                        break
                if not active:
                    continue
                q, g, base = active
                pe = price / base["eps"] if base["eps"] > 0 else None
                pb = price / base["book_ps"] if base["book_ps"] > 0 else None
                mcap_cr = price * base["shares"] / config.CRORE
                if not (config.MIN_MCAP_CR <= mcap_cr <= max_mcap):
                    continue
                if base["de"] is not None and base["de"] > config.MAX_DE_HARD:
                    continue
                if pe is None or pe <= 0 or pe > config.PE_MAX:
                    continue
                if q < min_q or g < min_g:
                    continue
                if min_earn_g is not None:
                    eg = base.get("earn_g")
                    if eg is None or eg < min_earn_g:
                        continue
                metrics = dict(base, pe=pe, pb=pb)
                v = valuation_score(metrics)
                if v < min_v:
                    continue
                composite = _blend({"quality": q, "growth": g, "valuation": v}, weights)
                if composite < min_c:
                    continue
                if sym in last_buy and d_obj - last_buy[sym] < cooldown:
                    continue
                if not trend_ok(sym, d):
                    continue
                candidates.append((composite, q, sym, price, pe, v))

        candidates.sort(reverse=True)
        picks = candidates[:slots]
        deploy = min(cash, cap)
        if picks:
            per = deploy / len(picks)
            if per >= config.PORTFOLIO_MIN_TICKET:
                for composite, q, sym, price, pe, v in picks:
                    amount = min(per, cash)
                    if amount < 1:
                        continue
                    qty = amount / price
                    hold = holdings.get(sym) or {"qty": 0.0, "cost": 0.0,
                                                 "first": d, "peak": 0.0}
                    hold["qty"] += qty
                    hold["cost"] += amount
                    hold["peak"] = max(hold.get("peak") or 0.0, price)
                    holdings[sym] = hold
                    last_buy[sym] = d_obj
                    cash -= amount
                    picks_log.append({"date": d, "symbol": sym, "amount": round(amount),
                                      "price": round(price, 2), "pe": round(pe, 1),
                                      "score": round(composite, 1)})

        value = sum(h["qty"] * (closes.get(sym, {}).get(d) or 0.0)
                    for sym, h in holdings.items())
        history.append({"date": d, "invested": round(sum(a for _, a in contributions)),
                        "value": round(value + cash), "cash": round(cash),
                        "holdings_value": round(value), "n_holdings": len(holdings)})

    full = _stats(history, contributions, history[-1]["value"], bench_curve)
    windows = {"full": full}
    last_d = datetime.fromisoformat(history[-1]["date"]).date()
    for label, days in (("1y", 365), ("2y", 730), ("3y", 3 * 365), ("5y", 5 * 365)):
        start = last_d - timedelta(days=days)
        cut = [h for h in history if datetime.fromisoformat(h["date"]).date() >= start]
        if len(cut) < 8:
            continue
        base_value = max(0.0, cut[0]["value"] - weekly)
        blk = _stats(cut, contributions, cut[-1]["value"], bench_curve,
                     base_value=base_value)
        if blk["start"] > full["start"]:
            windows[label] = blk

    book = []
    last_date = calendar[-1]
    for sym, h in holdings.items():
        price = closes.get(sym, {}).get(last_date) or 0.0
        val = h["qty"] * price
        book.append({"symbol": sym, "qty": _round(h["qty"], 3),
                     "cost": round(h["cost"]), "price": _round(price),
                     "value": round(val),
                     "pnl_pct": _round(100.0 * (val / h["cost"] - 1.0), 1) if h["cost"] else None,
                     "first_buy": h["first"]})
    book.sort(key=lambda x: x["value"], reverse=True)

    return {"windows": windows, "history": history, "picks_log": picks_log,
            "sells": sells, "book": book, "invested": history[-1]["invested"],
            "value": history[-1]["value"]}


def run_backtest(years=5, verbose=True, save=True, params=None):
    """Replay the Rs 10,000-a-week rule as it now runs. Returns a report."""
    ctx = _ctx(years=years, verbose=verbose)
    bench_curve = _bench_curve(ctx)
    p = _default_params(**(params or {}))
    r = _replay(ctx, p, bench_curve)

    # the rule as it stood before the fixes, for an honest side-by-side
    old = _replay(ctx, _default_params(min_quality=55.0, min_valuation=55.0,
                                      min_composite=65.0, ma_w=0, mom_w=0,
                                      stop=0.0), bench_curve)

    yearly = {}
    for h in r["history"]:
        yearly[h["date"][:4]] = h
    year_rows = [{"year": y, "invested": pt["invested"], "value": pt["value"],
                  "return_pct": _round(100.0 * (pt["value"] / pt["invested"] - 1.0), 1)
                  if pt["invested"] else None}
                 for y, pt in sorted(yearly.items())]

    weeks_with_buys = len({x["date"] for x in r["picks_log"]})
    book = r["book"]
    report = {
        "as_of": ctx["calendar"][-1],
        "universe": len(ctx["basis"]),
        "benchmark": ctx["bench_sym"],
        "benchmark_curve": bench_curve[-260:],
        "windows": r["windows"],
        "yearly": year_rows,
        "book": book[:12],
        "holdings": len(book),
        "buys": len(r["picks_log"]),
        # how many *different* companies were ever bought: the honest measure of
        # whether a result is a portfolio or a single lucky position
        "unique_names": len({x["symbol"] for x in r["picks_log"]}),
        "names": sorted({x["symbol"] for x in r["picks_log"]}),
        "weeks": len(r["history"]),
        "weeks_with_buys": weeks_with_buys,
        "hit_rate": _round(100.0 * sum(1 for b in book if (b["pnl_pct"] or 0) > 0)
                           / len(book), 1) if book else None,
        "curve": r["history"][-260:],
        "recent_picks": r["picks_log"][-16:],
        "sells": len(r["sells"]),
        "baseline": {"windows": old["windows"], "buys": len(old["picks_log"]),
                     "unique_names": len({x["symbol"] for x in old["picks_log"]}),
                     "sells": len(old["sells"]), "holdings": len(old["book"])},
        "rules": {
            "weekly": config.PORTFOLIO_WEEKLY, "slots": p["slots"],
            "deploy_cap": p["deploy_cap"], "rebuy_weeks": p["rebuy_weeks"],
            "min_quality": p["min_quality"],
            "min_valuation": p["min_valuation"],
            "min_composite": p["min_composite"],
            "trend_weeks": p["ma_w"],
            "mom_weeks": p["mom_w"],
            "stop_pct": round((p["stop"] or 0) * 100.0),
        },
    }
    if save:
        tmp = BACKTEST_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=1, default=str)
        os.replace(tmp, BACKTEST_FILE)
        if verbose:
            f = r["windows"]["full"]
            t = r["windows"].get("2y") or {}
            print(f"New rule: full {f['return_pct']}% (XIRR {f['xirr']}%) "
                  f"2y {t.get('return_pct')}% | buys {len(r['picks_log'])}, "
                  f"sells {len(r['sells'])}")
            b = old["windows"]["full"]
            print(f"Old rule: full {b['return_pct']}% | buys {len(old['picks_log'])}")
            print(f"wrote {BACKTEST_FILE}")
    return report


BUCKET_BACKTESTS = {
    "small": (os.path.join(config.STATE_DIR, "backtest_small.json"),
              "Smallcap 250 + Microcap 250"),
    "large": (os.path.join(config.STATE_DIR, "backtest_large.json"),
              "Nifty 50 + Midcap 150"),
}


def bucket_symbols():
    """Symbol sets for the two website track records."""
    from .universe import _read_nse_csv

    def _syms(name):
        return [r["symbol"] for r in _read_nse_csv(os.path.join(config.DATA_DIR, name))]

    small = list(dict.fromkeys(_syms("nifty_smallcap250.csv") + _syms("nifty_microcap250.csv")))
    large = list(dict.fromkeys(_syms("nifty50.csv") + _syms("nifty_midcap150.csv")))
    return {"small": small, "large": large}


def run_universe_backtest(key, years=5, verbose=True):
    """Replay the Rs 10,000-a-week rule on one symbol set and save it.

    `small` = Smallcap 250 + Microcap 250 (the gems tab).
    `large` = Nifty 50 + Midcap 150 (the large & mid tab).
    The large set lifts the small-cap market-cap ceiling, because index heavyweights
    sit above it. Same point-in-time statements, same weekly prices, same costs.
    """
    out_file, label = BUCKET_BACKTESTS[key]
    only = set(bucket_symbols()[key])
    missing = [s for s in sorted(only) if s not in load_pit()]
    if missing:
        if verbose:
            print(f"Fetching point-in-time statements for {len(missing)} new names ...")
        fetch_pit_fundamentals(symbols=missing, verbose=verbose)
    ctx = _ctx(years=years, verbose=verbose, only=only)
    bench_curve = _bench_curve(ctx)
    p = _default_params(max_mcap_cr=1_000_000.0)
    r = _replay(ctx, p, bench_curve)

    yearly = {}
    for h in r["history"]:
        yearly[h["date"][:4]] = h
    year_rows = [{"year": y, "invested": pt["invested"], "value": pt["value"],
                  "return_pct": _round(100.0 * (pt["value"] / pt["invested"] - 1.0), 1)
                  if pt["invested"] else None}
                 for y, pt in sorted(yearly.items())]
    report = {
        "key": key, "label": label, "as_of": ctx["calendar"][-1],
        "universe": len(ctx["basis"]), "benchmark": ctx["bench_sym"],
        "benchmark_curve": bench_curve[-260:], "windows": r["windows"],
        "yearly": year_rows, "book": r["book"][:12],
        "buys": len(r["picks_log"]), "sells": len(r["sells"]),
        "unique_names": len({x["symbol"] for x in r["picks_log"]}),
        "names": sorted({x["symbol"] for x in r["picks_log"]}),
        "weeks": len(r["history"]), "curve": r["history"][-260:],
        "recent_picks": r["picks_log"][-12:],
        "rules": {
            "weekly": config.PORTFOLIO_WEEKLY, "slots": p["slots"],
            "deploy_cap": p["deploy_cap"], "rebuy_weeks": p["rebuy_weeks"],
            "min_quality": p["min_quality"], "min_valuation": p["min_valuation"],
            "min_composite": p["min_composite"], "trend_weeks": p["ma_w"],
            "mom_weeks": p["mom_w"], "stop_pct": round((p["stop"] or 0) * 100.0),
        },
    }
    tmp = out_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(report, f, default=str)
    os.replace(tmp, out_file)
    if verbose:
        t = r["windows"].get("2y") or r["windows"].get("full") or {}
        print(f"{label}: {report['universe']} names with statements, buys {report['buys']}, "
              f"2y {t.get('return_pct')}% vs index {t.get('bench_return')}% -> {out_file}")
    return report


def load_bucket_backtests():
    out = {}
    for key, (path, _label) in BUCKET_BACKTESTS.items():
        try:
            with open(path, "r", encoding="utf-8") as f:
                out[key] = json.load(f)
        except Exception:  # noqa: BLE001
            out[key] = {}
    return out


def load_backtest():
    if not os.path.exists(BACKTEST_FILE):
        return {}
    try:
        with open(BACKTEST_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def dashboard_payload():
    """Everything the static dashboard needs, with no network calls."""
    return {"live": summary(), "backtest": load_backtest()}


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _latest_run_alerts():
    from . import site as site_mod

    runs = site_mod.load_runs()
    if not runs:
        return None, []
    run = runs[-1]
    return run, run.get("alerts") or []


def main(argv=None):
    import argparse

    p = argparse.ArgumentParser(description="Virtual Rs 10,000/week portfolio + backtest")
    p.add_argument("--history", action="store_true",
                   help="apply the latest run's alerts to the live ledger")
    p.add_argument("--fetch", action="store_true",
                   help="cache annual statements for the whole universe (slow, one time)")
    p.add_argument("--backtest", nargs="?", type=int, const=5, default=None,
                   help="replay the rule (default 5 years of price data)")
    p.add_argument("--all", action="store_true", help="ledger + backtest, no fetching")
    p.add_argument("--refresh-prices", action="store_true",
                   help="re-fetch the cached weekly price history up to today")
    p.add_argument("--tabs", action="store_true",
                   help="rebuild the small/micro and large/mid track records")
    args = p.parse_args(argv)

    if args.fetch:
        fetch_pit_fundamentals()
    if args.tabs:
        for key in ("small", "large"):
            run_universe_backtest(key)
    if args.refresh_prices:
        pit = load_pit()
        print(f"Refreshing weekly prices for {len(pit)} companies ...")
        weekly_prices(sorted(pit), years=6, refresh=True)
    if args.history or args.all:
        run, alerts = _latest_run_alerts()
        if not run:
            print("No reports yet - run `python -m src.main` first.")
        else:
            update_week(alerts, run.get("rows"), run_date=run["date"])
    if args.backtest is not None or args.all:
        report = run_backtest(years=args.backtest or 5)
        for key in ("1y", "3y", "full"):
            blk = report["windows"].get(key)
            if blk:
                print(f"{key:>4}: invested Rs{blk['invested']:,} -> "
                      f"Rs{blk['value']:,} ({blk['return_pct']}%, XIRR {blk['xirr']}%)")
    if not any(vars(args).values()):
        p.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
