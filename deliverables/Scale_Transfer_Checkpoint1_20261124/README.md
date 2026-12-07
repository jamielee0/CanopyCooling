# Scale transfer Checkpoint 1 review

Analysis completed 24 November 2026. Curated GitHub publication: 7 December 2026.

**[Read the checkpoint summary and decision](checkpoint_1_readiness.md)** · **[View the figures](../../review/current/scale_transfer_checkpoint1_20261124/FIGURES.md)**

The data inventory, Wang benchmark reconstruction, representative image-alignment checks and common-footprint audit are complete. The packet is ready for Checkpoint 1 discussion. **A footprint-definition decision is required before fitting new cooling models.** The evaluated alternative has not been adopted, and the full research project is not complete.

## Main findings

- All 23 existing acquisitions have verified native inputs and pixel geometry. The 25-degree view screen retains 11,239,409 of 11,293,120 native cells.
- The Wang reconstruction matches all 66 printed parameter comparisons. Sacramento weather and scale-summary discrepancies are preserved in the comparison tables.
- Two representative alignment checks show the major thermal and shoreline features tracking, with one-pixel uncertainty retained.
- The proposed whole-square 90% rule combined with iterative identical-source matching leaves zero common support in all 23 acquisitions. This was our draft implementation, not an algorithm prescribed in the advisor's email.
- A separately evaluated denominator option admits partial geographic units and substantial area losses. Phoenix orbit 29545's controlled design becomes rank deficient. No control or acquisition was removed to rescue it.

## Review files

| Topic | Files |
|---|---|
| Inventory and quality | [Acquisitions](acquisition_inventory.csv), [layer provenance](input_layer_inventory.csv), [geometry](native_geometry_audit.csv), [post-screen predictor design](predictor_design_after_view_screen.csv) |
| Benchmark | [City fits](benchmark_comparison.csv), [date fits](benchmark_per_date_comparison.csv), [weather differences](benchmark_weather_discrepancies.csv), [scale summaries](benchmark_scale_summary_comparison.csv) |
| Alignment | [Window checks](alignment_checks.csv), [shift diagnostics](alignment_shift_diagnostics.csv) |
| Footprints | [Strict audit](common_footprint_checks.csv), [unadopted option](footprint_denominator_option.csv), [year-common audit](year_common_footprint_checks.csv) |
| Protocol and gaps | [Discussion draft](analysis_protocol.md), [machine-readable draft](../../docs/v2/v6_2/execution/scale_transfer_20261124/analysis_protocol.yml), [discrepancy log](discrepancy_log.md) |
| Later coverage decision | [Current year/time coverage](coverage_by_year_time.csv), [candidate dates](proposed_additional_dates.csv) |

The candidate dates are an archived-metadata review list, not a selected expansion or confirmed blind holdout. The 23 existing outcomes have already been examined.

## Reproduction and limits

The public workbook, its source metadata and published comparison tables are included. From the repository root, in a Python environment with NumPy, pandas, SciPy, Matplotlib, rasterio, pyarrow, Shapely, pyproj and PyYAML:

```sh
python -m unittest discover -s tests/scale_transfer -v
python -m src.scale_transfer.benchmark_reproduction
```

The public export was checked using Python 3.11.15, NumPy 2.1.3, pandas 2.3.3 and SciPy 1.17.1. Sixteen network-free tests cover benchmark fits, units, rank, time bins, area ownership/conservation, projection, support filtering and image-shift direction. The benchmark parameter tables were reproduced in a disposable checkout and compared with the published export.

The ECOSTRESS preparation code is included for inspection. Full native-data reruns require the local satellite rasters, native-cell caches, source bindings and retained legacy grid builder; those assets are not part of this public upload. The archived verification records document the completed local runs. This repository copy does not claim a self-contained full ECOSTRESS rerun.

Machine-specific paths in exported tables were converted to repository-relative references. Scientific numeric values and figures were preserved. [Publication manifest](../../review/current/scale_transfer_checkpoint1_20261124/PUBLICATION_MANIFEST.json) records source/export hashes and transformations; [packet checksums](SHA256SUMS) verify the published files.

## Sources

[Public benchmark sources and attribution](../../docs/v2/v6_2/execution/scale_transfer_20261124/sources/README.md). Private correspondence, credentials, raw imagery and large arrays are not included. The original sixteen-pass 2023 pilot and earlier result packages remain unchanged.
