"""Self-contained page for the weekly screen: inline CSS + JS, no external requests.

Three tabs:
  1. gems   - best Smallcap 250 + Microcap 250 names, spotlights, Rs 10,000/week
              2-year track record for that universe, full small/micro table.
  2. large  - best Nifty 50 + Midcap 150 names, this week's spotlight companies,
              Rs 10,000/week 2-year track record, full large/mid tables.
  3. scalp  - short-term momentum strategies (NOT Buffett), this-year backtest of
              every rule, today's picks and the rules behind each one.

The company drawer (score build-up, gates, owner tests, price history, news) is
shared by every tab.
"""

TEMPLATE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wall Street Jarvis — small caps, large caps, momentum lab</title>
<link rel="icon" type="image/svg+xml" href="favicon.svg">
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="theme-color" content="#0b3d2c">
<style>
:root{--ink:#13241e;--muted:#5c6c65;--paper:#f3efe6;--card:#fff;--line:#e2dccf;
--green:#0f6b4a;--green-d:#0a3d2c;--green-l:#e7f3ec;--gold:#c8962e;--gold-l:#fbf0d8;
--amber:#9a6414;--red:#b23b32;--red-l:#fbeceb;--blue:#235d8c;--soft:#f7f3ea}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);
font:14px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
h1,h2,h3,h4{font-family:Georgia,"Times New Roman",serif;font-weight:600;margin:0;letter-spacing:.1px}
a{color:var(--blue);text-decoration:none} a:hover{text-decoration:underline}
.wrap{max-width:1260px;margin:0 auto;padding:0 22px}
/* header */
header.top{background:
radial-gradient(900px 280px at 88% -40%,rgba(240,186,74,.28),transparent 60%),
linear-gradient(135deg,#07271c 0%,#0b422f 48%,#12694b 100%);
color:#fff;padding:26px 0 22px;border-bottom:3px solid var(--gold)}
.brandrow{display:flex;justify-content:space-between;align-items:flex-end;gap:22px;flex-wrap:wrap}
.kicker{font:700 11px/1 ui-sans-serif,system-ui;letter-spacing:1.6px;text-transform:uppercase;color:#f0c66c;margin-bottom:8px}
h1{font-size:31px;letter-spacing:.2px;color:#fff;line-height:1.1}
.tagline{color:#cfe2d9;font-size:13px;margin-top:7px;max-width:78ch}
.headmeta{text-align:right;font-size:12.5px;color:#cfe2d9}
#asof b{color:#fff}
.headlinks{margin-top:6px}
.headlinks a{color:#f0c66c;font-weight:600}
.chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:16px}
.chip{background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.2);border-radius:999px;
padding:4px 12px;font-size:12px;color:#d7e6df;backdrop-filter:blur(4px)}
.chip b{color:#fff;font-weight:600}
.chip.warn{border-color:rgba(240,198,108,.55);background:rgba(240,186,74,.16);color:#ffe3a8}
/* main 3 tab buttons */
nav.tabsbar{position:sticky;top:0;z-index:25;background:rgba(243,239,230,.94);
backdrop-filter:blur(8px);border-bottom:1px solid var(--line);box-shadow:0 4px 18px rgba(19,36,30,.05)}
.tabbuttons{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;padding:14px 0}
.maintab{display:flex;align-items:center;gap:12px;text-align:left;cursor:pointer;
background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px;
font-family:inherit;color:var(--ink);transition:transform .15s,box-shadow .15s,border-color .15s}
.maintab:hover{transform:translateY(-1px);box-shadow:0 8px 22px rgba(19,36,30,.09);border-color:#cfc8b8}
.maintab .ico{width:40px;height:40px;border-radius:11px;display:grid;place-items:center;font-size:20px;flex:none;
background:var(--green-l);border:1px solid #cfe3d7}
.maintab .t1{font:700 15px/1.2 Georgia,serif;display:block}
.maintab .t2{display:block;font-size:11.5px;color:var(--muted);margin-top:3px;line-height:1.35}
.maintab .num{position:absolute;opacity:0;pointer-events:none}
.maintab.on{background:linear-gradient(135deg,#0b422f,#12694b);border-color:#0b422f;color:#fff;
box-shadow:0 10px 26px rgba(11,66,47,.28)}
.maintab.on .t2{color:#cfe2d9}
.maintab.on .ico{background:rgba(255,255,255,.14);border-color:rgba(255,255,255,.25)}
.maintab.scalp.on{background:linear-gradient(135deg,#5c2c07,#9a6414);border-color:#5c2c07;box-shadow:0 10px 26px rgba(92,44,7,.28)}
.maintab.scalp .ico{background:var(--gold-l);border-color:#ecd9a8}
.maintab.scalp.on .ico{background:rgba(255,255,255,.16);border-color:rgba(255,255,255,.25)}
.maintab.report .ico{background:#e8f0f8;border-color:#cbdbea}
.maintab.report.on{background:linear-gradient(135deg,#1f3d5c,#2c5d8a);border-color:#1f3d5c;box-shadow:0 10px 26px rgba(31,61,92,.26)}
.maintab.report.on .ico{background:rgba(255,255,255,.16);border-color:rgba(255,255,255,.25)}
/* panes */
main{padding-bottom:70px}
.pane{animation:fade .25s ease}
.pane[hidden]{display:none}
@keyframes fade{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.panehero{margin:22px 0 6px;border-radius:18px;padding:22px 24px;border:1px solid #cfe3d7;
background:linear-gradient(135deg,#e9f4ee 0%,#fbf8ef 70%)}
.panehero.large{background:linear-gradient(135deg,#e9f0f7 0%,#fbf8ef 70%);border-color:#cbdbea}
.panehero.scalp{background:linear-gradient(135deg,#fdf1dc 0%,#fbf3ea 70%);border-color:#ecd2a2}
.panehero h2{font-size:25px;line-height:1.2}
.panehero p{margin:8px 0 0;color:#3d4d47;font-size:13.5px;max-width:92ch}
.panehero .heroStats{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}
.hstat{background:#fff;border:1px solid var(--line);border-radius:10px;padding:7px 12px;font-size:12px;color:var(--muted)}
.hstat b{display:block;font-size:17px;color:var(--ink);font-variant-numeric:tabular-nums;font-weight:700}
h2.sec{font-size:21px;margin:34px 0 4px;display:flex;align-items:center;gap:10px;position:relative;padding-left:14px}
h2.sec::before{content:"";position:absolute;left:0;top:4px;bottom:4px;width:4px;border-radius:3px;background:var(--gold)}
h2.sec .count{font:600 12px/1 ui-sans-serif,system-ui;background:#fff;
border:1px solid var(--line);border-radius:999px;padding:4px 10px;color:var(--muted)}
.lede{color:var(--muted);font-size:13px;margin:6px 0 14px;max-width:86ch}
/* cards */
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(272px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:15px 16px 14px;
cursor:pointer;transition:transform .15s,box-shadow .15s,border-color .15s;position:relative;overflow:hidden}
.card::before{content:"";position:absolute;left:0;top:0;right:0;height:3px;
background:linear-gradient(90deg,var(--green),#7fbf9f)}
.card:hover{transform:translateY(-2px);box-shadow:0 12px 28px rgba(19,36,30,.11);border-color:#cbc4b4}
.card.alertcard::before{background:linear-gradient(90deg,var(--gold),#e7bd6d)}
.card .sym{font:700 11px/1 ui-monospace,SFMono-Regular,Menlo,monospace;color:var(--muted);letter-spacing:.5px}
.card h3{font-size:16.5px;margin:6px 0 3px;line-height:1.28}
.card .ind{font-size:11.5px;color:var(--muted);margin-bottom:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.metrics{display:flex;gap:10px 12px;flex-wrap:wrap;color:var(--muted);font-size:12px}
.metrics b{color:var(--ink);font-weight:700;font-variant-numeric:tabular-nums}
.why{margin-top:10px;font-size:12px;color:#46564f;border-top:1px dashed var(--line);padding-top:8px;line-height:1.45}
.why b{color:var(--ink)}
.techline{margin-top:7px;font-size:11.5px;color:#5c6b66}
.techline b{font-weight:600;color:#33413c}
.tier{position:absolute;top:12px;right:12px;width:23px;height:23px;border-radius:50%;
display:grid;place-items:center;font:700 11px/1 ui-sans-serif;color:#fff;box-shadow:0 2px 6px rgba(0,0,0,.15)}
.tA{background:var(--green)} .tB{background:var(--blue)} .tC{background:#938b7e} .tD{background:#a5332a}
.alertpill{display:inline-block;font:700 10px/1 ui-sans-serif;letter-spacing:.6px;text-transform:uppercase;
color:#7a5310;background:var(--gold-l);border:1px solid #ecd9a8;border-radius:5px;padding:3px 6px;margin-left:6px;vertical-align:2px}
.mktpill{display:inline-block;font:700 10px/1 ui-sans-serif;letter-spacing:.5px;text-transform:uppercase;
color:var(--blue);background:#e9f1f8;border:1px solid #cbdbeb;border-radius:5px;padding:3px 6px;margin-left:6px;vertical-align:2px}
.newsflag{display:inline-block;margin-top:8px;font-size:11.5px;padding:3px 8px;border-radius:6px}
.newsflag.risk{background:var(--red-l);color:var(--red);border:1px solid #f0cecb}
.newsflag.ok{background:var(--green-l);color:var(--green);border:1px solid #cfe4d8}
.newbadge{display:inline-block;font:600 10px/1 ui-sans-serif;letter-spacing:.6px;
text-transform:uppercase;color:var(--green);border:1px solid #cfe4d8;background:#eef7f1;
border-radius:4px;padding:3px 5px;margin-left:6px;vertical-align:2px}
/* stat boxes + charts */
.pfstats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0 14px}
.pfstat{background:#fff;border:1px solid var(--line);border-left:3px solid var(--green);border-radius:11px;padding:10px 13px}
.pfstat span{display:block;font-size:10.5px;letter-spacing:.5px;text-transform:uppercase;color:var(--muted)}
.pfstat b{font-size:19px;font-variant-numeric:tabular-nums;line-height:1.45}
.pfstat small{display:block;font-size:11px;color:var(--muted);line-height:1.35}
.pos{color:var(--green)} .neg{color:var(--red)}
.pfhero{background:linear-gradient(135deg,#f2f9f5,#fff);border:1px solid #cfe3d7;border-left:4px solid var(--green);
border-radius:12px;padding:13px 16px;margin:8px 0 6px}
.pfhero p{margin:0;font-size:14px;line-height:1.62;color:#31423b;max-width:98ch}
.pfhero .pfhero-sub{color:var(--muted);font-size:13px;margin-top:4px}
.chartwrap{background:#fff;border:1px solid var(--line);border-radius:14px;padding:10px 8px 6px;margin:10px 0 4px}
.pfsvg{display:block;width:100%;height:auto;max-height:280px}
.pflegend{display:flex;flex-wrap:wrap;gap:8px 18px;padding:4px 10px 4px;font-size:12px;color:var(--muted)}
.pflegend span{display:flex;align-items:center;gap:6px}
.pflegend i{display:inline-block;width:16px;height:3px;border-radius:2px}
.pflegend i.dash{background:none;border-top:2px dashed #c9c3b6;height:0}
.pfbar{display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between;margin:10px 0 6px}
.pfamt{font-size:12.5px;color:var(--muted);display:flex;align-items:center;gap:8px}
.pfamt input{width:110px;padding:7px 9px;border:1px solid var(--line);border-radius:8px;background:#fff;font:inherit;color:var(--ink);text-align:right}
.pfnote{font-size:12.5px;color:var(--muted);margin:10px 0 0;border-left:3px solid var(--gold);padding-left:10px}
details.pfmore{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 16px;margin:14px 0 0}
details.pfmore summary{cursor:pointer;font:600 14px/1.4 Georgia,serif}
details.pfmore h4{margin:16px 0 6px;font-size:13.5px}
.pfyear{background:#fff;border:1px solid var(--line);border-radius:10px}
.runs{width:100%;font-size:13px;border-collapse:collapse}
.runs td,.runs th{padding:8px;border-bottom:1px solid var(--line);text-align:left}
.runs td:first-child{font-family:ui-monospace,Menlo,monospace;font-size:12px}
.runs tr:last-child td{border-bottom:0}
.livebox{margin-top:12px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 15px}
.livebox h4{font-size:14px;margin-bottom:4px}
/* controls + tables */
.controls{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:12px 0}
input[type=search]{flex:1 1 240px;max-width:340px;padding:9px 12px;border:1px solid var(--line);
border-radius:9px;background:#fff;font:inherit;color:var(--ink)}
input[type=search]:focus{outline:2px solid #bfe0cf;border-color:#8cc5aa}
label.toggle{font-size:12.5px;color:var(--muted);display:flex;gap:6px;align-items:center;cursor:pointer}
.tablewrap{overflow:auto;max-height:74vh;border:1px solid var(--line);border-radius:14px;background:#fff;
box-shadow:0 6px 18px rgba(19,36,30,.04)}
table{border-collapse:collapse;width:100%;font-size:12.5px}
thead th{position:sticky;top:0;background:#f6f1e5;border-bottom:1px solid var(--line);
padding:10px 8px;text-align:right;font:600 11.5px/1.2 ui-sans-serif;color:#3e4d47;
cursor:pointer;white-space:nowrap;z-index:2}
thead th:hover{background:#efe8d8}
thead th:nth-child(1),thead th:nth-child(2){text-align:left}
tbody td{padding:7px 8px;border-bottom:1px solid #f2efe7;text-align:right;white-space:nowrap}
tbody td:first-child{font:700 11.5px/1 ui-monospace,Menlo,monospace;text-align:left;color:#2f4e42}
tbody td:nth-child(2){text-align:left;max-width:290px;overflow:hidden;text-overflow:ellipsis}
tbody tr{cursor:pointer}
tbody tr:nth-child(even){background:#fcfaf5}
tbody tr:hover{background:#f4f1e6}
tbody tr.alertrow{background:#fdf6e3}
tbody tr.alertrow:hover{background:#faefd0}
tbody tr.flagged td:first-child::after{content:" •";color:var(--red)}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:4px 0 10px}
.tab{background:#fff;border:1px solid var(--line);border-radius:999px;padding:7px 14px;
font-size:12.5px;cursor:pointer;color:var(--muted);font-family:inherit;transition:all .12s}
.tab b{color:var(--ink);font-weight:700;margin-left:5px}
.tab:hover{border-color:#c9c2b2;color:var(--ink)}
.tab.on{background:var(--green-d);border-color:var(--green-d);color:#fff}
.tab.on b{color:#fff}
.tab.gold.on{background:#7a4c0c;border-color:#7a4c0c}
.backlink{background:none;border:none;padding:0;font-size:11px;color:var(--blue);cursor:pointer;white-space:nowrap}
.ptbar{height:6px;background:#efede5;border-radius:99px;overflow:hidden;margin-top:3px}
.ptbar i{display:block;height:100%;border-radius:99px;background:var(--green)}
.up{color:var(--green);font-weight:700}
.down{color:var(--red);font-weight:700}
.star{color:#c8920a;font-size:13px;cursor:help}
.score{font-weight:800}
.s-good{color:var(--green)} .s-mid{color:var(--amber)} .s-bad{color:var(--muted)}
.muted{color:var(--muted)}
.pill{display:inline-block;min-width:18px;padding:2px 6px;border-radius:5px;font-weight:700;color:#fff;font-size:11px}
/* momentum */
.warnbanner{display:flex;gap:12px;align-items:flex-start;margin:16px 0 4px;padding:13px 16px;border-radius:13px;
background:linear-gradient(135deg,#fff5e2,#fdecea);border:1px solid #efcfa0;color:#5b3a10;font-size:13px;line-height:1.55}
.warnbanner b{color:#7a3d0a}
.warnbanner .wico{font-size:20px;line-height:1}
.bestcall{background:linear-gradient(135deg,#0b422f,#12694b);color:#fff;border-radius:16px;padding:18px 20px;margin:14px 0 4px;
box-shadow:0 12px 28px rgba(11,66,47,.24)}
.bestcall .bhead{font:700 11px/1 ui-sans-serif;letter-spacing:1.2px;text-transform:uppercase;color:#f0c66c}
.bestcall h3{font-size:22px;margin:6px 0 4px;color:#fff}
.bestcall p{margin:0;font-size:13px;color:#d7e6df;max-width:90ch}
.bestcall .bstats{display:flex;gap:22px;flex-wrap:wrap;margin-top:12px}
.bestcall .bstat span{display:block;font-size:10.5px;letter-spacing:.5px;text-transform:uppercase;color:#b9d3c7}
.bestcall .bstat b{font-size:21px;font-variant-numeric:tabular-nums}
.motabs{display:flex;gap:7px;flex-wrap:wrap;margin:16px 0 10px}
.motab{background:#fff;border:1px solid var(--line);border-radius:11px;padding:8px 13px;cursor:pointer;
font-family:inherit;font-size:12.5px;color:var(--ink);display:flex;gap:7px;align-items:center;transition:all .12s}
.motab:hover{border-color:#d6b67c;box-shadow:0 4px 12px rgba(19,36,30,.07)}
.motab.on{background:#5c2c07;border-color:#5c2c07;color:#fff}
.motab small{font-size:11px;color:var(--muted)}
.motab.on small{color:#f3d6a6}
.modetail{background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px 18px;margin-top:8px;
box-shadow:0 8px 22px rgba(19,36,30,.05)}
.mohead{display:flex;gap:12px;align-items:flex-start;justify-content:space-between;flex-wrap:wrap}
.mohead h3{font-size:19px}
.mohead .mtag{font-size:13px;color:var(--muted);margin-top:4px}
.mochips{display:flex;gap:7px;flex-wrap:wrap;margin:12px 0 4px}
.mochip{background:var(--soft);border:1px solid var(--line);border-radius:8px;padding:5px 9px;font-size:11.5px;color:var(--muted)}
.mochip b{color:var(--ink)}
.morules{margin:8px 0 0;padding-left:20px;font-size:13px;color:#3d4d47}
.morules li{margin-bottom:5px}
.picktable{width:100%;border-collapse:collapse;font-size:12.5px}
.picktable th{text-align:right;font:600 11px/1.2 ui-sans-serif;color:#4a5a54;padding:8px 7px;background:#f8f4ea;border-bottom:1px solid var(--line);white-space:nowrap}
.picktable th:nth-child(1),.picktable th:nth-child(2),.picktable th:nth-child(3){text-align:left}
.picktable td{padding:8px 7px;border-bottom:1px solid #f2efe7;text-align:right;white-space:nowrap}
.picktable td:nth-child(1),.picktable td:nth-child(2),.picktable td:nth-child(3){text-align:left}
.picktable td:nth-child(2){max-width:220px;overflow:hidden;text-overflow:ellipsis}
.picktable tr[data-sym]{cursor:pointer}
.picktable tr[data-sym]:hover{background:#f6f2e7}
.besttag{display:inline-block;font:700 10px/1 ui-sans-serif;letter-spacing:.6px;text-transform:uppercase;
background:var(--green-l);color:var(--green);border:1px solid #cfe4d8;border-radius:5px;padding:3px 6px;margin-left:6px}
.emptybox{background:#fff;border:1px dashed #cfc8b8;border-radius:12px;padding:14px 16px;color:var(--muted);font-size:13px}
/* news + shared */
.newslist{list-style:none;margin:0;padding:0}
.newslist li{padding:9px 0;border-bottom:1px solid var(--line)}
.newslist li:last-child{border:0}
.newslist a{font-size:13.5px;color:var(--ink)}
.newslist .meta{font-size:11.5px;color:var(--muted);margin-top:3px}
.newsgrid{display:grid;grid-template-columns:1.4fr 1fr;gap:22px}
@media(max-width:820px){.newsgrid{grid-template-columns:1fr}}
.newsbox{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:15px 17px}
.newsbox h4{font-size:14px;margin-bottom:4px}
.tag{font:600 10px/1 ui-sans-serif;letter-spacing:.5px;text-transform:uppercase;padding:2px 5px;border-radius:4px;margin-left:6px}
.tag.risk{background:var(--red-l);color:var(--red)} .tag.positive{background:var(--green-l);color:var(--green)}
details.legend{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 18px;margin-top:14px}
details.legend summary{cursor:pointer;font:600 14px/1.4 Georgia,serif}
details.legend p,details.legend li{font-size:13px;color:#41504b;max-width:88ch}
details.legend h4{margin:14px 0 4px;font-size:13.5px}
details.legend ul{margin:6px 0;padding-left:20px}
/* drawer */
.drawer{position:fixed;top:0;right:0;height:100%;width:min(580px,100%);background:#fff;
border-left:1px solid var(--line);box-shadow:-14px 0 44px rgba(19,36,30,.16);
transform:translateX(102%);transition:transform .24s ease;overflow-y:auto;z-index:40;padding:22px 24px 64px}
.drawer.open{transform:none}
.backdrop{position:fixed;inset:0;background:rgba(10,35,26,.36);opacity:0;pointer-events:none;transition:opacity .2s;z-index:30}
.backdrop.open{opacity:1;pointer-events:auto}
.drawer .head{display:flex;justify-content:space-between;gap:14px;align-items:flex-start}
.drawer h2{font-size:21px;line-height:1.25}
.close{background:var(--soft);border:1px solid var(--line);border-radius:8px;width:30px;height:30px;font-size:16px;cursor:pointer;color:var(--muted);flex:none}
.verdict{background:var(--soft);border:1px solid var(--line);border-radius:11px;padding:11px 13px;margin:14px 0;font-size:13px;color:#33413c}
.bar{margin:11px 0}
.bar .top{display:flex;justify-content:space-between;font-size:12.5px;margin-bottom:4px}
.bar .top b{font-variant-numeric:tabular-nums}
.track{height:7px;background:#efede5;border-radius:99px;overflow:hidden}
.fill{height:100%;border-radius:99px}
.bar .hint{font-size:11.5px;color:var(--muted);margin-top:4px}
.kv{display:grid;grid-template-columns:1fr 1fr;gap:8px 14px;margin:10px 0}
.kv div{font-size:12.5px;border-bottom:1px dotted var(--line);padding-bottom:5px}
.kv span{color:var(--muted);display:block;font-size:11px}
.drawer h4{margin:20px 0 6px;font-size:14px;border-bottom:1px solid var(--line);padding-bottom:5px}
.flags{list-style:none;padding:0;margin:6px 0}
.flags li{font-size:12.5px;padding:6px 9px;background:#fdf4f2;border-left:2px solid var(--red);border-radius:0 6px 6px 0;margin-bottom:5px;color:#5c3a35}
.checks{list-style:none;padding:0;margin:6px 0}
.checks li{font-size:12.5px;padding-left:20px;position:relative;margin-bottom:7px;color:#3c4a45}
.checks li::before{content:"☐";position:absolute;left:0;color:var(--muted)}
.spark{display:block;margin:6px 0 2px}
footer{margin-top:40px;font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:16px;line-height:1.6}
@media(max-width:850px){
.tabbuttons{grid-template-columns:1fr;gap:8px;padding:10px 0}
.maintab{padding:9px 11px}
.maintab .ico{width:34px;height:34px;font-size:17px}
.maintab .num{display:none}
}
@media(max-width:700px){
h1{font-size:24px} .wrap{padding:0 13px} .drawer{padding:18px 16px 52px}
.tablewrap{max-height:none} .panehero{padding:17px 16px}
h2.sec{font-size:18px}
}
</style>
<style>
/* ===== v2 theme: calm editorial data UI ===== */
:root{--ink:#16211d;--ink2:#35433d;--muted:#68756e;--paper:#f4f1e9;--card:#fffefa;--card2:#fffefa;
--line:#e2dccd;--line2:#cfc7b4;--green:#0e6a4b;--green-d:#0b4534;--green-l:#e6f1ea;--gold:#b07b22;--gold-l:#f8f0dd;
--amber:#8a5a12;--red:#b03a30;--red-l:#faeae8;--blue:#255d8a;--blue-l:#e9f0f7;--soft:#f6f3ea;
--brass:#a9761f;--brass-soft:#f8f0dd;--forest-deep:#082e23;--navy:#12233c;
--serif:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,"Times New Roman",serif;
--shadow:0 1px 2px rgba(22,33,29,.04),0 10px 26px -16px rgba(22,33,29,.28)}
body{background:var(--paper);color:var(--ink);font:14.5px/1.6 "Inter","Segoe UI",system-ui,-apple-system,Roboto,sans-serif;
font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
h1,h2,h3,h4,details summary{font-family:var(--serif);font-weight:600;letter-spacing:-.01em}
a{color:var(--blue)} a:hover{text-decoration:none;border-bottom:1px solid currentColor}
.wrap{max-width:1240px;padding:0 24px}
/* header */
header.top{background:var(--forest-deep);color:#f2efe4;padding:24px 0 20px;border-bottom:none;position:relative}
header.top::after{content:"";position:absolute;left:0;right:0;bottom:0;height:2px;
background:linear-gradient(90deg,var(--brass) 0,#d8b168 30%,rgba(216,177,104,.12) 75%,transparent 100%)}
.kicker{font:700 10.5px/1 "Inter",system-ui;letter-spacing:.17em;text-transform:uppercase;color:#d9b56c;margin-bottom:10px}
h1{font-size:31px;color:#faf7ee;line-height:1.08;letter-spacing:-.02em}
.tagline{color:#b5c9bf;font-size:13px;margin-top:9px;max-width:74ch;line-height:1.55}
.headmeta{color:#a3bbb0;font-size:12px;line-height:1.6}
#asof b{color:#f2ede0}
.headlinks a{color:#e3bd72;font-weight:600;font-size:12.5px;border-bottom:1px solid rgba(227,189,114,.35)}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin-top:18px}
.chip{background:rgba(255,255,255,.045);border:1px solid rgba(255,255,255,.12);border-radius:6px;
padding:4px 10px;font-size:11.5px;color:#a9c0b5;backdrop-filter:none}
.chip b{color:#f3efe3;font-weight:600;margin-left:3px}
.chip.warn{background:rgba(217,181,108,.12);border-color:rgba(217,181,108,.34);color:#ecd29a}
/* tabs */
nav.tabsbar{background:rgba(244,241,233,.92);backdrop-filter:blur(10px);border-bottom:1px solid var(--line);box-shadow:none;z-index:25}
.tabbuttons{display:flex;gap:6px;padding:10px 0}
.maintab{flex:1 1 0;min-width:0;background:transparent;border:1px solid transparent;border-radius:11px;
padding:9px 12px;gap:11px;transition:background .15s,border-color .15s,box-shadow .15s}
.maintab:hover{background:#fff;border-color:var(--line);box-shadow:none;transform:none}
.maintab .ico{width:34px;height:34px;border-radius:9px;background:var(--green-l);border:none;flex:none}
.maintab .ico svg{width:18px;height:18px;fill:none;stroke:var(--green);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.maintab .t1{font-family:var(--serif);font-size:15.5px;font-weight:600;letter-spacing:-.01em}
.maintab .t2{font-size:11px;color:var(--muted);margin-top:2px;line-height:1.35}
.maintab.on{background:#fff;border-color:var(--line2);color:var(--ink);box-shadow:var(--shadow)}
.maintab.on .t2{color:var(--muted)}
.maintab.on .ico{background:var(--forest)}
.maintab.on .ico svg{stroke:#f4efe2}
.maintab.scalp .ico{background:var(--brass-soft);border:none}
.maintab.scalp .ico svg{stroke:var(--brass)}
.maintab.scalp.on{background:#fff;border-color:var(--line2);box-shadow:var(--shadow)}
.maintab.scalp.on .t2{color:var(--muted)}
.maintab.scalp.on .ico{background:#7a4a0c}
.maintab.scalp.on .ico svg{stroke:#f8ecd2}
/* pane hero */
main{padding-bottom:80px}
.panehero{margin:26px 0 10px;border-radius:18px;padding:28px 30px;border:1px solid var(--line);
background:var(--card);box-shadow:var(--shadow);display:grid;grid-template-columns:1.12fr .88fr;gap:30px;align-items:start}
.panehero.large,.panehero.scalp{background:var(--card);border-color:var(--line)}
.panehero.scalp{grid-template-columns:1fr;gap:0}
.overline{font:700 10.5px/1.3 "Inter",system-ui;letter-spacing:.15em;text-transform:uppercase;color:var(--green);margin-bottom:10px}
.panehero.large .overline{color:var(--blue)}
.panehero.scalp .overline{color:var(--brass)}
.panehero h2{font-size:29px;line-height:1.12;letter-spacing:-.02em}
.panehero p{margin:11px 0 0;color:var(--ink2);font-size:13.5px;max-width:60ch;line-height:1.6}
.heroCopy{display:flex;flex-direction:column;min-width:0}
.heroStats{display:grid;grid-template-columns:repeat(auto-fit,minmax(112px,1fr));gap:0;margin-top:22px;border-top:1px solid var(--line)}
.hstat{background:none;border:none;border-radius:0;padding:13px 14px 0 0;font-size:11px;color:var(--muted);line-height:1.4}
.hstat b{display:block;font-size:17px;color:var(--ink);font-variant-numeric:tabular-nums;font-weight:650;margin-bottom:2px;letter-spacing:-.01em}
.heroPickHost{min-width:0}
.heroPick{background:linear-gradient(160deg,#0b4534,#0a3a2c);color:#eef3ee;border-radius:14px;padding:18px 20px 16px;
border:1px solid rgba(255,255,255,.07);cursor:pointer;transition:transform .16s,box-shadow .16s}
.heroPick:hover{transform:translateY(-2px);box-shadow:0 14px 30px -18px rgba(8,46,35,.7)}
.heroPick .hp-top{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.heroPick .hp-label{font:700 10px/1 "Inter",system-ui;letter-spacing:.16em;text-transform:uppercase;color:#d9b56c}
.heroPick .hp-rank{font-size:10.5px;color:#9fb8ac;text-transform:uppercase;letter-spacing:.06em}
.heroPick h3{font-family:var(--serif);font-size:21px;color:#faf7ee;margin:9px 0 2px;line-height:1.2}
.heroPick .hp-sym{font:600 11px ui-monospace,Menlo,monospace;color:#b9cfc4;letter-spacing:.05em}
.heroPick .hp-score{display:flex;align-items:baseline;gap:9px;margin:13px 0 12px}
.heroPick .hp-score b{font-family:var(--serif);font-size:42px;line-height:1;color:#fff;font-weight:600;letter-spacing:-.02em}
.heroPick .hp-score span{font-size:11px;color:#a9c2b6}
.heroPick .hp-bars{display:grid;gap:7px}
.heroPick .hp-bar{display:grid;grid-template-columns:68px 1fr 34px;align-items:center;gap:9px;font-size:11px;color:#b9cfc4}
.heroPick .hp-bar i{display:block;height:4px;border-radius:99px;background:rgba(255,255,255,.14);position:relative;overflow:hidden}
.heroPick .hp-bar i em{position:absolute;top:0;bottom:0;left:0;background:#e3bd72;border-radius:99px}
.heroPick .hp-bar b{color:#f4efe2;text-align:right;font-weight:600;font-variant-numeric:tabular-nums}
.heroPick .hp-why{font-size:11.5px;color:#b9cfc4;margin-top:12px;line-height:1.5;border-top:1px solid rgba(255,255,255,.1);padding-top:10px}
.heroPick .hp-go{display:inline-block;margin-top:12px;font-size:11.5px;font-weight:600;color:#e3bd72}
.heroPick.large{background:linear-gradient(160deg,#173650,#10263a)}
.heroPick.large .hp-label{color:#a9cbe6}
.heroPick.large .hp-bar i em{background:#9cc4e4}
.heroPick.large .hp-go{color:#a9cbe6}
/* jump nav */
.jump{display:flex;flex-wrap:wrap;gap:6px;margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}
.jump a{font-size:11.5px;font-weight:600;color:var(--ink2);background:var(--soft);border:1px solid var(--line);
border-radius:7px;padding:5px 11px;text-decoration:none}
.jump a:hover{background:#fff;border-color:var(--line2);color:var(--ink)}
[id^="s-"]{scroll-margin-top:92px}
/* section heads */
h2.sec{font-size:23px;margin:48px 0 6px;padding:0 0 11px;border-bottom:1px solid var(--line);
letter-spacing:-.015em;display:flex;align-items:baseline;justify-content:space-between;gap:12px;flex-wrap:wrap}
h2.sec::before{display:none}
h2.sec .count{font:600 11px/1.4 "Inter",system-ui;background:none;border:none;border-radius:0;
padding:0;color:var(--muted);letter-spacing:.01em;text-align:right}
.lede{color:var(--muted);font-size:13px;margin:11px 0 16px;max-width:80ch;line-height:1.62}
h3.subhead{font-family:var(--serif);font-size:18px;font-weight:600;margin:36px 0 4px;letter-spacing:-.012em}
h4.sub4{font-family:var(--serif);font-size:14.5px;font-weight:600;margin:20px 0 6px}
/* cards */
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(282px,1fr));gap:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 16px 15px;
box-shadow:0 1px 2px rgba(22,33,29,.03);transition:transform .16s,box-shadow .16s,border-color .16s;overflow:visible}
.card::before{display:none}
.card:hover{transform:translateY(-2px);box-shadow:0 14px 30px -18px rgba(22,33,29,.4);border-color:var(--line2)}
.card.alertcard{background:linear-gradient(180deg,#fffdf6,#fffefa);border-color:#dec99d}
.card.alertcard::before{display:none}
.card .sym{font:600 10.5px/1.4 ui-monospace,Menlo,monospace;letter-spacing:.08em;color:var(--muted);
display:flex;align-items:center;gap:5px;flex-wrap:wrap;padding-right:34px}
.card h3{font-size:17px;margin:8px 0 2px;line-height:1.25;padding-right:26px}
.card .ind{font-size:11.5px;color:var(--muted);margin-bottom:13px}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:9px 10px;color:var(--muted);font-size:10.5px;
border-top:1px solid var(--line);padding-top:11px;letter-spacing:.02em}
.metrics span{display:flex;flex-direction:column;gap:1px;min-width:0}
.metrics i{font-style:normal;text-transform:uppercase;font-size:9.5px;letter-spacing:.08em;color:var(--muted)}
.metrics b{font-size:13.5px;color:var(--ink);font-weight:650;letter-spacing:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.why{margin-top:12px;font-size:12px;color:var(--ink2);border-top:1px solid var(--line);padding-top:10px;line-height:1.52}
.techline{margin-top:8px;font-size:11.5px;color:var(--muted);border-top:1px solid var(--line);padding-top:8px}
.tier{top:14px;right:14px;width:22px;height:22px;border-radius:6px;display:grid;place-items:center;
font:700 10.5px/1 "Inter",sans-serif;color:#fff;box-shadow:none}
.tA{background:var(--forest)} .tB{background:var(--blue)} .tC{background:#938b7e} .tD{background:#a5332a}
.alertpill,.mktpill,.newbadge{display:inline-block;font:700 9.5px/1 "Inter",sans-serif;letter-spacing:.07em;
text-transform:uppercase;border-radius:4px;padding:3px 6px;margin-left:0;vertical-align:1px}
.alertpill{color:#7a5310;background:var(--gold-l);border:1px solid #ecd9a8}
.mktpill{color:var(--blue);background:var(--blue-l);border:1px solid #cbdbeb}
.newbadge{color:var(--green);background:var(--green-l);border:1px solid #cfe4d8}
.newsflag{border-radius:7px;font-size:11.5px;margin-top:9px}
/* stat boxes + charts */
.pfstats{display:grid;grid-template-columns:repeat(auto-fit,minmax(136px,1fr));gap:12px;margin:14px 0}
.pfstat{background:var(--card);border:1px solid var(--line);border-left:none;border-radius:12px;padding:12px 14px}
.pfstat span{display:block;font:600 10px/1.3 "Inter",system-ui;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.pfstat b{display:block;font-size:21px;font-variant-numeric:tabular-nums;line-height:1.35;margin:3px 0 2px;font-weight:650;letter-spacing:-.01em}
.pfstat small{display:block;font-size:11px;color:var(--muted);line-height:1.4}
.pos{color:var(--green)} .neg{color:var(--red)}
.pfhero{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--green);border-radius:12px;padding:14px 18px;margin:8px 0 6px}
.pfhero p{margin:0;font-size:13.5px;line-height:1.65;color:var(--ink2);max-width:95ch}
.pfhero .pfhero-sub{color:var(--muted);font-size:12.5px;margin-top:5px}
.chartwrap{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 10px 8px;margin:12px 0 4px}
.pfsvg{display:block;width:100%;height:auto;max-height:300px}
.pflegend{display:flex;flex-wrap:wrap;gap:8px 20px;padding:6px 12px 6px;font-size:12px;color:var(--muted)}
.pflegend b{color:var(--ink)}
.pfbar{margin:12px 0 8px}
.pfamt{font-size:12.5px;color:var(--muted)}
.pfamt input{width:110px;padding:7px 10px;border:1px solid var(--line);border-radius:9px;background:var(--card);font:inherit;color:var(--ink);text-align:right}
.pfamt input:focus{outline:none;border-color:#8bb9a3;box-shadow:0 0 0 3px rgba(14,106,75,.12)}
.pfnote{font-size:12px;color:var(--muted);margin:12px 0 0;border-left:2px solid var(--brass);padding-left:12px;line-height:1.6}
.pfyear{border-radius:10px}
.runs{width:100%;font-size:12.5px;border-collapse:collapse}
.runs td,.runs th{padding:8px 9px;border-bottom:1px solid #f1ede3;text-align:left;vertical-align:top;white-space:normal;overflow-wrap:break-word}
.runs th{font:650 10px/1.3 "Inter",system-ui;letter-spacing:.08em;text-transform:uppercase;color:var(--muted);border-bottom:1px solid var(--line2)}
.runs td:first-child{font-family:inherit;font-size:12.5px}
.runs tr:last-child td{border-bottom:0}
.livebox{margin-top:14px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:15px 18px}
.livebox h4{font-size:15px;margin-bottom:4px}
/* controls + tables */
.controls{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:14px 0}
input[type=search]{flex:1 1 250px;max-width:350px;padding:9px 13px;border:1px solid var(--line);
border-radius:10px;background:var(--card);font:inherit;color:var(--ink)}
input[type=search]::placeholder{color:#9aa49e}
input[type=search]:focus{outline:none;border-color:#8bb9a3;box-shadow:0 0 0 3px rgba(14,106,75,.12)}
label.toggle{font-size:12.5px;color:var(--muted);gap:7px}
label.toggle input{accent-color:var(--green)}
.tablewrap{overflow:auto;max-height:74vh;border:1px solid var(--line);border-radius:14px;background:var(--card);
box-shadow:0 1px 2px rgba(22,33,29,.03)}
table{border-collapse:collapse;width:100%;font-size:12.5px}
thead th{position:sticky;top:0;background:#f7f4ec;border-bottom:1px solid var(--line2);
padding:11px 9px;text-align:right;font:650 10.5px/1.25 "Inter",system-ui;letter-spacing:.07em;text-transform:uppercase;
color:var(--muted);cursor:pointer;white-space:nowrap;z-index:2}
thead th:hover{background:#f0ecdf;color:var(--ink)}
thead th:nth-child(1),thead th:nth-child(2){text-align:left}
tbody td{padding:9px 9px;border-bottom:1px solid #f1ede3;text-align:right;white-space:nowrap}
tbody td:first-child{font:600 11.5px/1.4 ui-monospace,Menlo,monospace;text-align:left;color:var(--ink)}
tbody td:nth-child(2){text-align:left;max-width:300px;overflow:hidden;text-overflow:ellipsis}
tbody tr{cursor:pointer}
tbody tr:nth-child(even){background:transparent}
tbody tr:hover{background:#f8f6ef}
tbody tr.alertrow{background:#fdf9ee}
tbody tr.alertrow:hover{background:#faf4e2}
tbody tr:last-child td{border-bottom:0}
tbody tr.flagged td:first-child::after{content:"\2022";color:var(--red);margin-left:4px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:4px 0 12px}
.tab{background:var(--card);border:1px solid var(--line);border-radius:9px;padding:6px 12px;
font:600 12px/1.3 "Inter",system-ui;cursor:pointer;color:var(--muted);transition:all .12s}
.tab b{color:var(--ink);font-weight:700;margin-left:6px;font-variant-numeric:tabular-nums}
.tab:hover{border-color:var(--line2);color:var(--ink)}
.tab.on{background:var(--ink);border-color:var(--ink);color:#f7f4ec}
.tab.on b{color:#e3bd72}
.tab.gold.on{background:#7a4c0c;border-color:#7a4c0c}
.backlink{font-size:11px}
.ptbar{height:5px;background:#efece2;border-radius:99px;overflow:hidden;margin-top:3px}
.ptbar i{background:var(--green)}
.up{color:var(--green);font-weight:700} .down{color:var(--red);font-weight:700}
.star{color:#b8860b;font-size:13px;cursor:help}
.score{font-weight:800}
.muted{color:var(--muted)}
.pill{display:inline-block;min-width:18px;padding:2px 6px;border-radius:4px;font:700 10.5px/1.4 "Inter",sans-serif;color:#fff}
/* momentum */
.warnbanner{gap:12px;margin:18px 0 4px;padding:14px 18px;border-radius:12px;background:#fbf4e3;
border:1px solid #e8d6ae;color:#5b431a;font-size:12.5px;line-height:1.6}
.warnbanner b{color:#7a3d0a}
.warnbanner .wico{flex:none;width:20px;height:20px;margin-top:1px}
.warnbanner .wico svg{width:20px;height:20px;fill:none;stroke:#a9761f;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.bestcall{background:var(--forest-deep);color:#f1efe5;border-radius:16px;padding:22px 24px;margin:16px 0 6px;
box-shadow:0 18px 40px -28px rgba(8,46,35,.8);border:1px solid rgba(255,255,255,.06)}
.bestcall.navy{background:var(--navy);box-shadow:0 18px 40px -28px rgba(18,35,60,.85)}
.bestcall .bhead{font:700 10.5px/1.3 "Inter",system-ui;letter-spacing:.16em;text-transform:uppercase;color:#d9b56c}
.bestcall.navy .bhead{color:#a9cbe6}
.bestcall h3{font-family:var(--serif);font-size:25px;margin:8px 0 6px;color:#faf7ee;letter-spacing:-.015em}
.bestcall p{margin:0;font-size:13px;color:#bdd0c6;max-width:92ch;line-height:1.65}
.bestcall p b{color:#faf7ee}
.bestcall h3 .moico{width:23px;height:23px;margin-right:7px;vertical-align:-2px}
.mohead h3 .moico{width:19px;height:19px;margin-right:5px}
.bestcall .bstats{display:flex;gap:0;flex-wrap:wrap;margin-top:18px;border-top:1px solid rgba(255,255,255,.12);padding-top:14px}
.bestcall .bstat{padding:0 26px 0 0;margin-right:26px;border-right:1px solid rgba(255,255,255,.1)}
.bestcall .bstat:last-child{border-right:none;margin-right:0}
.bestcall .bstat span{display:block;font:600 10px/1.3 "Inter",system-ui;letter-spacing:.1em;text-transform:uppercase;color:#9fb8ac}
.bestcall.navy .bstat span{color:#8fa8bf}
.bestcall .bstat b{font-size:23px;font-weight:600;font-variant-numeric:tabular-nums;color:#faf7ee;line-height:1.35}
.motabs{display:flex;gap:7px;flex-wrap:wrap;margin:16px 0 12px}
.motab{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 13px;cursor:pointer;
font:600 12.5px/1.3 "Inter",system-ui;color:var(--ink);display:flex;gap:7px;align-items:center;transition:all .12s}
.motab:hover{border-color:#d6b67c;box-shadow:0 6px 16px -12px rgba(22,33,29,.5)}
.motab.on{background:#7a4c0c;border-color:#7a4c0c;color:#fff}
.motab small{font:500 11px/1.3 "Inter",system-ui;color:var(--muted);margin-left:4px}
.motab.on small{color:#f3d6a6}
.moico{width:17px;height:17px;flex:none;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;vertical-align:-3px}
.modetail{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px 22px;margin-top:8px;
box-shadow:var(--shadow)}
.mohead h3{font-size:21px;display:flex;align-items:center;gap:4px;flex-wrap:wrap}
.mohead .mtag{font-size:13px;color:var(--muted);margin-top:5px}
.mochips{display:flex;gap:7px;flex-wrap:wrap;margin:14px 0 6px}
.mochip{background:var(--soft);border:1px solid var(--line);border-radius:7px;padding:5px 10px;font-size:11.5px;color:var(--muted)}
.mochip b{color:var(--ink)}
.morules{margin:8px 0 0;padding-left:20px;font-size:13px;color:var(--ink2);line-height:1.6}
.morules li{margin-bottom:6px}
.picktable{width:100%;border-collapse:collapse;font-size:12.5px}
.picktable th{text-align:right;font:650 10.5px/1.3 "Inter",system-ui;letter-spacing:.07em;text-transform:uppercase;
color:var(--muted);padding:11px 9px;background:#f7f4ec;border-bottom:1px solid var(--line2);white-space:nowrap}
.picktable th:nth-child(1),.picktable th:nth-child(2),.picktable th:nth-child(3){text-align:left}
.picktable td{padding:10px 9px;border-bottom:1px solid #f1ede3;text-align:right;white-space:nowrap}
.picktable td:nth-child(1),.picktable td:nth-child(2),.picktable td:nth-child(3){text-align:left}
.picktable td:nth-child(2){max-width:230px;overflow:hidden;text-overflow:ellipsis}
.picktable tr[data-sym]{cursor:pointer}
.picktable tr[data-sym]:hover{background:#f8f6ef}
.picktable tr:last-child td{border-bottom:0}
.picktable tr.reserve td{opacity:.62}
.besttag{display:inline-block;font:700 9.5px/1 "Inter",sans-serif;letter-spacing:.07em;text-transform:uppercase;
background:var(--green-l);color:var(--green);border:1px solid #cfe4d8;border-radius:4px;padding:3px 6px;margin-left:6px;vertical-align:2px}
.emptybox{background:var(--card);border:1px dashed var(--line2);border-radius:12px;padding:16px 18px;color:var(--muted);font-size:13px}
.rbadge{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:50%;font:650 11px/1 "Inter",sans-serif;
color:var(--muted);background:var(--soft);border:1px solid var(--line)}
.rbadge.on{background:var(--green);border-color:var(--green);color:#fff}
.edgeval{display:flex;flex-direction:column;align-items:flex-end;gap:3px}
.edgebar{display:block;width:74px;height:3px;border-radius:99px;background:#efece2;overflow:hidden}
.edgebar i{display:block;height:100%;background:var(--green);border-radius:99px}
.benchdot{display:inline-block;width:8px;height:8px;border-radius:50%;background:#c8962e;margin-right:7px;vertical-align:1px}
.vtag{display:inline-block;font:650 10px/1.4 "Inter",sans-serif;letter-spacing:.04em;border-radius:5px;padding:3px 8px;border:1px solid transparent;text-transform:capitalize}
.v-consistent{background:var(--green-l);color:var(--green);border-color:#cfe4d8}
.v-flip{background:var(--blue-l);color:var(--blue);border-color:#cbdbeb}
.v-mixed{background:var(--soft);color:var(--muted);border-color:var(--line)}
.v-failed{background:var(--red-l);color:var(--red);border-color:#f0cecb}
/* news + shared */
.newslist li{padding:10px 0;border-bottom:1px solid var(--line)}
.newslist a{font-size:13.5px;color:var(--ink)}
.newslist a:hover{color:var(--green)}
.newslist .meta{font-size:11.5px;color:var(--muted);margin-top:3px}
.newsgrid{display:grid;grid-template-columns:1.35fr 1fr;gap:20px}
.newsbox{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.newsbox h4{font-size:15px;margin-bottom:4px}
.tag{font:650 9.5px/1.3 "Inter",sans-serif;letter-spacing:.06em;padding:2px 6px;border-radius:4px;margin-left:6px;text-transform:uppercase}
details.legend,details.pfmore{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:0;margin:16px 0 0;overflow:hidden}
details.legend summary,details.pfmore summary{cursor:pointer;font-family:var(--serif);font-size:15px;font-weight:600;
padding:15px 18px;list-style:none;display:flex;justify-content:space-between;align-items:center;gap:12px}
details.legend summary::-webkit-details-marker,details.pfmore summary::-webkit-details-marker{display:none}
details.legend summary::after,details.pfmore summary::after{content:"+";font:400 19px/1 "Inter",system-ui;color:var(--muted);flex:none}
details.legend[open] summary::after,details.pfmore[open] summary::after{content:"–"}
details.legend summary{border-bottom:1px solid transparent}
details.legend[open] summary,details.pfmore[open] summary{border-bottom:1px solid var(--line)}
details.legend > :not(summary),details.pfmore > :not(summary){padding-left:18px;padding-right:18px;margin-top:0;margin-bottom:0}
details.legend > :last-child,details.pfmore > :last-child{padding-bottom:16px}
details.pfmore > div.morebody{padding-top:4px}
details.legend p,details.legend li{font-size:13px;color:var(--ink2);max-width:88ch;line-height:1.6}
details.legend h4{margin:16px 0 4px;font-size:14px}
details.legend ul{margin:6px 0;padding-left:20px}
/* drawer */
.drawer{width:min(600px,100%);background:var(--card);border-left:1px solid var(--line);
box-shadow:-18px 0 50px rgba(22,33,29,.18);padding:24px 28px 64px}
.drawer .head{align-items:flex-start}
.drawer h2{font-size:23px;line-height:1.2;letter-spacing:-.015em}
.close{background:var(--soft);border:1px solid var(--line);border-radius:9px;width:32px;height:32px;font-size:17px;color:var(--muted)}
.close:hover{background:#fff;border-color:var(--line2);color:var(--ink)}
.verdict{background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:12px 14px;margin:14px 0;font-size:13px;color:var(--ink2);line-height:1.6}
.bar{margin:13px 0}
.bar .top{font-size:12.5px;margin-bottom:5px}
.track{height:6px;background:#efece2;border-radius:99px;overflow:hidden}
.bar .hint{font-size:11.5px;color:var(--muted);margin-top:5px;line-height:1.5}
.kv{display:grid;grid-template-columns:1fr 1fr;gap:10px 16px;margin:12px 0}
.kv div{font-size:12.5px;border-bottom:1px dotted var(--line);padding-bottom:6px}
.kv span{color:var(--muted);display:block;font-size:10px;letter-spacing:.08em;text-transform:uppercase;margin-bottom:1px}
.drawer h4{margin:22px 0 7px;font-size:14.5px;border-bottom:1px solid var(--line);padding-bottom:6px}
.flags li{border-radius:0 6px 6px 0}
.checks li{color:var(--ink2)}
footer{margin-top:44px;font-size:11.5px;color:var(--muted);border-top:1px solid var(--line);padding-top:18px;line-height:1.65}
@media(max-width:980px){
.panehero{grid-template-columns:1fr;gap:22px;padding:24px 22px}
.newsgrid{grid-template-columns:1fr}
}
@media(max-width:850px){
.tabbuttons{display:flex;gap:6px;padding:8px 0;overflow-x:auto}
.maintab{flex:1 0 auto;padding:8px 10px}
.maintab .ico{width:30px;height:30px}
.maintab .t2{display:none}
.maintab .t1{font-size:14px}
}
@media(max-width:700px){
h1{font-size:25px} .wrap{padding:0 15px} .drawer{padding:18px 16px 52px}
.tabbuttons{overflow:visible;gap:5px;padding:8px 0}
.maintab{flex:1 1 0;min-width:0;flex-direction:column;align-items:center;text-align:center;gap:5px;padding:7px 4px;border-color:var(--line)}
.maintab .ico{width:26px;height:26px;border-radius:7px}
.maintab .ico svg{width:15px;height:15px}
.maintab .t1{display:block;font-size:11.5px;line-height:1.2}
.maintab > span:last-child{display:block;min-width:0}
.tablewrap{max-height:none} .panehero{padding:20px 17px;border-radius:14px}
.panehero h2{font-size:23px}
h2.sec{font-size:19.5px;margin-top:38px}
.picktable th,.picktable td{padding:9px 7px}
.bestcall{padding:18px 17px} .bestcall h3{font-size:21px}
.bestcall .bstat{padding-right:18px;margin-right:18px}
.heroStats{grid-template-columns:repeat(2,1fr)}
.cards{grid-template-columns:1fr}
.metrics{grid-template-columns:repeat(3,1fr)}
}
</style>
<style>
/* ===== v3 theme: flat, sharp, type-led ===== */
:root{--sans:"Inter","Helvetica Neue","Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif;
--ink:#0c1210;--ink2:#2c3532;--muted:#66716c;--paper:#f4f5f2;--card:#fff;--card2:#fff;
--line:#e0e4df;--line2:#c9d0cb;--green:#0a3a2b;--green-d:#0a3a2b;--green-l:#e7f1ec;
--blue:#1f4777;--blue-l:#eaf0f7;--red:#b23a30;--red-l:#fbeeec;--gold:#0a3a2b;--gold-l:#eef2ef;--soft:#eff2ef;--brass:#0c1210;--brass-soft:#eef2ef}
body{background:#f4f5f2;color:#0c1210;font:14.5px/1.6 "Inter","Helvetica Neue","Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif}
h1,h2,h3,h4,details summary,details.legend summary,details.pfmore summary{font-family:var(--sans);letter-spacing:-.025em;font-weight:650}
.wrap{max-width:1280px;padding:0 28px}
/* header */
header.top{background:#0a3a2b;padding:28px 0 24px}
header.top::after{display:none}
.kicker{font:650 10.5px/1.3 var(--sans);letter-spacing:.18em;color:#9fc0b2;margin-bottom:12px}
h1{font-family:var(--sans);font-size:36px;font-weight:700;letter-spacing:-.04em;line-height:1;color:#fff}
.tagline{color:#b6c9c0;font-size:13.5px;margin-top:11px;max-width:80ch}
.headmeta{color:#9fb5ab;font-size:12px}
#asof b{color:#fff}
.headlinks a{color:#fff;font-weight:600;font-size:12.5px;border-bottom:1px solid rgba(255,255,255,.45)}
.chips{gap:6px;margin-top:20px}
.chip{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.15);border-radius:4px;
padding:5px 10px;font-size:11.5px;color:#aec4ba;backdrop-filter:none}
.chip b{color:#fff}
.chip.warn{background:#6391cc;border-color:#6391cc;color:#08140f;font-weight:650}
.chip.warn b{color:#08140f}
/* tabs: flat blocks */
nav.tabsbar{background:rgba(244,245,242,.95);border-bottom:1px solid var(--line2);box-shadow:none}
.tabbuttons{gap:0;padding:0}
.maintab{flex:1 1 0;min-width:0;border:none;border-right:1px solid var(--line);border-radius:0;
padding:13px 18px;background:transparent;gap:12px;align-items:center;transition:background .15s,color .15s}
.maintab:first-child{border-left:1px solid var(--line)}
.maintab:hover{background:#fff;box-shadow:none;transform:none}
.maintab .ico{width:30px;height:30px;border-radius:4px;background:#e6ece8;border:none}
.maintab .ico svg{width:16px;height:16px;stroke:#0c1210;stroke-width:1.8}
.maintab .t1{font-family:var(--sans);font-size:13.5px;font-weight:650;letter-spacing:-.01em}
.maintab .t2{font-size:11px;color:var(--muted);margin-top:1px}
.maintab.on{background:#0c1210;border-color:#0c1210;color:#fff;box-shadow:none}
.maintab.on .ico{background:rgba(255,255,255,.12)}
.maintab.on .ico svg{stroke:#fff}
.maintab.on .t2{color:#9aa8a2}
.maintab.scalp .ico{background:#e7edf6}
.maintab.scalp .ico svg{stroke:#1f4777}
.maintab.scalp.on{background:#0c1210;border-color:#0c1210;box-shadow:none}
.maintab.scalp.on .ico{background:rgba(255,255,255,.12)}
.maintab.scalp.on .ico svg{stroke:#fff}
/* pane hero: open layout, flat blocks */
main{padding-bottom:90px}
.panehero{margin:38px 0 8px;border:none;border-radius:0;padding:0;background:transparent;box-shadow:none;
display:grid;grid-template-columns:1.08fr .92fr;gap:36px;align-items:stretch}
.heroCopy .heroStats{margin-top:auto;padding-top:24px}
.panehero.scalp .heroCopy .heroStats{margin-top:26px;padding-top:0}
.panehero.large,.panehero.scalp{background:transparent;border:none}
.panehero.scalp{grid-template-columns:1fr}
.overline{font:650 10.5px/1.3 var(--sans);letter-spacing:.17em;color:#0a3a2b;margin-bottom:14px}
.panehero.large .overline{color:#1f4777}
.panehero.scalp .overline{color:#0a3a2b}
.panehero h2{font-family:var(--sans);font-size:37px;font-weight:650;line-height:1.04;letter-spacing:-.042em;max-width:21ch}
.panehero p{margin:16px 0 0;color:var(--ink2);font-size:13.5px;max-width:62ch;line-height:1.65}
.heroCopy{display:flex;flex-direction:column;min-width:0}
.heroStats{display:grid;grid-template-columns:repeat(auto-fit,minmax(112px,1fr));gap:0;margin-top:26px;border-top:1px solid var(--line2)}
.hstat{padding:14px 14px 0 0;font-size:10.5px;letter-spacing:.02em;color:var(--muted);line-height:1.45}
.hstat b{font-size:23px;font-weight:650;letter-spacing:-.03em;color:var(--ink);margin-bottom:3px}
.heroPick{background:#0a3a2b;color:#eef2ef;border:none;border-radius:6px;padding:24px 24px 22px;transition:background .15s}
.heroPick:hover{background:#0c4433;transform:none;box-shadow:none}
.heroPick .hp-top{align-items:baseline}
.heroPick .hp-label{font:650 10px/1 var(--sans);letter-spacing:.18em;color:#9fc0b2}
.heroPick .hp-rank{font-size:10.5px;color:#9fb5ab;letter-spacing:.08em;text-transform:uppercase}
.heroPick h3{font-family:var(--sans);font-size:21px;font-weight:650;letter-spacing:-.025em;line-height:1.18;color:#fff;margin:12px 0 3px}
.heroPick .hp-sym{font:600 11px/1.4 ui-monospace,Menlo,monospace;color:#a9c2b6;letter-spacing:.06em}
.heroPick .hp-score{display:flex;align-items:baseline;gap:10px;margin:16px 0 16px}
.heroPick .hp-score b{font-family:var(--sans);font-size:56px;line-height:.9;font-weight:600;letter-spacing:-.05em;color:#fff}
.heroPick .hp-score span{font-size:11px;color:#9fb5ab}
.heroPick .hp-bars{gap:8px}
.heroPick .hp-bar{grid-template-columns:68px 1fr 34px;font-size:10.5px;letter-spacing:.02em;color:#a9c2b6}
.heroPick .hp-bar i{height:3px;border-radius:0;background:rgba(255,255,255,.18)}
.heroPick .hp-bar i em{border-radius:0;background:#6391cc}
.heroPick .hp-bar b{color:#fff}
.heroPick .hp-why{color:#b6c9c0;border-top:1px solid rgba(255,255,255,.18);padding-top:12px;margin-top:14px;font-size:11.5px}
.heroPick .hp-go{color:#fff;font-weight:650;margin-top:14px}
.heroPick.large{background:#16324f}
.heroPick.large .hp-label{color:#a9c6e6}
.heroPick.large .hp-bar i em{background:#8fb4e6}
.heroPick.large .hp-go{color:#fff}
/* jump nav */
.jump{gap:6px;margin-top:24px;padding-top:18px;border-top:1px solid var(--line2)}
.jump a{border-radius:4px;background:#fff;border:1px solid var(--line);color:var(--ink2);font-weight:600;font-size:11.5px;padding:6px 11px}
.jump a:hover{background:#0c1210;border-color:#0c1210;color:#fff}
/* section heads */
h2.sec{font-family:var(--sans);font-size:21px;font-weight:650;letter-spacing:-.028em;margin:58px 0 6px;
padding:0 0 13px;border-bottom:1px solid #0c1210;text-transform:none}
h2.sec::before{display:none}
h2.sec .count{font:600 10.5px/1.5 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.lede{color:var(--muted);font-size:13px;margin:12px 0 18px;max-width:82ch;line-height:1.65}
h3.subhead{font-family:var(--sans);font-size:13.5px;font-weight:650;text-transform:uppercase;letter-spacing:.06em;margin:44px 0 6px}
h4.sub4{font-family:var(--sans);font-size:12.5px;font-weight:650;text-transform:uppercase;letter-spacing:.06em;margin:24px 0 8px}
/* cards */
.cards{gap:14px}
.card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:18px 18px 16px;
box-shadow:none;transition:border-color .15s}
.card::before,.card.alertcard::before{display:none}
.card:hover{transform:none;box-shadow:none;border-color:#0c1210}
.card.alertcard{background:#f3f8f5;border-color:#0a3a2b}
.card .sym{font:600 10.5px/1.4 ui-monospace,Menlo,monospace;letter-spacing:.09em;color:var(--muted)}
.card h3{font-family:var(--sans);font-size:17px;font-weight:650;letter-spacing:-.022em;margin:9px 0 2px;line-height:1.24}
.card .ind{color:var(--muted);margin-bottom:14px;font-size:11.5px}
.metrics{border-top:1px solid var(--line);padding-top:12px;gap:12px 10px}
.metrics i{font-size:9px;letter-spacing:.1em;color:var(--muted)}
.metrics b{font-size:14.5px;font-weight:650;letter-spacing:-.015em}
.why{border-top:1px solid var(--line);margin-top:13px;padding-top:11px;font-size:12px;color:var(--ink2);line-height:1.55}
.techline{border-top:1px solid var(--line);color:var(--muted);font-size:11.5px}
.tier{top:16px;right:16px;width:21px;height:21px;border-radius:4px;font:700 10px/1 var(--sans)}
.tA{background:#0a3a2b} .tB{background:#1f4777} .tC{background:#7f8984} .tD{background:#a5332a}
.alertpill{background:#fff;border:1px solid #0a3a2b;color:#0a3a2b;font-weight:650;border-radius:3px}
.mktpill{background:#fff;border:1px solid #b3c4d8;color:#1f4777;border-radius:3px}
.newbadge{background:#0a3a2b;border:1px solid #0a3a2b;color:#fff;border-radius:3px}
.newsflag{border-radius:4px}
/* stats + charts */
.pfstats{gap:10px;margin:16px 0}
.pfstat{background:#fff;border:1px solid var(--line);border-left:none;border-radius:8px;padding:14px 15px}
.pfstat span{font:650 9.5px/1.3 var(--sans);letter-spacing:.11em;color:var(--muted)}
.pfstat b{font-family:var(--sans);font-size:24px;font-weight:650;letter-spacing:-.03em;line-height:1.25;margin:5px 0 3px}
.pfstat small{font-size:11px;color:var(--muted)}
.pos{color:#0a6a46} .neg{color:#b23a30}
.pfhero{background:#fff;border:1px solid var(--line);border-left:3px solid #0a3a2b;border-radius:8px;padding:15px 18px}
.pfhero p{color:var(--ink2);font-size:13.5px;line-height:1.65}
.pfhero .pfhero-sub{color:var(--muted);font-size:12.5px}
.chartwrap{background:#fff;border:1px solid var(--line);border-radius:8px;padding:14px 12px 8px;margin:14px 0 4px}
.pflegend{color:var(--muted);font-size:11.5px;padding:8px 12px 6px}
.pflegend b{color:var(--ink);font-weight:650}
.pflegend i{border-radius:0;height:2px}
.pflegend i.dash{border-top:2px dashed #9aa8a2}
.pfamt{font-size:12px;color:var(--muted)}
.pfamt input{border-radius:4px;border:1px solid var(--line);background:#fff;padding:8px 10px}
.pfamt input:focus{outline:none;border-color:#0c1210;box-shadow:none}
.pfnote{border-left:2px solid #0c1210;padding-left:12px;color:var(--muted);font-size:12px;line-height:1.6}
.runs th{font:650 9.5px/1.3 var(--sans);letter-spacing:.1em;color:var(--muted);border-bottom:1px solid var(--line2)}
.runs td{border-bottom:1px solid #edf0ec}
.livebox{border:1px solid var(--line);border-radius:8px;padding:16px 18px}
.livebox h4{font-family:var(--sans);font-size:15px;font-weight:650;letter-spacing:-.015em}
/* details panels */
details.legend,details.pfmore{border:1px solid var(--line);border-radius:8px;background:#fff}
details.legend summary,details.pfmore summary{font-family:var(--sans);font-size:13.5px;font-weight:650;letter-spacing:-.012em;padding:15px 18px;text-transform:none}
details.legend summary::after,details.pfmore summary::after{font-weight:400;color:var(--muted)}
details.legend p,details.legend li{color:var(--ink2)}
details.legend h4{font-family:var(--sans);font-weight:650;font-size:12px;text-transform:uppercase;letter-spacing:.06em;margin-top:20px}
/* controls + tables */
input[type=search]{border-radius:4px;border:1px solid var(--line);background:#fff;padding:9px 13px}
input[type=search]:focus{border-color:#0c1210;box-shadow:none}
label.toggle{font-size:12px;color:var(--ink2)}
label.toggle input{accent-color:#0a3a2b}
.tablewrap{border:1px solid var(--line);border-radius:8px;background:#fff;box-shadow:none}
thead th{background:#eef1ee;border-bottom:1px solid var(--line2);padding:12px 10px;
font:650 10px/1.3 var(--sans);letter-spacing:.1em;color:#48534f}
thead th:hover{background:#e5e9e5;color:#0c1210}
tbody td{padding:10px;border-bottom:1px solid #edf0ec}
tbody tr:hover{background:#f3f6f3}
tbody tr.alertrow{background:#f2f8f4}
tbody tr.alertrow:hover{background:#e9f3ed}
tbody td:first-child{font:600 11.5px/1.4 ui-monospace,Menlo,monospace;color:#0c1210}
.tabs{gap:5px;margin:6px 0 12px}
.tab{background:#fff;border:1px solid var(--line);border-radius:4px;padding:6px 11px;
font:600 11.5px/1.35 var(--sans);color:var(--ink2)}
.tab b{color:#0c1210;margin-left:6px}
.tab:hover{border-color:#0c1210;color:#0c1210}
.tab.on{background:#0c1210;border-color:#0c1210;color:#fff}
.tab.on b{color:#8fb4e6}
.tab.gold.on{background:#0c1210;border-color:#0c1210}
.star{color:#0a3a2b}
.pill{border-radius:3px;font:700 10px/1.4 var(--sans)}
/* momentum */
.warnbanner{background:#fbf5e6;border:1px solid #e6d4a8;border-radius:8px;color:#57431a;padding:15px 18px;font-size:12.5px}
.warnbanner b{color:#3d2e0c}
.warnbanner .wico svg{stroke:#0c1210}
.bestcall{background:#0a3a2b;border:none;border-radius:8px;padding:28px 28px 26px;margin:20px 0 6px;box-shadow:none}
.bestcall.navy{background:#16324f;box-shadow:none}
.bestcall .bhead{font:650 10.5px/1.3 var(--sans);letter-spacing:.18em;color:#9fc0b2}
.bestcall.navy .bhead{color:#a9c6e6}
.bestcall h3{font-family:var(--sans);font-size:29px;font-weight:650;letter-spacing:-.032em;line-height:1.12;color:#fff;margin:12px 0 8px}
.bestcall p{color:#b6c9c0;font-size:13px;line-height:1.65;max-width:95ch}
.bestcall p b{color:#fff}
.bestcall .bstats{border-top:1px solid rgba(255,255,255,.18);margin-top:22px;padding-top:16px}
.bestcall .bstat{border-right:1px solid rgba(255,255,255,.18);padding-right:28px;margin-right:28px}
.bestcall .bstat span{font:650 9.5px/1.3 var(--sans);letter-spacing:.11em;color:#9fb5ab}
.bestcall.navy .bstat span{color:#9fb9d4}
.bestcall .bstat b{font-family:var(--sans);font-weight:600;font-size:25px;letter-spacing:-.025em;color:#fff}
.motabs{gap:6px;margin:18px 0 12px}
.motab{background:#fff;border:1px solid var(--line);border-radius:4px;padding:8px 12px;
font:600 12px/1.3 var(--sans);color:#0c1210;transition:background .12s,border-color .12s,color .12s}
.motab:hover{background:#0c1210;border-color:#0c1210;color:#fff;box-shadow:none}
.motab:hover small{color:#9aa8a2}
.motab.on{background:#0c1210;border-color:#0c1210;color:#fff}
.motab.on small{color:#8fb4e6}
.moico{stroke-width:1.8}
.modetail{background:#fff;border:1px solid var(--line);border-radius:8px;padding:22px 24px;box-shadow:none}
.mohead h3{font-family:var(--sans);font-size:22px;font-weight:650;letter-spacing:-.03em;line-height:1.2}
.mohead .mtag{color:var(--muted);font-size:12.5px;margin-top:6px}
.mochip{background:#f4f6f4;border:1px solid var(--line);border-radius:4px;padding:6px 10px;font-size:11px;color:var(--muted)}
.mochip b{color:#0c1210}
.morules{font-size:13px;color:var(--ink2);line-height:1.65}
.picktable th{background:#eef1ee;border-bottom:1px solid var(--line2);padding:12px 10px;
font:650 10px/1.3 var(--sans);letter-spacing:.1em;color:#48534f}
.picktable td{padding:10px;border-bottom:1px solid #edf0ec}
.picktable tr[data-sym]:hover{background:#f3f6f3}
.besttag{background:#0a3a2b;border:1px solid #0a3a2b;color:#fff;border-radius:3px;font-weight:650}
.emptybox{background:#fff;border:1px dashed var(--line2);border-radius:8px;color:var(--muted)}
.rbadge{background:#fff;border:1px solid var(--line);border-radius:4px;width:21px;height:21px;font:650 10.5px/1 var(--sans);color:var(--muted)}
.rbadge.on{background:#0a3a2b;border-color:#0a3a2b;color:#fff}
.edgebar{background:#e8ece8;border-radius:0;height:2px}
.edgebar i{background:#0a3a2b;border-radius:0}
.benchdot{background:#6391cc;border-radius:0;width:7px;height:7px}
.vtag{border-radius:3px;font:650 9.5px/1.45 var(--sans);letter-spacing:.05em;text-transform:uppercase;padding:3px 7px}
.v-consistent{background:#e7f1ec;color:#0a3a2b;border-color:#b9d5c8}
.v-flip{background:#eaf0f7;color:#1f4777;border-color:#c1d3e6}
.v-mixed{background:#f1f3f1;color:#5c6762;border-color:#dde2dd}
.v-failed{background:#fbeeec;color:#a5332a;border-color:#ecc9c4}
/* news + footer */
.newsbox{background:#fff;border:1px solid var(--line);border-radius:8px;padding:18px 20px}
.newsbox h4{font-family:var(--sans);font-size:15px;font-weight:650;letter-spacing:-.015em}
.newslist a{color:#0c1210;font-size:13.5px}
.newslist a:hover{color:#0a3a2b}
.tag{border-radius:3px;font-weight:650}
footer{border-top:1px solid #0c1210;font-size:11.5px;color:var(--muted);margin-top:56px;padding-top:20px}
/* drawer */
.drawer{background:#fff;border-left:1px solid var(--line2);box-shadow:-1px 0 0 rgba(12,18,16,.04);padding:26px 28px 64px}
.drawer .sym{font:600 10.5px/1.4 ui-monospace,Menlo,monospace;letter-spacing:.09em;color:var(--muted)}
.drawer h2{font-family:var(--sans);font-size:25px;font-weight:650;letter-spacing:-.032em;line-height:1.12}
.close{background:#fff;border:1px solid var(--line);border-radius:4px;color:var(--ink2)}
.close:hover{border-color:#0c1210;color:#0c1210}
.verdict{background:#f4f6f4;border:1px solid var(--line);border-radius:8px;color:var(--ink2);font-size:13px}
.bar .top{font-weight:600}
.track{background:#e8ece8;border-radius:0;height:4px}
.fill{border-radius:0}
.bar .hint{color:var(--muted)}
.kv span{font:650 9.5px/1.3 var(--sans);letter-spacing:.1em;color:var(--muted)}
.drawer h4{font-family:var(--sans);font-size:12px;font-weight:650;text-transform:uppercase;letter-spacing:.07em;border-bottom:1px solid var(--line2);padding-bottom:7px;margin:26px 0 9px}
.checks li{color:var(--ink2)}
/* responsive */
@media(max-width:980px){
.panehero{grid-template-columns:1fr;gap:24px}
.panehero h2{font-size:31px;max-width:none}
}
@media(max-width:850px){
.tabbuttons{display:flex;gap:0;padding:0;overflow-x:auto}
.maintab{flex:1 0 auto;padding:11px 13px}
.maintab .t2{display:none}
.maintab .t1{font-size:13px}
.maintab:first-child{border-left:none}
}
@media(max-width:700px){
h1{font-size:26px}
.wrap{padding:0 16px}
.drawer{padding:18px 16px 52px}
.tablewrap{max-height:none}
.panehero{margin-top:26px}
.panehero h2{font-size:28px}
h2.sec{font-size:18px;margin-top:42px}
.tabbuttons{overflow:visible;gap:0}
.maintab{flex:1 1 0;min-width:0;flex-direction:column;align-items:center;text-align:center;gap:5px;padding:10px 4px;border-right:1px solid var(--line)}
.maintab .ico{width:26px;height:26px}
.maintab .ico svg{width:15px;height:15px}
.maintab .t1{display:block;font-size:11px;line-height:1.2}
.maintab > span:last-child{display:block;min-width:0}
.hstat b{font-size:19px}
.heroStats{grid-template-columns:repeat(2,1fr)}
.cards{grid-template-columns:1fr}
.metrics{grid-template-columns:repeat(3,1fr)}
.bestcall{padding:22px 18px}
.bestcall h3{font-size:23px}
.bestcall .bstat{padding-right:16px;margin-right:16px}
.mohead h3{font-size:19px}
.picktable th,.picktable td{padding:9px 7px}
.footer{margin-top:40px}
}
/* ===== v4: calm surfaces, key facts first ===== */
:root{--paper:#f6f6f4;--line:#e2e5e1;--line2:#cfd5d0}
body{background:#f6f6f4}
/* header: light and quiet. no color block */
header.top{background:#fff;border-bottom:1px solid var(--line);padding:26px 0 20px}
.kicker{color:#0a6a46;margin-bottom:10px}
h1{color:#0c1210;font-size:30px;font-weight:700;letter-spacing:-.03em}
.tagline{color:#4a544f;font-size:13.5px;margin-top:9px;max-width:78ch}
.headmeta{color:#66716c}
.headmeta .stamp{background:#f2f4f2;border:1px solid var(--line);color:#4a544f}
.headmeta .stamp b{color:#0c1210}
.newnotice{background:#fbf5e6;border:1px solid #e6d4a8;color:#57431a}
.newnotice b{color:#3d2e0c}
#asof b{color:#0c1210}
.headlinks a{color:#0a3a2b;border-bottom:1px solid #b9d5c8}
.chips{gap:6px;margin-top:16px}
.chip{background:#f6f6f4;border:1px solid var(--line);border-radius:4px;padding:4px 9px;font-size:11.5px;color:#66716c}
.chip b{color:#0c1210}
.chip.warn{background:#fbf5e6;border-color:#e6d4a8;color:#57431a;font-weight:600}
.chip.warn b{color:#3d2e0c}
/* tabs: light bar. active tab is marked by a colored bottom line */
nav.tabsbar{background:rgba(246,246,244,.96);border-bottom:1px solid var(--line)}
.maintab{background:transparent;border-right:1px solid var(--line);border-bottom:2px solid transparent}
.maintab:hover{background:#fff}
.maintab .ico{background:#eef1ee}
.maintab .ico svg{stroke:#2c3532}
.maintab.on{background:#fff;border-color:var(--line);border-bottom:2px solid #0a3a2b;color:#0c1210}
.maintab.on .ico{background:#e7f1ec}
.maintab.on .ico svg{stroke:#0a3a2b}
.maintab.on .t1{color:#0c1210}
.maintab.on .t2{color:#5c6762}
.maintab.scalp .ico{background:#eef1ee}
.maintab.scalp .ico svg{stroke:#1f4777}
.maintab.scalp.on{background:#fff;border-color:var(--line);border-bottom:2px solid #1f4777}
.maintab.scalp.on .ico{background:#eaf0f7}
.maintab.scalp.on .ico svg{stroke:#1f4777}
/* pane hero */
.panehero{margin:34px 0 6px}
.panehero h2{font-size:33px;font-weight:650;letter-spacing:-.035em;max-width:22ch}
.panehero p{color:#3a443f}
.hstat b{font-size:24px}
/* top pick: white card with a thin top edge. the score stays the focus */
.heroPick{background:#fff;color:var(--ink);border:1px solid var(--line);border-top:4px solid #0a3a2b;border-radius:8px;padding:22px 24px 20px}
.heroPick:hover{background:#fff;border-color:var(--line);border-top-color:#0a3a2b}
.heroPick .hp-label{color:#0a3a2b}
.heroPick .hp-rank{color:var(--muted)}
.heroPick h3{color:#0c1210}
.heroPick .hp-sym{color:var(--muted)}
.heroPick .hp-score b{color:#0c1210;font-size:52px}
.heroPick .hp-score span{color:var(--muted)}
.heroPick .hp-bar{color:var(--muted)}
.heroPick .hp-bar i{background:#e8ece8}
.heroPick .hp-bar i em{background:#0a3a2b}
.heroPick .hp-bar b{color:#0c1210}
.heroPick .hp-why{color:var(--ink2);border-top:1px solid var(--line)}
.heroPick .hp-go{color:#0a3a2b}
.heroPick.large{background:#fff;border-top-color:#1f4777}
.heroPick.large:hover{background:#fff;border-top-color:#1f4777}
.heroPick.large .hp-label{color:#1f4777}
.heroPick.large .hp-bar i em{background:#1f4777}
.heroPick.large .hp-go{color:#1f4777}
/* jump nav */
.jump{border-top:1px solid var(--line2)}
.jump a{background:#fff;border-color:var(--line);color:var(--ink2)}
.jump a:hover{background:#e7f1ec;border-color:#b9d5c8;color:#0a3a2b}
/* section heads + cards */
h2.sec{font-size:20px}
.metrics span:first-child b{font-size:17px;color:#0a3a2b}
.pfstat b{font-size:26px}
.card.alertcard{background:#f4f9f6;border-color:var(--line);box-shadow:inset 3px 0 0 #0a3a2b}
.tier{border:1px solid transparent}
.tA{background:#e7f1ec;color:#0a3a2b;border-color:#b9d5c8}
.tB{background:#eaf0f7;color:#1f4777;border-color:#c1d3e6}
.tC{background:#f1f3f1;color:#5c6762;border-color:#dde2dd}
.tD{background:#fbeeec;color:#8c2a20;border-color:#e8c3bd}
.newbadge{background:#e7f1ec;border-color:#b9d5c8;color:#0a3a2b}
/* controls: soft active states */
.tab:hover{background:#f7f8f6;border-color:var(--line2);color:var(--ink)}
.tab.on,.tab.gold.on{background:#e7f1ec;border-color:#0a3a2b;color:#0a3a2b}
.tab.on b{color:#0a3a2b}
.motab{color:var(--ink2)}
.motab:hover{background:#f7f8f6;border-color:var(--line2);color:var(--ink)}
.motab:hover small{color:var(--muted)}
.motab.on{background:#e7f1ec;border-color:#0a3a2b;color:#0a3a2b}
.motab.on small{color:#3d6a58}
/* prediction + momentum headline box: white card, thin left edge */
.bestcall,.bestcall.navy{background:#fff;color:var(--ink);border:1px solid var(--line);border-left:4px solid #0a3a2b;
border-radius:8px;padding:24px 26px 22px;margin:20px 0 6px}
.bestcall.navy{border-left-color:#1f4777}
.bestcall .bhead{color:#0a3a2b;letter-spacing:.16em}
.bestcall.navy .bhead{color:#1f4777}
.bestcall h3{color:#0c1210;font-size:27px;font-weight:650}
.bestcall p{color:var(--ink2);font-size:13.5px}
.bestcall p b{color:#0c1210}
.bestcall .bstats{border-top:1px solid var(--line);margin-top:20px;padding-top:16px}
.bestcall .bstat{border-right:1px solid var(--line);padding-right:28px;margin-right:28px}
.bestcall .bstat span,.bestcall.navy .bstat span{color:var(--muted)}
.bestcall .bstat b{color:#0c1210;font-size:26px;font-weight:650}
.besttag{background:#e7f1ec;border-color:#b9d5c8;color:#0a3a2b}
.rbadge.on{background:#e7f1ec;border-color:#b9d5c8;color:#0a3a2b}
/* buy calls + call log */
.callgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(235px,1fr));gap:12px;margin:12px 0 8px}
.callcard{background:#fff;border:1px solid var(--line);border-top:3px solid #0a3a2b;border-radius:8px;padding:14px 16px 13px}
.callcard .cc-top{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.callcard .cc-sym{font:650 12px/1.4 ui-monospace,Menlo,monospace;letter-spacing:.05em;color:#0c1210}
.callcard .cc-edge{font:650 11px/1.4 var(--sans);color:#0a6a46;white-space:nowrap}
.callcard .cc-nm{font:650 15px/1.25 var(--sans);letter-spacing:-.015em;color:#0c1210;margin:3px 0 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.callcard .cc-rows{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:11px;border-top:1px solid var(--line);padding-top:9px}
.callcard .cc-rows span{display:block;font:650 9px/1.3 var(--sans);letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}
.callcard .cc-rows b{display:block;font:650 17px/1.3 var(--sans);letter-spacing:-.02em;color:#0c1210;margin-top:2px}
.callcard .cc-exit{font-size:11px;color:var(--muted);margin-top:10px;border-top:1px solid var(--line);padding-top:8px;line-height:1.5}
.callcard .cc-exit b{color:var(--ink2);font-weight:600}
.cstatus{display:inline-block;font:650 9.5px/1.5 var(--sans);letter-spacing:.05em;text-transform:uppercase;padding:2px 6px;border-radius:3px;border:1px solid #dde2dd;background:#f1f3f1;color:#5c6762;white-space:nowrap}
.cstatus.open{background:#e7f1ec;border-color:#b9d5c8;color:#0a3a2b}
.cstatus.stop{background:#fbeeec;border-color:#ecc9c4;color:#a5332a}
.cstatus.cap{background:#eaf0f7;border-color:#c1d3e6;color:#1f4777}
/* last updated badge, new-since-last-visit notice, tip history */
.headmeta .stamp{display:inline-block;margin-top:5px;padding:4px 9px;border-radius:8px;
background:#f2f4f2;border:1px solid var(--line);
font-size:11px;line-height:1.45;color:#4a544f;text-align:left}
.headmeta .stamp b{color:#0c1210;font-weight:650}
.newnotice{margin-top:10px;display:inline-block;background:#fbf5e6;
border:1px solid #e6d4a8;color:#57431a;border-radius:8px;padding:6px 10px;font-size:12px}
.newnotice b{color:#3d2e0c}
.newnotice[hidden]{display:none}
.tip-hist{background:#fff;border:1px solid var(--line);border-radius:8px;padding:9px 12px;margin:9px 0}
.tip-hist summary{cursor:pointer;font-size:12.5px;color:#0c1210;line-height:1.5}
.tip-hist .tip-hist-table{margin-top:8px;overflow:auto}
.tip-hist table{width:100%;border-collapse:collapse;font-size:12px}
.tip-hist th{background:#f7f4ec;border-bottom:1px solid var(--line);padding:6px 8px;text-align:right;
font:650 10px/1.2 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.tip-hist td{padding:6px 8px;border-bottom:1px solid #f1ede3;text-align:right;white-space:nowrap}
.tip-hist th:nth-child(4),.tip-hist td:nth-child(4){text-align:left}
.tip-hist tr:last-child td{border-bottom:0}
@media(max-width:980px){
.panehero h2{font-size:30px}
}
@media(max-width:700px){
h1{font-size:25px}
.panehero h2{font-size:27px}
h2.sec{font-size:18px}
.bestcall h3{font-size:22px}
}
/* company report */
.panehero.report{background:linear-gradient(135deg,#e9f0f7 0%,#fbf8ef 70%);border-color:#cbdbea}
.panehero.report .overline{color:#1f4777}
.repctrl{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:14px 0}
.repctrl input[type=search]{flex:1 1 300px;max-width:520px}
.repbtn{background:linear-gradient(135deg,#0b422f,#12694b);color:#fff;border:1px solid #0b422f;border-radius:9px;
padding:10px 18px;font:650 13px/1.2 var(--sans);cursor:pointer}
.repbtn:hover{box-shadow:0 6px 16px rgba(11,66,47,.22)}
.rephits{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 2px;align-items:center}
.rephit{background:#fff;border:1px solid var(--line);border-radius:999px;padding:5px 11px;font:500 12px/1.3 inherit;color:var(--ink);cursor:pointer}
.rephit:hover{border-color:#8bb9a3;background:#f4f8f5}
.repcard{background:#fff;border:1px solid var(--line);border-radius:12px;padding:20px 22px;margin-top:14px}
.repcard h2{font-family:var(--sans);font-size:25px;font-weight:650;letter-spacing:-.03em;line-height:1.15;margin-top:3px}
.repsum{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0 4px}
.repsum>div{border:1px solid var(--line);border-radius:10px;padding:12px 14px;background:#fbfaf6}
.repsum span{display:block;font:650 10px/1.4 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.repsum b{display:block;font:650 23px/1.2 var(--sans);letter-spacing:-.02em;color:#0c1210;margin:4px 0 2px}
.repsum i{display:block;font-style:normal;font-size:12px;color:var(--ink2);line-height:1.45}
.repblock{margin-top:24px;padding-top:2px;border-top:1px solid var(--line)}
.repblock>h3{font-family:var(--sans);font-size:15px;font-weight:650;letter-spacing:-.015em;margin:14px 0 6px}
@media(max-width:700px){.repsum{grid-template-columns:1fr}.repcard{padding:15px}.repcard h2{font-size:22px}}
.skip{position:absolute;left:-9999px;top:0;background:#fff;color:#0c1210;padding:8px 12px;z-index:999;border:1px solid var(--line);border-radius:6px}
.skip:focus{left:10px;top:10px}
.quicksearch{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:12px}
.quicksearch label{font:650 11.5px/1.3 var(--sans);color:#66716c}
.quicksearch input{flex:1 1 220px;max-width:360px;padding:7px 10px;border:1px solid var(--line);border-radius:6px;font:inherit;background:#fff;color:#0c1210}
.quicksearch button{background:#0a3a2b;color:#fff;border:1px solid #0a3a2b;border-radius:6px;padding:7px 12px;font:650 12px/1.2 var(--sans);cursor:pointer}
.clrbtn{background:#fff;border:1px solid var(--line);border-radius:6px;padding:6px 10px;font:600 12px/1.2 var(--sans);color:#0c1210;cursor:pointer}
.clrbtn:hover{border-color:#8bb9a3;background:#f4f8f5}
th[role="button"]{cursor:pointer}
tr[tabindex="0"]:focus,article[tabindex="0"]:focus,.heroPick[tabindex="0"]:focus{outline:2px solid #0a6a46;outline-offset:-2px}
th[role="button"]:focus-visible{outline:2px solid #0a6a46;outline-offset:-2px}
@media(max-width:700px){
#gemTableWrap:not(.showall) [data-k]:not(.m-key),#bigTableWrap:not(.showall) [data-k]:not(.m-key){display:none}
#gemTableWrap:not(.showall) table,#bigTableWrap:not(.showall) table{min-width:0}
#gemTableWrap table th,#gemTableWrap table td,#bigTableWrap table th,#bigTableWrap table td{white-space:normal}
tr.alertrow td[data-k="symbol"]::after{content:" • alert";font-size:10px;color:#0a6a46;font-weight:700}
.quicksearch input{max-width:none}
}
/* research labels, data badges, valuation range, drawdown chart */
.lbl{display:inline-block;font:650 10px/1.5 var(--sans);letter-spacing:.02em;padding:2px 6px;border-radius:4px;border:1px solid #dde2dd;background:#f1f3f1;color:#3d4a44;white-space:nowrap}
.lb-opp{background:#e7f1ec;border-color:#9fc9b4;color:#0a3a2b}
.lb-fair,.lb-dec{background:#eef4ea;border-color:#bfd6b8;color:#2c5a25}
.lb-watch{background:#eaf0f7;border-color:#c1d3e6;color:#1f4777}
.lb-inv,.rb-md{background:#fbf3e2;border-color:#e6d4a8;color:#6b5316}
.lb-trap,.lb-weak,.rb-lo{background:#fbeeec;border-color:#ecc9c4;color:#a5332a}
.lb-avg{background:#f1f3f1;border-color:#dde2dd;color:#5c6762}
.rbadge{display:inline-block;font:650 10px/1.5 var(--sans);letter-spacing:.03em;padding:1px 6px;border-radius:4px;border:1px solid #dde2dd;background:#f1f3f1;color:#5c6762}
.rb-hi{background:#e7f1ec;border-color:#9fc9b4;color:#0a3a2b}
.minitrend{vertical-align:middle;margin-left:5px;opacity:.9}
.vbox{border:1px solid var(--line);border-radius:8px;padding:10px 12px 8px;margin-top:8px;background:#fbfdfb}
.vsum{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;margin:2px 0 4px;font-size:12.5px}
.vsum b{font-size:13.5px}
.vrange{display:block;height:auto;max-height:110px}
#sectorTable td,#sectorTable th{white-space:nowrap}
.lblrow{margin:4px 0 2px}
.wlbar{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin:8px 0 0}
.wlbtn{background:#fff;border:1px solid var(--line);border-radius:7px;padding:5px 10px;font:600 12px/1.3 var(--sans);color:#0c1210;cursor:pointer}
.wlbtn:hover{border-color:#8bb9a3;background:#f4f8f5}
.wlbtn.on{background:#fbf5e6;border-color:#e6d4a8;color:#57431a}
.wibox{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin-top:6px;background:#fbfdfb}
.wgrid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.wgrid label{display:flex;flex-direction:column;gap:3px;font:650 10px/1.3 var(--sans);letter-spacing:.03em;text-transform:uppercase;color:var(--muted)}
.wgrid input{width:100%;padding:6px 7px;border:1px solid var(--line);border-radius:6px;font:600 13px/1.2 var(--sans);color:#0c1210;background:#fff}
.wiout{margin-top:8px;font-size:12.5px;line-height:1.5}
@media(max-width:520px){.wgrid{grid-template-columns:repeat(2,minmax(0,1fr))}}
#gemTable td[data-k="reliability"],#bigTable td[data-k="reliability"]{min-width:72px;padding-right:10px}
#gemTable td[data-k="label"],#bigTable td[data-k="label"]{min-width:150px;padding-right:10px}
#eventsTable td,#eventsTable th{white-space:nowrap}
.controls select{padding:7px 9px;border:1px solid var(--line);border-radius:8px;background:#fff;font:inherit;font-size:12.5px;color:var(--ink);max-width:190px}
.tip-hist .chartwrap{margin:6px 0 8px;padding:7px 7px 4px;position:relative}
.rf-in{width:80px;font:600 12px/1.3 var(--sans);padding:3px 5px;border:1px solid var(--line);border-radius:4px;text-align:right;background:#fff;color:#0c1210}
.rf-in:focus{outline:2px solid #b9d5c8;outline-offset:1px}
.rftools{display:flex;flex-wrap:wrap;gap:8px;margin-top:9px}
.rfbtn{display:inline-block;font:650 12px/1.4 var(--sans);color:#0a3a2b;background:#e7f1ec;border:1px solid #b9d5c8;border-radius:6px;padding:4px 10px;cursor:pointer}
.rfbtn:hover{background:#d9ebe2}
.ctip{position:absolute;top:8px;pointer-events:none;background:#0c1210;color:#fff;border-radius:6px;padding:5px 8px;font:600 11px/1.45 var(--sans);white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,.2);z-index:2}
.ctip small{display:block;font-weight:500;color:#b9d3c7;font-size:10px}
.chov{pointer-events:none}
.callgrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;align-items:start;margin:10px 0}
.callgrid .tip-hist{margin:0;min-width:0}
.callgrid .pflegend{font-size:10.5px;gap:4px 10px;padding:2px 4px 0}
.callgrid .tip-hist .chartwrap svg{max-height:190px}
@media(max-width:760px){.callgrid{grid-template-columns:1fr}}
.askbox{border:1px solid var(--line);border-radius:8px;padding:10px 12px;margin-top:6px;background:#fbfdfb}
.askbtns{display:flex;flex-wrap:wrap;gap:6px}
.askbtns .clrbtn.on{background:#e7f1ec;border-color:#9fc9b4;color:#0a3a2b}
.askout{margin-top:8px;font-size:12.5px;line-height:1.6;color:var(--ink2)}
.askfree{display:flex;gap:6px;margin-top:8px}
.askfree input{flex:1 1 auto;min-width:0;padding:6px 9px;border:1px solid var(--line);border-radius:6px;font:inherit;font-size:12.5px;background:#fff;color:#0c1210}
/* module accents: gems gold, large blue, momentum violet, report teal */
.panehero.gems{border-top:3px solid #c8962e;background:linear-gradient(135deg,#fbf6e8 0%,#fbfaf5 65%)}
.panehero.gems .overline{color:#8a6412}
#pane-gems .heroPick{border-top-color:#c8962e}
#pane-gems .heroPick .hp-label{color:#8a6412}
#tabbtn-gems.on{box-shadow:inset 0 -2px 0 #c8962e}
.panehero.large{border-top:3px solid #2f6aa6;background:linear-gradient(135deg,#eaf1f8 0%,#fbfaf5 65%)}
.panehero.large .overline{color:#1f4777}
#tabbtn-large.on{box-shadow:inset 0 -2px 0 #2f6aa6}
.panehero.scalp{border-top:3px solid #6b4aa0;background:linear-gradient(135deg,#f1ecf8 0%,#fbfaf5 65%)}
.panehero.scalp .overline{color:#5b3a8a}
.maintab.scalp .ico{background:#efe9f7}
.maintab.scalp .ico svg{stroke:#5b3a8a}
.maintab.scalp.on .ico{background:#5b3a8a}
.maintab.scalp.on .ico svg{stroke:#f4eefb}
#tabbtn-scalp.on{box-shadow:inset 0 -2px 0 #6b4aa0}
.panehero.report{border-top:3px solid #147a7a;background:linear-gradient(135deg,#e7f3f2 0%,#fbfaf5 65%);border-color:var(--line)}
.panehero.report .overline{color:#0f6b6b}
.maintab.report .ico{background:#e2f1f0}
.maintab.report .ico svg{stroke:#0f6b6b}
.maintab.report.on .ico{background:#0f6b6b}
.maintab.report.on .ico svg{stroke:#effaf9}
#tabbtn-report.on{box-shadow:inset 0 -2px 0 #147a7a}
.maintab.report.on{background:#fff;border-color:var(--line2);color:var(--ink);box-shadow:var(--shadow)}
.maintab.report.on .t2{color:var(--muted)}
</style><style id="mobile-enh">
html{scroll-padding-top:112px}
@media(max-width:980px){html{scroll-padding-top:92px}}
@media(max-width:700px){
html{scroll-padding-top:76px}
.wrap{padding:0 12px}
header.top .wrap{padding-top:14px}
.brandrow{gap:12px}
.headmeta{text-align:left;font-size:12px;width:100%}
.newnotice{margin-top:8px}
.quicksearch{gap:7px}
.quicksearch label{flex:1 1 100%}
.quicksearch input{flex:1 1 120px;min-width:0;max-width:none;font-size:16px;padding:9px 10px;min-height:42px}
.quicksearch button{flex:0 0 auto;padding:9px 13px;min-height:42px;font-size:13px}
.tabbuttons{gap:4px;padding:5px 0}
.maintab{padding:5px 3px !important;gap:2px !important}
.maintab .ico{width:21px !important;height:21px !important;border-radius:6px !important}
.maintab .ico svg{width:12px !important;height:12px !important}
.maintab .t1{font-size:10.5px !important;line-height:1.12 !important}
.panehero{margin-top:18px !important;padding:16px 14px !important;border-radius:13px}
.panehero h2{font-size:24px !important;line-height:1.14}
h2.sec{font-size:18px;margin-top:30px}
.lede{font-size:13px;line-height:1.55}
.controls{gap:8px}
.controls input[type=search]{flex:1 1 100%;max-width:none;font-size:16px;min-height:42px}
.controls select{flex:1 1 calc(50% - 4px);max-width:none;min-width:0;min-height:40px;font-size:14px}
.controls label.toggle{min-height:32px}
input[type=search],.askfree input,.wgrid input{font-size:16px}
.clrbtn{min-height:36px;padding:8px 11px;font-size:12.5px}
.tablewrap{overscroll-behavior-x:contain}
#gemTableWrap table,#bigTableWrap table{width:100%;min-width:0}
#gemTable th,#gemTable td,#bigTable th,#bigTable td{padding:8px 4px;font-size:11px}
#gemTable th:first-child,#gemTable td[data-k="symbol"],#gemTable th[data-k="symbol"],#gemTable td[data-k="name"],#gemTable th[data-k="name"],
#bigTable th:first-child,#bigTable td[data-k="symbol"],#bigTable th[data-k="symbol"],#bigTable td[data-k="name"],#bigTable th[data-k="name"]{text-align:left}
#gemTable td[data-k="symbol"],#bigTable td[data-k="symbol"]{font-size:10.5px;white-space:nowrap;font-weight:700}
#gemTable td[data-k="name"],#bigTable td[data-k="name"]{max-width:98px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:11px}
#gemTable th[data-k="label"],#gemTable td[data-k="label"],#bigTable th[data-k="label"],#bigTable td[data-k="label"]{text-align:left}
#gemTable td[data-k="composite"] .minitrend,#bigTable td[data-k="composite"] .minitrend{display:none}
#gemTable th[data-k="composite"],#gemTable td[data-k="composite"],#bigTable th[data-k="composite"],#bigTable td[data-k="composite"]{white-space:nowrap;font-weight:700}
#gemTable td[data-k="label"],#bigTable td[data-k="label"]{min-width:0;padding-right:5px;white-space:normal}
#gemTable td[data-k="label"] .lbl,#bigTable td[data-k="label"] .lbl{display:inline-block;white-space:normal;line-height:1.2;padding:2px 4px;font-size:9.5px;text-align:left}
.runs td:last-child,.runs th:last-child{white-space:nowrap}
#gemTableWrap.showall th,#gemTableWrap.showall td,#bigTableWrap.showall th,#bigTableWrap.showall td{white-space:nowrap}
#gemTableWrap.showall td[data-k="name"],#bigTableWrap.showall td[data-k="name"]{max-width:150px}
#eventsTable td,#eventsTable th{padding:8px 6px;font-size:11.5px}
#eventsTable td:first-child .muted{display:block;font-size:10.5px}
#eventsTable td:nth-child(2) .muted{display:none}
#eventsTable td:nth-child(3){white-space:normal;min-width:92px;line-height:1.35}
#sectorTable td,#sectorTable th{padding:8px;font-size:11.5px}
.picktable th,.picktable td{padding:8px 6px;font-size:11.5px}
.bestcall{padding:15px 13px}
.bestcall h3{font-size:19px}
.heroStats{grid-template-columns:repeat(2,minmax(0,1fr))}
.hstat b{font-size:16px;overflow-wrap:anywhere}
.metrics{grid-template-columns:repeat(2,minmax(0,1fr)) !important}
.drawer{padding:16px 13px 56px !important}
.drawer h4{font-size:13px}
.drawer .close,#closeDrawer{width:38px;height:38px;font-size:20px}
.askbtns{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.askbtns .clrbtn{text-align:left;min-height:44px;font-size:11.5px;line-height:1.3;padding:7px 8px}
.askfree input{min-height:40px}
.wgrid{grid-template-columns:1fr 1fr}
.wgrid input{min-height:40px}
.tip-hist table{font-size:11px}
.tip-hist th,.tip-hist td{padding:5px 6px}
.repctrl{gap:7px}
.repctrl input[type=search]{flex:1 1 100%;max-width:none}
.repbtn{flex:1 1 100%;min-height:42px}
.repcard{padding:14px 13px}
.repcard h2{font-size:21px}
details.legend{padding:12px 13px}
footer{margin-top:30px}
}
@media(max-width:380px){
.askbtns{grid-template-columns:1fr}
.maintab .t1{font-size:10px !important}
#gemTable th,#gemTable td,#bigTable th,#bigTable td{padding:8px 3px}
#gemTable td[data-k="name"],#bigTable td[data-k="name"]{max-width:86px}
#gemTable td[data-k="label"] .lbl,#bigTable td[data-k="label"] .lbl{font-size:9px}
}
</style></head>
<body>
<a class="skip" href="#main">Skip to main content</a>
<header class="top"><div class="wrap">
  <div class="brandrow">
    <div>
      <div class="kicker">Weekly research screen · Indian equities</div>
      <h1>Wall Street Jarvis</h1>
      <div class="tagline">Four sections on Indian stocks: the best small &amp; micro cap gems, the best large &amp; mid cap names, a separate short-term momentum lab, and a company report that joins the Warren meter (Buffett score) with the v3 momentum rule. Rebuilt by the scheduled runs. Research only, not investment advice.</div>
    </div>
    <div class="headmeta">
      <div id="asof"></div>
      <div class="stamp" id="stamp"></div>
      <div class="headlinks"><a href="weekly.html">This week's report →</a> · <a href="archive.html">Archive →</a></div>
    </div>
  </div>
  <div class="chips" id="chips"></div>
  <div id="newNotice" class="newnotice" hidden></div>
  <div class="quicksearch">
    <label for="siteSearch">Find a company</label>
    <input id="siteSearch" type="search" list="siteSearchList" placeholder="Symbol or company name…" autocomplete="off">
    <datalist id="siteSearchList"></datalist>
    <button type="button" id="siteSearchBtn">Open report</button>
  </div>
</div></header>

<nav class="tabsbar" aria-label="Sections"><div class="wrap tabbuttons">
  <button class="maintab on" data-tab="gems" id="tabbtn-gems">
    <span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h12l3 6-9 12L3 9z"/><path d="M3 9h18M9 3l3 18M15 3l-3 18"/></svg></span>
    <span><span class="t1">Small &amp; micro gems</span>
    <span class="t2">Best of the Smallcap 250 and Microcap 250 (Buffett score) · ₹10,000-a-week 2-year record</span></span>
  </button>
  <button class="maintab" data-tab="large" id="tabbtn-large">
    <span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 21h18M5 21V8l7-4 7 4v13M9 21v-6h6v6M9 11h.01M15 11h.01"/></svg></span>
    <span><span class="t1">Large &amp; mid caps</span>
    <span class="t2">Nifty 50 + Midcap 150 (Buffett score) · this week's spotlight · ₹10,000-a-week 2-year record</span></span>
  </button>
  <button class="maintab scalp" data-tab="scalp" id="tabbtn-scalp">
    <span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2 4 14h7l-1 8 9-12h-7z"/></svg></span>
    <span><span class="t1">Momentum scalping lab</span>
    <span class="t2">Short-term only (price momentum, not Buffett) · rules backtested on this year's data</span></span>
  </button>
  <button class="maintab report" data-tab="report" id="tabbtn-report">
    <span class="ico"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3M11 8v6M8 11h6"/></svg></span>
    <span><span class="t1">Company report</span>
    <span class="t2">Type a company name or symbol · Warren meter (Buffett score) + v3 momentum check</span></span>
  </button>
</div></nav>

<main class="wrap" id="main">

<!-- ============ TAB 1: SMALL & MICRO GEMS ============ -->
<section class="pane" id="pane-gems">
  <div class="panehero gems">
    <div class="heroCopy">
      <div class="overline">Small &amp; micro gems · Smallcap 250 + Microcap 250</div>
      <h2>The best gems in the small and micro caps (Buffett score)</h2>
      <p>Every company in the Nifty Smallcap 250 and Nifty Microcap 250 is scored on the Buffett checklist:
        quality, valuation, growth, durability and what management does with the cash it keeps. A gold badge
        marks this week's research alert: a name that passed the hard filters and at least one alert rule. An alert is a research lead, not a buy call.</p>
      <div class="heroStats" id="gemHeroStats"></div>
    </div>
    <div class="heroPickHost" id="gemPick"></div>
  </div>

  <section id="wlSec" hidden>
    <h2 class="sec">My watchlist <span class="count" id="wlCount"></span></h2>
    <p class="lede">Names you saved in this browser from a company drawer. The score and date saved when you
      added each name stay with it, so you can see what changed since. Nothing leaves this browser.</p>
    <div class="tablewrap"><table id="wlTable"><thead><tr><th>Company</th><th>Score when added</th>
      <th>Added</th><th>Score now</th><th>Change</th><th></th></tr></thead><tbody id="wlBody"></tbody></table></div>
  </section>

  <section>
    <h2 class="sec">Full small &amp; micro ranking (Buffett score) <span class="count" id="gemRowCount"></span></h2>
    <p class="lede">All scored Smallcap 250 and Microcap 250 names, ranked by Buffett score inside their own
      index. Search, filter, sort, and click any row for the full breakdown. <b>1W</b>, <b>1M</b>, <b>1Y</b>
      show how far a name moved inside its group; a <span class="star">★</span> marks a consistent top ranker
      across the last three months of runs. On a phone, the table shows Symbol, Company, Score and
      View first; tick <b>Show all columns</b> for the rest, or tap a row for everything.</p>
    <div class="tabs" id="gemTabs"></div>
    <div class="controls">
      <input id="search" type="search" placeholder="Search symbol, company or industry…" aria-label="Search small and micro ranking">
      <select id="fltSector" aria-label="Filter by sector"><option value="">All sectors</option></select>
      <select id="fltView" aria-label="Filter by view label"><option value="">Any view</option>
        <option value="opportunity">Potential opportunity</option><option value="fair">Good business, fair price</option>
        <option value="watchlist">Watchlist - quality, pricey</option><option value="investigate">Needs investigation</option>
        <option value="trap">Potential value trap</option><option value="decent">Decent business, cheap</option>
        <option value="weak">Weak business</option><option value="average">Average business</option></select>
      <select id="fltQuality" aria-label="Minimum quality score"><option value="">Any quality</option>
        <option value="50">Quality 50+</option><option value="60">Quality 60+</option><option value="70">Quality 70+</option><option value="80">Quality 80+</option></select>
      <select id="fltVal" aria-label="Minimum valuation score"><option value="">Any valuation</option>
        <option value="30">Valuation 30+</option><option value="40">Valuation 40+</option><option value="55">Valuation 55+</option><option value="70">Valuation 70+</option></select>
      <label class="toggle"><input type="checkbox" id="onlyAlerts"> Alerts only</label>
      <label class="toggle"><input type="checkbox" id="onlyDeep"> With multi-year data</label>
      <label class="toggle"><input type="checkbox" id="allCols"> Show all columns</label>
      <button type="button" class="clrbtn" id="gemClear">Clear filters</button>
      <span class="muted" style="font-size:12px" aria-live="polite">Sorted by <b id="sortLabel">Buffett score</b> — click or press Enter on a column to change</span>
    </div>
    <div class="tablewrap" id="gemTableWrap"><table id="gemTable"><thead><tr id="thead"></tr></thead><tbody id="tbody"></tbody></table></div>
    <p class="lede" style="margin-top:8px"><b>View</b> separates a good business from a good investment: quality and valuation
      together. <b>Data</b> shows how complete the inputs are. The small line next to a score is its trend across past runs.</p>
  </section>

  <section>
    <h2 class="sec">Sector scorecard — which industries score best <span class="count" id="sectorCount"></span></h2>
    <p class="lede">Industries with at least three scored names in this run, sorted by median Buffett score.
      A high score can come from quality, from a cheap price, or both. Read the quality and valuation columns together.</p>
    <div class="tablewrap"><table id="sectorTable"><thead><tr><th>Sector</th><th>Names</th>
      <th>Median score</th><th>Median quality</th><th>Median valuation</th><th>Cheap share</th><th>Best name</th></tr></thead>
      <tbody id="sectorBody"></tbody></table></div>
  </section>

  <section id="eventsSec" hidden>
    <h2 class="sec">Upcoming company events — next 90 days <span class="count" id="eventsCount"></span></h2>
    <p class="lede">Next results dates and dividend dates for this week's alerts and the top ranked names, from
      Yahoo Finance. Dates are often estimates: check the exchange filing. An event changes nothing in the score.</p>
    <div class="tablewrap"><table id="eventsTable"><thead><tr><th>Date</th><th>Company</th><th>Event</th></tr></thead>
      <tbody id="eventsBody"></tbody></table></div>
  </section>

  <section>
    <h2 class="sec">The gems this week (Buffett score) <span class="count" id="gemCount"></span></h2>
    <p class="lede">The highest-scoring small and micro cap names, alerts first. Click any card for the
      parameter-by-parameter score build-up, the owner tests, the gates and the company's news.</p>
    <div class="cards" id="gemCards"></div>
  </section>

  <section>
    <h2 class="sec">₹10,000 a week over the past 2 years (Buffett score rule, backtest) <span class="count" id="btSmallCount"></span></h2>
    <p class="lede">What the screen's buy rule would have done if you had put ₹10,000 every week into the
      top small and micro cap names it picked, using only data that was public at the time. Same money, same
      dates, compared with the Nifty 500 index.</p>
    <div id="bt-small"></div>
    <div id="smallLive" class="livebox"></div>
  </section>
</section>

<!-- ============ TAB 2: LARGE & MID CAPS ============ -->
<section class="pane" id="pane-large" hidden>
  <div class="panehero large">
    <div class="heroCopy">
      <div class="overline">Large &amp; mid caps · Nifty 50 + Midcap 150</div>
      <h2>The best large and mid cap companies (Buffett score)</h2>
      <p>India's 50 largest companies (Nifty 50) and the Nifty Midcap 150, scored by the same engine and the same
        Buffett checklist as the small caps. All 50 Nifty names are scored; the top 13 make the Nifty watchlist.
        The Midcap 150 is ranked inside its own index. Financial companies carry a note: ROCE, debt/equity and
        free cash flow do not mean the same thing for banks, NBFCs and insurers.</p>
      <div class="heroStats" id="largeHeroStats"></div>
    </div>
    <div class="heroPickHost" id="largePick"></div>
  </div>

  <section>
    <h2 class="sec">Full large &amp; mid ranking (Buffett score) <span class="count" id="bigCount"></span></h2>
    <p class="lede">Pick the Nifty 50 or the Midcap 150, search, sort, and click any row for the full
      breakdown. Rank moves and ★ stars cover the small/micro screen only; Nifty 50 rows show the same score
      build-up and gates as every other company. On a phone, the table shows Symbol, Company, Score
      and Tier first; tick <b>Show all columns</b> for the rest.</p>
    <div class="tabs" id="bigTabs"></div>
    <div class="controls">
      <input id="bigSearch" type="search" placeholder="Search symbol, company or sector…" aria-label="Search large and mid ranking">
      <button type="button" class="clrbtn" id="bigClear">Clear search</button>
      <span class="muted" style="font-size:12px" aria-live="polite">Sorted by <b id="bigSortLabel">Buffett score</b> — click or press Enter on a column to change</span>
    </div>
    <div class="tablewrap" id="bigTableWrap"><table id="bigTable"><thead><tr id="bigHead"></tr></thead><tbody id="bigBody"></tbody></table></div>
  </section>

  <section>
    <h2 class="sec">This week's spotlight companies (Buffett score) <span class="count" id="largeCount"></span></h2>
    <p class="lede">The top Nifty 50 watchlist names and the top Midcap 150 names by Buffett score. Click any
      card for the full parameter breakdown and gates. A spotlight is a research shortlist, not a buy order:
      check the watch-outs and the company's own filings before acting.</p>
    <div class="cards" id="largeCards"></div>
  </section>

  <section>
    <h2 class="sec">₹10,000 a week over the past 2 years (Buffett score rule, backtest) <span class="count" id="btLargeCount"></span></h2>
    <p class="lede">The same weekly rule applied to the Nifty 50 and Midcap 150 universe: every week ₹10,000
      buys the top-scoring names that pass the quality and valuation gates, ranked inside the large and mid
      cap group. Point-in-time data only, compared with the Nifty 500 index.</p>
    <div id="bt-large"></div>
  </section>
</section>

<!-- ============ TAB 3: MOMENTUM SCALPING ============ -->
<section class="pane" id="pane-scalp" hidden>
  <div class="panehero scalp">
    <div class="overline">Momentum lab · daily prediction · short-term only</div>
    <h2>Momentum scalping lab — short-term only (price momentum, not Buffett)</h2>
    <p>This tab is deliberately different from the other two. It holds stocks for <b>3 to 20 trading days</b>,
      ranks them by price momentum alone, and exits on a trailing stop. There is no business-quality,
      valuation, owner or governance test here — Buffett's rules are for years, not days. Seven rules are
      backtested on this year's daily prices, and a daily breakout model (v3) issues rule-qualified buy calls.
      Treat it as research, not advice.</p>
    <div class="heroStats" id="moStats"></div>
    <div class="jump">
      <a href="#s-predict" data-jump="s-predict">Daily prediction</a>
      <a href="#s-best" data-jump="s-best">Best rule</a>
      <a href="#s-strategies" data-jump="s-strategies">Strategies &amp; picks</a>
      <a href="#s-compare" data-jump="s-compare">Rule comparison</a>
      <a href="#s-twoyear" data-jump="s-twoyear">Two-year check</a>
      <a href="#s-real" data-jump="s-real">Next-day check</a>
      <a href="#s-limits" data-jump="s-limits">Limits</a>
    </div>
  </div>

  <div class="warnbanner"><span class="wico"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18h.01"/></svg></span>
    <div><b>Not a long-term investment section.</b> Momentum trading means many trades, short holding
      periods, and real costs (brokerage, STT, slippage). The rules were tuned by testing many settings on
      2025 and 2026, so their past returns are flattered. Never risk money you cannot afford to lose.</div></div>

  <section id="s-predict">
    <h2 class="sec">Daily prediction v3 — 52-week breakout with market filter (price momentum, not Buffett) <span class="count" id="prCount"></span></h2>
    <p class="lede">Model v3 buys one kind of setup: a stock that closes at a new 52-week high while the broad market is in an uptrend.
      It reads daily prices, volume and the Nifty 50 only. It issues at most one call a day and exits on a fixed target, a wide
      trailing stop, or an 18-day cap.</p>
    <div id="prBest"></div>
    <h3 class="subhead">Buy calls — rule-qualified (model v3)</h3>
    <p class="lede" id="prCallIntro"></p>
    <div class="callgrid" id="prCalls"></div>
    <h3 class="subhead">Momentum watchlist — strongest 3-month returns today (v4 test rule)</h3>
    <div class="tablewrap" style="max-height:none;margin-top:14px"><table class="picktable" id="prPicks"></table></div>
    <p class="pfnote" id="prNote"></p>
    <h3 class="subhead">Buy call log — every tip kept for review</h3>
    <p class="lede" id="prLogText"></p>
    <div id="prCallStats"></div>
    <div class="tablewrap" style="max-height:520px"><table class="picktable" id="prCallLog"></table></div>
    <p class="pfnote">Returns are per call, from the tip-day close, before costs. Open calls show the latest close and the trailing stop now. Closed calls show the exit price and the reason. Calls are never deleted; the log keeps growing. Target is fixed at tip time. Typical hold is a rough guide from past calls, not a promise.</p>
    <h4 class="sub4">Your real fills — your prices vs the model</h4>
    <p class="lede">For each call you actually traded, type your net return % (plus or minus, after costs) in the box. The model column is the v3 return from the tip-day close on the same call; the difference shows what your real entry, exit and costs cost or added. Your entries are saved in this browser and in a small cloud table (Baserow), so the same entries show on any device. Because the page has no server, the table token is in the page code; keep this table for returns only.</p>
    <div id="prRealStats"></div>
    <div class="tablewrap" style="max-height:360px"><table class="picktable" id="prRealFills"></table></div>
    <div class="rftools"><button type="button" class="rfbtn" id="rfExport">Export fills</button><label class="rfbtn" for="rfImport">Import fills</label><input type="file" id="rfImport" accept="application/json,.json" hidden><button type="button" class="rfbtn" id="rfClear">Clear all</button><span id="rfSync" class="muted" style="font-size:11px;align-self:center"></span></div>
    <p class="pfnote">Each box saves as you type: first in this browser, then to the cloud table. Write the return as a number: for example +5.2 or -2.4 (a % sign is fine). Empty rows are ignored. If a cloud save fails, your entry stays in this browser and the status text says so. Export saves your entries to a file for a backup.</p>
    <h4 class="sub4">Tip history — entry to now, day by day</h4>
    <p class="lede">Each tip opens to show its price path from entry to now, the highest close and the exit or latest price. Hover over the line to see the date, close, change from entry and any note.</p>
    <div id="prCallHistory"></div>
    <h3 class="subhead">Call backtest — every v3 call in 2025 and 2026</h3>
    <p class="lede" id="prCallTestLede"></p>
    <div id="prCallTestStats"></div>
    <div class="tablewrap" style="max-height:none"><table class="picktable" id="prCallYears"></table></div>
    <h4 class="sub4">Result by how long the call lasted</h4>
    <div class="tablewrap" style="max-height:none"><table class="picktable" id="prCallBuckets"></table></div>
    <h4 class="sub4">Month by month — calls opened in each month</h4>
    <p class="lede" id="prHoldCheck"></p>
    <div class="tablewrap" style="max-height:none"><table class="picktable" id="prMonths"></table></div>
    <p class="pfnote" id="prCallTestNote"></p>
    <h3 class="subhead">How v3 works, what changed, and its limits</h3>
    <details class="pfmore" open><summary>Rule, old vs new, and limits</summary><div id="prMore" class="morebody"></div></details>
  </section>

  <section id="s-real">
    <h2 class="sec">Realistic v3 check — next-day entry and costs <span class="count">new</span></h2>
    <p class="lede" id="replayLede"></p>
    <div class="tablewrap" style="max-height:none"><table class="picktable" id="replayTable"></table></div>
    <p class="pfnote" id="replayNote"></p>
  </section>

  <section id="s-best">
    <h2 class="sec">This year's best rule (price momentum, not Buffett) <span class="count" id="moCount"></span></h2>
    <div id="moBest"></div>
  </section>

  <section id="s-strategies">
    <h2 class="sec">The seven strategies and today's picks (price momentum, not Buffett)</h2>
    <p class="lede">Pick a rule to see how it did, the exact rules behind it, and the names it would buy or
      watch on the latest close. Click any pick for the company's Buffett-side breakdown, where available.</p>
    <div class="motabs" id="moTabs"></div>
    <div class="modetail" id="moDetail"></div>
  </section>

  <section id="s-compare">
    <h2 class="sec">Strategy comparison — this calendar year (price momentum, not Buffett)</h2>
    <p class="lede">All rules start with the same paper ₹1,00,000 on 1 January, pay 0.125% on every buy and
      sell, and use the same daily prices. The index row buys and holds the Nifty 50 with the same starting
      money.</p>
    <div class="tablewrap" style="max-height:none"><table class="picktable" id="moCompare"></table></div>
  </section>

  <section id="s-twoyear">
    <h2 class="sec">Tuned rules — tested on 2025 and 2026 (price momentum, not Buffett) <span class="count">2-year check</span></h2>
    <p class="lede">The weaker rules were dropped. These four designs were kept after testing many settings
      (top 5 to 20 names, hold 5 to 20 days, stop 0 to 12%, with and without a Nifty 50 market filter).
      The filter only allows new buys when the Nifty 50 is above its 50-day average; open positions still
      exit on time or stop. Same ₹1,00,000 start and 0.25% round-trip costs in both years.</p>
    <div class="tablewrap" style="max-height:none"><table class="picktable" id="moTwoYear"></table></div>
    <p class="pfnote" id="moTwoYearNote"></p>
  </section>

  <section id="s-limits">
    <h2 class="sec">What this test cannot tell you</h2>
    <div id="moCaveats"></div>
  </section>
</section>

<!-- ============ TAB 4: COMPANY REPORT ============ -->
<section class="pane" id="pane-report" hidden>
  <div class="panehero report">
    <div class="overline">Company report · Warren meter + v3 momentum</div>
    <h2>Company report — Warren meter and v3 momentum in one place</h2>
    <p>Type a company name or its NSE symbol. The report joins two views of the same company: the
      <b>Warren meter</b> (the Buffett score from this week's run: quality, valuation, growth, durability,
      owner, credibility and governance) and the <b>v3 momentum check</b> (the daily 52-week-high breakout rule
      with a Nifty 50 market filter). The two rules look for different things: the Warren meter asks if the
      business is good and cheap, v3 asks if the price is strong today. Research only, not investment advice.</p>
    <div class="heroStats" id="repHeroStats"></div>
  </div>

  <section>
    <h2 class="sec">Look up a company <span class="count" id="repCount"></span></h2>
    <p class="lede">Enter a symbol (for example LAURUSLABS) or part of a company name (for example Laurus).
      Pick a match from the list or click Get report. The report shows the Warren meter breakdown and the v3
      rule checks for the latest close.</p>
    <div class="repctrl">
      <input id="repSearch" type="search" list="repList" placeholder="Type a symbol or company name…" autocomplete="off" aria-label="Company symbol or name">
      <datalist id="repList"></datalist>
      <button id="repGo" class="repbtn" type="button">Get report</button>
    </div>
    <div id="repHits" class="rephits"></div>
    <div id="repOut"></div>
  </section>
</section>

<!-- ============ SHARED: NEWS ============ -->
<section>
  <h2 class="sec">What the market is talking about (news headlines)</h2>
  <p class="lede"><span id="newsDates"></span>Index and smallcap context, plus the news around each name on
    this screen. Each story shows its source and date. A red tag is a reason to look before buying, not a sell
    signal. News never changes a score.</p>
  <div class="newsgrid">
    <div class="newsbox"><h4>Market context</h4><ul class="newslist" id="marketNews"></ul></div>
    <div class="newsbox"><h4>Company headlines</h4><ul class="newslist" id="companyNews"></ul></div>
  </div>
</section>

<!-- ============ SHARED: LEGEND + RUNS ============ -->
<section>
  <h2 class="sec">How to read this</h2>
  <details class="legend">
    <summary>The scores, the gates, the four tabs, and why a name is or is not recommended</summary>
    <h4>The four tabs</h4>
    <p>A bracket after a heading shows the basis for that section: <b>Buffett score</b> for the two long-term tabs, and <b>price momentum (not Buffett)</b> for the scalping lab.</p>
    <h4>Good business, good investment, value range and data reliability</h4>
    <ul>
      <li><b>View</b> joins quality with price: high quality + cheap valuation = potential opportunity;
        high quality + high price = watchlist; low quality + cheap = potential value trap;
        high quality with a weakening record = needs investigation. The Buffett score alone does not
        make a good investment.</li>
      <li><b>Intrinsic value range</b> (in the company drawer) = EPS × a fair P/E (7 + expected earnings
        growth %, kept between 10x and 30x), with a lower band at −25% (conservative) and an upper band
        at +25% (optimistic). Margin of safety = (base value − price) ÷ base value. It is a simple model,
        not a full valuation, and it never changes a score.</li>
      <li><b>Valuation checks</b>: P/E against the median of its industry in this run, P/E against its own
        monthly P/E record (0 = cheapest, 100 = dearest), earnings yield against the 6.5% G-sec, and
        free-cash-flow yield.</li>
      <li><b>Data</b> badge: High = most key fields, multi-year statements and credibility data present;
        Medium = some missing or no multi-year data; Low = significant gaps. The drawer lists the missing
        fields, the dates and the source of each input. A high score on thin data is not the same as a
        high score on complete data.</li>
      <li><b>Sector scorecard</b>: median score, quality and valuation by industry for industries with at
        least three scored names in the run.</li>
      <li><b>Backtest check</b>: return a year (XIRR), worst fall of the strategy's own value, Sharpe ratio,
        weekly volatility, up-week share, a 0.25%-a-side cost estimate and a first-half vs second-half
        split. The rule was tuned on the same window, so these numbers are not out-of-sample.</li>
      <li><b>What-if valuation calculator</b> (drawer): change growth, years, discount rate and terminal
        growth to see a value per share from a simple earnings-discount model. Rough check only.</li>
      <li><b>My watchlist</b>: save names from a drawer; they stay in this browser with the score and date
        saved at the time, next to the score now. No alerts, nothing leaves the browser.</li>
      <li><b>Ask about this company</b> (drawer): five preset questions, or type your own question
        (for example "is it cheap?", "what is the debt?", "when are the results?"). Answers come from
        the saved data for that name and follow simple keyword rules. It is not an AI chatbot and
        calls no outside service.</li>
      <li><b>Upcoming events</b>: results dates and dividend dates from Yahoo Finance for the alerts and
        top names. Dates are often estimates — check the exchange filing. Events never change a score.</li>
      <li><b>Walk-forward check</b> (backtest): 400 rules tested on the older weeks only, then the best one
        judged on the newer weeks. One split is a check on the process, not proof of future returns.</li>
      <li><b>Filters and call charts</b>: the small & micro table filters by sector, View, quality and
        valuation. In the Momentum lab call log, open a saved call to see its price path from entry to
        exit with the target and trailing stop lines.</li>
    </ul>
    <ul>
      <li><b>Small &amp; micro gems</b> — the Buffett checklist on the Nifty Smallcap 250 and Microcap 250,
        with a ₹10,000-a-week practice track record for that universe over the past 2 years.</li>
      <li><b>Large &amp; mid caps</b> — the same checklist on the Nifty 50 (top 13 = watchlist) and the Nifty
        Midcap 150, this week's spotlight companies, and a ₹10,000-a-week track record for that universe.</li>
      <li><b>Momentum scalping lab</b> — short-term price-momentum rules, held 3–20 trading days, backtested on
        this year's daily data with a 2025–2026 check for the tuned rules. It does <b>not</b> use the Buffett score
        and is not long-term investing.</li>
      <li><b>Company report</b> — type a symbol or company name to see one company through both lenses:
        the Warren meter (Buffett score breakdown, gates, owner tests, lenses) and the v3 momentum check
        (52-week high, 50-day average, market filter, target and stop, and any v3 call in the log).</li>
    </ul>
    <h4>The five business scores (0–100)</h4>
    <ul>
      <li><b>Quality</b> — ROE, operating margin, debt, liquidity, cash generation. A business that earns
        high returns without leverage.</li>
      <li><b>Valuation</b> — P/E, P/B and free-cash-flow yield. A great business at a silly price is still a
        bad purchase.</li>
      <li><b>Growth</b> — revenue and earnings trend, weighted low: growth only counts when it earns a return
        on the capital it consumes.</li>
      <li><b>Durability</b> — the multi-year record: average ROCE, worst-year ROE, margin stability, years of
        positive free cash flow, revenue CAGR.</li>
      <li><b>Owner</b> — what management does with the cash it keeps: the one-dollar retained test, return on
        incremental capital, capex intensity, dilution, owner-earnings yield against the G-sec.</li>
    </ul>
    <h4>The two audit layers</h4>
    <ul>
      <li><b>Credibility</b> — did management deliver what it promised, and do the accounts back it up?</li>
      <li><b>Governance</b> — promoter holding and pledged shares, from screener.in.</li>
    </ul>
    <h4>The gates (a name below any of these is never alerted, however cheap)</h4>
    <ul>
      <li>Size band ₹__MCAP_MIN__–__MCAP_MAX__ Cr; debt/equity ≤ __MAX_DE__ (when debt/equity is missing, this gate does not block).</li>
      <li>Data cover: at least __MIN_COVER__% of the 7 key fields (__KEY_FIELDS__). A missing field lowers data cover; it is never filled with a guess.</li>
      <li>Quality ≥ <b>__MIN_Q__</b>, valuation ≥ <b>__MIN_V__</b>, final score (composite) ≥ <b>__MIN_C__</b>.</li>
      <li>Credibility ≥ <b>__MIN_CRED__</b> and owner score ≥ <b>__MIN_OWNER__</b>. These two need the multi-year check; if it was not computed, the name fails closed and is not alerted.</li>
      <li>Promoter holding ≥ <b>__MIN_PROM__</b>% and pledge ≤ <b>__PLEDGE_MAX__</b>%. These apply only when data exists; missing promoter or pledge data does not block.</li>
      <li>At most __MAX_ALERTS__ alerts per run, and the same company is not alerted again for __COOLDOWN__ days.</li>
    </ul>
    <h4>Two other alert reasons</h4>
    <p>Besides quality + valuation + composite, a name alerts if either of these holds and it passes the gates above:</p>
    <ul>
      <li>Pullback: price ≥ __DD_PCT__% below its 52-week high, with quality ≥ __DD_Q__.</li>
      <li>Wonderful business at a fair price: quality ≥ __W_Q__, owner ≥ __W_OWN__, valuation ≥ __W_V__, composite ≥ __W_C__.</li>
    </ul>
    <h4>How the score is blended</h4>
    <ul>
      <li>Modern lens (the score used for ranking): __W_MODERN__.</li>
      <li>Credibility, when computed, is blended in at 20%: the five scores carry 80%. Governance, when known, is blended in at __GOV_W__%.</li>
      <li>Graham lens: __W_GRAHAM__. Franchise lens: __W_FRANCHISE__.</li>
      <li>Each sub-score is the sum of points for its parameters. Open any company to see every parameter, its points, its rule and the gate result. A missing sub-score is left out and the other weights are re-scaled; it is never counted as zero.</li>
    </ul>
    <h4>Tiers</h4>
    <ul>
      <li><b>A</b> (score ≥ <b>__TIER_A__</b>) — act on it now: do the annual report and concall work this week.</li>
      <li><b>B</b> (≥ <b>__TIER_B__</b>) — shortlist; watch the next quarterly result before acting.</li>
      <li><b>C</b> (≥ <b>__TIER_C__</b>) — passed the gates but ranks lower; a research lead, not a buy.</li>
      <li><b>D</b> (below <b>__TIER_C__</b>) — very weak score: many tests fail; not a buy.</li>
    </ul>
    <h4>Why three lenses</h4>
    <p>Buffett's criteria stayed put, his weights did not. <b>Graham lens</b> is his 1960s
      statistical-cheapness stance, <b>franchise lens</b> his 1980s–90s willingness to pay for a moat,
      and <b>modern</b> (the score used for ranking) his later "wonderful business at a fair price,
      judged against the risk-free alternative".</p>
    <h4>The ★ star: consistent rankers</h4>
    <p>A <span class="star">★</span> next to a company means it held a high rank week after week across the
      runs kept in the last 90 days: scored in at least 4 runs and 75% of the window, in the top tenth of its
      group (or top 10) in 75% of those runs, and never out of the top quarter. Hover the star for the exact
      ranks. It does not change the score and is not a buy signal.</p>
    <h4>Technical read and past scenarios</h4>
    <p>Recommended names carry a technical read — moving averages, RSI, volatility, drawdown and a timing
      score — plus a scenario study: the last times the company traded at a trailing P/E within ±15% of
      today's and what the price did over the next 6, 12 and 24 months. Technicals never change a score.</p>
    <h4>The ₹10,000-a-week track records</h4>
    <p>Each week ₹10,000 is added to a paper account and buys that week's highest-ranked names that pass the
      swept rule (quality ≥ 58, valuation ≥ 25, composite ≥ 55, price higher than 13 weeks ago), equal
      slices, up to four names. A holding is sold if it falls 10% from its highest price since the buy.
      <b>This replay tests the swept rule, not the live weekly alert rule.</b> Live alerts need quality ≥ 70,
      valuation ≥ 55, composite ≥ 70, credibility ≥ 50 and owner ≥ 45, and the replay cannot rebuild credibility,
      owner or governance scores for past years. The backtest uses only
      annual statements from 1 June after each March year end (the 60-day filing deadline), plus that week's close.
      It is still biased:
      the universe is today's index membership, Yahoo keeps only about four annual columns, and costs and
      dividends are ignored. The live practice ledger has run since late November 2026.</p>
    <h4>The momentum scalping lab</h4>
    <p>Seven rules (3-month relative strength, 6-month momentum skipping the last month, 52-week-high breakout
      with a Nifty 50 trend filter
      with volume, 20/50 EMA cross with RSI and ADX, a Minervini-style trend template, and a 5-day burst)
      each start with ₹1,00,000 on 1 January and pay 0.25% round-trip costs. Every fill is assumed at the
      day's close. The window is less than one year, the rules were chosen after seeing the same data, and
      live slippage in small caps can be much worse than the cost assumed. It is a research tool only.</p>
  </details>

  <details class="legend" style="margin-top:10px">
    <summary>Run history and raw files</summary>
    <table class="runs" id="runsTable"></table>
    <p class="lede" style="margin-top:10px">The dashboard is rebuilt at the end of every weekly run. Raw CSV
      and HTML sit in <code>site/reports/</code>.</p>
  </details>
</section>

<footer>
  Generated automatically from Yahoo Finance fundamentals and price history, screener.in governance data
  and Google News headlines. Small-cap fundamentals are often stale or missing — the key-fields column says
  how many key fields were found. The momentum lab uses price data only and is not investment advice. Research
  tool, not investment advice; verify anything you act on with a SEBI-registered adviser and the company's
  own filings.
</footer>
</main>

<div class="backdrop" id="backdrop"></div>
<aside class="drawer" id="drawer" role="dialog" aria-modal="true" aria-label="Company breakdown" aria-hidden="true"></aside>

<script>const DATA = /*__DATA__*/;</script>
<script>
(function(){
  'use strict';
  const D = DATA, R = D.rows || [], H = D.history || {}, N = D.news || {market:[], companies:{}};
  const _allNews = (N.market || []).slice();
  Object.keys(N.companies || {}).forEach(function(k){ _allNews.push.apply(_allNews, N.companies[k] || []); });
  const _newsDates = _allNews.map(function(h){ return h && h.date; }).filter(Boolean).sort();
  const NEWEST_NEWS = _newsDates.length ? _newsDates[_newsDates.length-1] : (N.as_of || D.as_of);
  const NEWS_STALE = !!(NEWEST_NEWS && D.as_of && (new Date(D.as_of) - new Date(NEWEST_NEWS)) > 7*86400000);
  const T = D.tech || {};
  const N50D = D.nifty50 || {}, N50 = N50D.rows || [];
  const ALERT = new Set((D.alerts||[]).map(a => a.symbol));
  const ALERTMAP = new Map((D.alerts||[]).map(a => [a.symbol, a]));
  const bySym = new Map(R.map(r => [r.symbol, r]));
  N50.forEach(r => bySym.set(r.symbol, r));
  const BUCK = D.buckets || {};
  N50.forEach(r => { BUCK[r.symbol] = 'nifty'; });
  const CAPN = {mid:'the Nifty Midcap 150', small:'the Nifty Smallcap 250', micro:'the Nifty Microcap 250', nifty:'the Nifty 50', other:'its group'};
  const SUBNAME = {quality:'Quality', growth:'Growth', valuation:'Valuation', durability:'Durability', owner:'Owner test'};
  const CAPSHORT = {mid:'Midcap', small:'Smallcap', micro:'Microcap', nifty:'Nifty 50', other:'—'};
  const EX = D.explain || {}, XM = EX.meta || {};
  const RS = D.research || {}, RSROW = RS.rows || {}, SECT = RS.sector || [], RBT = RS.backtest || {}, RBT_L = RS.backtest_large || {};
  const EV = D.events || {}, EVBY = EV.by_symbol || {}, WF = D.walkforward || {};
  const rsOf = sym => RSROW[sym] || {};
  const LABEL_CLS = {opportunity:'lb-opp', fair:'lb-fair', watchlist:'lb-watch', investigate:'lb-inv', trap:'lb-trap', decent:'lb-dec', weak:'lb-weak', average:'lb-avg'};
  function labelPill(sym){
    const l = rsOf(sym).label;
    if (!l) return '<span class="muted">—</span>';
    return '<span class="lbl ' + (LABEL_CLS[l.k] || 'lb-avg') + '" title="' + esc(l.why) + '">' + esc(l.t) + '</span>';
  }
  function relBadge(sym){
    const r = rsOf(sym).reliability || {};
    if (!r.level) return '<span class="muted">—</span>';
    const c = r.level === 'High' ? 'rb-hi' : r.level === 'Medium' ? 'rb-md' : 'rb-lo';
    return '<span class="rbadge ' + c + '" title="Data reliability ' + r.level + ' (' + r.score + '/100) · ' +
      r.n_missing + ' key fields missing">' + r.level + '</span>';
  }
  function miniTrend(sym){
    const h = (H[sym] || []).map(x => Number(x[1])).filter(v => !isNaN(v));
    if (h.length < 2) return '';
    const w = 46, ht = 14, lo = Math.min.apply(null, h), hi = Math.max.apply(null, h);
    const span = Math.max(1, hi - lo);
    const pts = h.map((v,i) => (1 + i * (w - 2) / (h.length - 1)).toFixed(1) + ',' +
      (ht - 1.5 - (v - lo) * (ht - 3) / span).toFixed(1)).join(' ');
    return '<svg class="minitrend" width="' + w + '" height="' + ht + '" viewBox="0 0 ' + w + ' ' + ht + '" aria-hidden="true">' +
      '<polyline fill="none" stroke="#7c968b" stroke-width="1.4" points="' + pts + '"/></svg>';
  }
  const capOf = s => BUCK[s] || 'other';
  const isGem = s => { const c = capOf(s); return c === 'small' || c === 'micro'; };
  const GEMS = R.filter(r => isGem(r.symbol));
  const MIDS = R.filter(r => capOf(r.symbol) === 'mid');
  const RANK = {};
  ['mid','small','micro','other'].forEach(function(c){
    R.filter(r => capOf(r.symbol) === c).slice()
      .sort((a,b) => (b.composite||0) - (a.composite||0))
      .forEach(function(r,i){ RANK[r.symbol] = i + 1; });
  });
  N50.slice().sort((a,b) => (b.composite||0) - (a.composite||0))
    .forEach((r,i) => { RANK[r.symbol] = i + 1; });

  // rank record across past runs: 1W / 1M / 1Y change inside the cap group
  const RH = D.ranks || {}, RR = D.rank_refs || {};
  const RCH = {w:'1W', m:'1M', y:'1Y'};
  function rankThen(sym, key){
    const ref = RR[key];
    if (!ref) return null;
    const hit = (RH[sym] || []).find(x => x[0] === ref);
    return hit ? hit[1] : null;
  }
  function rankDelta(sym, key){
    const ref = RR[key];
    if (!ref) return undefined;
    const was = rankThen(sym, key);
    if (was == null) return null;
    return was - (RANK[sym] || 0);
  }
  function refTitle(key){
    const d = RR[key];
    if (!d) return 'No run from about that long ago yet';
    const days = Math.round((new Date(D.as_of) - new Date(d)) / 86400000);
    return 'vs the ' + d + ' run (' + days + ' days ago)';
  }
  function chgCell(sym, key){
    const d = rankDelta(sym, key);
    if (d === undefined) return '<span class="muted" title="' + esc(refTitle(key)) + '">·</span>';
    const ref = RR[key], was = rankThen(sym, key), now = RANK[sym];
    if (d === null) return '<span class="muted" title="Not scored in the ' + esc(ref) + ' run">new</span>';
    if (d === 0) return '<span class="muted" title="Still #' + now + ' (same as ' + esc(ref) + ')">—</span>';
    const up = d > 0;
    return '<span class="' + (up ? 'up' : 'down') + '" title="Rank #' + was + ' on ' + esc(ref) +
      ', now #' + now + '">' + (up ? '▲' : '▼') + Math.abs(d) + '</span>';
  }
  function rankChgText(sym){
    const parts = [];
    ['w','m','y'].forEach(function(k){
      const d = rankDelta(sym, k);
      if (d === undefined) return;
      if (d === null) { parts.push(RCH[k] + ' new'); return; }
      if (d === 0) { parts.push(RCH[k] + ' unchanged'); return; }
      parts.push(RCH[k] + ' ' + (d > 0 ? '▲' + d : '▼' + (-d)));
    });
    return parts.length ? 'Rank move: ' + parts.join(' · ') + '. ' : '';
  }
  // ★ consistency
  const CON = D.consistent || {};
  function isStar(sym){ const c = CON[sym]; return !!(c && c.star); }
  function starTitle(sym){
    const c = CON[sym];
    if (!c || !c.star) return 'Not a consistent top ranker yet';
    return 'Consistent ranker: top 10% of its group in ' + c.top + ' of ' + c.runs +
      ' runs since ' + c.first + ', rank #' + c.best + ' to #' + c.worst + ' of ' + c.group +
      ' (now #' + c.rank + ')';
  }
  function starCell(sym){
    return isStar(sym)
      ? '<span class="star" title="' + esc(starTitle(sym)) + '">★</span>'
      : '<span class="muted" title="' + esc(starTitle(sym)) + '">·</span>';
  }
  function starNote(sym){
    const c = CON[sym];
    if (!c || !c.star) return '';
    return '<div class="verdict" style="background:#fdf7e3;border-color:#ecd9a8">★ <b>Consistent ranker</b> — top 10% of its group in ' +
      c.top + ' of ' + c.runs + ' runs since ' + esc(c.first) + '. Rank #' + c.best + ' to #' + c.worst +
      ' of ' + c.group + ' across those runs; now #' + c.rank + '. The star does not change the score.</div>';
  }
  const money = v => v==null ? '<span class="muted">—</span>' : Number(v).toLocaleString('en-IN',{maximumFractionDigits:0});
  const f1 = v => (v==null || isNaN(v)) ? '<span class="muted">—</span>' : (Math.round(v*10)/10).toFixed(1);
  const f2 = v => (v==null || isNaN(v)) ? '<span class="muted">—</span>' : (Math.round(v*100)/100).toFixed(2);
  const pct = v => v==null ? '<span class="muted">—</span>' : f1(v)+'%';
  const esc = s => String(s==null?'':s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const tierOf = s => s==null ? 'C' : (s >= D.tier_a ? 'A' : s >= D.tier_b ? 'B' : s >= (D.tier_c == null ? 50 : D.tier_c) ? 'C' : 'D');
  const tone = v => v==null ? 's-bad' : (v>=70 ? 's-good' : v>=50 ? 's-mid' : 's-bad');
  const barColour = v => v==null ? '#dfe3df' : (v>=70 ? '#0a3a2b' : v>=50 ? '#1f4777' : '#8a938e');
  const headline = sym => (N.companies || {})[sym] || [];
  const risks = sym => headline(sym).filter(h => h.tag === 'risk');
  const prevRuns = new Set((D.runs||[]).filter(r => r.date !== D.as_of).map(r => r.date));
  const appearedBefore = sym => (H[sym] || []).some(x => prevRuns.has(x[0]));
  const isNew = sym => (D.runs||[]).length > 1 && ALERT.has(sym) && !appearedBefore(sym);
  const signed = v => (v==null ? '—' : (v>0?'+':'') + f1(v));
  const num = v => (v==null || isNaN(v)) ? '<span class="muted">—</span>' : (v>0?'+':'') + f1(v);
  const shortINR = v => v == null ? '—' : (v >= 1e7 ? '₹' + (v / 1e7).toFixed(2) + ' Cr' : v >= 1e5 ? '₹' + (v / 1e5).toFixed(2) + ' L' : '₹' + Math.round(v).toLocaleString('en-IN'));

  // ---- header ----
  const PRICE_AS_OF = D.price_as_of || ((D.predict || {}).as_of) || D.as_of;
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
  const VISIT_KEY = 'wsj_last_visit_v1';
  let LAST_VISIT = null;
  try { LAST_VISIT = JSON.parse(localStorage.getItem(VISIT_KEY) || 'null'); } catch (err) { LAST_VISIT = null; }
  const FRESH_CALL_KEYS = new Set();
  const FRESH_ALERTS = new Set();
  let FRESH_CALL_COUNT = 0, FRESH_ALERT_COUNT = 0;
  if (LAST_VISIT && typeof LAST_VISIT === 'object') {
    (((D.predict || {}).calls || {}).list || []).forEach(function(c){
      if ((c.tip_date || '') > (LAST_VISIT.price || '')) {
        FRESH_CALL_KEYS.add((c.tip_date || '') + '|' + c.symbol);
        FRESH_CALL_COUNT += 1;
      }
    });
    if ((LAST_VISIT.run || '') && (D.as_of || '') > (LAST_VISIT.run || '')) {
      (D.alerts || []).forEach(function(a){ FRESH_ALERTS.add(a.symbol); FRESH_ALERT_COUNT += 1; });
    }
  }
  document.getElementById('asof').innerHTML =
    'Last weekly run <b>' + esc(D.as_of) + '</b><br>lens: ' + esc(D.lens) +
    (D.fetched ? ' · fetched in ' + esc(D.fetched) + 's' : '');
  document.getElementById('stamp').innerHTML =
    'Latest price <b>' + fmtDay(PRICE_AS_OF) + '</b> · Page built <b>' + fmtWhen(D.built_at) + '</b>';
  const newNotice = document.getElementById('newNotice');
  if (newNotice && LAST_VISIT && typeof LAST_VISIT === 'object') {
    const seenTxt = LAST_VISIT.seen_at ? fmtWhen(LAST_VISIT.seen_at) : fmtDay(LAST_VISIT.price || LAST_VISIT.run);
    if (FRESH_CALL_COUNT || FRESH_ALERT_COUNT) {
      newNotice.hidden = false;
      newNotice.innerHTML = '<b>New since your last visit</b> (' + seenTxt + '): ' +
        (FRESH_CALL_COUNT ? FRESH_CALL_COUNT + ' new daily ' + (FRESH_CALL_COUNT === 1 ? 'tip' : 'tips') : '') +
        (FRESH_CALL_COUNT && FRESH_ALERT_COUNT ? ' · ' : '') +
        (FRESH_ALERT_COUNT ? FRESH_ALERT_COUNT + ' new weekly ' + (FRESH_ALERT_COUNT === 1 ? 'alert' : 'alerts') : '') + '.';
    } else {
      newNotice.hidden = false;
      newNotice.innerHTML = 'No new picks since your last visit (' + seenTxt + ').';
    }
  }
  try { localStorage.setItem(VISIT_KEY, JSON.stringify({price: PRICE_AS_OF, run: D.as_of, seen_at: new Date().toISOString()})); } catch (err) { }
  document.getElementById('chips').innerHTML = [
    ['Universe', D.universe ? D.universe + ' names' : '—'],
    ['Scored', D.scored != null ? D.scored + (D.universe ? ' of ' + D.universe : '') : '—'],
    ['With multi-year data', D.deep != null ? D.deep + (D.universe ? ' of ' + D.universe : '') : '—'],
    ['Alerts this week', (D.alerts||[]).length],
    ['Headlines as of', NEWEST_NEWS + (NEWS_STALE ? ' (older)' : '')]
  ].map(([k,v]) => '<span class="chip">'+k+' <b>'+esc(v)+'</b></span>').join('') +
  '<span class="chip warn">' + esc(D.lens) + ' lens · research only, not investment advice</span>';


  // ---- tab switching ----
  const tabBtns = Array.prototype.slice.call(document.querySelectorAll('.maintab'));
  const TABS = ['gems','large','scalp','report'];
  function showTab(name, push){
    if (TABS.indexOf(name) < 0) name = 'gems';
    TABS.forEach(function(t){
      const pane = document.getElementById('pane-' + t);
      if (pane) pane.hidden = (t !== name);
      const btn = document.getElementById('tabbtn-' + t);
      if (btn) btn.classList.toggle('on', t === name);
    });
    if (push) {
      try { history.replaceState(null, '', '#' + name); } catch (err) { }
    }
  }
  tabBtns.forEach(b => b.onclick = () => showTab(b.dataset.tab, true));
  document.querySelectorAll('[data-jump]').forEach(function(b){
    b.onclick = function(e){
      e.preventDefault();
      const el = document.getElementById(b.dataset.jump);
      if (el && el.scrollIntoView) el.scrollIntoView({behavior:'smooth', block:'start'});
    };
  });

  // ---- shared helpers ----
  function techLine(sym){
    const t = T[sym];
    if (!t) return '';
    const f = ((t.analog||{}).fwd||{})['12m'];
    const bits = [];
    if (t.rsi != null) bits.push('RSI ' + f1(t.rsi));
    if (t.vs200 != null) bits.push(signed(t.vs200) + '% vs 200DMA');
    if (f && f.median != null) bits.push('<b>' + signed(f.median) + '%</b> median 12m after ' + f.n +
      ' past similar-P/E points (' + Math.round(f.hit*100) + '% up)');
    return bits.length ? '<div class="techline">' + bits.join(' · ') + '</div>' : '';
  }
  function quickWhy(r){
    const bits = [];
    if (r.quality != null) bits.push(r.quality>=75 ? 'high-quality business' : r.quality>=55 ? 'decent business' : 'average-quality business');
    if (r.valuation != null) bits.push(r.valuation>=55 ? 'cheap on the numbers' : r.valuation>=40 ? 'priced fairly' : 'not cheap');
    if (r.owner != null) bits.push(r.owner>=60 ? 'management compounds retained cash well' : r.owner>=45 ? 'management mostly earns its keep' : 'management earns little on the cash it keeps');
    return bits.join(', ');
  }
  function stockCard(a, opts){
    opts = opts || {};
    const t = tierOf(a.composite);
    const am = ALERTMAP.get(a.symbol);
    const why = opts.why || (am && am.alert_reason ? am.alert_reason : quickWhy(a));
    const watch = (opts.watch || (a.watch && a.watch.length ? a.watch : []));
    const rs = opts.news ? risks(a.symbol) : [];
    const newsBit = opts.news
      ? (rs.length ? '<div class="newsflag risk">⚠ ' + rs.length + ' risk headline' + (rs.length>1?'s':'') + ': ' + esc(rs[0].title) + '</div>'
        : (headline(a.symbol).length ? '<div class="newsflag ok">In the news: ' + esc(headline(a.symbol)[0].title) + '</div>' : ''))
      : '';
    return '<article class="card' + (ALERT.has(a.symbol) ? ' alertcard' : '') + '" data-sym="' + esc(a.symbol) + '" tabindex="0">' +
      '<span class="tier t' + t + '">' + t + '</span>' +
      '<div class="sym">' + esc(a.symbol) + ((isNew(a.symbol) || FRESH_ALERTS.has(a.symbol)) ? '<span class="newbadge">new</span>' : '') +
        (ALERT.has(a.symbol) ? '<span class="alertpill">Alert</span>' : '') +
        (opts.market ? '<span class="mktpill">' + esc(opts.market) + '</span>' : '') +
        (isGem(a.symbol) && isStar(a.symbol) ? ' <span class="star" title="' + esc(starTitle(a.symbol)) + '">★</span>' : '') + '</div>' +
      '<h3>' + esc(a.name || a.symbol) + '</h3>' +
      (a.industry ? '<div class="ind">' + esc(a.industry) + '</div>' : '') +
      (rsOf(a.symbol).label ? '<div class="lblrow">' + labelPill(a.symbol) + '</div>' : '') +
      '<div class="metrics">' +
        '<span><i>Score</i><b>' + f1(a.composite) + '</b></span>' +
        '<span><i>Quality</i><b>' + f1(a.quality) + '</b></span>' +
        '<span><i>Valuation</i><b>' + f1(a.valuation) + '</b></span>' +
        '<span><i>Owner</i><b>' + f1(a.owner) + '</b></span>' +
        '<span><i>P/E</i><b>' + f1(a.pe) + '</b></span>' +
        '<span><i>Mcap</i><b>₹' + money(a.mcap_cr) + ' Cr</b></span>' +
      '</div>' +
      (why ? '<div class="why">' + (opts.why === false ? '' : (opts.why ? esc(opts.why) : '<b>' + (am && am.alert_reason ? 'Why now:' : 'Why it fits:') + '</b> ' + esc(why))) + '</div>' : '') +
      (watch.length ? '<div class="why"><b>Watch-outs:</b><ul style="margin:4px 0 0;padding-left:18px">' +
        watch.map(w => '<li>' + esc(w) + '</li>').join('') + '</ul></div>' : '') +
      (opts.news ? techLine(a.symbol) : '') + newsBit + '</article>';
  }
  function heroPickHTML(r, opts){
    opts = opts || {};
    if (!r) return '';
    const t = tierOf(r.composite);
    const parts = [['Quality','quality'],['Valuation','valuation'],['Growth','growth'],['Durability','durability'],['Owner','owner']];
    const bars = parts.filter(p => r[p[1]] != null).map(p =>
      '<div class="hp-bar"><span>' + p[0] + '</span><i><em style="width:' + Math.max(0, Math.min(100, r[p[1]])) + '%"></em></i><b>' + f1(r[p[1]]) + '</b></div>').join('');
    const am = ALERTMAP.get(r.symbol);
    const why = (am && am.alert_reason) ? ('Why now: ' + am.alert_reason) : ('Why it fits: ' + (r.why || quickWhy(r)));
    return '<div class="heroPick' + (opts.cls ? ' ' + opts.cls : '') + '" data-sym="' + esc(r.symbol) + '" tabindex="0">' +
      '<div class="hp-top"><span class="hp-label">' + esc(opts.label || 'Top pick') + '</span>' +
      '<span class="hp-rank">Tier ' + t + (ALERT.has(r.symbol) ? ' · alert' : '') + '</span></div>' +
      '<h3>' + esc(r.name || r.symbol) + '</h3>' +
      '<div class="hp-sym">' + esc(r.symbol) + ' · ' + esc(r.industry || CAPSHORT[capOf(r.symbol)] || '') + '</div>' +
      '<div class="hp-score"><b>' + f1(r.composite) + '</b><span>Buffett score out of 100</span></div>' +
      '<div class="hp-bars">' + bars + '</div>' +
      '<div class="hp-why">' + esc(why) + '</div>' +
      '<div class="hp-go">Open the full breakdown →</div></div>';
  }

  // ============================================================
  // TAB 1: SMALL & MICRO GEMS
  // ============================================================
  const gemSorted = GEMS.slice().sort(function(a,b){
    const aa = ALERT.has(a.symbol) ? 1 : 0, bb = ALERT.has(b.symbol) ? 1 : 0;
    if (aa !== bb) return bb - aa;
    return (b.composite||0) - (a.composite||0);
  });
  const gemAlerts = GEMS.filter(r => ALERT.has(r.symbol));
  document.getElementById('gemCount').textContent = gemSorted.length
    ? Math.min(12, gemSorted.length) + ' shown · ' + gemAlerts.length + ' alert' + (gemAlerts.length === 1 ? '' : 's') + ' in this group' : '';
  document.getElementById('gemCards').innerHTML = gemSorted.length
    ? gemSorted.slice(0, 12).map(r => stockCard(r, {news:true})).join('')
    : '<div class="emptybox">No small or micro cap names were scored in this run.</div>';
  const gemTop = gemSorted[0], gemAlertTop = gemAlerts[0];
  const gemTopAll = GEMS.slice().sort(function(a,b){ return (b.composite||0) - (a.composite||0); })[0];
  document.getElementById('gemHeroStats').innerHTML =
    '<div class="hstat"><b>' + GEMS.length + '</b>small &amp; micro names scored</div>' +
    '<div class="hstat"><b>' + gemAlerts.length + '</b>research alerts this week</div>' +
    (gemTopAll ? '<div class="hstat"><b>' + esc(gemTopAll.symbol) + ' · ' + f1(gemTopAll.composite) + '</b>highest score in this group</div>' : '') +
    (gemAlertTop ? '<div class="hstat"><b>' + esc(gemAlertTop.symbol) + ' · ' + f1(gemAlertTop.composite) + '</b>highest-scoring alert</div>' : '');
  document.getElementById('gemPick').innerHTML = heroPickHTML(gemAlertTop || gemTop,
    {label: gemAlertTop ? 'Highest-scoring alert' : 'Highest score in this group'});

  // gems table (old global renderer, restricted to small + micro)
  const COLS = [
    {k:'rank', t:'#'},
    {k:'chg_w', t:'1W', rc:'w'},
    {k:'chg_m', t:'1M', rc:'m'},
    {k:'chg_y', t:'1Y', rc:'y'},
    {k:'star', t:'★'},
    {k:'symbol', t:'Symbol', s:1, type:'s'},
    {k:'name', t:'Company', s:1, type:'s'},
    {k:'cap', t:'Cap', s:1},
    {k:'composite', t:'Score', s:1},
    {k:'tier', t:'Tier'},
    {k:'label', t:'View', s:1},
    {k:'reliability', t:'Data'},
    {k:'quality', t:'Q'}, {k:'valuation', t:'V'}, {k:'growth', t:'G'},
    {k:'durability', t:'D'}, {k:'owner', t:'Owner'},
    {k:'credibility', t:'Cred'}, {k:'governance', t:'Gov'},
    {k:'pe', t:'PE'}, {k:'pb', t:'P/B'}, {k:'roe', t:'ROE%'},
    {k:'roce_avg', t:'ROCE%'}, {k:'de', t:'D/E'},
    {k:'mcap_cr', t:'Mcap Cr'}, {k:'drawdown', t:'From 52wH%'},
    {k:'t_rsi', t:'RSI', tech:'rsi'},
    {k:'t_vs200', t:'vs 200DMA%', tech:'vs200', sign:1, pctv:1},
    {k:'t_1y', t:'1y ret', tech:'ret_1y', sign:1, pctv:1},
    {k:'t_med', t:'Past 12m med', tech:'analog12', sign:1, pctv:1},
    {k:'t_hit', t:'Analog hit%', tech:'analog_hit', pctv:1, x100:1},
    {k:'promoter_holding', t:'Promoter%'}, {k:'retained_return', t:'₹ retained%'}
  ];
  let sortKey = 'composite', sortDir = -1;
  const thead = document.getElementById('thead');
  const tbody = document.getElementById('tbody');
  const GEM_MKEY = new Set(['symbol','name','composite','label']);
  function drawHead(){
    thead.innerHTML = COLS.map(c => '<th data-k="' + c.k + '" class="' + (GEM_MKEY.has(c.k) ? 'm-key' : '') + '"' +
      (c.rc ? ' title="' + esc(refTitle(c.rc)) + '"' : '') +
      ' tabindex="0" role="button" aria-sort="' + (sortKey===c.k ? (sortDir<0?'descending':'ascending') : 'none') + '"' +
      ' style="text-align:' + (c.s?'left':'right') + '">' +
      c.t + (sortKey===c.k ? (sortDir<0?' ▾':' ▴') : '') + '</th>').join('');
    thead.querySelectorAll('th').forEach(th => {
      const act = () => {
        const k = th.dataset.k;
        if (k === sortKey) sortDir = -sortDir; else { sortKey = k; sortDir = (k==='symbol'||k==='name') ? 1 : -1; }
        drawHead(); drawBody();
        const nh = thead.querySelector('th[data-k="' + k + '"]'); if (nh) nh.focus();
      };
      th.onclick = act;
      th.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(); } };
    });
  }
  let bucket = 'gems';
  const TABDEF = [['gems','All gems'],['small','Smallcap 250'],['micro','Microcap 250']];
  function drawTabs(){
    const el = document.getElementById('gemTabs');
    el.innerHTML = TABDEF.map(function(t){
      const n = t[0] === 'gems' ? GEMS.length : GEMS.filter(r => capOf(r.symbol) === t[0]).length;
      return '<button class="tab' + (bucket === t[0] ? ' on' : '') + '" data-bucket="' + t[0] + '">' +
        t[1] + '<b>' + n + '</b></button>';
    }).join('');
    el.querySelectorAll('[data-bucket]').forEach(function(b){
      b.onclick = function(){ bucket = b.dataset.bucket; drawTabs(); drawBody(); };
    });
  }
  function filtered(){
    const q = document.getElementById('search').value.trim().toLowerCase();
    const onlyA = document.getElementById('onlyAlerts').checked;
    const onlyD = document.getElementById('onlyDeep').checked;
    const fSector = (document.getElementById('fltSector') || {}).value || '';
    const fView = (document.getElementById('fltView') || {}).value || '';
    const fQ = Number((document.getElementById('fltQuality') || {}).value || 0);
    const fV = Number((document.getElementById('fltVal') || {}).value || 0);
    return GEMS.filter(r => {
      if (bucket !== 'gems' && capOf(r.symbol) !== bucket) return false;
      if (onlyA && !ALERT.has(r.symbol)) return false;
      if (onlyD && r.roce_avg == null) return false;
      if (fSector && (r.industry || '') !== fSector) return false;
      if (fView && ((rsOf(r.symbol).label || {}).k || '') !== fView) return false;
      if (fQ && (r.quality == null || r.quality < fQ)) return false;
      if (fV && (r.valuation == null || r.valuation < fV)) return false;
      if (!q) return true;
      return (r.symbol||'').toLowerCase().includes(q) || (r.name||'').toLowerCase().includes(q)
        || (r.industry||'').toLowerCase().includes(q);
    }).sort((a,b) => {
      const col = COLS.find(c => c.k === sortKey) || {};
      const pick = r => col.rc ? (function(){ const d = rankDelta(r.symbol, col.rc); return d == null ? null : d; })()
        : col.k === 'star' ? (isStar(r.symbol) ? 1 : 0)
        : col.k === 'label' ? ((rsOf(r.symbol).label || {}).t || null)
        : col.k === 'reliability' ? ((rsOf(r.symbol).reliability || {}).score)
        : (col.tech ? (T[r.symbol] || {})[col.tech] : r[sortKey]);
      let x = pick(a), y = pick(b);
      if (sortKey === 'tier') { x = tierOf(a.composite); y = tierOf(b.composite); }
      if (x == null && y == null) return 0;
      if (x == null) return 1;
      if (y == null) return -1;
      if (typeof x === 'string' || typeof y === 'string') return String(x).localeCompare(String(y)) * sortDir;
      return (x - y) * sortDir;
    });
  }
  function cell(r, c){
    if (c.k === 'star') return starCell(r.symbol);
    if (c.k === 'label') return labelPill(r.symbol);
    if (c.k === 'reliability') return relBadge(r.symbol);
    if (c.rc) return chgCell(r.symbol, c.rc);
    if (c.tech) {
      const v = (T[r.symbol] || {})[c.tech];
      if (v == null) return '<span class="muted">—</span>';
      const val = c.x100 ? Math.round(v*100) : v;
      const shown = c.sign ? signed(val) : f1(val);
      return shown + (c.pctv ? '%' : '');
    }
    if (c.k === 'rank') return '<span class="muted">' + (RANK[r.symbol] || '—') + '</span>';
    if (c.k === 'cap') return '<span class="muted">' + (CAPSHORT[capOf(r.symbol)] || '—') + '</span>';
    if (c.k === 'symbol') return esc(r.symbol);
    if (c.k === 'name') return esc(r.name || '');
    if (c.k === 'industry') return esc(r.industry || '');
    if (c.k === 'tier') { const t = tierOf(r.composite); return '<span class="pill t'+t+'">'+t+'</span>'; }
    if (c.k === 'composite') return '<span class="score '+tone(r.composite)+'">' + f1(r.composite) + '</span>' + miniTrend(r.symbol);
    if (['quality','valuation','growth','durability','owner','credibility','governance'].includes(c.k))
      return '<span class="' + tone(r[c.k]) + '">' + f1(r[c.k]) + '</span>';
    if (c.k === 'mcap_cr') return money(r.mcap_cr);
    if (c.k === 'de') return f2(r.de);
    if (c.k === 'retained_return') return (r.retained_return != null && Math.abs(r.retained_return) > 100) ? '100%+' : f1(r.retained_return);
    if (c.k === 'div_yield') return r.div_yield==null ? '<span class="muted">—</span>' : f1(r.div_yield) + '%';
    return f1(r[c.k]);
  }
  function drawBody(){
    const rows = filtered();
    document.getElementById('gemRowCount').textContent = rows.length + ' of ' + GEMS.length;
    document.getElementById('sortLabel').textContent = (COLS.find(c=>c.k===sortKey)||{t:sortKey}).t;
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="' + COLS.length + '" style="text-align:left;white-space:normal">' +
        'No small or micro cap name matches these filters. <button type="button" class="clrbtn" data-clear="gems">Clear filters</button></td></tr>';
      return;
    }
    tbody.innerHTML = rows.map(r => '<tr data-sym="' + esc(r.symbol) + '" tabindex="0"' +
      ' class="' + (ALERT.has(r.symbol) ? 'alertrow' : '') + (risks(r.symbol).length ? ' flagged' : '') + '">' +
      COLS.map(c => '<td data-k="' + c.k + '" class="' + (GEM_MKEY.has(c.k) ? 'm-key' : '') + '">' + cell(r, c) + '</td>').join('') + '</tr>').join('');
  }
  function clearGemFilters(){
    document.getElementById('search').value = '';
    document.getElementById('onlyAlerts').checked = false;
    document.getElementById('onlyDeep').checked = false;
    ['fltSector', 'fltView', 'fltQuality', 'fltVal'].forEach(function(id){ var el = document.getElementById(id); if (el) el.value = ''; });
    bucket = 'gems'; drawTabs(); drawBody();
  }
  (function(){
    const sel = document.getElementById('fltSector');
    if (!sel) return;
    const inds = Array.from(new Set(GEMS.map(r => (r.industry || '').trim()).filter(Boolean))).sort();
    sel.innerHTML += inds.map(x => '<option value="' + esc(x) + '">' + esc(x) + '</option>').join('');
    ['fltSector', 'fltView', 'fltQuality', 'fltVal'].forEach(function(id){
      const el = document.getElementById(id);
      if (el) el.onchange = drawBody;
    });
  })();
  drawHead(); drawTabs(); drawBody();
  document.getElementById('search').oninput = drawBody;
  document.getElementById('onlyAlerts').onchange = drawBody;
  document.getElementById('onlyDeep').onchange = drawBody;
  document.getElementById('gemClear').onclick = clearGemFilters;
  document.addEventListener('click', function(e){
    const b = e.target.closest && e.target.closest('[data-clear="gems"]');
    if (b) clearGemFilters();
  });
  const allColsBox = document.getElementById('allCols');
  if (allColsBox) allColsBox.onchange = function(){
    const gw = document.getElementById('gemTableWrap');
    const bw = document.getElementById('bigTableWrap');
    if (gw) gw.classList.toggle('showall', allColsBox.checked);
    if (bw) bw.classList.toggle('showall', allColsBox.checked);
  };

  // sector scorecard (industry medians from the same run)
  (function(){
    const body = document.getElementById('sectorBody');
    const cnt = document.getElementById('sectorCount');
    if (!body) return;
    if (!SECT.length) {
      body.innerHTML = '<tr><td colspan="7" style="text-align:left" class="muted">No industry has three or more scored names in this run.</td></tr>';
      return;
    }
    if (cnt) cnt.textContent = SECT.length + ' sectors';
    body.innerHTML = SECT.map(function(c){
      return '<tr><td style="text-align:left"><b>' + esc(c.industry) + '</b></td><td>' + c.n + '</td>' +
        '<td><span class="score ' + tone(c.score) + '">' + f1(c.score) + '</span></td>' +
        '<td class="' + tone(c.quality) + '">' + f1(c.quality) + '</td>' +
        '<td class="' + tone(c.valuation) + '">' + f1(c.valuation) + '</td>' +
        '<td>' + c.cheap_share + '%</td>' +
        '<td style="text-align:left">' + esc(c.best[0]) + ' <span class="muted">' + f1(c.best[1]) + '</span></td></tr>';
    }).join('');
  })();

  // upcoming company events (next 90 days) from state/events.json
  (function(){
    const sec = document.getElementById('eventsSec'), body = document.getElementById('eventsBody'), cnt = document.getElementById('eventsCount');
    if (!sec || !body) return;
    const iso = d => d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
    const now = new Date(), t0 = iso(now), t1 = iso(new Date(now.getTime() + 90 * 86400000));
    const list = [];
    Object.keys(EVBY).forEach(function(sym){
      const e = EVBY[sym] || {};
      (e.earnings || []).forEach(d => { if (d >= t0 && d <= t1) list.push([d, sym, 'Results (estimated date)']); });
      if (e.ex_div && e.ex_div >= t0 && e.ex_div <= t1) list.push([e.ex_div, sym, 'Ex-dividend date']);
      if (e.div_date && e.div_date >= t0 && e.div_date <= t1) list.push([e.div_date, sym, 'Dividend pay date']);
    });
    list.sort((a,b) => a[0].localeCompare(b[0]));
    if (!list.length) { sec.hidden = true; return; }
    sec.hidden = false;
    if (cnt) cnt.textContent = list.length + ' events';
    body.innerHTML = list.slice(0, 40).map(function(x){
      const r = bySym.get(x[1]);
      const days = Math.round((new Date(x[0] + 'T00:00:00') - new Date(t0 + 'T00:00:00')) / 86400000);
      return '<tr><td style="text-align:left"><b>' + fmtDay(x[0]) + '</b> <span class="muted">' +
        (days === 0 ? 'today' : days === 1 ? 'tomorrow' : 'in ' + days + ' days') + '</span></td>' +
        '<td style="text-align:left"><b>' + esc(x[1]) + '</b>' + (r && r.name ? ' <span class="muted">' + esc(r.name) + '</span>' : '') + '</td>' +
        '<td style="text-align:left">' + esc(x[2]) + '</td></tr>';
    }).join('');
  })();

  // ============================================================
  // TAB 2: LARGE & MID CAPS
  // ============================================================
  (function(){
    const WATCH = (N50D.watchlist || []).slice(0, 5);
    const midTop = MIDS.slice().sort(function(a,b){
      const aa = ALERT.has(a.symbol) ? 1 : 0, bb = ALERT.has(b.symbol) ? 1 : 0;
      if (aa !== bb) return bb - aa;
      return (b.composite||0) - (a.composite||0);
    }).slice(0, 5);
    const cards = [];
    WATCH.forEach(r => cards.push(stockCard(r, {market:'Nifty 50', why:r.why || quickWhy(r), watch:r.watch || []})));
    midTop.forEach(r => cards.push(stockCard(r, {market:'Midcap 150'})));
    const host = document.getElementById('largeCards');
    host.innerHTML = cards.length ? cards.join('')
      : '<div class="emptybox">Large and mid cap data is not built yet. Run <code>python -m src.nifty50</code>.</div>';
    document.getElementById('largeCount').textContent = WATCH.length + ' large + ' + midTop.length + ' mid cap spotlights';
    const midAlerts = MIDS.filter(r => ALERT.has(r.symbol));
    const n50Top = N50.slice().sort((a,b) => (b.composite||0) - (a.composite||0))[0];
    const midTop1 = MIDS.slice().sort((a,b) => (b.composite||0) - (a.composite||0))[0];
    document.getElementById('largeHeroStats').innerHTML =
      '<div class="hstat"><b>' + N50.length + '</b>Nifty 50 companies scored</div>' +
      '<div class="hstat"><b>' + MIDS.length + '</b>Midcap 150 companies scored</div>' +
      (n50Top ? '<div class="hstat"><b>' + esc(n50Top.symbol) + ' · ' + f1(n50Top.composite) + '</b>top Nifty 50 score</div>' : '') +
      (midTop1 ? '<div class="hstat"><b>' + esc(midTop1.symbol) + ' · ' + f1(midTop1.composite) + '</b>top Midcap 150 score</div>' : '') +
      '<div class="hstat"><b>' + midAlerts.length + '</b>Midcap 150 research alerts this week</div>';
    document.getElementById('largePick').innerHTML = heroPickHTML(n50Top, {label:'Top Nifty 50 name', cls:'large'});

    const BIGCOLS = [
      {k:'rank', t:'#', s:1},
      {k:'symbol', t:'Symbol', s:1},
      {k:'name', t:'Company', s:1},
      {k:'industry', t:'Sector', s:1},
      {k:'composite', t:'Score', s:1},
      {k:'tier', t:'Tier'},
      {k:'label', t:'View', s:1},
      {k:'reliability', t:'Data'},
      {k:'quality', t:'Q'}, {k:'valuation', t:'V'}, {k:'growth', t:'G'},
      {k:'durability', t:'D'}, {k:'owner', t:'Owner'},
      {k:'credibility', t:'Cred'},
      {k:'pe', t:'PE'}, {k:'pb', t:'P/B'},
      {k:'roe', t:'ROE%'}, {k:'roce_avg', t:'ROCE%'}, {k:'de', t:'D/E'},
      {k:'mcap_cr', t:'Mcap Cr'}, {k:'div_yield', t:'Div%'}, {k:'drawdown', t:'From 52wH%'}
    ];
    let bigGroup = 'nifty', bigSort = 'composite', bigDir = -1;
    const bigHead = document.getElementById('bigHead');
    const bigBody = document.getElementById('bigBody');
    const bigSearch = document.getElementById('bigSearch');
    const bigTabs = document.getElementById('bigTabs');
    function bigRows(){
      return bigGroup === 'nifty' ? N50 : MIDS;
    }
    function drawBigTabs(){
      bigTabs.innerHTML =
        '<button class="tab' + (bigGroup === 'nifty' ? ' on' : '') + '" data-bg="nifty">Nifty 50 <b>' + N50.length + '</b></button>' +
        '<button class="tab' + (bigGroup === 'mid' ? ' on' : '') + '" data-bg="mid">Midcap 150 <b>' + MIDS.length + '</b></button>';
      bigTabs.querySelectorAll('[data-bg]').forEach(b => b.onclick = () => {
        bigGroup = b.dataset.bg; drawBigTabs(); drawBigHead(); drawBigBody();
      });
    }
    const BIG_MKEY = new Set(['symbol','name','composite','tier']);
    function drawBigHead(){
      bigHead.innerHTML = BIGCOLS.map(c => '<th data-k="' + c.k + '" class="' + (BIG_MKEY.has(c.k) ? 'm-key' : '') + '" tabindex="0" role="button" aria-sort="' +
        (bigSort===c.k ? (bigDir<0?'descending':'ascending') : 'none') + '" style="text-align:' + (c.s?'left':'right') + '">' + c.t +
        (bigSort===c.k ? (bigDir<0?' ▾':' ▴') : '') + '</th>').join('');
      bigHead.querySelectorAll('th').forEach((th,i) => {
        const act = () => {
          const k = BIGCOLS[i].k;
          if (k === bigSort) bigDir = -bigDir;
          else { bigSort = k; bigDir = (k==='symbol'||k==='name'||k==='industry') ? 1 : -1; }
          drawBigHead(); drawBigBody();
          const nh = bigHead.querySelector('th[data-k="' + k + '"]'); if (nh) nh.focus();
        };
        th.onclick = act;
        th.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(); } };
      });
    }
    function drawBigBody(){
      const q = (bigSearch.value || '').trim().toLowerCase();
      const rows = bigRows().filter(r => !q ||
        (r.symbol||'').toLowerCase().includes(q) || (r.name||'').toLowerCase().includes(q) ||
        (r.industry||'').toLowerCase().includes(q)).slice().sort((a,b) => {
        const pick = r => bigSort==='rank' ? RANK[r.symbol]
          : bigSort==='tier' ? tierOf(r.composite)
          : bigSort==='label' ? ((rsOf(r.symbol).label || {}).t || null)
          : bigSort==='reliability' ? ((rsOf(r.symbol).reliability || {}).score)
          : r[bigSort];
        let x = pick(a), y = pick(b);
        if (x == null && y == null) return 0;
        if (x == null) return 1;
        if (y == null) return -1;
        if (typeof x === 'string' || typeof y === 'string') return String(x).localeCompare(String(y)) * bigDir;
        return (x - y) * bigDir;
      });
      document.getElementById('bigCount').textContent = rows.length + ' of ' + bigRows().length;
      document.getElementById('bigSortLabel').textContent = (BIGCOLS.find(c => c.k === bigSort) || {t:bigSort}).t;
      if (!rows.length) {
        bigBody.innerHTML = '<tr><td colspan="' + BIGCOLS.length + '" style="text-align:left;white-space:normal">' +
          'No large or mid cap name matches "' + esc(bigSearch.value || '') + '". ' +
          '<button type="button" class="clrbtn" data-clear-big="1">Clear search</button></td></tr>';
        return;
      }
      bigBody.innerHTML = rows.map(r => '<tr data-sym="' + esc(r.symbol) + '" tabindex="0"' +
        ' class="' + (ALERT.has(r.symbol) ? 'alertrow' : '') + '">' +
        BIGCOLS.map(c => '<td data-k="' + c.k + '" class="' + (BIG_MKEY.has(c.k) ? 'm-key' : '') + '">' + cell(r, c) + '</td>').join('') + '</tr>').join('');
    }
    drawBigTabs(); drawBigHead(); drawBigBody();
    bigSearch.oninput = drawBigBody;
    document.getElementById('bigClear').onclick = function(){ bigSearch.value = ''; drawBigBody(); };
    document.addEventListener('click', function(e){
      const b = e.target.closest && e.target.closest('[data-clear-big]');
      if (b) { bigSearch.value = ''; drawBigBody(); }
    });
  })();

  // ============================================================
  // CHARTS + BACKTEST TRACK RECORDS
  // ============================================================
  function lineChart(series, opts){
    opts = opts || {};
    const pts = [];
    series.forEach(s => (s.points || []).forEach(p => { if (p && p[1] != null) pts.push(p); }));
    if (pts.length < 2) return '';
    let t0 = Infinity, t1 = -Infinity, lo = Infinity, hi = -Infinity;
    series.forEach(s => (s.points || []).forEach(p => {
      if (!p || p[1] == null) return;
      const t = new Date(p[0]).getTime();
      if (t < t0) t0 = t; if (t > t1) t1 = t;
      if (p[1] < lo) lo = p[1]; if (p[1] > hi) hi = p[1];
    }));
    if (!isFinite(lo)) return '';
    const pad = Math.max(1, (hi - lo) * 0.07);
    lo = Math.max(0, lo - pad); hi = hi + pad;
    const Wd = 760, Ht = opts.height || 250, paL = 66, paR = 14, paT = 14, paB = 26;
    const xAt = d => paL + (Wd - paL - paR) * ((new Date(d).getTime() - t0) / Math.max(1, t1 - t0));
    const yAt = v => paT + (Ht - paT - paB) * (1 - (v - lo) / Math.max(1, hi - lo));
    let grid = '';
    [0, 0.25, 0.5, 0.75, 1].forEach(function(t){
      const v = lo + (hi - lo) * t, y = yAt(v);
      grid += '<line x1="' + paL + '" y1="' + y.toFixed(1) + '" x2="' + (Wd - paR) + '" y2="' + y.toFixed(1) + '" stroke="#e6eae6" stroke-width="1"/>' +
        '<text x="' + (paL - 8) + '" y="' + (y + 3.5).toFixed(1) + '" text-anchor="end" font-size="10" fill="#66716c">' + esc(shortINR(v)) + '</text>';
    });
    let lines = '', legend = '';
    series.forEach(function(s){
      const sp = (s.points || []).filter(p => p && p[1] != null);
      if (sp.length < 2) return;
      lines += '<polyline fill="none" stroke="' + s.colour + '" stroke-width="' + (s.dash ? 1.6 : 2.4) + '"' +
        (s.dash ? ' stroke-dasharray="5 4"' : '') + ' stroke-linejoin="round" points="' +
        sp.map(p => xAt(p[0]).toFixed(1) + ',' + yAt(p[1]).toFixed(1)).join(' ') + '"/>';
      const last = sp[sp.length - 1][1];
      legend += '<span><i' + (s.dash ? ' class="dash"' : ' style="background:' + s.colour + '"') + '></i>' + esc(s.name) +
        (s.showLast === false ? '' : ' <b>₹' + money(Math.round(last)) + '</b>') + '</span>';
    });
    const xlab = '<text x="' + paL + '" y="' + (Ht - 8) + '" font-size="10" fill="#66716c">' + esc(pts[0][0]) + '</text>' +
      '<text x="' + (Wd - paR) + '" y="' + (Ht - 8) + '" text-anchor="end" font-size="10" fill="#66716c">' + esc(pts[pts.length - 1][0]) + '</text>';
    return '<div class="chartwrap"><svg class="pfsvg" viewBox="0 0 ' + Wd + ' ' + Ht + '" width="100%" role="img" aria-label="Account value over time">' +
      grid + xlab + lines + '</svg><div class="pflegend">' + legend + '</div></div>';
  }
  function statBox(label, value, note, tone){
    return '<div class="pfstat"><span>' + label + '</span><b' + (tone ? ' class="' + tone + '"' : '') +
      '>' + value + '</b>' + (note ? '<small>' + note + '</small>' : '') + '</div>';
  }
  const WIN_LABEL = {'1y':'Last 1 year', '2y':'Last 2 years', 'full':'Full replay'};

  function renderBT(hostId, bt, countId){
    const host = document.getElementById(hostId);
    if (!host) return;
    if (!bt || !bt.windows || !(bt.curve || []).length) {
      host.innerHTML = '<div class="emptybox">This track record is not built yet. Run <code>python -m src.portfolio --tabs</code>.</div>';
      return;
    }
    const B = bt, base = (B.rules && B.rules.weekly) || 10000;
    let win = B.windows['2y'] ? '2y' : (B.windows.full ? 'full' : '1y');
    let amt = base;
    function slice(key, x){
      const curve = B.curve || [], bench = B.benchmark_curve || [];
      const s = curve.filter(p => p && p.value != null && p.date >= x.start);
      if (!s.length) return {curve:[], bench:[]};
      const baseV = key === 'full' ? 0 : Math.max(0, s[0].value - base);
      const baseI = key === 'full' ? 0 : s[0].invested - base;
      const out = s.map(p => ({date:p.date, invested:p.invested - baseI, value:Math.max(0, p.value - baseV)}));
      const bs = bench.filter(p => p && p.value != null && p.date >= x.start);
      const bb = bs.length ? Math.max(0, bs[0].value - base) : 0;
      return {curve: out, bench: bs.map(p => ({date:p.date, value:Math.max(0, p.value - bb), invested:p.invested}))};
    }
    function draw(){
      const f = amt / base;
      const x = B.windows[win] || B.windows.full || B.windows['2y'] || {};
      const wc = slice(win, x);
      const MM0 = (B.key === 'large' ? RBT_L : RBT) || {};
      const MW0 = (MM0.windows || {})[win] || {};
      const m = v => '₹' + money(Math.round(v * f));
      const diff = (x.value || 0) - (x.bench_value || 0);
      const wl = win === 'full' ? 'The full ' + f1(x.years) + '-year replay' : WIN_LABEL[win];
      const wins = ['1y','2y','full'].filter(k => (B.windows || {})[k]);
      let html = '<div class="pfbar"><div class="tabs">' +
        wins.map(k => '<button class="tab' + (k === win ? ' on' : '') + '" data-btw="' + k + '">' +
          esc(WIN_LABEL[k]) + (k === 'full' && B.windows.full && B.windows.full.years ? ' <b>' + f1(B.windows.full.years) + ' yr</b>' : '') + '</button>').join('') +
        '</div><label class="pfamt">Weekly amount in the replay ₹<input data-btamt type="number" min="500" max="1000000" step="500" value="' + amt + '" inputmode="numeric"></label></div>';
      if (x.value == null) {
        html += '<div class="emptybox">No data for this window yet.</div>';
        host.innerHTML = html; wire(); return;
      }
      html += '<p class="pfnote" style="margin:8px 0"><b>This is not the live alert rule.</b> The replay buys on the looser swept rule ' +
        '(quality ≥ ' + f1((B.rules||{}).min_quality) + ', valuation ≥ ' + f1((B.rules||{}).min_valuation) + ', score ≥ ' + f1((B.rules||{}).min_composite) +
        ', price above its 13-week-ago price, ' + ((B.rules||{}).stop_pct || 10) + '% stop). ' +
        'Live weekly alerts need quality ≥ ' + f1(D.min_quality) + ', valuation ≥ ' + f1(D.min_valuation) + ', score ≥ ' + f1(D.min_composite) +
        ', credibility ≥ ' + f1(D.min_credibility) + ' and owner ≥ ' + f1(D.min_owner) + '. Historical credibility, owner and governance scores cannot be rebuilt, so this replay does not test the live alert list.</p>';
      html += '<div class="pfhero"><p>' + esc(wl) + ' at <b>₹' + money(amt) + ' a week</b>: you put in <b>' + m(x.invested) +
        '</b> and at the end it is worth <b class="' + (x.gain >= 0 ? 'pos' : 'neg') + '">' + m(x.value) + '</b> on ' + esc(x.end) + '. ' +
        'That is ' + (x.gain >= 0 ? 'a gain of ' : 'a loss of ') + '<b class="' + (x.gain >= 0 ? 'pos' : 'neg') + '">₹' +
        money(Math.abs(Math.round(x.gain * f))) + ' (' + signed(x.return_pct) + '%)</b>' +
        (x.xirr != null ? ', or <b>' + signed(x.xirr) + '% a year</b> after counting when each payment went in' : '') + '.</p>' +
        '<p class="pfhero-sub">The Nifty 500 with the same money over the same time would be <b>' + m(x.bench_value) + '</b> (' +
        signed(x.bench_return) + '%' + (x.bench_xirr != null ? ', ' + signed(x.bench_xirr) + '% a year' : '') + '). ' +
        'The rule ' + (diff >= 0 ? 'beat the index by ' : 'trailed the index by ') + '<b>₹' + money(Math.abs(Math.round(diff * f))) + '</b> over this window.</p></div>';
      html += '<div class="pfstats">' +
        statBox('You put in', m(x.invested), x.weeks + ' weekly payments of ₹' + money(amt)) +
        statBox('Worth at the end', m(x.value), 'on ' + esc(x.end), x.gain >= 0 ? 'pos' : 'neg') +
        statBox('Gain', (x.gain >= 0 ? '+' : '−') + '₹' + money(Math.abs(Math.round(x.gain * f))) + ' · ' + signed(x.return_pct) + '%', 'on the money you put in', x.gain >= 0 ? 'pos' : 'neg') +
        statBox('Per year', x.xirr == null ? '—' : signed(x.xirr) + '%', 'after counting when you paid', (x.xirr || 0) >= 0 ? 'pos' : 'neg') +
        statBox('Same in the index', m(x.bench_value), signed(x.bench_return) + '%' + (x.bench_xirr != null ? ' · ' + signed(x.bench_xirr) + '% a year' : '')) +
        statBox('Worst fall', f1(MW0.max_dd != null ? MW0.max_dd : x.max_dd) + '%', 'biggest fall in the strategy\'s own value from a peak') +
        '</div>';
      const rulePts = wc.curve.map(p => [p.date, p.value * f]);
      const invPts = wc.curve.map(p => [p.date, p.invested * f]);
      const benPts = wc.bench.map(p => [p.date, p.value * f]);
      html += lineChart([
        {name:'The rule', colour:'#0a3a2b', points:rulePts},
        {name:'Nifty 500, same money', colour:'#2f5f9e', points:benPts},
        {name:'Money you put in', colour:'#9aa8a2', dash:true, points:invPts}
      ], {height:250});
      function ddSeries(pts){
        const out = []; let unit = 1, top = 1;
        for (let i = 1; i < pts.length; i++) {
          const prev = pts[i-1], cur = pts[i];
          const contrib = (cur.invested || 0) - (prev.invested || 0);
          const pv = prev.value || 0;
          if (!pv) continue;
          const r = ((cur.value || 0) - contrib) / pv - 1;
          unit *= (1 + r); top = Math.max(top, unit);
          out.push([cur.date, 100 * (unit / top - 1)]);
        }
        return out;
      }
      function ddChart(ruleDd, benDd){
        if (ruleDd.length < 2) return '';
        const W = 760, H = 120, paL = 56, paR = 14, paT = 12, paB = 22;
        let mn = 0;
        const t0 = new Date(ruleDd[0][0]).getTime();
        const t1 = new Date(ruleDd[ruleDd.length-1][0]).getTime();
        ruleDd.concat(benDd).forEach(function(p){ if (p[1] < mn) mn = p[1]; });
        if (mn === 0) return '';
        const xAt = d => paL + (W - paL - paR) * ((new Date(d).getTime() - t0) / Math.max(1, t1 - t0));
        const yAt = v => paT + (H - paT - paB) * (v / mn);
        const path = pts => pts.map((p,i) => (i ? 'L' : 'M') + xAt(p[0]).toFixed(1) + ',' + yAt(p[1]).toFixed(1)).join(' ');
        let grid = '';
        [0, 0.5, 1].forEach(function(t){
          const v = mn * t, y = yAt(v);
          grid += '<line x1="' + paL + '" y1="' + y.toFixed(1) + '" x2="' + (W - paR) + '" y2="' + y.toFixed(1) + '" stroke="#e6eae6"/>' +
            '<text x="' + (paL - 8) + '" y="' + (y + 3.5).toFixed(1) + '" text-anchor="end" font-size="10" fill="#66716c">' + f1(v) + '%</text>';
        });
        const zeroY = yAt(0);
        const area = path(ruleDd) + ' L' + xAt(ruleDd[ruleDd.length-1][0]).toFixed(1) + ',' + zeroY.toFixed(1) +
          ' L' + xAt(ruleDd[0][0]).toFixed(1) + ',' + zeroY.toFixed(1) + ' Z';
        return '<div class="chartwrap"><svg class="pfsvg" viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="Drawdown from peak">' +
          grid + '<path d="' + area + '" fill="rgba(165,51,42,.14)"/>' +
          (benDd.length > 1 ? '<path d="' + path(benDd) + '" fill="none" stroke="#2f5f9e" stroke-width="1.6" stroke-dasharray="5 4"/>' : '') +
          '<path d="' + path(ruleDd) + '" fill="none" stroke="#a5332a" stroke-width="2"/>' +
          '<text x="' + paL + '" y="' + (H - 6) + '" font-size="10" fill="#66716c">' + esc(ruleDd[0][0]) + '</text>' +
          '<text x="' + (W - paR) + '" y="' + (H - 6) + '" text-anchor="end" font-size="10" fill="#66716c">' + esc(ruleDd[ruleDd.length-1][0]) + '</text>' +
          '</svg><div class="pflegend"><span><i style="background:#a5332a"></i>Drawdown — the rule</span>' +
          '<span><i class="dash"></i>Drawdown — Nifty 500</span></div></div>';
      }
      const ruleDd = ddSeries((B.curve || []).filter(p => p && p.value != null && p.date >= x.start));
      const benDd = ddSeries((B.benchmark_curve || []).filter(p => p && p.value != null && p.date >= x.start));
      if (ruleDd.length > 1) {
        html += '<h4 style="margin:18px 0 4px;font-size:14px">Drawdown — how far below its peak the account fell</h4>' +
          '<p class="muted" style="font-size:12px;margin:0 0 4px">New money paid in is removed from each week\'s move, so the line shows the strategy\'s own losses, not the effect of a growing account.</p>' +
          ddChart(ruleDd, benDd);
      }
      const MM = (B.key === 'large' ? RBT_L : RBT) || {};
      const MW = (MM.windows || {})[win] || {};
      if (MW.xirr != null) {
        const pc = v => (v == null || isNaN(v)) ? '—' : signed(v) + '%';
        const numf = (v, d) => (v == null || isNaN(v)) ? '—' : Number(v).toFixed(d == null ? 2 : d);
        html += '<h4 style="margin:18px 0 4px;font-size:14px">Risk, cost and consistency check — ' + esc(wl) + '</h4>' +
          '<table class="runs"><tr><th>Metric</th><th>The rule</th><th>Nifty 500, same money</th></tr>' +
          '<tr><td>Return a year (XIRR)</td><td><b>' + pc(MW.xirr) + '</b></td><td>' + pc(MW.bench_xirr) + '</td></tr>' +
          '<tr><td>Worst fall (max drawdown)</td><td><b>' + f1(MW.max_dd) + '%</b></td><td>' + (MW.bench_max_dd == null ? '—' : f1(MW.bench_max_dd) + '%') + '</td></tr>' +
          '<tr><td>Sharpe ratio (return per unit of weekly swing, over the ' + D.risk_free + '% bond)</td><td><b>' + numf(MW.sharpe) + '</b></td><td>' + numf(MW.bench_sharpe) + '</td></tr>' +
          '<tr><td>Weekly swing a year (volatility)</td><td>' + (MW.vol == null ? '—' : f1(MW.vol) + '%') + '</td><td>—</td></tr>' +
          '<tr><td>Weeks that ended higher</td><td>' + (MW.up_weeks == null ? '—' : MW.up_weeks + '%') + '</td><td>—</td></tr>' +
          '</table>' +
          '<div class="kv" style="margin-top:10px">' +
          '<div><span>Buys / stop-outs in this window</span>' + (MW.buys || 0) + ' / ' + (MW.sells || 0) + '</div>' +
          '<div><span>Stop-outs a week</span>' + numf(MW.stops_a_week) + '</div>' +
          '<div><span>Cost check at ' + MM.cost_side + '% a side</span>about ' + f2(MW.cost_drag) + '% of the average account over the window</div>' +
          '<div><span>XIRR after that cost</span>' + (MW.net_xirr == null ? '—' : signed(MW.net_xirr) + '% a year') + '</div>' +
          (MM.open_in_profit != null ? '<div><span>Open holdings in profit now</span>' + MM.open_in_profit + '% of ' + MM.open_n + '</div>' : '') +
          '</div>';
        if ((MM.split || []).length) {
          html += '<table class="runs" style="margin-top:10px"><tr><th>Split-half check</th><th>Period</th><th>The rule</th><th>Nifty 500</th></tr>' +
            MM.split.map(s => '<tr><td>' + esc(s.name) + '</td><td class="muted">' + esc(s.span) + '</td><td><b class="' +
              (s.rule >= 0 ? 'pos' : 'neg') + '">' + signed(s.rule) + '%</b></td><td>' + signed(s.bench) + '%</td></tr>').join('') + '</table>';
        }
        html += '<p class="pfnote">Cost check: ' + MM.cost_side + '% on each buy and each sell (delivery STT, brokerage, GST, stamp duty and slippage), spread over the average account value. ' +
          'No dividends. The rule was chosen by testing many rules on this same window, so none of these numbers is out-of-sample. ' +
          'The split halves test consistency, not proof. Per-trade win rate and profit factor need a trade log the replay does not keep.</p>';
      }
      if (WF && WF.chosen && B.key !== 'large') {
        const c = WF.chosen, sh = WF.shipped || {}, b = WF.bench_test || {};
        const ruleTxt = p => 'quality ≥ ' + p.min_quality + ', valuation ≥ ' + p.min_valuation + ', score ≥ ' + p.min_composite +
          (p.min_growth ? ', growth ≥ ' + p.min_growth : '') + (p.ma_w ? ', ' + p.ma_w + '-week average entry' : '') +
          (p.mom_w ? ', ' + p.mom_w + '-week momentum' : '') + (p.stop ? ', ' + Math.round(p.stop * 100) + '% stop' : ', no stop') +
          ', ' + p.slots + ' names a week' + (p.regime_w ? ', index filter' : '');
        html += '<h4 style="margin:18px 0 4px;font-size:14px">Walk-forward check — rule chosen on older weeks, judged on newer weeks</h4>' +
          '<p class="muted" style="font-size:12px;margin:0 0 6px">' + WF.tried + ' rules were tested on the train weeks only (' +
          esc(WF.train.start) + ' to ' + esc(WF.train.end) + '). The best one was then run on the test weeks (' +
          esc(WF.test.start) + ' to ' + esc(WF.test.end) + '), which it had not seen while being chosen.</p>' +
          '<table class="runs"><tr><th>Rule</th><th>Train weeks</th><th>Test weeks</th><th>Test XIRR</th></tr>' +
          '<tr><td><b>Chosen on train weeks:</b> ' + esc(ruleTxt(c)) + '</td><td>' + signed(c.train_ret) + '%</td><td><b>' +
          signed(c.test_ret) + '%</b></td><td>' + signed(c.test_xirr) + '% a year</td></tr>' +
          (sh.test_ret != null ? '<tr><td><b>The shipped rule:</b> ' + esc(ruleTxt(WF.shipped_params || {})) +
            '</td><td>—</td><td><b>' + signed(sh.test_ret) + '%</b></td><td>' + signed(sh.test_xirr) + '% a year</td></tr>' : '') +
          (b.return_pct != null ? '<tr><td>Nifty 500, same money</td><td>—</td><td>' + signed(b.return_pct) +
            '%</td><td>' + signed(b.xirr) + '% a year</td></tr>' : '') + '</table>' +
          '<p class="pfnote">' + esc(WF.note || '') + ' One split only.</p>';
      }
      // by year
      if (wc.curve.length > 1) {
        const byYear = {};
        wc.curve.forEach(p => { byYear[p.date.slice(0,4)] = p; });
        const rows = Object.keys(byYear).sort().map(function(y){
          const p = byYear[y], inv = p.invested * f, val = p.value * f, gain = val - inv;
          return '<tr><td>' + esc(y) + '</td><td>₹' + money(Math.round(inv)) + '</td><td>₹' + money(Math.round(val)) +
            '</td><td class="' + (gain >= 0 ? 'pos' : 'neg') + '"><b>' + (gain >= 0 ? '+' : '−') + '₹' +
            money(Math.abs(Math.round(gain))) + ' · ' + signed(inv ? 100 * (val / inv - 1) : null) + '%</b></td></tr>';
        }).join('');
        html += '<h4 style="margin:18px 0 4px;font-size:14px">By the end of each year</h4>' +
          '<p class="muted" style="font-size:12px;margin:0 0 6px">Each row counts all the money put in since ' +
          esc(wc.curve[0].date) + ' and what the account was worth at that year end.</p>' +
          '<table class="runs pfyear"><tr><th>Year end</th><th>You had put in</th><th>Worth then</th><th>Gain</th></tr>' + rows + '</table>';
      }
      html += '<p class="pfnote">How the rule buys: quality ≥ ' + f1((B.rules||{}).min_quality) + ', valuation ≥ ' +
        f1((B.rules||{}).min_valuation) + ', score ≥ ' + f1((B.rules||{}).min_composite) +
        ', price above its 13-week-ago price; up to ' + ((B.rules||{}).slots || 4) + ' names a week, ' +
        ((B.rules||{}).stop_pct || 10) + '% trailing stop. Point-in-time fundamentals only. Dividends are ignored; ' +
        'costs are shown as a separate check below. The universe is today\'s index list, so the result is a little optimistic.</p>';
      let more = '';
      const picks = B.recent_picks || [];
      if (picks.length) {
        more += '<h4>Last names the rule bought</h4><table class="runs"><tr><th>Week</th><th>Symbol</th><th>Price</th><th>Amount ₹</th><th>Score</th></tr>' +
          picks.slice().reverse().map(p => '<tr><td>' + esc(p.date) + '</td><td><b>' + esc(p.symbol) + '</b></td><td>₹' +
            f2(p.price) + '</td><td>' + money(p.amount) + '</td><td>' + f1(p.score) + '</td></tr>').join('') + '</table>';
      }
      more += '<h4>Limits of this test</h4><ul class="morules">' +
        '<li>Universe is today\'s index membership (' + (B.universe || '?') + ' companies with statements). Companies that left the index are missing.</li>' +
        '<li>Yahoo keeps only about four annual statement columns, so the replay starts in June 2024. The "last 2 years" window starts in December 2024.</li>' +
        '<li>Annual statements count from 1 June after the March year end. That is 60 days after the year end, the SEBI filing deadline, so no number is used before it could be public.</li>' +
        '<li>The replay rule is not the live alert rule (see the note above). It cannot rebuild past credibility, owner or governance scores.</li>' +
        '<li>Fills are at the weekly close; brokerage, STT, slippage and dividends are not modelled. Fractional shares are used.</li>' +
        '<li>The rule bought ' + (B.unique_names == null ? '?' : B.unique_names) + ' different companies (' + (B.buys || 0) + ' buys, ' + (B.sells || 0) + ' trailing-stop sells).</li>' +
        (B.unique_names && B.unique_names < 6 && (B.names||[]).length ? '<li>Concentrated book: ' + esc(B.names.join(', ')) + '.</li>' : '') +
        '</ul>';
      html += '<details class="pfmore"><summary>More detail: last buys and limits of the test</summary>' + more + '</details>';
      host.innerHTML = html;
      wire();
    }
    function wire(){
      host.querySelectorAll('[data-btw]').forEach(b => b.onclick = () => { win = b.dataset.btw; draw(); });
      const inp = host.querySelector('[data-btamt]');
      if (inp) inp.onchange = () => { const v = Number(inp.value); if (v >= 500) { amt = v; draw(); } };
    }
    draw();
    const cnt = document.getElementById(countId);
    if (cnt) {
      const w = B.windows['2y'] || B.windows.full || {};
      cnt.textContent = (B.label || '') + (w.start ? ' · ' + w.start + ' to ' + w.end : '');
    }
  }
  renderBT('bt-small', (D.backtests || {}).small, 'btSmallCount');
  renderBT('bt-large', (D.backtests || {}).large, 'btLargeCount');

  // live practice ledger (small/micro alerts, unchanged)
  (function(){
    const L = (D.portfolio || {}).live || {};
    const host = document.getElementById('smallLive');
    if (!host) return;
    if (!L.started) {
      host.innerHTML = '<h4>Live practice ledger</h4><p class="muted" style="font-size:12.5px;margin:4px 0 0">' +
        'The weekly paper ledger has not recorded its first week yet. It starts with the next weekly run.</p>';
      return;
    }
    host.innerHTML = '<h4>Live practice ledger — the same rule with real dates</h4>' +
      '<p class="muted" style="font-size:12.5px;margin:4px 0 8px">Started ' + esc(L.start || '') + ', ' + L.weeks +
      ' weekly payments of ₹' + money(L.weekly || 10000) + '. No real money. It buys this page\'s alerts and has no sells except the trailing stop.</p>' +
      '<div class="pfstats" style="margin:6px 0 2px">' +
        statBox('You put in', '₹' + money(L.invested), L.weeks + ' weeks') +
        statBox('Worth now', '₹' + money(L.value), L.holdings ? L.holdings.length + ' holdings' : '', (L.gain || 0) >= 0 ? 'pos' : 'neg') +
        statBox('Gain', (L.gain >= 0 ? '+' : '−') + '₹' + money(Math.abs(Math.round(L.gain || 0))) + ' · ' + signed(L.return_pct) + '%', 'on the money put in', (L.gain || 0) >= 0 ? 'pos' : 'neg') +
        statBox('Cash left', '₹' + money(L.cash), 'waiting for the next alert') +
      '</div>';
  })();

  // ============================================================
  // DAILY PREDICTION MODEL (v3) + v4 WATCHLIST TABLE
  // ============================================================
  (function(){
    const PR = D.predict || {};
    const hostBest = document.getElementById('prBest');
    if (!hostBest) return;
    if (!PR.as_of) {
      hostBest.innerHTML = '<div class="emptybox">The prediction model is not built yet. Run <code>python -m src.predict</code>.</div>';
      return;
    }
    const R = PR.rule || {}, MT = PR.market_today || {}, CT = PR.call_test || {},
      CTT = CT.total || {}, CTY = CT.years || [], MST = CT.month_summary || {},
      EST = PR.estimates || {};
    const CYR = CTY.length ? (CTY[0].year + '–' + CTY[CTY.length - 1].year) : '2025–2026',
      CYRN = CTY.length || 2;
    const STOP = R.stop_pct == null ? 15 : R.stop_pct,
      TP = R.tp_pct == null ? 8 : R.tp_pct,
      CAP = R.max_hold_days == null ? 20 : R.max_hold_days,
      MA = R.ma_days == null ? 50 : R.ma_days,
      BD = R.breakout_days == null ? 252 : R.breakout_days,
      MPD = R.max_per_day == null ? 1 : R.max_per_day;
    const WR = PR.watchlist_rule || {},
      WB = WR.breakout_days == null ? 100 : WR.breakout_days,
      WMIN = WR.breadth_min == null ? 60 : WR.breadth_min,
      WT = PR.watchlist_today || {};
    const picks = PR.picks || [];
    const watch = PR.momentum_watchlist || [];
    document.getElementById('prCount').textContent =
      watch.length + ' names on v4 watchlist · tipper rule v3 · as of ' + PR.as_of + ' close';

    const gateLine = MT.gate_open
      ? 'Market filter <b class="pos">ON</b>: the Nifty 50 closed at ' + num(MT.nifty_close) +
        ', above its ' + MA + '-day average of ' + num(MT.nifty_sma) + ' (' + signed(MT.nifty_vs_ma_pct) + '%). New calls can be issued today.'
      : 'Market filter <b class="neg">OFF</b>: the Nifty 50 closed at ' + num(MT.nifty_close) +
        ', below its ' + MA + '-day average of ' + num(MT.nifty_sma) + ' (' + signed(MT.nifty_vs_ma_pct) + '%). v3 waits in cash for new calls until the Nifty closes back above.';
    const ytxt = CTY.map(function(y){
      return esc(y.year) + ': <b>' + signed(y.avg_pct) + '%</b> avg, median ' + signed(y.median_pct) + '%, win ' + f1(y.win_pct) + '%';
    }).join(' · ');
    hostBest.innerHTML = '<div class="bestcall navy">' +
      '<div class="bhead">Daily prediction · model v3 · 52-week breakout with market filter</div>' +
      '<h3>Buy strength near the 52-week high, only in an up market</h3>' +
      '<p>Model v3 is a new rule built from momentum research and tested on 2024–2026 daily prices. ' +
      'A stock becomes a new call only when the Nifty 50 closes above its ' + MA + '-day average, the stock closes at a new 52-week high, and it is above its own 50-day average. ' +
      'Of the new highs in a day, the one that closed the furthest above its old 52-week high is picked (the strongest breakout). At most ' + MPD + ' new call a day, and no repeat while a call on the same stock is still open. ' +
      'Exit at a close +' + f1(TP) + '% above entry, or a close ' + f1(STOP) + '% below the highest close since entry, or after ' + CAP + ' trading days. ' +
      'Backtest ' + CYR + ', before costs: <b>' + (CTT.calls || 0) + ' calls</b> (' + Math.round((CTT.calls || 0) / CYRN) + ' a year), ' +
      'average exit <b>' + signed(CTT.avg_pct) + '%</b>, median <b>' + signed(CTT.median_pct) + '%</b>, win rate <b>' + f1(CTT.win_pct) + '%</b>, ' +
      '<b>' + (MST.negative || 0) + '</b> negative months out of ' + (MST.active || 0) + ' active. ' + ytxt + '.</p>' +
      '<p style="margin-top:6px">' + gateLine + '</p>' +
      '<div class="bstats">' +
        '<div class="bstat"><span>Calls ' + CYR + '</span><b>' + (CTT.calls || 0) + '</b></div>' +
        '<div class="bstat"><span>Average exit</span><b>' + signed(CTT.avg_pct) + '%</b></div>' +
        '<div class="bstat"><span>Median exit</span><b>' + signed(CTT.median_pct) + '%</b></div>' +
        '<div class="bstat"><span>Win rate</span><b>' + f1(CTT.win_pct) + '%</b></div>' +
        '<div class="bstat"><span>Negative months</span><b>' + (MST.negative || 0) + ' of ' + (MST.active || 0) + '</b></div>' +
        '<div class="bstat"><span>Avg hold</span><b>' + f1(CTT.avg_days) + ' days</b></div>' +
        '<div class="bstat"><span>Worst call</span><b>' + signed(CTT.worst_pct) + '%</b></div>' +
      '</div></div>';

    const rows = watch.length ? watch.map(function(p, i){
      const known = bySym.has(p.symbol);
      const tag = p.is_breakout ? '<span class="cstatus cap">New ' + WB + '-day high</span>' : '<span class="muted">—</span>';
      return '<tr class="' + (i === 0 ? '' : 'reserve') + '"' +
        (known ? ' data-sym="' + esc(p.symbol) + '"' : '') + '>' +
        '<td><span class="rbadge' + (p.call_today ? ' on' : '') + '">' + (i + 1) + '</span></td>' +
        '<td>' + tag + '</td>' +
        '<td><b>' + esc(p.symbol) + '</b>' + (known ? ' <span class="muted" style="font-size:10.5px">↗</span>' : '') +

        '<td>' + esc(p.name || '') + '</td>' +
        '<td>₹' + f2(p.price) + '</td>' +
        '<td class="' + ((p.dh || 0) >= 0 ? 'pos' : 'neg') + '"><b>' + signed(p.dh) + '%</b></td>' +
        '<td class="' + ((p.ret_5d || 0) >= 0 ? 'pos' : 'neg') + '">' + num(p.ret_5d) + '%</td>' +
        '<td class="' + ((p.ret_21d || 0) >= 0 ? 'pos' : 'neg') + '">' + num(p.ret_21d) + '%</td>' +
        '<td class="' + ((p.ret_63d || 0) >= 0 ? 'pos' : 'neg') + '">' + num(p.ret_63d) + '%</td>' +
        '<td>' + num(p.vs200) + '%</td>' +
        '<td>' + (p.rsi == null ? '—' : f1(p.rsi)) + '</td>' +
        '<td>' + (p.vol_ratio == null ? '—' : f1(p.vol_ratio) + '×') + '</td>' +
        '<td>' + f1(p.turnover_cr) + '</td>' +
        '<td><b>₹' + f2(p.stop) + '</b></td>' +
        '<td><b>₹' + f2(p.target) + '</b></td></tr>';
    }).join('') : '<tr><td colspan="15" class="muted" style="padding:14px 10px">' +
      '<b>No v4 candidates today.</b> Market breadth is ' + (WT.breadth_pct == null ? '—' : f1(WT.breadth_pct) + '%') +
      ' of stocks above their 50-day average. v4 needs at least ' + f1(WMIN) + '%. The v3 buy call above still uses the 52-week-high rule.</td></tr>';
    document.getElementById('prPicks').innerHTML =
      '<tr><th>#</th><th>Signal</th><th>Symbol</th><th>Company</th><th>Price</th><th>Vs ' + WB + '-day high</th>' +
      '<th>5D</th><th>1M</th><th>3M</th><th>vs 200DMA</th><th>RSI</th><th>Vol</th><th>Turnover ₹Cr</th><th>Stop</th><th>Target</th></tr>' + rows;
    document.getElementById('prNote').innerHTML =
      '<b>How to read it:</b> this table shows the v4 test rule, not the current v3 tipper. ' +
      'v4 needs the Nifty 50 above its ' + MA + '-day average, a new ' + WB + '-day high, a positive 3-month return, and market breadth of at least ' + f1(WMIN) + '% ' +
      '(share of the universe above its 50-day average). Today breadth is <b>' + (WT.breadth_pct == null ? '—' : f1(WT.breadth_pct) + '%') + '</b> (' + (WT.breadth_open ? 'ON' : 'OFF') + '). ' +
      'When it is ON, the table lists the strongest 3-month price returns among qualifying stocks, highest first. ' +
      'It also includes the top new ' + WB + '-day-high names so the next v4 call candidate is visible. ' +
      'A stock marked <b>New ' + WB + '-day high</b> closed above its highest high of the previous ' + WB + ' trading days. ' +
      'v4 does not issue calls yet. The buy call above uses v3 (52-week high). ' +
      'Stop and target columns use the same ' + f1(STOP) + '% trailing stop and +' + f1(TP) + '% target. ' +
      'Entry is the close of the call day. Target is +' + f1(TP) + '% above entry. The stop starts ' + f1(STOP) + '% below entry and trails ' + f1(STOP) + '% under the highest close since the buy. ' +
      'Time exit after ' + CAP + ' trading days. Check the page every day after the close. Refresh with <code>python -m src.predict</code> or ' +
      '<code>refresh_daily.bat</code>. Model built ' + esc(PR.picked_at || '') + '. Not investment advice.';

    const CC = PR.calls || {}, CL = CC.list || [], CS = CC.summary || {};
    document.getElementById('prCallIntro').innerHTML =
      '<b>Quality over quantity.</b> A new call needs all of these: the Nifty 50 above its ' + MA + '-day average (today: <b>' + (MT.gate_open ? 'ON' : 'OFF') + '</b>); ' +
      'a stock closing at a new 52-week high and above its 50-day average; no call already open on that stock; and at most ' + MPD + ' new call a day. ' +
      '<b>Entry</b> is the latest close. <b>Target</b> is +' + f1(TP) + '% above entry. <b>Stop loss</b> starts ' + f1(STOP) + '% below entry and then trails ' + f1(STOP) + '% under the highest close since the buy. ' +
      '<b>Exit</b> at target, at the stop, or after ' + CAP + ' trading days. ' +
      'Older calls keep the target, stop and day cap saved at tip time; their cards show those saved terms. ' +
      (EST && EST.n ? '<b>Typical hold</b> comes from past calls in the ' + CYR + ' test (median ' + EST.hold_med + ' days, middle half ' + EST.hold_lo + '–' + EST.hold_hi + ' days). It is a rough guide, not a promise.' : '');
    const todayCalls = picks.filter(function(p){ return p.call_today; });
    document.getElementById('prCalls').innerHTML = todayCalls.length
      ? todayCalls.map(function(p, i){
          var saved = (CL || []).find(function(c){ return c.symbol === p.symbol && c.tip_date === PR.as_of; });
          var cTP = saved && saved.tp_pct != null ? saved.tp_pct : TP;
          var cSTOP = saved && saved.stop_pct != null ? saved.stop_pct : STOP;
          var cCAP = saved && saved.max_hold_days != null ? saved.max_hold_days : CAP;
          var tgt = saved && saved.target_price != null ? saved.target_price : p.target;
          var stp = saved && saved.initial_sl != null ? saved.initial_sl : p.stop;
          var freshCall = FRESH_CALL_KEYS.has(PR.as_of + '|' + p.symbol);
          return '<article class="callcard"' + (bySym.has(p.symbol) ? ' data-sym="' + esc(p.symbol) + '"' : '') + '>' +
            '<div class="cc-top"><span class="cc-sym">#' + (i + 1) + ' ' + esc(p.symbol) + '</span>' +
            '<span class="cc-edge">new 52-week high' + (freshCall ? ' · <span class="newbadge">new</span>' : '') + '</span></div>' +
            '<div class="cc-nm">' + esc(p.name || '') + '</div>' +
            '<div class="cc-rows"><div><span>Entry now</span><b>₹' + f2(p.price) + '</b></div>' +
            '<div><span>Target +' + f1(cTP) + '%</span><b>₹' + f2(tgt) + '</b></div>' +
            '<div><span>Stop loss</span><b>₹' + f2(stp) + '</b></div>' +
            '<div><span>Typical hold</span><b>' + (p.est_days == null ? '—' : '~' + p.est_days + ' days') + '</b></div></div>' +
            '<div class="cc-exit"><b>Exit:</b> sell at a close at or above ₹' + f2(tgt) + ' (+' + f1(cTP) + '%), or a close below ₹' + f2(stp) +
            ' (the ' + f1(cSTOP) + '% trailing stop), or after ' + cCAP + ' trading days.' +
            (p.est_days != null && p.est_lo != null ? ' Half of past calls closed in ' + p.est_lo + '–' + p.est_hi + ' days.' : '') +
            (p.est_ret != null ? ' Past calls averaged ' + signed(p.est_ret) + '% at exit (win ' + f1(p.est_win) + '%, n=' + p.est_n + ').' : '') +
            '</div>' +
            ((saved && (cTP !== TP || cSTOP !== STOP || cCAP !== CAP))
              ? '<div class="cc-exit"><b>Saved terms:</b> this call keeps its saved +' + f1(cTP) + '% target, ' +
                f1(cSTOP) + '% trailing stop and ' + cCAP + '-day cap. The current v3 rule is +' + f1(TP) +
                '% / ' + f1(STOP) + '% / ' + CAP + ' days.</div>'
              : '') +
            '</article>';
        }).join('')
      : '<div class="emptybox"><b>No new call today</b> (as of ' + esc(PR.as_of) + '). ' +
        (MT.gate_open
          ? 'The market filter is ON, but no stock closed at a fresh 52-week high today, or the stock that did already has an open call. The v4 table is below.'
          : 'The market filter is OFF: the Nifty 50 is below its ' + MA + '-day average. v3 waits in cash until the Nifty closes back above it.') +
        ' Open calls stay in the call log below.</div>';

    document.getElementById('prLogText').textContent = CL.length
      ? (CS.total || CL.length) + ' v3 calls saved since ' + (CS.first_tip_date || '') + '. ' + (CS.open || 0) + ' open, ' + (CS.closed || 0) + ' closed. Old calls stay in the log for review and keep the target, stop and day cap saved at tip time. The current v3 rule is +' + f1(TP) + '% target, ' + f1(STOP) + '% trailing stop and a ' + CAP + '-day cap. The scoreboard counts each call on its own saved terms.'
      : 'No call saved yet. A new call needs the market filter ON and a stock closing at a new 52-week high, above its 50-day average, with no call already open on it.';
    document.getElementById('prCallStats').innerHTML = CL.length ? '<div class="pfstats">' +
      statBox('Tips logged', (CS.total || CL.length), 'since ' + (CS.first_tip_date || '—')) +
      statBox('Target hits', (CS.target_hits || 0), 'closed at its saved target') +
      statBox('Stop-loss hits', (CS.stop_hits || 0), 'closed at its saved trailing stop') +
      statBox('Avg return closed', CS.closed_avg_pct == null ? '—' : signed(CS.closed_avg_pct) + '%', (CS.closed || 0) + ' closed · win ' + (CS.closed_win_pct == null ? '—' : f1(CS.closed_win_pct) + '%'), (CS.closed_avg_pct || 0) >= 0 ? 'pos' : 'neg') +
      statBox('Avg return, all tips', CS.all_avg_pct == null ? '—' : signed(CS.all_avg_pct) + '%', 'closed + open at latest price', (CS.all_avg_pct || 0) >= 0 ? 'pos' : 'neg') +
      statBox('Open now', (CS.open || 0), CS.open_avg_pct == null ? 'no open calls' : 'avg ' + signed(CS.open_avg_pct) + '% so far', (CS.open_avg_pct || 0) >= 0 ? 'pos' : 'neg') +
      '</div>' : '';
    const stChip = function(c){
      if (c.status === 'open') return '<span class="cstatus open">Open</span>';
      const stopCall = /stop/i.test(c.exit_reason || '');
      return '<span class="cstatus ' + (stopCall ? 'stop' : 'cap') + '">' + esc(c.exit_reason || 'Closed') + '</span>';
    };
    document.getElementById('prCallLog').innerHTML = CL.length
      ? '<tr><th>Entry date</th><th>Symbol</th><th>Entry ₹</th><th>Highest ₹</th><th>Now / exit ₹</th><th>Stop now ₹</th><th>Return</th><th>Days</th><th>Status</th></tr>' +
        CL.map(function(c){
          const known = bySym.has(c.symbol);
          const peak = c.peak != null ? c.peak : c.entry_price;
          const fresh = FRESH_CALL_KEYS.has((c.tip_date || '') + '|' + c.symbol);
          return '<tr' + (known ? ' data-sym="' + esc(c.symbol) + '"' : '') + '>' +
            '<td>' + esc(c.entry_date || c.tip_date || '') + '</td>' +
            '<td><b>' + esc(c.symbol) + '</b>' + (known ? ' <span class="muted" style="font-size:10.5px">↗</span>' : '') +
            (fresh ? ' <span class="newbadge">new</span>' : '') + '</td>' +
            '<td>₹' + f2(c.entry_price) + '</td>' +
            '<td>₹' + f2(peak) + (c.peak_date ? ' <span class="muted" style="font-size:10px">' + esc(c.peak_date) + '</span>' : '') + '</td>' +
            '<td>₹' + f2(c.last_price) + '</td>' +
            '<td>' + (c.status !== 'closed' && c.stop_now != null ? '₹' + f2(c.stop_now) : '—') + '</td>' +
            '<td class="' + ((c.ret_pct || 0) >= 0 ? 'pos' : 'neg') + '"><b>' + signed(c.ret_pct) + '%</b></td>' +
            '<td>' + (c.days == null ? '—' : c.days) + '</td>' +
            '<td>' + stChip(c) + '</td></tr>';
        }).join('')
      : '';
    // ---- your real fills: your net return per call, in this browser and in a Baserow table ----
    const RF_KEY = 'wsj_real_fills_v1';
    const RF_CLOUD = {
      api: 'https://api.baserow.io/api/database/rows/table/1417872/',
      token: 'VRB5Y4ZjKG1HJf6GmWZbfmH7roam1HIX'
    };
    let RF = {};
    try { RF = JSON.parse(localStorage.getItem(RF_KEY) || '{}') || {}; } catch(e) { RF = {}; }
    Object.keys(RF).forEach(function(k){ if (!RF[k] || RF[k].ret == null) delete RF[k]; });
    const rfKey = function(c){ return (c.tip_date || c.entry_date || '') + '|' + c.symbol; };
    const rfSave = function(){ try { localStorage.setItem(RF_KEY, JSON.stringify(RF)); } catch(e){} };
    const rfNum = function(v){
      if (v == null) return null;
      const s0 = String(v).trim().replace(/[\u2212\u2013]/g, '-').replace(/,/g, '.').replace(/%/g, '').replace(/\s+/g, '');
      if (!s0 || !/^[+-]?(\d+(\.\d*)?|\.\d+)$/.test(s0)) return null;
      const x = parseFloat(s0);
      return x === x ? x : null;
    };
    const rfTrim = function(v){ const x = parseFloat(v); return x === x ? String(x) : ''; };
    function rfRow(c){
      const k = rfKey(c), r = RF[k] || {}, mine = rfNum(r.ret), mret = c.ret_pct;
      const diff = (mine != null && mret != null) ? mine - mret : null;
      return '<tr data-rk="' + esc(k) + '">' +
        '<td><b>' + esc(c.symbol) + '</b> <span class="muted" style="font-size:10.5px">' + esc(c.tip_date || '') + '</span>' + (c.status === 'closed' ? ' ' + stChip(c) : '') + '</td>' +
        '<td class="' + ((mret || 0) >= 0 ? 'pos' : 'neg') + '"><b>' + signed(mret) + '%</b></td>' +
        '<td><input class="rf-in" type="text" inputmode="decimal" placeholder="+5.2 or -2" data-rf="ret" value="' + esc(r.ret != null ? String(r.ret) : '') + '"></td>' +
        '<td class="' + (diff == null ? '' : (diff >= 0 ? 'pos' : 'neg')) + '" data-rf="diff">' + (diff == null ? '—' : '<b>' + signed(diff) + '%</b>') + '</td></tr>';
    }
    function rfStats(){
      const rows = CL.map(function(c){ return { c: c, v: rfNum((RF[rfKey(c)] || {}).ret) }; });
      const bad = rows.filter(function(o){ const raw = (RF[rfKey(o.c)] || {}).ret; return raw != null && String(raw).trim() !== '' && o.v == null; }).length;
      const mine = rows.filter(function(o){ return o.v != null; });
      const badNote = bad ? '<p class="pfnote" style="margin:6px 0 0">' + bad + ' entr' + (bad === 1 ? 'y is' : 'ies are') + ' not a plain number and ' + (bad === 1 ? 'is' : 'are') + ' ignored.</p>' : '';
      if (!mine.length) return '<p class="pfnote" style="margin:8px 0 0">No real returns yet. Type your net return % in a box below to start tracking.</p>' + badNote;
      const avg = function(a){ return a.reduce(function(s, v){ return s + v; }, 0) / a.length; };
      const myRet = mine.map(function(o){ return o.v; }), mdRet = mine.map(function(o){ return o.c.ret_pct || 0; });
      const myAvg = avg(myRet), mdAvg = avg(mdRet), diff = myAvg - mdAvg;
      const win = 100 * myRet.filter(function(v){ return v > 0; }).length / myRet.length;
      return '<div class="pfstats">' +
        statBox('Your calls', mine.length, 'with your net return') +
        statBox('Your avg return', signed(myAvg) + '%', 'win ' + f1(win) + '%', myAvg >= 0 ? 'pos' : 'neg') +
        statBox('Model avg, same calls', signed(mdAvg) + '%', 'from the tip-day close', mdAvg >= 0 ? 'pos' : 'neg') +
        statBox('Difference', signed(diff) + '%', 'your return minus model', diff >= 0 ? 'pos' : 'neg') +
        '</div>' + badNote + '<p class="pfnote" style="margin:6px 0 0">Saved in this browser and in the cloud table.</p>';
    }
    (function(){
      const host = document.getElementById('prRealFills'), stats = document.getElementById('prRealStats');
      if (!host || !stats) return;
      const setStatus = function(t){ const el = document.getElementById('rfSync'); if (el) el.textContent = t; };
      function paintAll(){
        host.innerHTML = CL.length ? '<tr><th>Call</th><th>Model return</th><th>My net return %</th><th>Diff</th></tr>' + CL.map(rfRow).join('') : '';
        stats.innerHTML = rfStats();
      }
      const hdr = function(json){
        const h = { 'Authorization': 'Token ' + RF_CLOUD.token };
        if (json) h['Content-Type'] = 'application/json';
        return h;
      };
      const cloudFind = async function(k){
        const u = RF_CLOUD.api + '?user_field_names=true&size=1&filter__call_key__equal=' + encodeURIComponent(k);
        const r = await fetch(u, { headers: hdr(false) });
        if (!r.ok) throw new Error('find HTTP ' + r.status);
        const j = await r.json();
        return (j.results && j.results[0]) || null;
      };
      const cloudPush = async function(k){
        const e = RF[k];
        const row = await cloudFind(k);
        if (!e) {
          if (row) {
            const r = await fetch(RF_CLOUD.api + row.id + '/', { method: 'DELETE', headers: hdr(false) });
            if (!r.ok && r.status !== 404) throw new Error('delete HTTP ' + r.status);
          }
          return;
        }
        const val = rfNum(e.ret);
        if (val == null) return; // text that is not a number: keep local only
        const parts = k.split('|');
        const body = { call_key: k, symbol: parts[1] || '', tip_date: parts[0] || '', net_return: val, updated_at: e.at || new Date().toISOString() };
        const r = row
          ? await fetch(RF_CLOUD.api + row.id + '/?user_field_names=true', { method: 'PATCH', headers: hdr(true), body: JSON.stringify(body) })
          : await fetch(RF_CLOUD.api + '?user_field_names=true', { method: 'POST', headers: hdr(true), body: JSON.stringify(body) });
        if (!r.ok) throw new Error('save HTTP ' + r.status);
      };
      let queue = Promise.resolve();
      const pushLater = function(k, delay){
        queue = queue.then(function(){ return cloudPush(k); })
          .then(function(){ setStatus('Saved to cloud ✓ ' + new Date().toLocaleTimeString()); })
          .catch(function(err){ setStatus('Cloud save failed (' + err.message + '). Entry kept in this browser.'); });
      };
      const timers = {};
      const pushDebounced = function(k){
        clearTimeout(timers[k]);
        timers[k] = setTimeout(function(){ pushLater(k); }, 800);
      };
      const pull = async function(){
        setStatus('Loading cloud entries…');
        try {
          let u = RF_CLOUD.api + '?user_field_names=true&size=200', rows = [];
          while (u) {
            const r = await fetch(u, { headers: hdr(false) });
            if (!r.ok) throw new Error('HTTP ' + r.status);
            const j = await r.json();
            rows = rows.concat(j.results || []);
            u = j.next;
          }
          let changed = false;
          rows.forEach(function(row){
            const k = row.call_key;
            if (!k || row.net_return == null) return;
            const at = row.updated_at || '';
            if (!RF[k] || String(RF[k].at || '') < String(at)) {
              RF[k] = { ret: rfTrim(row.net_return), at: at };
              changed = true;
            }
          });
          if (changed) rfSave();
          setStatus('Cloud connected ✓ ' + rows.length + ' row' + (rows.length === 1 ? '' : 's'));
          return changed;
        } catch(err){
          setStatus('Cloud not reachable (' + err.message + '). Entries stay in this browser.');
          return false;
        }
      };
      paintAll();
      pull().then(function(ch){ if (ch) paintAll(); });
      host.addEventListener('input', function(ev){
        const inp = ev.target.closest('input[data-rf]');
        if (!inp) return;
        const tr = inp.closest('tr[data-rk]'), k = tr.getAttribute('data-rk');
        const cur = RF[k] || {};
        cur.ret = inp.value;
        cur.at = new Date().toISOString();
        if (!String(cur.ret || '').trim()) delete RF[k]; else RF[k] = cur;
        rfSave();
        const c = CL.find(function(x){ return rfKey(x) === k; });
        if (c) {
          const mine = rfNum(cur.ret), mret = c.ret_pct;
          const diff = (mine != null && mret != null) ? mine - mret : null;
          const dc = tr.querySelector('[data-rf="diff"]');
          if (dc) {
            dc.className = diff == null ? '' : (diff >= 0 ? 'pos' : 'neg');
            dc.innerHTML = diff == null ? '—' : '<b>' + signed(diff) + '%</b>';
          }
        }
        stats.innerHTML = rfStats();
        setStatus('Saving…');
        pushDebounced(k);
      });
      const exp = document.getElementById('rfExport');
      if (exp) exp.addEventListener('click', function(){
        const blob = new Blob([JSON.stringify({ version: 2, saved_at: new Date().toISOString(), fills: RF }, null, 1)], { type: 'application/json' });
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob); a.download = 'wall-street-jarvis-real-fills.json';
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(function(){ URL.revokeObjectURL(a.href); }, 1000);
      });
      const imp = document.getElementById('rfImport');
      if (imp) imp.addEventListener('change', function(){
        const f = imp.files && imp.files[0]; if (!f) return;
        const rd = new FileReader();
        rd.onload = function(){
          try {
            const j = JSON.parse(String(rd.result));
            const fills = j && j.fills ? j.fills : j;
            if (!fills || typeof fills !== 'object') throw new Error('bad file');
            const keys = Object.keys(fills).filter(function(k){ const v = fills[k] || {}; return v.ret != null && String(v.ret).trim() !== ''; });
            const now = new Date().toISOString();
            keys.forEach(function(k){ RF[k] = { ret: String(fills[k].ret), at: now }; });
            rfSave(); paintAll();
            keys.forEach(function(k){ pushLater(k); });
            alert('Fills imported for ' + keys.length + ' call' + (keys.length === 1 ? '' : 's') + '. They are also sent to the cloud table.');
          } catch(e){ alert('Could not read this file. Use a file made by Export fills.'); }
          imp.value = '';
        };
        rd.readAsText(f);
      });
      const clr = document.getElementById('rfClear');
      if (clr) clr.addEventListener('click', function(){
        if (!Object.keys(RF).length) return;
        if (confirm('Delete all your saved real returns from this browser and from the cloud table?')) {
          const keys = Object.keys(RF);
          RF = {}; rfSave(); paintAll();
          setStatus('Deleting from cloud…');
          keys.forEach(function(k){ pushLater(k); });
        }
      });
    })();
    function callChart(c){
      const hist = (c.history && c.history.length) ? c.history : [[c.entry_date || c.tip_date, c.entry_price, 0]];
      if (hist.length < 2) return '';
      const W = 460, H = 170, paL = 48, paR = 10, paT = 14, paB = 22;
      const closes = hist.map(h => Number(h[1]));
      const tgt = c.target_price, sl0 = c.initial_sl;
      let lo = Math.min.apply(null, closes), hi = Math.max.apply(null, closes);
      if (tgt) { lo = Math.min(lo, tgt); hi = Math.max(hi, tgt); }
      if (sl0) { lo = Math.min(lo, sl0); hi = Math.max(hi, sl0); }
      const trail = []; let pk = -Infinity;
      closes.forEach(function(v){ pk = Math.max(pk, v); trail.push(pk * (1 - (c.stop_pct || 0) / 100)); });
      trail.forEach(t => { lo = Math.min(lo, t); hi = Math.max(hi, t); });
      const pad = (hi - lo) * 0.08 || 1; lo -= pad; hi += pad;
      const n = hist.length;
      const xAt = i => paL + (W - paL - paR) * (n === 1 ? 0.5 : i / (n - 1));
      const yAt = v => paT + (H - paT - paB) * (1 - (v - lo) / Math.max(1e-9, hi - lo));
      const path = vals => vals.map((v,i) => (i ? 'L' : 'M') + xAt(i).toFixed(1) + ',' + yAt(v).toFixed(1)).join(' ');
      let g = '';
      [0, 0.5, 1].forEach(function(t){
        const v = lo + (hi - lo) * t, y = yAt(v);
        g += '<line x1="' + paL + '" y1="' + y.toFixed(1) + '" x2="' + (W - paR) + '" y2="' + y.toFixed(1) + '" stroke="#e6eae6"/>' +
          '<text x="' + (paL - 6) + '" y="' + (y + 3.5).toFixed(1) + '" text-anchor="end" font-size="9.5" fill="#66716c">₹' + f2(v) + '</text>';
      });
      let marks = '';
      if (tgt) marks += '<line x1="' + paL + '" y1="' + yAt(tgt).toFixed(1) + '" x2="' + (W - paR) + '" y2="' + yAt(tgt).toFixed(1) +
        '" stroke="#0a6a46" stroke-dasharray="4 3" stroke-width="1.4"/><text x="' + (W - paR) + '" y="' + (yAt(tgt) - 4).toFixed(1) +
        '" text-anchor="end" font-size="9.5" fill="#0a6a46">target ₹' + f2(tgt) + '</text>';
      marks += '<path d="' + path(trail) + '" fill="none" stroke="#a5332a" stroke-width="1.2" stroke-dasharray="3 3"/>';
      const exitI = c.exit_date ? hist.findIndex(h => h[0] === c.exit_date) : -1;
      const peakI = c.peak_date ? hist.findIndex(h => h[0] === c.peak_date) : -1;
      const dots = '<circle cx="' + xAt(0).toFixed(1) + '" cy="' + yAt(closes[0]).toFixed(1) + '" r="3.2" fill="#0c1210"/>' +
        (peakI > 0 ? '<circle cx="' + xAt(peakI).toFixed(1) + '" cy="' + yAt(closes[peakI]).toFixed(1) + '" r="3" fill="#1f4777"/>' : '') +
        (exitI > 0 ? '<circle cx="' + xAt(exitI).toFixed(1) + '" cy="' + yAt(closes[exitI]).toFixed(1) + '" r="3.4" fill="#a5332a"/>' : '');
      const peak0 = c.peak != null ? c.peak : c.entry_price;
      const notes = hist.map(function(h){
        return (c.peak_date && h[0] === c.peak_date && Math.abs((h[1] || 0) - (peak0 || 0)) < 0.005) ? 'highest close'
          : (c.exit_date && h[0] === c.exit_date ? ('exit: ' + (c.exit_reason || 'closed')) : '');
      });
      const ci = CALL_CHARTS.length;
      CALL_CHARTS.push({ hist: hist, n: n, W: W, H: H, paT: paT, paB: paB, paL: paL, paR: paR, xAt: xAt, yAt: yAt, notes: notes });
      return '<div class="chartwrap"><svg data-ci="' + ci + '" viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="Call price chart from entry">' +
        g + marks + '<path d="' + path(closes) + '" fill="none" stroke="#0c1210" stroke-width="2"/>' + dots +
        '<text x="' + paL + '" y="' + (H - 6) + '" font-size="9.5" fill="#66716c">' + esc(hist[0][0]) + '</text>' +
        '<text x="' + (W - paR) + '" y="' + (H - 6) + '" text-anchor="end" font-size="9.5" fill="#66716c">' + esc(hist[n-1][0]) + '</text>' +
        '<g class="chov" style="display:none"><line x1="0" y1="' + paT + '" x2="0" y2="' + (H - paB) + '" stroke="#9aa8a2" stroke-dasharray="2 2"/>' +
        '<circle r="4" fill="#0c1210" stroke="#fff" stroke-width="1.5"/></g></svg>' +
        '<div class="ctip" hidden></div>' +
        '<div class="pflegend"><span><i style="background:#0c1210"></i>Close price</span><span><i style="background:#0a6a46"></i>Target</span>' +
        '<span><i style="background:#a5332a"></i>Trailing stop (dashed)</span>' + (peakI > 0 ? '<span><i style="background:#1f4777"></i>Highest close</span>' : '') +
        '</div></div>';
    }
    const CALL_CHARTS = [];
    function wireCallCharts(host){
      host.querySelectorAll('svg[data-ci]').forEach(function(svg){
        const m = CALL_CHARTS[Number(svg.dataset.ci)];
        if (!m) return;
        const wrap = svg.parentNode, ov = svg.querySelector('.chov'), ln = ov.querySelector('line'), dot = ov.querySelector('circle'), tip = wrap.querySelector('.ctip');
        function show(ev){
          const r = svg.getBoundingClientRect();
          const pt = ev.touches ? ev.touches[0] : ev;
          const px = (pt.clientX - r.left) / Math.max(1, r.width) * m.W;
          let best = 0, bd = Infinity;
          for (let i = 0; i < m.n; i++) { const d = Math.abs(m.xAt(i) - px); if (d < bd) { bd = d; best = i; } }
          const h = m.hist[best], x = m.xAt(best), y = m.yAt(Number(h[1]));
          ln.setAttribute('x1', x.toFixed(1)); ln.setAttribute('x2', x.toFixed(1));
          dot.setAttribute('cx', x.toFixed(1)); dot.setAttribute('cy', y.toFixed(1));
          ov.style.display = '';
          const ch = h[2];
          tip.innerHTML = esc(h[0]) + ' · ₹' + f2(h[1]) + ' <span style="color:' + ((ch || 0) >= 0 ? '#7fd6a8' : '#f0a59d') + '">' + signed(ch) + '%</span>' +
            (m.notes[best] ? '<small>' + esc(m.notes[best]) + '</small>' : '');
          tip.hidden = false;
          const wr = wrap.getBoundingClientRect();
          const xIn = (r.left - wr.left) + (x / m.W) * r.width;
          const maxL = wr.width - tip.offsetWidth - 6;
          tip.style.left = Math.max(6, Math.min(maxL, xIn - tip.offsetWidth / 2)) + 'px';
        }
        function hide(){ ov.style.display = 'none'; tip.hidden = true; }
        svg.addEventListener('pointermove', show);
        svg.addEventListener('pointerdown', show);
        svg.addEventListener('pointerleave', hide);
        svg.addEventListener('pointercancel', hide);
      });
    }
    const histHost = document.getElementById('prCallHistory');
    if (histHost) {
      histHost.innerHTML = CL.length ? '<div class="callgrid">' + CL.map(function(c){
        const hist = (c.history && c.history.length) ? c.history : [[c.entry_date || c.tip_date, c.entry_price, 0]];
        const peak = c.peak != null ? c.peak : c.entry_price;
        return '<details class="tip-hist"' + (c.status !== 'closed' ? ' open' : '') + '>' +
          '<summary><b>' + esc(c.symbol) + '</b> · tip ' + esc(c.entry_date || c.tip_date) + ' at ₹' + f2(c.entry_price) +
          ' · highest ₹' + f2(peak) + (c.peak_date ? ' (' + esc(c.peak_date) + ')' : '') +
          ' · now ₹' + f2(c.last_price) + (c.status !== 'closed' && c.stop_now != null ? ' · stop ₹' + f2(c.stop_now) : '') + ' · <span class="' + ((c.ret_pct || 0) >= 0 ? 'pos' : 'neg') + '">' + signed(c.ret_pct) + '%</span> ' + stChip(c) + '</summary>' +
          callChart(c) + '</details>';
      }).join('') + '</div>' : '<div class="emptybox">No tips yet.</div>';
      if (CL.length) wireCallCharts(histHost);
    }

    if (CTT.calls) {
      document.getElementById('prCallTestLede').textContent =
        'Every v3 call from the 2025 and 2026 test, using the current v3 rule: entry at the tip-day close, exit at the +' + f1(TP) + '% target, the ' + f1(STOP) +
        '% trailing stop, or the ' + CAP + '-day cap. Before costs. Calls still open at the end are left out.';
      document.getElementById('prCallTestStats').innerHTML = '<div class="pfstats">' +
        statBox('Calls tested', CTT.calls.toLocaleString('en-IN'), '2 years · model v3') +
        statBox('Avg exit return', signed(CTT.avg_pct) + '%', 'median ' + signed(CTT.median_pct) + '%', CTT.avg_pct >= 0 ? 'pos' : 'neg') +
        statBox('Win rate', f1(CTT.win_pct) + '%', 'avg win ' + signed(CTT.avg_win_pct) + '% · avg loss ' + signed(CTT.avg_loss_pct) + '%') +
        statBox('Avg hold', f1(CTT.avg_days) + ' days', 'target, stop or ' + CAP + '-day cap') +
        statBox('Negative months', (MST.negative || 0) + ' of ' + (MST.active || 0), 'months with at least one call') +
        '</div>';
      document.getElementById('prCallYears').innerHTML =
        '<tr><th>Year</th><th>Calls</th><th>Avg exit</th><th>Median</th><th>Win rate</th><th>Avg hold</th><th>Best</th><th>Worst</th></tr>' +
        CTY.map(function(y){
          return '<tr><td><b>' + esc(y.year) + '</b></td><td>' + y.calls + '</td>' +
            '<td class="' + (y.avg_pct >= 0 ? 'pos' : 'neg') + '"><b>' + signed(y.avg_pct) + '%</b></td>' +
            '<td>' + signed(y.median_pct) + '%</td><td>' + f1(y.win_pct) + '%</td><td>' + f1(y.avg_days) + ' d</td>' +
            '<td class="pos">' + signed(y.best_pct) + '%</td><td class="neg">' + signed(y.worst_pct) + '%</td></tr>';
        }).join('');
      document.getElementById('prCallBuckets').innerHTML =
        '<tr><th>Hold at exit</th><th>Calls</th><th>Avg exit</th><th>Win rate</th></tr>' +
        (CT.buckets || []).map(function(b){
          return '<tr><td><b>' + esc(b.name) + '</b></td><td>' + b.calls + '</td>' +
            '<td class="' + (b.avg_pct >= 0 ? 'pos' : 'neg') + '"><b>' + signed(b.avg_pct) + '%</b></td>' +
            '<td>' + f1(b.win_pct) + '%</td></tr>';
        }).join('');
      const MON = CT.months || [];
      document.getElementById('prHoldCheck').innerHTML =
        'Calls are grouped by the month they were opened; the value is the average exit of those calls. ' +
        '<b>' + (MST.negative || 0) + ' of ' + (MST.active || 0) + '</b> active months were negative. ' +
        (EST && EST.n ? 'Typical hold in the test: median <b>' + EST.hold_med + ' days</b> (middle half ' + EST.hold_lo + '–' + EST.hold_hi + ' days).' : '');
      document.getElementById('prMonths').innerHTML =
        '<tr><th>Month</th><th>Calls</th><th>Avg exit</th><th>Win rate</th></tr>' +
        MON.map(function(m){
          return '<tr><td><b>' + esc(m.month) + '</b>' + (m.negative ? ' <span class="muted" style="font-size:10.5px">negative</span>' : '') + '</td>' +
            '<td>' + m.calls + '</td>' +
            '<td class="' + (m.avg_pct >= 0 ? 'pos' : 'neg') + '"><b>' + signed(m.avg_pct) + '%</b></td>' +
            '<td>' + f1(m.win_pct) + '%</td></tr>';
        }).join('');
      document.getElementById('prCallTestNote').textContent =
        'What to know: winners exit at the +' + f1(TP) + '% target (the close can be a little above it), so the average win is about +' +
        f1(CTT.avg_win_pct) + '% and the average loss about ' + f1(CTT.avg_loss_pct) + '%. The target caps winners, so the average exit is lower than the median. ' +
        'A gap through the stop can lose more than ' + f1(STOP) + '% (the worst call lost ' + f1(CTT.worst_pct) + '%). Returns are before costs; ' +
        '0.25% round trip would lower each call by about 0.25%. The rule was chosen after testing many settings on the same years, so expect less live. Not investment advice.';
    }
    document.getElementById('prMore').innerHTML =
      '<h4>The v3 rule</h4><ol class="morules">' +
      '<li><b>Market filter:</b> new calls only when the Nifty 50 closes above its ' + MA + '-day average. In tests this cut the losing streaks that hit momentum rules in weak markets.</li>' +
      '<li><b>Setup:</b> the stock closes above the highest high of the previous 252 trading days (a new 52-week high) and above its own 50-day average. Price at least ₹' + (R.min_price || 20) + ', average daily turnover at least ₹' + (R.min_turnover_cr || 5) + ' crore.</li>' +
      '<li><b>Pick:</b> of the stocks that trigger on a day, the one that closed the furthest above its old 52-week high becomes the call (the strongest breakout), if no call on that stock is open. At most ' + MPD + ' new call a day.</li>' +
      '<li><b>Exit:</b> take profit at a close +' + f1(TP) + '% above entry; sell at a close ' + f1(STOP) + '% below the highest close since entry; or sell after ' + CAP + ' trading days. Exits use the close, not the intraday high or low.</li>' +
      '</ol>' +
      '<h4>Why the change — old ridge gate (2025–2026) vs v3 (' + CYR + ' test, before costs)</h4>' +
      '<table class="runs"><tr><th>Measure</th><th>Old ridge gate</th><th>v3</th></tr>' +
      '<tr><td>Calls</td><td>190 in 2 years (95 a year)</td><td><b>' + (CTT.calls || 0) + ' in ' + CYRN + ' years (' + Math.round((CTT.calls || 0) / CYRN) + ' a year)</b></td></tr>' +
      '<tr><td>Average exit</td><td>+3.19%</td><td><b>' + signed(CTT.avg_pct) + '%</b></td></tr>' +
      '<tr><td>Median exit</td><td>−3.35%</td><td><b>' + signed(CTT.median_pct) + '%</b></td></tr>' +
      '<tr><td>Win rate</td><td>38.4%</td><td><b>' + f1(CTT.win_pct) + '%</b></td></tr>' +
      '<tr><td>Negative months</td><td>6 of 21 active</td><td><b>' + (MST.negative || 0) + ' of ' + (MST.active || 0) + ' active</b></td></tr>' +
      '<tr><td>Worst call</td><td>−14.8%</td><td>' + signed(CTT.worst_pct) + '%</td></tr></table>' +
      '<p class="muted" style="font-size:12.5px">The old model scored stocks with 53 inputs and an 8% trailing stop. It had a low win rate because small stops were hit by normal noise. ' +
      'v3 uses a wider stop (' + f1(STOP) + '%), takes profit at +' + f1(TP) + '%, and buys only new highs in an up market. That raised the win rate and cut losing months. ' +
      'The trade-off: the average exit is a little lower because winners stop at the target. The 2024 check (not shown above) had 182 calls, average +2.6%, win 69.8%. ' +
      'The momentum watchlist table uses the v4 test rule (100-day high + 3-month return + breadth at least 60%); v4 does not issue calls yet.</p>' +
      '<h4>What the research said</h4><ul class="morules">' +
      '<li>Momentum crashes cluster in weak or rebounding markets. A simple market trend filter (index above its 50-day average) avoided many of them.</li>' +
      '<li>Momentum works better when the trend is clear and the stock is near its high; extreme past winners and jumpy stocks did worse.</li>' +
      '<li>Wide trailing stops and volatility-scaled stops beat tight fixed stops in tests. A fixed profit target lifted the win rate and the median call.</li>' +
      '<li>We tested breakout, pullback, momentum-rank, volume, volatility, trend and market-filter combinations over 2024–2026. Rank by ridge score did not help the breakout rule.</li>' +
      '</ul>' +
      '<h4>Limits</h4><ul class="morules">' +
      (PR.caveats || []).map(function(c){ return '<li>' + esc(c) + '</li>'; }).join('') + '</ul>' +
      '<h4>Daily routine</h4><ol class="morules">' +
      '<li>After 3:30 pm IST, run <code>refresh_daily.bat</code> (or <code>.venv\\Scripts\\python -m src.predict</code>). It downloads fresh prices, checks the rule, adds any new call and rebuilds this page.</li>' +
      '<li>If a call appears, enter at the next open in a small size. The tested fill is the tip-day close, so real entry can be a little different.</li>' +
      '<li>Track open calls from the call log: sell when the close reaches the target, falls below the trailing stop, or the day cap is reached.</li>' +
      '<li>The public website shows the copy from the last deploy; local <code>site/index.html</code> updates as soon as the script runs.</li>' +
      '</ol>';
  })();

  // ============================================================
  // ============================================================
  // TAB 3: MOMENTUM SCALPING LAB
  // ============================================================
  (function(){
    const MO = D.momentum || {}, S = MO.strategies || [];
    const hostBest = document.getElementById('moBest');
    const hostTabs = document.getElementById('moTabs');
    const hostDetail = document.getElementById('moDetail');
    const hostCmp = document.getElementById('moCompare');
    const hostCav = document.getElementById('moCaveats');
    const hostStats = document.getElementById('moStats');
    if (!hostBest) return;
    if (!S.length) {
      hostBest.innerHTML = '<div class="emptybox">Momentum data is not built yet. Run <code>python -m src.momentum</code>.</div>';
      hostDetail.innerHTML = ''; hostCmp.innerHTML = ''; hostCav.innerHTML = '';
      return;
    }
    const bench = MO.benchmark || {};
    const best = S.find(s => s.id === MO.best) || S[0];
    let sel = best.id;
    document.getElementById('moCount').textContent = S.length + ' rules · ' +
      esc(MO.start) + ' to ' + esc(MO.as_of) + ' · ₹' + money(MO.capital) + ' start';
    hostStats.innerHTML =
      '<div class="hstat"><b>' + S.length + '</b>momentum rules tested</div>' +
      '<div class="hstat"><b>' + esc(MO.start) + ' → ' + esc(MO.as_of) + '</b>' + (MO.trading_days || '') + ' trading days</div>' +
      '<div class="hstat"><b>' + {x:(MO.cost_roundtrip_pct||0).toFixed(2)}.x + '%</b>round-trip cost assumed</div>' +
      '<div class="hstat"><b>' + signed(bench.return_pct) + '%</b>Nifty 50 over the same window</div>';

    const MOICONS = {
      '📈':'<path d="M3 17l6-6 4 4 7-8"/><path d="M14 7h6v6"/>',
      '🚀':'<path d="M4 19V5"/><path d="M4 19h16"/><path d="M8 14l4-5 3 3 5-6"/>',
      '💥':'<path d="M12 4v14"/><path d="M6 10l6-6 6 6"/><path d="M6 21h12"/>',
      '🧭':'<path d="M3 8l18 9"/><path d="M3 16 21 7"/>',
      '🏗':'<path d="M5 7h13M5 12h9M5 17h11"/><path d="M16 16l2 2 3-4"/>',
      '⚡':'<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
      '🛡':'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>'
    };
    function moIcon(e){
      const p = MOICONS[e];
      return p ? '<svg class="moico" viewBox="0 0 24 24" aria-hidden="true">' + p + '</svg>' : '';
    }
    function sName(s){ return moIcon(s.icon) + esc(s.short); }
    function pickRow(p, i){
      const known = bySym.has(p.symbol);
      return '<tr' + (known ? ' data-sym="' + esc(p.symbol) + '"' : '') + '>' +
        '<td>' + i + '</td>' +
        '<td><b>' + esc(p.symbol) + '</b>' + (known ? ' <span class="muted" style="font-size:10.5px">↗</span>' : '') + '</td>' +
        '<td>' + esc(p.name || '') + '</td>' +
        '<td>₹' + f2(p.price) + '</td>' +
        '<td class="' + ((p.ret_1d||0) >= 0 ? 'pos' : 'neg') + '">' + num(p.ret_1d) + '%</td>' +
        '<td class="' + ((p.ret_5d||0) >= 0 ? 'pos' : 'neg') + '">' + num(p.ret_5d) + '%</td>' +
        '<td class="' + ((p.ret_21d||0) >= 0 ? 'pos' : 'neg') + '">' + num(p.ret_21d) + '%</td>' +
        '<td class="' + ((p.ret_63d||0) >= 0 ? 'pos' : 'neg') + '">' + num(p.ret_63d) + '%</td>' +
        '<td>' + num(p.vs50) + '%</td>' +
        '<td>' + (p.rsi == null ? '—' : f1(p.rsi)) + '</td>' +
        '<td>' + (p.vol_ratio == null ? '—' : f1(p.vol_ratio) + '×') + '</td>' +
        '<td><b>₹' + f2(p.stop) + '</b> <span class="muted" style="font-size:10.5px">(' + f1(p.stop_pct) + '%)</span></td>' +
        '<td>' + p.hold_days + 'd</td></tr>';
    }
    function renderBest(){
      const st = best.stats || {};
      const beat = (st.return_pct || 0) - (bench.return_pct || 0);
      hostBest.innerHTML = '<div class="bestcall">' +
        '<div class="bhead">Best rule in this year\'s backtest</div>' +
        '<h3>' + moIcon(best.icon) + esc(best.name) + '</h3>' +
        '<p>' + esc(best.tagline) + ' It returned <b>' + signed(st.return_pct) + '%</b> on ₹' + money(MO.capital) +
        ' from ' + esc(MO.start) + ' to ' + esc(MO.as_of) + ', against <b>' + signed(bench.return_pct) + '%</b> for the Nifty 50 (' +
        (beat >= 0 ? 'ahead by ' : 'behind by ') + f1(Math.abs(beat)) + ' points). ' +
        'Worst fall in the account: ' + f1(st.max_dd_pct) + '%. Trades: ' + (st.trades || 0) + '. ' +
        'Settings were tuned after testing many combinations on 2025 and 2026, so expect less live. The two-year table below shows the same rule on both years.</p>' +
        '<div class="bstats">' +
          '<div class="bstat"><span>Return this year</span><b class="' + ((st.return_pct||0) >= 0 ? '' : '') + '">' + signed(st.return_pct) + '%</b></div>' +
          '<div class="bstat"><span>Nifty 50, same period</span><b>' + signed(bench.return_pct) + '%</b></div>' +
          '<div class="bstat"><span>Worst fall</span><b>' + f1(st.max_dd_pct) + '%</b></div>' +
          '<div class="bstat"><span>Win rate</span><b>' + (st.win_rate_pct == null ? '—' : Math.round(st.win_rate_pct) + '%') + '</b></div>' +
          '<div class="bstat"><span>Trades</span><b>' + (st.trades || 0) + '</b></div>' +
        '</div></div>';
    }
    function renderTabs(){
      hostTabs.innerHTML = S.map(function(s){
        const st = s.stats || {};
        return '<button class="motab' + (s.id === sel ? ' on' : '') + '" data-mo="' + esc(s.id) + '">' +
          moIcon(s.icon) + '<span>' + esc(s.short) + ' <small>' + signed(st.return_pct) + '%</small></span>' +
          (s.id === best.id ? '<span class="besttag" style="margin-left:2px">best</span>' : '') + '</button>';
      }).join('');
      hostTabs.querySelectorAll('[data-mo]').forEach(b => b.onclick = () => { sel = b.dataset.mo; renderTabs(); renderDetail(); });
    }
    function renderDetail(){
      const s = S.find(x => x.id === sel) || S[0];
      const st = s.stats || {};
      const beat = (st.return_pct || 0) - (bench.return_pct || 0);
      let html = '<div class="mohead"><div><h3>' + moIcon(s.icon) + esc(s.name) +
        (s.id === best.id ? '<span class="besttag">best this year</span>' : '') + '</h3>' +
        '<div class="mtag">' + esc(s.tagline) + '</div></div></div>' +
        '<div class="mochips">' +
          '<span class="mochip">Holding <b>' + s.hold_days + ' trading days</b></span>' +
          '<span class="mochip">Up to <b>' + s.max_positions + '</b> stocks, equal weight</span>' +
          '<span class="mochip">Trailing stop <b>' + f1(s.stop_pct) + '%</b></span>' +
          '<span class="mochip">Recheck every <b>' + s.rebalance_days + ' day' + (s.rebalance_days === 1 ? '' : 's') + '</b></span>' +
          (s.gate_label ? '<span class="mochip">Market filter <b>' + esc(s.gate_label) + '</b> · today ' + (s.gate_open ? '<b class="pos">ON</b>' : '<b class="neg">OFF</b>') + '</span>' : '') +
        '</div>';
      html += '<div class="pfstats">' +
        statBox('₹' + money(MO.capital) + ' became', '₹' + money(st.final_value), 'on ' + esc(st.end || ''), (st.return_pct || 0) >= 0 ? 'pos' : 'neg') +
        statBox('Return', signed(st.return_pct) + '%', 'vs Nifty 50 ' + signed(bench.return_pct) + '% (' + (beat >= 0 ? '+' : '') + f1(beat) + ' pts)', (st.return_pct || 0) >= 0 ? 'pos' : 'neg') +
        statBox('Per year', st.cagr_pct == null ? '—' : signed(st.cagr_pct) + '%', 'annualised, under a year of data', (st.cagr_pct || 0) >= 0 ? 'pos' : 'neg') +
        statBox('Worst fall', f1(st.max_dd_pct) + '%', 'biggest drop from a peak') +
        statBox('Trades', st.trades == null ? '—' : st.trades, 'avg hold ' + (st.avg_hold_days == null ? '—' : f1(st.avg_hold_days)) + ' days') +
        statBox('Win rate', st.win_rate_pct == null ? '—' : Math.round(st.win_rate_pct) + '%', 'avg trade ' + (st.avg_trade_pct == null ? '—' : signed(st.avg_trade_pct) + '%')) +
        statBox('Time invested', st.exposure_pct == null ? '—' : Math.round(st.exposure_pct) + '%', 'share of days with money in stocks') +
        '</div>';
      const curvePts = (s.curve || []).map(p => [p[0], p[1]]);
      const bPts = ((MO.benchmark || {}).curve || []).map(p => [p[0], p[1]]);
      html += lineChart([
        {name:'Rule: ' + s.short, colour:'#0a3a2b', points:curvePts},
        {name:'Nifty 50 buy & hold', colour:'#2f5f9e', points:bPts}
      ], {height:240});
      html += '<h4 style="margin:14px 0 4px;font-size:14px">The rules</h4><ol class="morules">' +
        (s.rules || []).map(r => '<li>' + esc(r) + '</li>').join('') + '</ol>';
      const picks = s.picks || [];
      html += '<h4 style="margin:16px 0 4px;font-size:14px">Today\'s list — latest close ' + esc(MO.as_of) + '</h4>' +
        '<p class="muted" style="font-size:12px;margin:0 0 8px">' + esc(s.note || '') +
        ' Click a row with a price in the Buffett database to open the company page. ' +
        'A stop is the trailing stop level from the latest close (' + f1(s.stop_pct) + '% below the highest close since the buy).</p>';
      html += picks.length
        ? '<div style="overflow-x:auto"><table class="picktable"><tr><th>#</th><th>Symbol</th><th>Company</th><th>Price</th>' +
          '<th>1D</th><th>5D</th><th>1M</th><th>3M</th><th>vs 50DMA</th><th>RSI</th><th>Vol</th><th>Stop</th><th>Hold</th></tr>' +
          picks.map(pickRow).join('') + '</table></div>'
        : '<div class="emptybox">No fresh signal on the latest close for this rule. Wait for the next trigger — forcing a trade when the rule is silent is how momentum systems lose money.</div>';
      html += '<p class="pfnote">Short-term momentum only. No Buffett quality, valuation, owner or governance test is used here. ' +
        'This is research, not investment advice. Position sizes must be small: a momentum rule can lose many trades in a row.</p>';
      hostDetail.innerHTML = html;
    }
    function renderCompare(){
      const rows = S.map(function(s){
        const st = s.stats || {};
        const beat = (st.return_pct || 0) - (bench.return_pct || 0);
        return '<tr><td><b>' + moIcon(s.icon) + esc(s.short) + '</b>' + (s.id === best.id ? '<span class="besttag">best</span>' : '') +
          '<div class="muted" style="font-size:11px;white-space:normal">' + esc(s.name) + '</div></td>' +
          '<td class="' + ((st.return_pct||0) >= 0 ? 'pos' : 'neg') + '"><b>' + signed(st.return_pct) + '%</b></td>' +
          '<td class="' + (beat >= 0 ? 'pos' : 'neg') + '">' + (beat >= 0 ? '+' : '') + f1(beat) + ' pts</td>' +
          '<td>' + (st.cagr_pct == null ? '—' : signed(st.cagr_pct) + '%') + '</td>' +
          '<td>' + f1(st.max_dd_pct) + '%</td>' +
          '<td>' + (st.trades == null ? '—' : st.trades) + '</td>' +
          '<td>' + (st.win_rate_pct == null ? '—' : Math.round(st.win_rate_pct) + '%') + '</td>' +
          '<td>' + (st.avg_trade_pct == null ? '—' : signed(st.avg_trade_pct) + '%') + '</td>' +
          '<td>' + (st.avg_hold_days == null ? '—' : f1(st.avg_hold_days) + 'd') + '</td>' +
          '<td><button class="tab" data-mo2="' + esc(s.id) + '">Show</button></td></tr>';
      }).join('');
      hostCmp.innerHTML = '<tr><th>Rule</th><th>Return</th><th>vs Nifty 50</th><th>Per year</th><th>Worst fall</th>' +
        '<th>Trades</th><th>Win rate</th><th>Avg trade</th><th>Avg hold</th><th></th></tr>' +
        '<tr><td><b><span class="benchdot"></span>Nifty 50 buy &amp; hold</b><div class="muted" style="font-size:11px">same starting ₹' + money(MO.capital) + ', no trades</div></td>' +
        '<td><b>' + signed(bench.return_pct) + '%</b></td><td>—</td><td>—</td><td>' + f1(bench.max_dd_pct) + '%</td>' +
        '<td>1</td><td>—</td><td>—</td><td>—</td><td></td></tr>' + rows;
      hostCmp.querySelectorAll('[data-mo2]').forEach(b => b.onclick = () => {
        sel = b.dataset.mo2; renderTabs(); renderDetail();
        const el = document.getElementById('moDetail');
        if (el && el.scrollIntoView) el.scrollIntoView({behavior:'smooth', block:'nearest'});
      });
    }
    function renderTwoYear(){
      const host = document.getElementById('moTwoYear');
      const noteEl = document.getElementById('moTwoYearNote');
      if (!host) return;
      const ty = MO.two_year || {}, rows = ty.rows || [], win = ty.windows || {};
      if (!rows.length) { host.innerHTML = ''; if (noteEl) noteEl.textContent = ''; return; }
      const w25 = win.y2025 || {}, w26 = win.y2026 || {};
      const cells = function(v, dd, tr){
        return '<td class="' + ((v || 0) >= 0 ? 'pos' : 'neg') + '"><b>' + signed(v) + '%</b></td>' +
          '<td>' + f1(dd) + '%</td>' +
          '<td>' + (tr == null ? '—' : tr) + '</td>';
      };
      host.innerHTML =
        '<tr><th>Rule</th><th>Settings</th><th>2025 return</th><th>2025 worst fall</th><th>2025 trades</th>' +
        '<th>2026 return</th><th>2026 worst fall</th><th>2026 trades</th></tr>' +
        '<tr><td><b><span class="benchdot"></span>Nifty 50 buy &amp; hold</b></td><td>benchmark, no trades</td>' +
        cells(w25.bench_return_pct, w25.bench_max_dd_pct, '—') + cells(w26.bench_return_pct, w26.bench_max_dd_pct, '—') + '</tr>' +
        rows.map(function(r){
          const a = r.y2025 || {}, b = r.y2026 || {};
          return '<tr><td><b>' + moIcon(r.icon) + esc(r.label) + '</b>' + (r.gate === 'n50' ? ' <span class="besttag">market filter</span>' : '') + '</td>' +
            '<td>' + esc(r.settings) + '</td>' + cells(a.return_pct, a.max_dd_pct, a.trades) + cells(b.return_pct, b.max_dd_pct, b.trades) + '</tr>';
        }).join('');
      if (noteEl) noteEl.textContent = ty.note || '';
    }
    hostCav.innerHTML = '<div class="emptybox"><ul class="morules" style="margin:0">' +
      (MO.caveats || []).map(c => '<li>' + esc(c) + '</li>').join('') + '</ul></div>';
    renderBest(); renderTabs(); renderDetail(); renderCompare(); renderTwoYear();
  })();

  // ---- realistic v3 check (next-day entry, costs) ----
  (function(){
    const host = document.getElementById('replayTable');
    const RP = D.replay || {};
    const lede = document.getElementById('replayLede');
    const note = document.getElementById('replayNote');
    if (!host) return;
    const VS = RP.variants || [];
    if (!VS.length) {
      if (lede) lede.textContent = 'This check is not built yet.';
      return;
    }
    const NEW = VS.find(v => v.id === 'next_close_costs') || VS[0];
    const OLD = VS.find(v => v.id === 'same_close_nocost') || {};
    if (lede) lede.textContent = (RP.method || '') +
      ' Exit: +' + f1(RP.exit && RP.exit.tp_pct) + '% target, ' + f1(RP.exit && RP.exit.stop_pct) +
      '% trailing stop, ' + ((RP.exit && RP.exit.max_hold_days) || 18) + '-day cap.';
    const cell = (p, k, kind) => {
      const v = p ? p[k] : null;
      if (v == null || isNaN(v)) return '<span class="muted">—</span>';
      if (kind === 'pct') return (v > 0 ? '+' : '') + f1(v) + '%';
      return f1(v);
    };
    host.innerHTML = '<tr><th>Period</th><th>Calls</th><th>Avg exit (next day + costs)</th>' +
      '<th>Median</th><th>Win rate</th><th>Avg hold</th><th>Worst</th>' +
      '<th>Avg exit (old test)</th><th>Win rate (old)</th></tr>' +
      (RP.periods || []).map(function(name){
        const n = (NEW.periods || {})[name] || {};
        const o = (OLD.periods || {})[name] || {};
        const cls = v => ((v || 0) >= 0 ? 'pos' : 'neg');
        return '<tr><td><b>' + esc(name) + '</b>' + (name === '2024' ? ' <span class="muted" style="font-size:10.5px">not used to tune</span>' : '') + '</td>' +
          '<td>' + (n.calls == null ? '—' : n.calls) + '</td>' +
          '<td class="' + cls(n.avg_pct) + '"><b>' + cell(n, 'avg_pct', 'pct') + '</b></td>' +
          '<td>' + cell(n, 'median_pct', 'pct') + '</td>' +
          '<td>' + (n.win_pct == null ? '—' : f1(n.win_pct) + '%') + '</td>' +
          '<td>' + (n.avg_days == null ? '—' : f1(n.avg_days) + ' d') + '</td>' +
          '<td class="neg">' + cell(n, 'worst_pct', 'pct') + '</td>' +
          '<td>' + cell(o, 'avg_pct', 'pct') + '</td>' +
          '<td>' + (o.win_pct == null ? '—' : f1(o.win_pct) + '%') + '</td></tr>';
      }).join('');
    if (note) note.textContent = (RP.note || '') +
      ' The older 2025-2026 test beside it uses the same close for the signal and the buy, and no costs.';
  })();

  // ---- news ----
  const _newsDatesNode = document.getElementById('newsDates');
  if (_newsDatesNode) _newsDatesNode.textContent = 'Newest headline dated ' + NEWEST_NEWS +
    (NEWS_STALE ? ' (more than a week before this run)' : '') + '. ';
  function newsLI(h){
    const tag = h.tag ? '<span class="tag ' + h.tag + '">' + h.tag + '</span>' : '';
    return '<li><a href="' + esc(h.link) + '" target="_blank" rel="noopener">' + esc(h.title) + '</a>' + tag +
      '<div class="meta">' + esc(h.source||'') + (h.date ? ' · ' + esc(h.date) : '') + '</div></li>';
  }
  document.getElementById('marketNews').innerHTML =
    (N.market||[]).length ? N.market.map(newsLI).join('') : '<li class="muted">No market headlines cached yet.</li>';
  const withNews = Object.keys(N.companies||{}).filter(s => (N.companies[s]||[]).length)
    .sort((a,b) => (ALERT.has(b)?1:0)-(ALERT.has(a)?1:0));
  document.getElementById('companyNews').innerHTML = withNews.length
    ? withNews.slice(0,12).map(s => '<li><a href="#" data-sym="' + esc(s) + '"><b>' + esc(s) + '</b></a>' +
        '<div class="meta">' + esc(headline(s)[0].title) + '</div></li>').join('')
    : '<li class="muted">No company headlines cached yet.</li>';

  // ---- runs ----
  document.getElementById('runsTable').innerHTML =
    '<tr><th>Run</th><th>Scored</th><th>Deep</th><th>Alerts</th><th>Top 5</th><th>Files</th></tr>' +
    (D.runs||[]).slice().reverse().map(r => '<tr><td>' + esc(r.date) + '</td><td>' + (r.scored ?? '—') +
      '</td><td>' + (r.deep ?? '—') + '</td><td>' + (r.alerts ?? 0) + '</td><td>' +
      (r.top||[]).map(t => esc(t[0]) + ' <span class="muted">' + f1(t[1]) + '</span>').join(' · ') +
      '</td><td><a href="reports/' + esc(r.date) + '.html">html</a> · ' +
      '<a href="reports/' + esc(r.date) + '.csv">csv</a></td></tr>').join('');

  // ---- personal watchlist (saved in this browser only) ----
  const WL_KEY = 'wsj_watchlist_v1';
  let WL = {};
  try { WL = JSON.parse(localStorage.getItem(WL_KEY) || '{}') || {}; } catch (err) { WL = {}; }
  function wlSave(){ try { localStorage.setItem(WL_KEY, JSON.stringify(WL)); } catch (err) { } }
  function wlButton(sym){
    const on = !!WL[sym];
    return '<button type="button" class="wlbtn' + (on ? ' on' : '') + '" data-wltoggle="' + esc(sym) + '">' +
      (on ? '★ In my watchlist' : '☆ Add to watchlist') + '</button>';
  }
  function wlDelta(sym){
    const w = WL[sym];
    if (!w) return '';
    const r = bySym.get(sym);
    const now = r ? r.composite : null;
    let txt = 'Saved ' + esc(w.date || '') + ' at score ' + f1(w.score);
    if (now != null && w.score != null) {
      const d = now - w.score;
      txt += ' → now ' + f1(now) + ' (' + (d >= 0 ? '+' : '') + f1(d) + ')';
    }
    return '<span class="muted" style="font-size:11.5px">' + txt + '</span>';
  }
  function toggleWatch(sym){
    const r = bySym.get(sym);
    if (!r) return;
    if (WL[sym]) delete WL[sym];
    else WL[sym] = {score: r.composite, date: D.as_of, added: new Date().toISOString().slice(0, 10)};
    wlSave();
    document.querySelectorAll('[data-wltoggle="' + sym.replace(/"/g, '') + '"]').forEach(function(b){
      const on = !!WL[sym];
      b.classList.toggle('on', on);
      b.textContent = on ? '★ In my watchlist' : '☆ Add to watchlist';
    });
    document.querySelectorAll('.wldelta').forEach(function(el){
      if (el.dataset.sym === sym) el.innerHTML = wlDelta(sym);
    });
    renderWatch();
  }
  function renderWatch(){
    const sec = document.getElementById('wlSec'), body = document.getElementById('wlBody'), cnt = document.getElementById('wlCount');
    if (!sec || !body) return;
    const syms = Object.keys(WL);
    sec.hidden = !syms.length;
    if (cnt) cnt.textContent = syms.length ? syms.length + (syms.length === 1 ? ' name' : ' names') : '';
    if (!syms.length) { body.innerHTML = ''; return; }
    body.innerHTML = syms.map(function(s){
      const w = WL[s] || {}, r = bySym.get(s);
      const now = r ? r.composite : null;
      const d = (now != null && w.score != null) ? now - w.score : null;
      return '<tr data-wlopen="' + esc(s) + '" tabindex="0" style="cursor:pointer">' +
        '<td style="text-align:left"><b>' + esc(s) + '</b>' + (r && r.name ? ' <span class="muted">' + esc(r.name) + '</span>' : '') +
        (isGem(s) ? '' : ' <span class="muted">(not in small/micro)</span>') + '</td>' +
        '<td>' + f1(w.score) + '</td><td>' + esc(w.date || '—') + '</td>' +
        '<td>' + (now == null ? '<span class="muted">not scored now</span>' : f1(now)) + '</td>' +
        '<td class="' + (d == null ? '' : d > 0 ? 'pos' : d < 0 ? 'neg' : 'muted') + '"><b>' +
        (d == null ? '—' : (d > 0 ? '+' : '') + f1(d)) + '</b></td>' +
        '<td><button type="button" class="clrbtn" data-wlremove="' + esc(s) + '">Remove</button></td></tr>';
    }).join('');
  }
  document.addEventListener('click', function(e){
    const t = e.target.closest && e.target.closest('[data-wltoggle]');
    if (t) { e.preventDefault(); toggleWatch(t.dataset.wltoggle); return; }
    const rm = e.target.closest && e.target.closest('[data-wlremove]');
    if (rm) { e.preventDefault(); e.stopPropagation(); toggleWatch(rm.dataset.wlremove); return; }
    const op = e.target.closest && e.target.closest('[data-wlopen]');
    if (op && !e.target.closest('[data-wlremove]')) open(op.dataset.wlopen);
  });
  document.addEventListener('keydown', function(e){
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const op = e.target.closest && e.target.closest('[data-wlopen]');
    if (op && !e.target.closest('[data-wlremove]') && e.target === op) { e.preventDefault(); open(op.dataset.wlopen); }
  });
  renderWatch();

  // ---- what-if valuation calculator ----
  function whatIfValue(eps, g, n, r, t){
    if (!(r > t)) return null;
    let pv = 0, e = eps;
    for (let i = 1; i <= n; i++) { e *= (1 + g / 100); pv += e / Math.pow(1 + r / 100, i); }
    return pv + (e * (1 + t / 100) / ((r - t) / 100)) / Math.pow(1 + r / 100, n);
  }
  function whatIfOut(eps, price, g, n, r, t){
    const v = whatIfValue(eps, g, n, r, t);
    if (v == null || !isFinite(v)) return '<span class="neg">The discount rate must be above the terminal growth rate.</span>';
    const diff = 100 * (v - price) / price;
    const mos = 100 * (v - price) / v;
    return '<b>₹' + money(Math.round(v)) + ' a share</b> · price ₹' + money(Math.round(price)) +
      ' · <b class="' + (diff >= 0 ? 'pos' : 'neg') + '">' + (diff >= 0 ? 'below' : 'above') +
      ' price by ' + f1(Math.abs(diff)) + '%</b> · margin of safety ' + signed(mos) + '%';
  }
  function whatIfDraw(box){
    const eps = Number(box.dataset.eps), price = Number(box.dataset.price);
    const get = k => { const el = box.querySelector('[data-wi="' + k + '"]'); return el ? Number(el.value) : NaN; };
    const g = get('g'), n = Math.max(1, Math.round(get('n'))), r = get('r'), t = get('t');
    const out = box.querySelector('.wiout');
    if (!out || !isFinite(g) || !isFinite(n) || !isFinite(r) || !isFinite(t)) return;
    out.innerHTML = whatIfOut(eps, price, g, n, r, t);
  }
  document.addEventListener('input', function(e){
    const box = e.target.closest && e.target.closest('.wibox');
    if (box) whatIfDraw(box);
  });
  function whatIfHTML(r){
    const x = rsOf(r.symbol).intrinsic || {};
    if (!x.ok || x.eps == null || !x.price) {
      return '<h4>What-if valuation calculator</h4><p class="muted" style="font-size:12.5px">' +
        esc(x.why || 'Needs a positive EPS and P/E for this tool.') + '</p>';
    }
    const g = Math.round((x.g != null ? x.g : 10) * 10) / 10, n = 5, rr = 12, t = 4;
    const inp = (k, lab, val, mn, mx, step) => '<label>' + lab +
      '<input type="number" data-wi="' + k + '" value="' + val + '" min="' + mn + '" max="' + mx +
      '" step="' + step + '" inputmode="decimal"></label>';
    return '<h4>What-if valuation calculator</h4>' +
      '<p class="muted" style="font-size:11.5px;margin:0 0 6px">An earnings-discount model on this company\'s EPS (₹' +
      f2(x.eps) + '). Earnings grow at your rate for N years, then a terminal value at your terminal growth, all discounted at your rate. ' +
      'It assumes earnings equal cash. A rough check, not a full valuation. It changes nothing else on this page.</p>' +
      '<div class="wibox" data-eps="' + x.eps + '" data-price="' + x.price + '">' +
      '<div class="wgrid">' + inp('g', 'Growth % a year', g, -10, 40, 0.5) +
      inp('n', 'Years of growth', n, 1, 15, 1) + inp('r', 'Discount rate %', rr, 6, 30, 0.5) +
      inp('t', 'Terminal growth %', t, 0, 8, 0.5) + '</div>' +
      '<div class="wiout" aria-live="polite">' + whatIfOut(x.eps, x.price, g, n, rr, t) + '</div></div>';
  }

  // ---- drawer ----
  const WHY = {
    quality:'Does the business earn high returns without leverage? ROE, operating margin, debt/equity, liquidity and cash generation.',
    valuation:'What you pay for those returns: P/E, P/B and free-cash-flow yield. Cheapness alone is not enough.',
    growth:'Revenue and earnings trend, weighted low. Growth only adds value when the new capital earns a return.',
    durability:'The multi-year record: average ROCE, worst-year ROE, margin stability, years of positive free cash flow, revenue CAGR.',
    owner:'What management does with the cash it keeps — the one-dollar retained test, return on incremental capital, capex intensity, dilution, owner-earnings yield vs the G-sec.',
    credibility:'Did management deliver what it promised? Estimate beats/misses plus accounting honesty: cash conversion, accruals, receivables vs sales, debt vs revenue, share issuance.',
    governance:'Skin in the game: promoter holding and pledged shares (screener.in).'
  };
  function scoreRows(r){
    return [['quality','Quality',r.quality],['valuation','Valuation',r.valuation],
      ['growth','Growth',r.growth],['durability','Durability',r.durability],
      ['owner','Owner score',r.owner],['credibility','Credibility',r.credibility],
      ['governance','Governance',r.governance]];
  }
  function verdict(r){
    const q = r.quality, v = r.valuation, o = r.owner;
    const biz = q>=75 ? 'a high-quality business' : q>=55 ? 'a decent business' : 'a mediocre business';
    const price = v>=60 ? 'trading cheap' : v>=40 ? 'priced fairly' : 'not cheap';
    const own = o==null ? 'management record not available'
      : o>=60 ? 'management compounds retained cash well' : o>=45 ? 'management mostly earns its keep'
      : 'management earns poorly on the cash it keeps';
    let lens = '';
    const g = r.lens_graham, f = r.lens_franchise;
    if (g!=null && f!=null) {
      if (g - f >= 12) lens = ' Cheap on the 1960s numbers but weaker as a franchise — a value trade, not a compounder.';
      else if (f - g >= 12) lens = ' A franchise the Graham lens would never have bought: you are paying for quality.';
    }
    return esc(biz.charAt(0).toUpperCase()+biz.slice(1) + ', ' + price + '; ' + own + '.' + lens);
  }
  function ownerTests(r){
    const tests = [
      ['One-dollar retained test', r.retained_return, '%', 'Rupees of profit added per ₹100 retained. Buffett wants a rupee of value per rupee kept; under 6% means cash is being kept and wasted.', 6],
      ['Return on new capital', r.incr_roce, '%', 'Return earned on capital added, not the inherited base. A 40% ROCE that falls every year it reinvests is a melting moat.', 12],
      ['Capital intensity', r.capex_intensity, '%', 'Capex as a share of operating cash flow. Asset-light compounders grow without repeated cash calls.', null],
      ['Dilution', r.dilution, '%/yr', 'Change in share count. Buffett judges per-share value, not corporate size.', 0],
      ['Consistent years', r.consistency_years, ' yrs', 'Years with ROE above 15% and positive operating cash flow.', null]
    ];
    const tinyBase = (t, v) => v != null && Math.abs(v) > 100 &&
      (t.indexOf('retained test') >= 0 || t.indexOf('Return on new capital') >= 0);
    return '<table class="runs"><tr><th>Test</th><th>Value</th><th>What it means</th></tr>' +
      tests.map(([t,v,u,why,bar]) => '<tr><td>' + t + '</td><td><b>' +
        (v==null ? '<span class="muted">n/a</span>' : (tinyBase(t,v) ? 'over 100%' : f1(v)+u)) + '</b>' +
        (tinyBase(t,v) ? ' <span class="muted" style="font-size:11px">not meaningful: the base is very small</span>' : '') +
        (bar!=null && v!=null && !tinyBase(t,v) ? ' <span class="muted" style="font-size:11px">bar ' + bar + u + '</span>' : '') +
        '</td><td class="muted" style="font-size:12px">' + why + '</td></tr>').join('') + '</table>';
  }
  function sparkline(sym){
    const h = H[sym] || [];
    if (h.length < 2) return '<div class="muted" style="font-size:12px">First appearance in this screen — no history yet.</div>';
    const w = 460, ht = 54, pad = 4;
    const vals = h.map(x => Number(x[1]));
    const lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
    const span = Math.max(1, hi - lo);
    const pts = vals.map((v,i) => {
      const x = pad + i * (w - 2*pad) / Math.max(1, vals.length-1);
      const y = ht - pad - (v - lo) * (ht - 2*pad) / span;
      return x.toFixed(1) + ',' + y.toFixed(1);
    }).join(' ');
    return '<svg class="spark" width="100%" height="' + ht + '" viewBox="0 0 ' + w + ' ' + ht + '" preserveAspectRatio="none">' +
      '<polyline fill="none" stroke="#0a3a2b" stroke-width="2" points="' + pts + '"/></svg>' +
      '<div class="muted" style="font-size:11.5px">' + esc(h[0][0]) + ' → ' + esc(h[h.length-1][0]) +
      ': ' + f1(h[0][1]) + ' → ' + f1(h[h.length-1][1]) + '</div>';
  }
  function checks(r){
    const out = [
      "Read the latest annual report's MD&A and the auditor's report.",
      'Check the last two concalls for guidance and whether it was met.'
    ];
    const flags = (r.red_flags || []).concat(r.owner_flags || []);
    const seen = new Set();
    flags.forEach(f => {
      const key = f.split(' ').slice(0,2).join(' ');
      if (seen.has(key)) return; seen.add(key);
      if (/receivable/i.test(f)) out.push('Check debtor days and revenue recognition in the annual report — receivables are outrunning sales.');
      else if (/cash conversion|profits not turning/i.test(f)) out.push('Compare cumulative profit with operating cash flow over five years — are the profits real?');
      else if (/accrual/i.test(f)) out.push('Look at accruals and other income: is profit being propped up by non-cash items?');
      else if (/debt/i.test(f)) out.push('Check the debt schedule and interest coverage in the filings.');
      else if (/dilution|share count/i.test(f)) out.push('Ask why the share count is rising — preferential allotment, ESOPs or a QIP?');
      else if (/retained|one-dollar/i.test(f)) out.push('Ask management what return it earned on the cash it kept over the last five years.');
      else if (/new capital/i.test(f)) out.push('Ask what the incremental capital was spent on, and what it now earns.');
      else if (/capex/i.test(f)) out.push('Check the capex plan and how it is funded — internal cash or fresh debt/equity?');
      else if (/missed estimates|inconsistent vs estimates/i.test(f)) out.push('Compare guidance with the last four quarterly results — did management deliver?');
      else if (/yield/i.test(f)) out.push('Compare the owner-earnings yield with the ' + D.risk_free + '% G-sec: is this worth owning over a bond?');
    });
    if (r.promoter_holding != null && r.promoter_holding < 35) out.push('Low promoter holding — check who controls the company and whether the stake is falling.');
    if (r.pledged != null) out.push('Pledged promoter shares — verify the pledge on the exchange filing.');
    out.push('Verify the price, market cap and ratios against the exchange filing before acting.');
    return out;
  }
  function priceChart(t){
    const s = t.spark || [];
    if (s.length < 8) return '';
    const w = 460, ht = 96, pad = 3;
    const vals = s.map(x => Number(x[1]));
    const lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
    const span = Math.max(1e-9, hi - lo);
    const pts = vals.map((v,i) => {
      const x = pad + i * (w - 2*pad) / Math.max(1, vals.length-1);
      const y = ht - pad - (v - lo) * (ht - 2*pad) / span;
      return x.toFixed(1) + ',' + y.toFixed(1);
    }).join(' ');
    return '<svg class="spark" width="100%" height="' + ht + '" viewBox="0 0 ' + w + ' ' + ht +
      '" preserveAspectRatio="none"><polyline fill="none" stroke="#235d8c" stroke-width="2" points="' +
      pts + '"/></svg><div class="muted" style="font-size:11.5px">' + esc(s[0][0]) + ' → ' +
      esc(s[s.length-1][0]) + ' · range ₹' + f2(lo) + '–₹' + f2(hi) + '</div>';
  }
  function analogBlock(t){
    const a = t.analog || {}, f = a.fwd || {};
    if (!a.n) return '<p class="muted" style="font-size:12.5px">No past stretch matched today\'s P/E — ' +
      'the earnings record is too short, or the stock has never traded at this multiple in the history we can see.</p>';
    const band = Math.round((a.band || D.tech_band || 0.15) * 100);
    const rows = [['6 months','6m'],['12 months','12m'],['24 months','24m']]
      .map(([lab,k]) => [lab, f[k]]).filter(x => x[1] && x[1].median != null)
      .map(([lab,x]) => '<tr><td>' + lab + '</td><td><b>' + (x.median>0?'+':'') + f1(x.median) +
        '%</b></td><td>' + Math.round(x.hit*100) + '%</td><td>' + f1(x.worst) + '%</td><td>' +
        f1(x.best) + '%</td><td>' + x.n + '</td></tr>').join('');
    const f12 = f['12m'] || {};
    const summary = f12.median == null ? '' :
      'In every past month this stock traded at a P/E within ' + band + '% of today\'s (' +
      f1(a.lo) + '–' + f1(a.hi) + '), a year later the median was <b>' + signed(f12.median) +
      '%</b>. <b>' + Math.round(f12.hit*100) + '%</b> of those points were higher, the worst was a ' +
      f1(Math.abs(f12.worst)) + '% fall and the best a ' + signed(f12.best) + '% run (' + f12.n + ' cases since ' +
      esc((a.cases[0]||{}).date || '') + ').';
    const cases = (a.cases||[]).slice().reverse().map(c => '<tr><td>' + esc(c.date) + '</td><td>' +
      f1(c.pe) + '</td><td>₹' + f2(c.price) + '</td><td>' +
      (c.ret12==null ? '<span class="muted">—</span>' : signed(c.ret12)+'%') + '</td><td>' +
      (c.ret24==null ? '<span class="muted">—</span>' : signed(c.ret24)+'%') + '</td><td>' +
      (c.dd12==null ? '<span class="muted">—</span>' : f1(c.dd12)+'%') + '</td></tr>').join('');
    return '<p class="verdict" style="margin:10px 0">' + summary + '</p>' +
      '<table class="runs"><tr><th>If you had bought</th><th>Median</th><th>Up</th><th>Worst</th><th>Best</th><th>n</th></tr>' +
      rows + '</table>' +
      '<table class="runs" style="margin-top:10px"><tr><th>Date</th><th>P/E then</th><th>Price then</th><th>+12m</th><th>+24m</th><th>Max fall in 12m</th></tr>' +
      cases + '</table>';
  }
  function techSection(r){
    const t = T[r.symbol];
    if (!t) return '<h4>Price &amp; past scenarios</h4><p class="muted" style="font-size:12.5px">' +
      'No usable daily price history for this name yet.</p>';
    const trip = (a,b,c) => (a==null?'—':signed(a)+'%') + ' · ' + (b==null?'—':signed(b)+'%') +
      ' · ' + (c==null?'—':signed(c)+'%');
    return '<h4>Price &amp; past scenarios</h4>' +
      '<div class="kv">' +
        '<div><span>Last close</span>' + (t.price==null?'—':'₹' + f2(t.price)) + '</div>' +
        '<div><span>50 / 200-day average</span>' + (t.ma50==null?'—':f2(t.ma50)) + ' / ' + (t.ma200==null?'—':f2(t.ma200)) + '</div>' +
        '<div><span>Versus 200-day average</span>' + (t.vs200==null?'—':signed(t.vs200)+'%') + '</div>' +
        '<div><span>RSI (14)</span>' + f1(t.rsi) + '</div>' +
        '<div><span>3m / 1y / 3y return</span>' + trip(t.ret_3m, t.ret_1y, t.ret_3y) + '</div>' +
        '<div><span>Annualised volatility</span>' + (t.vol_1y==null?'—':f1(t.vol_1y)+'%') + '</div>' +
        '<div><span>Below its high</span>' + (t.dd_high==null?'—':f1(t.dd_high)+'%') + '</div>' +
        '<div><span>Timing score</span>' + f1(t.timing) + '</div>' +
      '</div>' +
      '<p class="muted" style="font-size:12.5px">' + esc(t.trend || '') + '. Timing is context only — ' +
      'it never changes the score or the alert.</p>' +
      priceChart(t) + analogBlock(t);
  }
  function fmtVal(key, v){
    if (v == null) return '<span class="muted">not available</span>';
    const u = (XM[key] || [])[1] || '';
    if (u === 'money') return '₹' + money(v/1e7) + ' Cr';
    if (u === 'x') return f2(v) + '×';
    if (u === '% a year') return f2(v) + '% a year';
    if (u === '% of cash flow') return f1(v) + '% of cash flow';
    if (u.indexOf('years') === 0) return f1(v) + ' years';
    if ((key === 'incr_roce' || key === 'retained_return') && Math.abs(v) > 100)
      return 'over 100% <span class="muted" style="font-size:11px">(very small base — not meaningful)</span>';
    if (u === '%') return f1(v) + '%';
    return f1(v) + (u ? ' ' + u : '');
  }
  function explainHTML(r){
    const container = capOf(r.symbol) === 'nifty' ? (N50D.explain || {}) : EX;
    const e = container.rows && container.rows[r.symbol];
    if (!e) return '<h4>How this score was built</h4><p class="muted" style="font-size:12.5px">' +
      'This name has no saved parameter breakdown — it comes from a run before the breakdown existed. ' +
      'The next weekly run writes it.</p>';
    let html = '<h4>How this score was built</h4>' +
      '<p class="muted" style="font-size:12px">Every point is earned against a fixed rule, shown under each ' +
      'parameter. Points add up inside each sub-score; the sub-scores are then blended with the weights at the ' +
      'end. These are the same numbers that decide the rank in the table above.</p>';
    (container.sections || EX.sections || []).forEach(function(s){
      const items = (e.parts && e.parts[s.k]) || [];
      if (!items.length) {
        html += '<div class="bar"><div class="top"><span><b>' + s.title + '</b></span>' +
          '<b class="muted">no data</b></div><div class="hint">' + esc(s.why) +
          ' Multi-year statement data is missing for this name, so this lens is left out of the blend ' +
          'instead of counting as zero.</div></div>';
        return;
      }
      const got = items.reduce((a,i) => a + Number(i[2]||0), 0);
      const max = items.reduce((a,i) => a + Number(i[3]||0), 0);
      const score = (e.scores || {})[s.k];
      html += '<div class="bar"><div class="top"><span><b>' + s.title + '</b> ' +
          '<span class="muted">' + got.toFixed(1) + ' of ' + max + ' points</span></span>' +
          '<b class="' + tone(score) + '">' + f1(score) + '</b></div>' +
        '<div class="ptbar"><i style="width:' + Math.max(0, Math.min(100, max ? 100*got/max : 0)) + '%"></i></div>' +
        '<table class="runs" style="margin-top:6px"><tr><th>Parameter</th><th>This company</th><th>Points</th></tr>' +
        items.map(function(i){
          const meta = XM[i[0]] || [i[0], '', i[3], '', ''];
          return '<tr><td>' + esc(meta[0]) +
            '<div class="muted" style="font-size:11px">' + esc(meta[3] || '') + '</div>' +
            '<div class="muted" style="font-size:11px">' + esc(meta[4] || '') + '</div></td>' +
            '<td><b>' + fmtVal(i[0], i[1]) + '</b></td>' +
            '<td class="' + (i[2] >= i[3] ? 'pos' : (i[2] > 0 ? '' : 'neg')) + '"><b>' +
            f1(i[2]) + '</b> / ' + f1(i[3]) + '</td></tr>';
        }).join('') + '</table></div>';
    });
    const bl = e.blend || {};
    html += '<h4>How the final score is blended</h4><table class="runs"><tr><th>Sub-score</th><th>Weight</th>' +
      '<th>Score</th><th>Contribution</th></tr>' +
      (bl.weights || []).map(function(w){
        return '<tr><td>' + esc(SUBNAME[w[0]] || w[0]) + '</td><td>' + Math.round(w[1]*100) + '%</td><td>' + f1(w[2]) +
          '</td><td>' + (w[2] == null ? '<span class="muted">left out (no data)</span>' : f1(w[1]*w[2])) + '</td></tr>';
      }).join('') + '</table>' +
      '<p class="muted" style="font-size:12px;margin:8px 0">Base blend <b>' + f1(bl.base) + '</b>' +
      (bl.cred != null ? ' → credibility layer (80% blend, 20% credibility ' + f1(bl.cred) + ') <b>' + f1(bl.after_cred) + '</b>' : '') +
      (bl.gov != null ? ' → governance (' + Math.round((bl.gov_weight||0)*100) + '% weight, governance score ' + f1(bl.gov) + ') <b>' + f1(bl.final) + '</b>' : '') +
      '. Weights follow the ' + esc(bl.era || D.lens) + ' lens.</p>';
    html += '<h4>Gates</h4><table class="runs"><tr><th>Gate</th><th>Result</th><th>Detail</th></tr>' +
      (e.gates || []).map(function(g){
        return '<tr><td>' + esc(g[0]) + '</td><td class="' + (g[1] ? 'pos' : 'neg') + '"><b>' +
          (g[1] ? 'passed' : 'failed') + '</b></td><td class="muted" style="font-size:12px">' + esc(g[2]) + '</td></tr>';
      }).join('') + '</table>' +
      '<p class="muted" style="font-size:11.5px;margin:8px 0 0">Ranked #' + (RANK[r.symbol] || '—') + ' of ' +
      (CAPN[capOf(r.symbol)] || 'its group') + ' by this score. ' + (capOf(r.symbol) === 'nifty' ? '' : rankChgText(r.symbol)) +
      'A buy signal also needs a rising 13-week price; ' +
      'the ranking table does not apply that test.</p>';
    return html;
  }
  function labelNote(r){
    const l = rsOf(r.symbol).label;
    if (!l) return '';
    const extra = l.k === 'opportunity' || l.k === 'fair' || l.k === 'watchlist' || l.k === 'investigate'
      ? ' A good business is not the same as a good investment: this label joins the quality score with the price.' : '';
    return '<p class="muted" style="font-size:12px;margin:6px 0 0"><b>' + esc(l.t) + '</b> — ' + esc(l.why) + extra + '</p>';
  }
  function valuationBlock(r){
    const rr = rsOf(r.symbol);
    const x = rr.intrinsic || {};
    const rf = RS.risk_free != null ? RS.risk_free : D.risk_free;
    let h = '<h4>Valuation — intrinsic value range</h4>';
    if (!x.ok) {
      h += '<p class="muted" style="font-size:12.5px">' + esc(x.why || 'No value estimate for this name.') + '</p>';
    } else {
      const lo = Math.min(x.price, x.cons) * 0.88, hi = Math.max(x.price, x.opt) * 1.08;
      const W = 460, H = 92, xAt = v => 14 + (W - 28) * (v - lo) / Math.max(1e-9, hi - lo);
      const col = x.status_k === 'cheap' ? '#0a6a46' : (x.status_k === 'good' ? '#1f7a52' :
        x.status_k === 'fair' ? '#8a6a1c' : '#a5332a');
      const rup = v => '₹' + money(Math.round(v));
      const bandL = xAt(x.cons), bandR = xAt(x.opt), baseX = xAt(x.base), priceX = xAt(x.price);
      const svg = '<svg class="vrange" viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="Intrinsic value range">' +
        '<rect x="14" y="40" width="' + (W - 28) + '" height="10" rx="5" fill="#eef1ee"/>' +
        '<rect x="' + bandL.toFixed(1) + '" y="40" width="' + Math.max(2, bandR - bandL).toFixed(1) + '" height="10" rx="5" fill="#cfe3d8"/>' +
        '<line x1="' + baseX.toFixed(1) + '" y1="34" x2="' + baseX.toFixed(1) + '" y2="56" stroke="#0a3a2b" stroke-width="2"/>' +
        '<line x1="' + priceX.toFixed(1) + '" y1="26" x2="' + priceX.toFixed(1) + '" y2="60" stroke="' + col + '" stroke-width="2.4" stroke-dasharray="3 3"/>' +
        '<circle cx="' + priceX.toFixed(1) + '" cy="45" r="4.2" fill="' + col + '"/>' +
        '<text x="' + bandL.toFixed(1) + '" y="70" font-size="10" fill="#66716c" text-anchor="' + (bandL > 60 ? 'start' : 'middle') + '">Conservative ' + rup(x.cons) + '</text>' +
        '<text x="' + baseX.toFixed(1) + '" y="82" font-size="10.5" fill="#0c1210" font-weight="650" text-anchor="middle">Base ' + rup(x.base) + '</text>' +
        '<text x="' + bandR.toFixed(1) + '" y="70" font-size="10" fill="#66716c" text-anchor="' + (bandR < W - 80 ? 'start' : 'end') + '">Optimistic ' + rup(x.opt) + '</text>' +
        '<text x="' + priceX.toFixed(1) + '" y="20" font-size="10.5" fill="' + col + '" font-weight="650" text-anchor="' + (priceX > W - 60 ? 'end' : 'middle') + '">Price ' + rup(x.price) + '</text>' +
        '</svg>';
      const mosTxt = x.mos == null ? '' : (x.mos >= 0 ? 'Below base value by ' + f1(x.mos) + '%' : 'Above base value by ' + f1(Math.abs(x.mos)) + '%');
      h += '<div class="vbox">' + svg +
        '<div class="vsum"><b style="color:' + col + '">' + esc(x.status) + '</b>' +
        '<span>' + esc(mosTxt) + ' · margin of safety ' + (x.mos == null ? '—' : signed(x.mos) + '%') + '</span></div>' +
        '<div class="muted" style="font-size:11.5px">EPS ₹' + f2(x.eps) + ' · expected growth ' + f1(x.g) + '% · fair P/E ' + f1(x.fair_pe) +
        '×' + (x.bvps != null ? ' · book value ₹' + f2(x.bvps) + ' a share' : '') + '</div></div>';
    }
    const rows = (rr.reasons || []).map(function(x){
      return '<tr><td>' + esc(x[0]) + '</td><td><b>' + esc(x[1]) + '</b></td><td class="muted" style="font-size:12px">' +
        esc(x[2]) + '</td></tr>';
    }).join('');
    h += '<table class="runs"><tr><th>Valuation check</th><th>This company</th><th>What it says</th></tr>' + rows + '</table>' +
      '<p class="muted" style="font-size:11.5px;margin:8px 0 0">Value range method: ' +
      esc((RS.method || {}).fair_pe || 'EPS × a fair P/E (7 + expected earnings growth %, kept between 10x and 30x)') +
      '; ' + esc((RS.method || {}).bands || 'conservative −25%, optimistic +25%') + '. ' +
      esc((RS.method || {}).eps || 'EPS is price / P/E from the latest run.') + ' ' +
      esc((RS.method || {}).caveat || 'A simple model, not a full valuation.') + ' G-sec ' + rf + '%.</p>';
    return h;
  }
  function reliabilityBlock(r){
    const d = (rsOf(r.symbol).reliability) || {};
    if (!d.level) return '';
    const cls = d.level === 'High' ? 'rb-hi' : d.level === 'Medium' ? 'rb-md' : 'rb-lo';
    return '<h4>Data reliability</h4>' +
      '<div class="kv">' +
        '<div><span>Level</span><b><span class="rbadge ' + cls + '">' + esc(d.level) + '</span> ' + d.score + '/100</b></div>' +
        '<div><span>Key fields found</span>' + d.key_fields_found + '%</div>' +
        '<div><span>Missing key fields</span>' + (d.n_missing ? d.n_missing + ' — ' + esc(d.missing.join(', ')) : 'none') + '</div>' +
        '<div><span>Multi-year statements</span>' + (d.deep ? 'available' : 'not available') + '</div>' +
        '<div><span>Financials from run</span>' + fmtDay(d.run_date) + '</div>' +
        '<div><span>Price as of</span>' + fmtDay(d.price_date) + '</div>' +
      '</div>' +
      '<p class="muted" style="font-size:11.5px;margin:8px 0 0">' + esc((d.sources || []).map(function(s){ return s[0] + ': ' + s[1]; }).join(' · ')) + '.</p>';
  }
  function eventsBlock(r){
    const e = EVBY[r.symbol] || {};
    const today = new Date();
    const iso = d => d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
    const t0 = iso(today);
    const rows = [];
    (e.earnings || []).forEach(d => { if (d >= t0) rows.push([d, 'Results (estimated date)']); });
    if (e.ex_div && e.ex_div >= t0) rows.push([e.ex_div, 'Ex-dividend date']);
    if (e.div_date && e.div_date >= t0) rows.push([e.div_date, 'Dividend pay date']);
    rows.sort((a,b) => a[0].localeCompare(b[0]));
    let h = '<h4>Upcoming events</h4>';
    if (!Object.keys(EVBY).length) return h + '<p class="muted" style="font-size:12.5px">No events file yet. Run <code>python -m src.events</code>.</p>';
    if (rows.length) {
      h += '<table class="runs"><tr><th>Date</th><th>Event</th><th>When</th></tr>' + rows.slice(0, 4).map(function(x){
        const days = Math.round((new Date(x[0] + 'T00:00:00') - new Date(t0 + 'T00:00:00')) / 86400000);
        return '<tr><td>' + fmtDay(x[0]) + '</td><td>' + esc(x[1]) + '</td><td>' +
          (days === 0 ? 'today' : days === 1 ? 'tomorrow' : 'in ' + days + ' days') + '</td></tr>';
      }).join('') + '</table>';
    } else {
      h += '<p class="muted" style="font-size:12.5px">No upcoming results or dividend dates in Yahoo\'s calendar for this name.</p>';
    }
    return h + '<p class="muted" style="font-size:11.5px;margin:6px 0 0">Source: ' +
      esc(EV.source || 'Yahoo Finance ticker calendar') + ', fetched ' + fmtWhen(EV.fetched_at) +
      '. Dates are often estimates — check the exchange filing.</p>';
  }
  function askAnswer(kind, sym){
    const r = bySym.get(sym);
    if (!r) return '';
    const rr = rsOf(sym) || {};
    if (kind === 'score') {
      const order = ['quality','growth','valuation','durability','owner'];
      const bits = order.map(k => [k, SUBNAME[k] || k, r[k]]).filter(x => x[2] != null).sort((a,b) => b[2] - a[2]);
      let t = 'Score ' + f1(r.composite) + ' out of 100 (tier ' + tierOf(r.composite) + ').';
      if (bits.length) {
        t += ' Strongest parts: ' + bits.slice(0,2).map(x => x[1].toLowerCase() + ' ' + f1(x[2])).join(' and ') + '.';
        if (bits.length > 2) t += ' Weakest parts: ' + bits.slice(-2).map(x => x[1].toLowerCase() + ' ' + f1(x[2])).join(' and ') + '.';
      }
      if (r.credibility != null) t += ' Credibility ' + f1(r.credibility) + (r.governance != null ? ' and governance ' + f1(r.governance) : '') + ' are blended in after the sub-scores.';
      if (rr.label) t += ' View: ' + rr.label.t + ' — ' + rr.label.why;
      return esc(t);
    }
    if (kind === 'weak') {
      const box = capOf(sym) === 'nifty' ? (N50D.explain || {}) : EX;
      const e = box.rows && box.rows[sym];
      const meta = box.meta || XM;
      const weak = [];
      if (e && e.parts) Object.keys(e.parts).forEach(function(k){
        (e.parts[k] || []).forEach(function(p){ if (p[3] && p[2] < p[3] * 0.5) weak.push(((meta[p[0]] || [p[0]])[0]) + ' (' + f1(p[2]) + ' of ' + p[3] + ')'); });
      });
      const flags = (r.red_flags || []).concat(r.owner_flags || []);
      let t = weak.length ? 'Parameters under half their points: ' + weak.slice(0,6).join(', ') + '.' : 'No parameter scores under half its maximum.';
      if (flags.length) t += ' Flags: ' + flags.slice(0,4).join('; ') + '.';
      if (rr.label && ['investigate','trap','weak'].indexOf(rr.label.k) >= 0) t += ' View: ' + rr.label.t + '.';
      return esc(t);
    }
    if (kind === 'value') {
      const x = rr.intrinsic || {};
      let t = (rr.reasons || []).map(z => z[0] + ': ' + z[1] + ' (' + z[2] + ')').join(' ') || 'No valuation checks saved for this name.';
      if (x.ok) t += ' Value range: conservative ₹' + money(Math.round(x.cons)) + ', base ₹' + money(Math.round(x.base)) +
        ', optimistic ₹' + money(Math.round(x.opt)) + ' against a price of ₹' + money(Math.round(x.price)) + ' — ' + x.status +
        ' (margin of safety ' + signed(x.mos) + '%). A simple model, not a full valuation.';
      return esc(t);
    }
    if (kind === 'data') {
      const d = rr.reliability || {};
      if (!d.level) return 'No reliability data saved for this name.';
      return esc('Data reliability: ' + d.level + ' (' + d.score + '/100). Key fields found: ' + d.key_fields_found + '%. ' +
        (d.n_missing ? 'Missing: ' + d.missing.join(', ') + '. ' : 'No key fields missing. ') +
        (d.deep ? 'Multi-year statements are available. ' : 'No multi-year statements. ') +
        'Financials from the ' + d.run_date + ' run; price as of ' + d.price_date + '.');
    }
    if (kind === 'change') {
      const h = H[sym] || [];
      if (h.length < 2) return 'First appearance in the saved runs — no earlier score to compare.';
      const a = h[h.length-2], b = h[h.length-1], d = b[1] - a[1];
      return esc('Score ' + f1(a[1]) + ' on ' + a[0] + ' → ' + f1(b[1]) + ' on ' + b[0] + ' (' + (d >= 0 ? '+' : '') + f1(d) +
        '). ' + (rankChgText(sym) || '') + ' Saved runs in all: ' + h.length + '.');
    }
    return '';
  }
  function askFree(q, sym){
    const r = bySym.get(sym);
    if (!r) return '';
    q = String(q || '').toLowerCase().trim();
    if (!q) return '<span class="muted">Type a question, for example: is it cheap?</span>';
    const has = (...ws) => ws.some(w => q.indexOf(w) >= 0);
    const n1 = v => (v == null || isNaN(v)) ? '—' : (Math.round(v * 10) / 10).toFixed(1);
    const n2 = v => (v == null || isNaN(v)) ? '—' : (Math.round(v * 100) / 100).toFixed(2);
    const pp = v => v == null ? '—' : n1(v) + '%';
    if (has('change', 'since the last', 'last run', 'moved', 'update')) return askAnswer('change', sym);
    if (has('weak', 'risk', 'problem', 'flag', 'concern', 'red flag', 'bad', 'danger')) {
      let t = askAnswer('weak', sym);
      const rs = risks(sym);
      if (rs.length) t += ' ' + esc('Risk headlines this week: ' + rs.slice(0, 2).map(h => h.title).join('; ') + '.');
      return t;
    }
    if (has('cheap', 'expensive', 'valuation', 'value', 'intrinsic', 'margin of safety', 'price to', 'p/e', 'pe ratio')) return askAnswer('value', sym);
    if (has('reliable', 'missing', 'source', 'data')) return askAnswer('data', sym);
    if (has('debt', 'borrow', 'pledge', 'promoter', 'governance', 'balance sheet')) {
      return esc('Debt/equity ' + n2(r.de) + ', ROE ' + pp(r.roe) + ', average ROCE ' + pp(r.roce_avg) + '. Promoter holding ' +
        (r.promoter_holding == null ? 'not known' : n1(r.promoter_holding) + '%') + '; pledged ' +
        (r.pledged == null ? 'none reported' : n1(r.pledged) + '%') + '. Governance score ' +
        (r.governance == null ? 'not available' : n1(r.governance)) + '. Check the pledge on the exchange filing.');
    }
    if (has('grow', 'sales', 'revenue', 'profit', 'earnings', 'roce', 'roe', 'return on')) {
      return esc('Revenue growth ' + pp(r.rev_g) + ', earnings growth ' + pp(r.earn_g) + ', ROE ' + pp(r.roe) +
        ', average ROCE ' + pp(r.roce_avg) + (r.fcf_yield != null ? ', free-cash-flow yield ' + n1(r.fcf_yield) + '%' : '') + '.');
    }
    if (has('event', 'result', 'earning', 'dividend', 'calendar')) {
      const e = EVBY[sym] || {};
      const iso = d => d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0');
      const t0 = iso(new Date());
      const ev = [];
      (e.earnings || []).forEach(d => { if (d >= t0) ev.push('results around ' + fmtDay(d) + ' (estimate)'); });
      if (e.ex_div && e.ex_div >= t0) ev.push('ex-dividend ' + fmtDay(e.ex_div));
      if (e.div_date && e.div_date >= t0) ev.push('dividend pay date ' + fmtDay(e.div_date));
      return ev.length ? esc('Upcoming: ' + ev.join('; ') + '. Dates from Yahoo Finance, often estimates — check the exchange filing.')
        : 'No upcoming results or dividend dates in Yahoo\'s calendar for this name.';
    }
    if (has('price', 'trend', 'technical', 'rsi', 'chart', 'momentum', 'moving average', '52')) {
      const t = T[sym];
      if (!t) return 'No price history saved for this name.';
      return esc('Last close ₹' + n2(t.price) + ', RSI ' + n1(t.rsi) + ', ' +
        (t.vs200 == null ? '' : (t.vs200 > 0 ? '+' : '') + n1(t.vs200) + '% vs its 200-day average, ') +
        'trend: ' + (t.trend || 'n/a') + (t.dd_high == null ? '' : ', ' + n1(t.dd_high) + '% below its high') +
        '. Technicals never change the score.');
    }
    if (has('label', 'opportunity', 'watchlist', 'trap', 'good business', 'good investment', 'view')) {
      const l = rsOf(sym).label;
      return l ? esc('View: ' + l.t + ' — ' + l.why + ' This label joins the quality score with the price, not just the total score.')
        : 'No View label saved for this name.';
    }
    if (has('score', 'rating', 'rank', 'why did', 'strength', 'strong')) return askAnswer('score', sym);
    return esc('I can answer from this page\'s data on: score, weaknesses and risks, valuation, growth, debt and cash, ' +
      'promoter and governance, events, price trend, View label, data reliability, and what changed since the last run. ' +
      'Try: "Is it cheap?", "What is the debt?", "When are the results?"');
  }
  function runAsk(box, q, sym){
    const out = box.querySelector('.askout');
    if (out) out.innerHTML = askFree(q, sym);
    box.querySelectorAll('[data-ask]').forEach(x => x.classList.remove('on'));
  }
  function askHTML(r){
    const qs = [['score', 'Why did it score ' + f1(r.composite) + '?'], ['weak', 'What are its main weaknesses?'],
      ['value', 'Why is it cheap or expensive?'], ['data', 'How reliable is the data?'], ['change', 'What changed since the last run?']];
    return '<h4>Ask about this company</h4>' +
      '<p class="muted" style="font-size:11.5px;margin:0 0 6px">Answers come only from this page\'s saved data for ' +
      esc(r.symbol) + '. No outside AI service is called.</p>' +
      '<div class="askbox"><div class="askbtns">' + qs.map(q => '<button type="button" class="clrbtn" data-ask="' + q[0] +
        '" data-asksym="' + esc(r.symbol) + '">' + esc(q[1]) + '</button>').join('') + '</div>' +
      '<div class="askfree"><input type="text" data-askinput="' + esc(r.symbol) +
        '" placeholder="Or type a question: is it cheap? what is the debt? when are results?" aria-label="Type a question about this company">' +
        '<button type="button" class="clrbtn" data-askgo="' + esc(r.symbol) + '">Ask</button></div>' +
      '<div class="askout" aria-live="polite"><span class="muted">Pick a question to see the answer from the data.</span></div></div>';
  }
  document.addEventListener('click', function(e){
    const b = e.target.closest && e.target.closest('[data-ask]');
    if (b) {
      const box = b.closest('.askbox');
      if (!box) return;
      box.querySelectorAll('[data-ask]').forEach(x => x.classList.toggle('on', x === b));
      const out = box.querySelector('.askout');
      if (out) out.innerHTML = askAnswer(b.dataset.ask, b.dataset.asksym);
      return;
    }
    const g = e.target.closest && e.target.closest('[data-askgo]');
    if (g) {
      const box = g.closest('.askbox');
      const inp = box && box.querySelector('[data-askinput]');
      if (inp) runAsk(box, inp.value, inp.dataset.askinput);
    }
  });
  document.addEventListener('keydown', function(e){
    if (e.key !== 'Enter') return;
    const inp = e.target.closest && e.target.closest('[data-askinput]');
    if (inp) {
      e.preventDefault();
      const box = inp.closest('.askbox');
      if (box) runAsk(box, inp.value, inp.dataset.askinput);
    }
  });
  function drawerHTML(r, opts){
    opts = opts || {};
    const t = tierOf(r.composite);
    const h = headline(r.symbol);
    const rs = risks(r.symbol);
    const bars = scoreRows(r).map(([k,label,v]) =>
      '<div class="bar" title="' + esc(WHY[k] || '') + '"><div class="top"><span>' + label + '</span><b class="' + tone(v) + '">' + f1(v) + '</b></div>' +
      '<div class="track"><div class="fill" style="width:' + Math.max(0,Math.min(100,v||0)) + '%;background:' + barColour(v) + '"></div></div>' +
      '<div class="hint">' + WHY[k] + '</div></div>').join('');
    const flags = (r.red_flags||[]).concat(r.owner_flags||[]);
    const head = opts.plain ? '' : '<div class="head"><div><div class="sym" style="font-size:11px;letter-spacing:.5px">' +
      esc(r.symbol) + ' · ' + esc(r.industry || '') + '</div><h2>' + esc(r.name || r.symbol) + '</h2></div>' +
      '<div style="display:flex;flex-direction:column;gap:5px;align-items:flex-end;flex:none">' +
      '<button class="close" id="closeDrawer" aria-label="Close">×</button>' +
      '<button class="backlink" id="backDrawer">← all companies</button></div></div>';
    return head +
      '<div class="verdict"><b>Tier ' + t + '</b> · score ' + f1(r.composite) +
      (rsOf(r.symbol).label ? ' · ' + labelPill(r.symbol) : '') + ' — ' + verdict(r) + '</div>' +
      '<div class="wlbar">' + wlButton(r.symbol) + '<span class="wldelta" data-sym="' + esc(r.symbol) + '">' + wlDelta(r.symbol) + '</span></div>' +
      labelNote(r) +
      starNote(r.symbol) +
      '<div class="kv">' +
        '<div><span>Market cap</span>₹' + money(r.mcap_cr) + ' Cr</div>' +
        '<div><span>Price</span>' + (r.price==null?'—':'₹' + f2(r.price)) + '</div>' +
        '<div><span>P/E · P/B</span>' + f1(r.pe) + ' · ' + f2(r.pb) + '</div>' +
        '<div><span>ROE · ROCE</span>' + pct(r.roe) + ' · ' + pct(r.roce_avg) + '</div>' +
        '<div><span>D/E · OPM</span>' + f2(r.de) + ' · ' + pct(r.opm) + '</div>' +
        '<div><span>From 52-week high</span>' + pct(r.drawdown) + '</div>' +
        '<div><span>Promoter holding</span>' + (r.promoter_holding==null?'not known':f1(r.promoter_holding)+'%') + '</div>' +
        '<div><span>Pledged</span>' + (r.pledged==null?'none reported':f1(r.pledged)+'%') + '</div>' +
      '</div>' +
      valuationBlock(r) +
      whatIfHTML(r) +
      reliabilityBlock(r) +
      askHTML(r) +
      explainHTML(r) +
      '<h4>Company quality profile</h4>' + bars +
      '<h4>Lenses</h4>' +
      '<div class="kv"><div><span>Graham (1960s)</span>' + f1(r.lens_graham) + '</div>' +
      '<div><span>Franchise (1980s–90s)</span>' + f1(r.lens_franchise) + '</div>' +
      '<div><span>Modern (ranked on)</span>' + f1(r.composite) + '</div>' +
      '<div><span>Key fields found</span>' + (r.confidence==null?'—':Math.round(r.confidence*100)+'%') + '</div></div>' +
      ((r.missing_fields && r.missing_fields.length) ? '<p class="muted" style="font-size:12px">Key fields missing: ' + esc(r.missing_fields.join(', ')) + '.</p>' : '') +
      ((r.durability == null || r.owner == null || r.credibility == null) ? (function(){ var miss = [r.durability == null ? 'durability' : '', r.owner == null ? 'the owner test' : '', r.credibility == null ? 'credibility' : ''].filter(Boolean); return '<p class="muted" style="font-size:12px">Multi-year statement data is not available for this name, so ' + miss.join(', ') + (miss.length > 1 ? ' are' : ' is') + ' left out of the score blend.</p>'; })() : '') +
      '<h4>Owner-operating tests</h4>' +
      '<p class="muted" style="font-size:12px">The tests Buffett actually applies to retained cash. ' +
      'Value created is measured with earnings growth per rupee retained — the conservative version.</p>' +
      ownerTests(r) +
      '<h4>Score history</h4>' + sparkline(r.symbol) +
      '<h4>Management record</h4>' +
      (flags.length ? '<ul class="flags">' + flags.map(f => '<li>' + esc(f) + '</li>').join('') + '</ul>'
        : '<p class="muted" style="font-size:12.5px">No red flags raised by the credibility or owner layers.</p>') +
      (r.credibility!=null ? '<div class="muted" style="font-size:12px">Credibility score ' + f1(r.credibility) +
        ' (gate ' + D.min_credibility + ') · owner score ' + f1(r.owner) + ' (gate ' + D.min_owner + ')</div>' : '') +
      techSection(r) +
      eventsBlock(r) +
      '<h4>In the news</h4>' +
      (h.length ? '<ul class="newslist">' + h.map(newsLI).join('') + '</ul>'
        : '<p class="muted" style="font-size:12.5px">No headlines cached for this company.</p>') +
      (rs.length ? '<p class="muted" style="font-size:12px">' + rs.length +
        ' risk-tagged headline(s) this week — check them before acting.</p>' : '') +
      '<h4>Before you act</h4><ul class="checks">' + checks(r).map(c => '<li>' + esc(c) + '</li>').join('') + '</ul>';
  }
  const drawer = document.getElementById('drawer');
  const backdrop = document.getElementById('backdrop');
  let drawerReturnFocus = null;
  function open(sym){
    const r = bySym.get(sym);
    if (!r) return;
    drawerReturnFocus = document.activeElement;
    drawer.innerHTML = drawerHTML(r);
    drawer.classList.add('open'); backdrop.classList.add('open');
    drawer.setAttribute('aria-hidden','false');
    const c = document.getElementById('closeDrawer');
    if (c) { c.onclick = close; try { c.focus(); } catch (err) { } }
    const b = document.getElementById('backDrawer');
    if (b) b.onclick = close;
  }
  function close(){
    drawer.classList.remove('open'); backdrop.classList.remove('open');
    drawer.setAttribute('aria-hidden','true');
    if (drawerReturnFocus && drawerReturnFocus.focus) { try { drawerReturnFocus.focus(); } catch (err) { } }
    drawerReturnFocus = null;
  }
  document.addEventListener('click', function(e){
    const el = e.target.closest('[data-sym]');
    if (el) { e.preventDefault(); open(el.dataset.sym); }
  });
  document.addEventListener('keydown', function(e){
    if (e.key === 'Escape') { close(); return; }
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const el = e.target.closest && e.target.closest('[data-sym][tabindex="0"]');
    if (el) { e.preventDefault(); open(el.dataset.sym); }
  });
  backdrop.onclick = close;

  // ============================================================
  // TAB 4: COMPANY REPORT (Warren meter + v3)
  // ============================================================
  (function(){
    const PR = D.predict || {}, V3 = PR.v3_symbols || {};
    const VR = PR.rule || {}, MT = PR.market_today || {};
    const VCL = (((PR.calls || {}).list) || []);
    const MINP = VR.min_price == null ? 20 : VR.min_price;
    const MINT = VR.min_turnover_cr == null ? 5 : VR.min_turnover_cr;
    const TP = VR.tp_pct == null ? 6 : VR.tp_pct;
    const STOP = VR.stop_pct == null ? 18 : VR.stop_pct;
    const CAP = VR.max_hold_days == null ? 18 : VR.max_hold_days;
    const MA = VR.ma_days == null ? 50 : VR.ma_days;
    const BD = VR.breakout_days == null ? 252 : VR.breakout_days;
    const MPD = VR.max_per_day == null ? 1 : VR.max_per_day;
    const input = document.getElementById('repSearch');
    const list = document.getElementById('repList');
    const hits = document.getElementById('repHits');
    const out = document.getElementById('repOut');
    const goBtn = document.getElementById('repGo');
    if (!input || !out) return;
    const IDX = [];
    const seen = new Set();
    Array.from(bySym.values()).forEach(function(r){
      if (seen.has(r.symbol)) return;
      seen.add(r.symbol);
      IDX.push({sym:r.symbol, name:r.name || r.symbol, ind:r.industry || ''});
    });
    Object.keys(V3).forEach(function(s){
      if (seen.has(s)) return;
      seen.add(s);
      IDX.push({sym:s, name:(V3[s] && V3[s].name) || s, ind:''});
    });
    IDX.sort(function(a,b){ return a.sym < b.sym ? -1 : 1; });
    if (list) list.innerHTML = IDX.map(function(c){
      return '<option value="' + esc(c.sym) + '">' + esc(c.name) + '</option>';
    }).join('');
    const repCount = document.getElementById('repCount');
    if (repCount) repCount.textContent = IDX.length + ' companies · latest data ' + esc(PR.as_of || D.as_of || '');
    const repHero = document.getElementById('repHeroStats');
    if (repHero) repHero.innerHTML =
      '<div class="hstat"><b>' + IDX.length + '</b>companies with a report</div>' +
      '<div class="hstat"><b>' + esc(PR.as_of || '—') + '</b>v3 price date</div>' +
      '<div class="hstat"><b>' + esc(D.as_of || '—') + '</b>Buffett run date</div>' +
      '<div class="hstat"><b>' + f1(MINP) + ' / ' + f1(MINT) + '</b>min price (₹) / turnover (₹ Cr)</div>';

    function match(q){
      q = String(q || '').trim().toUpperCase();
      if (!q) return [];
      const exact = [], starts = [], has = [];
      IDX.forEach(function(c){
        const s = c.sym.toUpperCase(), n = c.name.toUpperCase();
        if (s === q || n === q) exact.push(c);
        else if (s.indexOf(q) === 0 || n.indexOf(q) === 0) starts.push(c);
        else if (s.indexOf(q) >= 0 || n.indexOf(q) >= 0) has.push(c);
      });
      return exact.concat(starts, has);
    }
    function openCallOf(sym){
      return VCL.find(function(c){ return c.symbol === sym && c.status === 'open'; });
    }
    const MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    function dmy(iso){
      const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso || ''));
      if (!m) return String(iso || '');
      return parseInt(m[3], 10) + ' ' + MON[parseInt(m[2], 10) - 1] + ' ' + m[1];
    }
    function histNote(snap){
      if (!snap || snap.live !== false) return '';
      const d = dmy(snap.listed || '');
      const nb = snap.bars == null ? 0 : snap.bars;
      if (nb < 60)
        return 'Listed on ' + d + ' — only ' + nb + ' trading days of price data, so the 50-day average and the 52-week high are not available yet.';
      if (nb < BD + 1)
        return 'Listed on ' + d + ' — only ' + nb + ' trading days of price data (v3 reads ' + BD + ' days for the 52-week high), so the 52-week high uses the days since listing. This stock is not in the live v3 pick list.';
      return 'Listed on ' + d + ' — ' + nb + ' trading days of price data, less than the 3-year window v3 reads. This stock is not in the live v3 pick list.';
    }
    function v3Checks(sym, snap){
      const openCall = openCallOf(sym);
      return {
        open: openCall,
        rows: [
          ['Market filter: Nifty 50 above its ' + MA + '-day average', !!MT.gate_open,
            MT.nifty_close == null ? 'Nifty data not available'
              : 'Nifty closed at ' + f2(MT.nifty_close) + ' vs its average of ' + f2(MT.nifty_sma) + ' (' + signed(MT.nifty_vs_ma_pct) + '%).'],
          ['Price at least ₹' + f1(MINP), snap.price != null && snap.price >= MINP,
            snap.price == null ? 'No price data' : 'Close ₹' + f2(snap.price)],
          ['Average daily turnover at least ₹' + f1(MINT) + ' Cr', snap.to != null && snap.to >= MINT,
            snap.to == null ? 'No turnover data' : '20-day average ₹' + f1(snap.to) + ' Cr'],
          ['Close above its 50-day average', snap.vs50 != null && snap.vs50 > 0,
            snap.vs50 == null ? 'No 50-day average yet' : signed(snap.vs50) + '% vs its 50-day average'],
          ['New 52-week high today', !!snap.brk,
            snap.dh == null
              ? (snap.listed ? 'Not enough price history yet: listed on ' + dmy(snap.listed) + ' (' + snap.bars + ' trading days). The 52-week high needs at least 60 days.' : 'No high data')
              : (snap.brk
                ? 'Close is above the highest high of the previous ' + BD + ' trading days.'
                : 'Close is ' + signed(snap.dh) + '% vs the previous 52-week high.')],
          ['No open v3 call on this stock', !openCall,
            openCall ? 'An open call from ' + (openCall.tip_date || '') + ' is still in the log.' : 'No open call in the log.']
        ]
      };
    }
    function topCandidate(){
      let top = null;
      Object.keys(V3).forEach(function(s){
        const x = V3[s];
        if (x.live === false) return;
        if (!x.brk || x.price == null || x.price < MINP || x.to == null || x.to < MINT ||
            x.vs50 == null || x.vs50 <= 0) return;
        if (openCallOf(s)) return;
        if (!top || (x.dh || 0) > (top.dh || 0)) top = {sym:s, dh:x.dh || 0};
      });
      return top;
    }
    function v3Summary(sym, snap){
      const oc = openCallOf(sym);
      if (oc) return {title: 'Open call', text: 'Tip ' + (oc.tip_date || '') + ' at ₹' + f2(oc.entry_price) + ' · now ' + signed(oc.ret_pct) + '% · target ₹' + f2(oc.target_price) + ' · stop ₹' + f2(oc.stop_now != null ? oc.stop_now : oc.initial_sl), tone: (oc.ret_pct || 0) >= 0 ? 'pos' : 'neg'};
      if (!snap) return {title: 'No data', text: 'No v3 price data for this symbol.', tone: ''};
      const cc = v3Checks(sym, snap);
      const failed = cc.rows.filter(function(x){ return !x[1]; });
      if (snap.live === false) {
        return {title: 'Recent listing', tone: '',
          text: 'Listed on ' + dmy(snap.listed || '') + ' (' + snap.bars + ' trading days of price data). ' +
            (failed.length ? 'Fails: ' + failed.map(function(x){ return x[0]; }).join('; ') + '.'
              : 'Meets the v3 price checks, but v3 live picks need at least 252 trading days of price history.')};
      }
      if (!failed.length) {
        const top = topCandidate();
        if (top && top.sym !== sym) return {title: 'Qualifies today', text: 'Meets every v3 entry check, but ' + top.sym + ' closed higher above its old 52-week high.', tone: 'pos'};
        return {title: 'v3 setup today', text: 'Meets every v3 entry check at the latest close.', tone: 'pos'};
      }
      return {title: 'No setup today', text: 'Fails: ' + failed.map(function(x){ return x[0]; }).join('; ') + '.', tone: 'neg'};
    }
    function v3Section(sym){
      const snap = V3[sym];
      const hnote = histNote(snap);
      let h = '<div class="repblock"><h3>v3 momentum check — 52-week breakout with market filter (price momentum, not Buffett)' +
        (hnote ? ' <span class="muted" style="font-weight:400">(' + esc(hnote) + ')</span>' : '') + '</h3>';
      if (!snap) {
        return h + '<p class="muted" style="font-size:12.5px">No v3 price data for this symbol on ' +
          esc(PR.as_of || 'the latest close') + '. v3 reads only stocks in the daily price cache.</p></div>';
      }
      const cc = v3Checks(sym, snap);
      const oc = cc.open;
      const passed = cc.rows.every(function(x){ return x[1]; });
      let status, tone_cls = '';
      if (oc) {
        status = 'Open v3 call from ' + (oc.tip_date || '') + ': entry ₹' + f2(oc.entry_price) +
          ', target ₹' + f2(oc.target_price) + ', stop now ₹' + f2(oc.stop_now != null ? oc.stop_now : oc.initial_sl) +
          ', return so far ' + signed(oc.ret_pct) + '% (' + (oc.days == null ? 0 : oc.days) + ' days).';
        tone_cls = (oc.ret_pct || 0) >= 0 ? 'pos' : 'neg';
      } else if (snap.live === false) {
        const fails = cc.rows.filter(function(x){ return !x[1]; }).map(function(x){ return x[0]; });
        status = (fails.length ? 'Not a v3 call today. Fails: ' + fails.join('; ') + '. ' : 'Meets the v3 price checks. ') +
          'v3 live picks need at least 252 trading days of price history, so ' + sym + ' (listed ' + dmy(snap.listed || '') +
          ', ' + snap.bars + ' trading days) cannot get a v3 call yet.';
        tone_cls = fails.length ? 'neg' : '';
      } else if (passed) {
        const top = topCandidate();
        if (top && top.sym !== sym) {
          status = 'Meets every v3 entry check, but v3 issues ' + MPD + ' call a day. ' + top.sym +
            ' closed higher above its old 52-week high (' + signed(top.dh) + '%).';
        } else {
          status = 'Meets every v3 entry check at the latest close. It closed the furthest above its old 52-week high among today\'s qualifying stocks.';
          tone_cls = 'pos';
        }
      } else {
        const fails = cc.rows.filter(function(x){ return !x[1]; }).map(function(x){ return x[0]; });
        status = 'Not a v3 call today. Fails: ' + fails.join('; ') + '.';
        tone_cls = 'neg';
      }
      h += '<div class="verdict"><b>v3 today:</b> <span class="' + tone_cls + '">' + esc(status) + '</span></div>';
      if (snap.price != null) {
        h += '<div class="kv">' +
          '<div><span>Last close (' + esc(PR.as_of || '') + ')</span>₹' + f2(snap.price) + '</div>' +
          '<div><span>Vs 50-day average</span>' + (snap.vs50 == null ? '—' : signed(snap.vs50) + '%') + '</div>' +
          '<div><span>Vs 200-day average</span>' + (snap.vs200 == null ? '—' : signed(snap.vs200) + '%') + '</div>' +
          '<div><span>Vs previous 52-week high</span>' + (snap.dh == null ? '—' : signed(snap.dh) + '%') + '</div>' +
          '<div><span>RSI (14)</span>' + (snap.rsi == null ? '—' : f1(snap.rsi)) + '</div>' +
          '<div><span>20-day average turnover</span>₹' + f1(snap.to) + ' Cr</div>' +
          '<div><span>5D / 1M / 3M return</span>' + signed(snap.r5) + '% · ' + signed(snap.r21) + '% · ' + signed(snap.r63) + '%</div>' +
          '<div><span>Target / stop at this close</span>₹' + f2(snap.price * (1 + TP / 100)) + ' / ₹' + f2(snap.price * (1 - STOP / 100)) + '</div>' +
          '</div>';
      }
      h += '<table class="runs"><tr><th>v3 rule check</th><th>Result</th><th>Detail</th></tr>' +
        cc.rows.map(function(x){
          return '<tr><td>' + esc(x[0]) + '</td><td class="' + (x[1] ? 'pos' : 'neg') + '"><b>' +
            (x[1] ? 'passed' : 'failed') + '</b></td><td class="muted" style="font-size:12px">' + esc(x[2]) + '</td></tr>';
        }).join('') + '</table>';
      h += '<h4 style="margin-top:16px">v3 calls for ' + esc(sym) + ' in the log</h4>';
      const mine = VCL.filter(function(c){ return c.symbol === sym; });
      if (mine.length) {
        h += '<table class="runs"><tr><th>Tip date</th><th>Entry ₹</th><th>Target ₹</th><th>Stop / exit ₹</th><th>Return</th><th>Days</th><th>Status</th></tr>' +
          mine.slice(0, 12).map(function(c){
            const stopPx = c.status === 'open' ? (c.stop_now != null ? c.stop_now : c.initial_sl) : c.exit_price;
            const st = c.status === 'open' ? '<span class="cstatus open">Open</span>'
              : '<span class="cstatus ' + (/stop/i.test(c.exit_reason || '') ? 'stop' : 'cap') + '">' + esc(c.exit_reason || 'Closed') + '</span>';
            return '<tr><td>' + esc(c.tip_date || '') + '</td><td>₹' + f2(c.entry_price) + '</td>' +
              '<td>₹' + f2(c.target_price) + '</td><td>₹' + f2(stopPx) + '</td>' +
              '<td class="' + ((c.ret_pct || 0) >= 0 ? 'pos' : 'neg') + '"><b>' + signed(c.ret_pct) + '%</b></td>' +
              '<td>' + (c.days == null ? '—' : c.days) + '</td><td>' + st + '</td></tr>';
          }).join('') + '</table>';
      } else {
        h += '<p class="muted" style="font-size:12.5px">This stock has no v3 call in the log.</p>';
      }
      h += '<p class="muted" style="font-size:11.5px;margin:8px 0 0">' +
        'v3 is a daily price-momentum rule: a new 52-week high, above its 50-day average, and the Nifty 50 above its 50-day average. ' +
        'Entry at the close, +' + f1(TP) + '% target, ' + f1(STOP) + '% trailing stop from the highest close since entry, ' + CAP + '-day cap. ' +
        'It reads prices, volume and the Nifty 50 only. Research only, not investment advice.</p></div>';
      return h;
    }
    function reportHTML(sym){
      const r = bySym.get(sym);
      const snap = V3[sym];
      const nm = r ? (r.name || sym) : ((snap && snap.name) || sym);
      const ind = r ? (r.industry || '') : '';
      const vs = v3Summary(sym, snap);
      let h = '<div class="head" style="display:block"><div><div class="sym" style="font-size:11px;letter-spacing:.5px">' +
        esc(sym) + (ind ? ' · ' + esc(ind) : '') + '</div><h2>' + esc(nm) + '</h2></div></div>';
      h += '<div class="repsum">' +
        '<div><span>Warren meter — Buffett score</span><b>' + (r ? f1(r.composite) : '—') + '</b><i>' +
        (r ? ('Tier ' + tierOf(r.composite) + ' · ' + verdict(r)) : 'No Buffett score in the latest weekly run.') + '</i></div>' +
        '<div><span>v3 momentum signal</span><b class="' + vs.tone + '">' + esc(vs.title) + '</b><i>' + esc(vs.text) + '</i></div>' +
        '</div>';
      if (r) {
        h += '<div class="repblock"><h3>Warren meter — Buffett score breakdown (this week\'s run, ' + esc(D.as_of || '') + ')</h3>' +
          drawerHTML(r, {plain:true}) + '</div>';
      } else {
        h += '<div class="repblock"><h3>Warren meter — Buffett score</h3><p class="muted" style="font-size:12.5px">' +
          'This symbol is not in the latest weekly Buffett run. Only ranked companies have a Buffett score.</p></div>';
      }
      h += v3Section(sym);
      return h;
    }
    function showReport(sym, push){
      const r = bySym.get(sym), snap = V3[sym];
      if (!r && !snap) {
        out.innerHTML = '<div class="emptybox" style="margin-top:14px">No company found for <b>' + esc(sym) +
          '</b>. Check the NSE symbol, or try part of the company name.</div>';
        return;
      }
      out.innerHTML = '<div class="repcard">' + reportHTML(sym) + '</div>';
      input.value = sym;
      if (push) { try { history.replaceState(null, '', '#report/' + sym); } catch (err) { } }
    }
    function lookup(q){
      const ms = match(q);
      if (!ms.length) {
        hits.innerHTML = '';
        out.innerHTML = '<div class="emptybox" style="margin-top:14px">No match for <b>' + esc(String(q || '')) +
          '</b>. Type an NSE symbol (for example LAURUSLABS) or part of a company name.</div>';
        return;
      }
      if (ms.length > 1) {
        hits.innerHTML = '<span class="muted" style="font-size:12px">' + ms.length + ' matches — pick one:</span>' +
          ms.slice(0, 12).map(function(c){
            return '<button class="rephit" type="button" data-rep="' + esc(c.sym) + '"><b>' + esc(c.sym) + '</b> ' + esc(c.name) + '</button>';
          }).join('');
      } else {
        hits.innerHTML = '';
      }
      showReport(ms[0].sym, true);
    }
    if (goBtn) goBtn.onclick = function(){ lookup(input.value); };
    input.addEventListener('keydown', function(e){
      if (e.key === 'Enter') { e.preventDefault(); lookup(input.value); }
    });
    hits.addEventListener('click', function(e){
      const b = e.target.closest('[data-rep]');
      if (!b) return;
      hits.innerHTML = '';
      showReport(b.dataset.rep, true);
    });
    window.__wsjOpenReport = function(sym){
      const s = String(sym || '').trim().toUpperCase();
      if (!s) return;
      showTab('report', true);
      input.value = s;
      lookup(s);
      const pane = document.getElementById('pane-report');
      if (pane && pane.scrollIntoView) pane.scrollIntoView({block:'start'});
      try { input.focus({preventScroll:true}); input.select(); } catch (err) { }
    };
    const h0 = decodeURIComponent((location.hash || '').slice(1));
    if (/^report\//i.test(h0)) {
      const s = h0.split('/')[1].toUpperCase();
      input.value = s;
      lookup(s);
    }
  })();

  // global company search in the header
  (function(){
    const inp = document.getElementById('siteSearch');
    const dl = document.getElementById('siteSearchList');
    const btn = document.getElementById('siteSearchBtn');
    if (!inp) return;
    const seen = {};
    const opts = [];
    bySym.forEach(function(r){
      if (!r || !r.symbol || seen[r.symbol]) return;
      seen[r.symbol] = 1;
      opts.push({s: r.symbol, n: r.name || r.symbol});
    });
    dl.innerHTML = opts.sort(function(a,b){ return a.s.localeCompare(b.s); }).map(function(o){
      return '<option value="' + esc(o.s) + '">' + esc(o.n) + '</option>';
    }).join('');
    function go(){
      const q = (inp.value || '').trim();
      if (!q) return;
      if (typeof window.__wsjOpenReport === 'function') window.__wsjOpenReport(q);
    }
    btn.onclick = go;
    inp.addEventListener('keydown', function(e){ if (e.key === 'Enter') { e.preventDefault(); go(); } });
  })();

  // initial tab from hash; a company symbol hash still opens the drawer
  const hash = decodeURIComponent((location.hash || '').slice(1)).toLowerCase();
  const tabHash = hash.split('/')[0];
  if (tabHash === 'gems' || tabHash === 'large' || tabHash === 'scalp' || tabHash === 'report') {
    showTab(tabHash, false);
  } else {
    showTab('gems', false);
    if (hash) {
      const s = hash.toUpperCase();
      if (bySym.has(s)) open(s);
    }
  }
})();
</script>
</body></html>
"""
