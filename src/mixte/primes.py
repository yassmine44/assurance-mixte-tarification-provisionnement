"""Primes uniques et annuelles : pure, d'inventaire, commerciale (§7)."""
from __future__ import annotations

import numpy as np

from .moteur import Moteur


def primes(m: Moteur, x, n, K) -> dict[str, np.ndarray]:
    """Les six primes du §7 pour des polices (x, n, K) vectorisées.

    §7.1  PU pure  = K [ (Mx − Mx+n)/Dx + Dx+n/Dx ]
    §7.2  PU inv   = K [ ... + β ä(n)x ]
    §7.3  PU com   = PU inv / ((1 − α)(1 − FEP))
    §7.4  PA pure  = PU pure / ä(n)x
    §7.5  PA inv   = PU inv  / ä(n)x
    §7.6  PA com   = PA inv / ((1 − α)(1 − FEP))
    """
    x, n, K = (np.asarray(v, dtype=float) for v in (x, n, K))
    b = m.bases
    chargement = (1.0 - b.alpha) * (1.0 - b.fep)
    pu_pure = K * m.tarif_pur(x, n)
    pu_inv = K * m.tarif_unitaire(x, n)
    a = m.annuite_primes(x, n)
    pa_pure = np.divide(pu_pure, a, out=np.full_like(a, np.nan), where=a > 0)
    pa_inv = np.divide(pu_inv, a, out=np.full_like(a, np.nan), where=a > 0)
    return {
        "PU_pure": pu_pure,
        "PU_inventaire": pu_inv,
        "PU_commerciale": pu_inv / chargement,
        "PA_pure": pa_pure,
        "PA_inventaire": pa_inv,
        "PA_commerciale": pa_inv / chargement,
    }
