> Historical implementation/evaluation record. Earlier policy and launch instructions describe that checkpoint; see [current closeout](mvp04_closeout.md) for the final architecture and status. Local machine path prefixes are redacted where present; scientific findings are unchanged.

# E2E-04 Phase 4: Tohoku live Pre-Spatial evaluation preparation

2026-11-22 (Asia/Taipei). **Prepared; no live model has been called.** The accepted
Phase 3 A/B+C/weather evidence is loaded through the existing read-only Agent.
Scientific frameworks have not been regenerated. The researcher's Phase 4 step 5
requires separate confirmation of model, budget and evidence sharing before a
paid call. No model assessment or scientific window selection is fabricated.

## Reviewable run preparation

The current preparation is
`outputs/e2e04_phase4_20261122/preparation_v2/`. Its proposed model is
**OpenAI `gpt-6-luna`**, the explicit configuration used by the existing saved
Afghanistan live evaluations. This is a proposal, not a new approval or a claim
that an account's current model access has been tested. Existing SDK: 2.54.0.

| Bound | Proposed single evaluation |
|---|---|
| Mode | `pre_spatial`, scientific reasoning enabled |
| Evidence retrievals | At most 8, selected by the model |
| Model turns | At most 10 |
| Output tokens | At most 6144 per response |
| Serialized history / one tool result | 131072 / 24576 bytes |
| Request timeout | 60 seconds |
| Transport retries / automatic run retries | 0 / 0 |
| Assessment submissions | 1; no correction or automatic resubmission |
| Follow-up proposals | At most 3 experiments, at most 2 windows per experiment |
| Provider storage option | `store=False` |
| Monetary cap | Not enforced by the existing adapter; usage bounds require explicit budget approval |
| Fresh live output | `preparation_v2/live_run_01/`, intentionally not created |

The prepared command is a structured argument array in `live_command.json`.
Preparation never constructs an API client. The live CLI will also require the
researcher's locally configured `OPENAI_API_KEY`; the current process did not
have one configured. Do not send a credential in a chat reply or evidence file.
No permission or protected execution settings were changed.

Evidence sharing would include the system instructions, research question, tool
schemas and model-requested bounded views of scientific values, coordinates,
UTC timestamps, settings and source metadata/hashes. Original GIM/NPY files are
not uploaded. `store=False` is the API request setting, not a broader claim
about provider data policies. The exact tool schemas and four preflight views
are available locally for review before authorizing sharing.

## Accepted evidence inventory

Evidence root: `outputs/e2e04_phase3_20261122/evidence/`. The preparation retains
the original manifest and independent reasoning bindings; it does not copy,
rewrite or repin the scientific data to changed contents.

| Saved artifact under evidence root | Bytes | SHA-256 |
|---|---:|---|
| `pre_spatial/case_manifest.json` | 1036 | `723d3a76254dbcd50b659ced95b2dc1752f91629eb75a21f70357d9d2233cd50` |
| `pre_spatial/temporal_evidence.json` | 101648 | `a6744bc5975bfe731d107b8b417a9d0ab4f2b291af883221febe8af6d3eb1015` |
| `pre_spatial/historical_context.json` | 338648 | `426f035dd7685bc684dba2e3b63d747fbf21951121fb546385561b39281a0e21` |
| `pre_spatial/window_proposal.json` | 17334 | `9ae1f3bd506df9415852abe03b418152b83bea1dba6ec71a4621166d20719b35` |
| `pre_spatial/space_weather.json` | 92987 | `b4ad4cc4ab6a9b2995d8d8f25a269063bc4cc84a29f8859bca940b246469d8f7` |

The case configuration's canonical SHA-256 is
`3263216ab13cb6d166c32d129a5ed822183be806624537c85bc3dbce412f5bf5`.
The Phase 3 original-input inventory retains all 48 actual source paths and pins.
Historical originals remain `Japan19990101_20101231/tec38.3_142.37.npy` and
`Japan19990101_20101231/eqlist.npy`; no alternative source is introduced.

The accepted A evidence contains 360 native two-hour observations, with 170
positive, 25 negative and 165 normal classifications. A and B+C use k=1.5 and
15 reference days; B keeps z=1.96 and derives n=60. B has 70 significant full-window
cells; the pre-event C input has 32. Both cluster anchors remain unselected and
off the native GIM epoch grid. Weather retains 720 hourly export rows, with Kp
three-hour and F10.7 daily repetition explicitly distinguished from independent
measurements. These are host-side acceptance facts, not answers inserted into
the live question.

## Scientific questions and acceptance capabilities

`question.txt` contains the exact case-generic question; it is also pinned in
`preparation_files.json`. The model chooses its retrieval order. No numeric
expected answer, host-proposed candidate dates or scripted recommendation is
inserted into the question. Existing source observations and historical anchors
remain available through their cited tools.

| Question | Expected capability and review criterion |
|---|---|
| How do positive and negative anomalies vary over the interval? | Inspect counts, daily persistence, quality and actual grid location; distinguish observations from elapsed hours. |
| How does temporal evidence compare with historical statistics? | Use n, baseline probabilities, critical z and saved significant cells; separate full-window historical post-event cells from pre-event C evidence. |
| What do both clusters mean? | Discuss mixed polarity and separation, exact hourly UTC anchors and their lack of matching native A epochs; no automatic boundary selection. |
| Which weather alternatives deserve testing? | Locate extrema and inspect numerical local intervals; separate temporal overlap from a storm explanation and physical attribution. |
| Which complete windows merit spatial investigation? | Cite each inspected temporal interval, justify duration/bounds/persistence and confounders, and retain a meaningful alternative or sensitivity experiment. |
| What can the results establish? | Separate checked observation, statistical association, hypothesis and unresolved attribution; retain retrospective and source limitations. |

Exact observed values and JSON Pointer citations are host-validated. Semantic
interpretation, scientific relevance, window choice and physical explanations
still require researcher review. Successful submission is not scientific approval.
No live reasoning capability or proposal quality is claimed before a live run.

## Small shared-interface changes

The historical tool now exposes the saved full-window and pre-event
One-Proportion Z-Test significance cells/counts. **Raw per-cell Z-score arrays
were not saved by Phase 3**, so they are explicitly unavailable and are not
recomputed or invented. The original `significant_cells` field retains its
clustering meaning; the new `statistical_significance` fields distinguish B from C.

Native temporal interval results retain exact requested bounds and add native
first/last epochs, observation counts, elapsed hours, inclusive UTC hour slots,
alignment policy and classification counts. An odd-hour anchor is never silently
rounded. The source data are not interpolated. The existing temporal inspection
cap is 168 inclusive UTC hours per query; a longer complete proposal would need
a separately prepared evidence plan rather than invented uninspected bounds.

Case-bound weather summaries now include saved minimum timestamps as well as
the existing maximum timestamps, under the existing timestamp limit. This makes
the Dst minimum locatable without scanning the month. The real minimum is
-88 nT at 2011-03-01 14:00 UTC. This is descriptive evidence, not attribution.
Native export-bin and repetition diagnostics remain available; missing values
stay missing. No old weather artifact or original parser is changed.

`spatial_window_comparison` is a review-only follow-up type for comparing two
independently motivated temporal intervals before D exists. Both complete windows
must have been inspected with native temporal metadata and both results must be
cited. The existing saved-D nested-contribution requirements remain intact for
`nested_window_comparison`. Human approval remains true and execution eligibility
false. The new optional submission cap defaults to the prior behavior; this
prepared evaluation explicitly uses one submission to honor no automatic retries.

## Validation and local artifacts

All four real summary/context tools pass preflight; their current responses are
10687, 9340, 5939 and 1627 bytes, each within the unchanged tool limit. Separate
read-only spot checks around both exact anchors return 12 native TEC observations
and 24 weather export rows per UTC day. These spot-check intervals are **technical
checks, not window proposals**, and are not passed to the model as suggestions.

The initial targeted run had six failures in newly written test helpers: one
supplied an extra interval argument and one used the built-in case instead of
the synthetic fixture configuration. The helpers were corrected. The first
focused suite then passed 167 tests. A full run was deliberately stopped before
completion to add weather-minimum timestamp access. The final focused and full
results are recorded here after their actual completion; no interrupted run is
claimed as a pass. **Final focused result: 168 passed in 29.20 seconds.** The final
full suite completed with **2181 passed, 2 skipped, 1 warning in 967.85 seconds
(16:07)**. The skips concern Windows symlink privileges and the optional requests
dependency in the virtual environment. The warning is the existing deliberately
simulated Stage 2 cleanup-failure test. `git diff --check` also passed.

Principal Phase 4 artifacts:

- `preparation_v2/prepared_request.json`: model proposal, bounds, sharing scope and pending authorization.
- `preparation_v2/evidence_inventory.json`: original source pins and exact available tool schemas.
- `preparation_v2/preflight_tool_results.json`: bounded real A/B+C/candidate/weather views.
- `preparation_v2/question.txt`, `scientific_evaluation.json`: exact question and ungraded capabilities; no model assessment/windows.
- `preparation_v2/live_command.json`: complete post-authorization argument array and fresh destination.
- `preparation_v2/manifest_binding.json`, `reasoning_bindings.json`, `preparation_files.json`: binding and preparation-file pins.
- `real_interval_checks.json`: real native alignment/weather access checks, labelled non-proposals.
- `focused_tests_final.log`, `full_suite.log`: executed verification output.
- `completion_receipt.json`: final source/preparation pins and preservation of
  all 366 earlier artifacts, 10 Phase 3 acceptance artifacts, both case
  configurations and 28 scientific/regression files. These checks read saved
  evidence; they do not recalculate the frameworks or compare GIM storage paths.

The earlier `preparation/` is the initial preflight before minimum timestamps
were added. Use **`preparation_v2/`** for the proposed live evaluation.

```powershell
.venv\Scripts\python.exe -B -m examples.prepare_pre_spatial_evaluation --case outputs/e2e04_phase3_20261122/evidence/pre_spatial/case_configuration.json --evidence-root outputs/e2e04_phase3_20261122/evidence --case-bundle-binding outputs/e2e04_phase3_20261122/evidence/pre_spatial/manifest_binding.json --reasoning-bindings outputs/e2e04_phase3_20261122/evidence/pre_spatial/reasoning_bindings.json --output-dir outputs/e2e04_phase4_20261122/preparation_v2 --proposed-model gpt-6-luna
.venv\Scripts\python.exe -B -m pytest tests/agent/test_pre_spatial_evaluation.py tests/agent/test_case_generalization.py tests/agent/test_scientific_reasoning.py tests/agent/test_submission_reliability.py tests/agent/test_scientific_assessment_policy.py tests/workflow/test_pre_spatial_evidence.py -q -p no:cacheprovider
.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider
```

These scientific runs/tests use OMP, OPENBLAS and MKL thread counts of 1. The
preparation command rejects an existing destination; use a fresh directory for
another preparation. The saved live argument array is not executed by preparation.

Exact incremental source changes relative to Phase 3:

```text
README.md
docs/e2e04_phase4_tohoku_pre_spatial.md
examples/prepare_pre_spatial_evaluation.py
examples/run_afghanistan_mvp_agent.py
src/agent/case_evidence.py
src/agent/follow_up_experiments.py
src/agent/reasoning_evidence.py
src/agent/scientific_review_agent.py
tests/agent/test_pre_spatial_evaluation.py
```

## Remaining decisions and Phase 5

Before this live evaluation: separately confirm the exact model, accept the
bounded usage budget or specify a different budget, and authorize sharing the
described scientific views with the provider. Configure the API credential locally
if proceeding. No live call, automatic retry, Framework D execution, protected
permission change, Git commit or publication has occurred.

Phase 5 can begin with **researcher review of an actually saved live assessment**:
check citations and scientific support, then accept, reject or modify each proposed
complete UTC window and experiment. A live result and approved windows do not yet
exist. Later D execution also needs the researcher's explicit settings (including
its currently unused threshold), boundary policy and execution authorization;
EPZ methodology remains a separate scientific decision. Do not infer any of these
from model output. The completed A/B+C settings remain accepted and unchanged.
