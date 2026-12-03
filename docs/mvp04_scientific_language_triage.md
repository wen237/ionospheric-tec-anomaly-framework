> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# MVP-04 ? Scientific Language Triage & Human Review Offline Review

## Exact historical reproduction

The preserved draft_00.arguments.txt reproduces exactly one strict language finding:
causal_or_predictive_narrative_requires_review at /alternative_explanations/0/text.
Before replay uses original eight result bodies and verifies all published scientific
Fact catalogs. No numerical, structural, citation or semantic-role error is found.
The old classify() maps every finding outside three engineering codes to integrity,
so this lexical finding immediately stopped the run without revision.

The trigger is the verb **establish** in:
?These observations establish disturbed conditions within the executed window and
same-day overlap with temporal positive detections, not exact subdaily TEC
coincidence or a storm explanation for the entire window.?

The lexical regex matches establish/establishes regardless of object. Its existing
bounded-observation exceptions cover other constructions but not this object.
There is no immediate negation of establish, so it raises the flag. It does not
recognize that the object is observed weather conditions/coarse overlap rather than
established physical causality. The subsequent severity classification compounds
that over-broad language detection into an evidence-integrity failure.

## Scientific interpretation

The COMPLETE alternative first states competing solar/geomagnetic contributions,
then cites exact inspected Dst -31 nT at March 1 12:00 UTC, -88 nT at 14:00,
Kp 5.3 across exported 15:00-17:00, local F10.7 108.5 sfu and the saved 164.3 sfu
maximum beginning March 8. These scalar values and times resolve correctly.
March 1's saved daily TEC summary reports 8 positive, 4 normal and 0 negative
native observations out of 12. The inspected evidence therefore supports observed
weather disturbance within the selected window and SAME-DAY positive detections.
It does not establish the TEC state at each weather epoch, an entire-window storm
explanation or a physical causal partition. The draft explicitly says it does not.
Repeated hourly export values are not independent native measurements, also noted
by the model. No operational storm threshold or unique source attribution is invented.

The explanation is scientifically reviewable observational/interpretive language,
not an unsupported established-mechanism or prediction assertion. How much weight
that same-day coexistence carries remains for the researcher. Its physical
hypotheses are qualified, and regional specificity/missing-input effects remain
uncertain. The positive and opposite maps remain the SAME approved experiment.
The draft neither approves Cluster 0 nor requests new execution.

The recommendation requests published spatial/EPZ acceptance rules before applying
the PEIA label. As established in the previous independent review, the full rules
are not in the inspected bounded tool views, but the preserved local manuscript
contains the relevant qualitative method. This gap can be addressed by researcher
review of existing material; missing unique-causality proof is not an added
prerequisite for framework-based interpretation. That recommendation and the
model's scientific conclusions are left unchanged.

## Narrow correction

Product changes are limited to:
- src/agent/reviewable_assessment.py: explicit language_disposition plus context-aware
  classify(), opt-in scientific-review triage and review-note propagation. Missing
  context never silently validates language. Engineering and evidence/role failures
  keep their previous categories. Scientific-review findings stop repair and go to
  human judgement instead of forced paraphrase.
- src/agent/scientific_review_agent.py: only when this Reviewable workflow enables
  triage, a non-definitive observational/qualified language finding is retained as
  scientific_language_requires_human_review rather than invalidating verified facts.
  The original text, location and reason are retained in the checked assessment and
  review_issues. The strict lexical detector and historical validation mode remain
  unchanged; no per-case numerical/date/Fact-ID whitelist is introduced.

Definitive proof/confirmation, physical causality, mechanisms, prediction and
unsupported normality assertions remain integrity-classified. Unknown assertive
objects remain conservative. Qualified modal hypotheses are still subject to all
citation, numeric, role and authorization checks. A counterexample test exposed
that the older qualified_hypothesis regex matched establishes but missed establish;
that singular/plural gap is fixed, preventing an earlier possible-hypothesis label
from excusing a later establish-unique-causality assertion.

No scientific wording is automatically repaired. Existing bounded engineering
revision remains available for actual presentation issues, under the meaning lock.
The observed language problem needs NO revision because no equivalent paraphrase
is needed: preserve the same statement and escalate its evidential sufficiency.
Human Review notes are not scientific approval or proof that every inference is true.

## Before/after result

before_replay.json: technically invalid under the strict old language path, one flag.
final_after_replay.json: structure, exact citations, numerical bindings and typed
semantic roles pass; the language interpretation is retained for Human Review.
The standalone strict lexical function can still flag the wording; it is NOT
silently declared universally safe language. The corrected opt-in workflow triages
it explicitly, preserving scientific uncertainty.

offline_original_draft_replay/ runs a fake SDK sequence with the ORIGINAL calls,
results and raw Draft. The output is ready_for_human_review, one preserved Draft,
no revision, one host finalization and scientific_approval=false. Its raw Draft file
is byte-identical to the historical one. This is an offline controller replay, NOT
another live model evaluation and NOT a relabeling of the historical outcome.

The original live run remains invalid_evidence / integrity_failure, zero final
assessments. Original artifacts and outcomes remain untouched. No API request,
framework execution, new live preparation or code publication occurred.

## Regression and preservation

Final relevant regression run: **262 passed**, zero failures/errors/skips, exit 0.
Tests include the exact statement, full historical Draft, unchanged original text,
Human Review notes, scientific-meaning preservation, phase transition, qualified
hypotheses, definitive physical counterexamples, later prediction/proof claims,
wrong semantic roles, invented sources and authorization gates. An initial failing
counterexample is retained in the initial XML; it is fixed in the final run.
No expensive full-suite repeat is claimed for this scoped change.

Command:
`.venv\Scripts\python.exe -B -m pytest tests/agent/test_mvp04_language_triage.py tests/agent/test_reviewable_assessment.py tests/agent/test_assessment_phase_transition.py tests/agent/test_astra_run02_language_review.py tests/agent/test_scientific_assessment_policy.py tests/agent/test_scientific_semantics.py tests/agent/test_fact_registry.py tests/agent/test_live_submission_repair.py tests/agent/test_single_spatial_experiment.py tests/agent/test_run02_citation_recovery.py -q -p no:cacheprovider --tb=short --junitxml=outputs/mvp04_language_triage_20261202/final_regressions.xml`

All **1105 pre-existing output files** match the baseline hashes,
including all original live attempts, Drafts, accepted evidence and prior offline
recovery artifacts. All other pre-task source/scientific modules and case settings
are unchanged. See preservation_receipt.json and artifact_inventory.json.
New tests: tests/agent/test_mvp04_language_triage.py. Documentation: this report and
an appended handoff note. No new Agent architecture or scientific capability.

## Decision and remaining limits

The original Draft is **technically valid in the corrected Reviewable workflow
and scientifically reviewable**, not genuinely invalid evidence. It is not
scientifically approved. The language triage is intentionally narrow and
conservative; it is not a general natural-language truth or causal-inference
engine. Human review must evaluate overlap scope, external forcing, missing inputs,
criteria application and uncertain physical interpretations. No forced conclusion
or further live evaluation is needed for this offline recovery.

Stop: MVP-04 ? Scientific Language Triage & Human Review Offline Review.
