"""Phase 3 : recalcul indépendant d'une police dans Excel, avec des formules vivantes.

    PYTHONPATH=src python -m mixte.verification_excel [profil_id]

Le classeur recalcule toutes les grandeurs d'une police à partir des tables TD99, TV99, TGEN99
(commutations, primes, PM, rachat, réduction, rentes). La feuille « Contrôle »
compare chaque valeur Excel à celle du moteur Python.
"""
from __future__ import annotations

import sys

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from .config import CONFIG, OUTPUTS_DIR
from .data import charger_portefeuille
from .moteur import Moteur
from .pipeline import calculer_par_profil
from .tables import TableGeneration, charger_table

POLICE = "Arial"
BLEU = Font(name=POLICE, color="0000FF")
NOIR = Font(name=POLICE)
GRAS = Font(name=POLICE, bold=True)
TITRE = Font(name=POLICE, bold=True, size=13)
GRIS = Font(name=POLICE, italic=True, color="666666", size=9)
ENTETE = PatternFill("solid", start_color="DDEBF7")
JAUNE = PatternFill("solid", start_color="FFFF00")
BORD = Border(bottom=Side(style="thin", color="999999"))

P = "'Paramètres'"
FMT_DT = '#,##0.00;(#,##0.00);"-"'
FMT_COEF = "0.000000"
FMT_PCT = "0.00%"


def _ecrire(ws, cell, valeur, font=NOIR, fmt=None, fill=None):
    c = ws[cell]
    c.value = valeur
    c.font = font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    return c


def _entetes(ws, ligne, titres):
    for j, t in enumerate(titres):
        c = ws.cell(row=ligne, column=j + 1, value=t)
        c.font, c.fill, c.border = GRAS, ENTETE, BORD


def construire(profil_id: int = 4):
    m = Moteur.par_defaut()
    b = m.bases
    df = charger_portefeuille()
    pol = df[df["profil_id"] == profil_id].iloc[[0]]
    res = calculer_par_profil(pol, m).iloc[0]
    td = charger_table(CONFIG.table_deces)
    generation = int(res["annee_naissance"])

    wb = Workbook()

    # --- Lisez-moi -------------------------------------------------------------
    ws = wb.active
    ws.title = "Lisez-moi"
    lignes = [
        ("Recalcul indépendant d'une police — assurance Mixte (Projet 2)", TITRE),
        ("", NOIR),
        (f"Police de référence : ID {int(res['id'])} (profil {profil_id}), "
         f"évaluation au {CONFIG.date_evaluation:%d/%m/%Y}.", NOIR),
        ("Tout est recalculé par formules à partir des tables : TD99 (décès, annuités des "
         f"primes et des frais), TV99 (vie), TGEN99 génération {generation} (rente viagère).",
         NOIR),
        ("La feuille Contrôle compare chaque résultat Excel au moteur Python.", NOIR),
        ("", NOIR),
        ("Légende", GRAS),
        ("Texte bleu : entrée modifiable (paramètres, table).", BLEU),
        ("Texte noir : formule.", NOIR),
        ("Fond jaune : hypothèse provisoire (voir docs/hypotheses.md).", NOIR),
        ("", NOIR),
        ("Si vous changez la police dans Paramètres, la colonne « Moteur Python » de "
         "Contrôle reste celle de la police de référence.", GRIS),
        ("Tables TV99 et TGEN99 extraites de Tables-Moments-2022.xls (H01, H02).", GRIS),
    ]
    for r, (txt, f) in enumerate(lignes, start=1):
        _ecrire(ws, f"A{r}", txt, f)
    ws["A10"].fill = JAUNE
    ws.column_dimensions["A"].width = 100

    # --- Paramètres -------------------------------------------------------------
    ws = wb.create_sheet("Paramètres")
    _entetes(ws, 1, ["Paramètre", "Valeur", "Source"])
    params = [
        ("Taux technique i", b.taux_technique, FMT_PCT, "Central 4 % (H03), « selon législation »", True),
        ("Chargement de gestion β", b.beta, FMT_PCT, "Note §4", False),
        ("Chargement d'acquisition α", b.alpha, FMT_PCT, "Note §4", False),
        ("Frais d'encaissement FEP", b.fep, FMT_PCT, "Note §4", False),
        ("Frais de réduction FRE", b.fre, FMT_PCT, "Note §4", False),
        ("Chargement des rentes γ", b.gamma, FMT_PCT, "Non défini par la note : 0 (H06)", True),
        ("Durée rente certaine d (ans)", b.duree_rente_certaine, "0", "Choix de l'assuré : 10 (H07)", True),
        ("", None, None, "", False),
        ("Âge à l'effet x", int(res["x"]), "0", "Mixte.csv, âge le plus proche (H04)", False),
        ("Durée n (ans)", int(res["n"]), "0", "Mixte.csv", False),
        ("Capital K (DT)", float(res["capital"]), FMT_DT, "Mixte.csv", False),
        ("Années écoulées k", int(res["k"]), "0", "Au 31/12/2014", False),
        ("Fraction d'année t", float(res["t"]), FMT_COEF, "Jours écoulés / jours de l'année de contrat (H05)", False),
    ]
    for r, (lib, val, fmt, src, prov) in enumerate(params, start=2):
        _ecrire(ws, f"A{r}", lib, NOIR)
        if val is not None:
            _ecrire(ws, f"B{r}", val, BLEU, fmt, JAUNE if prov else None)
        _ecrire(ws, f"C{r}", src, GRIS)
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 52
    I, BETA, ALPHA, FEP, FRE, GAMMA, D = (f"{P}!$B${r}" for r in range(2, 9))
    X, N, K, KK, T = (f"{P}!$B${r}" for r in range(10, 15))

    # --- Tables et commutations (une feuille par table) ------------------------
    def feuille_table(nom, lx_table, commentaire):
        ws = wb.create_sheet(nom)
        _entetes(ws, 1, ["Âge", "lx", "Dx = lx·v^x", "Cx = (lx−lx+1)·v^(x+½)",
                         "Mx = Σ Cy", "Nx = Σ Dy"])
        lx = list(lx_table) + [0.0]           # lx(ω+1) = 0, comme le moteur
        der = len(lx) + 1                     # dernière ligne
        for r, (age, l) in enumerate(enumerate(lx), start=2):
            _ecrire(ws, f"A{r}", age, BLEU, "0")
            _ecrire(ws, f"B{r}", float(l), BLEU, "#,##0")
            _ecrire(ws, f"C{r}", f"=B{r}*(1+{I})^(-A{r})", NOIR, FMT_COEF)
            suivant = f"B{r + 1}" if r < der else "0"
            _ecrire(ws, f"D{r}", f"=(B{r}-{suivant})*(1+{I})^(-(A{r}+0.5))", NOIR, FMT_COEF)
            _ecrire(ws, f"E{r}", f"=SUM(D{r}:D${der})", NOIR, FMT_COEF)
            _ecrire(ws, f"F{r}", f"=SUM(C{r}:C${der})", NOIR, FMT_COEF)
        ws["B1"].comment = Comment(commentaire, "Projet 2")
        for col, w in zip("ABCDEF", (7, 11, 16, 24, 16, 16)):
            ws.column_dimensions[col].width = w
        return {c: f"'{nom}'!${c}$2:${c}${der}" for c in "CEF"}

    rng = feuille_table("TD99", td.lx, "Table TD99 fournie (TD99.csv)")
    rng_vie = feuille_table("TV99", m.tables.vie.lx, f"Table vie : {m.tables.vie.nom}")
    loi_rentes = (m.tables.rentes.pour_generation(generation)
                  if isinstance(m.tables.rentes, TableGeneration) else m.tables.rentes)
    rng_rentes = feuille_table("TGEN99", loi_rentes.lx,
                               f"Table rentes : {loi_rentes.nom}. Sous le premier âge "
                               "observé, lx est prolongé par sa première valeur (non utilisé).")

    # --- Calcul ------------------------------------------------------------------
    ws = wb.create_sheet("Calcul")
    _ecrire(ws, "A1", "Recalcul pas à pas (formules de la note)", TITRE)
    _entetes(ws, 3, ["Point", "Âge", "Dx (TD99)", "Mx (TD99)", "Nx (TD99)", "Dx (TV99)",
                     "Dx (TGEN99)", "Nx (TGEN99)"])
    points = [("x", f"={X}"), ("x+k", f"={X}+{KK}"), ("x+k+1", "=B5+1"), ("x+n", f"={X}+{N}")]
    for r, (lib, age) in enumerate(points, start=4):
        _ecrire(ws, f"A{r}", lib)
        _ecrire(ws, f"B{r}", age, NOIR, "0")
        _ecrire(ws, f"C{r}", f"=INDEX({rng['C']},$B{r}+1)", NOIR, FMT_COEF)
        _ecrire(ws, f"D{r}", f"=INDEX({rng['E']},$B{r}+1)", NOIR, FMT_COEF)
        _ecrire(ws, f"E{r}", f"=INDEX({rng['F']},$B{r}+1)", NOIR, FMT_COEF)
        _ecrire(ws, f"F{r}", f"=INDEX({rng_vie['C']},$B{r}+1)", NOIR, FMT_COEF)
    _ecrire(ws, "G7", f"=INDEX({rng_rentes['C']},$B7+1)", NOIR, FMT_COEF)
    _ecrire(ws, "H7", f"=INDEX({rng_rentes['F']},$B7+1)", NOIR, FMT_COEF)

    _entetes(ws, 9, ["Grandeur", "Valeur", "Formule (note)"])
    calc = [
        # (ligne, libellé, formule Excel, format, formule lisible)
        (10, "Décès : (Mx − Mx+n)/Dx", "=(D4-D7)/C4", FMT_COEF, "§7.1"),
        (11, "Vie : Dx+n/Dx (TV99)", "=F7/F4", FMT_COEF, "§7.1"),
        (12, "ä(n)x = (Nx − Nx+n)/Dx", "=(E4-E7)/C4", FMT_COEF, "§6"),
        (13, "Prime unique pure", f"={K}*(B10+B11)", FMT_DT, "§7.1"),
        (14, "Prime unique d'inventaire", f"={K}*(B10+B11+{BETA}*B12)", FMT_DT, "§7.2"),
        (15, "Prime unique commerciale", f"=B14/((1-{ALPHA})*(1-{FEP}))", FMT_DT, "§7.3"),
        (16, "Prime annuelle pure", "=B13/B12", FMT_DT, "§7.4"),
        (17, "Prime annuelle d'inventaire", "=B14/B12", FMT_DT, "§7.5"),
        (18, "Prime annuelle commerciale", f"=B17/((1-{ALPHA})*(1-{FEP}))", FMT_DT, "§7.6"),
        (20, "Tarif unitaire en k", f"=(D5-D7)/C5+F7/F5+{BETA}*(E5-E7)/C5", FMT_COEF, "§8.1 / K"),
        (21, "Tarif unitaire en k+1", f"=(D6-D7)/C6+F7/F6+{BETA}*(E6-E7)/C6", FMT_COEF, "§8.1 / K"),
        (22, "ä(n−k)x+k", "=(E5-E7)/C5", FMT_COEF, "§8.2"),
        (23, "ä(n−k−1)x+k+1", "=(E6-E7)/C6", FMT_COEF, "§8.2"),
        (24, "kPM prime unique", f"={K}*B20", FMT_DT, "§8.1"),
        (25, "(k+1)PM prime unique", f"={K}*B21", FMT_DT, "§8.1"),
        (26, "kPM prime annuelle", "=B24-B17*B22", FMT_DT, "§8.2"),
        (27, "(k+1)PM prime annuelle", "=B25-B17*B23", FMT_DT, "§8.2"),
        (28, "PM prime unique au 31/12/2014", f"=(1-{T})*B24+{T}*B25", FMT_DT, "H05"),
        (29, "PM prime annuelle au 31/12/2014", f"=(1-{T})*(B26+B17)+{T}*B27", FMT_DT, "H05"),
        (31, "Frais de rachat FRA", f"=0.05-0.005*MIN({KK},10)", FMT_PCT, "§4"),
        (32, "Valeur de rachat (prime unique)", "=(1-B31)*B28", FMT_DT, "§11"),
        (33, "Valeur de rachat (prime annuelle)", "=(1-B31)*B29", FMT_DT, "§11"),
        (34, "Tarif unitaire interpolé", f"=(1-{T})*B20+{T}*B21", FMT_COEF, "H16"),
        (35, "Capital réduit (prime annuelle)", f"=(1-{FRE})*B29/B34", FMT_DT, "§12"),
        (37, "äx+n (rente viagère, TGEN99)", "=H7/G7", FMT_COEF, "§6, §9"),
        (38, "ä(d) (rente certaine)", f"=(1-(1+{I})^(-{D}))/(1-1/(1+{I}))", FMT_COEF, "§6"),
        (39, "Rente viagère au terme", f"={K}/((1+{GAMMA})*B37)", FMT_DT, "§9.1, H17"),
        (40, "Rente certaine au terme", f"={K}/((1+{GAMMA})*B38)", FMT_DT, "§9.2, H17"),
    ]
    for r, lib, f, fmt, ref in calc:
        _ecrire(ws, f"A{r}", lib)
        _ecrire(ws, f"B{r}", f, NOIR, fmt)
        _ecrire(ws, f"C{r}", ref, GRIS)
    for col, w in zip("ABCDE", (36, 18, 16, 16, 16)):
        ws.column_dimensions[col].width = w

    # --- Contrôle -------------------------------------------------------------
    ws = wb.create_sheet("Contrôle")
    _ecrire(ws, "A1", "Excel contre moteur Python", TITRE)
    _entetes(ws, 3, ["Grandeur", "Excel", "Moteur Python", "Écart absolu", "Écart relatif",
                     "Statut"])
    controles = [
        ("Prime unique pure", 13, "PU_pure"), ("Prime unique d'inventaire", 14, "PU_inventaire"),
        ("Prime unique commerciale", 15, "PU_commerciale"), ("Prime annuelle pure", 16, "PA_pure"),
        ("Prime annuelle d'inventaire", 17, "PA_inventaire"),
        ("Prime annuelle commerciale", 18, "PA_commerciale"),
        ("PM prime unique au 31/12/2014", 28, "PM_PU"), ("PM prime annuelle au 31/12/2014", 29, "PM_PA"),
        ("Valeur de rachat (prime unique)", 32, "VR_PU"), ("Valeur de rachat (prime annuelle)", 33, "VR_PA"),
        ("Capital réduit (prime annuelle)", 35, "Capital_reduit_PA"),
        ("Rente viagère au terme", 39, "Rente_viagere_terme"),
        ("Rente certaine au terme", 40, "Rente_certaine_terme"),
    ]
    for r, (lib, ligne, col) in enumerate(controles, start=4):
        _ecrire(ws, f"A{r}", lib)
        _ecrire(ws, f"B{r}", f"=Calcul!B{ligne}", Font(name=POLICE, color="008000"), FMT_DT)
        _ecrire(ws, f"C{r}", float(res[col]), BLEU, FMT_DT)
        _ecrire(ws, f"D{r}", f"=ABS(B{r}-C{r})", NOIR, "0.000000")
        _ecrire(ws, f"E{r}", f"=IF(C{r}=0,D{r},D{r}/ABS(C{r}))", NOIR, "0.00E+00")
        _ecrire(ws, f"F{r}", f'=IF(E{r}<0.000001,"OK","ÉCART")', GRAS)
    fin = 3 + len(controles)
    _ecrire(ws, f"A{fin + 2}", "Bilan", GRAS)
    _ecrire(ws, f"B{fin + 2}",
            f'=IF(COUNTIF(F4:F{fin},"OK")={len(controles)},"Tous les contrôles sont OK",'
            f'COUNTIF(F4:F{fin},"ÉCART")&" écart(s)")', GRAS)
    _ecrire(ws, f"A{fin + 4}", f"Colonne « Moteur Python » : valeurs exportées par "
            f"mixte.pipeline pour la police ID {int(res['id'])}.", GRIS)
    for col, w in zip("ABCDEF", (36, 18, 18, 14, 14, 10)):
        ws.column_dimensions[col].width = w
    for s in wb.worksheets:
        s.sheet_view.showGridLines = s.title in ("TD99", "TV99", "TGEN99")
        for row in s.iter_rows():
            for c in row:
                if c.font is None or c.font.name != POLICE:
                    c.font = Font(name=POLICE, bold=c.font.bold if c.font else False)
                c.alignment = Alignment(vertical="center")

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    chemin = OUTPUTS_DIR / f"verification_profil_{profil_id}.xlsx"
    wb.save(chemin)
    return chemin


if __name__ == "__main__":
    print(construire(int(sys.argv[1]) if len(sys.argv) > 1 else 4))
