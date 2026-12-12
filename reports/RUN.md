# Reproduction guide

## Round 2 offline validation

From the repository root use Python 3.12 in a fresh environment. After installing the six direct dependencies, all analysis and tests below run offline. No model weights, Torch, Google services or GPU are needed.

```bash
python -m pip install -r requirements-validation.txt
python -m unittest discover -s tests -v
python -m src.followup results/round2
```

The last command recreates the two figures and five analysis CSVs in a separate directory. Omitting the directory regenerates them in reports/. The tests compare numerical output to committed tables, verify the archived grid scores against the bundled pixels and inspect figure data and counts. The historical 35 m and model inputs are read from reports/scores.csv and reports/native_grid.csv. Bootstrap seed is 0. Small floating-point or font-rendering differences across platforms are possible.

The separate inspection inventory is a source transcription. To verify it with Poppler's pdftotext installed, after the previous commands run

```bash
python -c "from src.sampling import inventory; inventory().to_csv('results/round2/inspection_inventory.csv')"
diff reports/inspection_inventory.csv results/round2/inspection_inventory.csv
```

data/pei_native.npz contains the site IDs, EPSG:32611 centers and four date-keyed arrays shaped 33 × 7 × 7 × 5 in B2, B3, B4, B8, SCL order. These are modified Copernicus Sentinel-2 data (2023) extracted from the earlier public Earth Search windows. To rebuild from an existing native cache containing the 40 src.grid .npy pieces use

```bash
python -c "from src.footprint import pack; pack('results/replay','results/round2/pei_native.npz')"
```

The following instructions apply only to the previous broader model replay.


Use Python 3.12 from the repository root. The original notebooks are archival. Start with 08 and 09 for offline review of saved outputs. Their code cells also run as ordinary Python. Install Jupyter separately if needed. For Colab, open the notebook on the research branch, clone that branch in a setup cell, change into the checkout with %cd, and install the pinned packages with %pip. Restart after replacing core libraries and return to the checkout. A local CPU works. GPU is optional.

## Environment and tests

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-research.txt
python -m unittest discover -s tests -v
```

Use compatible CUDA wheels instead of the CPU index on GPU hosts. Direct dependencies are pinned. The environment is not a transitive lock. Small floating-point differences across devices are expected.

## Public replay

Use a fresh experiment directory for each code or parameter change. Within that run, completed raster windows and score tables are reused by name. Keep intermediate files under ignored results/. The following reads small windows of four public Sentinel-2 L2A scenes using range requests, checks CRS and calibration, and reconstructs all original pair footprints. No paid API, Drive, Colab or GEE is needed. Checkpoints total approximately 449 MB. Reuse existing verified weights if available.

```bash
set -e
D=results/replay
mkdir -p "$D/dino"
python -m src.grid "$D"
rev=f9e44c814b77203eaa57a6bdbbd535f21ede1415
for file in config.json model.safetensors; do
  test -s "$D/dino/$file" || curl -fLsS "https://huggingface.co/facebook/dinov2-base/resolve/$rev/$file" -o "$D/dino/$file"
done
test -s "$D/resnet.pth" || curl -fLsS https://download.pytorch.org/models/resnet50-11ad3fa6.pth -o "$D/resnet.pth"
OMP_NUM_THREADS=1 python -m src.replay "$D" "$D/dino" "$D/resnet.pth"
python -m src.evaluate "$D" "$D/report"
python -m src.spatial "$D/scores.csv" "$D/report/blocks.csv"
python -m src.diagnostics "$D/scores.csv" "$D/report/roles.png"
```

The replay verifies SHA-256 for both weights. windows.csv records offsets relative to upper left (309000,4520000) in EPSG:32611 and SHA-256 over C-order little-endian float64 arrays ordered August then October, B2/B3/B4/B8. If validation fails, inspect STAC versions and grid metadata before changing anything. Keep earlier runs intact. The dates in dates.csv are keyed by August start image. scores.csv and native_grid.csv are site-level, comparisons.csv and dates.csv are summaries. Filter status before analysis. For a spectral-only run use `python -m src.paired results/replay/patches results/replay/spectral.csv --npy` and call src.evaluate.analyze with group 'buffer_m'. The combined figure requires the neural models.

## Optional private archive and GEE

If Drive is already authorized, mount it in Colab and point src.paired at MyDrive/burning_man_cache/patch_cache without --npy for the historical protocol-4 arrays. Use a fresh output path, then compare hashes to windows.csv. To reproduce the archived five-scale leave-one-out and maximum-statistic columns, supply copies of the five canonical_site_results_buffer_*m.csv files from MyDrive/burning_man_repo/results alongside scores.csv before running src.evaluate. Without those, the figure uses recomputed legacy 35 m scores and historical.csv stays available as a saved summary. No Drive write is required.

For a future GEE replication obtain approval before authentication or acquisition. Use the Earth Engine Python API and an authorized project set at runtime, never a committed config. Original 02–05 require a private config module, Drive paths and Colab and would make redundant requests. Prefer the following protocol.

1. Inventory cached assets first. Pin COPERNICUS/S2_SR_HARMONIZED tile 11TLF to 2023-08-14 and 2023-10-08. Alternate dates are 08-12 and 10-06. Confirm image IDs and UTC dates before export.
2. Select B2/B3/B4/B8 and SCL. Apply the shared validity policy in grid.check, nearest-neighbor SCL, no zero fill. GEE harmonized DN needs no extra offset. Use the same EPSG:32611 transform [10,0,309000,0,-10,4520000] and 700 by 500 pixel extent. Save scene IDs, masks and affine metadata. Compare window hashes before repeating inference.
3. For a city test obtain the inspection frame, valid polygon and full site coordinates first. Use contiguous native-grid windows, define an eligible background by stratum, and preserve the sample design in randomization. For temporal extensions match prior-year dates, document weather, and track valid scene counts per cell before considering composites. Neither extension is required for the paired study.

## Fast offline verification

The new site scores are included so all paired inferences can be checked without inference hardware or a network connection. Run the following in a fresh ignored output directory.

```bash
python -m src.evaluate reports results/offline
python -m src.spatial reports/scores.csv results/offline/blocks.csv
python -m src.diagnostics reports/scores.csv results/offline/roles.png
```

The supplied scatter uses the archived distances. Offline regeneration uses the numerically equivalent recomputation. The reports include derived measurements from public scenes, not Drive cache files.
