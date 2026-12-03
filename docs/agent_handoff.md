> Current closeout: [MVP-04 architecture and repository status](mvp04_closeout.md). Earlier sections below retain checkpoint history; final evidence/interpretation policy supersedes older language-rejection rules. Consumed launchers are not reusable.

# AI agent handoff — Afghanistan TEC research reproduction

**Status date:** 2026-10-28. Historical B+C real-data reproduction has passed; candidate-window and Modern Stage 2 integration remain outstanding.

## Mission and current decision

Preserve the reproduced Afghanistan Framework B+C using the researcher's **original saved 1999–2021 hourly historical TEC**, and develop a modest researcher-reviewed A/B+C-to-D candidate-window workflow. **Do not require the newly downloaded 23-year CODE GIM data.** The researcher has explicitly discontinued that download/reconstruction plan. Retain existing modern historical reconstruction code as an optional scientific utility; do not delete or retrofit it unless separately requested.

Existing independent framework implementations and Legacy comparison tests must remain intact. Modern 2022 Framework A and D examples already work; focus on integrating these inputs and outputs cleanly, not rewriting scientific computation.

## Verified results versus unfinished results

| Area | Observed verification | What remains |
|---|---|---|
| Framework A, 2022 Afghanistan | Modern CODE GIM reproduces 744 hourly anomalies: 37 positive, 610 normal, 97 negative. | Preserve implementation; daily evidence can inform candidate selection. |
| Framework A negative episode | 2022-05-28 through 2022-06-01 negative hours: **18, 16, 24, 20, 17** (95 of 120 hours). | Define a transparent, non-post-hoc candidate-selection rule before generalizing. |
| Historical USGS catalog | Fresh query: 922 initial events; analysis-window filter: 917; one daily max: 741. Compared to Legacy: 741 matching UTC dates and magnitudes; 4 coordinate differences. Framework B+C selector returns 74 M>=6.0 eligible events, same dates as Legacy; first 1999-03-04, last 2021-11-14. | Connected to original-TEC B+C. Preserve evidence of location, depth and event-time differences; same-day/magnitude matches do not prove identical event identity. |
| Historical B+C real-data reproduction | Original TEC + filtered USGS CSV actually reproduced **74 events; 34 pre-event cells (18 positive, 16 negative); Day -8 positive and Day -22 negative anchors; silhouette 0.31105623341145205**. Population probabilities: 0.09660942841243342 positive, 0.07822561411876938 negative. Full B has 83 nonzero mask cells and one overlap at Day +30 / 11 UTC; pre-event overlap is zero. | Preserve fixed configuration and Day -30..0 C selection. CLI: `python -m examples.reproduce_afghanistan_historical_bc --help`. No automatic window selection or scientific interpretation. |
| Modern historical GIM reconstruction | 1999-01-01 to 1999-01-07 test: 84 two-hour measurements -> 168 hourly samples, no NaNs; initial values 6.30, 6.30, 12.35, 18.40, 24.90, with Pandas `method="time"`, `limit_direction="both"`. | **No longer needed for this project's required B+C reproduction.** |
| Framework D, 2022 Afghanistan | Verified 20 daily modern NPZ files, 2022-05-13 through 2022-06-01; window 2022-05-28 00:00 to 2022-06-01 23:00 UTC, 15 reference days, k=3; 120 target hours; 5183 finite cells; positive peak 10% at (-22.5,-155), (-22.5,-150); negative peak 85% at (30,70). All six reported numerical checks PASS. | Full plot visual checked by researcher after correcting upside-down modern latitude, clipping, and adding coastline/borders. Preserve. End-to-end Stage 2 Modern path is not yet integrated. |
| Git | A recent checkpoint committed revised Modern spatial plot, summary, and examples, per researcher. | Re-run repository tests before accepting new agent changes. |

## Relevant repositories and files

- `wen237/ionospheric-tec-anomaly-framework` — main scientific repository, primary agent work.
- `wen237/earthquake-data-tools` — `usgs_downloader.py` and `earthquake_filter.py` created the verified earthquake CSV. **Do not reimplement retrieval/filtering here.**
- `wen237/gim-data-tools` — full-global GIM download/conversion; **not an active dependency for rebuilding 1999–2021 TEC in this project.** Previously downloaded 2022 daily NPZ can still be used for Framework A/D reproduction.

Principal scientific code:
- `src/workflow/earthquake_catalog_adapter.py` — read filtered USGS CSV as `event_dates`, `magnitudes`.
- `src/statistical_clustering/earthquake_samples.py`, `src/workflow/statistical_analysis_adapter.py`, `src/workflow/statistical_significance_adapter.py`, `src/workflow/clustering_adapter.py` — use, don't rewrite.
- `src/workflow/historical_input_adapter.py` — validates full 1999–2021 daily/hourly inputs. Original TEC was inspected: float64 NPY shape (201624,1), all finite, range 0.7–118.9. Flatten before the adapter; its (8401,24) output preserves all values with zero interpolation under the explicit Legacy UTC timeline.
- `examples/reproduce_afghanistan_historical_bc.py` — fixed-configuration original-TEC B+C CLI; explicit input paths, optional Legacy comparison, no-overwrite JSON report. Uses its own standalone summary type/version, not fake Framework A preparation objects.
- `src/workflow/modern_historical_reconstruction.py` — optional archival utility; do not make it the required path.
- `validation/statistical_clustering/` — verified Legacy comparisons, catalog config paths, real-data algorithms.
- `src/workflow/modern_spatial_input_adapter.py` — validated Modern Framework D scientific computation.
- `src/spatial_verification/spatial_plot.py`, `src/workflow/spatial_summary_export.py` — corrected orientation/presentation; inspect current `grid_orientation` argument and don't regress Modern's ascending-latitude convention.
- `src/workflow/stage2_cli.py` and `src/workflow/stage2_runner.py` — existing Legacy-oriented explicit Stage 2 interface; any Modern extension must be opt-in, not break Legacy.
- `src/workflow/preparation_manifest.py`, `src/workflow/clustering_summary.py` — existing metadata contracts; reuse.

User-held reference paths (might not exist in an agent's runtime):
```text
<LOCAL_RESEARCH_ROOT>/GIMTEC_interpolation_py\Afghanistan19990101_20211231\tec33.092_69.514.npy
<LOCAL_RESEARCH_ROOT>/GIMTEC_interpolation_py\Afghanistan19990101_20211231\eqlist.npy
<LOCAL_REPOSITORIES>\earthquake-data-tools\afghanistan_usgs_filtered.csv
<LOCAL_REPOSITORIES>\gim-data-tools\processed\
```
Do not hard-code local paths in production code. Use CLI arguments/environment configuration. Request user-provided original files when they are not mounted; do not fabricate or infer their content from outputs.

## Remaining work, ordered by dependency

### 1. Historical B+C: reproduced, preserve and review

Checkpoint 2 used the five production adapters and compared with the actual
Legacy algorithms. Checkpoint 3 executed the new example CLI with the original
inputs and reproduced the same results. Optional Legacy comparison in the CLI
runs the production adapters for both catalogs; it does not import Legacy
scientific implementations. All compared production-path values matched after
UTC-date alignment, including delta TEC, z scores, masks and clustering.

Verified input SHA-256 values (rechecked before execution and unchanged after):

```text
tec33.092_69.514.npy  4c642cb80462e6c486f4aa10b3a3584a56e1ce75c3d040863448ef92a48f8f3e
eqlist.npy           07740b07d2220b95bb35fa0d98c923126822b104cdc7b0204681724dd484c136
filtered USGS CSV    c7889630a778026bfa2dd4d4d4bef9d94580ab9ea40076c1c5f7db8b5cacd47b
```

Run the example with `--tec`, `--catalog`, optional `--legacy-eqlist`, and
`--output-dir` (see README). The generated `afghanistan_historical_bc_summary.json`
is local-only under ignored `outputs/`; reruns reject existing output unless
`--overwrite` is explicitly supplied. Reference mismatches remain visible in
the JSON instead of changing parameters or rejecting a completed calculation.

The assigned UTC hourly timeline is 1999-01-01 00:00 through 2021-12-31 23:00.
NPY has no embedded timestamps or original interpolation flags; zero adapter
interpolation does not imply that historical GIM was observed hourly. Current
environment: Python 3.10.6, NumPy 2.2.6, SciPy 1.15.3, scikit-learn 1.7.2,
K-means `n_init='auto'`, `init='k-means++'`, k=2, random state 42.

Historical test records: Checkpoint 2 had 184 focused passed and 548 full-suite
passed. Initial Checkpoint 3:
122 focused passed (including 20 new synthetic CLI cases); 568 full-suite
passed in 71.29s using `.venv` and `python -B -m pytest tests -q -p no:cacheprovider`.

**Final Checkpoint 3 verification, after the atomic-output follow-up:**
28 CLI tests passed in 39.05s; 576 full-suite tests passed with 1 warning in
73.47s. Commands: `.venv` Python with `-B -m pytest
tests/workflow/test_reproduce_afghanistan_historical_bc.py -q -p no:cacheprovider`
and `-B -m pytest tests -q -p no:cacheprovider`.
The full suite has one expected warning from the simulated Stage 2 cleanup-failure
test. Two real-data CLI executions in separate output directories produced
byte-identical summaries; reference and optional Legacy comparisons both pass.
Continuous centroid
coordinates differ from fixed decimal references by at most 1.7763568394002505e-15;
rounded anchors and silhouette match. Researcher review and approval to commit
Checkpoint 3 remain required. Candidate-window and Stage 2 work are separate.

### 2. Candidate-window report, then researcher sign-off

1. Read Framework A's hourly anomaly classifications. For the verified five-day period, the negative counts are 18/16/24/20/17; do not assume this exact interval is a universally applicable threshold or model.
2. Once B+C is produced, supply polarities, significant relative-day/hour cells, and clustering anchors as *evidence*, not unquestioned dates. Report candidate start/end UTC, reason, TEC coverage, and scientific limitations.
3. Propose an explicit, configurable window-selection policy; test ambiguous or multiple candidates. **Do not automatically label anomalies as seismic precursors.**
4. Keep Stage 2's explicit researcher confirmation before running or claiming spatial verification.

**Accept if:** given same synthetic/frozen input, candidate list is deterministic and explanation/UTC bounds are reproducible; researcher can override selection.

### 3. Modern Stage 2 integration

Existing `stage2_cli` primarily goes through Legacy `spatial_adapter`. Add an **explicit Modern opt-in** for GIM NPZ file/dataset paths that preserves the existing CLI contract and scientific computation. Reuse corrected plots and summaries, retain complete original output metadata and no-overwrite protections. Do not silently change Legacy behavior.

**Accept if:** Modern Afghanistan case reproduces 120h/71x73/10%/85%/peak coordinates, Modern plotted/JSON latitudes agree, and old Legacy Stage 2 and regression tests still pass.

### 4. Testing, documentation, and delivery

- Run `python -m pytest tests -q` when dependencies are available and record the actual count/results.
- Prefer small cohesive commits, new branch + PR where applicable, explicit output paths and no secrets/data checked in.
- Update README status to distinguish tested historical B+C algorithms from actual newly executed original-data case validation. Document `cartopy` as an optional plotting dependency, not a universal numerical dependency.
- Provide researcher a short audit: changes, commands, observed metrics, test logs, blocked inputs, scientific decisions requiring approval.
- Do **not** create a `SKILL.md` claiming scientific automation is complete before these tests; optional skill can be a later deliverable.

## Non-goals

### E2E-04 Post-Spatial Live Assessment Recovery Review, 2026-11-24

The authorized single Post-Spatial live attempt has been consumed. Preserve
`live_post_spatial_01` as `rejected_assessment` /
`uncorrectable_assessment_failure`; no subsequent live run is authorized.
Offline diagnosis finds the original Fact-ID submission structurally valid:
the host appended scalar-token citations to seven explicit references, producing
sixteen against its internal twelve-reference cap. Explicit references now stay
separate from the strictly checked token audit; framework checks still use both.
Exact bounded structural diagnostics and narrow negation guidance/tests are in
place. All submitted Fact IDs/values were published and valid, but the unchanged
original still fails four numerical narrative bindings. Scientific review also
flags missing-occurrence/grid-position confusion, EPZ-mask scope and omitted
cluster/timing detail; no scientific text was silently rewritten or accepted.
See [the recovery report](e2e04_post_spatial_assessment_recovery.md) and the existing
`outputs/e2e04_post_spatial_recovery_20261123/` diagnostics. Final focused tests:
245 passed. Completed full offline suite: 2361 passed, 2 skipped, one expected
cleanup warning, exit 0. All 746 prior output files are byte-identical; saved
Afghanistan legacy and Tohoku Fact-ID compatibility reviews pass. No API call,
framework execution or retry occurred. Another paid run is unnecessary for
reviewing the saved evidence. Stop at Post-Spatial Live Assessment Recovery Review;
further scientific acceptance remains with the researcher.

### Phase 5 saved spatial verification and Post-Spatial evidence, 2026-11-23

The researcher executed the approved March 1-10 experiment. Separate offline
verification confirms positive 103/120 at (42.5,145), nearest epicentral-grid
91/120 positive and zero negative at (37.5,140), and negative 56/120 at (-85,-60).
The original six run artifacts are preserved. Actual source missingness remains
documented; native cadence, denominator, geometry and coordinates verify.
See [the verification report](e2e04_phase5_spatial_verification.md) and
`outputs/e2e04_phase5_verification_20261123/agent_evidence_v2/` for the pinned
single-experiment Post-Spatial bundle, source lineage and Fact-ID contract check.
Native regional/EPZ sums are grid-observation occurrences at two-hour cadence;
the hourly Afghanistan field format remains unchanged. The earlier draft
bundle is retained with a supersession note and must not be used for assessment.
No second experiment is fabricated. The approved legacy radius is descriptive;
membership alone does not validate earthquake association or a physical boundary.
Real A/B+C/D were not recomputed, and no paid evaluation is authorized. Stop at
Phase 5 Spatial Verification & Post-Spatial Evidence Review; final scientific
acceptance remains with the researcher.
Final offline validation: 166 focused tests passed; full suite 2350 passed,
2 skipped, one expected cleanup warning, exit 0. All 661 prior output artifacts
are byte-identical; the approved single-experiment bundle uses the final v2 root.

### E2E-04 Phase 5 spatial preparation, 2026-11-23

The researcher now formally selects only Tohoku's positive March 1-10 window
(240 inclusive hour slots, 120 native two-hour epochs); February experiments
remain excluded. D k=1.5 and the legacy magnitude-radius relation for Mw9.1 are
approved for researcher-controlled reproduction, with descriptive EPZ limits.
See [the execution handoff](e2e04_phase5_spatial_handoff.md) and
`outputs/e2e04_phase5_20261123/preparation_v1/`. Preparation validates 25 original
files (February 14-March 10), 180 reference and 120 target observations. It does
not execute a detector. Only the researcher may run the reviewed single-use
PowerShell launch; retain failures and do not retry automatically. Post-Spatial
evidence/assessment remain pending real output verification; no paid call is
authorized. Earlier preparation-only restrictions below describe historical
stages and do not undo this explicit researcher selection. Afghanistan's case
and all accepted evidence remain unchanged.
Final validation: 116 focused tests passed; the full offline suite passed with
2312 passed, 2 skipped, one expected cleanup warning and exit 0. All 639 prior
output files match the baseline. The reviewed launch and execution plan hashes
are recorded in the Phase 5 report; the real destination remains fresh.

### E2E-04 reconciliation integration, 2026-11-23

The researcher subsequently confirmed Tohoku C `n_init=10` and D `k=1.5`.
Shared initialization and read-only preview/page/proposal interfaces now support
the corrected evidence without changing Afghanistan's settings. See
[the integration report](e2e04_reconciled_scientific_integration.md) and fresh
`outputs/e2e04_reconciled_integration_20261123/pre_spatial_v2/` manifest/binding.
All 32 archived memberships match; anchors are positive Day -3 and negative
Day -17. The deterministic positive preview is March 1-10 (240 UTC hour slots,
120 native observations); February 22's negative anchor fails opposite polarity.
March 11 remains outside coverage. The future Run 02 preparation has no live-run
authorization. Stop at Scientific Integration Review; no D or Phase 5 progression.
Original handoff constraints below continue to govern Afghanistan; the confirmed
Tohoku case overrides are explicit and do not change global defaults.

### E2E-04 Live Run 02 recovery review, 2026-11-23

The researcher has now executed Run 02; its one-run authorization is consumed.
The original five artifacts remain `rejected_assessment`. Offline recovery finds
66 citations with 12 invalid pointers; correcting only those pointers leaves
four language/format validation locations. No Live Run 03 is authorized or needed
to inspect the saved scientific content. See
[the recovery report](e2e04_run02_assessment_recovery.md) and fresh
`outputs/e2e04_run02_assessment_recovery_20261123/` diagnostics. Do not relabel
the live attempt as successful, edit its scientific text, execute D, or infer
approval of either proposed experiment. The March candidate can be considered
independently of the exploratory February comparison by the researcher.

### Citation Reliability Integration Review, 2026-11-23

The subsequent researcher-approved offline refactor uses deterministic Fact IDs
for live submissions; Python owns exact pointers, values and numerical narrative
bindings. Legacy saved citations remain readable. The three Run 02 wording
false positives are narrowly repaired; original live outcomes remain rejected.
An explicitly human-amended Fact-ID example passes using only the original
R1-R8 evidence, with the same 24 values and full 240-hour parent. See
[the integration report](citation_reliability_integration.md) and
`outputs/citation_reliability_integration_20261123/verified_final/`.
No paid evaluation or real framework execution is authorized by this work.
Future live use needs fresh reviewed preparation for the current source/schema;
do not reuse consumed Run 02 authorization or overwrite earlier preparations.
Final offline validation: 239 focused tests passed; the full suite completed
with 2299 passed, 2 skipped and one expected cleanup-warning (exit 0). The
interrupted handoff reused the completed XML/log after checking source pins.
All 571 prior output files and both case configurations match the baseline;
see the integration output's preservation receipt and exact nine-path inventory.
No further paid run is scientifically necessary to review the saved assessment.
Progress toward Phase 5 still requires researcher window selection and separate
authorization for spatial execution; this integration performs neither.

- No new 1999–2021 GIM download requirement; no 23-year reconstruction campaign.
- No relabeling, smoothing, inventing, or silently replacing original historical TEC.
- No change of quartile threshold k=3, z critical 1.96, 15-day reference, 30-day event observation, or k-means n_clusters=2 unless the researcher explicitly approves a documented experiment.
- No autonomous earthquake-causality determination.
- No changing Modern grids to legacy latitude ordering to fix presentation bugs.

### Scientific Semantic Integrity & Polarity-Aligned Astra Readiness Review, 2026-11-25

Runs 01-04 remain unchanged; Run 04 is still flagged_abstention. Shared optional
polarity-aligned evidence and typed observational roles now detect its swapped
spatial peaks and cross-cluster/member-quantity error. Two genuine numerical
binding failures remain; two narrowly demonstrated language false positives are
corrected. Opposite maps remain same-window diagnostics, never new approved windows.
The explicit astra-high profile requires gpt-6-astra, Fact IDs, polarity alignment
and one submission; reasoning high/32768 tokens/180 seconds with bounded history.
No live API call or real framework execution occurred. See
[the scientific integrity report](scientific_semantic_integrity.md) and
outputs/scientific_semantic_integrity_20261125/. Final focused: 42 passed; full:
2398 passed, 2 skipped, exit 0. All 894 prior output files
are byte-identical. A future live evaluation needs separate model/budget/sharing
authorization and a fresh pinned manual launcher. Stop at this offline review.

### Astra Run 02 offline validator and scientific review, 2026-11-25

The original Astra Run 02 remains flagged_abstention / flagged_first_submission.
Two narrow language false positives (qualified negation and observational index
behavior) are corrected without changing its submission. Exact offline replay now
passes all Assessment Validator checks. 124 focused + 31 language/adapter + 119
evidence regressions pass (274 executed). No API/framework call or new live prep.
See [the review](astra_run02_offline_assessment_review.md) and
outputs/astra_run02_offline_review_20261125/. Published criteria are available in
the preserved local author manuscript, though not fully supplied in the model's
bounded views; researcher crosswalk/application review can use existing material.
A further paid run is unnecessary to recover this assessment. Original uncertainty
and request_external_evidence recommendation remain unchanged, pending human review.

### MVP-04 Reviewable Assessment & HITL, 2026-11-25

Opt-in --reviewable-assessment preserves raw drafts before validation and separates
engineering revision, scientific Human Review and integrity failures. Researcher
clarified five revisions AFTER the original draft (six maximum), with progress-aware
early stopping and unchanged model/retrieval/one-final-submission limits. Valid drafts
are finalized unchanged by Python for Human Review, never scientific approval.
See [the architectural decision](mvp04_reviewable_assessment.md). Final focused and
relevant regressions: 257 passed. All prior scientific/live artifacts are unchanged.
No API call, real framework run or publication. GitHub milestone tooling is unavailable;
copy-ready UI fallback is documented, not a substitute issue. Development pauses at
MVP-04 ? Reviewable Assessment & HITL Offline Complete.

### MVP-04 evidence-to-assessment transition, 2026-12-02

The original Dec 2 live run remains invalid_evidence, with zero drafts. The controller
previously advertised evidence tools after eight retrievals while refusing them at
dispatch. Draft-only advertisement, explicit phase instructions and a reserved initial
Draft request now align both gates. Known late read-only calls are workflow-control
failures; scientific execution remains authorization-blocked. Total requests stay ten,
retrievals eight, configurable revisions five (capacity remains bounded by total turns).
195 focused/relevant tests pass, including preserved-trace Draft/revision demonstrations.
See [the transition review](mvp04_phase_transition.md). No API, framework run, new live
preparation, publication or milestone. Stop at the offline transition review.

### MVP-04 scientific-language triage, 2026-12-02

Run 02's original Draft and invalid_evidence outcome remain unchanged. The single
establish-disturbed-conditions/same-day-overlap flag is observational wording,
not established causality. Opt-in Reviewable validation now preserves that text
with an explicit Human Review issue; proof/mechanism/prediction and evidence/role
failures remain blocked. A singular establish regex gap in hypothesis handling
was hardened. Exact offline Draft replay reaches ready_for_human_review without
revision or scientific approval. 262 relevant tests pass. See
[the triage review](mvp04_scientific_language_triage.md). No API/framework run,
new live preparation or publication. Stop at the offline language review.

### MVP-04 Final responsibility boundary, 2026-12-02

The researcher's final decision supersedes earlier language-rejection policies:
hard evidence and deterministic scientific consistency, soft interpretation review,
human scientific authority. Strong causal/predictive wording alone is advisory;
numbers, inspected citations, polarity/cluster/scope roles, approved windows,
false framework-check claims and execution restrictions remain hard checks.
No wording-only revision is required. Original drafts and human-readable reports
separate evidence validation from unverified interpretation and human acceptance.
Human scientific approval and execution eligibility remain false.

Exact MVP Run 02 replay reaches ready_for_human_review with identical raw draft;
original invalid_evidence remains unchanged. Astra Run 02 passes offline;
Luna Run 04 retains four semantic and two numerical failures. MVP Run 01 has no
draft to recover; its original ninth retrieval remains disallowed by the controller.
353 focused, 42 final lifecycle and 372 relevant regression checks pass, with
overlap between batches. An interrupted broad EPZ sweep is not a full-suite pass.
See [the final architectural decision](mvp04_final_validation_architecture.md),
outputs/mvp04_final_20261202/ and its preservation receipt. A fresh hash-pinned
manual launcher uses existing Astra-high/10 requests/8 retrievals/5 revision ceiling,
one host finalization and zero SDK retries. No API or real Framework was executed.
Stop at Evidence-Validated, Human-Governed Assessment Ready for Live Verification.

### Assessment timeout recovery, 2026-12-03

The final live evaluation timed out at request nine after eight successful views;
its original abstained_no_assessment/model_adapter_error outcome is unchanged.
No timeout subtype or reasoning-latency cause can be established from saved logs.
Explicit no-draft recovery restores the exact views/catalogs into a new Draft-only
request, not a server-side resume or engineering revision. The fresh manual launcher
allows two new requests, zero retrievals, 600-second Astra timeout, zero SDK retries
and one final assessment. 73 focused and 40 adapter checks passed; all 1,180 previous
output files are unchanged. See [the recovery review](mvp04_assessment_timeout_recovery.md).
No live API or real framework was executed. Stop at researcher recovery review.


### MVP-04 repository closeout, 2026-12-03

The current architecture and historical/live evidence distinctions are summarized in
[mvp04_closeout.md](mvp04_closeout.md). The researcher-executed separate timeout
recovery produced one valid Draft for Human Review; scientific approval stays false.
Closeout checks: 113 focused, 49 submission regressions, and a clean publication-copy
broader suite with 2377 passed / 17 skipped / one intentional cleanup warning. The
EPZ module was excluded after an interrupted unfiltered sweep; no full-suite claim.
All 1198 prior output files are unchanged. No API/scientific execution occurred.
Source/test/config commit df28790 and the documentation closeout are proposed on
agent/mvp04-closeout targeting main. Main already contains merged PRs #1-#6.
Outputs, original data, credentials and raw model traces remain excluded. Stop for
researcher PR review; no merge, tag, release or milestone closure is authorized here.
