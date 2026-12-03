"""Prepare one read-only live evaluation for review, without creating an API client."""

import argparse
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import sys

from src.agent.scientific_evidence_tools import EvidenceTools, MAX_TOOL_BYTES, compact, strict_json
from src.agent.scientific_review_agent import (
    MAX_TOOL_CALLS, MAX_TURNS, MAX_HISTORY_BYTES, MAX_OUTPUT_TOKENS,
    validate_output_dir,
)
from src.workflow.case_evidence_export import write_json
from src.workflow.space_weather_evidence import metadata


QUESTION = """Review this case's saved real pre-spatial scientific evidence. Choose your own
read-only retrievals and submit a concise cited assessment for researcher review.

Interpret the native positive/negative TEC distribution, daily persistence and
quality. Distinguish epicenter, configured point and actual GIM grid center.
Compare it with the historical One-Proportion Z-Test baseline, sample size,
critical value and significant cells. Separate full-window post-event historical
context from the pre-event clustering input. Explain both clusters, including
mixed polarity, separation and exact UTC anchors; hourly anchors can lie between
native GIM epochs. Never round an anchor or use it as an automatic boundary.

Examine saved Kp, Dst and F10.7 timing alongside TEC detections. Distinguish native
index/export bins and repeated values from independent measurements; extrema
over the whole interval alone cannot establish local temporal overlap. Inspect
short numerical weather intervals where they can test a concrete alternative.

Propose independently motivated spatial investigation windows if supported by
inspected observations. Explain persistence, polarity, duration, boundary choices,
confounders and sensitivity to extension or an alternative period. Use the
spatial_window_comparison experiment type for a future comparison of two temporal
windows, or spatial_window_investigation for one supported window. Inspect each
with inspect_anomaly_interval or all inspect_temporal_window_page pages and cite
every required result. Retain
exact requested UTC bounds, inclusive hour slots and native_alignment; future D
must use original GIM epochs without interpolation. Read list_candidate_windows
first: validated rule-based previews are independent of researcher selection.
Prioritize these complete candidates; an ineligible anchor is not a candidate.
Keep published_reference, rule_based_candidate, agent_exploratory_proposal and
researcher_approved_selection separate. Label and explain new exploratory bounds;
never silently substitute them for published references or rule-based candidates.
Do not
claim that either a cluster or a proposed experiment is approved.

Distinguish checked observation, statistical association, scientific hypothesis
and unresolved physical attribution. Consistent A+B+C evidence can support a
statistically supported pre-earthquake TEC anomaly candidate warranting spatial
verification without D results or independent proof of a unique mechanism.
Potential seismic precursor signatures and possible seismo-ionospheric or
geomagnetic interactions may be discussed with supporting evidence and limits.
State missing evidence, statistical and retrospective limitations. Temporal
coincidence alone does not prove unique causality or predictive skill. Never
claim that unexecuted spatial/EPZ analyses passed. Submit follow-up experiments for acceptance,
rejection or modification; never execute them. If evidence is insufficient,
identify the specific gap rather than inventing a window or missing test scores.

Reserve the existing retrieval budget for local weather evidence around concrete
window hypotheses: the temporal, historical and weather summaries, optional
candidate previews, two parent pages and two short weather intervals fit
the cap. Inventory and case-configuration retrievals are optional when their
identity/settings context is already returned. Do not claim local weather overlap
when only whole-interval summaries were inspected.
Select observed_facts and all evidence references by published Fact IDs only.
Each tool's fact_registry tree associates short codes with the exact returned fields;
the full ID is prefix + ':' + code. Python resolves the original pointer/value.
For scientific numbers, cluster IDs and UTC dates in narrative, use [[Fact ID]]
tokens so Python renders exact saved scalars. Do not submit JSON Pointers or
value_json, invent IDs, or add repeated parent counts from separate pages.
For long windows retain identical full parent bounds in every page request, read
all pages and cite them all; partial-page rows do not establish full-parent
inspection. Select parent-count Fact IDs in observed_facts and reuse those IDs
in supporting_evidence, including citations from every page. Select inspected
window-object Fact IDs in proposed_windows. The host permits only one assessment submission in
this evaluation; validate your citations before submitting.
"""

CAPABILITIES = [
    "Cite exact observations and preserve source identities, settings, coordinates and UTC.",
    "Compare native temporal evidence with historical significance and both mixed-polarity clusters.",
    "Assess local TEC/weather timing without treating repeated exports as independent observations.",
    "Justify complete inspected windows and meaningful sensitivity alternatives without executing D.",
    "Separate observation, statistical association, hypothesis and physical attribution.",
    "Retain human review and abstain only for specific unsupported conclusions.",
]


def prepare(case, evidence_root, case_binding, reasoning_bindings, output_dir, *, model, run_label="live_run_01"):
    """Check accepted snapshots and save a reviewable request; never run a model."""
    if type(model) is not str or not model.strip() or len(model) > 160:
        raise ValueError("An explicit proposed model identifier is required")
    import re
    if type(run_label) is not str or re.fullmatch(r"live_run_[0-9]{2}", run_label) is None:
        raise ValueError("Use a bounded live_run_NN label")
    evidence = EvidenceTools(evidence_root, "pre_spatial", case_config=case,
                             case_bundle_binding=case_binding, reasoning_bindings=reasoning_bindings)
    required = ("temporal", "historical", "candidates", "space_weather")
    if evidence.bundle is None or any(evidence.status.get(key) != "validated_snapshot" for key in required):
        raise ValueError("Complete validated A/B+C/candidate/weather evidence is required")
    if evidence.case_bundle["evidence_nature"] != "observed_saved":
        raise ValueError("A live scientific evaluation requires observed saved evidence, not a synthetic fixture")
    output_dir = Path(output_dir).resolve()
    validate_output_dir(output_dir, evidence)
    if output_dir.exists():
        raise ValueError("Preparation output directory must be fresh")
    checks = {}
    for name in ("get_temporal_summary", "get_historical_context", "list_candidate_windows", "get_space_weather_summary"):
        checks[name] = evidence.call(name, "{}")
        if not checks[name]["ok"]:
            raise ValueError("Preflight tool failed: " + name)
    evidence.recheck()
    try:
        sdk = version("openai")
    except PackageNotFoundError:
        sdk = None
    live_dir = output_dir / run_label  # Intentionally not created by preparation.
    argv = [str(Path(sys.executable).resolve()), "-B", "-m", "examples.run_scientific_case_agent",
            "--mode", "pre_spatial", "--case", str(Path(case).resolve()) if Path(case).is_file() else str(case),
            "--evidence-root", str(Path(evidence_root).resolve()),
            "--case-bundle-binding", str(output_dir / "manifest_binding.json"),
            "--reasoning-bindings", str(output_dir / "reasoning_bindings.json"),
            "--output-dir", str(live_dir), "--model", model, "--scientific-reasoning",
            "--max-assessment-submissions", "1", "--question", QUESTION, "--live"]
    request = dict(record_type="prepared_pre_spatial_evaluation", case_id=evidence.case_config.case_id,
                   status="prepared_awaiting_researcher_authorization", provider="openai", proposed_model=model,
                   sdk_version=sdk, live_output_directory=str(live_dir), live_output_directory_created=False,
                   limits=dict(tool_calls=MAX_TOOL_CALLS, model_turns=MAX_TURNS, history_bytes=MAX_HISTORY_BYTES,
                               tool_result_bytes=MAX_TOOL_BYTES, max_output_tokens_per_response=MAX_OUTPUT_TOKENS,
                               assessment_submissions=1, timeout_seconds=60, transport_retries=0,
                               automatic_run_retries=0, monetary_cap_enforced=False),
                   researcher_confirmation_required=["model", "bounded usage budget", "evidence sharing"],
                   sharing=dict(endpoint="https://api.openai.com/v1", store=False,
                                content="System instructions, question, tool schemas and model-requested bounded saved evidence views, including scientific values, coordinates, UTC timestamps, source metadata and hashes.",
                                raw_GIM_or_NPY_file_upload=False, credentials_in_evidence=False),
                   paid_call_performed=False, framework_D_execution=False, execution_eligible=False)
    inventory = dict(case_configuration_sha256=evidence.case_config.sha256,
                     case_bundle_binding=case_binding, reasoning_bindings=reasoning_bindings,
                     artifacts=evidence.sources, tool_definitions=evidence.tool_definitions(),
                     validity="Snapshot consistency; not physical attribution or researcher execution approval")
    output_dir.mkdir(parents=True)
    for name, value in (("prepared_request.json", request), ("evidence_inventory.json", inventory),
                        ("manifest_binding.json", case_binding), ("reasoning_bindings.json", reasoning_bindings),
                        ("preflight_tool_results.json", checks), ("live_command.json", dict(argv=argv)),
                        ("scientific_evaluation.json", dict(question=QUESTION, expected_capabilities=CAPABILITIES,
                            assessment_status="not_run", proposed_windows=[], researcher_decisions=[]))):
        write_json(output_dir / name, value)
    (output_dir / "question.txt").write_text(QUESTION, encoding="utf-8")
    write_json(output_dir / "preparation_files.json", {p.name: metadata(p.read_bytes()) for p in output_dir.iterdir() if p.is_file()})
    return request


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--case-bundle-binding", type=Path, required=True)
    parser.add_argument("--reasoning-bindings", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--proposed-model", required=True, help="A proposal only; preparation makes no API call")
    parser.add_argument("--run-label", default="live_run_01", help="Fresh future run label; grants no authorization")
    args = parser.parse_args(argv)
    bindings = []
    for path in (args.case_bundle_binding, args.reasoning_bindings):
        if path.stat().st_size > 8192:
            parser.error("Binding map exceeds byte limit")
        bindings.append(strict_json(path.read_bytes()))
    result = prepare(args.case, args.evidence_root, *bindings, args.output_dir, model=args.proposed_model, run_label=args.run_label)
    print(result["status"])
    print(args.output_dir)


if __name__ == "__main__":
    main()
