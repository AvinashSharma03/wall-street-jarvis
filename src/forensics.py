"""Management credibility layer (Buffett's candour + rationality tenets).

Two independent checks:
  A. Promise vs delivery  - did reported EPS meet/beat expectations over recent
     quarters (a proxy for management delivering on its guidance)?
  B. Accounting honesty   - do profits convert to cash, are receivables growing
     faster than sales, are accruals high, is equity being diluted, is debt
     rising faster than revenue, are margins erratic?

`credibility(deep)` returns (score 0-100, list_of_red_flags).
A name that fails this layer should NOT be alerted, however cheap it looks.
"""
import statistics


def _cagr(series):
    """series = {year_str: value}. Returns CAGR in % (oldest -> newest) or None."""
    if not series or len(series) < 2:
        return None
    years = sorted(series.keys())
    a, b = series[years[0]], series[years[-1]]
    n = len(years) - 1
    if a is None or b is None or a <= 0:
        return None
    return ((b / a) ** (1.0 / n) - 1.0) * 100.0


def _value_checks(series):
    s = series or {}
    rev = s.get("revenue", {})
    ni = s.get("net_income", {})
    cfo = s.get("cfo", {})
    ta = s.get("total_assets", {})
    recv = s.get("receivables", {})
    shares = s.get("shares", {})
    debt = s.get("debt", {})
    return rev, ni, cfo, ta, recv, shares, debt


def credibility(deep):
    if not deep:
        return None, []
    series = deep.get("series") or {}
    rev, ni, cfo, ta, recv, shares, debt = _value_checks(series)
    score = 100.0
    flags = []

    # ---- A. Promise vs delivery (estimate surprises) ----
    exp = deep.get("expectation") or {}
    n = exp.get("n", 0)
    if n >= 3:
        beat = exp.get("beat_rate", 0.0)
        avg = exp.get("avg_surprise", 0.0)
        if beat < 0.40:
            score -= 16
            flags.append(f"missed estimates {100 * (1 - beat):.0f}% of quarters")
        elif beat < 0.55:
            score -= 7
            flags.append(f"inconsistent vs estimates (beat {100 * beat:.0f}%)")
        elif beat >= 0.75:
            score += 4
        if avg < -5:
            score -= 8
            flags.append(f"average EPS surprise {avg:.1f}%")
    elif n == 0:
        # No estimate history: neutral, note it (not a red flag by itself)
        score -= 3

    # ---- B. Accounting honesty ----
    common = set(ni.keys()) & set(cfo.keys())
    if common:
        tot_ni = sum(ni[y] for y in common if ni[y] is not None and ni[y] > 0)
        tot_cfo = sum(cfo[y] for y in common if cfo[y] is not None)
        if tot_ni > 0:
            cc = tot_cfo / tot_ni
            if cc < 0.60:
                score -= 25
                flags.append(f"cash conversion {cc:.2f} (profits not turning into cash)")
            elif cc < 0.80:
                score -= 10
                flags.append(f"cash conversion {cc:.2f}")
            elif cc >= 1.10:
                score += 4

    # Accruals ratio: (NI - CFO) / avg total assets, averaged over years
    if common and ta:
        yrs = [y for y in common if y in ta and ta[y]]
        if yrs:
            avg_ta = sum(ta[y] for y in yrs) / len(yrs)
            if avg_ta > 0:
                acc = sum((ni[y] - cfo[y]) for y in yrs) / (avg_ta * len(yrs))
                if acc > 0.10:
                    score -= 15
                    flags.append(f"high accruals ({acc:.2f} of assets) - earnings quality risk")
                elif acc > 0.06:
                    score -= 7
                    flags.append(f"elevated accruals ({acc:.2f})")

    # Receivables growing faster than revenue = aggressive revenue recognition
    rg = _cagr(rev)
    recvg = _cagr(recv)
    if rg is not None and recvg is not None:
        gap = recvg - rg
        if gap > 15:
            score -= 15
            flags.append(f"receivables +{gap:.0f}pp faster than sales")
        elif gap > 8:
            score -= 7
            flags.append(f"receivables outpacing sales by {gap:.0f}pp")

    # Debt growing much faster than revenue
    dg = _cagr(debt)
    if dg is not None and rg is not None and (dg - rg) > 15:
        score -= 10
        flags.append(f"debt +{dg - rg:.0f}pp faster than revenue")

    # Equity dilution
    if shares and len(shares) >= 2:
        sg = _cagr(shares)
        if sg is not None:
            if sg > 5:
                score -= 15
                flags.append(f"share count +{sg:.1f}%/yr (dilution)")
            elif sg > 2:
                score -= 6
                flags.append(f"share count +{sg:.1f}%/yr")

    # Margin volatility (erratic operations) - ignore implausible outliers
    opm = [v for v in (deep.get("opm_hist") or []) if v is not None and -100.0 <= v <= 100.0]
    if len(opm) >= 3:
        sd = statistics.pstdev(opm)
        if sd > 8:
            score -= 8
            flags.append(f"volatile operating margin (sigma {sd:.1f}pp)")
        elif sd <= 3:
            score += 3

    score = max(0.0, min(100.0, score))
    return round(score, 1), flags
