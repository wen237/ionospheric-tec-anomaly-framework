"""Offline, read-only Streamlit replay of previously saved Scientific Agent runs.

Run locally: python -m streamlit run apps/scientific_agent_replay.py
Do not deploy publicly or enter credentials into this GUI.
"""

from pathlib import Path
import sys

# Streamlit runs the script by filename; ensure local src imports work from repo root.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from src.agent.replay_view import ReplayError, assessment_sections, load_replay, step_details
from src.agent.human_review_sidecar import (
    ALLOWED_DISPOSITIONS, EVIDENCE_STATUSES, ReviewError, prepare_review, read_review_json,
    serialize_review_json, serialize_review_markdown, source_identity,
)
import hashlib

st.set_page_config(page_title="Scientific AI Agent · Replay", page_icon="🔬", layout="wide")
st.title("Scientific AI Agent · Replay + Human Review")
st.caption("Read-only replay with independent, export-only human annotations · not a live Agent or scientific validator")
st.warning(
    "Local researcher use only. Input files may contain raw model responses, scientific evidence, "
    "or local paths. Do not publish this app, expose its port, or paste API keys."
)

with st.sidebar:
    st.header("Load saved run")
    directory = st.text_input("Local run directory", placeholder=r"C:\...\live_uninterrupted_01")
    pressed = st.button("Load / refresh", type="primary")
    load_sample = st.button("Open built-in synthetic walkthrough")
    st.caption("This app never calls the LLM, executes A/B/C/D, changes your results, or grants scientific approval.")

if load_sample:
    try:
        loaded = load_replay(PROJECT_ROOT / "examples" / "gui_replay_synthetic")
        identity = source_identity(loaded)
        st.session_state["replay_run"] = loaded
        st.session_state["replay_source_identity"] = identity
        st.session_state.pop("human_review_export", None)
    except (ReplayError, ReviewError) as exc:
        st.error(str(exc))

if pressed:
    if not directory.strip():
        st.error("Please enter an existing local run folder.")
    else:
        try:
            loaded = load_replay(directory.strip())
            identity = source_identity(loaded)
            st.session_state["replay_run"] = loaded
            st.session_state["replay_source_identity"] = identity
            st.session_state.pop("human_review_export", None)
        except (ReplayError, ReviewError) as exc:
            st.session_state.pop("replay_run", None)
            st.session_state.pop("replay_source_identity", None)
            st.session_state.pop("human_review_export", None)
            st.error(str(exc))

run = st.session_state.get("replay_run")
if run is None:
    st.info("Enter an existing run folder and choose Load / refresh. Do not enter the parent output folder.")
    st.stop()

st.caption(f"Loaded local folder: {run.directory.name} · model: {run.model_label} · {run.live_label}")
if run.synthetic_kind == "scripted_synthetic_demo":
    st.warning("SYNTHETIC WALKTHROUGH: This is invented illustrative data and scripted tool calls, not a real LLM or scientific finding.")
elif run.synthetic_only:
    st.warning("SYNTHETIC PILOT: Fabricated synthetic-only evidence. See the recorded inference status above. Training-only review; no scientific finding or execution authority.")
summary, timeline, evidence, assessment_tab, audit, human = st.tabs(
    ["Overview", "Tool timeline", "Evidence views", "Assessment", "Validation & boundaries", "Human review notes"]
)

with summary:
    a, b, c, d = st.columns(4)
    a.metric("Recorded status", run.status)
    b.metric("Model turns in trace", len(run.trace))
    c.metric("Evidence calls", run.retrieved_tools)
    d.metric("Draft submissions", run.draft_count)
    st.subheader("Phase history (saved trace)")
    st.table([{
        "Turn": step.get("turn", index),
        "Phase": step.get("phase", "unknown"),
        "Tool": ", ".join(call.get("name", "?") for call in step["calls"]),
    } for index, step in enumerate(run.trace, 1)])
    st.info("All statuses here are reported by saved artifacts. The GUI does not recompute data hashes or rerun validators.")

with timeline:
    st.subheader("LLM tool selection → Python tool result")
    if not run.trace:
        st.warning("No tool turns were preserved in this run.")
    else:
        turn = st.slider("Select recorded turn", 1, len(run.trace), 1)
        step = run.trace[turn - 1]
        detail = step_details(step)
        st.markdown(f"**Phase:** `{detail['phase']}` · **Turn:** {detail['turn']}")
        for call in detail["calls"]:
            st.markdown(f"**LLM selected:** `{call['tool']}`")
            st.write("Arguments:")
            st.json(call["parameters"])
        if detail["tool_result_ok"] is None:
            st.caption("No evidence-tool result was recorded for this turn (e.g., a Draft submission).")
        else:
            st.write("**Python EvidenceTools response status:**", detail["tool_result_ok"])
            st.write("**Returned evidence fields:**", ", ".join(detail["result_fields"]) or "none")
            st.write("**Source references:**", detail["sources_count"])
        with st.expander("Token usage metadata (if recorded)"):
            st.json(detail["usage"])

with evidence:
    st.subheader("Inspected saved evidence views")
    st.caption("This screen shows the results already returned to the LLM. It does not run scientific algorithms.")
    options = [i for i, step in enumerate(run.trace) if isinstance(step.get("result"), dict)]
    if not options:
        st.info("No recorded evidence responses available.")
    else:
        idx = st.selectbox("Select an evidence response", options, format_func=lambda i: f"Turn {run.trace[i].get('turn', i+1)} — {run.trace[i]['calls'][0].get('name', '?')}")
        result = run.trace[idx]["result"]
        st.write("Source references:")
        st.json(result.get("sources", []))
        st.write("Returned data (original saved JSON):")
        st.json(result.get("data", {}), expanded=False)

with assessment_tab:
    st.subheader("Saved Assessment · for human review")
    value = assessment_sections(run)
    if not value:
        st.info("No final assessment preserved (this can happen after an incomplete run).")
    else:
        recommendation = value.get("recommendation", {})
        if isinstance(recommendation, dict):
            st.write("**Recommendation action:**", recommendation.get("action", "unspecified"))
            st.write(recommendation.get("rationale", ""))
        for key, title in [
            ("scientific_inferences", "Scientific interpretations (not independently verified)"),
            ("alternative_explanations", "Alternative explanations"),
            ("exploratory_hypotheses", "Exploratory hypotheses"),
            ("limitations", "Limitations"),
            ("missing_evidence", "Missing evidence"),
            ("uncertainties", "Uncertainties"),
        ]:
            with st.expander(title, expanded=(key == "scientific_inferences")):
                sections = value.get(key, [])
                if isinstance(sections, list) and sections:
                    for item in sections:
                        if isinstance(item, dict):
                            st.write(item.get("text", item))
                            if item.get("evidence"):
                                st.caption(f"Evidence references: {len(item['evidence'])}")
                        else:
                            st.write(item)
                else:
                    st.caption("No items recorded")
        with st.expander("Structured observed facts (exact saved data)"):
            st.json(value.get("observed_facts", []), expanded=False)

with audit:
    st.subheader("Saved technical validation and human authority")
    st.write("**Final validation linkage:**", run.validation_state)
    st.write("**Controller-selected final draft:**", run.final_draft_id if run.final_draft_id is not None else "unknown / none")
    for draft in run.validations:
        verdict = "validated" if draft["record"]["validated"] else "rejected"
        st.write(f"Draft {draft['draft']:02d}: {verdict}")
        st.json(draft["record"]["validation_issues"])
    if run.final_draft_id is None:
        st.warning("Final Draft validation is unknown or unlinked; individual saved verdicts do not establish final success.")
    else:
        st.write("**Final validated (recorded):**", run.validation["validated"])
    st.write("**Scientific approval (recorded):**", run.record.get("scientific_approval", run.assessment.get("scientific_approval", "unknown")))
    st.write("**Execution eligibility (recorded):**", run.record.get("execution_eligible", run.assessment.get("execution_eligible", "unknown")))
    if run.outcome is None:
        st.info("No independent process outcome file found. Uninterrupted workflow verification is unconfirmed in this view.")
    else:
        st.write("**Uninterrupted workflow verified (saved launcher report):**", run.declared_uninterrupted)
        st.write("**Process exit code (saved):**", run.outcome.get("process_exit_code", "unknown"))
        st.write("**Automatic retries (saved):**", run.outcome.get("automatic_retries", "unknown"))
    st.error("Technical validation is NOT scientific approval or causal evidence. The researcher decides whether to accept the interpretation.")


with human:
    st.subheader("Independent Human Scientific Review · Stage UI-02")
    st.info(
        "This form records an independent researcher interpretation of a *saved* Agent run. "
        "It does not edit the original run, grant scientific_approval, authorize Framework D, "
        "validate source science, or call the LLM. Notes stay in browser session until you download them."
    )
    try:
        identity_now = source_identity(run)
    except ReviewError as exc:
        st.error(f"Cannot bind review to this saved run: {exc}")
        st.stop()
    if identity_now != st.session_state.get("replay_source_identity"):
        st.error("The saved run changed after loading. Use Load / refresh before writing a review.")
        st.stop()

    synthetic = run.synthetic_only
    if synthetic:
        st.warning("TRAINING ONLY: Fabricated synthetic evidence cannot produce a real scientific assessment or approval.")
    st.caption("SHA-256 fingerprint identifies the saved replay files only; this does not revalidate the original scientific evidence.")
    st.code(identity_now["replay_fingerprint_sha256"])
    run_key = hashlib.sha256((str(run.directory) + identity_now["replay_fingerprint_sha256"]).encode()).hexdigest()[:16]

    human_dispositions = {
        "undetermined": "Undetermined",
        "needs_additional_evidence": "More Scientific Evidence Needed",
        "not_supported_by_inspected_evidence": "Insufficient Evidence to Support the Conclusion",
        "potentially_supported_with_limitations": "Provisionally Supported with Limitations",
        "supported_under_explicit_researcher_criteria": "Meets Explicit Researcher-defined Acceptance Criteria",
        "training_only": "Training only",
    }
    status_labels = {
        "not_reviewed": "Not reviewed",
        "supported": "Supported",
        "partially_supported": "Partially supported",
        "insufficient_evidence": "Insufficient evidence",
        "contradictory_evidence": "Contradictory evidence",
        "not_applicable": "Not applicable",
    }
    dimensions = {
        "temporal_evidence": (
            "Temporal Evidence",
            "Does the temporal anomaly distribution support the candidate window? Supported means the inspected distribution supports the stated window and its derivation; a cluster anchor alone is not a window."),
        "statistical_evidence": (
            "Statistical Evidence",
            "Do Z-Test and K-Means provide scientifically compatible evidence? Supported means compatible polarity, timing, and scope under the stated methods and limitations."),
        "spatial_evidence": (
            "Spatial Evidence",
            "Do spatial findings satisfy the applicable scientific criteria? Supported means findings meet explicitly stated spatial criteria. If unavailable during Pre-Spatial Review, select not_applicable and explain in Scientific Limitations."),
        "space_weather": (
            "Space Weather",
            "Have geomagnetic and solar influences been adequately assessed as alternative explanations? Supported means adequate assessment of these alternatives, not support for earthquake attribution. Strong activity may favor an alternative explanation; document it."),
        "cross_framework_consistency": (
            "Cross-framework Consistency",
            "Are framework results compatible, or are important inconsistencies unresolved? Supported means compatibility across the inspected frameworks' polarity, timing, spatial scope and limitations; document unavailable frameworks."),
    }
    allowed = ("training_only",) if synthetic else tuple(x for x in ALLOWED_DISPOSITIONS if x != "training_only")

    with st.expander("Read saved Human Review JSON (read-only; v1 or v2)"):
        uploaded_review = st.file_uploader("Saved review sidecar", type=["json"], key=f"saved_review_{run_key}")
        if uploaded_review is not None:
            try:
                saved_review = read_review_json(uploaded_review.getvalue())
            except ReviewError as exc:
                st.error(str(exc))
            else:
                st.caption("Imported annotation only; not authenticated, applied to the form, or used to grant authority. Legacy checklist booleans are not scientific ratings.")
                if saved_review["source"]["replay_fingerprint_sha256"] != identity_now["replay_fingerprint_sha256"]:
                    st.warning("This review's source fingerprint differs from the loaded replay.")
                st.json(saved_review, expanded=False)

    with st.form(f"independent_review_{run_key}", clear_on_submit=False):
        reviewer = st.text_input("Reviewer / research identifier", max_chars=120,
                                 help="Stored in the downloaded sidecar only. Do not enter passwords or API keys.")
        st.subheader("Scientific Evidence Evaluation")
        st.caption("Independent human ratings; no score or automatic disposition. Not reviewed = unevaluated; not applicable = unavailable or outside scope; insufficient evidence = evaluated but inadequate. Explain unavailable evidence and partial support in your notes.")
        evaluations = {key: st.selectbox(label, EVIDENCE_STATUSES, index=0,
                                         format_func=lambda x: status_labels[x], help=guidance)
                       for key, (label, guidance) in dimensions.items()}
        st.subheader("Final Scientific Disposition")
        disposition = st.selectbox("Researcher Scientific Disposition", allowed,
                                   format_func=lambda x: human_dispositions[x])
        st.caption("Deliberate researcher judgment, independent of ratings; does not establish earthquake causality, precursor identification, or experiment authorization.")
        criteria = st.text_area("Explicit acceptance criteria", max_chars=4000,
                                help="Required for Meets Explicit Researcher-defined Acceptance Criteria.")
        citations = st.text_area("Supporting citations", max_chars=1500,
                                 help="Required for the explicit-criteria disposition. Supply actual Fact IDs, source artifacts or pointers and relevant values/windows/provenance. References are recorded, not automatically verified.")
        st.markdown("**Independent Review Notes**")
        st.caption("Reference relevant Fact IDs, values, UTC windows, source artifacts and provenance; these notes do not edit the Agent Assessment Draft.")
        notes_evidence = st.text_area("Supporting Evidence", max_chars=4000)
        notes_alternatives = st.text_area("Contradictory Evidence / Alternative Explanations", max_chars=4000)
        notes_limits = st.text_area("Scientific Limitations", max_chars=4000)
        next_steps = st.text_area("Recommended Next Steps", max_chars=4000)
        notes_reason = st.text_area("Decision rationale (required)", max_chars=4000,
                                    placeholder="Explain why your selected human disposition follows from inspected evidence.")
        submitted = st.form_submit_button("Prepare independent review exports", type="primary")

    if submitted:
        try:
            review = prepare_review(
                run,
                {"reviewer": reviewer, "disposition": disposition,
                 "scientific_evidence_evaluation": evaluations,
                 "supporting_evidence": notes_evidence,
                 "contradictory_evidence_and_alternative_explanations": notes_alternatives,
                 "scientific_limitations": notes_limits,
                 "decision_rationale": notes_reason,
                 "recommended_next_steps": next_steps,
                 "acceptance_criteria": criteria, "supporting_citations": citations},
                loaded_identity=st.session_state["replay_source_identity"],
            )
        except ReviewError as exc:
            st.session_state.pop("human_review_export", None)
            st.error(f"Review not prepared: {exc}")
        else:
            st.session_state["human_review_export"] = review
            st.success("An independent review sidecar is ready. Download it; your original run was not modified.")

    review = st.session_state.get("human_review_export")
    if review and review.get("source", {}).get("replay_fingerprint_sha256") == identity_now["replay_fingerprint_sha256"]:
        st.divider()
        st.markdown("**Export-only review record**")
        st.caption("A local download is the only persistence; refreshing or closing may discard unsaved edits.")
        c_json, c_md = st.columns(2)
        basename = f"human_review_{review['review_id']}"
        with c_json:
            st.download_button(
                "Download review JSON", serialize_review_json(review),
                file_name=basename + ".json", mime="application/json", key=f"json_{run_key}",
            )
        with c_md:
            st.download_button(
                "Download review Markdown", serialize_review_markdown(review),
                file_name=basename + ".md", mime="text/markdown", key=f"md_{run_key}",
            )
        with st.expander("Preview independent reviewer record (not an Agent output)"):
            st.json(review, expanded=False)
    else:
        st.caption("Enter a reviewer identifier, select a disposition, provide a rationale, and prepare exports.")
