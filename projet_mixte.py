import csv
from datetime import datetime

import xlrd
with open("Base Mixte/Mixte.csv", encoding="utf-8-sig", newline="") as fichier:
    contrats = csv.DictReader(fichier, delimiter=";")
    premier_contrat = next(contrats)
    print(premier_contrat)

format_date = "%d/%m/%Y"

naissance = datetime.strptime(premier_contrat["Date naissance"], format_date).date()
effet = datetime.strptime(premier_contrat["Date effet"], format_date).date()
fin = datetime.strptime(premier_contrat["Date fin effet"], format_date).date()
age = effet.year - naissance.year
if (effet.month, effet.day) < (naissance.month, naissance.day):
    age -= 1

duree = fin.year - effet.year

print(f"Âge à la souscription : {age} ans")
print(f"Durée du contrat : {duree} ans")

td99 = {}

with open("TD99.csv", encoding="utf-8-sig", newline="") as fichier:
    lecteur = csv.reader(fichier, delimiter=";")

    for age_table, survivants in lecteur:
        td99[int(age_table)] = int(survivants)

print(f"Survivants à 45 ans : {td99[45]}")
print(f"Survivants à 46 ans : {td99[46]}")
survivants_depart = td99[age]
survivants_suivants = td99[age + 1]

deces = survivants_depart - survivants_suivants
probabilite_deces = deces / survivants_depart

print(f"Décès dans la table entre {age} et {age + 1} ans : {deces}")
print(f"Probabilité de décès : {probabilite_deces:.6f}")
print(f"Probabilité en pourcentage : {probabilite_deces:.4%}")

capital = float(premier_contrat["Capital"])
taux_technique = 0.04

montant_probable = capital * probabilite_deces
facteur_actualisation = (1 + taux_technique) ** (-0.5)
contribution_annee_1 = montant_probable * facteur_actualisation

print(f"Montant probable avant actualisation : {montant_probable:.2f}")
print(f"Contribution de la première année : {contribution_annee_1:.2f}")
prime_pure_deces = 0.0
survivants_souscription = td99[age]

for annee in range(duree):
    age_annee = age + annee
    deces_annee = td99[age_annee] - td99[age_annee + 1]
    probabilite_annee = deces_annee / survivants_souscription

    temps_versement = annee + 0.5
    actualisation = (1 + taux_technique) ** (-temps_versement)
    contribution = capital * probabilite_annee * actualisation

    prime_pure_deces += contribution
    print(f"Année {annee + 1}, âge {age_annee} : {contribution:.2f}")

print(f"Prime pure décès sur {duree} ans : {prime_pure_deces:.2f}")

classeur = xlrd.open_workbook("Tables-Moments-2022.xls")
feuille = classeur.sheet_by_name("Tables")

entetes = feuille.row_values(0)
colonne_age = entetes.index("x")
colonne_tv99 = entetes.index("TV 99")

tv99 = {}
for numero_ligne in range(1, feuille.nrows):
    age_table = int(feuille.cell_value(numero_ligne, colonne_age))
    survivants = int(feuille.cell_value(numero_ligne, colonne_tv99))
    tv99[age_table] = survivants

age_terme = age + duree
print(f"TV99, survivants à {age} ans : {tv99[age]}")
print(f"TV99, survivants à {age_terme} ans : {tv99[age_terme]}")
probabilite_survie = tv99[age_terme] / tv99[age]
actualisation_terme = (1 + taux_technique) ** (-duree)
prime_pure_vie = capital * probabilite_survie * actualisation_terme

print(f"Probabilité de survie jusqu'au terme : {probabilite_survie:.4%}")
print(f"Valeur de la garantie vie : {prime_pure_vie:.2f}")
prime_pure_mixte = prime_pure_deces + prime_pure_vie
print(f"Prime pure mixte de la police 1 : {prime_pure_mixte:.2f}")
taux_gestion = 0.0005  # 0,05 %
frais_gestion_annuels = capital * taux_gestion

frais_gestion_actualises = 0.0
for annee in range(duree):
    frais_gestion_actualises += frais_gestion_annuels / (1 + taux_technique) ** annee

prime_inventaire = prime_pure_mixte + frais_gestion_actualises

print(f"Frais de gestion par an : {frais_gestion_annuels:.2f}")
print(f"Total des frais de gestion actualisés : {frais_gestion_actualises:.2f}")
print(f"Prime unique d'inventaire : {prime_inventaire:.2f}")
taux_acquisition = 0.15
taux_encaissement = 0.01

coefficient_net = (1 - taux_acquisition) * (1 - taux_encaissement)
prime_commerciale = prime_inventaire / coefficient_net

print(f"Prime unique commerciale : {prime_commerciale:.2f}")
age_dernier_anniversaire = age + duree - 1

q_deces = (
    td99[age_dernier_anniversaire] - td99[age_dernier_anniversaire + 1]
) / td99[age_dernier_anniversaire]

p_survie = tv99[age_dernier_anniversaire + 1] / tv99[age_dernier_anniversaire]

provision_deces = capital * q_deces / (1 + taux_technique) ** 0.5
provision_vie = capital * p_survie / (1 + taux_technique)
provision_gestion = capital * taux_gestion

provision_anniversaire = provision_deces + provision_vie + provision_gestion

print(f"Âge au dernier anniversaire : {age_dernier_anniversaire}")
print(f"Provision au 01/11/2014 : {provision_anniversaire:.2f}")
date_inventaire = datetime(2014, 12, 31).date()
dernier_anniversaire = fin.replace(year=fin.year - 1)

jours_ecoules = (date_inventaire - dernier_anniversaire).days
jours_periode = (fin - dernier_anniversaire).days
poids = jours_ecoules / jours_periode

provision_terme_avant_versement = capital
provision_inventaire = (
    (1 - poids) * provision_anniversaire
    + poids * provision_terme_avant_versement
)

print(f"Prorata : {jours_ecoules}/{jours_periode}")
print(f"Provision mathématique au 31/12/2014 : {provision_inventaire:.2f}")
anciennete = dernier_anniversaire.year - effet.year
taux_frais_rachat = 0.05 - 0.005 * min(anciennete, 10)
valeur_rachat = provision_inventaire * (1 - taux_frais_rachat)

print(f"Ancienneté du contrat : {anciennete} ans")
print(f"Taux des frais de rachat : {taux_frais_rachat:.2%}")
print(f"Valeur de rachat au 31/12/2014 : {valeur_rachat:.2f}")
tarif_unitaire_anniversaire = provision_anniversaire / capital
tarif_unitaire_terme = 1.0

tarif_unitaire_inventaire = (
    (1 - poids) * tarif_unitaire_anniversaire
    + poids * tarif_unitaire_terme
)

print(f"Tarif par unité de capital au 31/12/2014 : {tarif_unitaire_inventaire:.6f}")
taux_frais_reduction = 0.15

provision_apres_frais = provision_inventaire * (1 - taux_frais_reduction)
capital_reduit = provision_apres_frais / tarif_unitaire_inventaire

print(f"Provision disponible après frais : {provision_apres_frais:.2f}")
print(f"Capital réduit au 31/12/2014 : {capital_reduit:.2f}")
taux_technique = 0.04
taux_gestion = 0.0005
v = 1 / (1 + taux_technique)
date_inventaire = datetime(2014, 12, 31).date()


def valeurs_unitaires(age, duree, *, gestion_avec_survie=False):
    deces = 0.0
    gestion = 0.0

    for annee in range(duree):
        age_annee = age + annee
        nombre_deces = td99[age_annee] - td99[age_annee + 1]
        deces += (nombre_deces / td99[age]) * v ** (annee + 0.5)
        frais_annee = taux_gestion * v ** annee
        if gestion_avec_survie:
            frais_annee *= tv99[age_annee] / tv99[age]
        gestion += frais_annee

    vie = (tv99[age + duree] / tv99[age]) * v ** duree
    return deces, vie, gestion
def calculer_police(police):
    identifiant = police["ID"]
    naissance = datetime.strptime(police["Date naissance"], "%d/%m/%Y").date()
    effet = datetime.strptime(police["Date effet"], "%d/%m/%Y").date()
    fin = datetime.strptime(police["Date fin effet"], "%d/%m/%Y").date()
    capital = float(police["Capital"].replace(",", "."))

    age = effet.year - naissance.year
    if (effet.month, effet.day) < (naissance.month, naissance.day):
        age -= 1

    if (fin.month, fin.day) != (effet.month, effet.day):
        raise ValueError(f"Police {identifiant} : durée non entière en années")

    duree = fin.year - effet.year
    if not effet <= date_inventaire < fin:
        raise ValueError(f"Police {identifiant} : hors période de couverture")

    # Primes uniques à la souscription
    deces, vie, gestion = valeurs_unitaires(age, duree)
    prime_pure = capital * (deces + vie)
    prime_inventaire = prime_pure + capital * gestion
    prime_commerciale = prime_inventaire / ((1 - 0.15) * (1 - 0.01))

    # Anniversaires qui encadrent le 31/12/2014
    anciennete = date_inventaire.year - effet.year
    if (date_inventaire.month, date_inventaire.day) < (effet.month, effet.day):
        anciennete -= 1

    dernier = effet.replace(year=effet.year + anciennete)
    prochain = effet.replace(year=effet.year + anciennete + 1)
    poids = (date_inventaire - dernier).days / (prochain - dernier).days

    age_dernier = age + anciennete
    restant = duree - anciennete
    tarif_dernier = sum(
        valeurs_unitaires(age_dernier, restant, gestion_avec_survie=True)
    )
    if restant == 1:
        tarif_prochain = 1.0
    else:
        tarif_prochain = sum(
            valeurs_unitaires(age_dernier + 1, restant - 1, gestion_avec_survie=True)
        )

    tarif_inventaire = (1 - poids) * tarif_dernier + poids * tarif_prochain
    provision = capital * tarif_inventaire

    taux_rachat = 0.05 - 0.005 * min(anciennete, 10)
    rachat = provision * (1 - taux_rachat)
    capital_reduit = provision * (1 - 0.15) / tarif_inventaire

    return (
        prime_pure, prime_inventaire, prime_commerciale,
        provision, rachat, capital_reduit,
    )
with open("Base Mixte/Mixte.csv", encoding="utf-8-sig", newline="") as fichier:
    contrats = csv.DictReader(fichier, delimiter=";")
    nom_sortie = "Classe5INFINI2_groupe04.csv"
nombre_polices = 0

with (
    open("Base Mixte/Mixte.csv", encoding="utf-8-sig", newline="") as entree,
    open(nom_sortie, "w", encoding="utf-8-sig", newline="") as sortie,
):
    contrats = csv.DictReader(entree, delimiter=";")
    resultat_csv = csv.writer(sortie, delimiter=";")

    resultat_csv.writerow([
        "ID",
        "Prime unique pure",
        "Prime unique inventaire",
        "Prime unique commerciale",
        "Provision au 31/12/2014",
        "Rachat au 31/12/2014",
        "Capital réduit au 31/12/2014",
    ])

    for police in contrats:
        montants = calculer_police(police)
        montants_csv = [f"{montant:.2f}".replace(".", ",") for montant in montants]
        resultat_csv.writerow([police["ID"], *montants_csv])
        nombre_polices += 1

print(f"{nombre_polices} polices exportées dans {nom_sortie}")
    