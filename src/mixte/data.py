"""Chargement, typage et enrichissement du portefeuille Mixte.

Colonnes brutes : ID ; Date effet ; Date fin effet ; Capital ; Date naissance
(dates au format JJ/MM/AAAA).

Variables calculées (voir docs/hypotheses.md) :
    x          âge à l'effet, arrondi à l'année la plus proche (H04)
    n          durée du contrat en années (fin = anniversaire de l'effet)
    k          années entières écoulées au 31/12/2014
    t          fraction de l'année de contrat en cours écoulée, dans [0, 1[ (H05)
    statut     en_cours / echu / non_commence
"""
from __future__ import annotations

import zipfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CONFIG, RAW_CSV, RAW_ZIP

COLONNES = {
    "ID": "id",
    "Date effet": "date_effet",
    "Date fin effet": "date_fin",
    "Capital": "capital",
    "Date naissance": "date_naissance",
}
COLONNES_DATES = ["date_effet", "date_fin", "date_naissance"]


def charger_brut(chemin: Path = RAW_CSV, archive: Path = RAW_ZIP) -> pd.DataFrame:
    """Lit le CSV brut (tout en texte) ; l'extrait de l'archive s'il manque."""
    if not chemin.exists():
        chemin.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive) as z:
            z.extract(chemin.name, chemin.parent)
    return pd.read_csv(chemin, sep=";", dtype=str, keep_default_na=False)


def typer(brut: pd.DataFrame) -> pd.DataFrame:
    """Renomme et convertit ; une valeur illisible devient NaT / NaN (repérée au contrôle qualité)."""
    manquantes = set(COLONNES) - set(brut.columns)
    if manquantes:
        raise ValueError(f"Colonnes manquantes : {sorted(manquantes)}")
    df = brut[list(COLONNES)].rename(columns=COLONNES).copy()
    df["id"] = pd.to_numeric(df["id"], errors="coerce").astype("Int64")
    df["capital"] = pd.to_numeric(df["capital"].str.replace(",", ".", regex=False),
                                  errors="coerce")
    for c in COLONNES_DATES:
        df[c] = pd.to_datetime(df[c], format="%d/%m/%Y", errors="coerce")
    return df


def ajouter_annees(d: date, annees: int) -> date:
    """d + annees, le 29 février devenant le 28 février les années non bissextiles."""
    try:
        return d.replace(year=d.year + annees)
    except ValueError:
        return d.replace(year=d.year + annees, day=28)


def mois_complets(debut: pd.Series, fin: pd.Series) -> pd.Series:
    """Nombre de mois entiers révolus entre deux dates (vectorisé)."""
    m = (fin.dt.year - debut.dt.year) * 12 + (fin.dt.month - debut.dt.month)
    return m - (fin.dt.day < debut.dt.day).astype(int)


def age_le_plus_proche(naissance: pd.Series, effet: pd.Series) -> pd.Series:
    """Âge arrondi : 40 ans et 5 mois -> 40 ; 40 ans et 6 mois -> 41 (H04)."""
    m = mois_complets(naissance, effet)
    return (m // 12 + (m % 12 >= 6).astype(int)).astype("Int64")


def _anciennete(effet: pd.Timestamp, evaluation: date) -> tuple[int, float]:
    """(k, t) : années entières écoulées et fraction de l'année en cours."""
    e = effet.date()
    if evaluation < e:
        return 0, 0.0
    k = evaluation.year - e.year
    if ajouter_annees(e, k) > evaluation:
        k -= 1
    debut, fin = ajouter_annees(e, k), ajouter_annees(e, k + 1)
    return k, (evaluation - debut).days / (fin - debut).days


def enrichir(df: pd.DataFrame, evaluation: date = CONFIG.date_evaluation) -> pd.DataFrame:
    """Ajoute x, n, âge au terme, k, t et le statut à la date d'évaluation."""
    out = df.copy()
    ok = out[COLONNES_DATES].notna().all(axis=1)

    out["x"] = age_le_plus_proche(out["date_naissance"], out["date_effet"])
    duree_mois = mois_complets(out["date_effet"], out["date_fin"])
    out["n"] = (duree_mois // 12).astype("Int64")
    out["duree_entiere"] = (duree_mois % 12 == 0) & (
        out["date_fin"].dt.day == out["date_effet"].dt.day)
    out["age_terme"] = out["x"] + out["n"]

    k_t = [(_anciennete(e, evaluation) if v else (pd.NA, np.nan))
           for e, v in zip(out["date_effet"], ok)]
    out["k"] = pd.array([a for a, _ in k_t], dtype="Int64")
    out["t"] = [b for _, b in k_t]

    ev = pd.Timestamp(evaluation)
    out["statut"] = np.select(
        [out["date_effet"] > ev, out["date_fin"] <= ev],
        ["non_commence", "echu"],
        default="en_cours",
    )
    out.loc[~ok, "statut"] = "invalide"

    # Variables actuarielles dérivées
    out["age_eval"] = out["x"] + out["k"]                  # âge au dernier anniversaire
    out["duree_restante"] = (out["n"] - out["k"]).clip(lower=0)
    out["annee_naissance"] = out["date_naissance"].dt.year.astype("Int64")  # génération (TGEN99)
    out["k_fra"] = out["k"].clip(upper=10)                  # FRA = 0,05 − 0,005·min(k, 10)

    # Profil : polices identiques hors ID -> résultats identiques, calculés une fois
    profil = ["date_effet", "date_fin", "capital", "date_naissance"]
    out["profil_id"] = out.groupby(profil, sort=False, dropna=False).ngroup() + 1

    # Tranches pour les synthèses
    out["tranche_age"] = pd.cut(out["x"].astype(float), [0, 30, 35, 40, 45, 50, 120],
                                right=False, labels=["<30", "30-34", "35-39", "40-44",
                                                     "45-49", "50+"])
    out["tranche_duree"] = pd.cut(out["n"].astype(float), [0, 15, 20, 25, 100], right=False,
                                  labels=["<15", "15-19", "20-24", "25+"])
    out["tranche_capital"] = pd.cut(out["capital"], [0, 25_000, 50_000, 100_000, 200_000,
                                                     float("inf")], right=False,
                                    labels=["<25k", "25k-50k", "50k-100k", "100k-200k",
                                            "200k+"])
    out["annee_effet"] = out["date_effet"].dt.year.astype("Int64")
    return out


def charger_portefeuille(evaluation: date = CONFIG.date_evaluation) -> pd.DataFrame:
    """Chaîne complète : brut -> typé -> enrichi."""
    return enrichir(typer(charger_brut()), evaluation)
