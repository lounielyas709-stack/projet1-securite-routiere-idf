"""Partie « Qui » du tableau de bord : modes de déplacement, âge, H4, évolution.

`afficher(tables)` reçoit les tables déjà filtrées par la structure commune du tableau
de bord (même format que `load_idf()`) et dessine la section.

Les chiffres clés sont dans `app/chiffres_cles.py`, pour être affichés en haut de la page
d'accueil. Lancée seule, `streamlit run app/vue_qui.py` affiche les chiffres clés puis
cette section, avec un filtre simple par année et par département, en attendant les
filtres partagés de `dashboard.py`.
"""

import sys
from pathlib import Path

# streamlit lance le script depuis app/ : on ajoute la racine du dépôt pour importer src
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib.pyplot as plt
import streamlit as st

from app import graphes
from app.theme import COMPTAGES, compter, constat
from src import indicators as ind
from src.cleaning import load_idf
from src.graphiques import barres_pourcentages, courbes_par_an

SEUIL_USAGERS = 500  # en dessous, un taux de gravité n'est pas affiché
# Le vert et le gris ardoise sont déjà pris dans la partie Où (agglomération, zones)
COULEURS_H4 = {"Deux-roues motorisé": "#d97706", "Voiture": "#111827"}
COULEURS_MODES = {
    "Piéton": "#b91c1c",
    "Deux-roues motorisé": "#d97706",
    "Trottinette ou EDP": "#7c3aed",
    "Vélo": "#db2777",
    "Voiture": "#111827",
}


def pourcent(x):
    """0.0582 donne « 5,8 % »."""
    return f"{x * 100:.1f} %".replace(".", ",")


def fois(x):
    """8.53 donne « 8,5 »."""
    return f"{x:.1f}".replace(".", ",")


def p_texte(p_valeur):
    """p-valeur avec son signe : « = 3e-07 », « = 0,42 », ou « < 1e-300 » quand
    elle est trop petite pour être représentée (le calcul renvoie alors 0)."""
    if p_valeur < 1e-300:
        return "< 1e-300"
    if p_valeur < 0.001:
        return f"= {p_valeur:.0e}"
    return "= " + f"{p_valeur:.2f}".replace(".", ",")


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

    # Un test par zone : le titre compare à zone égale, le test doit faire de même
    p_par_zone = {
        zone: ind.test_khi2(h4[h4["zone"] == zone], "mode")[1] for zone in taux.index
    }
    rapport = taux["Deux-roues motorisé"] / taux["Voiture"]
    titre = (
        "À zone égale, un usager de deux-roues motorisé est "
        f"{fois(rapport.min())} à {fois(rapport.max())} fois plus souvent tué ou hospitalisé"
        if len(rapport) > 1
        else f"{rapport.index[0]} : un usager de deux-roues motorisé est "
        f"{fois(rapport.iloc[0])} fois plus souvent tué ou hospitalisé"
    )
    montrer(
        barres_pourcentages(
            taux[list(COULEURS_H4)], titre, "Usagers tués ou hospitalisés (%)",
            couleurs=COULEURS_H4,
        )
    )  # fmt: skip
    tests = " ; ".join(f"{zone} p {p_texte(p)}" for zone, p in p_par_zone.items())
    significatives = sum(p < 0.05 for p in p_par_zone.values())
    verdict = (
        "H4 confirmée dans chaque zone"
        if significatives == len(p_par_zone)
        else f"écart significatif dans {significatives} zone(s) sur {len(p_par_zone)}"
    )
    st.caption(
        f"Test du khi-deux dans chaque zone : {tests}. {verdict.capitalize()}. "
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


# Le panneau de la vue d'ensemble regroupe vélo et trottinette, comme la maquette
GROUPES_PANNEAU = {
    "Piéton": "Piéton",
    "Deux-roues motorisé": "Deux-roues motorisé",
    "Vélo": "Vélo ou EDP",
    "Trottinette ou EDP": "Vélo ou EDP",
    "Voiture": "Voiture",
}


def panneau(tables):
    """Panneau de la vue d'ensemble : taux de gravité par mode, nombre de tués en note."""
    # La jointure est lente : elle reste hors du fragment, le bouton ne la refait pas
    usagers = ind.usagers_qui(tables)
    usagers["groupe"] = usagers["mode"].astype(str).map(GROUPES_PANNEAU)
    graphe_modes(usagers)


@st.fragment  # le bouton ne relance que cette fonction, pas toute la page
def graphe_modes(usagers):
    mot = compter("qui_compter")
    tableau = ind.taux_gravite(usagers, "groupe", codes=COMPTAGES[mot])
    tableau["tues"] = ind.taux_gravite(usagers, "groupe", codes=[2])["graves"]
    tableau = tableau[tableau["usagers"] >= SEUIL_USAGERS]
    if tableau.empty:
        st.info("Trop peu d'usagers avec les filtres choisis.")
        return

    ordre = [g for g in dict.fromkeys(GROUPES_PANNEAU.values()) if g in tableau.index]
    tableau = tableau.loc[ordre]
    premier = tableau["taux"].idxmax()
    constat(
        f"{premier} : {pourcent(tableau.loc[premier, 'taux'])} des usagers impliqués "
        f"sont {mot}"
    )
    st.altair_chart(graphes.barres_horizontales(tableau, premier, mot), width="stretch")


def afficher(tables):
    """Dessine la partie « Qui » avec les tables (déjà filtrées) reçues."""
    st.header("Qui : les usagers les plus touchés")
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
    import chiffres_cles  # app/ est sur le chemin quand streamlit lance ce fichier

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
        filtrees = filtrer(tables, annees, departements)
        chiffres_cles.afficher(filtrees)
        afficher(filtrees)
