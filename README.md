# Prévision de la consommation journalière d'électricité en France

Prévoir la consommation d'électricité au jour le jour est au cœur de l'approvisionnement en
énergie : c'est elle qui détermine les volumes à acheter ou à vendre sur les marchés. Ce projet
construit et compare plusieurs modèles de prévision à partir des **données ouvertes de RTE** et
des **températures quotidiennes**, avec des **intervalles de prévision** pour mesurer l'incertitude,
et un **rapport Excel** de synthèse.

![Prévisions sur la période de test](reports/3_previsions_test.png)

## Résultats

Les modèles apprennent sur 2016-2023 et sont évalués sur **1 035 jours jamais vus**
(janvier 2024 à octobre 2026).

| Modèle | Erreur moyenne (MAPE) | Erreur absolue moyenne | RMSE |
|---|---|---|---|
| Naïf (consommation de J-7) | 5,9 % | 75,6 GWh | 111,9 GWh |
| Régression linéaire (degrés-jours, calendrier) | 3,7 % | 41,9 GWh | 53,3 GWh |
| **XGBoost** | **2,1 %** | **25,6 GWh** | **32,8 GWh** |

- **XGBoost divise l'erreur par près de trois** par rapport à la méthode naïve. Son erreur mensuelle
  reste comprise entre 1,0 % et 4,6 %, alors que la régression linéaire monte jusqu'à 9,9 % en été :
  la relation entre température et consommation n'est pas linéaire (voir ci-dessous).
- **L'intervalle de prévision à 80 %** (XGBoost quantile) contient la consommation réelle
  **75 % des jours**, un peu moins que la cible de 80 % : les modèles sous-estiment légèrement la
  consommation récente (biais de -1,6 %), signe d'une reprise depuis la crise de 2022.

![Erreurs mensuelles](reports/4_erreurs_mensuelles.png)

## Ce que montrent les données

**La consommation est très sensible au froid.** En dessous de 15 °C environ, chaque degré en moins
ajoute en moyenne **47 GWh par jour**, soit **environ 2 GW** de puissance moyenne (estimation de la
régression linéaire). C'est cohérent avec RTE, qui évalue l'effet d'un degré de moins à environ
2 400 MW au moment de la pointe du soir en hiver. Au-delà de 20 °C, la climatisation fait remonter
légèrement la consommation.

![Thermosensibilité](reports/2_thermosensibilite.png)

**La crise énergétique de 2022 a fait baisser durablement la consommation.** À température et
calendrier égaux, la consommation est inférieure d'environ **80 GWh par jour depuis octobre 2022**,
soit environ 6 % de la consommation moyenne d'avant la crise.

**Le calendrier compte autant que la météo** : un dimanche consomme environ 150 GWh de moins qu'un
lundi, et un jour férié environ 120 GWh de moins qu'un jour ouvré.

![Évolution 2016-2026](reports/1_evolution_conso_temperature.png)

## Rapport Excel

[`reports/rapport_previsions.xlsx`](reports/rapport_previsions.xlsx) est conçu pour un reporting
régulier :

- **Synthèse** : indicateurs de chaque modèle, couverture de l'intervalle, thermosensibilité et
  graphique réel / prévu. Les indicateurs sont **calculés par formules Excel** (SUMPRODUCT,
  SUMXMY2…) à partir des prévisions détaillées : ils se mettent à jour si les données changent.
- **Prévisions** : les 1 035 jours de test avec la valeur réelle, les prévisions des trois modèles,
  les bornes de l'intervalle et les écarts.
- **Erreurs mensuelles** : erreur par mois et par modèle, avec graphique.
- **Méthodologie** : sources, contrôles qualité et limites.

## Données et méthode

**Sources (données ouvertes)**
- Consommation brute d'électricité RTE au pas demi-horaire, France métropolitaine hors Corse :
  jeu « Consommation quotidienne brute », Open Data Réseaux Énergies (ODRÉ).
- Températures quotidiennes par région : jeu « Température quotidienne régionale », Weathernews
  France / ODRÉ.

**Contrôles qualité**
- 33 horodatages en double supprimés (changements d'heure).
- 37 jours de température manquants (presque toujours le dernier jour du mois) : complétés par
  interpolation linéaire et signalés.
- Température nationale = moyenne des 12 régions métropolitaines hors Corse, pour respecter le
  périmètre de la consommation RTE.

**Variables**
- Météo : degrés-jours de chauffage (base 15 °C, avec un lissage pour l'inertie des bâtiments) et
  de climatisation (base 20 °C), températures minimale, maximale et de la veille.
- Calendrier : jour de la semaine, jours fériés, ponts, fêtes de fin d'année, saisonnalité.
- Événements : confinement du printemps 2020, sobriété énergétique depuis octobre 2022.

**Limite** : les prévisions utilisent la température observée. En conditions réelles, on
utiliserait la prévision de température de la veille, ce qui ajoute une part d'erreur.

## Structure du projet

```
prevision-conso-electricite/
├── data/                       # données ouvertes brutes et base journalière
├── src/
│   ├── config.py               # paramètres (périodes, seuils, modèles)
│   ├── donnees.py              # lecture, contrôles qualité, agrégation journalière
│   ├── variables.py            # variables météo et calendaires
│   ├── modeles.py              # naïf, régression linéaire, XGBoost, XGBoost quantile
│   ├── evaluation.py           # MAPE, RMSE, biais, couverture
│   ├── graphiques.py           # graphiques
│   ├── rapport_excel.py        # rapport Excel avec formules
│   └── main.py                 # point d'entrée
├── reports/                    # graphiques, métriques, prévisions, rapport Excel
└── requirements.txt
```

## Lancer le projet

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python -m src.main
```

## Pistes d'amélioration

- Utiliser les prévisions de température de la veille pour reproduire les conditions réelles.
- Passer au pas horaire pour prévoir la pointe du soir, la plus coûteuse à couvrir.
- Ajouter les vacances scolaires et la production solaire en autoconsommation.
- Recalibrer régulièrement le modèle pour suivre l'évolution des usages depuis la crise de 2022.
