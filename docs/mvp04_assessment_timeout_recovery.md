> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# MVP-04 Assessment Timeout Recovery — December 3, 2026

The original final evaluation remains `abstained_no_assessment / model_adapter_error`.
It retrieved eight views, transitioned to Assessment Draft, then recorded
`APITimeoutError`, `sdk_request_or_response_parse`, turn 9. No draft exists.
This is request-completion failure, not validation failure or a model decision
to abstain. The saved diagnostic has no underlying timeout cause, HTTP status or
request identifier. Connection versus read timeout cannot be distinguished.
Reasoning latency is not established as the cause. No provider request was made
to investigate it.

## Recovery decision and implementation

Recovery is feasible from the exact saved eight results and catalogs. Existing
continuation reconstructed those views, but labeled every restored state as
Targeted Revision, even without an original draft. It also lacked an explicit
recovery request budget. The minimal shared changes are:

- `src/agent/reviewable_assessment.py`: explicit `recover_no_draft` mode, source
  identity/catalog checks, pre-draft adapter-failure eligibility checks and bounded
  `max_requests`. Ordinary engineering continuation now rejects a no-draft state.
  Recovery starts in Assessment Draft with zero new retrieval allowance.
- `src/agent/scientific_review_agent.py`: optional explicit Astra 600-second
  timeout. Existing profiles retain their defaults. SDK retries remain zero.
- `tests/agent/test_timeout_recovery.py`: exact local-state fake-SDK recovery,
  fabricated citations, scientific-role mismatch, transport failure, late retrieval
  and ordinary-continuation rejection.

All eight views, including their Fact Registry catalogs, are restored into the
new request's explicit saved-evidence context. No tool retrieval repeats. Original
question and current validation instructions accompany that context. This is a
**new model request built from saved evidence**, not continuation of the original
server-side response or opaque reasoning state. It cannot recover output that
was never received. No missing observations or draft are synthesized.

## Exact reviewed limits

GPT-6 Astra high; Fact Registry v1; polarity alignment; reviewable assessment;
32,768 maximum output tokens per response; `store=False`; no parallel tool calls;
600-second SDK timeout; zero SDK retries. A numeric SDK timeout configures transport
timeouts, not a guaranteed total end-to-end wall-clock deadline.

This separate recovery has **two new model requests maximum**, zero new evidence
retrievals, one host-finalized assessment and the existing five-revision ceiling.
Only one revision can fit after its initial draft. The historical nine requests,
including the failed request, remain recorded separately; they are not relabeled
or erased. Manual execution of this new launcher is explicit recovery authorization,
not reuse of the failed full-run authorization. No framework tools are available.

## Verification and preservation

73 focused lifecycle, exact-state, phase-transition and scientific-semantic checks
passed; 40 adapter/envelope regressions passed. No full-suite pass is claimed.
The exact saved-state fake SDK reached `ready_for_human_review`, with one final
assessment and scientific approval false. Invalid citations and semantic roles
remained invalid; a transport error stopped after one request without retrying.
All eight original result bodies match the restored views and catalogs are checked
deterministically. No historical draft was repaired or invented.

All 1,180 pre-existing output files match the baseline byte-for-byte. The old launch
source pins differed only for the two intentional recovery source changes above.
The new review pins current runtime sources, virtual-environment Python, the local
runner and historical artifacts. Evidence source identities match the failed state.
Both case workflows retain the existing shared validation path and approved Tohoku
Cluster 1 positive March 1–10 window. No scientific algorithm or input changed.

Artifacts: `outputs/mvp04_timeout_recovery_20261203/`; see `final_tests.xml`,
`adapter_regressions.xml`, `review.json`, and `preservation_receipt.json`.
Offline runner verification and PowerShell syntax parsing passed. The live launcher
was not executed and the recovery destination remains absent.

## Researcher-controlled handoff

Destination: `outputs/mvp04_timeout_recovery_20261203/assessment_recovery_01/`.
Launcher: `outputs/mvp04_timeout_recovery_20261203/launch_recovery_once.ps1`.
SHA-256: `f6e09db65aef28464497639e9923c0f7cb07aa3840583033b91d688f79776fc6`.

The launcher verifies the manifest and runner; the runner checks pinned sources,
saved evidence and destination freshness before creating an exclusive attempt marker.
It saves raw drafts before validation, diagnostics, trace, assessment JSON/Markdown,
state and run record, with safe adapter diagnostics on failure and a separate process
outcome. Exit zero is not scientific success. Credentials are never displayed.

Use the same PowerShell session containing the API key, only after researcher review:

```powershell
$ErrorActionPreference = 'Stop'
$launcher = '.\outputs\mvp04_timeout_recovery_20261203\launch_recovery_once.ps1'
$expected = 'f6e09db65aef28464497639e9923c0f7cb07aa3840583033b91d688f79776fc6'
if ((Get-FileHash -LiteralPath $launcher -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) {
    throw 'Recovery launcher hash mismatch.'
}
& $launcher
```

600 seconds may reduce timeout exposure but does not fix an established underlying
cause or promise success. Any new failure is preserved without automatic retry.
No API call, real Framework execution, milestone or Git publication occurred.
Stop at Assessment Timeout Recovery Ready for Researcher Review.
