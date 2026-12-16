# LLM-01C-3A controlled Agent/CLI integration

December 15, 2026. Mocked integration only. No model service, inference, research
evidence access, Framework execution, installation or cloud call was performed.

## Git checkpoint

Verified branch: `feature/llm-01c-1-ollama-adapter`. Initial status contained exactly
the four expected adapter/test/report files and no unrelated tracked changes.
The requested focused local commit is:

`6fb2b9d1deebea7eeb756d655276a6c724d627a8`

It contains `src/agent/ollama_model.py`, `tests/agent/test_ollama_model.py`,
`docs/llm01c1_ollama_adapter_contract.md`, and
`docs/llm01c2_runtime_compatibility_smoke.md`. No local artifacts, binaries, models,
raw evidence or test logs were staged. No push, PR or merge occurred.
Subsequent integration changes remain uncommitted.

## Changed paths after the checkpoint

- `examples/run_afghanistan_mvp_agent.py`: explicit provider selection and bounded
  Ollama-specific configuration, with early validation of argument combinations.
- `src/agent/ollama_model.py`: additive declaration/verification and inherited
  sampling metadata in `config`; no transport or validation changes.
- `tests/agent/test_ollama_cli.py`: synthetic CLI/controller integration and failure tests.
- `docs/llm01c3a_cli_integration.md`: this report.

No Scientific Agent Controller, EvidenceTools, Fact Registry, assessment or
scientific validator, authorization control, GUI or Framework implementation was
changed. The CLI uses the existing `run_agent`/`save_run` and
`run_reviewable_agent` paths, without a second Controller or scientific workflow.

## Selection and operational configuration

`--backend {ollama,openai,fake}` selects a provider explicitly. Existing invocations
without this option retain their original behavior: `--live` selects OpenAI and
`--fake-script` selects FakeModel. There is no provider switching after failure.

Ollama requires `--backend ollama --live --model <explicit-local-model>`.
It rejects FakeModel scripts, OpenAI model profiles and legacy citation protocol.
Fact Registry V1 is explicitly selected before either controller runs. The normal
controller also retains its existing live Fact Registry enforcement; the
reviewable controller already requires Fact Registry V1.

Ollama-only options:

- `--ollama-endpoint`: defaults to the adapter's literal-loopback native chat URL;
  the unchanged adapter rejects credentials, remote hosts, redirects and other paths.
- `--ollama-num-ctx`: CLI default 8192, bounded by the existing adapter.
- `--ollama-num-predict`: CLI default 256, bounded by the existing adapter.
- `--ollama-timeout-seconds`: CLI default 180, no retries.
- `--ollama-model-digest` and `--ollama-runtime-version`: optional declarations,
  validated by the existing constructor, never represented as independent checks.

These options are rejected on other backends. Missing models and conflicting
selections fail before evidence I/O. Ollama construction is pure validation and
configuration: no startup, metadata probe, download or inference occurs then.
Evidence bindings, source integrity, fresh output paths, draft preservation,
controller budgets and human review retain their existing checks and order.

No actual scientific invocation is authorized by this report. A future separately
approved synthetic run would select the provider explicitly and use fresh synthetic
evidence/output paths, with a separately reviewed context/output budget.

## Saved provenance

Both existing save paths serialize the adapter's `config` unchanged. It records
`provider=ollama`, `inference_location=local`, explicit model (tested as
`qwen3:14b`), declared runtime version/digest, `adapter=ollama-native-chat-v1.1`,
context/output/timeout limits, `thinking=false`, `streaming=false`, loopback
transport and `max_retries=0`. Production transport is real model mode, never
FakeModel or OpenAI provenance. CLI text describes `--live` as real model execution
using the selected provider, rather than an external/OpenAI-only API call.

Added `identity_status` marks each identity field `declared` or `not_provided`,
and `independently_verified=false`. Existing `provenance_verification` remains
`unverified_declarations`. The CLI does not trust historical local pins as current
runtime verification or provide a switch to assert verification without evidence.

Added `sampling_configuration` records inherited runtime/model defaults, no
overrides, no explicit seed, and `effective_values=null`. Actual sampling values
are unknown without separately authorized runtime inspection; the CLI does not
invent a temperature from earlier runs. Independent verification remains an
external preparation requirement. The existing `live_model_called` artifact flag
describes configured live mode/attempt, not proof that a network request completed:
context admission can stop a request before transport. Consult the outcome and
adapter diagnostic when interpreting a failed run.

## Mock verification

Tests block socket connections and external model construction. Native response
bytes are mocked at transport while retaining the real Ollama class and its
production-mode configuration. Tests exercise both existing controllers, save
real temporary records from synthetic bundles, and verify false execution
eligibility (and false scientific approval in reviewable outcomes). No real
research bundles or scientific framework algorithms are invoked.

Focused command (numerical library environment set to one thread):

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_ollama_model.py tests/agent/test_ollama_cli.py -q -p no:cacheprovider
```

Observed final result: **168 passed, 0 failed, 0 skipped in 4.08 seconds**, exit 0.
This includes 145 adapter cases and 23 CLI cases. It covers explicit/legacy
OpenAI/Fake selection, Ollama construction/metadata, invalid combinations,
Fact Registry enforcement, fresh outputs, both controllers, timeouts, malformed
responses, unauthorized call names, no fallback, context rejection, and existing
native-ID/strict-format regressions.

An initial run reported 154 passes and 12 fixture setup errors because transitive
synthetic fixtures were not imported; explicit imports resolved those errors.
The next run reported 158 passes and eight failures because the complete Agent
schemas exceeded the small default context before mocked HTTP. Successful-path
tests now explicitly configure 65536 context/4096 output, and separate tests
assert the unchanged small default fails closed without transport. No validator
or admission rule was weakened. An intermediate CLI-only run passed 21 tests
before adding the two explicit context-rejection cases.

Broader regression command:

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_scientific_review_agent.py tests/agent/test_reviewable_assessment.py tests/agent/test_fact_registry.py tests/agent/test_submission_reliability.py tests/agent/test_scientific_semantics.py tests/agent/test_scientific_reasoning.py tests/agent/test_hard_evidence_soft_review.py -q -p no:cacheprovider --deselect=tests/agent/test_scientific_semantics.py::test_preserved_run04_wrong_roles_are_rejected_without_rewriting_history --deselect=tests/agent/test_scientific_semantics.py::test_astra_fake_sdk_full_cycle_with_primary_evidence_and_typed_observation
```

Observed: **264 passed, 0 failed, 0 skipped, 2 deselected in 184.72 seconds
(3:04)**, exit 0. Across the final focused and broader batches, 432 tests passed.
The two deselected cases
read preserved scientific evidence; they are excluded deliberately. No unfiltered
full-suite claim is made. Test artifacts are confined to pytest temporary paths.

## Remaining limits and recommendation

**CONDITIONAL GO for separately authorized LLM-01C-3B Synthetic Agent E2E.**
No live Scientific Agent evaluation was performed or authorized by this work.
The 8192-context/256-output CLI defaults are deliberately conservative and are
insufficient for the full schemas in these tests. The 65536/4096 configuration
used in mocks is not a GPU capacity recommendation or a verified live setting.
A fresh synthetic E2E preparation must measure the actual system/history/tool
schema admission budget and resource capacity, choose explicit limits, and fail
closed when the context cannot fit. Large evidence views may cause later turns
to exceed admission even when the initial turn fits. No history is truncated.

Complex Fact Registry and assessment schemas are not established as reliable
local-model outputs by the short prior arithmetic smoke test. Sampling defaults,
runtime/model identity, current cloud-disabled state, effective context and GPU
allocation require fresh external verification for a future live run. No scientific
authority follows from successful model output or deterministic validation.
LLM-01B's strict-format failure and LLM-01C-2's protocol failure are retained
unchanged in the checkpoint reports. Stop here before LLM-01C-3B or research use.
