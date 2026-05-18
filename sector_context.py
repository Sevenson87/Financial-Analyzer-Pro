"""
sector_context.py — Sector Knowledge Base
==========================================
Structured sector intelligence: competitive dynamics, macro drivers,
regulatory environment, and valuation benchmarks.
Mapped by GICS sector / yfinance 'sector' field.
"""

SECTOR_DATA: dict[str, dict] = {

    "Technology": {
        "description": (
            "The technology sector encompasses companies that design and sell hardware, "
            "software, semiconductors, cloud infrastructure, and IT services. It is the "
            "largest sector by market cap in US indices and a key driver of productivity "
            "growth across all industries."
        ),
        "drivers": [
            "Generative AI adoption driving unprecedented compute demand (hyperscaler capex up ~30% YoY).",
            "Cloud migration still in mid-innings — enterprise software spend shifting from on-premise to SaaS.",
            "Digital transformation in healthcare, finance, and manufacturing creating durable software demand.",
            "Semiconductor content increase in automobiles, IoT devices, and industrial equipment.",
        ],
        "risks": [
            "Antitrust and regulatory scrutiny intensifying in the US (FTC), EU (DMA/DSA), and China.",
            "AI monetization gap: massive capex investment ahead of proven revenue models.",
            "Valuation multiples compressed by rising real yields (long-duration cash flow sensitivity).",
            "Geopolitical risk: US-China semiconductor export controls disrupting supply chains.",
        ],
        "competitive_dynamics": (
            "Technology markets tend toward winner-take-most dynamics due to network effects and "
            "switching costs. Hyperscalers (AWS, Azure, Google Cloud) dominate infrastructure while "
            "competing aggressively on price. SaaS markets are more fragmented but consolidating. "
            "AI is reshuffling competitive positions — incumbents with proprietary data have structural advantages."
        ),
        "economic_context": (
            "Tech is a long-duration sector: high sensitivity to interest rates as future cash flows "
            "are discounted more heavily when real yields rise. The sector benefits disproportionately "
            "from labor productivity gains and is relatively immune to commodity price shocks."
        ),
        "political_regulatory": (
            "The EU's Digital Markets Act (DMA) targets Apple, Alphabet, Meta, and Amazon as 'gatekeepers'. "
            "US Section 232 chip export controls restrict advanced semiconductor sales to China. "
            "The CHIPS and Science Act ($52B) is reshoring US semiconductor manufacturing. "
            "AI regulation is accelerating globally — EU AI Act imposes risk-based compliance requirements."
        ),
        "valuation_range": {"pe": "25–45×", "ev_ebitda": "20–35×", "note": "Premium justified by high ROIC and secular growth"},
    },

    "Semiconductors": {
        "description": (
            "Semiconductor companies design and/or manufacture integrated circuits — the foundational "
            "hardware enabling all digital technology. The industry spans fabless designers (Nvidia, AMD), "
            "integrated device manufacturers (Intel), foundries (TSMC, Samsung), and equipment makers (ASML, AMAT)."
        ),
        "drivers": [
            "AI accelerator demand (GPUs, custom ASICs) driving a multi-year capex supercycle among hyperscalers.",
            "HBM (High Bandwidth Memory) and advanced packaging becoming critical bottlenecks and profit pools.",
            "Automotive semiconductor content rising with EV adoption and ADAS sophistication.",
            "Defense and aerospace driving demand for radiation-hardened, mission-critical chips.",
        ],
        "risks": [
            "Cyclicality: semiconductor inventory corrections (2022–2023 precedent) can cause revenue to drop 30–40%.",
            "US export controls on advanced chips (A100/H100 class) limiting China market (historically ~25% of revenue for some players).",
            "Foundry overcapacity risk if demand growth normalizes post-AI cycle.",
            "TSMC concentration risk: ~90% of leading-edge chips manufactured in Taiwan (geopolitical tail risk).",
        ],
        "competitive_dynamics": (
            "The industry is bifurcated: commoditized legacy nodes (fierce price competition) vs. cutting-edge "
            "nodes (TSMC near-monopoly at 3nm/2nm). Fabless design is winner-take-most in AI compute (Nvidia >80% GPU market). "
            "Equipment makers (ASML, AMAT, Lam) have structurally high switching costs and are often oligopolies."
        ),
        "economic_context": (
            "Semiconductors are highly cyclical, tracking global industrial production and consumer electronics demand. "
            "The AI capex boom is currently masking weakness in PC/smartphone/consumer segments. "
            "Capital intensity is extreme: leading-edge fabs cost $15–25B each, creating high barriers to entry."
        ),
        "political_regulatory": (
            "Geopolitics is now the dominant risk factor. US CHIPS Act subsidizes domestic production ($52B). "
            "Export controls under EAR/BIS prohibit selling advanced chips (EAR99+) to China without license. "
            "The Netherlands restricted ASML EUV exports to China. Taiwan Strait tensions create $500B+ supply chain risk. "
            "South Korea, Japan, and EU are each building national semiconductor strategies."
        ),
        "valuation_range": {"pe": "20–50×", "ev_ebitda": "15–30×", "note": "Wide range reflects cycle position; fabless premium over IDMs"},
    },

    "Healthcare": {
        "description": (
            "Healthcare encompasses pharmaceuticals, biotechnology, medical devices, managed care, "
            "and health services. It is a defensive sector with inelastic demand, driven by aging demographics "
            "and medical innovation, but subject to significant regulatory and pricing risk."
        ),
        "drivers": [
            "GLP-1 revolution (Ozempic/Wegovy) creating a new multi-hundred-billion-dollar therapeutic category.",
            "Aging demographics in developed markets driving structural volume growth in hospitals and device implants.",
            "AI-accelerated drug discovery shortening timelines and improving pipeline success rates.",
            "Emerging market healthcare infrastructure build-out creating durable demand for branded generics and diagnostics.",
        ],
        "risks": [
            "IRA (Inflation Reduction Act) Medicare drug price negotiation compressing pharma margins on high-revenue products.",
            "Patent cliffs: major blockbusters (Keytruda, Eliquis, Humira) losing exclusivity 2025–2030.",
            "FDA approval uncertainty and clinical trial failure risk (average Phase III success rate ~50%).",
            "Biosimilar competition eroding biologics margins faster than expected in key therapeutic areas.",
        ],
        "competitive_dynamics": (
            "Pharma/biotech is characterized by temporary monopolies (patent protection), high R&D spend, and "
            "winner-take-most dynamics in oncology and rare diseases. Managed care companies compete on network "
            "breadth and cost efficiency. Medical devices are oligopolistic in key categories (stents, orthopedics, robotics)."
        ),
        "economic_context": (
            "Healthcare is countercyclical — demand is largely non-discretionary. The sector's biggest macro risk "
            "is political rather than economic: drug pricing reform, Medicare/Medicaid reimbursement rates, "
            "and the uninsured rate all impact volumes and pricing power."
        ),
        "political_regulatory": (
            "The IRA allows Medicare to negotiate prices for select high-spend drugs (10 in 2026, scaling to 60+). "
            "Section 232 tariffs on medical supplies (PPE, APIs from China) inflate input costs. "
            "FDA is accelerating approvals via Breakthrough Therapy and RMAT designations. "
            "European price reference systems (HTA) continue to compress ex-US pharmaceutical pricing."
        ),
        "valuation_range": {"pe": "15–25×", "ev_ebitda": "12–20×", "note": "Biotech unprofitable; pharma valued on FCF/pipeline-adjusted earnings"},
    },

    "Financial Services": {
        "description": (
            "Financial services includes banks, insurance companies, asset managers, payment networks, "
            "and financial technology firms. The sector's profitability is highly sensitive to interest "
            "rates, credit quality, and the regulatory capital framework."
        ),
        "drivers": [
            "Elevated interest rates expanding net interest margins for deposit-taking institutions.",
            "Wealth management AUM growth driven by aging demographics and emerging market middle class expansion.",
            "Payment digitalization displacing cash globally — fintech and card networks capturing share.",
            "Private credit market expansion as banks retreat from leveraged lending under Basel III endgame rules.",
        ],
        "risks": [
            "Credit quality deterioration if unemployment rises — commercial real estate exposure is the near-term flashpoint.",
            "Basel III endgame capital requirements reducing ROE capacity by 150–200bps for large US banks.",
            "Fintech disruption compressing interchange fees (CFPB credit card fee cap proposals) and deposit margins.",
            "Geopolitical risk in emerging market credit books (China, Russia, commodity-dependent sovereigns).",
        ],
        "competitive_dynamics": (
            "Megabanks (JPM, BAC, WFC) have structural advantages via scale and diversification. "
            "Regional banks face deposit competition from money market funds and direct Treasury access. "
            "Payment networks (Visa, Mastercard) are near-impenetrable duopolies with high ROIC. "
            "Insurance is fragmented and commoditizing in personal lines (AI underwriting compressing margins)."
        ),
        "economic_context": (
            "Banks are leveraged to the yield curve: steep curves boost NIM, inverted curves compress it. "
            "Credit losses are lagging indicators — losses typically peak 12–18 months after unemployment peaks. "
            "The Federal Reserve's rate path is the single most important variable for bank earnings."
        ),
        "political_regulatory": (
            "Basel III endgame (US implementation) will require large banks to hold ~16% more capital. "
            "CFPB under current administration is pursuing aggressive consumer protection rules. "
            "Stress tests (DFAST) constrain buyback capacity for SIFI banks. "
            "European CRR3 and DORA (digital operational resilience) adding compliance costs."
        ),
        "valuation_range": {"pe": "10–15×", "ev_ebitda": "N/A (use P/B 1.0–2.0×)", "note": "P/TBV is the primary valuation metric; ROE vs cost of equity"},
    },

    "Energy": {
        "description": (
            "The energy sector covers oil & gas exploration, production, refining, and distribution, "
            "as well as oilfield services and pipeline MLPs. It is a highly cyclical, commodity-price-driven "
            "sector undergoing a structural transformation toward lower-carbon energy sources."
        ),
        "drivers": [
            "Emerging market energy demand (India, Southeast Asia, Africa) offsetting developed-market efficiency gains.",
            "OPEC+ discipline managing supply to support oil prices above $70/bbl.",
            "Natural gas demand for AI data center power generation and LNG export boom (Europe post-Russia).",
            "Integrated majors allocating capital to high-return Permian and deepwater projects with <$40/bbl breakevens.",
        ],
        "risks": [
            "Energy transition — EV adoption and energy efficiency reducing long-term oil demand growth.",
            "US shale supply discipline eroding if WTI prices rise above $85 (producer incentive to add rigs).",
            "Geopolitical risk: MENA instability, Russia-Ukraine conflict duration, Venezuela production uncertainty.",
            "Carbon pricing / stranded asset risk as climate regulations tighten globally post-COP.",
        ],
        "competitive_dynamics": (
            "Supermajors (Exxon, Chevron, Shell, BP, TotalEnergies) compete on cost curves and reserve replacement. "
            "Permian Basin has become the marginal global barrel setter. Oilfield services (SLB, HAL, BKR) "
            "are oligopolistic and benefit from technological complexity in deepwater and unconventional."
        ),
        "economic_context": (
            "Oil prices are the primary earnings driver — every $10/bbl WTI move typically changes large-cap "
            "E&P EPS by 15–25%. The sector is inversely correlated with Technology. "
            "During inflationary periods, energy outperforms (2021-2022 precedent: +65% vs S&P -18%)."
        ),
        "political_regulatory": (
            "US energy policy: Permian production at all-time highs despite administration preferences. "
            "IRA energy tax credits accelerating renewable investment but not displacing fossil demand near-term. "
            "SEC climate disclosure rules (Scope 1/2 mandatory) increasing reporting costs. "
            "EU Carbon Border Adjustment Mechanism (CBAM) impacting carbon-intensive industries."
        ),
        "valuation_range": {"pe": "8–15×", "ev_ebitda": "5–8×", "note": "Valued on EV/DACF; high FCF yield vs buyback + dividend yield"},
    },

    "Consumer Cyclical": {
        "description": (
            "Consumer cyclical (discretionary) companies sell non-essential goods and services whose "
            "demand varies significantly with economic cycles: automobiles, retail, hospitality, "
            "luxury goods, and e-commerce. Earnings are highly correlated with consumer confidence and real wages."
        ),
        "drivers": [
            "US consumer balance sheet resilience — excess savings and low unemployment supporting spending.",
            "Premiumization trend in luxury and experiences vs. commoditized goods.",
            "E-commerce share gains from physical retail continuing across all geographies.",
            "EV adoption creating a replacement cycle in auto manufacturing (and software monetization opportunity).",
        ],
        "risks": [
            "Consumer credit stress — credit card delinquencies rising toward pre-COVID highs.",
            "Inventory glut risk if demand softens faster than supply chain adjustments.",
            "Amazon and Shein disrupting traditional retail on price and convenience.",
            "Housing market weakness suppressing demand for home improvement and durable goods.",
        ],
        "competitive_dynamics": (
            "E-commerce and platform economics are reshaping retail — Amazon's ecosystem (Prime, AWS-funded) "
            "creates structurally unfair competition for pure-play retailers. "
            "Luxury is an exception: price inelastic, brand-moat driven, globally consolidated (LVMH, Kering)."
        ),
        "economic_context": (
            "Consumer discretionary is one of the most cyclical sectors: earnings can fall 30–50% in recessions. "
            "Key leading indicators: consumer confidence, credit spreads, savings rate, real wage growth. "
            "Gen Z spending preferences are tilting toward experiences (travel, entertainment) over goods."
        ),
        "political_regulatory": (
            "Tariffs on Chinese imports (consumer electronics, apparel) increase COGS for retailers sourcing from China. "
            "FTC reviewing retail M&A (Kroger/Albertsons precedent). "
            "Minimum wage increases in key states impacting margins for labor-intensive retail and QSR."
        ),
        "valuation_range": {"pe": "15–30×", "ev_ebitda": "10–20×", "note": "Wide range; luxury at premium, brick-and-mortar at discount"},
    },

    "Consumer Defensive": {
        "description": (
            "Consumer staples companies produce and distribute essential goods: food, beverages, tobacco, "
            "personal care, and household products. Demand is relatively inelastic, making the sector "
            "defensive in downturns, though growth is structurally limited."
        ),
        "drivers": [
            "Emerging market middle class growth driving volume in food/beverage and personal care.",
            "Pricing power through brand equity — staples leaders have sustained above-inflation price increases.",
            "Private label competition forcing product innovation and portfolio optimization.",
            "Health and wellness trend benefiting companies with 'better-for-you' portfolio exposure.",
        ],
        "risks": [
            "Volume elasticity under pressure: aggressive pricing in 2021–2023 period triggering private label trade-down.",
            "Input cost volatility (agricultural commodities, packaging) compressing gross margins in inflationary cycles.",
            "Obesity drug (GLP-1) adoption potentially reducing food consumption volumes long-term.",
            "Emerging market currency headwinds reducing reported USD earnings.",
        ],
        "competitive_dynamics": (
            "The sector is dominated by a few global giants (Nestle, P&G, Unilever, PepsiCo, Coca-Cola) "
            "with strong retailer relationships and massive distribution networks. "
            "Private label gaining share in Europe and increasingly in the US — 35% of UK grocery is private label."
        ),
        "economic_context": (
            "Consumer staples outperform during recessions (beta ~0.5 vs SPY) and underperform in bull markets. "
            "Dividend yields historically 2.5–3.5% make them bond proxies: rate-sensitive in absolute return terms. "
            "The sector's real growth is modest (2–4% volume + price) — alpha comes from margins and capital allocation."
        ),
        "political_regulatory": (
            "Sugar/soda taxes in 30+ countries impressing volume in carbonated beverages. "
            "Plastic packaging regulation (EU Single Use Plastics Directive) increasing packaging costs. "
            "Tobacco: declining legal volumes, but oral nicotine and vaping partially offsetting combustibles decline. "
            "WHO ultra-processed food classification debate creating reputational risk for some categories."
        ),
        "valuation_range": {"pe": "18–25×", "ev_ebitda": "13–18×", "note": "Defensively priced; valuation premium to market in downturns"},
    },

    "Industrials": {
        "description": (
            "Industrials span aerospace & defense, industrial machinery, transportation, logistics, "
            "and conglomerates. The sector has high operating leverage — earnings amplify economic cycles — "
            "and is increasingly benefiting from defense spending and infrastructure investment."
        ),
        "drivers": [
            "NATO members accelerating defense spending to 2–2.5% of GDP (Russia-Ukraine catalyst).",
            "US Infrastructure Investment and Jobs Act ($1.2T) and IRA driving multi-year construction and equipment cycle.",
            "Commercial aerospace recovery: Boeing/Airbus backlogs at 10+ years of production.",
            "Automation and robotics penetration in manufacturing accelerating amid labor cost inflation.",
        ],
        "risks": [
            "Supply chain disruptions in aerospace (titanium, specialty alloys, skilled labor shortage).",
            "Defense budget constraints if fiscal consolidation becomes political priority.",
            "Cyclical demand destruction in capital goods if economic growth slows sharply.",
            "Boeing's quality crisis creating delivery delays and competitive disadvantage vs. Airbus.",
        ],
        "competitive_dynamics": (
            "Defense is a duopoly-to-oligopoly across most platforms (Lockheed/RTX in jets, Northrop/L3 in electronics). "
            "Long-term contracts (cost-plus) provide revenue visibility but limit margin upside. "
            "Commercial aerospace is duopolistic (Boeing/Airbus). Rail and heavy machinery are more globally competitive."
        ),
        "economic_context": (
            "Industrials are late-cycle: they typically peak 12–18 months after the economic cycle peak as capex "
            "commitments continue even as demand slows. Current multi-year infrastructure spend is creating "
            "an unusual level of backlog visibility."
        ),
        "political_regulatory": (
            "ITAR (International Traffic in Arms Regulations) restricts defense technology exports. "
            "Buy American Act requirements mandate domestic sourcing for government contracts. "
            "Carbon emissions targets for aviation are driving massive R&D spend on SAF (sustainable aviation fuel). "
            "US-China trade tensions impacting components sourcing in industrial equipment."
        ),
        "valuation_range": {"pe": "18–28×", "ev_ebitda": "12–18×", "note": "Defense at premium (visibility); cyclicals at discount (cycle risk)"},
    },

    "Communication Services": {
        "description": (
            "Communication services encompasses telecom carriers, interactive media (social media, streaming), "
            "and search/advertising platforms. The sector spans both defensive (telecom with recurring revenues) "
            "and growth-oriented (digital advertising, streaming) business models."
        ),
        "drivers": [
            "Digital advertising market recovering with AI-enhanced targeting improving ROAS for advertisers.",
            "Streaming market consolidation post-'streaming wars': profitability focus replacing subscriber-at-all-costs.",
            "5G infrastructure buildout creating IoT and enterprise connectivity opportunity.",
            "Social commerce and short-form video (TikTok, Reels, YouTube Shorts) capturing e-commerce share.",
        ],
        "risks": [
            "AI-generated content disrupting search advertising economics (Google's core business under threat).",
            "TikTok ban/forced divestiture risk in the US — regulatory uncertainty for social media platforms.",
            "Telecom margin pressure: fiber buildout costs, spectrum acquisition, and price competition compressing EBITDA.",
            "Advertising cyclicality — digital ad spend correlates strongly with corporate earnings and consumer confidence.",
        ],
        "competitive_dynamics": (
            "Meta and Google control ~55% of global digital advertising, creating a near-duopoly. "
            "Netflix has established a content moat but faces pricing elasticity limits. "
            "Telecom is a regulated oligopoly in most markets with minimal pricing power and high capex requirements."
        ),
        "economic_context": (
            "Digital advertising is the most procyclical element — among the first costs cut in recessions. "
            "Telecom is defensive: mobile service has become a utility with low churn. "
            "Connected TV (CTV) is the fastest-growing ad format, benefiting streaming platforms."
        ),
        "political_regulatory": (
            "Potential TikTok ban creating opportunity for Meta/Google/Snap/YouTube. "
            "EU DMA designating Google, Meta, Apple as gatekeepers — mandatory interoperability requirements. "
            "Section 230 liability shield under ongoing Congressional review. "
            "Child safety legislation (KOSA Act) impacting social platform design and data practices."
        ),
        "valuation_range": {"pe": "15–30×", "ev_ebitda": "8–20×", "note": "Telecom low-growth (8-10× EV/EBITDA); platforms premium (20-30× P/E)"},
    },

    "Basic Materials": {
        "description": (
            "Materials companies extract, process, and distribute raw materials: metals, chemicals, "
            "forestry products, and construction materials. Profitability is almost entirely driven by "
            "commodity prices and volumes, with limited pricing power beyond spot markets."
        ),
        "drivers": [
            "Energy transition metals supercycle: copper, lithium, nickel demand driven by EV batteries and grid infrastructure.",
            "China infrastructure stimulus supporting steel, aluminum, and cement demand.",
            "Critical minerals reshoring: US, EU building domestic supply chains for strategic materials.",
            "Gold as geopolitical safe haven and central bank reserve diversification asset.",
        ],
        "risks": [
            "China demand slowdown: real estate sector weakness suppressing steel and construction materials demand.",
            "Currency risk: commodities priced in USD — strong dollar compresses margins for non-US producers.",
            "ESG pressure: mining ESG rating downgrades impacting institutional ownership and cost of capital.",
            "Lithium price collapse (2023–2024 precedent: -75% from peak) if battery demand forecasts disappoint.",
        ],
        "competitive_dynamics": (
            "Mining is fragmented at the small-cap level but consolidated among mega-miners (BHP, Rio, Glencore). "
            "Cost curves are the key competitive dimension — low-cost producers with Tier 1 assets generate "
            "exceptional returns through the cycle. Specialty chemicals are more oligopolistic with pricing power."
        ),
        "economic_context": (
            "Materials are the most cyclical GICS sector. Commodity supercycles driven by multi-year "
            "supply-demand imbalances (7–10 year typical duration). "
            "The energy transition is creating a structural demand shift toward copper, lithium, and rare earths."
        ),
        "political_regulatory": (
            "Critical Minerals Act provisions and IRA domestic content requirements reshaping sourcing. "
            "Mining permitting reform under debate in the US (NEPA review times average 4.5 years). "
            "EU Critical Raw Materials Act setting strategic stockpile targets. "
            "Indonesia/DRC export bans on nickel/cobalt ores reshaping global supply chains."
        ),
        "valuation_range": {"pe": "8–20×", "ev_ebitda": "5–10×", "note": "Mid-cycle pricing typical; gold miners valued at P/NAV 1.0–2.0×"},
    },

}

# Map yfinance industry → sector for fine-grained matching
INDUSTRY_OVERRIDES = {
    "Semiconductors": "Semiconductors",
    "Semiconductor Equipment & Materials": "Semiconductors",
    "Consumer Electronics": "Technology",
    "Software—Application": "Technology",
    "Software—Infrastructure": "Technology",
    "Internet Content & Information": "Communication Services",
    "Drug Manufacturers—General": "Healthcare",
    "Biotechnology": "Healthcare",
    "Medical Devices": "Healthcare",
    "Banks—Diversified": "Financial Services",
    "Banks—Regional": "Financial Services",
    "Insurance—Diversified": "Financial Services",
    "Asset Management": "Financial Services",
    "Oil & Gas E&P": "Energy",
    "Oil & Gas Integrated": "Energy",
    "Oil & Gas Refining & Marketing": "Energy",
}

# Default context for unknown sectors
_DEFAULT = {
    "description": "This company operates in a specialized market. Detailed sector data is not available in this release.",
    "drivers": ["Market-specific demand dynamics.", "Management execution and capital allocation."],
    "risks": ["Sector-specific regulatory risk.", "Competitive intensity and market share pressure."],
    "competitive_dynamics": "Competitive dynamics vary by market — refer to company filings and industry reports.",
    "economic_context": "Macroeconomic sensitivity depends on the company's revenue mix and geographic exposure.",
    "political_regulatory": "Regulatory environment varies by jurisdiction. Consult latest 10-K risk factors.",
    "valuation_range": {"pe": "Sector-dependent", "ev_ebitda": "Sector-dependent", "note": "Compare to direct peers"},
}


def get_sector_context(sector: str, industry: str = "") -> dict:
    """
    Return sector context dict for the given sector/industry string.

    Tries industry-level override first (e.g. Semiconductors within Technology),
    then falls back to sector-level match, then to the default template.

    Parameters
    ----------
    sector : str
        yfinance info['sector'] value (e.g. "Technology", "Healthcare").
    industry : str
        yfinance info['industry'] value (e.g. "Semiconductors", "Biotechnology").

    Returns
    -------
    dict with keys: description, drivers, risks, competitive_dynamics,
                    economic_context, political_regulatory, valuation_range
    """
    # 1. Check industry-level override
    if industry in INDUSTRY_OVERRIDES:
        mapped = INDUSTRY_OVERRIDES[industry]
        if mapped in SECTOR_DATA:
            return SECTOR_DATA[mapped]

    # 2. Direct sector match
    if sector in SECTOR_DATA:
        return SECTOR_DATA[sector]

    # 3. Partial match (e.g. "Financial Services" vs "Financials")
    for key in SECTOR_DATA:
        if key.lower() in sector.lower() or sector.lower() in key.lower():
            return SECTOR_DATA[key]

    return _DEFAULT
