"""Graphiques partagés par les notebooks et le tableau de bord."""

import matplotlib.pyplot as plt
import pandas as pd

from src.carte import PALETTE
from src.indicators import DEBUT_APRES, FIN_AVANT

COULEURS_ZONES = {"Paris": "#c2410c", "Petite couronne": "#475569"}
COULEURS_AGG = {"Hors agglomération": "#257de0", "En agglomération": "#00b894"}
DATE_30 = pd.Timestamp("2021-08-30")
SOURCE = "Source : ONISR, BAAC 2019-2024"


def citer_source(ax, hauteur=-0.12):
    """Écrit la source en bas à droite du graphique."""
    ax.text(1, hauteur, SOURCE, transform=ax.transAxes, ha="right", fontsize=8)


def courbe_base_100(mensuel, legende, lissage, titre=None):
    """Évolution mensuelle de Paris et de la petite couronne, en base 100.

    `mensuel` a une colonne par zone et un mois par ligne. La base 100 est la moyenne
    de la période « avant » (janvier 2019 à février 2020). `lissage` est la largeur,
    en mois, de la moyenne glissante centrée. `titre` remplace le titre par défaut.
    """
    base = mensuel[mensuel.index <= FIN_AVANT].mean()
    indice = (mensuel / base * 100).rolling(lissage, center=True).mean()

    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.axvspan(FIN_AVANT, DEBUT_APRES, color="#e5e7eb", zorder=0)
    ax.text(
        FIN_AVANT + (DEBUT_APRES - FIN_AVANT) / 2,
        0.04,
        "Covid, exclu de la comparaison",
        transform=ax.get_xaxis_transform(),
        ha="center",
        fontsize=8,
        color="#4b5563",
    )
    ax.axvline(DATE_30, color="#111827", linewidth=1, linestyle="--")
    ax.text(
        DATE_30 + pd.Timedelta(days=25),
        0.97,
        "30 km/h à Paris",
        transform=ax.get_xaxis_transform(),
        va="top",
    )
    ax.axhline(100, color="#9ca3af", linewidth=0.8)
    for nom, couleur in COULEURS_ZONES.items():
        ax.plot(indice.index, indice[nom], color=couleur, linewidth=2, label=nom)

    ax.set_ylabel(f"{legende}, base 100 = 2019 à fév. 2020")
    ax.set_title(
        titre
        or f"{legende} à Paris et en petite couronne (moyenne glissante sur {lissage} mois)"
    )
    ax.legend(frameon=False, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    citer_source(ax)
    fig.tight_layout()
    return fig


def etiqueter(ax, tableau, notes=None):
    """Écrit chaque pourcentage au bout de sa barre, rien pour une valeur vide.

    Les valeurs sont lues dans `tableau` (en %) et non sur les barres : pandas dessine
    une valeur vide comme une barre de longueur 0, qui afficherait « 0,0 % ».
    """
    series = (
        [tableau] if isinstance(tableau, pd.Series) else [tableau[c] for c in tableau]
    )
    for barres, valeurs in zip(ax.containers, series):
        etiquettes = [
            "" if pd.isna(v) else f"{v:.1f} %".replace(".", ",") for v in valeurs
        ]
        if notes is not None and isinstance(tableau, pd.Series):
            etiquettes = [
                f"{e} · {n}" for e, n in zip(etiquettes, notes[tableau.index])
            ]
        ax.bar_label(barres, labels=etiquettes, padding=3, fontsize=8)


def barres_pourcentages(tableau, titre, axe, couleurs=None, notes=None):
    """Barres horizontales de proportions, affichées en %.

    `tableau` est une Series (une barre par ligne) ou un DataFrame (une barre par
    colonne dans chaque ligne), avec des valeurs entre 0 et 1. Les valeurs vides
    ne sont pas dessinées. `couleurs` associe un nom de colonne à une couleur.
    `notes` (Series seulement) ajoute un texte après le pourcentage de chaque barre.
    """
    tableau = tableau * 100
    nb_barres = tableau.size
    fig, ax = plt.subplots(figsize=(9, 1.2 + 0.45 * nb_barres))
    if isinstance(tableau, pd.Series):
        tableau.plot.barh(ax=ax, color="#257de0", width=0.7, edgecolor="white")
    else:
        tableau.plot.barh(
            ax=ax,
            color=[couleurs[c] for c in tableau.columns] if couleurs else None,
            width=0.8,
            edgecolor="white",
            linewidth=2,
        )
        ax.legend(frameon=False, loc="lower right")
    etiqueter(ax, tableau, notes)
    ax.invert_yaxis()  # première ligne du tableau en haut
    ax.set_xlabel(axe)
    ax.set_ylabel("")
    ax.set_title(titre, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(x=0.12)  # place pour les étiquettes au bout des barres
    citer_source(ax, hauteur=-0.6 / (1.2 + 0.45 * nb_barres))
    fig.tight_layout()
    return fig


def colonnes_pourcentages(tableau, titre, axe, couleurs):
    """Colonnes groupées de proportions, en %.

    Un groupe par ligne de `tableau`, une colonne par colonne de `tableau`, avec des
    valeurs entre 0 et 1 ; les valeurs vides ne sont pas dessinées.
    """
    tableau = tableau * 100
    fig, ax = plt.subplots(figsize=(9, 4.5))
    tableau.plot.bar(
        ax=ax,
        color=[couleurs[c] for c in tableau.columns],
        width=0.8,
        edgecolor="white",
        linewidth=2,
        rot=0,
    )
    etiqueter(ax, tableau)
    ax.legend(frameon=False, loc="upper left")
    ax.set_ylabel(axe)
    ax.set_xlabel("")
    ax.set_title(titre, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(y=0.1)
    citer_source(ax)
    fig.tight_layout()
    return fig


def courbes_par_an(tableau, titre, axe, couleurs=None):
    """Une courbe par colonne de `tableau`, avec une année par ligne.

    `couleurs` associe un nom de colonne à une couleur ; les colonnes absentes sont
    grises. 2020 est grisée : année de confinement (ANO-12).
    """
    fig, ax = plt.subplots(figsize=(10, 4.5))
    if 2020 in tableau.index:
        ax.axvspan(2019.5, 2020.5, color="#e5e7eb", zorder=0)
        ax.text(2020, 0.97, "Confinement", transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=8, color="#4b5563")  # fmt: skip
    for nom in tableau.columns:
        couleur = (couleurs or {}).get(nom, "#9ca3af")
        ax.plot(tableau.index, tableau[nom], marker="o", linewidth=2,
                color=couleur, label=nom)  # fmt: skip
    ax.set_xticks(tableau.index)
    ax.set_ylabel(axe)
    ax.set_ylim(bottom=0)
    ax.set_title(titre, loc="left")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1, 1))
    ax.spines[["top", "right"]].set_visible(False)
    citer_source(ax)
    fig.tight_layout()
    return fig


def carte_chaleur(tableau, titre, legende):
    """Tableau de comptes en couleurs, avec la valeur écrite dans chaque case.

    Même palette orange que la carte des départements : plus c'est foncé, plus il y a
    d'accidents graves.
    """
    fig, ax = plt.subplots(figsize=(7, 3.8))
    image = ax.imshow(tableau.to_numpy(), cmap=PALETTE, aspect="auto")
    ax.set_xticks(range(tableau.shape[1]), tableau.columns)
    ax.set_yticks(range(tableau.shape[0]), tableau.index)
    ax.tick_params(length=0)
    ax.xaxis.tick_top()
    for i in range(tableau.shape[0]):
        for j in range(tableau.shape[1]):
            ax.text(j, i, tableau.iat[i, j], ha="center", va="center", fontsize=8)
    for cote in ax.spines.values():
        cote.set_visible(False)
    fig.colorbar(image, ax=ax, shrink=0.8, label=legende)
    ax.set_title(titre, loc="left", pad=22)
    citer_source(ax, hauteur=-0.1)
    fig.tight_layout()
    return fig
