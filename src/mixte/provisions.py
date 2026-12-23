"""Provisions mathématiques (§8) aux anniversaires et à la date d'inventaire (H05)."""
from __future__ import annotations

import numpy as np

from .moteur import Moteur


def pm_prime_unique(m: Moteur, x, n, k, K) -> np.ndarray:
    """§8.1  kPM = K [ (Mx+k − Mx+n)/Dx+k + Dx+n/Dx+k + β ä(n−k)x+k ], pour 0 ≤ k ≤ n.

    En k = n la formule vaut K (capital payé au terme) ; au-delà, 0.
    """
    x, n, k, K = (np.asarray(v, dtype=float) for v in (x, n, k, K))
    pm = K * m.tarif_unitaire(x + k, n - k)
    return np.where(k <= n, pm, 0.0)


def pm_prime_annuelle(m: Moteur, x, n, k, K, pa_inv) -> np.ndarray:
    """§8.2  kPM = engagement de l'assureur − P_Ann^Inv ä(n−k)x+k.

    Valeur à l'anniversaire k, juste avant l'encaissement de la prime due en k.
    """
    x, n, k, K, pa_inv = (np.asarray(v, dtype=float) for v in (x, n, k, K, pa_inv))
    pm = pm_prime_unique(m, x, n, k, K) - pa_inv * m.annuite_primes(x + k, n - k)
    return np.where(k <= n, pm, 0.0)


def pm_inventaire(m: Moteur, x, n, k, t, K, pa_inv) -> dict[str, np.ndarray]:
    """PM à une date située à la fraction t de l'année de contrat k (H05).

    Prime unique   : (1 − t)·kPM + t·(k+1)PM
    Prime annuelle : (1 − t)·(kPM + P_Ann^Inv) + t·(k+1)PM
                     (la prime encaissée à l'anniversaire k est provisionnée)
    """
    t = np.asarray(t, dtype=float)
    k = np.asarray(k, dtype=float)
    pu_k, pu_k1 = pm_prime_unique(m, x, n, k, K), pm_prime_unique(m, x, n, k + 1, K)
    pa_k, pa_k1 = (pm_prime_annuelle(m, x, n, k, K, pa_inv),
                   pm_prime_annuelle(m, x, n, k + 1, K, pa_inv))
    en_cours = k < np.asarray(n, dtype=float)
    return {
        "PM_PU": np.where(en_cours, (1 - t) * pu_k + t * pu_k1, 0.0),
        "PM_PA": np.where(en_cours, (1 - t) * (pa_k + pa_inv) + t * pa_k1, 0.0),
    }
