"""Partie « Conditions » du tableau de bord (axe de David) : vitesse, lumière, météo...

`panneau(tables)` dessine le panneau de la vue d'ensemble : le taux de gravité par
vitesse maximale autorisée, Paris à part. `afficher(tables)` dessine la page de détail :
le test de H3, puis les autres conditions. Les deux reçoivent les tables déjà filtrées.
"""

import streamlit as st

from app import graphes
from app.theme import COMPTAGES, compter, constat
from src import indicators as ind

SEUIL_USAGERS = 500  # en dessous, un taux de gravité n'est pas affiché


def pourcent(x):
    """0.0582 donne « 5,8 % »."""
    return f"{x * 100:.1f} %".replace(".", ",")


def panneau(tables):
    # La jointure est lente : elle reste hors du fragment, le bouton ne la refait pas
    graphe_vitesse(ind.usagers_contexte(tables), "conditions_compter")


@st.fragment  # le bouton ne relance que cette fonction, pas toute la page
def graphe_vitesse(usagers, cle):
    """Bouton, constat et graphique du taux de gravité par vitesse autorisée."""
    mot = compter(cle)
    tableau = ind.taux_par_vitesse(usagers, COMPTAGES[mot])
    tableau = tableau[tableau["usagers"] >= SEUIL_USAGERS]
    if tableau.empty:
        st.info("Trop peu d'usagers avec les filtres choisis.")
        return

    vitesse, territoire = tableau["taux"].idxmax()
    lieu = "à Paris" if territoire == "Paris" else "hors de Paris"
    constat(
        f"Taux le plus élevé : {vitesse:.0f} km/h {lieu} "
        f"({pourcent(tableau['taux'].max())} des usagers {mot})"
    )
    st.altair_chart(graphes.colonnes_groupees(tableau, mot), width="stretch")


def section_h3(usagers):
    """H3 : le taux de gravité augmente-t-il avec la vitesse autorisée ?"""
    st.subheader("H3 : le taux de gravité augmente-t-il avec la vitesse autorisée ?")
    graphe_vitesse(usagers, "conditions_h3")

    tableau = ind.taux_par_vitesse(usagers)
    tableau = tableau[tableau["usagers"] >= SEUIL_USAGERS]
    for territoire in tableau.index.unique("territoire"):
        taux = tableau.xs(territoire, level="territoire")["taux"]
        if len(taux) < 2:
            continue
        groupe = ind.usagers_du_territoire(usagers, territoire)
        _, p_valeur = ind.test_khi2(groupe[groupe["vma"].isin(taux.index)], "vma")
        p = "p < 0,001" if p_valeur < 0.001 else f"p = {p_valeur:.3f}".replace(".", ",")
        if p_valeur >= 0.05:
            verdict = "pas de lien significatif entre vitesse autorisée et gravité"
        elif taux.is_monotonic_increasing:
            verdict = "le taux monte à chaque palier de vitesse, H3 est confirmée"
        else:
            verdict = (
                "la gravité change avec la vitesse autorisée, mais elle ne monte pas "
                "à chaque palier : H3 n'est pas confirmée"
            )
        st.markdown(
            f"**{territoire}** : {verdict} (tués ou hospitalisés, khi-deux, {p})."
        )
    st.caption(
        "La vitesse autorisée n'est pas la vitesse réelle, et elle dépend du type de "
        "route. Une association ne prouve pas une cause."
    )


@st.fragment  # le choix de la condition ne relance que cette section
def section_autres(usagers):
    """Taux de gravité selon la lumière, la météo, la chaussée ou la collision."""
    st.subheader("Lumière, météo, chaussée et collision")
    choix = st.segmented_control(
        "Condition", list(ind.CONDITIONS), default="Lumière",
        required=True, key="conditions_choix",
    )  # fmt: skip
    mot = compter("conditions_autres_compter")
    colonne, libelles = ind.CONDITIONS[choix]
    tableau = ind.taux_gravite(usagers, colonne, codes=COMPTAGES[mot])
    tableau["tues"] = ind.taux_gravite(usagers, colonne, codes=[2])["graves"]
    tableau = tableau[tableau["usagers"] >= SEUIL_USAGERS].rename(index=libelles)
    if tableau.empty:
        st.info("Trop peu d'usagers avec les filtres choisis.")
        return

    tableau = tableau.sort_values("taux", ascending=False)
    premier = tableau.index[0]
    constat(
        f"{premier} : {pourcent(tableau['taux'].iloc[0])} des usagers impliqués "
        f"sont {mot}"
    )
    st.altair_chart(graphes.barres_horizontales(tableau, premier, mot), width="stretch")
    st.caption(f"Conditions avec au moins {SEUIL_USAGERS} usagers impliqués.")


def afficher(tables):
    """Dessine la page « Détail : Conditions » avec les tables (déjà filtrées) reçues."""
    st.header("Conditions : vitesse autorisée, lumière, météo, chaussée et collision")
    usagers = ind.usagers_contexte(tables)
    with st.container(
        key="panneau_h3"
    ):  # « panneau » : même carte blanche que l'accueil
        section_h3(usagers)
    with st.container(key="panneau_autres"):
        section_autres(usagers)
