# Scientific AI Agent GUI — MVP-UI-02 Human Review Sidecar

**Purpose:** Add local, independent, researcher-authored notes to an already-saved Agent Replay, without changing the recorded Agent output, Fact Registry, Scientific Frameworks, or execution authority. Stage 3 / UI-02 builds on the previously tested UI-01 Replay GUI.

## Architecture and responsibilities

The **LLM** previously chose read-only EvidenceTools and submitted an Assessment. The **Python Controller** previously validated and finalized the original run. The **Streamlit GUI** only *replays* those saved JSON artifacts. The **Human Review sidecar** captures a researcher's separate disposition and rationale; it **does not** turn technical validation into scientific approval, certify an earthquake precursor, or authorize a new experiment.

- Source: local, fixed-name `agent_trace.json`, `run_record.json`, `scientific_assessment.json`, all bounded draft-validation files, optional `pilot_record.json`, and optional process outcome. Modern final validation follows the Controller's explicit draft identity; individual rejected drafts remain rejected. Legacy unlinked final validation is explicitly unknown.
- Sidecar: distinct **JSON / Markdown downloaded through the browser**. Never written automatically beside the original run and never included in `run_record.json` or `scientific_assessment.json`.
- Binding: SHA-256 digests of the saved replay files that are present. A changed source after loading blocks export. This is **file identity checking**, NOT re-validation of original GIM data, science calculations, or Fact Registry references.
- Metadata: independent review ID, UTC timestamp, case label (when recorded), recorded Agent status/model, reviewer, disposition, five evidence ratings, four note fields, and constant `authority=false` fields. Source digests bind the saved run and assessment, including their original provenance and evidence associations, without copying raw model payloads.
- Human inputs: reviewer identifier; **Scientific Evidence Evaluation**; **Final Scientific Disposition**; independent notes; required decision rationale; explicit acceptance criteria and supporting citations. The strongest disposition requires nonempty criteria and citations; citations are researcher-supplied references, not automatically verified Fact IDs or scientific acceptance.
- Synthetic walkthrough and supported live synthetic pilot: **training_only** is the only allowed disposition; neither creates a real-science acceptance record. Shared reader classification binds pilot metadata to its saved run instead of trusting model self-declaration. Recorded local inference is distinct from scripted FakeModel execution and ordinary scientific evidence.

## Installation on Windows 11 PowerShell

MVP-UI-02 is included in `main` after PR #9. From a current `main` checkout, run the following from the repository root. All GUI modules and synthetic fixtures are included; no separate UI-01 installation, ZIP patch, research dataset or API key is needed.

```powershell
# Create the environment only if it does not already exist (Python 3.10+).
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt pytest

# Test the three UI modules without starting an LLM or scientific Framework.
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_replay_view.py tests/agent/test_human_review_sidecar.py tests/agent/test_human_review_gui.py -q -rs -p no:cacheprovider

# Launch the local GUI.
.\.venv\Scripts\python.exe -m streamlit run apps/scientific_agent_replay.py --server.address 127.0.0.1
```

For Windows users without symbolic-link privileges, the two symlink creation tests are marked **SKIPPED**, not PASS. Streamlit form tests skip when the optional GUI dependency is absent. Consult the actual results in [the refinement report](mvp_ui02_review_refinement.md).

## Researcher acceptance walkthrough

1. Open **built-in synthetic walkthrough**, go to **Human review notes**, enter a non-sensitive sample reviewer ID, and choose the enforced `training_only` disposition. Enter a rationale and click **Prepare independent review exports**.
2. Download **JSON** and **Markdown**. Verify the files clearly say `synthetic_training_only=true`, have a source fingerprint and `authority` fields all false, and contain only the synthetic reviewer's typed notes, not raw model Draft arguments.
3. Load the previously verified, locally saved Tohoku `live_uninterrupted_01` folder. Check Overview shows the previously recorded 9 model turns, 8 evidence calls, one Draft, and status `ready_for_human_review`.
4. Open **Validation & boundaries**; remember that the GUI only shows the *saved* technical verification claim, without independently repeating any validator.
5. Open **Human review notes**. Rate the five evidence dimensions independently, then select the **Final Scientific Disposition** deliberately. Enter supporting evidence, contradictory evidence / alternatives, scientific limitations, recommended next steps and a decision rationale in your own words. Reference actual saved Fact IDs, values, UTC windows and artifacts where appropriate. Selecting the strongest disposition requires explicit acceptance criteria and supporting citations. No rating combination derives a disposition or grants execution authority.
6. Export JSON/Markdown. Confirm original `agent_trace.json`, `run_record.json`, `scientific_assessment.json`, and validation records remain byte-identical.
7. Optionally, temporarily edit a copy of a saved source JSON *after loading it* and confirm the GUI blocks review export until you reload. **Do not mutate the original historical Tohoku files**. Use a separate disposable copy if performing this test.

## Scientific Evidence Evaluation

The five dimensions are Temporal Evidence, Statistical Evidence, Spatial Evidence, Space Weather and Cross-framework Consistency. Each includes a specific review question and guidance in the form. All Human Review headings, labels and choices are English-only.

Every dimension defaults to `not_reviewed`. The six choices distinguish unevaluated evidence (`not_reviewed`), support (`supported`, `partially_supported`), evaluated but inadequate evidence (`insufficient_evidence`), conflict (`contradictory_evidence`), and unavailable or inapplicable evidence (`not_applicable`). During Pre-Spatial Review, the researcher may explicitly select `not_applicable` for Spatial Evidence and explain the absence in Scientific Limitations. The app never infers a spatial rating from an anchor or missing output.

For Space Weather, `supported` means the geomagnetic and solar alternatives have been adequately assessed. Strong activity alone does not support earthquake attribution; it may support an alternative explanation. Explain this in the independent notes.

There is no scientific score or automatic disposition. The five real-data dispositions retain their existing stored identifiers; the GUI labels now use the requested Undetermined, More Scientific Evidence Needed, Insufficient Evidence to Support the Conclusion, Provisionally Supported with Limitations, and Meets Explicit Researcher-defined Acceptance Criteria wording. Synthetic examples remain `training_only`.

## Export contract (v2)

```json
{
  "schema_version": "scientific_agent_human_review_v2",
  "record_kind": "independent_human_review_sidecar",
  "created_at_utc": "<UTC timestamp>",
  "review_id": "<unique local identifier>",
  "source": {
    "replay_fingerprint_sha256": "<SHA-256 hex>",
    "artifact_digests": {"agent_trace.json": {"sha256": "...", "size_bytes": 0}},
    "recorded_agent_outcome": {"status": "ready_for_human_review", "scientific_approval": false}
  },
  "researcher_review": {
    "reviewer": "<researcher-supplied label>",
    "disposition": "needs_additional_evidence",
    "scientific_evidence_evaluation": {
      "temporal_evidence": "not_reviewed",
      "statistical_evidence": "not_reviewed",
      "spatial_evidence": "not_reviewed",
      "space_weather": "not_reviewed",
      "cross_framework_consistency": "not_reviewed"
    },
    "notes": {
      "supporting_evidence": "",
      "contradictory_evidence_and_alternative_explanations": "",
      "scientific_limitations": "",
      "recommended_next_steps": ""
    },
    "decision_rationale": "<researcher-supplied rationale>",
    "acceptance_criteria": "",
    "supporting_citations": ""
  },
  "authority": {
    "updates_scientific_approval": false,
    "authorizes_framework_execution": false,
    "reruns_scientific_validation": false,
    "can_override_agent_output": false
  }
}
```

The snippet above is **illustrative**, not a Tohoku review. The actual export includes the complete saved-file digest manifest and recorded outcome. Markdown uses the same ratings, notes, rationale, criteria and citations as JSON.

## Legacy v1 compatibility

New reviews use `scientific_agent_human_review_v2`. Downloaded v1 and v2 JSON can be opened in **Read saved Human Review JSON** within the existing Human Review tab. This displays an untrusted, read-only annotation and warns when its fingerprint differs from the loaded replay; it does not populate the new form or confer authority. `read_review_json`, `serialize_review_json` and `serialize_review_markdown` also support v1 offline. No file is rewritten by reading it.

V1 checklist booleans and combined note fields remain in their original representation. Markdown explicitly identifies them as historical completion statements and says that scientific ratings were not recorded or inferred. There is no automatic migration from booleans to evidence ratings, nor a split of old combined alternatives/limitations into invented opinions. Existing exported JSON/Markdown and experimental records remain untouched.

## Safety, limitations, and future stages

- Use only `127.0.0.1` for local demonstration; **do not** expose Streamlit or its port to a public network. Saved evidence may contain scientific data, paths, or raw model responses.
- This GUI requires no OpenAI API Key and makes no LLM or scientific Framework calls.
- The sidecar only records what a researcher entered. The GUI **does not authenticate the researcher's identity**, sign the file, verify scientific interpretations, or enforce a formal laboratory approval process. SHA-256 identifies source file bytes, not their scientific validity or custodianship.
- Source data can be internally inconsistent and still have a digest. No attempt is made to verify original GIM, historical sampling, source geophysics, or causal inference.
- Downloaded human notes are intentionally kept out of the original run folder; they can contain sensitive reasoning and must be handled as local research outputs. Neither raw trace nor local absolute paths are included automatically in the sidecar, but **anything manually typed by the reviewer is included**.
- GUI launch is an interactive Streamlit app. Pure Python tests cover sidecar generation, source binding, and guardrails; visual/browser behavior must be validated on the researcher's Windows computer.
- MVP-UI-02 is merged through PR #9. The integration branch adds saved local Ollama replay compatibility; this GUI still performs no live inference. See [current integration status](../README.md#local-ollama-integration-status-llm-01c) and [replay linkage and fingerprint rules](llm01c5_replay_compatibility.md). Fingerprints include all consumed validation/pilot metadata; stale disk or in-memory replay state blocks export. Recorded provider labels are not independent runtime verification, and sidecar export grants no scientific or execution authority.
