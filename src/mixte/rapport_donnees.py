"""Phase 1 : chargement, contrôle qualité et description du portefeuille.

    python -m mixte.rapport_donnees      (depuis Projet02, avec PYTHONPATH=src)

Produit :
    data/processed/portefeuille.parquet   base typée et enrichie
    reports/qualite_donnees.md            contrôles + statistiques descriptives
    reports/figures/*.png                 distributions
"""
from __future__ import annotations

import logging
import sys
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .config import CONFIG, FIGURES_DIR, PROCESSED_DIR, REPORTS_DIR  # noqa: E402
from .data import charger_portefeuille  # noqa: E402
from .quality import controler, nb_bloquants, tableau  # noqa: E402
from .tables import TableError, charger_table, tables_disponibles  # noqa: E402

log = logging.getLogger("mixte")

COULEUR = "#257de0"
TEXTE, TEXTE_2 = "#191919", "#666666"


def _histogramme(serie: pd.Series, titre: str, axe_x: str, fichier: str,
                 discret: bool = True) -> str:
    fig, ax = plt.subplots(figsize=(7, 3.6), dpi=130)
    if discret:
        v = serie.value_counts().sort_index()
        ax.bar(v.index.astype(int), v.values, width=0.8, color=COULEUR)
    else:
        ax.hist(serie, bins=30, color=COULEUR, edgecolor="white", linewidth=1)
    ax.set_title(titre, loc="left", color=TEXTE, fontsize=11)
    ax.set_xlabel(axe_x, color=TEXTE_2)
    ax.set_ylabel("Nombre de polices", color=TEXTE_2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#cccccc")
    ax.spines["bottom"].set_color("#cccccc")
    ax.tick_params(colors=TEXTE_2, labelsize=8)
    ax.grid(axis="y", color="#eeeeee")
    ax.set_axisbelow(True)
    fig.tight_layout()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES_DIR / fichier)
    plt.close(fig)
    return f"figures/{fichier}"


def _milliers(v: float) -> str:
    """12345678 -> « 12 345 678 » (séparateur français)."""
    return f"{v:,.0f}".replace(",", " ")


def _md(df: pd.DataFrame) -> str:
    """Tableau Markdown sans dépendance externe."""
    def cell(v) -> str:
        return str(v).replace("|", "\\|")
    entete = "| " + " | ".join(map(cell, df.columns)) + " |"
    sep = "|" + "|".join("---" for _ in df.columns) + "|"
    corps = ["| " + " | ".join(map(cell, r)) + " |" for r in df.itertuples(index=False)]
    return "\n".join([entete, sep, *corps])


def _stats(df: pd.DataFrame) -> pd.DataFrame:
    cols = {"x": "Âge à l'effet x", "n": "Durée n (ans)", "age_terme": "Âge au terme x+n",
            "k": "Ancienneté k au 31/12/2014", "t": "Fraction d'année t",
            "capital": "Capital K (DT)"}
    d = df[list(cols)].astype(float).describe().T
    d.index = [cols[c] for c in d.index]
    d = d[["min", "25%", "50%", "mean", "75%", "max"]].round(2)
    d.columns = ["Min", "Q1", "Médiane", "Moyenne", "Q3", "Max"]
    return d.reset_index(names="Variable")


def run() -> pd.DataFrame:
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    log.info("Chargement du portefeuille")
    df = charger_portefeuille()
    log.info("%d polices chargées", len(df))

    presence = tables_disponibles()
    try:
        omega = charger_table(CONFIG.table_deces).omega
    except TableError as e:
        log.warning("%s", e)
        omega = None

    constats = controler(df, omega=omega)
    bloq = nb_bloquants(constats)
    log.info("Contrôle qualité : %d anomalies bloquantes", bloq)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PROCESSED_DIR / "portefeuille.parquet", index=False)

    figs = [
        _histogramme(df["x"], "Âge à l'effet", "Âge x (années)", "age_effet.png"),
        _histogramme(df["n"], "Durée des contrats", "Durée n (années)", "duree.png"),
        _histogramme(df["age_terme"], "Âge au terme", "Âge x+n (années)", "age_terme.png"),
        _histogramme(df["k"], "Ancienneté au 31/12/2014", "k (années entières)",
                     "anciennete.png"),
        _histogramme(df["date_effet"].dt.year, "Année de souscription", "Année d'effet",
                     "annee_effet.png"),
        _histogramme(df["capital"] / 1000, "Capital garanti", "K (milliers de DT)",
                     "capital.png", discret=False),
    ]

    profil = ["date_effet", "date_fin", "capital", "date_naissance"]
    n_profils = df.drop_duplicates(profil).shape[0]
    statuts = df["statut"].value_counts().rename_axis("Statut").reset_index(name="Polices")

    lignes = [
        "# Phase 1 : qualité et description des données",
        "",
        f"Généré le {datetime.now():%d/%m/%Y %H:%M} par `mixte.rapport_donnees`. "
        f"Date d'évaluation : {CONFIG.date_evaluation:%d/%m/%Y}.",
        "",
        "## 1. Synthèse",
        "",
        f"- **{_milliers(len(df))} polices**, {_milliers(df['capital'].sum())} DT "
        "de capitaux garantis.",
        f"- **{bloq} anomalie bloquante.**" if bloq <= 1 else f"- **{bloq} anomalies bloquantes.**",
        f"- **{n_profils} profils distincts** seulement : chaque contrat est répété "
        f"{len(df) // max(n_profils, 1)} fois avec un ID différent (base d'exercice). "
        "Chaque ID est traité comme une police à part entière.",
        "- Tables présentes : " + ", ".join(
            f"{f} {'✓' if ok else '✗ manquante'}" for f, ok in presence.items()) + ".",
        "",
        "## 2. Contrôles",
        "",
        _md(tableau(constats)),
        "",
        "## 3. Statut au 31/12/2014",
        "",
        _md(statuts),
        "",
        "## 4. Statistiques descriptives",
        "",
        _md(_stats(df)),
        "",
        "## 5. Distributions",
        "",
        *[f"![{f}]({f})\n" for f in figs],
    ]
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "qualite_donnees.md").write_text("\n".join(lignes), encoding="utf-8")
    log.info("Rapport écrit : %s", REPORTS_DIR / "qualite_donnees.md")
    return df


if __name__ == "__main__":
    run()
