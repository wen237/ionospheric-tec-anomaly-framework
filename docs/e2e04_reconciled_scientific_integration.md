> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 scientific reconciliation integration

2026-11-23. Scientific Integration Review. The offline implementation and real
B+C reproduction are complete. All new evidence is under
`outputs/e2e04_reconciled_integration_20261123/`. Live Run 02 and Phase 5 remain
unexecuted; no real Framework D was run.

The researcher has confirmed original Tohoku `n_init=10`, resolving that choice
from the read-only reconciliation. The paper-era scikit-learn version remains
unknown. No date adjustment or prescribed membership was added to the algorithm.

## Scientific reproduction

| Quantity | Preserved Phase 3 | Reconciled evidence |
|---|---|---|
| Initialization in this runtime | implicit `auto`, one start | explicit `n_init=10` |
| Positive raw centroid day; rounded day | -3.368421052631577; -3 | -2.6842105263157867; -3 |
| Negative raw centroid day; rounded day | -16.076923076923077; -16 | -17.076923076923077; -17 |
| Positive cluster | 18 positive, 1 negative | 19 positive, 0 negative |
| Negative cluster | 2 positive, 11 negative | 1 positive, 12 negative |
| Silhouette | 0.5294141402946043 | 0.5364082108391529 |
| Inertia | 54.95818020058296 | 53.98923962678412 |
| Archived figure memberships | two assignments differ | all 32 match |

Numeric IDs changed meaning: new negative ID 0 and positive ID 1. Scientific
identity uses polarity, derived anchor, case and pinned evidence version. The
reassigned points are positive Day -1/hour 14 and negative Day -14/hour 3.
This is a changed partition, not a UTC conversion or rounding correction.

Two clusters, seed 42, circular-hour features and StandardScaler are unchanged.
Raw circular-hour centers are 12.623814083851784 and 3.606347009626067 for the
negative and positive clusters; the existing decoder presents hours 13 and 4.
Rounded anchors map to February 22 and March 8 UTC. Runtime: Python 3.10.6,
NumPy 2.2.6, SciPy 1.15.3, scikit-learn 1.7.2, `k-means++`, `lloyd`, ten starts.
These versions describe this reproduction, not the historical installation.

The comparison receipt records every membership, old/new centers and the
independently pinned archived figure. The original TEC/catalog identities,
eligible events, population, subset counts and full/pre-event significance masks
match Phase 3 exactly: **60 events, 70 full-window cells, 32 pre-event cells**.
The population denominator remains 104832; 2011 evaluation data are excluded.
Reference 15 days, k=1.5 and B z=1.96 remain unchanged.

Original sources remain in
`<LOCAL_RESEARCH_ROOT>/GIMTEC_interpolation_py/Japan19990101_20101231/`:

- `tec38.3_142.37.npy`: SHA-256 `1282d546dc65b4fecefd1f81e467d98ea99a0bf155fe58d76bf886f143ff8c58`.
- `eqlist.npy`: SHA-256 `ec2832e4791ab80ab5510cd6751471e75d20f6a68167057e8e06d6528d7c7804`.

The supplied catalog filters and declared hourly timeline are preserved. No
interpolation was introduced; original upstream interpolation details remain
unknown. Original research scripts were read only. A/weather snapshots were
reused byte for byte. A remains native two-hourly, 180 reference and 360 target
epochs, with validated trailing next-day midnights excluded. Tohoku D's unused
configuration now uses k=1.5/reference 15/native two-hourly/no interpolation.
Afghanistan's configuration is unchanged.

## Deterministic previews

The new shared preview function evaluates all anchors through the existing
`anchor_based_daily_expansion_v1` calculation, independently of researcher
selection. The previous selection-gated planner retains its existing behavior.
An additive manifest `previews` role is independently pinned; the reader rebuilds
and compares it with the saved A/B+C evidence before exposing it.

| Corrected anchor | Preview | Saved observations |
|---|---|---|
| Positive Day -3, March 8 | March 1 00:00 through March 10 23:00 UTC | 240 inclusive hour slots, 120 native observations: 91 positive, 0 negative, 29 normal |
| Negative Day -17, February 22 | No candidate: `invalid_anchor:opposite_polarity_only` | 1 positive, 0 negative, 11 normal; complete native day |

Every included positive day meets the original polarity and quality rules.
February 28 stops backward expansion. March 11 is outside accepted evidence,
so forward expansion stops with **boundary uncertainty**. The end date is a
coverage limit, not proof the anomaly ended then.

The paper's March 1-10 reference and negative-anchor inconsistency are explicit
case metadata. February 23-25 remains a superseded one-start diagnostic. Live
Run 01's February 20-26 and March 4-10 windows remain historical exploratory
proposals. Neither is promoted into the new deterministic candidates.

Tools, context, assessments, proposals and run records distinguish
`published_reference`, `rule_based_candidate`, `agent_exploratory_proposal` and
`researcher_approved_selection`. For bundles declaring validated previews, the
Agent must inspect them before follow-up proposals. Host annotations identify
whether a proposed window matches a paper reference or deterministic candidate.
Matching is not approval. Tohoku selected IDs and spatial windows remain empty.
Exact numerical/citation and unsupported D/EPZ, causality and prediction checks
are retained.

## Complete parent retrieval

The additive case-generic `inspect_temporal_window_page` retains the full parent
UTC interval, bounded to 744 inclusive hours, and returns at most 84 native rows
per page. Arguments are exact start/end UTC and zero-based `page_index`. Parent
counts, daily polarity decisions, quality, native alignment, source pin,
case/configuration identity and digest accompany each page. The existing
168-hour interval tool remains unchanged.

March 1-10 uses pages of **84 and 36 observations**. Submission validation
rebuilds receipts from pinned saved evidence and checks all pages, exact UTC
coverage, no gaps/duplicate epochs and consistent source/case metadata. Partial
pages cannot establish complete-parent inspection. A proposal must cite every
page and reuse a checked scalar evidence reference. Parent counts are at
`/data/parent/counts`. The single-window `spatial_window_investigation` type
supports this candidate without requiring an invented comparison window.

The deterministic offline adapter used eight retrievals and nine simulated
turns: A summary, B+C context, previews, weather summary, two parent pages and
two local weather intervals. One submission passed without flags. Largest
response: 12760 bytes; peak history: 87233 bytes, within unchanged 24576/131072
limits. This tests integrated interfaces, not live reasoning. Weather endpoint
reads cannot exclude disturbances across the whole parent interval.

## Artifacts and commands

Under `outputs/e2e04_reconciled_integration_20261123/`:

| Path | Content |
|---|---|
| `historical_bc_summary_v2.json` | Fresh B+C with explicit initialization and labels |
| `clustering_reproduction_validation.json`, `raw_centroid_provenance.json` | Old/new comparison, source pins, scaler and unrounded centers |
| `pre_spatial_v2/` | Normal case manifest, independent binding, pinned previews, A/B+C/weather and readiness |
| `parent_240h_validation_final.json` | Complete parent, page coverage and budget receipt |
| `offline_interface_run_final/` | Five standard artifacts from the scripted offline adapter, matching the final Agent source pins |
| `run02_preparation_final/` | Request, question, inventory, bindings and future command; no `live_run_02` directory created |
| `baseline.json`, `preservation_check.json` | Previous artifacts/originals before-after hashes and changed-file inventory |
| `focused_tests.xml`, `full_offline_tests.xml`, `full_offline_tests.log` | Executed offline regressions |
| `execution_commands.json`, `final_execution_receipt.json`, `verify_integration.py` | Exact commands, final source pins and offline comparison/adapter recipe |

Reproduce B+C through `python -B -m examples.scientific_case_workflow historical-bc`
with the two original inputs, `--case tohoku_2011`, fresh `--output`,
`--strategy pre_event_only`, documented `--rationale`,
`--researcher-reviewed-settings --accept-declared-utc-timeline`. Assemble saved
A/weather and the new B+C using `assemble-pre-spatial` and fresh output paths.
Do not overwrite existing evidence when reproducing this run.

## Changed-file inventory

| Paths | Change |
|---|---|
| `config/cases/tohoku_2011.json` | Confirmed initialization, D threshold and published metadata |
| `src/statistical_clustering/{kmeans_clustering,pipeline,reproducibility}.py`; `src/workflow/clustering_adapter.py` | Optional explicit initialization, preserving omitted legacy behavior |
| `src/workflow/{scientific_case,historical_case,planning_evidence}.py` | Case/summary validation, memberships, runtime provenance and narrow floating-point centroid-bound tolerance |
| `src/workflow/{window_planning,case_evidence_export}.py`; `examples/scientific_case_workflow.py` | Independent previews and normal saved-evidence assembly |
| `src/agent/{case_evidence,scientific_evidence_tools,temporal_window_pages}.py` | Pinned previews, roles and bounded parent inspection |
| `src/agent/{follow_up_experiments,scientific_review_agent}.py` | Complete-parent proposal checks, single-window type, role annotations and guidance |
| `src/workflow/window_sensitivity.py`; `src/agent/reasoning_evidence.py` | Saved diagnostics record/check case-specific D parameters; legacy defaults retained; no D execution |
| `examples/prepare_pre_spatial_evaluation.py` | Updated guidance and explicit fresh future run label |
| `tests/agent/test_reconciled_scientific_integration.py`; `tests/workflow/test_case_kmeans_initialization.py` | New synthetic integration/security regressions |
| `tests/workflow/{test_scientific_case,test_historical_case}.py` | Confirmed configuration and membership checks |
| This report; `docs/agent_handoff.md` | Scientific result and next researcher decision |

## Scientific Integration Review

Focused regression: **215 passed**. Full offline suite: **2253 passed, 2 skipped,
1 warning**, exit 0, 984.30 seconds. Skips: Windows account lacks symlink creation
privilege, and the optional sibling weather-toolkit/requests dependency is
unavailable. The warning comes from the deliberate Stage 2 simulated-cleanup
failure test. There were no failed or errored tests. Afghanistan settings,
120/144-hour comparisons, native-cadence and Agent safety/citation regressions
remain covered by the full suite.

The final preservation receipt checks all **487 prior output artifacts**,
**16 original research files** and **48 original scientific inputs**, including
all five failed Live Run 01 artifacts. Afghanistan's configuration remains byte
identical. Current changes are limited to the 25 paths inventoried against the
task's initial workspace snapshot. No accepted artifact was replaced.

The corrected evidence and shared interfaces are **ready for a separately
authorized Phase 4 Live Run 02**. The final offline adapter's source pins match
the current Agent files, and the prepared `live_run_02` directory does not exist.

Future live evaluation requires separate model/budget/evidence-sharing
authorization for Run 02. Experiment selection remains a researcher decision.
No new approval is needed for the already confirmed initialization or threshold.
Unknown historical library/interpolation details and the March 11 coverage limit
remain explicit scientific limitations. Spatial/EPZ methodology and execution
require separate review if the researcher later advances to D.

No paid API, live LLM, real Framework D, protected-execution change, Git
publication or automatic live retry was performed. Offline debugging submissions
are retained separately and are not live attempts or researcher selections.
