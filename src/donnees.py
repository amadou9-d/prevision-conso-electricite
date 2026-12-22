"""Lecture, contrôle et agrégation journalière des données."""
import numpy as np
import pandas as pd

from src.config import (DATE_DEBUT, FICHIER_CONSO, FICHIER_TEMPERATURE, REGION_EXCLUE)

COL_CONSO = "Consommation brute électricité (MW) - RTE"


def consommation_journaliere(chemin=FICHIER_CONSO) -> pd.DataFrame:
    """Consommation d'électricité journalière en GWh à partir des données demi-horaires."""
    brut = pd.read_csv(chemin, sep=";", usecols=["Date - Heure", "Date", COL_CONSO, "Statut - RTE"])
    controles = {"lignes_demi_horaires": len(brut),
                 "horodatages_en_double": int(brut["Date - Heure"].duplicated().sum())}
    brut = brut.drop_duplicates("Date - Heure")
    brut["date"] = pd.to_datetime(brut["Date"], format="%d/%m/%Y")

    jour = brut.groupby("date").agg(puissance_moyenne_mw=(COL_CONSO, "mean"),
                                    nb_points=(COL_CONSO, "size"),
                                    statut=("Statut - RTE", "first"))
    # Énergie du jour = puissance moyenne x 24 h (robuste aux changements d'heure)
    jour["conso_gwh"] = jour["puissance_moyenne_mw"] * 24 / 1000
    controles["jours_incomplets"] = int((jour["nb_points"] < 46).sum())
    return jour[jour.index >= DATE_DEBUT], controles


def temperature_nationale(chemin=FICHIER_TEMPERATURE) -> pd.DataFrame:
    """Température moyenne journalière des 12 régions couvertes par la consommation RTE."""
    t = pd.read_csv(chemin, sep=";")
    t = t[t["Région"] != REGION_EXCLUE]
    t["date"] = pd.to_datetime(t["Date"])
    nat = t.groupby("date")[["TMin (°C)", "TMax (°C)", "TMoy (°C)"]].mean()
    nat.columns = ["tmin", "tmax", "temperature"]

    calendrier = pd.date_range(nat.index.min(), nat.index.max(), freq="D")
    manquants = calendrier.difference(nat.index)
    nat = nat.reindex(calendrier)
    nat["temperature_interpolee"] = nat["temperature"].isna().astype(int)
    nat[["tmin", "tmax", "temperature"]] = nat[["tmin", "tmax", "temperature"]].interpolate()
    nat.index.name = "date"
    return nat, {"jours_temperature_manquants": len(manquants),
                 "exemples_jours_manquants": [d.strftime("%Y-%m-%d") for d in manquants[:5]]}


def construire_base_journaliere():
    """Fusionne consommation et température ; renvoie la base et les contrôles qualité."""
    conso, ctrl_conso = consommation_journaliere()
    temp, ctrl_temp = temperature_nationale()
    base = conso.join(temp, how="inner")
    controles = {**ctrl_conso, **ctrl_temp,
                 "periode": f"{base.index.min():%d/%m/%Y} - {base.index.max():%d/%m/%Y}",
                 "nb_jours": len(base),
                 "conso_manquante": int(base["conso_gwh"].isna().sum())}
    assert controles["conso_manquante"] == 0
    assert base.index.is_unique and np.all(np.diff(base.index.values).astype("timedelta64[D]").astype(int) == 1)
    return base, controles
