"""Fractional intersection of a circular PEI plot with native Sentinel-2 cells."""

from math import pi, sqrt
from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.integrate import quad
from .grid import X, Y, DATES, scene, crop
from .paired import ROOT, sites

AREA = 4356 * 0.3048**2
RADIUS = sqrt(AREA / pi)
ROPE = (37 + 2 / 12) * 0.3048
CACHE = ROOT / "data/pei_native.npz"
PAIRS = (DATES[:2], DATES[2:])
BANDS = ("B2", "B3", "B4", "B8")
SPECTRAL = ["rgb_mae", "nir_mae", "four_mae"]


def centers():
    points = sites()
    project = Transformer.from_crs(4326, 32611, always_xy=True)
    return {k: project.transform(v.lon, v.lat) for k, v in points.iterrows()}


def pack(directory, dest=CACHE):
    """Build a small stand-alone cache from src.grid native windows."""
    coords = centers()
    arrays = {}
    for date in DATES:
        raster = scene(Path(directory), date)
        arrays[date] = np.stack([crop(raster, x, y) for x, y in coords.values()])
    np.savez_compressed(dest, ids=list(coords), xy=list(coords.values()), **arrays)


def overlap(x0, y0, r=RADIUS):
    """Area inside radius r for a 10 m cell whose lower left is relative to center."""
    left, right = max(-r, x0), min(r, x0 + 10)
    if left >= right or y0 >= r or y0 + 10 <= -r:
        return 0.0

    def length(x):
        h = sqrt(max(0.0, r * r - x * x))
        return max(0.0, min(h, y0 + 10) - max(-h, y0))

    cuts = [
        sign * sqrt(r * r - y * y)
        for y in (y0, y0 + 10)
        if abs(y) < r
        for sign in (-1, 1)
    ]
    return quad(
        length,
        left,
        right,
        points=[v for v in cuts if left < v < right],
        epsabs=1e-10,
        epsrel=1e-11,
    )[0]


def weights(x, y, r=RADIUS):
    """North-up 7x7 window around the containing cell. Preserve subcell phase."""
    col, row = int((x - X) // 10), int((Y - y) // 10)
    w = np.array(
        [
            [
                overlap(X + 10 * (col + j) - x, Y - 10 * (row + i + 1) - y, r)
                for j in range(-3, 4)
            ]
            for i in range(-3, 4)
        ]
    )
    np.testing.assert_allclose(w.sum(), pi * r * r, rtol=1e-10)
    return w


def measure(before, after, w):
    a = np.stack([before, after]).astype(float)
    if a.shape != (2, *w.shape, 5):
        raise ValueError("two registered B2/B3/B4/B8/SCL windows required")
    values = a[..., :4]
    dn = (np.isfinite(values) & (values > 0) & (values <= 10000)).all(axis=(0, 3))
    clear = np.isin(a[..., 4], [4, 5, 6]).all(axis=0)
    inside = w > 0
    valid = inside & dn & clear
    area = w.sum() if valid.sum() == inside.sum() else w[valid].sum()
    delta = (
        np.average(
            abs(values[1, valid] - values[0, valid]) / 10000, axis=0, weights=w[valid]
        )
        if area
        else np.full(4, np.nan)
    )
    return dict(
        total_m2=w.sum(),
        valid_m2=area,
        coverage=area / w.sum(),
        intersecting_pixels=inside.sum(),
        valid_pixels=valid.sum(),
        invalid_dn=(inside & ~dn).sum(),
        invalid_scl=(inside & ~clear).sum(),
        status=(
            "missing"
            if not area
            else "ok" if valid.sum() == inside.sum() else "partial"
        ),
        **dict(zip(BANDS, delta)),
        rgb_mae=delta[:3].mean(),
        nir_mae=delta[3],
        four_mae=delta.mean()
    )


def calculate(cache=CACHE, r=RADIUS):
    points = sites()
    coords = centers()
    result = []
    with np.load(cache, allow_pickle=False) as raw:
        if list(raw["ids"]) != list(coords):
            raise ValueError("cache site mismatch")
        np.testing.assert_allclose(raw["xy"], list(coords.values()), rtol=0, atol=1e-6)
        for pre, post in PAIRS:
            a, b = raw[pre], raw[post]
            for i, (key, (x, y)) in enumerate(coords.items()):
                result.append(
                    dict(
                        site_id=key,
                        category=points.at[key, "category"],
                        pre=int(pre),
                        post=int(post),
                        easting=x,
                        northing=y,
                        radius_m=r,
                        **measure(a[i], b[i], weights(x, y, r))
                    )
                )
    return pd.DataFrame(result)
