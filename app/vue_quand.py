"""Partie « Quand » du tableau de bord (axe d'Alexandre) : heures, jours, années.

`panneau(tables)` reçoit les tables déjà filtrées et dessine le panneau de la vue
d'ensemble : la carte de chaleur heure × jour, puis la courbe Paris / petite couronne.
"""

import matplotlib.pyplot as plt
import streamlit as st

from src import indicators as ind
from src.graphiques import COULEURS_ZONES, carte_chaleur, courbes_par_an

JOURS_COMPLETS = dict(
    zip(
        ind.JOURS,
        ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"],
    )
)
DATE_30 = 2021 + 242 / 365  # 30 août 2021, en fraction d'année pour l'axe des années


def montrer(figure):
    st.pyplot(figure)
    plt.close(figure)  # sinon pyplot garde chaque figure ouverte en mémoire


def chaleur(tables):
    tableau = ind.graves_par_heure_et_jour(tables)
    if tableau.to_numpy().sum() == 0:
        st.info("Aucun accident grave avec les filtres choisis.")
        return
    heure, jour = tableau.stack().idxmax()
    titre = (
        f"Le plus d'accidents graves : le {JOURS_COMPLETS[jour]} "
        f"entre {heure.replace('-', ' et ')}"
    )
    montrer(carte_chaleur(tableau, titre, "accidents graves"))


def paris_petite_couronne(tables):
    par_an = ind.accidents_par_an(tables)
    if par_an.shape[1] < 2 or len(par_an) < 2:
        st.info("La courbe demande Paris, la petite couronne et au moins deux années.")
        return
    debut, fin = par_an.index.min(), par_an.index.max()
    indice = par_an / par_an.loc[debut] * 100
    paris, couronne = (
        indice.loc[fin, "Paris"] - 100,
        indice.loc[fin, "Petite couronne"] - 100,
    )
    titre = (
        f"De {debut} à {fin}, accidents corporels : {paris:+.0f} % à Paris, "
        f"{couronne:+.0f} % en petite couronne"
    )
    figure = courbes_par_an(
        indice,
        titre,
        f"Accidents corporels, base 100 en {debut}",
        couleurs=COULEURS_ZONES,
    )
    ax = figure.axes[0]
    ax.axhline(100, color="#9ca3af", linewidth=0.8)
    if debut < DATE_30 < fin:
        ax.axvline(DATE_30, color="#111827", linewidth=1, linestyle="--")
        ax.text(
            DATE_30,
            0.03,
            " 30 km/h à Paris",
            transform=ax.get_xaxis_transform(),
            fontsize=8,
        )
    ax.set_ylim(indice.min().min() - 10, indice.max().max() + 10)
    montrer(figure)


def panneau(tables):
    chaleur(tables)
    paris_petite_couronne(tables)
    st.caption(
        "2020 est une année de confinement. La baisse plus forte à Paris coïncide avec "
        "le passage à 30 km/h, sans le prouver : la circulation et la part du vélo ont "
        "aussi changé."
    )
