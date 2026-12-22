"""Graphiques du projet (matplotlib)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from src.config import DEBUT_SOBRIETE, DOSSIER_RAPPORTS

BLEU, ORANGE, GRIS, ROUGE = "#2f6db3", "#e39b2d", "#7f8c8d", "#c0392b"
SOURCE = "Sources : RTE / ODRÉ (consommation), Weathernews France / ODRÉ (températures)."


def _finaliser(fig, nom):
    fig.text(0.01, 0.005, SOURCE, fontsize=8, color="grey")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(DOSSIER_RAPPORTS / nom, dpi=150)
    plt.close(fig)


def graphique_evolution(d: pd.DataFrame):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})
    ax1.plot(d.index, d["conso_gwh"], color=BLEU, alpha=0.25, lw=0.6, label="Consommation journalière")
    ax1.plot(d.index, d["conso_gwh"].rolling(30, center=True).mean(), color=BLEU, lw=2,
             label="Moyenne mobile 30 jours")
    ax1.axvline(pd.Timestamp(DEBUT_SOBRIETE), color=ROUGE, ls="--", lw=1)
    ax1.text(pd.Timestamp(DEBUT_SOBRIETE), ax1.get_ylim()[1] * 0.97, " crise énergétique\n et sobriété",
             color=ROUGE, fontsize=9, va="top")
    ax1.set_ylabel("GWh par jour")
    ax1.set_title("Consommation d'électricité en France et température, 2016-2026", fontweight="bold")
    ax1.legend(loc="lower left", fontsize=9)
    ax1.grid(alpha=0.3)
    ax2.plot(d.index, d["temperature"], color=ORANGE, lw=0.6)
    ax2.set_ylabel("Température (°C)")
    ax2.grid(alpha=0.3)
    _finaliser(fig, "1_evolution_conso_temperature.png")


def graphique_thermosensibilite(d: pd.DataFrame):
    ouvres = d[(d["jour_semaine"] < 5) & (d["ferie"] == 0)]
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    for nom, sel, couleur in [("Avant la crise de 2022", ouvres["sobriete"] == 0, GRIS),
                              ("Depuis octobre 2022", ouvres["sobriete"] == 1, BLEU)]:
        ax.scatter(ouvres.loc[sel, "temperature"], ouvres.loc[sel, "conso_gwh"], s=6,
                   alpha=0.4, color=couleur, label=nom)
    ax.set_xlabel("Température moyenne nationale (°C)")
    ax.set_ylabel("Consommation (GWh par jour)")
    ax.set_title("Thermosensibilité : la consommation grimpe quand il fait froid\n(jours ouvrés)",
                 fontweight="bold")
    ax.legend(markerscale=3)
    ax.grid(alpha=0.3)
    _finaliser(fig, "2_thermosensibilite.png")


def graphique_previsions(p: pd.DataFrame):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7.5))
    for ax, donnees, titre in [
        (ax1, p, "Période de test complète"),
        (ax2, p.loc["2025-01-01":"2025-02-28"], "Zoom : janvier et février 2025"),
    ]:
        ax.fill_between(donnees.index, donnees["borne_basse"], donnees["borne_haute"],
                        color=BLEU, alpha=0.2, label="Intervalle de prévision à 80 %")
        ax.plot(donnees.index, donnees["reel"], color="black", lw=1, label="Consommation réelle")
        ax.plot(donnees.index, donnees["xgboost"], color=BLEU, lw=1, label="Prévision XGBoost")
        ax.set_title(titre, fontsize=11)
        ax.set_ylabel("GWh par jour")
        ax.grid(alpha=0.3)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m"))
    ax1.legend(loc="upper right", fontsize=9)
    fig.suptitle("Prévision de la consommation journalière (données jamais vues par le modèle)",
                 fontweight="bold")
    _finaliser(fig, "3_previsions_test.png")


def graphique_erreurs_mensuelles(mensuel: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(11, 4.5))
    x = mensuel.index.astype(str)
    for col, couleur in zip(mensuel.columns, [GRIS, ORANGE, BLEU]):
        ax.plot(x, mensuel[col], marker="o", ms=3, color=couleur, label=col)
    ax.set_ylabel("Erreur moyenne absolue (%)")
    ax.set_title("Erreur de prévision par mois et par modèle (MAPE)", fontweight="bold")
    ax.set_xticks(range(0, len(x), 3))
    ax.set_xticklabels(x[::3], rotation=45, ha="right", fontsize=8)
    ax.legend()
    ax.grid(alpha=0.3)
    _finaliser(fig, "4_erreurs_mensuelles.png")
