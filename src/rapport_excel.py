"""Rapport Excel de synthèse : prévisions détaillées et indicateurs calculés par formules."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.config import FICHIER_EXCEL

POLICE = "Arial"
ENTETE = PatternFill("solid", fgColor="1F3B57")
CLAIR = PatternFill("solid", fgColor="EAF1F8")
BORD = Border(bottom=Side(style="thin", color="BBBBBB"))
FORMAT_GWH = '#,##0;-#,##0;"-"'
FORMAT_PCT = '0.0%;-0.0%;"-"'


def _police(gras=False, couleur="000000", taille=10):
    return Font(name=POLICE, bold=gras, color=couleur, size=taille)


def _entete(ws, ligne, titres):
    for j, titre in enumerate(titres, start=1):
        c = ws.cell(ligne, j, titre)
        c.font = _police(True, "FFFFFF")
        c.fill = ENTETE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[ligne].height = 32


def _feuille_previsions(wb, p: pd.DataFrame):
    ws = wb.create_sheet("Prévisions")
    _entete(ws, 1, ["Date", "Température (°C)", "Réel (GWh)", "Naïf J-7 (GWh)",
                    "Régression (GWh)", "XGBoost (GWh)", "Borne basse 80 % (GWh)",
                    "Borne haute 80 % (GWh)", "Écart XGBoost (GWh)", "Écart absolu (%)",
                    "Dans l'intervalle", "Mois"])
    for i, (date, r) in enumerate(p.iterrows(), start=2):
        ws.cell(i, 1, date.to_pydatetime()).number_format = "dd/mm/yyyy"
        valeurs = [r["temperature"], r["reel"], r["naif"], r["lineaire"], r["xgboost"],
                   r["borne_basse"], r["borne_haute"]]
        for j, v in enumerate(valeurs, start=2):
            c = ws.cell(i, j, round(float(v), 1))
            c.number_format = "0.0" if j == 2 else FORMAT_GWH
            c.font = _police(couleur="0000FF")          # données issues du modèle
        ws.cell(i, 9, f"=F{i}-C{i}").number_format = FORMAT_GWH
        ws.cell(i, 10, f"=ABS(I{i})/C{i}").number_format = FORMAT_PCT
        ws.cell(i, 11, f"=IF(AND(C{i}>=G{i},C{i}<=H{i}),1,0)")
        ws.cell(i, 12, date.strftime("%Y-%m"))
        for j in (9, 10, 11, 12):
            ws.cell(i, j).font = _police()
    ws.freeze_panes = "B2"
    for j, largeur in enumerate([12, 12, 11, 11, 12, 12, 13, 13, 12, 11, 11, 9], start=1):
        ws.column_dimensions[get_column_letter(j)].width = largeur
    ws.cell(1, 3).comment = Comment("Consommation brute d'électricité RTE, France métropolitaine "
                                    "hors Corse, agrégée par jour.", "Amadou Diallo")
    return ws, len(p) + 1


def _feuille_synthese(wb, derniere, metriques, noms):
    ws = wb.active
    ws.title = "Synthèse"
    ws["A1"] = "Prévision de la consommation journalière d'électricité en France"
    ws["A1"].font = _police(True, "1F3B57", 14)
    ws["A2"] = f"Période de test : {metriques['periode_test']} – données jamais vues par les modèles"
    ws["A2"].font = _police(couleur="555555")

    plage = lambda col: f"Prévisions!${col}$2:${col}${derniere}"
    reel = plage("C")
    _entete(ws, 4, ["Modèle", "MAPE (%)", "Erreur absolue moyenne (GWh)", "RMSE (GWh)", "Biais (GWh)"])
    for i, (cle, col) in enumerate([("naif", "D"), ("lineaire", "E"), ("xgboost", "F")], start=5):
        prev = plage(col)
        ws.cell(i, 1, noms[cle]).font = _police(True)
        ws.cell(i, 2, f"=SUMPRODUCT(ABS({prev}-{reel})/{reel})/COUNT({reel})").number_format = FORMAT_PCT
        ws.cell(i, 3, f"=SUMPRODUCT(ABS({prev}-{reel}))/COUNT({reel})").number_format = FORMAT_GWH
        ws.cell(i, 4, f"=SQRT(SUMXMY2({prev},{reel})/COUNT({reel}))").number_format = FORMAT_GWH
        ws.cell(i, 5, f"=AVERAGE({prev})-AVERAGE({reel})").number_format = FORMAT_GWH
        for j in range(1, 6):
            ws.cell(i, j).border = BORD
            if j > 1:
                ws.cell(i, j).font = _police()
    for j in range(1, 6):
        ws.cell(7, j).fill = CLAIR

    ws["A9"] = "Indicateurs clés"
    ws["A9"].font = _police(True, "1F3B57", 12)
    lignes = [
        ("Consommation moyenne sur la période de test (GWh/jour)", f"=AVERAGE({reel})", FORMAT_GWH, None),
        ("Couverture de l'intervalle de prévision à 80 %", f"=AVERAGE({plage('K')})", FORMAT_PCT,
         "Part des jours où la consommation réelle tombe entre les bornes basse et haute."),
        ("Largeur moyenne de l'intervalle (GWh)", f"=AVERAGE({plage('H')})-AVERAGE({plage('G')})",
         FORMAT_GWH, None),
        ("Thermosensibilité hivernale (GWh/jour pour 1 °C de moins)",
         metriques["thermosensibilite"]["gwh_par_jour_par_degre"], "0.0",
         "Valeur estimée par la régression linéaire (coefficient des degrés-jours de chauffage, "
         "base 15 °C), calculée en Python sur 2016-2023."),
        ("Thermosensibilité en puissance moyenne (GW pour 1 °C)", "=B13/24", "0.00", None),
        ("Effet estimé de la sobriété depuis octobre 2022 (GWh/jour)",
         metriques["thermosensibilite"]["effet_sobriete_gwh_par_jour"], FORMAT_GWH,
         "Coefficient de la variable « sobriété » dans la régression linéaire (calculé en Python)."),
    ]
    for i, (libelle, valeur, fmt, note) in enumerate(lignes, start=10):
        ws.cell(i, 1, libelle).font = _police()
        c = ws.cell(i, 2, valeur)
        c.number_format = fmt
        c.font = _police(True, "0000FF" if not str(valeur).startswith("=") else "000000")
        if note:
            c.comment = Comment(note, "Amadou Diallo")
        ws.cell(i, 1).border = ws.cell(i, 2).border = BORD
    ws["A17"] = "Lecture : en bleu, valeurs issues des modèles Python ; en noir, valeurs recalculées par formule."
    ws["A17"].font = _police(couleur="777777", taille=9)
    ws.column_dimensions["A"].width = 58
    for col in "BCDE":
        ws.column_dimensions[col].width = 16
    return ws


def _feuille_mensuelle(wb, derniere, mois):
    ws = wb.create_sheet("Erreurs mensuelles")
    _entete(ws, 1, ["Mois", "Consommation réelle moyenne (GWh/jour)", "MAPE naïf (%)",
                    "MAPE régression (%)", "MAPE XGBoost (%)"])
    p = lambda col: f"Prévisions!${col}$2:${col}${derniere}"
    for i, m in enumerate(mois, start=2):
        ws.cell(i, 1, m).font = _police()
        cond = f"({p('L')}=$A{i})"
        ws.cell(i, 2, f"=AVERAGEIF({p('L')},$A{i},{p('C')})").number_format = FORMAT_GWH
        for j, col in zip((3, 4, 5), "DEF"):
            ws.cell(i, j, f"=SUMPRODUCT({cond}*ABS({p(col)}-{p('C')})/{p('C')})/COUNTIF({p('L')},$A{i})"
                    ).number_format = FORMAT_PCT
        for j in range(2, 6):
            ws.cell(i, j).font = _police()
    ws.column_dimensions["A"].width = 10
    for col in "BCDE":
        ws.column_dimensions[col].width = 18

    graphique = LineChart()
    graphique.title = "Erreur mensuelle de prévision (MAPE)"
    graphique.y_axis.title = "MAPE"
    graphique.y_axis.number_format = "0%"
    graphique.add_data(Reference(ws, min_col=3, max_col=5, min_row=1, max_row=len(mois) + 1),
                       titles_from_data=True)
    graphique.set_categories(Reference(ws, min_col=1, min_row=2, max_row=len(mois) + 1))
    graphique.height, graphique.width = 9, 22
    _finir_graphique(graphique)
    ws.add_chart(graphique, "G2")


def _graphique_previsions(ws_synthese, ws_prev, derniere):
    graphique = LineChart()
    graphique.title = "Consommation réelle et prévision XGBoost (GWh/jour)"
    graphique.add_data(Reference(ws_prev, min_col=3, min_row=1, max_row=derniere), titles_from_data=True)
    graphique.add_data(Reference(ws_prev, min_col=6, min_row=1, max_row=derniere), titles_from_data=True)
    graphique.set_categories(Reference(ws_prev, min_col=1, min_row=2, max_row=derniere))
    graphique.x_axis.number_format = "mm/yyyy"
    graphique.x_axis.tickLblSkip = 90
    for serie, couleur in zip(graphique.series, ["000000", "2F6DB3"]):
        serie.graphicalProperties.line.solidFill = couleur
        serie.graphicalProperties.line.width = 9000
        serie.smooth = False
    graphique.height, graphique.width = 9, 26
    _finir_graphique(graphique)
    ws_synthese.add_chart(graphique, "A19")


def _finir_graphique(graphique):
    graphique.roundedCorners = False
    graphique.legend.position = "b"
    graphique.legend.overlay = False
    graphique.title.overlay = False
    graphique.x_axis.delete = False
    graphique.y_axis.delete = False


def _feuille_methodologie(wb, metriques):
    ws = wb.create_sheet("Méthodologie")
    c = metriques["controles_qualite"]
    textes = [
        ("Méthodologie", True),
        ("Données", True),
        (f"Consommation brute d'électricité RTE au pas demi-horaire ({c['lignes_demi_horaires']:,} lignes), "
         "agrégée par jour : puissance moyenne x 24 h.".replace(",", " "), False),
        ("Température : moyenne journalière des 12 régions métropolitaines (hors Corse, comme la "
         "consommation RTE).", False),
        ("Contrôles qualité", True),
        (f"{c['horodatages_en_double']} horodatages en double supprimés (changements d'heure).", False),
        (f"{c['jours_temperature_manquants']} jours de température manquants (souvent le dernier jour "
         "du mois) : complétés par interpolation linéaire.", False),
        ("Modèles", True),
        ("Naïf : consommation du même jour une semaine plus tôt (référence).", False),
        ("Régression linéaire : degrés-jours de chauffage (base 15 °C) et de climatisation (base 20 °C), "
         "jour de la semaine, jours fériés et ponts, saison, confinement 2020, sobriété depuis octobre 2022.",
         False),
        ("XGBoost : mêmes informations, effets non linéaires ; version quantile pour l'intervalle à 80 %.",
         False),
        (f"Apprentissage : {metriques['periode_apprentissage']}. Test : {metriques['periode_test']}.", False),
        ("Limite", True),
        ("Les prévisions utilisent la température observée ; en conditions réelles, on utiliserait la "
         "température prévue par Météo-France, ce qui ajoute une erreur.", False),
    ]
    for i, (texte, titre) in enumerate(textes, start=1):
        cell = ws.cell(i, 1, texte)
        cell.font = _police(titre, "1F3B57" if titre else "000000", 12 if i == 1 else 10)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 110


def creer_rapport_excel(previsions: pd.DataFrame, metriques: dict, noms: dict):
    wb = Workbook()
    ws_prev, derniere = _feuille_previsions(wb, previsions)
    ws_synth = _feuille_synthese(wb, derniere, metriques, noms)
    _feuille_mensuelle(wb, derniere, sorted(previsions.index.strftime("%Y-%m").unique()))
    _graphique_previsions(ws_synth, ws_prev, derniere)
    _feuille_methodologie(wb, metriques)
    wb.move_sheet("Synthèse", offset=-wb.index(wb["Synthèse"]))
    wb.save(FICHIER_EXCEL)
