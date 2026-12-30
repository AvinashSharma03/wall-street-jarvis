# Buffett-Style Indian Small/Micro-Cap Finder

A weekly, automated screener that scores **every** NSE small-cap and micro-cap
(Nifty Smallcap 250 + Nifty Microcap 250 = ~500 companies) against Warren
Buffett's decision parameters, and **notifies you when a quality business is
trading at an interesting valuation**.

Research tool only — **not investment advice**. Verify with a SEBI-registered
adviser before acting.

---

## What it does each week

1. **Universe** — loads NSE Smallcap 250 + Microcap 250 + Midcap 150 constituent
   CSVs (`data/nifty_smallcap250.csv`, `data/nifty_microcap250.csv`,
   `data/nifty_midcap150.csv`). Add your own symbols to
   `data/extra_universe.csv`, one per line: `SYMBOL` or
   `SYMBOL,Company Name,Industry` (for example `RIR,RIR Power Electronics Limited,Electrical Equipment`).
   Both exchanges are used: NSE (`.NS`) is the first source. When NSE history
   is missing or too short for the price window, the framework also reads BSE
   (`.BO`) and merges the dates; NSE wins on shared dates. This applies to
   daily prices, fundamentals snapshots, deep statements, technical history,
   monthly returns and portfolio prices.
2. **Stage 1 (fast)** — pulls one fundamentals snapshot per ticker (market cap,
   ROE, ROA, debt/equity, operating margin, revenue/earnings growth, P/E, P/B,
   FCF, 52-week range) via Yahoo Finance, cached per day.
3. **Buffett scoring** — builds four sub-scores in the spirit of Buffett's
   tenets (quality 50%, valuation 30%, growth 20%, plus a multi-year
   durability bonus):
   - **Quality**: high ROE (>15%), high operating margin, low debt (D/E <0.5),
     positive free cash flow, liquidity.
   - **Growth**: revenue and earnings trend.
   - **Valuation**: low P/E, low P/B, high free-cash-flow yield (margin of safety).
   - **Durability** (deep stage): multi-year ROCE, ROE floor, margin stability,
     FCF-positive years, revenue CAGR — the "consistency" Buffett demands.
4. **Stage 2 (deep)** — for the top ~60 names, pulls annual statements to
   compute ROCE, ROE history, margin strength and FCF history.
5. **Alerts** — flags a name when it is **both** high quality **and** cheap
   (quality ≥ 55, valuation ≥ 55, composite ≥ 70), or a high-quality name
   ≥ 25% below its 52-week high, or a *wonderful business at a fair price*
   (quality ≥ 75, owner score ≥ 60, valuation ≥ 40). A 21-day cooldown prevents
   weekly spam, and a **punch card** caps each run at the 12 highest-conviction
   names, tagged **tier A / B / C / D** (D = score below `CONVICTION_D`, very weak).
6. **Outputs** — ranked CSV + HTML report in `reports/YYYY-MM-DD/`, a
   **weekly web dashboard** in `site/index.html`, and optional email / Telegram
   notifications (which now include each alert's latest headline).

## Management-credibility layer (promise vs delivery)

Before a name can ever be alerted, it must pass a **credibility** check that
back-traces management's record against reality:

- **Promise vs delivery** — did reported EPS meet/beat expectations over recent
  quarters (beat rate, average surprise, worst miss)?
- **Accounting honesty** — cumulative CFO ÷ net income (do profits turn into
  cash?), accruals ratio, receivables growing faster than sales (aggressive
  revenue recognition), share-count dilution, debt rising faster than revenue,
  and operating-margin volatility.

The result is a 0–100 **credibility score** plus a list of **red flags**. It is
blended into the final score (20% weight) and acts as a **hard gate**: any name
below `ALERT_MIN_CREDIBILITY` (default 50) is never alerted, however cheap it
looks. This is Buffett's *candour* and *rational-management* tenet made
mechanical. (It cannot read a chairman's letter — it uses estimate surprises and
financial statements as the objective proxy.)

## Governance enrichment (screener.in)

After the deep/credibility stage, the shortlist is enriched from **screener.in**:

- **Promoter holding %** — owners should have real skin in the game.
- **Pledged %** — a pledge signals financial stress or low confidence; only
  applied when screener actually reports it (it shows pledged only if > 0).

A 0–100 `governance` score is computed and blended into the final score
(`GOV_WEIGHT`, default 10%). It also acts as a **gate**: names below
`MIN_PROMOTER_HOLDING` (default 20%) or above `PLEDGE_MAX` (default 5%) are not
alerted (when the data is known; unknown is not penalised). Toggle with
`ENABLE_GOVERNANCE` in `config.py`. Results are cached per day in
`cache/governance_YYYY-MM-DD.json`.

## Owner-operating layer (the one-dollar test and friends)

Ratios tell you what a business *is*; this layer asks what management *does*
with the cash it keeps. It is the mechanical version of the rule Buffett has
repeated since the 1984 letter: **every rupee retained must earn its keep.**

- **One-dollar retained test** — rupees of net income added per 100 rupees
  retained over up to 5 years (`(NI now − NI then) ÷ Σ(NI − dividends)`).
  Under 6% means the company is keeping cash and shrinking the return on it.
- **Incremental ROCE** — return earned on capital *added*, not on the inherited
  base. A 40% ROCE that falls every year it reinvests is a melting moat.
- **Capital intensity** — capex as a % of operating cash flow. Asset-light
  compounders do not need repeated cash calls to grow.
- **Consistency** — years with ROE ≥ 15% **and** positive operating cash flow.
- **Dilution / buybacks** — change in share count. Buffett judges per-share
  value, not corporate size.
- **Opportunity cost** — owner-earnings (FCF) yield against the Indian 10-year
  G-sec (`RISK_FREE_RATE`, default 6.5%). This is his later-years habit of
  asking what the alternative pays before calling something cheap.

Output: a 0–100 **owner score** plus **owner flags**. It carries the `owner`
weight in the era profile (15% in `modern`) and is a **hard gate**: below
`ALERT_MIN_OWNER` (default 45) a name is never alerted — capital destruction is
not a valuation opportunity.

## Buffett's lens changes with time

His criteria are stable; his *weights* are not. `BUFFETT_ERA` (or `--era`) picks
which lens the composite uses, and every report shows the same company under
the early and middle lens side by side (`Graham lens`, `Franchise lens`):

| Era | Years | What he optimised | quality / growth / valuation / durability / owner |
|---|---|---|---|
| `graham` | 1957–1971 | statistical cheapness, asset backing, workouts | 0.25 / 0.08 / 0.47 / 0.12 / 0.08 |
| `franchise` | 1972–1999 | paying up for a moat and pricing power | 0.45 / 0.18 / 0.15 / 0.12 / 0.10 |
| `modern` (default) | 2000–2026 | wonderful business at a fair price, vs the risk-free alternative | 0.36 / 0.14 / 0.22 / 0.13 / 0.15 |

A name that scores well under `graham` but badly under `franchise` is a cheap
business, not a compounding one; the reverse is a great business you are paying
for. Seeing both is more honest than one blended number.

## Setup (one time)

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env      # then edit .env with your email/telegram details
```

Get the index lists (already included, but to refresh):

```bash
curl -L -A "Mozilla/5.0" -o data/nifty_smallcap250.csv https://nsearchives.nseindia.com/content/indices/ind_niftysmallcap250list.csv
curl -L -A "Mozilla/5.0" -o data/nifty_microcap250.csv https://nsearchives.nseindia.com/content/indices/ind_niftymicrocap250_list.csv
```

## Run

```bash
.venv\Scripts\python -m src.main                 # full weekly run
.venv\Scripts\python -m src.main --limit 20      # quick test on 20 names
.venv\Scripts\python -m src.main --no-deep       # skip multi-year stage
.venv\Scripts\python -m src.main --dry-run       # no notifications
.venv\Scripts\python -m src.main --refresh       # ignore today's cache
.venv\Scripts\python -m src.main --era graham    # score with his 1960s lens
.venv\Scripts\python -m src.main --era franchise # ...or his 1980s-90s lens
```

A full 500-name run takes roughly 8–15 minutes (rate-limited), less on a
same-day re-run thanks to caching.

## Weekly web dashboard (`site/index.html`)

The page has three things a reader needs:

1. **Latest rankings**, one table per index — Nifty Midcap 150, Smallcap 250 and
   Microcap 250 — ranked by Buffett score inside that group, with the rank number.
   Tabs switch between the groups; every column sorts.
2. **A per-company breakdown** in the drawer. The weekly run writes
   `reports/<date>/explain.json` with, for every company, each parameter's value,
   the points it earned out of its maximum, the rule that gave those points, the
   blend arithmetic (sub-scores, weights, credibility and governance steps) and a
   pass/fail line for every gate. The page reads that file, so the explanation and
   the ranking can never drift apart.
3. **Weekly refresh**: the run appends to `reports/`, rebuilds this page, and the
   Scheduled Task (`register_task.ps1`, Friday 16:00) does that automatically.

The rankings table also shows **rank moves** against the run about a week, a month
and a year ago (`▲N` up, `▼N` down, `—` unchanged, `new` not scored then, `·` no
run that old yet), computed inside each company's own cap group from the ranks
stored in every `reports/<date>/report.csv`.

A gold **★** marks a *consistent ranker*: a name that stays near the top of its
group week after week and month after month. `site._consistency` tests the runs
kept in the last 90 days — scored in at least 4 runs and in at least 75% of the
runs in that window, in the top tenth of its group (or its top 10 names) in at
least 75% of those runs, and never outside the top quarter of its group. The star
is shown in the rankings table (sortable ★ column), the alert cards, the company
drawer and the weekly report's top-10 and alert tables. Hover it for the exact
ranks and dates. It is a record of consistency, not a buy signal, and it does not
change the score.

### One-page weekly report (`site/weekly.html`)

`src/weekly_report.py` writes a second, shorter page that the same run rebuilds.
Pick a week at the top right and it shows: what the week's ₹10,000 did (buys,
sells on the trailing stop, cash after the week), that week's alerts with the
trigger reason, the top 10 ranked names in each cap group, and the paper
portfolio's current book. For the latest week, company names link to
`index.html#SYMBOL` (the full breakdown on the rankings page). For an older
week they link to `reports/<date>.html#SYMBOL`, the saved report of that week,
so the score, ratios and data shown are the ones from that date. The paper
portfolio's current book always links to the latest breakdown.

## Weekly web dashboard (`site/index.html`)

Every run rebuilds one self-contained HTML page — no server, no database, no
build step — from everything in `reports/`. Open it in a browser, or upload the
`site/` folder to GitHub Pages (the live site) or any static host, and it
becomes a bookmarkable weekly screen.

The page has four parts:

- **This week's research alerts** — one card per name that passed the hard filters and at least one alert rule, with the
  tier, the trigger reason, the key scores and any risk-tagged headline.
- **Market context** — Nifty/Smallcap/RBI/rupee headlines for the week, plus the
  headlines around each name on the screen. Red tags (`probe`, `downgrade`,
  `pledge`, `raid` …) are a reason to look before buying — headlines are context
  for a human and **never move a score on their own**.
- **The full screen** — searchable, sortable table of every scored company.
  Click a row for a drawer that explains each score in plain English, shows   the owner-operating tests, the credibility/owner flags, both historical lenses,
  a price chart and the past-scenario study, that company's score history, its
  headlines, and a "before you act" checklist built from its own flags.
- **Run history** — every past run with its top names, plus links to the raw CSV
  and HTML.

Rebuild it without running the screen again (e.g. after tweaking a threshold):

```bash
.venv\Scripts\python -m src.site
```

The weekly Task Scheduler job calls `src.main`, which calls `src.site`, so the
dashboard is always the latest run. Turn it off with `BUILD_SITE = False`, and
the news fetch with `ENABLE_NEWS = False`, in `config.py`. Headlines come from
Google News RSS (India edition), cached for `NEWS_CACHE_HOURS` (12), for the
alert names plus the top `NEWS_SYMBOLS` (20) ranked names; company headlines
older than `NEWS_COMPANY_DAYS` (120) and market headlines older than
`NEWS_MARKET_DAYS` (14) are ignored, as are SEO "share price today" pages.

## Research layer on the site (labels, value range, reliability, sectors)

`src/research.py` runs at build time (`python -m src.site`) on the latest run
and adds the following to the page payload. None of it changes a score, an
alert or the v3/v4 rules.

- **Good business vs good investment** — a `View` label joins quality with
  valuation: quality ≥ 65 + valuation ≥ 55 = Potential opportunity; quality ≥ 65
  + valuation ≥ 40 = Good business, fair price; quality ≥ 65 + valuation < 40 =
  Watchlist; quality ≥ 65 with falling revenue, falling earnings or durability
  below 40 = Needs investigation; quality < 50 + valuation ≥ 55 = Potential
  value trap; quality 50–65 + valuation ≥ 55 = Decent business, cheap price;
  otherwise Average or Weak business. Shown on cards, in the ranking table and
  in the drawer.
- **Intrinsic value range** — EPS = price ÷ P/E. Fair P/E = 7 + expected
  earnings growth (%), kept between 10x and 30x. Base value = EPS × fair P/E;
  conservative = base −25%; optimistic = base +25%. Margin of safety = (base −
  price) ÷ base. The drawer shows the three values on a range bar with the
  current price and the margin of safety. This is a simple model: one growth
  number and one multiple, no forecast of the future. It is blank for loss-making
  names or when no growth figure exists, and it never changes a score.
- **Valuation reasons** — P/E against the median P/E of its industry in the
  same run; P/E against its own monthly P/E record (percentile, 0 = cheapest
  seen); earnings yield (1 ÷ P/E) against the 6.5% G-sec; free-cash-flow yield
  against the G-sec.
- **Data reliability** — a 0–100 score from key fields found (70%), multi-year
  statements (15%), credibility data (10%) and promoter data (5%). High = key
  fields ≥ 90% plus multi-year statements and credibility; Medium = ≥ 75% key
  fields, or ≥ 60% with multi-year statements; Low = the rest. The drawer lists
  the level, the missing key fields, the run date of the financials, the price
  date and the source of each input.
- **Sector scorecard** — industries with at least three scored names in the
  run, sorted by median Buffett score, with median quality, median valuation,
  share of names with valuation ≥ 55 and the best-scoring name.
- **Score trend** — the small line next to a score is its history across the
  runs kept in `reports/`; the drawer has the full score history.

### On-page tools

- **What-if valuation calculator** (in the company drawer) — change growth
  (% a year), years of growth, discount rate and terminal growth to see a value
  per share from a simple earnings-discount model: EPS grows at your rate for N
  years, then a terminal value, all discounted. It assumes earnings equal cash.
  It is a rough check, changes nothing else on the page, and is blank when EPS
  or P/E is missing.
- **My watchlist** — save a name from its drawer with "Add to watchlist". The
  list lives in this browser only (`localStorage`, key `wsj_watchlist_v1`), keeps
  the score and date saved when you added each name, and shows the score now
  and the change. It appears above the small & micro ranking. Nothing is sent
  anywhere and there are no alerts.
- **Ask about this company** (drawer) — five fixed questions, plus a text box
  for your own question ("is it cheap?", "what is the debt?", "when are the
  results?", "what is the price trend?", and more). Answers come from the saved
  data for that name through simple keyword rules. It is not an AI chatbot;
  it calls no outside service.

### Upcoming events

`src/events.py` fetches Yahoo Finance's ticker calendar (next earnings date,
ex-dividend date, dividend pay date) for this week's alerts, the top ranked
names and the momentum watchlist (up to 80 names). It saves
`state/events.json` once a day; the daily workflow runs it, and a manual run is
`python -m src.events [--refresh]`. The page lists events in the next 90 days
on the small & micro tab and shows each company's next dates in its drawer.
Small caps often have no dates, and the dates are estimates: check the
exchange filing. Events never change a score.

### Walk-forward check

`src/walkforward.py` tests the backtest rule honestly: 400 rules (the shipped
rule, the two anchors and random draws from the same grid as `src.sweep`) are
scored on the first 60% of replay weeks only. The rule with the best train
result (at least 5 names, 8 buys, positive train return) is then judged on the
last 40%, which it never saw during selection, next to the shipped rule and
the Nifty 500. Output: `state/walkforward.json`, shown under the small & micro
backtest. One split on 2.7 years is a check on the selection process, not
proof of future returns; costs and dividends are not modelled. Re-run with
`python -m src.walkforward --trials 400` (needs the cached statements from
`python -m src.portfolio --fetch`; the result is committed, so the daily
workflow does not need to rebuild it).

- **Ranking filters** (small & micro table) — filter by sector, View label, minimum
  quality score and minimum valuation score, next to the search box and the
  Alerts / multi-year toggles. **Clear filters** resets all of them.
- **v3 call chart** (Momentum lab call log) — open a saved call in the call
  history to see its daily closes from the entry date, with the target line,
  the trailing stop line and dots for the entry, highest close and exit.

### Module accents

Each tab has a subtle accent: gold for Small & micro gems, blue for Large &
mid caps, violet for the Momentum lab and teal for the Company report.

### Mobile layout

The page is tuned for phones (width up to 700 px):

- Compact sticky tab bar with smaller icons and text, so it takes less of the
  screen; anchor jumps leave space for it.
- Header meta is left-aligned. The quick company search input and button sit on
  one row.
- The ranking tables show four key columns on a phone (Symbol, Company, Score
  and View for small & micro; Symbol, Company, Score and Tier for large & mid),
  so no sideways scroll is needed. Tick **Show all columns** for the rest.
- The Events table shows the date and days-left on two lines, the symbol only,
  and wraps the event text, so all three columns fit.
- Inputs use 16 px text (stops phones zooming on focus) and buttons are at least
  36 px tall. Drawer buttons, the what-if grid and the Ask panel use a two-column
  layout.

### Backtest risk, cost and consistency check

Next to each ₹10,000-a-week replay the page shows: XIRR against the Nifty 500,
worst fall of the strategy's own value (contributions removed from each week's
return), Sharpe ratio over the 6.5% bond, yearly volatility, share of up weeks,
buys and stop-outs, a cost check at `BACKTEST_COST_SIDE` (0.25% on each buy and
sell: delivery STT, brokerage, GST, stamp duty and slippage) with the XIRR
after that cost, the share of open holdings in profit, and a first-half vs
second-half split. A drawdown chart sits under the equity curve.

Honest limits: the rule was chosen by testing many rules on this same window,
so none of it is out-of-sample; the split halves show consistency, not proof.
Per-trade win rate and profit factor need a trade log the replay does not keep.
Dividends are still ignored, and the universe is today's index membership.

## Technical read and past scenarios

Fundamentals say what a business is worth; this layer says what the price has
done — and, more usefully, **what happened the last times it was priced like
today**. For every alert and the top `TECH_SYMBOLS` (25) ranked names:

- **Price action** — 50/200-day averages, distance from the 200-day, RSI(14),
  3m/1y/3y/5y returns, annualised volatility, drawdown from its high, a timing
  score and a plain trend label. A 10-year daily chart sits in the drawer.
- **Past scenarios** — a trailing P/E is rebuilt from the company's own annual
  net income and share count, so every past date gets the multiple the market
  actually paid. The tool then finds **every past month the stock traded within
  ±15% of today's P/E** (widened once to ±30% when there are fewer than three
  episodes), and reports what followed over **6, 12 and 24 months**: median
  return, share that rose, worst and best case, plus the deepest fall inside the
  next year, and a table of the individual episodes.

A +40% median after the same multiple is not a forecast; a −30% worst case is
still worth knowing before you add to a position. **Technicals never change a
score or trigger an alert** — the screen buys businesses, this tells you whether
today is a sensible day to start reading. Cache:
`cache/technicals_YYYY-MM-DD.json`; per-run output `reports/<date>/tech.json`
(the dashboard reads that, so it survives a re-build).

Backfill the technical data for the latest run and rebuild the dashboard
without re-screening:

```bash
.venv\Scripts\python -m src.technical
```

## Virtual ₹10,000-a-week portfolio (paper ledger + backtest)

A paper book that answers the obvious next question: *if I actually put
₹10,000 a week into whatever this screen recommends, what happens?*

**The rule** (`src/portfolio.py`, all knobs in `config.py`):

1. Every weekly run adds `PORTFOLIO_WEEKLY` (₹10,000) to cash.
2. It buys that week's alerts — highest tier first, then highest score — in
   equal slices, at most `PORTFOLIO_SLOTS` (4) names, minimum ₹500 a name.
3. Weeks with **no alert hold cash**, which is deployed with the next signal
   (capped at `PORTFOLIO_DEPLOY_CAP` × the weekly amount, so a long quiet spell
   does not become one concentrated bet).
4. The same name is not re-bought for `PORTFOLIO_REBUY_WEEKS` (4) weeks.
5. The only exit is a **10% trailing stop** from a holding's highest close
   since purchase (`PORTFOLIO_STOP_PCT`). It was added after the replay showed
   that holding a loser to the end was most of the loss. Fractional units, no
   dividends and no costs — both make the result slightly conservative.

The ledger lives in `state/portfolio.json` and the dashboard's **₹10,000-a-week
SIP practice** section shows it in two parts: first the replay (tabs for the
last 1 year, last 2 years and the full 2.7 years; cards for put in, worth,
gain, per-year return, the same money in the Nifty 500 and worst fall; an
account-value chart against the index and the money put in; year-end rows; and
a weekly-amount box that rescales the whole replay), then the live practice
(weeks, put in, worth now, gain, holdings and this week's buys and stops).
A collapsible block holds the recent buys, the tested rules and the limits.

**The backtest** (`state/backtest.json`, shown on the dashboard) replays the
same rule using only what was knowable at the time:

- **Fundamentals** come from each company's own annual statements: the fiscal
  year ending March Y is applied from **1 June Y** (60 days after the year end,
  the SEBI filing deadline), so a 2024 price is never scored with data that was
  not public yet or with 2026 accounts. Quality, growth and valuation come from the same
  scoring functions the live run uses (P/E and P/B are rebuilt from that week's
  close, EPS and book value per share).
- **Prices** are weekly closes; **selection** is top 4 that clear quality ≥ 58,
  valuation ≥ 25, composite ≥ 55, sane market cap and debt, are above their price
  13 weeks ago, with a 10% trailing stop as the only exit.
- The benchmark is the **Nifty 500** (`^CRSLDX`, falls back to Nifty 50) bought
  with the same weekly contributions, so the XIRR comparison is fair. Yahoo does
  not carry a Nifty Smallcap 250 index series.

It reports 1-year, 2-year and full-replay windows (the replay begins June
2024, because growth needs two fiscal years, accounts apply from June, and
Yahoo keeps ~4 annual columns).

### Which rule actually made money (the sweep)

The old rule (quality ≥ 55, valuation ≥ 55, no momentum, no exit) lost
**−14.7%** over 2.6 years while the Nifty 500 bought the same way made
**+3.8%**. So `src/sweep.py` replays the
parameter space — quality bar, valuation bar, composite bar, growth bar, trend
entry, momentum entry, stop width, slot count, index-regime filter — 300 sampled
rules on the same point-in-time data, and ranks them by **robustness**
first: at least 5 different companies held, at least 8 buys, and a positive
return in *both halves* of the window. Leaderboard: `state/sweep.json` and the
dashboard. This run uses the 1 June filing lag (replay starts 3 June 2024);
27 rules passed the robustness filter.

| Rule | Full replay | Last 2 years | Names | Buys | Worst fall |
|---|---|---|---|---|---|
| **shipped rule: q ≥ 58, v ≥ 25, c ≥ 55, 13-week momentum > 0, 10% stop** | **+18.9%** | **+25.0%** | **43** | **255** | **−1.9%** |
| q ≥ 60, v ≥ 55, c ≥ 60, 30-week trend + 26-week momentum, 15% stop, 8 slots | +5.7% | +7.4% | 6 | 44 | −6.9% |
| q ≥ 55, v ≥ 70, c ≥ 60, 20-week trend, 15% stop, 2 slots | +11.9% | +13.5% | 7 | 20 | −4.2% |
| q ≥ 55, v ≥ 70, c ≥ 60, 20-week trend + 13-week momentum, 35% stop, 40-week regime | +9.0% | +11.6% | 6 | 15 | −4.3% |
| q ≥ 60, v ≥ 55, c ≥ 60, 40-week trend + 13-week momentum, 15% stop, 8 slots | +5.1% | +6.5% | 5 | 40 | −3.2% |

Nifty 500 with the same ₹10,000 a week: **+3.8%**.

What the sweep says, and it is not the Buffett thesis:

1. **The shipped rule is still first after the filing-lag fix.** It is the only
   rule in the top five that beats the index by a wide margin, and it held 43
   companies, not one or two.
2. **Demanding cheapness (valuation ≥ 55) leaves very few names.** Every other
   survivor holds 5–7 companies with 15–44 buys, so the result rests on a few
   bets. Relaxing the valuation bar to 25 gave the shipped rule its breadth.
3. **The stop width still matters.** Several survivors lose money in the last
   year, while the shipped 10% stop made +28.4% in that year and +6.5% / +31.0%
   in the two halves. A wide or missing stop no longer beats it in this sample.
4. Quality ≥ 70 rules are not in the top five: they hold too few names to pass
   the robustness filter with a good result.

Treat the +18.9% as optimistic. It comes from the best of 300 sampled rules on
2.6 years of survivorship-biased data, with **no costs modelled** and 255 buys +
113 sells of turnover — even 0.3% a round trip would take a couple of points
off. The defensible claim is narrow: *quality plus momentum plus a tight stop
beat both the original screen and the index in this window*, not that the screen
predicts the future.

```bash
# one time: cache annual statements for the whole universe (~15-20 min)
.venv\Scripts\python -m src.portfolio --fetch

# rebuild the replay and refresh the dashboard
.venv\Scripts\python -m src.portfolio --backtest

# re-run the parameter sweep (writes state/sweep.json; ~3 min)
.venv\Scripts\python -m src.sweep --random 300

# a named-rule comparison instead of the full sweep
.venv\Scripts\python -m src.experiments

# apply the latest run's alerts to the live ledger (the weekly run does this)
.venv\Scripts\python -m src.portfolio --history

# one-month view: what passes the rule and is strongest over the last 4 weeks,
# smallcap and midcap shown separately (writes state/monthly.json)
.venv\Scripts\python -m src.main --dry-run
.venv\Scripts\python -m src.monthly
```

**Honest limits.** Yahoo keeps only ~4 annual statement columns, so the replay
starts in June 2024 — there is no 5-year point-in-time version to show, and the
tool reports what it can prove rather than splicing today's numbers into the
past. The universe is today's index membership (survivorship bias), companies
that left the index are missing, micro-cap statements are often stale, and the
backtest has no credibility, owner or governance layer (those need data Yahoo
does not archive), so it applies the same quality and valuation gates with a
composite bar of 65 instead of 70. The stop is checked weekly, not intraweek, so
it understates how far a real stop would have triggered. Treat it as evidence
about the screen, not proof about the future.

## Schedule it (Windows)

```powershell
.\register_task.ps1
```

### Run the daily refresh in the cloud (GitHub Actions, laptop can be off)

The workflow `.github/workflows/daily-refresh.yml` runs every weekday at
15:45 IST (10:15 UTC) on GitHub's servers. It downloads fresh prices, rebuilds
the prediction calls, momentum rules and site, publishes `site/` to GitHub
Pages, and commits the updated `state/`, `reports/` and daily price cache back
to the repo so the next run keeps its data. It can also be started by hand
from the Actions tab (Run workflow).

The public site is `https://avinashsharma03.github.io/wall-street-jarvis/`.

One-time setup (already done for this repo):
1. The repo must be public. GitHub Pages on the free plan does not publish
   from a private repo.
2. In the repo, open Settings > Pages and set Source to **GitHub Actions**.
3. Open the Actions tab, select "Daily refresh, weekly screen and Pages
deploy" and click Run workflow to test it once.
4. Set up the remote timer (cron-job.org) once. See "Start the run on time
   (remote timer)" below. No laptop and no local task are needed.

No repo secrets are needed for Pages. The workflow uses the built-in token.

After a page code or text change, run `python -m src.site`, push to `main`,
then run the workflow from the Actions tab to publish at once. The push alone
does not start a deploy.

### Start the run on time (remote timer, no laptop)

GitHub can start scheduled runs late, or drop them at busy times. So a free
remote timer site, cron-job.org, calls the GitHub API to start the workflow at
15:45 IST and again at 16:30 IST on weekdays. It runs on the timer site's
servers, so it works when the laptop is off.

One-time setup:
1. Make a GitHub token for the timer only: GitHub > Settings > Developer
   settings > Fine-grained tokens > Generate new token. Give it access to
   only `wall-street-jarvis`, and set Repository permissions > Actions to
   Read and write. Copy the token. (A classic token with `workflow` scope
   also works.)
2. Make a free account at https://cron-job.org and open Console > Cronjobs >
   Create cronjob.
3. Title: `WallStreetJarvis daily`. URL:
   `https://api.github.com/repos/AvinashSharma03/wall-street-jarvis/actions/workflows/daily-refresh.yml/dispatches`
4. Method: `POST`. Body (raw JSON):
   `{"ref":"main","inputs":{"mode":"auto","source":"scheduled"}}`
5. Headers:
   - `Authorization: Bearer <your token>`
   - `Accept: application/vnd.github+json`
   - `Content-Type: application/json`
   - `X-GitHub-Api-Version: 2022-11-28`
   - `User-Agent: wall-street-jarvis-timer`
6. Schedule: every day, at 10:15 UTC, Monday to Friday (cron `15 10 * * 1-5`
   with the time zone set to UTC). A good reply is HTTP 204.
7. Make a second job the same way at 11:00 UTC weekdays (16:30 IST) as the
   backup, with title `WallStreetJarvis daily backup`.

Done for this repo: job `9191792` (15:45 IST) and job `9191794` (16:30 IST)
exist in cron-job.org. Check them in console.cron-job.org > Cronjobs. A test
run on 30 Dec 2026 got HTTP 204 from GitHub. The API key is in `.env`
(`CRONJOB_API_KEY`), not in git.

How the run decides:
- A `scheduled` run (timer call, or GitHub cron) after 15:30 IST stops at once
  if `state/ci_last_run.txt` shows today's IST date. So the backup timer job
  does nothing when the first job worked.
- A `scheduled` run before 15:30 IST is a late slot from the day before. It
  stops and does not mark today done.
- A manual run from the Actions tab (Run workflow, source `manual`) never
  skips. Use it after a page change, or pick mode `daily` or `weekly`.
- On Friday the run also does the full weekly screen (`python -m src.main`).

The four GitHub cron slots (15:45, 16:15, 16:45 and 17:45 IST) stay as a
second fallback after the timer. If the timer fails, open the Actions tab,
click "Run workflow" and pick `daily` or `weekly`.

The repo tracks `cache/prices_daily.json` (about 21 MB) and the latest news
caches, so the first push is tens of MB.

Notifications (email / Telegram) are not sent from GitHub. Add `SMTP_*`,
`TELEGRAM_*` and other keys as repo secrets only if you want them.

- `BuffettSmallCapWeekly` runs the full weekly screen every Friday at 16:00.
  Test with `Start-ScheduledTask -TaskName 'BuffettSmallCapWeekly'`.
- `refresh_daily.bat` still works by hand for a local build. On market
  holidays the run still happens and republishes the last close. Yahoo may
  need some minutes after 15:30 to publish the day's final close.
- GitHub Pages is the only public site. The old Netlify site and the old
  Freebuff site are retired. `src/deploy_netlify.py`, `deploy.json` and
  `deploy/worker.mjs` stay in the repo for history but are not used.

## Archive, tip history and badges

- The header shows the latest price date and the page build time.
- The daily prediction section has a tip scoreboard (tips logged, target hits,
  stop hits, average returns) and a day-by-day history for every call.
- A small notice and `new` badges mark picks that arrived since your last visit
  in the same browser (stored with localStorage).
- `site/archive.html` keeps old weekly reports, weekly alerts with their returns,
  the full daily call log, and saved daily prediction and momentum tip lists with
  their returns (`state/pick_history.json`).

## Notifications

- **Email**: set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`,
  `EMAIL_FROM`, `EMAIL_TO` in `.env` (Gmail needs an App Password).
- **Telegram**: set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
- If neither is set, it still writes the report and prints the alert summary.

## Tuning

All thresholds live in `config.py`: ROE/OPM/D/E/P/E bands, alert cut-offs,
cooldown, market-cap bounds, shortlist size, plus the newer knobs —
`BUFFETT_ERA` / `ERA_PROFILES` (the lens weights), `RISK_FREE_RATE` (the
opportunity-cost hurdle), `ALERT_MIN_OWNER`, `ENABLE_OWNER`,
`MAX_ALERTS_PER_RUN` and the `CONVICTION_A/B/D` tier cut-offs (A ≥ 80, B ≥ 72,
C ≥ 50, D below 50). Adjust to taste.

## Notes & limitations

- Yahoo Finance fundamentals for small caps can be stale or missing; the tool
  records a **confidence** score and will not alert on low-confidence data.
- ROCE/ROE history comes from Yahoo annual statements and is approximate.
- Promoter holding and pledged shares come from a **scrape** of screener.in's
  public page (cached daily). It works for most NSE names but is not an official
  feed; verify on the exchange filing for any name you seriously consider.
- Headlines come from a public RSS feed. They are a triage aid: a name can be
  newsworthy for a reason no fundamental screen can see, and a noisy week can
  produce irrelevant hits. Nothing in the news layer alters the score or the
  alert decision.
- The past-scenario study is a **small, overlapping sample**: a stock may have
  traded in today's P/E band only a handful of times, and those episodes often
  share the same market regime. Read it as "how the market treated this
  multiple before", not as an expected return. P/E history only goes back as far
  as Yahoo's annual statements (typically 4–5 years).
- The dashboard is only as current as the last run. If the PC is asleep at the
  scheduled time, the page keeps showing last week's screen — check the run date
  in the header.
- The one-dollar test uses **earnings** growth per rupee retained, not market
  value at a past date, because historical market cap is not reliably available
  from the data source. It is the conservative version of Buffett's test.
- The owner layer needs multi-year statements; names without them get no owner
  score and are therefore never alerted (the gate fails closed, like credibility).
- This is a screen + alerting framework, not a completed due-diligence report.
