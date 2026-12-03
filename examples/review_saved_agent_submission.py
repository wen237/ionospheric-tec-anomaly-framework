"""Offline validation of an exact saved submission against its original results.

Never loads scientific inputs, constructs a model, calls a tool or edits a run.
An optional replacement submission is a researcher-authored offline exercise,
not a corrected model run or approval of its scientific interpretation.
"""
import argparse
from pathlib import Path
from types import SimpleNamespace

from src.agent.scientific_evidence_tools import strict_json
from src.agent.scientific_review_agent import _check_assessment, AssessmentValidationError, AssessmentStructureError
from src.workflow.scientific_case import ScientificCase
from src.workflow.space_weather_evidence import metadata
from src.workflow.case_evidence_export import write_json


def inspect_submission(run_dir, replacement=None, *, evidence_root=None):
    run_dir = Path(run_dir)
    names = ("agent_request.json", "agent_trace.json", "scientific_assessment.json",
             "scientific_assessment.md", "run_record.json")
    raw = {name: (run_dir / name).read_bytes() for name in names}
    pins = {name: metadata(value) for name, value in raw.items()}
    record = strict_json(raw["run_record.json"])
    if any(pins[name] != pin for name, pin in record["artifacts"].items()):
        raise ValueError("Saved run artifact pin mismatch")
    trace = strict_json(raw["agent_trace.json"])
    results, retrievals = {}, []
    submission = None
    for event in trace:
        for call in event["calls"]:
            if call["name"] == "submit_assessment":
                submission = (event["turn"], call)
                break
            if "result_id" in call:
                if call.get("delivered_to_model") is False:
                    continue
                results[call["result_id"]] = call["result"]
                retrievals.append(call)
        if submission is not None:
            break
    if submission is None:
        raise ValueError("No saved assessment submission")
    turn, call = submission
    proposed = strict_json(call["arguments"]) if replacement is None else replacement
    request = strict_json(raw["agent_request.json"])
    tools = SimpleNamespace(mode=request["mode"], case_config=None, case_adapter=False,
                            status=record["availability"])
    if "case_configuration" in record:
        tools.case_config = ScientificCase.from_dict(record["case_configuration"])
        tools.case_adapter = True
    if evidence_root is not None:
        from src.agent.scientific_evidence_tools import EvidenceTools
        epz = record.get("epz_binding") or {}
        tools = EvidenceTools(evidence_root, request["mode"], case_config=tools.case_config,
            case_bundle_binding=record.get("case_binding"), reasoning_bindings=record.get("reasoning_bindings"),
            epz_diagnostic=epz.get("artifact"),epz_sha256=epz.get("sha256"),epz_size_bytes=epz.get("size_bytes"))
        if tools.sources != record["source_snapshots"]:
            raise ValueError("Review context differs from the original pinned evidence")
    registry = None
    if proposed.get("citation_protocol") == "fact_registry_v1":
        from src.agent.fact_registry import FactRegistry
        if evidence_root is None and record["availability"].get("previews") == "validated_snapshot":
            raise ValueError("Fact-ID review requires the original pinned evidence root for parent/preview validation")
        registry = FactRegistry()
        for retrieval in retrievals:
            view = registry.register_result(retrieval["result_id"], retrieval["result"], tool_name=retrieval["name"])
            if "fact_catalog" in retrieval and view.get("fact_registry") != retrieval["fact_catalog"]:
                raise ValueError("Saved Fact catalog differs from inspected evidence; no IDs were guessed")
    issues, checked = [], None
    try:
        checked, _ = _check_assessment(proposed, results, tools,
            reasoning_enabled="follow_up_experiments" in proposed, fact_registry=registry)
    except (AssessmentValidationError, AssessmentStructureError) as exc:
        issues = exc.issues
    if any((run_dir / name).read_bytes() != value for name, value in raw.items()):
        raise ValueError("Saved run changed during review")
    return dict(record_type="offline_saved_submission_review", model_called=False,
        scientific_frameworks_executed=False, original_run_unchanged=True, source_pins=pins,
        original_turn=turn, original_arguments_pin=metadata(call["arguments"].encode("utf-8")),
        submission_origin="original_saved_model_arguments" if replacement is None else "researcher_authored_offline_repair",
        citation_protocol=proposed.get("citation_protocol", "legacy_json_pointer"),
        accepted_by_current_validator=not issues, issues=issues, checked_assessment=checked,
        scientific_approval=False, execution_eligible=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--replacement", type=Path)
    parser.add_argument("--evidence-root", type=Path, help="Original pinned host context for native parent/preview validation; no tool is called")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.resolve().is_relative_to(args.run_dir.resolve()):
        parser.error("Review output must be outside the preserved live run")
    replacement = None if args.replacement is None else strict_json(args.replacement.read_bytes())
    result = inspect_submission(args.run_dir, replacement, evidence_root=args.evidence_root)
    write_json(args.output, result)
    print("Offline validation: " + ("accepted for review" if result["accepted_by_current_validator"] else "rejected"))


if __name__ == "__main__":
    main()
