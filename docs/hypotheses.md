# Registre des hypothèses — Projet 2 (assurance Mixte, compagnie INFINI)

Ce registre liste chaque point que la note technique (`Projet 2-Mixte.pdf`) ne
tranche pas, la décision retenue et sa justification. Chaque paramètre se
trouve dans `src/mixte/config.py` : changer une hypothèse ne demande pas de
toucher au code de calcul.

**Statuts :** ✅ décidé · ⚠️ à confirmer (une valeur provisoire est utilisée) ·
⛔ bloquant (il faut une donnée externe).

## Contexte réglementaire

Le produit est tunisien. Les tables réglementaires d'assurance vie datent de
1999 : TD 99 (aussi appelée TM 99), TV 99, et une table de génération appelée
TGN 99 dans certaines sources et TGEN 99 dans la note. TV 99 et TGEN 99 ont été
extraites du recueil `Tables-Moments-2022.xls` (dépôt d'un autre groupe sur le
même projet), dont la TD 99 est identique, âge par âge, à celle fournie. D'après des sources
secondaires, elles sont fixées par l'arrêté du ministre des finances du
27/02/2001, modifié le 5/01/2009. À vérifier au JORT ou auprès du CGA.

## Tables et paramètres

| # | Sujet | Décision | Statut |
|---|---|---|---|
| H01 | **Table TV 99** (garantie en cas de vie : Dx+n) | **Utilisée** : `data/tables/TV99.csv`, extraite de la feuille « Tables » de `Tables-Moments-2022.xls`. Avant, la TD 99 la remplaçait (résultats provisoires) ; ce repli sous-estimait les primes d'environ 4 % et les PM de 2,7 à 3,6 %. Si le fichier manque, le moteur se replie encore sur la TD 99 et marque `provisoire = True`. Reste à vérifier la table contre une source officielle. | ✅ |
| H02 | **Table TGEN 99** (rentes viagères) | **Utilisée** : `data/tables/TGEN99.csv`, extraite de la feuille « TGEN99 » du même classeur. C'est une table par génération (1887–1993) : la rente d'un assuré utilise la loi de son année de naissance (`annee_naissance`). Les lx ne sont donnés qu'à partir de l'âge atteint en 1993 ; le moteur refuse un âge inférieur (jamais le cas ici : rentes à 46 ans et plus, générations 1950–1984). Contrôle : les annuités calculées égalent celles de la feuille « F » du classeur. Effet : rentes viagères 30 % plus basses qu'avec la TD 99. | ✅ |
| H03 | **Taux technique i** « selon législation » | **4 % au central.** C'est cohérent avec le Projet 1 du même auteur, et cela se situe au milieu des taux observés sur un portefeuille vie tunisien réel (3,14 % à 5,55 %). Sensibilité prévue : 2 %, 3 %, 4 % et 5 %. La mixte est un produit d'épargne : c'est le paramètre qui pèse le plus. | ⚠️ |
| H06 | **γ**, chargement des rentes (§9), non défini | **γ = 0 au central** : on n'invente pas un chargement que la note ne définit pas. Sensibilité prévue à 1 % et 3 %. | ✅ |
| H07 | **d**, durée de la rente certaine (§9), non définie | **d = 10 ans au central.** C'est un choix de l'assuré, pas une hypothèse technique : le rapport donnera un barème pour d = 5, 10, 15 et 20 ans. | ✅ |
| H18 | **Sexe** | La note n'en parle pas et la base ne le contient pas : **table unique** pour tous, sans rien déduire d'autres variables. | ✅ |
| H09 | **Table utilisée pour chaque terme** | Partie décès (Cx, Mx et le Dx qui les divise) : TD 99. Partie vie (Dx+n/Dx) : TV 99. Annuité ä(n)x, pour les primes et pour les frais : TD 99. Rente viagère äx+k : TGEN 99, génération de l'assuré. **Justification.** (1) **Cohérence avec la note** : elle écrit le même symbole äx(n) pour les frais de gestion (§7.2) et pour la division de la prime (§7.4–7.5). Une seule table pour les deux garantit PA inventaire − PA pure = β·K exactement (invariant vérifié sur les 32 800 polices). (2) **Prudence pour la tarification** : la TD 99 donne une annuité plus faible, donc une prime annuelle plus élevée (+1,3 % par rapport à la TV 99) et une PM en primes annuelles plus élevée (+0,15 %). (3) **Limite** : pour le seul terme de frais β·ä, la TD 99 n'est pas la plus prudente : elle abaisse la PM en prime unique de 0,013 %. C'est donc un choix de **convention**, pas de prudence ; son effet est négligeable. | ⚠️ |

## Données et dates

| # | Sujet | Décision | Statut |
|---|---|---|---|
| H04 | **Âge x** | Âge le plus proche, selon la règle du Projet 1 (40 ans et 5 mois → 40 ; 40 ans et 6 mois → 41). Dans cette base, la naissance tombe toujours le même jour et le même mois que l'effet : x est donc exact et la règle ne change rien. | ✅ |
| H13 | **Profils répétés** | La base contient 82 contrats distincts, chacun répété 400 fois avec des ID différents. Chaque ID est gardé comme une police à part entière, sans dédoublonnage. | ✅ |
| H14 | Contrats souscrits avant 2009 (date d'application de l'arrêté) | Une seule base technique pour tout le portefeuille, comme le demande la note. | ✅ |

## Primes

| # | Sujet | Décision | Statut |
|---|---|---|---|
| H10 | **Périodicité des primes annuelles** | Payées d'avance à chaque anniversaire, pendant les n années (§5). | ✅ |
| H11 | **Mode de paiement inconnu** (la base ne dit pas si la prime est unique ou annuelle) | Les deux modes sont calculés pour **chaque** police : primes, PM, rachat et réduction. | ✅ |

## Provisions et sorties

| # | Sujet | Décision | Statut |
|---|---|---|---|
| H05 | **PM au 31/12/2014, entre deux anniversaires** (les formules du §8 ne valent qu'aux anniversaires) | Interpolation linéaire en t, la fraction de l'année de contrat écoulée. Prime unique : (1−t)·kPM + t·(k+1)PM. Prime annuelle : (1−t)·(kPM + P_Ann^Inv) + t·(k+1)PM ; la prime encaissée à l'anniversaire k est incluse. | ✅ |
| H08 | **Contrats échus au 31/12/2014** (en service de rente, §10) | Aucun dans la base : les 32 800 polices sont en cours. Les formules du §10 seront codées et testées sur des cas fictifs. | ✅ |
| H12 | **Rachat et réduction au 31/12/2014** | Calculés à partir de la PM interpolée (H05). FRA utilise k, le nombre d'années **entières** écoulées. La réduction ne concerne que les contrats à **prime annuelle** : un contrat à prime unique est déjà libéré, sa valeur de réduction est donc sans objet. | ⚠️ |
| H16 | **Réduction entre deux anniversaires** | Le tarif unitaire d'inventaire (dénominateur du §12) est interpolé entre k et k+1, comme la PM (H05). | ✅ |
| H17 | **Rente du §9 dans le CSV** | On donne la rente obtenue en convertissant le capital **au terme** : x + n est l'âge au début de la rente (§3) et nPM = K. Les formules du §9 pour un k quelconque sont codées et testées. | ✅ |
| H15 | Base de la PM | PM d'inventaire, avec β inclus et sans zillmérisation, comme dans le §8. | ✅ |

## Questions à poser à l'enseignant

1. Les tables **TV 99** et **TGEN 99** de `Tables-Moments-2022.xls` sont-elles les bonnes ? (H01, H02)
2. Le taux technique de **4 %** convient-il ? (H03)
3. Que signifie **γ** ? Quelle valeur pour **d** ? (H06, H07)
4. Quelle table pour l'annuité des primes ? (H09)

Chaque réponse se reporte en changeant un paramètre de `config.py` ou en remplaçant un fichier de table. Le code de calcul ne change pas.
