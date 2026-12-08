# MVP-04 repository closeout

Current architecture and publication review, December 3, 2026. Development is paused
for researcher review and PhD/thesis integration; this is not a new research MVP.

## Completed scope

| Milestone | Delivered responsibility |
| --- | --- |
| MVP-01 | Temporal evidence, quality and review-only candidate windows |
| MVP-02A | Explicit researcher window-selection records |
| MVP-02B | Controlled spatial interface and source/result provenance |
| MVP-03 | Bounded LLM-selected read-only scientific tools and assessments |
| MVP-04 | Preserved drafts, progress-aware revision and human-review endpoint |
| Reliability closeout | Draft-only phase transition, deterministic Fact Registry and role checks, interpretation advisories and explicit no-draft timeout recovery |

**Hard Validation for Evidence, Soft Review for Scientific Interpretation,
Human Authority for Scientific Decisions.**

Python checks structure, inspected Fact IDs, exact numbers, provenance, UTC bounds,
polarity, cluster identity, units, observation counts and spatial scope. Fabrication,
contradictory factual claims and unauthorized execution remain blocked. Causal or
predictive wording alone is nonblocking: it remains an unverified model interpretation
for human evaluation. Neither a valid draft nor model recommendation grants scientific
approval or experiment authority. Human approval is a separate action.

Ten model requests and eight retrieval attempts bound the ordinary reviewed workflow.
After evidence collection, Draft-only tools reserve room for an original draft.
Up to five engineering revisions are configurable, constrained by remaining request
capacity and progress checks. One final assessment is host-finalized; SDK retries
remain zero. The separate timeout recovery permits two new Draft-only requests,
zero retrievals, and an explicit 600-second Astra timeout. Its saved context is a
new request from inspected evidence, not server-side continuation.

## Scientific and live verification record

Afghanistan E2E-03 was previously researcher accepted with limitations. Tohoku real
A+B+C+D used confirmed settings, original saved historical inputs, corrected
n_init=10 and the single researcher-approved Cluster 1 positive March 1–10 window.
Its 240 UTC-hour interval contains 120 native two-hour observations. There is no
approved negative spatial experiment. These results are historical; none was rerun
for closeout. Case configuration is preserved and does not itself authorize execution.

The final full Tohoku live evaluation made eight successful evidence retrievals,
then timed out during the first Draft request. It remains
`abstained_no_assessment / model_adapter_error`, with no drafts. The researcher
subsequently invoked the separate saved-evidence recovery. Inspection of its saved
record confirms one new model request, one preserved draft, successful deterministic
validation, `ready_for_human_review`, and `scientific_approval=false`. This is not
one uninterrupted live end-to-end success and is not human scientific acceptance.

The private recovery record, draft, trace and exact source pins remain local. Offline
simulation tests establish controller/validator behavior; they do not replicate live
reasoning or supply scientific observations. Technical correctness cannot establish
unique earthquake causality, a physical mechanism or prospective prediction skill.

## Current versus historical documentation

This closeout and the main README describe the final responsibility boundary.
[The final architecture decision](mvp04_final_validation_architecture.md) explains
its design; [timeout recovery](mvp04_assessment_timeout_recovery.md) documents the
separate recovery path. Dated E2E-04, MVP and day5 reports preserve historical outcomes,
including failed attempts and superseded policies. Their launch commands and hashes
are historical records, not reusable authorization. Local machine prefixes are
redacted in publication copies; original local copies are retained privately.

## Publication inventory and security boundaries

The contribution includes 107 explicitly selected files: 82 Python source/test/example and case JSON files, plus 25 documentation/ignore files. Outputs, raw NPY/NPZ/CSV/GIM data,
plots, model conversations, credentials, local launch manifests, environments,
caches and private day5 reviews are excluded. No scientific input license is
assumed to permit redistribution. Published hashes/configuration identify evidence;
they do not supply the files or prove chain of custody.

Synthetic test paths are intentionally nonexistent and are not private machine paths.
Earlier already-tracked reproduction examples contain legacy local-path defaults;
these are not newly published configuration and require explicit researcher-local
input setup. Files requiring attention before manual reproduction are
`examples/reproduce_afghanistan_temporal_case.py`,
`examples/reproduce_afghanistan_spatial_visuals.py`, and
`examples/review_afghanistan_framework_d_windows.py`. No raw model trace or original draft is included in this PR.

## Verification

Executed on the closeout source:

- Local focused lifecycle, recovery, role and adapter checks: **113 passed**.
- Submission/presentation regression after a whitespace-only correction: **49 passed**.
- Clean publication copy, with no local outputs or scientific data: **2,377 passed,
  17 skipped, one expected simulated-cleanup warning**, exit zero, 648.16 seconds.
  Command: `python -B -m pytest tests --ignore=tests/agent/test_epz_evidence.py -q -p no:cacheprovider`.
- The unfiltered clean-copy run was interrupted during the EPZ parameter sweep;
  that module is explicitly excluded from the completed broader run. No unfiltered
  full-suite pass is claimed. Batches overlap; do not sum them as unique tests.
- Agent, case-workflow and spatial-preparation CLI `--help` checks exited zero.
- All **1,198** pre-closeout output files remain byte-identical. No paid model
  call or real Framework execution occurred during consolidation.

Skipped checks require undistributed local historical records, the original
Afghanistan paper mask, or the optional sibling weather toolkit. The warning is
an intentional filesystem-cleanup failure test, not a scientific calculation error.
Earlier passing counts in dated reports describe their own source checkpoints,
not this PR.
The initial clean-copy suite hit a missing undistributed Afghanistan paper-mask
fixture during import. An explicit absence skip corrects test portability without
altering the regression values. Six exact timeout-state tests similarly skip when
the original local run is absent; they run against the preserved local state.

## Repository and merge review

Remote main already contains PRs #1–#6, including E2E-03 and the scientific-reasoning
extension. The working branch originated at the pre-merge scientific-reasoning commit.
A new `agent/mvp04-closeout` branch incorporates current remote main with a merge
that preserves existing authorship and history. Historical development branches
are retained. Source/tests/configuration and documentation are reviewed separately.
No force-push, reset, automatic merge, tag, release or milestone closure is performed.

After researcher approval, use the PR's reviewed merge method on GitHub. Then:

```powershell
git fetch origin
git switch main
git merge --ff-only origin/main
git log -1 --oneline
# Confirm this is the approved PR merge commit; run the relevant checks.
# Replace placeholders only with a researcher-approved tag and verified commit.
git tag -a <RESEARCHER_APPROVED_TAG> <VERIFIED_MERGE_SHA> -m 'Scientific AI Agent MVP-04 research checkpoint'
git push origin refs/tags/<RESEARCHER_APPROVED_TAG>
```

The sequence is a recommendation, not execution authorization. Do not choose an
arbitrary semantic version. Update/close an existing milestone only after researcher
approval and demonstrated completion criteria; do not create a substitute issue.

## Limitations and deferred research

Original inputs and accepted artifacts are local prerequisites for exact reproduction.
Library-dependent K-Means initialization and upstream historical interpolation need
explicit provenance. Descriptive EPZ extrapolation at Mw9.1 is not independently
validated. Interpretation heuristics are incomplete; human evaluation remains
necessary even when deterministic evidence checks pass. Authentication/transport and
model compliance can still fail. Isolation and trusted authorization have documented
limits. Independent controls, prospective validation, attribution and thesis synthesis
are deferred research decisions, not new automatic experiments or feature commitments.

## Post-closeout verification update — 2026-12-08

After PR #7 was merged into main, the researcher independently executed one fresh, uninterrupted Tohoku 2011 Post-Spatial Astra High evaluation. Eight model-selected evidence tool retrievals and a ninth-request Assessment Draft completed within a single new Live Run. The original Draft was preserved and passed both technical validation layers without revision, reaching `ready_for_human_review`; an independent process outcome recorded `uninterrupted_workflow_verified=true`, zero automatic retries, no framework re-execution, and `scientific_approval=false`. It did not use the previous saved-evidence recovery. This adds a successful one-case live integration observation; it does not supersede the separate historical timeout/recovery accounts, prove scientific causality, or estimate repeated-run reliability. See [public verification summary](live_verification_20261208.md) and [beginner user guide](agent_user_guide.md). Original raw traces, model drafts, and evidence remain local to the researcher.
