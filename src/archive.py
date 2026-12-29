"""Archive page and saved pick snapshots.

Writes `site/archive.html`: every weekly report from reports/ (links to the raw
file and the weekly page), every weekly alert with its return since the alert,
the full daily-prediction call log with day-by-day history, and saved snapshots
of the daily prediction watchlist and momentum pick lists with their returns.

Also keeps `state/pick_history.json`, so today's tip lists stay available after
the next run replaces them. Old calls are kept forever in
`state/predict_calls.json`; weekly alerts come from `reports/<date>/alerts.json`.
"""
import json
import os
from datetime import datetime

import config

HISTORY_PATH = os.path.join(config.STATE_DIR, "pick_history.json")


def _load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return default


def _latest_prices():
    """symbol -> [close, date] from the latest daily price cache bars."""
    raw = _load_json(os.path.join(config.CACHE_DIR, "prices_daily.json"), {})
    out = {}
    for sym, bars in (raw.get("data") or {}).items():
        if not bars:
            continue
        last = bars[-1]
        try:
            out[sym] = [float(last[1]), str(last[0])]
        except (TypeError, ValueError, IndexError):
            pass
    return out


def _return_since(price, now):
    if price in (None, 0) or now is None:
        return None
    return round(100.0 * (now / float(price) - 1.0), 2)


def record_snapshots(predict=None, momentum=None):
    """Keep one snapshot per price date of the watchlist and momentum picks."""
    hist = _load_json(HISTORY_PATH, {"version": 1, "predict": [], "momentum": []})
    hist.setdefault("predict", [])
    hist.setdefault("momentum", [])
    if predict and predict.get("as_of") and predict.get("picks"):
        entry = {
            "as_of": predict["as_of"],
            "picked_at": predict.get("picked_at"),
            "picks": [
                {"symbol": p.get("symbol"), "name": p.get("name"),
                 "price": p.get("price"), "dh": p.get("dh"),
                 "call_today": bool(p.get("call_today"))}
                for p in predict["picks"]
            ],
        }
        hist["predict"] = [x for x in hist["predict"] if x.get("as_of") != entry["as_of"]]
        hist["predict"].append(entry)
        hist["predict"].sort(key=lambda x: x.get("as_of") or "")
    if momentum and momentum.get("as_of") and momentum.get("strategies"):
        entry = {
            "as_of": momentum["as_of"],
            "strategies": [
                {"id": s.get("id"), "name": s.get("name") or s.get("short"),
                 "picks": [
                     {"symbol": p.get("symbol"), "name": p.get("name"),
                      "price": p.get("price"), "hold_days": p.get("hold_days"),
                      "stop_pct": p.get("stop_pct"), "stop": p.get("stop")}
                     for p in (s.get("picks") or [])
                 ]}
                for s in momentum["strategies"] if s.get("picks")
            ],
        }
        hist["momentum"] = [x for x in hist["momentum"] if x.get("as_of") != entry["as_of"]]
        hist["momentum"].append(entry)
        hist["momentum"].sort(key=lambda x: x.get("as_of") or "")
    tmp = HISTORY_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(hist, f, separators=(",", ":"), ensure_ascii=False, default=str)
    os.replace(tmp, HISTORY_PATH)
    return hist


def _calls_summary(calls):
    closed = [c for c in calls if c.get("status") == "closed"]
    opened = [c for c in calls if c.get("status") != "closed"]
    rets = [float(c.get("ret_pct") or 0.0) for c in closed]
    all_rets = [float(c.get("ret_pct") or 0.0) for c in calls]
    reasons = [(c.get("exit_reason") or "").lower() for c in closed]
    return {
        "total": len(calls), "open": len(opened), "closed": len(closed),
        "target_hits": sum(1 for r in reasons if r.startswith("target")),
        "stop_hits": sum(1 for r in reasons if "stop" in r),
        "cap_hits": sum(1 for r in reasons if "cap" in r),
        "closed_win_pct": round(100.0 * sum(1 for r in rets if r > 0) / len(rets), 1) if rets else None,
        "closed_avg_pct": round(sum(rets) / len(rets), 2) if rets else None,
        "open_avg_pct": round(sum(float(c.get("ret_pct") or 0.0) for c in opened) / len(opened), 2) if opened else None,
        "all_avg_pct": round(sum(all_rets) / len(all_rets), 2) if all_rets else None,
        "best_pct": round(max(rets), 1) if rets else None,
        "worst_pct": round(min(rets), 1) if rets else None,
        "first_tip_date": min((c.get("tip_date") or "" for c in calls), default=None),
    }


def _weekly_data(runs, latest_prices):
    out = []
    for run in runs:
        date = run["date"]
        by_sym = {r.get("symbol"): r for r in run["rows"]}
        alerts = []
        for a in run.get("alerts") or []:
            sym = a.get("symbol")
            row = by_sym.get(sym) or {}
            then = row.get("price")
            now = (latest_prices.get(sym) or [None])[0]
            if now is None:
                now = then
            alerts.append({
                "symbol": sym, "name": a.get("name") or row.get("name") or sym,
                "tier": a.get("tier") or row.get("tier"),
                "composite": a.get("composite") if a.get("composite") is not None else row.get("composite"),
                "reason": a.get("alert_reason") or "",
                "price": round(float(then), 2) if then is not None else None,
                "now": round(float(now), 2) if now is not None else None,
                "ret_pct": _return_since(then, now),
            })
        meta = run.get("meta") or {}
        out.append({
            "date": date, "scored": meta.get("scored"), "deep": meta.get("deep"),
            "alerts_count": len(alerts), "alerts": alerts,
            "report": "reports/%s.html" % date,
            "weekly": "weekly.html?week=%s" % date,
        })
    return out


def _saved_lists(hist, latest_prices):
    predict_lists = []
    for entry in sorted(hist.get("predict") or [], key=lambda x: x.get("as_of") or "", reverse=True):
        picks = []
        for p in entry.get("picks") or []:
            sym = p.get("symbol")
            now = (latest_prices.get(sym) or [None])[0]
            picks.append({**p, "now": round(now, 2) if now is not None else None,
                          "ret_pct": _return_since(p.get("price"), now)})
        predict_lists.append({"as_of": entry.get("as_of"), "picked_at": entry.get("picked_at"),
                              "picks": picks})
    momentum_lists = []
    for entry in sorted(hist.get("momentum") or [], key=lambda x: x.get("as_of") or "", reverse=True):
        strategies = []
        for s in entry.get("strategies") or []:
            picks = []
            for p in s.get("picks") or []:
                sym = p.get("symbol")
                now = (latest_prices.get(sym) or [None])[0]
                picks.append({**p, "now": round(now, 2) if now is not None else None,
                              "ret_pct": _return_since(p.get("price"), now)})
            strategies.append({"id": s.get("id"), "name": s.get("name"), "picks": picks})
        momentum_lists.append({"as_of": entry.get("as_of"), "strategies": strategies})
    return predict_lists, momentum_lists


def payload(predict=None, momentum=None):
    from . import site as site_mod
    if predict is None:
        from . import predict as predict_mod
        predict = predict_mod.load()
    if momentum is None:
        from . import momentum as momentum_mod
        momentum = momentum_mod.load()
    runs = site_mod.load_runs()
    if not runs:
        raise SystemExit("No reports found in reports/ — run `python -m src.main` first.")
    hist = record_snapshots(predict, momentum)
    latest_prices = _latest_prices()
    calls = list(((predict.get("calls") or {}).get("list")) or [])
    for c in calls:
        if not c.get("history"):
            c["history"] = [[c.get("entry_date") or c.get("tip_date"),
                             c.get("entry_price"), 0.0]]
    predict_lists, momentum_lists = _saved_lists(hist, latest_prices)
    now = datetime.now().astimezone()
    price_as_of = (predict.get("as_of") or momentum.get("as_of") or runs[-1]["date"])
    return {
        "as_of": runs[-1]["date"],
        "price_as_of": price_as_of,
        "built_at": now.isoformat(timespec="seconds"),
        "calls": calls,
        "calls_summary": _calls_summary(calls),
        "weekly": _weekly_data(runs, latest_prices),
        "predict_lists": predict_lists,
        "momentum_lists": momentum_lists,
        "rule": predict.get("rule") or {},
    }


def build(predict=None, momentum=None):
    data = payload(predict=predict, momentum=momentum)
    body = json.dumps(data, ensure_ascii=False, default=str).replace("</", "<\\/")
    doc = TEMPLATE.replace("/*__DATA__*/", body)
    os.makedirs(config.SITE_DIR, exist_ok=True)
    path = os.path.join(config.SITE_DIR, "archive.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    return path


def main():
    print(f"Archive: {build()}")
    return 0


TEMPLATE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wall Street Jarvis — archive</title>
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="theme-color" content="#0b3d2c">
<style>
:root{--ink:#111b17;--muted:#5c6a64;--paper:#f5f2ea;--card:#fff;--line:#e2dccf;
--green:#0a6a46;--red:#b23b32;--blue:#235d8c;--soft:#f7f3ea}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
font:14px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
h1,h2,h3,h4{font-family:Georgia,"Times New Roman",serif;font-weight:600;margin:0;letter-spacing:.1px}
a{color:var(--blue);text-decoration:none} a:hover{text-decoration:underline}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px}
header.top{background:linear-gradient(135deg,#07271c 0%,#0b422f 48%,#12694b 100%);
color:#fff;padding:26px 0 22px;border-bottom:3px solid #c8962e}
.kicker{font:700 11px/1 system-ui;letter-spacing:1.6px;text-transform:uppercase;color:#f0c66c;margin-bottom:8px}
h1{font-size:29px;color:#fff;line-height:1.1}
.tagline{color:#cfe2d9;font-size:13px;margin-top:7px;max-width:78ch}
.brandrow{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap}
.headmeta{text-align:right;font-size:12.5px;color:#cfe2d9}
.headmeta b{color:#fff}
.headlinks a{color:#f0c66c;font-weight:600}
.stamp{display:inline-block;margin-top:6px;padding:4px 9px;border-radius:8px;
background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.24);
font-size:11px;line-height:1.45;color:#e7f1ec;text-align:left}
main{padding:8px 0 64px}
h2.sec{font-size:21px;margin:34px 0 6px;padding-bottom:10px;border-bottom:1px solid var(--line);
display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}
h2.sec .count{font:600 11px/1.4 system-ui;color:var(--muted)}
h3.sub{font-size:16px;margin:22px 0 6px}
.lede{color:var(--muted);font-size:13px;margin:8px 0 14px;max-width:85ch;line-height:1.6}
.pfstats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:14px 0}
.pfstat{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.pfstat span{display:block;font:600 10px/1.3 system-ui;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.pfstat b{display:block;font-size:21px;line-height:1.35;margin:3px 0 2px;font-weight:650;font-variant-numeric:tabular-nums}
.pfstat small{display:block;font-size:11px;color:var(--muted);line-height:1.4}
.pos{color:var(--green)} .neg{color:var(--red)} .muted{color:var(--muted)}
.box{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:12px 0}
.callbox{border-top:3px solid #0a3a2b}
.callbox h3{font-size:17px}
.callbox .meta{font-size:12px;color:var(--muted);margin:3px 0 10px}
.callgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:8px 14px;margin:8px 0 12px}
.callgrid span{display:block;font:600 9.5px/1.3 system-ui;letter-spacing:.07em;text-transform:uppercase;color:var(--muted)}
.callgrid b{font-size:15px;font-variant-numeric:tabular-nums}
.tablewrap{overflow:auto;border:1px solid var(--line);border-radius:12px;background:#fff;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:12.5px}
th{background:#f7f4ec;border-bottom:1px solid var(--line);padding:8px 9px;text-align:right;
font:650 10.5px/1.25 system-ui;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);white-space:nowrap}
td{padding:8px 9px;border-bottom:1px solid #f1ede3;text-align:right;white-space:nowrap}
th:nth-child(1),td:nth-child(1),th:nth-child(2),td:nth-child(2){text-align:left}
td:nth-child(2){white-space:normal;min-width:150px}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover{background:#faf8f2}
.pill{display:inline-block;min-width:18px;padding:2px 6px;border-radius:5px;font-weight:700;color:#fff;font-size:11px}
.tA{background:#0a6a46}.tB{background:var(--blue)}.tC{background:#8b8378}.tD{background:#a5332a}
.badge{display:inline-block;font:650 10px/1.4 system-ui;letter-spacing:.05em;text-transform:uppercase;
border-radius:4px;padding:2px 6px;border:1px solid #d7dfda;background:#f1f5f2;color:#33443d}
.badge.open{background:#e7f1ec;border-color:#b9d5c8;color:#0a3a2b}
.badge.stop{background:#fbeeec;border-color:#ecc9c4;color:#a5332a}
.badge.cap{background:#eaf0f7;border-color:#c1d3e6;color:#1f4777}
.badge.new{background:#0a3a2b;border-color:#0a3a2b;color:#fff}
details.tip{border:1px solid var(--line);border-radius:12px;background:#fff;margin:10px 0;padding:0}
details.tip>summary{cursor:pointer;padding:12px 15px;font-size:13px;list-style:none}
details.tip>summary::-webkit-details-marker{display:none}
details.tip>summary:before{content:"▸";display:inline-block;margin-right:7px;color:var(--muted)}
details.tip[open]>summary:before{content:"▾"}
details.tip .inner{padding:0 12px 10px}
details.tip .inner .tablewrap{margin-top:4px}
.note{background:#fdf7e3;border:1px solid #ecd9a8;border-radius:10px;padding:10px 13px;font-size:12.5px;color:#6b4e15;margin:12px 0}
footer{margin-top:36px;font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:14px;line-height:1.6}
@media(max-width:700px){h1{font-size:23px}.wrap{padding:0 12px}td,th{padding:7px 6px}}
</style></head>
<body>
<header class="top"><div class="wrap">
  <div class="brandrow">
    <div>
      <div class="kicker">Wall Street Jarvis · archive</div>
      <h1>Old reports, old tips, and how they did</h1>
      <div class="tagline">Every weekly report, every weekly alert, and every daily
        prediction tip kept with its result. Research only, not investment advice.</div>
    </div>
    <div class="headmeta">
      <div id="links"><a href="index.html">← Rankings</a> · <a href="weekly.html">Weekly report</a></div>
      <div class="stamp" id="stamp"></div>
    </div>
  </div>
</div></header>
<main class="wrap">
  <section>
    <h2 class="sec">Daily prediction tip scoreboard <span class="count" id="sbCount"></span></h2>
    <p class="lede">Counts cover every saved daily prediction call. A call counts as a target hit when it closed at its
      saved target (6% for current v3 calls; older calls keep the target saved at tip time), and a stop hit
      when it closed at its saved trailing stop. The average return of open calls is marked at the latest close.
      Returns are before costs.</p>
    <div class="pfstats" id="scoreboard"></div>
  </section>

  <section>
    <h2 class="sec">Weekly alerts — old tips and results <span class="count" id="alertsCount"></span></h2>
    <p class="lede">Each row is a research alert from that week's run. Alerts pass the hard filters and at
      least one alert rule. An alert is a research lead, not a buy call. Return is from the price shown on
      that run to the latest close. The weekly alert has no target or stop.</p>
    <div id="weeklyAlerts"></div>
  </section>

  <section>
    <h2 class="sec">Old weekly reports <span class="count" id="reportsCount"></span></h2>
    <p class="lede">Open the weekly report for that date, or the raw small &amp; micro report with the full
      ranked table.</p>
    <div class="tablewrap"><table id="reportsTable"></table></div>
  </section>

  <section>
    <h2 class="sec">Daily prediction tips — full history and results <span class="count" id="callsCount"></span></h2>
    <p class="lede">Each tip shows the entry date and price, the terms saved at tip time, the highest close since the tip, the latest
      (or exit) price, and the current profit or loss. Open a tip for its day-by-day history.</p>
    <div id="callList"></div>
  </section>

  <section>
    <h2 class="sec">Saved prediction watchlists — old tip lists <span class="count" id="plCount"></span></h2>
    <p class="lede">The top 10 of the v3 daily prediction list, saved from each price date: names closest to a
      new 52-week high under the v3 rule. Return is from the saved price to the latest close. These are
      watchlists, not buy calls. A separate v4 test watchlist is not saved here.</p>
    <div id="predictLists"></div>
  </section>

  <section>
    <h2 class="sec">Saved momentum picks — old tip lists <span class="count" id="mlCount"></span></h2>
    <p class="lede">The picks shown by each named momentum strategy on the saved date. Return is from the saved
      price to the latest close. Short-term momentum rules, not Buffett scores.</p>
    <div id="momentumLists"></div>
  </section>

  <footer>
    The daily prediction model reads daily prices, volume and the Nifty 50 only. The weekly alerts use the
    Buffett-style screen. Past results do not promise future returns. Open calls are marked at the latest
    close and are not sold yet. Verify anything you act on with a SEBI-registered adviser.
  </footer>
</main>
<script>const DATA = /*__DATA__*/;</script>
<script>
(function(){
  'use strict';
  const D = DATA || {};
  const esc = s => String(s==null?'':s).replace(/[&<>\"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]));
  const f1 = v => (v==null||isNaN(v)) ? '<span class="muted">—</span>' : (Math.round(v*10)/10).toFixed(1);
  const f2 = v => (v==null||isNaN(v)) ? '<span class="muted">—</span>' : (Math.round(v*100)/100).toFixed(2);
  const signed = v => (v==null||isNaN(v)) ? '—' : (v>0?'+':'') + (Math.round(v*100)/100).toFixed(2);
  const rup = v => v==null ? '—' : '₹' + (Math.round(v*100)/100).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2});
  const day = s => {
    if (!s) return '—';
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s));
    if (!m) return esc(s);
    const d = new Date(Number(m[1]), Number(m[2])-1, Number(m[3]));
    return d.toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'});
  };
  const when = iso => {
    if (!iso) return '—';
    const d = new Date(iso);
    if (isNaN(d.getTime())) return esc(iso);
    return d.toLocaleString('en-IN',{day:'numeric',month:'short',year:'numeric',hour:'numeric',minute:'2-digit',hour12:true});
  };
  const retCell = v => v==null ? '<span class="muted">—</span>' :
    '<span class="' + (v>=0?'pos':'neg') + '"><b>' + signed(v) + '%</b></span>';
  const badge = (c) => {
    if (c.status !== 'closed') return '<span class="badge open">Open</span>';
    const r = String(c.exit_reason || 'Closed');
    const cls = /stop/i.test(r) ? 'stop' : (/target/i.test(r) ? 'open' : 'cap');
    return '<span class="badge ' + cls + '">' + esc(r) + '</span>';
  };

  const S = D.calls_summary || {};
  document.getElementById('stamp').innerHTML =
    'Latest price <b>' + day(D.price_as_of) + '</b> · Page built <b>' + when(D.built_at) + '</b>';
  document.getElementById('sbCount').textContent = (S.total || 0) + ' tips logged';
  document.getElementById('scoreboard').innerHTML =
    '<div class="pfstat"><span>Tips logged</span><b>' + (S.total || 0) + '</b><small>since ' + esc(S.first_tip_date || '—') + '</small></div>' +
    '<div class="pfstat"><span>Target hits</span><b class="pos">' + (S.target_hits || 0) + '</b><small>closed at its saved target</small></div>' +
    '<div class="pfstat"><span>Stop-loss hits</span><b class="neg">' + (S.stop_hits || 0) + '</b><small>closed at its saved trailing stop</small></div>' +
    '<div class="pfstat"><span>Avg return closed</span><b>' + (S.closed_avg_pct == null ? '—' : signed(S.closed_avg_pct) + '%') + '</b><small>' + (S.closed || 0) + ' closed · win ' + (S.closed_win_pct == null ? '—' : f1(S.closed_win_pct) + '%') + '</small></div>' +
    '<div class="pfstat"><span>Average return, all tips</span><b class="' + ((S.all_avg_pct || 0) >= 0 ? 'pos' : 'neg') + '">' + (S.all_avg_pct == null ? '—' : signed(S.all_avg_pct) + '%') + '</b><small>closed + open at latest price</small></div>' +
    '<div class="pfstat"><span>Open now</span><b>' + (S.open || 0) + '</b><small>' + (S.open_avg_pct == null ? 'no open calls' : 'avg ' + signed(S.open_avg_pct) + '% so far') + '</small></div>';

  // ---- weekly alerts ----
  const weekly = D.weekly || [];
  const flatAlerts = [];
  weekly.forEach(w => (w.alerts || []).forEach(a => flatAlerts.push({week: w.date, weekly: w.weekly, ...a})));
  flatAlerts.sort((a,b) => (b.week || '').localeCompare(a.week || '') || (b.composite || 0) - (a.composite || 0));
  document.getElementById('alertsCount').textContent = flatAlerts.length + ' alerts';
  document.getElementById('weeklyAlerts').innerHTML = flatAlerts.length
    ? '<div class="tablewrap"><table><thead><tr><th>Week</th><th>Symbol</th><th>Company</th><th>Score</th><th>Tier</th><th>Why it triggered</th><th>Price then ₹</th><th>Now ₹</th><th>Return since</th></tr></thead><tbody>' +
      flatAlerts.map(a => '<tr><td><a href="' + esc(a.weekly) + '">' + esc(a.week) + '</a></td>' +
        '<td><b>' + esc(a.symbol) + '</b></td><td>' + esc(a.name || '') + '</td>' +
        '<td>' + f1(a.composite) + '</td><td>' + (a.tier ? '<span class="pill t' + esc(a.tier) + '">' + esc(a.tier) + '</span>' : '<span class="muted">—</span>') + '</td>' +
        '<td style="text-align:left">' + esc(a.reason || '') + '</td>' +
        '<td>' + rup(a.price) + '</td><td>' + rup(a.now) + '</td><td>' + retCell(a.ret_pct) + '</td></tr>').join('') +
      '</tbody></table></div>'
    : '<div class="note">No weekly alerts saved yet.</div>';

  // ---- weekly reports ----
  const reportRows = (weekly.slice().reverse()).map(w =>
    '<tr><td><b>' + day(w.date) + '</b></td><td>' + (w.scored || '—') + '</td><td>' + (w.deep || '—') + '</td>' +
    '<td>' + (w.alerts_count || 0) + '</td>' +
    '<td><a href="' + esc(w.weekly) + '">Weekly report →</a></td>' +
    '<td><a href="' + esc(w.report) + '">Raw report →</a></td></tr>').join('');
  document.getElementById('reportsCount').textContent = weekly.length + ' runs';
  document.getElementById('reportsTable').innerHTML =
    '<thead><tr><th>Report date</th><th>Scored</th><th>Deep data</th><th>Alerts</th><th>Dashboard</th><th>File</th></tr></thead><tbody>' +
    (reportRows || '<tr><td colspan="6">No reports yet.</td></tr>') + '</tbody>';

  // ---- daily calls with full history ----
  const calls = D.calls || [];
  document.getElementById('callsCount').textContent = calls.length + ' tips';
  document.getElementById('callList').innerHTML = calls.length ? calls.map(c => {
    const hist = c.history && c.history.length ? c.history : [[c.entry_date || c.tip_date, c.entry_price, 0]];
    const peak = c.peak != null ? c.peak : c.entry_price;
    const rows = hist.map(h => {
      const note = (c.peak_date && h[0] === c.peak_date && Math.abs((h[1] || 0) - (peak || 0)) < 0.005) ? 'highest close'
        : (c.exit_date && h[0] === c.exit_date ? ('exit: ' + (c.exit_reason || 'closed')) : '');
      return '<tr><td>' + day(h[0]) + '</td><td>' + rup(h[1]) + '</td>' +
        '<td>' + retCell(h[2]) + '</td><td style="text-align:left">' + esc(note) + '</td></tr>';
    }).join('');
    return '<details class="tip"' + (c.status !== 'closed' ? ' open' : '') + '>' +
      '<summary><b>' + esc(c.symbol) + '</b> — ' + esc(c.name || '') + ' · tip ' + day(c.entry_date || c.tip_date) +
      ' at ' + rup(c.entry_price) + ' · ' + retCell(c.ret_pct) + ' ' + badge(c) + '</summary>' +
      '<div class="inner"><div class="callgrid">' +
      '<div><span>Entry date</span><b>' + day(c.entry_date || c.tip_date) + '</b></div>' +
      '<div><span>Entry price</span><b>' + rup(c.entry_price) + '</b></div>' +
      '<div><span>Highest close</span><b>' + rup(peak) + (c.peak_date ? ' <span class="muted" style="font-size:11px">(' + day(c.peak_date) + ')</span>' : '') + '</b></div>' +
      '<div><span>' + (c.status === 'closed' ? 'Exit' : 'Latest') + ' price</span><b>' + rup(c.last_price) + '</b></div>' +
      '<div><span>Profit / loss</span><b class="' + ((c.ret_pct || 0) >= 0 ? 'pos' : 'neg') + '">' + signed(c.ret_pct) + '%</b></div>' +
      '<div><span>Saved terms</span><b>+' + f1(c.tp_pct) + '% target · ' + f1(c.stop_pct) + '% stop · ' + (c.max_hold_days || '—') + '-day cap</b></div>' +
      '<div><span>Target / stop</span><b>' + rup(c.target_price) + ' / ' + rup(c.initial_sl) + '</b></div>' +
      '<div><span>Days held</span><b>' + (c.days == null ? '—' : c.days) + ' of ' + (c.max_hold_days || '—') + '</b></div>' +
      '<div><span>Status</span><b>' + badge(c) + (c.exit_date ? ' <span class="muted" style="font-size:11px">' + day(c.exit_date) + '</span>' : '') + '</b></div>' +
      '</div>' +
      '<div class="tablewrap"><table><thead><tr><th>Date</th><th>Close ₹</th><th>Change from entry</th><th>Note</th></tr></thead><tbody>' + rows + '</tbody></table></div>' +
      '</div></details>';
  }).join('') : '<div class="note">No daily prediction tips saved yet.</div>';

  // ---- saved prediction watchlists ----
  const pl = D.predict_lists || [];
  document.getElementById('plCount').textContent = pl.length + ' lists';
  document.getElementById('predictLists').innerHTML = pl.length ? pl.map(entry =>
    '<details class="tip"' + (entry === pl[0] ? ' open' : '') + '><summary><b>v3 daily watchlist for ' + day(entry.as_of) + ' close</b>' +
    ' · saved ' + day(entry.picked_at || entry.as_of) + ' · ' + (entry.picks || []).length + ' names</summary>' +
    '<div class="inner"><div class="tablewrap"><table><thead><tr><th>#</th><th>Symbol</th><th>Company</th><th>Price then ₹</th><th>Now ₹</th><th>Return since</th><th>Call</th></tr></thead><tbody>' +
    (entry.picks || []).map((p, i) => '<tr><td>' + (i + 1) + '</td><td><b>' + esc(p.symbol) + '</b></td><td>' + esc(p.name || '') + '</td>' +
      '<td>' + rup(p.price) + '</td><td>' + rup(p.now) + '</td><td>' + retCell(p.ret_pct) + '</td>' +
      '<td>' + (p.call_today ? '<span class="badge open">Buy call</span>' : '<span class="muted">watch</span>') + '</td></tr>').join('') +
    '</tbody></table></div></div></details>').join('')
    : '<div class="note">No saved watchlists yet.</div>';

  // ---- saved momentum picks ----
  const ml = D.momentum_lists || [];
  const ruleCount = ml.reduce((n, e) => n + (e.strategies || []).length, 0);
  document.getElementById('mlCount').textContent = ml.length + ' dates · ' + ruleCount + ' rule lists';
  document.getElementById('momentumLists').innerHTML = ml.length ? ml.map((entry, idx) => {
    const inner = (entry.strategies || []).map(s =>
      '<details class="tip"><summary><b>' + esc(s.name || s.id) + '</b> · ' + (s.picks || []).length + ' picks</summary>' +
      '<div class="inner"><div class="tablewrap"><table><thead><tr><th>#</th><th>Symbol</th><th>Company</th><th>Price then ₹</th><th>Now ₹</th><th>Return since</th><th>Hold</th><th>Stop ₹</th></tr></thead><tbody>' +
      (s.picks || []).map((p, i) => '<tr><td>' + (i + 1) + '</td><td><b>' + esc(p.symbol) + '</b></td><td>' + esc(p.name || '') + '</td>' +
        '<td>' + rup(p.price) + '</td><td>' + rup(p.now) + '</td><td>' + retCell(p.ret_pct) + '</td>' +
        '<td>' + (p.hold_days == null ? '—' : p.hold_days + ' days') + '</td><td>' + rup(p.stop) + '</td></tr>').join('') +
      '</tbody></table></div></div></details>').join('');
    return '<details class="tip"' + (idx === 0 ? ' open' : '') + '><summary><b>Momentum strategy picks for ' + day(entry.as_of) + ' close</b>' +
      ' · ' + (entry.strategies || []).length + ' rules with picks</summary><div class="inner">' + inner + '</div></details>';
  }).join('') : '<div class="note">No saved momentum lists yet.</div>';
})();
</script>
</body></html>
"""


if __name__ == "__main__":
    raise SystemExit(main())
