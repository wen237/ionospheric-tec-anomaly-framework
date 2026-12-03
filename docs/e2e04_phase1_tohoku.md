> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Phase 1: implementation and Tohoku readiness

2026-11-21. Afghanistan and Tohoku now share case configuration, saved-evidence
interfaces, reasoning tools, the bounded Agent loop and review records. Both
controlled synthetic integrations succeed. **Real Tohoku TEC validation remains
pending input-cadence, point, catalog and methodology decisions.** This phase
executes neither real Framework D nor a paid LLM call.

## Case and Agent interfaces

`config/cases/afghanistan_2022.json` preserves the accepted event, original A
point/coverage, historical period, reference settings and published window.
`config/cases/tohoku_2011.json` records the supplied initial
[USGS event reference](https://earthquake.usgs.gov/earthquakes/eventpage/usc0001xgp):
2011-03-11T05:46:24Z, Mw9.1, (38.297,142.373), proposed temporal coverage
2011-02-09T00:00:00Z through 2011-03-10T23:00:00Z, 15 reference days and k=3.0.
These are initial declarations, not final researcher-approved selections. The
USGS page requires JavaScript and its event JSON was unavailable through the
browsing tool; independent re-verification of those supplied values or the
magnitude subtype is not claimed.

`ScientificCase` validates immutable, detached settings and their canonical hash:
event/catalog identity and UTC, magnitude type, geographic region, input point
and references, temporal/reference/detector settings, historical strategy and
filters, candidates, weather references, spatial conventions and EPZ review.
Tohoku's region, historical strategy and EPZ method/radius remain unselected.
An empty input list or a review declaration is not data or execution authority.
Equivalent explicit UTC encodings are normalized before hashing. Modified
Afghanistan settings require a matching case bundle and cannot enter the legacy
reader as though its accepted settings had changed.

```python
from src.workflow.scientific_case import load_case
from src.agent.scientific_evidence_tools import EvidenceTools
from src.agent.scientific_review_agent import run_agent

case = load_case("tohoku_2011")  # or an explicit reviewed local configuration
tools = EvidenceTools(evidence_root, "post_spatial", case_config=case,
                      case_bundle_binding=reviewed_manifest_pin,
                      reasoning_bindings=reviewed_reasoning_pins)
run = run_agent(model, tools, question, reassessment_of=prior_saved_assessment)
```

The original Afghanistan reader remains the default without a case bundle. Its
layout, historical references, EPZ V1 checks and scientific results remain intact.
Another case cannot fall back to it. The shared CLI extends the existing CLI:

```powershell
python -B -m examples.run_scientific_case_agent --case <CASE_JSON> --case-bundle-binding <MANIFEST_PIN_JSON> --mode post_spatial --evidence-root <CASE_EVIDENCE_ROOT> --reasoning-bindings <REASONING_PINS_JSON> --scientific-reasoning --fake-script <OFFLINE_CALLS_JSON> --output-dir <FRESH_REVIEW_DIR>
```

`--reassessment-of <PRIOR_ASSESSMENT_JSON>` records same-case hash lineage; prior
prose is never injected as scientific evidence. A new review uses new host-bound
saved results and a fresh destination. No recommendation dispatches Framework D.

## Historical leakage control

`reference_plan` and `run_case_historical_bc` implement `pre_event_only` and
`retrospective_holdout`. Both require an explicit strategy/rationale; a
retrospective reference requires a separate documented selection. Contradicting
the configured strategy fails. No Japan sample count is inherited from Afghanistan.

The evaluation guard is the union of temporal input including rolling warmup and
the target's full B footprint, including all reference and observation days. For
the initial Tohoku settings it is **2011-01-25 through 2011-04-10**, inclusive.
Pre-event populations stop before the guard. Retrospective populations use
separate blocks on either side, each with its own reference warmup. No gap is
concatenated into a false continuous calendar. An event is eligible only when
its entire reference/observation footprint fits an allowed block. Target ID and
UTC date are also excluded, including same-date aliases.

Records retain period, external catalog filters, all selected/excluded events
with footprints/reasons, eligible count, population blocks, parameters, rationale
and provenance. Tools expose bounded summaries; full details remain in pinned
artifacts. Existing population, subset, One-Proportion Z-Test, significance and
pre-event K-Means implementations are reused. Tests change every held-out TEC
value and verify identical numerical B+C outputs under both strategies.

The generic historical summary has a distinct type and retains the existing
numerical validator. Historical identity binds case, event, point, region,
temporal guard and statistical choices. An EPZ-only review can reuse untouched
historical evidence without recomputation. Original interpolation history is not
manufactured; the researcher must attest a timestamp-free NPY's UTC timeline.

## Evidence, spatial arrays and EPZ

A `scientific_case_evidence_bundle` binds case ID, configuration hash, event,
evidence nature and host-pinned artifact identities. `save_case_evidence` packages
supplied results in a fresh directory; it does not execute science. Missing
temporal/historical roles remain unavailable independently. Pre-Spatial never
reads spatial or EPZ paths. Wrong case/history/configuration, invalid grids or
ratios and changed snapshots fail validation. Synthetic tool results explicitly
carry `evidence_nature=synthetic`.

Spatial A/B labels describe arbitrary recorded UTC windows. Existing array and
NPZ validators preserve the canonical 71x73 grid, full-target-hour denominator,
count/ratio distinction and finite-input diagnostics. Effective detector validity
is not inferred from finite counts. `save_case_window_investigation` binds actual
saved hourly decisions to matching spatial counts; no hours are inferred from
aggregate differences. Existing window/weather/follow-up tools serve both cases.

Case tools also expose configuration, epicentral distance and candidate rectangular
regional summaries. Existing spherical-haversine and summary primitives are
reused. Unweighted grid-center summaries are neither physical area coverage nor
EPZ membership or significance tests.

Tohoku inherits no Afghanistan radius or mask. Default EPZ inspection reports an
unreviewed method and no membership. Reviewed membership requires its own pinned
case diagnostic. The optional `reviewed_grid_center_radius_v1` interface accepts
an explicitly reviewed radius, method reference and limitations; it applies no
magnitude-to-radius formula. `include_reviewed_epz=True` packages that descriptive
geometry only after those choices exist. Geometry is checked against the case
and saved spatial arrays and still has `physical_influence_boundary_validated=false`.
Unreviewed containment/validation assertions are rejected. Mw9.1 extrapolation
limitations remain explicit; final semantic/scientific interpretation is human work.

## Original-input readiness: actual observations

Reports are local-only under `outputs/e2e04_phase1_20261121/`. Private drive paths
are input arguments, not production defaults.

| Input inspected | Observed contract | Remaining decision |
| --- | --- | --- |
| Original 2011 `gimYYYYDDD.npz`, January 25–March 10 | All **45** owning days present; **13 two-hour epochs** per file, legacy `(923,73)` TEC storage and explicit coordinates/times | Existing hourly adapters reject this cadence. No interpolation, rescaling, flip or detector execution was performed. Choose/review an appropriate cadence or approved existing hourly source. |
| `Japan19990101_20101231/tec38.3_142.37.npy` | `(105192,1)` float64, all finite, matching the declared 1999–2010 hourly length | Candidate near the event point; confirm point, UTC and upstream interpolation provenance. Not automatically selected. |
| `Japan19990101_20110310/tec36.5_142.npy` | `(106848,1)` float64, all finite | Different point; no silent substitution. |
| `Japan19990101_20211231/tec38_142.npy` | `(201624,1)` float64, all finite | Original full archive exists; select strategy/point and exclude evaluation leakage. |
| Original Japan `eqlist.npy` candidates | Pre-2011 `(513,10)`; full archive `(1174,10)`, including one target-date row | Legacy baselines, not newly verified regional USGS CSV evidence. No eligible Japan sample count is claimed. |
| Verified regional Japan USGS CSV | Not found in connected repository inputs | Supply/review a filtered daily-representative CSV through existing earthquake-data-tools, or separately decide how to verify the original catalog. |
| `Feb_Mar_2011.txt` | **720** UTC-aligned rows for Kp/Dst/F10.7, no missing rows/index values | Parsed offline with original toolkit and source hashes; no storm attribution. |
| `May_Jun_2022.txt` | Saved Afghanistan physical context also found | Converted into separate new evidence; accepted outputs are unchanged. |

`tohoku_original_input_preflight_final.json` records daily hashes, grid/cadence/time,
missing sentinels and hourly incompatibility. `historical_candidate_details.json`
records original point-series and Legacy catalog candidate hashes/metadata.
NPY length and filenames do not verify coordinates, UTC or interpolation history.
`tohoku_readiness_summary.json` provides a compact index of those facts and the
remaining researcher decisions, with source-report pins.

The OMNI responses have Scalar B and proton density before the required indices.
The adapter now requires the complete order for extra columns and delegates
numbered-label checks, Kp conversion and fill processing to the original toolkit.
CSV and existing three-parameter response behavior remain compatible.

```powershell
python -B -m examples.investigate_scientific_reasoning space-weather --input <SAVED_OMNI_RESPONSE> --toolkit-module <SPACE_WEATHER_REPO>/omni_downloader.py --source-format omni_response --source-variables imf_b proton_density kp dst f107 --case-id tohoku_2011 --start-utc 2011-02-09T00:00:00Z --end-utc 2011-03-10T23:00:00Z --output <FRESH_WEATHER_JSON>
```

The observed Tohoku report preserves Kp maximum 5.3, Dst minimum -88.0 nT and
F10.7 maximum 164.3 sfu, with exact Agent citations. No physical thresholds are
introduced. Native cadences remain three/one/twenty-four hours respectively;
hourly export rows do not become independent native measurements.

## Demonstrations and executed tests

```powershell
python -B -m examples.demonstrate_case_generalization --case afghanistan_2022 --output-dir <FRESH_SYNTHETIC_AFGHAN_DIR>
python -B -m examples.demonstrate_case_generalization --case tohoku_2011 --output-dir <FRESH_SYNTHETIC_TOHOKU_DIR>
```

Actual final directories are `synthetic_afghanistan_identity_final/` and
`synthetic_tohoku_identity_final/`. Both run A/B/C on labeled synthetic input. Spatial
flags are hand-authored fixtures and D is blocked. The illustrative 48/72-hour
pair is fixture data, not a window recommendation. Both submit one bounded
proposal with no flags, live model or execution eligibility. This is software
integration evidence, not actual earthquake validation.

Separately, `observed_weather_identity_final_afghanistan_2022/` and
`observed_weather_identity_final_tohoku_2011/` exercise the same Pre-Spatial interface with real
saved weather observations. Each saves an initial missing-evidence review, then
a reassessment with newly bound observations, exact citations and prior-review
hash lineage. They request missing TEC/historical context and make no full
framework/EPZ claim. Their local reproducible script is
`run_observed_weather_review_final.py`; no synthetic TEC/D is mixed into those reviews.

Focused commands:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/workflow/test_scientific_case.py tests/workflow/test_historical_case.py tests/agent/test_case_generalization.py tests/agent/test_scientific_reasoning.py tests/workflow/test_space_weather_evidence.py tests/agent/test_scientific_assessment_policy.py tests/agent/test_submission_reliability.py tests/workflow/test_window_planning.py -q -p no:cacheprovider --junitxml=outputs/e2e04_phase1_20261121/focused_suite_final.xml
python -B -m pytest tests/workflow/test_space_weather_evidence.py -q -p no:cacheprovider
```

Final result: **248 passed, one skipped in 29.55 seconds**. The earlier focused
run passed 245 with one skip before the final case-identity checks. System Python passed **11**
weather tests in 0.58 seconds, including the actual toolkit multi-column parser
and wrong-order rejection. `.venv` lacks optional `requests`; nothing was installed.

Full regression command (same thread limits used for focused tests):

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
.\.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider --junitxml=outputs/e2e04_phase1_20261121/full_suite_final.xml
```

**Final full suite: 2,129 passed, two skipped, one expected warning in 996.64
seconds.** The JUnit record has zero failures/errors. Skips are the existing
Windows symlink-privilege test and the optional toolkit parser test in `.venv`;
the latter passed in system Python. The warning is the existing simulated
cleanup failure in `test_summary_error_preserved_when_cleanup_fails`.

The earlier full run, before three final identity checks were added, passed
2,126 with the same two skips/one warning in 1,511.73 seconds; its separate XML
record is retained. No fixed scientific reference was changed to make tests pass.
The final code was rerun in both focused and full suites after the identity fix.

All **102 accepted E2E-03 and prior-enhancement artifacts** retain their hashes,
with no additions or removals within those accepted directories.
`accepted_artifacts_check.json` records that check. `changed_file_inventory.json`
records the 24 changed paths below and their final SHA-256 values;
`execution_record.json` records actual commands and outcomes. Generated research
artifacts stay in ignored `outputs/`. Work is uncommitted on
`agent/e2e04-tohoku-phase1`; nothing was pushed or proposed as a PR.

## Concrete researcher-local sequence

1. Copy the Tohoku configuration locally and review event, region/catalog,
   point/period, historical strategy and selected cluster IDs. Preserve originals.
2. Reproduce preflight:

   ```powershell
   python -B -m examples.scientific_case_workflow preflight --case <CASE_JSON> --legacy-daily-dir <ORIGINAL_2011_GIM_DIR> --output <FRESH_PREFLIGHT_JSON>
   ```

   Resolve native two-hour/hourly incompatibility explicitly. A saved interpolated
   point series is not automatically equivalent to the proposed Modern grid
   point. No new global historical GIM reconstruction/download is required.
3. Verify the regional earthquake filters and source identities. Prefer the
   verified filtered USGS adapter when present. Record one of the implemented
   reference strategies and its rationale; do not assume 74 samples.
4. After review, prepare B+C from originals:

   ```powershell
   python -B -m examples.scientific_case_workflow historical-bc --case <REVIEWED_CASE_JSON> --tec <ORIGINAL_POINT_NPY> --catalog <VERIFIED_FILTERED_CSV> --strategy pre_event_only --rationale <SELECTION_REASON> --researcher-reviewed-settings --accept-declared-utc-timeline --output <FRESH_HISTORY_SUMMARY>
   ```

   Use `retrospective_holdout --retrospective-reviewed` only if separately selected
   in the reviewed configuration. NPY UTC attestation is explicit, not inferred.
5. Once approved compatible hourly Modern inputs exist, reuse A/candidate review:

   ```powershell
   python -B -m examples.scientific_case_workflow prepare-temporal --case <REVIEWED_CASE_JSON> --daily-files <APPROVED_NPZ_FILES> --historical-context <CASE_HISTORY_SUMMARY> --researcher-reviewed-settings --evidence-root <CASE_EVIDENCE_ROOT> --output-dir <FRESH_PREPARATION_DIR>
   ```

   Current preparation deliberately rejects native two-hour input. A different
   approved native-cadence scientific path requires a separate decision; this
   phase adds no implicit resampling policy.
6. Review configuration/manifest/weather pins, run the shared CLI offline and
   inspect missingness, exact citations and proposals. The human selects windows.
7. A separate Framework D decision remains necessary. After approved hourly
   inputs and windows exist, the existing case-independent
   `run_spatial_verification_from_modern_gim(window, files, reference_days=15,
   k=3.0)` is the validated numerical entry point. Package saved results with
   `save_case_evidence(..., spatial=...)`: six result arrays, scalar
   `window_steps`/`ratio_denominator`, target/initial-reference finite counts and
   explicit selection/input provenance. No such execution is authorized here.
8. Review Tohoku EPZ methodology/limitations before membership interpretation;
   distances/candidate boxes can be inspected independently. Bind approved saved
   results and reassess in a fresh directory. Proposals never become authority.

## Changed-file inventory

| Path | Purpose |
| --- | --- |
| `config/cases/afghanistan_2022.json` | Compatible accepted-case settings |
| `config/cases/tohoku_2011.json` | Explicit initial Tohoku choices |
| `src/workflow/scientific_case.py` | Immutable case validation and identity |
| `src/workflow/historical_case.py` | Holdout, shared B+C, provenance |
| `src/workflow/planning_evidence.py` | Generic historical type, existing validator |
| `src/workflow/case_input_preflight.py` | Original cadence/grid/time/missingness |
| `src/workflow/case_evidence_export.py` | Fresh case-bound evidence packaging |
| `src/workflow/space_weather_evidence.py` | Complete source-column order |
| `src/agent/case_evidence.py` | Shared saved-evidence adapter and geometry |
| `src/agent/scientific_evidence_tools.py` | Optional case interface/tools |
| `src/agent/reasoning_evidence.py` | Case-specific diagnostic parameters |
| `src/agent/scientific_review_agent.py` | Case safeguards/reassessment |
| `examples/run_scientific_case_agent.py` | Shared CLI alias |
| `examples/run_afghanistan_mvp_agent.py` | Compatible optional case arguments |
| `examples/scientific_case_workflow.py` | Explicit preflight/preparation commands |
| `examples/demonstrate_case_generalization.py` | Labeled synthetic integration |
| `examples/investigate_scientific_reasoning.py` | Source-variable order option |
| `tests/workflow/test_scientific_case.py` | Case/input contracts |
| `tests/workflow/test_historical_case.py` | Numerical leakage perturbation |
| `tests/agent/test_case_generalization.py` | Isolation, EPZ, CLI and reasoning |
| `tests/workflow/test_space_weather_evidence.py` | Actual toolkit order regression |
| `docs/e2e04_phase1_tohoku.md` | Implementation/readiness/commands |
| `docs/e2e_hitl_mvp.md` | Link to the extension |
| `README.md` | Cross-case implementation status |
