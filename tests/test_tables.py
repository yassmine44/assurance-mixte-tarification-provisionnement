"""Tests des tables TV99 et TGEN99 (extraites de Tables-Moments-2022.xls)."""
import numpy as np
import pytest

from mixte.config import CONFIG
from mixte.moteur import Moteur
from mixte.rentes import pm_rente_viagere, rente_viagere
from mixte.tables import (TableError, TableGeneration, TablesProjet, charger_table,
                          charger_table_generation, charger_tables)


@pytest.fixture(scope="module")
def tables():
    return charger_tables()


@pytest.fixture(scope="module")
def m(tables):
    return Moteur(tables)


def test_tables_reelles_chargees(tables):
    assert tables.vie.nom == "TV99"
    assert isinstance(tables.rentes, TableGeneration)
    assert not tables.provisoire


def test_tv99_moins_mortelle_que_td99(tables):
    """Une table vie donne plus de survivants qu'une table décès aux âges adultes."""
    ages = np.arange(30, 90)
    assert np.all(tables.vie.lx[ages] >= tables.deces.lx[ages])


def test_tgen99_structure():
    t = charger_table_generation("TGEN99.csv")
    assert t.generations[0] == 1887 and t.generations[-1] == 1993
    # lx observé à partir de l'âge atteint en 1993
    assert t.premier_age[t.colonne(1950)] == 1993 - 1950
    assert t.premier_age[t.colonne(1993)] == 0
    assert np.all(np.diff(t.lx, axis=0) <= 0)


# Annuités äx (payables d'avance, i = 4 %) de la feuille « F » du classeur
# Tables-Moments-2022.xls, calculées sur la TGEN99 : contrôle indépendant.
@pytest.mark.parametrize("generation, age, attendu", [
    (1950, 64, 15.8506), (1960, 65, 15.9640), (1970, 60, 17.9014), (1993, 0, 24.9656),
])
def test_annuite_tgen99_egale_feuille_F(m, generation, age, attendu):
    assert CONFIG.bases.taux_technique == 0.04
    assert m.a_viag_rente(age, generation) == pytest.approx(attendu, abs=1e-4)


def test_annuite_vectorisee_par_generation(m):
    ages = np.array([64.0, 65.0, 64.0])
    gens = np.array([1950, 1960, 1950])
    a = m.a_viag_rente(ages, gens)
    assert a[0] == pytest.approx(m.a_viag_rente(64.0, 1950))
    assert a[1] == pytest.approx(m.a_viag_rente(65.0, 1960))
    assert a[0] == a[2]


def test_generation_plus_jeune_vit_plus_longtemps(m):
    """Table prospective : au même âge, une génération plus récente a une annuité plus forte."""
    assert m.a_viag_rente(65.0, 1970) > m.a_viag_rente(65.0, 1950)


def test_rente_equivalence_tgen(m):
    r = rente_viagere(m, 100_000.0, 64.0, 1950)
    assert pm_rente_viagere(m, r, 64.0, 1950) == pytest.approx(100_000.0)


def test_generation_obligatoire(m):
    with pytest.raises(ValueError, match="génération"):
        m.a_viag_rente(64.0)


def test_age_avant_premier_age_observe_refuse(m):
    with pytest.raises(TableError, match="1950"):
        m.a_viag_rente(30.0, 1950)


def test_generation_absente_refusee(m):
    with pytest.raises(TableError, match="2000"):
        m.a_viag_rente(65.0, 2000)


def test_choc_tgen99(tables):
    ch = tables.rentes.choquee(0.8)
    j = tables.rentes.colonne(1950)
    q = 1 - tables.rentes.lx[71, j] / tables.rentes.lx[70, j]
    q_ch = 1 - ch.lx[71, j] / ch.lx[70, j]
    assert q_ch == pytest.approx(0.8 * q)


def test_repli_si_table_absente(tmp_path, monkeypatch):
    """Sans TV99 ni TGEN99, repli sur la TD99 et résultats provisoires."""
    from dataclasses import replace
    cfg = replace(CONFIG, table_vie="absente.csv", table_rentes="absente2.csv")
    t = charger_tables(cfg)
    assert t.provisoire and "repli" in t.vie.nom and "repli" in t.rentes.nom
