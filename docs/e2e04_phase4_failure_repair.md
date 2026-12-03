> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Phase 4: offline Live 01 failure analysis and policy repair

2026-11-22, Asia/Taipei. **Scientific and Security Review only.** No API request,
automatic retry, real scientific recomputation, Framework D execution, Phase 5
work or Git publication was performed. The five original Live 01 artifacts and
the reviewed preparation remain unchanged. A separately saved, researcher-authored
offline correction passes exact validation; it does not change the live rejection
or approve the proposed scientific experiments.

## Exact replay of the original rejection

Original run:
`outputs/e2e04_phase4_20261122/preparation_v2/live_run_01/`.
The run records nine model turns, eight retrievals and one Turn 9 submission,
with status `rejected_assessment` / `rejected_first_submission`. Its recorded
usage is 91894 input tokens, 2824 output tokens, 94718 total tokens; these are
preserved prior-run usage values, not new calls or a billing estimate.

Before changing the validator, replaying the exact original argument string
against its original R1-R8 results reproduced **all five issues, in order**, in
the four reported flag categories. The original 24 scalar observed facts all
match their cited values. Failure was not an alteration of the TEC calculations.

| Original issue location | Rule and exact cause | Repair |
|---|---|---|
| `/alternative_explanations/1/evidence/0` | `invalid_evidence_reference`: R2 `/data/analysis/daily_observations` does not exist. | Guidance names the actual R2 `/data/daily_observations`; strict resolution is unchanged. |
| `/alternative_explanations/1/evidence/1` | `invalid_evidence_reference`: R3 `/data/reference_selection/original_observation_quality` does not exist. | Guidance names R3 `/data/original_observation_quality`; no pointer aliases or automatic rebasing. |
| `/follow_up_experiments/0/supporting_evidence` | `proposal_without_checked_observations`: all support references resolve, but none exactly matches an equality-checked observed fact. | Require the model to reuse a checked `(result_id, pointer)` pair in proposal support; demonstrate exact R7/R8 scalar counts. |
| `/follow_up_experiments/0/evaluation_criteria/2` | `unreviewed_epz_interpretation`: the old rule matched the words `EPZ membership` without recognizing the prohibition `Do not infer`. | Narrow directive scope now accepts this negative limitation while retaining rejection of unsupported affirmative membership/containment. |
| `/scientific_inferences/2/text` | `unchecked_numerical_narrative`: the digit in `daily/3-hour` is an unchecked quantitative statement. `F10.7` is an explicit index-name exception, not the cause. | Move the exact cadence value to a cited observed fact and keep interpretation prose qualitative. |

The original EPZ sentence is preserved verbatim in the passing offline example:

> Do not infer EPZ membership, causal attribution or predictive skill from a spatial result alone.

The new scope rule does not whitelist a sentence merely because it contains
`not`. A later affirmative clause, an unsupported containment statement, ambiguous
`not only` wording or double negation remains rejected. Legacy and case-bound
interfaces share the same unavailable-EPZ boundary, including Afghanistan and Tohoku.

## What counts as checked proposal support

The model genuinely inspected both native intervals. These are the **original
model-proposed, unapproved windows**, not new selections made in this review:

| Result | Requested inclusive UTC bounds | Positive | Negative | Normal | Native observations |
|---|---|---:|---:|---:|---:|
| R7 | 2011-02-20 00:00 through 2011-02-26 23:00 | 6 | 17 | 61 | 84 |
| R8 | 2011-03-04 00:00 through 2011-03-10 23:00 | 61 | 0 | 23 | 84 |

Both intervals have 168 inclusive UTC hour slots and 167 elapsed hours. Their last
native epochs are respectively February 26 22:00 and March 10 22:00 UTC. The
existing `within_requested_interval` policy retains the requested end at 23:00;
it does not create an interpolated epoch. Neither interval is a D result.

The original support was R7/R8 `/data/counts` and `/data/native_alignment`.
Those pointers are valid. However, the original observed-fact set contains only
R2, R3 and R5 references. The proposal validator requires at least one of its
supporting references to be the **same result ID and exact pointer** as a fact
whose value was equality-checked. Parent and child pointers are distinct.

Observation-row citations are **not mandatory**. Exact scalar counts from a
genuinely inspected saved interval are valid observations. A complete, exactly
reproduced count object can also satisfy the contract; this existing behavior is
tested and retained. Scalar leaves are recommended because they are simpler to
copy faithfully. Inspected bounds/native metadata and supporting result IDs are
still required for both spatial-comparison windows. An uninspected interval,
unsupported value, wrong JSON type or incorrect source remains rejected.

The manual offline example changes the parent count support to:

```json
[
  {"result_id":"R7","pointer":"/data/counts/negative","value_json":"17"},
  {"result_id":"R8","pointer":"/data/counts/positive","value_json":"61"}
]
```

These entries are observed facts; the proposal reuses their exact reference pairs
without the `value_json` field and retains both native-alignment references.
The example also cites R5 `/data/resolution/kp/native_resolution_hours` with exact
integer value `3`. It removes the redundant first historical significant-cell
day/hour/polarity triplet, preserving the existing **24-fact cap**. No value was
rounded, fabricated or inferred from a summary of another interval.

The numerical prose becomes qualitative native-versus-export cadence language;
it does not evade validation by spelling out a quantitative assertion. The
original window bounds, EPZ limitation and unresolved local-weather gap remain.

## Researcher-confirmed scientific assessment policy

The shared guidance distinguishes the following levels:

| Level | Contract |
|---|---|
| Evidence validity | Exact numerical values/types, UTC values, source identity, JSON Pointers and genuinely inspected observation support. |
| Framework consistency | Evaluate conclusions against the actual A/B/C/D outputs and documented published criteria. Snapshot validity or EPZ geometry alone is insufficient. |
| Scientific interpretation | Permit supported framework conclusions, candidate anomalies, potential precursor signatures, possible seismo-ionospheric associations and possible geomagnetic interactions. Unique physical causality need not be independently proved. |

Pre-Spatial A+B+C evidence may support statistically supported pre-earthquake TEC
anomaly candidates warranting spatial verification. Framework D is not required
for that candidate conclusion. Claims that unexecuted spatial verification passed
remain rejected.

Post-Spatial evidence can support affirmative identification of a PEIA **according
to the published framework** when its actual A+B+C+D and required spatial/EPZ
criteria are satisfied. The host checks explicit identification claims for
Post-Spatial mode, validated saved spatial/EPZ availability, methodology scope,
and cited inspected temporal, historical/clustering, spatial and EPZ evidence.
A directly cited false pass/criteria check cannot be asserted satisfied.
These checks do not invent a new JSTARS criterion, derive one from geometry, or
claim that a language matcher verifies every scientific inference. Adequacy of
the cited criteria and semantic interpretation remains a researcher review task.

Tests explicitly permit operational identification with unresolved physical
boundary/mechanism validation. They reject unsupported unique-causality claims,
unqualified precursor assertions, unsupported prediction claims, incorrect facts,
invalid citations and fabricated completion of unexecuted analyses. The terms
`PEIA`, `potential seismic precursor signature` and `possible seismo-ionospheric
association` are not blanket rejection keywords. No scientific algorithm, source
grid, polarity, threshold, published reference or execution permission was changed.

## Retrieval planning within the same budget

Live 01 used R1 inventory, R2 temporal summary, R3 historical context, R4 candidate
context, R5 weather summary, R6 case configuration, then R7/R8 temporal intervals.
There was no `inspect_space_weather_interval` call. Its own uncertainty about
local weather overlap is therefore retained; summary extrema cannot supply the
missing local numerical observations.

Updated shared and preparation guidance recommends reserving calls for concrete
weather alternatives: temporal, historical and weather summaries; optional saved
candidate context; both temporal intervals; and short weather intervals. This
fits the unchanged eight-call cap. Inventory/configuration retrievals are optional
when identity and settings already occur in the summaries. The model still
selects its tools. This is a planning improvement to evaluate in a future run,
not a claim that an offline test proves live retrieval quality.

No budgets were increased: eight retrievals, ten turns, existing response/history
limits, and the reviewed one-submission/no-retry configuration remain unchanged.
The accepted `preparation_v2/question.txt` and Live 01 files were not edited;
updated guidance applies to a fresh future preparation.

## Offline verification and preservation

The first existing focused set passed **112 tests in 33.97 seconds**; the initial
new reproductions passed **41 tests in 0.56 seconds**. After adding the remaining
policy and legacy-interface cases, the final focused run passed **301 tests in
180.73 seconds (3:00)**. A superseded expanded run was stopped before completion;
it is not counted as a pass. The full suite completed with **2230 passed, 2 skipped,
1 warning in 956.11 seconds (15:56)**. The skips concern Windows symlink privileges
and the optional requests dependency in the virtual environment. The warning is
the existing deliberately simulated Stage 2 cleanup failure. `git diff --check`
passed.

New in-memory tests cover the exact bad paths, missing checked proposal support,
numerical prose, the original negated limitation, positive assertions after a
negative clause, invalid/wrongly typed facts, uninspected proposals, forbidden
execution eligibility, both cases' interpretation policy, complete Post-Spatial
support, missing D/EPZ/support and explicitly false cited criteria. No real data
or live model is used in these synthetic policy tests.

Live 01 before/after hashes are recorded in the local preservation receipt:

| File | Bytes | SHA-256 |
|---|---:|---|
| `agent_request.json` | 3272 | `68116268324696a6a7004aadd0cd25213abfb47cda56e1b1b4c0d6489113e44d` |
| `agent_trace.json` | 70618 | `f17bd3b3f197e3a3f2d32c747c20025ffa613679ecf5cbcb19a614f193c54e1e` |
| `run_record.json` | 7693 | `3110a2ac411179a1bd581036c104ea31d7e299cf627cf90ae5def44b6f07c22e` |
| `scientific_assessment.json` | 53414 | `9b915239638af27f3f40ebf8e400bd52b98ec416b8b4a02846de2e8626e78bc6` |
| `scientific_assessment.md` | 3794 | `7f3010747450312cf56e3cb57eb86c8ba475217d007e3a8920df2e87813a6b74` |

## Artifacts, commands and source changes

Local-only review root: `outputs/e2e04_phase4_failure_repair_20261122/`.

- `baseline_failure_replay.json`, `original_validator_replay.json`: exact original five-issue reproduction before repair.
- `final_original_submission_replay.json`: original still rejected under strict corrected validation; only the EPZ false positive disappears.
- `corrected_submission_for_offline_review.json`, `offline_edit_record.json`: explicit researcher-authored offline edits, not a changed model result.
- `final_corrected_submission_replay.json`: equality/citation/window validation passes; scientific approval and execution eligibility remain false.
- `live_run_01_before.json`, `preservation_check.json`: original run and accepted scientific preservation checks.
- `focused_tests_final.log`, `full_suite.log`: executed regression output.

```powershell
.venv\Scripts\python.exe -B -m examples.review_saved_agent_submission --run-dir outputs/e2e04_phase4_20261122/preparation_v2/live_run_01 --output outputs/e2e04_phase4_failure_repair_20261122/final_original_submission_replay.json
.venv\Scripts\python.exe -B -m examples.review_saved_agent_submission --run-dir outputs/e2e04_phase4_20261122/preparation_v2/live_run_01 --replacement outputs/e2e04_phase4_failure_repair_20261122/corrected_submission_for_offline_review.json --output outputs/e2e04_phase4_failure_repair_20261122/final_corrected_submission_replay.json
.venv\Scripts\python.exe -B -m pytest tests/agent/test_live_submission_repair.py tests/agent/test_scientific_assessment_policy.py tests/agent/test_pre_spatial_evaluation.py tests/agent/test_scientific_reasoning.py tests/agent/test_case_generalization.py tests/agent/test_submission_reliability.py tests/agent/test_scientific_review_agent.py tests/regression -q -p no:cacheprovider
.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider
```

Outputs reject existing files; use fresh paths when repeating an offline review.
Tests use OMP/OPENBLAS/MKL thread counts of one. The replay uses only saved JSON
results, not current evidence-tool views, raw scientific files, detectors or APIs.

Exact incremental source changes:

```text
docs/e2e04_phase4_failure_repair.md
examples/prepare_pre_spatial_evaluation.py
examples/review_saved_agent_submission.py
src/agent/scientific_review_agent.py
tests/agent/test_live_submission_repair.py
```

## Scientific and Security Review decision

**A separately authorized Live Run 02 is warranted after review of this repair.**
It should test whether the model follows the exact citation/support contract,
uses local weather retrievals economically, and produces scientifically grounded
interpretations under the confirmed three-level policy. A passing offline example
is not evidence that the live model will succeed. Use a fresh reviewed preparation
with current guidance and original Phase 3 bindings; do not silently reuse the
old prepared question or label the edited example as a successful live result.

Live 01 remains a preserved negative evaluation. Its one-run authorization does
not authorize Run 02. Neither original proposed window is approved or executed.
No new live authorization is requested as part of this offline task. Work stops
at Scientific and Security Review, before any retry or Phase 5 investigation.
