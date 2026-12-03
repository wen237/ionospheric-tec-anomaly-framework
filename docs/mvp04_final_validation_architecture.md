> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# MVP-04 Final: evidence validation and human-governed interpretation

Researcher decision, December 2, 2026: **Hard Validation for Evidence, Soft Review
for Scientific Interpretation, Human Authority for Scientific Decisions.**
This supersedes the earlier language-rejection policies, including rejection
of definitive causal or predictive prose solely for its wording. Earlier reports
remain historical records of their actual implementations and outcomes.

## Responsibility boundary

Python validates structure, inspected Fact IDs, exact saved values and provenance,
numerical bindings, typed polarity/cluster/unit/scope roles, approved windows,
experiment identities and execution boundaries. A wrong observation stays invalid.
An assertion that unexecuted D passed, or that a cited false framework check is
true, remains a deterministic inconsistency. No new scientific criterion is added.

The LLM supplies interpretations, mechanisms, competing explanations, uncertainty
and recommendations. These remain original model opinions for human evaluation,
even when strongly worded. The causal-language scanner, descriptive EPZ prose
checks and missing-method/support interpretation checks produce advisory notes.
They do not add hard validation flags, trigger compulsory paraphrasing, or imply
scientific approval. Silence from a heuristic does not verify interpretation.
Every interpretation is unverified whether or not the scanner recognizes it.

The researcher determines evidential sufficiency, scientific acceptance and any
future experiment authorization. Reviewable language grants no execution authority.
No experiment, measurement, approved selection or scientific algorithm changed.

## Minimal implementation

- `src/agent/scientific_review_agent.py`: keep hard evidence/consistency errors;
  collect interpretation-only notes separately; return explicit evidence-validation
  scope and `scientific_interpretation_verified=false`; update shared guidance.
- `src/agent/reviewable_assessment.py`: classify interpretation-only findings as
  scientific review; retain all existing evidence and meaning locks; write a plain
  Markdown human-review report alongside the existing JSON and raw drafts.
- Focused tests migrate only superseded interpretation-policy expectations. Fixed
  scientific numerical references and negative integrity tests are preserved.

The output separates verified observational evidence, original model interpretations,
alternatives, exploratory hypotheses, uncertainty, limitations, missing evidence,
advisory notes, recommendations and unresolved hard errors. Invalid drafts have no
verified-assessment section populated. Raw Fact-ID tokens and source references are
preserved; resolved citations remain in the deterministic audit.

## Lifecycle and budgets

Evidence Collection -> Assessment Draft -> optional Targeted Revision -> Human Review.
Every raw draft is saved before validation. A draft passing both hard layers becomes
`ready_for_human_review`, with `scientific_approval=false` and `execution_eligible=false`.
Python finalizes it once; no additional model final-submission request is needed.

Ten total model requests, eight retrieval attempts, configurable zero-to-five
revisions after the original draft, one final assessment, zero SDK retries. After
eight retrievals only the draft tool is offered. At full retrieval usage, request
nine can draft and request ten can revise once; five is a ceiling, not a promise.
Engineering progress, stagnation, oscillation, regression and meaning locks remain
unchanged. Interpretation strength alone consumes no revision budget.

No-reviewable-draft outcomes remain distinct from fabricated evidence and actual
unauthorized execution. A usable interpretation does not fabricate missing evidence.
Human scientific acceptance is always separate from technical reviewability.

## Historical replay and preservation

Results and source pins are recorded under `outputs/mvp04_final_20261202/`.

- Original Astra Run 02: exact Turn 9 submission and published catalogs pass the
  current hard checks; historical `flagged_abstention` is unchanged.
- Original MVP Run 02: exact raw draft, eight saved retrievals and original catalogs
  replay through the fake SDK/controller to `ready_for_human_review`, without any
  draft revision or scientific approval. Original `invalid_evidence` is unchanged.
- MVP Run 01: no draft exists. Replaying the original ninth retrieval stops at
  `tool_unavailable_in_phase`; no invented assessment is attributed to the model.
  The original `invalid_evidence / integrity_failure` remains unchanged.
- Luna Run 04: four semantic-role findings and two numerical-binding findings
  still reject the exact original submission. No wording exemption changes them.

The original MVP Run 02 recommendation remains `request_external_evidence`. Its
claim that the actual scientific acceptance-rule application was not supplied in
its inspected views is retained for researcher review. Prior manuscript crosswalk
material may help resolve that question without another framework execution.
Passing evidence validation does not decide whether PEIA identification is justified.

See `mvp02_workflow_replay/scientific_assessment.md` for the original reviewable
assessment example, `replay_summary.json` for outcomes, test XML/logs for executed
checks and `preservation_receipt.json` for the final byte-preservation verification.

Executed offline verification:

- Focused policy, Fact Registry, semantic, legacy/reviewable workflow and adapter
  checks: 353 passed (`focused_final.xml`).
- Final lifecycle and shared classification checks: 42 passed
  (`lifecycle_final.xml`), including all interpretation-only code categories.
- Remaining relevant Agent regressions: 372 passed
  (`relevant_regressions_final.xml`), including actual saved-replay tests,
  synthetic Afghanistan/Tohoku interfaces, single-experiment scope, source binding,
  adapter diagnostics and request/envelope controls. These sets overlap; their
  counts are not a unique-test total.
- A broad all-Agent attempt was interrupted during the unchanged EPZ binding
  parameter sweep; it is not a full-suite pass. The completed relevant command
  excludes that module and the two legacy/reasoning modules already covered by
  the 353 focused checks. No full-repository regression pass is claimed.

The first migration runs intentionally exposed old interpretation-policy
expectations; their failed logs/XML remain available. Those tests were updated
to the researcher's new policy. No fixed scientific result was changed to pass.
Final source/test hashes are recorded separately for readiness verification.

## Limits and live verification

Prose heuristics are incomplete and advisory. Typed scientific roles and local
binding checks cover deterministically recognized relationships, not all possible
scientific errors in unrestricted prose. Strong unverified claims can now reach
review deliberately; the human-readable report explicitly separates them from
verified observations. Human review is essential.

The final launcher is a fresh, single-use manual handoff using preserved Tohoku
Post-Spatial v2, Cluster 1 positive March 1-10, 2011; no negative window is approved.
It retains Astra high, Fact Registry v1, polarity alignment and reviewable mode.
Authentication/transport, stochastic tool choice, schema compliance and total
request capacity can still prevent completion. Local limits are not a monetary
ceiling; existing API Project spending controls remain applicable.

Technical live success means completing the evidence-grounded assessment lifecycle,
not agreement with a predetermined scientific conclusion. The launcher is not
executed during this work. No API call, real Framework execution or publication
occurs. Stop at the requested final readiness review.

## Final researcher handoff

All 1,120 pre-existing output files match the baseline byte-for-byte. Framework
source files, case configurations and all scientific evidence are unchanged.
Nineteen additional offline launch checks pass, including hash drift, consumed
destination and budget drift rejection. PowerShell parsing passes without executing
the script. The reviewed request resolves all 1,477 preserved Fact IDs and pins ten
evidence sources. Source/test pins are in `final_tested_source_pins.json`; reviewed
runtime source/evidence pins are in `live_preparation_v1/reviewed_launch.json`.

Fresh destination (not yet created):
`outputs/mvp04_final_20261202/live_preparation_v1/live_final_tohoku_01/`.

Launcher:
`outputs/mvp04_final_20261202/live_preparation_v1/launch_post_spatial_once.ps1`.

SHA-256: `f61c0bf32b9f0fd87521db4591ecd34468ac384dee21612c54796cd5bab73bb0`.

Use the same PowerShell session containing the researcher's API key. The launcher
checks its presence without displaying, hashing or storing the key, checks source,
evidence and payload hashes, uses the repository's pinned virtual-environment Python,
and exclusively creates an attempt marker before one invocation. Optional SDK
Organization/Project environment overrides may apply; only their presence is shown.
The SDK base URL is explicitly the OpenAI Responses endpoint. No credential value
is part of the reviewed request or evidence. The launch is not an authentication test.

Expected files: `draft_NN.arguments.txt` before each validation,
`draft_NN.validation.json`, `agent_trace.json`, `scientific_assessment.json`,
`scientific_assessment.md`, `draft_state.json`, `run_record.json`, and safe
`adapter_error.json` if an adapter failure occurs. Exclusive attempt and process
outcome sidecars are saved in the preparation directory. The launcher reports the
actual process exit code and saved outcome; exit zero alone is not scientific success.

```powershell
$ErrorActionPreference = 'Stop'
$launcher = '.\outputs\mvp04_final_20261202\live_preparation_v1\launch_post_spatial_once.ps1'
$expected = 'f61c0bf32b9f0fd87521db4591ecd34468ac384dee21612c54796cd5bab73bb0'
if ((Get-FileHash -LiteralPath $launcher -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) {
    throw 'Launcher hash mismatch; do not execute.'
}
& $launcher
```

Only the researcher executes this command. Do not retry a consumed attempt. No
stochastic-model success or predetermined scientific conclusion is promised.
