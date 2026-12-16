# Scientific AI Agent — Offline Replay GUI (MVP-UI-01 foundation)

This is a **local, read-only Streamlit presentation** of an already-saved Scientific AI Agent run. It is not a new Agent, not a live LLM client, not a replay that reissues tool calls, and **not a substitute for Python evidence/assessment validation or a researcher's scientific decision**.

## Intended demo

Show a committee how a previously executed LLM chose read-only tools, how the Python Controller provided saved evidence responses, how a Draft passed or failed recorded validation, and why a technically valid assessment still awaits Human Scientific Review.

It is suitable for reviewing the **2026-12-08 Tohoku uninterrupted Live Run** with locally held output files. The project does **not** commit or redistribute those traces or the source scientific data.

## Setup on Windows (PowerShell)

MVP-UI-02 is included in `main` after PR #9. From a current `main` checkout,
run these commands at the repository root (Python 3.10+):

```powershell
# Create the environment only if it does not already exist.
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt pytest
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_replay_view.py -q -p no:cacheprovider
.\.venv\Scripts\python.exe -m streamlit run apps/scientific_agent_replay.py --server.address 127.0.0.1
```

Open the **local** Streamlit address printed in the terminal. Enter the full folder path of an existing saved Agent run, e.g. the researcher-held `...\live_uninterrupted_01` folder (not the enclosing `outputs` folder), then choose **Load / refresh**.

Expected same-folder files:

- Required: `agent_trace.json`.
- Legacy optional files: `run_record.json`, `scientific_assessment.json`, `draft_00.validation.json`.
- Modern reviewable runs: matching Controller outcomes and every saved `draft_00.validation.json` through `draft_05.validation.json` (at most six). The explicitly saved final draft identity selects the final verdict; missing/conflicting linkage fails closed. Unlinked legacy verdicts do not establish final success.
- Optional `pilot_record.json`: only the supported bounded synthetic-pilot format bound to the saved outcome, model, fixture and evidence records is accepted. A self-declared synthetic marker is not authorization.
- Optional independent process outcome at `../<run-folder-name>.process_outcome.json` (created by the authorized 2026-12-08 single-use runner), or `process_outcome.json` within the run folder.

Replay tabs: **Overview**, **Tool timeline**, **Evidence views**, **Assessment**, **Validation & boundaries**. MVP-UI-02 also includes **Human review notes** (see below). The timeline never renders the full `submit_assessment_draft` tool arguments; the assessment is presented separately. Evidence view can reveal saved original scientific values, so treat the local screen as research data.

## Demo talk track

1. Open **Overview**: distinguish model/backend, recorded evidence retrieval count and phase transitions from model scientific validity.
2. Use **Tool timeline**: select the first temporal-evidence query, one historical/statistical query, the spatial query, and the final `submit_assessment_draft` turn. Emphasize that the **LLM selected tools**, but the **Python Controller executed read-only evidence lookups**.
3. Use **Evidence views**: show that a returned response contains saved scientific data and source identities, not a newly executed Framework result.
4. Open **Assessment**: discuss observed evidence separately from interpretation, alternative explanations, uncertainty and the follow-up recommendation.
5. Open **Validation & boundaries**: inspect each draft's separate verdict and the Controller-selected final draft. A rejected Draft 00 remains rejected after a validated Draft 01 revision. Technical validation is separate from human scientific acceptance. In the 2026-12-08 case a separate local process report says `uninterrupted_workflow_verified=true`, but the GUI only **displays that saved claim**; it does not revalidate original evidence or rerun validators. `scientific_approval=false` and no Framework execution remain authoritative constraints.

## Safety limits and deferred work

- **Local machine only. Do not deploy to Streamlit Community Cloud or expose the local port.** Raw saved traces can include model-generated text, local paths, provenance and scientific evidence.
- The GUI does **not** call OpenAI, store or request API keys, download files, launch scientific frameworks, edit source evidence, or overwrite assessment artifacts.
- GUI reads fixed JSON basenames, bounded draft-validation names and optional process outcome from the parent. Discovery is capped at 256 directory entries, six draft validations and 128 trace steps. Symlinked files are disallowed, each JSON is capped at 16 MiB, and no pickle is loaded.
- Replay is not independent evidence verification; a compromised or incomplete input may provide misleading claims. `ready_for_human_review` should never be presented as scientific approval or proof of causality.
- The **Human Review sidecar** is included in MVP-UI-02 without altering immutable source records. A future **Live mode** would require an explicitly authorized workflow, separate API budgets, privacy, trusted-host guarantees, and its own acceptance criteria; live execution is not included.
- Saved provider/location metadata distinguishes local Ollama, OpenAI, FakeModel and unknown providers. `live=true` alone is not proof of completed inference; positive recorded output usage corroborates completion, not identity authenticity. GUI replay never invokes an LLM or authorizes experiments. See the [current integration status](../README.md#local-ollama-integration-status-llm-01c).

The accepted historical live synthetic pilot is fabricated evidence with recorded
local inference, distinct from the scripted built-in walkthrough and ordinary
scientific records. Both synthetic categories restrict Human Review to
`training_only`. Load the saved run's own directory; do not invoke the pilot to
inspect it. Source fingerprints include all validation files and pilot metadata;
changed files require a reload before review export. No raw draft is rewritten.

## First-time GUI check without data

After installing Streamlit and starting the app, choose **Open built-in synthetic walkthrough** in the sidebar. The repository's `examples/gui_replay_synthetic` folder contains a deliberately fabricated mini-trace and an explicitly unvalidated Draft. No real scientific claim or model inference is represented. Once comfortable with the panels, load your researcher-held saved Tohoku run by its own local path.


## MVP-UI-02 extension

The included [Human Review GUI instructions](human_review_gui.md) cover fresh-checkout setup and the independent, export-only reviewer annotation tab. Saved runs are still immutable and remain read-only; the sidecar is not a software approval, validator result, or authorization. This guide introduces the replay panels.
