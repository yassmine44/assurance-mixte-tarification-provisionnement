"""Sorties du contrat : valeur de rachat (§11) et valeur de réduction (§12)."""
from __future__ import annotations

import numpy as np

from .moteur import Moteur


def frais_rachat(k) -> np.ndarray:
    """FRA = 0,05 − 0,005 · min(k, 10) (§4), k en années entières écoulées (H12)."""
    return 0.05 - 0.005 * np.minimum(np.asarray(k, dtype=float), 10.0)


def valeur_rachat(pm, k) -> np.ndarray:
    """§11  kVR = (1 − FRA) · kPM."""
    return (1.0 - frais_rachat(k)) * np.asarray(pm, dtype=float)


def capital_reduit(m: Moteur, x, n, k, t, pm) -> np.ndarray:
    """§12  capital réduit = (1 − FRE) · PM / tarif d'inventaire d'une unité.

    Le tarif unitaire est interpolé entre les anniversaires k et k+1, comme la PM
    (H05, H16). Sans objet pour un contrat à prime unique (déjà libéré, H12).
    """
    x, n, k, t = (np.asarray(v, dtype=float) for v in (x, n, k, t))
    tarif = ((1 - t) * m.tarif_unitaire(x + k, n - k)
             + t * m.tarif_unitaire(x + k + 1, n - k - 1))
    pm = np.asarray(pm, dtype=float)
    out = np.divide(pm, tarif, out=np.zeros_like(pm), where=tarif > 0)
    return (1.0 - m.bases.fre) * out
