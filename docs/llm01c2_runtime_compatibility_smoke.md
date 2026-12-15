# LLM-01C-2 controlled local compatibility smoke test

December 15, 2026. **NO-GO for Controller/CLI integration with the unchanged
adapter.** One authorized synthetic inference completed, but native tool-call
adaptation failed closed. No second inference, tool execution, repair or retry
was performed. A narrowly scoped protocol change requires researcher review.

Branch: `feature/llm-01c-1-ollama-adapter`, uncommitted. The existing adapter,
mock tests, scientific validators, authorization controls, Frameworks A-D,
Controller, CLI and GUI are unchanged in this substage.

## Runtime and model identities

Researcher-specified locations were resolved using PowerShell environment
variables, not literal percent-delimited directory names:

- Runtime: `$env:LOCALAPPDATA\Programs\Ollama-LLM01B\ollama.exe`.
- Historical records: `$env:TEMP\ollama-llm01b-v04022`.
- Existing model storage: `$env:USERPROFILE\.ollama\models`.

All locations exist. No installation, download, upgrade, PATH modification or
new model store was performed. The prior closeout recorded a stopped temporary
service, and no Ollama process/listener was present before authorized startup.

| Check | Observed result |
| --- | --- |
| Runtime client and live `/api/version` | `0.40.22`, matches LLM-01B |
| Original ZIP SHA-256 | `8c07d3b7cdc20d8d5a5e129b44f2001e1bd55a06623c448ddcfa91673103f0a8`, matches closeout and saved checksum |
| Installed executable SHA-256 | `617acbf666264a4cce56b068280261f3e21eda9cc8983dee124c3a2791c6d00f`, identical to ZIP member |
| Model | `qwen3:14b`, Qwen3 14.8B, GGUF, `Q4_K_M` |
| API-resolved model digest | `bdbd181c33f2ed1b31c972991882db3cf4d192569092138a7d29e973cd9debe8`, matches LLM-01B |
| Weight blob SHA-256 | `a8cc1361f3145dc01f6d77c6c82c9116b9ffe3c97b34716fe20418455876c40e`, verified over 9,276,184,896 bytes |
| Other local components | Config, template, license, parameters and original-manifest blob hashes/sizes verified |

The local tag file has SHA-256
`34f2ad9299a68690d6e7519d06a643457f48bb0da6728e8681224122ef617948`.
It adds a reference to the original manifest blob. The original layers and config
match that verified blob, and the live API resolves the historical digest above.
These different file hashes are not treated as equivalent digest definitions.
GPU support libraries were not individually rehashed; the executable and every
referenced model component were verified.

## Loopback, cloud and authorization

The researcher authorized starting the already verified isolated runtime through
the execution approval prompt. It was launched hidden, with child-process-only
environment settings: `OLLAMA_HOST=127.0.0.1:11434`, `OLLAMA_NO_CLOUD=1`,
`OLLAMA_MODELS` pointing to the existing store, `OLLAMA_CONTEXT_LENGTH=8192`,
`OLLAMA_NUM_PARALLEL=1`, and `OLLAMA_MAX_LOADED_MODELS=1`.

The ordinary sandbox denied Windows CIM listener inspection. The approved
read-only inspection confirmed one listener, `127.0.0.1:11434`, owned by the
started service PID 19440. Startup logs report `OLLAMA_NO_CLOUD:true` and
`cloud disabled: true`. `/api/tags` and `/api/show` identified the existing local
model, with no remote-model/remote-host selection. All runtime HTTP requests
used literal loopback and no proxy/redirect/fallback.

`/api/show` advertises thinking values `false` and `true` (default true).
The actual inference sent `think=false`, `stream=false`; the returned message
had no thinking content. This establishes the requested setting and returned
format, not an assertion about unobservable internal reasoning.

## Synthetic inputs and budget calculated before inference

Turn 1 offered only `synthetic_add`, with closed object schema and exact integer
enums `left=17`, `right=25`. Python would validate the call and return a fabricated
sum and explicit synthetic-only/false-authority fields. Turn 2 would offer only
`submit_synthetic_result`, requiring `sum=42`, `label="synthetic_only"`,
`scientific_approval=false`, and `execution_eligible=false`, with no extra fields.

| Setting or budget | Value |
| --- | --- |
| Explicit context / output limit | 8,192 / 256 tokens |
| Per-request timeout | 180 seconds |
| Request / raw-response caps | 16,384 / 4,096 bytes |
| Turn 1 serialized request | 893 bytes; 2 native messages |
| Turn 1 adapter admission units | 2,301; headroom 5,891 |
| Projected turn 2 serialized request | 1,362 bytes; 4 native messages |
| Projected turn 2 admission units | 2,898; headroom 5,294 |
| Turn 2 with reserved assistant-content allowance | 4,946; headroom 3,246 |

Admission uses the unchanged adapter formula: request bytes + 1,024 + 64 per
native message + reserved output tokens. The 2,048-byte assistant-content
allowance was an additional harness ceiling, not history truncation or repair.
Actual turn-2 budget would be rechecked before inference; it was never needed.
These preflight units are deliberately conservative and are not tokenizer counts.

## Actual live exchange and strict result

Exactly one `OllamaModel.respond(history, tools)` call used production transport,
with a passive observer retaining unchanged request/response bytes locally.
The observer delegated the original HTTP transport and did not change payloads,
normalization, validation, options or errors. `config` recorded provider `ollama`,
local inference, `live=true`, the verified model/digest/runtime declarations,
and zero retries. It was never labeled FakeModel or OpenAI.

The 444-byte native response contained:

```json
{
  "id": "call_k6de7mgs",
  "function": {
    "index": 0,
    "name": "synthetic_add",
    "arguments": {"left": 17, "right": 25}
  }
}
```

This is the complete tool-call object, not the entire response.
The adapter currently permits only `function` and optional `type` at that level.
It rejected the additional `id` field as `invalid_native_call`, before generating
normalized calls or returning an Agent response envelope. Offline examination of
the preserved bytes reproduces that exact rejection without inference. The
unchanged host structure checker finds zero issues in the native arguments;
the expected tool name, integer types and values are exact.

The field is legitimate: Ollama's tagged
[v0.40.22 API definitions](https://github.com/ollama/ollama/blob/v0.40.22/api/types.go)
define `ToolCall.ID` (`id`) and `Message.ToolCallID` (`tool_call_id`). It must be
handled deliberately, not removed to make this attempt pass.

| Acceptance item | Observed result |
| --- | --- |
| Native tool selection | Exactly one `synthetic_add`, exact typed arguments |
| Native completion | `done=true`, `done_reason="stop"` |
| Native usage | 242 prompt tokens, 0 cached prompt tokens, 29 generated tokens |
| Adapter strict normalization | **FAIL CLOSED: `invalid_native_call`** |
| Normalized Agent call IDs | Not produced; integrity/replay remains unverified live |
| Python fabricated tool execution | **Not executed**, because normalization failed |
| Canonical history/result replay | **Not attempted** |
| Turn-2 strict submission | **Not attempted** |
| Timeout or incomplete response | Neither observed |
| Retry, repair or fallback | None |

Wall time for the recorded attempt was 4.063 seconds; the native response
reports total 4.0534158 seconds and model load 3.3687938 seconds. The harness
exited normally after writing a failure record; exit code 0 is not a compatibility
pass. There was one native completed inference, zero accepted normalized calls,
zero tool executions, and zero replay inferences.

## GPU and effective context

- GPU: NVIDIA GeForce RTX 3090 Ti, driver 610.88, total 24,564 MiB.
- Startup selected CUDA; inference logs report **41/41 layers offloaded to GPU**.
- `/api/ps` and runner logs confirm effective context **8,192**.
- `/api/ps` reports loaded-model `size_vram=10489430015` bytes, equal to its
  reported loaded size; this is an allocation figure, not just weight-file size.
- Eight GPU samples, zero sampling errors: baseline **1,362 MiB**, peak
  **11,600 MiB**, peak GPU utilization **35%**. These are whole-device readings
  and include display/other workloads.
- The token counts fit the configured context/output ceilings; the second turn
  has no actual usage or context-retention evidence.

After diagnosis, only the owned service and verified `llama-server.exe` runner
were stopped. The first cleanup check paused without killing anything because a
Windows `conhost.exe` child was outside the runtime directory. Read-only identity
inspection identified it as the system console host; Windows handled that child.
Final verification found **zero owned service/runner processes and zero
port-11434 listeners**. GPU memory after cleanup was **1,320 MiB**.

## Verification, artifacts and commands

Before inference, the unchanged mocked adapter suite was executed:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_ollama_model.py -q -p no:cacheprovider
```

Observed: **101 passed, 0 failed, 0 skipped in 0.33 seconds**. This includes
the negative LLM-01B strict-format regression. LLM-01B remains: Basic Chat and
single Tool Calling passed; tool-result replay consumed correct values but failed
the strict output-format check. This substage does not replace or repair it.

All live inputs, passive wire captures, identity checks, GPU samples and helper
scripts are separate from research outputs, under the Git-ignored directory
`local-artifacts/llm01c2_runtime_smoke_20261215/`. Important records:
`identity.json`, `runtime_probe.json`, `listener_verified.json`, `preflight.json`,
`synthetic_inputs.json`, `actual_budget_1.json`, `wire_request_1.json`,
`wire_response_1.json`, `live_result.json`, `offline_audit.json`,
`loaded_after_attempt.json`, `gpu_samples.json`, `cleanup.json`, and server logs.
`live_attempt.started` prevents automatic rerunning of the live harness.

Executed local helpers, in order (paths relative to that directory):

1. `python -B preflight.py` (no HTTP).
2. `python -B verify_identity.py` (read-only hashes and saved records).
3. `& start_server.ps1` (only after execution approval).
4. Approved `Get-NetTCPConnection` ownership check, then `python -B probe_runtime.py`
   (`/api/version`, `/api/tags`, `/api/show`, `/api/ps`; no inference).
5. `python -B live_smoke.py` (exactly one inference; stops on first failure).
6. Approved owned-process identity checks and cleanup; `nvidia-smi` verification.
7. `python -B offline_audit.py` (preserved bytes only; no HTTP).

The helper invocations used `.venv\Scripts\python.exe`. No full-suite rerun is
claimed for LLM-01C-2: there was no adapter/scientific code change, and live work
stopped at the required compatibility-review boundary. The completed LLM-01C-1
regression result remains separately recorded in its report.

The only new reviewable repository document in this substage is this report.
The three pre-existing uncommitted LLM-01C-1 files remain unchanged. There are
no new Legacy numerical comparisons or research artifacts. No original research
inputs or Framework execution, cloud/OpenAI inference, downloads, scientific
validator changes, commit, push, PR or merge occurred.

## Minimal change proposed for researcher review; not implemented

1. Recognize optional native `tool_calls[].id` explicitly. Require a bounded,
   nonempty string; reject invalid, duplicate or reused IDs. Keep rejecting all
   other unrecognized fields and zero/multiple calls.
2. Preserve a supplied native ID as the normalized `call_id`, checking integrity
   against history and prior emitted IDs. Keep the existing generated-ID path
   for responses without native IDs.
3. Preserve that identity on replay through native assistant tool-call `id` and
   tool-result `tool_call_id`, retaining `tool_name` and all existing history.
4. Add mocks for captured native-ID responses, identity round trips, invalid/
   duplicate IDs and the legacy ID-absent path. Retain all scientific validators,
   schema/argument/completion/size checks, budgets and LLM-01B negative regression.

This is a proposed adapter/history conversion change, not a second Controller or
weakened validator. It has not been implemented or live-tested. After researcher
approval, implement and mock-verify only that change, then obtain authorization
for a fresh bounded synthetic replay attempt. Do not resume/relabel this failed
attempt or automatically retry it.

Additional limitations: this was one stochastic sample. The adapter exposes no
explicit seed/temperature settings and inherited model defaults (`temperature=0.6`),
whereas LLM-01B used seed 42 and temperature 0. No deterministic reproduction,
multi-turn reliability, Controller integration or scientific capability is
established. Adapter `config.provenance_verification` still says
`unverified_declarations`; the independent identity records provide the external
verification without changing that contract field.
