"""Partie « Où » du tableau de bord : départements, types de voie, agglomération, Paris à 30 km/h.

`afficher(tables)` reçoit les tables déjà filtrées par la structure commune du tableau
de bord (même format que `load_idf()`) et dessine la section.

Lancée seule, `streamlit run app/vue_ou.py` l'affiche sur toutes les données, sans filtre.
"""

import sys
from pathlib import Path

# streamlit lance le script depuis app/ : on ajoute la racine du dépôt pour importer src
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib.pyplot as plt
import streamlit as st

from app import graphes
from app.theme import constat
from src import indicators as ind
from src.carte import carte_departements
from src.cleaning import load_idf
from src.graphiques import (
    COULEURS_AGG,
    barres_pourcentages,
    courbe_base_100,
)

SEUIL_USAGERS = 1000  # en dessous, un taux de gravité n'est pas affiché
MOIS_MINIMUM = 12  # mois nécessaires dans chaque période pour comparer avant et après


def pourcent(x):
    """0.0582 donne « 5,8 % »."""
    return f"{x * 100:.1f} %".replace(".", ",")


def p_texte(p_valeur):
    """p-valeur lisible : 3e-07 pour une très petite, 0,42 sinon."""
    return (
        f"{p_valeur:.0e}" if p_valeur < 0.001 else f"{p_valeur:.2f}".replace(".", ",")
    )


def montrer(figure):
    st.pyplot(figure)
    plt.close(figure)  # sinon pyplot garde chaque figure ouverte en mémoire


def graves_par_habitant(tables):
    """Tableau par département et titre de la carte ; (None, None) sans accident grave."""
    par_departement = ind.graves_par_departement(tables, ind.charger_population())
    par_departement = par_departement.dropna(subset=["accidents_graves"])
    if par_departement.empty:
        st.info("Aucun accident grave avec les filtres choisis.")
        return None, None
    premier = par_departement.iloc[0]
    titre = (
        f"Le plus d'accidents graves par habitant : {premier['departement']} "
        f"({premier['par_an_pour_100k']:.0f} par an pour 100 000 habitants)"
    )
    return par_departement, titre


def carte(tables):
    """Carte des accidents graves par habitant ; renvoie le tableau par département."""
    par_departement, titre = graves_par_habitant(tables)
    if par_departement is None:
        return None
    montrer(
        carte_departements(
            ind.charger_contours(),
            par_departement["par_an_pour_100k"],
            "accidents graves par an pour 100 000 habitants · points : accidents mortels",
            ind.accidents_mortels(tables),
            titre=titre,
            source="Source : ONISR, BAAC 2019-2024 ; population légale INSEE",
        )
    )
    st.caption(
        "Le taux de Paris est surestimé : beaucoup de personnes y circulent sans y "
        "habiter et ne sont pas comptées dans sa population."
    )
    return par_departement


def section_departements(tables):
    st.subheader("Départements")
    par_departement = carte(tables)
    if par_departement is None:
        return

    detail = par_departement.rename(
        columns={
            "departement": "Département",
            "accidents_graves": "Accidents graves",
            "population": "Population",
            "par_an_pour_100k": "Par an pour 100 000 habitants",
        }
    )
    detail.index.name = "Code"
    st.dataframe(detail.round(1))
    st.download_button(
        "Exporter ce tableau en CSV",
        detail.round(1).to_csv(sep=";", decimal=",").encode("utf-8-sig"),
        file_name="accidents_graves_par_departement.csv",
        mime="text/csv",
    )


def section_voies(usagers):
    st.subheader("Types de voie")
    par_route = ind.taux_gravite(usagers, "catr").rename(index=ind.LIBELLES_CATR)
    par_route = par_route[par_route["usagers"] >= SEUIL_USAGERS]
    if par_route.empty:
        st.info("Trop peu d'usagers avec les filtres choisis.")
        return

    taux = par_route["taux"].sort_values(ascending=False)
    titre = (
        f"{taux.index[0]} : le taux de gravité le plus élevé "
        f"({pourcent(taux.iloc[0])} des usagers tués ou hospitalisés)"
    )
    montrer(barres_pourcentages(taux, titre, "Usagers tués ou hospitalisés (%)"))
    st.caption(
        f"Types de voie avec au moins {SEUIL_USAGERS} usagers impliqués. "
        "Une association avec la gravité ne prouve pas que le type de voie en est la cause."
    )


@st.fragment  # le choix du bouton ne relance que cette section
def section_agglomeration(usagers):
    st.subheader("En agglomération ou hors agglomération")
    choix = st.radio(
        "Usagers comptés",
        ["Tués ou hospitalisés", "Tués seuls"],
        horizontal=True,
        key="ou_codes",
    )
    if choix == "Tués seuls":
        codes, mot = [2], "tués"
    else:
        codes, mot = ind.GRAVE, "tués ou hospitalisés"

    tableau = ind.taux_gravite(usagers, ["zone", "agg"], codes=codes)
    tableau = tableau[tableau["usagers"] >= SEUIL_USAGERS]
    taux = tableau["taux"].unstack("agg").rename(columns=ind.LIBELLES_AGG)
    # Une zone n'est comparable que si ses deux groupes sont assez grands
    taux = taux.dropna()
    if taux.empty or taux.shape[1] < 2:
        st.info("Aucune zone ne compte assez d'usagers en et hors agglomération.")
        return

    # Le titre décrit la zone qui a le plus d'usagers hors agglomération
    hors = tableau.xs(1, level="agg")["usagers"].reindex(taux.index)
    zone = hors.idxmax()
    hors_agg = pourcent(taux.loc[zone, "Hors agglomération"])
    en_agg = pourcent(taux.loc[zone, "En agglomération"])
    titre = (
        f"{zone} : {hors_agg} des usagers {mot} hors agglomération, "
        f"{en_agg} en agglomération"
    )
    montrer(
        barres_pourcentages(taux, titre, f"Usagers {mot} (%)", couleurs=COULEURS_AGG)
    )
    st.caption(
        "On compare à l'intérieur de chaque zone, car hors agglomération veut surtout "
        "dire grande couronne, où les accidents sont plus graves en général. "
        f"Paris n'apparaît que s'il compte au moins {SEUIL_USAGERS} usagers hors "
        "agglomération. En comptant tués et hospitalisés, l'écart s'inverse dans chaque "
        "zone ; avec les tués seuls, hors agglomération reste plus mortel en grande couronne."
    )


@st.fragment  # le choix du bouton ne relance que cette section
def section_paris_30(tables):
    st.subheader("Paris à 30 km/h")
    accidents = ind.accidents_paris_pc(tables)
    zones = set(accidents["zone"])
    nb_mois = accidents.groupby("periode")["date"].nunique()
    if zones != {"Paris", "Petite couronne"} or any(
        nb_mois.get(p, 0) < MOIS_MINIMUM for p in ("avant", "après")
    ):
        st.info(
            "La comparaison demande Paris et la petite couronne, et au moins "
            f"{MOIS_MINIMUM} mois avant mars 2020 et après août 2021 dans la période choisie."
        )
        return

    choix = st.radio(
        "Compter", ["Accidents corporels", "Tués"], horizontal=True, key="ou_h5"
    )
    colonne, lissage = (
        ("accidents", 3) if choix == "Accidents corporels" else ("tues", 12)
    )
    tableau, p_valeur = ind.avant_apres(accidents, colonne)

    def evolution(zone):
        return tableau.loc[zone, "évolution"] * 100

    def verbe(x):
        return "baissent" if x < 0 else "augmentent"

    sujet = "les accidents" if colonne == "accidents" else "les tués"
    paris, couronne = evolution("Paris"), evolution("Petite couronne")
    if verbe(paris) == verbe(couronne):
        suite = (
            f"de {abs(paris):.0f} % à Paris et de {abs(couronne):.0f} % "
            "en petite couronne"
        )
    else:
        suite = (
            f"de {abs(paris):.0f} % à Paris et {verbe(couronne)} "
            f"de {abs(couronne):.0f} % en petite couronne"
        )
    titre = f"Depuis le 30 km/h, {sujet} {verbe(paris)} {suite}"
    montrer(
        courbe_base_100(ind.par_mois(accidents)[colonne], choix, lissage, titre=titre)
    )

    verdict = "significatif" if p_valeur < 0.05 else "pas significatif"
    st.caption(
        f"Écart entre Paris et la petite couronne : p = {p_texte(p_valeur)}, {verdict}. "
        "Avant : janvier 2019 à février 2020 ; après : septembre 2021 à décembre 2024 ; "
        "moyennes par mois. Cette évolution coïncide avec la mesure mais ne prouve pas "
        "qu'elle en est la cause : la circulation a baissé et le vélo a augmenté à "
        "Paris sur la même période, et nous n'avons pas de données de trafic."
    )


def panneau(tables, departement=None, choisir=None):
    """Panneau de la vue d'ensemble : la carte, cliquable.

    `departement` est le code retenu par le filtre. Un clic sur un département appelle
    `choisir(code)` ; un clic sur le département déjà retenu appelle `choisir(None)`.
    """
    par_departement, titre = graves_par_habitant(tables)
    if par_departement is None:
        return
    if departement is not None:
        ligne = par_departement.iloc[0]
        titre = (
            f"{ligne['departement']} : {ligne['par_an_pour_100k']:.0f} accidents graves "
            "par an pour 100 000 habitants"
        )

    # Une clé par filtre : la carte repart sans sélection après chaque choix, sinon
    # l'ancien département resterait sélectionné et masquerait le clic suivant.
    cle = f"ou_carte_{departement or 'tous'}"

    def au_clic():
        codes = [
            p["code"]
            for vue in ("idf", "zoom")
            for p in st.session_state[f"{cle}_{vue}"]["selection"].get(f"dep_{vue}", [])
        ]
        if codes:
            choisir(None if codes[0] == departement else codes[0])

    constat(titre)
    vues = graphes.carte(
        ind.charger_contours(),
        par_departement,
        ind.accidents_mortels(tables),
        departement,
    )
    for colonne, vue, chart in zip(st.columns([1.2, 1]), ("idf", "zoom"), vues):
        colonne.altair_chart(
            chart,
            width="stretch",
            key=f"{cle}_{vue}",
            on_select=au_clic if choisir else "ignore",
            selection_mode=f"dep_{vue}",
        )
    st.caption(
        "Cliquer sur un département filtre tout le tableau de bord ; recliquer dessus "
        "revient à tous les départements. Source : ONISR, BAAC 2019-2024 ; population "
        "légale INSEE."
    )


def afficher(tables):
    """Dessine la partie « Où » avec les tables (déjà filtrées) reçues."""
    st.header("Où : départements, types de voie et Paris à 30 km/h")
    usagers = ind.usagers_contexte(tables)
    usagers["zone"] = usagers["dep"].map(ind.zone)

    section_departements(tables)
    section_voies(usagers)
    section_agglomeration(usagers)
    section_paris_30(tables)


@st.cache_data
def toutes_les_donnees():
    return load_idf()


if __name__ == "__main__":
    st.set_page_config(
        page_title="Où : accidents graves en Île-de-France", layout="wide"
    )
    afficher(toutes_les_donnees())
