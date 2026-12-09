"""Chiffres clés du tableau de bord (TB-01), à afficher en haut de la page d'accueil.

`afficher(tables)` reçoit les tables déjà filtrées (même format que `load_idf()`) et
dessine une rangée de cinq indicateurs qui se recalculent avec les filtres.
"""

import math
import sys
from pathlib import Path

# streamlit lance le script depuis app/ : on ajoute la racine du dépôt pour importer src
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from src import indicators as ind


def pourcent(x):
    """0.0582 donne « 5,8 % »."""
    return f"{x * 100:.1f} %".replace(".", ",")


def entier(n):
    """12171 donne « 12 171 »."""
    return f"{n:,}".replace(",", " ")


def afficher(tables):
    """Rangée des chiffres clés pour les tables (déjà filtrées) reçues."""
    chiffres = ind.indicateurs_cles(tables)
    annees = chiffres["annees"]
    colonnes = st.columns(5, gap="small")
    colonnes[0].metric("Accidents corporels", entier(chiffres["accidents"]))
    colonnes[1].metric(
        "Accidents graves", entier(chiffres["accidents_graves"]),
        help="Au moins un usager tué ou hospitalisé.",
    )  # fmt: skip
    colonnes[2].metric(
        "Tués", entier(chiffres["tues"]),
        help=f"Soit {chiffres['tues'] / max(annees, 1):.0f} par an en moyenne.",
    )  # fmt: skip
    colonnes[3].metric(
        "Taux de gravité", pourcent(chiffres["taux_gravite"]),
        help="Part des usagers impliqués qui sont tués ou hospitalisés.",
    )  # fmt: skip
    premiere, derniere = chiffres["premiere_annee"], chiffres["derniere_annee"]
    evolution = chiffres["evolution_tues"]
    colonnes[4].metric(
        f"Tués {derniere} vs {premiere}" if derniere != premiere else "Tués : évolution",
        "-" if math.isnan(evolution) else f"{evolution * 100:+.1f} %".replace(".", ","),
        help="Évolution du nombre de tués entre la première et la dernière année "
        "choisies. Il faut au moins deux années.",
    )  # fmt: skip
    st.caption(
        f"{entier(chiffres['usagers'])} usagers impliqués sur {annees} année(s). "
        "Source : ONISR, BAAC 2019-2024."
    )
