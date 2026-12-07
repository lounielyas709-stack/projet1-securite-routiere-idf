"""Axe Quand : un seul graphique, nombre et part d'accidents graves par heure."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src.cleaning import load_idf

FIG = Path("figures")


def table_accidents() -> pd.DataFrame:
    """Une ligne par accident. grave = 1 si au moins un tué (2) ou hospitalisé (3)."""
    t = load_idf()
    c = t["caracteristiques"].copy()
    u = t["usagers"]
    grave = u.assign(g=u["grav"].isin([2, 3])).groupby("Num_Acc")["g"].max()
    acc = c.merge(grave.rename("grave"), on="Num_Acc", how="left")
    acc["grave"] = acc["grave"].fillna(False).astype(int)
    acc["heure"] = pd.to_numeric(acc["heure"], errors="coerce")
    return acc


def graphique_unique(acc: pd.DataFrame) -> pd.DataFrame:
    """Barres : accidents graves par heure. Courbe : part d'accidents graves."""
    par_h = acc.dropna(subset=["heure"]).groupby("heure")["grave"].agg(["sum", "count"])
    par_h["taux"] = par_h["sum"] / par_h["count"] * 100

    fig, ax = plt.subplots(figsize=(10, 5.2))
    ax.bar(par_h.index, par_h["sum"], color="#2b6cb0")
    ax.set_xticks(range(24))
    ax.set_xlabel("Heure")
    ax.set_ylabel("Accidents graves (barres)")

    ax2 = ax.twinx()
    ax2.plot(par_h.index, par_h["taux"], color="#c53030", marker="o")
    ax2.set_ylim(0, None)
    ax2.set_ylabel("Part d'accidents graves, en % (courbe)")

    ax.set_title("Quand surviennent les accidents graves ?")
    ax.text(
        0.99, -0.16, "Source : ONISR, IDF 2019-2024",
        transform=ax.transAxes, ha="right", fontsize=8,
    )
    fig.tight_layout()
    fig.savefig(FIG / "quand_unique.png", dpi=150)
    plt.close(fig)
    return par_h


def main() -> None:
    plt.switch_backend("Agg")
    FIG.mkdir(exist_ok=True)
    acc = table_accidents()
    print("Accidents :", len(acc), "| dont graves :", acc["grave"].sum())

    par_h = graphique_unique(acc)
    print("\nPart d'accidents graves par heure (%) :")
    print(par_h["taux"].round(1))

    periode = acc["lum"].map(
        {1: "Jour", 2: "Crépuscule/aube", 3: "Nuit", 4: "Nuit", 5: "Nuit"}
    )
    print("\nPart d'accidents graves selon la luminosité (%) :")
    print((acc.groupby(periode)["grave"].mean() * 100).round(1))


if __name__ == "__main__":
    main()