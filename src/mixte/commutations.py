"""Commutations et valeurs actuelles élémentaires (§6 de la note).

    Dx = lx · v^x                      v = 1 / (1 + i)
    Cx = (lx − lx+1) · v^(x + 1/2)     décès en milieu d'année
    Mx = Σ_{y ≥ x} Cy                  Nx = Σ_{y ≥ x} Dy

Valeurs actuelles par unité de capital (toutes vectorisées sur x et m) :
    A_deces(x, m)   = (Mx − Mx+m) / Dx        décès dans les m ans
    E(x, m)         = Dx+m / Dx               survie à m ans (capital différé)
    a_temp(x, m)    = (Nx − Nx+m) / Dx        ä(m)x, annuité temporaire d'avance
    a_viag(x)       = Nx / Dx                 äx, annuité viagère d'avance
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .tables import TableMortalite


def annuite_certaine(m, i: float) -> np.ndarray:
    """ä(m) = Σ_{j=0}^{m−1} v^j (§6), vectorisé ; 0 si m ≤ 0."""
    m = np.maximum(np.asarray(m, dtype=float), 0.0)
    if i == 0:
        return m
    v = 1.0 / (1.0 + i)
    return (1.0 - v ** m) / (1.0 - v)


@dataclass(frozen=True)
class Commutations:
    table: TableMortalite
    i: float

    def __post_init__(self):
        lx = np.append(self.table.lx.astype(float), 0.0)   # lx[ω+1] = 0
        ages = np.arange(lx.size)
        v = 1.0 / (1.0 + self.i)
        d = lx * v ** ages
        c = np.append(lx[:-1] - lx[1:], 0.0) * v ** (ages + 0.5)
        object.__setattr__(self, "D", d)
        object.__setattr__(self, "C", c)
        object.__setattr__(self, "M", np.cumsum(c[::-1])[::-1])
        object.__setattr__(self, "N", np.cumsum(d[::-1])[::-1])

    def _g(self, tab: np.ndarray, age) -> np.ndarray:
        """tab[age] ; 0 au-delà de la table."""
        age = np.asarray(age, dtype=int)
        out = np.zeros(age.shape, dtype=float)
        ok = (age >= 0) & (age < tab.size)
        out[ok] = tab[age[ok]]
        return out

    def _ratio(self, num, x) -> np.ndarray:
        den = self._g(self.D, x)
        return np.divide(num, den, out=np.zeros_like(num, dtype=float), where=den > 0)

    def A_deces(self, x, m) -> np.ndarray:
        x, m = np.asarray(x), np.asarray(m)
        return self._ratio(self._g(self.M, x) - self._g(self.M, x + m), x)

    def E(self, x, m) -> np.ndarray:
        x, m = np.asarray(x), np.asarray(m)
        return self._ratio(self._g(self.D, x + m), x)

    def a_temp(self, x, m) -> np.ndarray:
        x, m = np.asarray(x), np.asarray(m)
        return self._ratio(self._g(self.N, x) - self._g(self.N, x + m), x)

    def a_viag(self, x) -> np.ndarray:
        x = np.asarray(x)
        return self._ratio(self._g(self.N, x), x)
