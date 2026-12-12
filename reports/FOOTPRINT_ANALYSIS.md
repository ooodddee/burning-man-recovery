# Matching the 2023 inspection support

## Geometry and provenance

The [BLM report](../data/BLM_BurningMan2023_Inspection.pdf), page 6, describes a GPS-located stake and a full sweep with a taut 37 ft 2 in rope for random and targeted sites. The intended shape is circular. Individual surveyed boundaries, realized tracks, GPS errors and stake offsets are unavailable. We reconstruct protocol circles, with two slightly different conventions.

* Nominal 0.1 acre = 404.68564224 m². Radius √(area/π) = 11.349689 m.
* Literal rope length = 11.3284 m. Area = 403.169 m². This sensitivity check changes no main-date rank correlation and changes alternate NIR by less than .001.

As in the source pipeline, interpret the smaller projected coordinate as easting and the larger as northing despite reversed headers. Use the archived NAD83 zone 11N conversion to geographic coordinates and project longitude, latitude to WGS84 UTM zone 11N (EPSG:32611, always_xy). Datum choice remains an assumption. Numerical precision is not GPS accuracy. Use projected metres without ground-scale correction.

The bundled 7×7 windows are extracted from the audited public Copernicus Sentinel-2 L2A tile 11TLF, north-up with 10 m pixels. The parent subset has upper left (309000, 4520000). A cell at zero-based column c and row i spans eastings 309000 + 10c through 309000 + 10(c+1) and northings 4520000 − 10(i+1) through 4520000 − 10i. Integer indexing locates the surrounding window only. The circle keeps the full projected center. Every cell intersection is computed by integrating the vertical length shared by the cell and disk, splitting at intersections with horizontal cell edges. The summed area must equal πr² within relative tolerance 1e−10. No pixel-center inclusion rule or rasterized binary mask is used.

## Measurement

Each cell contributes its area inside the disk. For each band compute Σ(area × |October DN − August DN| / 10000) / Σ(area) over cells valid on both dates. The public assets already incorporate the radiometric offset. Require finite DN in (0,10000] for all four bands and SCL 4, 5 or 6 on both dates. The 20 m classification uses nearest-neighbor expansion. Exclude invalid cells from numerator and denominator. Preserve partial measurements with coverage flags, use complete plots for inference and record missing values for zero coverage. Count invalid DN and SCL independently. B2, B3, B4 and B8 in [site scores](footprint_scores.csv) are absolute changes in reflectance units. Average the visible three for RGB, use B8 for NIR, and average all four equally for the combined score.

Each plot intersects 9–12 cells but contains only 4.047 pixel areas. The historical 35 m request covered 64 or 72 cells (15.8–17.8 plots). Area weighting reduces the contribution of surrounding terrain. It assumes the whole-cell reflectance represents its overlapping fraction. Sensor blur, mixed pixels, subpixel shifts and residual atmospheric differences remain. Full coverage means the validity screen passed, not that these errors are absent.

## Results on the 33 selected sites

All 66 plot pairs had 100% coverage. No site was excluded. Each table entry gives Spearman ρ, pointwise 95% percentile interval and approximate two-sided p. The dates were fixed by the earlier cloud ranking. We treat every spectral metric as exploratory.

| Support and dates | RGB | NIR | Four bands |
|---|---|---|---|
| 35 m, Aug 14 to Oct 8 | .356 [.003,.647], .042 | .314 [−.048,.633], .075 | .355 [−.001,.654], .043 |
| Plot, Aug 14 to Oct 8 | .432 [.102,.683], .012 | .364 [.005,.667], .037 | .429 [.090,.688], .013 |
| Plot, Aug 12 to Oct 6 | .406 [.056,.677], .019 | .392 [.032,.668], .024 | .385 [.027,.669], .027 |

![Spectral associations for both date pairs](footprint_comparison.png)

The [complete comparison](footprint_comparison.csv) recomputes correlations from stored scores for 10, 20, 30, 35 and 50 m requests and both fixed 7×7 date pairs. The request labels are buffer distances, not cell sizes. The alternate pair lacks archived five-buffer scores. For archived complete windows the coverage field records full validity from the previous audit. For circles it records minimum valid-area fraction. Full-frame DINOv2 CLS and ResNet50 are supplementary. Legacy CLS is available at 35 m.

[Paired differences](paired_differences.csv) subtract 35 m ρ from the corresponding plot ρ. Changes were +.076 [−.050,.228] for RGB, +.049 [−.122,.249] for NIR and +.074 [−.058,.231] for four bands. Each interval includes zero. Resample 33 whole sites jointly 10,000 times with seed 0, using average ranks for ties and reranking each draw. Intervals assume independent sites and do not account for location error or selection. Two dates share the same sites and ground endpoint. Multiple related tests were examined. Even a Bonferroni threshold for the six nominal plot contrasts alone would be .0083. None meets it. The earlier 38-test family excluded these new comparisons.

## Why no plot embedding?

The diameter spans 2.27 native cells. Stretching that disk to 224×224 and using a 14×14 ViT patch produces 256 contextual tokens from very few independent measurements. Interpolation smooths or repeats samples. Masking suppresses context and introduces an artificial rim whose contrast depends on padding and grid position. A CNN also responds to that rim. The earlier nearest-neighbor and bilinear rankings agreed only at ρ=.256. Neither architecture has been validated for this subcell task. Use them for broader visual context only. The spectral analysis measures surface change, with no direct identification of debris or restoration.
