"""
Point d'entrée : prévision de la consommation journalière d'électricité en France.

Usage (depuis la racine du projet) : python -m src.main
"""
import json

import pandas as pd

from src import config
from src.donnees import construire_base_journaliere
from src.evaluation import couverture, erreurs_mensuelles, indicateurs
from src.graphiques import (graphique_erreurs_mensuelles, graphique_evolution,
                            graphique_previsions, graphique_thermosensibilite)
from src.modeles import (entrainer_lineaire, entrainer_quantiles, entrainer_xgboost,
                         prevoir_naif, thermosensibilite)
from src.rapport_excel import creer_rapport_excel
from src.variables import VARIABLES_LINEAIRE, VARIABLES_XGB, ajouter_variables

NOMS = {"naif": "Naïf (J-7)", "lineaire": "Régression linéaire", "xgboost": "XGBoost"}


def main():
    print("[1/4] Préparation des données")
    base, controles = construire_base_journaliere()
    base.to_csv(config.FICHIER_JOURNALIER, encoding="utf-8")
    d = ajouter_variables(base)
    train = d[d.index < config.DEBUT_TEST]
    test = d[d.index >= config.DEBUT_TEST]
    print(f"  {controles['nb_jours']} jours ({controles['periode']}) | "
          f"apprentissage : {len(train)} jours | test : {len(test)} jours")

    print("[2/4] Entraînement des modèles")
    lineaire = entrainer_lineaire(train)
    xgboost = entrainer_xgboost(train)
    quantiles = entrainer_quantiles(train)

    previsions = pd.DataFrame(index=test.index)
    previsions["reel"] = test["conso_gwh"]
    previsions["temperature"] = test["temperature"]
    previsions["naif"] = prevoir_naif(d, test.index)
    previsions["lineaire"] = lineaire.predict(test[VARIABLES_LINEAIRE])
    previsions["xgboost"] = xgboost.predict(test[VARIABLES_XGB])
    q = quantiles.predict(test[VARIABLES_XGB])
    previsions["borne_basse"], previsions["borne_haute"] = q[:, 0], q[:, 2]

    print("[3/4] Évaluation sur la période de test")
    metriques = {
        "controles_qualite": controles,
        "periode_apprentissage": f"{train.index.min():%d/%m/%Y} - {train.index.max():%d/%m/%Y}",
        "periode_test": f"{test.index.min():%d/%m/%Y} - {test.index.max():%d/%m/%Y}",
        "modeles": {NOMS[m]: indicateurs(previsions["reel"], previsions[m]) for m in NOMS},
        "intervalle_80": couverture(previsions["reel"], previsions["borne_basse"],
                                    previsions["borne_haute"]),
        "thermosensibilite": thermosensibilite(lineaire),
        "conso_moyenne_test_gwh": round(float(previsions["reel"].mean()), 1),
    }
    print(pd.DataFrame(metriques["modeles"]).to_string())
    print("  Intervalle à 80 % :", metriques["intervalle_80"])
    print("  Thermosensibilité :", metriques["thermosensibilite"])

    config.DOSSIER_RAPPORTS.mkdir(exist_ok=True)
    config.FICHIER_METRIQUES.write_text(json.dumps(metriques, indent=2, ensure_ascii=False),
                                        encoding="utf-8")
    previsions.round(1).to_csv(config.FICHIER_PREVISIONS, encoding="utf-8")
    mensuel = erreurs_mensuelles(previsions, list(NOMS))

    print("[4/4] Graphiques et rapport Excel")
    graphique_evolution(d)
    graphique_thermosensibilite(d)
    graphique_previsions(previsions)
    graphique_erreurs_mensuelles(mensuel.rename(columns=NOMS))
    creer_rapport_excel(previsions, metriques, NOMS)
    print(f"  Sorties enregistrées dans {config.DOSSIER_RAPPORTS.resolve()}")


if __name__ == "__main__":
    main()
