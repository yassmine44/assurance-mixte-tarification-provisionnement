"""Tests du moteur : recalcul indépendant et propriétés actuarielles."""
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from mixte.commutations import Commutations, annuite_certaine
from mixte.config import CONFIG
from mixte.data import charger_portefeuille, enrichir, typer
from mixte.moteur import Moteur
from mixte.pipeline import COLONNES_LIVRABLE, calculer, calculer_par_profil, livrable
from mixte.primes import primes
from mixte.provisions import pm_inventaire, pm_prime_annuelle, pm_prime_unique
from mixte.rentes import pm_rente_certaine, pm_rente_viagere, rentes_au_terme
from mixte.sorties import capital_reduit, frais_rachat, valeur_rachat
from mixte.tables import TablesProjet, charger_table

I = CONFIG.bases.taux_technique
BETA = CONFIG.bases.beta
X, N, K = 45, 20, 60_000.0


@pytest.fixture(scope="module")
def td():
    return charger_table("TD99.csv")


@pytest.fixture(scope="module")
def m(td):
    return Moteur(TablesProjet(td, td, td, provisoire=True))


@pytest.fixture(scope="module")
def m_mixte(td):
    """Tables différentes pour le décès et la vie : les propriétés doivent tenir."""
    return Moteur(TablesProjet(td, td.choquee(0.8), td.choquee(0.8), provisoire=True))


# --- Recalcul indépendant, par sommes directes sur lx -----------------------

def _direct(lx, x, n, i):
    v = 1 / (1 + i)
    A = sum(v ** (j + 0.5) * (lx[x + j] - lx[x + j + 1]) / lx[x] for j in range(n))
    E = v ** n * lx[x + n] / lx[x]
    a = sum(v ** j * lx[x + j] / lx[x] for j in range(n))
    return A, E, a


def test_commutations_egales_aux_sommes_directes(td):
    c = Commutations(td, I)
    A, E, a = _direct(td.lx, X, N, I)
    assert c.A_deces(X, N) == pytest.approx(A, rel=1e-12)
    assert c.E(X, N) == pytest.approx(E, rel=1e-12)
    assert c.a_temp(X, N) == pytest.approx(a, rel=1e-12)


def test_annuite_certaine():
    v = 1 / (1 + I)
    assert annuite_certaine(10, I) == pytest.approx(sum(v ** j for j in range(10)))
    assert annuite_certaine(0, I) == 0


def test_primes_recalcul_independant(m, td):
    A, E, a = _direct(td.lx, X, N, I)
    p = primes(m, X, N, K)
    assert p["PU_pure"] == pytest.approx(K * (A + E))
    assert p["PU_inventaire"] == pytest.approx(K * (A + E + BETA * a))
    assert p["PU_commerciale"] == pytest.approx(K * (A + E + BETA * a) / (0.85 * 0.99))
    assert p["PA_inventaire"] == pytest.approx(K * (A + E + BETA * a) / a)


def test_ecart_prime_annuelle_inventaire_pure_egal_beta_K(m):
    p = primes(m, X, N, K)
    assert p["PA_inventaire"] - p["PA_pure"] == pytest.approx(BETA * K)


def test_prime_annuelle_decroit_avec_la_duree(m):
    pa = primes(m, np.full(21, 40), np.arange(10, 31), np.full(21, K))["PA_inventaire"]
    assert np.all(np.diff(pa) < 0)


# --- Propriétés des provisions ----------------------------------------------

@pytest.mark.parametrize("moteur", ["m", "m_mixte"])
def test_pm_aux_bornes(moteur, request):
    mo = request.getfixturevalue(moteur)
    p = primes(mo, X, N, K)
    assert pm_prime_unique(mo, X, N, 0, K) == pytest.approx(p["PU_inventaire"])
    assert pm_prime_annuelle(mo, X, N, 0, K, p["PA_inventaire"]) == pytest.approx(0, abs=1e-6)
    assert pm_prime_unique(mo, X, N, N, K) == pytest.approx(K)
    assert pm_prime_annuelle(mo, X, N, N, K, p["PA_inventaire"]) == pytest.approx(K)


def test_recurrence_prime_unique(m):
    """kPM·Dx+k = K(Cx+k + β Dx+k) + (k+1)PM·Dx+k+1 (table unique)."""
    c = m.deces
    for k in range(N):
        g = pm_prime_unique(m, X, N, k, K) * c.D[X + k]
        d = K * (c.C[X + k] + BETA * c.D[X + k]) + pm_prime_unique(m, X, N, k + 1, K) * c.D[X + k + 1]
        assert g == pytest.approx(d, rel=1e-10)


def test_recurrence_prime_annuelle(m):
    """(kPM + P)·Dx+k = K(Cx+k + β Dx+k) + (k+1)PM·Dx+k+1."""
    c = m.deces
    pa = primes(m, X, N, K)["PA_inventaire"]
    for k in range(N):
        g = (pm_prime_annuelle(m, X, N, k, K, pa) + pa) * c.D[X + k]
        d = K * (c.C[X + k] + BETA * c.D[X + k]) + pm_prime_annuelle(m, X, N, k + 1, K, pa) * c.D[X + k + 1]
        assert g == pytest.approx(d, rel=1e-10)


def test_pm_annuelle_croissante_et_positive(m):
    pa = primes(m, X, N, K)["PA_inventaire"]
    pm = pm_prime_annuelle(m, X, N, np.arange(N + 1), K, pa)
    assert np.all(pm >= -1e-6) and np.all(np.diff(pm) > 0)


def test_interpolation(m):
    pa = primes(m, X, N, K)["PA_inventaire"]
    r0 = pm_inventaire(m, X, N, 5, 0.0, K, pa)
    assert r0["PM_PU"] == pytest.approx(pm_prime_unique(m, X, N, 5, K))
    assert r0["PM_PA"] == pytest.approx(pm_prime_annuelle(m, X, N, 5, K, pa) + pa)
    r_mi = pm_inventaire(m, X, N, 5, 0.5, K, pa)
    assert r_mi["PM_PU"] == pytest.approx(
        0.5 * (pm_prime_unique(m, X, N, 5, K) + pm_prime_unique(m, X, N, 6, K)))


# --- Sorties et rentes --------------------------------------------------------

def test_frais_rachat():
    assert frais_rachat(0) == pytest.approx(0.05)
    assert frais_rachat(4) == pytest.approx(0.03)
    assert frais_rachat(15) == pytest.approx(0.0)
    assert valeur_rachat(1000.0, 2) == pytest.approx(960.0)


def test_capital_reduit_premiere_annee(m):
    """En k = 0, t = 0 : PM = P (1re prime), réduction = (1−FRE)·K / ä(n)x."""
    pa = primes(m, X, N, K)["PA_inventaire"]
    red = capital_reduit(m, X, N, 0, 0.0, pa)
    assert red == pytest.approx(0.85 * K / m.annuite_primes(X, N))


def test_capital_reduit_au_terme_vaut_capital_net_de_frais(m):
    assert capital_reduit(m, X, N, N, 0.0, K) == pytest.approx(0.85 * K)


def test_rentes_equivalence_au_terme(m):
    """Avec γ = 0, la PM de la rente au premier versement est égale à K."""
    r = rentes_au_terme(m, X, N, K)
    assert pm_rente_viagere(m, r["Rente_viagere_terme"], X + N) == pytest.approx(K)
    d = CONFIG.bases.duree_rente_certaine
    assert pm_rente_certaine(m, r["Rente_certaine_terme"], d) == pytest.approx(K)


def test_gamma_reduit_la_rente(td):
    m0 = Moteur(TablesProjet(td, td, td, True))
    m3 = Moteur(TablesProjet(td, td, td, True), replace(CONFIG.bases, gamma=0.03))
    r0 = rentes_au_terme(m0, X, N, K)["Rente_viagere_terme"]
    r3 = rentes_au_terme(m3, X, N, K)["Rente_viagere_terme"]
    assert r3 == pytest.approx(r0 / 1.03)


def test_contrat_echu_pm_de_rente(m):
    brut = pd.DataFrame([["1", "01/01/1990", "01/01/2010", "10000", "01/01/1950"]],
                        columns=["ID", "Date effet", "Date fin effet", "Capital",
                                 "Date naissance"])
    res = calculer(enrichir(typer(brut)), m)
    assert res["statut"].iloc[0] == "echu"
    assert res["PM_PU"].iloc[0] == 0
    attendu = res["Rente_viagere_terme"].iloc[0] * m.a_viag_rente(64.0 + 0)  # x+k = 40+24
    assert res["PM_rente_viagere"].iloc[0] == pytest.approx(attendu)


# --- Pipeline -----------------------------------------------------------------

def test_calcul_par_profil_identique_au_calcul_complet(m):
    df = charger_portefeuille()
    complet = calculer(df, m)
    profil = calculer_par_profil(df, m)
    for c in ["PU_inventaire", "PA_commerciale", "PM_PU", "PM_PA", "Capital_reduit_PA"]:
        np.testing.assert_allclose(profil[c].to_numpy(), complet[c].to_numpy(), rtol=1e-12)


def test_livrable_reprend_les_resultats_au_centime(m):
    df = charger_portefeuille().head(500)
    res = calculer_par_profil(df, m)
    liv = livrable(res)
    assert list(liv.columns) == list(COLONNES_LIVRABLE.values())
    assert len(liv) == len(res) and liv["ID"].is_unique
    for code, titre in list(COLONNES_LIVRABLE.items())[1:]:
        np.testing.assert_allclose(liv[titre], res[code], atol=0.005)
