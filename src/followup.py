"""Generate the Round 2 tables and figures offline."""

from pathlib import Path
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from .paired import ROOT, TARGET, sites
from .footprint import calculate, ROPE, SPECTRAL, PAIRS
from .evaluate import summarize
from .sampling import sensitivity, composition
from .diagnostics import plot

REPORTS = ROOT / "reports"


def panel(frame):
    data = frame.set_index("site_id", verify_integrity=True)
    if "status" in data:
        data.loc[data.status.ne("ok"), SPECTRAL] = np.nan
    return sites().join(
        data.drop(columns=["category"], errors="ignore"), validate="1:1"
    )


def compare(frame, name, pre, post, methods):
    data = panel(frame)
    valid = data[data.status.eq("ok")]
    for row in summarize(valid, methods):
        yield dict(
            support=name,
            pre=pre,
            post=post,
            missing=len(data) - row["n"],
            min_coverage=(
                data.coverage.min()
                if "coverage" in data
                else float(data.status.eq("ok").all())
            ),
            **{
                k: row[k]
                for k in [
                    "method",
                    "n",
                    "rho",
                    "low",
                    "high",
                    "p_asymptotic",
                    "valid_draws",
                ]
            },
        )


def chart(table, path):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharex=True)
    for ax, (pre, post) in zip(axes, PAIRS):
        a = table[
            (table.pre == int(pre))
            & table.method.isin(SPECTRAL)
            & ~table.support.eq("rope")
        ]
        supports = a.support.unique()
        for shift, key, label, color in zip(
            [-0.21, 0, 0.21],
            SPECTRAL,
            ["RGB", "NIR", "Four bands"],
            ["#096b66", "#a94616", "#6151aa"],
        ):
            b = a[a.method == key].set_index("support").loc[supports]
            ax.errorbar(
                b.rho,
                np.arange(len(b)) + shift,
                xerr=[b.rho - b.low, b.high - b.rho],
                fmt="o",
                color=color,
                label=label,
                capsize=2,
                ms=4,
            )
        ax.set_yticks(np.arange(len(supports)), supports)
        ax.set_ylim(len(supports) - 0.5, -0.5)
        ax.axvline(0, color=".75", lw=1)
        ax.set(
            title=f"Aug {int(pre[-2:])} to Oct {int(post[-2:])}, 2023",
            xlabel="Spearman ρ with debris",
            xlim=(-0.3, 0.85),
        )
    fig.suptitle("Spectral change across supports • pointwise 95% site bootstrap")
    fig.legend(
        *axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False
    )
    fig.tight_layout(rect=(0, 0.09, 1, 0.98))
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return fig


def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(REPORTS / "scores.csv")
    native = pd.read_csv(REPORTS / "native_grid.csv")
    foot = calculate()
    rope = calculate(r=ROPE)
    foot.to_csv(out / "footprint_scores.csv", index=False)
    rows = []
    for pre, post in PAIRS:
        for frame, name, methods in [
            (foot, "0.1 acre", SPECTRAL),
            (rope, "rope", SPECTRAL),
            (native, "7×7 cells", SPECTRAL + ["cls", "resnet"]),
        ]:
            rows.extend(
                compare(
                    frame[frame.pre == int(pre)], name, int(pre), int(post), methods
                )
            )
    for m, frame in old.groupby("buffer_m"):
        rows.extend(
            compare(
                frame,
                f"{m} m",
                *map(int, PAIRS[0]),
                SPECTRAL + ["cls", "resnet"] + (["legacy"] if m == 35 else []),
            )
        )
    result = pd.DataFrame(rows)
    result.to_csv(out / "footprint_comparison.csv", index=False)
    chart(result, out / "footprint_comparison.png")
    plot(old, out / "roles.png")
    groups = []
    roles = []
    stats = []
    base = panel(old.query("buffer_m==35"))
    for name, frame in [
        ("35 m", base),
        ("0.1 acre", panel(foot[foot.pre == int(PAIRS[0][0])])),
    ]:
        groups.extend(dict(support=name, **row) for row in composition(frame))
        roles.extend(sensitivity(frame, name))
    for key in SPECTRAL:
        a = base[[TARGET, key]].join(
            panel(foot[foot.pre == int(PAIRS[0][0])])[[key]].rename(
                columns={key: "footprint"}
            )
        )
        stats.append(summarize(a, [key, "footprint"])[1])
    for name, records in [
        ("sample_composition", groups),
        ("role_centering_sensitivity", roles),
        ("paired_differences", stats),
    ]:
        pd.DataFrame(records).to_csv(out / f"{name}.csv", index=False)


if __name__ == "__main__":
    generate(Path(sys.argv[1]) if len(sys.argv) > 1 else REPORTS)
