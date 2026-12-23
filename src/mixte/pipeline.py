"""Phase 2 : calcul de bout en bout et export du CSV demandé (étape 5 de la note).

    PYTHONPATH=src python -m mixte.pipeline

Les polices identiques hors ID ont les mêmes résultats : le calcul est fait
une fois par profil (82 profils), puis rattaché aux 32 800 polices.
"""
from __future__ import annotations

import logging
import sys
import time

import numpy as np
import pandas as pd

from .config import CONFIG, OUTPUTS_DIR
from .data import charger_portefeuille
from .moteur import Moteur
from .primes import primes
from .provisions import pm_inventaire
from .rentes import pm_rente_certaine, pm_rente_viagere, rentes_au_terme
from .sorties import capital_reduit, frais_rachat, valeur_rachat

log = logging.getLogger("mixte")

COLONNES_SORTIE = [
    "id", "profil_id", "date_effet", "date_fin", "date_naissance", "capital",
    "x", "n", "k", "t", "age_eval", "duree_restante", "statut",
    "PU_pure", "PU_inventaire", "PU_commerciale",
    "PA_pure", "PA_inventaire", "PA_commerciale",
    "PM_PU", "PM_PA",
    "FRA", "VR_PU", "VR_PA", "Capital_reduit_PA",
    "Rente_viagere_terme", "Rente_certaine_terme",
    "PM_rente_viagere", "PM_rente_certaine",
    "taux_technique", "tables", "provisoire",
]


# Livrable réduit : uniquement ce que demande la note (étapes 2 à 4), en clair.
COLONNES_LIVRABLE = {
    "id": "ID",
    "PU_pure": "Prime unique pure",
    "PU_inventaire": "Prime unique d'inventaire",
    "PU_commerciale": "Prime unique commerciale",
    "PA_pure": "Prime annuelle pure",
    "PA_inventaire": "Prime annuelle d'inventaire",
    "PA_commerciale": "Prime annuelle commerciale",
    "PM_PU": "PM au 31/12/2014 (prime unique)",
    "PM_PA": "PM au 31/12/2014 (primes annuelles)",
    "VR_PU": "Valeur de rachat au 31/12/2014 (prime unique)",
    "VR_PA": "Valeur de rachat au 31/12/2014 (primes annuelles)",
    "Capital_reduit_PA": "Capital réduit au 31/12/2014 (primes annuelles)",
}


def livrable(res: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par police, les seules grandeurs demandées, arrondies au centime."""
    out = res[list(COLONNES_LIVRABLE)].rename(columns=COLONNES_LIVRABLE)
    montants = out.columns[1:]
    out[montants] = out[montants].round(2)
    return out


def calculer(df: pd.DataFrame, m: Moteur) -> pd.DataFrame:
    """Tous les résultats pour un portefeuille enrichi (data.enrichir)."""
    x = df["x"].to_numpy(float)
    n = df["n"].to_numpy(float)
    k = df["k"].to_numpy(float)
    t = df["t"].to_numpy(float)
    K = df["capital"].to_numpy(float)
    en_cours = (df["statut"] == "en_cours").to_numpy()
    echu = (df["statut"] == "echu").to_numpy()

    r = primes(m, x, n, K)
    pm = pm_inventaire(m, x, n, k, t, K, r["PA_inventaire"])
    r["PM_PU"] = np.where(en_cours, pm["PM_PU"], 0.0)
    r["PM_PA"] = np.where(en_cours, pm["PM_PA"], 0.0)

    r["FRA"] = frais_rachat(k)
    r["VR_PU"] = np.where(en_cours, valeur_rachat(r["PM_PU"], k), 0.0)
    r["VR_PA"] = np.where(en_cours, valeur_rachat(r["PM_PA"], k), 0.0)
    r["Capital_reduit_PA"] = np.where(en_cours,
                                      capital_reduit(m, x, n, k, t, r["PM_PA"]), 0.0)

    gen = df["annee_naissance"].to_numpy(float)   # génération, pour la TGEN 99
    r.update(rentes_au_terme(m, x, n, K, gen))
    # Contrats échus : rente en service, PM du §10 (aucun dans la base, H08)
    d = m.bases.duree_rente_certaine
    r["PM_rente_viagere"] = np.where(
        echu, pm_rente_viagere(m, r["Rente_viagere_terme"], x + k, gen), np.nan)
    r["PM_rente_certaine"] = np.where(
        echu & (k - n < d), pm_rente_certaine(m, r["Rente_certaine_terme"], d - k + n),
        np.where(echu, 0.0, np.nan))

    out = df.copy()
    for c, v in r.items():
        out[c] = v
    out["taux_technique"] = m.bases.taux_technique
    out["tables"] = f"{m.tables.deces.nom} | {m.tables.vie.nom} | {m.tables.rentes.nom}"
    out["provisoire"] = m.tables.provisoire
    return out


def calculer_par_profil(df: pd.DataFrame, m: Moteur) -> pd.DataFrame:
    """Calcule une fois par profil et rattache les résultats à chaque police."""
    profils = df.drop_duplicates("profil_id")
    res = calculer(profils, m)
    nouvelles = [c for c in res.columns if c not in df.columns]
    return df.merge(res[["profil_id", *nouvelles]], on="profil_id", how="left",
                    validate="many_to_one")


def synthese(res: pd.DataFrame) -> pd.DataFrame:
    sommes = ["capital", "PU_pure", "PU_inventaire", "PU_commerciale", "PA_pure",
              "PA_inventaire", "PA_commerciale", "PM_PU", "PM_PA", "VR_PU", "VR_PA",
              "Capital_reduit_PA"]
    s = res[sommes].sum().rename("Total").to_frame()
    s["Pour 1 000 DT de capital"] = s["Total"] / res["capital"].sum() * 1000
    return s.round(2).reset_index(names="Indicateur")


def run(m: Moteur | None = None) -> pd.DataFrame:
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    t0 = time.perf_counter()
    m = m or Moteur.par_defaut()
    if m.tables.provisoire:
        log.warning("Tables manquantes remplacées par %s : résultats PROVISOIRES",
                    CONFIG.table_repli)
    df = charger_portefeuille()
    res = calculer_par_profil(df, m)[COLONNES_SORTIE]
    log.info("%d polices calculées (%d profils) en %.2f s", len(res),
             res["profil_id"].nunique(), time.perf_counter() - t0)

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    date = CONFIG.date_evaluation.strftime("%Y%m%d")
    chemin = OUTPUTS_DIR / f"resultats_mixte_{date}.csv"
    res.to_csv(chemin, sep=";", decimal=",", index=False, float_format="%.6f",
               date_format="%d/%m/%Y", encoding="utf-8-sig")
    livrable(res).to_csv(OUTPUTS_DIR / f"livrable_mixte_{date}.csv", sep=";", decimal=",",
                         index=False, float_format="%.2f", encoding="utf-8-sig")
    synthese(res).to_csv(OUTPUTS_DIR / f"synthese_{date}.csv", sep=";", decimal=",",
                         index=False, encoding="utf-8-sig")
    log.info("Résultats écrits : %s", chemin)
    return res


if __name__ == "__main__":
    run()
