> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Phase 2: native cadence and framework-specific UTC evidence

2026-11-21. Implements the researcher's confirmed daily endpoint and temporal
resolution conventions across shared GIM, case, evidence and Agent interfaces.
The 45 original Tohoku files pass native input preparation without either A or D
being executed on those real inputs. Real Afghanistan A was rerun for backward
compatibility. Real Framework D and paid LLM calls were not performed. No commit,
push, permission change, catalog selection or EPZ approval was made.

## Scientific behavior

Daily UTC timestamps are validated in full before trimming. A 13-epoch two-hour
product contributes 12 epochs (00:00–22:00); a 25-epoch hourly product contributes
24 (00:00–23:00). The following midnight always belongs to its own daily file.
Malformed final timestamps, duplicate owning days, gaps and mixed daily cadences
fail validation. Legacy files already containing exactly 12/24 owned epochs remain
supported. The low-level modern daily inspection object retains the validated
endpoint; every scientific series/window adapter excludes it before analysis.

The original A same-time-of-day quartiles and D spatial calculations are reused.
Reference days, k, polarity, missing-data behavior and grids were not changed.
For A, each two-hourly target has 15 corresponding time-of-day reference samples;
the whole 15-day reference input contains 180 maps. No interpolated odd-hour maps
are created. Legacy tenths-TECU/sentinels and embedded grid coordinates are handled
explicitly; modern ascending latitude receives no additional legacy flip.

| Contract | A and D | B and C |
|---|---|---|
| Input | Original native GIM | Hourly historical TEC |
| Tohoku cadence | 2 hours / 12 observations per UTC day | 1 hour / 24 values per UTC day |
| Temporal interpolation | Forbidden | Permitted in the historical preparation pathway only |
| Provenance | Native cadence, UTC ownership, no interpolation, window alignment | Input and hourly counts, preparation interpolation method/count, upstream method if known |

Existing interpolation uses the established internal linear interpolation function
without extrapolation. It is not used by the A/D adapters. Historical preparation
records `framework_scope=B+C`; native A rejects such provenance. A received hourly
historical file does not become proof of hourly native observations.

`align_native_window` defaults to `exact_epochs`, which rejects off-grid bounds.
An explicit `within_requested_interval` policy retains all native epochs inside
the unchanged requested UTC interval. It records requested bounds, first/last
native epochs, whether each bound is native, cadence, observation count, elapsed
hours and inclusive UTC hour slots. For Tohoku, requested 2011-02-09 00:00 through
2011-03-10 23:00 retains native observations through 22:00: 719 elapsed hours,
720 inclusive UTC hour slots and 360 observations. These measures are distinct.
This inclusion policy is input alignment, not approval of a scientific D window.

## Shared interfaces and compatibility

`load_native_gim_series` / `load_native_gim_window` accept explicit original
modern or legacy daily paths and never retrieve data. The modern series, bridge
and A/D adapters also support both native cadences. The explicit Legacy pathway
remains available with its separate grid convention and optional 12/day input.
`load_temporal_tec_from_native_gim` and `load_spatial_tec_from_native_gim` prepare
A/D inputs without calling either detector.

`prepare_native_temporal_evidence` computes A independently of historical catalog,
cluster, strategy or EPZ selection. The shared preparation CLI accepts an optional
historical context; omitting it writes A evidence alone. Supplying context retains
the existing historical identity and candidate derivation checks.

Case schema V2 explicitly declares each framework's resolution. Tohoku uses V2;
Afghanistan's accepted V1 configuration and hash remain intact. Temporal evidence
V2 uses `observations`, `expected_observations`, `result_observations`, explicit
native provenance and UTC alignment. Candidate daily quality requires all 12
native observations for two-hour input, rather than inventing 12 missing odd hours.
V1 evidence remains readable under its original configuration and contracts.
Previously saved Phase 1 artifacts retain their original configuration and hashes.
The existing hourly modern temporal adapter preserves its V1 output contract;
the shared native temporal adapter carries explicit provenance at either cadence.
This also keeps the accepted Afghanistan MVP candidate dictionaries unchanged.

Spatial comparison V2 validates occurrence ratios against actual target epoch
counts and reference availability against `reference_days * samples_per_day`.
Saved detector diagnostics retain finite-input/threshold and detector-decision
counts separately. Native reports use grid-observation units. A UTC extension
that adds no native epoch yields zero added observations and a null added rate.
The existing hourly snapshot filename/tool names remain for compatibility; V2
snapshots declare cadence and contain actual native UTC epochs.

`build_cross_framework_alignment` maps B+C anchors using the event's UTC calendar
date, rounded relative day and anchor UTC hour. Odd-hour anchors remain at their
exact timestamps and are marked as outside the A/D native epoch grid. No nearest
epoch substitution or window inference occurs. Agent summaries expose this
alignment and instructions distinguish historical hourly values, native epochs,
UTC duration and observation counts. Agent tools remain read-only.

## Confirmed Tohoku historical source

The configured published Framework B source is exactly
`Japan19990101_20101231/tec38.3_142.37.npy`, point (38.3, 142.37).
This is separate from A's requested initial point (38.297, 142.373), whose nearest
GIM cell is (37.5, 140). Nearby historical candidates are not substituted.

The source is float64, shape (105192, 1), 841664 bytes, with all 105192 values
finite. Its SHA-256 is
`1282d546dc65b4fecefd1f81e467d98ea99a0bf155fe58d76bf886f143ff8c58`.
The declared UTC index mapping for this confirmed source is 1999-01-01T00:00:00Z through
2010-12-31T23:00:00Z, consistent with 4383 days at 24 values/day. The NPY has no
embedded timestamps. Length/hash/declared mapping were checked; UTC timing cannot
be independently recovered from this NPY. The original
interpolation method remains unknown. Confirmed-source preflight and historical
preparation reject changes in identity, hash, size, point or mapped period.

## Executed validation and local artifacts

Local artifacts are under `outputs/e2e04_phase2_20261121/` and remain ignored by Git.

- `tohoku_native_input_compatibility_final.json`: all 45 original files, January 25–March
  10; 45 endpoints excluded; 540 retained epochs; 180 reference and 360 target
  observations; canonical D input shape (540, 5183); A point has 540 finite values.
  Source hashes were rechecked after preparation. No A/D detector was called.
- `afghanistan_backward_compatibility.json`: real hourly A reproduces every saved
  numerical row and all counts: 744 observations, 37 positive, 97 negative,
  610 normal, zero missing/unclassifiable. The saved D arrays pass all six fixed
  references: 120 target observations, 5183 grids, positive maximum 10% at
  (-22.5, -155) and (-22.5, -150), negative maximum 85% at (30, 70). D was read
  and validated without recomputation. `afghanistan_native_a/` contains the new,
  separately written A evidence; accepted outputs were not overwritten.
- `focused_tests_acceptance.log`: **404 passed in 25.52 seconds**. Covers hourly/two-hourly
  endpoint ownership and malformed endpoints, source immutability, grids, complete
  180/360 input shapes, same-time-of-day references and missingness, actual D
  denominators on tiny synthetic grids, B+C isolation, odd-hour UTC anchors,
  boundary-only extensions, confirmed-source substitution rejection, case/Agent
  integration, the existing Afghanistan clustering regressions and all original
  Afghanistan MVP composition tests.
- `full_suite_acceptance.log`: **2152 passed, 2 skipped, 1 warning in 989.48 seconds
  (16 minutes 29 seconds)**. Skips are the account's unavailable symlink privilege
  and requests absent from the virtual environment; the optional weather tests
  passed separately with system Python. The warning is the existing simulated
  Stage 2 cleanup-failure test, not a real D execution or cleanup failure.
- `system_weather_tests.log`: **11 passed in 0.33 seconds**, using system Python's
  existing requests installation to exercise the optional weather adapter tests.
  Command: `python -B -m pytest tests/workflow/test_space_weather_evidence.py -q
  -p no:cacheprovider | Tee-Object -FilePath
  outputs/e2e04_phase2_20261121/system_weather_tests.log`. No network retrieval occurred.
- `phase1_read_compatibility.json`: both original saved V1 synthetic case bundles
  still validate all six temporal/historical/candidate/spatial/window/weather roles.
  Command: `.venv\Scripts\python.exe -B
  outputs/e2e04_phase2_20261121/verify_phase1_readers.py`, with repository `PYTHONPATH`.
- `original_research_source_preservation.json`: all **49 original files** match
  their preflight/accepted hashes: 45 Tohoku GIMs, the confirmed Japan TEC file,
  original Afghanistan TEC and earthquake NPYs, and the verified filtered CSV.
  Command: `.venv\Scripts\python.exe -B
  outputs/e2e04_phase2_20261121/verify_original_sources.py`, with repository `PYTHONPATH`.
- `source_baseline.json` and `accepted_artifacts_before.json`: pre-Phase-2 source
  and 337 existing artifact hashes. Final preservation/inventory reports are saved
  beside these snapshots.
- `workspace_audit_acceptance.json`: **36 incremental Phase 2 paths**, **45 total worktree
  paths** including earlier Phase 1 work, all **337 pre-existing artifacts unchanged**,
  unchanged A algorithm, B+C core source and fixed regression hashes, unchanged Afghanistan case,
  and identical D executable AST after excluding documentation. Branch remains
  `agent/e2e04-tohoku-phase1`; HEAD remains the existing checkpoint. No commit or
  push was performed.

Earlier focused runs exposed obsolete hourly Tohoku fixture expectations, a
missing-history Agent lookup, lost Legacy error context and acceptance of an
incomplete V2 envelope. These were corrected without changing scientific
algorithms or fixed regression values. Observed intermediate outcomes were
4 failed/36 passed and 6 failed/326 passed; subsequent runs passed 199, 380 and
383 and 385 tests before the expanded 404-test acceptance run. An initial command naming nonexistent `tests/data` ran
no tests. The first full-suite attempt was stopped during final contract review;
its partial output is not a completed result. Final review corrected the separate
hourly/native blocker lists, the combined review's off-grid reference start and
validation of provenance observation counts before restarting the suite.
The next full run completed with **1 failed, 2151 passed, 2 skipped, 1 warning in
975.96 seconds**. Its single failure was the original Afghanistan MVP's fixed V1
candidate dictionary being promoted to V2 by the hourly adapter. The adapter's
existing hourly V1 output was restored; native case preparation remains explicit
at both cadences. The isolated failure reproduced once; then all **46 targeted
compatibility tests passed in 18.34 seconds** and the expanded **404 focused tests
passed in 25.52 seconds**. Fixed scientific values were not edited. The subsequent
full-suite rerun passed with **2152 passed, 2 skipped and the expected warning**.

Exact final focused command (with OMP/OPENBLAS/MKL thread counts set to 1):

```powershell
.venv\Scripts\python.exe -B -m pytest tests/test_modern_gim_loader.py tests/test_modern_gim_series.py tests/test_modern_gim_bridge.py tests/test_modern_temporal_input_adapter.py tests/test_modern_spatial_input_adapter.py tests/spatial_verification/test_gim_loader.py tests/workflow/test_native_gim_cadence.py tests/workflow/test_planning_evidence.py tests/workflow/test_window_planning.py tests/workflow/test_window_sensitivity.py tests/workflow/test_temporal_workflow.py tests/workflow/test_temporal_input_adapter.py tests/workflow/test_historical_case.py tests/workflow/test_historical_input_adapter.py tests/workflow/test_scientific_case.py tests/agent/test_case_generalization.py tests/regression tests/workflow/test_review_afghanistan_mvp.py -q -p no:cacheprovider | Tee-Object -FilePath outputs/e2e04_phase2_20261121/focused_tests_acceptance.log
.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider | Tee-Object -FilePath outputs/e2e04_phase2_20261121/full_suite_acceptance.log
```

The Afghanistan check executed
`.venv\Scripts\python.exe -B outputs/e2e04_phase2_20261121/verify_afghanistan.py`
with `PYTHONPATH` set to the repository root. That local script reruns A and only
reads saved D arrays. No full real D regression execution is claimed.

## Researcher-local commands and remaining decisions

Use the original existing files. Assign local paths before running this command;
there is no data download, reconstruction or paid API call:

```powershell
.venv\Scripts\python.exe -B -m examples.scientific_case_workflow preflight --case tohoku_2011 --legacy-daily-dir $Original2011Directory --prepare-native-inputs --history-file $ConfirmedPublishedTecFile --history-start 1999-01-01 --history-end 2010-12-31 --history-latitude 38.3 --history-longitude 142.37 --output $FreshCompatibilityReport
```

This command was executed against the accessible original files for the report
above. For A-only preparation, provide the same explicit 45 file paths and a fresh
directory below an existing evidence root:

```powershell
.venv\Scripts\python.exe -B -m examples.scientific_case_workflow prepare-temporal --case tohoku_2011 --daily-files $OriginalDailyFiles --researcher-reviewed-settings --evidence-root $EvidenceRoot --output-dir $FreshAOutput
```

The reviewed-settings flag attests the researcher's A point/coverage choices;
it does not approve B+C catalog/strategy, D windows or EPZ. B+C reproduction still
requires the separately reviewed Japanese catalog/filter/strategy declarations.
Candidate cluster selection, scientific window-boundary review and EPZ method
remain unresolved. Real D execution requires separate authorization. These
selections do not block native input preparation. The generic V2 saved-evidence
path supports native results; the protected Legacy Stage 2 V1 export remains its
existing hourly contract and is not a native two-hour execution entry point.

## Exact Phase 2 changed paths

These changes are incremental to the uncommitted Phase 1 workspace, not a claim
that every path is new relative to HEAD. The machine-readable inventory also
records the complete worktree delta and final hashes. No data artifacts are
included in the source inventory.

```text
README.md
config/cases/tohoku_2011.json
docs/e2e04_phase2_native_cadence.md
examples/compare_afghanistan_mvp_spatial.py
examples/demonstrate_case_generalization.py
examples/scientific_case_workflow.py
src/agent/case_evidence.py
src/agent/follow_up_experiments.py
src/agent/reasoning_evidence.py
src/agent/scientific_evidence_tools.py
src/agent/scientific_review_agent.py
src/data/gim_cadence.py
src/data/modern_gim_bridge.py
src/data/modern_gim_loader.py
src/data/modern_gim_series.py
src/data/native_gim.py
src/spatial_verification/gim_loader.py
src/spatial_verification/spatial_anomaly.py
src/temporal_anomaly/tec_timeseries.py
src/workflow/case_evidence_export.py
src/workflow/case_input_preflight.py
src/workflow/historical_case.py
src/workflow/historical_input_adapter.py
src/workflow/modern_spatial_input_adapter.py
src/workflow/modern_temporal_input_adapter.py
src/workflow/native_gim_input_adapter.py
src/workflow/planning_evidence.py
src/workflow/scientific_case.py
src/workflow/temporal_alignment.py
src/workflow/temporal_input_adapter.py
src/workflow/temporal_workflow.py
src/workflow/window_planning.py
src/workflow/window_sensitivity.py
tests/agent/test_case_generalization.py
tests/workflow/test_native_gim_cadence.py
tests/workflow/test_scientific_case.py
```
