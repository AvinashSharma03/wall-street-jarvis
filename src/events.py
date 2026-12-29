"""Upcoming company events for the website: results and dividend dates.

Yahoo Finance publishes a small calendar per ticker (next earnings date,
ex-dividend date, dividend pay date). Small caps often have no dates, so a
blank answer is normal. Dates are estimates from Yahoo: always check the
exchange filing before you act.

The fetch covers this week's alerts, the top ranked names and the momentum
watchlist. The result is cached in state/events.json and kept for the day, so
a manual site build does not need the network.

Run: python -m src.events [--refresh] [--limit 80]
"""
import json
import os
import time
import warnings
from datetime import date, datetime

import config

STATE_PATH = os.path.join(config.STATE_DIR, "events.json")


def _load():
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _iso(v):
    if not v:
        return None
    if isinstance(v, (list, tuple)):
        out = [_iso(x) for x in v if x]
        return sorted(set(out)) or None
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    s = str(v)[:10]
    return s if len(s) == 10 and s[4] == "-" else None


def targets(limit=80):
    """Symbols worth fetching: alerts, top ranked gems/mid/nifty, v3 watchlist."""
    syms = []
    try:
        try:
            import glob
            run_dirs = sorted(glob.glob(os.path.join(config.REPORTS_DIR, "*-*-*")))
            from .site import _parse_csv
            latest = run_dirs[-1] if run_dirs else None
            if latest:
                csv_path = os.path.join(latest, "report.csv")
                if os.path.exists(csv_path):
                    rows = sorted(_parse_csv(csv_path),
                                  key=lambda r: -(r.get("composite") or 0))
                    syms += [r["symbol"] for r in rows[:45] if r.get("symbol")]
                alerts_path = os.path.join(latest, "alerts.json")
                if os.path.exists(alerts_path):
                    for a in json.load(open(alerts_path, encoding="utf-8")):
                        if a.get("symbol"):
                            syms.append(a["symbol"])
        except Exception:
            pass
        try:
            from . import nifty50
            data = nifty50.load()
            rows = sorted(data.get("rows") or [], key=lambda r: -(r.get("composite") or 0))
            syms += [r["symbol"] for r in rows[:15] if r.get("symbol")]
        except Exception:
            pass
        try:
            from . import momentum
            m = momentum.load()
            for x in (m.get("picks") or [])[:10]:
                if x.get("symbol"):
                    syms.append(x["symbol"])
            for x in (m.get("momentum_watchlist") or [])[:10]:
                if isinstance(x, dict) and x.get("symbol"):
                    syms.append(x["symbol"])
        except Exception:
            pass
    except Exception:
        pass
    seen, out = set(), []
    for s in syms:
        s = str(s).strip().upper()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out[:limit]


def fetch(symbols=None, refresh=False, verbose=True, sleep=0.25):
    old = _load()
    today = date.today().isoformat()
    if old.get("fetched_at", "")[:10] == today and not refresh:
        if verbose:
            print(f"Events: today's file is already saved ({len(old.get('by_symbol') or {})} names).")
        return old
    syms = symbols or targets()
    if verbose:
        print(f"Events: fetching calendars for {len(syms)} names...")
    try:
        import yfinance as yf
    except Exception as exc:
        print(f"Events: yfinance not available ({exc}); keeping old file.")
        return old
    warnings.filterwarnings("ignore")
    by = dict(old.get("by_symbol") or {})
    got = 0
    for sym in syms:
        try:
            cal = yf.Ticker(sym + ".NS").calendar or {}
            if not isinstance(cal, dict):
                cal = {}
            rec = {"earnings": _iso(cal.get("Earnings Date")),
                   "ex_div": _iso(cal.get("Ex-Dividend Date")),
                   "div_date": _iso(cal.get("Dividend Date"))}
            rec = {k: v for k, v in rec.items() if v}
            if rec:
                by[sym] = rec
                got += 1
        except Exception:
            pass
        time.sleep(sleep)
    payload = {"fetched_at": datetime.now().astimezone().isoformat(timespec="seconds"),
               "source": "Yahoo Finance ticker calendar",
               "by_symbol": by}
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1)
    os.replace(tmp, STATE_PATH)
    if verbose:
        print(f"Events: {got} of {len(syms)} names had a date; saved {STATE_PATH}")
    return payload


def load():
    return _load()


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Fetch upcoming earnings and dividend dates")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--limit", type=int, default=80)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)
    fetch(symbols=targets(args.limit), refresh=args.refresh, verbose=not args.quiet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
