"""Graphiques interactifs (Altair) des panneaux de la vue d'ensemble.

Survol : une infobulle donne les chiffres exacts. Les fonctions de `src/graphiques.py`
restent celles des notebooks et des pages de détail.
"""

import altair as alt
import pandas as pd

from app.theme import BLEU, BLEU_CLAIR
from src.carte import PETITE_COURONNE, POSITIONS_ZOOM, centre
from src.graphiques import ACCENT, SOURCE

HAUTEUR = 340
TEXTE = 14  # taille des textes des graphiques, lisible au vidéoprojecteur
ORANGES = ["#feecd9", "#fdc38d", "#f87f2c"]  # même dégradé que la carte Matplotlib
GRIS_ABSENT = "#e5e7eb"
BLEU_PARIS, BLEU_RESTE = "#6c96c1", "#1f4468"  # contrastés, lisibles au vidéoprojecteur


def nombre(n):
    """12171 donne « 12 171 »."""
    return f"{n:,.0f}".replace(",", " ")


def pourcent(x):
    """5.82 donne « 5,8 % »."""
    return f"{x:.1f} %".replace(".", ",")


def finir(chart, source=SOURCE):
    """Source en bas à droite (sauf `source=None`) et style commun des panneaux."""
    if source:
        chart = chart.properties(
            title=alt.Title(
                source, orient="bottom", anchor="end", fontSize=12,
                fontWeight="normal", color="#7b8794", offset=12,
            )
        )  # fmt: skip
    return (
        chart.properties(background="#ffffff")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor="#52606d",
            titleColor="#52606d",
            titleFontWeight="normal",
            labelFontSize=TEXTE,
            titleFontSize=TEXTE,
            gridColor="#e4e7eb",
            domainColor="#cbd2d9",
            tickColor="#cbd2d9",
        )
        .configure_legend(labelFontSize=TEXTE, titleFontSize=TEXTE)
    )


def par_heure(heures, mise_en_avant, forme="barres"):
    """Accidents graves par heure (barres) ou part d'accidents graves (courbe).

    `heures` vient de `indicators.accidents_par_heure`.
    """
    df = heures.rename_axis("heure").reset_index()
    df["Heure"] = df["heure"].map(lambda h: f"{h}h")
    df["Accidents graves"] = df["graves"].map(nombre)
    df["Part des accidents graves"] = df["part_graves"].map(pourcent)
    survol = alt.selection_point(on="pointerover", fields=["heure"], empty=False)
    x = alt.X(
        "heure:O", title="Heure",
        axis=alt.Axis(labelAngle=0, labelExpr="datum.value % 2 ? '' : datum.value + 'h'"),
    )  # fmt: skip
    infobulle = ["Heure:N", "Accidents graves:N", "Part des accidents graves:N"]
    base = alt.Chart(df).encode(x=x, tooltip=infobulle)

    if forme == "barres":
        couleur = alt.condition(
            alt.datum.heure == mise_en_avant, alt.value(ACCENT), alt.value(BLEU_CLAIR)
        )
        chart = base.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
            y=alt.Y("graves:Q", title="Accidents graves", axis=alt.Axis(format="d")),
            color=couleur,
            opacity=alt.condition(survol, alt.value(1), alt.value(0.85)),
            stroke=alt.condition(survol, alt.value("#1f2933"), alt.value(None)),
        )
    else:
        y = alt.Y("part_graves:Q", title="Accidents graves (%)")
        aire = base.mark_area(color=BLEU, opacity=0.08).encode(y=y)
        ligne = base.mark_line(color=BLEU, strokeWidth=3).encode(y=y)
        points = base.mark_point(filled=True, color=BLEU, opacity=1).encode(
            y=y,
            size=alt.condition(survol, alt.value(200), alt.value(70)),
            color=alt.condition(
                alt.datum.heure == mise_en_avant, alt.value(ACCENT), alt.value(BLEU)
            ),
        )
        chart = aire + ligne + points
    return finir(chart.add_params(survol).properties(height=HAUTEUR))


def colonnes_groupees(tableau, mot):
    """Taux par vitesse autorisée, Paris et reste de l'IDF côte à côte.

    `tableau` vient de `indicators.taux_par_vitesse` (index vma, territoire).
    """
    df = tableau.reset_index()
    df["taux_pct"] = df["taux"] * 100
    df["Vitesse"] = df["vma"].map(lambda v: f"{v:.0f} km/h")
    df["Territoire"] = df["territoire"]
    df["Taux"] = df["taux_pct"].map(pourcent)
    df["Usagers impliqués"] = df["usagers"].map(nombre)
    df[f"Usagers {mot}"] = df["graves"].map(nombre)
    ordre = sorted(df["Vitesse"].unique(), key=lambda v: float(v.split()[0]))
    survol = alt.selection_point(on="pointerover", fields=["Vitesse", "Territoire"])
    # Le titre parle du taux le plus haut : cette colonne est en ACCENT, comme ailleurs
    haut = df.loc[df["taux_pct"].idxmax()]
    base = alt.Chart(df).encode(
        x=alt.X("Vitesse:N", sort=ordre, title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("Territoire:N", sort=["Paris", "Reste de l'IDF"]),
        y=alt.Y("taux_pct:Q", title=f"Usagers {mot} (%)"),
        tooltip=["Vitesse:N", "Territoire:N", "Taux:N", "Usagers impliqués:N",
                 f"Usagers {mot}:N"],
    )  # fmt: skip
    barres = base.mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
        color=alt.condition(
            (alt.datum.Vitesse == haut["Vitesse"])
            & (alt.datum.Territoire == haut["Territoire"]),
            alt.value(ACCENT),
            alt.Color(
                "Territoire:N",
                scale=alt.Scale(
                    domain=["Paris", "Reste de l'IDF"], range=[BLEU_PARIS, BLEU_RESTE]
                ),
                legend=alt.Legend(title=None, orient="top-left", direction="vertical"),
            ),
        ),
        opacity=alt.condition(survol, alt.value(1), alt.value(0.85)),
    )
    etiquettes = base.mark_text(dy=-9, fontSize=TEXTE - 2, color="#3e4c59").encode(
        text="Taux:N"
    )
    return finir((barres + etiquettes).add_params(survol).properties(height=HAUTEUR))


def barres_horizontales(tableau, mise_en_avant, mot):
    """Taux par groupe d'usagers, une barre par ligne de `tableau` (ordre conservé).

    `tableau` a les colonnes usagers, graves, taux et tues, un groupe par ligne.
    """
    df = tableau.rename_axis("Groupe").reset_index()
    df["taux_pct"] = df["taux"] * 100
    df["Taux"] = df["taux_pct"].map(pourcent)
    df["Usagers impliqués"] = df["usagers"].map(nombre)
    df[f"Usagers {mot}"] = df["graves"].map(nombre)
    df["Tués"] = df["tues"].map(nombre)
    df["etiquette"] = df["Taux"] + " · " + df["Tués"] + " tués"
    survol = alt.selection_point(on="pointerover", fields=["Groupe"], empty=False)
    base = alt.Chart(df).encode(
        y=alt.Y(
            "Groupe:N", sort=list(df["Groupe"]), title=None,
            axis=alt.Axis(labelLimit=260),  # sinon « Deux-roues motorisé » est coupé
        ),
        x=alt.X(
            "taux_pct:Q", title=f"Usagers {mot} (%)",
            scale=alt.Scale(domain=[0, df["taux_pct"].max() * 1.45]),
            axis=alt.Axis(grid=False, tickCount=6),
        ),
        tooltip=["Groupe:N", "Taux:N", "Usagers impliqués:N", f"Usagers {mot}:N", "Tués:N"],
    )  # fmt: skip
    couleur = alt.condition(
        alt.datum.Groupe == mise_en_avant, alt.value(ACCENT), alt.value(BLEU_CLAIR)
    )
    barres = base.mark_bar(
        cornerRadiusTopRight=3, cornerRadiusBottomRight=3, size=min(44, 200 // len(df))
    ).encode(
        color=couleur,
        stroke=alt.condition(survol, alt.value("#1f2933"), alt.value(None)),
    )
    etiquettes = base.mark_text(
        align="left", dx=6, fontSize=TEXTE, color="#3e4c59"
    ).encode(text="etiquette:N")
    return finir((barres + etiquettes).add_params(survol).properties(height=HAUTEUR))


def carte(contours, par_departement, points, choisi=None):
    """Carte cliquable en deux graphiques : l'IDF, puis Paris et la petite couronne.

    Deux graphiques séparés plutôt que côte à côte dans un seul : chacun prend alors
    la largeur de sa colonne. `par_departement` vient de
    `indicators.graves_par_departement` (index code). Les sélections s'appellent
    « dep_idf » et « dep_zoom » ; `choisi` est le code du département retenu par le
    filtre, entouré d'un trait épais.
    """
    departements = []
    for feature in contours["features"]:
        code = feature["properties"]["code"]
        ligne = par_departement.loc[code] if code in par_departement.index else None
        connu = ligne is not None and pd.notna(ligne["par_an_pour_100k"])
        x, y = centre(feature["geometry"])
        if code in PETITE_COURONNE:
            x, y = POSITIONS_ZOOM[code]
        departements.append(
            {
                "type": "Feature",
                "geometry": feature["geometry"],
                "code": code,
                "Département": f"{code} {feature['properties']['nom']}",
                "taux": float(ligne["par_an_pour_100k"]) if connu else None,
                "connu": connu,
                "Par an pour 100 000 habitants": (
                    f"{ligne['par_an_pour_100k']:.1f}".replace(".", ",")
                    if connu
                    else "-"
                ),
                "Accidents graves": nombre(ligne["accidents_graves"]) if connu else "-",
                "etiquette": f"{code} · {ligne['par_an_pour_100k']:.0f}"
                if connu
                else code,
                "x": x,
                "y": y,
                "zoom": code in PETITE_COURONNE,
            }
        )
    connus = [d["taux"] for d in departements if d["connu"]]
    bas, haut = min(connus), max(connus)
    if bas == haut:  # un seul département : l'échelle a besoin d'une étendue
        bas, haut = bas - 1, haut + 1
    # Vega-Lite n'affiche pas une forme dont la couleur vaut null : on met une valeur
    # quelconque, et la condition sur « connu » dessine ces départements en gris
    for d in departements:
        d["taux"] = d["taux"] if d["connu"] else bas
    echelle = alt.Scale(domain=[bas, haut], range=ORANGES)
    infobulle = [
        "Département:N",
        "Par an pour 100 000 habitants:N",
        "Accidents graves:N",
    ]
    points = points.rename(columns={"long": "lon"})[["lon", "lat", "dep"]]

    def vue(zoom, nom):
        selection = alt.selection_point(name=nom, fields=["code"], on="click")
        donnees = [d for d in departements if d["code"] in PETITE_COURONNE or not zoom]
        formes = (
            alt.Chart(alt.Data(values=donnees))
            .mark_geoshape(stroke="#1f2933")
            .encode(
                color=alt.condition(
                    "datum.connu",
                    alt.Color(
                        "taux:Q",
                        scale=echelle,
                        legend=alt.Legend(
                            title="Par an pour 100 000 hab.",
                            orient="bottom",
                            direction="horizontal",
                            titleOrient="left",
                            titleLimit=400,
                            gradientLength=160,
                            format=".0f",
                        )
                        if not zoom
                        else None,
                    ),
                    alt.value(GRIS_ABSENT),
                ),
                strokeWidth=alt.condition(
                    alt.datum.code == (choisi or ""), alt.value(3), alt.value(0.7)
                ),
                tooltip=infobulle,
            )
            .add_params(selection)
        )
        pts = points[points["dep"].isin(PETITE_COURONNE)] if zoom else points
        morts = (
            alt.Chart(pts)
            .mark_circle(size=14 if zoom else 5, color="#1f2933", opacity=0.6)
            .encode(longitude="lon:Q", latitude="lat:Q")
        )
        textes = [d for d in donnees if d["zoom"] == zoom]
        fond = (
            alt.Chart(alt.Data(values=textes))
            .mark_text(
                fontSize=TEXTE - 1, fontWeight="bold", stroke="white", strokeWidth=4
            )
            .encode(longitude="x:Q", latitude="y:Q", text="etiquette:N")
        )
        texte = fond.mark_text(fontSize=TEXTE - 1, fontWeight="bold", color="#1f2933")
        return (
            (formes + morts + fond + texte)
            .project(type="mercator")
            .properties(
                width="container",
                height=HAUTEUR - 40,
                title=alt.Title(
                    "Zoom : Paris et petite couronne" if zoom else "",
                    fontSize=TEXTE,
                    fontWeight="normal",
                    color="#52606d",
                ),
            )
        )

    return finir(vue(False, "dep_idf"), None), finir(vue(True, "dep_zoom"), None)
