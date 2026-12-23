"""Le moteur : commutations par garantie et paramètres d'un scénario.

Répartition des tables (H09) :
    partie décès  (Mx − Mx+n)/Dx   -> table décès
    partie vie    Dx+n/Dx          -> table vie
    ä(n) des primes et des frais   -> table décès : même äx(n) aux §7.2 et §7.4–7.5,
                                      donc PA inv − PA pure = β·K (convention, H09)
    rentes viagères äx+k           -> table rentes (TGEN 99 : loi de la génération)
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .commutations import Commutations
from .config import CONFIG, BasesTechniques
from .tables import TableError, TableGeneration, TablesProjet, charger_tables


@dataclass(frozen=True)
class Moteur:
    tables: TablesProjet
    bases: BasesTechniques = field(default_factory=lambda: CONFIG.bases)

    def __post_init__(self):
        i = self.bases.taux_technique
        object.__setattr__(self, "deces", Commutations(self.tables.deces, i))
        object.__setattr__(self, "vie", Commutations(self.tables.vie, i))
        object.__setattr__(self, "_rentes", {})   # commutations par génération, à la demande

    def commutations_rentes(self, annee_naissance: int | None = None) -> Commutations:
        """Commutations de la table rentes ; pour une table par génération, celles de
        la génération `annee_naissance`."""
        table = self.tables.rentes
        if isinstance(table, TableGeneration) and annee_naissance is None:
            raise ValueError(f"{table.nom} est une table par génération : "
                             "l'année de naissance est nécessaire")
        cle = int(annee_naissance) if isinstance(table, TableGeneration) else None
        if cle not in self._rentes:
            loi = table.pour_generation(cle) if cle is not None else table
            self._rentes[cle] = Commutations(loi, self.bases.taux_technique)
        return self._rentes[cle]

    def a_viag_rente(self, age, annee_naissance=None) -> np.ndarray:
        """äx+k de la rente viagère (§9.1, §10.1), vectorisé sur l'âge et la génération."""
        age = np.asarray(age, dtype=float)
        table = self.tables.rentes
        if not isinstance(table, TableGeneration):
            return self.commutations_rentes().a_viag(age)
        if annee_naissance is None:
            self.commutations_rentes(None)   # lève l'erreur explicite
        gen = np.broadcast_to(np.asarray(annee_naissance, dtype=float), age.shape)
        age = np.broadcast_to(age, gen.shape)
        out = np.empty(age.shape, dtype=float)
        for g in np.unique(gen):
            sel = gen == g
            premier = table.premier_age[table.colonne(int(g))]
            if np.any(age[sel] < premier):
                raise TableError(f"{table.nom} {int(g)} : lx connu à partir de {premier} ans, "
                                 f"âge demandé {age[sel].min():g}")
            out[sel] = self.commutations_rentes(int(g)).a_viag(age[sel])
        return out

    @classmethod
    def par_defaut(cls, bases: BasesTechniques | None = None) -> "Moteur":
        return cls(charger_tables(), bases or CONFIG.bases)

    # Tarif d'inventaire d'une unité monétaire (§7.2, §8.1, dénominateur du §12)
    def tarif_unitaire(self, age, duree) -> np.ndarray:
        """(Mx − Mx+m)/Dx + Dx+m/Dx + β ä(m)x, pour une unité de capital."""
        return (self.deces.A_deces(age, duree) + self.vie.E(age, duree)
                + self.bases.beta * self.deces.a_temp(age, duree))

    def tarif_pur(self, age, duree) -> np.ndarray:
        """(Mx − Mx+m)/Dx + Dx+m/Dx (§7.1)."""
        return self.deces.A_deces(age, duree) + self.vie.E(age, duree)

    def annuite_primes(self, age, duree) -> np.ndarray:
        """ä(m)x (§7.4, §7.5, §8.2)."""
        return self.deces.a_temp(age, duree)
