"""Five source categories, with separate four- and five-role diagnostics."""

import sys
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
from .paired import TARGET, sites
from .sampling import ROLES, center


def plot(scores, path):
    points = sites().join(
        scores.query("buffer_m==35").set_index("site_id"), validate="1:1"
    )
    roles = points.category
    four = roles.replace({"CG_exceeding_backup": "CG_exceeding"})
    panels = [points, center(points, four), center(points, roles)]
    fig, axes = plt.subplots(1, 3, figsize=(14, 5))
    for role, (label, color, marker) in ROLES.items():
        keep = roles.eq(role)
        for ax, data in zip(axes, panels):
            ax.scatter(
                data.loc[keep, TARGET],
                data.loc[keep, "rgb_mae"],
                label=f"{label} ({keep.sum()})",
                color=color,
                marker=marker,
                s=53,
                edgecolor="white",
                linewidth=0.6,
            )
    axes[0].set(
        title=f"35 m request • {len(points)} sites",
        xlabel="Debris (ft²/acre)",
        ylabel="RGB mean absolute change",
    )
    for i, ax in enumerate(axes[1:], 1):
        corr = panels[i].corr().iloc[0, 1]
        ax.set(
            title=f"{i+3} groups • centered r = {corr:.3f}",
            xlabel="Centered debris rank",
            ylabel="Centered RGB rank",
        )
        ax.axhline(0, color=".8", zorder=0)
        ax.axvline(0, color=".8", zorder=0)
    fig.legend(
        *axes[0].get_legend_handles_labels(), loc="lower center", ncol=5, frameon=False
    )
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return fig


if __name__ == "__main__":
    plot(pd.read_csv(Path(sys.argv[1])), sys.argv[2])
