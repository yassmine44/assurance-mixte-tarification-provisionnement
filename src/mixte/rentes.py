"""Conversion du capital en rente (§9) et provisions des rentes en service (§10).

Le capital est converti au terme : x + n est l'âge au début de la rente (§3)
et nPM = K. Les formules du §9 sont codées pour un k quelconque ; le CSV
donne la rente obtenue au terme (H17).

La rente viagère utilise la TGEN 99, table par génération : äx+k dépend de
l'année de naissance de l'assuré (`annee_naissance`).
"""
from __future__ import annotations

import numpy as np

from .commutations import annuite_certaine
from .moteur import Moteur


def rente_viagere(m: Moteur, pm, age, annee_naissance=None) -> np.ndarray:
    """§9.1  kR_viag = kPM / ((1 + γ) äx+k), äx+k sur la table rentes."""
    a = m.a_viag_rente(age, annee_naissance)
    pm = np.asarray(pm, dtype=float)
    pm, a = np.broadcast_arrays(pm, a)
    return np.divide(pm, (1 + m.bases.gamma) * a, out=np.zeros(a.shape), where=a > 0)


def rente_certaine(m: Moteur, pm, duree) -> np.ndarray:
    """§9.2  kR_cert = kPM / ((1 + γ) ä(d+n−k)) ; `duree` = d + n − k."""
    a = annuite_certaine(duree, m.bases.taux_technique)
    pm = np.asarray(pm, dtype=float)
    return np.divide(pm, (1 + m.bases.gamma) * a, out=np.zeros_like(pm), where=a > 0)


def pm_rente_viagere(m: Moteur, rente, age, annee_naissance=None) -> np.ndarray:
    """§10.1  kPM = R_viag · äx+k."""
    return np.asarray(rente, dtype=float) * m.a_viag_rente(age, annee_naissance)


def pm_rente_certaine(m: Moteur, rente, restant) -> np.ndarray:
    """§10.2  kPM = R_cert · ä(d−k+n) ; `restant` = d − k + n annuités restantes."""
    return np.asarray(rente, dtype=float) * annuite_certaine(restant, m.bases.taux_technique)


def rentes_au_terme(m: Moteur, x, n, K, annee_naissance=None) -> dict[str, np.ndarray]:
    """Rentes annuelles obtenues en convertissant K au terme (k = n, nPM = K)."""
    x, n, K = (np.asarray(v, dtype=float) for v in (x, n, K))
    d = m.bases.duree_rente_certaine
    return {
        "Rente_viagere_terme": rente_viagere(m, K, x + n, annee_naissance),
        "Rente_certaine_terme": rente_certaine(m, K, np.full_like(x, d)),
    }
