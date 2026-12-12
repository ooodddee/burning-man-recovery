# Technical audit of 3383c77

The clean main checkout contained three commits (09475be, 7028524, 3383c77). Only the last added code and data. Reviewed all four source files, dependencies, ignore rules, README, dictionary, PDF, both CSVs and six notebooks including saved tables and 13 plots. No tracked model, configuration module, tests, stand-alone figure directory or results directory. The latter two are ignored. The following separates repository evidence from additional Drive evidence.

## What ran

| Notebook | Recorded execution and issues |
|---|---|
|01|Manual Colab upload, reversed coordinate headers, NAD83 and WGS84 zone 11N check, NAD83 conversion saved on Drive. Both projected values and geographic coordinates are retained in separate files.|
|02|CPU DINOv2 base smoke test, 768-dimensional CLS for The Man, 8×8×4 array. Collection counts are availability checks only.|
|03|Ten manually chosen controls, baseline RGB review, two east/west 15 km exclusions. The eastern image has some faint structure. Black after stretching does not establish missingness. Eight retained controls have October mean 0.180 and November mean 0.392, with October range 0.049–0.426. No matched controls for moisture, terrain or traffic.|
|04|Per-point and control CLS distances, five buffers, primary bootstrap and plots. Global df used inside a function accepting city_df. Scale line connects in execution order. A normal null band does not test scale invariance.|
|05|Five selected illustrations, two-site activity comparison, texture SD and GLCM correlations −0.061 and 0.067, and a 16 versus 5 rank test (U=51, p=.385). HEaT raw distance .216, OP_35 .179 and OP_39 .188 are near the control mean, not zero. The examples cannot exclude activity effects. Higher texture and lower RTS at HEaT are directionally consistent with the hypothesized negative relationship.|
|06 / 07|06 absent. 07 prints a scaffold. No reproducible whole-city workflow in Git.|

Drive supplied 420 cache entries in the listing. Only 330 monitoring-site arrays were needed. Five canonical tables and scale and stratified summaries document additional completed work. The archived spatial table gives upper-tail p=.8985, .6340, .9179 at top 10, 20, 30 percent for **21** sites. This includes excluded originals and a POI among threshold exceedances. The helper draws background values with replacement, ignoring the sampling design, spatial dependence and common inspection strata. Treat these numbers as historical only. No raster-based replication claimed.

## Inspection endpoint and selection

BLM report pages 8, 13 and Appendix B plus Table 1 distinguish official failures from POIs and replacements. October 11 plots covered 0.1 acre (about 405 m², radius 11.3 m). The debris area was scaled to ft²/acre. One ft² per acre corresponds to approximately 0.0023% area. No temporal ground recovery trajectory was observed.

The dictionary describes two absent filenames. Actual key is site_id. The v2 CSV stores **easting** under northing_utm and **northing** under easting_utm in metres. The final CSV substitutes lat and lon in degrees. Shared fields are category, debris_ft2_per_acre, value_source and notes. Appendix B starts at PDF page 14 despite POI source labels saying p.8. Appendix A has a 2022 running header in the 2023 document. Preserve its higher precision for backups. Zone and datum are analysis assumptions. Reprojection recovered all 33 rows within 1e-7 degrees and all shared fields matched. This checks internal consistency, not GPS accuracy.

Nine ordinary City Grid exceedances, two exceeding backups and seven passing backups overlap the final 120. Nine replaced originals and six POIs complete the 33. Selection depends on outcome and role. The 18 cover 11/11 official exceedances but only 7/109 passes. Neither group estimates population prevalence or a representative association. Do not impute locations for remaining Appendix B entries.

## Satellite and model risks

* Original point fetch filters S2_SR_HARMONIZED by point and half-open dates, sorts tile cloud percentage and takes one scene without local masks. Masked pixels become zero. Broad exception handling and cached None can preserve failures. Keys omit dates, coordinates, bands, product and algorithm. Never trust arbitrary pickle files. New reader extracts numeric bytes without executing pickle instructions.
* Original bulk fetch mosaics dates before reprojection to EPSG:32611, trims geographic chunks to minimum dimensions and concatenates without affine checks. Seams, differing acquisition times and duplicated or lost pixels may result. It is separate from point sampling. Use one explicit affine grid and pixel windows for future city maps.
* Recovered point images use B2/B3/B4/B8 at 10 m. Matched shapes and positive finite DN alone cannot establish alignment. The new exact four-band search within ±2 cells independently located every window in both public scenes. Native SCL is 20 m, expanded by nearest neighbor. Classes 4/5/6 allowed for fixed-grid checks, excluding shadows, clouds, cirrus, snow, saturation, missing and uncertain pixels. All observed windows were class 5. No partial filling. Water is retained to avoid selectively dropping wet sites. The strict DN screen (0,10000] is conservative for this playa and could reject bright valid targets elsewhere.
* Earth Search assets have boa_offset_applied=true despite a −0.1 metadata offset. Applying it again failed exact matching. Using the delivered DN reproduced every cached pixel. Identical origins establish common sampling coordinates only. Subpixel geolocation, changing shadows and atmospheric residuals remain possible.
* Legacy PIL stretches RGB 2000–5500 to uint8, upsamples bilinearly to 224 then the processor resizes to 256 and center crops 224. NIR is discarded. A ViT-B/14 yields 16×16 contextual tokens from roughly 8×8 independent source cells or fewer. Neither the grid nor interpolation resolves debris. Layer outputs can respond to contrast, albedo, tracks and crop boundaries. The original heatmap helper was never an executed validation.
* Subtracting a common control mean leaves ranks unchanged. It does not identify seasonality or a counterfactual. Controls should inform drift diagnostics, with pre-event matching and repeated non-event years before causal interpretation. Treat site bootstrap intervals as descriptive under hypothetical independent sampling. Spatial correlation, repeated scales, many model comparisons, ties and selection limit inference.
