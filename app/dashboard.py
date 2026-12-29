"""Tableau de bord : streamlit run app/dashboard.py

Structure commune : les filtres du haut de page (années, département, agglomération)
sont appliqués une seule fois, puis chaque partie reçoit les mêmes tables filtrées
(TB-02). La vue d'ensemble suit la maquette : chiffres clés, puis un panneau par axe.
"""

import sys
from pathlib import Path

# streamlit lance le script depuis app/ : on ajoute la racine du dépôt pour importer src
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from app import chiffres_cles, theme, vue_conditions, vue_ou, vue_quand, vue_qui
from src import indicators as ind
from src.cleaning import load_idf

ANNEES = (2019, 2024)
TOUS = "Tous"
AGGLOMERATION = {"Toutes": None, "En agglomération": 2, "Hors agglomération": 1}
LIMITES = (
    "- Seuls les accidents corporels relevés par la police ou la gendarmerie sont dans "
    "la base.\n"
    "- 2020 est une année de confinement, avec moins de trafic.\n"
    "- Un taux par habitant surestime le risque à Paris, où beaucoup de personnes "
    "circulent sans y habiter.\n"
    "- Les blessés hospitalisés augmentent à Paris en 2023 (ANO-14), ce qui gonfle les "
    "accidents graves de 2023 et 2024.\n"
    "- Le taux de gravité mesure le risque une fois l'accident arrivé, pas le risque "
    "par trajet : nous n'avons pas de données de trafic.\n"
    "- Quand compte des accidents ; les autres panneaux comptent des usagers.\n"
    "- Conditions met Paris à part : il est passé à 30 km/h en août 2021, et sans le "
    "séparer l'effet de la vitesse se mélangerait à l'effet Paris (H3).\n"
    "- Les taux ne sont affichés que pour les groupes d'au moins 500 usagers.\n"
    "- Une association ne prouve pas une cause."
)


@st.cache_data
def donnees():
    return load_idf()


def filtrer(tables, annees, departement, agg):
    """Garde les accidents choisis dans `caracteristiques`, puis leurs lignes ailleurs.

    `departement` vaut un code ou None (tous), `agg` un code `agg` ou None (toutes).
    """
    caracteristiques = tables["caracteristiques"]
    garder = caracteristiques["an"].between(*annees)
    if departement is not None:
        garder &= caracteristiques["dep"] == departement
    if agg is not None:
        garder &= caracteristiques["agg"] == agg
    gardes = caracteristiques[garder]
    accidents = set(gardes["Num_Acc"])
    return {
        nom: gardes if nom == "caracteristiques" else df[df["Num_Acc"].isin(accidents)]
        for nom, df in tables.items()
    }


@st.cache_data
def donnees_filtrees(annees, departement, agg):
    """Mise en cache par choix de filtres : changer de page ne refiltre pas."""
    return filtrer(donnees(), annees, departement, agg)


@st.cache_data
def csv_accidents(annees, departement, agg):
    caracteristiques = donnees_filtrees(annees, departement, agg)["caracteristiques"]
    return caracteristiques.to_csv(index=False, sep=";", decimal=",").encode(
        "utf-8-sig"
    )


def filtres():
    """Rangée de filtres en haut de page ; renvoie le choix sous une forme cachable."""
    with st.container(key="filtres"):
        colonnes = st.columns([3, 2, 2, 2], vertical_alignment="bottom")
        annees = colonnes[0].slider("Années", *ANNEES, value=ANNEES)
        departement = colonnes[1].selectbox(
            "Département",
            [TOUS, *ind.NOMS_DEPARTEMENTS],
            format_func=lambda d: d if d == TOUS else f"{d} {ind.NOMS_DEPARTEMENTS[d]}",
            key="departement",
        )
        agg = colonnes[2].selectbox("Agglomération", list(AGGLOMERATION))
        choix = (
            annees,
            None if departement == TOUS else departement,
            AGGLOMERATION[agg],
        )
        colonnes[3].download_button(
            "Exporter en CSV",
            lambda: csv_accidents(*choix),
            file_name="accidents_idf_filtres.csv",
            mime="text/csv",
            help="Les accidents qui correspondent aux filtres (TB-08).",
        )
    return choix


def choisir_departement(code):
    """Clic sur la carte : le département devient le filtre de toute la page."""
    st.session_state["departement"] = code or TOUS


def panneau(colonne, titre, auteur, partie, tables, **options):
    with colonne.container(key=f"panneau_{partie.__name__.split('_')[-1]}"):
        theme.axe(titre, auteur)
        partie.panneau(tables, **options)


def vue_ensemble(tables):
    chiffres_cles.afficher(tables)
    haut, bas = st.columns(2, gap="medium"), st.columns(2, gap="medium")
    panneau(haut[0], "Quand", "Alexandre", vue_quand, tables)
    departement = st.session_state["departement"]
    panneau(
        haut[1], "Où", "Elyas", vue_ou, tables,
        departement=None if departement == TOUS else departement,
        choisir=choisir_departement,
    )  # fmt: skip
    panneau(bas[0], "Conditions", "David", vue_conditions, tables)
    panneau(bas[1], "Qui", "Selyan", vue_qui, tables)
    with st.expander("Limites des données"):
        st.markdown(LIMITES)


def main():
    st.set_page_config(page_title="Accidents graves en Île-de-France", layout="wide")
    theme.appliquer()
    theme.entete(
        "Accidents graves en Île-de-France : quand, où, dans quelles conditions, qui ?",
        "Accidents corporels de la route, 2019 à 2024. Source : ONISR, fichiers BAAC.",
    )
    tables = donnees_filtrees(*filtres())

    page = st.navigation(
        [
            st.Page(
                lambda: vue_ensemble(tables),
                title="Vue d'ensemble",
                url_path="ensemble",
                default=True,
            ),
            st.Page(
                lambda: vue_ou.afficher(tables), title="Détail : Où", url_path="ou"
            ),
            st.Page(
                lambda: vue_conditions.afficher(tables),
                title="Détail : Conditions",
                url_path="conditions",
            ),
            st.Page(
                lambda: vue_qui.afficher(tables), title="Détail : Qui", url_path="qui"
            ),
        ],
        position="top",
    )
    page.run()


if __name__ == "__main__":  # vrai aussi quand streamlit lance ce fichier
    main()
