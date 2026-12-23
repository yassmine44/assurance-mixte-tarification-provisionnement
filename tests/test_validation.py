"""Tests de la Phase 3 : chocs de table, invariants du portefeuille, sensibilités."""
from dataclasses import replace

import numpy as np
import pytest

from mixte.config import CONFIG
from mixte.data import charger_portefeuille
from mixte.moteur import Moteur
from mixte.pipeline import calculer_par_profil
from mixte.tables import charger_table, charger_tables
from mixte.validation import invariants


@pytest.fixture(scope="module")
def portefeuille():
    return charger_portefeuille()


def test_choc_unitaire_identique():
    td = charger_table("TD99.csv")
    assert td.choquee(1.0) is td


def test_choc_multiplie_les_qx():
    td = charger_table("TD99.csv")
    ch = td.choquee(0.8)
    qx = 1 - td.lx[41] / td.lx[40]
    qx_ch = 1 - ch.lx[41] / ch.lx[40]
    assert qx_ch == pytest.approx(0.8 * qx)
    assert ch.lx[0] == td.lx[0]
    assert np.all(np.diff(ch.lx) <= 0)


def test_invariants_portefeuille(portefeuille):
    inv = invariants(calculer_par_profil(portefeuille, Moteur.par_defaut()))
    assert (inv["Statut"] == "OK").all(), inv[inv["Statut"] != "OK"]


def test_mixte_peu_sensible_a_la_mortalite(portefeuille):
    """Décès et vie d'un même K se compensent : ±20 % sur qx -> moins de 3 % sur les primes.

    Le seuil était de 2 % quand la TD99 servait aussi pour la vie : la compensation
    était alors presque parfaite. Avec la TV99, moins mortelle, la partie vie pèse
    davantage et l'effet monte à environ 2,1 %.
    """
    tables = charger_tables()
    base = calculer_par_profil(portefeuille, Moteur(tables))["PA_commerciale"].sum()
    for f in (0.8, 1.2):
        choc = calculer_par_profil(portefeuille, Moteur(tables.choquees(f)))["PA_commerciale"].sum()
        assert abs(choc / base - 1) < 0.03


def test_prime_decroit_avec_le_taux(portefeuille):
    tables = charger_tables()
    totaux = [calculer_par_profil(portefeuille,
                                  Moteur(tables, replace(CONFIG.bases, taux_technique=i)))
              ["PU_commerciale"].sum() for i in (0.02, 0.03, 0.04, 0.05)]
    assert all(a > b for a, b in zip(totaux, totaux[1:]))
