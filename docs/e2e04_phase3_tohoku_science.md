> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Phase 3: real Tohoku scientific evidence

2026-11-22. Real A, historical B+C and saved space-weather evidence have been
produced and integrated through the shared case and read-only Agent interfaces.
The researcher corrected **A and B+C to k=1.5**, retaining 15 reference days.
**z=1.96 remains a separate statistical parameter.** No D execution, paid model
call, execution-permission change, commit or Git publication was performed.

Scientific output, focused verification and the full suite are complete:
**2168 passed, 2 skipped, 1 expected warning in 999.62 seconds (16:39).**

## Confirmed criteria and original inputs

| Setting | Real analysis |
|---|---|
| A target UTC interval | 2011-02-09 00:00 through 2011-03-10 23:00 |
| A input / reference / target | 45 original daily GIMs; 180 reference + 360 target native epochs |
| A cadence | Two hours; 12 owned epochs/day; validated next-day midnight excluded |
| A quartile criterion | Original detector; k=1.5; 15 same-time-of-day reference samples required |
| B+C archive | Original saved hourly TEC, 1999-01-01 through 2010-12-31 |
| B event selection | Original supplied daily-representative catalog; M>=6.0; full -30..+30-day windows plus preceding 15-day references |
| B null population | All eligible hourly archive values after the initial 15-day warmup; no 2011 observations |
| B anomaly / Z criteria | k=1.5; unchanged One-Proportion Z-Test with critical z=1.96 |
| C | Day -30..0 only; circular hour encoding; standardization; two clusters; seed 42 |

The researcher confirmed the unchanged A point, UTC bounds and minimum reference
requirement, then supplied the B+C corrections in response to the explicit list
of statistical settings. Only k was corrected for B+C; z and the event-selection
settings were retained. The full original pre-event archive is used as supplied;
no new geographic query, alternative catalog or GIM storage comparison is required.
The configuration keeps framework thresholds separate so an A-only correction
cannot silently change B+C or D. D's existing configuration is retained unused;
its execution settings require separate researcher review before any future run.

| Scientific location | Latitude | Longitude |
|---|---:|---:|
| Supplied event epicenter | 38.297 | 142.373 |
| Configured A analysis point | 38.297 | 142.373 |
| Actual nearest GIM center used by A | 37.5 | 140.0 |
| Confirmed historical B TEC point | 38.3 | 142.37 |

Original GIMs were read directly from the existing research directory
`<LOCAL_RESEARCH_ROOT>/CODEGIM_py/GIMTEC2011`, without interpolation or copying into
`gim-data-tools/processed`. Historical inputs are exactly:

- `Japan19990101_20101231/tec38.3_142.37.npy`: float64 (105192,1), all finite;
  841664 bytes; SHA-256 `1282d546dc65b4fecefd1f81e467d98ea99a0bf155fe58d76bf886f143ff8c58`.
- `Japan19990101_20101231/eqlist.npy`: float64 (513,10), all finite;
  41168 bytes; SHA-256 `ec2832e4791ab80ab5510cd6751471e75d20f6a68167057e8e06d6528d7c7804`.
- Saved weather: `<LOCAL_RESEARCH_ROOT>/Space_parameter_py/Feb_Mar_2011.txt`; parsed offline by
  the existing `space-weather-data-tools/omni_downloader.py`, with original column
  order `imf_b, proton_density, kp, dst, f107`. Nothing was retrieved from the network.

All 48 scientific input paths, sizes and hashes are in the local
`original_input_provenance.json`. Parser/code provenance is retained in the weather
artifact and catalog schema declaration. No research data are added to Git.

## Observed results

**Framework A:** 360 native target observations: **170 positive, 25 negative,
165 normal**, zero missing timestamps and zero unclassifiable rows. Observed TEC
ranges from **4.6 to 28.8 TECU**. Every target day has 12 native epochs. The requested
end remains March 10 23:00 UTC; its last original epoch is 22:00. The evidence keeps
719 elapsed hours, 720 inclusive UTC hour slots and 360 observations distinct.
Daily counts, quality indicators, all observed values/quartiles/bounds and exact
UTC timestamps are exported. Descriptive consecutive-observation runs are not
approved candidate or D windows.

**Catalog validation:** the original exporter documents columns
`year, month, day, hour, minute, second, longitude, latitude, depth_km, magnitude`
and uses UTC (`time.gmtime`). The adapter validates these definitions, calendar
fields, fractional seconds, coordinates, finiteness and the confirmed hash.
It preserves record order and stored magnitudes, including their original precision.
File-hash/row references identify records because the NPY does not contain USGS IDs.

The catalog contains **513 distinct UTC dates**, from 1999-02-20 to 2010-11-24.
Stored magnitudes range from 5.0 to 8.16; depths from 3.3 to 502.2 km. The observed
coordinate extent is longitude 135.008..144.986, latitude 30.052..44.65. These are
data extrema, not reconstructed query bounds. The original daily-representative
routine chooses the largest magnitude per UTC day; uniqueness in this saved file
is consistent with that routine. It does not establish independent events or
prove the selection against an unavailable unfiltered catalog.

**Framework B:** applying the confirmed magnitude/window criteria yields **n=60**,
from 1999-05-12 through 2010-07-04. The 513 raw records and Afghanistan's n=74 are
not used as the Japan statistical denominator. The prepared history has 4383 days
at 24 values/day; excluding the initial reference warmup leaves **104832** population
values. Positive count **24276**, p0 **0.23157051282051283**; negative count **23198**,
p0 **0.22128739316239315**. The full B window has **70 significant cells: 27 positive,
43 negative**, with no polarity overlap. All baseline and event-window data remain
within 1999–2010; the 2011 evaluation data do not enter the population.

**Framework C:** the pre-event window has **32 significant cells: 20 positive,
12 negative**; silhouette **0.5294141402946043**. The original clustering method yields:

| Cluster | Rounded relative day | UTC hour | Dominant polarity | Members (+/-) |
|---|---:|---:|---|---|
| 0 | -3 | 03 | Positive | 19 (18/1) |
| 1 | -16 | 13 | Negative | 13 (2/11) |

These map to 2011-03-08 03:00 and 2011-02-23 13:00 UTC. Both are **off the native
two-hour A grid**. The shared alignment records exact timestamps and reports no
matching A epoch; it never rounds, shifts or interpolates them. Both clusters
remain unselected context. The saved candidate report abstains with
`no_anchors_selected`; an anchor is not a complete scientific window.

**Space weather:** all **720 hourly export rows** contain Kp, Dst and F10.7. Kp
range **0.0..5.3**, Dst **-88..51 nT**, F10.7 **86.4..164.3 sfu**. Cadence diagnostics
identify **240 Kp three-hour export bins**, **720 Dst hourly bins**, and **30 F10.7
daily export bins**. There are 480 repeated Kp rows and 690 repeated F10.7 rows
within consistent native export bins; no within-bin value conflicts were found.
These counts are not claims of statistically independent measurements. The exact
UTC join retains A's 360 native epochs and the source weather cadence; daily F10.7
export labels do not establish original physical measurement times.

## Functional integration and reproducibility

`assemble-pre-spatial` packages saved A, optional approved B+C, candidate context
and real weather through the existing case manifest and reasoning bindings. It
exports scientific summaries and an exact UTC alignment, then exercises the
existing read-only tools. Missing B+C blocks only its own evidence roles; the
A-and-weather bundle was also successfully prepared independently.

The final bundle has validated temporal, historical, candidate-context and weather
roles. All four Pre-Spatial inspection tools pass. An **explicitly fake/scripted
offline Agent** also completes the existing submission protocol on these real
saved inputs. This verifies integration, not live AI scientific performance.
No paid model was called, and no spatial tool or D executor was invoked.

Repeated calculations on the same original inputs produce **byte-identical A
evidence, B+C summaries and weather evidence**. Same-input comparisons with preserved Legacy
calculations show exact equality for all A arrays, selected B dates/magnitudes,
population/subset counts, delta TEC, significance masks, C features/labels/centers
and silhouette. Positive Z arrays match exactly. The maximum negative-Z difference
is **8.881784197001252e-16**, within the existing 1e-12 tolerance; masks are identical.
The original Z calculation and z=1.96 were retained independently of the k correction.
No algorithm or fixed scientific regression reference was changed to obtain agreement.

## Artifacts and commands

Local-only root: `outputs/e2e04_phase3_20261122/`. Principal artifacts:

- `evidence/pre_spatial/temporal_evidence.json`: all real native A rows.
- `historical_bc_summary.json` and `evidence/pre_spatial/historical_context.json`:
  full approved historical selection, statistics, significant cells, features,
  centers, anchors, environment and source pins.
- `catalog_inspection_confirmed.json`, `historical_tec_inspection.json`: original-source inspection.
- `evidence/pre_spatial/space_weather.json`, `temporal_weather_alignment.json`:
  numerical source rows, native-cadence/repetition diagnostics and exact UTC join.
- `evidence/pre_spatial/temporal_scientific_summary.json`, `scientific_overview.png`:
  daily native counts, quality, location distinctions and a scientific overview.
- `evidence/pre_spatial/case_configuration.json`, `manifest_binding.json`,
  `reasoning_bindings.json`, `readiness.json`: inputs for a future read-only Agent.
- `legacy_scientific_equivalence.json`, `calculation_reproducibility.json`,
  `original_input_provenance.json`; `offline_pre_spatial_agent/` records the
  explicitly scripted check. Essential reproduction scripts are saved locally
  beside these artifacts; none requires a second GIM dataset.
- `completion_receipt.json`: final source/artifact hashes, test result and
  preservation of all 366 earlier artifact hashes, the Afghanistan configuration,
  scientific kernels and fixed regression references.

The shared researcher-local commands accept explicit original paths and fresh
destinations (the confirmation flags reflect the researcher decisions above):

```powershell
.venv\Scripts\python.exe -B -m examples.scientific_case_workflow prepare-temporal --case tohoku_2011 --daily-files $OriginalDailyFiles --researcher-reviewed-settings --evidence-root $EvidenceRoot --output-dir $FreshTemporalOutput
.venv\Scripts\python.exe -B -m examples.scientific_case_workflow historical-bc --case tohoku_2011 --tec $ConfirmedOriginalTEC --catalog $ConfirmedOriginalEqlist --output $FreshHistoricalSummary --strategy pre_event_only --rationale "Researcher-confirmed original Japan archive; k=1.5; no 2011 evaluation data or geographic refiltering" --researcher-reviewed-settings --accept-declared-utc-timeline
.venv\Scripts\python.exe -B -m examples.scientific_case_workflow assemble-pre-spatial --case tohoku_2011 --temporal-evidence $TemporalEvidence --historical-context $HistoricalSummary --space-weather-evidence $SavedWeatherEvidence --evidence-root $EvidenceRoot --output-dir $FreshIntegratedOutput --plot
```

Weather preparation calls `prepare_space_weather_report` on the original saved
response with `source_format="omni_response"` and the explicit five-column order
above. It uses the existing local toolkit parser, without retrieval. The system
Python has its existing requests dependency; no dependency was installed.
The exact recorded offline weather reproduction command was
`python -B -m outputs.e2e04_phase3_20261122.reproduce_weather`; the saved script
requires a fresh repeat destination and confirms all 720 rows are byte-identical.

Tests actually executed: **383 focused passed, 1 optional skip in 48.80 seconds**;
**11 weather tests passed in 0.35 seconds** using system Python. Earlier targeted
runs passed 56/73 tests; one obsolete test expecting an unreviewed historical
strategy failed after researcher confirmation, then its case-status assertion was
updated. The initial scripted Agent submission omitted a required empty follow-up
field; that script was corrected and the offline protocol check then passed.
No scientific reference values were changed. The full suite completed with
**2168 passed, 2 skipped, 1 warning in 999.62 seconds (16:39)**; its output is in
`full_suite.log`. The skips concern unavailable Windows symlink privileges and
the optional requests dependency in the virtual environment; the latter weather
tests passed using system Python. The warning is the existing test's deliberately
simulated Stage 2 cleanup failure. `git diff --check` passed.

```powershell
.venv\Scripts\python.exe -B -m pytest tests/workflow/test_pre_spatial_evidence.py tests/workflow/test_scientific_case.py tests/workflow/test_historical_case.py tests/agent/test_case_generalization.py tests/workflow/test_native_gim_cadence.py tests/workflow/test_planning_evidence.py tests/workflow/test_window_planning.py tests/workflow/test_temporal_workflow.py tests/workflow/test_space_weather_evidence.py tests/workflow/test_earthquake_catalog_adapter.py tests/workflow/test_review_afghanistan_mvp.py tests/regression -q -p no:cacheprovider
.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider
python -B -m pytest tests/workflow/test_space_weather_evidence.py -q -p no:cacheprovider
```

Scientific runs and virtual-environment tests used OMP/OPENBLAS/MKL thread counts
of 1. Logs, exact input pins and the recorded clustering environment accompany
the local results. Earlier accepted artifacts and the Afghanistan configuration,
scientific kernels and fixed regression references remain protected.

## Readiness and remaining decisions

**Ready for a separately authorized live Pre-Spatial evaluation** of these saved
A/B+C/weather inputs. Use the final bundle's configuration, manifest binding and
reasoning bindings in the existing `examples.run_scientific_case_agent` CLI with
`--mode pre_spatial --scientific-reasoning`. No live model performance is claimed;
provider/model/budget authorization is still required before any paid call.

There is no unresolved setting blocking the completed A or B+C stage. The small
remaining scientific list concerns a later spatial investigation: researcher
selection of complete UTC windows and boundary mapping, D execution settings and
authorization, and EPZ methodology. None is inferred from the clustering anchors.
Upstream historical TEC interpolation, the original catalog query bounds and
fractional-second export precision remain provenance limitations, not invented
settings or requests to replace the approved sources. Retrospective associations,
daily representatives and repeated weather exports do not establish independence,
causal attribution, precursor identification or predictive skill.

## Exact Phase 3 source changes

These are incremental to the accepted but still uncommitted Phase 2 workspace:

```text
README.md
config/cases/tohoku_2011.json
docs/e2e04_phase3_tohoku_science.md
examples/demonstrate_case_generalization.py
examples/scientific_case_workflow.py
src/agent/case_evidence.py
src/agent/reasoning_evidence.py
src/workflow/case_evidence_export.py
src/workflow/earthquake_catalog_adapter.py
src/workflow/historical_case.py
src/workflow/pre_spatial_evidence.py
src/workflow/pre_spatial_plot.py
src/workflow/scientific_case.py
src/workflow/space_weather_evidence.py
tests/workflow/test_pre_spatial_evidence.py
tests/workflow/test_scientific_case.py
```
