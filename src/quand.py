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


def graphiques(acc: pd.DataFrame) -> pd.DataFrame:
    """Deux graphiques : nombre, puis pourcentage d'accidents graves par heure."""
    par_h = acc.dropna(subset=["heure"]).groupby("heure")["grave"].agg(["sum", "count"])
    par_h["taux"] = par_h["sum"] / par_h["count"] * 100

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(par_h.index, par_h["sum"], color="#2b6cb0")
    ax.set_xticks(range(24))
    ax.set_xlabel("Heure")
    ax.set_ylabel("Nombre d'accidents graves")
    ax.set_title("Combien d'accidents graves à chaque heure ?")
    fig.tight_layout()
    fig.savefig(FIG / "quand_nombre.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(par_h.index, par_h["taux"], color="#c53030", marker="o")
    ax.set_xticks(range(24))
    ax.set_ylim(0, None)
    ax.set_xlabel("Heure")
    ax.set_ylabel("% d'accidents graves")
    ax.set_title("Quelle part des accidents est grave à chaque heure ?")
    fig.tight_layout()
    fig.savefig(FIG / "quand_pourcentage.png", dpi=150)
    plt.close(fig)
    return par_h


def main() -> None:
    plt.switch_backend("Agg")
    FIG.mkdir(exist_ok=True)
    acc = table_accidents()
    print("Accidents :", len(acc), "| dont graves :", acc["grave"].sum())

    par_h = graphiques(acc)
    print("\nPart d'accidents graves par heure (%) :")
    print(par_h["taux"].round(1))

    periode = acc["lum"].map(
        {1: "Jour", 2: "Crépuscule/aube", 3: "Nuit", 4: "Nuit", 5: "Nuit"}
    )
    print("\nPart d'accidents graves selon la luminosité (%) :")
    print((acc.groupby(periode)["grave"].mean() * 100).round(1))


if __name__ == "__main__":
    main()