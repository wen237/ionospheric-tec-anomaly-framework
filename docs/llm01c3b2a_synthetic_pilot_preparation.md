# LLM-01C-3B-2A bounded synthetic pilot preparation

December 15, 2026. **CONDITIONAL GO for a separately authorized single live
Pre-Spatial pilot. No live inference or service startup occurred here.**

## Exact changes and frozen identity

- `src/agent/synthetic_pilot.py`: dedicated operational guards and fabricated
  evidence provider, delegating assessment lifecycle to `run_reviewable_agent`.
- `examples/fixtures/synthetic_agent_pilot_v1.json`: deterministic synthetic fixture.
- `.gitattributes`: disables text conversion for this one byte-pinned fixture,
  preserving its exact bytes across Windows Git checkouts.
- `tests/agent/test_synthetic_pilot.py`: offline guard and lifecycle tests.
- `docs/llm01c3b2a_synthetic_pilot_preparation.md`: this report.

The earlier four uncommitted LLM-01C-3A paths remain unchanged. No existing
Controller, EvidenceTools, Fact Registry, adapter, scientific validator, CLI/GUI,
Framework or historical failure record is modified. No commit/push/PR/merge.

Fixture: **2033 bytes**, including its LF terminator; SHA-256:
`6c2dce92c5e7b4fa4fc72ec75063413c2938508ef25761e8613b64e13931c35e`.
The code checks this byte hash before parsing. Independent raw hashing, strict
JSON/structure checks, unchanged input schemas, exact fabricated integer values,
false authority flags, publication through the actual Fact Registry, and exact
Fact-ID resolution were verified. No source paths, real events or raw data are
referenced. Fictional UTC labels in the interval tool are explicit in the question.

All five unmodified `definitions('pre_spatial')` tools are offered. Each tool has
one frozen synthetic argument combination and a complete precomputed fabricated
result; intervals outside the frozen pair stop explicitly. Nothing is synthesized
in response to an unrecognized model request. Results are 220–229 raw bytes and
481–490 published-view bytes. All published data retain their exact values.

For example, retrieving `get_temporal_summary` first publishes
`R1:d713b9bb4d4b1bec4dcd:02` for fabricated positive count 7. The manifest includes
valid observed-fact and narrative-token examples for every tool. Prefixes depend
on actual retrieval order: the model must use the delivered views, not assume R1
examples apply to another result. These toy counts are not scientific observations
or a reproduction of detector outputs.

## Execution and stop policy

`run_pilot` delegates to the **existing** reviewable controller with
`max_requests=4`, `max_revisions=1`. Full Draft schema construction remains inside
that Controller; no fields, definitions, descriptions or validation rules change.
The provider wrapper uses the real Ollama v1.1 model; tests inject byte responses.
Production transport requires an explicit external authorization record and
runtime-version/model-digest declarations. The declarations are not verification.

The model wrapper checks history, exact publication, cumulative feedback, serialized
request size and context admission before every adapter request. It checks returned
draft size and retrieval authority before allowing the Controller to dispatch.
The evidence wrapper validates exact tool/arguments, raw size, actual Fact Registry
view size and cumulative budgets **before** returning a result to the Controller.
On the next request, delivered views must equal those computed before publication;
missing, duplicate or substituted views stop. In-memory fixture content is rechecked.

The normal controller may still advertise evidence tools after two retrievals,
because its own retrieval ceiling derives from total requests. Those schemas are
not edited or hidden. Selecting a third retrieval stops with `retrieval_limit`
**before execution**. Unauthorized native names fail the adapter's existing
`invalid_native_function` check and are recorded explicitly. Unavailable fixture
arguments stop with `unavailable_synthetic_arguments`. After drafting starts,
the existing controller closes retrieval; unavailable calls fail closed.

Guard exceptions caught by the Controller retain its `model_adapter_error`
outcome plus a specific pilot diagnostic. Evidence-side guard exceptions terminate
the delegated run and are recorded in `pilot_record.json`, with no success claim.
Controller `history_limit`, `revision_budget_exhausted`, `model_budget`, integrity
or other rejection outcomes are preserved. No draft is repaired by Python. The
one allowed engineering revision uses only the existing Controller's feedback and
meaning lock; an invalid revised draft remains rejected. No transport retry occurs.

Raw synthetic request/response bytes are saved separately from normalized draft
files, Controller outcomes and pilot audit. Oversized/invalid draft bodies stopped
before Controller submission remain available in raw response artifacts. No
evidence is pruned, summarized, substituted or reinterpreted to fit a budget.

## Enforced ceilings

| Resource | Ceiling |
| --- | ---: |
| Evidence executions | 2 |
| Draft revision / draft calls | 1 / 2 |
| Total model requests | 4 |
| Raw result, individual / cumulative | 768 / 1536 bytes |
| Published Fact Registry view, individual / cumulative | 1536 / 3072 bytes |
| Draft argument string | 4096 UTF-8 bytes |
| Cumulative host validation feedback before another request | 1024 bytes |
| Canonical history | 16000 serialized bytes |
| Adapter request / raw response / normalized envelope | 22000 / 12288 / 12288 bytes |
| Assistant content per response | 512 serialized bytes |
| Context / output | 32768 / 8192 |
| Timeout | 180 seconds per request |
| Thinking / streaming / retries | false / false / zero |

These operational limits are stricter than the general adapter limits; they do
not change scientific schemas. A scientifically valid but over-budget draft is
rejected as a pilot capacity failure, not shortened. Feedback limits are checked
after the Controller generates feedback and before it can reach another model
request. No extra fifth request or third draft can escape the Controller and
wrapper limits. Requests can end earlier through abstention, validation or failure.

## Offline verification and measured complete path

Commands actually executed:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_synthetic_pilot.py tests/agent/test_ollama_model.py tests/agent/test_ollama_cli.py -q -p no:cacheprovider
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_reviewable_assessment.py -q -p no:cacheprovider
```

Final results: **191 passed, 0 failed, 0 skipped in 3.96 seconds**; **14 passed,
0 failed, 0 skipped in 0.31 seconds**, respectively. Total 205 passing cases.
No research-evidence cases were included; no full-suite claim is made.
An initial pilot-only run had 19 passes/one failure because a test's request-byte
ceiling was below the adapter's legal constructor minimum. That test now uses
the legal minimum while still forcing request rejection. An intermediate combined
run passed 188 tests before the final three ceiling/authorization cases were added.

Coverage includes two retrievals/one revision, insufficient evidence/abstention,
schema rejection, a third retrieval, unauthorized and unavailable tools,
malformed/incomplete responses, raw/view/cumulative/draft/history/feedback/request
limits, fourth-request exhaustion, independent fifth-request refusal, fixture
tampering, provenance, false approval/execution flags and live-authorization gates.
Existing adapter ID, strict-format and both controller CLI regressions still pass.

A deterministic local mocked preparation run completed through the actual
controller with two retrievals, 447 cumulative raw bytes, 969 view bytes, one
invalid draft and one validated revision. Both authority flags remain false.

| Request | History bytes | Wire request bytes | Admission units | Feedback bytes |
| --- | ---: | ---: | ---: | ---: |
| 1 | 8855 | 15303 | 24647 | 0 |
| 2 | 9609 | 16063 | 25535 | 0 |
| 3 | 10368 | 16830 | 26430 | 0 |
| 4 | 11947 | 16987 | 26779 | 336 |

Admission is the existing byte-based request + 1024 + 64/message + output reserve
formula; **not actual tokenization or GPU compatibility**. The complete mock path
leaves 5989 admission units. Every future request still checks its actual sizes.

Local-only artifacts:
`local-artifacts/llm01c3b2a_pilot_preparation_20261215/` contains
`fixture_manifest.json`, `source_pins.json`, `requests.json`, and `out/` with raw
synthetic wire bytes, Controller drafts/validation/outcomes and `pilot_record.json`.
The manifest also records schema/fixture hashes and publication examples.
`artifact_manifest.json` inventories preparation artifacts, excluding itself.

## Exact proposed live plan — requires separate approval

1. Review the source/fixture pins and these limits. Freeze a **new**, never-used
   pilot artifact/output directory. Do not reuse the offline `out/` directory.
2. Independently recheck the LLM-01B standalone executable/archive, local Qwen3
   14B Q4_K_M digest/template and actual runtime v0.40.22. Confirm no competing
   Ollama service; check current GPU free memory. Start only the approved service
   with literal loopback binding, cloud disabled, one parallel sequence and the
   existing model store. No download, upgrade or inherited external-provider path.
3. Record actual inherited sampling defaults, source/fixture pins, external
   verification evidence and the authorization record. Keep the adapter's
   `unverified_declarations` metadata honest; independent checks belong alongside it.
4. Call `run_pilot(new_output, live_authorization=<authorization record>,
   model_digest=<verified sha256 declaration>, runtime_version='0.40.22')` once,
   with **no injected transport**. This constructs the real local adapter with
   the frozen 32768/8192/180 configuration. The harness does not start the service.
5. Observe context/GPU allocation and preserve resource measurements externally.
   Stop on the first failed check; never automatically restart/retry the pilot.
   Maximum four inference requests, two retrievals, one model revision. Model
   choices are not scripted in live mode; early abstention is permissible and
   must not be reported as proof of retrieval/replay if no retrieval occurred.
6. Verify saved Fact IDs, exact returned values, draft verdict, meaning lock,
   phase/budget records and false authority flags. Report every failure as-is.
   Clean up only this test's verified service/runner and confirm listener/GPU release.

Remaining risks: 32768 has not been measured on this GPU; prior 8192 observations
only support an approximate 15.4-GiB whole-device estimate under linear KV growth,
not a reservation or latency guarantee. Tokenizer/template overhead and runtime
context shifting remain independently unverified. The harness enforces serialized
budgets but does not attest GPU memory or server behavior. Larger draft schemas
may defeat this local model even when byte admission fits. Sampling remains
inherited, with no fixed seed or claimed deterministic live reproduction. The
hard-pinned fixture is not research evidence; this harness does not exercise raw
scientific data readers, detector correctness or scientific causality.

No protected logic modification was necessary. Stop at mocked preparation;
historical LLM-01B/LLM-01C-2 failures remain unchanged and no live pilot is authorized
or started by this document alone.
