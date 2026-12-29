"""Static weekly dashboard: every run in reports/ compiled into one HTML page.

No server, no database, no build step. `python -m src.site` (or the end of a
normal weekly run) writes `site/index.html` with the data embedded, so the page
opens from a file, a USB stick, or any static host.

What it shows, and why:
  - this week's punch-card alerts, with the reason each one triggered;
  - market context (Nifty / smallcap / RBI headlines) for the week;
  - the full ranked scorecard, searchable and sortable;
  - a per-company drawer that explains every score, the owner tests, the
    management record and that company's own headlines, plus the questions to
    ask before buying;
  - the archive of past runs and each name's score history.
"""
import csv
import glob
import json
import os
import shutil
from datetime import date, datetime, timedelta

import config
from .report import COLUMNS
from .scoring import KEY_FIELDS, KEY_FIELD_LABELS
from . import news as news_mod

LABEL_TO_KEY = {label: key for key, label in COLUMNS}
TEXT_KEYS = {"symbol", "name", "industry", "tier"}


# ---------------------------------------------------------------------------
# Load runs
# ---------------------------------------------------------------------------
def _num(value):
    try:
        if value is None or value == "":
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_csv(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for raw in csv.DictReader(f):
            row = {}
            for label, value in raw.items():
                key = LABEL_TO_KEY.get(label)
                if not key:
                    continue
                if key in ("red_flags", "owner_flags"):
                    row[key] = [x.strip() for x in (value or "").split(";") if x.strip()]
                elif key in TEXT_KEYS:
                    row[key] = (value or "").strip() or None
                else:
                    row[key] = _num(value)
            row["missing_fields"] = [KEY_FIELD_LABELS.get(k, k) for k in KEY_FIELDS
                                     if row.get(k) is None]
            if row.get("symbol"):
                rows.append(row)
    return rows


def _load_alerts(run_dir, rows, run_date):
    path = os.path.join(run_dir, "alerts.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    # Older run: reconstruct from the cooldown state stamped that day.
    state_path = os.path.join(config.STATE_DIR, "alerts.json")
    try:
        with open(state_path, "r", encoding="utf-8") as f:
            state = json.load(f)
    except Exception:
        return []
    out = []
    for row in rows:
        stamp = (state.get(row["symbol"]) or {}).get("last_alert")
        if stamp == run_date:
            out.append({"symbol": row["symbol"], "name": row.get("name"),
                        "composite": row.get("composite"), "tier": None,
                        "alert_reason": _reason_from_row(row)})
    return out


def _reason_from_row(row):
    """Rebuild the trigger reason for runs that predate reports/<date>/alerts.json."""
    q, v = row.get("quality") or 0, row.get("valuation") or 0
    dd, own = row.get("drawdown"), row.get("owner")
    reasons = []
    if q >= config.ALERT_MIN_QUALITY and v >= config.ALERT_MIN_VALUATION:
        reasons.append("quality+valuation")
    if q >= config.DRAWDOWN_MIN_QUALITY and dd is not None and dd >= config.DRAWDOWN_PCT:
        reasons.append(f"{dd:.0f}% below 52w high")
    if (q >= config.WONDERFUL_MIN_QUALITY and own is not None
            and own >= config.WONDERFUL_MIN_OWNER
            and v >= config.WONDERFUL_MIN_VALUATION):
        reasons.append("wonderful business at a fair price")
    return ", ".join(reasons)


def load_runs():
    runs = []
    for run_dir in sorted(glob.glob(os.path.join(config.REPORTS_DIR, "*-*-*"))):
        csv_path = os.path.join(run_dir, "report.csv")
        if not os.path.exists(csv_path):
            continue
        rows = _parse_csv(csv_path)
        run_date = os.path.basename(run_dir)
        meta = {"date": run_date, "universe": None, "scored": len(rows),
                "deep": sum(1 for r in rows if r.get("roce_avg") is not None),
                "era": config.BUFFETT_ERA, "fetched": None}
        meta_path = os.path.join(run_dir, "meta.json")
        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    meta.update(json.load(f))
            except Exception:
                pass
        tech = {}
        tech_path = os.path.join(run_dir, "tech.json")
        if os.path.exists(tech_path):
            try:
                with open(tech_path, "r", encoding="utf-8") as f:
                    tech = json.load(f)
            except Exception:
                tech = {}
        explain = {}
        explain_path = os.path.join(run_dir, "explain.json")
        if os.path.exists(explain_path):
            try:
                with open(explain_path, "r", encoding="utf-8") as f:
                    explain = json.load(f)
            except Exception:
                explain = {}
        runs.append({"date": run_date, "dir": run_dir, "meta": meta,
                     "rows": rows, "alerts": _load_alerts(run_dir, rows, run_date),
                     "tech": tech, "explain": explain})
    return runs


def _history(runs):
    hist = {}
    for run in runs:
        for row in run["rows"]:
            if row.get("composite") is None:
                continue
            hist.setdefault(row["symbol"], []).append(
                [run["date"], row["composite"]])
    return hist


def _rank_history(runs, buckets):
    """symbol -> [[run_date, rank_inside_its_cap_group], ...] for every run kept
    in reports/. This is the record the page uses to say how far a name moved."""
    out = {}
    for run in runs:
        groups = {}
        for row in run["rows"]:
            if row.get("composite") is None:
                continue
            cap = buckets.get(row["symbol"]) or "other"
            groups.setdefault(cap, []).append(row)
        for rows in groups.values():
            rows.sort(key=lambda r: -(r.get("composite") or 0))
            for i, row in enumerate(rows, 1):
                out.setdefault(row["symbol"], []).append([run["date"], i])
    return out


def _rank_refs(run_dates, current, spans=(("w", 7, 4), ("m", 30, 12), ("y", 365, 30))):
    """Which past run stands for 'last week', 'last month', 'last year'.

    The run closest to (current - span) wins if it is within the tolerance in
    days. None means no run that old exists yet, so the column shows a dash.
    """
    cur = date.fromisoformat(current)
    dates = [date.fromisoformat(d) for d in run_dates if d != current]
    out = {}
    for key, days, tol in spans:
        target = cur - timedelta(days=days)
        best = None
        for d in dates:
            diff = abs((d - target).days)
            if diff > tol:
                continue
            if best is None or diff < best[0] or (diff == best[0] and d > best[1]):
                best = (diff, d)
        out[key] = best[1].isoformat() if best else None
    return out


CONSISTENT_DAYS = 90
CONSISTENT_MIN_RUNS = 4
CONSISTENT_MIN_SHARE = 0.75
CONSISTENT_TOP_Q = 0.10
CONSISTENT_TOP_FLOOR = 10
CONSISTENT_MAX_FRAC = 0.25


def _consistency(runs, buckets, current):
    """Star names that stayed near the top of their cap group across runs.

    Window: the runs kept in the last CONSISTENT_DAYS days. A name earns a star
    when it was scored in at least CONSISTENT_MIN_RUNS runs and in at least 75%
    of the runs in the window, ranked in the top tenth of its group (or its top
    10 names, whichever is wider) in at least 75% of those runs, and never left
    the top quarter of its group.
    """
    from math import ceil
    cur = date.fromisoformat(current)
    cutoff = cur - timedelta(days=CONSISTENT_DAYS)
    window = 0
    recs = {}
    for run in runs:
        d = date.fromisoformat(run["date"])
        if d < cutoff or d > cur:
            continue
        window += 1
        groups = {}
        for row in run["rows"]:
            if row.get("composite") is None:
                continue
            cap = buckets.get(row["symbol"]) or "other"
            groups.setdefault(cap, []).append(row)
        for rows in groups.values():
            n = len(rows)
            if n < 4:
                continue
            rows.sort(key=lambda r: -(r.get("composite") or 0))
            top_cut = max(CONSISTENT_TOP_FLOOR, ceil(n * CONSISTENT_TOP_Q))
            half_cut = max(1, ceil(n * CONSISTENT_MAX_FRAC))
            for i, row in enumerate(rows, 1):
                recs.setdefault(row["symbol"], []).append(
                    [run["date"], i, top_cut, half_cut, n])
    out = {}
    for sym, rs in recs.items():
        rs.sort()
        k = len(rs)
        top_n = sum(1 for r in rs if r[1] <= r[2])
        ok = (k >= CONSISTENT_MIN_RUNS and k >= CONSISTENT_MIN_SHARE * window
              and top_n >= CONSISTENT_MIN_SHARE * k
              and all(r[1] <= r[3] for r in rs))
        out[sym] = {
            "star": bool(ok),
            "runs": k,
            "window": window,
            "top": top_n,
            "first": rs[0][0],
            "last": rs[-1][0],
            "best": min(r[1] for r in rs),
            "worst": max(r[1] for r in rs),
            "group": rs[-1][4],
            "rank": rs[-1][1],
        }
    return out


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def _bucket_map():
    """symbol -> which index it came from, so the page can rank mid, small and micro
    caps separately instead of one mixed list."""
    from .universe import _read_nse_csv
    out = {}
    for name, key in (("nifty_midcap150.csv", "mid"),
                      ("nifty_smallcap250.csv", "small"),
                      ("nifty_microcap250.csv", "micro")):
        for row in _read_nse_csv(os.path.join(config.DATA_DIR, name)):
            out.setdefault(row["symbol"], key)
    return out


def _publish_artifacts(runs):
    """Copy each run's raw report next to the dashboard so the site is portable."""
    out_dir = os.path.join(config.SITE_DIR, "reports")
    os.makedirs(out_dir, exist_ok=True)
    from . import report as report_mod
    for run in runs:
        csv_src = os.path.join(run["dir"], "report.csv")
        if os.path.exists(csv_src):
            shutil.copyfile(csv_src, os.path.join(out_dir, run["date"] + ".csv"))
        # Rebuild the saved HTML from the CSV so each row carries an anchor
        # (reports/<date>.html#SYMBOL) for links from the weekly report.
        try:
            meta = dict(run["meta"])
            meta.setdefault("date", run["date"])
            meta.setdefault("universe", None)
            meta.setdefault("scored", len(run["rows"]))
            meta.setdefault("deep", None)
            meta.setdefault("fetched", None)
            report_mod.write_html(run["rows"], run["alerts"],
                                  os.path.join(out_dir, run["date"] + ".html"), meta)
        except Exception:
            html_src = os.path.join(run["dir"], "report.html")
            if os.path.exists(html_src):
                shutil.copyfile(html_src, os.path.join(out_dir, run["date"] + ".html"))


def _nifty50_payload():
    """Saved Nifty 50 large-cap screen (state/nifty50.json), or {} if absent."""
    try:
        from . import nifty50
        data = nifty50.load()
        for r in data.get("rows") or []:
            if "missing_fields" not in r:
                r["missing_fields"] = [KEY_FIELD_LABELS.get(k, k) for k in KEY_FIELDS
                                       if r.get(k) is None]
        return data
    except Exception:
        return {}


def _portfolio_payload():
    """Live paper ledger + backtest + rule experiments, read from state/."""
    try:
        from .portfolio import dashboard_payload
        payload = dashboard_payload()
    except Exception:
        return {}
    for key, name in (("experiments", "experiments.json"), ("sweep", "sweep.json")):
        try:
            path = os.path.join(config.STATE_DIR, name)
            with open(path, "r", encoding="utf-8") as f:
                payload[key] = json.load(f)
        except Exception:
            pass
    return payload


def _bucket_backtests_payload():
    """Two Rs 10,000-a-week track records: small+micro and large+mid."""
    try:
        from .portfolio import load_bucket_backtests
        return load_bucket_backtests()
    except Exception:
        return {}


def _momentum_payload():
    """Short-term momentum strategies + this-year backtest (state/momentum.json)."""
    try:
        from . import momentum
        return momentum.load()
    except Exception:
        return {}


def _replay_payload():
    """Realistic v3 check: next-day entry with costs (state/replay.json)."""
    try:
        with open(os.path.join(config.STATE_DIR, "replay.json"), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _predict_payload():
    """Daily prediction model output (state/predict.json)."""
    try:
        from . import predict
        return predict.load()
    except Exception:
        return {}


def _events_payload():
    """Upcoming results and dividend dates (state/events.json, src/events.py)."""
    try:
        from . import events
        return events.load()
    except Exception:
        return {}


def _walkforward_payload():
    """Walk-forward check of the backtest rule (state/walkforward.json)."""
    try:
        with open(os.path.join(config.STATE_DIR, "walkforward.json"), "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _research_payload(rows, tech, history, as_of, price_as_of, backtest):
    """Intrinsic value range, valuation reasons, labels, data reliability,
    sector scorecard and backtest metrics (src/research.py)."""
    try:
        from . import research
        return research.build(rows, tech, history, as_of, price_as_of, backtest)
    except Exception:
        return {}


def _inr(value):
    """Format a crore number in the Indian digit grouping (2,00,000)."""
    s = str(int(round(value)))
    if len(s) <= 3:
        return s
    last3, rest = s[-3:], s[:-3]
    groups = []
    while len(rest) > 2:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.insert(0, rest)
    return ",".join(groups) + "," + last3


def _lens_weights(name):
    w = config.ERA_PROFILES[name]
    order = ["quality", "growth", "valuation", "durability", "owner"]
    return ", ".join("%s %d%%" % (k, round(w[k] * 100)) for k in order if k in w)


def _methodology_tokens():
    """Fill the method page numbers at build time so the static HTML is complete."""
    labels = ", ".join(KEY_FIELD_LABELS[k].lower() for k in KEY_FIELDS)
    return {
        "__MCAP_MIN__": "%s" % (_inr(config.MIN_MCAP_CR) if config.MIN_MCAP_CR >= 100 else config.MIN_MCAP_CR),
        "__MCAP_MAX__": _inr(config.MAX_MCAP_CR),
        "__MAX_DE__": "%g" % config.MAX_DE_HARD,
        "__MIN_COVER__": "60",
        "__KEY_FIELDS__": labels,
        "__MIN_Q__": "%d" % round(config.ALERT_MIN_QUALITY),
        "__MIN_V__": "%d" % round(config.ALERT_MIN_VALUATION),
        "__MIN_C__": "%d" % round(config.ALERT_MIN_COMPOSITE),
        "__MIN_CRED__": "%d" % round(config.ALERT_MIN_CREDIBILITY),
        "__MIN_OWNER__": "%d" % round(config.ALERT_MIN_OWNER),
        "__MIN_PROM__": "%d" % round(config.MIN_PROMOTER_HOLDING),
        "__PLEDGE_MAX__": "%d" % round(config.PLEDGE_MAX),
        "__MAX_ALERTS__": "%d" % config.MAX_ALERTS_PER_RUN,
        "__COOLDOWN__": "%d" % config.ALERT_COOLDOWN_DAYS,
        "__DD_PCT__": "%d" % round(config.DRAWDOWN_PCT),
        "__DD_Q__": "%d" % round(config.DRAWDOWN_MIN_QUALITY),
        "__W_Q__": "%d" % round(config.WONDERFUL_MIN_QUALITY),
        "__W_OWN__": "%d" % round(config.WONDERFUL_MIN_OWNER),
        "__W_V__": "%d" % round(config.WONDERFUL_MIN_VALUATION),
        "__W_C__": "%d" % round(config.WONDERFUL_MIN_COMPOSITE),
        "__GOV_W__": "%d" % round(config.GOV_WEIGHT * 100),
        "__W_MODERN__": _lens_weights(config.BUFFETT_ERA),
        "__W_GRAHAM__": _lens_weights("graham"),
        "__W_FRANCHISE__": _lens_weights("franchise"),
        "__TIER_A__": "%d" % round(config.CONVICTION_A),
        "__TIER_B__": "%d" % round(config.CONVICTION_B),
        "__TIER_C__": "%d" % round(config.CONVICTION_D),
    }


def build(rows=None, alerts=None, meta=None, news=None, tech=None):
    runs = load_runs()
    if not runs:
        raise SystemExit("No reports found in reports/ — run `python -m src.main` first.")

    latest = runs[-1]
    latest_rows = rows if rows is not None else latest["rows"]
    latest_alerts = alerts if alerts is not None else latest["alerts"]
    latest_meta = meta or latest["meta"]
    news = news or news_mod.load_cached()
    tech = tech if tech is not None else (latest.get("tech") or {})

    by_sym = {r["symbol"]: r for r in latest_rows}
    alert_cards = []
    for a in latest_alerts:
        sym = a.get("symbol")
        row = by_sym.get(sym) or {}
        card = dict(row)
        card.update({"symbol": sym,
                     "name": a.get("name") or row.get("name"),
                     "tier": a.get("tier") or row.get("tier"),
                     "alert_reason": a.get("alert_reason") or ""})
        i = row.get("composite")
        if card.get("tier") is None and i is not None:
            card["tier"] = ("A" if i >= config.CONVICTION_A else
                            "B" if i >= config.CONVICTION_B else
                            "C" if i >= config.CONVICTION_D else "D")
        alert_cards.append(card)
    alert_cards.sort(key=lambda c: c.get("composite") or 0, reverse=True)

    buckets = _bucket_map()
    predict_payload = _predict_payload()
    momentum_payload = _momentum_payload()
    price_as_of = (predict_payload.get("as_of") or momentum_payload.get("as_of")
                   or latest_meta.get("date"))
    built_at = datetime.now().astimezone().isoformat(timespec="seconds")
    backtests = _bucket_backtests_payload()
    research_payload = _research_payload(
        latest_rows, tech, _history(runs), latest_meta.get("date"), price_as_of,
        (backtests or {}).get("small") or _portfolio_payload().get("backtest"))
    try:
        if backtests and backtests.get("large"):
            from . import research as _research_mod
            research_payload["backtest_large"] = _research_mod.backtest_metrics(backtests["large"])
    except Exception:
        pass
    data = {
        "as_of": latest_meta.get("date"),
        "price_as_of": price_as_of,
        "built_at": built_at,
        "lens": latest_meta.get("era") or config.BUFFETT_ERA,
        "universe": latest_meta.get("universe"),
        "scored": latest_meta.get("scored"),
        "deep": latest_meta.get("deep"),
        "fetched": latest_meta.get("fetched"),
        "tier_a": config.CONVICTION_A,
        "tier_b": config.CONVICTION_B,
        "tier_c": config.CONVICTION_D,
        "min_quality": config.ALERT_MIN_QUALITY,
        "min_valuation": config.ALERT_MIN_VALUATION,
        "min_composite": config.ALERT_MIN_COMPOSITE,
        "alerts": alert_cards,
        "rows": latest_rows,
        "buckets": buckets,
        "ranks": _rank_history(runs, buckets),
        "rank_refs": _rank_refs([r["date"] for r in runs], latest_meta.get("date")),
        "consistent": _consistency(runs, buckets, latest_meta.get("date")),
        "consistency_rule": {"days": CONSISTENT_DAYS, "min_runs": CONSISTENT_MIN_RUNS,
                             "min_share": CONSISTENT_MIN_SHARE, "top_q": CONSISTENT_TOP_Q,
                             "top_floor": CONSISTENT_TOP_FLOOR,
                             "max_frac": CONSISTENT_MAX_FRAC},
        "explain": (latest.get("explain") or {}),
        "explain_source": "reports/%s/explain.json" % latest_meta.get("date"),
        "history": _history(runs),
        "news": {"market": news.get("market") or [],
                 "companies": news.get("companies") or {},
                 "as_of": news.get("as_of") or latest_meta.get("date")},
        "tech": tech,
        "tech_band": config.TECH_PE_BAND,
        "portfolio": _portfolio_payload(),
        "backtests": backtests,
        "research": research_payload,
        "events": _events_payload(),
        "walkforward": _walkforward_payload(),
        "momentum": momentum_payload,
        "predict": predict_payload,
        "replay": _replay_payload(),
        "nifty50": _nifty50_payload(),
        "runs": [{"date": r["date"], "scored": r["meta"].get("scored"),
                  "deep": r["meta"].get("deep"),
                  "alerts": len(r["alerts"]),
                  "top": [[x["symbol"], x.get("composite")]
                          for x in sorted(r["rows"], key=lambda x: x.get("composite") or 0,
                                          reverse=True)[:5]]}
                 for r in runs],
        "min_credibility": config.ALERT_MIN_CREDIBILITY,
        "min_owner": config.ALERT_MIN_OWNER,
        "min_promoter": config.MIN_PROMOTER_HOLDING,
        "risk_free": config.RISK_FREE_RATE,
    }

    _publish_artifacts(runs)

    payload = json.dumps(data, ensure_ascii=False, default=str).replace("</", "<\\/")
    doc = TEMPLATE.replace("/*__DATA__*/", payload)
    for key, value in _methodology_tokens().items():
        doc = doc.replace(key, value)
    os.makedirs(config.SITE_DIR, exist_ok=True)
    path = os.path.join(config.SITE_DIR, "index.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    from . import favicon
    favicon.write_assets()
    from . import weekly_report
    weekly_report.build()
    from . import archive
    archive.build(predict=predict_payload, momentum=momentum_payload)
    return path


# ---------------------------------------------------------------------------
# Template (self-contained: inline CSS + JS, no external requests)
# ---------------------------------------------------------------------------
from .site_template import TEMPLATE  # noqa: E402


def main():
    path = build()
    print(f"Dashboard: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
