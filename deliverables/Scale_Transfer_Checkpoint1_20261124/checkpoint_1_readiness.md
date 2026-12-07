# Checkpoint 1 readiness

The requested preparation checks are complete. The packet is ready for the first checkpoint discussion. A footprint-definition decision is required before the new cooling models can run. The advisor has not approved a replacement rule, and no replacement has been adopted.

## What the email asks for now

The email asks to begin with two tasks: confirm and organize the underlying data, and reconstruct the Wang benchmark from the released workbook. It also asks for a short record of missing inputs or discrepancies and offers a meeting. The six-scale ECOSTRESS analysis, transfer tests, targeted expansion, validation and manuscript are later phases. No message or meeting has been sent or scheduled.

The attached student plan places Checkpoint 1 after those two tasks. That checkpoint reviews inventory, benchmark agreement and the proposed canopy definition, grid, comparison footprints, model formulas and date splits. The preparation now provides concrete evidence for that review, including a failed footprint construction that needs a decision.

## Preparation status

| Item | Evidence and status |
|---|---|
| Underlying data | All 23 native tables and source identities verified; 18 Phoenix and 5 Atlanta acquisitions. Original files unchanged. |
| Pixel viewing angle | All 23 acquisitions mapped exactly; 11,239,409 native cells pass 25 degrees, 53,711 are excluded, none has unknown viewing angle. |
| Canopy and controls | Existing 2019-2025 stable-cell median and layer vintages documented. Native controlled designs remain full rank after the view screen. |
| Wang benchmark | 240 workbook values, 20 date curves and two pooled fits reconstructed; all 66 printed parameter comparisons agree at published precision. Sacramento discrepancies preserved. |
| Representative image alignment | Two accepted June 2023 scene windows inspected against 2021/2024 mapped shorelines. No gross displacement is visible; one-pixel uncertainty remains unresolved. No correction applied. |
| Common footprint | Literal proposed whole-square/iterative rule tested on all 23 acquisitions and all six scales. It retains zero support in every acquisition. |
| Footprint alternative | A separately labelled denominator option evaluated without cooling outcomes. It retains area but admits partial geographic units, can lose most of a pass, and produces one controlled-design failure. Not adopted. |
| Time comparisons | No existing city-year reaches the five-morning/five-afternoon floor. These comparisons remain unsupported; no pooled-year substitute was introduced. |
| Reproducibility | Exact input hashes, source-area conservation, ownership and projection checks, saved support masks, bounded thermal-access record and 16 network-free tests. |

## Image alignment result

The representative acquisitions were fixed before inspecting temperatures: Phoenix orbit 28024 on 15 June 2023 and Atlanta orbit 27835 on 3 June 2023. The site in each scene was chosen from the largest connected 2024 NLCD water component intersecting the original city domain. Its position and 128-by-128 native-pixel window were recorded before the temperature window was opened. No site was replaced after inspecting its appearance.

The Phoenix window is centred near 33.4331° N, 111.9185° W; the Atlanta window near 34.1798° N, 84.0784° W. Water bodies and adjacent land provide recognizable thermal boundaries. The Phoenix composite has 16,109 QA-clear pixels of 16,384; Atlanta has 16,384 of 16,384. The displayed ECOSTRESS temperatures remain on their native grid, with no interpolation or registration correction. Window portions outside the canopy-model land sample are used solely to inspect physical image alignment.

The mapped outlines track the main thermal features in both windows. The nine one-pixel reference shifts do not establish an exact correction: the highest local-gradient score occurs with a one-pixel northward reference shift in Phoenix and one-pixel westward shift in Atlanta. These scores can reflect thermal transition width and shoreline-vintage differences as well as displacement. No practical alignment threshold or hypothesis test was invented. Retain the existing ±1 native-cell sensitivity, and do not claim these two windows validate all dates, all pixels or subpixel accuracy.

See [Phoenix alignment](alignment_phoenix.png), [Atlanta alignment](alignment_atlanta.png), [window audit](alignment_checks.csv) and [matched shift diagnostics](alignment_shift_diagnostics.csv).

## Why the proposed common footprint fails

The first draft specified 90% valid area relative to each **whole square**, and repeated cross-scale filtering until every scale used identical contributing source areas. This iterative construction was an implementation proposal in our draft; the email did not prescribe that algorithm.

The numerical check finds zero final common area for all 23 acquisitions. A simple known-answer example explains the propagation: one missing 70 m cell is more than 10% of a 3-by-3, 210 m unit. Removing that unit can invalidate the enclosing 420 m unit, and so on. At the overlapping 1680/2520 m grids, filtering propagates through a larger common grid region. Thus even a small missing patch can eliminate a much larger region.

This result does not mean there are no usable native observations. Before iterative matching, Phoenix has 159-339 separate 2520 m squares meeting whole-square 90% coverage, depending on acquisition. Atlanta has only 0-1, which is already insufficient for the controlled eight-column design. The existing cached population is geographically fragmented, especially in Atlanta; native-model identifiability does not establish large-square support.

All source areas were conserved when mapping to the proposed fixed grid. Phoenix uses EPSG:32612 and Atlanta EPSG:32616, with origin (0,0). Native cells in Atlanta's adjacent UTM zone were transformed as densified footprint polygons. Numerical area-conservation and projection-convergence checks passed, and overlapping source ownership was rejected. No temperatures were used in this support calculation.

See [all acquisition/scale counts](common_footprint_checks.csv), [year-common support diagnostics](year_common_footprint_checks.csv) and [representative footprint maps](common_footprint_audit.png). Blue shows contributing native area; blank final-common panels are the reported failure, not missing figure content.

## Evaluated option and its limits

A feasibility-only option measures 90% against the **fixed observed-source-union area within each square**, rather than the whole square. That reference union is fixed across the already examined dates within a city. The option preserves identical used source areas at all six scales, but changes the coverage denominator and admits partial geographic units.

It retains 145.3-2703.1 km² per Phoenix acquisition and 18.9-1463.1 km² per Atlanta acquisition. This corresponds to 5.7-99.1% and 1.5-61.2% of each pass's available post-view-screen area, respectively. These are substantial and unequal changes in population. Some accepted 2520 m squares contain only a tiny part of the reference footprint: the smallest fractions are about 0.0063% in Phoenix and 0.0220% in Atlanta. Such units cannot be presented as fully supported 2520 m observations.

Phoenix orbit 29545 has zero bare-ground variation on this option's retained support. Its controlled design has rank 7 instead of 8 at every scale. The control was not dropped, and the acquisition was not removed to rescue the analysis. If this exact option were adopted, the controlled result would be unavailable for that pass. The other 22 acquisitions have full-rank controlled predictor designs across the six scales under this option, which does not by itself establish useful precision.

**Do not adopt this option unchanged as a completed solution.** It makes the denominator issue concrete but does not meet a 90%-of-whole-square requirement. The observed-source union is also not a complete independently mapped land population. Any future validation footprint must be fixed without using its temperature outcomes.

See [the complete option table](footprint_denominator_option.csv). This table contains support and predictor diagnostics, not fitted cooling results.

## Decision for the advisor

The checkpoint needs to resolve the following question:

> Should 90% valid coverage refer to the whole grid square or to a fixed eligible-land footprint within it, and must the contributing source cells remain identical after per-scale unit exclusions?

If whole-square coverage and exact final contributors at all six scales are required under the tested grid, the current cached population cannot support the planned comparisons. A revised population/support construction must be specified before fitting. If a common input mask with scale-specific retained units, or coverage relative to an eligible-land footprint, is acceptable, the resulting population and geographic area must be defined and audited explicitly. Neither change should be described as satisfying the original stricter interpretation.

The current task is ready for that checkpoint discussion. Keep the existing results, failed strict audit and diagnostic option visible. No new cooling model, empirical time contrast, validation acquisition, external sending or commit was performed by these checks.
