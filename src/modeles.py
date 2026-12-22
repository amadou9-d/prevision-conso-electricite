"""Modèles de prévision de la consommation journalière."""
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.linear_model import LinearRegression

from src.config import PARAMETRES_XGB, QUANTILES
from src.variables import VARIABLES_LINEAIRE, VARIABLES_XGB


def prevoir_naif(base: pd.DataFrame, index_test) -> np.ndarray:
    """Référence : la consommation du même jour de la semaine précédente (J-7)."""
    return base["conso_gwh"].shift(7).loc[index_test].to_numpy()


def entrainer_lineaire(train: pd.DataFrame) -> LinearRegression:
    """Régression linéaire : degrés-jours, calendrier et événements exceptionnels."""
    return LinearRegression().fit(train[VARIABLES_LINEAIRE], train["conso_gwh"])


def entrainer_xgboost(train: pd.DataFrame) -> xgb.XGBRegressor:
    """Gradient boosting : capte les effets non linéaires (température, saison, calendrier)."""
    modele = xgb.XGBRegressor(objective="reg:squarederror", **PARAMETRES_XGB)
    return modele.fit(train[VARIABLES_XGB], train["conso_gwh"])


def entrainer_quantiles(train: pd.DataFrame) -> xgb.XGBRegressor:
    """XGBoost quantile : bornes basse (10 %), médiane et haute (90 %) de la prévision."""
    modele = xgb.XGBRegressor(objective="reg:quantileerror",
                              quantile_alpha=np.array(QUANTILES), **PARAMETRES_XGB)
    return modele.fit(train[VARIABLES_XGB], train["conso_gwh"])


def thermosensibilite(modele: LinearRegression) -> dict:
    """Hausse de consommation pour 1 °C de moins en hiver (coefficient des degrés-jours)."""
    coef = dict(zip(VARIABLES_LINEAIRE, modele.coef_))
    gwh_par_jour = coef["dj_chauffage"]
    return {"gwh_par_jour_par_degre": round(float(gwh_par_jour), 1),
            "gw_par_degre": round(float(gwh_par_jour / 24), 2),
            "effet_sobriete_gwh_par_jour": round(float(coef["sobriete"]), 1),
            "effet_dimanche_gwh_par_jour": round(float(coef["dimanche"]), 1)}
