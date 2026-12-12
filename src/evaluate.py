"""Site-level rank analysis with paired resampling."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

from .paired import sites, TARGET, SCALES

METHODS = (
    "cls",
    "local",
    "pooled",
    "resnet",
    "rgb_mae",
    "nir_mae",
    "four_mae",
    "legacy",
    "nearest",
    "shift",
)


def ranks(x):
    r = rankdata(x, axis=-1)
    r -= r.mean(axis=-1, keepdims=True)
    norm = np.linalg.norm(r, axis=-1, keepdims=True)
    return np.divide(r, norm, out=np.full_like(r, np.nan), where=norm > 0)


def summarize(frame, methods, draws=10000):
    a = frame[[TARGET] + methods].to_numpy(float)
    a = a[np.isfinite(a).all(axis=1)].T
    n = a.shape[1]
    if n < 4:
        return []
    idx = np.random.default_rng(0).integers(n, size=(draws, n))
    y = ranks(a[0, idx])
    rows = []
    ref = None
    for key, values in zip(methods, a[1:]):
        boot = (ranks(values[idx]) * y).sum(-1)
        if ref is None:
            ref = boot
        rho, p = spearmanr(a[0], values)
        low, high = np.nanpercentile(boot, [2.5, 97.5])
        dl, dh = np.nanpercentile(boot - ref, [2.5, 97.5])
        rows.append(
            dict(
                method=key,
                n=n,
                rho=rho,
                p_asymptotic=p,
                low=low,
                high=high,
                reference=methods[0],
                delta=rho - rows[0]["rho"] if rows else 0,
                delta_low=dl,
                delta_high=dh,
                valid_draws=int(np.isfinite(boot).sum()),
            )
        )
    return rows


def analyze(scores, group, out):
    points = sites()
    rows = []
    for label, frame in scores.groupby(group):
        data = frame.set_index("site_id", verify_integrity=True)
        if set(data.index) != set(points.index):
            raise ValueError("expected one record per site including exclusions")
        data = points.join(data)
        methods = [k for k in METHODS if k in data and data[k].notna().any()]
        if not methods:
            continue
        valid = data.loc[data.status.eq("ok")].dropna(subset=methods)
        for subset, df in (
            ("all", valid),
            ("overlap", valid[~valid.category.isin(["POI", "replaced_excluded"])]),
        ):
            for record in summarize(df, methods):
                rows.append({group: label, "subset": subset, **record})
    result = pd.DataFrame(rows)
    result.to_csv(out, index=False, float_format="%.7g")
    return result


def historical(cache):
    points = sites()
    result = []
    for m in SCALES:
        frame = pd.read_csv(
            cache / f"canonical_site_results_buffer_{m}m.csv"
        ).set_index("site_id", verify_integrity=True)
        assert len(frame) == len(points) and frame.buffer_m.eq(m).all()
        frame = frame.loc[points.index]
        pd.testing.assert_frame_equal(
            points[[TARGET, "category", "lat", "lon"]],
            frame[[TARGET, "category", "lat", "lon"]],
        )
        np.testing.assert_allclose(
            frame.rts - frame.rts_adj, (frame.rts - frame.rts_adj).mean(), atol=1e-6
        )
        result.append(frame.rts.rename(m))
    return pd.concat(result, axis=1)


def sensitivity(values, points, draws=10000):
    """Common label permutations across all buffers. Exchangeability is hypothetical."""
    x = ranks(values.to_numpy().T)
    y = ranks(points[TARGET].to_numpy())
    obs = x @ y
    shuffled = np.random.default_rng(0).permuted(np.tile(y, (draws, 1)), axis=1)
    maxima = np.abs(shuffled @ x.T).max(axis=1)
    loo = np.array(
        [
            [
                spearmanr(col.drop(i), points[TARGET].drop(i)).statistic
                for i in points.index
            ]
            for _, col in values.items()
        ]
    )
    return pd.DataFrame(
        dict(
            buffer_m=values.columns,
            rho=obs,
            loo_min=loo.min(1),
            loo_max=loo.max(1),
            p_max=(1 + (maxima[:, None] >= abs(obs) - 1e-12).sum(0)) / (draws + 1),
        )
    )


def report(cache, out):
    import matplotlib.pyplot as plt

    out.mkdir(exist_ok=True, parents=True)
    points = sites()
    archive = (cache / "canonical_site_results_buffer_35m.csv").exists()
    if archive:
        values = historical(cache)
        sensitivity(values, points).to_csv(out / "historical.csv", index=False)
    scores = pd.read_csv(cache / "scores.csv")
    res = analyze(scores, "buffer_m", out / "comparisons.csv")
    primary = scores.query("buffer_m == 35").set_index("site_id").loc[points.index]
    if not archive:
        values = primary.legacy.to_frame(35)
    if archive:
        print(
            "legacy max absolute deviation", (primary.legacy - values[35]).abs().max()
        )
    print(
        "CLS rank agreement",
        primary[["cls", "legacy", "nearest", "shift", "rgb_mae"]].corr("spearman").cls,
    )
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 5), layout="constrained")
    for group, color in zip(
        ("overlap", "POI", "replaced_excluded"), ("#00685f", "#cb6200", "#6352a0")
    ):
        keep = (
            points.category.eq(group)
            if group != "overlap"
            else ~points.category.isin(["POI", "replaced_excluded"])
        )
        ax.scatter(
            points.loc[keep, TARGET],
            values.loc[keep, 35],
            color=color,
            label=f"{group.replace('_',' ')} ({keep.sum()})",
        )
    ax.set(
        xlabel="Debris (ft²/acre)",
        ylabel="Legacy CLS cosine distance",
        title="35 m request • selected sites",
    )
    ax.legend(frameon=False, fontsize=9)
    table = res.query("buffer_m == 35 and subset == 'all'").iloc[::-1]
    bx.axvline(0, color="0.7", lw=1)
    bx.errorbar(
        table.rho,
        table.method,
        xerr=[table.rho - table.low, table.high - table.rho],
        fmt="o",
        color="#00685f",
        capsize=3,
    )
    bx.set(
        xlabel="Spearman ρ with debris  •  95% site bootstrap",
        title="Cached pairs • 33 sites",
        xlim=(-1, 1),
    )
    fig.savefig(out / "comparison.png", dpi=160)
    plt.close(fig)
    if (cache / "native_grid.csv").exists():
        analyze(pd.read_csv(cache / "native_grid.csv"), "pre", out / "dates.csv")


if __name__ == "__main__":
    report(Path(sys.argv[1]), Path(sys.argv[2]))
