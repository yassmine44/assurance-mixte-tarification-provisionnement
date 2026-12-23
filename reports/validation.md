# Phase 3 : validation

Généré le 23/12/2026 05:09 par `mixte.validation`. Scénario central : i = 4%, tables TD99 (décès) / TV99 (vie) / TGEN99 (rentes), γ = 0%, d = 10 ans.

## 1. Tests unitaires (pytest)

- Recalcul indépendant par sommes directes sur lx (écart < 10⁻¹²).
- PM aux bornes : 0PM = PU d'inventaire, 0PM = 0 (prime annuelle), nPM = K, vérifié aussi avec des tables décès et vie différentes.
- Récurrence annuelle de la PM (forme discrète de l'équation de Thiele), en prime unique et en prime annuelle.
- Équivalence des rentes : la PM de la rente au premier versement est égale à K.
- Annuités TGEN99 égales à celles de la feuille « F » de Tables-Moments-2022.xls (contrôle indépendant de la table par génération, écart < 10⁻⁴).
- Calcul par profil identique au calcul police par police.

## 2. Recalcul dans Excel

Deux polices sont recalculées entièrement par formules Excel, à partir des tables TD99, TV99 et TGEN99 (génération de l'assuré) : commutations, primes, PM, rachat, réduction et rentes.

| Classeur | Police | Particularité | Résultat |
|---|---|---|---|
| `outputs/verification_profil_4.xlsx` | x = 32, n = 20, k = 14 | k ≥ 10 : FRA = 0 | 13/13 OK |
| `outputs/verification_profil_31.xlsx` | x = 39, n = 21, k = 3 | FRA = 3,5 % | 13/13 OK |

La feuille « Contrôle » affiche le statut de chaque grandeur à l'ouverture dans Excel.

## 3. Contrôles de cohérence sur les 32 800 polices

| Contrôle | Polices en échec | Statut |
|---|---|---|
| Primes : pure ≤ inventaire ≤ commerciale (unique) | 0 | OK |
| Primes : pure ≤ inventaire ≤ commerciale (annuelle) | 0 | OK |
| PA inventaire − PA pure = β·K | 0 | OK |
| Prime unique < capital (actualisation) | 0 | OK |
| 0 ≤ PM prime annuelle ≤ PM prime unique | 0 | OK |
| PM prime unique ≤ capital | 0 | OK |
| PM prime unique ≥ prime unique d'inventaire (la PM croît) | 0 | OK |
| Valeur de rachat = (1 − FRA)·PM | 0 | OK |
| 0 ≤ FRA ≤ 5 % | 0 | OK |
| 0 < capital réduit ≤ (1 − FRE)·K | 0 | OK |
| Rentes au terme > 0 | 0 | OK |
| Aucune valeur manquante dans les résultats | 0 | OK |

## 4. Sensibilités (variation des totaux du portefeuille par rapport au central)

| Famille | Scénario | Δ Prime unique commerciale (%) | Δ Prime annuelle commerciale (%) | Δ PM prime unique (%) | Δ PM prime annuelle (%) | Δ Rente viagère au terme (%) |
|---|---|---|---|---|---|---|
| Central | Central (i = 4 %, TD99/TV99/TGEN99, γ = 0) | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| Taux technique | i = 2% | +44.32 | +21.75 | +33.43 | +15.06 | -23.27 |
| Taux technique | i = 3% | +19.86 | +10.36 | +15.25 | +7.30 | -11.91 |
| Taux technique | i = 5% | -16.19 | -9.38 | -12.84 | -6.84 | +12.37 |
| Mortalité (toutes tables) | qx × 0.8 | -1.47 | -2.13 | -1.20 | -0.66 | -2.82 |
| Mortalité (toutes tables) | qx × 1.2 | +1.43 | +2.11 | +1.17 | +0.65 | +2.54 |
| Tables (H01, H02) | TD99 pour toutes les garanties | -3.98 | -3.99 | -3.57 | -2.67 | +43.26 |
| Chargement des rentes γ | γ = 1% | +0.00 | +0.00 | +0.00 | +0.00 | -0.99 |
| Chargement des rentes γ | γ = 3% | +0.00 | +0.00 | +0.00 | +0.00 | -2.91 |

![Prime annuelle](figures/sensi_prime_annuelle.png)

![PM prime annuelle](figures/sensi_pm_annuelle.png)

![Rente viagère](figures/sensi_rente_viagere.png)

### Barème de la rente certaine selon la durée d (H07)

| Durée d (ans) | Σ Rente certaine au terme | Rente pour 1 000 DT de capital |
|---|---|---|
| 5 | 495 185 029 | 215.99 |
| 10 | 271 791 899 | 118.55 |
| 15 | 198 272 976 | 86.48 |
| 20 | 162 209 186 | 70.75 |

## 5. Lecture

- **Le taux technique est l'hypothèse qui compte.** Passer de 4 % à 2 % augmente la prime unique de 44 % et la prime annuelle de 22 %. C'est la question à faire trancher en priorité (H03).
- **Un choc de mortalité pèse peu sur la mixte.** ±20 % sur tous les qx fait bouger les primes de 1,4 à 2,1 % : les garanties décès et vie, d'un même capital K, se compensent en grande partie. La compensation est moins forte qu'avec une table unique, car la TV99, moins mortelle que la TD99, donne plus de poids à la partie vie.
- **Le choix des tables compte pourtant.** Revenir à l'ancienne base provisoire (TD99 pour toutes les garanties) baisserait les primes d'environ 4 % et les PM de 2,7 à 3,6 % : c'est l'erreur qu'on aurait commise sans la TV99 (H01).
- **Les rentes viagères sont très sensibles à la table.** Avec la TD99 à la place de la TGEN99, elles seraient 43 % plus élevées : la table par génération intègre la baisse future de la mortalité, ce qui allonge la durée de service (H02).
- **γ ne touche que les rentes**, de façon proportionnelle (÷ (1 + γ)).