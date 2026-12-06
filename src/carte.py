"""Carte des départements d'Île-de-France avec Matplotlib, sans bibliothèque de géographie.

Deux panneaux : l'IDF entière, puis un zoom sur Paris et la petite couronne, où les
quatre départements sont trop petits pour être lus sur la vue d'ensemble.
"""

import math

import matplotlib.pyplot as plt
from matplotlib import colormaps, colors
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Polygon, Rectangle

PETITE_COURONNE = {"75", "92", "93", "94"}
ZOOM = (2.13, 2.62, 48.70, 49.0)  # longitude min, max, latitude min, max
# Position des étiquettes dans le zoom : le centre du rectangle tombe mal pour ces formes.
POSITIONS_ZOOM = {
    "75": (2.345, 48.858),
    "92": (2.22, 48.84),
    "93": (2.48, 48.92),
    "94": (2.47, 48.77),
}
# Palette orange coupée avant les teintes les plus sombres, pour que les points restent visibles.
PALETTE = colors.LinearSegmentedColormap.from_list(
    "oranges_clairs", colormaps["Oranges"]([0.08, 0.3, 0.55])
)


def contours_exterieurs(geometrie):
    """Anneaux extérieurs d'un Polygon ou d'un MultiPolygon GeoJSON."""
    if geometrie["type"] == "Polygon":
        return [geometrie["coordinates"][0]]
    return [polygone[0] for polygone in geometrie["coordinates"]]


def centre(geometrie):
    """Centre du rectangle qui englobe la forme : suffisant pour placer une étiquette."""
    points = [p for anneau in contours_exterieurs(geometrie) for p in anneau]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


def panneau(ax, contours, valeurs, norme, points, zoom):
    for departement in contours["features"]:
        code = departement["properties"]["code"]
        couleur = PALETTE(norme(valeurs[code]))
        for anneau in contours_exterieurs(departement["geometry"]):
            ax.add_patch(
                Polygon(
                    anneau,
                    closed=True,
                    facecolor=couleur,
                    edgecolor="#1f1f1f",
                    linewidth=0.7,
                )
            )

    if points is not None:
        ax.scatter(
            points["long"], points["lat"], s=3 if zoom else 1, c="#1f1f1f",
            linewidths=0, alpha=0.8, zorder=3,
        )  # fmt: skip

    for departement in contours["features"]:
        code = departement["properties"]["code"]
        if (code in PETITE_COURONNE) != zoom:
            continue
        x, y = POSITIONS_ZOOM[code] if zoom else centre(departement["geometry"])
        ax.text(
            x, y, f"{code} · {valeurs[code]:.0f}", ha="center", va="center",
            fontsize=8, weight="bold", zorder=4,
            bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.85},
        )  # fmt: skip

    # Un degré de longitude est plus court qu'un degré de latitude à cette hauteur.
    ax.set_aspect(1 / math.cos(math.radians(48.8)))
    ax.axis("off")
    if zoom:
        ax.set_xlim(ZOOM[0], ZOOM[1])
        ax.set_ylim(ZOOM[2], ZOOM[3])
        ax.set_title("Zoom sur Paris et la petite couronne", fontsize=9)
    else:
        ax.autoscale_view()
        ax.add_patch(
            Rectangle(
                (ZOOM[0], ZOOM[2]), ZOOM[1] - ZOOM[0], ZOOM[3] - ZOOM[2],
                fill=False, edgecolor="#1d4e89", linewidth=1.2, linestyle="--", zorder=5,
            )
        )  # fmt: skip


def carte_departements(contours, valeurs, legende, points=None):
    """Dessine la carte et renvoie la figure.

    contours : GeoJSON des départements (indicators.charger_contours)
    valeurs : dict ou Series {code département: valeur} qui colore chaque département
    legende : texte sous l'échelle de couleur
    points : DataFrame avec des colonnes lat et long, dessinées en points (facultatif)
    """
    valeurs = dict(valeurs)  # accepte aussi une Series pandas
    norme = colors.Normalize(vmin=min(valeurs.values()), vmax=max(valeurs.values()))
    figure, (vue, zoom) = plt.subplots(
        1, 2, figsize=(10, 5), gridspec_kw={"width_ratios": [1.15, 1]}
    )
    panneau(vue, contours, valeurs, norme, points, zoom=False)
    panneau(zoom, contours, valeurs, norme, points, zoom=True)

    echelle = figure.colorbar(
        ScalarMappable(norm=norme, cmap=PALETTE), ax=[vue, zoom],
        orientation="horizontal", fraction=0.05, pad=0.03, shrink=0.5,
    )  # fmt: skip
    echelle.set_label(legende)
    return figure
