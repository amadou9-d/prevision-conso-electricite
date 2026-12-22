"""Variables explicatives : météo, calendrier et événements exceptionnels."""
import holidays
import numpy as np
import pandas as pd

from src.config import (CONFINEMENT_2020, DEBUT_SOBRIETE, SEUIL_CHAUFFAGE,
                        SEUIL_CLIMATISATION)

JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def ajouter_variables(base: pd.DataFrame) -> pd.DataFrame:
    d = base.copy()
    idx = d.index

    # Météo : degrés-jours et inertie thermique des bâtiments
    d["temperature_lissee"] = d["temperature"].ewm(alpha=0.5).mean()
    d["dj_chauffage"] = np.maximum(SEUIL_CHAUFFAGE - d["temperature_lissee"], 0)
    d["dj_climatisation"] = np.maximum(d["temperature"] - SEUIL_CLIMATISATION, 0)
    d["temperature_veille"] = d["temperature"].shift(1).bfill()

    # Calendrier
    feries = holidays.France(years=range(idx.year.min(), idx.year.max() + 1))
    d["ferie"] = idx.isin(pd.to_datetime(list(feries.keys()))).astype(int)
    d["jour_semaine"] = idx.dayofweek
    # Pont : lundi ou vendredi collé à un jour férié
    d["pont"] = (((d["jour_semaine"] == 0) & d["ferie"].shift(-1, fill_value=0).astype(bool)) |
                 ((d["jour_semaine"] == 4) & d["ferie"].shift(1, fill_value=0).astype(bool))).astype(int)
    d["mois"] = idx.month
    d["jour_annee_sin"] = np.sin(2 * np.pi * idx.dayofyear / 365.25)
    d["jour_annee_cos"] = np.cos(2 * np.pi * idx.dayofyear / 365.25)
    d["fetes_fin_annee"] = (((idx.month == 12) & (idx.day >= 24)) |
                            ((idx.month == 1) & (idx.day <= 2))).astype(int)

    # Événements exceptionnels
    d["confinement"] = ((idx >= CONFINEMENT_2020[0]) & (idx <= CONFINEMENT_2020[1])).astype(int)
    d["sobriete"] = (idx >= DEBUT_SOBRIETE).astype(int)
    for j, nom in enumerate(JOURS):
        d[nom] = (d["jour_semaine"] == j).astype(int)
    return d


# Variables de la régression linéaire (modèle lisible, coefficients interprétables)
VARIABLES_LINEAIRE = (["dj_chauffage", "dj_climatisation", "ferie", "pont", "fetes_fin_annee",
                       "confinement", "sobriete", "jour_annee_sin", "jour_annee_cos"]
                      + JOURS[1:])            # lundi = référence

# Variables du modèle XGBoost
VARIABLES_XGB = ["temperature", "temperature_lissee", "temperature_veille", "tmin", "tmax",
                 "jour_semaine", "ferie", "pont", "fetes_fin_annee", "jour_annee_sin",
                 "jour_annee_cos", "mois", "confinement", "sobriete"]
