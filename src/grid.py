"""Small public Sentinel-2 L2A windows for an independent grid and date check."""

import json
import sys
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
from pyproj import Transformer

from .paired import sites, spectral, validate

DATES = ("20230814", "20231008", "20230812", "20231006")
# Fixed 7 × 5 km rectangle on the native 11TLF grid, upper left (309000,4520000).
X, Y = 309000, 4520000


def catalog(cache):
    for month, start, end in (("08", "01", "19"), ("10", "05", "17")):
        path = cache / month
        if not path.exists():
            url = (
                "https://earth-search.aws.element84.com/v1/search?collections=sentinel-2-l2a"
                f"&bbox=-119.25,40.76,-119.17,40.81&datetime=2023-{month}-{start}T00:00:00Z/2023-{month}-{end}T23:59:59Z"
            )
            with urlopen(url, timeout=30) as response:
                data = json.load(response)
            if data["numberMatched"] != len(data["features"]):
                raise ValueError("incomplete STAC response")
            path.write_text(json.dumps(data["features"]))
        yield from json.loads(path.read_text())


def download(cache):
    import rasterio

    cache.mkdir(parents=True, exist_ok=True)
    for item in catalog(cache):
        date = item["id"].split("_")[2]
        if date not in DATES or "_11TLF_" not in item["id"]:
            continue
        print(item["id"], flush=True)
        for name in ("scl", "blue", "green", "red", "nir"):
            for offset, width in ((0, 5000), (5000, 2000)):
                path = cache / f"{date}_{name}{offset or ''}.npy"
                if path.exists():
                    continue
                asset = item["assets"][name]
                s = 20 if name == "scl" else 10
                if not asset["href"].startswith(
                    "https://sentinel-cogs.s3.us-west-2.amazonaws.com/"
                ):
                    raise ValueError("unexpected asset host")
                with rasterio.Env(
                    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                    GDAL_HTTP_MULTIRANGE="SERIAL",
                    GDAL_HTTP_MAX_RETRY="2",
                ):
                    with rasterio.open(asset["href"]) as ds:
                        if ds.crs.to_epsg() != 32611 or tuple(ds.transform)[:6] != (
                            s,
                            0,
                            300000,
                            0,
                            -s,
                            4600020,
                        ):
                            raise ValueError("unexpected tile grid")
                        a = ds.read(
                            1,
                            window=rasterio.windows.Window(
                                (9000 + offset) // s, 80020 // s, width // s, 5000 // s
                            ),
                        )
                if s == 10:
                    meta = asset["raster:bands"][0]
                    if meta["offset"] != -0.1 or meta["scale"] != 0.0001:
                        raise ValueError("unexpected calibration")
                    if (
                        item["properties"].get("earthsearch:boa_offset_applied")
                        is not True
                    ):
                        raise ValueError("expected offset-corrected COG")
                    a = a.astype(float)
                else:
                    a = a.repeat(2, 0).repeat(2, 1)
                np.save(path, a)


def scene(cache, date):
    return np.stack(
        [
            np.hstack([np.load(cache / f"{date}_{k}{tag}.npy") for tag in ("", "5000")])
            for k in ("blue", "green", "red", "nir", "scl")
        ],
        -1,
    )


def crop(a, x, y, radius=3):
    r, c = int((Y - y) // 10), int((x - X) // 10)
    if min(r, c, a.shape[0] - 1 - r, a.shape[1] - 1 - c) < radius:
        raise ValueError("outside raster")
    return a[r - radius : r + radius + 1, c - radius : c + radius + 1]


def check(cache, encode=None):
    scenes = {d: scene(cache, d) for d in DATES}
    project = Transformer.from_crs(4326, 32611, always_xy=True)
    rows = []
    for site, point in sites().iterrows():
        x, y = project.transform(point.lon, point.lat)
        for pre, post in (DATES[:2], DATES[2:]):
            pair = np.stack([crop(scenes[d], x, y) for d in (pre, post)])
            row = dict(
                site_id=site,
                pre=pre,
                post=post,
                classes="|".join(map(str, np.unique(pair[..., 4]).astype(int))),
            )
            rows.append(row)
            if not np.isin(pair[..., 4], [4, 5, 6]).all():
                row["status"] = "SCL"
                continue
            try:
                a = validate(pair[..., :4])
            except ValueError:
                row["status"] = "DN"
                continue
            row.update(status="ok", **spectral(a))
            if encode:
                row.update(encode(a))
    return pd.DataFrame(rows)


def locate(cache, patches):
    """Match exact pixel values within ±2 pixels of expected patch origin."""
    from .paired import read_array, SCALES

    scenes = [scene(cache, d) for d in DATES[:2]]
    project = Transformer.from_crs(4326, 32611, always_xy=True)
    rows = []
    for site, point in sites().iterrows():
        x, y = project.transform(point.lon, point.lat)
        for m in SCALES:
            origins = []
            classes = []
            for image, window in zip(scenes, ("baseline", "pei_period")):
                patch = read_array(patches / f"{site}__{window}__buffer{m}.pkl")
                h, w = patch.shape[:2]
                r, c = int((Y - y) // 10) - h // 2, int((x - X) // 10) - w // 2
                matches = [
                    (i, j)
                    for i in range(r - 2, r + 3)
                    for j in range(c - 2, c + 3)
                    if np.array_equal(image[i : i + h, j : j + w, :4], patch)
                ]
                origins.append(matches[0] if len(matches) == 1 else None)
                if len(matches) == 1:
                    i, j = matches[0]
                    classes.extend(
                        np.unique(image[i : i + h, j : j + w, 4]).astype(int)
                    )
            rows.append(
                dict(
                    site_id=site,
                    buffer_m=m,
                    row=(origins[0] or (None, None))[0],
                    col=(origins[0] or (None, None))[1],
                    height=h,
                    width=w,
                    matched=origins.count(None) == 0,
                    aligned=origins[0] is not None and origins[0] == origins[1],
                    classes="|".join(map(str, sorted(set(classes)))),
                )
            )
    return pd.DataFrame(rows)


def reconstruct(cache, dest):
    """Replay the exact archived windows using only public assets."""
    import hashlib
    from .paired import ROOT

    dest.mkdir(parents=True, exist_ok=True)
    scenes = [scene(cache, d) for d in DATES[:2]]
    for w in pd.read_csv(ROOT / "reports/windows.csv").itertuples():
        pair = [a[w.row : w.row + w.height, w.col : w.col + w.width] for a in scenes]
        if not all((a[..., 4] == 5).all() for a in pair):
            raise ValueError("scene classification changed")
        x = validate([a[..., :4] for a in pair])
        if hashlib.sha256(x.astype("<f8").tobytes()).hexdigest() != w.sha256:
            raise ValueError(f"pixel mismatch at {w.site_id}, {w.buffer_m}")
        for name, values in zip(("baseline", "pei_period"), x):
            path = dest / f"{w.site_id}__{name}__buffer{w.buffer_m}.npy"
            if path.exists():
                np.testing.assert_equal(np.load(path), values)
            else:
                np.save(path, values)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    download(directory)
    reconstruct(directory, directory / "patches")
