"""Tables de mortalité : chargement et contrôle.

Format attendu (celui de TD99.csv fourni) : deux colonnes sans en-tête,
« âge;lx », âges entiers consécutifs à partir de 0.
Table par génération (TGEN99.csv) : en-tête « age;1887;…;1993 », une ligne par
âge, une colonne lx par année de naissance.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CONFIG, TABLES_DIR


class TableError(ValueError):
    """Table absente ou incohérente."""


@dataclass(frozen=True)
class TableMortalite:
    nom: str
    lx: np.ndarray  # lx[x] pour x = 0..ω

    @property
    def omega(self) -> int:
        """Premier âge où lx = 0 (âge limite ω de la note), sinon le dernier âge."""
        zeros = np.flatnonzero(self.lx == 0)
        return int(zeros[0]) if zeros.size else len(self.lx) - 1

    def choquee(self, facteur: float) -> "TableMortalite":
        """Même table avec les qx multipliés par `facteur` (plafonnés à 1)."""
        if facteur == 1.0:
            return self
        lx = self.lx
        suiv = np.append(lx[1:], 0.0)
        qx = np.divide(lx - suiv, lx, out=np.ones_like(lx), where=lx > 0)
        qx = np.minimum(qx * facteur, 1.0)
        nouveau = lx[0] * np.concatenate(([1.0], np.cumprod(1.0 - qx)[:-1]))
        return TableMortalite(nom=f"{self.nom}×{facteur:g}", lx=nouveau)

    def l(self, age: np.ndarray | int) -> np.ndarray:
        """lx vectorisé ; 0 au-delà de la table."""
        age = np.asarray(age)
        out = np.zeros(age.shape, dtype=float)
        ok = (age >= 0) & (age < len(self.lx))
        out[ok] = self.lx[age[ok]]
        return out


def controler_table(nom: str, ages: np.ndarray, lx: np.ndarray) -> list[str]:
    """Liste des anomalies d'une table (vide si elle est cohérente)."""
    erreurs = []
    if ages.size == 0:
        return [f"{nom} : table vide"]
    if ages[0] != 0 or not np.array_equal(ages, np.arange(ages.size)):
        erreurs.append(f"{nom} : les âges doivent être consécutifs à partir de 0")
    if lx[0] <= 0:
        erreurs.append(f"{nom} : l0 doit être strictement positif")
    if np.any(lx < 0):
        erreurs.append(f"{nom} : lx négatif")
    if np.any(np.diff(lx) > 0):
        erreurs.append(f"{nom} : lx doit être décroissant")
    return erreurs


def charger_table(fichier: str | Path, nom: str | None = None) -> TableMortalite:
    chemin = Path(fichier)
    if not chemin.is_absolute():
        chemin = TABLES_DIR / chemin
    nom = nom or chemin.stem
    if not chemin.exists():
        raise TableError(
            f"Table {nom} introuvable ({chemin}). Déposez-la dans {TABLES_DIR} "
            "au format « âge;lx » (voir docs/hypotheses.md)."
        )
    df = pd.read_csv(chemin, sep=";", header=None, names=["age", "lx"])
    ages = df["age"].to_numpy(dtype=int)
    lx = df["lx"].to_numpy(dtype=float)
    erreurs = controler_table(nom, ages, lx)
    if erreurs:
        raise TableError("; ".join(erreurs))
    return TableMortalite(nom=nom, lx=lx)


@dataclass(frozen=True)
class TableGeneration:
    """Table prospective : une loi lx par année de naissance (TGEN 99).

    `lx[age, j]` est la loi de la génération `generations[j]`. La table source ne
    donne lx qu'à partir de l'âge atteint en 1993 (`premier_age`). En dessous, lx
    est prolongé par sa première valeur connue. Ce prolongement ne sert jamais :
    le moteur refuse un âge inférieur à `premier_age` (voir `pour_generation`).
    """

    nom: str
    generations: np.ndarray   # années de naissance
    lx: np.ndarray            # (âges, générations)
    premier_age: np.ndarray   # premier âge observé de chaque génération

    def colonne(self, annee: int) -> int:
        j = np.flatnonzero(self.generations == int(annee))
        if j.size == 0:
            raise TableError(f"{self.nom} : génération {annee} absente "
                             f"({self.generations[0]}–{self.generations[-1]})")
        return int(j[0])

    def pour_generation(self, annee: int) -> TableMortalite:
        return TableMortalite(nom=f"{self.nom} {int(annee)}",
                              lx=self.lx[:, self.colonne(annee)].copy())

    def choquee(self, facteur: float) -> "TableGeneration":
        """Mêmes qx multipliés par `facteur` pour chaque génération."""
        if facteur == 1.0:
            return self
        cols = [TableMortalite("", self.lx[:, j]).choquee(facteur).lx
                for j in range(self.generations.size)]
        return TableGeneration(f"{self.nom}×{facteur:g}", self.generations,
                               np.column_stack(cols), self.premier_age)


def charger_table_generation(fichier: str | Path, nom: str | None = None) -> TableGeneration:
    """Format « age;1887;1888;… » : une ligne par âge, une colonne lx par génération."""
    chemin = Path(fichier)
    if not chemin.is_absolute():
        chemin = TABLES_DIR / chemin
    nom = nom or chemin.stem
    if not chemin.exists():
        raise TableError(f"Table {nom} introuvable ({chemin}).")
    df = pd.read_csv(chemin, sep=";", index_col=0)
    ages = df.index.to_numpy(dtype=int)
    brut = df.to_numpy(dtype=float)
    generations = df.columns.astype(int).to_numpy()
    lx = brut.copy()
    premier = np.zeros(generations.size, dtype=int)
    erreurs = []
    for j, g in enumerate(generations):
        nz = np.flatnonzero(brut[:, j] > 0)
        if nz.size == 0:
            erreurs.append(f"{nom} {g} : colonne vide")
            continue
        premier[j] = nz[0]
        lx[: nz[0], j] = brut[nz[0], j]      # prolongement sous le premier âge observé
        erreurs += [e for e in controler_table(f"{nom} {g}", ages, lx[:, j])
                    if "l0" not in e]
    if erreurs:
        raise TableError("; ".join(erreurs))
    return TableGeneration(nom, generations, lx, premier)


@dataclass(frozen=True)
class TablesProjet:
    """Les trois tables de la note, avec leur provenance."""

    deces: TableMortalite
    vie: TableMortalite
    rentes: TableMortalite | TableGeneration
    provisoire: bool  # True si une table de repli remplace une table manquante

    def choquees(self, facteur: float) -> "TablesProjet":
        return TablesProjet(self.deces.choquee(facteur), self.vie.choquee(facteur),
                            self.rentes.choquee(facteur), self.provisoire)


def charger_tables(config=CONFIG) -> TablesProjet:
    """TD99 obligatoire ; TV99 et TGEN99 remplacées par la table de repli si absentes (H01, H02).

    Seule l'absence du fichier déclenche le repli : une table présente mais
    incohérente lève TableError.
    """
    deces = charger_table(config.table_deces, "TD99")
    provisoire = False
    autres = []
    for fichier, nom, charger in ((config.table_vie, "TV99", charger_table),
                                  (config.table_rentes, "TGEN99", charger_table_generation)):
        if (TABLES_DIR / fichier).exists():
            autres.append(charger(fichier, nom))
        else:
            repli = charger_table(config.table_repli)
            autres.append(TableMortalite(nom=f"{repli.nom} (repli pour {nom})", lx=repli.lx))
            provisoire = True
    return TablesProjet(deces, autres[0], autres[1], provisoire)


def tables_disponibles(config=CONFIG) -> dict[str, bool]:
    """Présence des fichiers de tables attendus par la configuration."""
    return {f: (TABLES_DIR / f).exists()
            for f in (config.table_deces, config.table_vie, config.table_rentes)}
