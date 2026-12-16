# LLM-01C-5 Replay and Human Review compatibility

December 16, 2026. Offline presentation and review-export corrections only.
Branch: `feature/llm-01c-1-ollama-adapter`. No new Agent execution, inference,
research evidence access, service startup, scientific validation change or Git
publication. Earlier successful and failed experiments remain historical records.

## Corrections and scope

The reader previously treated `draft_00.validation.json` as the overall verdict.
The GUI and sidecar recognized only the scripted `synthetic_demo` marker, which
the real local synthetic pilot did not use. The old inference label used `live`
alone and could label local Ollama as a generic live API execution.

Changed paths for this stage:

- `src/agent/replay_view.py`: bounded per-draft association, explicit final-draft
  linkage, optional historical pilot binding and shared classification/labels.
- `src/agent/human_review_sidecar.py`: expanded source fingerprint, reloaded-state
  check, selected final verdict and shared synthetic restrictions.
- `apps/scientific_agent_replay.py`: minimal existing-view updates to show each
  verdict, final linkage, provider label and synthetic training-only warning/form.
- `tests/agent/test_replay_compatibility.py`: fabricated saved-record tests and
  read-only historical synthetic-pilot/headless GUI regressions.
- `docs/llm01c5_replay_compatibility.md`: this report.

Pre-existing CLI, adapter, pilot and guard changes remain untouched. The existing
Controller, EvidenceTools, Fact Registry and scientific validators remain the
only scientific pathway; none was modified in this stage.

## Final validation semantics

Discovery is bounded to 256 directory entries and six fixed basenames,
`draft_00.validation.json` through `draft_05.validation.json`. Existing per-file
16 MiB and 128-trace-step bounds remain. Symlinked artifacts, duplicate JSON keys,
malformed verdicts, conflicting successful verdicts and identity mismatches fail
closed. These are reader bounds, not new Agent execution budgets.

Modern Controller records must agree between `run_record.json` and
`scientific_assessment.json` on the draft list, `best_valid_draft`, status, stop
reason, final submission count and final Assessment. Every indexed draft entry
must equal its corresponding validation file. A selected final draft must be
validated, terminate the saved draft sequence, agree with the Controller's first
validated draft, have a matching trace draft count, a nonempty final Assessment,
`ready_for_human_review`, `stop_reason=validated` and one final submission. This
checks consistency with the existing Controller's stop-on-validation behavior;
the filename order never selects success.

All individual verdicts remain available in `ReplayRun.validations`. Only the
explicit selected final becomes `ReplayRun.validation` for modern records, with
`final_draft_id` and `validation_state=controller_selected_final`. A valid saved
outcome without a final draft is `no_validated_final`. Legacy single validation
remains visible as `legacy_single_unlinked`; multiple unlinked records become
`unknown_unlinked_multiple`. Neither legacy state exports a claimed final success.
Historical artifacts and raw drafts are never rewritten or repaired.

## Synthetic classification and provenance

The shared `ReplayRun.synthetic_kind` distinguishes the existing scripted demo,
live synthetic pilot, offline synthetic pilot, unconfirmed synthetic pilot and
ordinary records. `synthetic_only` drives both GUI form restrictions and sidecar
validation; all synthetic cases permit only `training_only` review dispositions.

Optional `pilot_record.json` is accepted only when bound to the complete saved
Controller outcome/model, the frozen v1 fixture SHA-256 and 2033-byte identity,
recorded fixture source, bounded counters/limits, evidence events/results and
request-admission records. Its outcome, model and stop reason must agree with
the replay; evidence must have synthetic-only labels, empty research sources and
false authority flags. Unsupported/mismatched metadata fails closed. A model's
`synthetic_only` self-declaration cannot establish pilot classification or grant
authority. This reader recognizes the frozen pilot format, not arbitrary future
fixtures or formats; new formats need explicit compatibility work.

Provider labels use explicit saved provider/location fields, never the model
name. Ollama requires `provider=ollama`, `inference_location=local`; OpenAI uses
`provider=openai` with cloud or legacy unspecified location. FakeModel requires
an explicit fake provider and offline mode. Missing/conflicting identities remain
explicitly unknown. Recorded calls plus positive integer output usage
(`eval_count`, `output_tokens` or `completion_tokens`) corroborate recorded
completion; `live=true`, prompt usage alone, zero counts and booleans do not.
Uncorroborated live records say configured/completion unverified. Offline and
legacy records remain readable without provider-name guessing.

These are recorded provenance labels, not independent runtime/model identity
verification. No provider was contacted. Historical unsigned artifacts cannot
authenticate a coordinated rewrite of every matching file or distinguish two
byte-identical copied runs. The sidecar fingerprint identifies bytes, not
scientific validity, authenticity or researcher authorization.

## Human review integrity and saved-pilot result

The source fingerprint now covers every discovered validation plus optional
`pilot_record.json`, alongside the existing trace, run record, Assessment and
selected process outcome. Additions, removals and byte changes invalidate loaded
review identity. Export also reloads the replay and compares its parsed state to
the displayed state, preventing a freshly supplied disk fingerprint from
authorizing a stale in-memory view. Original data are not copied into exports.

The accepted read-only reference is
`local-artifacts/llm01c3b2d_40k_preparation_20261215/execution/pilot`.
It now displays Draft 00 rejected, Draft 01 validated, explicit final draft 1,
`ready_for_human_review`, fabricated synthetic-only evidence and
`Local Ollama inference (recorded)`. Headless Streamlit verifies those labels,
training-only disposition and both displayed authority flags false. The sidecar
exports final validation true while keeping every authority permission false.

All 42 saved artifact sizes/SHA-256 values match the historical manifest before
and after replay/sidecar tests. The resulting expanded replay fingerprint is
`d7fe75a37a5e46c57d5d7ece6af011ff58d32e618a1ad1c91fe73cc42430057d`.
No old success/failure record was reclassified or rewritten.

## Remaining limitations and integration recommendation

The historical local reference is deliberately ignored by Git. Its regression
cases explicitly skip when those artifacts are absent; portable fabricated
saved-record cases remain available. Streamlit is optional and headless GUI
checks skip if unavailable. Windows symlink tests require creation privileges;
their skips are not claims of exercised symlink rejection.

This correction establishes offline replay/review compatibility, not repeated
model reliability, deterministic reproduction or scientific competence. Inherited
sampling, unsigned historical provenance, context/VRAM limits and the single-case
scope of the earlier live experiment remain unchanged. No new live evidence is
claimed. Final integration still needs researcher review of the accumulated
uncommitted changes and an approved Git checkpoint/commit plan. Keep local
artifacts, binaries, downloaded models and research inputs out of Git.

Recommendation: **CONDITIONAL GO for integration finalization**, subject to that
review and the recorded verification results below. No additional live pilot is
required to verify these offline presentation corrections.

## Executed verification

All commands used the repository virtual environment; no dependencies were
installed. Focused verification of the final source/test state:

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_replay_view.py tests/agent/test_human_review_sidecar.py tests/agent/test_human_review_gui.py tests/agent/test_replay_compatibility.py -q -p no:cacheprovider -rs
```

Result: **132 passed, 0 failed, 2 skipped, 0 deselected in 4.51 seconds**.
Includes three headless GUI tests, one against the historical live pilot. New
coverage includes multi-revision explicit linkage, malformed/missing/duplicate
records, unlinked legacy records, stale fingerprints/in-memory state, provider
isolation, unconfirmed completion and mismatched pilot identity/events/budgets.

Broader offline Agent verification:

```powershell
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_ollama_model.py tests/agent/test_ollama_cli.py tests/agent/test_synthetic_pilot.py tests/agent/test_pilot_access_guard.py tests/agent/test_scientific_review_agent.py tests/agent/test_reviewable_assessment.py tests/agent/test_fact_registry.py tests/agent/test_submission_reliability.py tests/agent/test_scientific_semantics.py tests/agent/test_scientific_reasoning.py tests/agent/test_hard_evidence_soft_review.py tests/agent/test_replay_view.py tests/agent/test_human_review_sidecar.py tests/agent/test_human_review_gui.py tests/agent/test_replay_compatibility.py -q -p no:cacheprovider -rs --deselect=tests/agent/test_scientific_semantics.py::test_preserved_run04_wrong_roles_are_rejected_without_rewriting_history --deselect=tests/agent/test_scientific_semantics.py::test_astra_fake_sdk_full_cycle_with_primary_evidence_and_typed_observation
```

Result: **622 passed, 0 failed, 2 skipped, 2 deselected in 216.62 seconds**.
This run collected before the final added unconfirmed-pilot regression and final
completion-label refinement; the final focused command above verifies both.
Counts overlap and must not be summed as unique tests.

Both runs skipped only the Windows symlink-creation privilege cases in
`test_replay_view.py` and `test_human_review_sidecar.py`. The two explicitly
deselected scientific-semantics cases require original research evidence. Tests
outside the listed Agent modules were not collected; no full-repository or
original-data/Framework execution claim is made.

`git diff --check` passed (Git also emitted its pre-existing Ollama adapter
LF/CRLF notice). A separate SHA-256/size check of all 42 historical manifest
entries reported zero mismatches. Protected Controller, EvidenceTools, Fact
Registry and Framework paths have no differences from checkpoint
`6fb2b9d1deebea7eeb756d655276a6c724d627a8`. No staging, commit, branch change,
push, PR or merge was performed.
