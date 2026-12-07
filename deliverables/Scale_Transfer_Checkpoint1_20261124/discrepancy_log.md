# Missing inputs and discrepancies

## Wang benchmark

The released version-2 workbook MD5 matches Figshare's recorded MD5. It supplies scale/CE estimates for seven Sacramento and thirteen Baltimore dates, with twelve scales per date. Reading columns by name matters: Sacramento lists Wind before Humidity, while Baltimore lists Humidity before Wind.

All sixty date-specific k, beta and R² values round to Table S1 as printed. Both pooled-city fits also reproduce the six Fig. 2 inset values to three decimals. The pooled-city calculation uses every supplied date, including Sacramento 23 July 2008. This supports using the released workbook to establish the scale/CE benchmark. It does not reconstruct original historical canopy maps, Landsat processing or the published confidence bands.

**Weather discrepancy:** seventeen Sacramento weather entries differ at the two-decimal comparison precision. For example, the workbook gives 20.148148°C for 14 August 2010, whereas Table S1 prints 26.96°C. Six Sacramento dates have at least one disagreement; the 23 July 2008 row agrees. All Baltimore weather rows agree at displayed precision. The exact workbook values, published values and signed differences are in `benchmark_weather_discrepancies.csv`. No weather value is replaced and no physiological interpretation is attempted.

**Scale-summary discrepancy:** arithmetic means and sample standard deviations across the supplied Sacramento dates disagree with all 24 corresponding values in Table S3. At 2760 m, for example, the workbook mean is 0.177520 K/+1pp versus the printed 0.1643. Baltimore's 24 mean/SD values agree at four decimals. The calculation, units and signed differences are in `benchmark_scale_summary_comparison.csv`. Whether Sacramento's table uses a different date set or contains a transcription error is unresolved; neither explanation is assumed.

The paper discusses a separate Sacramento quadratic analysis and additional dates in Table S4. This packet does not extend that branch or silently mix those dates into the supplied power-law benchmark. The supplementary PDF is now available and preserved; earlier download failures are not a continuing missing-input issue.

## Existing ECOSTRESS inputs

**Pixel geometry resolved:** All 23 acquisitions now have exact native-coordinate geometry joins for 11,293,120 modeled cells. Under the proposed 25-degree limit, 11,239,409 cells pass and 53,711 are excluded. No view values are missing. The newly recovered orbits are 28085, 28192, 29092, 29545, 29606, 33496, 33623, 40111 and 40376. Their exact source identities, geometry hashes and native-cell masks are retained.

The earlier protected-download HTTP 401 failure was resolved after the user supplied a refreshed token in the local ignored credentials file. The protected-file probe returned HTTP 206 and all nine reconstructions completed. Credential values are excluded from the packet and checksums. The pre-recovery packet is archived in the execution directory.

**Canopy definition:** the current canopy variable is the stable-cell 2019-2025 median, using the inherited 15 percentage-point annual-range rule. It is not a single acquisition-year map. The archived threshold is documented as inherited, not newly chosen. Any eventual 2018 acquisition would require an explicit treatment of canopy-period coverage before inclusion. Controls also have different vintages: NLCD impervious 2021 and land cover 2024.

**Source paths:** old manifests point to the historical `TreeProject2/data` location. Files were resolved through the current verified `data` symlink using the same relative `/data/` suffix. Both paths and current file hashes are recorded. All inventoried context rasters exist. Native-table hashes match their previous freeze records.

**Acquisition clocks:** retain the previously authorized model/selection timestamps. Four older geometry bindings differ by about 52 seconds. Both clocks and offsets remain in the inventory. No clock was silently changed.

**Alignment and geographic support:** the representative alignment check is complete for Phoenix orbit 28024 and Atlanta orbit 27835. Large thermal and mapped shoreline features track, while one-pixel uncertainty remains. No correction was applied. The all-scale common-footprint implementation is also complete: its whole-square/iterative 90% construction retains zero common area for every acquisition. The source-union-denominator diagnostic is explicitly not adopted; it admits tiny partial units, large area losses and a rank-deficient controlled design for orbit 29545 because bare ground is constant zero. See `checkpoint_1_readiness.md`. The coverage denominator and contributor-matching rule require a checkpoint decision before fitting.

## Coverage and validation

Phoenix has 7/2/9 morning/midday/afternoon acquisitions across all years, but only 3/2/6 in 2023. Atlanta has 3/0/2, all in 2023. No city-year reaches the five-morning/five-afternoon screening floor. These are eligibility counts, not a precision calculation.

The archived catalogue review covers 425 Phoenix/Atlanta passes. Of these, 372 satisfy the recorded metadata/time/noisy-interval screen and 23 are the existing acquisitions, leaving 349 review candidates. Pixel quality, new common footprints, current official advisories and prior access still need checking. This is an archived review, not a fresh catalogue census. Sacramento/Baltimore catalogue coverage is not established in this packet.

The 23 existing outcomes have already been examined. Candidate status outside that list does not prove a fresh blind holdout; reconcile the access history before reserving validation acquisitions. No finite expansion or stopping point has been approved at Checkpoint 2.
