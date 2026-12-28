"""Weekly orchestrator for the Buffett-style Indian small/micro-cap finder.

Usage:
  python -m src.main                 # full weekly run
  python -m src.main --limit 20      # quick test on first 20 names
  python -m src.main --refresh       # ignore today's cache
  python -m src.main --no-deep       # skip multi-year deep analysis
  python -m src.main --dry-run       # no email/telegram, just print + files
"""
import argparse
import os
import sys
import time
from datetime import date

import config
from . import report
from .alerts import pre_alert_pool, rank, select_alerts
from .data import fetch_deep_batch, fetch_snapshot
from .governance import fetch_many as fetch_governance
from .notify import notify_all, render_alert_text
from .scoring import score_company
from .universe import load_universe


def run(limit=None, refresh=False, no_deep=False, dry_run=False, era=None):
    t0 = time.time()
    era = (era or config.BUFFETT_ERA).lower()
    if era not in config.ERA_PROFILES:
        print(f"[warn] unknown era '{era}', using modern")
        era = "modern"
    print(f"=== Buffett small-cap run {date.today().isoformat()} (lens: {era}) ===")

    universe = load_universe()
    print(f"Universe: {len(universe)} companies")
    symbols = [u["symbol"] for u in universe]

    print("Fetching fundamentals ...")
    snaps = fetch_snapshot(symbols, refresh=refresh, limit=limit)
    fetched_secs = round(time.time() - t0, 1)

    # Stage 1: quick score
    quick_rows = []
    for u in universe:
        sym = u["symbol"]
        info = dict(snaps.get(sym) or {})
        if not info:
            continue
        info["symbol"] = sym
        quick_rows.append(score_company(info, era=era))

    print(f"Scored {len(quick_rows)} companies from live data")
    if not quick_rows:
        # A failed bulk fetch must never look like "nothing to buy": no report,
        # no alert, and above all no quiet Rs 10,000 contribution to the ledger.
        raise SystemExit("No live data came back for any ticker (Yahoo may have "
                         "rate-limited the bulk fetch). Nothing was written and "
                         "the paper ledger is untouched - run again shortly.")

    # Stage 2: deep + forensics on shortlist AND every pre-alert candidate
    deep_map = {}
    if not no_deep and quick_rows:
        shortlist = rank(quick_rows, top=config.DEEP_SHORTLIST)
        names = [r["symbol"] for r in shortlist]
        pool = [r["symbol"] for r in pre_alert_pool(quick_rows)]
        # de-dup, shortlist first
        names = list(dict.fromkeys(names + pool))
        print(f"Deep-analysing + credibility-checking {len(names)} names ...")
        deep_map = fetch_deep_batch(names)

    # Stage 3: governance enrichment (promoter holding / pledged) for the shortlist
    gov_map = {}
    if config.ENABLE_GOVERNANCE and deep_map:
        gnames = list(deep_map.keys())
        print(f"Enriching governance for {len(gnames)} names (screener.in) ...")
        gov_map = fetch_governance(gnames)

    final_rows = []
    for r in quick_rows:
        sym = r["symbol"]
        deep = deep_map.get(sym)
        gov = gov_map.get(sym)
        if deep or gov:
            info = dict(snaps.get(sym) or {})
            info["symbol"] = sym
            final_rows.append(score_company(info, deep=deep, gov=gov, era=era))
        else:
            final_rows.append(r)

    ranked = rank(final_rows)
    alerts = select_alerts(ranked)

    # Technical read + past-scenario study for the names you would actually
    # look at: today's alerts and the top of the ranked list.
    tech_map = {}
    if config.ENABLE_TECHNICAL:
        from .technical import build_map as build_technical
        watch = [a.get("symbol") for a in alerts]
        watch += [r.get("symbol") for r in ranked[:config.TECH_SYMBOLS]]
        by_sym = {r.get("symbol"): r for r in ranked}
        items = [(s, by_sym.get(s) or {}, deep_map.get(s) or {})
                 for s in dict.fromkeys([x for x in watch if x])]
        if items:
            print(f"Technical + past-scenario analysis for {len(items)} names ...")
            tech_map = build_technical(items)

    csv_path, html_path = report.make_paths()
    report.write_csv(ranked, csv_path)
    meta = {
        "date": date.today().isoformat(),
        "universe": len(universe),
        "scored": len(ranked),
        "deep": len(deep_map),
        "fetched": fetched_secs,
        "era": era,
    }
    report.write_html(ranked, alerts, html_path, meta)
    report.write_run_meta(os.path.dirname(html_path), meta, alerts, tech_map)

    # The website explains every score parameter by parameter: the points each
    # metric earned, the blend arithmetic and every gate. Saved next to the run.
    from . import explain as explain_mod
    explain_mod.write(ranked, os.path.dirname(html_path), as_of=date.today().isoformat())

    # News + the weekly web dashboard: one self-contained page, so the scheduled
    # run refreshes what you actually read, not just a CSV nobody opens.
    news_data = {}
    if config.ENABLE_NEWS:
        from .news import fetch as fetch_news
        watch = ([a.get("symbol") for a in alerts]
                 + [r.get("symbol") for r in ranked[:config.NEWS_SYMBOLS]])
        names = {}
        for sym in dict.fromkeys([s for s in watch if s]):
            row = next((r for r in ranked if r.get("symbol") == sym), {})
            names[sym] = row.get("name") or sym
        if names:
            print(f"Fetching news for {len(names)} names + market ...")
            news_data = fetch_news(names)

    # Virtual portfolio: Rs 10,000 into this week's alerts, marked to market, so
    # the dashboard shows a paper book compounding week by week.
    if getattr(config, "PORTFOLIO_WEEKLY", 0) > 0:
        from .portfolio import update_week
        try:
            update_week(alerts, ranked, run_date=date.today().isoformat())
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] portfolio update skipped: {type(exc).__name__}: {exc}")

    if getattr(config, "NIFTY50_ENABLED", False):
        try:
            from .nifty50 import refresh as refresh_nifty50
            n50 = refresh_nifty50()
            print(f"Nifty 50 screen: {n50.get('count', 0)} companies scored")
        except Exception as exc:  # noqa: BLE001 - keep the weekly run alive
            print(f"[warn] Nifty 50 screen not refreshed: {type(exc).__name__}: {exc}")

    if getattr(config, "MOMENTUM_ENABLED", False):
        try:
            from .momentum import refresh as refresh_momentum
            mo = refresh_momentum()
            print(f"Momentum lab: {len(mo.get('strategies', []))} strategies, "
                  f"best {mo.get('best')}")
        except Exception as exc:  # noqa: BLE001 - keep the weekly run alive
            print(f"[warn] Momentum lab not refreshed: {type(exc).__name__}: {exc}")

    if getattr(config, "PREDICT_ENABLED", False):
        try:
            from .predict import refresh as refresh_predict
            pr = refresh_predict(refresh_data=False)
            print(f"Prediction model: {len(pr.get('picks', []))} picks for {pr.get('as_of')}")
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] Prediction model not refreshed: {type(exc).__name__}: {exc}")

    if getattr(config, "PREDICT_ENABLED", False):
        try:
            from . import replay as replay_mod
            rp = replay_mod.run(verbose=False)
            print(f"Realistic v3 check: saved as of {rp.get('as_of')}")
        except Exception as exc:  # noqa: BLE001 - keep the weekly run alive
            print(f"[warn] Realistic v3 check not refreshed: {type(exc).__name__}: {exc}")

    site_path = ""
    if config.BUILD_SITE:
        from . import site
        site_path = site.build(tech=tech_map)

    # Console summary
    print("\n--- Top 15 by Buffett-style score ---")
    for i, r in enumerate(ranked[:15], 1):
        print(f"{i:2}. {r['symbol']:<14} score {r['composite']:<5} Q{r['quality']:<5} "
              f"V{r['valuation']:<5} O{r.get('owner')} ret:{r.get('retained_return')} "
              f"mcap {r.get('mcap_cr', 0):.0f}Cr PE {r.get('pe')} "
              f"ROE {r.get('roe')}% D/E {r.get('de')}")

    print(f"\n--- Alerts ({len(alerts)}) ---")
    if alerts:
        print(render_alert_text(alerts))
    else:
        print("No new interesting valuations this run.")

    print(f"\nCSV : {csv_path}")
    print(f"HTML: {html_path}")
    if site_path:
        print(f"Site: {site_path}   (open in a browser; rebuilt every run)")

    # Notify
    if alerts and not dry_run:
        subject = f"[SmallCap] {len(alerts)} Buffett-style interesting valuation(s) — {date.today().isoformat()}"
        text_body = ("Interesting valuations found this week:\n\n"
                     + render_alert_text(alerts, news_data)
                     + f"\n\nFull report: {html_path}"
                     + (f"\nDashboard: {site_path}" if site_path else ""))
        with open(html_path, "r", encoding="utf-8") as f:
            html_body = f.read()
        results = notify_all(alerts, html_body, text_body, subject)
        for channel, (ok, msg) in results.items():
            print(f"notify[{channel}]: {'OK' if ok else 'skipped/failed'} — {msg}")

    print(f"\nDone in {round(time.time() - t0, 1)}s")
    return 0


def main():
    p = argparse.ArgumentParser(description="Buffett-style Indian small/micro-cap finder")
    p.add_argument("--limit", type=int, default=None, help="only fetch first N new tickers (testing)")
    p.add_argument("--refresh", action="store_true", help="ignore today's cache")
    p.add_argument("--no-deep", action="store_true", help="skip multi-year deep analysis")
    p.add_argument("--dry-run", action="store_true", help="no notifications, just report")
    p.add_argument("--era", choices=sorted(config.ERA_PROFILES), default=None,
                   help="which Buffett lens to weight the composite with")
    args = p.parse_args()
    return run(limit=args.limit, refresh=args.refresh, no_deep=args.no_deep,
               dry_run=args.dry_run, era=args.era)


if __name__ == "__main__":
    sys.exit(main())
