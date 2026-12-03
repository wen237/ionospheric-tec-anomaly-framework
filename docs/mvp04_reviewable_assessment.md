> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# MVP-04 ? Reviewable Assessment & HITL Offline Complete

Architectural decision: keep scientific calculations and deterministic validators
unchanged in responsibility. The LLM owns interpretation and explicitly uncertain
hypotheses; Python owns evidence/role/structure checks and bounded control; the
researcher owns scientific acceptance and experiment authority. No API call,
real Framework execution, paid evaluation or code publication occurred.

## Opt-in workflow and lifecycle

Use the existing CLI with --reviewable-assessment (and the previously reviewed
Astra-high, polarity-aligned, Fact-ID and evidence-binding flags for Tohoku).
Historical CLI behavior is unchanged without that opt-in. No live launch was prepared.

A model calls submit_assessment_draft. Its COMPLETE raw argument string is saved
exclusively as draft_NN.arguments.txt before schema/scientific validation. The
matching draft_NN.validation.json retains precise findings. The new schema retains
all old fields and adds exploratory_hypotheses with text, evidence and an explicit
uncertain/unverified status. Neither raw prose nor verified observations are silently
rewritten. A projected copy validates hypotheses through the existing alternative-
explanation checks, retaining their original separate representation for review.

Lifecycle: draft (captured) -> needs_revision for repairable engineering defects;
ready_for_human_review for a technically valid assessment, with human_review_required
true. Invalid evidence/authorization/established-causality claims remain invalid_evidence.
No usable assessment produces abstained_no_assessment. Exhausted engineering drafts
remain needs_revision with findings; they are never called validated. There is no
scientifically_approved state or automatic experiment selection.

Python seals the first valid draft as the ONE final assessment, unchanged in
scientific meaning. This is explicitly host finalization, not an additional hidden
LLM submission or another model request. Internal draft tool calls are not final
assessment submissions. Every outcome records final_assessment_submissions (zero
or one), scientific_approval=false and execution_eligible=false.

## Categories and revision policy

A: structure/format and unbound numerical presentation defects are engineering
feedback. B: clearly qualified hypotheses and unresolved interpretation proceed to
Human Review, not a language-repair loop. C: unknown/fabricated sources, incorrect
values/semantic roles, changed scientific meaning, definitive unsupported causality
and unauthorized/late tool execution stop strictly. No invalid fact is promoted.

A hypothesis label is not a loophole: text must be genuinely qualified, and definite
proof/mechanism/predictive assertions remain rejected. Modal mechanisms can be kept
in exploratory_hypotheses or clearly qualified cited inferences/alternatives.
Review-mode qualification is isolated to this workflow and cleared afterward;
ordinary historical validation remains unchanged. The shared Semantic Guard,
Fact Registry and numerical checks remain authoritative.

Researcher-confirmed ceiling: FIVE revisions EXCLUDING the original draft, at most
SIX drafts. The configurable ceiling may be lowered. It is not a quota to consume.
Keep the existing ten total model-request turns, eight retrievals, byte caps,
Astra high/32768/180-second profile, zero transport retries and one final assessment.
Consequently exhausting retrieval turns can leave fewer than five revision turns.
No scientific tool/retrieval is dispatched after drafting begins, including repair.
Only the draft schema is advertised then. Feedback is host-generated and capped at
4096 bytes; it supplies precise findings, not new observations or suggested Fact IDs.

Progress tracks (code, field, reason), severity and evidence/meaning invariants.
Strict subsets improve; a removed schema layer can expose a lower-severity numerical
presentation problem. Increased severity, unrelated changes or unproven progress
stop conservatively. A return to a prior error set is oscillation. The same unresolved
set across TWO consecutive revisions stops as stalled. Success stops immediately.

Existing observations, roles, references, proposed windows and exact rendered
scientific prose are locked. Existing narrative Fact IDs remain tied to the same
rendered positions. Adding a missing scalar binding is allowed only when it resolves
to inspected evidence and preserves exact rendered meaning. Ambiguous paraphrases
stop rather than pretending semantic equivalence can be proven. Schema errors cannot
mask changed scientific meaning. All invalid attempts remain available to the human.
The first valid draft stops, so there is no later valid draft to overwrite; if none
validated, best_valid_draft is null and all unresolved findings remain explicit.

## Explicit continuation

--resume-drafts points to immutable saved draft_state.json, while
--revision-authorization supplies an explicit researcher note. A fresh exclusive
output directory is required. Finalized states cannot be finalized again; evidence
sources must match, integrity failures are not engineering continuations, and the
original meaning lock is retained. Only previously inspected published views are
restored, not new retrieval. The child records the parent state hash and researcher
note. This is researcher-supplied authorization, not authentication of a signature;
a model cannot grant it. Each continuation is a new explicitly authorized bounded
run; there are no recursive/automatic continuations. Historical parents are untouched.

## Files and evidence

New source: src/agent/reviewable_assessment.py. Changed source:
src/agent/scientific_review_agent.py (qualified-hypothesis review gate only), and
examples/run_afghanistan_mvp_agent.py (opt-in CLI/continuation controls). New tests:
tests/agent/test_reviewable_assessment.py. This document and the handoff record the
design for thesis writing. No new GUI, database, dependency or agent framework.

Final focused/relevant regressions: **257 passed**, zero failures/errors/skips.
The new workflow cases include direct success, schema repair, raw-number binding,
stalled progress, regression, oscillation, exhaustion, immutable parent continuation,
unknown citations, hypotheses, definitive causality and duplicate-final protection.
Existing cross-polarity/cross-cluster, numerical, Fact Registry, authorization and
single-window regressions remain green. The unchanged original Astra Run 02 still
passes its separate offline replay and remains historically flagged_abstention.
Saved Afghanistan legacy and Tohoku Fact-ID examples pass independent review.
No expensive full-suite repeat is claimed for this focused milestone.

A persistent fake-Astra demonstration using the real preserved Tohoku bundle
completes eight retrievals, one captured draft and one host-finalized Human Review
assessment under offline_toho_astra_review/. It is a scripted interface proof,
not new LLM reasoning or a scientific experiment. All **998 previous
output files** match their baseline hashes, including all live runs and separate
recovery artifacts. Scientific algorithms, case settings and saved evidence are
unchanged. See preservation_receipt.json and the test XML/source pins.

## GitHub milestone ? manual fallback

The authenticated connector exposes no milestone creation tool. Its attempted
milestone lookup returned INVALID_ARGUMENT (unsupported endpoint), and gh is not
available. Existence could not be verified; no milestone or substitute issue was
created. This limitation does not authorize publishing code.

1. Open https://github.com/wen237/ionospheric-tec-anomaly-framework/milestones.
2. Search BOTH open and closed milestones for the exact title below. Reuse an
   existing match; do not create a duplicate.
3. If absent, choose New milestone, enter the title and description below, leave
   the due date blank, and create it once. Keep it OPEN pending researcher acceptance.

Title: **MVP-04 ? Reviewable Scientific Assessment & HITL**

Copy-ready description:

Develop a researcher-governed Scientific Assessment workflow that preserves LLM-generated drafts, performs deterministic evidence verification, supports bounded correction of engineering errors, and reserves scientific interpretation and execution authority for human review.

Completion criteria:
- Assessment Draft retained.
- Deterministic evidence validation maintained.
- Configurable maximum five revision attempts after the original draft (six drafts total); stop early on success, stagnation, oscillation or serious regression.
- Qualified scientific hypotheses preserved for review.
- Clear Human Review status and report.
- No automatic framework execution.
- Offline regression verification completed.
- Historical artifacts unchanged.
- Design and limitations documented.

The five-revision wording supersedes the earlier two-revision criterion following
explicit researcher clarification. github_milestone_handoff.json also contains
these exact fields. No arbitrary due date and no substitute issue.

## Limitations and stopping decision

Progress identity is conservative; a different but plausible repair may require
human review. Meaning locks verify exact rendered equivalence and identity, not
all scientific paraphrases or physical truth. Exhaustion can leave no valid draft;
those drafts remain unvalidated and visible. Malformed/incomplete model envelopes
may end without a usable draft; captured arguments and stop diagnostics are retained
where available. Byte/turn ceilings can stop before the revision ceiling. Host
finalization is per evaluation run, not a global database of scientific approvals.

This milestone is offline complete with the GitHub UI fallback above. Scientific
approval remains a separate researcher action. Development pauses here; no further
features, experiments or live evaluation are initiated.

Stop: MVP-04 ? Reviewable Assessment & HITL Offline Complete.
