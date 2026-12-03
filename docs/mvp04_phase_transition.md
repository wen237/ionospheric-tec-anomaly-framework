> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# MVP-04 ? Evidence-to-Assessment Transition Corrected Offline

## Historical diagnosis

The original December 2 run remains invalid_evidence / integrity_failure,
unauthorized_or_late_tool, nine model requests, no drafts and no final assessment.
All original files and hashes are retained in historical_reproduction.json and
preservation_receipt.json. No scientific validation or success is inferred.

Retrieval 8 succeeded: inspect_space_weather_interval, 2011-03-01T12:00:00Z through
2011-03-01T17:00:00Z. Request 9 attempted get_spatial_region_summary with latitude
[-60,60] and longitude [-180,0]. It was never executed.

Exact control-flow root cause: the old advertised-tool condition was based only
on existing draft records or continuation state. At eight retrievals with zero
drafts, it STILL advertised the full evidence catalog. Its later dispatch gate
already checked len(results)>=MAX_TOOL_CALLS, then collapsed cap exhaustion,
late read-only calls and unknown/unauthorized tools into one integrity failure.
The model was offered a tool that the controller would refuse. This happened
before draft capture or scientific validation, not because of scientific evidence.

## Minimal correction and budgets

Only product file src/agent/reviewable_assessment.py changes. New regression tests
are in tests/agent/test_assessment_phase_transition.py. No scientific algorithms,
validators, approved windows, Fact IDs, semantic roles or scientific sources changed.

Explicit phases: evidence_collection -> assessment_draft -> targeted_revision
(only if needed) -> human_review (only after validation). An early voluntary draft
also records its Draft transition. Trace records both offered tools and request
phase; model output and control issues remain unmodified and auditable.

Retrieval-attempt ceiling = min(8, total model turns minus one). Failed retrieval
attempts also consume that budget. At the ceiling, or when only the final model
request remains, the next request advertises ONLY submit_assessment_draft and
receives an explicit phase instruction: collection is closed; use inspected facts;
state missing evidence/limitations or abstain in the recommendation if necessary.
No further retrieval is authorized during Draft or Revision. No evidence is invented.

Retain ten TOTAL model requests, eight maximum evidence attempts and a configurable
five-revision ceiling after the original draft (six drafts maximum). After eight
retrievals, two requests remain: original Draft and at most one revision. Five actual
revisions require an earlier drafting decision or a separately authorized larger
request budget; they are not guaranteed. Finalization is by Python and consumes no
additional model request. Existing progress-aware early stops, scientific meaning
locks, byte limits, one final assessment and zero transport retries are unchanged.
There is no increase in API budget or new execution permission.

## Outcomes remain distinct

- retrieval_budget_exhausted is an explicit budget fact/phase-transition trigger,
  not an evidence-integrity finding. It need not prevent a valid assessment.
- A known read-only call after closure is blocked and recorded as
  tool_unavailable_in_phase / workflow_control. Without a draft, lifecycle is
  abstained_no_assessment, not fabricated evidence or scientific success. With
  prior drafts, unresolved completion stays needs_revision. No extra retry is granted.
- An unknown or execution tool, including run_framework_d, is blocked as
  unauthorized_tool / authorization, with invalid_evidence and integrity stop.
  No scientific execution occurs.
- Invented citations, wrong values/roles and other actual evidence-integrity errors
  continue through the unchanged strict validators and remain invalid.
- A valid, honestly qualified insufficient-evidence Draft can be reviewable with
  recommendation=abstain and explicit limitations; this is not PEIA approval.

A model can still violate its advertised phase. The correction does not force or
rewrite a scientific conclusion, and the exact historical ninth-call sequence still
stops. It now stops with accurate workflow diagnostics. A compliant fake SDK response
under the corrected tool contract demonstrably reaches Draft on request 9.

## Verification

Final focused/relevant regressions: **195 passed**, zero failures/errors/skips,
exit 0. Command:
`.venv\Scripts\python.exe -B -m pytest tests/agent/test_assessment_phase_transition.py tests/agent/test_reviewable_assessment.py tests/agent/test_astra_run02_language_review.py tests/agent/test_scientific_semantics.py tests/agent/test_fact_registry.py tests/agent/test_live_submission_repair.py tests/agent/test_single_spatial_experiment.py tests/agent/test_run02_citation_recovery.py -q -p no:cacheprovider --tb=short --junitxml=outputs/mvp04_phase_transition_20261202/final_regressions.xml`

Deterministic demonstrations use the ORIGINAL eight results and calls from the
preserved December 2 trace with matching source pins. No new scientific retrieval
or framework result is substituted into that evidence population:

| Scenario | Corrected result |
|---|---|
| Exact historical ninth retrieval | Blocked; abstained_no_assessment / tool_unavailable_in_phase; only eight retrievals |
| Grounded Draft on request 9 | ready_for_human_review; raw Draft captured before validation; one final assessment |
| Missing schema field, then repair | Original Draft on 9, Targeted Revision on 10; ready_for_human_review |
| Explicit insufficient-evidence limitation | Valid reviewable abstention/limitations; no invented conclusion |
| Attempted run_framework_d | Authorization failure; no execution |

All post-cap fake-SDK requests assert that no ninth retrieval tool is offered.
Qualified hypotheses remain preserved, and final scientific_approval and
execution_eligible stay false. A separate synthetic two-turn budget test confirms
that the retrieval ceiling shrinks to reserve the initial Draft. Existing workflow
convergence/stall/oscillation/exhaustion, numerical/citation/role and hypothesis
regressions remain green. Saved Afghanistan and Tohoku compatibility reviews pass.
No expensive full-suite repetition is claimed for this bounded control-loop change.

Offline scenarios and raw outputs are under offline_demonstrations/. Their new
Drafts are scripted test submissions, NOT historical model output or a real model
success. The original historical failure remains unchanged.

## Preservation and remaining limits

All **1041 pre-existing output artifacts** are byte-identical,
including historical attempts, original scientific evidence and prior diagnostics.
All other pre-task source modules and case configurations match the baseline.
The approved Cluster 1 positive March 1-10 window, native 120 observations,
unapproved Cluster 0, polarity policy, hypothesis handling, Fact Registry and
Semantic Guard remain unchanged.

Ten turns can still limit revision capacity; invalid/incomplete responses, byte
limits, scientific integrity errors or a noncompliant model can prevent a usable
Draft. No retry, fabricated observation or unvalidated scientific approval is used
to mask those outcomes. Offline tests establish controller behavior, not future
model compliance. Human scientific review remains mandatory.

No live API call, real A/B/C/D execution, new live preparation, Git publication or
GitHub milestone creation occurred.

Stop: MVP-04 ? Evidence-to-Assessment Transition Corrected Offline.
