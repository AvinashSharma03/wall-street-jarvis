"""One-page weekly report: what the latest run found and what the paper ₹10,000 did.

Writes `site/weekly.html`, a self-contained page (no server, no external
requests). It is rebuilt by `src.site.build()`, so the weekly run keeps it fresh.

Shows, for the selected week:
  - the ₹10,000 contribution and what it bought (or why it stayed in cash),
  - any trailing-stop sells booked that week,
  - the week's alerts with the reason each one fired,
  - the top 10 ranked names inside each cap group,
and, for the latest week, the paper portfolio's current holdings.

For an older week, every company name links to `reports/<date>.html#SYMBOL`,
the saved report of that week (score and data from that date). For the latest
week it links to `index.html#SYMBOL`, the full per-parameter breakdown on the
rankings page.
"""
import json
import os
from datetime import datetime

import config
from . import site as site_mod

TOP_N = 10
CAPS = ("mid", "small", "micro", "other")
FIELDS = ("symbol", "name", "industry", "composite", "tier", "quality",
          "valuation", "growth", "durability", "owner", "pe", "roe", "de",
          "mcap_cr", "price", "drawdown")


def _cap(buckets, sym):
    return buckets.get(sym) or "other"


def _top(rows, buckets, cap):
    out = []
    for r in sorted(rows, key=lambda x: x.get("composite") or 0, reverse=True):
        if _cap(buckets, r["symbol"]) != cap:
            continue
        item = {}
        for k in FIELDS:
            v = r.get(k)
            item[k] = round(v, 2) if isinstance(v, float) else v
        out.append(item)
        if len(out) >= TOP_N:
            break
    return out


def payload():
    runs = site_mod.load_runs()
    if not runs:
        raise SystemExit("No reports found in reports/ — run `python -m src.main` first.")
    buckets = site_mod._bucket_map()

    weeks = []
    for run in runs:
        meta = run["meta"]
        counts = {c: sum(1 for r in run["rows"] if _cap(buckets, r["symbol"]) == c)
                  for c in CAPS}
        weeks.append({
            "date": run["date"],
            "meta": {"universe": meta.get("universe"), "scored": meta.get("scored"),
                     "deep": meta.get("deep"), "era": meta.get("era")},
            "alerts": run["alerts"],
            "counts": counts,
            "top": {c: _top(run["rows"], buckets, c) for c in CAPS},
        })

    live, ledger_weeks, sells, cash_by_date = {}, [], [], {}
    try:
        from .portfolio import summary, load_state
        live = {k: v for k, v in summary().items() if k != "history"}
        state = load_state()
        ledger_weeks = state.get("weeks") or []
        sells = state.get("sells") or []
        cash_by_date = {h["date"]: h.get("cash") for h in state.get("history") or []}
    except Exception:  # noqa: BLE001 - page still works without a ledger
        pass

    cons = site_mod._consistency(runs, buckets, runs[-1]["date"])
    stars = {sym: info for sym, info in cons.items() if info["star"]}
    price_as_of = weeks[-1]["date"]
    try:
        from . import predict as predict_mod
        price_as_of = predict_mod.load().get("as_of") or price_as_of
    except Exception:
        pass

    return {
        "as_of": weeks[-1]["date"],
        "price_as_of": price_as_of,
        "built_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "consistent": stars,
        "tier_a": config.CONVICTION_A,
        "tier_b": config.CONVICTION_B,
        "tier_c": config.CONVICTION_D,
        "weekly_amount": config.PORTFOLIO_WEEKLY,
        "slots": config.PORTFOLIO_SLOTS,
        "stop_pct": config.PORTFOLIO_STOP_PCT,
        "mom_weeks": config.PORTFOLIO_MOM_WEEKS,
        "weeks": weeks,
        "portfolio": {"live": live, "weeks": ledger_weeks, "sells": sells,
                      "cash_by_date": cash_by_date},
    }


def build():
    data = payload()
    body = json.dumps(data, ensure_ascii=False, default=str).replace("</", "<\\/")
    doc = TEMPLATE.replace("/*__DATA__*/", body)
    os.makedirs(config.SITE_DIR, exist_ok=True)
    path = os.path.join(config.SITE_DIR, "weekly.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    from . import favicon
    favicon.write_assets()
    return path


def main():
    print(f"Weekly report: {build()}")
    return 0


TEMPLATE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wall Street Jarvis — weekly report</title>
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="theme-color" content="#1e6b4b">
<style>
:root{--ink:#17211f;--muted:#68746f;--paper:#fbfaf6;--card:#fff;--line:#e5e1d8;
--green:#1e6b4b;--amber:#a9701a;--red:#a13b33;--blue:#2b5f8a;--soft:#f2efe7}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
font:14px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
h1,h2,h3,h4{font-family:Georgia,"Times New Roman",serif;font-weight:600;margin:0}
a{color:var(--blue);text-decoration:none} a:hover{text-decoration:underline}
.wrap{max-width:1200px;margin:0 auto;padding:0 20px 64px}
header.top{background:linear-gradient(180deg,#fff 0%,#f6f3ea 100%);
border-bottom:1px solid var(--line);padding:26px 0 20px}
.brandrow{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap}
h1{font-size:27px;letter-spacing:.2px}
.tagline{color:var(--muted);font-size:13px;margin-top:4px}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}
.chip{background:#fff;border:1px solid var(--line);border-radius:999px;
padding:4px 11px;font-size:12px;color:var(--muted)}
.chip b{color:var(--ink);font-weight:600}
.stamp{display:inline-block;margin-top:8px;padding:4px 9px;border-radius:8px;background:var(--soft);
border:1px solid var(--line);font-size:11px;line-height:1.45;color:var(--muted);text-align:left}
.stamp b{color:var(--ink);font-weight:650}
h2.sec{font-size:20px;margin:34px 0 6px;display:flex;align-items:center;gap:10px}
h2.sec .count{font:600 12px/1 ui-sans-serif,system-ui;background:var(--soft);
border:1px solid var(--line);border-radius:999px;padding:4px 9px;color:var(--muted)}
h3.sub{font-size:16px;margin:22px 0 6px}
.lede{color:var(--muted);font-size:13px;margin:0 0 12px;max-width:80ch}
.pfstats{display:grid;grid-template-columns:repeat(auto-fit,minmax(148px,1fr));gap:10px;margin:12px 0 16px}
.pfstat{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 12px}
.pfstat span{display:block;font-size:11px;letter-spacing:.3px;text-transform:uppercase;color:var(--muted)}
.pfstat b{font-size:19px;font-variant-numeric:tabular-nums;line-height:1.4}
.pfstat small{display:block;font-size:11px;color:var(--muted)}
.pos{color:var(--green)} .neg{color:var(--red)} .muted{color:var(--muted)}
.star{color:#c8920a;font-size:13px;cursor:help}
.box{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px;overflow:auto}
.tablewrap{overflow:auto;border:1px solid var(--line);border-radius:12px;background:#fff}
table{border-collapse:collapse;width:100%;font-size:12.5px}
thead th{background:#f7f4ec;border-bottom:1px solid var(--line);padding:9px 8px;
text-align:right;font:600 11.5px/1.2 ui-sans-serif;color:#43504b;white-space:nowrap}
thead th:nth-child(1),thead th:nth-child(2){text-align:left}
tbody td{padding:7px 8px;border-bottom:1px solid #f1eee6;text-align:right;white-space:nowrap}
tbody td:nth-child(1){text-align:left;color:var(--muted)}
tbody td:nth-child(2){text-align:left;max-width:320px;overflow:hidden;text-overflow:ellipsis}
tbody tr:last-child td{border-bottom:0}
tbody tr:hover{background:#f8f6ef}
.sym{font:600 11px/1 ui-monospace,Menlo,monospace;color:var(--muted);letter-spacing:.4px}
.pill{display:inline-block;min-width:18px;padding:2px 6px;border-radius:5px;font-weight:700;color:#fff;font-size:11px}
.tA{background:var(--green)} .tB{background:var(--blue)} .tC{background:#8b8378} .tD{background:#a5332a}
.s-good{color:var(--green)} .s-mid{color:var(--amber)} .s-bad{color:var(--muted)}
select{padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:#fff;font:inherit}
.note{background:#fdf7e3;border:1px solid #ecd9a8;border-radius:10px;padding:10px 13px;font-size:13px;color:#6b4e15}
footer{margin-top:36px;font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:14px}
@media(max-width:700px){h1{font-size:22px} .wrap{padding:0 12px 48px}}
</style></head>
<body>
<header class="top"><div class="wrap">
  <div class="brandrow">
    <div>
      <h1>Wall Street Jarvis — weekly report</h1>
      <div class="tagline">What the weekly run found, and what the virtual ₹10,000 did.
        Rebuilt by the scheduled runs — research only, not investment advice.</div>
    </div>
    <div style="text-align:right">
      <div style="font-size:12px;color:var(--muted);margin-bottom:3px">Week of</div>
      <select id="weekSel" aria-label="Choose a week"></select>
      <div style="margin-top:6px"><a href="index.html">← Full rankings</a> · <a href="archive.html">Archive →</a></div>
      <div class="stamp" id="stamp"></div>
    </div>
  </div>
  <div class="chips" id="chips"></div>
</div></header>

<main class="wrap">
  <section>
    <h2 class="sec">The ₹10,000 this week <span class="count" id="pfWeekCount"></span></h2>
    <p class="lede">Each week the paper portfolio adds ₹10,000 to cash and buys that week's research alerts —
      highest tier, then score — in equal slices, up to four names. A buy also needs the price to be above
      its level <span id="momWeeks"></span> weeks ago. A week with no qualifying name keeps the cash for
      the next signal. This is a simulated paper book, not a buy list.</p>
    <div id="pfWeek"></div>
  </section>

  <section>
    <h2 class="sec">This week's research alerts <span class="count" id="alertsCount"></span></h2>
    <p class="lede">Research alerts for this week. A name is an alert when it passes the hard filters
      (size, credibility, owner test, promoter holding) and at least one alert rule: quality plus
      valuation, a set fall from the 52-week high, or a wonderful business at a fair price. Some alerts
      pass on the pullback or fair-price rule only, so they can score below the quality or valuation bar.
      An alert is a research lead, not a buy call. Company links open the saved report for that week,
      with the score and data from that week.</p>
    <div id="alerts"></div>
  </section>

  <section>
    <h2 class="sec">Top 10 by cap group</h2>
    <p class="lede">Ranked by Buffett score inside its own index. A <span class="star">★</span>
      marks a company that has stayed near the top of its group across the last three months
      of runs, not just this week. Company links open the saved report for that week, with the score
      and data from that week.</p>
    <div id="tops"></div>
  </section>

  <section>
    <h2 class="sec">Paper portfolio now <span class="count" id="bookCount"></span></h2>
    <p class="lede">The whole virtual book marked at the latest close, across all weeks.</p>
    <div class="pfstats" id="pfStats"></div>
    <div class="tablewrap"><table id="book"></table></div>
  </section>

  <footer>
    Built from the same data as the rankings page: Yahoo Finance fundamentals and price history,
    screener.in governance data and Google News headlines.     Small-cap fundamentals are often stale or missing — check the key-fields column on the rankings page.
    Research tool, not investment advice.</footer>
</main>

<script>const DATA = /*__DATA__*/;</script>
<script>
(function(){
  'use strict';
  const D = DATA, W = D.weeks || [], P = D.portfolio || {}, LIVE = P.live || {};
  const esc = s => String(s==null?'':s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const f1 = v => (v==null||isNaN(v)) ? '<span class="muted">—</span>' : (Math.round(v*10)/10).toFixed(1);
  const inr = v => v==null ? '<span class="muted">—</span>' : '₹' + Math.round(v).toLocaleString('en-IN');
  const tierOf = s => s==null ? 'C' : (s >= D.tier_a ? 'A' : s >= D.tier_b ? 'B' : s >= D.tier_c ? 'C' : 'D');
  const tone = v => v==null ? 's-bad' : (v>=70 ? 's-good' : v>=50 ? 's-mid' : 's-bad');
  let CURDATE = '';
  const link = (sym,label) => {
    const id = encodeURIComponent(sym);
    if (CURDATE && CURDATE !== D.as_of) {
      return '<a href="reports/' + encodeURIComponent(CURDATE) + '.html#' + id + '" title="Opens the saved report for ' +
        esc(CURDATE) + ' — the score and data from that week">' + esc(label||sym) + '</a>';
    }
    return '<a href="index.html#' + id + '" title="Opens the latest score breakdown">' + esc(label||sym) + '</a>';
  };
  const pill = t => '<span class="pill t' + t + '">' + t + '</span>';
  const CON = D.consistent || {};
  const star = sym => {
    const c = CON[sym];
    if (!c) return '';
    return ' <span class="star" title="Consistent ranker: top 10% of its group in ' + c.top +
      ' of ' + c.runs + ' runs since ' + esc(c.first) + ', rank #' + c.best + ' to #' + c.worst +
      ' of ' + c.group + '">★</span>';
  };
  const CAPTITLE = {mid:'Nifty Midcap 150', small:'Nifty Smallcap 250', micro:'Nifty Microcap 250', other:'Other companies'};
  function fmtDay(s){
    if (!s) return '—';
    const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s));
    if (!m) return esc(String(s));
    const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
    return d.toLocaleDateString('en-IN', {day:'numeric', month:'short', year:'numeric'});
  }
  function fmtWhen(iso){
    if (!iso) return '—';
    const d = new Date(iso);
    if (isNaN(d.getTime())) return esc(String(iso));
    return d.toLocaleString('en-IN', {day:'numeric', month:'short', year:'numeric', hour:'numeric', minute:'2-digit', hour12:true});
  }
  document.getElementById('stamp').innerHTML =
    'Latest price <b>' + fmtDay(D.price_as_of || D.as_of) + '</b> · Page built <b>' + fmtWhen(D.built_at) + '</b>';
  const sel = document.getElementById('weekSel');
  const mw = document.getElementById('momWeeks');
  if (mw) mw.textContent = String(D.mom_weeks || 13);

  (W.slice().reverse()).forEach(function(w){
    const o = document.createElement('option');
    o.value = w.date; o.textContent = w.date;
    sel.appendChild(o);
  });
  sel.onchange = () => {
    render(sel.value);
    try { history.replaceState(null, '', '?week=' + encodeURIComponent(sel.value)); } catch (err) { }
  };

  function render(date){
    const w = W.find(x => x.date === date) || W[W.length-1];
    CURDATE = w.date;
    const lw = (P.weeks||[]).find(x => x.date === w.date);
    const sells = (P.sells||[]).filter(s => s.date === w.date);

    document.getElementById('chips').innerHTML =
      '<span class="chip">Report date <b>' + esc(w.date) + '</b></span>' +
      '<span class="chip">Scored <b>' + (w.meta.scored || 0) + '</b> of ' + (w.meta.universe || '—') + '</span>' +
      '<span class="chip">Multi-year data <b>' + (w.meta.deep || 0) + '</b></span>' +
      '<span class="chip">Alerts <b>' + (w.alerts||[]).length + '</b></span>' +
      (LIVE.started ? '<span class="chip">Paper portfolio <b>' + inr(LIVE.value) + '</b> (' +
        (LIVE.return_pct>=0?'+':'') + f1(LIVE.return_pct) + '%)</span>' : '');

    // --- what the week's Rs 10,000 did -------------------------------------
    let pfh = '';
    if (lw) {
      const buys = lw.buys || [];
      if (buys.length) {
        pfh += '<div class="pfstats">' +
          '<div class="pfstat"><span>Added this week</span><b>' + inr(lw.contribution) + '</b><small>weekly contribution</small></div>' +
          '<div class="pfstat"><span>Spent</span><b>' + inr(lw.spent) + '</b><small>on ' + buys.length + ' name' + (buys.length>1?'s':'') + '</small></div>' +
          '<div class="pfstat"><span>Cash after the week</span><b>' + inr((P.cash_by_date||{})[lw.date]) + '</b><small>for the next signal</small></div>' +
          '</div>' +
          '<div class="tablewrap"><table><thead><tr><th>Symbol</th><th>Company</th><th>Score</th><th>Tier</th>' +
          '<th>Price ₹</th><th>Amount ₹</th><th>Units</th></tr></thead><tbody>' +
          buys.map(b => '<tr><td class="sym">' + link(b.symbol) + '</td><td>' + link(b.symbol, b.name || b.symbol) + '</td>' +
            '<td>' + f1(b.score) + '</td><td>' + pill(b.tier || tierOf(b.score)) + '</td>' +
            '<td>' + f1(b.price) + '</td><td>' + inr(b.amount) + '</td><td>' + f1(b.qty) + '</td></tr>').join('') +
          '</tbody></table></div>';
      } else {
        pfh += '<div class="note">' + (lw.note ? esc(lw.note) :
          'No purchase was recorded for this week. The paper buy rule buys only research alerts that also ' +
          'pass the ' + (D.mom_weeks || 13) + '-week price filter. Earlier weeks did not save the reason.') + '</div>';
      }
    } else {
      pfh += '<div class="note">No paper-portfolio entry was recorded for this date. ' +
        'This run did not add a weekly contribution.</div>';
    }
    if (sells.length) {
      pfh += '<h3 class="sub">Sold on the ' + (D.stop_pct||0) + '% trailing stop</h3>' +
        '<div class="tablewrap"><table><thead><tr><th>Symbol</th><th>Exit date</th><th>Price ₹</th>' +
        '<th>Proceeds ₹</th><th>Gain/loss %</th></tr></thead><tbody>' +
        sells.map(s => '<tr><td class="sym">' + link(s.symbol) + '</td><td>' + esc(s.date) + '</td>' +
          '<td>' + f1(s.price) + '</td><td>' + inr(s.amount) + '</td>' +
          '<td class="' + ((s.pnl_pct||0)>=0?'pos':'neg') + '">' + (s.pnl_pct>=0?'+':'') + f1(s.pnl_pct) + '%</td></tr>').join('') +
        '</tbody></table></div>';
    }
    document.getElementById('pfWeek').innerHTML = pfh;
    document.getElementById('pfWeekCount').textContent = lw ? (lw.buys||[]).length + ' bought' : 'no entry';

    // --- alerts -----------------------------------------------------------
    const al = w.alerts || [];
    document.getElementById('alertsCount').textContent = al.length;
    document.getElementById('alerts').innerHTML = al.length
      ? '<div class="tablewrap"><table><thead><tr><th>Symbol</th><th>Company</th><th>Score</th>' +
        '<th>Tier</th><th>Why it triggered</th></tr></thead><tbody>' +
        al.slice().sort((a,b) => (b.composite||0) - (a.composite||0)).map(a =>
          '<tr><td class="sym">' + link(a.symbol) + '</td><td>' + link(a.symbol, a.name || a.symbol) + star(a.symbol) + '</td>' +
          '<td><b>' + f1(a.composite) + '</b></td><td>' + pill(a.tier || tierOf(a.composite)) + '</td>' +
          '<td style="text-align:left">' + esc(a.alert_reason || '') + '</td></tr>').join('') +
        '</tbody></table></div>'
      : '<div class="note">No research alert in this week\'s run.</div>';

    // --- top 10 per cap group ---------------------------------------------
    let th = '';
    ['mid','small','micro','other'].forEach(function(c){
      const rows = (w.top || {})[c] || [];
      if (!rows.length) return;
      th += '<h3 class="sub">' + CAPTITLE[c] + ' <span class="muted" style="font:400 12px system-ui">— top ' +
        rows.length + ' of ' + ((w.counts || {})[c] || rows.length) + '</span></h3>' +
        '<div class="tablewrap"><table><thead><tr><th>#</th><th>Company</th><th>Score</th><th>Tier</th>' +
        '<th>Quality</th><th>Valuation</th><th>Owner</th><th>P/E</th><th>ROE %</th><th>Mcap ₹ Cr</th></tr></thead><tbody>' +
        rows.map((r,i) => '<tr><td>' + (i+1) + '</td><td>' + link(r.symbol, r.name || r.symbol) +
          ' <span class="sym">' + esc(r.symbol) + '</span>' + star(r.symbol) + '</td>' +
          '<td><b>' + f1(r.composite) + '</b></td><td>' + pill(r.tier || tierOf(r.composite)) + '</td>' +
          '<td class="' + tone(r.quality) + '">' + f1(r.quality) + '</td>' +
          '<td class="' + tone(r.valuation) + '">' + f1(r.valuation) + '</td>' +
          '<td class="' + tone(r.owner) + '">' + f1(r.owner) + '</td>' +
          '<td>' + f1(r.pe) + '</td><td>' + f1(r.roe) + '</td><td>' + inr(r.mcap_cr).replace('₹','') + '</td></tr>').join('') +
        '</tbody></table></div>';
    });
    document.getElementById('tops').innerHTML = th || '<div class="note">No ranked rows for this week.</div>';
  }

  // --- the book now (latest state, not tied to the week selector) ---------
  (function book(){
    if (!LIVE.started) {
      document.getElementById('pfStats').innerHTML = '';
      document.getElementById('book').innerHTML = '<tbody><tr><td>No paper portfolio yet.</td></tr></tbody>';
      document.getElementById('bookCount').textContent = 'not started';
      return;
    }
    const gain = LIVE.gain || 0;
    document.getElementById('pfStats').innerHTML =
      '<div class="pfstat"><span>Paid in</span><b>' + inr(LIVE.invested) + '</b><small>' + (LIVE.weeks||0) + ' weeks × ' + inr(LIVE.weekly) + '</small></div>' +
      '<div class="pfstat"><span>Worth now</span><b>' + inr(LIVE.value) + '</b><small>at the latest close</small></div>' +
      '<div class="pfstat"><span>Gain / loss</span><b class="' + (gain>=0?'pos':'neg') + '">' + (gain>=0?'+':'-') + '₹' + Math.abs(Math.round(gain)).toLocaleString('en-IN') + '</b>' +
      '<small>' + (LIVE.return_pct>=0?'+':'') + f1(LIVE.return_pct) + '% on money paid in</small></div>' +
      '<div class="pfstat"><span>Cash</span><b>' + inr(LIVE.cash) + '</b><small>waiting for a signal</small></div>' +
      '<div class="pfstat"><span>Holdings</span><b>' + (LIVE.holdings||[]).length + '</b><small>stop: ' + (LIVE.stop_pct||0) + '% from peak</small></div>';
    const hs = LIVE.holdings || [];
    document.getElementById('bookCount').textContent = hs.length + ' holdings';
    document.getElementById('book').innerHTML = '<thead><tr><th>Symbol</th><th>Company</th><th>Units</th>' +
      '<th>Avg cost ₹</th><th>Price ₹</th><th>Value ₹</th><th>Gain/loss ₹</th><th>Gain/loss %</th></tr></thead><tbody>' +
      (hs.length ? hs.map(h => '<tr><td class="sym">' + link(h.symbol) + '</td><td>' + link(h.symbol, h.name || h.symbol) + '</td>' +
        '<td>' + f1(h.qty) + '</td><td>' + f1(h.price!=null && h.qty ? (h.cost||0)/h.qty : null) + '</td>' +
        '<td>' + f1(h.price) + '</td><td>' + inr(h.value) + '</td>' +
        '<td class="' + ((h.pnl||0)>=0?'pos':'neg') + '">' + (h.pnl>=0?'+':'-') + '₹' + Math.abs(Math.round(h.pnl||0)).toLocaleString('en-IN') + '</td>' +
        '<td class="' + ((h.pnl_pct||0)>=0?'pos':'neg') + '">' + (h.pnl_pct>=0?'+':'') + f1(h.pnl_pct) + '%</td></tr>').join('')
        : '<tr><td colspan="8">No holdings — all in cash.</td></tr>') +
      '</tbody>';
  })();

  if (W.length) {
    const want = new URLSearchParams(location.search).get('week');
    sel.value = (want && W.some(x => x.date === want)) ? want : W[W.length-1].date;
    render(sel.value);
  }
})();
</script>
</body></html>
"""


if __name__ == "__main__":
    raise SystemExit(main())
