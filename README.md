# Ionospheric TEC Anomaly Framework and Scientific AI Agent

Research software for reproducing TEC anomaly analysis and studying how an LLM
can select scientific evidence and develop interpretations under human supervision.
The associated study is [IEEE JSTARS, DOI 10.1109/JSTARS.2026.3709918](https://doi.org/10.1109/JSTARS.2026.3709918).

**Hard Validation for Evidence, Soft Review for Scientific Interpretation,
Human Authority for Scientific Decisions.**

## Architecture

| Component | Scientific role |
| --- | --- |
| Framework A | Same-time-of-day rolling quartile temporal anomaly detection |
| Framework B | Historical One-Proportion Z-Test statistical significance |
| Framework C | Standardized circular-hour K-Means clustering and temporal anchors |
| Framework D | Spatial anomaly counts, full-window percentages and maps |
| Scientific Agent | Bounded, model-selected read-only evidence retrieval and Assessment Drafts |
| Python validation | Inspected Fact IDs, provenance, exact values, numerical bindings, polarity/cluster/unit/scope consistency and authorization |
| Human researcher | Scientific interpretation, evidential sufficiency, window selection and experiment approval |

A cluster anchor does not define an approved spatial window. Deterministic daily
expansion previews, published references and exploratory alternatives stay distinct.
A/D preserve native GIM cadence without interpolation; only B+C may use hourly
historical TEC. Validated trailing next-day midnight epochs are excluded.

The opt-in MVP-04 workflow preserves each draft before validation, supports
progress-aware bounded engineering revision, and ends at `ready_for_human_review`.
Interpretation-only concerns are advisory, including strongly worded causal or
predictive claims: these remain unverified model opinions, never verified facts.
Incorrect evidence and deterministic scientific-role associations remain blocked.
Technical validation does not constitute human scientific approval.

Agent tools cannot execute scientific frameworks or authorize experiments.
Execution interfaces require separate researcher-controlled inputs and approval.

## Case studies and verification status

- CASE-04B Afghanistan B1/B2: the paper-grounded Pre- and Post-Spatial Agent
  assessments were technically validated and separately reviewed by the researcher.
  B1 supports further spatial investigation only. For B2, the Agent requested
  additional evidence; the researcher accepted the archived operational Framework D
  spatial result under explicit qualitative criteria and limitations. The original
  Agent recommendation remains unchanged. See the
  [B1/B2 scientific closeout](docs/case04b_afghanistan_b1_b2_closeout.md) for the
  comparison, evidence boundaries, reproducibility limits and planned B3/B4 review.
- Afghanistan 2022: accepted E2E-03 temporal, historical and spatial evidence and
  human-governed Agent workflow; historical B+C uses original saved 1999–2021 TEC.
- Tohoku 2011: real A+B+C+D and saved Kp/Dst/F10.7 evidence were prepared locally.
  Confirmed k=1.5, 15-day reference, native two-hour A/D; corrected C uses n_init=10.
  The researcher selected only Cluster 1 positive March 1–10 (120 native observations).
  The negative historical anchor has no approved negative experiment.
- Tohoku Post-Spatial achieved a **separate uninterrupted OpenAI-backed technical
  E2E success on 2026-12-08**: nine model requests, eight evidence retrievals,
  one validated assessment draft, and `ready_for_human_review`. An earlier saved-
  evidence recovery is distinct from that success. Under the later stricter
  twelve-query contract, B4 V2 and V3 stopped at validation, while V4 retrieved
  all twelve required views but stopped on a provider `RateLimitError` before
  drafting. The unchanged original V3 model draft subsequently passed the
  corrected semantic validator **offline**, not as a successful V3 Live run.
  See [Cloud LLM research closeout](docs/cloud_llm_research_closeout.md).
- Cloud paid-Live research is closed for this phase; the next focus is local
  Ollama/Qwen and NVIDIA Nemotron evaluation using the same scientific contracts.
  See [Local LLM transition](docs/local_llm_transition.md).
- Offline fake-SDK/unit/regression verification, historical real Framework execution,
  live model retrieval, saved-evidence recovery and human scientific approval are
  distinct. Human approval is not inferred from a model or validator outcome.

No established earthquake causality, physical precursor mechanism or prospective
prediction skill is claimed. Descriptive legacy EPZ geometry, especially extrapolated
to Mw9.1, is not independent evidence of earthquake association.

## Installation and offline use

Python 3.10 or later; run commands from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m pytest tests -q
.\.venv\Scripts\python.exe -B -m examples.run_scientific_case_agent --help
```

Cartopy is optional for geographic map rendering; the OpenAI SDK is optional for
separately authorized live evaluation (`pip install cartopy` / `pip install openai`).
No API key is needed for offline tests. Never commit keys, original datasets or runs.
Some tests require local-only historical artifacts or the optional sibling weather
toolkit and skip when those are absent. Synthetic fixtures are software tests, not
new scientific observations.

Case settings are in [config/cases](config/cases). The CLI supports offline fake
scripts and saved evidence; `--reviewable-assessment`, `--polarity-aligned` and
`--citation-protocol fact_registry_v1` select the reviewed workflow. Live mode is
explicit and separately researcher-controlled; no consumed launcher is reusable.

## Local Ollama integration status (LLM-01C)

The shared `examples.run_scientific_case_agent` CLI supports explicit
`--backend ollama --live --model qwen3:14b` selection. OpenAI and FakeModel remain
available as `--backend openai --live --model <approved-model>` and
`--backend fake --fake-script <script.json>`. Omitting `--backend` preserves
legacy OpenAI/FakeModel selection. There is no provider fallback or automatic
service startup/model download. Ollama uses loopback-only native Chat, requires
Fact Registry V1, and preserves the existing Controller and scientific validators.
These selection fragments require the usual evidence/output arguments and
separate researcher authorization; they are not standalone live-run instructions.

One accepted bounded Pre-Spatial synthetic Agent E2E used Ollama 0.40.22,
Qwen3 14B Q4_K_M, **40960 context / 8192 output**, 180 seconds per request,
thinking/streaming disabled and zero automatic retries. The dedicated guarded
pilot allows two retrievals, one revision and four requests, with an 8192-byte
draft cap and 32768-byte history cap. It used entirely fabricated evidence and
completed three requests: retrieval, rejected Draft 00, then validated Draft 01
after Fact Registry numerical-binding feedback. Final status was
`ready_for_human_review`; scientific approval and execution eligibility stayed
false. This is one engineering success, not repeated reliability or evidence of
scientific competence. It does not authorize another run or real-data evaluation.

Ordinary Ollama CLI defaults remain **8192 context / 256 output** and cannot admit
the full Agent schemas under the conservative byte-based admission check. Use
explicit, separately reviewed budgets; byte admission is not tokenizer counting.
The accepted pilot recorded a **16767-MiB whole-device peak**, compared with the
earlier **16714-MiB estimate**. Neither is a current allocation guarantee.
Sampling defaults were inherited, with no fixed seed. Declared adapter identity
remains distinct from independently saved runtime/model verification.

Final-source offline verification (LLM-01C-6A): **623 passed, 0 failed, 2 skipped,
2 deselected** in 192.70 seconds, Python 3.10.6, pytest 9.1.1, with
`OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1`. This is the relevant
15-module Agent selection, not an unrestricted repository-wide pass. The two
skips lacked Windows symlink privileges. The explicitly excluded original-data
tests in `tests/agent/test_scientific_semantics.py` were
`test_preserved_run04_wrong_roles_are_rejected_without_rewriting_history` and
`test_astra_fake_sdk_full_cycle_with_primary_evidence_and_typed_observation`.
The exact selection/command is in the [replay compatibility report](docs/llm01c5_replay_compatibility.md#executed-verification);
its earlier counts remain historical. No executable source changed afterward.

See [CLI/backend integration](docs/llm01c3a_cli_integration.md),
[original pilot preparation](docs/llm01c3b2a_synthetic_pilot_preparation.md),
[guard and 40K readiness](docs/llm01c3b2c_windows_guard_40k_readiness.md), and
[replay compatibility](docs/llm01c5_replay_compatibility.md). Those dated reports
retain their then-current limits and outcomes. The LLM-01B strict-format failure,
LLM-01C-2 native-ID failure and pre-inference Windows guard failure remain failed
historical attempts; the later successful pilot does not replace them. Raw runs,
runtime binaries, model weights and research inputs remain local and excluded.

## Scientific Agent Replay + Human Review GUI (MVP-UI-02)

Merged into `main` through PR #9, this local Streamlit GUI presents saved Agent
runs and captures independent human review notes. It is **read-only for source
artifacts**, invokes **no LLM**, and cannot grant scientific approval or experiment
authorization. No API key or research dataset is needed for the synthetic walkthrough.

From a current `main` checkout, run in Windows PowerShell at the repository root:

```powershell
# Create the environment only if it does not already exist (Python 3.10+).
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt
.\.venv\Scripts\python.exe -m streamlit run apps/scientific_agent_replay.py --server.address 127.0.0.1
```

Open the local address printed in the terminal and select **Open built-in synthetic
walkthrough**. Inspect **Overview**, **Tool timeline**, **Evidence views**,
**Assessment**, and **Validation & boundaries** to explore the fabricated trace
and its explicitly unvalidated Draft. In **Human review notes**, enter a sample
reviewer ID and decision rationale, add evidence ratings and notes, then select
**Prepare independent review exports** and download **JSON** and **Markdown**.
Synthetic reviews are restricted to `training_only`; they represent no scientific finding.

The review form provides five independent evidence ratings, a researcher-selected
disposition, supporting and contradictory evidence, limitations, next steps, and
explicit criteria/citations for the strongest disposition. Exports bind notes to
saved-file SHA-256 digests without changing the original run. Saved v1/v2 Human
Review JSON can also be displayed read-only. Recorded validation is displayed,
not rerun; source fingerprints identify files, not scientific validity.

To inspect a real saved run, enter its own local folder and choose **Load / refresh**.
Keep the app on `127.0.0.1` and downloaded reviews local. See the
[Replay GUI guide](docs/replay_gui.md) and
[Human Review GUI guide](docs/human_review_gui.md) for inputs, review details,
exports and limitations. Replay supports saved local Ollama inference and keeps
live synthetic pilots distinct from scripted demos and scientific records; it
never invokes a model. Synthetic evidence permits training-only annotations.

## Reproducibility and current research boundary

Original GIM/TEC/catalog files, accepted window selections, saved weather exports,
API traces, raw model submissions and generated maps remain local and are not
redistributed. Reproduction requires matching original files, UTC mappings,
scientific settings, library versions and independently reviewed source hashes.
Do not replace the original Afghanistan historical TEC with a new global archive.
Public configuration is not execution authorization or a complete evidence bundle.

Development through MVP-04 is closing for researcher review and thesis integration.
Further research questions include independent controls, attribution, acceptance-rule
application, prospective validation and generalization; these are deferred, not
implemented capabilities or proposed automatic experiments.

New users: follow the [step-by-step Scientific AI Agent User Guide](docs/agent_user_guide.md),
starting with installation and the synthetic offline example before using original
scientific inputs. The [2026-12-08 uninterrupted live verification](docs/live_verification_20261208.md)
records one successful fresh Tohoku evidence-to-assessment run; it did not grant
scientific approval or establish model reliability across repeated runs.

See [MVP-04 closeout](docs/mvp04_closeout.md) for the current architecture,
verification record, publication exclusions and merge/tag review sequence.
[Agent handoff](docs/agent_handoff.md) and linked dated reports retain the technical
history; earlier policy descriptions and launch instructions are historical.

Existing scientific APIs, Stage 2 CLI details and reproduction guidance are preserved
in the [framework reference](docs/framework_reference.md). See [LICENSE](LICENSE)
for software licensing; original scientific inputs are not included.
