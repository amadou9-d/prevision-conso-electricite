"""Indicateurs de qualité des prévisions."""
import numpy as np
import pandas as pd


def indicateurs(reel, prevu) -> dict:
    reel, prevu = np.asarray(reel), np.asarray(prevu)
    erreur = prevu - reel
    return {
        "mape_pct": round(float(np.mean(np.abs(erreur) / reel) * 100), 2),
        "mae_gwh": round(float(np.mean(np.abs(erreur))), 1),
        "rmse_gwh": round(float(np.sqrt(np.mean(erreur ** 2))), 1),
        "biais_gwh": round(float(np.mean(erreur)), 1),
    }


def couverture(reel, borne_basse, borne_haute) -> dict:
    reel = np.asarray(reel)
    dedans = (reel >= borne_basse) & (reel <= borne_haute)
    return {"couverture_pct": round(float(dedans.mean() * 100), 1),
            "largeur_moyenne_gwh": round(float(np.mean(borne_haute - borne_basse)), 1)}


def erreurs_mensuelles(previsions: pd.DataFrame, colonnes) -> pd.DataFrame:
    """MAPE par mois pour chaque modèle."""
    p = previsions.copy()
    p["mois"] = p.index.to_period("M")
    return p.groupby("mois").apply(
        lambda g: pd.Series({c: np.mean(np.abs(g[c] - g["reel"]) / g["reel"]) * 100 for c in colonnes}),
        include_groups=False).round(2)
