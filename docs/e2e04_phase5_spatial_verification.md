> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Phase 5 saved spatial verification and Post-Spatial evidence

2026-11-23. Stop: **Phase 5 Spatial Verification & Post-Spatial Evidence Review**.
The researcher-executed D outputs passed offline verification. The read-only
single-experiment Post-Spatial bundle validates. Scientific interpretation remains
for researcher review; no paid Agent evaluation or real framework recomputation
was performed during this task.

New artifacts: `outputs/e2e04_phase5_verification_20261123/`.
Original run: `outputs/e2e04_phase5_20261123/preparation_v1/prepared/spatial_run_01/`.
All six original run files remain unchanged, including `attempt.json` and
`outcome.json`. The original outcome retains its historical
`completed_pending_offline_verification` status; separate verification receipts
record the new offline result.

## Actual numerical results

These values were derived from the saved arrays, not inserted as expected values.
Both nonzero global extrema have exactly one tied maximum location.

| Observation | Native count / denominator | Occurrence percentage | Grid center | Distance from epicenter |
|---|---|---|---|---|
| Global positive maximum | 103 / 120 | 85.83333333333333% | 42.5 N, 145 E | 517.524904 km |
| Nearest epicentral-grid positive | 91 / 120 | 75.83333333333333% | 37.5 N, 140 E | 226.282582 km |
| Nearest epicentral-grid negative | 0 / 120 | 0% | 37.5 N, 140 E | 226.282582 km |
| Global negative maximum | 56 / 120 | 46.666666666666664% | 85 S, 60 W | 14777.048309 km |

The event epicenter is 38.297 N, 142.373 E. It is distinct from both the nearest
sampled GIM center and the global maximum. The positive maximum exceeds the
nearest-grid occurrence by twelve observations, or ten percentage points; the
epicenter itself was not sampled or spatially interpolated.

Verification checks include:

- The reviewed plan SHA-256, attempt/outcome lineage, all five output hashes in
  the outcome, all 25 original GIM identities/hashes, and pinned saved A/B+C/weather
  evidence. All match. The outcome's own hash is preserved in the new receipt.
- Recorded execution code pins match the pre-verification source baseline.
  Subsequent shared-reader/export changes are identified separately; the
  scientific detector, native loader, grids, plotting code and case defaults did
  not change during verification.
- Exactly 120 unique native two-hour UTC observations, March 1 00:00 through
  March 10 22:00. Requested end remains March 10 23:00, giving 240 inclusive hour
  slots. No interpolation or next-day midnight double counting occurs.
- Fifteen-day rolling same-time-of-day reference, 180 initial reference epochs,
  k=1.5. Source coverage is February 14-March 10. Source input preparation and
  reference indexing were verified; anomaly detection was not rerun.
- Canonical 71 x 73 coordinates, integer counts in range, exact count/120*100
  equality, peak coordinates/ties, nearest-grid values, full distance arrays and
  inclusive EPZ membership. Saved endpoint-meridian counts agree.
- Both PNGs decode correctly, their hashes match, and visual inspection agrees
  with the numerical north/south orientation and extrema.

There are genuine missing inputs: **1126 target grid-observations across 342
stored grid positions**, and **1874 initial-reference grid-observations**. Saved
finite-input diagnostics exactly match the original source preparation. This is
not a coordinate or availability inconsistency. The two global extrema and the
nearest epicentral grid each have 120 finite targets and 180 finite initial
reference inputs. Effective detector-valid counts were not saved and are not
reconstructed. Full-target denominators remain unchanged; zero anomalies do not
prove valid normal observations.

## Distribution, historical context and published comparison

The positive map has a strong northeast-Japan/Hokkaido-region feature. It also
has substantial positive occurrence elsewhere: outside a descriptive context box
35-45 N, 135-150 E, the maximum is **84.16666666666667% (101/120)** at 7.5 N,
70 E. Thus the result is a regional maximum within a broad global positive
field, not a geographically isolated positive signal. This context box is an
inspection aid, not a new scientific region, EPZ, threshold or selected experiment.

The negative map is much stronger at southern high latitudes. Its southernmost
bands and 85 S, 60 W maximum are distinct from the selected positive Japan
episode. Both polarities are retained for the approved March window; this does
not select or execute a negative-cluster temporal experiment.

Saved Framework A has **91 positive, zero negative and 29 normal observations**
in the selected interval, exactly matching D's nearest-grid positive/negative
counts. Historical B+C remains the accepted 1999-2010 population: 60 eligible
events, k=1.5, z=1.96, n_init=10, 32 pre-event significant cells (20 positive,
12 negative), positive Day -3 and negative Day -17. The negative February 22
anchor remains ineligible; no February comparison was added.

The exact saved final author manuscript was available locally, with its earlier
recorded SHA-256 `0cc58f32cc2360a9e10c32bc2872aa6d2b84955d1632679f4e375d65525a004f`.
Its Fig. 7 caption specifies March 1-10, and the regional panel labels the
positive maximum **85.8%**. The computed 85.833333... rounds to that displayed
precision. The positive global pattern and Japan-region maximum visually agree.
The paper's regional statement does not mean that the nearest epicentral grid
must itself be the global maximum. An exact published nearest-grid value or a
published negative map/value was not found in Fig. 7 or the inspected Tohoku
text; no numerical agreement is claimed for those entries.

Visual differences are explicit: the new outputs are global heatmaps without
optional coastlines/borders or a separate regional inset. Marker styles and
layout differ. The large legacy circle extends beyond map limits and is clipped.
No pixel-identical reproduction or new scientific radius is claimed. The original
manuscript figure was copied unchanged for provenance; a reduced inspection
preview is separate and was not used to infer exact grid coordinates.

## Space weather and legacy EPZ

The selected window has 240 saved hourly export rows. Dst reaches **-88 nT at
2011-03-01 14:00 UTC**; Kp reaches **5.3 at 15:00 UTC**. F10.7 spans 108.5-164.3
sfu, with the maximum first recorded on March 8. These observations coincide
with the beginning/persistence of the positive episode and support examination
of geomagnetic and solar contributions, including possible interactions. They
do not uniquely attribute the anomaly to a storm or to seismic processes.

Kp is natively three-hourly, Dst hourly and F10.7 daily. Repeated export rows are
not independent observations. The manuscript's March 11 storm is outside this
approved D interval and is not imported into its evidence population.

The approved legacy relation gives **8184.647881347895 km** for Mw9.1. Distance
and membership arrays reproduce the saved result, selecting **2001 stored grid
positions**. The -180/+180 endpoints duplicate a physical meridian; this count
is neither independent sampling nor physical area coverage. The legacy
radius/111-degree plotting circle and great-circle grid-center membership are
different conventions. Both remain transparently documented.

This extrapolated radius is poorly discriminative and does not validate a
physical boundary or earthquake association. Valid measured spatial evidence is
retained independently of that limitation. Any framework-defined PEIA
identification must cite the actual A/B+C/D results and applicable scientific
criteria, with researcher review; EPZ membership alone is insufficient. No unique
physical mechanism or predictive performance is established by this reproduction.

## Shared single-experiment integration

The shared reader/exporter now supports either one saved experiment (`A`) or the
existing `A`/`B` comparison. Here `A` is a storage label for the sole selected
spatial experiment, not an extra Framework A run. No `B` dataset or differences
are fabricated. Comparison is omitted from the advertised tools, and direct
comparison requests report `not_applicable`. Afghanistan's existing dual-window
path and its fixed settings remain unchanged.

The new generic EPZ method requires an explicitly reviewed case, the exact
approved formula radius and reference. An unreviewed, capped or substituted
radius is rejected. Geometry remains descriptive, with physical-boundary and
membership-based association flags false.

`agent_evidence_v2/post_spatial_v1/` contains the authoritative validated bundle and derived case
configuration. Original case configurations are unchanged. Derived changes
record only the approved selection and EPZ methodology. Existing temporal,
historical and preview evidence is reused; the selection report is regenerated
from saved observations solely to record the approved cluster, without running
scientific frameworks. The numeric spatial projection preserves all required
arrays exactly and adds the already verified native `window_steps` scalar.
Raw UTC/distance/membership arrays remain preserved in the original source.

The source-verification receipt is independently pinned and checked against the
saved experiment. Tools return original run artifact hashes and verification
scope alongside the spatial evidence. Space weather remains independently bound.
Native two-hour regional/EPZ sums are explicitly labeled
`grid_observation_occurrence_count_sum`, with cadence and unit metadata; the
hourly Afghanistan format retains `grid_hour_occurrence_count_sum`. Numerical
values are unchanged. The preliminary `agent_evidence/` bundle is retained with
a supersession note because it inherited the hourly field label. Use only v2.

`fact_registry_v1` and the existing deterministic resolver work on eight actual
bounded read-only retrievals. All **1477 published Fact IDs** resolve; exact
observed scalar submissions pass the actual validator. The largest model view
is **15152 bytes**, below the unchanged 24576-byte tool limit. This is an offline
interface check, not a model-generated scientific assessment or a claim that a
future live run is guaranteed to finish within its history budget. Legacy saved
citations remain readable; live interfaces continue to require Fact IDs.

## Artifact inventory, validation and readiness

| Artifact under the new output root | Purpose |
|---|---|
| `final_spatial_verification.json` | Authoritative final numerical/source/geometry verification |
| `cross_framework_context.json` | Saved A/D agreement, corrected B+C, local weather and manuscript comparison |
| `published_source_pin.json`, `published_figure7.png` | Exact local manuscript and unmodified extracted Fig. 7 provenance |
| `agent_evidence_v2/post_spatial_v1/manifest_binding.json` | Pinned single-experiment Post-Spatial bundle |
| `agent_evidence_v2/reasoning_bindings.json` | Saved space-weather binding |
| `agent_evidence_v2/source_lineage.json`, `agent_evidence_v2/readiness.json` | Original/derived configuration, source lineage and readiness |
| `agent_evidence_v2/fact_interface_check.json`, `agent_evidence_v2/retrieved_tool_results.json`, `agent_evidence_v2/model_fact_views.json`, `agent_evidence_v2/fact_registry_snapshot.json` | Bounded Fact-ID contract evidence |
| `focused_integrated_tests.xml`, `full_integrated_tests.xml`, `full_integrated_tests.log` | Authoritative final test results |
| `baseline.json`, `preservation_check.json`, `artifact_inventory.json`, `execution_commands.json` | Preservation, exact changed paths and reproduction commands |

Focused tests: **166 passed**, including synthetic corruption, strict source and
receipt binding, single/dual case compatibility, reviewed legacy geometry,
Fact-ID equality and unsupported-claim guards. The complete final offline suite
passed: **2350 passed, 2 skipped, 1 warning**, exit **0**, in **1005.57 seconds**.
The skips are unavailable Windows symlink privileges and the optional sibling
weather toolkit/requests dependency. The warning is the deliberate Stage 2
simulated-cleanup-failure test. There are no failed or errored tests.
The source receipt's nearest-grid and missing-input scalars are also checked
against the projection arrays, with corruption regressions. Earlier test logs
are retained; preliminary full runs were stopped for the receipt-binding and
native count-unit corrections and are not final acceptance records.
Synthetic test fixtures exercise algorithms; real accepted A/B+C/D calculations
were not rerun.

The final preservation check verifies **all 661 prior output files** byte for
byte, including all six actual D files, both failed live attempts and the accepted
citation-integration artifacts. Both default case configurations are unchanged.
The single-experiment numeric projection and reused A/B+C/preview/weather files
match their original values/bytes. Final source and generated-artifact pins are
recorded in `artifact_inventory.json`.

Changed product paths: `src/agent/case_evidence.py`,
`src/agent/scientific_evidence_tools.py`, `src/workflow/case_evidence_export.py`,
new `src/workflow/saved_spatial_verification.py`,
new `examples/prepare_post_spatial_evidence.py`, the two corresponding new test
files, this report and `docs/agent_handoff.md`. Scientific algorithms, default
case configurations, original research data and saved run files remain unchanged.

Recommendation: the bundle is technically ready for a future researcher-reviewed
Post-Spatial assessment. No additional paid call is needed to verify the current
results. A live assessment needs separate model/budget/evidence-sharing
authorization. Final scientific acceptance remains with the researcher. No
experimental reselection, paid call, automatic retry or Git publication occurred.
