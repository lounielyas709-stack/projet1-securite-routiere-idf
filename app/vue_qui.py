"""Partie « Qui » du tableau de bord : chiffres clés, modes de déplacement, âge, H4.

`afficher(tables)` reçoit les tables déjà filtrées par la structure commune du tableau
de bord (même format que `load_idf()`) et dessine la section.

Lancée seule, `streamlit run app/vue_qui.py` l'affiche avec un filtre simple par année
et par département, en attendant les filtres partagés de `dashboard.py`.
"""

import sys
from pathlib import Path

# streamlit lance le script depuis app/ : on ajoute la racine du dépôt pour importer src
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib.pyplot as plt
import streamlit as st

from src import indicators as ind
from src.cleaning import load_idf
from src.graphiques import barres_pourcentages, courbes_par_an

SEUIL_USAGERS = 500  # en dessous, un taux de gravité n'est pas affiché
COULEURS_H4 = {"Deux-roues motorisé": "#d97706", "Voiture": "#475569"}
COULEURS_MODES = {
    "Piéton": "#b91c1c",
    "Deux-roues motorisé": "#d97706",
    "Trottinette ou EDP": "#7c3aed",
    "Vélo": "#00b894",
    "Voiture": "#475569",
}


def pourcent(x):
    """0.0582 donne « 5,8 % »."""
    return f"{x * 100:.1f} %".replace(".", ",")


def entier(n):
    """12171 donne « 12 171 »."""
    return f"{n:,}".replace(",", " ")


def fois(x):
    """8.53 donne « 8,5 »."""
    return f"{x:.1f}".replace(".", ",")


def p_texte(p_valeur):
    """p-valeur lisible : 3e-07 pour une très petite, 0,42 sinon."""
    return (
        f"{p_valeur:.0e}" if p_valeur < 0.001 else f"{p_valeur:.2f}".replace(".", ",")
    )


def montrer(figure):
    st.pyplot(figure)
    plt.close(figure)  # sinon pyplot garde chaque figure ouverte en mémoire


def choix_gravite(cle):
    """Bouton « tués ou hospitalisés » / « tués seuls » ; renvoie (codes, mot)."""
    choix = st.radio(
        "Usagers comptés", ["Tués ou hospitalisés", "Tués seuls"],
        horizontal=True, key=cle,
    )  # fmt: skip
    if choix == "Tués seuls":
        return [2], "tués"
    return ind.GRAVE, "tués ou hospitalisés"


def section_chiffres_cles(tables):
    chiffres = ind.indicateurs_cles(tables)
    annees = chiffres["annees"]
    colonnes = st.columns(5)
    colonnes[0].metric("Accidents corporels", entier(chiffres["accidents"]))
    colonnes[1].metric(
        "Accidents graves", entier(chiffres["accidents_graves"]),
        help="Au moins un usager tué ou hospitalisé.",
    )  # fmt: skip
    colonnes[2].metric(
        "Tués", entier(chiffres["tues"]),
        help=f"Soit {chiffres['tues'] / max(annees, 1):.0f} par an en moyenne.",
    )  # fmt: skip
    colonnes[3].metric("Blessés hospitalisés", entier(chiffres["hospitalises"]))
    colonnes[4].metric(
        "Taux de gravité", pourcent(chiffres["taux_gravite"]),
        help="Part des usagers impliqués qui sont tués ou hospitalisés.",
    )  # fmt: skip
    st.caption(
        f"{entier(chiffres['usagers'])} usagers impliqués sur {annees} année(s). "
        "Source : ONISR, BAAC 2019-2024."
    )


@st.fragment  # le choix du bouton ne relance que cette section
def section_modes(usagers):
    st.subheader("Mode de déplacement")
    codes, mot = choix_gravite("qui_modes")
    par_mode = ind.taux_gravite(usagers, "mode", codes=codes)
    par_mode = par_mode[par_mode["usagers"] >= SEUIL_USAGERS]
    if par_mode.empty:
        st.info("Trop peu d'usagers avec les filtres choisis.")
        return

    taux = par_mode["taux"].sort_values(ascending=False)
    titre = (
        f"{taux.index[0]} : {pourcent(taux.iloc[0])} des usagers impliqués sont {mot}"
    )
    montrer(barres_pourcentages(taux, titre, f"Usagers {mot} (%)"))

    sans_carrosserie = ["Piéton", "Vélo", "Trottinette ou EDP", "Deux-roues motorisé"]
    part_graves = par_mode.loc[par_mode.index.isin(sans_carrosserie), "graves"].sum()
    part_usagers = par_mode.loc[par_mode.index.isin(sans_carrosserie), "usagers"].sum()
    st.caption(
        f"Piétons, cyclistes, trottinettes et deux-roues motorisés : "
        f"{pourcent(part_graves / par_mode['graves'].sum())} des usagers {mot} pour "
        f"{pourcent(part_usagers / par_mode['usagers'].sum())} des usagers impliqués. "
        "Les occupants indemnes d'une voiture sont comptés dans la base, ce qui baisse "
        "le taux de la voiture : il mesure le risque une fois l'accident arrivé, pas "
        f"le risque par trajet. Modes avec au moins {SEUIL_USAGERS} usagers."
    )


@st.fragment
def section_age(usagers):
    st.subheader("Âge")
    codes, mot = choix_gravite("qui_age")
    par_age = ind.taux_gravite(usagers, "tranche_age", codes=codes)
    par_age = par_age[par_age["usagers"] >= SEUIL_USAGERS]
    if par_age.empty:
        st.info("Trop peu d'usagers avec les filtres choisis.")
        return

    taux = par_age["taux"]
    plus_haut = taux.idxmax()
    tranche = "75 ans et plus" if plus_haut == "75 et +" else f"{plus_haut} ans"
    titre = f"{tranche} : {pourcent(taux.max())} des usagers impliqués sont {mot}"
    montrer(barres_pourcentages(taux, titre, f"Usagers {mot} (%)"))
    st.caption(
        "Les 75 ans et plus sont piétons dans un tiers des cas, les 14-17 ans souvent à "
        f"deux-roues motorisé. Tranches avec au moins {SEUIL_USAGERS} usagers."
    )


def section_h4(usagers):
    st.subheader("H4 : deux-roues motorisés et voiture")
    h4 = usagers[usagers["mode"].isin(COULEURS_H4)].copy()
    h4["mode"] = h4["mode"].astype(str)
    tableau = ind.taux_gravite(h4, ["zone", "mode"])
    tableau = tableau[tableau["usagers"] >= SEUIL_USAGERS]
    taux = tableau["taux"].unstack("mode").dropna()
    if taux.empty or taux.shape[1] < 2 or h4["mode"].nunique() < 2:
        st.info("Trop peu d'usagers des deux modes avec les filtres choisis.")
        return

    _, p_valeur = ind.test_khi2(h4, "mode")
    rapport = taux["Deux-roues motorisé"] / taux["Voiture"]
    titre = (
        "À zone égale, un usager de deux-roues motorisé est "
        f"{fois(rapport.min())} à {fois(rapport.max())} fois plus souvent tué ou hospitalisé"
        if len(rapport) > 1
        else f"Un usager de deux-roues motorisé est {fois(rapport.iloc[0])} fois plus "
        "souvent tué ou hospitalisé"
    )
    montrer(
        barres_pourcentages(
            taux[list(COULEURS_H4)], titre, "Usagers tués ou hospitalisés (%)",
            couleurs=COULEURS_H4,
        )
    )  # fmt: skip
    verdict = "H4 confirmée" if p_valeur < 0.05 else "écart non significatif"
    st.caption(
        f"Test du khi-deux sur l'ensemble : p = {p_texte(p_valeur)}, {verdict}. "
        "On compare à l'intérieur de chaque zone, car les deux modes ne sont pas "
        "répartis de la même façon sur le territoire. Une association ne prouve pas "
        "une cause."
    )


def section_evolution(usagers):
    st.subheader("Évolution par mode")
    graves = usagers[usagers["grav"].isin(ind.GRAVE)]
    par_an = (
        graves.groupby(["an", "mode"], observed=True)
        .size()
        .unstack("mode", fill_value=0)
    )
    par_an = par_an[[m for m in COULEURS_MODES if m in par_an.columns]]
    if len(par_an) < 2:
        st.info("Choisir au moins deux années pour voir une évolution.")
        return

    debut, fin = par_an.index.min(), par_an.index.max()
    evolution = par_an.loc[fin] / par_an.loc[debut].replace(0, float("nan")) - 1
    mode = evolution.idxmax()
    titre = (
        f"{mode} : {evolution[mode] * 100:+.0f} % d'usagers tués ou hospitalisés "
        f"entre {debut} et {fin}"
    )
    montrer(courbes_par_an(par_an, titre, "Usagers tués ou hospitalisés",
                           couleurs=COULEURS_MODES))  # fmt: skip
    st.caption(
        "La hausse des blessés hospitalisés à Paris en 2023 (ANO-14) peut gonfler "
        "2023 et 2024."
    )


def afficher(tables):
    """Dessine la partie « Qui » avec les tables (déjà filtrées) reçues."""
    st.header("Qui : les usagers les plus touchés")
    section_chiffres_cles(tables)
    usagers = ind.usagers_qui(tables)
    section_modes(usagers)
    section_age(usagers)
    section_h4(usagers)
    section_evolution(usagers)


@st.cache_data
def toutes_les_donnees():
    return load_idf()


def filtrer(tables, annees, departements):
    """Garde les accidents des années et départements choisis, dans les 4 tables."""
    caracteristiques = tables["caracteristiques"]
    gardes = caracteristiques[
        caracteristiques["an"].isin(annees) & caracteristiques["dep"].isin(departements)
    ]
    accidents = set(gardes["Num_Acc"])
    return {
        nom: df if nom == "caracteristiques" else df[df["Num_Acc"].isin(accidents)]
        for nom, df in {**tables, "caracteristiques": gardes}.items()
    }


if __name__ == "__main__":
    st.set_page_config(
        page_title="Qui : accidents graves en Île-de-France", layout="wide"
    )
    tables = toutes_les_donnees()

    # Filtre provisoire, remplacé par les filtres partagés de dashboard.py
    st.sidebar.header("Filtres")
    toutes_annees = sorted(tables["caracteristiques"]["an"].dropna().unique())
    annees = st.sidebar.multiselect("Années", toutes_annees, default=toutes_annees)
    departements = st.sidebar.multiselect(
        "Départements", list(ind.NOMS_DEPARTEMENTS),
        default=list(ind.NOMS_DEPARTEMENTS), format_func=lambda d: f"{d} {ind.NOMS_DEPARTEMENTS[d]}",
    )  # fmt: skip
    if not annees or not departements:
        st.warning("Choisir au moins une année et un département.")
    else:
        afficher(filtrer(tables, annees, departements))
