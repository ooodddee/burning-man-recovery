"""Offline, paired-site comparisons. No Earth Engine initialization or downloads."""

import argparse
import hashlib
import pickletools
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
SCALES = (10, 20, 30, 35, 50)
TARGET = "debris_ft2_per_acre"
REVISION = "f9e44c814b77203eaa57a6bdbbd535f21ede1415"


def sites():
    raw = pd.read_csv(ROOT / "data/blm_pei_2023_georeferenced_points_v2.csv").set_index(
        "site_id", verify_integrity=True
    )
    final = pd.read_csv(ROOT / "data/blm_pei_2023_latlon_final.csv").set_index(
        "site_id", verify_integrity=True
    )
    assert len(raw) == len(final) == 33
    lon, lat = Transformer.from_crs(26911, 4326, always_xy=True).transform(
        raw.northing_utm, raw.easting_utm
    )
    pd.testing.assert_frame_equal(
        raw.drop(columns=["northing_utm", "easting_utm"]),
        final.loc[raw.index].drop(columns=["lat", "lon"]),
    )
    np.testing.assert_allclose(
        final.loc[raw.index, ["lat", "lon"]], np.c_[lat, lon], atol=1e-7, rtol=0
    )
    return final


def read_array(path):
    """Decode only the legacy NumPy protocol 4 float payload, never execute pickle."""
    if path.suffix == ".npy":
        return np.load(path, allow_pickle=False)
    ops = [(op.name, v) for op, v, _ in pickletools.genops(path.read_bytes())]
    ints = [v for op, v in ops if op == "BININT1"]
    blobs = [v for op, v in ops if op in ("BINBYTES", "SHORT_BINBYTES") and v != b"b"]
    if (
        ops[0] != ("PROTO", 4)
        or len(blobs) != 1
        or not all(("SHORT_BINUNICODE", s) in ops for s in ("ndarray", "f4", "<"))
        or ints[:2] != [0, 1]
        or len(ints) < 5
        or ints[4] != 4
        or ("NEWFALSE", None)
        != ops[next(i for i, (_, v) in enumerate(ops) if v == blobs[0]) - 1]
    ):
        raise ValueError("unsupported cache encoding")
    return np.frombuffer(blobs[0], "<f4").reshape(ints[2:5])


def validate(pair):
    a, b = pair
    if a.shape != b.shape or a.ndim != 3 or a.shape[-1] != 4 or min(a.shape[:2]) < 2:
        raise ValueError("unmatched or malformed grids")
    x = np.stack(pair).astype(float)
    if not np.isfinite(x).all() or x.min() <= 0 or x.max() > 10000:
        raise ValueError("missing or out-of-range DN")
    return x


def spectral(x):
    delta = np.abs(x[1] - x[0]) / 10000
    return dict(
        rgb_mae=delta[..., :3].mean(),
        nir_mae=delta[..., 3].mean(),
        four_mae=delta.mean(),
        clip_fraction=((x[..., :3] <= 2000) | (x[..., :3] >= 5500)).mean(),
    )


def distance(a, b):
    denom = np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1)
    if not np.isfinite(denom).all() or np.any(denom == 0):
        raise ValueError("invalid embedding")
    return np.clip(1 - (a * b).sum(axis=-1) / denom, 0, 2)


def representations(tokens, cnn):
    if tokens.ndim != 3 or tokens.shape[:2] != (2, 257) or cnn.shape != (2, 2048):
        raise ValueError("expected two ViT-B/14 and pooled ResNet50 outputs")
    return dict(
        cls=distance(*tokens[:, 0]),
        local=distance(*tokens[:, 1:]).mean(),
        pooled=distance(*tokens[:, 1:].mean(axis=1)),
        resnet=distance(*cnn),
    )


def encoder(folder, weights):
    import torch
    from torchvision.models import resnet50
    from transformers import Dinov2Model
    from .features import patch_to_pil

    device = "cuda" if torch.cuda.is_available() else "cpu"
    net = resnet50()
    if (
        not hashlib.sha256(Path(weights).read_bytes())
        .hexdigest()
        .startswith("11ad3fa6")
    ):
        raise ValueError("expected ImageNet V2 weights")
    net.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    net.fc = torch.nn.Identity()
    net.eval().to(device)
    vit = (
        Dinov2Model.from_pretrained(folder, local_files_only=True, use_safetensors=True)
        .eval()
        .to(device)
    )

    @torch.inference_mode()
    def encode(x, interpolation=Image.Resampling.BILINEAR, legacy=False):
        images = [patch_to_pil(p).resize((224, 224), interpolation) for p in x]
        if legacy:
            images = [
                p.resize((256, 256), Image.Resampling.BICUBIC).crop((16, 16, 240, 240))
                for p in images
            ]
        a = np.stack(images) / 255.0
        a = (a - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
        batch = torch.tensor(a, dtype=torch.float32, device=device).permute(0, 3, 1, 2)
        tokens = vit(batch).last_hidden_state.cpu().numpy().astype(float)
        if legacy:
            return distance(*tokens[:, 0])
        return representations(tokens, net(batch).cpu().numpy().astype(float))

    return encode


def run(cache, out, encode=None, suffix=".pkl"):
    rows = []
    for site in sites().index:
        for m in SCALES:
            row = dict(site_id=site, buffer_m=m, status="ok")
            rows.append(row)
            paths = [
                cache / f"{site}__{w}__buffer{m}{suffix}"
                for w in ("baseline", "pei_period")
            ]
            try:
                x = validate([read_array(p) for p in paths])
            except (FileNotFoundError, ValueError) as err:
                row["status"] = (
                    "missing" if isinstance(err, FileNotFoundError) else str(err)
                )
                continue
            row.update(
                height=x.shape[1],
                width=x.shape[2],
                sha256=hashlib.sha256(x.tobytes()).hexdigest(),
                **spectral(x),
            )
            if encode:
                row.update(encode(x))
                if m == 35:
                    row["legacy"] = encode(x, legacy=True)
                    row["nearest"] = encode(x, Image.Resampling.NEAREST)["cls"]
                    shifted = x.copy()
                    shifted[1, :, 1:] = x[1, :, :-1]
                    row["shift"] = encode(shifted)["cls"]
    pd.DataFrame(rows).to_csv(out, index=False, mode="x")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--models", nargs=2, metavar=("DINO_DIR", "RESNET_FILE"))
    p.add_argument("--npy", action="store_true")
    args = p.parse_args()
    run(
        args.cache,
        args.out,
        encoder(*args.models) if args.models else None,
        ".npy" if args.npy else ".pkl",
    )
