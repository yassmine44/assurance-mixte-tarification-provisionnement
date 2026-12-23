"""Chaîne complète : PYTHONPATH=src python -m mixte

Phase 1 (données) -> Phase 2 (calcul + CSV) -> Phase 3 (validation, sensibilités,
classeurs Excel de vérification).
"""
from . import pipeline, rapport_donnees, validation, verification_excel


def main() -> None:
    rapport_donnees.run()
    pipeline.run()
    validation.run()
    for profil in (4, 31):
        print(verification_excel.construire(profil))


if __name__ == "__main__":
    main()
