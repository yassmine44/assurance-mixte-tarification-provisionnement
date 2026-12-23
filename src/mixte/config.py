"""Paramètres du projet : chemins, bases techniques et hypothèses.

Toute valeur qui n'est pas fixée par la note technique (Projet 2-Mixte.pdf)
est marquée « À CONFIRMER » et renvoie au registre docs/hypotheses.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
TABLES_DIR = DATA_DIR / "tables"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

RAW_ZIP = ROOT / "Base Mixte.zip"
RAW_CSV = RAW_DIR / "Mixte.csv"


@dataclass(frozen=True)
class BasesTechniques:
    """Bases techniques de la note (§4). Les taux sont des décimaux."""

    taux_technique: float = 0.04        # i — « selon législation » : scénario central (H03)
    beta: float = 0.0005                # chargement de gestion β = 0,05 %
    alpha: float = 0.15                 # chargement d'acquisition α = 15 %
    fep: float = 0.01                   # frais d'encaissement des primes FEP = 1 %
    fre: float = 0.15                   # frais de réduction FRE = 15 %
    gamma: float = 0.0                  # γ non défini par la note : 0 au central (H06)
    duree_rente_certaine: int = 10      # d : choix de l'assuré, 10 ans au central (H07)

    def fra(self, k: int | float) -> float:
        """Frais de rachat FRA = 0,05 − 0,005 · min(k, 10) (§4)."""
        return 0.05 - 0.005 * min(k, 10)


@dataclass(frozen=True)
class Config:
    date_evaluation: date = date(2014, 12, 31)
    bases: BasesTechniques = field(default_factory=BasesTechniques)
    # Fichiers des tables (une colonne âge, une colonne lx, séparateur « ; »).
    # Table unique, sans distinction de sexe (H18).
    table_deces: str = "TD99.csv"       # garantie décès Cx, Mx et annuité ä(n)x des primes et des frais (H09)
    table_vie: str = "TV99.csv"         # garantie vie Dx+n (H01)
    table_rentes: str = "TGEN99.csv"    # rentes viagères, table par génération (H02)
    table_repli: str = "TD99.csv"       # si une table manque ; résultats marqués « provisoire »
    # Contrôles de cohérence des données
    age_min_souscription: int = 18
    age_max_souscription: int = 70


CONFIG = Config()

# Scénarios de sensibilité (Phase 3)
SENSI_TAUX = (0.02, 0.03, 0.04, 0.05)
SENSI_MORTALITE = (0.8, 1.0, 1.2)        # multiplicateur des taux de décès qx
SENSI_GAMMA = (0.0, 0.01, 0.03)
SENSI_DUREE_RENTE = (5, 10, 15, 20)

OUTPUTS_DIR = ROOT / "outputs"
