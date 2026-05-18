# Guide d'interprétation — Financial Analyzer Pro

## Ce que fait le projet
Analyse fondamentale institutionnelle d'une action. Télécharge 4 ans d'états financiers via yfinance, calcule 5 modèles analytiques (Altman Z, Piotroski F, DuPont, FCF Quality, Red Flags), génère un contexte sectoriel, et produit une thèse d'investissement bull/bear automatique dans un rapport HTML de ~230 KB.

**Commande :** `python analyse.py AAPL` ou `python analyse.py NVDA --peers AMD INTC QCOM`

---

## Comment lire le rapport HTML (11 sections)

### Section 1 — Dashboard Exécutif
4 cartes de métriques clés + 1 bannière de statut.

| Carte | Ce que ça mesure |
|-------|-----------------|
| Altman Z-Score | Risque de faillite (> 2.99 = sain) |
| Piotroski F-Score | Santé opérationnelle sur 9 critères (> 7 = fort) |
| FCF Quality | Qualité des bénéfices (FCF/NI) |
| Marge Nette | Rentabilité finale |

**⚠ Mode Pré-Profit** : Si l'entreprise a des pertes nettes 2 années consécutives, un bandeau orange s'affiche et le dashboard bascule sur des métriques adaptées aux entreprises non-rentables (Cash Runway, Rule of 40, Trajectoire de Marge Brute).

### Section 2 — Altman Z-Score (non-manufacturing)
```
Z = 6.56×X1 + 3.26×X2 + 6.72×X3 + 1.05×X4
X1 = Fonds de roulement / Actif total
X2 = Résultats non distribués / Actif total
X3 = EBIT / Actif total
X4 = Capitaux propres / Total dettes
```

| Score | Zone | Interprétation |
|-------|------|----------------|
| > 2.99 | Verte | Sain financièrement |
| 1.23 – 2.99 | Grise | Zone d'incertitude |
| < 1.23 | Rouge | Détresse financière probable |

> **⚠ Limite critique** : Le Z-Score est **invalide pour les banques, assureurs et financières** (bilan structurellement différent). Le rapport affiche un avertissement automatique. Pour ces secteurs, utiliser les ratios Basel III (CET1, Tier 1).
>
> **Piège de la capitalisation** : Pour les entreprises très capitalisées (ex : RKLB), X4 = Market Cap/Liabilities peut devenir astronomique (RKLB = 129 !) et gonfler le Z-Score artificiellement. Vérifier X1, X2, X3 individuellement.

### Section 3 — Piotroski F-Score (9 critères, 0-9)
Chaque critère vaut 1 point (oui/non) :

| # | Critère | Positif si |
|---|---------|-----------|
| 1 | ROA > 0 | Rentabilité positive |
| 2 | OCF > 0 | Cash opérationnel positif |
| 3 | ROA croît | Amélioration de la rentabilité |
| 4 | Accruals < 0 | OCF > NI (bénéfices "réels", pas comptables) |
| 5 | Levier baisse | Moins de dettes long terme |
| 6 | Liquidité croît | Ratio courant en amélioration |
| 7 | Dilution faible | Pas d'émission massive d'actions |
| 8 | Marge brute croît | Amélioration des marges |
| 9 | Rotation actifs croît | Utilisation plus efficace des actifs |

**Score 7-9** = entreprise en forte santé opérationnelle → signal d'achat classique
**Score 0-2** = détérioration généralisée → signal de vente ou short

### Section 4 — Décomposition DuPont
```
ROE = Marge Nette × Rotation des Actifs × Levier Financier
```
Permet de comprendre **d'où vient la rentabilité** :

| Profil | Marge | Rotation | Levier | Exemple |
|--------|-------|----------|--------|---------|
| Premium pricing | Élevée | Faible | Faible | LVMH, Apple |
| Efficacité opérat. | Faible | Élevée | Faible | Walmart, Amazon |
| Levier financier | Faible | Faible | Élevé | Banques, REITs |

Un ROE élevé uniquement grâce au levier (dette) est dangereux — le rapport le signale.

### Section 5 — FCF Quality (Qualité des Bénéfices)
```
FCF Quality = Free Cash Flow / Net Income
```
| Ratio | Label | Signification |
|-------|-------|--------------|
| > 1.2 | Excellent | FCF > bénéfices = cash réel supérieur au comptable |
| 0.8 – 1.2 | Good | Conversion normale |
| 0.5 – 0.8 | Moderate | Bénéfices partiellement "papier" |
| < 0.5 | Poor | Bénéfices largement comptables |
| FCF < 0 et NI > 0 | Warning | Les bénéfices ne se transforment pas en cash |
| FCF < 0 et NI < 0 | Negative FCF | Double problème |

> **Piège both_neg_trap** : Si FCF < 0 ET NI < 0, le ratio est positif artificiellement (négatif/négatif = positif). Le moteur surcharge ce cas avec "Negative FCF" pour éviter un faux signal.

### Section 6 — Mode Pré-Profit (entreprises non-rentables)
Déclenché si NI < 0 pour 2 années consécutives. Les métriques BS/FDM classiques n'ont pas de sens — le dashboard bascule sur :

| Métrique | Formule | Bon signal |
|----------|---------|-----------|
| Cash Runway | Cash / (|FCF ou OCF| / 12) | > 18 mois |
| Rule of 40 | CAGR Revenus % + Marge EBITDA % | > 40 = efficient |
| Trajectoire Marge Brute | GM(t) - GM(t-2) en pp sur 2 ans | Positif = amélioration |
| Breakeven Revenue | (Gross Profit - Op. Income) / GM% | Comparer au revenu actuel |
| EV/Revenue | Enterprise Value / Revenue | Multiple de valorisation primaire |

> Exemple RKLB : Runway = 31 mois, Rule of 40 = 16 (inefficient), GM trend = +13.4pp (positif), Breakeven = $1.27B vs revenus actuels ~$470M.

### Section 7 — Red Flags (12 vérifications automatiques)
Le moteur scanne automatiquement 12 signaux d'alerte :
- Altman Z < 1.23 (zone rouge)
- Dettes LT > 3× FCF (levier dangereux)
- FCF négatif 2+ années
- Piotroski F-Score ≤ 2
- Dilution > 5% par an
- Marge brute qui chute > 5pp
- Revenue en déclin 2 années consécutives
- Marge nette < 0
- Ratio courant < 1.0 (risque liquidité)
- Intérêts > 30% de l'EBIT (couverture faible)
- Accruals positifs (NI > OCF = bénéfices "papier")
- Goodwill > 50% des actifs (acquisition aggresive)

Chaque flag affiché en rouge dans le rapport = point d'investigation avant d'investir.

### Section 8 — Valorisation (P/E, EV/EBITDA, P/FCF, EV/Rev)
- Compare les multiples actuels aux **benchmarks sectoriels** fournis par le module `sector_context.py`
- Une prime par rapport au secteur est justifiée si la croissance > médiane sectorielle
- Une décote par rapport au secteur mérite investigation (value trap ou opportunité ?)

### Section 9 — Contexte Sectoriel
10 secteurs GICS couverts avec :
- Drivers macro spécifiques au secteur
- Risques réglementaires
- Dynamique concurrentielle
- Benchmarks de valorisation "normaux"

### Section 10 — Comparaison avec les Peers
Tableau coloré : vert = meilleur que les peers, rouge = moins bon.

### Section 11 — Thèse Bull / Bear (auto-générée)
- **Bull case** : 3 arguments positifs identifiés automatiquement depuis les métriques
- **Bear case** : 3 risques identifiés automatiquement depuis les red flags et la valorisation

---

## Signaux d'alerte
- **Altman Z élevé mais Piotroski bas** → santé bilan OK mais opérations qui se dégradent
- **FCF Quality < 0.5 + Accruals positifs** → bénéfices peu fiables, creuser le bilan
- **Rule of 40 < 20 en mode pré-profit** → la croissance ne compense pas les pertes
- **Runway < 12 mois** → risque de levée de fonds dilutive imminente
