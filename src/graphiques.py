"""Graphiques partagés par les notebooks et le tableau de bord."""

import matplotlib.pyplot as plt
import pandas as pd

from src.indicators import DEBUT_APRES, FIN_AVANT

COULEURS_ZONES = {"Paris": "#c2410c", "Petite couronne": "#475569"}
COULEURS_AGG = {"Hors agglomération": "#257de0", "En agglomération": "#00b894"}
DATE_30 = pd.Timestamp("2021-08-30")
SOURCE = "Source : ONISR, BAAC 2019-2024"
TAILLE_PANNEAU = (7, 3.5)  # même format pour les quatre panneaux de la vue d'ensemble
ACCENT = "#c2410c"  # la valeur dont parle le titre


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


def barres_pourcentages(
    tableau, titre, axe, couleurs=None, notes=None, taille=None, mise_en_avant=None
):
    """Barres horizontales de proportions, affichées en %.

    `tableau` est une Series (une barre par ligne) ou un DataFrame (une barre par
    colonne dans chaque ligne), avec des valeurs entre 0 et 1. Les valeurs vides
    ne sont pas dessinées. `couleurs` associe un nom de colonne à une couleur.
    `notes` (Series seulement) ajoute un texte après le pourcentage de chaque barre.
    `taille` impose la taille de la figure, sinon la hauteur suit le nombre de barres.
    `mise_en_avant` (Series seulement) : la ligne dessinée en ACCENT, les autres en
    `couleurs` (une couleur).
    """
    tableau = tableau * 100
    taille = taille or (9, 1.2 + 0.45 * tableau.size)
    fig, ax = plt.subplots(figsize=taille)
    if isinstance(tableau, pd.Series):
        couleur = couleurs or "#257de0"
        if mise_en_avant is not None:
            couleur = [ACCENT if i == mise_en_avant else couleur for i in tableau.index]
        tableau.plot.barh(ax=ax, color=couleur, width=0.7, edgecolor="white")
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
    citer_source(ax, hauteur=-0.9 / taille[1])
    fig.tight_layout()
    return fig


def colonnes_pourcentages(tableau, titre, axe, couleurs, taille=TAILLE_PANNEAU):
    """Colonnes groupées de proportions, en %.

    Un groupe par ligne de `tableau`, une colonne par colonne de `tableau`, avec des
    valeurs entre 0 et 1 ; les valeurs vides ne sont pas dessinées.
    """
    tableau = tableau * 100
    fig, ax = plt.subplots(figsize=taille)
    tableau.plot.bar(
        ax=ax,
        color=[couleurs[c] for c in tableau.columns],
        width=0.8,
        edgecolor="white",
        linewidth=2,
        rot=0,
    )
    etiqueter(ax, tableau)
    ax.grid(axis="y", color="#e4e7eb")
    ax.set_axisbelow(True)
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


def par_heure(
    serie,
    titre,
    axe,
    couleur,
    forme="barres",
    taille=TAILLE_PANNEAU,
    mise_en_avant=None,
):
    """Une valeur par heure de 0 à 23, en barres ou en courbe (graphiques d'Alexandre).

    `mise_en_avant` : l'heure dessinée en ACCENT.
    """
    fig, ax = plt.subplots(figsize=taille)
    if forme == "barres":
        couleurs = [ACCENT if h == mise_en_avant else couleur for h in serie.index]
        ax.bar(serie.index, serie, color=couleurs)
    else:
        ax.plot(serie.index, serie, color=couleur, marker="o", linewidth=2)
        ax.fill_between(serie.index, serie, color=couleur, alpha=0.08)
        if mise_en_avant is not None:
            ax.plot(
                mise_en_avant, serie[mise_en_avant], "o", color=ACCENT, markersize=9
            )
    ax.grid(axis="y", color="#e4e7eb")
    ax.set_axisbelow(True)
    ax.set_xticks(range(0, 24, 2), [f"{h}h" for h in range(0, 24, 2)])
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Heure")
    ax.set_ylabel(axe)
    ax.set_title(titre, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    citer_source(ax, hauteur=-0.2)
    fig.tight_layout()
    return fig


def colonnes(serie, titre, axe, couleur="#3a6ea5", mise_en_avant=None):
    """Une colonne par ligne de `serie`, avec sa valeur au-dessus.

    `mise_en_avant` : la ligne dessinée en ACCENT.
    """
    fig, ax = plt.subplots(figsize=(9, 4))
    couleurs = [ACCENT if i == mise_en_avant else couleur for i in serie.index]
    barres = ax.bar([str(i) for i in serie.index], serie, color=couleurs)
    etiquettes = [f"{v:.2f}".replace(".", ",") for v in serie]
    ax.bar_label(barres, labels=etiquettes, padding=3, fontsize=8)
    ax.set_ylim(bottom=0)
    ax.set_ylabel(axe)
    ax.set_title(titre, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    citer_source(ax)
    fig.tight_layout()
    return fig


def carte_chaleur(tableau, titre, legende):
    """Tableau jours (lignes) × heures (colonnes), plus foncé quand la valeur est haute."""
    fig, ax = plt.subplots(figsize=(10, 3.8))
    image = ax.imshow(
        tableau.to_numpy(dtype=float), cmap="Oranges", aspect="auto", vmin=0
    )
    ax.set_xticks(range(0, 24, 2), [f"{h}h" for h in range(0, 24, 2)])
    ax.set_yticks(range(len(tableau)), tableau.index)
    ax.set_title(titre, loc="left")
    ax.spines[:].set_visible(False)
    fig.colorbar(image, ax=ax, label=legende)
    citer_source(ax, hauteur=-0.17)
    fig.tight_layout()
    return fig
