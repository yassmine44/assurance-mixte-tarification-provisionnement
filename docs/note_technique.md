# Note technique — Assurance Mixte

**Tarification, provisionnement au 31/12/2014 et valeurs de sortie**
Compagnie INFINI — portefeuille de 32 800 polices
Projet 2 : cas pratique d'assurance vie

> **Statut des résultats : définitifs pour les tables.** Les trois tables de
> la note sont utilisées : TD 99 (fournie), TV 99 et TGEN 99. Ces deux dernières
> manquaient au dossier et ont été extraites du classeur `Tables-Moments-2022.xls`
> (§2.1, §3.1). L'indicateur `provisoire` vaut False sur toutes les lignes.
> Le taux technique (4 %) reste à confirmer (§3.2).

---

## Sommaire

1. Objet et livrables
2. Données
3. Hypothèses
4. Méthodologie
5. Mise en œuvre
6. Validation
7. Résultats
8. Sensibilités
9. Limites et suites
10. Annexes : dictionnaire du fichier de résultats, police type, reproduction

---

## 1. Objet et livrables

La note technique du produit Mixte (`Projet 2-Mixte.pdf`) demande un script qui :

1. charge les données ;
2. calcule pour chaque police la prime pure, d'inventaire et commerciale ;
3. calcule la provision mathématique au 31/12/2014 ;
4. calcule les valeurs de rachat et de réduction au 31/12/2014 ;
5. enregistre ces résultats dans un fichier CSV.

| Livrable | Emplacement |
|---|---|
| **Livrable demandé** : une ligne par police, primes, PM, rachat et réduction au centime (12 colonnes) | `outputs/livrable_mixte_20141231.csv` |
| Fichier de résultats complet, avec variables de calcul et rentes (32 colonnes) | `outputs/resultats_mixte_20141231.csv` |
| Synthèse du portefeuille | `outputs/synthese_20141231.csv` |
| Code source (Python) | `src/mixte/` |
| Registre des hypothèses | `docs/hypotheses.md` |
| Rapport qualité des données | `reports/qualite_donnees.md` |
| Rapport de validation et sensibilités | `reports/validation.md` |
| Recalculs Excel de deux polices | `outputs/verification_profil_4.xlsx`, `outputs/verification_profil_31.xlsx` |

La chaîne complète se relance avec une commande, en moins de 10 secondes :
`PYTHONPATH=src python -m mixte`.

## 2. Données

### 2.1 Sources

| Fichier | Contenu |
|---|---|
| `Base Mixte.zip` → `Mixte.csv` | 32 800 polices : ID, date d'effet, date de fin d'effet, capital, date de naissance |
| `TD99.csv` | Table TD 99, lx pour x = 0 à 106 (l0 = 100 000, l106 = 0) |
| `data/tables/Tables-Moments-2022.xls` | Recueil de tables : TV 99 (feuille « Tables ») et TGEN 99 (feuille « TGEN99 »), extraites dans `data/tables/TV99.csv` et `data/tables/TGEN99.csv`. Sa TD 99 est identique à `TD99.csv`. |

### 2.2 Contrôle qualité

Douze contrôles ont été appliqués (détail dans `reports/qualite_donnees.md`) :
identifiants, lisibilité des dates, capital positif, chronologie
naissance < effet < fin, durée entière, âge à la souscription, âge au terme
inférieur à ω, statut à la date d'évaluation.

**Aucune anomalie bloquante.** Quatre constats orientent la suite :

- **Toutes les polices sont en cours au 31/12/2014.** Aucune n'est échue ni
  non commencée : aucune rente n'est en service à la date d'inventaire.
- **Les durées sont entières** : la date de fin est toujours un anniversaire
  de l'effet.
- **Les âges sont exacts** : la date de naissance tombe le même jour et le
  même mois que l'effet. La règle d'arrondi de l'âge n'a donc aucun effet.
- **La base ne contient que 82 contrats distincts**, chacun répété 400 fois
  sous des identifiants différents. Chaque identifiant est traité comme une
  police à part entière. Le calcul est fait une fois par profil, puis rattaché
  aux polices ; un test vérifie que le résultat est identique au calcul police
  par police.

### 2.3 Profil du portefeuille

| Variable | Min | Médiane | Moyenne | Max |
|---|---|---|---|---|
| Âge à l'effet x | 26 | 39 | 39,1 | 55 |
| Durée n (ans) | 10 | 20 | 19,9 | 30 |
| Âge au terme x + n | 46 | 60 | 59,0 | 65 |
| Années écoulées k au 31/12/2014 | 1 | 3 | 4,4 | 19 |
| Capital K (DT) | 12 000 | 47 500 | 69 898 | 300 000 |

Le capital garanti total est de **2 292,7 M DT**. Les souscriptions sont
récentes : 66 % des polices ont pris effet entre 2011 et 2013.

## 3. Hypothèses

La note fixe β, α, FEP, FRE et la formule de FRA. Elle ne fixe pas le reste.
Chaque point ouvert a été tranché, justifié et rendu **paramétrable**
(`src/mixte/config.py`). Le registre complet (18 entrées) est dans
`docs/hypotheses.md`. Les décisions principales sont les suivantes.

### 3.1 Tables de mortalité (H01, H02, H09, H18)

La note demande TD 99 pour le décès, TV 99 pour la vie et TGEN 99 pour les
rentes. Il s'agit des tables réglementaires tunisiennes de 1999. Seule la
TD 99 était fournie ; TV 99 et TGEN 99 viennent de `Tables-Moments-2022.xls`.

- **Répartition des tables.** Partie décès (Cx, Mx) : TD 99. Partie vie
  (Dx+n/Dx) : TV 99. Annuité ä(n)x, pour les primes et pour les frais :
  TD 99. Rentes : TGEN 99.
- **Pourquoi la TD 99 pour ä(n)x.** La note écrit le même symbole äx(n) pour
  les frais de gestion (§7.2) et pour la division de la prime (§7.4–7.5). Une
  seule table pour les deux garantit $P^{Inv}_{Ann} - P^{PU}_{Ann} = \beta K$
  exactement. Pour la prime annuelle, ce choix est aussi prudent : l'annuité
  TD 99 est plus faible, ce qui relève la prime de 1,3 % et la PM en primes
  annuelles de 0,15 % par rapport à la TV 99. Pour le seul terme de frais
  β·ä, il ne l'est pas : la PM en prime unique est plus basse de 0,013 %.
  C'est donc une convention, dont l'effet est négligeable.
- **TGEN 99, table par génération.** Elle donne une loi lx par année de
  naissance (1887 à 1993). La rente viagère d'un assuré utilise la loi de sa
  génération (`annee_naissance`). La table n'est renseignée qu'à partir de
  l'âge atteint en 1993 ; les rentes commencent à 46 ans au plus tôt pour des
  assurés nés en 1950 ou après, donc toujours dans la zone renseignée. Les
  annuités obtenues sont identiques à celles de la feuille « F » du classeur
  (contrôle indépendant).
- **Sexe.** La note n'en parle pas et la base ne le contient pas. Une table
  unique est appliquée à tous les assurés.

Si un fichier de table manque dans `data/tables/`, le moteur se replie sur la
TD 99 et marque les résultats `provisoire = True`. La section 8 chiffre ce
que coûterait ce repli.

### 3.2 Paramètres non chiffrés par la note

| Paramètre | Valeur retenue | Justification |
|---|---|---|
| Taux technique i (« selon législation ») | **4 %** | Même valeur que le Projet 1 du même auteur. Dans la plage des taux techniques observés sur un portefeuille vie tunisien (3,14 % à 5,55 %). Sensibilité de 2 % à 5 % (§8). |
| γ (§9, non défini) | **0** | On n'ajoute pas de chargement que la note ne définit pas. Sensibilité à 1 % et 3 %. |
| d, durée de la rente certaine | **10 ans** | C'est une option de l'assuré, pas une hypothèse technique. Barème de 5 à 20 ans au §8. |

### 3.3 Variables dérivées

| Variable | Définition |
|---|---|
| x | Âge à l'effet, arrondi à l'année la plus proche (règle du Projet 1, H04) |
| n | Durée du contrat en années |
| k | Années entières écoulées entre l'effet et le 31/12/2014 |
| t | Fraction de l'année de contrat en cours écoulée au 31/12/2014, dans [0, 1[ |
| FRA | 0,05 − 0,005 · min(k, 10) |

### 3.4 Mode de paiement des primes (H10, H11)

La base n'indique pas si une police est à prime unique ou à primes annuelles.
**Les deux modes sont calculés pour chaque police.** Les primes annuelles
sont payées d'avance à chaque anniversaire, pendant les n années (§5 de la note).

## 4. Méthodologie

Notations de la note : $v = 1/(1+i)$, K le capital garanti, β, α et FEP les
chargements.

### 4.1 Commutations (§6)

$$D_x = l_x\,v^x, \qquad C_x = (l_x - l_{x+1})\,v^{x+\frac12}, \qquad M_x = \sum_{y \ge x} C_y, \qquad N_x = \sum_{y \ge x} D_y$$

$$\ddot a^{(m)}_x = \frac{N_x - N_{x+m}}{D_x}, \qquad \ddot a_x = \frac{N_x}{D_x}, \qquad \ddot a^{(m)} = \sum_{j=0}^{m-1} v^j$$

Le terme $v^{x+1/2}$ de $C_x$ traduit l'hypothèse de décès en milieu d'année.

### 4.2 Primes (§7)

$$P^{PU}_{Uni} = K\left(\frac{M_x - M_{x+n}}{D_x} + \frac{D_{x+n}}{D_x}\right), \qquad P^{Inv}_{Uni} = K\left(\frac{M_x - M_{x+n}}{D_x} + \frac{D_{x+n}}{D_x} + \beta\,\ddot a^{(n)}_x\right)$$

$$P^{Com}_{Uni} = \frac{P^{Inv}_{Uni}}{(1-\alpha)(1-FEP)}, \qquad P_{Ann} = \frac{P_{Uni}}{\ddot a^{(n)}_x} \ \text{(pour les bases pure et d'inventaire)}, \qquad P^{Com}_{Ann} = \frac{P^{Inv}_{Ann}}{(1-\alpha)(1-FEP)}$$

### 4.3 Provisions mathématiques aux anniversaires (§8)

$${}_kPM^{Uni} = K\left(\frac{M_{x+k} - M_{x+n}}{D_{x+k}} + \frac{D_{x+n}}{D_{x+k}} + \beta\,\ddot a^{(n-k)}_{x+k}\right), \qquad {}_kPM^{Ann} = {}_kPM^{Uni} - P^{Inv}_{Ann}\,\ddot a^{(n-k)}_{x+k}$$

La PM en prime annuelle est évaluée juste avant l'encaissement de la prime
due à l'anniversaire k. Ces formules vérifient ${}_0PM^{Uni} = P^{Inv}_{Uni}$,
${}_0PM^{Ann} = 0$ et ${}_nPM = K$.

### 4.4 Provision au 31/12/2014 (H05)

La note précise que ses formules sont « valables aux dates d'anniversaires du
contrat ». Or le 31/12/2014 ne tombe pas sur un anniversaire. La PM est donc
**interpolée linéairement** entre les anniversaires k et k+1, selon la
pratique courante d'inventaire :

$$PM^{Uni}_{31/12} = (1-t)\,{}_kPM^{Uni} + t\;{}_{k+1}PM^{Uni}$$

$$PM^{Ann}_{31/12} = (1-t)\left({}_kPM^{Ann} + P^{Inv}_{Ann}\right) + t\;{}_{k+1}PM^{Ann}$$

En prime annuelle, la prime encaissée à l'anniversaire k est ajoutée à la
provision de début de période : elle est acquise à l'assureur et doit être
provisionnée.

### 4.5 Valeur de rachat (§11)

$$VR = (1 - FRA)\,PM_{31/12}, \qquad FRA = 0{,}05 - 0{,}005\,\min(k, 10)$$

Le calcul est fait pour les deux modes de paiement. FRA s'annule à partir de
10 ans d'ancienneté.

### 4.6 Valeur de réduction (§12, H12, H16)

$$K^{réduit} = (1 - FRE)\;\frac{PM_{31/12}}{\dfrac{M_{x+k} - M_{x+n} + D_{x+n}}{D_{x+k}} + \beta\,\ddot a^{(n-k)}_{x+k}}$$

Le dénominateur, tarif d'inventaire d'une unité, est interpolé entre k et k+1
comme la PM. La réduction ne concerne que les contrats à **primes annuelles**.
Un contrat à prime unique est déjà libéré : sa valeur de réduction est sans objet.

### 4.7 Conversion en rentes (§9, §10, H17)

L'âge x + n est celui du début de la rente (§3), et ${}_nPM = K$. Le fichier
de résultats donne donc la rente obtenue en convertissant le capital **au terme** :

$$R^{Viag} = \frac{K}{(1+\gamma)\,\ddot a_{x+n}}, \qquad R^{Cert} = \frac{K}{(1+\gamma)\,\ddot a^{(d)}}$$

Les formules générales du §9 (conversion à un k quelconque) et celles du §10
(PM d'une rente en service) sont codées et testées. Elles ne produisent pas de
valeur au 31/12/2014, puisqu'aucun contrat n'est échu à cette date.

## 5. Mise en œuvre

Chaque formule de la note correspond à une fonction Python, dont la
docstring cite le paragraphe concerné.

| Module | Rôle |
|---|---|
| `config.py` | Bases techniques et hypothèses, toutes paramétrables |
| `tables.py` | Chargement et contrôle des tables (dont la table par génération TGEN 99), repli, chocs de mortalité |
| `data.py` | Chargement, typage, variables x, n, k, t, statut, profils |
| `quality.py` | Contrôles qualité |
| `commutations.py` | Dx, Cx, Mx, Nx et valeurs actuelles élémentaires (§6) |
| `moteur.py` | Affectation des tables aux garanties (H09) |
| `primes.py`, `provisions.py`, `sorties.py`, `rentes.py` | §7, §8, §11–12, §9–10 |
| `pipeline.py` | Calcul par profil et export CSV |
| `sensibilites.py`, `validation.py`, `verification_excel.py` | Phase de validation |

Les calculs sont **vectorisés** : les commutations sont calculées une fois par
table, puis lues par index d'âge. Le portefeuille complet se calcule en
**0,2 seconde**.

## 6. Validation

La validation repose sur trois contrôles indépendants. Le détail est dans
`reports/validation.md`.

**Tests unitaires (52 tests pytest, tous réussis)**

- Recalcul indépendant des primes par sommes directes sur lx, sans
  commutations : écart inférieur à 10⁻¹².
- Valeurs aux bornes : ${}_0PM^{Uni} = P^{Inv}_{Uni}$, ${}_0PM^{Ann} = 0$,
  ${}_nPM = K$. Elles sont vérifiées aussi avec des tables décès et vie
  différentes.
- Récurrence annuelle de la PM (forme discrète de l'équation de Thiele), en
  prime unique et en prime annuelle :
  $({}_kPM + P)\,D_{x+k} = K\,(C_{x+k} + \beta D_{x+k}) + {}_{k+1}PM\,D_{x+k+1}$.
- Équivalence des rentes : avec γ = 0, la PM d'une rente au premier versement
  est égale à K.
- Tables : TV 99 moins mortelle que TD 99 ; annuités TGEN 99 égales à celles de
  la feuille « F » de `Tables-Moments-2022.xls` (écart < 10⁻⁴) ; refus d'un âge
  ou d'une génération hors table.
- Cas limites : 29 février, contrat échu, contrat non commencé, données
  corrompues.

**Recalcul Excel de deux polices.** Chacune est recalculée entièrement par
formules, à partir des tables TD 99, TV 99 et TGEN 99 (génération de
l'assuré) jusqu'aux rentes. Les 13 grandeurs de chaque police
sont identiques au moteur Python (13/13 contrôles OK pour chacune).

**Contrôles de cohérence sur les 32 800 polices** (12 règles, aucune police
en échec). Par exemple :
- pure ≤ inventaire ≤ commerciale ;
- $0 \le PM^{Ann} \le PM^{Uni} \le K$ ;
- $VR = (1 - FRA)\,PM$ ;
- capital réduit compris entre 0 et 85 % de K.

## 7. Résultats au 31/12/2014

### 7.1 Synthèse du portefeuille

| Indicateur | Total (M DT) | Pour 1 000 DT de capital |
|---|---:|---:|
| Capital garanti | 2 292,65 | 1 000,0 |
| Prime unique pure | 1 123,00 | 489,8 |
| Prime unique d'inventaire | 1 138,83 | 496,7 |
| Prime unique commerciale | 1 353,34 | 590,3 |
| Prime annuelle pure | 85,06 | 37,1 |
| Prime annuelle d'inventaire | 86,21 | 37,6 |
| Prime annuelle commerciale | 102,45 | 44,7 |
| **PM — prime unique** | **1 324,14** | **577,6** |
| **PM — primes annuelles** | **407,60** | **177,8** |
| Valeur de rachat — prime unique | 1 281,44 | 558,9 |
| Valeur de rachat — primes annuelles | 397,75 | 173,5 |
| Capital réduit — primes annuelles | 549,84 | 239,8 |

La prime commerciale dépasse la prime d'inventaire de 18,8 %. C'est l'effet
de 1 / ((1 − 15 %)(1 − 1 %)) = 1,188. Entre la prime pure et la prime
d'inventaire, l'écart annuel vaut exactement β · K.

### 7.2 Par segment (pour 1 000 DT de capital)

| Âge à l'effet | Polices | Capital (M DT) | Prime annuelle com. | Prime unique com. |
|---|---:|---:|---:|---:|
| < 30 | 2 000 | 240,0 | 31,6 | 488,2 |
| 30–34 | 5 200 | 281,4 | 33,7 | 507,4 |
| 35–39 | 10 000 | 599,6 | 37,2 | 544,9 |
| 40–44 | 8 000 | 782,5 | 49,2 | 628,1 |
| 45–49 | 4 800 | 236,4 | 56,2 | 671,7 |
| 50 + | 2 800 | 152,8 | 73,9 | 761,8 |

| Durée n | Polices | Capital (M DT) | Prime annuelle com. | Prime unique com. |
|---|---:|---:|---:|---:|
| < 15 ans | 3 600 | 167,6 | 82,9 | 788,1 |
| 15–19 ans | 9 200 | 613,2 | 52,6 | 652,6 |
| 20–24 ans | 14 800 | 1 064,5 | 40,9 | 575,6 |
| 25 ans et + | 5 200 | 447,4 | 28,5 | 465,8 |

Ces tableaux se lisent ainsi :

- **La prime augmente avec l'âge et baisse avec la durée.** Ce sont les deux
  effets attendus pour une mixte. Mais les tranches d'âge mélangent des durées
  différentes, et inversement : ces tableaux ne mesurent pas chaque effet
  séparément.
- **La durée est le facteur principal.** Sur une durée courte, le capital est
  actualisé sur peu d'années : la prime unique approche le capital.
- **La provision dépend surtout de l'ancienneté.** Pour les contrats de 1995,
  la PM atteint 975 ‰ du capital, presque K à un an du terme. Pour ceux de
  2013, elle n'est que de 87 ‰ en primes annuelles.

### 7.3 Rachat

Au 31/12/2014, FRA va de 4,5 % (contrats de 2013, k = 1) à 0 % (k ≥ 10,
soit 4 800 polices). Pour 12 000 polices, FRA vaut 4 %. Au total, les frais
de rachat représentent environ 3 % de la PM : (1 324,14 − 1 281,44) / 1 324,14.

## 8. Sensibilités

Chaque scénario modifie une seule hypothèse. Les variations portent sur les
totaux du portefeuille.

| Scénario | Prime unique com. | Prime annuelle com. | PM prime unique | PM primes annuelles | Rente viagère au terme |
|---|---:|---:|---:|---:|---:|
| i = 2 % | +44,3 % | +21,8 % | +33,4 % | +15,1 % | −23,3 % |
| i = 3 % | +19,9 % | +10,4 % | +15,3 % | +7,3 % | −11,9 % |
| i = 5 % | −16,2 % | −9,4 % | −12,8 % | −6,8 % | +12,4 % |
| qx × 0,8 (toutes tables) | −1,5 % | −2,1 % | −1,2 % | −0,7 % | −2,8 % |
| qx × 1,2 (toutes tables) | +1,4 % | +2,1 % | +1,2 % | +0,7 % | +2,5 % |
| TD 99 pour toutes les garanties (ancien repli) | −4,0 % | −4,0 % | −3,6 % | −2,7 % | +43,3 % |
| γ = 1 % | 0 | 0 | 0 | 0 | −1,0 % |
| γ = 3 % | 0 | 0 | 0 | 0 | −2,9 % |

![Sensibilité de la prime annuelle](../reports/figures/sensi_prime_annuelle.png)

**Barème de la rente certaine** (rente annuelle pour 1 000 DT de capital
converti au terme) : 216,0 DT sur 5 ans, 118,6 DT sur 10 ans, 86,5 DT sur
15 ans, 70,8 DT sur 20 ans.

**Ce qu'il faut retenir.**

1. **Le taux technique domine.** La mixte est d'abord un produit d'épargne :
   passer de 4 % à 2 % augmente la prime unique de 44 %. C'est le paramètre à
   faire valider en priorité.
2. **Un choc de mortalité pèse peu sur les primes et les provisions.** Les
   garanties décès et vie se compensent en grande partie : ±20 % sur les qx
   donne au plus 2,1 % d'écart. La compensation est moins forte qu'avec une
   table unique, car la TV 99, moins mortelle, donne plus de poids à la
   garantie vie.
3. **Le choix des tables compte pourtant.** Avec la TD 99 pour toutes les
   garanties (le repli utilisé avant d'avoir la TV 99), les primes seraient
   inférieures d'environ 4 % et les PM de 2,7 à 3,6 %.
4. **Les rentes viagères dépendent fortement de la table.** Avec la TD 99 à la
   place de la TGEN 99, elles seraient 43 % plus élevées : la table par
   génération intègre la baisse future de la mortalité.

## 9. Limites et suites

| Limite | Effet | Suite |
|---|---|---|
| TV 99 et TGEN 99 extraites d'un recueil (`Tables-Moments-2022.xls`), et non d'une source officielle | Primes et PM : environ 4 % ; rentes : 43 % (§8) | Vérifier les tables au JORT ou auprès du CGA |
| Taux technique non confirmé | Hypothèse la plus influente (§8) | Faire valider par l'enseignant ou la réglementation (CGA) |
| γ et d non définis | Rentes seulement | Paramètres de `config.py` |
| Interpolation linéaire au 31/12 | Écart du second ordre par rapport à une projection mensuelle exacte | Convention d'inventaire usuelle, documentée |
| Mode de paiement inconnu | Deux jeux de résultats par police | Ajouter la colonne dans la base si elle existe |
| Pas de rachats ni de mortalité d'expérience | Hors périmètre de la note | Avec des données d'expérience : modéliser les rachats et ajuster la mortalité (piste data science) |

Aucun modèle d'apprentissage automatique n'a été utilisé. Le calcul est
déterministe et réglementé, et il n'existe pas de variable à prédire. Les
méthodes de data science ont servi au contrôle des données, à la
vectorisation, aux tests et aux analyses de sensibilité.

---

## 10. Annexes

### A. Dictionnaire des fichiers de résultats

`outputs/livrable_mixte_20141231.csv` reprend, pour chaque police, les seules
grandeurs demandées par la note, arrondies au centime : ID ; primes uniques et
annuelles pure, d'inventaire et commerciale ; PM, valeur de rachat (deux modes)
et capital réduit (primes annuelles) au 31/12/2014. Les intitulés sont en clair.
Le fichier complet ci-dessous donne le détail.

`outputs/resultats_mixte_20141231.csv` : séparateur « ; », virgule décimale,
UTF-8, une ligne par police (32 800 lignes, 32 colonnes). Montants en DT.

| Colonne | Description |
|---|---|
| `id`, `profil_id` | Identifiant de la police ; numéro du profil (polices identiques hors ID) |
| `date_effet`, `date_fin`, `date_naissance`, `capital` | Données d'origine |
| `x`, `n`, `k`, `t` | Âge à l'effet, durée, années écoulées, fraction d'année (§3.3) |
| `age_eval`, `duree_restante` | x + k et n − k |
| `statut` | `en_cours` / `echu` / `non_commence` au 31/12/2014 |
| `PU_pure`, `PU_inventaire`, `PU_commerciale` | Primes uniques (§7.1–7.3) |
| `PA_pure`, `PA_inventaire`, `PA_commerciale` | Primes annuelles (§7.4–7.6) |
| `PM_PU`, `PM_PA` | PM au 31/12/2014, prime unique / primes annuelles (§4.4) |
| `FRA` | Taux de frais de rachat |
| `VR_PU`, `VR_PA` | Valeurs de rachat (§4.5) |
| `Capital_reduit_PA` | Capital réduit, contrats à primes annuelles (§4.6) |
| `Rente_viagere_terme`, `Rente_certaine_terme` | Rentes annuelles en cas de conversion au terme (§4.7) |
| `PM_rente_viagere`, `PM_rente_certaine` | PM des rentes en service : vides, aucun contrat échu |
| `taux_technique`, `tables`, `provisoire` | Traçabilité du scénario de calcul |

### B. Police type (ID 4)

Assuré de 32 ans à l'effet (01/11/2000), né en 1968, contrat de 20 ans,
K = 100 000 DT, k = 14, t = 0,164.

| Grandeur | Valeur (DT) |
|---|---:|
| Prime unique pure / inventaire / commerciale | 47 653,33 / 48 347,58 / 57 454,04 |
| Prime annuelle pure / inventaire / commerciale | 3 432,01 / 3 482,01 / 4 137,86 |
| PM au 31/12/2014 : prime unique / primes annuelles | 80 989,48 / 65 578,15 |
| Valeur de rachat (FRA = 0, car k ≥ 10) | 80 989,48 / 65 578,15 |
| Capital réduit (primes annuelles) | 68 825,52 |
| Rente viagère (TGEN 99, génération 1968) / certaine sur 10 ans, au terme | 5 063,84 / 11 854,90 |

Ces valeurs sont recalculées pas à pas dans `outputs/verification_profil_4.xlsx`.

### C. Reproduction

```bash
cd Projet02
pip install numpy pandas pyarrow matplotlib openpyxl pytest
PYTHONPATH=src python -m mixte        # chaîne complète (données, calcul, validation)
python -m pytest                      # 52 tests
```

Pour changer une hypothèse, modifier `src/mixte/config.py`. Les tables sont
dans `data/tables/` : `âge;lx` pour TD 99 et TV 99 ; pour TGEN 99, une ligne
par âge et une colonne lx par génération (`age;1887;…;1993`).
