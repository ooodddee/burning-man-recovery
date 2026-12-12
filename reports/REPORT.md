# Satellite change and inspection debris at Black Rock City

## Round 2 • Inspection support and sampling limits

BLM describes a circular rope sweep. We reconstructed nominal 0.1-acre circles at the published centers and integrated fractional Sentinel-2 cell areas. No surveyed polygons were available. The [footprint analysis](FOOTPRINT_ANALYSIS.md) reports all bands, intervals, p-values, the literal rope sensitivity and the archived model comparisons. The main-date RGB estimate increased from .356 at 35 m to .432 on the plot, with paired difference .076 [−.050,.228]. The alternate plot estimate was .406. This is suggestive descriptive evidence, with no demonstrated advantage from support matching.

![Footprint and context comparisons](footprint_comparison.png)

### Who enters each comparison?

| Selected group | Sites | RGB ρ at 35 m | RGB ρ on plot |
|---|---:|---:|---:|
| All georeferenced | 33 | .356 | .432 |
| Final inspection overlap | 18 | .481 | .502 |
| Official exceedances | 11 | .055 | −.037 |
| Passing replacements | 7 | .429 | .679 |
| Removed originals | 9 | −.350 | .050 |
| Targeted POIs | 6 | −.600 | −.543 |

Rows overlap. Subgroup estimates are descriptive and unstable. [Source counts](sample_composition.csv) split the 11 into nine original exceedances and two exceeding replacements. We withhold a correlation for the two-site group. The [inspection inventory](inspection_inventory.csv) includes the 102 official passes without precise coordinates. Neither the 33 nor the 18 can estimate a population association. Location availability depends on outcome, replacement status and targeted selection. The seven located passes are all replacements. The fractions 11/11 and 7/109 are realized coverage, not known inclusion probabilities. Arbitrary inverse weights would assume the missing ordinary passes behave like the located backups without supporting data.

The [centering sensitivity](role_centering_sensitivity.csv) ranks all sites first, subtracts each group's mean rank for each variable, then computes Pearson correlation of the residuals. Combining official exceedances gives groups of 11, 7, 9 and 6. Separating original and backup exceedances gives 9, 2, 7, 9 and 6. The centered correlations are −.002 and .048 respectively at 35 m, and .083 and .132 on the disk. Outcome-related grouping restricts within-group variation. These numbers neither prove that an association disappears nor show that role causes it.

See [the follow-up decision memo](FOLLOWUP.md) for data requirements. The sections below describe the first audit and its original 38-comparison family.


## Question and design

Do sites with greater visual change between August and October 2023 also have higher debris density on October 11? This is a site-level observational comparison. The ground endpoint is a single measurement. Neither it nor the image contrast estimates a recovery rate. There are no pre-event debris measurements, untreated matched observations or direct measures of ecological function.

The primary replication uses the historical 35 m request on 33 sites. Secondary analyses use the 18 sites also in the final 120, five supports and two date pairs. Selection is strongly outcome-dependent. Sites in the smaller subset are official exceedances and passing replacements. Interpret both as case series.

### Archived scale replication

Recomputed from five archived site tables after matching IDs, coordinates, debris, categories and the common control offset. Spearman ρ at 10, 20, 30, 35 and 50 m was **0.171, −0.286, −0.162, 0.056 and −0.119**. The 35 m estimate has p=.758 and 95% percentile interval [−.308,.397]. Removing individual sites spans −.025 to .116. The 18-site overlap gives .427 at 35 m (archived interval −.059 to .772), yet −.229 at 20 m. The strongest absolute all-site estimate has p=.411 against the maximum across five scales. Signs vary. These data do not establish scale invariance or equivalence to zero.

### Independent image validation

Of eight August and five October candidate granules in the original half-open windows, August 14 and October 8 had the lowest tile cloud percentages (0.904% and 0.352%). Both were confirmed against every cached sample. August 12 and October 6 were the runners-up. For the alternative date check both comparisons use the same centered 7×7 cells, without mixing dates in a mosaic. All 66 fixed-grid pairs and 165 legacy pairs had bare-ground SCL throughout. All legacy pairs passed the DN and shape checks. The 35 m request produced 31 arrays of 8×8 cells plus one each of 8×9 and 9×8, or about 16–18 inspection plot areas. The largest fraction of RGB values at or beyond the stretch bounds across any pair was 0.78%. One site had identical 30 and 35 m windows. Repeated supports are dependent.

### Matched experiments

Every learned score uses frozen evaluation-mode embeddings and cosine distance. The primary new preprocessing uses a common RGB stretch, bilinear resize to 224² and ImageNet normalization without a second crop. Rectangular inputs are stretched to square. The token comparison uses the same forward pass. Local compares corresponding contextual tokens before averaging distances. Pooled averages tokens before computing distance. ResNet50 uses ImageNet V2 weights and the pooled 2048-vector before classification. Spectral scores average absolute reflectance differences across corresponding native cells and listed bands without contrast stretching. Changes are unsigned. They capture surface differences regardless of whether those differences reflect improvement.

For each score we report Spearman correlation with debris, using average ranks for ties. The 95% intervals resample site pairs 10,000 times with seed 0, reranking each draw. Differences reuse the same indices for both models. Undefined draws are omitted and valid counts recorded. Intervals and asymptotic p-values are pointwise. The family diagnostic permutes the same debris labels jointly across 38 all-site contrasts (seven methods at five scales plus three preprocessing variants), taking maximum absolute correlation with plus-one correction. Overlap and date checks are separate exploratory diagnostics. Exchangeability is questionable for selected spatial data. No adjusted p-value repairs that design.

## Spectral signal and sample composition

Mean absolute RGB change correlated positively with debris at every support (.354–.392), with 35 m ρ=.356, nominal p=.042. NIR alone ranged from .296 to .334. Including it with RGB yielded .355 at 35 m. At fixed 7×7 support the RGB estimate was .354 for August 14–October 8 and .326 for August 12–October 6. Both date pairs come from the same season and sites.

![RGB changes by inspection role and centered ranks](roles.png)

Omitting each occupied 1 km UTM square, then repeating with both axes shifted by 500 m, gave .256–.453 for 35 m RGB. Blocks contain up to seven sites. This checks leverage, not independence. Subtracting within-group means from the global ranks of both variables and correlating residuals gave **−.002**. Groups were official exceedances, passing backups, replaced originals and POIs. Group membership partly encodes the outcome, so centering can remove a real association. The contrast shows how strongly the pooled pattern depends on between-group differences.

## Do learned features change the conclusion?

![Paired comparisons and site scatter](comparison.png)

| 35 m representation | ρ | 95% site bootstrap |
|---|---:|---:|
| Legacy CLS | .056 | −.308 to .397 |
| Full-frame CLS | −.030 | −.403 to .342 |
| Corresponding token distances | −.181 | −.541 to .203 |
| Pooled patch tokens | −.141 | −.505 to .247 |
| ResNet50 | .224 | −.145 to .565 |
| RGB absolute change | .356 | .003 to .647 |
| NIR absolute change | .314 | −.048 to .633 |
| Four-band absolute change | .355 | −.001 to .654 |

* **Spatial representation.** The replayed legacy CLS distances differed from archived values by at most 0.00000488. Relative to full-frame CLS, the corresponding-token difference was −.151 [−.382,.050] and pooled difference −.112 [−.264,.027]. No clear gain from spatial tokens. Each token covers interpolated content and includes global context.
* **CNN comparison.** ResNet50 correlations ranged from .224 to .250 across supports while full-frame CLS ranged from −.202 to .211. The 35 m difference was .254 [−.120,.649]. On fixed cells the August 14 and August 12 pairs gave ResNet .261 and .341 versus CLS −.152 and −.177. Architecture, training objective and training data vary together. The interval does not establish superiority.
* **Spectral comparison.** The 35 m RGB difference from CLS was .385 [−.008,.759]. The family-adjusted RGB p was .432 and the smallest adjusted p anywhere was .289. Positive descriptive estimates warrant replication. No clear incremental benefit from NIR appears here. Reflectance changes can reflect wetting, drying, illumination and vehicle traces.
* **Preprocessing.** At 35 m, nearest-neighbor resize yielded CLS ρ=.331. Shifting October one cell right with left-edge replication gave .216. Rank agreement with standard full-frame CLS was .256 for nearest, .661 for shifted and .264 for legacy preprocessing. These deliberate perturbations indicate dependence on sampling and texture. They do not measure actual registration error. Agreement with RGB change was .341. DINOv2 detects differences, but its site ordering is unstable and lacks validation as a debris proxy.

## Status and next decisions

Completed locally on CPU: coordinate and schema checks, archived five-scale reanalysis, independent public pixel and SCL checks, CLS replay, two token summaries, ResNet50, three spectral baselines, five supports, two fixed-grid date pairs, interpolation, shift, omission, composition and multiplicity checks. [Site scores](scores.csv), [paired comparisons](comparisons.csv), [date checks](dates.csv), [geographic omissions](blocks.csv), [family tests](family.csv) and [archived scale diagnostics](historical.csv) are available. See the [audit](AUDIT.md) for recorded control, mechanism and city analyses. These three archival analyses were reviewed, not independently rerun.

Pending work in priority order:

1. Obtain full inspection coordinates, replacement history and sampling frame from BLM. Prespecify a primary support near the 0.1-acre footprint and a single spectral metric before independent validation. Keep POIs separate. Compare against the current selected sample.
2. Measure ground change over time and collect moisture, rainfall, inundation, traffic and cleanup covariates. Match controls using pre-event information and use repeated non-event periods. Distinguish a surface disturbance target from a debris-removal target.
3. Revisit the city map only with a georeferenced inspection mask and a design-aware spatial null. Repeating the legacy background draw would not resolve selection bias. No new GEE request or credential is necessary for the completed comparisons.

**Conclusion.** The observed association depends on the image representation and which inspection sites enter the analysis. The positive spectral association is sensitive to site composition. These observations neither validate a satellite recovery score nor demonstrate that visual change and debris are intrinsically unrelated.
