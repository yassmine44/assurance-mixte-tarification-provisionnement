# Projet 2 — Assurance Mixte (compagnie INFINI)

Tarification, provisionnement au 31/12/2014, rachat, réduction et conversion
en rentes, pour chaque police du portefeuille. Source : `Projet 2-Mixte.pdf`.

## Lancer

```bash
pip install -e .[dev]                         # ou : pip install numpy pandas pyarrow matplotlib pytest
PYTHONPATH=src python -m mixte.rapport_donnees   # Phase 1 : qualité des données
PYTHONPATH=src python -m mixte.pipeline          # Phase 2 : calcul et CSV
PYTHONPATH=src python -m mixte.validation        # Phase 3 : invariants + sensibilités
PYTHONPATH=src python -m mixte.verification_excel 4   # classeur de recalcul d'une police
python -m pytest                                 # tests
```

## Structure

```
Base Mixte.zip, TD99.csv     données fournies (non modifiées)
data/raw/                    Mixte.csv extrait de l'archive
data/tables/                 tables de mortalité TD99, TV99, TGEN99 (par génération)
                             + Tables-Moments-2022.xls, source de TV99 et TGEN99
data/processed/              portefeuille typé et enrichi (parquet)
docs/hypotheses.md           registre des hypothèses (Phase 0)
reports/                     rapport qualité + figures
src/mixte/
  config.py                  paramètres et bases techniques
  tables.py                  chargement et contrôle des tables
  data.py                    chargement, typage, variables x, n, k, t, statut
  quality.py                 contrôles qualité QC01–QC12
  rapport_donnees.py         génération du rapport de la Phase 1
  commutations.py            Dx, Cx, Mx, Nx, annuités (§6)
  moteur.py                  tables par garantie + bases d'un scénario
  primes.py                  primes uniques et annuelles (§7)
  provisions.py              PM aux anniversaires et au 31/12 (§8, H05)
  sorties.py                 rachat (§11) et réduction (§12)
  rentes.py                  conversion en rentes et PM des rentes (§9, §10)
  pipeline.py                calcul par profil + export CSV
  sensibilites.py            scénarios taux, mortalité, table vie, γ, barème d
  validation.py              contrôles de cohérence + rapport de validation
  verification_excel.py      recalcul d'une police par formules Excel
outputs/                     résultats, synthèse, sensibilités, classeurs de vérification
tests/                       tests pytest
```

Le fichier à rendre est `outputs/livrable_mixte_20141231.csv` : une ligne par
police, les seules grandeurs demandées par la note (primes, PM, rachat,
réduction), au centime. `outputs/resultats_mixte_20141231.csv` donne le détail
complet (variables de calcul, rentes, traçabilité).

Les CSV utilisent « ; » comme séparateur et « , » comme décimale, pour Excel en
français. La colonne `provisoire` vaut False : les trois tables de la note sont
présentes (TV99 et TGEN99 extraites de `Tables-Moments-2022.xls`). Elle passerait
à True si un fichier de table manquait (repli sur la TD99).

## Avancement

- [x] Phase 0 — cadrage et registre des hypothèses
- [x] Phase 1 — données : chargement, contrôle qualité, description
- [x] Phase 2 — moteur actuariel (commutations, primes, PM, rentes, sorties)
- [x] Phase 3 — validation (propriétés actuarielles, recalcul Excel, sensibilités) : `reports/validation.md`
- [x] Phase 4 — CSV final et note technique : `docs/note_technique.md`

Commande unique pour toute la chaîne : `PYTHONPATH=src python -m mixte`.
