# LLM-01C-1: Ollama adapter contract and mocked verification

December 15, 2026. Implementation and mock verification only, on
`feature/llm-01c-1-ollama-adapter`, based on the current local `main`.
Both branch HEAD and local main resolve to
`3731e7e6786a2e3a168b6eb6c813fe280b6537c6`; no new commit was created.
No model inference, scientific case evaluation, model installation, OpenAI call,
CLI/GUI integration, commit, push, PR or merge is authorized by this substage.

## Architecture reviewed before implementation

The inspected modules are `src/agent/scientific_review_agent.py`,
`reviewable_assessment.py`, `scientific_evidence_tools.py`, `fact_registry.py`,
and their Agent tests, including submission reliability and reviewable lifecycle.
The handoff and MVP-04 closeout retain human scientific authority.

Both controllers call `model.respond(history, tools)`, with a public `config`
dictionary for operational limits and run provenance. The response is a dictionary:

```python
{
    "calls": [{"name": str, "arguments": str, "call_id": str}],
    "assistant_items": [dict, ...],
    "response_id": str | None,
    "model": str,
    "usage": dict | None,
    "response_status": "completed",
    "incomplete_reason": None,
}
```

`arguments` is one JSON object serialized as a string, never an argument object
at this boundary. Exactly one call is required. Each call has exactly the three
specified string fields, a unique ID of at most 128 characters, and at most
32 KiB of UTF-8 arguments. The controllers measure assistant-item and history
sizes, check completion, enforce offered tools/phases/budgets, dispatch read-only
evidence, register Fact IDs, and validate submissions locally. Reviewable mode
preserves submitted draft arguments before assessment validation and host-finalizes
a valid draft once, with scientific approval and execution eligibility false.

History starts with system/user messages. Controllers append returned
`assistant_items` verbatim, then append
`{"type":"function_call_output","call_id":...,"output":...}` for retrieved
evidence or draft validation feedback. Further system messages close retrieval
and constrain drafting. Fact Registry views are already encoded in output strings;
the adapter must not summarize, truncate, repair or reinterpret them.

## Public interface and transport

`src.agent.ollama_model.OllamaModel(model, *, endpoint=..., model_digest=None,
runtime_version=None, num_ctx=65536, num_predict=4096, timeout_seconds=60,
request_bytes=262144, response_bytes=65536, transport=None)` implements that contract.
`respond(history, tools)` is synchronous, serial-use only. Import/construction
does not contact a service. Tests inject
`transport(endpoint, body_bytes, timeout_seconds, max_response_bytes) -> bytes`.

Production transport uses stdlib `http.client` directly, only POST `/api/chat`
on HTTP `127.0.0.1`, `::1`, or `localhost` with an explicit port. `localhost`
is mapped to literal loopback without DNS. Credentials, query strings, fragments,
non-chat paths and other hosts/schemes are rejected. Environment proxies are not
used. Every status other than 200, including redirects, fails; there is no retry,
redirect follow, cloud endpoint, SDK fallback, tag lookup, pull or installation.
Known cloud model names are rejected. The transport requires uncompressed JSON,
checks declared and actual response lengths, and reads at most the response cap
plus one byte. A deadline shuts down the connection, including slow header/body
reads; connect time is deducted from the remaining budget.

| Limit | Default | Allowed maximum |
| --- | --- | --- |
| Whole serialized request | 256 KiB | 256 KiB |
| Original Agent history | 128 KiB | 128 KiB |
| Raw response and normalized assistant envelope | 64 KiB each | 64 KiB each |
| Function arguments | 32 KiB | 32 KiB |
| Context (`num_ctx`) | 65,536 | 131,072 |
| Output (`num_predict`) | 4,096 | 8,192 |
| Request deadline | 60 seconds | 600 seconds |

Non-streaming `stream=false` and `think=false` are always sent. There is no
OpenAI tool-choice or encrypted-reasoning equivalence. Exactly one offered tool
is enforced on the returned response, not promised by Ollama. Provider `strict`
is not forwarded as a native schema feature; deterministic host validation remains
authoritative and unchanged.

Context admission requires serialized request bytes + 1,024 template reserve +
64 per message + reserved output tokens to fit `num_ctx`. This intentionally
conservative byte-token estimate can reject inputs that would fit a tokenizer.
It never prunes history. Returned prompt/output token counts, when present, are
checked against the configured limits. This is not a proof of the runtime's actual
tokenization, template overhead, effective context allocation, or absence of server
truncation. Those require explicit runtime/model verification before evidence use.

## Mapping rules

| Agent representation | Native Ollama representation |
| --- | --- |
| Flat function definition | `{type:"function",function:{name,description?,parameters}}`; entire parameter schema deep-copied unchanged |
| System/user/assistant string message | Same role and exact content string, in order |
| Normalized assistant message + function call | Assistant content plus one `tool_calls` entry containing the name and decoded argument object |
| `function_call_output` | `role:"tool"`, `tool_name` resolved from the pending call ID, exact output string |
| Native call argument object | Deterministic compact JSON string: sorted keys, ASCII escaping, no NaN/Infinity; scalar/list/object types and JSON numeric values retained |
| Native response | One normalized call, assistant message item (including exact content), and function-call item with the same validated native ID or generated fallback ID |
| `done=true`, `done_reason="stop"` | `response_status="completed"`, `incomplete_reason=None`; all other/missing statuses fail |
| Native token counts | Provider-specific `usage.prompt_eval_count` and `usage.eval_count`; absent counts remain absent, no fabricated totals |

Current ID behavior (LLM-01C-2A, adapter `ollama-native-chat-v1.1`): optional
native `tool_calls[].id` must be a nonempty, nonblank string of at most 128
characters. A valid native ID is preserved exactly as Agent `call_id`.
If absent, IDs remain `ollama_<random adapter-session namespace>_<monotonic sequence>`.
The sequence advances for native and ID-absent candidate responses. IDs seen in
valid supplied history or emitted by this adapter are retained for the adapter's
serial conversation lifetime. A candidate colliding with either set is rejected,
including mixed native/generated collisions; there is no regeneration or retry.
This retains protection when callers supply shortened histories. Native IDs are
provider-selected and are not asserted globally unique across independent runtimes.
Native optional `type="function"` and function `index=0` remain recognized.
Replay emits assistant tool-call `id` and tool-result `tool_call_id`, both equal
to Agent `call_id`, while retaining `tool_name`, argument values, content and order.
Only one pending call may exist. Duplicate IDs, unmatched/duplicate/missing results,
parallel calls, and history with unrecognized fields or non-string message content
fail before transport. OpenAI reasoning/message-block formats are rejected rather
than silently discarded. Saved-evidence recovery remains the existing controller's
explicitly authorized new request; this adapter adds no continuation controller.

The native accepted response fields are explicitly enumerated in the adapter;
unknown fields, duplicate JSON keys, invalid UTF-8/JSON, nonfinite argument values,
nonempty thinking, unexpected tools, incomplete/partial responses and oversize
envelopes fail closed. Ordinary assistant prose is preserved alongside a valid
call; prose alone is not a successful contract response. Transport/provider errors
are replaced with bounded adapter-owned codes. Diagnostic and exception text do
not include response bodies, prompts, evidence, endpoints, credentials or paths.

## Provenance and boundaries

`config` records provider `ollama`, intended inference location `local`, explicit
model, optional digest/runtime version, context/output settings, thinking/streaming
disabled, transport identity, retry count zero, and adapter `ollama-native-chat-v1.1`.
Digest/version use `provenance_verification="unverified_declarations"`; missing
values are null. `/api/chat` does not attest digest/version, so this substage does
not claim the supplied name resolves to a verified local weight artifact. Mock
transport has `live=false` and a test-transport label, still provider `ollama`.
Production transport has `live=true`, never FakeModel or OpenAI provenance.

EvidenceTools restrictions, Fact Registry, assessment structure/roles/polarity,
source rechecks, draft preservation, turn/retrieval/revision budgets and final
human review stay in their existing modules. No scientific code or Legacy/Modern
Framework A-D path is changed. No new dependency, Agent Controller, CLI or GUI
is introduced.
Accepted draft-call arguments reach the existing preservation/validation path
unchanged in JSON meaning, including schema-invalid drafts. A rejected native
transport/protocol response returns no draft; the controller stops at
`model_adapter_error` with its existing no-draft behavior. Raw rejected bodies
are not placed into diagnostics or silently recovered.

## Verification record

Executed focused command:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_ollama_model.py -q -p no:cacheprovider
```

Final adapter result: **101 passed, 0 failed, 0 skipped in 0.36 seconds**, exit 0.
Earlier focused reruns as coverage was added also passed (87, 88, and 98 tests).
The first attempt reported 86 passed and two setup errors before short test IDs
were introduced. No test run with those errors is represented as a pass.

Combined regression command:

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
.\.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider --ignore=tests/regression/test_afghanistan_clustering_regression.py
```

Observed result: **2,644 passed, 3 skipped, 0 failed, 1 warning in
1,079.67 seconds (17:59)**, exit 0. This includes the final 101 adapter tests and
existing Agent regressions. The warning is the existing intentional simulated
cleanup failure in `tests/workflow/test_stage2_runner.py`.
This is the stated excluded-case run, not an unfiltered full-suite claim.

The initial adapter run had a Windows test-setup path-length error caused by a
65 KiB payload in a parametrized test ID; explicit short IDs resolved it.
Separate Agent and remaining-suite attempts were interrupted after observing
64 numerical-library threads in each process and slow progress. They have no
completed pass/fail totals. A combined replacement run sets `OMP_NUM_THREADS=1`,
`OPENBLAS_NUM_THREADS=1`, and `MKL_NUM_THREADS=1` for its process environment.
No scientific parameters or tests are changed by these resource settings.

The original local paper-mask fixture is available, but
`tests/regression/test_afghanistan_clustering_regression.py` is excluded from the
broad run to avoid opening original research data or rerunning the case.
There is no new Legacy numerical comparison: all Framework and Legacy pathways
are unchanged, and synthetic test outputs are not research results.

Exact added files:

- `src/agent/ollama_model.py`
- `tests/agent/test_ollama_model.py`
- `docs/llm01c1_ollama_adapter_contract.md`

No existing tracked files changed. Git branch/HEAD and status were checked;
the existing Agent/controller/validator and Framework paths have no diff from
main. Test-generated lifecycle files reside in pytest temporary directories;
no new research output, raw data, image or cache is included in the change.
No new dependency or unresolved test failure remains. Integration with an actual
runtime and scientific evaluation remain outside this substage.

Stage LLM-01B remains: Basic Chat and single Tool Calling passed; tool-result
replay consumed the correct values but **failed the strict output-format check**.
`test_llm01b_strict_format_failure_remains_negative` is a synthetic negative
regression for that failure class, not a claim of exact historical transcript
replay or a repaired live result. Correct evidence values returned as plain prose
without the required tool call are rejected.

## LLM-01C-2 recommendation

Proceed only after researcher review of this implementation and separate explicit
authorization for a small local protocol smoke test using synthetic nonresearch
values. Verify the exact installed runtime version, local model digest/template,
cloud-disabled runtime configuration, `think=false` support, effective context
limits/no truncation, completion enums and tool replay on that installation.
Loopback confinement governs the client connection, not an independently managed
server's egress or model-alias resolution; local-only serving must be verified.
Do not infer runtime v0.40.22 compatibility solely from current documentation or
these mocks. Capture strict-format failures without automatic retry or validator
changes. CLI/GUI integration and scientific cases remain separate future work.

Protocol references consulted: [Ollama Chat API](https://docs.ollama.com/api/chat)
and [native tool calling](https://docs.ollama.com/capabilities/tool-calling).
These are current documentation, not verification of the researcher's installed
runtime. No inference endpoint was contacted for this review.

## LLM-01C-2A native-ID fix and mocked verification

The researcher approved this isolated follow-up after LLM-01C-2. The previous
live attempt remains a protocol failure: a legitimate native tool-call object
contained `id="call_k6de7mgs"` alongside `function`, and v1 rejected it with
`invalid_native_call`. The tagged v0.40.22 API defines native `id` and
`tool_call_id`. In v1.1, that same synthetic response normalizes successfully
under mocks, preserving the ID. This is not a relabeling or rerun of the live
attempt; see [the unchanged historical smoke report](llm01c2_runtime_compatibility_smoke.md).

Changed paths for this substage:

- `src/agent/ollama_model.py`: explicit optional native-ID validation, shared
  128-character ceiling, lifetime observed/emitted ID set, native-ID preservation,
  generated-ID collision checks, and replay ID fields; implementation identity v1.1.
- `tests/agent/test_ollama_model.py`: inline exact synthetic captured response,
  native round trip, ID-absent fallback, boundary/type/reuse/history/mixed-collision
  cases, duplicate results and exact-one-call cases, negative responses with and
  without native IDs, and controller integration for both paths.
- `docs/llm01c1_ollama_adapter_contract.md`: current mapping and this verification record.

No other source or test files changed. In particular there are no Controller,
EvidenceTools, Fact Registry, scientific validator, authorization, CLI/GUI or
Framework changes. Scientific approval and execution eligibility remain false.
All existing unsupported-field, completion, size, context, schema and no-retry
checks remain in place. The LLM-01B strict-format negative regression remains.

Focused command:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_ollama_model.py -q -p no:cacheprovider
```

Observed: **145 passed, 0 failed, 0 skipped in 0.44 seconds**, exit 0.

Relevant Agent regression command (single-thread numerical-library environment):

```powershell
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_scientific_review_agent.py tests/agent/test_reviewable_assessment.py tests/agent/test_fact_registry.py tests/agent/test_submission_reliability.py tests/agent/test_scientific_semantics.py tests/agent/test_scientific_reasoning.py tests/agent/test_hard_evidence_soft_review.py -q -p no:cacheprovider --deselect=tests/agent/test_scientific_semantics.py::test_preserved_run04_wrong_roles_are_rejected_without_rewriting_history --deselect=tests/agent/test_scientific_semantics.py::test_astra_fake_sdk_full_cycle_with_primary_evidence_and_typed_observation
```

Observed: **264 passed, 0 failed, 0 skipped, 2 deselected in 198.42 seconds
(3:18)**, exit 0. Together with the focused run, 409 tests passed across the two
non-overlapping executed batches. An initial invocation without deselection was
interrupted in the first synthetic module before the
preserved-evidence cases; it has no completed total. The two cases are explicitly
excluded to honor the prohibition on accessing research evidence. No full-suite
or live-inference pass is claimed in this substage.

Recommendation: **CONDITIONAL GO for a separately authorized fresh synthetic
live replay test**, conditional on researcher review of this fix. Mocked round
trips do not establish actual multi-turn inference, context retention or runtime
ID behavior. Runtime/model provenance declarations remain unverified inside the
adapter; the earlier independent identity checks are historical and require
rechecking for a future live run. The conservative context estimate, provider
sampling defaults and absence of an explicit seed remain unchanged. This
substage starts no service, calls no model/cloud provider, reads no research
inputs, and performs no installation, output repair, commit, push, PR or merge.
