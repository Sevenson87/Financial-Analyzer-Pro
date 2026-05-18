# Financial Analyzer Pro — Guide de lancement

## Installation

```bash
cd 07_Financial_Analyzer/
pip install -r requirements.txt
```

## Utilisation

### Analyse simple
```bash
python analyse.py AAPL
python analyse.py NVDA
python analyse.py JPM
```

### Avec comparaison de pairs
```bash
python analyse.py NVDA --peers AMD INTC QCOM AVGO
python analyse.py JPM  --peers BAC WFC GS MS
python analyse.py XOM  --peers CVX COP SLB BP
python analyse.py LLY  --peers NVO ABBV MRK PFE
```

> Si le ticker est dans la base KNOWN_PEERS (`analyse.py`), les pairs sont sélectionnés automatiquement — pas besoin de `--peers`.

### Sans ouvrir le navigateur
```bash
python analyse.py AAPL --no-browser
```

### Tickers internationaux
```bash
python analyse.py RY    # Royal Bank of Canada (NYSE listing)
python analyse.py TD    # Toronto-Dominion Bank
python analyse.py ASML  # ASML Holding (NASDAQ)
```

## Outputs

Le rapport `Report_TICKER_timestamp.html` est sauvegardé dans le dossier du script. Il est **self-contained** (aucun fichier externe nécessaire) et s'ouvre dans n'importe quel navigateur.

## Contenu du rapport

| Section | Contenu |
|---------|---------|
| Executive Dashboard | 6 indicateurs clés avec code couleur |
| Company Profile | Description, faits, secteur, employés |
| États financiers | Compte de résultat, bilan, cash flow (4 ans) |
| Charts | Revenus/bénéfice, marges, FCF, prix vs SPY |
| Profitabilité | ROE, ROA, ROCE + décomposition DuPont |
| Valorisation | P/E, P/B, EV/EBITDA, FCF yield, dividende |
| Risk Indicators | Altman Z-Score + Piotroski F-Score (9 critères) |
| Red Flags | Alertes automatiques sur métriques préoccupantes |
| Contexte sectoriel | Drivers, risques, concurrence, politique/réglementation |
| Comparaison pairs | Tableau comparatif si pairs disponibles |
| Thèse d'investissement | Bull case / Bear case auto-générés |

## Métriques avancées

**Altman Z-Score** : Prédicteur de faillite (1968)
- Z > 2.60 → Zone sûre
- 1.10 < Z < 2.60 → Zone grise
- Z < 1.10 → Zone de détresse

**Piotroski F-Score** : Force financière sur 9 critères binaires
- 8-9 → Fort
- 5-7 → Modéré
- 0-4 → Faible

**DuPont** : Décomposition ROE = Marge nette × Rotation actifs × Levier financier

**FCF Quality** : Ratio FCF/Bénéfice net (> 1.0 = qualité élevée)

## Dépannage

**Erreur "No data found"** : Le ticker est invalide ou non supporté par yfinance.

**Métriques manquantes (N/A)** : Certaines lignes de comptes peuvent être absentes pour les petites capitalisations ou les entreprises non-US. Le rapport s'adapte automatiquement.

**Charts manquants** : Si matplotlib échoue, les autres sections restent intactes.

**ETFs et indices** : Les états financiers ne sont pas disponibles pour les ETFs — seule la section de prix s'affichera correctement.
