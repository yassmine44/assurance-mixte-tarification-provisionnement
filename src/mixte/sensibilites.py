"""Phase 3 : sensibilité des résultats du portefeuille aux hypothèses.

    PYTHONPATH=src python -m mixte.sensibilites

Chaque scénario change une seule hypothèse par rapport au central (H03, H01,
H02, H06, H07) et recalcule tout le portefeuille.
"""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass, replace

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .config import (CONFIG, FIGURES_DIR, OUTPUTS_DIR, SENSI_DUREE_RENTE,  # noqa: E402
                     SENSI_GAMMA, SENSI_MORTALITE, SENSI_TAUX)
from .data import charger_portefeuille  # noqa: E402
from .moteur import Moteur  # noqa: E402
from .pipeline import calculer_par_profil  # noqa: E402
from .tables import TablesProjet, charger_tables  # noqa: E402

log = logging.getLogger("mixte")

INDICATEURS = {
    "PU_commerciale": "Σ Prime unique commerciale",
    "PA_commerciale": "Σ Prime annuelle commerciale",
    "PM_PU": "Σ PM prime unique",
    "PM_PA": "Σ PM prime annuelle",
    "Rente_viagere_terme": "Σ Rente viagère au terme",
}
COULEUR, TEXTE, TEXTE_2 = "#257de0", "#191919", "#666666"


@dataclass(frozen=True)
class Scenario:
    famille: str
    nom: str
    moteur: Moteur


def scenarios() -> list[Scenario]:
    tables = charger_tables()
    b = CONFIG.bases
    out = [Scenario("Central", "Central (i = 4 %, TD99/TV99/TGEN99, γ = 0)", Moteur(tables, b))]
    for i in SENSI_TAUX:
        if i != b.taux_technique:
            out.append(Scenario("Taux technique", f"i = {i:.0%}",
                                Moteur(tables, replace(b, taux_technique=i))))
    for f in SENSI_MORTALITE:
        if f != 1.0:
            out.append(Scenario("Mortalité (toutes tables)", f"qx × {f:g}",
                                Moteur(tables.choquees(f), b)))
    # Ancienne base provisoire : TD99 à la place de TV99 et TGEN99 (H01, H02)
    td = tables.deces
    out.append(Scenario("Tables (H01, H02)", "TD99 pour toutes les garanties",
                        Moteur(TablesProjet(td, td, td, True), b)))
    for g in SENSI_GAMMA:
        if g != b.gamma:
            out.append(Scenario("Chargement des rentes γ", f"γ = {g:.0%}",
                                Moteur(tables, replace(b, gamma=g))))
    return out


def tableau_sensibilites(df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = charger_portefeuille() if df is None else df
    lignes = []
    for s in scenarios():
        res = calculer_par_profil(df, s.moteur)
        lignes.append({"Famille": s.famille, "Scénario": s.nom,
                       **{c: res[c].sum() for c in INDICATEURS}})
    t = pd.DataFrame(lignes)
    central = t.iloc[0]
    for c in INDICATEURS:
        t[f"Δ {c} (%)"] = (t[c] / central[c] - 1) * 100
    return t


def bareme_rente_certaine(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Σ rente certaine au terme selon la durée d choisie par l'assuré (H07)."""
    df = charger_portefeuille() if df is None else df
    tables = charger_tables()
    lignes = []
    for d in SENSI_DUREE_RENTE:
        m = Moteur(tables, replace(CONFIG.bases, duree_rente_certaine=d))
        res = calculer_par_profil(df, m)
        lignes.append({"Durée d (ans)": d,
                       "Σ Rente certaine au terme": res["Rente_certaine_terme"].sum(),
                       "Rente pour 1 000 DT de capital":
                           res["Rente_certaine_terme"].sum() / res["capital"].sum() * 1000})
    return pd.DataFrame(lignes)


def _figure_variations(t: pd.DataFrame, colonne: str, titre: str, fichier: str) -> str:
    d = t.iloc[1:]
    etiquettes = [f"{f} : {s}" for f, s in zip(d["Famille"], d["Scénario"])]
    valeurs = d[f"Δ {colonne} (%)"].to_numpy()
    fig, ax = plt.subplots(figsize=(8, 0.42 * len(d) + 1.2), dpi=130)
    y = np.arange(len(d))[::-1]
    ax.barh(y, valeurs, color=COULEUR, height=0.6)
    ax.axvline(0, color="#999999", linewidth=1)
    lim = max(abs(valeurs).max() * 1.35, 1)
    ax.set_xlim(-lim, lim)
    for yi, v in zip(y, valeurs):
        ax.text(v + (lim * 0.02 if v >= 0 else -lim * 0.02), yi, f"{v:+.1f} %",
                va="center", ha="left" if v >= 0 else "right", fontsize=8, color=TEXTE)
    ax.set_yticks(y, etiquettes, fontsize=8, color=TEXTE)
    ax.set_xlabel("Variation par rapport au central (%)", color=TEXTE_2)
    ax.set_title(titre, loc="left", color=TEXTE, fontsize=11)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#cccccc")
    ax.tick_params(axis="x", colors=TEXTE_2, labelsize=8)
    ax.tick_params(axis="y", length=0)
    fig.tight_layout()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES_DIR / fichier)
    plt.close(fig)
    return f"figures/{fichier}"


def run() -> tuple[pd.DataFrame, pd.DataFrame]:
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    df = charger_portefeuille()
    t = tableau_sensibilites(df)
    b = bareme_rente_certaine(df)
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUTPUTS_DIR / "sensibilites.csv", sep=";", decimal=",", index=False,
             encoding="utf-8-sig", float_format="%.4f")
    b.to_csv(OUTPUTS_DIR / "bareme_rente_certaine.csv", sep=";", decimal=",", index=False,
             encoding="utf-8-sig", float_format="%.4f")
    _figure_variations(t, "PA_commerciale", "Prime annuelle commerciale : variation",
                       "sensi_prime_annuelle.png")
    _figure_variations(t, "PM_PA", "PM prime annuelle au 31/12/2014 : variation",
                       "sensi_pm_annuelle.png")
    _figure_variations(t, "Rente_viagere_terme", "Rente viagère au terme : variation",
                       "sensi_rente_viagere.png")
    log.info("%d scénarios calculés", len(t))
    return t, b


if __name__ == "__main__":
    run()
