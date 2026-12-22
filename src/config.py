"""Paramètres centralisés du projet de prévision de consommation d'électricité."""
from pathlib import Path

# --- Fichiers ----------------------------------------------------------------
DOSSIER_DONNEES = Path("data")
FICHIER_CONSO = DOSSIER_DONNEES / "consommation-quotidienne-brute.csv"
FICHIER_TEMPERATURE = DOSSIER_DONNEES / "temperature-quotidienne-regionale.csv"
FICHIER_JOURNALIER = DOSSIER_DONNEES / "conso_temperature_journalieres.csv"

DOSSIER_RAPPORTS = Path("reports")
FICHIER_METRIQUES = DOSSIER_RAPPORTS / "metriques.json"
FICHIER_PREVISIONS = DOSSIER_RAPPORTS / "previsions_test.csv"
FICHIER_EXCEL = DOSSIER_RAPPORTS / "rapport_previsions.xlsx"

# --- Périmètre ---------------------------------------------------------------
# La consommation RTE couvre la France métropolitaine hors Corse :
# la température nationale est la moyenne des 12 autres régions.
REGION_EXCLUE = "Corse"
DATE_DEBUT = "2016-01-01"           # début des données de température
DEBUT_TEST = "2024-01-01"           # apprentissage avant, test après

# --- Événements exceptionnels -------------------------------------------------
CONFINEMENT_2020 = ("2020-03-17", "2020-05-10")
DEBUT_SOBRIETE = "2022-10-01"       # crise énergétique et plan de sobriété

# --- Seuils des degrés-jours --------------------------------------------------
SEUIL_CHAUFFAGE = 15.0              # en dessous : besoin de chauffage
SEUIL_CLIMATISATION = 20.0          # au-dessus : besoin de climatisation

# --- Modèles ------------------------------------------------------------------
GRAINE = 42
PARAMETRES_XGB = {
    "n_estimators": 600,
    "max_depth": 4,
    "learning_rate": 0.03,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "random_state": GRAINE,
    "n_jobs": -1,
}
QUANTILES = (0.1, 0.5, 0.9)         # intervalle de prévision à 80 %
