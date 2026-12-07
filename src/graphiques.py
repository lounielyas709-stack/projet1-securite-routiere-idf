"""Graphiques partagés par les notebooks et le tableau de bord."""

import matplotlib.pyplot as plt
import pandas as pd

from src.indicators import DEBUT_APRES, FIN_AVANT

COULEURS_ZONES = {"Paris": "#c2410c", "Petite couronne": "#475569"}
DATE_30 = pd.Timestamp("2021-08-30")


def courbe_base_100(mensuel, legende, lissage):
    """Évolution mensuelle de Paris et de la petite couronne, en base 100.

    `mensuel` a une colonne par zone et un mois par ligne. La base 100 est la moyenne
    de la période « avant » (janvier 2019 à février 2020). `lissage` est la largeur,
    en mois, de la moyenne glissante centrée.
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
        f"{legende} à Paris et en petite couronne (moyenne glissante sur {lissage} mois)"
    )
    ax.legend(frameon=False, loc="lower left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(
        1,
        -0.12,
        "Source : ONISR, BAAC 2019-2024",
        transform=ax.transAxes,
        ha="right",
        fontsize=8,
    )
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
