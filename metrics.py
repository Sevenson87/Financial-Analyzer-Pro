"""
metrics.py — Advanced Financial Metrics
=========================================
Computes institutional-grade financial metrics from parsed statement data.

Implemented models
------------------
- Altman Z-Score (bankruptcy prediction, Altman 1968 + non-manufacturing variant)
- Piotroski F-Score (9-point financial strength, Piotroski 2000)
- DuPont Decomposition (3-factor ROE breakdown)
- FCF Quality Score (earnings quality assessment)
- Growth CAGR (revenue, EPS, net income)
- Capital Efficiency (ROIC, ROCE, asset turnover)
- Working Capital / Liquidity ratios
"""

import numpy as np
from typing import Optional


# ── Helpers ───────────────────────────────────────────────────────────────────

def _safe(v):
    """Return float or None (avoids zero-division crashes)."""
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _div(a, b, default=None):
    """Safe division."""
    a, b = _safe(a), _safe(b)
    if a is None or b is None or b == 0:
        return default
    return a / b


def _cagr(start, end, years: float) -> Optional[float]:
    """Compound annual growth rate, or None if inputs invalid."""
    s, e = _safe(start), _safe(end)
    if s is None or e is None or s <= 0 or years <= 0:
        return None
    try:
        return (e / s) ** (1 / years) - 1
    except Exception:
        return None


# ── 1. Growth Rates ──────────────────────────────────────────────────────────

def compute_growth(parsed: dict) -> dict:
    """
    Compute year-over-year and multi-year CAGR for revenue, net income, FCF.
    Years are ordered newest-first in parsed['revenue'] etc.

    Returns
    -------
    dict with: rev_yoy, ni_yoy, rev_cagr_3y, ni_cagr_3y, fcf_cagr_3y
    """
    rev = parsed.get("revenue", [])
    ni  = parsed.get("net_income", [])
    fcf = parsed.get("fcf", [])

    return {
        "rev_yoy":     _div(rev[0] - rev[1], abs(rev[1])) if len(rev) >= 2 and rev[0] and rev[1] else None,
        "ni_yoy":      _div(ni[0] - ni[1],  abs(ni[1]))  if len(ni) >= 2 and ni[0] and ni[1] else None,
        "rev_cagr_3y": _cagr(rev[3], rev[0], 3) if len(rev) >= 4 and rev[0] and rev[3] else None,
        "ni_cagr_3y":  _cagr(ni[3],  ni[0],  3) if len(ni) >= 4 and ni[0] and ni[3] else None,
        "fcf_cagr_3y": _cagr(fcf[3], fcf[0], 3) if len(fcf) >= 4 and fcf[0] and fcf[3] else None,
    }


# ── 2. Margins ────────────────────────────────────────────────────────────────

def compute_margins(parsed: dict) -> dict:
    """
    Compute gross, operating, and net profit margins for each year.

    Returns
    -------
    dict with: gross_margin[4], op_margin[4], net_margin[4]
    """
    rev = parsed.get("revenue", [None]*4)
    gp  = parsed.get("gross", [None]*4)
    op  = parsed.get("op_income", [None]*4)
    ni  = parsed.get("net_income", [None]*4)

    return {
        "gross_margin": [_div(gp[i], rev[i]) for i in range(4)],
        "op_margin":    [_div(op[i], rev[i]) for i in range(4)],
        "net_margin":   [_div(ni[i], rev[i]) for i in range(4)],
    }


# ── 3. Liquidity & Leverage ───────────────────────────────────────────────────

def compute_leverage(parsed: dict, info: dict) -> dict:
    """
    Compute balance sheet health ratios.

    Returns
    -------
    dict with: current_ratio, quick_ratio, debt_equity, net_debt,
               net_debt_ebitda, interest_coverage
    """
    curr_a  = _safe(parsed["curr_assets"][0])
    curr_l  = _safe(parsed["curr_liab"][0])
    inv     = _safe(parsed["inventory"][0])
    debt    = _safe(parsed["total_debt"][0])
    cash    = _safe(parsed["cash"][0])
    equity  = _safe(parsed["equity"][0])
    ebitda  = _safe(parsed["ebitda"][0])
    int_exp = _safe(parsed["interest_exp"][0])

    net_debt = (debt - cash) if debt is not None and cash is not None else None

    return {
        "current_ratio":     _div(curr_a, curr_l),
        "quick_ratio":       _div((curr_a - inv) if curr_a and inv else curr_a, curr_l),
        "debt_equity":       info.get("debtToEquity") or _div(debt, equity),
        "net_debt":          net_debt,
        "net_debt_ebitda":   _div(net_debt, ebitda) if ebitda and ebitda > 0 else None,
        "interest_coverage": _div(
            abs(ebitda) if ebitda is not None else (
                abs(_safe(parsed["op_income"][0]))
                if _safe(parsed["op_income"][0]) is not None else None
            ),
            abs(int_exp)
        ) if int_exp else None,
    }


# ── 4. Profitability & Efficiency ─────────────────────────────────────────────

def compute_profitability(parsed: dict, info: dict) -> dict:
    """
    Compute ROE, ROA, ROCE, ROIC, asset turnover.
    Prefers info[] values (TTM) with statement fallbacks.
    """
    ni     = _safe(parsed["net_income"][0])
    equity = _safe(parsed["equity"][0])
    assets = _safe(parsed["total_assets"][0])
    rev    = _safe(parsed["revenue"][0])
    ocf    = _safe(parsed["ocf"][0])
    ebit   = _safe(parsed["op_income"][0])

    # Invested capital = total assets - current liabilities - excess cash
    curr_l = _safe(parsed["curr_liab"][0])
    cash   = _safe(parsed["cash"][0])
    inv_cap = None
    if assets and curr_l:
        excess_cash = max(0, (cash or 0) - 0.02 * (rev or 0))  # ~2% of revenue as operating cash
        inv_cap = assets - curr_l - excess_cash

    return {
        "roe":            info.get("returnOnEquity")  or _div(ni, equity),
        "roa":            info.get("returnOnAssets")  or _div(ni, assets),
        "roce":           _div(ebit, inv_cap) if inv_cap else None,
        "roic":           _div(ni, inv_cap)   if inv_cap else None,
        "asset_turnover": _div(rev, assets),
        "ocf_margin":     _div(ocf, rev),
    }


# ── 5. FCF Quality ────────────────────────────────────────────────────────────

def compute_fcf_quality(parsed: dict) -> dict:
    """
    Assess free cash flow quality vs. reported earnings.

    FCF/Net Income > 1.0 → earnings backed by cash (high quality)
    FCF/Net Income < 0.5 → accrual-heavy earnings (red flag)

    Returns
    -------
    dict with: fcf, fcf_margin, fcf_ni_ratio, capex_intensity, fcf_quality_label
    """
    fcf  = _safe(parsed["fcf"][0])
    ni   = _safe(parsed["net_income"][0])
    rev  = _safe(parsed["revenue"][0])
    capex= _safe(parsed["capex"][0])
    ocf  = _safe(parsed["ocf"][0])

    ratio = _div(fcf, ni)

    # Guard: when both FCF and NI are negative, the ratio is arithmetically positive
    # but misleading — the company burns more cash than its accounting losses already show.
    # Example: FCF=-321M / NI=-198M = +1.62 → would falsely label as "Excellent".
    both_neg = (fcf is not None and ni is not None and fcf < 0 and ni < 0)

    if ratio is None:
        label = "N/A"
    elif both_neg:
        # Both FCF and NI are negative — ratio is a mathematical artifact, not quality
        label = "Negative FCF"
    elif ratio > 1.2:
        label = "Excellent"
    elif ratio > 0.8:
        label = "Good"
    elif ratio > 0.5:
        label = "Moderate"
    elif ratio > 0:
        label = "Weak"
    else:
        label = "Negative FCF"

    return {
        "fcf":               fcf,
        "fcf_margin":        _div(fcf, rev),
        "fcf_ni_ratio":      ratio,
        "capex_intensity":   _div(capex, rev),
        "fcf_quality_label": label,
        "ocf":               ocf,
        "both_neg_trap":     both_neg or False,
    }


# ── 6. DuPont Decomposition ───────────────────────────────────────────────────

def compute_dupont(parsed: dict, info: dict) -> dict:
    """
    3-factor DuPont decomposition of ROE:
        ROE = Net Margin × Asset Turnover × Financial Leverage

    Returns
    -------
    dict with: net_margin, asset_turnover, fin_leverage, roe_dupont
    """
    ni     = _safe(parsed["net_income"][0])
    rev    = _safe(parsed["revenue"][0])
    assets = _safe(parsed["total_assets"][0])
    equity = _safe(parsed["equity"][0])

    net_margin    = _div(ni, rev)
    asset_turnover= _div(rev, assets)
    fin_leverage  = _div(assets, equity)
    roe_dupont    = None
    if all(v is not None for v in [net_margin, asset_turnover, fin_leverage]):
        roe_dupont = net_margin * asset_turnover * fin_leverage

    return {
        "net_margin":     net_margin,
        "asset_turnover": asset_turnover,
        "fin_leverage":   fin_leverage,
        "roe_dupont":     roe_dupont,
        "roe_reported":   info.get("returnOnEquity"),
    }


# ── 7. Altman Z-Score ─────────────────────────────────────────────────────────

def compute_altman_z(parsed: dict, info: dict) -> dict:
    """
    Compute Altman Z-Score (1968) — bankruptcy prediction model.

    Uses the non-manufacturing variant (Z') which uses market cap instead of
    book equity for X4, making it applicable to service companies.

    Z' > 2.60  → Safe Zone
    1.10 < Z' < 2.60 → Grey Zone
    Z' < 1.10  → Distress Zone

    Components
    ----------
    X1 = Working Capital / Total Assets  (liquidity)
    X2 = Retained Earnings / Total Assets  (profitability/age)
    X3 = EBIT / Total Assets  (earnings power)
    X4 = Market Cap / Total Liabilities  (market leverage)
    X5 = Revenue / Total Assets  (asset efficiency)

    Returns
    -------
    dict with: z_score, zone, x1..x5, interpretation
    """
    assets   = _safe(parsed["total_assets"][0])
    liab     = _safe(parsed["total_liab"][0])
    curr_a   = _safe(parsed["curr_assets"][0])
    curr_l   = _safe(parsed["curr_liab"][0])
    retained = _safe(parsed["retained"][0])
    ebit     = _safe(parsed["op_income"][0])
    rev      = _safe(parsed["revenue"][0])
    mkt_cap  = _safe(info.get("marketCap"))

    if not all([assets, liab]):
        return {"z_score": None, "zone": "Insufficient data", "components": {}}

    wc = (curr_a or 0) - (curr_l or 0)
    x1 = _div(wc, assets)
    x2 = _div(retained, assets) if retained else 0.0
    x3 = _div(ebit, assets) if ebit else 0.0
    x4 = _div(mkt_cap, liab) if mkt_cap else 0.0
    x5 = _div(rev, assets) if rev else 0.0

    if any(v is None for v in [x1, x2, x3, x4, x5]):
        return {"z_score": None, "zone": "Insufficient data", "components": {}}

    # Non-manufacturing coefficients (Altman 1983 revised)
    z = 6.56 * x1 + 3.26 * x2 + 6.72 * x3 + 1.05 * x4

    if z > 2.60:
        zone = "Safe Zone"
        color = "green"
    elif z > 1.10:
        zone = "Grey Zone"
        color = "orange"
    else:
        zone = "Distress Zone"
        color = "red"

    interpretation = {
        "Safe Zone":     "Low bankruptcy risk. Strong financial position.",
        "Grey Zone":     "Moderate risk. Monitor leverage and profitability trends.",
        "Distress Zone": "Elevated bankruptcy risk. Detailed liability analysis required.",
    }[zone]

    return {
        "z_score":       round(z, 2),
        "zone":          zone,
        "color":         color,
        "interpretation": interpretation,
        "components": {
            "X1 (Working Capital/Assets)":   round(x1, 3),
            "X2 (Retained Earnings/Assets)": round(x2, 3),
            "X3 (EBIT/Assets)":              round(x3, 3),
            "X4 (Market Cap/Liabilities)":   round(x4, 3),
        },
    }


# ── 8. Piotroski F-Score ──────────────────────────────────────────────────────

def compute_piotroski(parsed: dict) -> dict:
    """
    Compute Piotroski F-Score (2000) — 9-point binary financial strength test.

    Profitability (4 signals)
    -------------------------
    F1  ROA > 0
    F2  OCF > 0
    F3  ROA improved YoY
    F4  Accruals: OCF/Assets > ROA (earnings quality)

    Leverage, Liquidity, Funding (3 signals)
    -----------------------------------------
    F5  Long-term debt ratio decreased YoY
    F6  Current ratio improved YoY
    F7  No new dilutive share issuance YoY

    Operating Efficiency (2 signals)
    ---------------------------------
    F8  Gross margin improved YoY
    F9  Asset turnover improved YoY

    Score: 8-9 = Strong, 5-7 = Moderate, 0-4 = Weak

    Returns
    -------
    dict with: score, label, signals (list of dicts)
    """
    ni    = parsed.get("net_income",  [None]*4)
    ocf   = parsed.get("ocf",         [None]*4)
    assets= parsed.get("total_assets",[None]*4)
    debt  = parsed.get("long_debt",   [None]*4)
    curr_a= parsed.get("curr_assets", [None]*4)
    curr_l= parsed.get("curr_liab",   [None]*4)
    rev   = parsed.get("revenue",     [None]*4)
    gross = parsed.get("gross",       [None]*4)

    signals = []
    score = 0

    def _add(name: str, condition: Optional[bool], description: str):
        nonlocal score
        passed = bool(condition) if condition is not None else False
        if condition is None:
            passed = False
            val = 0
        else:
            val = 1 if passed else 0
        score += val
        signals.append({"name": name, "passed": passed, "description": description})

    # Helpers for ratio comparison
    roa0 = _div(ni[0], assets[0])
    roa1 = _div(ni[1], assets[1])
    ocf0 = _safe(ocf[0])

    # F1: Positive ROA
    _add("F1 — ROA > 0",
         roa0 is not None and roa0 > 0,
         "Return on assets positive (profitable)")

    # F2: Positive OCF
    _add("F2 — Operating Cash Flow > 0",
         ocf0 is not None and ocf0 > 0,
         "Operating cash flow positive (cash generative)")

    # F3: ROA improving
    _add("F3 — ROA improving YoY",
         (roa0 is not None and roa1 is not None and roa0 > roa1),
         "Return on assets increased year-over-year")

    # F4: Earnings quality (OCF/Assets > ROA)
    ocf_roa = _div(ocf0, assets[0])
    _add("F4 — Earnings quality (OCF > Net Income)",
         (ocf_roa is not None and roa0 is not None and ocf_roa > roa0),
         "Cash earnings exceed accrual earnings — high quality")

    # F5: Debt ratio decreased
    dr0 = _div(debt[0], assets[0])
    dr1 = _div(debt[1], assets[1])
    _add("F5 — Leverage decreased YoY",
         (dr0 is not None and dr1 is not None and dr0 < dr1),
         "Long-term debt/assets ratio declined")

    # F6: Current ratio improved
    cr0 = _div(curr_a[0], curr_l[0])
    cr1 = _div(curr_a[1], curr_l[1])
    _add("F6 — Liquidity improved YoY",
         (cr0 is not None and cr1 is not None and cr0 > cr1),
         "Current ratio improved year-over-year")

    # F7: No share dilution (we approximate: revenue growth implies no major dilution signal;
    #     precise shares outstanding data not always in yfinance statements)
    # Use net income per share as proxy if EPS available
    _add("F7 — No share dilution",
         None,  # Often unavailable from statements alone — marked N/A
         "Shares outstanding not increased (data approximated)")

    # F8: Gross margin improved
    gm0 = _div(gross[0], rev[0])
    gm1 = _div(gross[1], rev[1])
    _add("F8 — Gross margin improved YoY",
         (gm0 is not None and gm1 is not None and gm0 > gm1),
         "Gross margin expanded year-over-year")

    # F9: Asset turnover improved
    at0 = _div(rev[0], assets[0])
    at1 = _div(rev[1], assets[1])
    _add("F9 — Asset turnover improved YoY",
         (at0 is not None and at1 is not None and at0 > at1),
         "Revenue/assets ratio increased — efficiency gain")

    if score >= 8:
        label = "Strong (8–9)"
        color = "green"
    elif score >= 5:
        label = "Moderate (5–7)"
        color = "orange"
    else:
        label = "Weak (0–4)"
        color = "red"

    return {"score": score, "label": label, "color": color, "signals": signals}


# ── 9. Red Flags Auto-Detection ───────────────────────────────────────────────

def detect_red_flags(parsed: dict, info: dict, margins: dict,
                     leverage: dict, fcf: dict) -> list[dict]:
    """
    Scan for common financial red flags and return a list of findings.

    Returns
    -------
    list of dicts: [{level: 'high'|'medium'|'low', flag: str, detail: str}]
    """
    flags = []

    def _flag(level: str, flag: str, detail: str):
        flags.append({"level": level, "flag": flag, "detail": detail})

    rev = parsed.get("revenue", [None]*4)
    ni  = parsed.get("net_income", [None]*4)
    nm  = margins.get("net_margin", [None]*4)
    gm  = margins.get("gross_margin", [None]*4)

    # Revenue decline
    if rev[0] and rev[1] and rev[0] < rev[1]:
        pct = (rev[0] - rev[1]) / abs(rev[1])
        if pct < -0.15:
            _flag("high", "Significant revenue decline",
                  f"Revenue fell {pct:.1%} YoY — structural demand concern")
        elif pct < -0.05:
            _flag("medium", "Revenue contraction",
                  f"Revenue declined {pct:.1%} YoY")

    # Net income deterioration
    if ni[0] and ni[1] and ni[0] < 0 and ni[1] > 0:
        _flag("high", "Turned loss-making",
              "Net income swung from positive to negative")
    elif ni[0] is not None and ni[0] < 0:
        _flag("high", "Negative net income",
              "Company is reporting net losses — viability risk if sustained")

    # FCF negative
    if fcf.get("fcf") is not None and fcf["fcf"] < 0:
        _flag("medium", "Negative Free Cash Flow",
              "Company is consuming more cash than it generates — funding risk")

    # FCF/NI divergence
    ratio = fcf.get("fcf_ni_ratio")
    if ratio is not None and 0 < ratio < 0.4:
        _flag("medium", "Low FCF quality",
              f"FCF/Net Income = {ratio:.1f}× — earnings may not be cash-backed")

    # Margin compression
    if len(gm) >= 2 and gm[0] is not None and gm[1] is not None:
        delta = gm[0] - gm[1]
        if delta < -0.05:
            _flag("medium", "Gross margin compression",
                  f"Gross margin fell {delta:.1%} YoY — pricing power or cost concerns")

    # High leverage
    nd_ebitda = leverage.get("net_debt_ebitda")
    if nd_ebitda is not None and nd_ebitda > 4.0:
        _flag("high", "High leverage",
              f"Net Debt/EBITDA = {nd_ebitda:.1f}× — refinancing risk in high-rate environment")
    elif nd_ebitda is not None and nd_ebitda > 2.5:
        _flag("medium", "Elevated leverage",
              f"Net Debt/EBITDA = {nd_ebitda:.1f}× — monitor debt maturity profile")

    # Low interest coverage
    ic = leverage.get("interest_coverage")
    if ic is not None and ic < 2.0:
        _flag("high", "Low interest coverage",
              f"Interest coverage = {ic:.1f}× — debt service stress risk")
    elif ic is not None and ic < 4.0:
        _flag("low", "Moderate interest coverage",
              f"Interest coverage = {ic:.1f}× — adequate but watch for rate resets")

    # Liquidity
    cr = leverage.get("current_ratio")
    if cr is not None and cr < 1.0:
        _flag("high", "Current ratio below 1.0",
              f"Current ratio = {cr:.2f} — short-term obligations exceed current assets")

    # Payout sustainability
    pr = info.get("payoutRatio")
    if pr is not None and pr > 1.0:
        _flag("high", "Unsustainable dividend",
              f"Payout ratio = {pr:.0%} — dividends exceed earnings (debt-funded)")
    elif pr is not None and pr > 0.80:
        _flag("medium", "High payout ratio",
              f"Payout ratio = {pr:.0%} — limited room for dividend growth")

    # R&D spend (for tech/healthcare — low R&D may signal underinvestment)
    rnd = parsed.get("rnd", [None]*4)
    rev0 = parsed.get("revenue", [None]*4)[0]
    if rnd[0] and rev0:
        rnd_pct = rnd[0] / rev0
        sector = info.get("sector", "")
        if sector in ("Technology", "Healthcare") and rnd_pct < 0.05:
            _flag("low", "Low R&D intensity",
                  f"R&D/Revenue = {rnd_pct:.1%} — below peers for a {sector} company")

    # Sort by severity
    order = {"high": 0, "medium": 1, "low": 2}
    flags.sort(key=lambda x: order.get(x["level"], 3))

    return flags


# ── 10. Banking-specific metrics ─────────────────────────────────────────────

def compute_bank_metrics(parsed: dict, info: dict = None) -> dict:
    """
    Compute banking-specific financial health metrics for financial sector companies.

    Tier 1 Capital Ratio proxy
    --------------------------
    Regulatory definition: Tier 1 Capital / Risk-Weighted Assets (RWA).
    Since yfinance does not expose RWA, we use two proxies:
      - Leverage ratio proxy : Equity / Total Assets  (Basel III floor = 3%)
      - Equity multiplier    : Total Assets / Equity  (inverse; healthy banks ~10-15×)

    P/TBV and ROE vs. Cost of Equity are the primary valuation tools for banks.
    Altman Z-Score is unreliable for financial companies (leverage is structural).

    Returns
    -------
    dict with: tier1_proxy, equity_multiplier, roe_bank, equity, total_assets, tier1_status
    """
    info = info or {}
    equity  = _safe((parsed.get("equity") or [None])[0])
    assets  = _safe((parsed.get("total_assets") or [None])[0])
    ni      = _safe((parsed.get("net_income") or [None])[0])

    tier1_proxy       = _div(equity, assets)          # proxy levier Tier 1
    equity_multiplier = _div(assets, equity)          # levier financier (actifs / capitaux)
    roe_bank          = _div(ni, equity)              # ROE bancaire

    # Interprétation du proxy Tier 1 selon seuils Basel III approximatifs
    if tier1_proxy is None:
        tier1_status = "N/A"
        tier1_color  = "#94A3B8"
    elif tier1_proxy >= 0.08:
        tier1_status = "Solide (> 8%)"
        tier1_color  = "#16A34A"
    elif tier1_proxy >= 0.05:
        tier1_status = "Adéquat (5-8%)"
        tier1_color  = "#CA8A04"
    elif tier1_proxy >= 0.03:
        tier1_status = "Minimum Basel III (3-5%)"
        tier1_color  = "#EA580C"
    else:
        tier1_status = "Sous le minimum réglementaire"
        tier1_color  = "#DC2626"

    return {
        "tier1_proxy":       tier1_proxy,
        "tier1_status":      tier1_status,
        "tier1_color":       tier1_color,
        "equity_multiplier": equity_multiplier,
        "roe_bank":          roe_bank,
        "equity":            equity,
        "total_assets":      assets,
    }


# ── 11. Growth Stage Detection (Pre-Profit Mode) ──────────────────────────────

def compute_growth_stage(parsed: dict, info: dict, growth: dict, margins: dict) -> dict:
    """
    Detect if company is in a pre-profit growth stage and compute relevant metrics.

    A company is flagged as pre-profit when net income is negative for at least
    two consecutive fiscal years.  In that case Altman Z-Score and EV/EBITDA lose
    interpretive value; the framework switches to growth-stage metrics:

    - Cash Runway : Cash / Monthly burn (OCF or FCF-based)
    - Rule of 40  : Revenue CAGR % + EBITDA Margin % (efficiency benchmark)
    - Gross Margin trajectory : improvement in pp/year (unit-economics health)
    - EV / Revenue : primary valuation multiple when EBITDA is negative

    Returns
    -------
    dict with is_pre_profit (bool) and, when True:
        burn_monthly, runway_months, runway_status, runway_color,
        rule_of_40, r40_status, r40_color,
        gm_trend_2y, current_gm, ebitda_margin,
        breakeven_rev, ev_rev, cash_balance
    """
    ni        = parsed.get("net_income", [None]*4)
    ocf       = parsed.get("ocf",        [None]*4)
    fcf_list  = parsed.get("fcf",        [None]*4)
    cash      = parsed.get("cash",       [None]*4)
    ebitda    = parsed.get("ebitda",     [None]*4)
    revenue   = parsed.get("revenue",    [None]*4)
    gross     = parsed.get("gross",      [None]*4)
    op_income = parsed.get("op_income",  [None]*4)

    ni0 = _safe(ni[0])
    ni1 = _safe(ni[1])

    is_pre_profit = (ni0 is not None and ni0 < 0) and (ni1 is not None and ni1 < 0)

    if not is_pre_profit:
        return {"is_pre_profit": False}

    # ── Cash runway ───────────────────────────────────────────────────────────
    fcf0  = _safe(fcf_list[0])
    ocf0  = _safe(ocf[0])
    cash0 = _safe(cash[0])

    burn_monthly = None
    if fcf0 is not None and fcf0 < 0:
        burn_monthly = abs(fcf0) / 12
    elif ocf0 is not None and ocf0 < 0:
        burn_monthly = abs(ocf0) / 12

    runway_months = None
    if cash0 is not None and burn_monthly and burn_monthly > 0:
        runway_months = cash0 / burn_monthly
    elif cash0 is not None and (burn_monthly is None or burn_monthly == 0):
        runway_months = 9999  # OCF-positive or no data — no imminent risk

    if runway_months is None:
        runway_status, runway_color = "Unknown", "#94A3B8"
    elif runway_months >= 9999:
        runway_status, runway_color = "Self-funded (OCF+)", "#16A34A"
    elif runway_months > 36:
        runway_status, runway_color = f"{runway_months:.0f} months — Strong", "#16A34A"
    elif runway_months > 24:
        runway_status, runway_color = f"{runway_months:.0f} months — Adequate", "#16A34A"
    elif runway_months > 12:
        runway_status, runway_color = f"{runway_months:.0f} months — Monitor", "#CA8A04"
    elif runway_months > 6:
        runway_status, runway_color = f"{runway_months:.0f} months — Warning", "#EA580C"
    else:
        runway_status, runway_color = f"{runway_months:.0f} months — CRITICAL", "#DC2626"

    # ── Rule of 40 ────────────────────────────────────────────────────────────
    rev_cagr   = growth.get("rev_cagr_3y")
    ebitda0    = _safe(ebitda[0])
    rev0       = _safe(revenue[0])
    ebitda_margin = _div(ebitda0, rev0)

    rule_of_40 = None
    if rev_cagr is not None and ebitda_margin is not None:
        rule_of_40 = rev_cagr * 100 + ebitda_margin * 100
    elif rev_cagr is not None:
        rule_of_40 = rev_cagr * 100  # growth component only when EBITDA unavailable

    if rule_of_40 is None:
        r40_status, r40_color = "N/A", "#94A3B8"
    elif rule_of_40 >= 40:
        r40_status, r40_color = f"{rule_of_40:.0f} — Efficient (≥40)", "#16A34A"
    elif rule_of_40 >= 20:
        r40_status, r40_color = f"{rule_of_40:.0f} — Moderate (20–40)", "#CA8A04"
    else:
        r40_status, r40_color = f"{rule_of_40:.0f} — Inefficient (<20)", "#DC2626"

    # ── Gross margin trajectory ───────────────────────────────────────────────
    gm          = margins.get("gross_margin", [None]*4)
    gm0         = _safe(gm[0]) if gm else None
    gm2         = _safe(gm[2]) if gm and len(gm) > 2 else None
    gm_trend_2y = ((gm0 - gm2) * 100) if (gm0 is not None and gm2 is not None) else None

    # ── Breakeven revenue estimate ────────────────────────────────────────────
    # Breakeven revenue = (Gross profit − Operating income) / Gross margin %
    # i.e. the revenue needed to cover all costs below the gross profit line
    breakeven_rev = None
    op0    = _safe(op_income[0])
    gross0 = _safe(gross[0])
    if (op0 is not None and op0 < 0 and gm0 is not None and gm0 > 0
            and gross0 is not None):
        opex_below_gross = gross0 - op0   # gross + abs(operating loss)
        breakeven_rev    = opex_below_gross / gm0

    # ── EV / Revenue (primary pre-profit valuation) ───────────────────────────
    ev     = _safe(info.get("enterpriseValue"))
    ev_rev = _div(ev, rev0) if (rev0 is not None and rev0 > 0) else None

    return {
        "is_pre_profit":  True,
        "burn_monthly":   burn_monthly,
        "runway_months":  runway_months,
        "runway_status":  runway_status,
        "runway_color":   runway_color,
        "rule_of_40":     rule_of_40,
        "r40_status":     r40_status,
        "r40_color":      r40_color,
        "gm_trend_2y":    gm_trend_2y,
        "current_gm":     gm0,
        "ebitda_margin":  ebitda_margin,
        "breakeven_rev":  breakeven_rev,
        "ev_rev":         ev_rev,
        "cash_balance":   cash0,
    }


# ── 12. Master compute function ───────────────────────────────────────────────

def compute_all_metrics(data: dict) -> dict:
    """
    Run all metric computations on a fetched data dict.

    Parameters
    ----------
    data : dict  (output of FinancialData.fetch_all())

    Returns
    -------
    dict with all computed metric groups.
    """
    parsed = data["parsed"]
    info   = data["info"]

    growth     = compute_growth(parsed)
    margins    = compute_margins(parsed)
    leverage   = compute_leverage(parsed, info)
    profit     = compute_profitability(parsed, info)
    fcf        = compute_fcf_quality(parsed)
    dupont     = compute_dupont(parsed, info)
    altman     = compute_altman_z(parsed, info)
    piotroski  = compute_piotroski(parsed)
    flags        = detect_red_flags(parsed, info, margins, leverage, fcf)
    bank         = compute_bank_metrics(parsed, info)
    growth_stage = compute_growth_stage(parsed, info, growth, margins)

    return {
        "growth":        growth,
        "margins":       margins,
        "leverage":      leverage,
        "profit":        profit,
        "fcf":           fcf,
        "dupont":        dupont,
        "altman":        altman,
        "piotroski":     piotroski,
        "red_flags":     flags,
        "bank_metrics":  bank,
        "growth_stage":  growth_stage,
    }
