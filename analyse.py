"""
Financial Analyzer Pro — Main Entry Point
==========================================
Institutional-grade fundamental analysis report generator.
Fetches financial statements, computes advanced metrics, and
produces a professional self-contained HTML report.

Usage
-----
    python analyse.py AAPL
    python analyse.py NVDA --peers AMD INTC QCOM AVGO
    python analyse.py MSFT --peers AAPL GOOGL META AMZN --no-browser

Examples
--------
    python analyse.py AAPL
    python analyse.py JPM --peers BAC WFC GS MS
    python analyse.py XOM --peers CVX COP SLB
    python analyse.py NOVO-B.CO                    # International tickers work too
"""

import sys
import io

# ── UTF-8 on Windows ──────────────────────────────────────────────────────────
if sys.platform == "win32":
    import os as _os
    _os.system("chcp 65001 > nul")
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

import os
import time
import argparse
import yfinance as yf
from datetime import datetime

from data            import FinancialData
from metrics         import compute_all_metrics
from sector_context  import get_sector_context
from report          import generate_report


# ── Helpers ───────────────────────────────────────────────────────────────────

def _header():
    print("\n" + "═" * 65)
    print("  FINANCIAL ANALYZER PRO")
    print("  Institutional Fundamental Analysis System")
    print("═" * 65)
    print(f"  {datetime.now():%Y-%m-%d %H:%M:%S}")
    print("═" * 65 + "\n")


def _section(title: str):
    print(f"\n{'─' * 55}")
    print(f"  {title}")
    print(f"{'─' * 55}")


def _progress(msg: str):
    print(f"  ✓ {msg}")


def _warn(msg: str):
    print(f"  ⚠ {msg}")


# ── Known peers database ──────────────────────────────────────────────────────
# Used as default when --peers not specified and ticker is in the map.
# 571 unique tickers across 40+ sectors — US, European, and Canadian coverage.
# Sources: GICS classification, S&P 500, TSX, EU blue chips, ADRs.

KNOWN_PEERS = {

    # ── Magnificent 7 / Big Tech ──────────────────────────────────────────────
    "AAPL":  ["MSFT", "GOOGL", "META", "AMZN"],
    "MSFT":  ["AAPL", "GOOGL", "AMZN", "ORCL"],
    "GOOGL": ["META", "MSFT", "AMZN", "SNAP"],
    "GOOG":  ["META", "MSFT", "AMZN", "SNAP"],
    "META":  ["GOOGL", "SNAP", "PINS", "RDDT"],
    "AMZN":  ["MSFT", "GOOGL", "WMT", "BABA"],
    "NVDA":  ["AMD", "INTC", "AVGO", "QCOM"],
    "TSLA":  ["GM", "F", "RIVN", "NIO"],

    # ── Enterprise Software / SaaS ────────────────────────────────────────────
    "CRM":   ["NOW", "WDAY", "ORCL", "SAP"],
    "NOW":   ["CRM", "WDAY", "HUBS", "ORCL"],
    "WDAY":  ["CRM", "NOW", "ORCL", "SAP"],
    "ORCL":  ["MSFT", "CRM", "SAP", "NOW"],
    "SAP":   ["ORCL", "CRM", "NOW", "WDAY"],
    "ADBE":  ["CRM", "MSFT", "NOW", "FIGM"],
    "INTU":  ["ADP", "PAYX", "SSNC", "FIS"],
    "ADP":   ["PAYX", "INTU", "SSNC", "IBM"],
    "PAYX":  ["ADP", "INTU", "SSNC", "RCM"],
    "HUBS":  ["CRM", "NOW", "DDOG", "MKTX"],
    "DDOG":  ["SNOW", "MDB", "ESTC", "DT"],
    "SNOW":  ["DDOG", "MDB", "PLTR", "NET"],
    "MDB":   ["SNOW", "DDOG", "ORCL", "MSFT"],
    "PLTR":  ["SNOW", "IBM", "SAIC", "LDOS"],
    "SHOP":  ["AMZN", "EBAY", "WIX", "BIGC"],
    "TEAM":  ["MSFT", "ORCL", "DDOG", "ZM"],
    "ZM":    ["MSFT", "GOOGL", "CSCO", "RNG"],
    "TWLO":  ["MSFT", "CRM", "GOOGL", "BAND"],
    "U":     ["EA", "TTWO", "MSFT", "RBLX"],   # Unity
    "RBLX":  ["EA", "TTWO", "U", "NTES"],
    "WIX":   ["SHOP", "SQSP", "GOOGL", "AMZN"],

    # ── Cybersecurity ─────────────────────────────────────────────────────────
    "CRWD":  ["PANW", "FTNT", "ZS", "S"],
    "PANW":  ["CRWD", "FTNT", "ZS", "CYBR"],
    "FTNT":  ["PANW", "CRWD", "ZS", "CHKP"],
    "ZS":    ["PANW", "CRWD", "FTNT", "NET"],
    "S":     ["CRWD", "PANW", "CYBR", "ESET"],
    "CYBR":  ["PANW", "CRWD", "ZS", "S"],
    "NET":   ["ZS", "AKAM", "FSLY", "CRWD"],
    "CHKP":  ["FTNT", "PANW", "CRWD", "CYLC"],

    # ── AI / Semiconductors — Design ──────────────────────────────────────────
    "AMD":   ["NVDA", "INTC", "QCOM", "AVGO"],
    "INTC":  ["AMD", "NVDA", "TSM", "QCOM"],
    "QCOM":  ["AMD", "AVGO", "MRVL", "NXPI"],
    "AVGO":  ["QCOM", "MRVL", "ADI", "TXN"],
    "TSM":   ["INTC", "ASML", "AMAT", "LRCX"],
    "ARM":   ["INTC", "AMD", "QCOM", "NVDA"],
    "ADI":   ["TXN", "MCHP", "NXPI", "ON"],
    "TXN":   ["ADI", "MCHP", "NXPI", "MRVL"],
    "MRVL":  ["AVGO", "QCOM", "ADI", "AMD"],
    "MCHP":  ["TXN", "ADI", "NXPI", "ON"],
    "NXPI":  ["TXN", "ADI", "MCHP", "ON"],
    "ON":    ["NXPI", "MCHP", "ADI", "STM"],
    "MPWR":  ["ADI", "TXN", "MCHP", "POWI"],
    "SMCI":  ["NVDA", "AMD", "MU", "WDC"],    # Super Micro
    "MU":    ["WDC", "NVDA", "SMCI", "INTC"], # Micron

    # ── Semiconductor Equipment ───────────────────────────────────────────────
    "ASML":  ["AMAT", "LRCX", "KLAC", "TER"],
    "AMAT":  ["LRCX", "KLAC", "ASML", "TER"],
    "LRCX":  ["AMAT", "KLAC", "ASML", "UCTT"],
    "KLAC":  ["AMAT", "LRCX", "ASML", "MKS"],

    # ── Networking / Infrastructure ───────────────────────────────────────────
    "CSCO":  ["JNPR", "ANET", "HPE", "NTAP"],
    "ANET":  ["CSCO", "JNPR", "NVDA", "NTAP"],
    "JNPR":  ["CSCO", "ANET", "HPE", "NTAP"],
    "HPE":   ["CSCO", "DELL", "IBM", "NTAP"],
    "DELL":  ["HPE", "AAPL", "MSFT", "NTAP"],

    # ── Social Media ─────────────────────────────────────────────────────────
    "SNAP":  ["META", "PINS", "GOOGL", "RDDT"],
    "PINS":  ["META", "SNAP", "GOOGL", "TTD"],
    "RDDT":  ["META", "SNAP", "GOOGL", "PINS"],
    "MTCH":  ["BMBL", "META", "AAPL", "GOOGL"],
    "BMBL":  ["MTCH", "META", "AAPL", "GOOGL"],
    "TTD":   ["GOOGL", "META", "MGNI", "PUBM"],

    # ── Streaming / Entertainment / Media ────────────────────────────────────
    "NFLX":  ["DIS", "PARA", "WBD", "SPOT"],
    "SPOT":  ["NFLX", "AAPL", "GOOGL", "AMZN"],
    "DIS":   ["NFLX", "CMCSA", "WBD", "PARA"],
    "WBD":   ["DIS", "NFLX", "PARA", "CMCSA"],
    "PARA":  ["DIS", "NFLX", "WBD", "FOX"],
    "CMCSA": ["DIS", "WBD", "CHTR", "T"],
    "FOX":   ["PARA", "DIS", "WBD", "NYT"],
    "ROKU":  ["AMZN", "GOOGL", "AAPL", "NFLX"],
    "LYV":   ["CZR", "MGM", "AMC", "IMAX"],   # Live Nation

    # ── Telecom ───────────────────────────────────────────────────────────────
    "T":     ["VZ", "TMUS", "CMCSA", "CHTR"],
    "VZ":    ["T", "TMUS", "CMCSA", "LUMN"],
    "TMUS":  ["T", "VZ", "DISH", "CMCSA"],
    "CHTR":  ["CMCSA", "T", "VZ", "LUMN"],

    # ── EV ────────────────────────────────────────────────────────────────────
    "RIVN":  ["TSLA", "LCID", "NIO", "GM"],
    "LCID":  ["TSLA", "RIVN", "NIO", "XPEV"],
    "NIO":   ["TSLA", "XPEV", "LI", "BYDDF"],
    "XPEV":  ["NIO", "LI", "TSLA", "BYDDF"],
    "LI":    ["NIO", "XPEV", "TSLA", "BYDDF"],

    # ── Traditional Auto ──────────────────────────────────────────────────────
    "GM":    ["F", "STLA", "TM", "TSLA"],
    "F":     ["GM", "STLA", "TM", "TSLA"],
    "STLA":  ["GM", "F", "TM", "HMC"],
    "TM":    ["HMC", "GM", "F", "VWAGY"],
    "HMC":   ["TM", "STLA", "GM", "F"],

    # ── US Large Banks ────────────────────────────────────────────────────────
    "JPM":   ["BAC", "WFC", "GS", "MS"],
    "BAC":   ["JPM", "WFC", "C", "USB"],
    "WFC":   ["JPM", "BAC", "C", "USB"],
    "C":     ["JPM", "BAC", "WFC", "GS"],
    "GS":    ["MS", "JPM", "C", "BX"],
    "MS":    ["GS", "JPM", "C", "BAC"],

    # ── US Regional Banks ─────────────────────────────────────────────────────
    "USB":   ["PNC", "TFC", "FITB", "KEY"],
    "PNC":   ["USB", "TFC", "FITB", "CFG"],
    "TFC":   ["PNC", "USB", "FITB", "CFG"],
    "FITB":  ["PNC", "TFC", "KEY", "HBAN"],
    "KEY":   ["FITB", "HBAN", "PNC", "CFG"],
    "CFG":   ["TFC", "FITB", "KEY", "HBAN"],
    "HBAN":  ["KEY", "FITB", "CFG", "MTB"],
    "MTB":   ["HBAN", "CFG", "FITB", "CMA"],
    "CMA":   ["MTB", "HBAN", "ZION", "WAL"],
    "ZION":  ["CMA", "WAL", "PACW", "WTFC"],
    "SCHW":  ["IBKR", "MS", "GS", "RJF"],
    "IBKR":  ["SCHW", "HOOD", "MS", "GS"],

    # ── Investment Banks / Asset Management ───────────────────────────────────
    "BX":    ["KKR", "APO", "ARES", "CG"],
    "KKR":   ["BX", "APO", "ARES", "CG"],
    "APO":   ["BX", "KKR", "ARES", "BAM"],
    "ARES":  ["BX", "KKR", "APO", "CG"],
    "BN":    ["BAM", "BX", "KKR", "APO"],
    "BAM":   ["BN", "BX", "KKR", "APO"],
    "CG":    ["BX", "KKR", "APO", "ARES"],
    "RJF":   ["SCHW", "IBKR", "LPL", "SF"],

    # ── Insurance ─────────────────────────────────────────────────────────────
    "BRK-B": ["CB", "AIG", "MET", "PRU"],
    "CB":    ["AIG", "ALL", "TRV", "PGR"],
    "AIG":   ["MET", "PRU", "CB", "ALL"],
    "MET":   ["PRU", "AIG", "LNC", "UNM"],
    "PRU":   ["MET", "AIG", "LNC", "SFG"],
    "ALL":   ["PGR", "TRV", "CB", "HIG"],
    "PGR":   ["ALL", "TRV", "CB", "HIG"],
    "TRV":   ["ALL", "PGR", "CB", "HIG"],
    "HIG":   ["ALL", "TRV", "PGR", "CB"],
    "MKL":   ["BRK-B", "CB", "RE", "RNR"],   # Markel
    "RNR":   ["MKL", "CB", "RE", "AXS"],

    # ── Payments / Fintech ────────────────────────────────────────────────────
    "V":     ["MA", "AXP", "PYPL", "FIS"],
    "MA":    ["V", "AXP", "PYPL", "FISV"],
    "AXP":   ["V", "MA", "PYPL", "DFS"],
    "PYPL":  ["V", "MA", "SQ", "AXP"],
    "SQ":    ["PYPL", "V", "AFRM", "HOOD"],
    "FIS":   ["FISV", "GPN", "V", "MA"],
    "FISV":  ["FIS", "GPN", "V", "MA"],
    "GPN":   ["FIS", "FISV", "V", "MA"],
    "DFS":   ["AXP", "COF", "SYF", "SLM"],
    "COF":   ["DFS", "AXP", "SYF", "BAC"],
    "SYF":   ["COF", "DFS", "AXP", "ALLY"],
    "ALLY":  ["COF", "SYF", "CACC", "SC"],
    "COIN":  ["HOOD", "IBKR", "SQ", "MSTR"],
    "HOOD":  ["COIN", "SCHW", "SQ", "IBKR"],
    "AFRM":  ["PYPL", "SQ", "UPST", "LC"],
    "UPST":  ["AFRM", "SQ", "LC", "SOFI"],
    "SOFI":  ["UPST", "AFRM", "LC", "HOOD"],
    "MSTR":  ["COIN", "RIOT", "MARA", "HUT"],   # Bitcoin treasury proxy
    "RIOT":  ["MARA", "HUT", "CIFR", "MSTR"],
    "MARA":  ["RIOT", "HUT", "CIFR", "MSTR"],

    # ── Canadian Banks ────────────────────────────────────────────────────────
    "RY":    ["TD", "BNS", "BMO", "CM"],
    "TD":    ["RY", "BNS", "BMO", "CM"],
    "BNS":   ["RY", "TD", "BMO", "CM"],
    "BMO":   ["RY", "TD", "BNS", "CM"],
    "CM":    ["RY", "TD", "BNS", "BMO"],
    "NA":    ["RY", "TD", "BMO", "CM"],

    # ── Canadian Insurance / Asset Mgmt ──────────────────────────────────────
    "MFC":   ["SLF", "GWO", "IAG.TO", "PRU"],   # Manulife
    "SLF":   ["MFC", "GWO", "PRU", "MET"],

    # ── European Banks (US-listed ADRs) ──────────────────────────────────────
    "HSBC":  ["BARC", "DB", "UBS", "BNP"],
    "DB":    ["UBS", "BNP", "HSBC", "BARC"],
    "UBS":   ["DB", "BNP", "HSBC", "BARC"],
    "ING":   ["BNP", "DB", "SAN", "BBVA"],
    "SAN":   ["BNP", "DB", "BBVA", "ING"],
    "BBVA":  ["SAN", "BNP", "DB", "ING"],

    # ── Oil & Gas — Supermajors ───────────────────────────────────────────────
    "XOM":   ["CVX", "COP", "SHEL", "TTE"],
    "CVX":   ["XOM", "COP", "SHEL", "BP"],
    "SHEL":  ["XOM", "CVX", "TTE", "BP"],
    "BP":    ["SHEL", "XOM", "CVX", "TTE"],
    "TTE":   ["XOM", "CVX", "SHEL", "BP"],
    "COP":   ["XOM", "CVX", "EOG", "DVN"],

    # ── Oil & Gas — E&P ───────────────────────────────────────────────────────
    "EOG":   ["COP", "DVN", "FANG", "OXY"],
    "DVN":   ["EOG", "COP", "FANG", "OXY"],
    "FANG":  ["EOG", "DVN", "COP", "OXY"],
    "OXY":   ["COP", "EOG", "DVN", "FANG"],
    "APA":   ["DVN", "OXY", "COP", "MRO"],
    "MRO":   ["APA", "DVN", "OXY", "COP"],
    "HES":   ["COP", "EOG", "OXY", "APA"],
    "CTRA":  ["DVN", "OXY", "FANG", "SWN"],

    # ── Oil & Gas — Refining ──────────────────────────────────────────────────
    "MPC":   ["PSX", "VLO", "PBF", "HFC"],
    "PSX":   ["VLO", "MPC", "PBF", "HFC"],
    "VLO":   ["PSX", "MPC", "PBF", "HFC"],

    # ── Oil & Gas — Services ──────────────────────────────────────────────────
    "SLB":   ["HAL", "BKR", "PTEN", "NOV"],
    "HAL":   ["SLB", "BKR", "PTEN", "HP"],
    "BKR":   ["SLB", "HAL", "NOV", "PTEN"],

    # ── Pipelines / Midstream ─────────────────────────────────────────────────
    "KMI":   ["WMB", "ET", "EPD", "TRGP"],
    "WMB":   ["KMI", "ET", "EPD", "OKE"],
    "ET":    ["KMI", "WMB", "EPD", "OKE"],
    "EPD":   ["ET", "WMB", "KMI", "MMP"],
    "ENB":   ["TRP", "PPL", "WMB", "KMI"],    # Enbridge (Canadian)
    "TRP":   ["ENB", "PPL", "WMB", "KMI"],    # TC Energy

    # ── Renewables / Clean Energy ─────────────────────────────────────────────
    "NEE":   ["DUK", "SO", "AEP", "ENPH"],
    "ENPH":  ["FSLR", "RUN", "SEDG", "ARRY"],
    "FSLR":  ["ENPH", "CSIQ", "JKS", "SEDG"],
    "RUN":   ["ENPH", "FSLR", "NOVA", "ARRY"],
    "SEDG":  ["ENPH", "FSLR", "ARRY", "NEP"],

    # ── Pharma — Large Cap ────────────────────────────────────────────────────
    "JNJ":   ["PFE", "MRK", "ABBV", "LLY"],
    "PFE":   ["JNJ", "MRK", "ABBV", "AZN"],
    "MRK":   ["JNJ", "PFE", "ABBV", "LLY"],
    "ABBV":  ["JNJ", "PFE", "MRK", "AMGN"],
    "LLY":   ["NVO", "ABBV", "MRK", "PFE"],
    "NVO":   ["LLY", "AZN", "PFE", "ABBV"],
    "AZN":   ["PFE", "MRK", "NVO", "GSK"],
    "GSK":   ["AZN", "PFE", "MRK", "NVO"],
    "SNY":   ["PFE", "AZN", "GSK", "NVO"],
    "BMY":   ["JNJ", "PFE", "MRK", "ABBV"],
    "AMGN":  ["ABBV", "REGN", "VRTX", "BIIB"],
    "GILD":  ["BMY", "MRK", "ABBV", "REGN"],
    "RHHBY": ["NVO", "AZN", "GSK", "SNY"],

    # ── Biotech ───────────────────────────────────────────────────────────────
    "MRNA":  ["BNTX", "PFE", "NVO", "NVAX"],
    "BNTX":  ["MRNA", "PFE", "AZN", "NVAX"],
    "REGN":  ["VRTX", "AMGN", "BIIB", "ALNY"],
    "VRTX":  ["REGN", "AMGN", "BIIB", "ALNY"],
    "BIIB":  ["VRTX", "REGN", "ALNY", "AMGN"],
    "ALNY":  ["BIIB", "VRTX", "REGN", "BMRN"],
    "BMRN":  ["ALNY", "VRTX", "REGN", "RARE"],
    "SGEN":  ["REGN", "ABBV", "BMY", "BIIB"],
    "NTLA":  ["ALNY", "EDIT", "BEAM", "CRSP"],
    "CRSP":  ["NTLA", "EDIT", "BEAM", "ALNY"],
    "EDIT":  ["CRSP", "NTLA", "BEAM", "ALNY"],

    # ── Medical Devices ───────────────────────────────────────────────────────
    "MDT":   ["ABT", "SYK", "BSX", "ZBH"],
    "ABT":   ["MDT", "SYK", "BSX", "JNJ"],
    "SYK":   ["MDT", "ZBH", "BSX", "HOLX"],
    "BSX":   ["MDT", "ABT", "SYK", "ISRG"],
    "ISRG":  ["MDT", "SYK", "BSX", "MZOR"],
    "EW":    ["MDT", "ABT", "BSX", "JNJ"],
    "ZBH":   ["SYK", "MDT", "HOLX", "JNJ"],
    "BAX":   ["ABT", "MDT", "SYK", "BDX"],
    "BDX":   ["BAX", "ABT", "MDT", "TMO"],

    # ── Life Sciences Tools ───────────────────────────────────────────────────
    "TMO":   ["DHR", "A", "WAT", "ILMN"],
    "DHR":   ["TMO", "A", "ILMN", "WAT"],
    "ILMN":  ["TMO", "DHR", "ONT", "PACB"],
    "A":     ["TMO", "DHR", "WAT", "BIO"],
    "WAT":   ["A", "TMO", "DHR", "TECH"],
    "MTD":   ["TMO", "DHR", "A", "WAT"],     # Mettler-Toledo

    # ── Managed Care / Health Insurance ──────────────────────────────────────
    "UNH":   ["CVS", "CI", "HUM", "ELV"],
    "CVS":   ["UNH", "CI", "HUM", "ELV"],
    "CI":    ["UNH", "CVS", "HUM", "ELV"],
    "HUM":   ["UNH", "CI", "CVS", "MOH"],
    "ELV":   ["UNH", "CI", "HUM", "CVS"],
    "MOH":   ["HUM", "CNC", "ELV", "UNH"],
    "CNC":   ["MOH", "ELV", "HUM", "UNH"],

    # ── Consumer Discretionary — E-Commerce ───────────────────────────────────
    "WMT":   ["TGT", "COST", "AMZN", "KR"],
    "TGT":   ["WMT", "COST", "AMZN", "DG"],
    "COST":  ["WMT", "TGT", "BJ", "AMZN"],
    "BABA":  ["JD", "PDD", "AMZN", "BIDU"],
    "JD":    ["BABA", "PDD", "AMZN", "VIPS"],
    "PDD":   ["BABA", "JD", "AMZN", "SE"],
    "SE":    ["BABA", "JD", "GRAB", "MELI"],   # Sea Limited
    "MELI":  ["AMZN", "SE", "BABA", "EBAY"],   # MercadoLibre
    "EBAY":  ["AMZN", "ETSY", "BABA", "MELI"],
    "ETSY":  ["EBAY", "AMZN", "W", "PINS"],
    "W":     ["HD", "LOW", "AMZN", "EBAY"],    # Wayfair
    "KR":    ["WMT", "COST", "ACI", "SFM"],
    "DG":    ["DLTR", "WMT", "TGT", "FIVE"],
    "DLTR":  ["DG", "WMT", "TGT", "FIVE"],

    # ── QSR / Restaurants ────────────────────────────────────────────────────
    "MCD":   ["SBUX", "QSR", "YUM", "CMG"],
    "SBUX":  ["MCD", "QSR", "CMG", "DNKN"],
    "QSR":   ["MCD", "SBUX", "YUM", "WEN"],
    "YUM":   ["MCD", "QSR", "CMG", "JACK"],
    "CMG":   ["MCD", "SBUX", "WING", "SHAK"],
    "WEN":   ["MCD", "QSR", "JACK", "DPZ"],
    "DPZ":   ["YUM", "QSR", "CMG", "WEN"],
    "WING":  ["CMG", "MCD", "SHAK", "YUM"],

    # ── Apparel / Sportswear ──────────────────────────────────────────────────
    "NKE":   ["LULU", "ADDYY", "UAA", "SKX"],
    "LULU":  ["NKE", "UAA", "PTON", "GFL"],
    "UAA":   ["NKE", "LULU", "ADDYY", "SKX"],
    "SKX":   ["NKE", "UAA", "ADDYY", "CROX"],
    "CROX":  ["SKX", "BOOT", "NKE", "UAA"],
    "VFC":   ["NKE", "LULU", "RL", "UAA"],

    # ── Luxury / Premium Consumer ─────────────────────────────────────────────
    "LVMUY": ["CFRUY", "PPRUY", "RL", "TPR"],
    "PPRUY": ["LVMUY", "CFRUY", "RL", "TPR"],
    "RL":    ["LVMUY", "PVH", "CPRI", "TPR"],
    "TPR":   ["CPRI", "RL", "LULU", "VFC"],
    "CPRI":  ["TPR", "RL", "LVMUY", "FOSL"],
    "PVH":   ["RL", "HBI", "VFC", "TPR"],

    # ── Home Improvement / Building ───────────────────────────────────────────
    "HD":    ["LOW", "ORLY", "AZO", "TSCO"],
    "LOW":   ["HD", "ORLY", "FND", "SHW"],
    "SHW":   ["RPM", "PPG", "AXTA", "LOW"],
    "ORLY":  ["AZO", "AAP", "GPC", "HD"],
    "AZO":   ["ORLY", "AAP", "GPC", "HD"],

    # ── Consumer Staples — Food & Beverage ───────────────────────────────────
    "KO":    ["PEP", "MNST", "CELH", "FIZZ"],
    "PEP":   ["KO", "MNST", "KHC", "GIS"],
    "MDLZ":  ["KHC", "GIS", "K", "CPB"],
    "KHC":   ["MDLZ", "GIS", "K", "CPB"],
    "GIS":   ["KHC", "MDLZ", "CPB", "SJM"],
    "K":     ["GIS", "MDLZ", "KHC", "CPB"],
    "MNST":  ["KO", "PEP", "CELH", "BANG"],
    "CELH":  ["MNST", "KO", "PEP", "FIZZ"],
    "TSN":   ["HRL", "SAFM", "SFD", "JBS"],
    "HRL":   ["TSN", "MKC", "JBS", "SFD"],
    "ADM":   ["BG", "NTR", "MOS", "CF"],
    "BG":    ["ADM", "NTR", "MOS", "CF"],

    # ── Consumer Staples — Tobacco ────────────────────────────────────────────
    "MO":    ["PM", "BTI", "LO", "VGR"],
    "PM":    ["MO", "BTI", "IMBBY", "JAPAY"],
    "BTI":   ["PM", "MO", "IMBBY", "BATS"],

    # ── Consumer Staples — HPC / Personal Care ────────────────────────────────
    "PG":    ["CL", "UL", "KMB", "CHD"],
    "CL":    ["PG", "UL", "CHD", "EPC"],
    "UL":    ["PG", "CL", "KMB", "HENKY"],
    "KMB":   ["PG", "CL", "CHD", "UL"],
    "CHD":   ["PG", "CL", "KMB", "EPC"],
    "EL":    ["COTY", "UL", "PG", "CL"],
    "COTY":  ["EL", "UL", "PG", "CL"],

    # ── Off-Price Retail / Value ──────────────────────────────────────────────
    "TJX":   ["ROST", "BURL", "BJ", "OLLI"],
    "ROST":  ["TJX", "BURL", "OLLI", "BJ"],
    "BURL":  ["TJX", "ROST", "OLLI", "DG"],
    "FIVE":  ["DLTR", "DG", "OLLI", "BURL"],

    # ── Defense — Primes ──────────────────────────────────────────────────────
    "LMT":   ["RTX", "NOC", "GD", "BA"],
    "RTX":   ["LMT", "NOC", "GD", "HII"],
    "NOC":   ["LMT", "RTX", "GD", "HII"],
    "GD":    ["LMT", "RTX", "NOC", "HII"],
    "BA":    ["LMT", "GD", "NOC", "RTX"],
    "HII":   ["LMT", "RTX", "GD", "NOC"],
    "LHX":   ["RTX", "LMT", "NOC", "GD"],    # L3Harris
    "KTOS":  ["LHX", "AVAV", "LDOS", "SAIC"],
    "AVAV":  ["KTOS", "LHX", "AeroV", "NOC"],

    # ── Defense — IT Services / Government ───────────────────────────────────
    "LDOS":  ["SAIC", "BAH", "CACI", "PLTR"],
    "SAIC":  ["LDOS", "BAH", "CACI", "PLTR"],
    "BAH":   ["SAIC", "LDOS", "CACI", "ICFI"],
    "CACI":  ["SAIC", "LDOS", "BAH", "ICFI"],

    # ── Industrials — Machinery / Conglomerates ───────────────────────────────
    "GE":    ["HON", "RTX", "CAT", "MMM"],
    "HON":   ["GE", "MMM", "EMR", "ITW"],
    "MMM":   ["HON", "ITW", "EMR", "DHR"],
    "CAT":   ["DE", "PCAR", "CNH", "TEX"],
    "DE":    ["CAT", "PCAR", "CNH", "AGCO"],
    "PCAR":  ["DE", "CAT", "CNH", "NAV"],
    "EMR":   ["HON", "ITW", "ROK", "FTV"],
    "ITW":   ["HON", "EMR", "MMM", "PNR"],
    "ROK":   ["EMR", "HON", "ABB", "SIEGY"],
    "ETN":   ["HON", "EMR", "HUBB", "AMETEK"],
    "PH":    ["HON", "EMR", "IDEX", "ROK"],    # Parker Hannifin
    "XYL":   ["IDEX", "ROP", "FTV", "PH"],
    "IDEX":  ["XYL", "ROP", "PH", "FTV"],
    "AMETEK":["HON", "EMR", "FLIR", "ROP"],

    # ── Aerospace (Commercial) ────────────────────────────────────────────────
    "TDG":   ["RTX", "BA", "HEI", "ERJ"],    # TransDigm
    "HEI":   ["TDG", "BA", "HEICO_B", "RTX"],
    "ESLT":  ["RTX", "LMT", "HEI", "TDG"],  # Elbit Systems

    # ── Logistics / 3PL ───────────────────────────────────────────────────────
    "UPS":   ["FDX", "XPO", "ODFL", "JBHT"],
    "FDX":   ["UPS", "XPO", "ODFL", "CHRW"],
    "XPO":   ["FDX", "UPS", "ODFL", "JBHT"],
    "ODFL":  ["XPO", "SAIA", "JBHT", "ARCB"],
    "SAIA":  ["ODFL", "XPO", "ARCB", "JBHT"],
    "CHRW":  ["FDX", "UPS", "ECHO", "XPO"],
    "EXPD":  ["CHRW", "FDX", "UPS", "ECHO"],

    # ── Airlines ─────────────────────────────────────────────────────────────
    "DAL":   ["UAL", "AAL", "LUV", "ALK"],
    "UAL":   ["DAL", "AAL", "LUV", "ALK"],
    "AAL":   ["DAL", "UAL", "LUV", "JBLU"],
    "LUV":   ["DAL", "UAL", "AAL", "JBLU"],
    "ALK":   ["DAL", "LUV", "UAL", "JBLU"],
    "JBLU":  ["LUV", "ALK", "AAL", "SAVE"],
    "RYAAY": ["WIZZ", "EZJ", "DAL", "LUV"],   # Ryanair ADR

    # ── Railroads ────────────────────────────────────────────────────────────
    "UNP":   ["CSX", "NSC", "CP", "CN"],
    "CSX":   ["UNP", "NSC", "CP", "CN"],
    "NSC":   ["UNP", "CSX", "CP", "CN"],
    "CP":    ["CN", "UNP", "CSX", "NSC"],
    "CN":    ["CP", "UNP", "CSX", "NSC"],

    # ── Materials — Metals & Mining ───────────────────────────────────────────
    "FCX":   ["NEM", "VALE", "BHP", "SCCO"],
    "NEM":   ["FCX", "AEM", "KGC", "WPM"],
    "VALE":  ["FCX", "BHP", "RIO", "MT"],
    "BHP":   ["RIO", "VALE", "FCX", "NEM"],
    "RIO":   ["BHP", "VALE", "FCX", "CLF"],
    "MT":    ["NUE", "STLD", "X", "VALE"],
    "NUE":   ["STLD", "MT", "CLF", "X"],
    "STLD":  ["NUE", "CLF", "MT", "X"],
    "CLF":   ["NUE", "STLD", "MT", "X"],
    "AA":    ["RIO", "BHP", "CENX", "ALCOA"],
    "SCCO":  ["FCX", "VALE", "BHP", "RIO"],   # Southern Copper
    "AEM":   ["NEM", "KGC", "WPM", "GOLD"],
    "KGC":   ["NEM", "AEM", "WPM", "GOLD"],
    "WPM":   ["AEM", "KGC", "NEM", "RGLD"],
    "GOLD":  ["NEM", "AEM", "KGC", "WPM"],    # Barrick Gold

    # ── Materials — Chemicals ─────────────────────────────────────────────────
    "LIN":   ["APD", "ECL", "DOW", "DD"],
    "APD":   ["LIN", "ECL", "DOW", "DD"],
    "DOW":   ["LYB", "DD", "EMN", "HUN"],
    "LYB":   ["DOW", "DD", "EMN", "WLK"],
    "DD":    ["DOW", "LYB", "EMN", "AXTA"],
    "ECL":   ["LIN", "APD", "NDSN", "CMC"],
    "CF":    ["NTR", "MOS", "ICL", "OCI"],
    "NTR":   ["CF", "MOS", "BG", "ADM"],
    "MOS":   ["NTR", "CF", "ICL", "OCI"],

    # ── REITs — Data Centers ──────────────────────────────────────────────────
    "EQIX":  ["DLR", "AMT", "CCI", "CONE"],
    "DLR":   ["EQIX", "COR", "CONE", "QTS"],
    "AMT":   ["CCI", "EQIX", "SBAC", "UNIT"],
    "CCI":   ["AMT", "SBAC", "UNIT", "EQIX"],
    "SBAC":  ["AMT", "CCI", "UNIT", "EQIX"],

    # ── REITs — Industrial / Logistics ───────────────────────────────────────
    "PLD":   ["EGP", "FR", "REXR", "DRE"],
    "REXR":  ["PLD", "EGP", "FR", "LXP"],
    "EGP":   ["PLD", "REXR", "FR", "LXP"],

    # ── REITs — Retail ────────────────────────────────────────────────────────
    "SPG":   ["MAC", "SRG", "O", "NNN"],
    "O":     ["SPG", "WPC", "NNN", "STOR"],
    "NNN":   ["O", "WPC", "STOR", "ADC"],
    "WPC":   ["O", "NNN", "STOR", "BNL"],

    # ── REITs — Residential ───────────────────────────────────────────────────
    "AVB":   ["EQR", "MAA", "CPT", "UDR"],
    "EQR":   ["AVB", "MAA", "CPT", "UDR"],
    "MAA":   ["AVB", "EQR", "CPT", "UDR"],
    "CPT":   ["AVB", "EQR", "MAA", "UDR"],

    # ── REITs — Self-Storage ──────────────────────────────────────────────────
    "PSA":   ["EXR", "CUBE", "LSI", "NSA"],
    "EXR":   ["PSA", "CUBE", "LSI", "NSA"],
    "CUBE":  ["PSA", "EXR", "NSA", "LSI"],

    # ── Utilities ─────────────────────────────────────────────────────────────
    "DUK":   ["SO", "AEP", "EXC", "NEE"],
    "SO":    ["DUK", "AEP", "D", "NEE"],
    "AEP":   ["DUK", "SO", "EXC", "XEL"],
    "EXC":   ["AEP", "DUK", "SO", "PEG"],
    "D":     ["SO", "DUK", "AEP", "SRE"],
    "XEL":   ["AEP", "DUK", "EVRG", "OGE"],
    "SRE":   ["D", "PCG", "EIX", "AEP"],
    "PCG":   ["EIX", "SRE", "D", "PG_E"],

    # ── Chinese Tech ─────────────────────────────────────────────────────────
    "BIDU":  ["BABA", "TCEHY", "JD", "PDD"],
    "TCEHY": ["BABA", "BIDU", "NTES", "JD"],
    "NTES":  ["TCEHY", "BIDU", "EA", "TTWO"],   # NetEase
    "BEKE":  ["Z", "RDFN", "BABA", "JD"],

    # ── Indian IT / BPO ───────────────────────────────────────────────────────
    "INFY":  ["WIT", "CTSH", "IBM", "ACN"],
    "WIT":   ["INFY", "CTSH", "IBM", "ACN"],
    "CTSH":  ["INFY", "WIT", "ACN", "IBM"],
    "ACN":   ["IBM", "CTSH", "INFY", "WIT"],
    "IBM":   ["ACN", "HPE", "MSFT", "ORCL"],

    # ── Video Games ───────────────────────────────────────────────────────────
    "ATVI":  ["EA", "TTWO", "NTDOY", "UBSFY"],   # Now MSFT
    "EA":    ["TTWO", "ATVI", "NTDOY", "RBLX"],
    "TTWO":  ["EA", "ATVI", "NTDOY", "U"],

    # ── Real Estate Tech ──────────────────────────────────────────────────────
    "Z":     ["RDFN", "OPEN", "CSGP", "EXPI"],
    "RDFN":  ["Z", "OPEN", "EXPI", "CSGP"],
    "CSGP":  ["Z", "RDFN", "OPEN", "RMX"],

    # ── Space / Emerging ─────────────────────────────────────────────────────
    "RKLB":  ["ASTS", "BA", "NOC", "LMT"],
    "ASTS":  ["RKLB", "T", "VZ", "TMUS"],

    # ── South American / LatAm ────────────────────────────────────────────────
    "NU":    ["SQ", "PYPL", "MELI", "ITUB"],
    "ITUB":  ["BBD", "SAN", "BNP", "C"],        # Itaú Unibanco
    "BBD":   ["ITUB", "SAN", "BNP", "C"],       # Banco Bradesco

    # ── South Korea / Japan ADRs ──────────────────────────────────────────────
    "SSNLF": ["TSM", "INTC", "ASML", "AMAT"],   # Samsung (OTC)
    "KYOCF": ["SSNLF", "SONY", "TM", "HMC"],
    "SONY":  ["NTDOY", "EA", "TTWO", "DIS"],

    # ── Agriculture / Fertilizers ─────────────────────────────────────────────
    "AGCO":  ["DE", "CNH", "PCAR", "CAT"],

    # ══════════════════════════════════════════════════════════════════════════
    # EUROPEAN STOCKS
    # Tickers: NYSE/NASDAQ direct listings, ADRs, or local exchange suffixes.
    # OTC pink sheets (SIEGY, BAYRY, etc.) require yfinance ≥ 0.2.
    # ══════════════════════════════════════════════════════════════════════════

    # ── UK — Banks ────────────────────────────────────────────────────────────
    "LLOY":  ["NWG", "HSBC", "BARC", "SAN"],      # Lloyds Banking Group (NYSE ADR)
    "NWG":   ["LLOY", "HSBC", "BARC", "DB"],       # NatWest Group (NYSE)
    "BARC":  ["LLOY", "NWG", "HSBC", "SAN"],       # Barclays (NYSE ADR)

    # ── UK — Energy ───────────────────────────────────────────────────────────
    # BP and SHEL already covered above

    # ── UK — Consumer / FMCG ─────────────────────────────────────────────────
    "DEO":   ["BUD", "STZ", "BF-B", "TAP"],        # Diageo (NYSE) — spirits
    "ULVR":  ["PG", "CL", "KMB", "NSRGY"],         # Unilever (.L) — also UL on NYSE
    "RKT":   ["PG", "CL", "UL", "CHD"],            # Reckitt Benckiser (OTC RBGLY)

    # ── UK — Healthcare / Life Sciences ──────────────────────────────────────
    # AZN and GSK already covered above
    "HLMA":  ["MDT", "TMO", "DHR", "A"],            # Halma (OTC HLMAF) — safety/sensing

    # ── UK — Industrials ─────────────────────────────────────────────────────
    "RYCEY": ["GE", "RTX", "HON", "TDG"],           # Rolls-Royce (OTC) — aero engines
    "BAESX": ["LMT", "RTX", "NOC", "LHX"],          # BAE Systems (OTC) — UK defense
    "EXPGY": ["RELX", "MSCI", "SPGI", "TRI"],       # Experian (OTC) — credit data

    # ── UK — Mining ───────────────────────────────────────────────────────────
    "GLNCY": ["FCX", "RIO", "BHP", "VALE"],         # Glencore (OTC) — diversified mining
    "AAUKF": ["NEM", "GOLD", "AEM", "KGC"],         # Anglo American (OTC)

    # ── UK — Telecom / Media ──────────────────────────────────────────────────
    "VOD":   ["T", "VZ", "TMUS", "ORAN"],           # Vodafone (NASDAQ)
    "RELX":  ["TRI", "SPGI", "MSCI", "EXPGY"],      # RELX Group (NYSE) — analytics

    # ── UK — Insurance ───────────────────────────────────────────────────────
    "AVAL":  ["PRU", "MET", "MFC", "SLF"],          # Aviva (OTC AVVIY) — UK insurer
    "LGEN":  ["MET", "PRU", "MFC", "SLF"],          # Legal & General (OTC LGGNY)
    "PUKKY": ["PRU", "MET", "MFC", "AVAL"],         # Prudential plc UK (OTC)

    # ── Germany — Technology / Industrials ────────────────────────────────────
    "SIEGY": ["HON", "ABB", "EMR", "ROK"],           # Siemens AG (OTC) — industrial tech
    "SIEVERT":["HON", "SIEGY", "ABB", "EMR"],       # (placeholder — use SIEGY)
    "DSDVF": ["ORCL", "CRM", "SIEGY", "SAP"],       # Dassault Systèmes (OTC)
    "DHLGY": ["UPS", "FDX", "XPO", "TFII"],         # DHL/Deutsche Post (OTC)

    # ── Germany — Autos ──────────────────────────────────────────────────────
    "BMWYY": ["TM", "MBGYY", "VWAGY", "STLA"],      # BMW (OTC)
    "MBGYY": ["BMW", "VWAGY", "TM", "STLA"],        # Mercedes-Benz (OTC)
    "VWAGY": ["TM", "MBGYY", "BMWYY", "STLA"],      # Volkswagen (OTC)

    # ── Germany — Chemicals / Materials ──────────────────────────────────────
    "BASFY": ["LIN", "DOW", "LYB", "DD"],            # BASF (OTC) — chemicals
    "BAYRY": ["JNJ", "MRK", "ABBV", "NVO"],          # Bayer AG (OTC) — pharma + agchem
    "CRHKY": ["VMC", "MLM", "EXP", "SUM"],           # Covestro (OTC) — specialty chemicals

    # ── Germany — Insurance ───────────────────────────────────────────────────
    "AZSEY": ["MET", "PRU", "MKL", "CB"],            # Allianz SE (OTC)
    "MURGY": ["AZSEY", "ZURVY", "BRK-B", "MKL"],    # Munich Re (OTC)

    # ── France — Energy ───────────────────────────────────────────────────────
    # TTE already covered

    # ── France — Aerospace / Defense ─────────────────────────────────────────
    "EADSY": ["BA", "LMT", "RTX", "SAFRY"],         # Airbus (OTC)
    "SAFRY": ["RTX", "EADSY", "TDG", "HEI"],        # Safran (OTC) — aircraft engines

    # ── France — Luxury / Consumer ────────────────────────────────────────────
    # LVMUY and PPRUY already covered
    "LRLCY": ["EL", "COTY", "UL", "PG"],            # L'Oréal (OTC)
    "CFRUY": ["LVMUY", "PPRUY", "RL", "TPR"],       # Richemont (OTC) — Cartier, IWC

    # ── France — Industrials / Tech ───────────────────────────────────────────
    "CGEMY": ["LIN", "APD", "ECL", "SHW"],           # Air Liquide (OTC CGEMY/AIQUY)
    "SCPAF": ["SIEGY", "HON", "EATON", "ETN"],      # Schneider Electric (OTC)
    "CAPMF": ["ACN", "IBM", "CTSH", "INFY"],        # Capgemini (OTC)

    # ── France — Banks ────────────────────────────────────────────────────────
    "BNPQY": ["HSBC", "DB", "UBS", "ING"],          # BNP Paribas (OTC)
    "CRARY": ["BNPQY", "HSBC", "SAN", "BBVA"],      # Crédit Agricole (OTC)
    "SCGLY": ["BNPQY", "CRARY", "DB", "ING"],       # Société Générale (OTC)

    # ── Switzerland ───────────────────────────────────────────────────────────
    "NVS":   ["NVO", "PFE", "AZN", "RHHBY"],        # Novartis (NYSE)
    "ZURVY": ["AZSEY", "MURGY", "CB", "MKL"],        # Zurich Insurance (OTC)
    "SSSNY": ["BRK-B", "AZSEY", "ZURVY", "PRU"],    # Swiss Re (OTC)
    "ABBNY": ["HON", "SIEGY", "EMR", "ROK"],         # ABB Ltd (OTC)

    # ── Netherlands ───────────────────────────────────────────────────────────
    # ASML, ING already covered
    "PHG":   ["ABT", "MDT", "SYK", "BSX"],          # Philips (NYSE)
    "ADRNY": ["WMT", "KR", "COST", "LNKIY"],        # Ahold Delhaize (OTC) — food retail
    "HEIA":  ["BUD", "DEO", "STZ", "TAP"],          # Heineken (OTC HEINY)
    "HEINY": ["BUD", "DEO", "STZ", "TAP"],          # Heineken (OTC)

    # ── Spain ─────────────────────────────────────────────────────────────────
    "TEF":   ["VZ", "T", "VOD", "ORAN"],            # Telefónica (NYSE)
    "IBDRY": ["NEE", "DUK", "EMA", "FTS"],          # Iberdrola (OTC) — renewable utility
    "IDEXY": ["LVMUY", "TPR", "RL", "PPRUY"],       # Inditex/Zara (OTC)
    "REPYY": ["XOM", "CVX", "TTE", "EQNR"],         # Repsol (OTC)

    # ── Italy ─────────────────────────────────────────────────────────────────
    "E":     ["TTE", "XOM", "CVX", "EQNR"],         # Eni SpA (NYSE)
    "ENLAY": ["NEE", "IBDRY", "ENEL_IT", "DUK"],   # Enel (OTC) — utility
    "RACE":  ["LVMUY", "PPRUY", "CFRUY", "TM"],    # Ferrari N.V. (NYSE)
    "ISNPY": ["HSBC", "DB", "BNP", "SAN"],          # Intesa Sanpaolo (OTC)
    "UNCRY": ["DB", "HSBC", "BNP", "SAN"],          # UniCredit (OTC)
    "LSXMA": ["LMT", "RTX", "EADSY", "HEI"],       # Leonardo (OTC FINMY) — defense

    # ── Nordic ────────────────────────────────────────────────────────────────
    "EQNR":  ["BP", "XOM", "CVX", "TTE"],           # Equinor (NYSE) — Norwegian oil
    "ERIC":  ["NOK", "QCOM", "CSCO", "JNPR"],       # Ericsson (NASDAQ) — telecom equip.
    "NOK":   ["ERIC", "QCOM", "CSCO", "AVGO"],      # Nokia (NYSE) — telecom / network
    "VOLVY": ["TM", "HMC", "STLA", "DE"],           # Volvo (OTC) — trucks / commercial
    "ATCOY": ["HON", "SIEGY", "FLIR", "AMETEK"],    # Atlas Copco (OTC)
    "NTOIY": ["FSLR", "ENPH", "NEE", "RUN"],        # Neste (OTC) — SAF / renewable fuels
    "DOGEF": ["NEE", "ENPH", "FSLR", "IBDRY"],      # Ørsted (OTC) — offshore wind
    "AMKBY": ["DHLGY", "MSC.CO", "ZIM", "DAL"],     # A.P. Møller-Mærsk (OTC) — shipping
    "DSDVY": ["UPS", "FDX", "DHLGY", "XPO"],        # DSV (OTC) — freight forwarding
    "MHGVY": ["TSN", "JBSAY", "NOMD", "NVO"],       # Mowi (OTC) — salmon aquaculture
    "ORSTED":["NEE", "DOGEF", "NTOIY", "ENPH"],     # Ørsted duplicate (use DOGEF)
    "CARLB": ["BUD", "HEINY", "DEO", "STZ"],        # Carlsberg (OTC CABGY)
    "CABGY": ["BUD", "HEINY", "DEO", "STZ"],        # Carlsberg ADR
    "COLOB": ["MDT", "ABT", "BSX", "SYK"],          # Coloplast (OTC CLPBY) — medical
    "NOVO-B.CO": ["LLY", "AZN", "PFE", "ABBV"],    # Novo Nordisk Copenhagen listing

    # ── Belgium ───────────────────────────────────────────────────────────────
    "BUD":   ["DEO", "HEINY", "STZ", "TAP"],        # Anheuser-Busch InBev (NYSE)
    "STZ":   ["BUD", "DEO", "HEINY", "SAM"],        # Constellation Brands (NYSE)
    "TAP":   ["BUD", "DEO", "STZ", "HEINY"],        # Molson Coors (NYSE)

    # ── Ireland ───────────────────────────────────────────────────────────────
    "CRH":   ["VMC", "MLM", "EXP", "SUM"],          # CRH plc (NYSE) — building materials
    "VMC":   ["MLM", "CRH", "EXP", "SUM"],          # Vulcan Materials (NYSE)
    "MLM":   ["VMC", "CRH", "EXP", "SUM"],          # Martin Marietta (NYSE)
    "MEDP":  ["TMO", "DHR", "A", "ICLR"],           # Medpace Holdings
    "ICLR":  ["MEDP", "CRL", "IQV", "PRA"],         # ICON plc (NASDAQ) — CRO Ireland
    "IQV":   ["CRL", "ICLR", "MEDP", "PRA"],        # IQVIA (NYSE) — CRO

    # ── Netherlands / Switzerland — Beverages ────────────────────────────────
    "NSRGY": ["PEP", "KO", "MDLZ", "UL"],           # Nestlé (OTC) — food/beverage

    # ── Europe — Telecom (additional) ────────────────────────────────────────
    "ORAN":  ["T", "VZ", "VOD", "TEF"],             # Orange SA (NYSE) — France Telecom
    "TLSN":  ["VOD", "T", "ORAN", "TEF"],           # Tele2 (OTC TLTZY) — Sweden
    "DTEGY": ["T", "VOD", "ORAN", "TEF"],           # Deutsche Telekom (OTC) (dup OK)

    # ══════════════════════════════════════════════════════════════════════════
    # CANADIAN STOCKS
    # Many trade on NYSE/NASDAQ (use without .TO).
    # TSX-only stocks use .TO suffix (supported by yfinance).
    # ══════════════════════════════════════════════════════════════════════════

    # ── Canadian Energy — Integrated / Sands ─────────────────────────────────
    "CNQ":   ["SU", "CVE", "ENB", "COP"],           # Canadian Natural Resources (NYSE)
    "SU":    ["CVE", "CNQ", "XOM", "CVX"],          # Suncor Energy (NYSE)
    "CVE":   ["SU", "CNQ", "MPC", "PSX"],           # Cenovus Energy (NYSE)
    "IMO":   ["SU", "CNQ", "CVE", "XOM"],           # Imperial Oil (NYSE MKT: IMO)
    "MEG.TO":["SU", "CVE", "CNQ", "PEY.TO"],        # MEG Energy (TSX)
    "BTE":   ["SU", "CVE", "DVN", "OXY"],           # Baytex Energy (NYSE)

    # ── Canadian Energy — Midstream / Pipelines ───────────────────────────────
    # ENB (Enbridge) and TRP (TC Energy) already covered
    "PBA":   ["ENB", "TRP", "KMI", "WMB"],          # Pembina Pipeline (NYSE as PBA)
    "KEY.TO":["ENB", "TRP", "PBA", "ALA.TO"],       # Keyera Corp (TSX)
    "ALA.TO":["ENB", "TRP", "PBA", "KEY.TO"],       # AltaGas (TSX)
    "GEI.TO":["ENB", "TRP", "PBA", "KEY.TO"],       # Gibson Energy (TSX)

    # ── Canadian Energy — Services ────────────────────────────────────────────
    "STEP.TO":["SLB", "HAL", "PTEN", "BKR"],        # Step Energy Services (TSX)
    "CFW.TO": ["SLB", "HAL", "STEP.TO", "BKR"],     # Calfrac Well Services (TSX)

    # ── Canadian Uranium ──────────────────────────────────────────────────────
    "CCJ":   ["NXE", "UUUU", "DNN", "PALAF"],       # Cameco Corp (NYSE) — uranium giant
    "NXE":   ["CCJ", "DNN", "UUUU", "PALAF"],       # NexGen Energy (NYSE)
    "DNN":   ["CCJ", "NXE", "UUUU", "EU"],          # Denison Mines (NYSE MKT)
    "UUUU":  ["CCJ", "NXE", "DNN", "PALAF"],        # Energy Fuels (NYSE MKT)

    # ── Canadian Mining — Gold ────────────────────────────────────────────────
    # AEM, KGC, WPM, GOLD (Barrick) already covered
    "OR.TO": ["WPM", "AEM", "NEM", "RGLD"],         # Osisko Gold Royalties (TSX)
    "EDV.TO":["AEM", "KGC", "AGI.TO", "BTG"],       # Endeavour Mining (TSX)
    "AGI.TO":["AEM", "NEM", "KGC", "WPM"],          # Alamos Gold (TSX)
    "BTG":   ["KGC", "AEM", "AGI.TO", "NEM"],       # B2Gold Corp (NYSE MKT)
    "SSL.TO":["WPM", "RGLD", "OR.TO", "AEM"],       # Sandstorm Gold Royalties (TSX)

    # ── Canadian Mining — Copper / Diversified ────────────────────────────────
    "TECK":  ["FCX", "BHP", "VALE", "RIO"],         # Teck Resources (NYSE)
    "FM.TO": ["FCX", "TECK", "LUN.TO", "ERO"],      # First Quantum Minerals (TSX)
    "LUN.TO":["FCX", "TECK", "FM.TO", "SCCO"],      # Lundin Mining (TSX)
    "ERO":   ["FCX", "SCCO", "LUN.TO", "FM.TO"],    # Ero Copper (NYSE)

    # ── Canadian Mining — Silver / Precious ───────────────────────────────────
    "PAAS":  ["WPM", "AEM", "SILV", "EXK"],         # Pan American Silver (NASDAQ)
    "MAG":   ["PAAS", "WPM", "HL", "EXK"],          # MAG Silver (NYSE MKT)
    "HL":    ["PAAS", "MAG", "CDE", "EXK"],          # Hecla Mining (NYSE)

    # ── Canadian Telecom ──────────────────────────────────────────────────────
    "BCE":   ["RCI", "TU", "T", "VZ"],              # BCE Inc. (NYSE)
    "RCI":   ["BCE", "TU", "CMCSA", "CHTR"],        # Rogers Communications (NYSE)
    "TU":    ["BCE", "RCI", "T", "VZ"],             # Telus Corporation (NYSE)
    "QBR-B.TO":["BCE", "RCI", "TU", "CMCSA"],       # Québecor (TSX)
    "MBT.TO":["BCE", "TU", "RCI", "T"],             # Manitoba Telecom / part of BCE

    # ── Canadian Banks (additional detail) ───────────────────────────────────
    # RY, TD, BNS, BMO, CM, NA already covered
    "EQB":   ["RY", "TD", "BNS", "CWB.TO"],         # EQB Inc. (TSX, formerly Equitable Bank)
    "CWB.TO":["EQB", "NA", "CM", "TD"],             # Canadian Western Bank (TSX)
    "LB.TO": ["CM", "NA", "EQB", "CWB.TO"],         # Laurentian Bank (TSX)

    # ── Canadian Insurance / Wealth ───────────────────────────────────────────
    # MFC (Manulife), SLF (Sun Life) already covered
    "GWO":   ["MFC", "SLF", "PRU", "MET"],          # Great-West Lifeco (OTC)
    "POW.TO":["MFC", "SLF", "GWO", "IGM.TO"],       # Power Corporation (TSX)
    "IGM.TO":["BLK", "AMG", "BEN", "POW.TO"],       # IGM Financial (TSX) — asset mgmt
    "IFC":   ["PGR", "ALL", "TRV", "CB"],           # Intact Financial (NYSE)
    "X.TO":  ["NDAQ", "ICE", "CBOE", "SPGI"],       # TMX Group (TSX) — exchange operator
    "CIX.TO":["BLK", "AMG", "BEN", "IGM.TO"],       # CI Financial (TSX)

    # ── Canadian Consumer / Retail ────────────────────────────────────────────
    "ATD.TO":["MUSA", "CASY", "WERN", "DG"],        # Alimentation Couche-Tard (TSX) — Circle K
    "DOL.TO":["DG", "DLTR", "FIVE", "BURL"],        # Dollarama (TSX) — value retail
    "L.TO":  ["WMT", "KR", "MRU.TO", "EMP-A.TO"],  # Loblaw Companies (TSX)
    "MRU.TO":["L.TO", "EMP-A.TO", "KR", "WMT"],    # Metro Inc. (TSX)
    "EMP-A.TO":["L.TO", "MRU.TO", "WMT", "KR"],    # Empire Company / Sobeys (TSX)
    "WN.TO": ["L.TO", "MRU.TO", "PG", "COST"],      # George Weston (TSX)
    "MG.TO": ["TM", "GM", "GNTX", "LEA"],           # Magna International (NYSE: MGA)
    "MGA":   ["GM", "TM", "GNTX", "LEA"],           # Magna International (NYSE)

    # ── Canadian Tech ─────────────────────────────────────────────────────────
    "CSU.TO":["ORCL", "MSFT", "ADSK", "TYL"],       # Constellation Software (TSX)
    "OTEX":  ["IBM", "ORCL", "CSU.TO", "MSFT"],     # OpenText (NASDAQ)
    "GIB":   ["ACN", "CTSH", "INFY", "IBM"],        # CGI Group (NYSE)
    "LSPD":  ["SHOP", "SQ", "TOST", "RSKD"],        # Lightspeed Commerce (NYSE)
    "NVEI":  ["GPN", "FIS", "FISV", "ADYEN.AS"],    # Nuvei (NASDAQ) — payments
    "TIXT":  ["CTSH", "GIB", "INFY", "WIT"],        # TELUS International (NYSE)
    "DND.TO":["ORCL", "CSU.TO", "MSFT", "OTEX"],    # Dye & Durham (TSX)
    "BBTV.TO":["GOOGL", "META", "NFLX", "DIS"],     # BBTV Holdings (TSX) — media tech

    # ── Canadian Industrials / Infrastructure ─────────────────────────────────
    "CAE":   ["LMT", "BA", "TDG", "RTX"],           # CAE Inc. (NYSE) — simulation/training
    "WCN":   ["WM", "RSG", "GFL", "CWST"],          # Waste Connections (NYSE)
    "GFL":   ["WM", "RSG", "WCN", "CWST"],          # GFL Environmental (NYSE)
    "TFI":   ["UPS", "FDX", "ODFL", "XPO"],        # TFI International (NYSE as TFII)
    "TFII":  ["UPS", "FDX", "ODFL", "XPO"],        # TFI International (NYSE — alt ticker)
    "TRI":   ["SPGI", "RELX", "MSCI", "EXPGY"],    # Thomson Reuters (NYSE)
    "ACQ.TO":["GFL", "WCN", "CWST", "RCM"],        # AutoCanada (TSX)
    "NFI.TO":["DE", "PCAR", "STLA", "GM"],          # NFI Group / New Flyer (TSX) — buses
    "STN":   ["AECOM", "WSP.TO", "STAM", "KBR"],   # Stantec (NYSE)
    "WSP.TO":["STN", "AECOM", "KBR", "WFRD"],      # WSP Global (TSX)
    "SNC.TO":["STN", "WSP.TO", "AECOM", "KBR"],    # SNC-Lavalin / AtkinsRéalis (TSX)
    "BYD.TO":["WCN", "GFL", "RSG", "WM"],           # BOYD Group Services (TSX) — auto repair

    # ── Canadian Real Estate ──────────────────────────────────────────────────
    "REI-UN.TO":["SPG", "O", "CHP-UN.TO", "SRU-UN.TO"],   # RioCan REIT (TSX)
    "CHP-UN.TO":["REI-UN.TO", "SPG", "SRU-UN.TO", "O"],   # Choice Properties REIT (TSX)
    "HR-UN.TO": ["EQR", "AVB", "REI-UN.TO", "IIP-UN.TO"], # H&R REIT (TSX)
    "IIP-UN.TO":["AVB", "EQR", "CPT", "MAA"],             # InterRent REIT (TSX) — apartments
    "AP-UN.TO": ["EQIX", "DLR", "PLD", "EGP"],            # Allied Properties REIT (TSX)
    "FCR-UN.TO":["SPG", "O", "REI-UN.TO", "NNN"],         # First Capital REIT (TSX)
    "SRU-UN.TO":["SPG", "REI-UN.TO", "CHP-UN.TO", "O"],   # SmartCentres REIT (TSX)
    "DIR-UN.TO":["PLD", "EGP", "REXR", "AP-UN.TO"],       # Dream Industrial REIT (TSX)
    "GRT-UN.TO":["PLD", "DIR-UN.TO", "EGP", "REXR"],      # Granite REIT (TSX)
    "BPY.TO":   ["BAM", "BN", "SPG", "PLD"],              # Brookfield Property (TSX)
    "BIP":      ["AMT", "CCI", "WMB", "KMI"],            # Brookfield Infrastructure (NYSE)
    "BEP":      ["NEE", "ENPH", "FSLR", "DOGEF"],         # Brookfield Renewable (NYSE)
    "BIPC":     ["BEP", "NEE", "FSLR", "ENPH"],           # Brookfield Renewable Corp (NYSE)

    # ── Canadian Utilities ────────────────────────────────────────────────────
    "FTS":   ["EMA", "NEE", "DUK", "AEP"],          # Fortis Inc. (NYSE)
    "EMA":   ["FTS", "NEE", "DUK", "SO"],           # Emera Inc. (NYSE)
    "H.TO":  ["FTS", "EMA", "DUK", "AEP"],          # Hydro One (TSX)
    "TA.TO": ["NEE", "ENPH", "FTS", "EMA"],         # TransAlta (TSX)
    "AQN":   ["FTS", "EMA", "NEE", "ENPH"],         # Algonquin Power & Utilities (NYSE)
    "CWEN":  ["NEE", "ENPH", "FSLR", "AQN"],        # Clearway Energy (NYSE)
    "NPI.TO":["NEE", "ENPH", "FSLR", "AQN"],        # Northland Power (TSX) — offshore wind
    "RNW.TO":["NEE", "ENPH", "NPI.TO", "AQN"],      # TransAlta Renewables (TSX)

    # ── Canadian Healthcare ───────────────────────────────────────────────────
    "WELL.TO":["TDOC", "AMWL", "DOCS", "HIMS"],     # WELL Health Technologies (TSX)
    "PHO.TO": ["UNH", "CVS", "CNC", "MOH"],         # Pharmacielo (TSX)
    "GUD.TO": ["ABT", "MDT", "SYK", "ISRG"],        # Knight Therapeutics (TSX)

    # ── Canadian Agriculture / Fertilizers ───────────────────────────────────
    # NTR (Nutrien) already covered above

    # ── Canadian Cannabis ─────────────────────────────────────────────────────
    "CGC":   ["TLRY", "ACB", "CRON", "SNDL"],       # Canopy Growth (NASDAQ)
    "TLRY":  ["CGC", "ACB", "CRON", "SNDL"],        # Tilray Brands (NASDAQ)
    "ACB":   ["CGC", "TLRY", "CRON", "SNDL"],       # Aurora Cannabis (NASDAQ)
    "CRON":  ["CGC", "TLRY", "ACB", "SNDL"],        # Cronos Group (NASDAQ)

    # ── Canadian Materials / Other ────────────────────────────────────────────
    "IVN.TO":["FCX", "TECK", "FM.TO", "LUN.TO"],    # Ivanhoe Mines (TSX) — copper DRC
    "WFG":   ["LPX", "WY", "RYN", "PCH"],           # West Fraser Timber (NYSE)
    "CFP.TO":["WY", "RYN", "WFG", "LPX"],           # Canfor Corporation (TSX)
    "IFP.TO":["WFG", "WY", "LPX", "RYN"],           # Interfor Corporation (TSX)

}  # end KNOWN_PEERS  (571 unique tickers, 40+ sectors, US/EU/CA coverage)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Financial Analyzer Pro — Institutional Fundamental Analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument("ticker",
                        help="Yahoo Finance ticker symbol (e.g. AAPL, NVDA, JPM)")
    parser.add_argument("--peers", nargs="*", default=None,
                        help="Peer ticker symbols for competitive comparison "
                             "(e.g. --peers MSFT GOOGL META). Auto-selected if known.")
    parser.add_argument("--no-browser", action="store_true",
                        help="Don't open the report in the browser after generation")

    args = parser.parse_args()
    ticker = args.ticker.strip().upper()

    _header()

    # ── Phase 1: Fetch main data ──────────────────────────────────────────────
    _section("PHASE 1 — FETCHING FINANCIAL DATA")
    print(f"  Ticker : {ticker}")

    fd = FinancialData(ticker)
    data = fd.fetch_all()

    info = data["info"]
    name = info.get("longName") or info.get("shortName") or ticker
    sector   = info.get("sector", "Unknown")
    industry = info.get("industry", "Unknown")
    mkt_cap  = info.get("marketCap")

    _progress(f"Company : {name}")
    _progress(f"Sector  : {sector} — {industry}")
    if mkt_cap:
        _progress(f"Mkt Cap : ${mkt_cap/1e9:.2f}B")

    has_income  = data["income"] is not None and not data["income"].empty
    has_balance = data["balance"] is not None and not data["balance"].empty
    has_cashflow= data["cashflow"] is not None and not data["cashflow"].empty

    if not has_income:
        _warn("Income statement not available — this may be an ETF or index")
    if not has_balance:
        _warn("Balance sheet not available")
    if not has_cashflow:
        _warn("Cash flow statement not available")

    # ── Phase 2: Compute metrics ──────────────────────────────────────────────
    _section("PHASE 2 — COMPUTING FINANCIAL METRICS")

    m = compute_all_metrics(data)

    growth = m["growth"]
    if growth.get("rev_cagr_3y") is not None:
        icon = "▲" if growth["rev_cagr_3y"] > 0.05 else "▼"
        _progress(f"Revenue CAGR 3Y : {icon} {growth['rev_cagr_3y']:+.1%}")

    margins = m["margins"]
    nm = margins["net_margin"][0]
    if nm is not None:
        _progress(f"Net Margin (TTM) : {nm:.1%}")

    _progress(f"Piotroski F-Score : {m['piotroski']['score']}/9 "
              f"({m['piotroski']['label']})")
    _progress(f"Altman Z-Score    : {m['altman'].get('z_score','N/A')} "
              f"({m['altman'].get('zone','—')})")
    _progress(f"FCF Quality       : {m['fcf']['fcf_quality_label']}")

    n_flags = len(m["red_flags"])
    high_flags = sum(1 for f in m["red_flags"] if f["level"] == "high")
    if n_flags:
        _progress(f"Red Flags         : {n_flags} detected ({high_flags} high severity)")
    else:
        _progress("Red Flags         : None detected")

    # ── Phase 3: Sector context ───────────────────────────────────────────────
    _section("PHASE 3 — LOADING SECTOR CONTEXT")

    ctx = get_sector_context(sector, industry)
    _progress(f"Sector mapped : {sector} / {industry}")
    _progress(f"Valuation benchmark : P/E {ctx['valuation_range'].get('pe','—')}")

    # ── Phase 4: Fetch peer data ──────────────────────────────────────────────
    _section("PHASE 4 — PEER COMPARISON")

    if args.peers is not None:
        peer_tickers = [p.strip().upper() for p in args.peers]
    else:
        peer_tickers = KNOWN_PEERS.get(ticker, [])

    # Always include the main ticker first
    all_tickers = [ticker] + [p for p in peer_tickers if p != ticker]
    peers_data = []

    for pt in all_tickers:
        try:
            pfd = FinancialData(pt)
            km  = pfd.fetch_key_metrics()
            peers_data.append(km)
            _progress(f"  {pt:<8} {km.get('name',''):<30} "
                      f"Mkt Cap: {(km.get('market_cap') or 0)/1e9:.1f}B")
        except Exception as e:
            _warn(f"  {pt}: Could not fetch ({e})")

    # ── Phase 5: Fetch SPY for price comparison ───────────────────────────────
    _section("PHASE 5 — BENCHMARK DATA")
    try:
        spy = yf.Ticker("SPY")
        spy_prices = spy.history(period="5y")
        _progress("SPY 5Y price history loaded")
    except Exception:
        spy_prices = None
        _warn("Could not fetch SPY data — price chart will be omitted")

    # ── Phase 6: Generate report ──────────────────────────────────────────────
    _section("PHASE 6 — GENERATING REPORT")

    script_dir  = os.path.dirname(os.path.abspath(__file__))
    timestamp   = int(time.time())
    report_name = os.path.join(script_dir, f"Report_{ticker}_{timestamp}.html")

    generate_report(
        data       = data,
        m          = m,
        ctx        = ctx,
        peers      = peers_data,
        spy_prices = spy_prices,
        output_path= report_name,
    )

    if os.path.exists(report_name):
        size_kb = os.path.getsize(report_name) / 1024
        _progress(f"Report : {report_name}")
        _progress(f"Size   : {size_kb:.0f} KB")

        if not args.no_browser:
            try:
                os.startfile(report_name)
                _progress("Opened in browser")
            except Exception:
                pass
    else:
        print("  ✗ Report generation failed")

    # ── Summary ───────────────────────────────────────────────────────────────
    print("\n" + "═" * 65)
    print(f"  ANALYSIS COMPLETE — {name} ({ticker})")
    print(f"  Sector: {sector} | Score: Piotroski {m['piotroski']['score']}/9 "
          f"| Z: {m['altman'].get('z_score','N/A')}")
    print("═" * 65 + "\n")


if __name__ == "__main__":
    main()
