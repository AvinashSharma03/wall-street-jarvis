"""Market and company headlines for the weekly dashboard.

Source is Google News RSS (India edition): free, no API key, works from a home
machine. Headlines are cached per day so a re-run does not hammer the feed.

Each headline is tagged from a small keyword list, because a screen that
recommends a company should also show *why* that company is in the news:
  risk      probe, raid, downgrade, pledge, resignation, default ...
  positive  order win, expansion, dividend, buyback, upgrade, record ...

This is context for a human, not a score input: RSS is noisy and duplicative,
so nothing here silently moves a company's Buffett score.
"""
import json
import os
import re
import time
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus
import xml.etree.ElementTree as ET

import requests

import config

_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

RISK_WORDS = (
    "fraud", "probe", "raid", "sebi", "penalty", "fine", "downgrade",
    "resign", "default", "insolvency", "lawsuit", "tax demand", "pledge",
    "delist", "auditor", "qualified", "layoff", "investigation", "arrest",
    "scam", "notice", "crackdown", "ban", "recall", "short seller",
)
GOOD_WORDS = (
    "order win", "wins order", "contract", "expansion", "capex", "buyback",
    "dividend", "upgrade", "record", "profit", "growth", "approval",
    "tie-up", "joint venture", "patent", "acquisition", "bags ",
)

_MARKET_QUERIES = (
    "Nifty Smallcap 250 index",
    "Indian stock market Nifty Sensex",
    "RBI policy rupee inflation India",
)

_SUFFIX = re.compile(
    r"\b(limited|ltd|pvt|private|india|corporation|corp|company)\b\.?", re.I)

# Google News is full of SEO ticker pages and fund-advertorials. A dashboard that
# recommends a company must not fill the news panel with "XYZ share price today".
JUNK_PHRASES = (
    "share price", "stock price", "price today", "price target", "target price",
    "revenue breakdown", "technical analysis", "stock analysis", "live chart",
    "market cap", "financials", "screener", "trendlyne", "nav ", "direct growth",
    "mutual fund", "index fund", "top 10", "best ", "forecast", "sip ",
    "dividend history", "bonus issue", "stock split", "should you buy",
)


def _is_junk(title):
    t = title.lower()
    return any(p in t for p in JUNK_PHRASES)


def _too_old(iso_date, max_age_days):
    if not iso_date or not max_age_days:
        return False
    try:
        age = (date.today() - date.fromisoformat(iso_date)).days
    except Exception:
        return False
    return age > max_age_days


def _today_path():
    return os.path.join(config.CACHE_DIR, f"news_{date.today().isoformat()}.json")


def _load():
    """Today's cached news if fresh, else the most recent day available."""
    today = _today_path()
    if os.path.exists(today):
        try:
            with open(today, "r", encoding="utf-8") as f:
                payload = json.load(f)
            ts = payload.get("_fetched_at")
            if ts:
                age_h = (datetime.now() - datetime.fromisoformat(ts)).total_seconds() / 3600
                if age_h <= config.NEWS_CACHE_HOURS:
                    return payload.get("data", {})
        except Exception:
            pass
    files = sorted(f for f in os.listdir(config.CACHE_DIR) if f.startswith("news_"))
    if not files:
        return {}
    try:
        with open(os.path.join(config.CACHE_DIR, files[-1]), "r", encoding="utf-8") as f:
            return json.load(f).get("data", {})
    except Exception:
        return {}


def _save(data):
    path = _today_path()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"_fetched_at": datetime.now().isoformat(), "data": data}, f)
    os.replace(tmp, path)


def _tag(title):
    t = title.lower()
    if any(w in t for w in RISK_WORDS):
        return "risk"
    if any(w in t for w in GOOD_WORDS):
        return "positive"
    return ""


def _clean_title(title, source):
    t = (title or "").strip()
    if source and t.endswith(" - " + source):
        t = t[: -(len(source) + 3)]
    return t


def _query(q, limit, max_age_days=None):
    url = ("https://news.google.com/rss/search?q=" + quote_plus(q)
           + "&hl=en-IN&gl=IN&ceid=IN:en")
    try:
        r = requests.get(url, headers=_HEADERS, timeout=20)
        if r.status_code != 200:
            return []
        root = ET.fromstring(r.content)
    except Exception:
        return []
    out = []
    for item in root.iter("item"):
        src_el = item.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        title = _clean_title(item.findtext("title"), source)
        if not title:
            continue
        published = ""
        raw = (item.findtext("pubDate") or "").strip()
        if raw:
            try:
                published = parsedate_to_datetime(raw).date().isoformat()
            except Exception:
                published = ""
        if _is_junk(title) or _too_old(published, max_age_days):
            continue
        out.append({
            "title": title,
            "link": (item.findtext("link") or "").strip(),
            "source": source,
            "date": published,
            "tag": _tag(title),
        })
        if len(out) >= limit:
            break
    return out


def _dedupe(items, limit=None):
    seen, out = set(), []
    for it in items:
        key = it["title"].lower()[:80]
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    out.sort(key=lambda it: it.get("date") or "", reverse=True)
    return out[:limit] if limit else out


def short_name(name, symbol=""):
    """'The Sandur Manganese & Iron Ores Limited' -> 'Sandur Manganese & Iron Ores'."""
    n = _SUFFIX.sub("", (name or "").strip()).strip(" ,.-&")
    n = re.sub(r"^The\s+", "", n, flags=re.I).strip()
    return n or symbol


def company_news(name, symbol, limit=6):
    short = short_name(name, symbol)
    items = _query(f'"{short}" NSE when:{config.NEWS_COMPANY_DAYS}d',
                   limit * 3, config.NEWS_COMPANY_DAYS)
    if len(items) < 2:
        time.sleep(config.REQUEST_SLEEP)
        items = items + _query(f'"{symbol}" NSE when:{config.NEWS_COMPANY_DAYS}d',
                               limit * 3, config.NEWS_COMPANY_DAYS)
    return _dedupe(items, limit)


def market_news():
    items = []
    for q in _MARKET_QUERIES:
        items += _query(f"{q} when:{config.NEWS_MARKET_DAYS}d", 8, config.NEWS_MARKET_DAYS)
        time.sleep(config.REQUEST_SLEEP)
    return _dedupe(items, config.SITE_HEADLINE_NEWS)


def fetch(names, refresh=False, verbose=True):
    """names = {symbol: company name}. Returns {'market': [...], 'companies': {...}}."""
    cache = {} if refresh else _load()
    data = {
        "market": cache.get("market") or [],
        "companies": dict(cache.get("companies") or {}),
        "as_of": date.today().isoformat(),
    }
    if not data["market"]:
        data["market"] = market_news()
    todo = [s for s in names if s not in data["companies"]]
    for i, sym in enumerate(todo, 1):
        data["companies"][sym] = company_news(names[sym], sym,
                                             config.NEWS_ITEMS_PER_SYMBOL)
        if verbose and i % 5 == 0:
            print(f"  news {i}/{len(todo)} ...")
            _save(data)
        time.sleep(config.REQUEST_SLEEP)
    _save(data)
    return data


def load_cached():
    """Whatever is on disk for today (or the latest day). Never hits the network."""
    data = _load()
    data.setdefault("market", [])
    data.setdefault("companies", {})
    return data


def risk_count(items):
    return sum(1 for it in (items or []) if it.get("tag") == "risk")
