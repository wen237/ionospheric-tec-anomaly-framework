> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Post-Spatial Live Assessment Recovery Review

Completed offline on 2026-11-24, continuing the existing recovery directory.
The original live run remains **rejected_assessment / uncorrectable_assessment_failure**.
No accepted replacement assessment was produced. No API call, framework execution,
automatic retry, experiment change or Git publication occurred during recovery.

## Exact structural root cause

The original Turn 9 model submission **has no model-facing schema defects**.
The host introduced the rejection while converting Fact IDs to internal citations:

| Stage / field | Actual value | Expected contract | Finding |
|---|---|---|---|
| Raw `/recommendation/action` | `request_external_evidence` | One of the five actions below | Valid; not the cause |
| Raw `/scientific_inferences/1/evidence` | 7 Fact-ID objects | At most 12 explicit references | Valid |
| Same inference's text | 13 scalar Fact-ID tokens | At most 32 tokens; each strictly resolved | Valid tokens |
| Host-generated `/scientific_inferences/1/evidence` | 16 resolved citations: 7 explicit plus 9 additional distinct token sources | Internal schema still allowed at most 12 | **Only structural defect: `maxItems`, expected 12, actual 16** |
| Original error feedback | `assessment_location="/"` | Report the failing field | Generic `ValueError` handling discarded the location |

The exact seven submitted objects and sixteen host-generated objects, including
every source pointer, are retained in
[`pre_fix_reproduction.json`](../outputs/e2e04_post_spatial_recovery_20261123/pre_fix_reproduction.json).
The original argument string is separately preserved as
[`original_turn09_arguments.json`](../outputs/e2e04_post_spatial_recovery_20261123/original_turn09_arguments.json):
9,133 UTF-8 bytes, SHA-256
`1a9521d77bb6a60126de151aee20f2d2bf7471be4ff62d150ba4f1e5e1169a6c`.
Recorded live source pins match the pre-repair source baseline. The saved original
schema and current schema have identical validation rules; only guidance changed.

## Complete submission-contract review

Permitted post-spatial actions are `investigate_candidate`,
`request_external_evidence`, `review_spatial_comparison`, `abstain` and
`propose_follow_up`. `cluster_id=null` is permitted.

All nine top-level fields are required: `observed_facts`, `scientific_inferences`,
`alternative_explanations`, `missing_evidence`, `uncertainties`, `limitations`,
`recommendation`, `follow_up_experiments`, `citation_protocol`. There are no
optional top-level fields or additional fields. The submitted object contains
exactly these fields. Nested objects are also closed and require their schema
fields. Empty follow-up experiments are permitted and do not authorize anything.

| Constraint | Original submission | Result |
|---|---|---|
| `citation_protocol` | `fact_registry_v1` | Valid |
| Fact reference shape | Only `{ "fact_id": "published ID" }`, ID length 1-80 | Valid throughout; no submitted pointers, values or result IDs |
| Observed facts, max 24 | 22 entries, 21 distinct IDs | Valid; duplicate is not independent evidence |
| Inferences, max 12; 1-12 explicit references each | 3; reference counts 8, 7, 6 | Valid |
| Alternatives, max 12; 1-12 explicit references each | 2; counts 5, 5 | Valid |
| Recommendation, max 12 references | 8; all four required fields present | Valid |
| Missing evidence / uncertainties / limitations, max 16 each | 3 / 5 / 6 | Valid |
| Narrative strings, max 1,600 characters | Longest inference/alternative 860; all strings checked | Valid structure |
| Scalar narrative tokens, max 32 per string | Maximum 13 | Tokens resolve; raw numerical literals fail separately below |
| Argument payload, max 32,768 bytes | 9,133 bytes | Valid |
| Follow-ups, max 3 | Empty array | Valid |

A follow-up, if submitted, must include all ten declared fields, 1-8 supporting
Fact IDs, at most 2 complete-window Fact IDs, 1-6 evaluation criteria and 1-6
limitations (strings max 1,200), `human_approval_required=true`, and
`execution_eligible=false`. None were submitted. Numerical narrative uses
`[[published Fact ID]]` at the scalar's exact claim position; Python owns values,
JSON Pointers and source pins. Merely citing a count elsewhere does not bind a
raw number in prose. Structured facts belong in evidence fields, not scalar tokens.
See the complete saved
[`original_model_schema.json`](../outputs/e2e04_post_spatial_recovery_20261123/original_model_schema.json).

## Fact Registry and full validation

Eight retrievals were attempted, but only seven succeeded. R6 requested the full
240-hour March window through `inspect_anomaly_interval`, whose bound is 168
inclusive UTC hour slots. It returned `invalid_arguments`, published no facts,
and is not cited. R7 then inspected March 1-7 (84 native observations), and R8
March 8-10 (36). Together these cover the complete approved window without
changing its scientific boundaries. Future retrieval should use the existing
complete-parent page interface or sufficient already inspected daily evidence.

Reconstruction uses only tool results actually delivered before submission.
Every reconstructed catalog equals its original published catalog. All 61
explicit Fact-reference occurrences and 22 narrative-token occurrences resolve:
83 occurrences, **39 unique IDs**, with no invented or uninspected ID. All 22
observed values and all 22 token scalar values match the original results and
source identities exactly. The detailed locations, pointers, values, types and
source SHA-256 pins are in
[`fact_reference_audit.json`](../outputs/e2e04_post_spatial_recovery_20261123/fact_reference_audit.json).

After the host repair, raw and normalized structures pass. The actual full
validator still rejects the unchanged original at **four locations**, all
`unchecked_numerical_narrative`:

| Location | Unbound submitted literals | Required contract / remaining issue |
|---|---|---|
| `/scientific_inferences/0/text` | `1,10,67,84,7,24,36,8,10,20,12` | Bind dates, interval counts and significant-cell counts to the corresponding published scalar facts; correct numerical values alone do not satisfy binding |
| `/scientific_inferences/2/text` | `1,8,24` | Bind March dates; 24 hourly exports is a row count, not the native-cadence scalar 24 hours; no silent substitution |
| `/alternative_explanations/0/text` | `1,3,1` | Bind exact extrema timestamps; the broad March 1-3 claim also needs scientific qualification |
| `/limitations/3` | `9.1` | Bind the published EPZ magnitude fact |

`F10.7` is the existing named-index exception, not an unbound numerical claim.
The earlier five-issue diagnostic also contained a language false positive:
“but not all persistence and does not establish a storm mechanism.” The local
coverage limitation was incorrectly treated as an outer negation of the causal
denial. The narrow scope repair removes that false positive; actual outer
double negations and subsequent positive causal assertions still fail tests.

The authoritative final result is
[`final_original_submission_validation.json`](../outputs/e2e04_post_spatial_recovery_20261123/final_original_submission_validation.json),
with exact unbound text in
[`final_diagnostic_results.json`](../outputs/e2e04_post_spatial_recovery_20261123/final_diagnostic_results.json).
Earlier five-issue diagnostics are retained as intermediate records. The
token-rendered diagnostic is **not** an accepted assessment or human approval.
No scientific text, numerical value, Fact ID or experiment was silently repaired.

## Scientific assessment of the original narrative

The model recognizes convergent temporal, historical and spatial evidence. A
contains 170 positive and 25 negative observations over the full 360 native-row
interval. The March subintervals contain 67/84 and 24/36 positives, with normal
observations interspersed: persistence is not continuous anomaly activity. Saved
B pre-event masks have 20 positive and 12 negative significant cells. These are
historical statistical associations, not independent physical-causality tests.

It correctly distinguishes the single global positive peak, 85.83333333333333%
at (42.5,145), from the nearest epicentral grid at (37.5,140),
226.28258175127795 km from the epicenter, with 91/120 positives
(75.83333333333333%) and no negatives. It reports the global negative peak,
46.666666666666664% at (-85,-60), and does not fabricate a February spatial
comparison. A/D native two-hour counts remain distinct from hourly B/C.
The 8,184.647881347895 km legacy EPZ is appropriately descriptive, with correlated
grid positions and Mw9.1 extrapolation limitations, rather than proof of an
association or physical boundary.

Its conditional framework-defined PEIA interpretation, subject to researcher
review, is permitted under the confirmed scientific policy. Independent proof
of a unique mechanism is not required for framework-supported operational
identification. The saved EPZ diagnostic itself does not declare a spatial
consistency pass/fail; final interpretation remains the researcher's decision.
Requesting external evidence is reasonable for stronger physical or predictive
claims, but must not become an invented prerequisite for framework-only reasoning.

Meaningful errors and omissions remain separate from machine validity:

- **Quantity/unit error:** `R3:beebbf23f1eef050a32c:20` is 1,126 missing
  **grid-observation occurrences**, not 1,126 distinct “target grid positions.”
  The inspected summary separately reports 342 affected grid positions. Exact
  scalar resolution does not establish correct scientific meaning.
- **Mask scope:** `R4:168a16f0877235d4ab52:0L` is 148,296 positive native
  grid-observation occurrences within the EPZ's 2,001 selected grid centers,
  not the entire 5,183-position global map. “Summed across the map” is misleading
  without that qualification. The negative EPZ sum 11,984 has the same scope.
- **Denominator language:** “finite-input ratios” is imprecise. Saved D ratios
  use the fixed 120 native-target denominator, not finite-only renormalization.
  Missing-input availability is not the unrecorded detector-valid exposure.
- **Historical/clustering detail:** the narrative mentions two differentiated
  groups but omits corrected positive Day -3 and negative Day -17, the latter's
  mixed polarity and February 22's opposite-polarity/no-candidate finding. It
  also omits the 60-event 1999-2010 population, `k=1.5`, `z=1.96`, and
  `n_init=10`. These were available in R2; no Afghanistan sample of 74 is claimed.
- **Review status:** calling the historical framework “not independently
  reviewed” is not established by the retrieved results. Confirmed source
  selection and settings must be distinguished from unknown original quality
  and unrecovered upstream query/interpolation details.
- **Weather timing:** no local-weather sequence inspection occurred. However,
  R5's extrema timestamps and R7's native rows support specific coincidence:
  Dst -88 at March 1 14:00 UTC coincides with a positive temporal row; the
  March Kp maximum 5.3 includes March 1 16:00 UTC, also a positive row.
  The interval-wide Kp maximum also occurs in February. “During March 1-3”
  overstates the precise March extrema information. F10.7 peaks at 164.3 on
  March 8; hourly export rows are repeated native-daily evidence. Native Kp,
  Dst and F10.7 resolutions are 3, 1 and 24 hours. These observations support
  coincidence, not a complete storm sequence, interaction mechanism or causality.
- **Spatial scope:** no region/cell retrieval quantified all patterns outside
  Japan. EPZ-mask aggregates and global extrema must not stand in for a full
  regional comparison or local timing analysis.

The complete original prose, with only selected tokens rendered for reading,
is in [`original_rendered_narrative.md`](../outputs/e2e04_post_spatial_recovery_20261123/original_rendered_narrative.md).

## Minimal source changes and verification

| Changed path | Justification |
|---|---|
| `src/agent/fact_registry.py` | Keep explicit evidence arrays separate from strictly resolved scalar-token audit; prevent host-generated citation overflow |
| `src/agent/scientific_review_agent.py` | Preserve token-source support for framework checks through a local union; report bounded exact structure locations; clarify limits, units, bindings and retrieval planning; narrowly fix causal-negation scope |
| `examples/review_saved_agent_submission.py` | Return structural issues through the existing offline reviewer instead of an unlocated exception |
| `tests/agent/test_post_spatial_structural_recovery.py` | Eleven offline synthetic cases cover overflow, limits, invalid facts/values, raw numbers/pointers, language scope, bounded diagnostics and framework-source support |
| `docs/e2e04_post_spatial_assessment_recovery.md` | This report |
| `docs/agent_handoff.md` | Record current consumed authorization, failed outcome and review boundary |

No schema limit was enlarged. Exact value/source/JSON Pointer validation,
observation support, numerical bindings, one submission and zero automatic
retries remain enforced. There is no automatic semantic rewriting. No scientific
kernel, case setting, accepted evidence or original research input changed.

Existing completed results were inspected and reused; implementation files
predate both final test runs and were not changed during resumption:

- Initial focused: 197 passed (retained intermediate XML).
- Final focused: **245 passed**, zero failures/errors/skips.
- Full `python -m pytest tests -q`: **2,361 passed, 2 skipped**, zero
  failures/errors, one expected simulated Stage 2 cleanup warning, **exit 0**;
  full console log and JUnit XML both completed. Elapsed console time 1,347.35 s.
- Saved Afghanistan legacy assessment and existing Tohoku human-amended offline
  Fact-ID example both still pass offline review. The latter is not a live model
  success or new scientific approval. Original post-spatial replay still fails
  at exactly the four numeric locations above.

Exact commands and source/test pins are recorded in the recovery directory.
All **746 pre-existing output artifacts**, including the five original live
artifacts, failed historical attempts, accepted Afghanistan/Tohoku evidence,
and the real spatial outputs, match the pre-task baseline byte-for-byte.
The original attempt remains rejected. See `preservation_check.json` and
`artifact_inventory.json` for the final receipt and pinned inventory.

## Review recommendation

Another paid run is **not scientifically necessary** to diagnose this failure
or review the preserved assessment. The structural interface is repaired and
offline regressions pass. The unchanged model submission is still not eligible
for machine acceptance: four binding violations and the scientific unit/scope
qualifications require explicit review. If an amended assessment is wanted,
it must be separately labeled as human-authored and must not replace the live
outcome. A future paid run would test unassisted model compliance and requires
separate authorization; none is initiated or prepared here.

**Stop: Post-Spatial Live Assessment Recovery Review.**
