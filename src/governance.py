"""Governance enrichment from screener.in: promoter holding + pledged shares.

Buffett's management tenets, India-style: owners should have real skin in the
game (high promoter holding) and not have pledged their stake (a sign of
financial stress / low confidence).

screener.in reliably exposes promoter holding. Pledged % is only shown when a
company actually has pledges, so `pledged` is set only when found; otherwise it
is reported as unknown rather than pretending it is zero.
"""
import json
import os
import re
import time
from datetime import date, datetime
from urllib.parse import quote

import requests

import config

_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}


def _cache_path():
    return os.path.join(config.CACHE_DIR, f"governance_{date.today().isoformat()}.json")


def _load():
    p = _cache_path()
    if not os.path.exists(p):
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f).get("data", {})
    except Exception:
        return {}


def _save(data):
    p = _cache_path()
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"_fetched_at": datetime.now().isoformat(), "data": data}, f)
    os.replace(tmp, p)


def governance_score(gov):
    """0-100 from promoter holding + pledge. Neutral 60 when unknown."""
    if not gov:
        return None
    score = 60.0
    ph = gov.get("promoter_holding")
    if ph is not None:
        if ph >= 50:
            score = 100.0
        elif ph >= 35:
            score = 90.0
        elif ph >= 25:
            score = 75.0
        elif ph >= 15:
            score = 55.0
        else:
            score = 35.0
    pl = gov.get("pledged")
    if pl is not None:
        if pl <= 0:
            pass
        elif pl <= 5:
            score -= 10
        elif pl <= 20:
            score -= 30
        else:
            score -= 60
    return round(max(0.0, min(100.0, score)), 1)


def fetch_one(symbol):
    """Scrape screener.in for one NSE symbol. Returns a dict (possibly partial)."""
    sym = symbol.strip().upper().replace(".NS", "").replace(".BO", "")
    url = f"https://www.screener.in/company/{quote(sym)}/consolidated/"
    try:
        r = requests.get(url, headers=_HEADERS, timeout=20)
        if r.status_code != 200:
            r = requests.get(f"https://www.screener.in/company/{quote(sym)}/",
                             headers=_HEADERS, timeout=20)
        h = r.text if r.status_code == 200 else ""
    except Exception:
        h = ""
    if not h:
        return {}

    gov = {"source": "screener.in"}
    m = re.search(r"Promoter Holding:\s*([\d.]+)%", h)
    if m:
        gov["promoter_holding"] = float(m.group(1))

    # Pledged is only present when a company actually pledges shares.
    if "pledge" in h.lower():
        mp = re.search(r"[Pp]ledged[^0-9%]{0,40}([\d.]+)\s*%", h)
        if mp:
            gov["pledged"] = float(mp.group(1))
    gov["governance"] = governance_score(gov)
    return gov


def fetch_many(symbols, refresh=False, verbose=True):
    cache = {} if refresh else _load()
    todo = [s for s in symbols if s not in cache]
    for i, sym in enumerate(todo, 1):
        cache[sym] = fetch_one(sym)
        if verbose and i % 20 == 0:
            print(f"  governance {i}/{len(todo)} ...")
            _save(cache)
        time.sleep(config.REQUEST_SLEEP)
    _save(cache)
    return {s: cache.get(s, {}) for s in symbols}
