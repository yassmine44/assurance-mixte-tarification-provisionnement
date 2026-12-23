# Phase 1 : qualité et description des données

Généré le 23/12/2026 05:09 par `mixte.rapport_donnees`. Date d'évaluation : 31/12/2014.

## 1. Synthèse

- **32 800 polices**, 2 292 654 800 DT de capitaux garantis.
- **0 anomalie bloquante.**
- **82 profils distincts** seulement : chaque contrat est répété 400 fois avec un ID différent (base d'exercice). Chaque ID est traité comme une police à part entière.
- Tables présentes : TD99.csv ✓, TV99.csv ✓, TGEN99.csv ✓.

## 2. Contrôles

| Code | Contrôle | Gravité | Polices | Statut | Exemples d'ID |
|---|---|---|---|---|---|
| QC01 | Identifiant manquant ou non numérique | BLOQUANT | 0 | OK |  |
| QC02 | Identifiant en double | BLOQUANT | 0 | OK |  |
| QC03 | Date illisible : date_effet | BLOQUANT | 0 | OK |  |
| QC03 | Date illisible : date_fin | BLOQUANT | 0 | OK |  |
| QC03 | Date illisible : date_naissance | BLOQUANT | 0 | OK |  |
| QC04 | Capital manquant, nul ou négatif | BLOQUANT | 0 | OK |  |
| QC05 | Naissance postérieure ou égale à l'effet | BLOQUANT | 0 | OK |  |
| QC06 | Fin d'effet antérieure ou égale à l'effet | BLOQUANT | 0 | OK |  |
| QC07 | Durée non entière (fin ≠ anniversaire de l'effet) | AVERTISSEMENT | 0 | OK |  |
| QC08 | Âge à l'effet hors [18, 70] | AVERTISSEMENT | 0 | OK |  |
| QC09 | Âge au terme ≥ ω = 106 (table décès) | BLOQUANT | 0 | OK |  |
| QC10 | Contrat échu au 31/12/2014 (PM de rente, H08) | AVERTISSEMENT | 0 | OK |  |
| QC11 | Contrat non commencé au 31/12/2014 (exclu de la PM) | AVERTISSEMENT | 0 | OK |  |
| QC12 | Police identique à une autre hors ID (profil répété) | INFO | 32718 | À noter | 83, 84, 85, 86, 87 |

## 3. Statut au 31/12/2014

| Statut | Polices |
|---|---|
| en_cours | 32800 |

## 4. Statistiques descriptives

| Variable | Min | Q1 | Médiane | Moyenne | Q3 | Max |
|---|---|---|---|---|---|---|
| Âge à l'effet x | 26.0 | 35.0 | 39.0 | 39.12 | 44.0 | 55.0 |
| Durée n (ans) | 10.0 | 17.0 | 20.0 | 19.88 | 23.0 | 30.0 |
| Âge au terme x+n | 46.0 | 56.0 | 60.0 | 59.0 | 60.0 | 65.0 |
| Ancienneté k au 31/12/2014 | 1.0 | 2.0 | 3.0 | 4.35 | 5.0 | 19.0 |
| Fraction d'année t | 0.0 | 0.16 | 0.58 | 0.52 | 0.84 | 1.0 |
| Capital K (DT) | 12000.0 | 21000.0 | 47500.0 | 69898.01 | 100000.0 | 300000.0 |

## 5. Distributions

![figures/age_effet.png](figures/age_effet.png)

![figures/duree.png](figures/duree.png)

![figures/age_terme.png](figures/age_terme.png)

![figures/anciennete.png](figures/anciennete.png)

![figures/annee_effet.png](figures/annee_effet.png)

![figures/capital.png](figures/capital.png)
