"""Partie « Quand » du tableau de bord (axe d'Alexandre) : les heures.

`panneau(tables)` reçoit les tables déjà filtrées et dessine deux graphiques, chacun
dans un onglet : le nombre d'accidents graves par heure, puis la part des accidents qui
sont graves. L'analyse complète (jours, mois, années, test de H1) est dans
`notebooks/02_quand.ipynb`.
"""

import streamlit as st

from app import graphes
from app.theme import constat
from src import indicators as ind


def panneau(tables):
    heures = ind.accidents_par_heure(tables)
    if heures["graves"].sum() == 0:
        st.info("Aucun accident grave avec les filtres choisis.")
        return

    nombre, part = st.tabs(["Nombre par heure", "Part d'accidents graves"])
    with nombre:
        pic = heures["graves"].idxmax()
        constat(f"Le plus d'accidents graves à {pic}h ({heures['graves'].max()})")
        st.altair_chart(graphes.par_heure(heures, pic), width="stretch")
    with part:
        haut, bas = heures["part_graves"].idxmax(), heures["part_graves"].idxmin()
        constat(
            f"À {haut}h, {heures['part_graves'].max():.0f} % des accidents sont graves, "
            f"contre {heures['part_graves'].min():.0f} % à {bas}h"
        )
        st.altair_chart(graphes.par_heure(heures, haut, "courbe"), width="stretch")
