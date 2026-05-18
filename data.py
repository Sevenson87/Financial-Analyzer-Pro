"""
data.py — Financial Data Layer
===============================
Robust yfinance wrapper with multi-key fallbacks for column name variability
across yfinance versions. All monetary values returned in raw USD (not millions).
"""

import yfinance as yf
import pandas as pd
import numpy as np
from typing import Optional


# ── Helper: safe row extraction from yfinance DataFrames ─────────────────────

def _get(df: pd.DataFrame, keys: list[str], col: int = 0, default=None):
    """Try multiple row name variants; return first found non-NaN value."""
    if df is None or df.empty:
        return default
    for key in keys:
        if key in df.index:
            vals = df.loc[key]
            if isinstance(vals, pd.Series):
                # Most recent = first column
                for i in range(min(col + 1, len(vals))):
                    v = vals.iloc[col - i if col > i else 0]
                    if pd.notna(v):
                        return float(v)
    return default


def _series(df: pd.DataFrame, keys: list[str]) -> Optional[pd.Series]:
    """Return a pd.Series for a row (all years), or None."""
    if df is None or df.empty:
        return None
    for key in keys:
        if key in df.index:
            s = df.loc[key].dropna()
            if not s.empty:
                return s.astype(float)
    return None


# ── Row name aliases (yfinance renames fields between versions) ───────────────

_REVENUE   = ["Total Revenue", "Revenue", "TotalRevenue"]
_GROSS     = ["Gross Profit", "GrossProfit"]
_OPINCOME  = ["Operating Income", "EBIT", "OperatingIncome", "Operating Profit"]
_NETINCOME = ["Net Income", "NetIncome", "Net Income Common Stockholders"]
_EPS       = ["Diluted EPS", "Basic EPS", "DilutedEPS", "BasicEPS"]
_EBITDA    = ["EBITDA", "Ebitda", "Normalized EBITDA"]
_INTEREST  = ["Interest Expense", "InterestExpense", "Net Interest Income"]
_TAX       = ["Tax Provision", "Income Tax Expense", "TaxProvision"]
_RND       = ["Research And Development", "Research & Development", "ResearchAndDevelopment"]

_ASSETS    = ["Total Assets", "TotalAssets"]
_LIAB      = ["Total Liabilities Net Minority Interest", "Total Liabilities", "TotalLiabilities"]
_EQUITY    = ["Total Equity Gross Minority Interest", "Stockholders Equity",
              "Total Stockholder Equity", "TotalEquity", "CommonStockEquity"]
_CASH      = ["Cash And Cash Equivalents", "Cash", "CashAndCashEquivalents",
              "Cash Cash Equivalents And Short Term Investments"]
_SHORTDEBT = ["Current Debt", "Short Term Debt", "CurrentDebt"]
_LONGDEBT  = ["Long Term Debt", "LongTermDebt", "Long-Term Debt"]
_TOTALDEBT = ["Total Debt", "TotalDebt"]
_CURRASSETS= ["Current Assets", "TotalCurrentAssets"]
_CURRLIAB  = ["Current Liabilities", "TotalCurrentLiabilities"]
_RETAINED  = ["Retained Earnings", "RetainedEarnings"]
_INVENTORY = ["Inventory", "Inventories"]
_RECEIVABLE= ["Net Receivables", "Accounts Receivable", "NetReceivables"]

_OCF       = ["Operating Cash Flow", "Total Cash From Operating Activities",
              "OperatingCashFlow", "Cash From Operations"]
_CAPEX     = ["Capital Expenditure", "Capital Expenditures", "CapEx",
              "Purchases Of Property Plant And Equipment", "CapitalExpenditure"]
_FCF       = ["Free Cash Flow", "FreeCashFlow"]


# ── Main data class ───────────────────────────────────────────────────────────

class FinancialData:
    """
    Downloads and organizes all financial data for a given ticker.

    Parameters
    ----------
    ticker : str
        Yahoo Finance ticker symbol (e.g. "AAPL", "MSFT", "NVDA").
    """

    def __init__(self, ticker: str):
        self.ticker_sym = ticker.strip().upper()
        self.tk = yf.Ticker(self.ticker_sym)

    def fetch_all(self) -> dict:
        """
        Fetch complete financial dataset for this ticker.

        Returns
        -------
        dict with keys:
            ticker, info, income, balance, cashflow, q_income,
            prices, dividends, parsed
        """
        info       = self.tk.info or {}
        income     = self.tk.financials          # Annual, cols = dates (newest first)
        balance    = self.tk.balance_sheet
        cashflow   = self.tk.cashflow
        q_income   = self.tk.quarterly_financials
        prices     = self.tk.history(period="5y")
        dividends  = self.tk.dividends

        # Pre-parse key values for easy access
        parsed = self._parse(info, income, balance, cashflow)

        return {
            "ticker":    self.ticker_sym,
            "info":      info,
            "income":    income,
            "balance":   balance,
            "cashflow":  cashflow,
            "q_income":  q_income,
            "prices":    prices,
            "dividends": dividends,
            "parsed":    parsed,
        }

    def fetch_key_metrics(self) -> dict:
        """
        Fetch a minimal set of metrics for peer comparison table.
        Fast single-call — only uses ticker.info.
        """
        info = self.tk.info or {}
        return {
            "ticker":        self.ticker_sym,
            "name":          info.get("shortName", self.ticker_sym),
            "market_cap":    info.get("marketCap"),
            "revenue":       info.get("totalRevenue"),
            "net_margin":    info.get("profitMargins"),
            "gross_margin":  info.get("grossMargins"),
            "pe":            info.get("trailingPE"),
            "fwd_pe":        info.get("forwardPE"),
            "ev_ebitda":     info.get("enterpriseToEbitda"),
            "roe":           info.get("returnOnEquity"),
            "roa":           info.get("returnOnAssets"),
            "debt_equity":   info.get("debtToEquity"),
            "rev_growth":    info.get("revenueGrowth"),
            "beta":          info.get("beta"),
            "div_yield":     info.get("dividendYield"),
        }

    def _parse(self, info: dict, income, balance, cashflow) -> dict:
        """Pre-parse all key line items into a flat dict for downstream use."""
        p = {}

        # ── Income statement (years 0–3, newest = 0) ─────────────────────────
        p["revenue"]      = [_get(income, _REVENUE, i) for i in range(4)]
        p["gross"]        = [_get(income, _GROSS, i) for i in range(4)]
        p["op_income"]    = [_get(income, _OPINCOME, i) for i in range(4)]
        p["net_income"]   = [_get(income, _NETINCOME, i) for i in range(4)]
        p["ebitda"]       = [_get(income, _EBITDA, i) for i in range(4)]
        p["interest_exp"] = [_get(income, _INTEREST, i) for i in range(4)]
        p["rnd"]          = [_get(income, _RND, i) for i in range(4)]

        # ── Balance sheet ─────────────────────────────────────────────────────
        p["total_assets"]  = [_get(balance, _ASSETS, i) for i in range(4)]
        p["total_liab"]    = [_get(balance, _LIAB, i) for i in range(4)]
        p["equity"]        = [_get(balance, _EQUITY, i) for i in range(4)]
        p["cash"]          = [_get(balance, _CASH, i) for i in range(4)]
        p["long_debt"]     = [_get(balance, _LONGDEBT, i) for i in range(4)]
        p["total_debt"]    = [_get(balance, _TOTALDEBT + _LONGDEBT, i) for i in range(4)]
        p["curr_assets"]   = [_get(balance, _CURRASSETS, i) for i in range(4)]
        p["curr_liab"]     = [_get(balance, _CURRLIAB, i) for i in range(4)]
        p["retained"]      = [_get(balance, _RETAINED, i) for i in range(4)]
        p["inventory"]     = [_get(balance, _INVENTORY, i) for i in range(4)]
        p["receivable"]    = [_get(balance, _RECEIVABLE, i) for i in range(4)]

        # ── Cash flow ─────────────────────────────────────────────────────────
        p["ocf"]           = [_get(cashflow, _OCF, i) for i in range(4)]
        capex_raw          = [_get(cashflow, _CAPEX, i) for i in range(4)]
        # Capex is often stored negative in yfinance → ensure positive for display
        p["capex"]         = [abs(v) if v is not None else None for v in capex_raw]
        p["fcf"]           = [_get(cashflow, _FCF, i) for i in range(4)]
        # Fallback: compute FCF = OCF - Capex if not directly available
        for i in range(4):
            if p["fcf"][i] is None and p["ocf"][i] is not None and p["capex"][i] is not None:
                p["fcf"][i] = p["ocf"][i] - p["capex"][i]

        # ── Year labels ───────────────────────────────────────────────────────
        if income is not None and not income.empty:
            p["years"] = [str(c.year) if hasattr(c, "year") else str(c)[:4]
                          for c in income.columns[:4]]
        else:
            p["years"] = ["Y0", "Y-1", "Y-2", "Y-3"]

        return p
