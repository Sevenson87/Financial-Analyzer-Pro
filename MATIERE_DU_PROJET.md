# Matière du Projet 07 — Financial Analyzer Pro

## Vue d'ensemble

Ce projet génère une analyse fondamentale institutionnelle complète sur n'importe quel ticker.
Il calcule l'Altman Z-Score, le Piotroski F-Score, la décomposition DuPont, la qualité FCF,
détecte les red flags, contextualise sectoriellement, et génère un rapport HTML professionnel.

---

## 1. Altman Z-Score — Prédiction de faillite

### 1.1 Origine

Edward Altman (1968) a développé ce modèle par régression discriminante sur 66 entreprises
(33 en faillite, 33 saines). Il distingue les entreprises à risque de celles en bonne santé
financière à l'aide de 5 ratios comptables.

### 1.2 Formule (version non-manufacturing, utilisée ici)

```
Z = 1.2×X1 + 1.4×X2 + 3.3×X3 + 0.6×X4 + 1.0×X5
```

| Composante | Formule | Ce que ça mesure |
|-----------|---------|-----------------|
| **X1** | Fonds de roulement / Actifs totaux | Liquidité opérationnelle |
| **X2** | Bénéfices non distribués / Actifs | Rentabilité accumulée, âge financier |
| **X3** | EBIT / Actifs totaux | Rendement opérationnel des actifs |
| **X4** | Capitalisation boursière / Total passifs | Effet de levier de marché |
| **X5** | Chiffre d'affaires / Actifs totaux | Efficacité d'utilisation des actifs |

### 1.3 Zones d'interprétation

| Z-Score | Zone | Risque |
|---------|------|--------|
| > 2.60 | Safe Zone | Faible risque de faillite |
| 1.10 – 2.60 | Grey Zone | Zone incertaine — surveiller |
| < 1.10 | Distress Zone | Risque élevé de défaut |

### 1.4 Limites importantes

1. **Non applicable aux banques** : X1 et X4 perdent leur sens dans le secteur financier
   (levier structurel, pas de working capital au sens industriel)
2. **Données yfinance** : si le Market Cap est erroné, X4 domine et Z devient aberrant
   (ex : Z = 127 sur RKLB à cause d'un cours de bourse incorrect)
3. **Industries à actifs lourds** : X5 pénalise les industries comme l'immobilier ou
   les utilities dont le business model repose sur des actifs massifs

---

## 2. Piotroski F-Score — Force financière (9 signaux)

### 2.1 Origine

Joseph Piotroski (2000) a identifié 9 signaux binaires (0 ou 1) qui distinguent les
entreprises financièrement fortes de celles qui détériorent. Score sur 9.

### 2.2 Les 9 signaux

**Profitabilité (4 signaux) :**
| Signal | Condition | Score |
|--------|-----------|-------|
| F1 — ROA > 0 | Résultat net / Actifs > 0 | 1 si oui |
| F2 — OCF > 0 | Cash flow opérationnel positif | 1 si oui |
| F3 — ROA en hausse | ROA_t > ROA_{t-1} | 1 si amélioration |
| F4 — Qualité des bénéfices | OCF / Actifs > ROA (accruals négatifs) | 1 si oui |

**Levier, liquidité, financement (3 signaux) :**
| Signal | Condition | Score |
|--------|-----------|-------|
| F5 — Levier en baisse | Dette LT / Actifs_{t} < _{t-1} | 1 si baisse |
| F6 — Current ratio en hausse | (Actifs courants / Passifs courants)_{t} > _{t-1} | 1 si hausse |
| F7 — Pas de dilution | Actions en circulation _{t} ≤ _{t-1} | 1 si pas de dilution |

**Efficacité opérationnelle (2 signaux) :**
| Signal | Condition | Score |
|--------|-----------|-------|
| F8 — Marge brute en hausse | Marge brute_{t} > _{t-1} | 1 si amélioration |
| F9 — Rotation des actifs en hausse | CA / Actifs_{t} > _{t-1} | 1 si amélioration |

**Interprétation :**
- 8–9 : Forte santé financière
- 5–7 : Santé modérée
- 0–4 : Signaux de détérioration

### 2.3 F4 — Qualité des bénéfices (signal important)

```
F4 = 1  si  OCF / Actifs > ROA
```

Si OCF > Net Income × (Actifs/Actifs) → l'entreprise génère plus de cash que de bénéfices
comptables → accruals négatifs → qualité élevée. Les entreprises qui gagnent beaucoup
en bénéfices mais peu en cash sont souvent suspectes.

---

## 3. Décomposition DuPont — Analyse du ROE

### 3.1 Formule DuPont 3 facteurs

```
ROE = Marge nette × Rotation des actifs × Multiplicateur d'équité

ROE = (Net Income/Revenue) × (Revenue/Assets) × (Assets/Equity)
```

### 3.2 Pourquoi cette décomposition est puissante

Deux entreprises peuvent avoir le même ROE (ex : 15%) pour des raisons très différentes :

| Profil | Marge | Rotation | Levier | Exemple |
|--------|-------|----------|--------|---------|
| Marque premium | Haute | Faible | Faible | LVMH |
| Grande distribution | Faible | Élevée | Faible | Walmart |
| Levered financier | Faible | Faible | Élevé | Banques |

DuPont permet de diagnostiquer **d'où vient** le ROE et si c'est soutenable :
- ROE élevé par levier → risque financier caché
- ROE élevé par marge → avantage concurrentiel durable (pricing power)

---

## 4. Qualité FCF (Free Cash Flow Quality)

### 4.1 Calcul

```
FCF = Operating Cash Flow − CapEx
Ratio FCF/NI = FCF / Net Income
```

### 4.2 Interprétation des labels

| Ratio FCF/NI | Label | Signification |
|-------------|-------|--------------|
| > 1.2 | **Excellent** | FCF > Bénéfices comptables → accruals négatifs, cash business |
| 0.8 – 1.2 | **Good** | FCF et bénéfices alignés |
| 0.5 – 0.8 | **Moderate** | FCF en retrait — surveiller le CapEx |
| 0 – 0.5 | **Weak** | FCF bien en dessous des bénéfices |
| < 0 | **Negative FCF** | Cash burn — financement externe requis |

### 4.3 Piège des deux négatifs

Si FCF < 0 et Net Income < 0, le ratio FCF/NI = positif (deux négatifs) → pourrait
donner "Excellent" alors que l'entreprise brûle du cash. Le code détecte ce cas :

```python
if fcf < 0 and ni < 0:
    label = "Negative FCF"  # override le ratio positif artificiel
```

---

## 5. Red Flags automatiques

Le système détecte automatiquement plus de 10 problèmes potentiels :

| Flag | Niveau | Condition |
|------|--------|-----------|
| Chiffre d'affaires en baisse | High | Rev_{t} < Rev_{t-1} × 0.85 |
| Bascule en perte | High | NI passe de positif à négatif |
| FCF négatif | Medium | FCF < 0 |
| Marge dégradée | Medium | Marge brute en chute > 5pts |
| Levier excessif | High | D/E > 3.0 et secteur non-financier |
| Dilution | Medium | Shares_{t} > Shares_{t-1} × 1.10 |
| R&D en chute | Low | RnD_{t} / RnD_{t-1} < 0.80 |

---

## 6. Ratios de valorisation

### Multiples de marché

| Multiple | Formule | Benchmark approximatif |
|----------|---------|----------------------|
| **P/E** | Prix / BPA | Tech : 25–40×, Industriel : 15–20× |
| **EV/EBITDA** | Valeur d'entreprise / EBITDA | 10–20× selon secteur |
| **P/Book** | Prix / Valeur comptable/action | < 1 = potentiellement décoté |
| **PEG** | P/E / Taux de croissance | < 1 = potentiellement attractif |

### Interprétation dans le rapport

Le code classe les multiples en :
- **"Cheap"** : en dessous de la médiane sectorielle × 0.90
- **"Fair"** : dans la fourchette sectorielle
- **"Expensive"** : au-dessus de la médiane × 1.10
- **"N.M."** : Not Meaningful (multiple négatif — bénéfices négatifs)

---

## 7. Métriques bancaires spécifiques (Tier 1 proxy)

Pour les entreprises du secteur financier, le Z-Score et le Piotroski sont complétés par :

### Tier 1 Capital Ratio (proxy)

La définition réglementaire : Tier 1 Capital / Risk-Weighted Assets (RWA).
Comme yfinance n'expose pas les RWA, on utilise un proxy :

```
Proxy Tier 1 = Équité / Actifs totaux
```

| Proxy | Interprétation |
|-------|---------------|
| > 8% | Solide |
| 5–8% | Adéquat |
| 3–5% | Minimum Basel III |
| < 3% | Sous le minimum réglementaire |

**Basel III minimum** : 3% (ratio de levier), 6% (Tier 1 sur RWA — non mesurable sans RWA)

### Multiplicateur d'équité (levier bancaire)

```
Multiplicateur = Actifs totaux / Équité
```

Big 6 canadien : typiquement 12–18× (structurel).

---

## 8. Contexte sectoriel (sector_context.py)

Le fichier `sector_context.py` contient une base de connaissances pour **10 secteurs GICS** :
- Drivers de performance macro
- Risques spécifiques
- Dynamique concurrentielle
- Contexte réglementaire
- Benchmarks de valorisation

**Usage** : le rapport injecte automatiquement le contexte du secteur de l'entreprise analysée.

---

## 9. Thèse d'investissement auto-générée

La fonction `_investment_thesis()` génère automatiquement des points Bull et Bear
en fonction des métriques calculées :

**Points Bull générés si :**
- Altman Z en Safe Zone (et X4 non dominé par données erronées)
- FCF quality Excellent ou Good (et pas de piège double-négatif)
- Piotroski ≥ 7
- Marge en amélioration
- Pas de red flags de niveau High

**Points Bear générés si :**
- FCF < 0 (avec montant en dollars réel)
- Altman Z en Distress Zone
- Revenue en déclin
- Levier excessif
- Dilution significative

---

## 10. Comparaison de pairs (Peers Comparison)

Le code compare automatiquement les métriques de l'entreprise avec ~10 comparables :
- Couleur verte = outperformance sur le critère
- Couleur rouge = underperformance
- Données : P/E, EV/EBITDA, Market Cap, Revenue, Marge nette

**Peers automatiques** via `KNOWN_PEERS` : 30+ tickers communs (AAPL, NVDA, JPM, etc.)

---

## 11. Glossaire

| Terme | Définition |
|-------|-----------|
| **EBIT** | Earnings Before Interest and Taxes — résultat opérationnel |
| **EBITDA** | EBIT + Amortissements — proxy du cash flow opérationnel brut |
| **Accruals** | Différence entre bénéfices comptables et cash — les accruals positifs indiquent une qualité comptable moindre |
| **Working Capital** | Actifs courants − Passifs courants — capacité à honorer les obligations court-terme |
| **ROE** | Return on Equity = Net Income / Shareholders' Equity |
| **ROA** | Return on Assets = Net Income / Total Assets |
| **ROIC** | Return on Invested Capital = NOPAT / (Equity + Net Debt) |
| **Multiplicateur d'équité** | Actifs / Équité = mesure du levier financier |
| **PEG Ratio** | Price/Earnings to Growth — P/E divisé par le taux de croissance des BPA |
| **CET1** | Common Equity Tier 1 — ratio réglementaire capital de haute qualité / actifs pondérés |
