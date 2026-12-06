"""Calcul des indicateurs, partagé par le notebook et le tableau de bord.

Les définitions (usager gravement touché, accident grave, taux de gravité) sont
celles de docs/questions.md.
"""

import json
from pathlib import Path

import pandas as pd
from scipy.stats import chi2_contingency

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

GRAVE = [2, 3]  # tué ou blessé hospitalisé

LIBELLES_AGG = {1: "Hors agglomération", 2: "En agglomération"}
LIBELLES_CATR = {
    1: "Autoroute",
    2: "Route nationale",
    3: "Route départementale",
    4: "Voie communale",
    5: "Hors réseau public",
    6: "Parking public",
    7: "Route de métropole urbaine",
    9: "Autre",
}
NOMS_DEPARTEMENTS = {
    "75": "Paris",
    "77": "Seine-et-Marne",
    "78": "Yvelines",
    "91": "Essonne",
    "92": "Hauts-de-Seine",
    "93": "Seine-Saint-Denis",
    "94": "Val-de-Marne",
    "95": "Val-d'Oise",
}


# Définitions communes à tous les axes


def accidents_graves(usagers):
    """Num_Acc des accidents comptant au moins un usager tué ou hospitalisé."""
    return set(usagers.loc[usagers["grav"].isin(GRAVE), "Num_Acc"])


def usagers_contexte(tables):
    """Usagers enrichis des colonnes de l'accident (caractéristiques) et du lieu."""
    caracteristiques = tables["caracteristiques"][
        ["Num_Acc", "an", "mois", "jour", "heure", "dep", "agg", "lum", "atm", "col"]
    ]
    lieux = tables["lieux"][["Num_Acc", "catr", "vma", "surf"]]
    return (
        tables["usagers"]
        .merge(caracteristiques, on="Num_Acc", how="left", validate="many_to_one")
        .merge(lieux, on="Num_Acc", how="left", validate="many_to_one")
    )


def zone(dep):
    """Paris, petite couronne (92, 93, 94) ou grande couronne (77, 78, 91, 95)."""
    if dep == "75":
        return "Paris"
    if dep in ("92", "93", "94"):
        return "Petite couronne"
    return "Grande couronne"


def taux_gravite(usagers, par):
    """Part des usagers tués ou hospitalisés, par groupe.

    `par` est un nom de colonne, ou une liste de colonnes pour croiser plusieurs groupes.
    Les usagers sans gravité (ANO-06) sont exclus du calcul.
    """
    connus = usagers[usagers["grav"].notna()]
    graves = connus["grav"].isin(GRAVE)
    cles = [connus[c] for c in par] if isinstance(par, list) else connus[par]
    tableau = graves.groupby(cles).agg(usagers="size", graves="sum")
    tableau["taux"] = tableau["graves"] / tableau["usagers"]
    return tableau


def test_khi2(usagers, par):
    """Test du khi-deux d'indépendance entre la colonne `par` et le fait d'être grave.

    Renvoie le tableau de contingence et la p-valeur.
    """
    connus = usagers[usagers["grav"].notna()]
    contingence = pd.crosstab(connus[par], connus["grav"].isin(GRAVE))
    _, p_valeur, _, _ = chi2_contingency(contingence)
    return contingence, p_valeur


# Axe Où


def charger_population():
    """Population légale par département (data/raw/population-departements.json)."""
    texte = (RAW_DIR / "population-departements.json").read_text()
    return pd.Series(json.loads(texte), name="population")


def charger_contours():
    """Contours GeoJSON des 8 départements d'Île-de-France."""
    return json.loads((RAW_DIR / "departements-idf.geojson").read_text())


def graves_par_departement(tables, population):
    """Accidents graves par département, en nombre et par an pour 100 000 habitants."""
    caracteristiques = tables["caracteristiques"]
    graves = caracteristiques["Num_Acc"].isin(accidents_graves(tables["usagers"]))
    nb_annees = caracteristiques["an"].nunique()

    tableau = caracteristiques[graves].groupby("dep").size().rename("accidents_graves")
    tableau = pd.concat([tableau, population], axis=1)
    tableau["par_an_pour_100k"] = (
        tableau["accidents_graves"] / nb_annees / tableau["population"] * 100_000
    )
    tableau.insert(0, "departement", tableau.index.map(NOMS_DEPARTEMENTS))
    return tableau.sort_values("par_an_pour_100k", ascending=False)


def accidents_mortels(tables):
    """Coordonnées des accidents ayant fait au moins un mort, pour la carte."""
    tues = set(tables["usagers"].loc[tables["usagers"]["grav"] == 2, "Num_Acc"])
    caracteristiques = tables["caracteristiques"]
    return caracteristiques.loc[
        caracteristiques["Num_Acc"].isin(tues), ["Num_Acc", "dep", "lat", "long"]
    ].dropna(subset=["lat", "long"])
