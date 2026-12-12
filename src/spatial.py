"""Geographic leverage diagnostics, without claiming independent blocks."""

from pathlib import Path
import sys
import pandas as pd
from pyproj import Transformer
from scipy.stats import spearmanr
from .paired import sites, TARGET
from .evaluate import METHODS


def omit_blocks(scores):
    points = sites()
    x, y = Transformer.from_crs(4326, 32611, always_xy=True).transform(
        points.lon, points.lat
    )
    paired = points.join(
        scores.query("buffer_m==35 and status=='ok'").set_index("site_id"),
        validate="1:1",
    )
    methods = [k for k in METHODS if k in paired]
    paired = paired.dropna(subset=methods)
    rows = []
    for offset in [0, 500]:
        blocks = pd.Series(
            list(zip((x + offset) // 1000, (y + offset) // 1000)), index=points.index
        )
        for _, group in paired.groupby(blocks):
            remaining = paired.drop(group.index)
            for method in methods:
                rows.append(
                    dict(
                        offset=offset,
                        method=method,
                        omitted=len(group),
                        rho=spearmanr(remaining[TARGET], remaining[method]).statistic,
                    )
                )
    return (
        pd.DataFrame(rows)
        .groupby(["method", "offset"])
        .agg(
            blocks=("rho", "size"),
            largest=("omitted", "max"),
            minimum=("rho", "min"),
            maximum=("rho", "max"),
        )
        .reset_index()
    )


def family(scores, draws=10000):
    """Common-site max |rho| and a within-role rank diagnostic."""
    import numpy as np
    from .evaluate import ranks

    points = sites()
    fields = [m for m in METHODS if m in scores]
    wide = (
        scores.pivot(index="site_id", columns="buffer_m", values=fields)
        .loc[points.index]
        .dropna(axis=1, how="all")
    )
    if wide.isna().any().any() or not scores.status.eq("ok").all():
        raise ValueError("full paired panel required")
    x = ranks(wide.to_numpy().T)
    y = ranks(points[TARGET].to_numpy())
    obs = x @ y
    rng = np.random.default_rng(0)
    null = rng.permuted(np.tile(y, (draws, 1)), axis=1)
    maximum = np.abs(null @ x.T).max(axis=1)
    roles = points.category.replace({"CG_exceeding_backup": "CG_exceeding"})
    ranked = wide.rank()
    residual = ranked - ranked.groupby(roles).transform("mean")
    target = points[TARGET].rank()
    yres = target - target.groupby(roles).transform("mean")
    return pd.DataFrame(
        dict(
            method=wide.columns.get_level_values(0),
            buffer_m=wide.columns.get_level_values(1),
            rho=obs,
            p_family=(1 + (maximum[:, None] >= abs(obs) - 1e-12).sum(0)) / (draws + 1),
            centered_rank_r=residual.corrwith(yres).to_numpy(),
        )
    )


if __name__ == "__main__":
    omit_blocks(pd.read_csv(Path(sys.argv[1]))).to_csv(sys.argv[2], index=False)

    family(pd.read_csv(sys.argv[1])).to_csv(
        Path(sys.argv[2]).with_name("family.csv"), index=False
    )
