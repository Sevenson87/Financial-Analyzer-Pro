"""
report.py — HTML Report Generator
====================================
Produces a professional self-contained HTML financial report.
All charts are embedded as base64 PNG — no external files required.
"""

import io
import base64
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from datetime import datetime
from typing import Optional


# ── Style constants ──────────────────────────────────────────────────────────
PRO = {
    "navy":    "#1A2E52",
    "gold":    "#B8912A",
    "green":   "#16A34A",
    "red":     "#DC2626",
    "orange":  "#D97706",
    "bg":      "#FFFFFF",
    "card":    "#F8FAFC",
    "border":  "#E2E8F0",
    "text":    "#1E293B",
    "muted":   "#64748B",
    "grid":    "#F1F5F9",
}


# ── Formatting helpers ────────────────────────────────────────────────────────

def _fmt_large(v, default="N/A") -> str:
    """Format large numbers: 1B, 450M, 12K etc."""
    if v is None:
        return default
    v = float(v)
    if abs(v) >= 1e12:
        return f"${v/1e12:.2f}T"
    if abs(v) >= 1e9:
        return f"${v/1e9:.2f}B"
    if abs(v) >= 1e6:
        return f"${v/1e6:.1f}M"
    if abs(v) >= 1e3:
        return f"${v/1e3:.1f}K"
    return f"${v:.0f}"


def _fmt_pct(v, default="N/A", signed=False) -> str:
    if v is None:
        return default
    s = "+" if signed and v > 0 else ""
    return f"{s}{v:.1%}"


def _fmt_x(v, default="N/A") -> str:
    if v is None:
        return default
    return f"{v:.1f}×"


def _color_val(v, good_above=None, bad_below=None, neutral_range=None) -> str:
    """Return CSS color class based on value thresholds."""
    if v is None:
        return "neutral"
    if good_above is not None and v >= good_above:
        return "good"
    if bad_below is not None and v <= bad_below:
        return "bad"
    return "neutral"


def _b64_chart(fig) -> str:
    """Convert matplotlib figure to base64 PNG string."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    buf.seek(0)
    encoded = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return f"data:image/png;base64,{encoded}"


def _style_ax(ax, title="", xlabel="", ylabel=""):
    ax.set_title(title, fontsize=11, fontweight="bold", color=PRO["text"], pad=10)
    ax.set_xlabel(xlabel, fontsize=9, color=PRO["muted"])
    ax.set_ylabel(ylabel, fontsize=9, color=PRO["muted"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(PRO["border"])
    ax.spines["bottom"].set_color(PRO["border"])
    ax.tick_params(colors=PRO["muted"], labelsize=8)
    ax.yaxis.grid(True, color=PRO["grid"], linestyle="--", alpha=0.7)
    ax.set_axisbelow(True)


# ── Chart generators ──────────────────────────────────────────────────────────

def _chart_revenue_income(parsed: dict) -> str:
    years = parsed["years"]
    rev   = [v / 1e9 if v else 0 for v in parsed["revenue"]]
    ni    = [v / 1e9 if v else 0 for v in parsed["net_income"]]

    # Reverse to chronological order
    years, rev, ni = years[::-1], rev[::-1], ni[::-1]

    fig, ax1 = plt.subplots(figsize=(7, 4.0), facecolor=PRO["bg"])
    x = np.arange(len(years))
    w = 0.35
    bars1 = ax1.bar(x - w/2, rev, w, color=PRO["navy"], alpha=0.85, label="Revenue", zorder=3)
    bars2 = ax1.bar(x + w/2, ni,  w, color=PRO["gold"], alpha=0.85, label="Net Income", zorder=3)
    ax1.set_xticks(x)
    ax1.set_xticklabels(years, fontsize=9)
    _style_ax(ax1, "Revenue vs Net Income ($B)", "", "$B")
    # Value labels
    for bar in bars1:
        h = bar.get_height()
        if h:
            ax1.text(bar.get_x() + bar.get_width()/2, h + max(rev)*0.01,
                     f"{h:.1f}", ha="center", va="bottom", fontsize=7.5, color=PRO["muted"])
    for bar in bars2:
        h = bar.get_height()
        if h:
            ax1.text(bar.get_x() + bar.get_width()/2, h + max(rev)*0.01,
                     f"{h:.1f}", ha="center", va="bottom", fontsize=7.5, color=PRO["muted"])
    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.0),
               ncol=2, fontsize=8, framealpha=0, handlelength=1.5)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    return _b64_chart(fig)


def _chart_margins(parsed: dict, margins: dict) -> str:
    years = parsed["years"][::-1]
    gm = [(v * 100 if v else None) for v in margins["gross_margin"][::-1]]
    om = [(v * 100 if v else None) for v in margins["op_margin"][::-1]]
    nm = [(v * 100 if v else None) for v in margins["net_margin"][::-1]]

    fig, ax = plt.subplots(figsize=(7, 4.0), facecolor=PRO["bg"])
    x = range(len(years))

    def _plot_line(data, color, label):
        clean_x = [i for i, v in enumerate(data) if v is not None]
        clean_y = [v for v in data if v is not None]
        if clean_x:
            ax.plot(clean_x, clean_y, "o-", color=color, linewidth=2,
                    markersize=5, label=label, zorder=3)

    _plot_line(gm, PRO["navy"],  "Gross Margin")
    _plot_line(om, PRO["gold"],  "Operating Margin")
    _plot_line(nm, PRO["green"], "Net Margin")

    ax.set_xticks(list(x))
    ax.set_xticklabels(years, fontsize=9)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    _style_ax(ax, "Profit Margin Trends", "", "%")
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.0),
               ncol=3, fontsize=8, framealpha=0, handlelength=1.5)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    return _b64_chart(fig)


def _chart_fcf(parsed: dict) -> str:
    years = parsed["years"][::-1]
    ocf   = [(v / 1e9 if v else 0) for v in parsed["ocf"][::-1]]
    fcf   = [(v / 1e9 if v else 0) for v in parsed["fcf"][::-1]]
    ni    = [(v / 1e9 if v else 0) for v in parsed["net_income"][::-1]]

    fig, ax = plt.subplots(figsize=(7, 4.0), facecolor=PRO["bg"])
    x = np.arange(len(years))
    w = 0.26
    ax.bar(x - w,   ocf, w, color=PRO["navy"],  alpha=0.8, label="Operating CF", zorder=3)
    ax.bar(x,       fcf, w, color=PRO["green"], alpha=0.8, label="Free Cash Flow", zorder=3)
    ax.bar(x + w,   ni,  w, color=PRO["gold"],  alpha=0.8, label="Net Income", zorder=3)
    ax.axhline(0, color=PRO["muted"], linewidth=0.8, linestyle="--")
    ax.set_xticks(x)
    ax.set_xticklabels(years, fontsize=9)
    _style_ax(ax, "Cash Flow vs Earnings ($B)", "", "$B")
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.0),
               ncol=3, fontsize=8, framealpha=0, handlelength=1.5)
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    return _b64_chart(fig)


def _chart_price_vs_spy(prices_df, spy_df) -> Optional[str]:
    """Price performance chart vs SPY, normalized to 100."""
    try:
        if prices_df is None or prices_df.empty:
            return None
        s = prices_df["Close"].dropna()
        if s.empty:
            return None

        fig, ax = plt.subplots(figsize=(7, 4.0), facecolor=PRO["bg"])
        norm_s = s / s.iloc[0] * 100
        ax.plot(norm_s.index, norm_s.values, color=PRO["navy"], linewidth=1.8,
                label="Stock", zorder=3)

        if spy_df is not None and not spy_df.empty:
            spy = spy_df["Close"].reindex(s.index, method="ffill").dropna()
            if not spy.empty:
                norm_spy = spy / spy.iloc[0] * 100
                ax.plot(norm_spy.index, norm_spy.values, color=PRO["muted"],
                        linewidth=1.2, linestyle="--", label="SPY", zorder=2)

        ax.axhline(100, color=PRO["border"], linewidth=0.8, linestyle=":")
        _style_ax(ax, "5Y Price Performance (Base = 100)", "", "Index")
        handles, labels = ax.get_legend_handles_labels()
        fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 1.0),
                   ncol=2, fontsize=8, framealpha=0, handlelength=1.5)
        fig.tight_layout(rect=[0, 0, 1, 0.88])
        return _b64_chart(fig)
    except Exception:
        return None


# ── CSS ───────────────────────────────────────────────────────────────────────

def _css() -> str:
    return """
<style>
:root {
  --navy:   #1A2E52;
  --gold:   #B8912A;
  --green:  #16A34A;
  --red:    #DC2626;
  --orange: #D97706;
  --bg:     #FFFFFF;
  --card:   #F8FAFC;
  --border: #E2E8F0;
  --text:   #1E293B;
  --muted:  #64748B;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Segoe UI', Arial, sans-serif; background: #F1F5F9; color: var(--text); font-size: 13px; }

/* Header */
.report-header {
  background: linear-gradient(135deg, var(--navy) 0%, #243B6B 100%);
  color: white; padding: 36px 48px 28px;
}
.report-header .ticker-badge {
  display: inline-block; background: var(--gold); color: white;
  padding: 4px 14px; border-radius: 20px; font-size: 12px; font-weight: 700;
  letter-spacing: 1px; margin-bottom: 10px;
}
.report-header h1 { font-size: 28px; font-weight: 700; margin-bottom: 6px; }
.report-header .meta { font-size: 13px; opacity: 0.75; margin-bottom: 4px; }
.report-header .date { font-size: 11px; opacity: 0.55; margin-top: 8px; }
.header-stats { display: flex; gap: 32px; margin-top: 20px; flex-wrap: wrap; }
.header-stat { border-left: 2px solid rgba(255,255,255,0.25); padding-left: 14px; }
.header-stat .label { font-size: 10px; opacity: 0.65; text-transform: uppercase; letter-spacing: 0.8px; }
.header-stat .value { font-size: 17px; font-weight: 700; margin-top: 2px; }

/* Layout */
.content { max-width: 1100px; margin: 0 auto; padding: 24px 20px 48px; }
.section  { background: var(--bg); border: 1px solid var(--border); border-radius: 10px;
             margin-bottom: 20px; overflow: hidden; }
.section-title {
  background: var(--card); border-bottom: 1px solid var(--border);
  padding: 14px 24px; font-size: 13px; font-weight: 700;
  text-transform: uppercase; letter-spacing: 0.8px; color: var(--navy);
}
.section-body { padding: 20px 24px; }

/* Metric cards */
.card-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 14px; }
.metric-card {
  background: var(--card); border: 1px solid var(--border);
  border-radius: 8px; padding: 16px; position: relative; overflow: hidden;
}
.metric-card::before {
  content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px;
  background: var(--navy);
}
.metric-card.good::before  { background: var(--green); }
.metric-card.bad::before   { background: var(--red); }
.metric-card.warn::before  { background: var(--orange); }
.metric-card .card-label { font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.6px; }
.metric-card .card-value { font-size: 22px; font-weight: 700; color: var(--text); margin: 6px 0 2px; }
.metric-card .card-sub   { font-size: 10px; color: var(--muted); }

/* Tables */
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { background: var(--card); color: var(--navy); font-weight: 600; padding: 9px 12px;
     text-align: right; border-bottom: 2px solid var(--border); }
th:first-child { text-align: left; }
td { padding: 8px 12px; border-bottom: 1px solid var(--border); text-align: right; }
td:first-child { text-align: left; font-weight: 500; color: var(--text); }
tr:hover td { background: var(--card); }
tr:last-child td { border-bottom: none; }
.row-group td { background: #EFF6FF; font-weight: 600; color: var(--navy); }

/* Color classes for table values */
.good { color: var(--green); font-weight: 600; }
.bad  { color: var(--red);   font-weight: 600; }
.warn { color: var(--orange); font-weight: 600; }
.neutral { color: var(--text); }

/* Signals list */
.signal-list { list-style: none; padding: 0; }
.signal-list li {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 0; border-bottom: 1px solid var(--border);
  font-size: 12px;
}
.signal-list li:last-child { border-bottom: none; }
.signal-dot {
  width: 20px; height: 20px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 10px; font-weight: 700; color: white; flex-shrink: 0;
}
.dot-pass { background: var(--green); }
.dot-fail { background: var(--red); }
.dot-na   { background: var(--muted); }

/* Red flags */
.flag-list { list-style: none; padding: 0; }
.flag-item {
  display: flex; gap: 12px; padding: 10px 14px; border-radius: 6px;
  margin-bottom: 8px; font-size: 12px;
}
.flag-high   { background: #FEF2F2; border-left: 3px solid var(--red); }
.flag-medium { background: #FFFBEB; border-left: 3px solid var(--orange); }
.flag-low    { background: #F0FDF4; border-left: 3px solid var(--green); }
.flag-title  { font-weight: 600; margin-bottom: 2px; }
.flag-detail { color: var(--muted); }

/* Bull/Bear thesis */
.thesis-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.thesis-card { border-radius: 8px; padding: 18px; }
.thesis-bull { background: #F0FDF4; border: 1px solid #BBF7D0; }
.thesis-bear { background: #FEF2F2; border: 1px solid #FECACA; }
.thesis-card h4 { font-size: 13px; font-weight: 700; margin-bottom: 12px; }
.thesis-bull h4 { color: var(--green); }
.thesis-bear h4 { color: var(--red); }
.thesis-card ul { list-style: none; padding: 0; }
.thesis-card ul li { padding: 5px 0; font-size: 12px; border-bottom: 1px solid rgba(0,0,0,0.05); }
.thesis-card ul li:last-child { border: none; }
.thesis-card ul li::before { content: '• '; font-weight: 700; }
.thesis-bull ul li::before { color: var(--green); }
.thesis-bear ul li::before { color: var(--red); }

/* Charts */
.chart-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.chart-wrap { text-align: center; }
.chart-wrap img { width: 100%; border-radius: 6px; }

/* Sector blocks */
.context-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.context-block { background: var(--card); border-radius: 6px; padding: 14px; border: 1px solid var(--border); }
.context-block h5 { font-size: 11px; font-weight: 700; color: var(--navy); text-transform: uppercase;
                     letter-spacing: 0.6px; margin-bottom: 8px; }
.context-block ul { list-style: none; padding: 0; }
.context-block ul li { font-size: 11.5px; padding: 4px 0; border-bottom: 1px solid var(--border);
                         color: var(--text); }
.context-block ul li:last-child { border: none; }
.context-block ul li::before { content: '→ '; color: var(--navy); font-weight: 700; }
.context-para { font-size: 12px; line-height: 1.6; color: var(--text); }

/* Peers table */
.peer-winner { color: var(--green); font-weight: 700; }

/* DuPont */
.dupont-row {
  display: flex; align-items: center; gap: 10px;
  padding: 12px 0; border-bottom: 1px solid var(--border);
}
.dupont-row:last-child { border: none; }
.dupont-label { width: 200px; font-size: 12px; color: var(--muted); }
.dupont-bar-wrap { flex: 1; background: var(--card); border-radius: 4px; height: 18px; overflow: hidden; }
.dupont-bar { height: 100%; background: var(--navy); border-radius: 4px; transition: width 0.3s; }
.dupont-value { width: 80px; text-align: right; font-size: 12px; font-weight: 600; color: var(--text); }

/* Footer */
.report-footer {
  text-align: center; padding: 24px; color: var(--muted);
  font-size: 11px; margin-top: 8px;
}

/* Altman gauge */
.z-score-wrap { display: flex; align-items: center; gap: 24px; padding: 16px 0; }
.z-score-number { font-size: 48px; font-weight: 800; }
.z-score-zone { font-size: 14px; font-weight: 700; margin-top: 4px; }
.z-score-zones { flex: 1; }
.z-bar { display: flex; height: 10px; border-radius: 5px; overflow: hidden; margin: 8px 0; }
.z-distress { flex: 1.1; background: var(--red); }
.z-grey     { flex: 1.5; background: var(--orange); }
.z-safe     { flex: 2;   background: var(--green); }
.z-marker   { font-size: 10px; color: var(--muted); display: flex; justify-content: space-between; }

@media (max-width: 700px) {
  .chart-grid, .thesis-grid, .context-grid { grid-template-columns: 1fr; }
  .header-stats { gap: 16px; }
  .report-header { padding: 20px 20px; }
  .content { padding: 12px 10px; }
}
</style>
"""


# ── HTML block builders ───────────────────────────────────────────────────────

def _header(info: dict, data: dict, m: dict) -> str:
    name      = info.get("longName") or info.get("shortName") or data["ticker"]
    ticker    = data["ticker"]
    sector    = info.get("sector", "—")
    industry  = info.get("industry", "—")
    country   = info.get("country", "—")
    mktcap    = _fmt_large(info.get("marketCap"))
    ev        = _fmt_large(info.get("enterpriseValue"))
    employees = f"{info.get('fullTimeEmployees', 0):,}" if info.get('fullTimeEmployees') else "—"
    price     = info.get("currentPrice") or info.get("regularMarketPrice") or info.get("previousClose")
    price_str = f"${price:.2f}" if price else "—"
    beta_str  = f"{info.get('beta'):.2f}" if info.get('beta') else "—"

    # Market cap sanity check: flag if market cap is >50× latest revenue (suspicious for unprofitable companies)
    rev_latest = None
    try:
        rev_latest = data.get("parsed", {}).get("revenue", [None])[0]
    except Exception:
        pass
    mktcap_raw = info.get("marketCap")
    mktcap_alert = ""
    if mktcap_raw and rev_latest and rev_latest > 0 and (mktcap_raw / rev_latest) > 50:
        mktcap_alert = (
            '<div style="background:#FEF9C3;border:1px solid #FDE047;border-radius:4px;'
            'padding:5px 12px;margin-top:10px;font-size:10.5px;color:#713F12;display:inline-block">'
            f'⚠️ <strong>Data quality alert:</strong> Market Cap/Revenue = '
            f'{mktcap_raw/rev_latest:.0f}× — verify that the stock price and market cap '
            'returned by the data source are correct before drawing conclusions.'
            '</div>'
        )

    return f"""
<div class="report-header">
  <div class="ticker-badge">{ticker}</div>
  <h1>{name}</h1>
  <div class="meta">{sector} · {industry} · {country}</div>
  <div class="date">Financial Analysis Report — Generated {datetime.now():%B %d, %Y}</div>
  <div class="header-stats">
    <div class="header-stat"><div class="label">Market Cap</div><div class="value">{mktcap}</div></div>
    <div class="header-stat"><div class="label">EV</div><div class="value">{ev}</div></div>
    <div class="header-stat"><div class="label">Stock Price</div><div class="value">{price_str}</div></div>
    <div class="header-stat"><div class="label">Beta</div><div class="value">{beta_str}</div></div>
    <div class="header-stat"><div class="label">Employees</div><div class="value">{employees}</div></div>
  </div>
  {mktcap_alert}
</div>
"""


def _exec_dashboard(data: dict, m: dict) -> str:
    info         = data["info"]
    growth       = m["growth"]
    margins      = m["margins"]
    leverage     = m["leverage"]
    fcf          = m["fcf"]
    piotroski    = m["piotroski"]
    altman       = m["altman"]
    gs           = m.get("growth_stage", {})
    is_pp        = gs.get("is_pre_profit", False)

    rev_cagr = growth.get("rev_cagr_3y")
    net_m    = margins["net_margin"][0] if margins["net_margin"] else None
    gross_m  = margins["gross_margin"][0] if margins.get("gross_margin") else None
    de       = leverage.get("debt_equity")
    z        = altman.get("z_score")
    pf       = piotroski.get("score")
    fcf_q    = fcf.get("fcf_quality_label", "N/A")

    def _card(label, value, sub, tone="neutral"):
        cls = {"good": "good", "bad": "bad", "warn": "warn", "neutral": ""}.get(tone, "")
        return f"""
<div class="metric-card {cls}">
  <div class="card-label">{label}</div>
  <div class="card-value">{value}</div>
  <div class="card-sub">{sub}</div>
</div>"""

    rev_tone = "good" if (rev_cagr or 0) > 0.10 else "bad" if (rev_cagr or 1) < 0 else "neutral"
    nm_tone  = "good" if (net_m or 0) > 0.15 else "bad" if (net_m or 1) < 0 else "neutral"
    gm_tone  = "good" if (gross_m or 0) > 0.40 else "warn" if (gross_m or 0) > 0.20 else "bad"
    de_tone  = "bad" if (de or 0) > 200 else "warn" if (de or 0) > 100 else "good"
    z_tone   = {"Safe Zone": "good", "Grey Zone": "warn", "Distress Zone": "bad"}.get(altman.get("zone"), "neutral")
    pf_tone  = "good" if (pf or 0) >= 7 else "bad" if (pf or 0) <= 3 else "warn"
    fcf_tone = {"Excellent": "good", "Good": "good", "Moderate": "warn",
                "Weak": "bad", "Negative FCF": "bad", "N/A": "neutral"}.get(fcf_q, "neutral")
    if fcf.get("both_neg_trap"):
        fcf_tone = "bad"

    if is_pp:
        # ── Pre-profit framework ──────────────────────────────────────────────
        runway   = gs.get("runway_months")
        r_status = gs.get("runway_status", "Unknown")
        r40      = gs.get("rule_of_40")
        r40_stat = gs.get("r40_status", "N/A")
        burn     = gs.get("burn_monthly")
        gm_trend = gs.get("gm_trend_2y")

        if runway is None or runway >= 9999:
            runway_val = "∞"
        else:
            runway_val = f"{runway:.0f} mo."

        r_color = gs.get("runway_color", "#94A3B8")
        if runway is None:
            r_tone = "neutral"
        elif runway >= 9999 or runway > 24:
            r_tone = "good"
        elif runway > 12:
            r_tone = "warn"
        else:
            r_tone = "bad"

        r40_val  = f"{r40:.0f}" if r40 is not None else "N/A"
        r40_tone = "good" if (r40 or 0) >= 40 else "warn" if (r40 or 0) >= 20 else "bad"

        gm_trend_str = (f"{gm_trend:+.1f}pp / 2Y" if gm_trend is not None else "N/A")
        gm_trend_tone = "good" if (gm_trend or 0) > 2 else "warn" if (gm_trend or 0) >= 0 else "bad"

        burn_str  = _fmt_large(burn * 12, "N/A") + "/yr" if burn else "N/A"

        pp_banner = (
            '<div style="background:#FFF7ED;border:1px solid #FED7AA;border-radius:6px;'
            'padding:6px 14px;margin-bottom:12px;font-size:10.5px;color:#92400E;line-height:1.5">'
            '⚠️ <strong>Pre-Profit Mode:</strong> Company has reported net losses for ≥2 consecutive years. '
            'Traditional metrics (Altman Z-Score, EV/EBITDA) are replaced with growth-stage signals.'
            '</div>'
        )

        cards = (
            _card("Revenue CAGR (3Y)", _fmt_pct(rev_cagr, signed=True), "3-year compound growth", rev_tone) +
            _card("Gross Margin", _fmt_pct(gross_m), "Unit economics health", gm_tone) +
            _card("Debt / Equity", f"{de:.0f}%" if de else "N/A", "Total debt ratio", de_tone) +
            _card("Rule of 40", r40_val, r40_stat, r40_tone) +
            _card("Cash Runway", runway_val, r_status, r_tone) +
            _card("Annual Burn", burn_str, "FCF or OCF-based estimate", "bad" if burn else "neutral")
        )

        return f"""
<div class="section">
  <div class="section-title">Executive Dashboard</div>
  <div class="section-body">
    {pp_banner}
    <div class="card-grid">{cards}</div>
  </div>
</div>"""

    # ── Standard (profitable) framework ──────────────────────────────────────
    cards = (
        _card("Revenue CAGR (3Y)", _fmt_pct(rev_cagr, signed=True), "3-year compound growth", rev_tone) +
        _card("Net Margin", _fmt_pct(net_m), "Most recent fiscal year", nm_tone) +
        _card("Debt / Equity", f"{de:.0f}%" if de else "N/A", "Total debt ratio", de_tone) +
        _card("FCF Quality", fcf_q, _fmt_pct(fcf.get("fcf_ni_ratio"), default="") + " FCF/NI ratio", fcf_tone) +
        _card("Piotroski F-Score", f"{pf}/9" if pf is not None else "N/A",
              piotroski.get("label", ""), pf_tone) +
        _card("Altman Z-Score", str(z) if z else "N/A", altman.get("zone", ""), z_tone)
    )

    return f"""
<div class="section">
  <div class="section-title">Executive Dashboard</div>
  <div class="section-body">
    <div class="card-grid">{cards}</div>
  </div>
</div>"""


def _company_profile(data: dict) -> str:
    info = data["info"]
    desc = info.get("longBusinessSummary", "Company description not available.")
    website = info.get("website", "—")
    exchange= info.get("exchange") or info.get("exchangeShortName", "—")
    cusip   = info.get("isin", "")
    founded = ""

    facts = [
        ("Sector", info.get("sector", "—")),
        ("Industry", info.get("industry", "—")),
        ("Country", info.get("country", "—")),
        ("Exchange", exchange),
        ("Website", f'<a href="{website}" style="color:var(--navy)">{website}</a>' if website.startswith("http") else website),
        ("Employees", f"{info.get('fullTimeEmployees', 0):,}" if info.get('fullTimeEmployees') else "—"),
    ]
    facts_html = "".join(f"<tr><td style='font-weight:600;color:var(--navy);text-align:left'>{k}</td>"
                         f"<td style='text-align:left'>{v}</td></tr>" for k, v in facts)

    # Truncate description to ~600 chars for readability
    if len(desc) > 600:
        desc = desc[:600] + "…"

    return f"""
<div class="section">
  <div class="section-title">Company Profile</div>
  <div class="section-body" style="display:grid;grid-template-columns:2fr 1fr;gap:24px">
    <div>
      <p class="context-para">{desc}</p>
    </div>
    <div>
      <table>{facts_html}</table>
    </div>
  </div>
</div>"""


def _financial_statements(data: dict) -> str:
    p     = data["parsed"]
    years = p["years"]

    def _row(label, values, fmt_fn, cls="", group=False):
        cells = "".join(f"<td class='{cls}'>{fmt_fn(v)}</td>" for v in values)
        gr = ' class="row-group"' if group else ""
        return f"<tr{gr}><td>{label}</td>{cells}</tr>"

    def _fm(v): return _fmt_large(v, "—")
    def _fp(v): return _fmt_pct(v, "—")

    yr_headers = "".join(f"<th>{y}</th>" for y in years)

    # Income Statement
    income_rows = (
        _row("Revenue",               p["revenue"],  _fm, group=True) +
        _row("Gross Profit",          p["gross"],    _fm) +
        _row("Gross Margin",          [_fp(g/r) if g and r else None
                                       for g, r in zip(p["gross"], p["revenue"])], str) +
        _row("Operating Income",      p["op_income"], _fm) +
        _row("Operating Margin",      [_fp(o/r) if o and r else None
                                       for o, r in zip(p["op_income"], p["revenue"])], str) +
        _row("Net Income",            p["net_income"], _fm, group=True) +
        _row("Net Margin",            [_fp(n/r) if n and r else None
                                       for n, r in zip(p["net_income"], p["revenue"])], str) +
        _row("EBITDA",                p["ebitda"],  _fm) +
        _row("R&D Expense",           p["rnd"],      _fm)
    )

    # Balance Sheet
    bs_rows = (
        _row("Total Assets",          p["total_assets"], _fm, group=True) +
        _row("Current Assets",        p["curr_assets"],  _fm) +
        _row("Cash & Equivalents",    p["cash"],         _fm) +
        _row("Total Liabilities",     p["total_liab"],   _fm, group=True) +
        _row("Current Liabilities",   p["curr_liab"],    _fm) +
        _row("Total Debt",            p["total_debt"],   _fm) +
        _row("Shareholders' Equity",  p["equity"],       _fm, group=True) +
        _row("Retained Earnings",     p["retained"],     _fm)
    )

    # Cash Flow
    cf_rows = (
        _row("Operating Cash Flow",   p["ocf"],   _fm, group=True) +
        _row("Capital Expenditures",  p["capex"],  _fm) +
        _row("Free Cash Flow",        p["fcf"],    _fm, group=True) +
        _row("FCF Margin",            [_fp(f/r) if f and r else None
                                       for f, r in zip(p["fcf"], p["revenue"])], str)
    )

    tbl = lambda title, header, rows: f"""
<div style="margin-bottom:24px">
  <h4 style="font-size:12px;font-weight:700;color:var(--navy);margin-bottom:10px;
             text-transform:uppercase;letter-spacing:0.5px">{title}</h4>
  <table><thead><tr><th style="text-align:left">Line Item</th>{header}</tr></thead>
         <tbody>{rows}</tbody></table>
</div>"""

    return f"""
<div class="section">
  <div class="section-title">Financial Statements</div>
  <div class="section-body">
    {tbl("Income Statement (Annual)", yr_headers, income_rows)}
    {tbl("Balance Sheet (Annual)",    yr_headers, bs_rows)}
    {tbl("Cash Flow Statement (Annual)", yr_headers, cf_rows)}
  </div>
</div>"""


def _charts_section(chart1: str, chart2: str, chart3: str, chart4: Optional[str]) -> str:
    c4 = f'<div class="chart-wrap"><img src="{chart4}" alt="Price Chart"></div>' if chart4 else ""
    return f"""
<div class="section">
  <div class="section-title">Visual Analytics</div>
  <div class="section-body">
    <div class="chart-grid">
      <div class="chart-wrap"><img src="{chart1}" alt="Revenue Chart"></div>
      <div class="chart-wrap"><img src="{chart2}" alt="Margins Chart"></div>
      <div class="chart-wrap"><img src="{chart3}" alt="FCF Chart"></div>
      {c4}
    </div>
  </div>
</div>"""


def _profitability(data: dict, m: dict) -> str:
    info    = data["info"]
    profit  = m["profit"]
    dupont  = m["dupont"]

    def _pct_row(label, v, good, bad):
        cls = "good" if v and v >= good else ("bad" if v and v <= bad else "neutral")
        return f"<tr><td>{label}</td><td class='{cls}'>{_fmt_pct(v, '—')}</td><td style='color:var(--muted);font-size:11px'>" + \
               ("Strong" if v and v >= good else "Weak" if v and v <= bad else "Moderate") + "</td></tr>"

    rows = (
        _pct_row("Return on Equity (ROE)",     profit.get("roe"), 0.15, 0.05) +
        _pct_row("Return on Assets (ROA)",     profit.get("roa"), 0.08, 0.02) +
        _pct_row("Return on Capital (ROCE)",   profit.get("roce"), 0.12, 0.05) +
        _pct_row("Operating CF Margin",        profit.get("ocf_margin"), 0.15, 0.05)
    )

    # DuPont bar chart (simple visual)
    nm  = dupont.get("net_margin") or 0
    at  = dupont.get("asset_turnover") or 0
    fl  = dupont.get("fin_leverage") or 0
    roe = dupont.get("roe_dupont") or dupont.get("roe_reported") or 0

    def _bar(val, max_val, color):
        pct = min(100, abs(val / max_val) * 100) if max_val else 0
        return f'<div class="dupont-bar" style="width:{pct:.0f}%;background:{color}"></div>'

    return f"""
<div class="section">
  <div class="section-title">Profitability & DuPont Analysis</div>
  <div class="section-body" style="display:grid;grid-template-columns:1fr 1fr;gap:24px">
    <div>
      <table>
        <thead><tr><th style="text-align:left">Metric</th><th>Value</th><th>Signal</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
    <div>
      <h5 style="font-size:11px;font-weight:700;color:var(--navy);text-transform:uppercase;
                 letter-spacing:0.6px;margin-bottom:12px">DuPont Decomposition</h5>
      <div class="dupont-row">
        <div class="dupont-label">Net Profit Margin</div>
        <div class="dupont-bar-wrap">{_bar(nm, 0.4, PRO['navy'])}</div>
        <div class="dupont-value">{_fmt_pct(nm)}</div>
      </div>
      <div class="dupont-row">
        <div class="dupont-label">× Asset Turnover</div>
        <div class="dupont-bar-wrap">{_bar(at, 2.0, PRO['gold'])}</div>
        <div class="dupont-value">{_fmt_x(at)}</div>
      </div>
      <div class="dupont-row">
        <div class="dupont-label">× Financial Leverage</div>
        <div class="dupont-bar-wrap">{_bar(fl, 6.0, PRO['orange'])}</div>
        <div class="dupont-value">{_fmt_x(fl)}</div>
      </div>
      <div class="dupont-row" style="border-top:2px solid var(--navy)">
        <div class="dupont-label" style="font-weight:700;color:var(--navy)">= ROE</div>
        <div class="dupont-bar-wrap">{_bar(roe, 0.4, PRO['green'])}</div>
        <div class="dupont-value" style="color:var(--green)">{_fmt_pct(roe)}</div>
      </div>
      <p style="font-size:10px;color:var(--muted);margin-top:10px">
        ROE = Net Margin × Asset Turnover × Financial Leverage
      </p>
    </div>
  </div>
</div>"""


def _valuation(data: dict, m: dict, ctx: dict) -> str:
    """
    Valuation table with sector-benchmark comparison and Cheap/Fair/Rich assessment.

    Fixes vs v1
    -----------
    - FCF Yield computed directly from parsed FCF / market cap (yfinance key unreliable)
    - Dividend Yield formatted as % (yfinance returns in raw decimal form, e.g. 0.37 = 0.37%)
    - Payout Ratio formatted as % (yfinance returns as fraction, e.g. 0.13 = 13%)
    - Sector norms shown from ctx["valuation_range"]; assessment badge colored accordingly
    """
    import re as _re

    info   = data["info"]
    vr     = ctx.get("valuation_range", {})
    sector = info.get("sector", "")
    gs     = m.get("growth_stage", {})
    is_pp  = gs.get("is_pre_profit", False)

    # ── Parse sector benchmark range strings ("25–45×" → lo=25, hi=45) ─────────
    def _parse_range(s: str):
        if not s or s in ("—", "N/A"):
            return None, None
        nums = _re.findall(r"[\d.]+", s)
        if len(nums) >= 2:
            return float(nums[0]), float(nums[1])
        if len(nums) == 1:
            return float(nums[0]), float(nums[0])
        return None, None

    pe_lo,  pe_hi  = _parse_range(vr.get("pe", ""))
    ev_lo,  ev_hi  = _parse_range(vr.get("ev_ebitda", ""))
    pe_str  = vr.get("pe", "—")
    ev_str  = vr.get("ev_ebitda", "—")
    vr_note = vr.get("note", "")

    # ── Assessment badge helper (for P/E-style: lower = cheaper) ─────────────
    def _badge(label: str, color: str) -> str:
        if not label or label == "—":
            return '<span style="color:#94A3B8;font-size:10px">—</span>'
        return (f'<span style="background:{color}22;color:{color};padding:2px 9px;'
                f'border-radius:10px;font-size:10px;font-weight:600">{label}</span>')

    def _assess_multiple(v, lo, hi):
        """Return (label, hex-color) where lower v = cheaper for P/E-type multiples."""
        if v is None or lo is None or hi is None:
            return "—", ""
        # Negative multiple = company has no earnings/EBITDA — not meaningful, never "Cheap"
        if v <= 0:
            return "N.M.", "#94A3B8"
        if v < lo * 0.90:
            return "Cheap", "#16A34A"
        if v > hi * 1.10:
            return "Rich", "#DC2626"
        mid = (lo + hi) / 2
        if v <= mid:
            return "Fair–Low", "#2563EB"
        return "Fair–High", "#D97706"

    # ── Raw values ────────────────────────────────────────────────────────────
    trailing_pe = info.get("trailingPE")
    forward_pe  = info.get("forwardPE")
    pb          = info.get("priceToBook")
    ev_ebitda   = info.get("enterpriseToEbitda")
    ev_rev      = info.get("enterpriseToRevenue")

    # FCF Yield: computed from parsed data (more robust than priceToFreeCashflows)
    _fcf     = m["fcf"].get("fcf")
    _mktcap  = info.get("marketCap")
    fcf_yield = (_fcf / _mktcap) if (_fcf and _mktcap and _mktcap > 0) else None

    # Dividend Yield: yfinance raw decimal where 0.37 ≈ 0.37% (display as-is with %)
    div_yield = info.get("dividendYield")
    # Payout Ratio: yfinance fraction where 0.13 = 13% (multiply × 100 for display)
    payout    = info.get("payoutRatio")

    # ── Assessments ──────────────────────────────────────────────────────────
    a_trail, c_trail = _assess_multiple(trailing_pe, pe_lo, pe_hi)
    a_fwd,   c_fwd   = _assess_multiple(forward_pe,  pe_lo, pe_hi)
    # P/B: generic benchmarks (sector-adjusted below for financials)
    pb_lo, pb_hi = (0.8, 2.0) if "Financial" in sector else (1.5, 6.0)
    a_pb, c_pb   = _assess_multiple(pb, pb_lo, pb_hi)
    a_ev,  c_ev  = _assess_multiple(ev_ebitda, ev_lo, ev_hi)
    # EV/Revenue varies too widely for a simple sector-independent cut
    a_evr, c_evr = "—", ""

    # FCF Yield: higher = better (inverse of the P/E style)
    if fcf_yield is None:
        a_fcf, c_fcf = "—", ""
    elif fcf_yield >= 0.05:
        a_fcf, c_fcf = "High ✓", "#16A34A"
    elif fcf_yield >= 0.02:
        a_fcf, c_fcf = "Moderate", "#D97706"
    else:
        a_fcf, c_fcf = "Low", "#DC2626"

    # Payout sustainability
    if payout is None:
        a_pay, c_pay = "—", ""
    elif payout < 0.6:
        a_pay, c_pay = "Sustainable", "#16A34A"
    elif payout < 1.0:
        a_pay, c_pay = "Elevated", "#D97706"
    else:
        a_pay, c_pay = "Unsustainable", "#DC2626"

    # ── Row builder ───────────────────────────────────────────────────────────
    def _row(label, val_str, norm_str, assess, color, note=""):
        return (
            f"<tr>"
            f"<td style='font-weight:500;white-space:nowrap'>{label}</td>"
            f"<td style='font-size:14px;font-weight:700;color:var(--text);text-align:right'>{val_str}</td>"
            f"<td style='color:var(--muted);font-size:11px'>{norm_str}</td>"
            f"<td style='text-align:center'>{_badge(assess, color)}</td>"
            f"<td style='color:var(--muted);font-size:10.5px'>{note}</td>"
            f"</tr>"
        )

    rows = ""
    rows += _row("Trailing P/E",
                 f"{trailing_pe:.1f}×" if trailing_pe else "—",
                 pe_str, a_trail, c_trail,
                 "Price ÷ last 12-month EPS")
    rows += _row("Forward P/E",
                 f"{forward_pe:.1f}×" if forward_pe else "—",
                 pe_str, a_fwd, c_fwd,
                 "Price ÷ consensus next-12M EPS")
    rows += _row("Price / Book",
                 f"{pb:.2f}×" if pb else "—",
                 "0.8–2× (financials) · 1.5–6× (others)", a_pb, c_pb,
                 "Market cap ÷ book value of equity")
    rows += _row("EV / EBITDA",
                 f"{ev_ebitda:.1f}×" if ev_ebitda else "—",
                 ev_str, a_ev, c_ev,
                 "Enterprise value ÷ EBITDA")
    rows += _row("EV / Revenue",
                 f"{ev_rev:.2f}×" if ev_rev else "—",
                 "Varies widely by sector & margin",
                 a_evr, c_evr,
                 "Enterprise value ÷ annual revenue")
    rows += _row("FCF Yield",
                 f"{fcf_yield*100:.2f}%" if fcf_yield is not None else "—",
                 ">5% high · 2–5% moderate · <2% low",
                 a_fcf, c_fcf,
                 "Free cash flow ÷ market cap")
    rows += _row("Dividend Yield",
                 f"{div_yield:.2f}%" if div_yield is not None else "—",
                 "—",
                 "—", "",
                 "Annual dividend ÷ price")
    rows += _row("Payout Ratio",
                 f"{payout*100:.1f}%" if payout is not None else "—",
                 "<60% sustainable · >100% risk",
                 a_pay, c_pay,
                 "Dividends ÷ net income")

    if is_pp:
        ev_rev_val = gs.get("ev_rev")
        ev_rev_str = f"{ev_rev_val:.1f}×" if ev_rev_val else "N/A"
        bench_block = f"""
    <div style="background:#FFF7ED;border:1px solid #FED7AA;border-radius:6px;
                padding:10px 16px;margin-bottom:18px;font-size:11px;line-height:1.7">
      <strong style="color:#92400E">⚠️ Pre-Profit Valuation Context</strong><br>
      P/E, EV/EBITDA and FCF Yield are not meaningful for pre-profit companies (negative earnings/EBITDA).
      <strong>Primary multiple: EV/Revenue = {ev_rev_str}.</strong>
      For high-growth pre-profit companies, typical ranges are 3–10× (early stage) or 10–30× (hypergrowth).
      Trajectory of gross margin and revenue growth rate are more informative than earnings multiples.
      <br><span style="color:#B45309">{vr_note}</span>
    </div>"""
    else:
        bench_block = f"""
    <div style="background:#F0F4FF;border:1px solid #C7D7FF;border-radius:6px;
                padding:10px 16px;margin-bottom:18px;font-size:11px;line-height:1.6">
      <strong style="color:var(--navy)">Sector Benchmarks — {sector or "General Market"}:</strong>
      &nbsp; P/E {pe_str} &nbsp;·&nbsp; EV/EBITDA {ev_str}
      <br><span style="color:var(--muted)">{vr_note}</span>
    </div>"""

    return f"""
<div class="section">
  <div class="section-title">Valuation Metrics</div>
  <div class="section-body">
    {bench_block}
    <table>
      <thead>
        <tr>
          <th style="text-align:left">Multiple</th>
          <th style="text-align:right">Value</th>
          <th style="text-align:left">Sector Norm</th>
          <th style="text-align:center">Assessment</th>
          <th style="text-align:left;font-weight:400;color:var(--muted)">Description</th>
        </tr>
      </thead>
      <tbody>{rows}</tbody>
    </table>
    <p style="font-size:10px;color:var(--muted);margin-top:10px;line-height:1.5">
      ⚠&nbsp; Cheap/Fair/Rich assessed vs. sector median range — not absolute buy/sell signals.
      High-growth companies structurally trade at a premium; profitability trajectory matters as much as current multiples.
      FCF Yield computed from trailing 12-month free cash flow.
    </p>
  </div>
</div>"""


def _risk_indicators(m: dict, sector: str = "") -> str:
    altman    = m["altman"]
    piotroski = m["piotroski"]
    flags     = m["red_flags"]
    bank      = m.get("bank_metrics", {})
    gs        = m.get("growth_stage", {})

    # Altman Z
    z     = altman.get("z_score")
    zone  = altman.get("zone", "—")
    z_col = {"Safe Zone": PRO["green"], "Grey Zone": PRO["orange"],
              "Distress Zone": PRO["red"]}.get(zone, PRO["muted"])
    interp = altman.get("interpretation", "")

    components_html = ""
    for k, v in altman.get("components", {}).items():
        components_html += f"<tr><td>{k}</td><td>{v:.3f}</td></tr>"

    # Anomaly warning: if X4 (Market Cap/Liabilities) is very large, Z-Score is likely
    # inflated by a market cap data error — flag it explicitly.
    x4_val = altman.get("components", {}).get("X4 (Market Cap/Liabilities)", 0) or 0
    z_anomaly_warning = ""
    if x4_val > 10 or ((z or 0) > 20):
        z_anomaly_warning = (
            '<div style="background:#FFFBEB;border:1px solid #FED7AA;border-radius:5px;'
            'padding:8px 10px;margin-top:8px;font-size:10.5px;color:#92400E;line-height:1.5">'
            f'⚠️ <strong>Anomaly detected:</strong> X4 (Market Cap/Liabilities) = {x4_val:.1f} — '
            'this component dominates the score and may reflect a market cap data error. '
            'If the stock price is incorrect in the data source, the Z-Score will be severely '
            'overstated. For a loss-making industrial company, a Z-Score above 20 is statistically '
            'abnormal. <strong>Verify current market cap before relying on this metric.</strong>'
            '</div>'
        )

    # Piotroski signals
    sig_html = "<ul class='signal-list'>"
    for s in piotroski.get("signals", []):
        if s.get("passed") is None:
            dot_cls, mark = "dot-na", "?"
        elif s["passed"]:
            dot_cls, mark = "dot-pass", "✓"
        else:
            dot_cls, mark = "dot-fail", "✗"
        sig_html += (f"<li><span class='signal-dot {dot_cls}'>{mark}</span>"
                     f"<span><strong>{s['name']}</strong><br>"
                     f"<span style='color:var(--muted)'>{s['description']}</span></span></li>")
    sig_html += "</ul>"

    # Red flags
    flags_html = ""
    if flags:
        flags_html = "<ul class='flag-list'>"
        for f in flags:
            cls = f"flag-{f['level']}"
            flags_html += (f"<li class='flag-item {cls}'>"
                           f"<div><div class='flag-title'>{f['flag']}</div>"
                           f"<div class='flag-detail'>{f['detail']}</div></div></li>")
        flags_html += "</ul>"
    else:
        flags_html = "<p style='color:var(--green);font-weight:600'>No significant red flags detected.</p>"

    is_financial = any(s in sector for s in ("Financial", "Insurance", "Bank", "Real Estate"))
    fin_warning = (
        '<div style="background:#FFF7ED;border:1px solid #FED7AA;border-radius:6px;padding:8px 12px;'
        'font-size:10.5px;color:#92400E;margin-bottom:10px">'
        '⚠️ <strong>Note:</strong> Altman Z and Piotroski F-Score are calibrated for non-financial companies. '
        'For banks and insurers, high leverage is structural (deposits/float). '
        'Use P/TBV and ROE vs. cost of equity as primary health indicators.'
        '</div>'
    ) if is_financial else ""

    # Banking metrics panel (Tier 1 proxy, equity multiplier, ROE)
    bank_panel = ""
    if is_financial and bank:
        def _pct(v): return f"{v*100:.1f}%" if v is not None else "N/A"
        def _xmul(v): return f"{v:.1f}×" if v is not None else "N/A"
        t1   = bank.get("tier1_proxy")
        t1c  = bank.get("tier1_color", "#94A3B8")
        t1s  = bank.get("tier1_status", "N/A")
        em   = bank.get("equity_multiplier")
        roe  = bank.get("roe_bank")
        bank_panel = f"""
<div style="background:#F0F9FF;border:1px solid #BAE6FD;border-radius:8px;
            padding:12px 16px;margin-bottom:14px">
  <div style="font-size:11px;font-weight:700;color:#0369A1;text-transform:uppercase;
              letter-spacing:0.6px;margin-bottom:10px">
    Métriques Bancaires — Proxy Tier 1 Capital
  </div>
  <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;font-size:11px">
    <div>
      <div style="color:#64748B;margin-bottom:3px">Ratio Tier 1 (proxy)</div>
      <div style="font-size:1.4rem;font-weight:800;color:{t1c}">{_pct(t1)}</div>
      <div style="color:{t1c};font-size:10px">{t1s}</div>
      <div style="color:#94A3B8;font-size:9.5px;margin-top:3px">
        Équité / Actifs totaux — proxy du ratio réglementaire<br>
        Basel III min. : 3% (levier) / 6% (Tier 1 sur RWA)
      </div>
    </div>
    <div>
      <div style="color:#64748B;margin-bottom:3px">Multiplicateur d'équité</div>
      <div style="font-size:1.4rem;font-weight:800;color:#1E3A5F">{_xmul(em)}</div>
      <div style="color:#64748B;font-size:10px">Actifs totaux / Équité</div>
      <div style="color:#94A3B8;font-size:9.5px;margin-top:3px">
        Levier financier. Pour les banques canadiennes :<br>
        typiquement 12–18× (dépôts = passif structurel)
      </div>
    </div>
    <div>
      <div style="color:#64748B;margin-bottom:3px">ROE bancaire</div>
      <div style="font-size:1.4rem;font-weight:800;color:#1E3A5F">{_pct(roe)}</div>
      <div style="color:#64748B;font-size:10px">RN / Équité moyenne</div>
      <div style="color:#94A3B8;font-size:9.5px;margin-top:3px">
        Benchmark canadien Big 6 : 12–18%.<br>
        ROE &gt; coût des capitaux propres = création de valeur.
      </div>
    </div>
  </div>
</div>"""

    # ── Build left panel: Growth Stage (pre-profit) OR Altman Z (standard) ────
    is_pp = gs.get("is_pre_profit", False)

    if is_pp:
        def _pval(v, fmt=".1f"):    return f"{v:{fmt}}" if v is not None else "N/A"
        def _ppct(v):               return f"{v*100:.1f}%" if v is not None else "N/A"
        def _plarge(v):
            if v is None: return "N/A"
            if abs(v) >= 1e9: return f"${v/1e9:.1f}B"
            if abs(v) >= 1e6: return f"${v/1e6:.0f}M"
            return f"${v:,.0f}"

        runway   = gs.get("runway_months")
        r_color  = gs.get("runway_color", "#94A3B8")
        r_status = gs.get("runway_status", "Unknown")
        r40      = gs.get("rule_of_40")
        r40c     = gs.get("r40_color", "#94A3B8")
        r40s     = gs.get("r40_status", "N/A")
        gm_trend = gs.get("gm_trend_2y")
        gm_curr  = gs.get("current_gm")
        brk_rev  = gs.get("breakeven_rev")
        ev_rev   = gs.get("ev_rev")
        burn     = gs.get("burn_monthly")

        runway_disp = "∞" if (runway is None or runway >= 9999) else f"{runway:.0f} mo."

        gm_trend_color = "#16A34A" if (gm_trend or 0) > 0 else "#DC2626"
        gm_trend_str   = (f"{gm_trend:+.1f}pp over 2Y" if gm_trend is not None else "N/A")

        left_panel = f"""
    <div>
      <h5 style="font-size:11px;font-weight:700;color:var(--navy);text-transform:uppercase;
                 letter-spacing:0.6px;margin-bottom:12px">Growth Stage Risk Assessment</h5>
      <div style="background:#FFF7ED;border:1px solid #FED7AA;border-radius:5px;
                  padding:7px 10px;margin-bottom:10px;font-size:10px;color:#92400E">
        ⚠️ Pre-profit company — Altman Z-Score replaced with survival &amp; efficiency metrics
      </div>

      <div style="font-size:10.5px;margin-bottom:8px">
        <div style="color:#64748B;font-size:9.5px;text-transform:uppercase;letter-spacing:0.5px;
                    margin-bottom:2px">Cash Runway</div>
        <div style="font-size:1.5rem;font-weight:800;color:{r_color}">{runway_disp}</div>
        <div style="font-size:10px;color:{r_color}">{r_status}</div>
        <div style="font-size:9.5px;color:#94A3B8;margin-top:2px">
          Cash / Monthly burn (FCF or OCF-based)
          {f"&nbsp;·&nbsp; Burn {_plarge(burn * 12)}/yr" if burn else ""}
        </div>
      </div>

      <div style="font-size:10.5px;margin-bottom:8px">
        <div style="color:#64748B;font-size:9.5px;text-transform:uppercase;letter-spacing:0.5px;
                    margin-bottom:2px">Rule of 40</div>
        <div style="font-size:1.3rem;font-weight:800;color:{r40c}">{r40s}</div>
        <div style="font-size:9.5px;color:#94A3B8;margin-top:2px">
          Rev CAGR% + EBITDA Margin% ≥ 40 = efficient growth
        </div>
      </div>

      <div style="font-size:10.5px;margin-bottom:8px">
        <div style="color:#64748B;font-size:9.5px;text-transform:uppercase;letter-spacing:0.5px;
                    margin-bottom:2px">Gross Margin Trajectory</div>
        <div style="font-weight:700">
          <span style="font-size:1.1rem;color:#1E3A5F">{_ppct(gm_curr)}</span>
          <span style="font-size:10px;color:{gm_trend_color};margin-left:6px">{gm_trend_str}</span>
        </div>
        <div style="font-size:9.5px;color:#94A3B8;margin-top:2px">
          Expanding margins = improving unit economics
        </div>
      </div>

      <div style="font-size:10.5px;margin-bottom:8px">
        <div style="color:#64748B;font-size:9.5px;text-transform:uppercase;letter-spacing:0.5px;
                    margin-bottom:2px">Breakeven Revenue Estimate</div>
        <div style="font-weight:700;font-size:11px;color:#1E3A5F">
          {_plarge(brk_rev) if brk_rev else "N/A"}
        </div>
        <div style="font-size:9.5px;color:#94A3B8;margin-top:2px">
          Revenue needed to reach operating breakeven at current gross margin
        </div>
      </div>

      <div style="font-size:10.5px">
        <div style="color:#64748B;font-size:9.5px;text-transform:uppercase;letter-spacing:0.5px;
                    margin-bottom:2px">EV / Revenue</div>
        <div style="font-weight:700;font-size:11px;color:#1E3A5F">
          {f"{ev_rev:.1f}×" if ev_rev else "N/A"}
        </div>
        <div style="font-size:9.5px;color:#94A3B8;margin-top:2px">
          Primary valuation metric for pre-profit companies
        </div>
      </div>
    </div>"""
    else:
        left_panel = f"""
    <div>
      <h5 style="font-size:11px;font-weight:700;color:var(--navy);text-transform:uppercase;
                 letter-spacing:0.6px;margin-bottom:12px">Altman Z-Score</h5>
      <div class="z-score-wrap">
        <div>
          <div class="z-score-number" style="color:{z_col}">{z if z else '—'}</div>
          <div class="z-score-zone" style="color:{z_col}">{zone}</div>
        </div>
      </div>
      <div class="z-bar"><div class="z-distress"></div><div class="z-grey"></div><div class="z-safe"></div></div>
      <div class="z-marker"><span>Distress&lt;1.1</span><span>Grey</span><span>&gt;2.6 Safe</span></div>
      <p style="font-size:11px;color:var(--muted);margin-top:10px">{interp}</p>
      <table style="margin-top:12px;font-size:11px">
        <thead><tr><th style="text-align:left">Component</th><th>Value</th></tr></thead>
        <tbody>{components_html}</tbody>
      </table>
      {z_anomaly_warning}
    </div>"""

    return f"""
<div class="section">
  <div class="section-title">Risk Indicators</div>
  <div class="section-body">
  {fin_warning}
  {bank_panel}
  <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:24px">

    {left_panel}

    <div>
      <h5 style="font-size:11px;font-weight:700;color:var(--navy);text-transform:uppercase;
                 letter-spacing:0.6px;margin-bottom:12px">
        Piotroski F-Score — {piotroski.get('score', '?')}/9
        <span style="font-weight:400;color:var(--muted)"> ({piotroski.get('label','')})</span>
      </h5>
      {sig_html}
    </div>

    <div>
      <h5 style="font-size:11px;font-weight:700;color:var(--navy);text-transform:uppercase;
                 letter-spacing:0.6px;margin-bottom:12px">Red Flags</h5>
      {flags_html}
    </div>

  </div>
  </div>
</div>"""


def _sector_context(ctx: dict) -> str:
    drivers = "".join(f"<li>{d}</li>" for d in ctx.get("drivers", []))
    risks   = "".join(f"<li>{r}</li>" for r in ctx.get("risks", []))
    vr      = ctx.get("valuation_range", {})

    return f"""
<div class="section">
  <div class="section-title">Sector & Economic Context</div>
  <div class="section-body">
    <p class="context-para" style="margin-bottom:16px">{ctx.get('description','')}</p>
    <div class="context-grid" style="margin-bottom:16px">
      <div class="context-block">
        <h5>Key Growth Drivers</h5><ul>{drivers}</ul>
      </div>
      <div class="context-block">
        <h5>Key Risks</h5><ul>{risks}</ul>
      </div>
    </div>
    <div class="context-grid">
      <div class="context-block">
        <h5>Competitive Dynamics</h5>
        <p class="context-para">{ctx.get('competitive_dynamics','')}</p>
      </div>
      <div class="context-block">
        <h5>Political & Regulatory Environment</h5>
        <p class="context-para">{ctx.get('political_regulatory','')}</p>
      </div>
    </div>
    <div class="context-block" style="margin-top:16px">
      <h5>Macroeconomic Context</h5>
      <p class="context-para">{ctx.get('economic_context','')}</p>
    </div>
    <div style="margin-top:14px;padding:10px 16px;background:var(--card);border-radius:6px;
                border:1px solid var(--border);font-size:11px">
      <strong style="color:var(--navy)">Sector Valuation Benchmarks:</strong>&nbsp;
      P/E {vr.get('pe','—')} · EV/EBITDA {vr.get('ev_ebitda','—')}<br>
      <span style="color:var(--muted)">{vr.get('note','')}</span>
    </div>
  </div>
</div>"""


def _peers_section(peers: list[dict]) -> str:
    if not peers:
        return ""

    metrics = ["name", "market_cap", "revenue", "net_margin", "gross_margin",
               "pe", "ev_ebitda", "roe", "debt_equity", "rev_growth"]
    labels  = ["Company", "Mkt Cap", "Revenue", "Net Margin", "Gross Margin",
               "P/E", "EV/EBITDA", "ROE", "Debt/Eq.", "Rev Growth"]

    header = "".join(f"<th>{l}</th>" for l in labels)

    # Find best in class for numeric metrics
    best = {}
    for metric in ["net_margin", "gross_margin", "roe", "rev_growth"]:
        vals = [(p.get(metric) or -999, i) for i, p in enumerate(peers)]
        best[metric] = max(vals)[1]
    for metric in ["pe", "ev_ebitda", "debt_equity"]:
        vals = [(p.get(metric) or 999, i) for i, p in enumerate(peers) if p.get(metric)]
        if vals:
            best[metric] = min(vals)[1]

    rows = ""
    for idx, p in enumerate(peers):
        def _cell(key, fmt_fn, cls_key=None):
            v = p.get(key)
            cls = " class='peer-winner'" if (cls_key or key) in best and best[cls_key or key] == idx else ""
            return f"<td{cls}>{fmt_fn(v)}</td>"

        rows += (
            f"<tr>"
            f"<td style='font-weight:600'>{p.get('name', p.get('ticker','?'))}</td>"
            f"{_cell('market_cap', _fmt_large)}"
            f"{_cell('revenue',    _fmt_large)}"
            f"{_cell('net_margin', lambda v: _fmt_pct(v,'—'))}"
            f"{_cell('gross_margin', lambda v: _fmt_pct(v,'—'))}"
            f"{_cell('pe',         lambda v: f'{v:.1f}×' if v else '—')}"
            f"{_cell('ev_ebitda',  lambda v: f'{v:.1f}×' if v else '—')}"
            f"{_cell('roe',        lambda v: _fmt_pct(v,'—'))}"
            f"{_cell('debt_equity', lambda v: f'{v:.0f}%' if v else '—')}"
            f"{_cell('rev_growth', lambda v: _fmt_pct(v,'—', signed=True))}"
            f"</tr>"
        )

    return f"""
<div class="section">
  <div class="section-title">Competitive Positioning</div>
  <div class="section-body">
    <table>
      <thead><tr>{header}</tr></thead>
      <tbody>{rows}</tbody>
    </table>
    <p style="font-size:10.5px;color:var(--muted);margin-top:10px">
      <span style="color:var(--green);font-weight:700">Green</span> = best in class for that metric.
      All data as of latest available filing.
    </p>
  </div>
</div>"""


def _investment_thesis(data: dict, m: dict, ctx: dict) -> str:
    info     = data["info"]
    growth   = m["growth"]
    margins  = m["margins"]
    leverage = m["leverage"]
    fcf      = m["fcf"]
    piotroski= m["piotroski"]
    altman   = m["altman"]
    flags    = m["red_flags"]

    bulls, bears = [], []

    # Revenue growth
    cagr = growth.get("rev_cagr_3y")
    if cagr and cagr > 0.15:
        bulls.append(f"Strong revenue momentum: {cagr:.1%} 3Y CAGR — well above market expectations.")
    elif cagr and cagr > 0.05:
        bulls.append(f"Solid revenue growth of {cagr:.1%} CAGR over 3 years.")
    elif cagr and cagr < 0:
        bears.append(f"Revenue in decline ({cagr:.1%} CAGR) — structural or cyclical headwinds.")

    # Profitability
    nm = margins["net_margin"][0]
    if nm and nm > 0.20:
        bulls.append(f"Exceptional net margin of {nm:.1%} — strong pricing power and cost discipline.")
    elif nm and nm > 0.10:
        bulls.append(f"Healthy profitability: net margin of {nm:.1%}.")
    elif nm and nm < 0:
        bears.append("Currently unprofitable — path to profitability is key execution risk.")

    # FCF — check actual cash value first; label alone can be misleading
    fcf_q   = fcf.get("fcf_quality_label", "")
    fcf_val = fcf.get("fcf")
    both_neg_trap = fcf.get("both_neg_trap", False)

    if fcf_val is not None and fcf_val < 0:
        # Negative FCF is always a bear point, regardless of FCF/NI ratio
        bears.append(
            f"Significant cash burn: Free Cash Flow of {_fmt_large(fcf_val)} — "
            "company consumes more cash than it generates, requiring continued external "
            "financing (equity dilution or debt). This is a survival risk if sustained."
        )
    elif fcf_q in ("Excellent", "Good") and not both_neg_trap:
        # Only add bull point when both FCF and NI are genuinely positive
        bulls.append(f"High FCF quality ({fcf_q}): {_fmt_pct(fcf.get('fcf_ni_ratio'))} FCF/NI — "
                     "earnings are strongly cash-backed.")

    # Piotroski
    pf = piotroski.get("score", 0)
    if pf >= 8:
        bulls.append(f"Piotroski F-Score of {pf}/9 — strong across profitability, leverage, and efficiency.")
    elif pf <= 3:
        bears.append(f"Low Piotroski F-Score ({pf}/9) — multiple financial health signals are negative.")

    # Altman Z — only cite as bull if score is plausible (not inflated by market cap artifact)
    z_zone  = altman.get("zone", "")
    z_score = altman.get("z_score") or 0
    x4_comp = altman.get("components", {}).get("X4 (Market Cap/Liabilities)", 0) or 0
    z_reliable = z_score < 20 and x4_comp < 10  # Not dominated by a market cap data artifact

    if z_zone == "Safe Zone" and z_reliable:
        bulls.append(f"Altman Z-Score in Safe Zone ({z_score}) — low bankruptcy risk per financial ratios.")
    elif z_zone == "Safe Zone" and not z_reliable:
        bears.append(
            f"Altman Z-Score of {z_score} (nominally Safe Zone) is likely overstated: "
            f"X4 component = {x4_comp:.1f} suggests market cap data may be inflated. "
            "Treat with caution for a loss-making company."
        )
    elif z_zone == "Distress Zone":
        bears.append(f"Altman Z-Score in Distress Zone ({z_score}) — elevated financial risk.")

    # Leverage
    nd_ebitda = leverage.get("net_debt_ebitda")
    if nd_ebitda is not None and nd_ebitda < 1.0:
        bulls.append(f"Conservative leverage: Net Debt/EBITDA of {nd_ebitda:.1f}× — balance sheet optionality.")
    elif nd_ebitda is not None and nd_ebitda > 4.0:
        bears.append(f"High leverage ({nd_ebitda:.1f}× Net Debt/EBITDA) — refinancing risk in current rate environment.")

    # Beta
    beta = info.get("beta")
    if beta and beta > 1.5:
        bears.append(f"High beta ({beta:.2f}) — significant volatility risk relative to the market.")
    elif beta and beta < 0.7:
        bulls.append(f"Defensive profile: beta of {beta:.2f} — lower volatility than the market.")

    # High-level red flags
    high_flags = [f for f in flags if f["level"] == "high"]
    for f in high_flags[:2]:
        bears.append(f["flag"] + ": " + f["detail"])

    # Sector drivers (first 2)
    for d in ctx.get("drivers", [])[:2]:
        bulls.append(d)

    # Sector risks (first 1)
    for r in ctx.get("risks", [])[:1]:
        bears.append(r)

    # Ensure at least 1 bullet each
    if not bulls:
        bulls = ["Assess revenue growth, margins, and competitive positioning before forming a view."]
    if not bears:
        bears = ["Monitor valuation multiples relative to sector peers and historical averages."]

    bull_li = "".join(f"<li>{b}</li>" for b in bulls[:6])
    bear_li = "".join(f"<li>{b}</li>" for b in bears[:6])

    return f"""
<div class="section">
  <div class="section-title">Investment Thesis — Auto-Generated Analysis</div>
  <div class="section-body">
    <div class="thesis-grid">
      <div class="thesis-card thesis-bull">
        <h4>🟢 Bull Case</h4>
        <ul>{bull_li}</ul>
      </div>
      <div class="thesis-card thesis-bear">
        <h4>🔴 Bear Case</h4>
        <ul>{bear_li}</ul>
      </div>
    </div>
    <p style="font-size:10.5px;color:var(--muted);margin-top:14px">
      ⚠️ This analysis is auto-generated from financial data only. It does not constitute investment advice.
      Always supplement with qualitative research, industry expertise, and professional financial guidance.
    </p>
  </div>
</div>"""


def _footer(ticker: str) -> str:
    return f"""
<div class="report-footer">
  <p>Financial Analyzer Pro · {ticker} · {datetime.now():%Y-%m-%d %H:%M}</p>
  <p style="margin-top:4px">Data source: Yahoo Finance (yfinance). For informational purposes only.
  Past performance does not guarantee future results. Not investment advice.</p>
</div>"""


# ── Master report function ────────────────────────────────────────────────────

def generate_report(data: dict, m: dict, ctx: dict, peers: list[dict],
                    spy_prices=None, output_path: str = "report.html") -> str:
    """
    Generate a complete self-contained HTML financial report.

    Parameters
    ----------
    data        : dict  — output of FinancialData.fetch_all()
    m           : dict  — output of compute_all_metrics()
    ctx         : dict  — output of get_sector_context()
    peers       : list  — list of peer key-metric dicts
    spy_prices  : DataFrame or None — SPY price history for comparison chart
    output_path : str   — where to save the HTML file

    Returns
    -------
    str — the full HTML string
    """
    parsed = data["parsed"]
    info   = data["info"]

    # Generate charts
    c1 = _chart_revenue_income(parsed)
    c2 = _chart_margins(parsed, m["margins"])
    c3 = _chart_fcf(parsed)
    c4 = _chart_price_vs_spy(data.get("prices"), spy_prices)

    # Build HTML
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Financial Analysis — {data['ticker']}</title>
{_css()}
</head>
<body>
{_header(info, data, m)}
<div class="content">
{_exec_dashboard(data, m)}
{_company_profile(data)}
{_financial_statements(data)}
{_charts_section(c1, c2, c3, c4)}
{_profitability(data, m)}
{_valuation(data, m, ctx)}
{_risk_indicators(m, info.get("sector", ""))}
{_sector_context(ctx)}
{_peers_section(peers)}
{_investment_thesis(data, m, ctx)}
</div>
{_footer(data['ticker'])}
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    return html
