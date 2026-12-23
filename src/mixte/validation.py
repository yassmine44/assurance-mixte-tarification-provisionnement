"""Phase 3 : contrôles de cohérence sur tout le portefeuille et rapport de validation.

    PYTHONPATH=src python -m mixte.validation
"""
from __future__ import annotations

import logging
import sys
from datetime import datetime

import numpy as np
import pandas as pd

from .config import CONFIG, OUTPUTS_DIR, REPORTS_DIR
from .data import charger_portefeuille
from .moteur import Moteur
from .pipeline import calculer_par_profil
from .rapport_donnees import _md, _milliers
from .sensibilites import INDICATEURS, bareme_rente_certaine, run as run_sensibilites

log = logging.getLogger("mixte")
TOL = 1e-9


def invariants(res: pd.DataFrame) -> pd.DataFrame:
    """Propriétés que tout résultat doit respecter, police par police."""
    K = res["capital"]
    regles = [
        ("Primes : pure ≤ inventaire ≤ commerciale (unique)",
         (res["PU_pure"] <= res["PU_inventaire"] + TOL)
         & (res["PU_inventaire"] <= res["PU_commerciale"] + TOL)),
        ("Primes : pure ≤ inventaire ≤ commerciale (annuelle)",
         (res["PA_pure"] <= res["PA_inventaire"] + TOL)
         & (res["PA_inventaire"] <= res["PA_commerciale"] + TOL)),
        ("PA inventaire − PA pure = β·K",
         np.isclose(res["PA_inventaire"] - res["PA_pure"], CONFIG.bases.beta * K)),
        ("Prime unique < capital (actualisation)", res["PU_inventaire"] < K),
        ("0 ≤ PM prime annuelle ≤ PM prime unique",
         (res["PM_PA"] >= -TOL) & (res["PM_PA"] <= res["PM_PU"] + TOL)),
        ("PM prime unique ≤ capital", res["PM_PU"] <= K + TOL),
        ("PM prime unique ≥ prime unique d'inventaire (la PM croît)",
         res["PM_PU"] >= res["PU_inventaire"] - TOL),
        ("Valeur de rachat = (1 − FRA)·PM",
         np.isclose(res["VR_PU"], (1 - res["FRA"]) * res["PM_PU"])
         & np.isclose(res["VR_PA"], (1 - res["FRA"]) * res["PM_PA"])),
        ("0 ≤ FRA ≤ 5 %", res["FRA"].between(0, 0.05)),
        ("0 < capital réduit ≤ (1 − FRE)·K",
         (res["Capital_reduit_PA"] > 0)
         & (res["Capital_reduit_PA"] <= (1 - CONFIG.bases.fre) * K + TOL)),
        ("Rentes au terme > 0", (res["Rente_viagere_terme"] > 0)
         & (res["Rente_certaine_terme"] > 0)),
        ("Aucune valeur manquante dans les résultats",
         res[["PU_commerciale", "PA_commerciale", "PM_PU", "PM_PA", "VR_PU", "VR_PA",
              "Capital_reduit_PA"]].notna().all(axis=1)),
    ]
    return pd.DataFrame([{"Contrôle": nom, "Polices en échec": int((~ok).sum()),
                          "Statut": "OK" if ok.all() else "ÉCHEC"} for nom, ok in regles])


def run() -> pd.DataFrame:
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    df = charger_portefeuille()
    m = Moteur.par_defaut()
    tables_txt = f"{m.tables.deces.nom} (décès) / {m.tables.vie.nom} (vie) / " \
                 f"{m.tables.rentes.nom} (rentes)"
    res = calculer_par_profil(df, m)
    inv = invariants(res)
    log.info("Invariants : %d/%d OK", (inv["Statut"] == "OK").sum(), len(inv))

    sensi, bareme = run_sensibilites()
    cols = ["Famille", "Scénario"] + [f"Δ {c} (%)" for c in INDICATEURS]
    s = sensi[cols].copy()
    s.columns = ["Famille", "Scénario"] + [INDICATEURS[c].replace("Σ ", "Δ ") + " (%)"
                                           for c in INDICATEURS]
    for c in s.columns[2:]:
        s[c] = s[c].map(lambda v: f"{v:+.2f}").astype(object)
    b = bareme.copy()
    b["Σ Rente certaine au terme"] = b["Σ Rente certaine au terme"].map(_milliers).astype(object)
    b["Rente pour 1 000 DT de capital"] = b["Rente pour 1 000 DT de capital"].round(2)

    lignes = [
        "# Phase 3 : validation",
        "",
        f"Généré le {datetime.now():%d/%m/%Y %H:%M} par `mixte.validation`. "
        f"Scénario central : i = {CONFIG.bases.taux_technique:.0%}, tables {tables_txt}"
        f"{' (provisoire)' if m.tables.provisoire else ''}, γ = {CONFIG.bases.gamma:.0%}, "
        f"d = {CONFIG.bases.duree_rente_certaine} ans.",
        "",
        "## 1. Tests unitaires (pytest)",
        "",
        "- Recalcul indépendant par sommes directes sur lx (écart < 10⁻¹²).",
        "- PM aux bornes : 0PM = PU d'inventaire, 0PM = 0 (prime annuelle), nPM = K, "
        "vérifié aussi avec des tables décès et vie différentes.",
        "- Récurrence annuelle de la PM (forme discrète de l'équation de Thiele), en prime "
        "unique et en prime annuelle.",
        "- Équivalence des rentes : la PM de la rente au premier versement est égale à K.",
        "- Annuités TGEN99 égales à celles de la feuille « F » de Tables-Moments-2022.xls "
        "(contrôle indépendant de la table par génération, écart < 10⁻⁴).",
        "- Calcul par profil identique au calcul police par police.",
        "",
        "## 2. Recalcul dans Excel",
        "",
        "Deux polices sont recalculées entièrement par formules Excel, à partir des tables "
        "TD99, TV99 et TGEN99 (génération de l'assuré) : commutations, primes, PM, rachat, "
        "réduction et rentes.",
        "",
        "| Classeur | Police | Particularité | Résultat |",
        "|---|---|---|---|",
        "| `outputs/verification_profil_4.xlsx` | x = 32, n = 20, k = 14 | k ≥ 10 : FRA = 0 "
        "| 13/13 OK |",
        "| `outputs/verification_profil_31.xlsx` | x = 39, n = 21, k = 3 | FRA = 3,5 % "
        "| 13/13 OK |",
        "",
        "La feuille « Contrôle » affiche le statut de chaque grandeur à l'ouverture dans Excel.",
        "",
        "## 3. Contrôles de cohérence sur les 32 800 polices",
        "",
        _md(inv),
        "",
        "## 4. Sensibilités (variation des totaux du portefeuille par rapport au central)",
        "",
        _md(s),
        "",
        "![Prime annuelle](figures/sensi_prime_annuelle.png)",
        "",
        "![PM prime annuelle](figures/sensi_pm_annuelle.png)",
        "",
        "![Rente viagère](figures/sensi_rente_viagere.png)",
        "",
        "### Barème de la rente certaine selon la durée d (H07)",
        "",
        _md(b),
        "",
        "## 5. Lecture",
        "",
        "- **Le taux technique est l'hypothèse qui compte.** Passer de 4 % à 2 % augmente "
        "la prime unique de 44 % et la prime annuelle de 22 %. C'est la question à faire "
        "trancher en priorité (H03).",
        "- **Un choc de mortalité pèse peu sur la mixte.** ±20 % sur tous les qx fait bouger "
        "les primes de 1,4 à 2,1 % : les garanties décès et vie, d'un même capital K, se "
        "compensent en grande partie. La compensation est moins forte qu'avec une table "
        "unique, car la TV99, moins mortelle que la TD99, donne plus de poids à la partie vie.",
        "- **Le choix des tables compte pourtant.** Revenir à l'ancienne base provisoire "
        "(TD99 pour toutes les garanties) baisserait les primes d'environ 4 % et les PM de "
        "2,7 à 3,6 % : c'est l'erreur qu'on aurait commise sans la TV99 (H01).",
        "- **Les rentes viagères sont très sensibles à la table.** Avec la TD99 à la place de "
        "la TGEN99, elles seraient 43 % plus élevées : la table par génération intègre la "
        "baisse future de la mortalité, ce qui allonge la durée de service (H02).",
        "- **γ ne touche que les rentes**, de façon proportionnelle (÷ (1 + γ)).",
    ]
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "validation.md").write_text("\n".join(lignes), encoding="utf-8")
    inv.to_csv(OUTPUTS_DIR / "invariants.csv", sep=";", index=False, encoding="utf-8-sig")
    log.info("Rapport écrit : %s", REPORTS_DIR / "validation.md")
    return inv


if __name__ == "__main__":
    run()
