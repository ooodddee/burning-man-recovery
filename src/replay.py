"""Run independent native-grid checks or reproduce the paired comparison."""

import argparse
import hashlib
from pathlib import Path
from .paired import encoder, run, REVISION
from .grid import check


def verify(folder, weights):
    for path, sha in (
        (
            folder / "model.safetensors",
            "d73036b56966966d07975d696bde331762f37297e2f095de8cea0040c3aa0841",
        ),
        (weights, "11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca"),
    ):
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != sha:
                raise ValueError(f"Expected DINO {REVISION} and ImageNet V2 checkpoint")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("dino", type=Path)
    p.add_argument("resnet", type=Path)
    a = p.parse_args()
    verify(a.dino, a.resnet)
    encode = encoder(a.dino, a.resnet)
    scores = a.cache / "scores.csv"
    grid = a.cache / "native_grid.csv"
    if not scores.exists():
        run(a.cache / "patches", scores, encode, ".npy")
    if not grid.exists():
        check(a.cache, encode).to_csv(grid, index=False, mode="x")


if __name__ == "__main__":
    main()
