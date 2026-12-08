"""Partie « Conditions » du tableau de bord (axe de David) : vitesse autorisée.

`panneau(tables)` reçoit les tables déjà filtrées et dessine le panneau de la vue
d'ensemble : le taux de gravité par vitesse maximale autorisée, Paris à part.
"""

import streamlit as st

from app import graphes
from app.theme import COMPTAGES, compter, constat
from src import indicators as ind

SEUIL_USAGERS = 500  # en dessous, un taux de gravité n'est pas affiché


def panneau(tables):
    mot = compter("conditions_compter")
    tableau = ind.taux_par_vitesse(ind.usagers_contexte(tables), COMPTAGES[mot])
    tableau = tableau[tableau["usagers"] >= SEUIL_USAGERS]
    if tableau.empty:
        st.info("Trop peu d'usagers avec les filtres choisis.")
        return

    vitesse, territoire = tableau["taux"].idxmax()
    lieu = "à Paris" if territoire == "Paris" else "hors de Paris"
    constat(
        f"Taux le plus élevé : {vitesse:.0f} km/h {lieu} "
        f"({tableau['taux'].max() * 100:.1f} % des usagers {mot})".replace(".", ",")
    )
    st.altair_chart(graphes.colonnes_groupees(tableau, mot), width="stretch")
