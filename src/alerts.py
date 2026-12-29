"""Alert selection with de-duplication / cooldown state."""
import json
import os
from datetime import date, datetime, timedelta

import config
from .scoring import passes_hard_filters

STATE_FILE = os.path.join(config.STATE_DIR, "alerts.json")


def _load_state():
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_state(state):
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, STATE_FILE)


def _tier(score):
    if score >= config.CONVICTION_A:
        return "A"
    if score >= config.CONVICTION_B:
        return "B"
    if score >= config.CONVICTION_D:
        return "C"
    return "D"


def _is_interesting(row):
    """True when a name is both a good business and cheap (or a quality pullback)."""
    if not passes_hard_filters(row):
        return False
    if row.get("confidence", 0) < 0.6:
        return False
    # Management-credibility gate: never alert on an unverified or dishonest name.
    cred = row.get("credibility")
    if cred is None or cred < config.ALERT_MIN_CREDIBILITY:
        return False
    # Owner-operating gate: a business that destroys retained capital is not cheap
    # at any price (the one-dollar test). Unknown deep data also fails closed.
    if config.ENABLE_OWNER:
        own = row.get("owner")
        if own is None or own < config.ALERT_MIN_OWNER:
            return False
    # Governance gate (applied only when data is known).
    ph = row.get("promoter_holding")
    if ph is not None and ph < config.MIN_PROMOTER_HOLDING:
        return False
    pl = row.get("pledged")
    if pl is not None and pl > config.PLEDGE_MAX:
        return False
    q = row.get("quality", 0)
    v = row.get("valuation", 0)
    c = row.get("composite", 0)
    own = row.get("owner")
    primary = (q >= config.ALERT_MIN_QUALITY
               and v >= config.ALERT_MIN_VALUATION
               and c >= config.ALERT_MIN_COMPOSITE)
    dd = row.get("drawdown")
    pullback = (q >= config.DRAWDOWN_MIN_QUALITY
                and dd is not None and dd >= config.DRAWDOWN_PCT)
    # His later-years stance: a wonderful business does not have to be statistically
    # cheap, only fairly priced relative to its compounding.
    wonderful = (q >= config.WONDERFUL_MIN_QUALITY
                 and own is not None and own >= config.WONDERFUL_MIN_OWNER
                 and v >= config.WONDERFUL_MIN_VALUATION
                 and c >= config.WONDERFUL_MIN_COMPOSITE)
    return primary or pullback or wonderful


def _trigger_reason(row):
    reasons = []
    if (row.get("quality", 0) >= config.ALERT_MIN_QUALITY
            and row.get("valuation", 0) >= config.ALERT_MIN_VALUATION):
        reasons.append("quality+valuation")
    dd = row.get("drawdown")
    if (row.get("quality", 0) >= config.DRAWDOWN_MIN_QUALITY
            and dd is not None and dd >= config.DRAWDOWN_PCT):
        reasons.append(f"{dd:.0f}% below 52w high")
    own = row.get("owner")
    if (row.get("quality", 0) >= config.WONDERFUL_MIN_QUALITY
            and own is not None and own >= config.WONDERFUL_MIN_OWNER
            and row.get("valuation", 0) >= config.WONDERFUL_MIN_VALUATION
            and row.get("composite", 0) >= config.WONDERFUL_MIN_COMPOSITE):
        reasons.append("wonderful business at a fair price")
    return ", ".join(reasons) or "threshold"


def pre_alert_pool(rows):
    """Cheap + good candidates BEFORE the credibility layer is computed.
    Used so the expensive forensics run on every likely alert, not just the
    top N by composite."""
    out = []
    for r in rows:
        if not passes_hard_filters(r) or r.get("confidence", 0) < 0.6:
            continue
        q, v, c = r.get("quality", 0), r.get("valuation", 0), r.get("composite", 0)
        dd = r.get("drawdown")
        if (q >= config.ALERT_MIN_QUALITY - 5 and v >= config.ALERT_MIN_VALUATION - 5
                and c >= config.ALERT_MIN_COMPOSITE - 5):
            out.append(r)
        elif q >= config.DRAWDOWN_MIN_QUALITY and dd is not None and dd >= config.DRAWDOWN_PCT - 5:
            out.append(r)
    return out


def select_alerts(rows):
    """Pick this run's alerts: cooldown first, then the highest-conviction names.

    Buffett's "punch card" idea: a screen of 500 names should still produce a
    handful of decisions, not 60. Only the top MAX_ALERTS_PER_RUN are notified
    and only those are stamped in the cooldown state, so a name that misses the
    cut stays eligible next week instead of being silently suppressed.
    """
    state = _load_state()
    today = date.today()
    candidates = []
    for row in rows:
        if not _is_interesting(row):
            continue
        sym = row.get("symbol") or row.get("name")
        prev = state.get(sym, {})
        last = prev.get("last_alert")
        if last:
            try:
                if (today - datetime.fromisoformat(last).date()) < timedelta(days=config.ALERT_COOLDOWN_DAYS):
                    state[sym] = prev
                    continue
            except Exception:
                pass
        row = dict(row)
        row["alert_reason"] = _trigger_reason(row)
        row["tier"] = _tier(row.get("composite", 0))
        candidates.append(row)

    candidates.sort(key=lambda r: (r.get("composite", 0), r.get("quality", 0)), reverse=True)
    alerts = candidates[:config.MAX_ALERTS_PER_RUN]
    for row in alerts:
        sym = row.get("symbol") or row.get("name")
        state[sym] = {"last_alert": today.isoformat(),
                      "last_composite": row.get("composite")}
    _save_state(state)
    return alerts


def rank(rows, top=None):
    ranked = [r for r in rows if passes_hard_filters(r)]
    ranked.sort(key=lambda r: (r.get("composite", 0), r.get("quality", 0)), reverse=True)
    return ranked[:top] if top else ranked
