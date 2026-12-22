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


def taux_gravite(usagers, par, codes=GRAVE):
    """Part des usagers tués ou hospitalisés, par groupe.

    `par` est un nom de colonne, ou une liste de colonnes pour croiser plusieurs groupes.
    `codes` change les gravités comptées : `[2]` donne la part des tués seuls.
    Les usagers sans gravité (ANO-06) sont exclus du calcul.
    """
    connus = usagers[usagers["grav"].notna()]
    graves = connus["grav"].isin(codes)
    cles = [connus[c] for c in par] if isinstance(par, list) else connus[par]
    tableau = graves.groupby(cles).agg(usagers="size", graves="sum")
    tableau["taux"] = tableau["graves"] / tableau["usagers"]
    return tableau


def test_khi2(usagers, par, codes=GRAVE):
    """Test du khi-deux d'indépendance entre la colonne `par` et le fait d'être grave.

    `codes` a le même rôle que dans `taux_gravite`.
    Renvoie le tableau de contingence et la p-valeur.
    """
    connus = usagers[usagers["grav"].notna()]
    contingence = pd.crosstab(connus[par], connus["grav"].isin(codes))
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


# Paris à 30 km/h (H5)

FIN_AVANT = pd.Timestamp("2020-02-01")  # dernier mois avant le premier confinement
DEBUT_APRES = pd.Timestamp("2021-09-01")  # premier mois complet à 30 km/h (30/08/2021)


def accidents_paris_pc(tables):
    """Accidents de Paris et de la petite couronne : zone, mois, période, tués et vma."""
    caracteristiques = tables["caracteristiques"]
    accidents = caracteristiques[caracteristiques["dep"].isin(["75", "92", "93", "94"])]
    accidents = accidents[["Num_Acc", "dep", "an", "mois"]].copy()
    accidents["zone"] = accidents["dep"].map(zone)
    accidents["date"] = pd.to_datetime(
        {"year": accidents["an"], "month": accidents["mois"], "day": 1}
    )
    accidents["periode"] = pd.NA
    accidents.loc[accidents["date"] <= FIN_AVANT, "periode"] = "avant"
    accidents.loc[accidents["date"] >= DEBUT_APRES, "periode"] = "après"

    usagers = tables["usagers"]
    tues = usagers[usagers["grav"] == 2].groupby("Num_Acc").size().rename("tues")
    accidents = accidents.join(tues, on="Num_Acc")
    accidents["tues"] = accidents["tues"].fillna(0).astype(int)
    vma = tables["lieux"][["Num_Acc", "vma"]]
    return accidents.merge(vma, on="Num_Acc", how="left", validate="one_to_one")


def part_voies_30(accidents):
    """Part des accidents sur une voie limitée à 30 km/h ou moins, par zone et par année."""
    connus = accidents[accidents["vma"].notna()]
    return (
        (connus["vma"] <= 30).groupby([connus["zone"], connus["an"]]).mean().unstack()
    )


def par_mois(accidents):
    """Accidents et tués par mois, une colonne par zone."""
    return (
        accidents.groupby(["date", "zone"])
        .agg(accidents=("Num_Acc", "size"), tues=("tues", "sum"))
        .unstack("zone")
    )


def avant_apres(accidents, colonne):
    """Moyenne mensuelle avant et après le 30 km/h, par zone, et évolution en %.

    `colonne` vaut "accidents" ou "tues". Renvoie aussi la p-valeur du khi-deux sur
    les totaux zone × période : il teste si la part de Paris a changé entre les deux
    périodes, c'est-à-dire si Paris a évolué autrement que la petite couronne.
    """
    retenus = accidents[accidents["periode"].notna()]
    if colonne == "accidents":
        totaux = retenus.groupby(["zone", "periode"]).size()
    else:
        totaux = retenus.groupby(["zone", "periode"])[colonne].sum()
    totaux = totaux.unstack()[["avant", "après"]]
    _, p_valeur, _, _ = chi2_contingency(totaux)

    nb_mois = retenus.groupby("periode")["date"].nunique()
    tableau = totaux / nb_mois[["avant", "après"]]
    tableau["évolution"] = tableau["après"] / tableau["avant"] - 1
    return tableau, p_valeur


# Axe Qui

# Mode de déplacement d'après la catégorie du véhicule (catv) de l'usager. Un piéton
# (catu = 3) est rattaché au véhicule qui l'a heurté : son mode vient de catu, pas de catv.
MODES_CATV = {
    1: "Vélo", 80: "Vélo",
    50: "Trottinette ou EDP", 60: "Trottinette ou EDP",
    2: "Deux-roues motorisé", 30: "Deux-roues motorisé", 31: "Deux-roues motorisé",
    32: "Deux-roues motorisé", 33: "Deux-roues motorisé", 34: "Deux-roues motorisé",
    41: "Deux-roues motorisé", 42: "Deux-roues motorisé", 43: "Deux-roues motorisé",
    3: "Voiture", 7: "Voiture",
    10: "Utilitaire",
    13: "Poids lourd", 14: "Poids lourd", 15: "Poids lourd", 16: "Poids lourd",
    17: "Poids lourd",
    37: "Bus ou car", 38: "Bus ou car",
}  # fmt: skip
ORDRE_MODES = [
    "Piéton", "Vélo", "Trottinette ou EDP", "Deux-roues motorisé", "Voiture",
    "Utilitaire", "Poids lourd", "Bus ou car", "Autre",
]  # fmt: skip

LIBELLES_CATU = {1: "Conducteur", 2: "Passager", 3: "Piéton"}
LIBELLES_SEXE = {1: "Homme", 2: "Femme"}

# Tranches d'âge : enfants, adolescents, jeunes adultes (18-24, la tranche des jeunes
# conducteurs), puis par dizaine, et 75 ans ou plus.
BORNES_AGE = [0, 14, 18, 25, 35, 45, 55, 65, 75, 101]
LIBELLES_AGE = [
    "0-13", "14-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65-74", "75 et +",
]  # fmt: skip

# Place dans une voiture : 1 conducteur, 2 et 6 à l'avant, 3 à 5 à l'arrière.
PLACES_VOITURE = {
    1: "Conducteur", 2: "Passager avant", 6: "Passager avant",
    3: "Passager arrière", 4: "Passager arrière", 5: "Passager arrière",
}  # fmt: skip


def mode_deplacement(usagers):
    """Mode de déplacement de chaque usager : piéton, ou catégorie de son véhicule."""
    mode = usagers["catv"].map(MODES_CATV).fillna("Autre")
    mode[usagers["catu"] == 3] = "Piéton"
    return pd.Categorical(mode, categories=ORDRE_MODES, ordered=True)


def usagers_qui(tables):
    """Usagers avec le contexte de l'accident, le mode, la tranche d'âge et la place."""
    vehicules = tables["vehicules"][["Num_Acc", "id_vehicule", "catv"]]
    usagers = usagers_contexte(tables).merge(
        vehicules, on=["Num_Acc", "id_vehicule"], how="left", validate="many_to_one"
    )
    usagers["zone"] = usagers["dep"].map(zone)
    usagers["mode"] = mode_deplacement(usagers)
    usagers["tranche_age"] = pd.cut(
        usagers["age"], bins=BORNES_AGE, labels=LIBELLES_AGE, right=False
    )
    usagers["categorie"] = usagers["catu"].map(LIBELLES_CATU)
    usagers["genre"] = usagers["sexe"].map(LIBELLES_SEXE)
    en_voiture = usagers["mode"] == "Voiture"
    usagers["place_voiture"] = usagers["place"].map(PLACES_VOITURE).where(en_voiture)
    return usagers


# Indicateurs clés du tableau de bord


def indicateurs_cles(tables):
    """Chiffres clés des tables passées, déjà filtrées par le tableau de bord.

    Renvoie un dictionnaire : accidents, accidents graves, tués, blessés hospitalisés,
    usagers impliqués, taux de gravité (part des usagers tués ou hospitalisés, hors
    usagers sans gravité, ANO-06), nombre d'années couvertes, et l'évolution des tués
    entre la première et la dernière année (voir `evolution_tues`).
    """
    usagers = tables["usagers"]
    connus = usagers[usagers["grav"].notna()]
    nb_graves = int(connus["grav"].isin(GRAVE).sum())
    return {
        "accidents": tables["caracteristiques"]["Num_Acc"].nunique(),
        "accidents_graves": len(accidents_graves(usagers)),
        "tues": int((usagers["grav"] == 2).sum()),
        "hospitalises": int((usagers["grav"] == 3).sum()),
        "usagers": len(usagers),
        "taux_gravite": nb_graves / len(connus) if len(connus) else float("nan"),
        "annees": tables["caracteristiques"]["an"].nunique(),
        **evolution_tues(tables),
    }


def evolution_tues(tables):
    """Tués de la dernière année comparés à ceux de la première année des tables.

    Renvoie premiere_annee, derniere_annee et evolution (NaN avec une seule année).
    """
    annees = tables["caracteristiques"][["Num_Acc", "an"]]
    tues = tables["usagers"].loc[tables["usagers"]["grav"] == 2, ["Num_Acc"]]
    par_an = tues.merge(annees, on="Num_Acc", validate="many_to_one")[
        "an"
    ].value_counts()
    premiere, derniere = annees["an"].min(), annees["an"].max()
    evolution = (
        par_an.get(derniere, 0) / par_an[premiere] - 1
        if premiere != derniere and par_an.get(premiere, 0) > 0
        else float("nan")
    )
    return {
        "premiere_annee": premiere,
        "derniere_annee": derniere,
        "evolution_tues": evolution,
    }


# Axe Quand

JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
MOIS = [
    "Janv.", "Févr.", "Mars", "Avril", "Mai", "Juin",
    "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc.",
]  # fmt: skip

# Lumière (lum) : 1 plein jour, 2 crépuscule ou aube, 3 à 5 nuit, selon l'éclairage public.
PERIODES_LUM = {1: "Jour", 2: "Crépuscule ou aube", 3: "Nuit", 4: "Nuit", 5: "Nuit"}


def accidents_quand(tables):
    """Une ligne par accident : date, heure, jour de la semaine, zone, et grave ou non."""
    accidents = tables["caracteristiques"][
        ["Num_Acc", "an", "mois", "jour", "heure", "dep"]
    ].copy()
    accidents["date"] = pd.to_datetime(
        {"year": accidents["an"], "month": accidents["mois"], "day": accidents["jour"]}
    )
    accidents["jour_semaine"] = pd.Categorical(
        accidents["date"].dt.day_of_week.map(dict(enumerate(JOURS))),
        categories=JOURS,
        ordered=True,
    )
    accidents["zone"] = accidents["dep"].map(zone)
    accidents["grave"] = accidents["Num_Acc"].isin(accidents_graves(tables["usagers"]))
    return accidents


def graves_par_date(accidents):
    """Nombre d'accidents graves pour chaque date du calendrier, 0 compris.

    Sa moyenne par jour de la semaine ou par mois compare des groupes qui n'ont pas le
    même nombre de jours (février et juillet, par exemple).
    """
    calendrier = pd.date_range(
        f"{accidents['an'].min()}-01-01", f"{accidents['an'].max()}-12-31"
    )
    return accidents.groupby("date")["grave"].sum().reindex(calendrier, fill_value=0)


def usagers_quand(tables):
    """Usagers avec le contexte de l'accident, la zone et la période (jour ou nuit)."""
    usagers = usagers_contexte(tables)
    usagers["zone"] = usagers["dep"].map(zone)
    usagers["periode"] = usagers["lum"].map(PERIODES_LUM)
    return usagers


def accidents_par_heure(tables):
    """Par heure : nombre d'accidents graves et part des accidents qui sont graves (en %).

    On compte ici des accidents, pas des usagers.
    """
    caracteristiques = tables["caracteristiques"]
    accidents = caracteristiques[caracteristiques["heure"].notna()]
    grave = accidents["Num_Acc"].isin(accidents_graves(tables["usagers"]))
    par_heure = grave.groupby(accidents["heure"].astype(int)).agg(["sum", "mean"])
    par_heure.columns = ["graves", "part_graves"]
    par_heure["part_graves"] *= 100
    return par_heure.reindex(range(24), fill_value=0)


# Axe Conditions (panneau du tableau de bord)


def taux_par_vitesse(usagers, codes=GRAVE):
    """Taux de gravité par vitesse maximale autorisée, Paris et reste de l'IDF à part.

    `usagers` vient de `usagers_contexte` ; les usagers sans vitesse connue (ANO-08)
    sont exclus par le groupement. `codes` comme dans `taux_gravite`.
    """
    territoire = (usagers["dep"] == "75").map({True: "Paris", False: "Reste de l'IDF"})
    tableau = taux_gravite(
        usagers.assign(territoire=territoire), ["vma", "territoire"], codes=codes
    )
    return tableau
