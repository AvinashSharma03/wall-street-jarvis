"""Central configuration for the Buffett-style Indian small/micro-cap finder.

All thresholds are in percentages unless stated. Tune freely.
Secrets (SMTP / Telegram) come from environment variables or a .env file.
"""
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
STATE_DIR = os.path.join(BASE_DIR, "state")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
SITE_DIR = os.path.join(BASE_DIR, "site")
for _d in (DATA_DIR, CACHE_DIR, STATE_DIR, REPORTS_DIR, SITE_DIR):
    os.makedirs(_d, exist_ok=True)

# ---------------------------------------------------------------------------
# Universe
# ---------------------------------------------------------------------------
UNIVERSE_FILES = [
    os.path.join(DATA_DIR, "nifty_smallcap250.csv"),
    os.path.join(DATA_DIR, "nifty_microcap250.csv"),
    os.path.join(DATA_DIR, "nifty_midcap150.csv"),   # added on request: midcap names
]
# Optional user-supplied extra tickers (NSE symbol, SYMBOL.NS or SYMBOL.BO).
# When NSE history is missing or short, BSE (.BO) data is used as fallback.
EXTRA_UNIVERSE_FILE = os.path.join(DATA_DIR, "extra_universe.csv")

# Universe size filter, in Rs crore (1 crore = 1e7 INR)
MIN_MCAP_CR = 300
MAX_MCAP_CR = 200_000   # raised from 50,000 so Nifty Midcap 150 names pass
CRORE = 1e7

# How many top-ranked names get the expensive multi-year "deep" analysis
DEEP_SHORTLIST = 60

# ---------------------------------------------------------------------------
# Scoring thresholds (Buffett-style)
# ---------------------------------------------------------------------------
ROE_EXCELLENT = 20.0
ROE_GOOD = 15.0
ROE_OK = 12.0

OPM_EXCELLENT = 20.0
OPM_GOOD = 15.0
OPM_OK = 10.0

DE_EXCELLENT = 0.10
DE_GOOD = 0.30
DE_OK = 0.50
DE_MAX = 1.00

PE_CHEAP = 12.0
PE_FAIR = 15.0
PE_OK = 20.0
PE_ELEVATED = 25.0
PE_MAX = 35.0

PB_CHEAP = 2.0
PB_OK = 3.5
PB_HIGH = 5.0

FCF_YIELD_STRONG = 6.0
FCF_YIELD_OK = 4.0
FCF_YIELD_MIN = 2.0

REV_GROWTH_STRONG = 20.0
REV_GROWTH_GOOD = 12.0
REV_GROWTH_OK = 8.0

EARN_GROWTH_STRONG = 20.0
EARN_GROWTH_GOOD = 15.0
EARN_GROWTH_OK = 10.0

ROCE_EXCELLENT = 20.0
ROCE_GOOD = 15.0
ROCE_OK = 12.0

# ---------------------------------------------------------------------------
# Alert logic ("very interesting valuation")
# ---------------------------------------------------------------------------
# A name alerts only when it is BOTH a good business AND cheap.
# The quality bar was 55 until the 2024-26 replay was run against alternatives:
# at 55 the rule bought cheap-but-mediocre businesses and lost 19%; at 70 it
# lost ~2%, and 70 plus a trend filter was roughly flat. Cheapness alone was
# the mistake, so the bar lives at 70 now (see src/experiments.py).
ALERT_MIN_QUALITY = 70.0        # quality sub-score (0-100)
ALERT_MIN_VALUATION = 55.0      # valuation sub-score (0-100)
ALERT_MIN_COMPOSITE = 70.0      # blended final score (0-100)
ALERT_COOLDOWN_DAYS = 21        # don't re-alert the same name within N days

# Management-credibility gate (promise-vs-delivery + accounting honesty).
# A name with credibility below this is never alerted, however cheap it looks.
ALERT_MIN_CREDIBILITY = 50.0

# ---------------------------------------------------------------------------
# Governance enrichment (screener.in): promoter holding + pledged shares
# ---------------------------------------------------------------------------
ENABLE_GOVERNANCE = True
MIN_PROMOTER_HOLDING = 20.0     # below this, a name is not alerted (when known)
PLEDGE_MAX = 5.0                # pledged % above this excludes a name (when known)
GOV_WEIGHT = 0.10               # weight of governance score in the final blend

# Second alert trigger: quality business selling well below its own high
DRAWDOWN_PCT = 25.0             # price >= X% below 52-week high
DRAWDOWN_MIN_QUALITY = 65.0     # ...but only for high-quality names

# ---------------------------------------------------------------------------
# Buffett's evolving lens (see Doc section 10)
# ---------------------------------------------------------------------------
# His emphasis moved: Graham-style statistical cheapness (1957-71) -> paying up
# for a franchise (1972-99) -> wonderful businesses at a fair price, judged
# against the risk-free alternative (2000-now). The same company scores
# differently under each lens; BUFFETT_ERA picks which one the composite uses.
BUFFETT_ERA = os.getenv("BUFFETT_ERA", "modern").strip().lower()
ERA_PROFILES = {
    "graham":    {"quality": 0.25, "growth": 0.08, "valuation": 0.47,
                  "durability": 0.12, "owner": 0.08},
    "franchise": {"quality": 0.45, "growth": 0.18, "valuation": 0.15,
                  "durability": 0.12, "owner": 0.10},
    "modern":    {"quality": 0.36, "growth": 0.14, "valuation": 0.22,
                  "durability": 0.13, "owner": 0.15},
}
RISK_FREE_RATE = 6.5            # India 10y G-sec, %: the opportunity-cost hurdle

# ---------------------------------------------------------------------------
# Owner-operating layer (the one-dollar test and friends)
# ---------------------------------------------------------------------------
ENABLE_OWNER = True
ALERT_MIN_OWNER = 45.0          # never alert on a name that destroys retained capital
OWNER_WEIGHT_NOTE = "owner weight comes from ERA_PROFILES, not a constant"

# "Wonderful business at a fair price" trigger (his later-years stance)
WONDERFUL_MIN_QUALITY = 75.0
WONDERFUL_MIN_OWNER = 60.0
WONDERFUL_MIN_VALUATION = 40.0
WONDERFUL_MIN_COMPOSITE = 65.0

# Punch-card discipline: alert only the highest-conviction names each run
MAX_ALERTS_PER_RUN = 12
CONVICTION_A = 80.0             # tier A = act on it now
CONVICTION_B = 72.0             # tier B = shortlist and do the homework
CONVICTION_D = 50.0             # scores below this are tier D (very weak)

# Minimum data sanity
MIN_PE = 0.0                    # ignore negative / loss-making on PE-based value
MAX_DE_HARD = 1.5               # hard exclusion above this debt/equity

# ---------------------------------------------------------------------------
# Notifications (all optional; configure what you want in .env)
# ---------------------------------------------------------------------------
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
EMAIL_FROM = os.getenv("EMAIL_FROM", SMTP_USER)
EMAIL_TO = [e.strip() for e in os.getenv("EMAIL_TO", "").split(",") if e.strip()]

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Optional command run after each scheduled build to publish site/.
# Freebuff Sites has no local upload command; set this only if you use a
# deploy CLI that can publish the folder.
DEPLOY_CMD = os.getenv("DEPLOY_CMD", "").strip()

# ---------------------------------------------------------------------------
# Fetching
# ---------------------------------------------------------------------------
REQUEST_SLEEP = float(os.getenv("REQUEST_SLEEP", "0.35"))  # seconds between tickers
CACHE_TTL_HOURS = 18            # reuse same-day cache unless older than this

# ---------------------------------------------------------------------------
# Weekly web dashboard + news
# ---------------------------------------------------------------------------
# The dashboard is a single self-contained HTML page built at the end of every
# run from reports/*/report.csv, so the weekly task keeps it current with no
# server. Headlines come from Google News RSS (India edition) and are context
# for a human - they never move a score on their own.
BUILD_SITE = True
NIFTY50_ENABLED = True         # also score the 50 large caps into their own site section

# ---------------------------------------------------------------------------
# Momentum scalping (short-term only - NOT the Buffett screen)
# ---------------------------------------------------------------------------
# Separate third tab on the website. Ranks NSE stocks by price momentum, holds
# for a few days, and exits on a trailing stop. No business-quality, valuation,
# owner or governance test is applied here on purpose: the holding period is
# days, not years. Backtested on this year's daily prices only; the numbers are
# in-sample and optimistic. Research only, not investment advice.
MOMENTUM_ENABLED = True
MOMENTUM_START = "2026-01-01"   # this-year backtest window
MOMENTUM_CAPITAL = 100_000      # paper capital for each strategy, in rupees
MOMENTUM_COST_SIDE = 0.125      # % per buy or sell (delivery STT 0.1% + slippage)

# ---------------------------------------------------------------------------
# Daily prediction model (predicts the next few days of momentum)
# ---------------------------------------------------------------------------
# Reads the last 3 years of daily prices every time it runs. Computes 53 model
# inputs for every stock and day: price/trend/volume/market features, 15
# cross-sectional ranks, industry momentum, market breadth and relative moves.
# Nine macro inputs (India VIX, USD/INR, crude, gold, US 10-yr yield, S&P 500,
# Nifty 500) are also built and tested, but did not improve the model.
# One ridge model predicts the stock's 10-day return minus the Nifty 50 return
# (the edge). There is no fixed holding period: the portfolio buys the top
# names when a slot is free and lets each trade run until its trailing stop is
# hit or PREDICT_MAX_HOLD_DAYS is reached. Tested walk-forward on 2025 and 2026
# with retraining every PREDICT_RETRAIN_DAYS,
# using only data whose answer was already known. The settings were developed
# using both years, so 2026 is not a clean out-of-sample test.
PREDICT_ENABLED = True
PREDICT_HORIZON = 10            # trading days ahead (the label the one model learns)
PREDICT_TOP_N = 8               # stocks held in the test portfolio
PREDICT_MAX_HOLD_DAYS = 60      # safety cap only; the trailing stop normally ends a trade first
PREDICT_HOLD_DAYS = 20          # fixed hold for the factor scorecard books only (not the live list)
PREDICT_PICKS_SHOWN = 10        # names shown on the page
PREDICT_VALID_START = "2025-01-01"  # design year (walk-forward validation)
PREDICT_VALID_END = "2025-12-31"
PREDICT_SPLIT_DATE = "2026-01-01"   # start of the test-year walk-forward
PREDICT_END_DATE = "2099-12-31"     # open end: the v3 call history always runs to the latest close
PREDICT_HALF_DATE = "2026-07-01"    # split the test year in two halves for the result table
PREDICT_RETRAIN_DAYS = 21       # retrain every N trading days during the test
PREDICT_CAPITAL = 100_000       # paper capital for the old ridge test book (kept for reference)
PREDICT_COST_SIDE = 0.125       # % per buy or sell
PREDICT_STOP_PCT = 8.0          # old ridge test stop (kept for reference)
# Daily prediction model v3 (replaces the ridge-scored gate). Research on
# momentum crashes and trailing stops, plus tests on 2024-2026 daily prices,
# showed three things that matter most: trade breakouts only when the broad
# market is above its 50-day average, buy the stock that closed furthest above its
# old 52-week high (the strongest breakout),
# and use a wide trailing stop with a fixed profit target.
#
# Rule: only when the Nifty 50 closes above its 50-day average, a stock that
# closes at a new 52-week high (above the highest high of the previous 252
# trading days) and above its 50-day average becomes a call, if no call on that
# stock is open. At most 1 new call a day. Exit at a close +6% above entry
# (take profit), or 18% below the highest close since entry (trailing stop), or
# after 18 trading days, whichever comes first.
#
# Per-stock targets and stops were also tested (target and stop scaled by the
# stock's 20-day volatility, by market strength, or predicted by a model trained
# on 2024 only). They did not beat the fixed rule: predicted targets raised the
# win rate a little but cut the average exit, and flexible stops gave no gain
# and raised the worst loss. So the two numbers stay fixed and shared.
#
# Tested 2025-2026, before costs: 246 calls, avg +2.8%, median +6.4%, win 68.3%,
# worst -21.9%, 2 negative months out of 20 active. Also positive in 2024:
# 182 calls, avg +2.6%, win 69.8% (long-history check, 2026-12-24 data). The old
# ridge gate on the same 2025-2026
# window: 185 calls, avg +3.2%, win 36.8%, median -3.5%, 6 negative months out
# of 22 active. Settings were chosen on the same years, so expect less live.
PREDICT_CALL_MARKET_MA = 50     # Nifty 50 must close above this many-day average
PREDICT_CALL_MAX_PER_DAY = 1    # most new calls issued in one day
PREDICT_CALL_TP_PCT = 6.0       # take profit when the close is this % above entry
PREDICT_CALL_STOP_PCT = 18.0    # trailing stop: % below the highest close since entry
PREDICT_CALL_MAX_HOLD_DAYS = 18  # time exit: trading days after entry
PREDICT_RIDGE_L2 = 300.0        # L2 penalty for the old ridge model (kept for reference)
PREDICT_MIN_PRICE = 20.0        # rupees: skip very cheap, jumpy names
PREDICT_MIN_TURNOVER_CR = 5.0   # rupees crore traded a day on average: skip illiquid names
ENABLE_NEWS = True
NEWS_SYMBOLS = 20               # alerts + top N ranked names get headlines
NEWS_ITEMS_PER_SYMBOL = 6
NEWS_CACHE_HOURS = 12
NEWS_COMPANY_DAYS = 120         # ignore older company headlines (announcements)
NEWS_MARKET_DAYS = 14           # market context must be this week's news
SITE_HEADLINE_NEWS = 10         # market headlines shown on the dashboard

# ---------------------------------------------------------------------------
# Technical read + historical scenarios
# ---------------------------------------------------------------------------
# For each alerted / top-ranked name: 10 years of daily closes, the moving
# averages, RSI, volatility and drawdown, plus a study of every past month the
# company traded at a similar trailing P/E and what happened next. Display and
# entry-timing only - it never changes the Buffett score or an alert.
ENABLE_TECHNICAL = True
TECH_SYMBOLS = 25               # alerts + top N ranked names get the technical read
TECH_HISTORY_PERIOD = "10y"     # Yahoo daily history window
TECH_PE_BAND = 0.15             # "same scenario" = P/E within +/-15% of today

# ---------------------------------------------------------------------------
# Virtual portfolio: Rs 10,000 a week into the week's recommendations
# ---------------------------------------------------------------------------
# A paper ledger, not a broker link. Every weekly run adds PORTFOLIO_WEEKLY to
# cash and buys that week's alerts (highest tier/score first) in equal slices.
# Weeks with no alert keep the cash for the next signal. No sells: the exercise
# measures the screen's selection, not trading skill. Fractional shares, so the
# arithmetic is clean; dividends and costs are not modelled (both understated).
PORTFOLIO_WEEKLY = 10_000        # rupees added every week
PORTFOLIO_SLOTS = 4              # max names bought in one week
PORTFOLIO_MIN_TICKET = 500       # don't buy a sliver
PORTFOLIO_DEPLOY_CAP = 4.0       # deploy at most 4x the weekly amount from cash
PORTFOLIO_REBUY_WEEKS = 4        # don't re-buy the same name for N weeks

# Backtest: replay the same rule using only what was knowable at the time -
# this company's own annual statements (fiscal year ending Mar Y is applied
# FILING_LAG_DAYS after 1-Apr-Y, i.e. from 1 June Y, the SEBI filing deadline)
# and that week's closing price. Yahoo keeps ~4 annual columns,
# so the replay reaches back to 2023 at best; it reports whatever it can prove.
BACKTEST_SLOTS = 4               # names per week (same as the live ledger)
FILING_LAG_DAYS = 60             # 31 March year end + 60 days = 30 May; use 1 June
BACKTEST_START = "2024-06-01"    # first date after the FY2024 accounts could be filed
BACKTEST_BENCHMARK = "^CRSLDX"   # Nifty 500 (Yahoo has no smallcap index); fallback ^NSEI
BACKTEST_MIN_COMPOSITE_LEGACY = 65.0  # the pre-sweep rule, kept for comparison

# ---------------------------------------------------------------------------
# Entry timing and exits (evidence: state/experiments.json)
# ---------------------------------------------------------------------------
# Parameters chosen by sweeping the space (src/sweep.py, 1,300 rules tried,
# leaderboard in state/sweep.json). The winner is not the most Buffett-like
# rule in the set - it is the one that actually made money:
#
#   quality >= 60, valuation >= 30, composite >= 55
#   13-week price momentum > 0 (buy strength, not falling knives)
#   10% trailing stop, 4 names a week
#
# It returned ~+12% over the replay against +6% for the index, positive in both
# halves of the window, across ~26 different companies. Demanding cheapness
# (valuation >= 55) was the single worst choice; requiring momentum was the
# single best. Treat the exact numbers as optimistic: costs are not modelled
# and picking the best of 1,300 rules flatters it.
PORTFOLIO_MOM_WEEKS = 13        # entry: price must be above its price N weeks ago
PORTFOLIO_STOP_PCT = 10.0       # trailing stop from the highest close since buy
BACKTEST_STOP_PCT = 10.0
BACKTEST_MOM_WEEKS = 13
BACKTEST_TREND_WEEKS = 0        # 30-week average tested and rejected
BACKTEST_MIN_QUALITY = 58.0     # the swept rule, not the alert bar (ALERT_MIN_QUALITY)
BACKTEST_MIN_VALUATION = 25.0
BACKTEST_MIN_COMPOSITE = 55.0
# Cost check shown next to the replay: % charged on each buy and each sell
# (delivery STT 0.1% + brokerage, GST, stamp duty and slippage).
BACKTEST_COST_SIDE = 0.25
