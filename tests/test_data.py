from datetime import date

import numpy as np
import pandas as pd
import pytest

from mixte.data import _anciennete, age_le_plus_proche, enrichir, typer
from mixte.quality import controler, nb_bloquants
from mixte.tables import TableError, charger_table, controler_table


def _brut(lignes):
    return pd.DataFrame(lignes, columns=["ID", "Date effet", "Date fin effet",
                                         "Capital", "Date naissance"], dtype=str)


@pytest.mark.parametrize("naissance, attendu", [
    ("1970-08-01", 40),   # 40 ans et 5 mois
    ("1970-07-01", 41),   # 40 ans et 6 mois
    ("1970-06-01", 41),   # 40 ans et 7 mois
    ("1971-01-01", 40),   # 40 ans pile
])
def test_age_le_plus_proche_exemples_de_la_note(naissance, attendu):
    x = age_le_plus_proche(pd.Series(pd.to_datetime([naissance])),
                           pd.Series(pd.to_datetime(["2011-01-01"])))
    assert x.iloc[0] == attendu


def test_anciennete_entre_deux_anniversaires():
    k, t = _anciennete(pd.Timestamp("2012-07-01"), date(2014, 12, 31))
    assert k == 2
    assert t == pytest.approx(183 / 365)


def test_anciennete_le_jour_anniversaire():
    assert _anciennete(pd.Timestamp("2010-12-31"), date(2014, 12, 31)) == (4, 0.0)


def test_anciennete_29_fevrier():
    k, t = _anciennete(pd.Timestamp("2012-02-29"), date(2014, 12, 31))
    assert k == 2 and 0 < t < 1


def test_enrichir_et_statuts():
    df = enrichir(typer(_brut([
        ["1", "01/11/1995", "01/11/2015", "60000", "01/11/1950"],
        ["2", "01/01/2000", "01/01/2010", "10000", "01/01/1960"],
        ["3", "01/01/2016", "01/01/2026", "10000", "01/01/1980"],
    ])), date(2014, 12, 31))
    assert df["x"].tolist() == [45, 40, 36]
    assert df["n"].tolist() == [20, 10, 10]
    assert df["k"].tolist() == [19, 14, 0]
    assert df["statut"].tolist() == ["en_cours", "echu", "non_commence"]
    assert df["duree_entiere"].all()


def test_controles_detectent_les_anomalies():
    df = enrichir(typer(_brut([
        ["1", "01/01/2000", "01/01/2020", "10000", "01/01/1970"],   # saine
        ["1", "01/01/2000", "01/01/2020", "10000", "01/01/1970"],   # ID en double
        ["3", "31/02/2000", "01/01/2020", "10000", "01/01/1970"],   # date illisible
        ["4", "01/01/2000", "01/01/2020", "-5", "01/01/1970"],      # capital négatif
        ["5", "01/01/2000", "01/06/2020", "10000", "01/01/1970"],   # durée non entière
    ])))
    par_code = {}
    for c in controler(df, omega=106):
        par_code[c.code] = par_code.get(c.code, 0) + c.nb
    assert par_code["QC02"] == 2
    assert par_code["QC03"] == 1
    assert par_code["QC04"] == 1
    assert par_code["QC07"] >= 1
    assert nb_bloquants(controler(df, omega=106)) > 0


def test_colonne_manquante():
    with pytest.raises(ValueError, match="Colonnes manquantes"):
        typer(pd.DataFrame({"ID": ["1"]}))


def test_table_td99_fournie():
    td = charger_table("TD99.csv")
    assert td.lx[0] == 100_000
    assert td.omega == 106
    assert np.all(np.diff(td.lx) <= 0)


def test_controle_table_incoherente():
    erreurs = controler_table("T", np.array([0, 1, 2]), np.array([100.0, 101.0, 50.0]))
    assert any("décroissant" in e for e in erreurs)


def test_table_absente_message_clair():
    with pytest.raises(TableError, match="introuvable"):
        charger_table("TABLE_INEXISTANTE.csv")
