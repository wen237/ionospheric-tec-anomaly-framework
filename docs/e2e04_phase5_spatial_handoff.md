> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Phase 5 researcher-controlled spatial handoff

2026-11-23. Stop: **Researcher-Controlled Framework D Execution Handoff**.
Real Framework D has **not** run. No model call is authorized or made.

The researcher formally selected March 1 00:00 through March 10 23:00 UTC,
2011, positive Day -3, using `anchor_based_daily_expansion_v1`. The new
`researcher_selection.json` records this approval separately from the published
reference, deterministic preview and earlier Agent proposals. Neither February
23-28 nor the negative Day -17 anchor is selected. Approval selects an experiment;
it does not endorse a scientific conclusion or authorize a paid assessment.

All preparation artifacts are under
`outputs/e2e04_phase5_20261123/preparation_v1/`.

## Verified inputs and parameters

| Item | Reviewed value |
|---|---|
| Original source | `<LOCAL_RESEARCH_ROOT>/CODEGIM_py/GIMTEC2011/gim2011045.npz` through `gim2011069.npz` |
| Source identity baseline | Phase 3 `original_input_provenance.json`; every selected file's hash and size match |
| Required coverage | February 14 00:00 through March 10 22:00 UTC; 25 daily files |
| Initial reference | February 14-28, 15 days, 180 native observations |
| Rolling calculation | Each target epoch uses the preceding 15 same-time-of-day observations; later references include earlier target days |
| Requested target | March 1 00:00 through March 10 23:00 UTC, 240 inclusive hour slots |
| Actual target | March 1 00:00 through March 10 22:00 UTC, 120 native observations |
| Cadence | Original two-hour epochs, 12/day, no interpolation |
| Daily endpoints | All 25 actual timestamp sequences validated; trailing next-day midnight excluded |
| Scientific parameters | k=1.5, reference_days=15, samples_per_day=12 |
| Ratios | Positive/negative counts divided by 120, expressed as percent |
| Grid | 71 x 73, latitude ascending -87.5..87.5, longitude -180..180 |
| Epicenter | 38.297 N, 142.373 E, Mw9.1; nearest GIM center 37.5 N, 140 E |

The original legacy reader converts tenths-TECU once, masks raw zero/9999 as
missing, and canonicalizes the saved descending latitude once. The selected
untrimmed files contain 3381 raw missing sentinels across all original maps,
including endpoints. This is not a count of unique native missing observations.
The original detector's missing-data behavior and full-window denominator remain
unchanged. A zero anomaly count does not prove a valid normal observation.

`prepared/input_preflight.json` retains per-file hashes, timestamp and coordinate
checks and alignment. Its legacy hourly-adapter blockers are informational: the
native adapter passes with no native blockers. The coverage-only case hash in
that report is derived from the selected interval; the execution plan separately
pins the unchanged accepted case configuration and explicit researcher selection.

## Legacy EPZ and plots

The approved relation is `R_km = 10 ** (0.43 * M)` (legacy reference
DOI 10.1007/BF00876083). With saved Mw9.1 it gives
**8184.647881347895 km**, with no cap, fitted radius or inherited Afghanistan mask.
The existing wrapped spherical haversine/grid-center primitives are reused with
Earth radius 6371.0088 km. Full distance and descriptive membership arrays will
be saved alongside measured anomaly grids.

This extreme-magnitude extrapolation is not a validated physical preparation
boundary and may be too extensive to discriminate earthquake association.
Membership alone cannot verify seismic association. Poor EPZ applicability does
not invalidate the measured Framework D spatial evidence. Grid-center membership
differs from the historical visual grid-cell/circle overlap rule; no physical
area coverage or unique causal mechanism is established.
The global grid retains both -180 and +180 endpoints, which duplicate one
physical meridian. Membership arrays and center counts describe stored grid
positions; they are not independent samples or an estimate of physical area.

Plots retain the existing heatmap, canonical coordinates, epicenter, maxima and
legacy radius/111-degree circle. At this radius the circle extends beyond map
edges and is clipped; its scientific radius is not reduced. The launch uses
plain geographic axes (`show_boundaries=False`) to avoid Cartopy/cache downloads.
This omits optional coastlines/borders, not scientific grids or the EPZ reference.
The plot API now accepts `cadence_hours=2`; its default remains hourly. No
artificial duplication of the 120 observations is used to satisfy plotting.

## Reviewed execution

Run only the reviewed `launch_spatial_once.ps1` manually. It checks the plan hash,
repository virtual environment and fresh destination, then invokes:

```text
.venv\Scripts\python.exe -B -m examples.prepare_spatial_experiment run --plan <reviewed execution_plan.json> --sha256 <reviewed plan SHA-256> --researcher-execute
```

The plan SHA-256 is
`4dfe22b347a8e5b41475f0ac92cb07d1e7ce8b727df65f2ac29169fbe72823ac`.
The launch file SHA-256 is
`aaf8486d0c7ddf5bc1f2d519632c7361f2ba0820c11aee602576a8fb26b5cd32`.

Python checks all original inputs, saved evidence and reviewed source hashes
before creating `prepared/spatial_run_01/`. Directory creation is exclusive.
An attempt marker precedes detector execution; both failed and completed attempts
remain preserved and cannot be overwritten or retried by this command. The
launcher reports the actual process exit code and saved outcome/failure.
Neither API credentials nor an API client are needed.

Expected files after researcher execution:

| File | Contents |
|---|---|
| `attempt.json` | Single-use attempt marker and reviewed plan hash |
| `spatial_arrays.npz` | Full positive/negative counts and percentage grids, coordinates, denominator 120, finite-input diagnostics, distances/membership and 120 UTC timestamps |
| `spatial_summary.json` | Actual peaks including ties, nearest epicentral grid, window/parameters/provenance, EPZ reference and limitations |
| `positive_spatial.png`, `negative_spatial.png` | Reproducible geographic plots |
| `outcome.json` | Completed calculation pending offline verification, source pins and generated artifact hashes |
| `failure.json` | Only on a failed attempt; retained with any partial products |

No peak values are predicted or filled from the paper. The outcome is not
scientific acceptance or permission for a paid Post-Spatial Agent evaluation.

## Output verification and future Post-Spatial evidence

After the researcher runs the command, offline verification must check the
attempt/plan lineage, source and artifact hashes, 120 unique two-hour timestamps,
71 x 73 shapes and coordinate orientation, count bounds, exact count/120 ratios,
ties/nearest-grid statistics and finite-input diagnostics. Compare with published
observations only then. Recheck the source hashes and retain any mismatch as a
failed verification; do not modify values to match the paper.

Only verified saved spatial results may be bound with the existing pinned A,
B+C, corrected clustering, deterministic selection and Kp/Dst/F10.7 evidence.
The future read-only Agent must use `fact_registry_v1`, with source IDs and exact
values resolved locally. The expansive EPZ must be exposed together with its
applicability limitations; it is not a passing spatial-association criterion.

The current comparison reader expects A/B experiments and its reviewed-circle
reader expects an explicit case radius. This experiment has one approved window.
After results exist, integrate a single saved experiment and the explicitly
approved legacy formula through shared read-only bindings; do not fabricate a
second experiment or relabel it as the Afghanistan EPZ. A validated Post-Spatial
bundle cannot be claimed at this preparation stage. This does not block the D
execution handoff. A paid assessment still needs separate authorization.

## Tests, changes and preservation

Focused final tests: **116 passed**, including synthetic preparation, missing
reference/hash rejection, positive selection/negative exclusion, EPZ formula and
limitations, no preparation-time detector call, saved-evidence tamper rejection,
single-use success/failure runner stubs, native plotting and shared Agent/case
regressions. Runner tests use a synthetic stub, never real Framework D.
The complete offline suite passed: **2312 passed, 2 skipped, 1 warning**,
exit **0**, in **1351.05 seconds**. Skips are unavailable Windows symlink
privileges and the optional sibling weather toolkit/requests dependency.
The warning is the deliberate Stage 2 simulated-cleanup-failure regression.

Changed product paths:

- `examples/prepare_spatial_experiment.py`: small shared preparation and explicit researcher execution entrypoint; calls the existing detector only in `run`.
- `src/spatial_verification/spatial_plot.py`: explicit native plotting cadence, hourly default retained.
- `tests/workflow/test_prepare_spatial_experiment.py`: focused synthetic integration/guard coverage.
- This report and `docs/agent_handoff.md`: reviewed handoff.

The final preservation check verifies all **639 prior output files** byte for
byte, including all Citation Reliability Integration artifacts and both failed
live attempts. Final
`preservation_check.json` and `artifact_inventory.json` record their hashes,
unchanged case configurations and exact changed paths. Original research files
are only read and their saved Phase 3 hashes match. Afghanistan's k=3 and
accepted spatial evidence are preserved.

No live model call, real Framework A/B+C/D execution, automatic retry, original
data modification or Git publication is performed during this preparation.
