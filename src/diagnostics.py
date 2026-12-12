"""Plot radiometric change and show sensitivity to inspection role."""

import sys
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
from .paired import TARGET, sites


def plot(scores, path):
    roles = sites().category.replace({"CG_exceeding_backup": "CG_exceeding"})
    points = sites().join(
        scores.query("buffer_m==35").set_index("site_id"), validate="1:1"
    )
    ranks = points[[TARGET, "rgb_mae"]].rank()
    centered = ranks - ranks.groupby(roles).transform("mean")
    fig, axes = plt.subplots(1, 2, figsize=(10, 5))
    for role, label, color in [
        ("CG_exceeding", "Official exceedance", "#a44112"),
        ("backup_passed", "Passing backup", "#087169"),
        ("POI", "Point of interest", "#6257a4"),
        ("replaced_excluded", "Replaced original", "#566379"),
    ]:
        keep = roles.eq(role)
        for ax, data in zip(axes, (points, centered)):
            ax.scatter(
                data.loc[keep, TARGET],
                data.loc[keep, "rgb_mae"],
                label=label,
                color=color,
                s=40,
                alpha=0.85,
            )
    axes[0].set(
        title="All 33 sites",
        xlabel="Debris (ft²/acre)",
        ylabel="Mean absolute RGB reflectance change",
    )
    axes[1].set(
        title="After subtracting each role’s mean rank",
        xlabel="Centered debris rank",
        ylabel="Centered RGB change rank",
    )
    for line in (axes[1].axhline, axes[1].axvline):
        line(0, color=".8", lw=1, zorder=0)
    fig.legend(
        *axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False
    )
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    plot(pd.read_csv(Path(sys.argv[1])), sys.argv[2])
