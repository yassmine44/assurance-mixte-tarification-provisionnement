"""Contrôle qualité du portefeuille.

Chaque contrôle renvoie le nombre de polices concernées et une gravité :
    BLOQUANT       la police ne peut pas être calculée
    AVERTISSEMENT  calculable, mais à signaler ou à exclure selon une hypothèse
    INFO           constat sur la base, sans effet sur le calcul
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .config import CONFIG, Config
from .data import COLONNES_DATES


@dataclass(frozen=True)
class Constat:
    code: str
    controle: str
    gravite: str
    nb: int
    exemples: tuple = ()

    @property
    def ok(self) -> bool:
        return self.nb == 0


def _constat(code, controle, gravite, masque: pd.Series, df: pd.DataFrame) -> Constat:
    masque = masque.fillna(True).astype(bool)
    return Constat(code, controle, gravite, int(masque.sum()),
                   tuple(df.loc[masque, "id"].head(5).tolist()))


def controler(df: pd.DataFrame, omega: int | None = None,
              config: Config = CONFIG) -> list[Constat]:
    """Applique tous les contrôles à un portefeuille enrichi (data.enrichir)."""
    c = []
    c.append(_constat("QC01", "Identifiant manquant ou non numérique", "BLOQUANT",
                      df["id"].isna(), df))
    c.append(_constat("QC02", "Identifiant en double", "BLOQUANT",
                      df["id"].duplicated(keep=False), df))
    for col in COLONNES_DATES:
        c.append(_constat("QC03", f"Date illisible : {col}", "BLOQUANT",
                          df[col].isna(), df))
    c.append(_constat("QC04", "Capital manquant, nul ou négatif", "BLOQUANT",
                      ~(df["capital"] > 0), df))
    c.append(_constat("QC05", "Naissance postérieure ou égale à l'effet", "BLOQUANT",
                      df["date_naissance"] >= df["date_effet"], df))
    c.append(_constat("QC06", "Fin d'effet antérieure ou égale à l'effet", "BLOQUANT",
                      df["date_fin"] <= df["date_effet"], df))
    c.append(_constat("QC07", "Durée non entière (fin ≠ anniversaire de l'effet)",
                      "AVERTISSEMENT", ~df["duree_entiere"], df))
    c.append(_constat("QC08",
                      f"Âge à l'effet hors [{config.age_min_souscription}, "
                      f"{config.age_max_souscription}]", "AVERTISSEMENT",
                      (df["x"] < config.age_min_souscription)
                      | (df["x"] > config.age_max_souscription), df))
    if omega is not None:
        c.append(_constat("QC09", f"Âge au terme ≥ ω = {omega} (table décès)",
                          "BLOQUANT", df["age_terme"] >= omega, df))
    c.append(_constat("QC10", "Contrat échu au 31/12/2014 (PM de rente, H08)",
                      "AVERTISSEMENT", df["statut"] == "echu", df))
    c.append(_constat("QC11", "Contrat non commencé au 31/12/2014 (exclu de la PM)",
                      "AVERTISSEMENT", df["statut"] == "non_commence", df))
    profil = ["date_effet", "date_fin", "capital", "date_naissance"]
    c.append(_constat("QC12", "Police identique à une autre hors ID (profil répété)",
                      "INFO", df.duplicated(profil, keep="first"), df))
    return c


def tableau(constats: list[Constat]) -> pd.DataFrame:
    return pd.DataFrame([{
        "Code": k.code, "Contrôle": k.controle, "Gravité": k.gravite,
        "Polices": k.nb, "Statut": "OK" if k.ok else "À noter",
        "Exemples d'ID": ", ".join(map(str, k.exemples)),
    } for k in constats])


def nb_bloquants(constats: list[Constat]) -> int:
    return sum(k.nb for k in constats if k.gravite == "BLOQUANT")
