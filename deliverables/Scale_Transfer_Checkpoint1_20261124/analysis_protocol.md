# Scale transfer analysis protocol

This is the proposed implementation for the advisor's new scale-transfer study, dated 24 November 2026. It is a prespecified reanalysis of 23 already examined acquisitions. It preserves the historical sixteen-pass 2023 pilot and all earlier outputs. The machine-readable specification is `docs/v2/v6_2/execution/scale_transfer_20261124/analysis_protocol.yml`.

**Status: Checkpoint 1 discussion draft; the tested footprint construction failed. New cooling fits have not started.** The data inventory, benchmark, pixel geometry and representative alignment checks are complete. The literal whole-square/iterative common-footprint implementation retains zero support for all 23 acquisitions. A coverage-denominator decision is required. The numerical choices below describe the tested proposal, not advisor approval. See `checkpoint_1_readiness.md` for the results and the explicitly unadopted alternative.

## Inputs and quality

Reuse the exact 23 native-cell tables listed in `acquisition_inventory.csv`. All match their archived checksums. Temperature exists in each schema, but this audit decoded only identity, coordinates and predictors. Existing pass-level coefficients are not aggregation inputs.

Retain ECOSTRESS Collection 2, archived cloud/QC/water exclusions and exclusive native-cell ownership. Apply Best/Good GEO screening and reconcile mission obstruction advisories. Exclude acquisitions from 15 May through 1 July 2025 inclusive; none of the existing 23 falls in that interval. The proposed 25-degree absolute viewing-angle rule applies to individual source cells. A pass-level percentile or complete coverage on a different target grid does not establish this rule. Missing geometry remains unknown and cannot be silently treated as passing.

The inherited canopy variable is USFS Science TCC v2025.6: the median of seven annual layers, 2019-2025, restricted to pixels with valid values in all seven years and an annual maximum-minus-minimum at most 15 percentage points. Native cells require complete stable source coverage. This is a multiyear stable-cover population, not acquisition-year canopy. Preserve that definition initially and disclose the temporal mismatch. Do not substitute a height threshold or new canopy product.

Controls are low vegetation, bare ground, impervious cover, building fraction, distance to water and elevation. Impervious cover uses NLCD 2021, land-cover categories use Annual NLCD C1.1 2024, and elevation/buildings retain their archived sources. All 23 native predictor designs have rank 8 with an intercept and canopy plus six controls. No redundant category was found, so retain all controls. Aggregation can still create rank failure; report such fits as unavailable.

## Grid and matched spatial support

Use UTM EPSG:32612 for Phoenix and EPSG:32616 for Atlanta, matching the previous city coordinate systems. Fix grid origin to easting/northing (0,0) m for every scale and date. Use square side lengths 70, 210, 420, 840, 1680 and 2520 m. Atlanta's source cells span UTM zones; transform their footprint polygons into the city CRS and use intersection areas. Do not average cells by rounded coordinates, interpolate LST or assume that common pixel-size multiples align grids.

Use exact source-footprint overlap areas to aggregate temperature and every predictor. Preserve unique native-cell ownership before aggregation. Retain target squares with at least 90% valid area, using the whole square as denominator. For each acquisition, intersect the geographic support of retained squares across all six scales, recompute valid fractions and repeat until the source support is unchanged. Fit both models on identical retained units at each scale. Record every coverage loss. If this construction leaves no estimable common comparison, report it rather than relaxing 90% or changing the grid after seeing effects.

This common-support construction has now been implemented and verified: its retained comparison area is zero for every acquisition. It must not be released for empirical fitting. The separate reference-footprint denominator option retains some area but admits partially supported geographic units and a rank-deficient controlled design for orbit 29545; it is not adopted. Checkpoint 1 must resolve the denominator and exact-contributor requirement. For any future temporal comparison, freeze its geographic comparison set before fitting and report retention; individual targets must not receive more favorable support.

## Models and signed cooling efficiency

At each scale fit unweighted OLS across retained aggregation units:

- Canopy-only: intercept plus canopy fraction.
- Controlled: intercept, canopy fraction and the six controls above, without block intercepts.

For canopy coded as a fraction from 0 to 1, CE is minus 0.1 times the canopy coefficient, in K per +10 percentage points. The equivalent rule with canopy coded from 0 to 100 is minus 10 times the coefficient. Keep zero, negative and nonsignificant CE. A model difference measures sensitivity to adjustment, not a causal planting effect.

Fit `CE = k * S**beta` by unweighted nonlinear least squares in original CE units, with nonnegative amplitude and unrestricted exponent. Retain negative CE observations. A zero-amplitude fit has no identified exponent and must be labelled accordingly. Do not log CE, take absolute coefficients, force increasing curves or switch functional forms to rescue a poor fit.

## Contrasts and prediction tests

Primary scale contrast: CE at 2520 m minus CE at 70 m, separately for each model. Also report adjacent-scale signed differences. Report controlled minus canopy-only CE at each scale. Summarize by city and nonoverlapping apparent-solar-hour classes: [09:00,12:00), [12:00,14:00), [14:00,18:00). The endpoint 18:00 is outside these daytime bins.

For scale transfer, fit at 210, 420 and 840 m and predict 1680 and 2520 m. Compare errors against carrying the 840 m estimate unchanged, using the same target estimates and paired uncertainty. This is within-acquisition scale extrapolation, not independent-date validation.

For time transfer use controlled CE at 420 m. Define comparison sets within the same city and year, retaining June-September months that contain both morning and afternoon support. Require at least five distinct morning and five distinct afternoon dates as a screening floor, with training support in the target month. Entire target dates are excluded from both training baselines. Compare training morning-mean and all-time-mean predictions on the same afternoon target dates. Report prediction-minus-observed bias, MAE, and paired differences. Shortwave adjustment is not primary and may not be added after observing validation errors.

No existing city-year set reaches the five/five screening floor. Consequently the current temporal comparison is unsupported under these rules. Even relaxed pooled-year counts would not establish seasonal/year comparability. The archived catalogue has no July or September 2023 morning acquisition for either city in the specified bins. Do not manufacture those comparisons by pooling incompatible years.

## Paired uncertainty

Propose 2,000 spatial bootstrap draws, seed 20261124, with 5 km fixed physical blocks as primary and 8 km as a sensitivity on key contrasts. Assign each aggregation unit as a whole to the block containing its centroid. Use a common city block universe and the same block multiplicities across scales, models and acquisitions. Record occupied blocks and units spanning block boundaries. Do not split a large unit into independent observations. Preserve failed/rank-deficient draws without replacement and report their counts.

For date summaries, resample whole local dates and retain the aligned spatial draws. Pixels or aggregation units are not independent temporal replicates. All intervals are conditional on the observed clear-sky acquisition design and the fixed support rules.

## Checkpoints and completion

Checkpoint 1 reviews the inventory, benchmark agreement, canopy meaning/dates, grid, common support, model formulas and date splits before empirical fitting. The current packet makes those choices reviewable; it does not record approval. Pixel geometry and representative alignment checks are complete, with one-pixel uncertainty retained. The tested common-support rule is infeasible, and its replacement remains a checkpoint decision.

After the existing 23-acquisition six-scale analysis and supported transfer tests are archived, Checkpoint 2 fixes one finite expansion. Prioritize missing coverage in Phoenix/Atlanta. Sacramento and Baltimore are predefined validation candidates. `proposed_additional_dates.csv` is an archived-metadata review list, not a final selection. Exact QA, access history, overlap and unseen status must be verified before reserving a holdout. Save predictions before new outcomes and retain validation evaluation separately from later refits.

Finish the frozen comparisons and selected validation, then prepare the five planned figures, tables, Methods, Results and reproducible commands. Keep flux, quadratic and synthetic-calibration branches archived. Supplementary sensor comparisons need suitable matched pairs and must not delay the primary work. No result will be interpreted as air-temperature cooling, thermal comfort, physiological shutdown or a causal planting benefit.
