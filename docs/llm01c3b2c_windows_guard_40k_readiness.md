# LLM-01C-3B-2C Windows guard correction and 40K readiness

December 15, 2026. Offline correction/verification only. **CONDITIONAL GO for a
fresh separately authorized single 40960-context synthetic E2E pilot.** The new
capacity configuration requires researcher review before live execution. No
Ollama service, metadata request, model loading, live pilot or inference occurred.

## Root cause and correction

The failed external script `local-artifacts/llm01c3b2b_live_pilot_20261215/execute_once.py`
called `Path(args[0])` for every `subprocess.Popen` audit event. Actual Windows
events supplied `executable=None` and a command-line string. `Path(None)` raised
TypeError before the GPU resource probe, HTTP inference or model loading. This
was not an Ollama, GPU, context, Fact Registry or Assessment failure.

The failed script and every one of the 27 files in its artifact manifest remain
byte-identical. It was not repaired in place or replayed. New execution code is
`examples/run_synthetic_pilot_guard.py`; its audit fence is
`src/agent/pilot_access_guard.py`. Importing the script performs no execution.
Its default mode only checks the frozen fixture and signed resource executable,
installs the actual fence and runs one read-only GPU query. Live mode additionally
requires `--execute`, a separate authorization record and new verified preparation.

The new GPU call uses an independently identified absolute
`%WINDIR%\System32\nvidia-smi.exe`, with an explicit `executable=` argument,
`shell=False`, fixed query/format arguments, approved working directory and no
caller-supplied environment. It never searches PATH. The fence accepts only:

- That exact executable, or `executable=None` with the exact absolute command.
- An exact argv list/tuple or Python's exact `list2cmdline` Windows string for
  that same fixed vector. There is no shell parsing or permissive basename match.

Other executable types, missing/bad argv, basename/PATH forms, shells, appended
flags/injections, alternate executable paths, changed environment and unrelated
working directories fail with explicit PermissionError. None is never converted
to Path. Filesystem and literal-loopback restrictions remain. DNS to other hosts,
UDP/bind operations and shell/process execution primitives are denied. A future
owned server log can be allowlisted for **read-only** access; no directory or
research-file permission is granted by that exception.

Independent PowerShell Authenticode verification returned **Valid**, signed by
**Microsoft Windows Hardware Compatibility Publisher** (the Windows WHQL publisher,
not an assumed NVIDIA certificate). SHA-256 of this executable:
`a070678c20a19bb16c9fe102e69e7cb26de16ef9e1582f36ed6bd91fd9489a96`.
Python independently rehashes the file against that saved pin. Only the explicit
NVIDIA/Windows WHQL publisher identities are accepted in the preparation record.
This is an externally verified signature record plus byte pin; Python does not
reimplement certificate-chain validation. Reverification is required for a new run.

## Changed files

- `src/agent/pilot_access_guard.py`: new strict resource/process/file/network fence.
- `examples/run_synthetic_pilot_guard.py`: new tested external execution entry point.
- `src/agent/synthetic_pilot.py`: approved operational capacity increases below.
- `tests/agent/test_pilot_access_guard.py`: event forms, negative cases, actual
  external-script GPU-only execution, and its exact context-shift log checker.
- `tests/agent/test_synthetic_pilot.py`: retained original cases, new larger valid
  draft/history boundary tests and actual over-8K rejection.
- `docs/llm01c3b2c_windows_guard_40k_readiness.md`: this report.

No Controller, Fact Registry, scientific validator/schema, EvidenceTools, CLI/GUI,
Framework or frozen fixture change. The fixture remains 2033 bytes, SHA-256
`6c2dce92c5e7b4fa4fc72ec75063413c2938508ef25761e8613b64e13931c35e`.
Older LLM-01C-3A changes remain uncommitted as before. No commits/pushes/PRs/merges.

## Recommended fixed capacity profile — implemented and mocked only

| Resource | Previous | Proposed/new |
| --- | ---: | ---: |
| Context | 32768 | **40960** |
| Output reserve | 8192 | **8192** |
| Draft argument cap | 4096 bytes | **8192 bytes** |
| Canonical history cap | 16000 bytes | **32768 bytes** |
| Native request cap | 22000 bytes | **30000 bytes** |
| Raw response/normalized envelope cap | 12288 bytes | **24576 bytes** |
| Timeout | 180 s | **180 s** |
| Evidence retrievals / draft revisions / model requests | 2 / 1 / 4 | **unchanged** |
| Per/cumulative raw results | 768 / 1536 bytes | **unchanged** |
| Per/cumulative published views | 1536 / 3072 bytes | **unchanged** |
| Feedback / assistant content | 1024 / 512 bytes | **unchanged** |
| Thinking / streaming / retries | false / false / zero | **unchanged** |

All new limits remain within the general host/adapter caps. No required field,
scientific schema or fact/role check is removed. The existing controller still
validates and finalizes all drafts and keeps scientific approval and execution
eligibility false. Valid but oversized output remains a Pilot Capacity Failure;
it is not shortened or silently repaired.

The 24000-byte trial history limit was insufficient: a complete second draft
caused `history_limit` after arrival. The Controller deliberately retains both
drafts before final validation. A 32768-byte canonical cap handles that legitimate
retained history, while the separate 30000-byte native request cap and exact
40960 admission check still constrain every model request. A final history state
is not automatically sent as another request. Arbitrary escaping or excess
content can still fail closed; there is no promise all schema-permitted outputs fit.

The complete schemas were included in actual offline requests through the
existing controller, including full five-tool Pre-Spatial definitions, complete
Draft schema, published Fact Registry views and generated feedback. Two retrievals,
one invalid draft and one corrected draft produced:

| Scenario | Draft bytes, first/final | Peak pre-request history | Final retained history | Peak request | Peak admission |
| --- | ---: | ---: | ---: | ---: | ---: |
| Larger substantive fabricated draft | 6339 / 6361 | 17726 | 24291 | 22756 | 32548 |
| Exact 8192-byte boundary | 8170 / 8192 | 19557 | 27953 | 24587 | 34379 |

The boundary fixture uses whitespace padding only to reach the exact byte cap;
the substantive specimen independently passes without padding. Both preserve
real Fact Registry citations and complete required fields. Feedback is 341 bytes;
cumulative raw results/views are 447/969 bytes. Both finish `validated` through
the original controller. This is mocked validation, not a live model result.

Admission is request bytes + 1024 + 64/native-message + reserved output tokens,
not equivalent tokenizer counts. With the maximum 30000-byte request and at most
nine native messages on this four-request path, admission is at most **39792**,
below 40960. The exact per-request checks remain authoritative. The measured
boundary path leaves **6581** admission units. No 65536 setting is selected:
historical Qwen3 metadata declares context **40960**; actual 40K execution remains
unverified. Output-token use/latency cannot be established from serialized bytes.

## Resource readiness and stop conditions

Historical 8192-context measurements: RTX 3090 Ti, 24564 MiB, all 41/41 layers on
CUDA, 1280-MiB f16 KV cache and 11594-MiB whole-device observed peak. With 40
layers, eight KV heads, 128 dimensions and f16 K/V, KV allocation is approximately
163840 bytes/token. Estimated KV/whole-device peak, scaling only that component:

| Context | KV estimate MiB | Device peak estimate MiB |
| --- | ---: | ---: |
| 32768 | 5120 | 15434 |
| 40960 | 6400 | 16714 |

These larger-context figures are **estimates**, not measurements, reservations
or upper bounds. Current offline resource-only measurement through the corrected
external script: 24564 MiB total, **1229 used / 23081 free**, utilization 27%.
No model was loaded. Other applications, graph/batch allocations, cache policy,
backend/driver and parallelism can change the actual demand.

New external live checks require **18432 MiB free before the initial load** and
**2048 MiB free thereafter**, before/after each request. They verify the loaded
model/digest and exactly 40960 context through `/api/ps`, and reject partial/CPU
allocation (`size_vram != size`). The first response cannot reach tools or
assessment until those checks pass. Layer-offload logs must independently show
41/41 GPU layers; no CPU fallback is authorized. An API/report mismatch is a stop,
not grounds for changing flags or retrying.

The owned server log is read incrementally from a pre-inference offset, with a
1-MiB cumulative engineering-log budget. Context-shift/truncation indications
(`context shift,`, `truncating input/prompt`, `input was truncated`, positive
`n_discard`) stop before accepting a response or sending another request. Merely
configuring `--context-shift --keep 4` is not a detected shift. Unknown logging
formats may evade these textual patterns, so absence of a marker is not a proof
of retention; exact replay, token counts and ample admission margin still matter.

Other stops: source/fixture/resource pin mismatch, unexpected loaded model or
preexisting allocation, insufficient VRAM, HTTP failure, timeout, incomplete or
malformed response, excess raw response/draft/history/tool/feedback/request budget,
invalid citation/assessment, retrieval after budget, or exhausted revision/request
capacity. Existing no-retry/fallback policies remain. Checks cannot preclude a
backend silently attempting offload during the first load; they detect and reject
it before accepting model output. No runtime-cache, CPU-offload or sampling
settings are changed to force success.

## Offline verification

Final command:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_pilot_access_guard.py tests/agent/test_synthetic_pilot.py tests/agent/test_ollama_model.py tests/agent/test_ollama_cli.py tests/agent/test_reviewable_assessment.py -q -p no:cacheprovider
```

**241 passed, 0 failed, 0 skipped in 4.89 seconds**, exit 0. This retains the
previous 205 pilot/adapter/CLI/controller cases and adds 36 guard/capacity cases.
No research-evidence cases were included; no full-suite claim. The real Windows
external script runs in a child Python process, installs the actual audit hook
and completes a signed GPU-only probe with zero model requests. It is not only a
library or AST simulation. Log-marker tests additionally execute the exact nested
checker extracted from that external source. Legitimate vector/string/None event
forms, shells/executable/argument/environment attacks, file/network denial,
capacity rejection and full draft retention are covered.

Initial candidate verification had 51 passes and one `history_limit` failure;
that motivated the final canonical-history cap, not any validator change. The
next combined run passed 234 cases, then 235 after the exact boundary test; final
241 includes log detection/read-only cases. None of these results is inference.

Also executed the actual external resource-only command directly:

```powershell
.\.venv\Scripts\python.exe -B -m examples.run_synthetic_pilot_guard --artifacts local-artifacts/llm01c3b2c_guard_readiness_20261215/offline_entry --resource-pin local-artifacts/llm01c3b2c_guard_readiness_20261215/resource_pin.json
```

Result: `mode=offline_resource_only`, `model_requests=0`, exit 0. Resource identity
pin, GPU measurement, fixture publication examples, larger/boundary mocked requests
and Controller artifacts are in `local-artifacts/llm01c3b2c_guard_readiness_20261215/`.
`readiness.json` contains complete per-request history/request/feedback/admission
values and final retained-history measurements; `source_pins.json` pins current
code/fixture; `artifact_manifest.json` inventories all preparation files.

## Exact proposal for one fresh live 40K pilot — not authorized here

1. Researcher reviews these implemented capacities and guard changes. Freeze new
   source/fixture/schema pins. Keep all old attempts untouched and allocate a new
   preparation directory plus a separate **nonexistent** execution-artifact path.
2. Reverify the standalone runtime/archive, local Qwen3 14B Q4_K_M weights/digest,
   runtime version 0.40.22 and signed resource executable. Confirm current free
   memory and no competing service. Start only the separately approved hidden
   service with existing model store, 127.0.0.1:11434, cloud disabled, context
   40960, one sequence and one loaded model. No warmup inference or download.
3. Confirm listener ownership and no loaded model, save inherited sampling values
   unchanged, source pins and limits. Write `live_preparation.json` beside the
   signed `resource_pin.json`, with verified model/runtime, model digest,
   fixture hash, `cloud_disabled=true`, `loopback_owner_verified=true`, current
   `limits`, source hashes and the owned `server_log` under that new preparation
   directory. These flags are declarations referring to independently saved
   verification evidence, not automatic cryptographic attestation.
4. After fresh explicit authorization, run **once**:

```powershell
.\.venv\Scripts\python.exe -B -m examples.run_synthetic_pilot_guard --artifacts <new-nonexistent-execution-directory> --resource-pin <new-preparation-directory>/resource_pin.json --execute --authorization <new-researcher-authorization-record>
```

5. Allow the existing controller to choose its tools under 2 retrievals / 1 revision /
   4 model requests. No valid calls are scripted. The external guard checks GPU,
   context/allocation, logs and pins before accepting output. Preserve exact raw
   bytes, Fact Registry publications, native/normalized IDs, token usage and verdict.
   Stop at any failed check; no output cleanup, retry or resource-policy adjustment.
6. Clean up only verified owned service/runner processes, confirm no listener and
   resource release, and report engineering versus Assessment success separately.

Current live provenance is not freshly verified because no service is contacted
in this stage. Sampling remains inherited/unpinned. The Python audit fence is not
an OS sandbox for the Ollama service. This is bounded synthetic engineering, not
evidence for real scientific assessment quality. Stop after this offline report;
no live execution, original research access, Framework calculation, model/runtime
installation, commit, push, PR or merge occurred.
