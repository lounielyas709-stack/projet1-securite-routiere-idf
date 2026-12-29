"""Apparence commune du tableau de bord : styles des graphiques et des cartes."""

import html

import matplotlib as mpl
import streamlit as st

from src.indicators import GRAVE

BLEU = "#3a6ea5"
BLEU_CLAIR = "#b4c7dd"  # barres qui ne portent pas le constat du titre
COMPTAGES = {"tués ou hospitalisés": GRAVE, "tués": [2]}  # codes grav comptés

CSS = """
<style>
[data-testid="stMainBlockContainer"] {
    padding: 2.5rem 2rem 2rem; max-width: 1800px;
}
.entete h1 { font-size: 2.1rem; font-weight: 700; padding: 0; margin: 0; }
.entete p.sous-titre { color: #52606d; margin: 0.3rem 0 0.8rem; }
.st-key-filtres, [class*="st-key-panneau"], [data-testid="stMetric"] {
    background: #ffffff;
    border: 1px solid #e4e0d8;
    border-radius: 0.75rem;
    box-shadow: 0 1px 3px rgba(31, 41, 51, 0.06);
}
.st-key-filtres { padding: 0.75rem 1rem; }
[data-testid="stMetric"] { padding: 0.9rem 1.1rem; }
[data-testid="stMetricLabel"] p {
    color: #52606d; font-size: 0.85rem; text-transform: uppercase; letter-spacing: 0.04em;
}
[class*="st-key-panneau"] { padding: 1.1rem 1.2rem 0.6rem; }
/* les deux panneaux d'une rangée prennent la même hauteur */
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-panneau"]) { flex: 1 1 auto; }
.axe { display: flex; justify-content: space-between; align-items: baseline; }
.axe-nom {
    color: #c2410c; font-weight: 700; font-size: 0.95rem;
    text-transform: uppercase; letter-spacing: 0.08em;
}
.axe-auteur { color: #7b8794; font-size: 0.95rem; }
/* sélecteur long : avec « .constat » seul, Streamlit impose sa taille de texte */
[data-testid="stMarkdownContainer"] p.constat {
    font-size: 1.35rem; font-weight: 600; line-height: 1.3;
    min-height: 3.5rem; margin: 0.35rem 0 0.2rem;
}
#vg-tooltip-element { font-size: 15px; }
</style>
"""


def appliquer():
    """Styles de la page et des graphiques matplotlib, à appeler en haut du script."""
    st.markdown(CSS, unsafe_allow_html=True)
    mpl.rcParams.update(
        {
            "figure.facecolor": "white",
            "font.size": 10,
            "text.color": "#3e4c59",
            "axes.edgecolor": "#cbd2d9",
            "axes.labelcolor": "#52606d",
            "axes.labelsize": 9,
            "xtick.color": "#52606d",
            "ytick.color": "#52606d",
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
        }
    )


def entete(titre, sous_titre):
    st.markdown(
        f'<div class="entete"><h1>{html.escape(titre)}</h1>'
        f'<p class="sous-titre">{html.escape(sous_titre)}</p></div>',
        unsafe_allow_html=True,
    )


def axe(nom, auteur):
    """Étiquette du panneau : nom de l'axe à gauche, auteur à droite."""
    st.markdown(
        f'<div class="axe"><span class="axe-nom">{html.escape(nom)}</span>'
        f'<span class="axe-auteur">{html.escape(auteur)}</span></div>',
        unsafe_allow_html=True,
    )


def compter(cle):
    """Bouton « Tués ou hospitalisés / Tués seuls » ; renvoie une clé de COMPTAGES."""
    return st.segmented_control(
        "Usagers comptés",
        list(COMPTAGES),
        default="tués ou hospitalisés",
        format_func=lambda mot: "Tués seuls" if mot == "tués" else mot.capitalize(),
        required=True,
        key=cle,
        label_visibility="collapsed",
    )


def constat(texte):
    """Ce que montre le graphique, écrit en gros au-dessus de lui."""
    st.markdown(f'<p class="constat">{html.escape(texte)}</p>', unsafe_allow_html=True)
