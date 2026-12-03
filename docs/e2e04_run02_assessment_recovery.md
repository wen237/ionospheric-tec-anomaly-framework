> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Live Run 02: Scientific Assessment Recovery Review

2026-11-23. **A pointer-only correction does not produce a validator-accepted
assessment.** All twelve invalid pointers can be repaired against the original
results, but the unchanged validator then reports four additional locations.
The scientific content remains available in a separate, explicitly rejected
human-review copy. No Live Run 03 is recommended to recover this content.

The original five files remain at
`outputs/e2e04_reconciled_integration_20261123/run02_preparation_final/live_run_02/`.
Their status is still `rejected_assessment`, with
`assessment_outcome=rejected_first_submission`. The new offline artifacts are
under `outputs/e2e04_run02_assessment_recovery_20261123/`.

## Exact citation failure

The sole submission is Turn 9, following eight successful saved retrievals.
Walking every reference in the original arguments finds **66 citation
occurrences: 54 valid, 12 invalid**. There are ten distinct invalid paths;
positive/negative count paths are each repeated. Every occurrence is below.

| Submission field | Result | Invalid pointer | Demonstrated correct pointer |
|---|---|---|---|
| `/observed_facts/0` | R1 | `/data/analysis/counts/positive` | `/data/counts/positive` |
| `/observed_facts/1` | R1 | `/data/analysis/counts/negative` | `/data/counts/negative` |
| `/observed_facts/2` | R1 | `/data/analysis/quality/finite_observed_rows` | `/data/quality/finite_observed_rows` |
| `/observed_facts/3` | R1 | `/data/analysis/location/grid_latitude` | `/data/location/grid_latitude` |
| `/observed_facts/4` | R1 | `/data/analysis/location/grid_longitude` | `/data/location/grid_longitude` |
| `/scientific_inferences/0/evidence/0` | R1 | `/data/analysis/counts/positive` | `/data/counts/positive` |
| `/scientific_inferences/0/evidence/1` | R1 | `/data/analysis/counts/negative` | `/data/counts/negative` |
| `/scientific_inferences/0/evidence/2` | R1 | `/data/analysis/daily_observations/13/positive` | `/data/daily_observations/13/positive` |
| `/scientific_inferences/0/evidence/3` | R1 | `/data/analysis/daily_observations/15/negative` | `/data/daily_observations/15/negative` |
| `/alternative_explanations/0/evidence/2` | R8 | `/data/rows/rows` | `/data/rows` |
| `/alternative_explanations/1/evidence/0` | R2 | `/data/quality/original_observation_quality` | `/data/original_observation_quality` |
| `/alternative_explanations/1/evidence/1` | R2 | `/data/reference_selection/original_observation_quality` | `/data/original_observation_quality` |

R1's `analysis`, `counts`, `quality`, `location` and `daily_observations` are
siblings. R2's observation-quality statement is also directly under `data`.
R8's `rows` is already an array. The saved results contain the correct data; the
submission invents additional container levels. This reproduces the rejection
without changing the JSON Pointer resolver.

Verified: the system/question already instructed literal path copying and named
some correct roots, yet the model did not follow those instructions. Why it
internally grouped the fields differently is unknown. A likely contributing
usability issue is that large returned objects offered no explicit navigation
map, requiring the model to reconstruct literal paths from nested JSON. That is
an inference, not a verified model-internal cause.

The live error's `issues_truncated=true` matters. The bounded feedback retained
the first twelve failures, all citations, and concealed subsequent language
checks. There was one permitted submission and no correction attempt.

## Pointer-only recovery and remaining failures

The original arguments and exact R1-R8 results were extracted from the trace.
The corrected copy differs at exactly twelve `/pointer` leaves. All scientific
text, numerical `value_json` strings, dates, windows, rationale, reference IDs
and authorization fields remain equal. All 66 repaired citations resolve and
all 24 reported fact values equal their original cited values.

Validation uses the actual repository `_check_assessment` with the original
R1-R8 results. The original independently pinned evidence bundle supplies host
integrity context for the complete-parent receipt checker. No new retrieval is
made, no result is added, and no uninspected evidence is supplied to the model
submission. Run-time source hashes were verified before the reliability change.
Revalidation after that change returns the identical four remaining failures:

| Flag | Exact location | Literal trigger and reason |
|---|---|---|
| `unreviewed_epz_interpretation` | `/follow_up_experiments/0/evaluation_criteria/2` | Matches `validated EPZ` inside **“do not treat descriptive distances as validated EPZ results.”** The narrow negation helper recognizes directives such as “do not infer”, but not this “do not treat ... as” construction. This is a prohibition, not a claim that EPZ verification passed. |
| `causal_or_predictive_narrative_requires_review` | `/scientific_inferences/0/text` | Matches the noun `cause` inside **“not a claim ... a unique seismogenic cause.”** The matcher recognizes only certain immediately adjacent negations. This is a conservative lexical false positive on a limitation. |
| `unchecked_numerical_narrative` | `/scientific_inferences/1/text` | Cluster IDs and UTC timestamps, including `2011-02-22T13:00Z` and `2011-03-08T04:00Z`, appear in narrative. The existing rule requires numerical statements in equality-checked structured facts. The cited dates agree with saved anchors; their placement still violates the submission contract. |
| `causal_or_predictive_narrative_requires_review` | `/missing_evidence/2` | Matches the noun `causes` in **“distinguish seismic from geomagnetic or other causes.”** This asks for missing attribution evidence; it does not assert established causality. |

These four locations produce three flag codes, with no issue truncation after
pointer correction. No evidence-value, parent-coverage, proposal-observation or
window-support rejection remains. The three conservative wording matches and
the numerical-placement failure are left visible. Neither scientific prose nor
validation policy was changed to force acceptance.

## Scientific review of the preserved submission

- Positive cluster: rounded Day -3, March 8 at 04:00 UTC; 19 positive and zero
  negative members. Negative cluster: rounded Day -17, February 22 at 13:00 UTC;
  12 negative and one positive member. IDs 1 and 0 respectively belong to this
  evidence version, not a permanent polarity convention.
- The March 1 00:00 through March 10 23:00 UTC interval agrees with both the
  published reference and deterministic preview. R5/R6 inspect its complete
  **240 inclusive hour slots / 120 native two-hour observations**, with 91
  positive, zero negative and 29 normal classifications. These are one parent
  count repeated in page metadata, not counts to add across pages.
- The February 22 negative anchor has one positive and zero negative detections
  and produces no rule-based candidate. The model correctly retains that
  published inconsistency.
- February 23 00:00 through February 28 23:00 UTC is explicitly an **exploratory
  comparison**, not a deterministic negative candidate. R7 inspects all 72 native
  observations: 22 negative, four positive, 46 normal. Negative dominance is
  among anomalous observations, not a majority of all samples. Mixed polarity
  prevents treating this interval as the rule-based negative selection.
- R8 inspects March 1 only. At 14:00 UTC Dst is -88 nT alongside a positive native
  TEC classification; at 15:00 Kp is 5.3. The model treats the timing as a possible
  geomagnetic contribution/interaction, not causal proof, and recognizes repeated
  Kp/F10.7 exports. There is no local weather inspection for late February, nor
  full-window local weather inspection for March 2-10. Whole-interval summaries
  do not fill those local-observation gaps.
- The model explicitly says D and EPZ are unexecuted and treats the result as a
  framework-supported candidate requiring spatial verification. The March 11
  coverage limit remains an uncertain forward boundary. Unknown historical
  observation/interpolation quality remains a limitation; the already accepted
  historical-source/catalog selection is not revoked or reopened here.

The original model proposal compares both windows and remains unchanged. The
researcher may prioritize the March candidate alone and reject or defer the
February experiment. No approval, selection, D execution or EPZ result is
inferred from this review.

## Minimal reliability change

`scientific_evidence_tools.py` adds `citation_roots.pointers` outside successful
tool `data`: at most 32 literal root pointers, with a truncation flag and bounded
pointer length. Roots are generated from actual returned keys with RFC 6901
escaping. The same helper applies to both case interfaces and legacy views.
It contains no scientific answers or alternative-path substitution.

`scientific_review_agent.py` explains how to copy a root and append only actual
child keys/indices, without nesting siblings or repeating array names. Hints
cannot themselves be cited as scientific data. Strict resolution, exact value
equality, response/history caps, eight retrievals, ten turns, one reviewed
submission and zero transport/automatic retries remain unchanged. Metadata is
counted inside the existing response budget. No live evaluation of this guidance
change was performed, so improved model compliance is not claimed as observed.
`validator_integrity_check.json` verifies that removing only the documented
guidance/metadata additions reconstructs both original modules' exact run-time
SHA-256 hashes. Eight validation/schema/resolution function ASTs are unchanged.

## Artifacts, tests and preservation

Under the new recovery output directory:

| File | Purpose |
|---|---|
| `original_submit_arguments.txt`, `original_submission.json` | Exact original UTF-8 arguments and parsed submission |
| `original_tool_results.json`, `citation_inventory.json` | Exact R1-R8 copies and all 66 reference checks |
| `pointer_corrections.json` | Every changed pointer, original path and resolved target |
| `corrected_submission_pointer_only.json` | Separate twelve-pointer-only copy, still rejected |
| `citation_corrected_assessment_for_human_review.md` | Readable model text, explicitly not validator accepted |
| `validator_before.json`, `validator_after_pointer_correction.json` | Actual run-time validator results before/after correction |
| `validator_after_reliability_change.json`, `cli_revalidation.json` | Identical remaining failures with current guidance code |
| `validator_integrity_check.json` | Original source-pin reconstruction and unchanged validation functions |
| `recovery_result.json` | Provenance, exact change list and false approval/execution flags |
| `recover_submission.py`, `revalidate_saved_copy.py` | Offline extraction and revalidation recipes |
| `baseline.json`, `preservation_check.json`, `artifact_inventory.json` | Before/after pins and changed-source inventory |
| `focused_tests.xml`, `full_offline_tests.xml`, `full_offline_tests.log` | Executed offline regression records |

The initial extraction/recovery ran before changing the original run-time source
hashes. To reproduce validation with current code and a fresh output, run:

```powershell
.venv\Scripts\python.exe -B outputs\e2e04_run02_assessment_recovery_20261123\revalidate_saved_copy.py --output outputs\e2e04_run02_assessment_recovery_20261123\another_offline_validation.json
```

Focused regressions: **102 passed**, including six new synthetic tests for
the 66/12 failure, truncated feedback, unchanged residual flags, exact values,
unsupported D claims, literal/escaped paths and bounded response metadata.
Full offline suite: **2259 passed, 2 skipped, 1 warning**, exit 0, 1067.17 seconds.
The skips are unavailable Windows symlink privileges and the optional sibling
weather-toolkit/requests dependency. The warning is the deliberate Stage 2
simulated-cleanup-failure test. There are no failed or errored tests.

The final preservation check verifies **548 prior output artifacts**, including
all five Live Run 02 files, byte for byte. The live run remains rejected; case
configurations, scientific evidence and the parent/proposal validators remain
unchanged. Only the five product/test/documentation paths listed below changed.
No real Framework A/B+C/D execution, scientific-evidence regeneration or paid API
call was performed.

Changed product paths: the two Agent modules above;
`tests/agent/test_run02_citation_recovery.py`; this report; and the handoff note.
Scientific algorithms, case configurations and saved evidence remain untouched.

## Review recommendation

Another paid run is **not needed to recover or scientifically review the saved
content**. Pointer-only recovery is complete as a diagnostic but cannot be
promoted to a machine-accepted assessment under the unchanged rules. If a
validator-accepted final artifact is needed, the researcher must separately
authorize an offline amendment addressing numerical placement and/or review of
the narrow language false positives. This task does not make those changes.
Testing future unassisted model compliance would be a separate evaluation, not
a recovery requirement. No Run 03 or new paid authorization is requested here.

Stopped at Scientific Assessment Recovery Review. The rejected live outcome,
all failed attempts, source evidence and researcher decision authority remain
preserved; no protected-execution or publication action was performed.
