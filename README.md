# Burning Man 2023 • Satellite change and ground debris

How closely does visible surface change track the October 11 BLM debris inspection? The archived DINOv2 CLS correlation was 0.056 among 33 selectively georeferenced sites. A single recovered or disturbed state cannot be established from these measurements. Only 18 of the sites entered the final 120-site inspection.

## Round 2 • Measurement validity

Matching a nominal 0.1-acre inspection circle changed RGB ρ from .356 to .432. The paired interval for the difference includes zero. Exact coordinates are missing for 102 official passes. Treat these results as exploratory.

* [Follow-up findings and study readiness](reports/FOLLOWUP.md)
* [Footprint geometry, dates and comparisons](reports/FOOTPRINT_ANALYSIS.md)
* [Sampling inventory](reports/inspection_inventory.csv) and [five-category visualization](reports/roles.png)
* [Offline reproduction without model downloads](reports/RUN.md)

## Research materials

* [Research report and experiment status](reports/REPORT.md)
* [Technical audit and corrected schema](reports/AUDIT.md)
* [Reproduction guide](reports/RUN.md)
* [Offline sample audit](notebooks/08_sample_and_scale.ipynb) and [paired analysis](notebooks/09_paired_replay.ipynb)

![Selected monitoring sites and paired estimates](reports/comparison.png)

The original data, source helpers and six notebooks remain intact. Use 08 and 09 for current results. The initial [README at 3383c77](https://github.com/ooodddee/burning-man-recovery/blob/3383c77/README.md) made stronger claims about recovery and spatial robustness than the available evidence supports.

## Sources

[BLM post-event report](data/BLM_BurningMan2023_Inspection.pdf), modified Copernicus Sentinel-2 data (2023) via [Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED) and [Earth Search](https://earth-search.aws.element84.com/v1/), [DINOv2 base](https://huggingface.co/facebook/dinov2-base) and [torchvision ResNet50](https://pytorch.org/vision/stable/models/generated/torchvision.models.resnet50.html). Code is MIT licensed. Source data and checkpoints retain their original terms.
