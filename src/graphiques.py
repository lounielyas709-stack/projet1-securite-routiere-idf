"""Graphiques partagés par les notebooks et le tableau de bord."""

import matplotlib.pyplot as plt
import pandas as pd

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


def barres_pourcentages(tableau, titre, axe, couleurs=None):
    """Barres horizontales de proportions, affichées en %.

    `tableau` est une Series (une barre par ligne) ou un DataFrame (une barre par
    colonne dans chaque ligne), avec des valeurs entre 0 et 1. Les valeurs vides
    ne sont pas dessinées. `couleurs` associe un nom de colonne à une couleur.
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
    for barres in ax.containers:
        etiquettes = [f"{v:.1f} %".replace(".", ",") for v in barres.datavalues]
        ax.bar_label(barres, labels=etiquettes, padding=3, fontsize=8)
    ax.invert_yaxis()  # première ligne du tableau en haut
    ax.set_xlabel(axe)
    ax.set_ylabel("")
    ax.set_title(titre, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(x=0.12)  # place pour les étiquettes au bout des barres
    citer_source(ax, hauteur=-0.6 / (1.2 + 0.45 * nb_barres))
    fig.tight_layout()
    return fig


def barres_taux(tableau, titre, couleur_mise_en_avant=None, horizontal=True):
    """Taux de gravité par groupe, en barres, avec le nombre d'usagers sous chaque barre.

    `tableau` est le résultat de `taux_gravite` (colonnes usagers, graves, taux).
    `couleur_mise_en_avant` est un dictionnaire {groupe: couleur} pour faire ressortir
    certaines barres ; les autres sont grises.
    """
    couleurs = [
        (couleur_mise_en_avant or {}).get(groupe, "#94a3b8") for groupe in tableau.index
    ]
    etiquettes = [f"{g}\n({n:,} usagers)".replace(",", " ")
                  for g, n in zip(tableau.index, tableau["usagers"])]  # fmt: skip
    pourcentages = tableau["taux"] * 100

    if horizontal:
        fig, ax = plt.subplots(figsize=(9, 0.55 * len(tableau) + 1.2))
        barres = ax.barh(etiquettes[::-1], pourcentages[::-1], color=couleurs[::-1])
        ax.set_xlabel("Part des usagers tués ou hospitalisés (%)")
    else:
        fig, ax = plt.subplots(figsize=(10, 4.5))
        barres = ax.bar(etiquettes, pourcentages, color=couleurs)
        ax.set_ylabel("Part des usagers tués ou hospitalisés (%)")
        ax.tick_params(axis="x", labelsize=8)
    ax.bar_label(barres, fmt="%.1f %%", padding=3)
    ax.set_title(titre)
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(1, -0.02, "Source : ONISR, BAAC IDF 2019-2024", transform=fig.transFigure,
            ha="right", va="bottom", fontsize=8)  # fmt: skip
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
