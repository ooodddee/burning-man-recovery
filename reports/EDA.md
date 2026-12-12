# Exploratory Data Analysis: Satellite Spectral Change and Ground Debris

**Status:** exploratory audit; no new model training or satellite downloads  
**Data branch:** `research/paired-recovery-audit-followup`  
**Primary comparison:** 2023-08-14 to 2023-10-08, 33 georeferenced sites, reconstructed nominal 0.1-acre inspection footprint

## 1. Purpose and scope

This report consolidates the follow-up analysis of the relationship between Sentinel-2 spectral change and BLM ground-measured debris density. It is a measurement-validation case study, not evidence that satellite imagery directly measures debris, ecological recovery, or restoration success.

The analysis uses the already committed site-level measurements and ground-truth inventory. It does not call Google Earth Engine, download imagery, or fit a new computer-vision model.

### Inputs

- [Site-level footprint scores](footprint_scores.csv): B2/B3/B4/B8 absolute reflectance changes, RGB/NIR/four-band summaries, footprint geometry and pixel-validity diagnostics.
- [Georeferenced BLM PEI inventory](../data/blm_pei_2023_latlon_final.csv): site category, coordinates and debris density.
- [Footprint comparison](footprint_comparison.csv): paired rank correlations across spatial supports and date pairs, with site-bootstrap intervals.
- [Paired differences](paired_differences.csv): paired-bootstrap differences between the original 35 m support and the reconstructed inspection footprint.
- [Sample composition](sample_composition.csv) and [role-centering sensitivity](role_centering_sensitivity.csv): sample provenance and category-composition diagnostics.
- [Original measurement protocol and geometry](FOOTPRINT_ANALYSIS.md), plus the [round-two decision memo](FOLLOWUP.md).

The calculations in this report are reproduced in [notebooks/10_exploratory_data_analysis.ipynb](../notebooks/10_exploratory_data_analysis.ipynb). That notebook is source-only when first committed; run it from the repository root to regenerate tables and figures.

## 2. Data integrity and descriptive statistics

The primary 0.1-acre analysis contains 33 unique sites. All 33 primary footprint records have `status=ok`, full valid-area coverage (`coverage=1.0`), and zero invalid-DN and invalid-SCL counts. Each circular footprint intersects 9–12 Sentinel-2 10 m grid cells. These are intersecting cells, not 9–12 independent full-pixel observations.

| Variable | Minimum | Q1 | Median | Mean | SD | Q3 | Maximum |
|---|---:|---:|---:|---:|---:|---:|---:|
| Debris (ft²/acre) | 0.020 | 0.639 | 1.060 | 1.187 | 0.983 | 1.500 | 4.540 |
| RGB MAE | 0.0123 | 0.0562 | 0.0959 | 0.0851 | 0.0406 | 0.1096 | 0.1754 |
| NIR MAE | 0.0031 | 0.0470 | 0.0805 | 0.0746 | 0.0390 | 0.0940 | 0.1668 |
| Four-band MAE | 0.0105 | 0.0557 | 0.0920 | 0.0825 | 0.0400 | 0.1041 | 0.1733 |

The nominal 0.1-acre circle has an area of 404.686 m² and a radius of 11.350 m. The overlap-weighted measurement assigns each cell its area inside the circle. Full coverage means the validity screen passed over the reconstructed footprint; it does not remove mixed-pixel, geolocation, sensor-blur, atmospheric or surface-moisture uncertainty. See [FOOTPRINT_ANALYSIS.md](FOOTPRINT_ANALYSIS.md) for the geometric and radiometric procedure.

## 3. Primary association

Spearman rank correlations for 2023-08-14 to 2023-10-08 are:

| Spectral measure | Spearman ρ | 95% site-bootstrap interval | Approx. two-sided p |
|---|---:|---:|---:|
| RGB MAE | **0.432** | [0.102, 0.683] | 0.0120 |
| NIR MAE | 0.364 | [0.005, 0.667] | 0.0373 |
| Four-band MAE | **0.429** | [0.090, 0.688] | 0.0127 |

These estimates describe a positive association in this selected set of 33 sites. The intervals are site-level percentile bootstrap intervals and assume independent sites. The spatial analysis below shows that this independence assumption is questionable for spectral features.

The six nominal comparisons formed by three spectral measures across two date pairs do not pass a Bonferroni threshold of 0.05/6 = 0.0083. This is only a limited correction for that six-test subset; the wider project also examined multiple supports and learned representations. The results should therefore be described as exploratory, not confirmatory.

### Redundancy among spectral measures

The three summary measures are highly correlated with one another:

| Pair | Spearman ρ |
|---|---:|
| RGB MAE vs. four-band MAE | 0.996 |
| RGB MAE vs. NIR MAE | 0.966 |
| NIR MAE vs. four-band MAE | 0.978 |

Band-level associations with debris are B2 = 0.458, B3 = 0.438, B4 = 0.423 and B8 = 0.364. The current results do not show that NIR contributes an independent signal beyond the visible bands. The three summary metrics should not be presented as three independent replications.

## 4. Date-pair sensitivity

A second fixed date pair, 2023-08-12 to 2023-10-06, gives:

| Measure | Aug 14–Oct 8 ρ | Aug 12–Oct 6 ρ |
|---|---:|---:|
| RGB MAE | 0.432 | 0.406 |
| NIR MAE | 0.364 | 0.392 |
| Four-band MAE | 0.429 | 0.385 |

Across the same 33 sites, the site-level rankings between the two date-pair measurements are highly concordant: RGB ρ = 0.974, NIR ρ = 0.948 and four-band ρ = 0.966. This suggests the spatial ordering is not highly sensitive to the two-day shift in the selected image dates. It is not an independent replication: the sites and ground endpoint are identical, and the image windows overlap in the same season.

## 5. Sample composition and selection

The 33 georeferenced records are not a simple random sample from the official inspection frame:

| Category | n | Median debris | Median RGB MAE | Provenance interpretation |
|---|---:|---:|---:|---|
| `CG_exceeding` | 9 | 1.080 | 0.1096 | Official exceedance sites |
| `CG_exceeding_backup` | 2 | 2.436 | 0.0899 | Exceeding backup sites |
| `backup_passed` | 7 | 0.256 | 0.0737 | Passing backup sites |
| `replaced_excluded` | 9 | 1.500 | 0.0986 | Original sites replaced/excluded from final official sample |
| `POI` | 6 | 0.525 | 0.0407 | Points of interest, not part of the official random pass/fail denominator |

The 18 georeferenced sites overlapping the official sample comprise 11 exceedances and 7 passing backups. The other 15 records comprise 9 replaced/excluded original sites and 6 POIs. In the full 33-site analysis, 21 sites are above 1 ft²/acre (63.6%). That percentage is a property of this assembled georeferenced set; it is not an estimate of the official inspection-frame exceedance rate.

The pooled association is sensitive to how categories are handled. Rank-centering the RGB and debris ranks within four broad categories reduces the association to approximately 0.083; using five categories, separating the two exceeding-backup sites, gives approximately 0.132. This is a diagnostic of between-category composition, not a causal adjustment. The groups are outcome-related, several are small, and centering can remove meaningful between-group variation as well as selection structure.

The category-specific correlations are unstable at these sample sizes. They should be shown as descriptive diagnostics only, not as subgroup findings.

## 6. Spatial dependence

A spatial diagnostic was added using a symmetric union of each site's five nearest neighbours, with binary weights. Under this exploratory weight definition, the observed Moran's I values are:

| Variable | Moran's I | Upper-tail permutation p |
|---|---:|---:|
| Debris | 0.101 | 0.063 |
| RGB MAE | **0.361** | **0.0003** |
| NIR MAE | **0.383** | **0.0002** |
| Four-band MAE | **0.372** | **0.0003** |

After removing a simple linear trend in easting and northing, spectral residuals still show positive spatial autocorrelation (Moran's I approximately 0.280–0.286; upper-tail permutation p approximately 0.002–0.003). This suggests the spectral clustering is not explained solely by a linear coordinate gradient. It does not identify the physical source of the spatial pattern.

A 1 km grid leave-one-block-out check kept the RGB correlation positive across both tested grid offsets (approximately 0.337–0.517). A block bootstrap using 16–17 grid cells produced wider exploratory intervals: RGB approximately [0.071, 0.708] across the two offsets; NIR approximately [−0.007, 0.686]; and four-band approximately [0.076, 0.704]. Grid origins and block sizes are arbitrary, and the small number of blocks makes these intervals unstable. They are sensitivity checks, not a definitive spatial inferential procedure.

The practical implication is that ordinary site-level bootstrap intervals may be too optimistic. A future confirmatory design should define spatial sampling units and inference before looking at outcomes.

## 7. Spatial support and visual representation

The original 35 m support and reconstructed 0.1-acre inspection footprint produce different association magnitudes:

| Support, Aug 14–Oct 8 | RGB ρ | NIR ρ | Four-band ρ |
|---|---:|---:|---:|
| 35 m support | 0.356 | 0.314 | 0.355 |
| Reconstructed 0.1-acre footprint | 0.432 | 0.364 | 0.429 |
| 7×7-cell comparison | 0.354 | 0.312 | 0.354 |

The paired changes from 35 m to the reconstructed footprint are +0.076 for RGB, +0.049 for NIR and +0.074 for four-band MAE. All three paired-bootstrap intervals include zero. Thus the footprint reconstruction changes the point estimates but does not establish that the smaller support is statistically superior.

The learned visual features do not show a clear advantage over simple spectral change. The 35 m legacy CLS comparison has ρ ≈ 0.056 (p ≈ 0.758); the 7×7-cell CLS comparison has ρ ≈ −0.152 (p ≈ 0.400); and the 7×7-cell ResNet50 comparison has ρ ≈ 0.261 (p ≈ 0.142). The alternate-date ResNet50 estimate is approximately 0.341 (p ≈ 0.052), still borderline and not a stable validation result.

This is consistent with the task's measurement scale: the reconstructed circle contains only about 4.047 pixel-areas, while intersecting 9–12 cells. Upsampling such a small support to an image-model input does not create new ground information. Model embeddings may capture broader scene context, but they are not validated as direct debris measurements.

## 8. Control-point adjustment: interpretation

The earlier DINOv2 deseasonalization notebook defines `RTS_adj = RTS - control_mean`, where the same scalar control mean is subtracted from every city site. Subtracting one constant from every observation leaves the site ranking unchanged. Therefore, it cannot change a Spearman correlation between adjusted RTS and debris:

`Spearman(RTS - c, debris) = Spearman(RTS, debris)`.

The control points may still describe background temporal change, but this particular global-constant adjustment does not remove site-specific seasonal or environmental confounding from the rank association. It should not be described as having eliminated seasonal drift.

## 9. Interpretation and claims

The evidence supports the following narrow statement:

> In this selected set of 33 georeferenced sites, satellite-observed spectral change is positively associated with ground-measured debris density. The magnitude is sensitive to spatial support and sample composition, and spectral features exhibit spatial dependence. The learned visual representations tested here do not demonstrate a clear advantage over simpler spectral change metrics.

The evidence does **not** establish that:

- satellite spectral change directly measures debris;
- satellite observations can reliably classify BLM pass/fail status across the full inspection frame;
- the selected 33 sites represent the full 2023 inspection population;
- the observed surface change is ecological recovery or restoration;
- the relationship generalizes to other years, sites, seasons or playa conditions.

## 10. Recommended next steps

1. Freeze the current data and analysis choices; do not add model experiments just to chase a stronger coefficient.
2. Preserve this notebook and report as a transparent exploratory audit.
3. For a stronger study, obtain the complete inspection frame, verified coordinates/datum and GPS uncertainty, original and final site lists, backup ordering, replacement decisions and inclusion probabilities.
4. Prespecify one spatial support, one primary spectral endpoint, a spatial sampling unit and the inferential procedure before collecting or analyzing an independent validation sample.
5. Collect repeated ground measurements, non-event controls and ecological outcomes if the eventual claim concerns environmental recovery rather than debris density alone.

## 11. Reproducibility

Run `notebooks/10_exploratory_data_analysis.ipynb` from the repository root. The notebook reads only committed CSV files and uses pandas, NumPy, SciPy and Matplotlib. It makes no GEE calls, does not load DINOv2 or ResNet50, and does not download data. Random seeds and permutation/bootstrap counts are defined in the notebook.

This report deliberately distinguishes previously committed analysis outputs from additional exploratory diagnostics. Spatial block and Moran analyses are diagnostics added in this follow-up; they should be reviewed and rerun before being treated as final inferential results.
