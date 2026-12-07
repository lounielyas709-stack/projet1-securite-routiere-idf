"""Partie « Conditions » du tableau de bord (axe de David) : vitesse autorisée.

`panneau(tables)` reçoit les tables déjà filtrées et dessine le panneau de la vue
d'ensemble : le taux de gravité par vitesse maximale autorisée, Paris à part.
"""

import matplotlib.pyplot as plt
import streamlit as st

from src import indicators as ind
from src.graphiques import colonnes_pourcentages

SEUIL_USAGERS = 500  # en dessous, un taux de gravité n'est pas affiché
COULEURS = {"Paris": "#c2410c", "Reste de l'IDF": "#475569"}


def panneau(tables):
    tableau = ind.taux_par_vitesse(ind.usagers_contexte(tables))
    tableau = tableau[tableau["usagers"] >= SEUIL_USAGERS]
    if tableau.empty:
        st.info("Trop peu d'usagers avec les filtres choisis.")
        return

    taux = tableau["taux"].unstack("territoire")
    taux.index = [f"{v:.0f} km/h" for v in taux.index]
    vitesse, territoire = tableau["taux"].idxmax()
    lieu = "à Paris" if territoire == "Paris" else "hors de Paris"
    titre = (
        f"Taux de gravité le plus élevé : {vitesse:.0f} km/h {lieu} "
        f"({tableau['taux'].max() * 100:.0f} % des usagers tués ou hospitalisés)"
    )
    figure = colonnes_pourcentages(
        taux, titre, "Usagers tués ou hospitalisés (%)", COULEURS
    )
    st.pyplot(figure)
    plt.close(figure)
    st.caption(
        "Paris est à part : il est passé à 30 km/h en août 2021, et sans le séparer "
        "l'effet de la vitesse se mélangerait à l'effet Paris (H3). Vitesses avec au "
        f"moins {SEUIL_USAGERS} usagers ; vitesse inconnue exclue (ANO-08)."
    )
