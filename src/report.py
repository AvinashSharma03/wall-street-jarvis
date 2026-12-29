"""Weekly CSV + HTML report writer."""
import csv
import html
import json
import os
from datetime import date

import config

COLUMNS = [
    ("symbol", "Symbol"), ("name", "Name"), ("industry", "Industry"),
    ("composite", "Score"), ("tier", "Tier"),
    ("quality", "Quality"), ("valuation", "Valuation"),
    ("growth", "Growth"), ("durability", "Durability"),
    ("owner", "Owner score"), ("retained_return", "Retained ₹ test %"),
    ("incr_roce", "Incr. ROCE %"), ("capex_intensity", "Capex/CFO %"),
    ("dilution", "Dilution %/yr"),
    ("lens_graham", "Graham lens"), ("lens_franchise", "Franchise lens"),
    ("mcap_cr", "Mcap Cr"), ("price", "Price"), ("pe", "PE"), ("pb", "PB"),
    ("roe", "ROE %"), ("roce_avg", "ROCE avg %"), ("opm", "OPM %"),
    ("de", "D/E"), ("fcf_yield", "FCF yld %"), ("rev_g", "Rev g %"),
    ("earn_g", "Earn g %"), ("drawdown", "From 52wH %"),
    ("credibility", "Credibility"), ("red_flags", "Red flags"),
    ("promoter_holding", "Promoter %"), ("pledged", "Pledged %"), ("governance", "Gov score"),
    ("owner_flags", "Owner flags"),
    ("div_yield", "Div %"), ("confidence", "Conf"),
]


def _val(row, key):
    if key == "roce_avg":
        return (row.get("deep") or {}).get("roce_avg")
    if key in ("red_flags", "owner_flags"):
        return "; ".join(row.get(key) or [])
    v = row.get(key)
    if isinstance(v, float):
        return round(v, 2)
    return v


def write_csv(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([label for _, label in COLUMNS])
        for row in rows:
            w.writerow([_val(row, k) for k, _ in COLUMNS])
    return path


def write_html(rows, alerts, path, meta):
    alert_syms = {a.get("symbol") for a in alerts}
    head = "".join(f"<th>{html.escape(lbl)}</th>" for _, lbl in COLUMNS)
    body = []
    for row in rows:
        cls = ' class="alert"' if row.get("symbol") in alert_syms else ""
        rid = html.escape(str(row.get("symbol") or ""))
        cells = []
        for key, _ in COLUMNS:
            v = _val(row, key)
            cells.append(f"<td>{html.escape('' if v is None else str(v))}</td>")
        body.append(f'<tr id="{rid}"{cls}>{"".join(cells)}</tr>')

    alert_block = ""
    if alerts:
        items = "".join(
            f"<li><b>{html.escape(a.get('name') or a.get('symbol'))}</b> "
            f"({html.escape(str(a.get('symbol')))}) — tier {a.get('tier')} · score {a.get('composite')} "
            f"[Q{a.get('quality')} V{a.get('valuation')} O{a.get('owner')}] — "
            f"{html.escape(a.get('alert_reason',''))}</li>"
            for a in alerts)
        alert_block = f"<h2>🔔 Interesting valuations this week ({len(alerts)})</h2><ul>{items}</ul>"

    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wall Street Jarvis — small-cap report {meta['date']}</title>
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="icon" href="favicon.ico" sizes="any">
<meta name="theme-color" content="#1e6b4b">
<style>
body{{font-family:system-ui,Segoe UI,Arial,sans-serif;margin:24px;color:#1a1a1a}}
h1{{margin:0 0 4px}} .muted{{color:#666;font-size:13px}}
.scroll{{overflow-x:auto;-webkit-overflow-scrolling:touch}}
table{{border-collapse:collapse;width:100%;min-width:720px;font-size:12px;margin-top:16px}}
th,td{{border:1px solid #ddd;padding:5px 7px;text-align:right}}
th{{background:#f4f4f4;position:sticky;top:0}}
td:nth-child(2),td:nth-child(3){{text-align:left}}
tr.alert{{background:#fff7d6}}
tr:target{{background:#fff2c2;outline:2px solid #c8962e}}
tr:nth-child(even){{background:#fafafa}}
tr.alert:nth-child(even){{background:#fff2c2}}
</style></head><body>
<h1>Wall Street Jarvis — Indian Small/Micro-Cap Report</h1>
<div class="muted">{meta['date']} · universe {meta['universe']} · scored {meta['scored']} · deep-analysed {meta['deep']} · lens {html.escape(str(meta.get('era', 'modern')))} · fetched {meta['fetched']}s</div>
<p><a href="../index.html">← Dashboard</a> · <a href="{meta['date']}.csv">Download CSV</a> · <a href="../weekly.html?week={meta['date']}">Weekly report</a></p>
{alert_block}
<h2>Ranked shortlist</h2>
<p class="muted">Wide table: scroll sideways on a small screen.</p>
<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>
<p class="muted">Research only, not investment advice. Verify with a SEBI-registered adviser.</p>
</body></html>"""
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    return path


def write_run_meta(run_dir, meta, alerts, technical=None):
    """Small sidecar files the dashboard reads for each run."""
    with open(os.path.join(run_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    slim = [{"symbol": a.get("symbol"), "name": a.get("name"),
             "tier": a.get("tier"), "composite": a.get("composite"),
             "alert_reason": a.get("alert_reason")} for a in alerts]
    with open(os.path.join(run_dir, "alerts.json"), "w", encoding="utf-8") as f:
        json.dump(slim, f, indent=2)
    if technical:
        with open(os.path.join(run_dir, "tech.json"), "w", encoding="utf-8") as f:
            json.dump(technical, f, indent=1, default=str)


def make_paths():
    d = os.path.join(config.REPORTS_DIR, date.today().isoformat())
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, "report.csv"), os.path.join(d, "report.html")
